#!/usr/bin/env python3
"""Start and inspect one native Antigravity collaboration in its own tmux server."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time

import agy_cli
import swarm

MODES = ("boost", "swarm", "teamwork")
PANE = "native:0.0"


def terminal(run: str, *args: str, text: str | None = None) -> str:
    proc = subprocess.run(["tmux", "-L", "lzl-" + run, "-f", "/dev/null", *args],
                          input=text, capture_output=True, text=True, timeout=8)
    if proc.returncode:
        raise ValueError(proc.stderr.strip() or "Cannot reach the native session")
    return proc.stdout


def snapshot(run: str, history: int = 0) -> str:
    start = ["-S", "-" + str(history)] if history else []
    return terminal(run, "capture-pane", "-p", "-t", PANE, *start).strip()


def indicators(view: str, observed: dict | None = None) -> dict:
    # An idle composer can coexist with active workers. Do not infer task success.
    footer = view.splitlines()[-1] if view else ""
    count = re.search(r"(\d+) subagents? · /agents", footer)
    members = set(re.findall(r"Agent\(.+?\) · Gemini ([\w-]+)", view))
    members.update(re.findall(r"Roster · .*?all on Gemini ([\w-]+)", view))
    members.update(row["model"] for row in (observed or {}).values() if row["model"])
    if "needs you" in footer or "Do you trust the contents" in view or re.search(r"(?m)^Question \d+/\d+:", view):
        state = "needs_input"
    elif "Swarm board " in view and "Roster · " in view:
        state = "board"
    elif count or "esc to cancel" in footer:
        state = "active"
    elif "? for shortcuts" in footer:
        state = "prompt"
    else:
        state = "unknown"
    return {"view": state, "visible_subagents": int(count[1]) if count else None,
            "member_models_visible": sorted(members),
            "outside_selection": sorted(m for m in members if m.lower() not in agy_cli.MODELS)}


def inspect(run: str, history: int = 0) -> dict:
    state, model, plan = terminal(run, "display-message", "-p", "-t", PANE,
                                 "#{@submission}|#{@requested_model}|#{@swarm_roles}").strip().split("|")
    view = snapshot(run)
    data = snapshot(run, history) if history else view
    extra = {}
    if run.startswith("swarm-"):
        roles = json.loads(plan) if plan else {}
        extra = {"swarm_requested": roles, "swarm_observed": swarm.roster(view, roles)}
    return {"run": run, "mode": run.split("-")[0], "submission": state, **extra,
            "requested_model": model or None, **indicators(view, extra.get("swarm_observed")),
            "screen": re.sub(r"[^\s@]+@[^\s@]+\.[^\s@]+", "[account]", data)}


def wait_for(run: str, predicate, seconds: float) -> str:
    deadline = time.monotonic() + seconds
    while True:
        view = snapshot(run)
        if predicate(view):
            return view
        if time.monotonic() >= deadline:
            raise ValueError("Expected native CLI screen not found. Inspect the session before proceeding.")
        time.sleep(0.15)


def task(value: str) -> str:
    brief = value if value != "-" else sys.stdin.read()
    brief = " ".join(brief.split())
    if not brief or len(brief) > 1200 or not brief.isprintable():
        raise ValueError("Supply 1 to 1200 printable characters. Put long instructions in the workspace.")
    return brief


def submit(run: str, brief: str) -> None:
    session = inspect(run)
    if session["submission"] != "pending":
        raise ValueError("This session already attempted submission. Inspect it instead of sending twice.")
    saved = [session["requested_model"], *session.get("swarm_requested", {}).values()]
    if any(model not in agy_cli.SUPPORTED.values() for model in saved):
        raise ValueError("Saved model or effort is no longer allowed. Start a new session.")
    # The prompt appears before sign-in finishes and the native command list loads.
    view = wait_for(run, lambda s: "Do you trust" in s or (
        "? for shortcuts" in s and re.search(r"Gemini (Neon|Carbon|Helium) \(", s)), 20)
    if "Do you trust" in view or "Antigravity CLI" not in view:
        raise ValueError("Workspace or login needs attention. Attach first, then submit when ready.")
    native = "/" + run.split("-")[0]
    if native == "/swarm":
        if not session["swarm_requested"]:
            raise ValueError("Missing Swarm role assignments. Inspect the original session.")
        brief = swarm.instruction(brief, session["swarm_requested"])
    # Require native command completion before typing the task. Never submit as plain chat.
    terminal(run, "set-option", "-t", "native", "@submission", "editing")
    # An open completion list can stay stale as account features load. Reopen it
    # only while the editor still contains our unsent command.
    for delay in (0.4, 1, 2, 3, 5):
        time.sleep(delay)
        terminal(run, "send-keys", "-t", PANE, "-l", native)
        time.sleep(0.55)
        view = snapshot(run)
        if re.search(r"(?m)^> " + native + r" {2,}\S", view) and "tab Complete" in view:
            break
        if not re.search(r"(?m)^> " + native + r"(?: board)? *$", view):
            raise ValueError("Unexpected command editor. Inspect the native session.")
        terminal(run, "send-keys", "-t", PANE, "Escape")
        time.sleep(0.2)
        terminal(run, "send-keys", "-t", PANE, "C-u")
    else:
        raise ValueError(f"Native {native} not available. Check the CLI, plan and workspace.")
    terminal(run, "send-keys", "-t", PANE, "Tab")
    wait_for(run, lambda s: "tab Complete" not in s and "> " + native in s, 4)
    terminal(run, "load-buffer", "-", text=" " + brief)
    terminal(run, "paste-buffer", "-d", "-p", "-t", PANE)
    expected = "".join((native + brief).split())

    def ready(screen: str) -> bool:
        return ">" + expected in "".join(screen.split()) and "tab Complete" not in screen

    wait_for(run, ready, 5)
    terminal(run, "send-keys", "-t", PANE, "Enter")
    terminal(run, "set-option", "-t", "native", "@submission", "sent")
    time.sleep(0.6)


def launch_options(args: argparse.Namespace) -> list[str]:
    root = args.cwd.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("--cwd must be a directory")
    model = agy_cli.route("review", args.model, args.effort)
    deny = ["mcp(*)", "read_url(*)", "execute_url(*)", "download_url(*)"]
    if not args.write:
        deny += ["write_file(*)", "command(*)"]
    return ["new-session", "-d", "-x", "142", "-y", "48", "-s", "native", "-c", str(root),
            "--", "agy", "--no-server", "--sandbox", "--model", model, "--settings",
            json.dumps({"permissions": {"deny": deny}})]


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("start")
    start.add_argument("--mode", required=True, choices=MODES)
    start.add_argument("--cwd", required=True, type=Path)
    start.add_argument("--model", required=True, choices=agy_cli.MODELS)
    start.add_argument("--effort", choices=agy_cli.EFFORTS)
    start.add_argument("--role-effort", action="append", default=[], metavar="ROLE=LEVEL",
                       help="Swarm only. Override effort for routine, complex, verifier or monitor.")
    start.add_argument("--write", action="store_true", help="Permit normal interactive workspace edits and commands")
    start.add_argument("--dry-run", action="store_true")
    start.add_argument("--prompt", required=True, help="One task or '-' to read from stdin")
    for action in ("status", "submit", "board", "attach", "stop"):
        p = sub.add_parser(action)
        p.add_argument("--run", required=True)
        if action == "submit":
            p.add_argument("--prompt", required=True)
        if action == "status":
            p.add_argument("--history", type=int, default=0, help="Extra scrollback lines (0-500)")
    return parser.parse_args()


def main() -> int:
    args = arguments()
    run = None
    try:
        if args.action == "start":
            brief = task(args.prompt)
            cmd = launch_options(args)
            model = cmd[cmd.index("--model") + 1]
            if args.role_effort and args.mode != "swarm":
                raise ValueError("--role-effort is only available in Swarm")
            roles = swarm.assignments(model, args.role_effort) if args.mode == "swarm" else None
            if args.dry_run:
                preview = {"dry_run": True, "native": "/" + args.mode, "tmux_args": cmd}
                if roles:
                    preview["swarm_requested"] = roles
                print(json.dumps(preview))
                return 0
            for binary in ("agy", "tmux"):
                if not shutil.which(binary):
                    raise ValueError(f"Missing executable: {binary}")
            run = args.mode + "-" + secrets.token_hex(10)
            terminal(run, *cmd)
            terminal(run, "set-option", "-t", "native", "@requested_model", model)
            if roles:
                terminal(run, "set-option", "-t", "native", "@swarm_roles", json.dumps(roles))
            terminal(run, "set-option", "-t", "native", "@submission", "pending")
            submit(run, brief)
        else:
            if not re.fullmatch(r"(boost|swarm|teamwork)-[a-f0-9]{20}", args.run):
                raise ValueError("Use a run ID from this launcher")
            run = args.run
            if args.action == "submit":
                submit(run, task(args.prompt))
            elif args.action == "board":
                if not run.startswith("swarm-"):
                    raise ValueError("Board is only available in Swarm")
                view = snapshot(run)
                if indicators(view)["view"] == "board":
                    key = "Escape"
                elif "alt+s board" in view:
                    key = "M-s"
                else:
                    raise ValueError("Swarm board not visible in this session yet")
                terminal(run, "send-keys", "-t", PANE, key)
                time.sleep(0.5)
            elif args.action == "attach":
                os.execvp("tmux", ["tmux", "-L", "lzl-" + run, "attach-session", "-t", "native"])
            elif args.action == "stop":
                terminal(run, "kill-session", "-t", "native")
                print(json.dumps({"run": run, "terminal_closed": True}))
                return 0
            elif not 0 <= args.history <= 500:
                raise ValueError("--history must be in 0..500")
        print(json.dumps(inspect(run, getattr(args, "history", 0)), ensure_ascii=False))
        return 0
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        report = {"run": run, "error": str(exc)}
        if run:
            try:
                report.update(inspect(run))
            except (ValueError, OSError, subprocess.TimeoutExpired):
                pass
        print(json.dumps(report, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
