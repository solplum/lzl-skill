#!/usr/bin/env python3
"""Run one Antigravity task for a Codex session. Never merge changes automatically."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import agy_cli
import workspace


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=[*agy_cli.DEFAULTS, "resume"], required=True)
    p.add_argument("--model", choices=agy_cli.MODELS)
    p.add_argument("--effort", choices=agy_cli.EFFORTS)
    p.add_argument("--cwd", type=Path, default=Path.cwd())
    prompt = p.add_mutually_exclusive_group(required=True)
    prompt.add_argument("--prompt", help="Task or '-' to read from stdin")
    prompt.add_argument("--prompt-file", type=Path)
    p.add_argument("--file", action="append", default=[], help="Read-only input relative to --cwd, repeatable")
    diff = p.add_mutually_exclusive_group()
    diff.add_argument("--diff", action="store_true", help="Include tracked working changes against HEAD")
    diff.add_argument("--diff-base", help="Include a Git diff, e.g. main...HEAD")
    p.add_argument("--allow", action="append", default=[], help="Allowed output file in write mode, repeatable")
    p.add_argument("--permit-check", help="Explicitly allow a test command prefix in this write session only")
    p.add_argument("--from-head", action="store_true", help="Accept that local changes are absent from a new worktree")
    p.add_argument("--resume-from", type=Path, help="Original, trusted summary.json of this task")
    p.add_argument("--timeout", type=int, default=600, help="Time limit in seconds")
    p.add_argument("--dry-run", action="store_true", help="Validate and show the plan without invoking agy")
    return p.parse_args()


def prepare(args: argparse.Namespace) -> tuple[dict, bytes]:
    root = args.cwd.resolve(strict=True)
    if not root.is_dir() or args.timeout <= 0:
        raise ValueError("Expected a directory and a positive timeout")
    read_flags = args.file or args.diff or args.diff_base is not None
    write_flags = args.allow or args.from_head or args.permit_check is not None
    if args.mode == "resume":
        if not args.resume_from or args.model or args.effort or read_flags or write_flags:
            raise ValueError("Use --resume-from and the original --cwd without model, input or permission overrides")
        return resume_plan(root, args.resume_from), b""
    if args.resume_from:
        raise ValueError("--resume-from requires --mode resume")
    plan = {"mode": args.mode, "cwd": str(root), "model": agy_cli.route(args.mode, args.model, args.effort)}
    if args.mode == "write":
        if read_flags or not args.allow:
            raise ValueError("write requires --allow for each output file and does not accept snapshot flags")
        if args.permit_check is not None:
            if not args.permit_check:
                raise ValueError("Empty --permit-check")
            plan["permit_check"] = args.permit_check
        plan["base"] = workspace.write_base(root, args.from_head)
        plan["files"] = [workspace.relative_file(root, f) for f in args.allow]
        return plan, b""
    if write_flags:
        raise ValueError("--allow, --permit-check and --from-head are for write mode only")
    files, patch = workspace.read_inputs(root, args.file, args.diff, args.diff_base)
    plan["files"] = files + (["changes.diff"] if patch else [])
    return plan, patch


def resume_plan(root: Path, receipt: Path) -> dict:
    receipt = receipt.resolve(strict=True)
    prior = json.loads(receipt.read_text(encoding="utf-8"))
    if not isinstance(prior, dict) or prior.get("resume_from") or prior.get("cwd") != str(root):
        raise ValueError("Wrong workspace or an already resumed task")
    if not prior.get("ok") or not prior.get("conversation_id") or prior.get("mode") not in agy_cli.DEFAULTS:
        raise ValueError("Resume requires the original successful run's summary.json")
    directory = receipt.parent / ("worktree" if prior["mode"] == "write" else "inputs")
    if receipt.name != "summary.json" or str(directory.resolve(strict=True)) != prior.get("directory"):
        raise ValueError("The original task directory is not available")
    if (receipt.parent / "followup").exists():
        raise ValueError("Already resumed once")
    if prior.get("model") not in agy_cli.SUPPORTED.values():
        raise ValueError("Unsupported original model")
    if prior["mode"] == "write":
        if workspace.write_base(directory, True) != prior["base"]:
            raise ValueError("Worktree HEAD changed")
    elif workspace.fingerprints(directory) != prior["inputs"]:
        raise ValueError("Read-only inputs changed")
    plan = {key: prior[key] for key in ("mode", "model", "cwd", "directory", "files", "base", "inputs") if key in prior}
    plan["resume_from"] = str(receipt)
    plan["conversation_id"] = prior["conversation_id"]
    return plan


def review_pre_audit(result: dict) -> dict:
    findings = result.get("findings")
    if not isinstance(findings, list) or not all(isinstance(item, dict) for item in findings):
        raise ValueError("Review requires a list of findings")
    return {
        "gate_notice": (
            "Recheck every finding against the original evidence before editing. Try to disprove the trigger, "
            "confirm actual impact, and record a decision for each item. Only fix authorized, verified issues "
            "whose benefit outweighs cost and regression risk."
        ),
        "items": [
            {"id": f"F{i}", "location": item.get("location"), "audit_status": "PENDING_SECOND_REVIEW"}
            for i, item in enumerate(findings, 1)
        ],
    }


def check_result(mode: str, result: dict) -> None:
    if mode == "review":
        decision = result.get("verdict")
        if decision not in ("approve", "request_changes", "needs_discussion", "blocked"):
            raise ValueError("Unexpected review verdict")
        if decision == "approve" and (result["findings"] or result["missing_context"] or not result["verified_checks"]):
            raise ValueError("Approval lacks evidence or contradicts the recorded checks")
        if decision == "request_changes" and not result["findings"]:
            raise ValueError("Review requested changes without any findings")
    else:
        decision = result.get("status")
        if decision not in ("completed", "blocked", "needs_clarification"):
            raise ValueError("Unexpected task status")
        if decision == "completed" and result["blockers"]:
            raise ValueError("Completion contradicts recorded blockers")
    if decision in ("blocked", "needs_clarification"):
        raise ValueError(f"Antigravity reported {decision}. See result for details.")


def execute(plan: dict, patch: bytes, prompt: str, timeout: int, preview: bool) -> dict:
    mode, model = plan["mode"], plan["model"]
    cmd = agy_cli.command(mode, model, timeout, plan.get("conversation_id"), plan.get("permit_check"))
    if preview:
        return {**plan, "ok": True, "dry_run": True, "command": cmd}
    if not shutil.which("agy"):
        raise ValueError("Antigravity CLI (agy) not found on PATH")
    root = Path(plan["cwd"])
    if plan.get("resume_from"):
        out = Path(plan["resume_from"]).parent / "followup"
        out.mkdir(mode=0o700)
        directory = Path(plan["directory"])
    else:
        out = Path(tempfile.mkdtemp(prefix="lzl-antigravity-")).resolve()
        directory = out / ("worktree" if mode == "write" else "inputs")
    report = {**plan, "directory": str(directory), "summary_file": str(out / "summary.json"), "ok": False}
    try:
        if not plan.get("resume_from"):
            if mode == "write":
                workspace.git(root, "worktree", "add", "--detach", str(directory), plan["base"])
                for name in plan["files"]:
                    workspace.relative_file(directory, name)
            else:
                workspace.snapshot(root, directory, plan["files"][:-1] if patch else plan["files"], patch)
                report["inputs"] = workspace.fingerprints(directory)
        message = agy_cli.instructions(mode, prompt, plan["files"])
        if plan.get("permit_check"):
            message += "\nRun this check exactly as written. Do not run other commands: " + plan["permit_check"]
        try:
            report.update(agy_cli.run(cmd, message, directory, out, timeout))
        finally:
            if mode == "write":
                report["changes"] = workspace.collect_changes(directory, plan["base"], out, plan["files"])
            elif workspace.fingerprints(directory) != report["inputs"]:
                raise ValueError("Read-only inputs were modified")
        if mode == "write":
            diff = report["changes"]
            if diff["outside_scope"] or diff["head_changed"]:
                raise ValueError("Changes outside allowed files or changed HEAD. Do not apply this patch.")
        if mode == "review":
            report["pre_audit"] = review_pre_audit(report["result"])
        check_result(mode, report["result"])
        if mode == "write" and not report["changes"]["changed_files"]:
            raise ValueError("No Git changes were produced")
        if plan.get("permit_check"):
            checks = [c for c in report["commands"] if c["command"] == plan["permit_check"]]
            if not checks or checks[-1]["exit_code"] != 0:
                raise ValueError("Missing successful command evidence for the requested test")
        report["ok"] = True
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        report["error"] = str(exc)
    (out / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    args = arguments()
    try:
        prompt = args.prompt_file.read_text(encoding="utf-8") if args.prompt_file else args.prompt
        if not args.prompt_file and prompt == "-":
            prompt = sys.stdin.read()
        if not prompt.strip():
            raise ValueError("Empty task")
        plan, patch = prepare(args)
        report = execute(plan, patch, prompt, args.timeout, args.dry_run)
    except (OSError, ValueError, KeyError) as exc:
        report = {"ok": False, "error": str(exc)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
