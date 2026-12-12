#!/usr/bin/env python3
"""Deterministic wrapper for delegating scoped tasks to local Codex CLI (`lzl-codex`).

Key guarantees:
- Defaults all delegation modes (`advise`, `review`, `diagnose`, `write`) to `gpt-6.3-astra` and scales
  cost/depth via mode-aware `--effort` (`medium` for execution, `high` for advise/routine review, `xhigh` for diagnose).
- Always passes explicit `-m` and `-c model_reasoning_effort=...` (never silently inherits global `ultra` or `persistent`).
- Enforces sandbox policy by task mode: `advise`/`review`/`diagnose` -> `read-only`, `write` -> `workspace-write`,
  `resume` -> inherits original session sandbox (or explicit `--sandbox`) and passes `-c sandbox_mode=...`.
- Isolates Git write tasks in `--worktree` by default unless `--in-place` is explicitly requested.
- Runs deterministic `pre_audit` on structured review results (verifying file/line existence, extracting
  ground-truth code excerpts, checking Git diff-hunk scope, and surfacing false-positive risk flags without
  silently dropping any finding).
- Captures session_id, token usage, structured output, pre_audit signals, worktree diff/patch, and hook/error signals cleanly.
- Fail-fast on missing binary, invalid flags, non-zero exit, or malformed output; never bypasses local hooks/sandbox.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = SKILL_ROOT / "schemas"
ARTIFACTS_ROOT = Path("/tmp/lzl-codex")

VALID_EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra", "persistent")
NON_ULTRA_EFFORTS = ("low", "medium", "high", "xhigh", "max")  # Excludes ultra & persistent from silent resume inheritance
VALID_SANDBOXES = ("read-only", "workspace-write")

DEFAULT_MODEL_BY_MODE = {
    "advise": "gpt-6.3-astra",
    "review": "gpt-6.3-astra",
    "diagnose": "gpt-6.3-astra",
    "write": "gpt-6.3-astra",
    "resume": None,
}

DEFAULT_SCHEMA_BY_MODE = {
    "advise": None,
    "review": SCHEMAS_DIR / "review-result.schema.json",
    "diagnose": SCHEMAS_DIR / "task-result.schema.json",
    "write": SCHEMAS_DIR / "task-result.schema.json",
    "resume": None,
}

# Exact signatures emitted by ~/.codex/hooks/qa_gate.py (avoiding broad substring false positives)
QA_GATE_SIGNATURES = (
    "【门禁拦截：",
    "【盲测门禁安全阀】",
    "blind_qa gate:",
    "本会话存在待验收改动。完成实现后派生自定义角色 blind_qa",
)

WEAK_DISPROOF_VALUES = frozenset({
    "",
    "none",
    "n/a",
    "na",
    "null",
    "unknown",
    "not checked",
    "skipped",
    "无",
    "未检查",
    "没有",
    "暂无",
})

NOISE_HINT_PATTERN = re.compile(
    r"(?:abstract\s*factory|strategy\s*(?:pattern|factory)|for\s+future\s+extensib|"
    r"silent\s+fallback|fallback\s+default|graceful\s+degrad|premature\s+fallback|"
    r"静默降级|静默兜底|默认兜底|策略工厂|抽象(?:工厂|策略层)|未来扩展|顺手重构)",
    re.IGNORECASE,
)

DIFF_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
LOC_LINE_RANGE_RE = re.compile(r"^(?P<path>.+?):(?P<start>\d+)-(?P<end>\d+)$")
LOC_LINE_COL_RE = re.compile(r"^(?P<path>.+?):(?P<start>\d+):(?P<col>\d+)$")
LOC_LINE_ONLY_RE = re.compile(r"^(?P<path>.+?):(?P<start>\d+)$")
LOC_HASH_LINE_RE = re.compile(r"^(?P<path>.+?)#L(?P<start>\d+)(?:-L?(?P<end>\d+))?$")


def fail_json(message: str, code: int = 2) -> int:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False, indent=2))
    return code


def default_effort_for(mode: str, model: str | None = None, sandbox: str | None = None) -> str:
    """Mode-aware effort defaults without accidentally inheriting global `ultra`."""
    if mode == "write":
        return "medium"
    if mode in ("advise", "review"):
        return "high"
    if mode == "diagnose":
        return "xhigh"
    if mode == "resume":
        return "medium" if sandbox == "workspace-write" else "high"
    if model and "astra" in model.lower():
        return "high"
    return "medium"


def is_git_repo(cwd: Path) -> bool:
    proc = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def git_has_uncommitted_changes(cwd: Path) -> bool:
    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def list_git_worktrees(cwd: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "worktree", "list", "--porcelain"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    paths: list[str] = []
    for line in proc.stdout.splitlines():
        if line.startswith("worktree "):
            paths.append(os.path.realpath(line.split(" ", 1)[1].strip()))
    return paths


def load_session_metadata(session_id: str) -> dict | None:
    """Inspect latest turn_context from local Codex rollout for `session_id`."""
    if not session_id or "/" in session_id or "\\" in session_id or ".." in session_id:
        return None
    codex_home = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))
    sessions_dir = codex_home / "sessions"
    if not sessions_dir.is_dir():
        return None

    candidates = sorted(
        sessions_dir.rglob(f"*{session_id}.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        return None

    latest_ctx: dict | None = None
    try:
        with candidates[0].open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or '"turn_context"' not in line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if obj.get("type") == "turn_context" and isinstance(obj.get("payload"), dict):
                    latest_ctx = obj["payload"]
    except OSError:
        return None

    if not latest_ctx:
        return None

    sandbox_policy = latest_ctx.get("sandbox_policy")
    sandbox_type = sandbox_policy.get("type") if isinstance(sandbox_policy, dict) else None
    if sandbox_type not in VALID_SANDBOXES:
        sandbox_type = None

    return {
        "rollout_path": str(candidates[0]),
        "model": latest_ctx.get("model") if isinstance(latest_ctx.get("model"), str) else None,
        "effort": latest_ctx.get("effort") if isinstance(latest_ctx.get("effort"), str) else None,
        "cwd": latest_ctx.get("cwd") if isinstance(latest_ctx.get("cwd"), str) else None,
        "sandbox_type": sandbox_type,
    }


def read_prompt(args: argparse.Namespace) -> str | None:
    sources = sum(
        1 for flag in (args.prompt is not None, args.prompt_file is not None) if flag
    )
    if sources > 1:
        raise ValueError("Specify at most one of --prompt or --prompt-file.")
    if args.prompt_file is not None:
        return Path(args.prompt_file).read_text(encoding="utf-8")
    if args.prompt == "-":
        return sys.stdin.read()
    return args.prompt


def has_qa_gate_signature(text: str) -> bool:
    return any(sig in text for sig in QA_GATE_SIGNATURES)


def parse_jsonl_events(stdout_text: str) -> dict:
    session_id = None
    usage = None
    errors: list[str] = []
    qa_gate_signals: list[str] = []
    discovered_worktrees: list[str] = []
    agent_messages: list[str] = []

    wt_regex = re.compile(r"(/[^\s\"']+?\.codex/worktrees/[A-Za-z0-9._-]+/[^\s\"'/]+)")

    for raw_line in stdout_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        for match in wt_regex.findall(line):
            real = os.path.realpath(match)
            if real not in discovered_worktrees:
                discovered_worktrees.append(real)

        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            if has_qa_gate_signature(line):
                qa_gate_signals.append(line[:300])
            continue

        ev_type = str(event.get("type") or "")
        if ev_type == "thread.started" and event.get("thread_id"):
            session_id = event["thread_id"]
        elif ev_type == "turn.completed" and isinstance(event.get("usage"), dict):
            usage = event["usage"]
        elif ev_type == "error":
            msg = event.get("message") or json.dumps(event, ensure_ascii=False)
            errors.append(msg)
            if has_qa_gate_signature(msg):
                qa_gate_signals.append(msg[:300])
        elif ev_type.startswith("hook") or ev_type in ("system", "system_message", "turn.blocked"):
            serialized = json.dumps(event, ensure_ascii=False)
            if has_qa_gate_signature(serialized):
                qa_gate_signals.append(serialized[:300])
        elif ev_type == "item.completed":
            item = event.get("item") or {}
            item_type = str(item.get("type") or "")
            if item_type == "error":
                msg = item.get("message") or ""
                if msg and "Under-development features enabled" not in msg:
                    errors.append(msg)
                if has_qa_gate_signature(msg):
                    qa_gate_signals.append(msg[:300])
            elif item_type in ("hook", "system_message"):
                serialized = json.dumps(item, ensure_ascii=False)
                if has_qa_gate_signature(serialized):
                    qa_gate_signals.append(serialized[:300])
            elif item_type == "agent_message" and isinstance(item.get("text"), str):
                agent_messages.append(item["text"])

    return {
        "session_id": session_id,
        "usage": usage,
        "errors": errors,
        "qa_gate_signals": qa_gate_signals,
        "discovered_worktrees": discovered_worktrees,
        "agent_messages": agent_messages,
    }


def inspect_git_changes(repo_dir: Path, patch_file: Path) -> dict:
    status_proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_dir,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    stat_proc = subprocess.run(
        ["git", "diff", "--stat", "HEAD"],
        cwd=repo_dir,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    diff_proc = subprocess.run(
        ["git", "diff", "HEAD"],
        cwd=repo_dir,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    untracked_proc = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=repo_dir,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    status_lines = [ln for ln in status_proc.stdout.splitlines() if ln.strip()]
    untracked = [ln.strip() for ln in untracked_proc.stdout.splitlines() if ln.strip()]

    patch_written = None
    if diff_proc.stdout.strip():
        patch_file.write_text(diff_proc.stdout, encoding="utf-8")
        patch_written = str(patch_file)

    return {
        "repo_dir": str(repo_dir),
        "status_lines": status_lines,
        "diff_stat": stat_proc.stdout.strip(),
        "untracked_files": untracked,
        "patch_file": patch_written,
    }


def git_repo_root(cwd: Path) -> Path | None:
    proc = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return Path(os.path.realpath(proc.stdout.strip()))


def git_has_head(cwd: Path) -> bool:
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def validate_git_diff_base(cwd: Path, diff_base: str) -> str | None:
    if not diff_base or diff_base.startswith("-"):
        return f"Invalid --diff-base value: {diff_base!r} (must be a git ref or range, not a flag)."
    proc = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--numstat", diff_base, "--"],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
        return f"Invalid --diff-base '{diff_base}': {err}"
    return None


GIT_DIFF_CONFIG_ARGS = (
    "-c",
    "core.quotepath=false",
    "-c",
    "diff.mnemonicPrefix=false",
    "-c",
    "diff.noprefix=false",
)

GIT_UNIFIED_DIFF_FLAGS = (
    "--no-ext-diff",
    "--src-prefix=a/",
    "--dst-prefix=b/",
    "--unified=0",
)


def parse_unified_zero_diff(diff_text: str, repo_root: Path) -> dict[str, set[int]]:
    changed_lines: dict[str, set[int]] = {}
    current_real: str | None = None
    in_header = True
    saw_old_file = False

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            in_header = True
            saw_old_file = False
            current_real = None
            continue

        if in_header:
            if line.startswith("--- "):
                saw_old_file = True
                continue
            if saw_old_file and line.startswith("+++ "):
                target = line[4:].rstrip("\t")
                saw_old_file = False
                if target == "/dev/null":
                    current_real = None
                    continue
                if target.startswith("b/"):
                    target = target[2:]
                current_real = os.path.realpath(repo_root / target)
                changed_lines.setdefault(current_real, set())
                continue

        match = DIFF_HUNK_RE.match(line)
        if not match:
            continue

        in_header = False
        saw_old_file = False
        if current_real is None:
            continue
        new_start = int(match.group(1))
        new_count = int(match.group(2)) if match.group(2) is not None else 1
        if new_count == 0:
            # Pure deletion hunk: anchor on neighboring lines so deletion-site findings count as in-diff.
            changed_lines[current_real].add(max(1, new_start))
            changed_lines[current_real].add(new_start + 1)
        else:
            changed_lines[current_real].update(range(new_start, new_start + new_count))

    return changed_lines


def collect_diff_scope(
    cwd: Path,
    diff_base: str | None = None,
    commit: str | None = None,
) -> dict:
    repo_root = git_repo_root(cwd)
    if repo_root is None:
        return {
            "checked": False,
            "source": "not_git_repo",
            "repo_root": None,
            "changed_lines": {},
            "untracked_files": set(),
            "error": None,
        }

    changed_lines: dict[str, set[int]] = {}
    untracked_files: set[str] = set()

    if commit:
        proc = subprocess.run(
            ["git", *GIT_DIFF_CONFIG_ARGS, "show", *GIT_UNIFIED_DIFF_FLAGS, "--format=", commit],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return {
                "checked": False,
                "source": f"commit:{commit}",
                "repo_root": repo_root,
                "changed_lines": {},
                "untracked_files": set(),
                "error": proc.stderr.strip() or f"git show exited with {proc.returncode}",
            }
        changed_lines = parse_unified_zero_diff(proc.stdout, repo_root)
        return {
            "checked": True,
            "source": f"commit:{commit}",
            "repo_root": repo_root,
            "changed_lines": changed_lines,
            "untracked_files": untracked_files,
            "error": None,
        }

    if diff_base:
        proc = subprocess.run(
            ["git", *GIT_DIFF_CONFIG_ARGS, "diff", *GIT_UNIFIED_DIFF_FLAGS, diff_base, "--"],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return {
                "checked": False,
                "source": f"diff_base:{diff_base}",
                "repo_root": repo_root,
                "changed_lines": {},
                "untracked_files": set(),
                "error": proc.stderr.strip() or f"git diff exited with {proc.returncode}",
            }
        changed_lines = parse_unified_zero_diff(proc.stdout, repo_root)
        # Include untracked files only when diff_base targets the working tree (no range operator like ..).
        if ".." not in diff_base:
            untracked_proc = subprocess.run(
                ["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard", "--full-name"],
                cwd=repo_root,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
            for rel in untracked_proc.stdout.splitlines():
                rel = rel.strip()
                if rel:
                    untracked_files.add(os.path.realpath(repo_root / rel))
        return {
            "checked": True,
            "source": f"diff_base:{diff_base}",
            "repo_root": repo_root,
            "changed_lines": changed_lines,
            "untracked_files": untracked_files,
            "error": None,
        }

    if not git_has_uncommitted_changes(repo_root):
        return {
            "checked": False,
            "source": "clean_tree_skipped",
            "repo_root": repo_root,
            "changed_lines": {},
            "untracked_files": set(),
            "error": None,
        }

    if git_has_head(repo_root):
        proc = subprocess.run(
            ["git", *GIT_DIFF_CONFIG_ARGS, "diff", *GIT_UNIFIED_DIFF_FLAGS, "HEAD", "--"],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            changed_lines = parse_unified_zero_diff(proc.stdout, repo_root)
    else:
        for extra in (["--cached"], []):
            proc = subprocess.run(
                ["git", *GIT_DIFF_CONFIG_ARGS, "diff", *GIT_UNIFIED_DIFF_FLAGS, *extra, "--"],
                cwd=repo_root,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
            if proc.returncode == 0:
                parsed = parse_unified_zero_diff(proc.stdout, repo_root)
                for k, v in parsed.items():
                    changed_lines.setdefault(k, set()).update(v)

    untracked_proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard", "--full-name"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    for rel in untracked_proc.stdout.splitlines():
        rel = rel.strip()
        if rel:
            untracked_files.add(os.path.realpath(repo_root / rel))

    return {
        "checked": True,
        "source": "uncommitted_vs_HEAD",
        "repo_root": repo_root,
        "changed_lines": changed_lines,
        "untracked_files": untracked_files,
        "error": None,
    }


def parse_location(location_str: str) -> dict:
    raw = (location_str or "").strip().strip("`").strip()
    if not raw:
        return {"raw_path": "", "start_line": None, "end_line": None, "has_multiple": False}

    parts = [p.strip().strip("`") for p in re.split(r"[,;]", raw) if p.strip()]
    primary = parts[0] if parts else raw
    has_multiple = len(parts) > 1

    for pattern, kind in (
        (LOC_LINE_RANGE_RE, "range"),
        (LOC_LINE_COL_RE, "col"),
        (LOC_LINE_ONLY_RE, "single"),
        (LOC_HASH_LINE_RE, "hash"),
    ):
        match = pattern.match(primary)
        if not match:
            continue
        raw_path = match.group("path").strip()
        start_line = int(match.group("start"))
        end_line = start_line
        if kind in ("range", "hash") and match.groupdict().get("end"):
            end_line = int(match.group("end"))
        return {
            "raw_path": raw_path,
            "start_line": start_line,
            "end_line": end_line,
            "has_multiple": has_multiple,
        }

    return {"raw_path": primary, "start_line": None, "end_line": None, "has_multiple": has_multiple}


def _is_within_dir(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def verify_finding_location(location_str: str, cwd: Path, repo_root: Path | None) -> dict:
    parsed = parse_location(location_str)
    raw_path = parsed["raw_path"]
    start_line = parsed["start_line"]
    end_line = parsed["end_line"]

    if not raw_path:
        return {
            "location_status": "file_not_found",
            "resolved_path": None,
            "real_path": None,
            "start_line": None,
            "end_line": None,
            "total_lines": None,
            "code_excerpt": None,
            "flags": ["LOCATION_FILE_NOT_FOUND"],
        }

    real_cwd = Path(os.path.realpath(cwd))
    real_repo = Path(os.path.realpath(repo_root)) if repo_root else None
    allowed_roots = [r for r in (real_cwd, real_repo) if r is not None]

    candidates: list[Path] = []
    p = Path(raw_path)
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.append(real_cwd / p)
        if real_repo is not None and real_repo != real_cwd:
            candidates.append(real_repo / p)

    chosen: Path | None = None
    outside_found = False
    for cand in candidates:
        real_cand = Path(os.path.realpath(cand))
        if real_cand.is_file():
            if any(_is_within_dir(real_cand, root) for root in allowed_roots):
                chosen = real_cand
                break
            outside_found = True

    if chosen is None:
        if outside_found:
            return {
                "location_status": "outside_workspace",
                "resolved_path": raw_path,
                "real_path": None,
                "start_line": start_line,
                "end_line": end_line,
                "total_lines": None,
                "code_excerpt": None,
                "flags": ["LOCATION_OUTSIDE_CWD"],
            }
        return {
            "location_status": "file_not_found",
            "resolved_path": None,
            "real_path": None,
            "start_line": start_line,
            "end_line": end_line,
            "total_lines": None,
            "code_excerpt": None,
            "flags": ["LOCATION_FILE_NOT_FOUND"],
        }

    try:
        display_path = str(chosen.relative_to(real_repo or real_cwd))
    except ValueError:
        display_path = str(chosen)

    try:
        head_bytes = chosen.read_bytes()[:4096]
    except OSError:
        return {
            "location_status": "unreadable_file",
            "resolved_path": display_path,
            "real_path": str(chosen),
            "start_line": start_line,
            "end_line": end_line,
            "total_lines": None,
            "code_excerpt": None,
            "flags": ["LOCATION_FILE_NOT_FOUND"],
        }

    if b"\x00" in head_bytes:
        return {
            "location_status": "binary_file",
            "resolved_path": display_path,
            "real_path": str(chosen),
            "start_line": start_line,
            "end_line": end_line,
            "total_lines": None,
            "code_excerpt": None,
            "flags": [],
        }

    lines = chosen.read_text(encoding="utf-8", errors="replace").splitlines()
    total_lines = len(lines)

    if start_line is None:
        return {
            "location_status": "missing_line_number",
            "resolved_path": display_path,
            "real_path": str(chosen),
            "start_line": None,
            "end_line": None,
            "total_lines": total_lines,
            "code_excerpt": None,
            "flags": ["LOCATION_MISSING_LINE"],
        }

    eff_end = end_line if end_line is not None else start_line
    if start_line < 1 or start_line > total_lines or eff_end < start_line or eff_end > total_lines:
        return {
            "location_status": "line_out_of_range",
            "resolved_path": display_path,
            "real_path": str(chosen),
            "start_line": start_line,
            "end_line": eff_end,
            "total_lines": total_lines,
            "code_excerpt": None,
            "flags": ["LOCATION_LINE_OUT_OF_RANGE"],
        }

    ctx_start = max(1, start_line - 3)
    ctx_end = min(total_lines, min(eff_end, start_line + 10) + 3)
    excerpt_lines: list[str] = []
    char_budget = 1800
    used_chars = 0
    for ln in range(ctx_start, ctx_end + 1):
        marker = ">" if start_line <= ln <= eff_end else " "
        rendered = f"{marker} {ln:>5} | {lines[ln - 1]}"
        if used_chars + len(rendered) + 1 > char_budget:
            excerpt_lines.append("  ... [excerpt truncated]")
            break
        excerpt_lines.append(rendered)
        used_chars += len(rendered) + 1

    return {
        "location_status": "verified",
        "resolved_path": display_path,
        "real_path": str(chosen),
        "start_line": start_line,
        "end_line": eff_end,
        "total_lines": total_lines,
        "code_excerpt": "\n".join(excerpt_lines),
        "flags": [],
    }


def run_review_pre_audit(
    review_result: dict,
    cwd: Path,
    in_git: bool,
    diff_base: str | None = None,
    commit: str | None = None,
) -> dict:
    diff_info = (
        collect_diff_scope(cwd, diff_base=diff_base, commit=commit)
        if in_git
        else {
            "checked": False,
            "source": "not_git_repo",
            "repo_root": None,
            "changed_lines": {},
            "untracked_files": set(),
            "error": None,
        }
    )

    findings = review_result.get("findings") or []
    unverified_concerns = review_result.get("unverified_concerns") or []
    audited_items: list[dict] = []

    location_invalid_count = 0
    out_of_diff_count = 0
    inference_only_count = 0
    preexisting_count = 0
    high_fp_risk_ids: list[str] = []

    for idx, finding in enumerate(findings, start=1):
        if not isinstance(finding, dict):
            continue
        fid = str(finding.get("id") or f"F{idx}")
        severity = str(finding.get("severity") or "")
        category = str(finding.get("category") or "")
        location = str(finding.get("location") or "")
        introduced = finding.get("introduced_by_change")
        evidence_type = str(finding.get("evidence_type") or "")
        confidence = str(finding.get("confidence") or "")
        assumptions = finding.get("assumptions") if isinstance(finding.get("assumptions"), list) else []
        disproof = str(finding.get("disproof_attempted") or "").strip()
        claim_and_fix = f"{finding.get('claim') or ''}\n{finding.get('suggested_fix') or ''}"

        loc_info = verify_finding_location(location, cwd, diff_info["repo_root"])
        flags = list(loc_info["flags"])

        if loc_info["location_status"] not in ("verified", "binary_file"):
            location_invalid_count += 1

        diff_scope_label = "not_checked"
        if diff_info["checked"] and loc_info["real_path"]:
            real_path = loc_info["real_path"]
            loc_status = loc_info["location_status"]
            if real_path in diff_info["untracked_files"]:
                if loc_status == "verified":
                    diff_scope_label = "in_diff"
                elif loc_status == "line_out_of_range":
                    diff_scope_label = "in_diff_file_line_invalid"
                else:
                    diff_scope_label = "in_diff_file_line_unknown"
            elif real_path not in diff_info["changed_lines"]:
                diff_scope_label = "out_of_diff_file"
                flags.append("OUT_OF_DIFF_SCOPE")
                out_of_diff_count += 1
            elif loc_status == "verified" and loc_info["start_line"] is not None:
                s_ln = loc_info["start_line"]
                e_ln = loc_info["end_line"] or s_ln
                lo = max(1, s_ln - 2)
                hi = e_ln + 2
                file_changed = diff_info["changed_lines"][real_path]
                if any(lo <= ln <= hi for ln in file_changed):
                    diff_scope_label = "in_diff"
                else:
                    diff_scope_label = "out_of_diff_lines"
                    flags.append("OUT_OF_DIFF_SCOPE")
                    out_of_diff_count += 1
            elif loc_status == "line_out_of_range":
                diff_scope_label = "in_diff_file_line_invalid"
            else:
                diff_scope_label = "in_diff_file_line_unknown"

        if introduced is False:
            flags.append("PREEXISTING_CODE")
            preexisting_count += 1
        if evidence_type == "inference":
            flags.append("INFERENCE_ONLY")
            inference_only_count += 1
        if confidence == "low":
            flags.append("LOW_CONFIDENCE")
        if assumptions:
            flags.append("HAS_UNVERIFIED_ASSUMPTIONS")
        if disproof.lower() in WEAK_DISPROOF_VALUES or len(disproof) < 12:
            flags.append("WEAK_DISPROOF_CHECK")
        if NOISE_HINT_PATTERN.search(claim_and_fix):
            flags.append("POTENTIAL_OVERENGINEERING_OR_FALLBACK")

        fp_trigger_flags = {
            "LOCATION_FILE_NOT_FOUND",
            "LOCATION_LINE_OUT_OF_RANGE",
            "LOCATION_OUTSIDE_CWD",
            "OUT_OF_DIFF_SCOPE",
            "PREEXISTING_CODE",
            "INFERENCE_ONLY",
            "LOW_CONFIDENCE",
            "WEAK_DISPROOF_CHECK",
            "POTENTIAL_OVERENGINEERING_OR_FALLBACK",
        }
        if any(f in fp_trigger_flags for f in flags):
            high_fp_risk_ids.append(fid)

        audited_items.append(
            {
                "id": fid,
                "severity": severity,
                "category": category,
                "location": location,
                "resolved_path": loc_info["resolved_path"],
                "location_status": loc_info["location_status"],
                "diff_scope": diff_scope_label,
                "introduced_by_change": introduced,
                "evidence_type": evidence_type,
                "confidence": confidence,
                "assumptions_count": len(assumptions),
                "flags": flags,
                "audit_status": "PENDING_SECOND_REVIEW",
                "code_excerpt": loc_info["code_excerpt"],
            }
        )

    total = len(audited_items)
    if total == 0:
        track = "spot_check_summary"
    elif total <= 4:
        track = "main_agent_falsification"
    else:
        track = "independent_readonly_verifier_subagent"

    return {
        "gate_notice": (
            "ALL findings default to PENDING_SECOND_REVIEW (presumed unverified). "
            "Do NOT edit code or accept any finding until second-stage falsification verifies ground-truth code, "
            "upstream call chains, runtime assumptions, and actual impact."
        ),
        "diff_scope_source": diff_info["source"],
        "diff_scope_error": diff_info["error"],
        "recommended_second_review_track": track,
        "summary": {
            "total_findings": total,
            "unverified_concerns_count": len(unverified_concerns),
            "flagged_findings_count": sum(1 for item in audited_items if item["flags"]),
            "location_invalid_count": location_invalid_count,
            "out_of_diff_count": out_of_diff_count,
            "inference_only_count": inference_only_count,
            "preexisting_count": preexisting_count,
            "high_fp_risk_ids": high_fp_risk_ids,
        },
        "items": audited_items,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run local Codex CLI as a scoped subagent for lzl-codex."
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=("advise", "review", "diagnose", "write", "resume"),
        help="Delegation mode: advise/review/diagnose (read-only), write (workspace-write), or resume.",
    )
    parser.add_argument("--cwd", default=".", help="Target repository or working directory.")
    parser.add_argument(
        "--model",
        "-m",
        default=None,
        help="Codex model slug (defaults to gpt-6.3-astra; optional legacy override e.g. gpt-6.2-sol). Resume inherits from session rollout or requires --model.",
    )
    parser.add_argument(
        "--effort",
        choices=VALID_EFFORTS,
        default=None,
        help="Reasoning effort override (low/medium/high/xhigh/max, plus explicit opt-in ultra/persistent; defaults: medium for write, high for advise/review, xhigh for diagnose).",
    )
    parser.add_argument(
        "--sandbox",
        choices=VALID_SANDBOXES,
        default=None,
        help="Explicit sandbox policy override (only valid with --mode resume; defaults to original session sandbox).",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Task/review brief text. Pass '-' to read from stdin.",
    )
    parser.add_argument("--prompt-file", default=None, help="Read brief text from a file.")
    parser.add_argument(
        "--session-id",
        default=None,
        help="Existing Codex session/thread ID (required for --mode resume).",
    )
    parser.add_argument(
        "--native-review",
        action="store_true",
        help="Use `codex exec review` directly (only valid with --mode review).",
    )
    parser.add_argument("--uncommitted", action="store_true", help="With --native-review: review uncommitted changes.")
    parser.add_argument("--base", default=None, help="With --native-review: review diff against base branch.")
    parser.add_argument("--commit", default=None, help="With --native-review: review a single commit SHA.")
    parser.add_argument("--title", default=None, help="With --native-review: optional commit/review title.")
    parser.add_argument(
        "--diff-base",
        default=None,
        help="Optional Git ref or range (e.g. HEAD, main...HEAD) used by deterministic review pre_audit to flag out-of-diff findings (valid with --mode review without --native-review, or --mode resume).",
    )
    parser.add_argument(
        "--worktree",
        action="store_true",
        help="Force isolated Git worktree (default for --mode write in Git repos).",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Write directly in --cwd without creating a Git worktree (only for --mode write).",
    )
    parser.add_argument(
        "--add-dir",
        action="append",
        default=[],
        help="Additional writable directory (repeatable, --mode write only).",
    )
    parser.add_argument(
        "--image",
        "-i",
        action="append",
        default=[],
        help="Optional image path(s) to attach to the prompt (repeatable; incompatible with --native-review).",
    )
    parser.add_argument("--schema", default=None, help="Custom JSON Schema path for --output-schema.")
    parser.add_argument("--no-schema", action="store_true", help="Disable --output-schema enforcement.")
    parser.add_argument(
        "--ephemeral",
        action="store_true",
        help="Do not persist session history (cannot be combined with --worktree).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=900,
        help="Command timeout in seconds (must be > 0; default: 900).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory for run artifacts (events.jsonl, last_message, summary.json, worktree.patch).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved routing and command without invoking Codex or creating output directories.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    codex_bin = shutil.which("codex")
    if not codex_bin:
        return fail_json(
            "codex CLI not found on PATH. Install/login Codex CLI before invoking lzl-codex.",
            code=127,
        )

    if args.timeout <= 0:
        return fail_json(f"--timeout must be a positive integer, got {args.timeout}.")

    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        return fail_json(f"--cwd does not exist or is not a directory: {cwd}")

    try:
        prompt = read_prompt(args)
    except (OSError, ValueError) as exc:
        return fail_json(str(exc))

    if prompt is not None and not prompt.strip():
        return fail_json("Prompt text is empty or whitespace-only.")

    if args.worktree and args.in_place:
        return fail_json("--worktree and --in-place are mutually exclusive.")

    if args.in_place and args.mode != "write":
        return fail_json("--in-place is only valid with --mode write.")

    if args.add_dir and args.mode != "write":
        return fail_json("--add-dir is only valid with --mode write.")

    if args.sandbox and args.mode != "resume":
        return fail_json("--sandbox override is only valid with --mode resume (other modes enforce sandbox automatically).")

    if args.native_review and args.mode != "review":
        return fail_json("--native-review is only valid with --mode review.")

    if args.diff_base is not None:
        if args.mode not in ("review", "resume"):
            return fail_json("--diff-base is only valid with --mode review or --mode resume.")
        if args.native_review:
            return fail_json("--diff-base cannot be combined with --native-review (use --base or --commit instead).")

    if args.mode == "resume" and not args.session_id:
        return fail_json("--session-id is required for --mode resume.")

    if args.mode != "resume" and args.session_id:
        return fail_json("--session-id is only valid with --mode resume.")

    has_native_flags = any((args.uncommitted, args.base, args.commit, args.title))
    if has_native_flags and (args.mode != "review" or not args.native_review):
        return fail_json("--uncommitted/--base/--commit/--title require --mode review --native-review.")

    if args.native_review and args.image:
        return fail_json("--image cannot be combined with --native-review.")

    has_native_target = any((args.uncommitted, args.base, args.commit))
    if args.native_review and has_native_target and prompt is not None:
        return fail_json(
            "codex-cli forbids combining --uncommitted/--base/--commit with a custom [PROMPT]. "
            "Omit --native-review to run structured read-only review with a custom brief, "
            "or drop the custom prompt when using --native-review."
        )

    if args.native_review and not has_native_target and prompt is None:
        return fail_json(
            "--native-review requires at least one target (--uncommitted, --base, --commit) or custom prompt."
        )

    if not args.native_review and prompt is None:
        return fail_json("A non-empty task/review brief via --prompt or --prompt-file is required.")

    resolved_add_dirs: list[Path] = []
    for extra_dir in args.add_dir:
        p = Path(extra_dir).resolve()
        if not p.is_dir():
            return fail_json(f"--add-dir does not exist or is not a directory: {p}")
        resolved_add_dirs.append(p)

    resolved_images: list[Path] = []
    for img in args.image:
        p = Path(img).resolve()
        if not p.is_file():
            return fail_json(f"--image file does not exist: {p}")
        resolved_images.append(p)

    in_git = is_git_repo(cwd)
    if args.diff_base is not None:
        if not in_git:
            return fail_json("--diff-base requires --cwd to be inside a Git repository.")
        diff_base_err = validate_git_diff_base(cwd, args.diff_base)
        if diff_base_err:
            return fail_json(diff_base_err)

    warnings: list[str] = []
    session_meta = load_session_metadata(args.session_id) if args.mode == "resume" else None

    use_worktree = False
    sandbox: str

    if args.mode in ("advise", "review", "diagnose"):
        sandbox = "read-only"
        use_worktree = bool(args.worktree)
    elif args.mode == "write":
        sandbox = "workspace-write"
        if args.in_place:
            use_worktree = False
        elif in_git:
            use_worktree = True
        else:
            return fail_json(
                f"{cwd} is not a Git repository, so --worktree isolation cannot be created automatically. "
                "Re-run with --in-place if you intentionally want Codex to edit this directory directly."
            )
    else:  # resume
        sandbox = args.sandbox or (session_meta or {}).get("sandbox_type") or "read-only"
        use_worktree = bool(args.worktree)

    if args.mode == "resume":
        model = args.model or (session_meta or {}).get("model")
        if not model:
            return fail_json(
                f"Could not determine original model for session '{args.session_id}' from local rollouts. "
                "Pass --model explicitly (e.g. --model gpt-6.3-astra) so global config is never silently inherited."
            )
        if args.effort:
            effort = args.effort
        elif args.model is None and (session_meta or {}).get("effort") in NON_ULTRA_EFFORTS:
            effort = session_meta["effort"]
        else:
            effort = default_effort_for("resume", model, sandbox=sandbox)
    else:
        model = args.model or DEFAULT_MODEL_BY_MODE[args.mode]
        effort = args.effort or default_effort_for(args.mode, model, sandbox=sandbox)

    if effort == "ultra":
        warnings.append(
            "Explicit effort='ultra' requested: expect 4x-6x higher latency/quota usage and review output closely for over-reasoning."
        )
    elif effort == "persistent":
        if model.lower().startswith(("gpt-6.2", "gpt-6.1", "gpt-6-", "gpt-5")):
            return fail_json(
                f"effort='persistent' is not supported by legacy model '{model}'. Use gpt-6.3-astra."
            )
        warnings.append(
            "Explicit effort='persistent' requested: long-running autonomous mode; ensure deterministic verification checks are specified and pass a larger --timeout (default 900s) if the run needs longer."
        )

    if use_worktree and not in_git:
        return fail_json("--worktree requires --cwd to be inside a Git repository.")

    if use_worktree and args.ephemeral:
        return fail_json("codex-cli does not allow combining --worktree with --ephemeral.")

    if use_worktree and in_git and git_has_uncommitted_changes(cwd):
        warnings.append(
            "Main working tree has uncommitted changes; `--worktree` branches from HEAD and does NOT include uncommitted edits. "
            "Use `--in-place` (without concurrent Main-Agent edits) if Codex must build on uncommitted local changes."
        )

    schema_path: Path | None = None
    if not args.no_schema:
        if args.schema:
            schema_path = Path(args.schema).resolve()
        elif not args.native_review:
            schema_path = DEFAULT_SCHEMA_BY_MODE[args.mode]
        if schema_path is not None and not schema_path.is_file():
            return fail_json(f"Schema file not found: {schema_path}")

    run_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
    out_dir = Path(args.output_dir).resolve() if args.output_dir else (ARTIFACTS_ROOT / run_id)
    last_msg_path = out_dir / ("last_message.json" if schema_path else "last_message.txt")
    events_path = out_dir / "events.jsonl"
    stderr_path = out_dir / "stderr.log"
    summary_path = out_dir / "summary.json"
    patch_path = out_dir / "worktree.patch"

    cmd: list[str] = [codex_bin, "exec"]
    if args.mode == "resume":
        cmd.append("resume")
    elif args.native_review:
        cmd.append("review")

    cmd.extend(["-m", model])
    cmd.extend(["-c", f'model_reasoning_effort="{effort}"'])

    if args.mode == "resume":
        cmd.extend(["-c", f'sandbox_mode="{sandbox}"'])
    elif not args.native_review:
        cmd.extend(["-s", sandbox])
        cmd.extend(["-C", str(cwd)])

    if use_worktree:
        cmd.append("--worktree")
    if args.ephemeral:
        cmd.append("--ephemeral")
    if not in_git:
        cmd.append("--skip-git-repo-check")

    for extra_dir in resolved_add_dirs:
        cmd.extend(["--add-dir", str(extra_dir)])

    for img in resolved_images:
        cmd.extend(["-i", str(img)])

    if args.native_review:
        if args.uncommitted:
            cmd.append("--uncommitted")
        if args.base:
            cmd.extend(["--base", args.base])
        if args.commit:
            cmd.extend(["--commit", args.commit])
        if args.title:
            cmd.extend(["--title", args.title])

    cmd.append("--json")
    cmd.extend(["-o", str(last_msg_path)])
    if schema_path:
        cmd.extend(["--output-schema", str(schema_path)])

    if args.mode == "resume":
        cmd.append(args.session_id)

    stdin_payload: str | None = None
    if prompt is not None:
        cmd.append("-")
        stdin_payload = prompt

    if args.dry_run:
        preview = {
            "ok": True,
            "dry_run": True,
            "mode": args.mode,
            "cwd": str(cwd),
            "model": model,
            "effort": effort,
            "sandbox": sandbox,
            "use_worktree": use_worktree,
            "diff_base": args.diff_base,
            "inherited_session_cwd": (session_meta or {}).get("cwd") if args.mode == "resume" else None,
            "schema": str(schema_path) if schema_path else None,
            "warnings": warnings,
            "command": cmd,
            "output_dir": str(out_dir),
        }
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    worktrees_before = set(list_git_worktrees(cwd)) if (use_worktree and in_git) else set()
    started = time.monotonic()

    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            input=stdin_payload,
            stdin=subprocess.DEVNULL if stdin_payload is None else None,
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = round(time.monotonic() - started, 2)
        err_payload = {
            "ok": False,
            "mode": args.mode,
            "model": model,
            "effort": effort,
            "sandbox": sandbox,
            "elapsed_sec": elapsed,
            "error": f"Codex subagent timed out after {args.timeout}s.",
            "output_dir": str(out_dir),
            "warnings": warnings,
        }
        if exc.stdout:
            events_path.write_text(
                exc.stdout if isinstance(exc.stdout, str) else exc.stdout.decode("utf-8", "replace"),
                encoding="utf-8",
            )
        if exc.stderr:
            stderr_path.write_text(
                exc.stderr if isinstance(exc.stderr, str) else exc.stderr.decode("utf-8", "replace"),
                encoding="utf-8",
            )
        summary_path.write_text(json.dumps(err_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(err_payload, ensure_ascii=False, indent=2))
        return 124

    elapsed = round(time.monotonic() - started, 2)
    events_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")

    parsed_events = parse_jsonl_events(proc.stdout)
    qa_gate_signals = list(parsed_events["qa_gate_signals"])
    if has_qa_gate_signature(proc.stderr):
        qa_gate_signals.append(proc.stderr.strip()[:300])

    worktree_path: str | None = None
    git_changes: dict | None = None

    if use_worktree and in_git:
        worktrees_after = set(list_git_worktrees(cwd))
        new_worktrees = sorted(worktrees_after - worktrees_before)
        if len(new_worktrees) == 1:
            worktree_path = new_worktrees[0]
        elif len(new_worktrees) > 1:
            matched = [p for p in new_worktrees if p in parsed_events["discovered_worktrees"]]
            worktree_path = matched[0] if len(matched) == 1 else new_worktrees[-1]
            warnings.append(f"Multiple new worktrees detected concurrently: {new_worktrees}")
        elif parsed_events["discovered_worktrees"]:
            worktree_path = parsed_events["discovered_worktrees"][0]
    elif args.mode == "resume":
        meta_cwd = (session_meta or {}).get("cwd")
        if meta_cwd and Path(meta_cwd).is_dir():
            real_meta = os.path.realpath(meta_cwd)
            if real_meta != os.path.realpath(str(cwd)):
                worktree_path = real_meta
        elif parsed_events["discovered_worktrees"]:
            cand = parsed_events["discovered_worktrees"][0]
            if Path(cand).is_dir():
                worktree_path = cand

    if worktree_path and Path(worktree_path).is_dir() and is_git_repo(Path(worktree_path)):
        if sandbox == "workspace-write" or use_worktree:
            git_changes = inspect_git_changes(Path(worktree_path), patch_path)
    elif sandbox == "workspace-write" and in_git:
        git_changes = inspect_git_changes(cwd, patch_path)

    raw_output = ""
    if last_msg_path.is_file():
        raw_output = last_msg_path.read_text(encoding="utf-8").strip()
    if not raw_output and parsed_events["agent_messages"]:
        raw_output = parsed_events["agent_messages"][-1].strip()

    structured_result = None
    parse_error = None
    if schema_path and raw_output:
        try:
            structured_result = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            parse_error = f"Expected JSON matching {schema_path.name} but failed to parse: {exc}"

    ok = proc.returncode == 0 and bool(raw_output) and parse_error is None
    error_reason = None
    if not ok:
        parts = []
        if proc.returncode != 0:
            parts.append(f"codex exited with code {proc.returncode}")
        if parse_error:
            parts.append(parse_error)
        if not raw_output:
            parts.append("codex produced no final assistant message")
        if parsed_events["errors"]:
            parts.append("events: " + "; ".join(parsed_events["errors"][:3]))
        if proc.stderr.strip():
            parts.append("stderr: " + proc.stderr.strip()[:500])
        error_reason = " | ".join(parts)
        if model.startswith("gpt-6.3") and any(
            kw in error_reason.lower()
            for kw in ("model", "not found", "unsupported", "unknown", "invalid")
        ):
            warnings.append(
                "Model 'gpt-6.3-astra' may not be available in the local Codex CLI cache yet; run 'codex update' and check '/model'."
            )

    pre_audit = None
    if ok and isinstance(structured_result, dict) and isinstance(structured_result.get("findings"), list):
        pre_audit = run_review_pre_audit(
            structured_result,
            cwd=cwd,
            in_git=in_git,
            diff_base=args.diff_base,
            commit=args.commit,
        )
        if pre_audit.get("diff_scope_error"):
            warnings.append(f"pre_audit diff scope error: {pre_audit['diff_scope_error']}")

    envelope = {
        "ok": ok,
        "exit_code": proc.returncode,
        "mode": args.mode,
        "cwd": str(cwd),
        "model": model,
        "effort": effort,
        "sandbox": sandbox,
        "elapsed_sec": elapsed,
        "session_id": parsed_events["session_id"] or args.session_id,
        "usage": parsed_events["usage"],
        "worktree_path": worktree_path,
        "git_changes": git_changes,
        "qa_gate_triggered": bool(qa_gate_signals),
        "qa_gate_signals": qa_gate_signals[:5],
        "warnings": warnings,
        "error": error_reason,
        "artifacts": {
            "output_dir": str(out_dir),
            "last_message": str(last_msg_path) if last_msg_path.is_file() else None,
            "events_jsonl": str(events_path),
            "stderr_log": str(stderr_path),
            "summary_json": str(summary_path),
        },
        "pre_audit": pre_audit,
        "result": structured_result if structured_result is not None else raw_output,
    }

    summary_path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(envelope, ensure_ascii=False, indent=2))
    return 0 if ok else (proc.returncode if proc.returncode != 0 else 1)


if __name__ == "__main__":
    sys.exit(main())
