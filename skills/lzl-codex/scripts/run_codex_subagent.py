#!/usr/bin/env python3
"""Deterministic wrapper for delegating scoped tasks to local Codex CLI (`lzl-codex`).

Key guarantees:
- Always passes explicit `-m` and `-c model_reasoning_effort=...` (never silently inherits global `ultra`).
- Enforces sandbox policy by task mode: `review`/`diagnose` -> `read-only`, `write` -> `workspace-write`,
  `resume` -> inherits original session sandbox (or explicit `--sandbox`) and passes `-c sandbox_mode=...`.
- Isolates Git write tasks in `--worktree` by default unless `--in-place` is explicitly requested.
- Captures session_id, token usage, structured output, worktree diff/patch, and hook/error signals cleanly.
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

VALID_EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra")
NON_ULTRA_EFFORTS = ("low", "medium", "high", "xhigh", "max")
VALID_SANDBOXES = ("read-only", "workspace-write")

DEFAULT_MODEL_BY_MODE = {
    "review": "gpt-6.2-astra",
    "diagnose": "gpt-6.2-astra",
    "write": "gpt-6.2-sol",
    "resume": None,
}

DEFAULT_SCHEMA_BY_MODE = {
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


def fail_json(message: str, code: int = 2) -> int:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False, indent=2))
    return code


def default_effort_for_model(model: str | None) -> str:
    """High-quality defaults ('效果拉满') without accidentally inheriting global `ultra`."""
    if model and "astra" in model.lower():
        return "xhigh"
    return "high"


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run local Codex CLI as a scoped subagent for lzl-codex."
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=("review", "diagnose", "write", "resume"),
        help="Delegation mode: review/diagnose (read-only), write (workspace-write), or resume.",
    )
    parser.add_argument("--cwd", default=".", help="Target repository or working directory.")
    parser.add_argument(
        "--model",
        "-m",
        default=None,
        help="Codex model slug (e.g. gpt-6.2-astra, gpt-6.2-sol). Defaults by mode; resume inherits from session rollout or requires --model.",
    )
    parser.add_argument(
        "--effort",
        choices=VALID_EFFORTS,
        default=None,
        help="Reasoning effort override (defaults: xhigh for astra, high for sol).",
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
    warnings: list[str] = []
    session_meta = load_session_metadata(args.session_id) if args.mode == "resume" else None

    if args.mode == "resume":
        model = args.model or (session_meta or {}).get("model")
        if not model:
            return fail_json(
                f"Could not determine original model for session '{args.session_id}' from local rollouts. "
                "Pass --model explicitly (e.g. --model gpt-6.2-astra or --model gpt-6.2-sol) so global config is never silently inherited."
            )
        if args.effort:
            effort = args.effort
        elif args.model is None and (session_meta or {}).get("effort") in NON_ULTRA_EFFORTS:
            effort = session_meta["effort"]
        else:
            effort = default_effort_for_model(model)
    else:
        model = args.model or DEFAULT_MODEL_BY_MODE[args.mode]
        effort = args.effort or default_effort_for_model(model)

    if effort == "ultra":
        warnings.append(
            "Explicit effort='ultra' requested: expect 4x-6x higher latency/quota usage and review output closely for over-reasoning."
        )

    use_worktree = False
    sandbox: str

    if args.mode in ("review", "diagnose"):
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
        "result": structured_result if structured_result is not None else raw_output,
    }

    summary_path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(envelope, ensure_ascii=False, indent=2))
    return 0 if ok else (proc.returncode if proc.returncode != 0 else 1)


if __name__ == "__main__":
    sys.exit(main())
