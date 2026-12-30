"""Offline checks. No account, network access or model calls required."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agy_cli
import run_antigravity_subagent as runner
import workspace


class RunnerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.source = self.root / "example.py"
        self.source.write_text("value = 1\n", encoding="utf-8")
        workspace.git(self.root, "init", "-q")
        workspace.git(self.root, "add", "example.py")
        workspace.git(self.root, "-c", "user.name=Example", "-c", "user.email=demo@example.org",
                      "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")

    def prepare(self, *flags):
        argv = ["runner", "--cwd", str(self.root), "--prompt", "inspect", *flags]
        with patch.object(sys, "argv", argv):
            return runner.prepare(runner.arguments())

    def execute(self, flags, invoke):
        plan, diff = self.prepare(*flags)
        with patch.object(shutil, "which", return_value="agy"), \
                patch.object(tempfile, "tempdir", str(self.base)), patch.object(agy_cli, "run", invoke):
            return runner.execute(plan, diff, "inspect", 15, False)

    def test_models_and_permissions(self):
        self.assertEqual(agy_cli.route("review", None, None), "gemini-4-neon-high")
        self.assertEqual(agy_cli.route("diagnose", None, None), "gemini-4-carbon-high")
        self.assertEqual(agy_cli.route("write", "helium", None), "gemini-helium-high")
        with self.assertRaises(ValueError):
            agy_cli.route("review", "carbon", "xhigh")
        cmd = agy_cli.command("review", "gemini-4-neon-high", 30)
        deny = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"]
        self.assertTrue({"command(*)", "write_file(*)", "mcp(*)"} <= set(deny))
        with self.assertRaises(ValueError):
            agy_cli.command("write", "gemini-helium-high", 30, permit_check="npm test && echo extra")

    def test_helium_floor_and_extra_high(self):
        for level in ("low", "medium"):
            with self.subTest(level=level), self.assertRaisesRegex(ValueError, "high, xhigh"):
                self.prepare("--mode", "review", "--model", "helium", "--effort", level)
        for model, expected in (("helium", "gemini-helium-xhigh"), ("neon", "gemini-4-neon-xhigh")):
            plan, _ = self.prepare("--mode", "review", "--model", model, "--effort", "xhigh")
            self.assertEqual(plan["model"], expected)

    def test_refuse_legacy_low_effort_resume(self):
        (self.base / "inputs").mkdir()
        receipt = self.base / "summary.json"
        receipt.write_text(json.dumps({"mode": "review", "model": "gemini-helium-medium",
                            "conversation_id": "example", "ok": True, "cwd": str(self.root),
                            "directory": str(self.base / "inputs")}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unsupported original model"):
            self.prepare("--mode", "resume", "--resume-from", str(receipt))

    def test_paths_and_modified_working_tree(self):
        self.source.write_text("value = 2\n", encoding="utf-8")
        for name in ("../outside", str(self.source), ".git/config"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.prepare("--mode", "review", "--file", name)
        with self.assertRaisesRegex(ValueError, "Uncommitted"):
            self.prepare("--mode", "write", "--allow", "example.py")
        plan, diff = self.prepare("--mode", "review", "--file", "example.py", "--diff")
        self.assertIn(b"+value = 2", diff)
        self.assertEqual(plan["files"], ["example.py", "changes.diff"])

    def test_approval_requires_evidence(self):
        with self.assertRaisesRegex(ValueError, "evidence"):
            runner.check_result("review", {"verdict": "approve", "verified_checks": [],
                                            "findings": [], "missing_context": []})
        with self.assertRaisesRegex(ValueError, "blocked"):
            runner.check_result("review", {"verdict": "blocked"})

    def test_diff_stays_inside_selected_directory(self):
        subdir = self.root / "component"
        subdir.mkdir()
        (subdir / "local.py").write_text("public = 1\n", encoding="utf-8")
        workspace.git(subdir, "add", "local.py")
        self.source.write_text("unrelated = 2\n", encoding="utf-8")
        _, diff = workspace.read_inputs(subdir, [], True, None)
        self.assertIn(b"b/local.py", diff)
        self.assertNotIn(b"unrelated", diff)
        self.assertNotIn(b"example.py", diff)

    def test_exit_code_comes_from_command_status(self):
        path = self.base / "events.jsonl"
        model = "gemini-helium-high"
        events = [
            {"event": "init", "init": {"model": model}},
            {"event": "step_update", "step_update": {"tool_name": "run_command", "state": "DONE",
                "tool_info": {"parameters": {"CommandLine": "npm test"},
                              "output": "No exit status.\nCommand output:\nCommand exited with code 0."}}},
            {"event": "result", "result": {"status": "SUCCESS", "conversation_id": "example",
                "structured_output": {"summary": "Checked"}}},
        ]
        path.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
        self.assertIsNone(agy_cli.parse_output(path, model, None)["commands"][0]["exit_code"])

    def test_success_envelope_cannot_hide_denial_or_model_mismatch(self):
        path = self.base / "events.jsonl"
        init = {"event": "init", "init": {"model": "gemini-4-neon-high", "permission_mode": "request-review"}}
        result = {"event": "result", "result": {"status": "SUCCESS", "denied_actions": [{"action": "command"}]}}
        path.write_text("\n".join(map(json.dumps, [init, result])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "denied"):
            agy_cli.parse_output(path, "gemini-4-neon-high", None)
        with self.assertRaisesRegex(ValueError, "model"):
            agy_cli.parse_output(path, "gemini-4-carbon-high", None)

    def test_only_named_inputs_and_one_followup(self):
        (self.root / "other.txt").write_text("not supplied", encoding="utf-8")

        def read(cmd, prompt, directory, out, timeout):
            self.assertEqual(list(directory.iterdir()), [directory / "example.py"])
            if out.name == "followup":
                self.assertEqual(cmd[cmd.index("--conversation") + 1], "example-session")
            return {"conversation_id": "example-session", "result": {"verdict": "request_changes",
                    "summary": "Check the value", "findings": [{"location": "example.py:1"}]}}

        report = self.execute(["--mode", "review", "--file", "example.py"], read)
        flags = ["--mode", "resume", "--resume-from", report["summary_file"]]
        followup = self.execute(flags, read)
        self.assertTrue(followup["ok"])
        for turn in (report, followup):
            self.assertEqual(turn["pre_audit"]["items"], [
                {"id": "F1", "location": "example.py:1", "audit_status": "PENDING_SECOND_REVIEW"}
            ])
        with self.assertRaisesRegex(ValueError, "Already resumed"):
            self.prepare(*flags)

    def test_review_keeps_every_finding_pending_even_at_the_same_location(self):
        def read(cmd, prompt, directory, out, timeout):
            return {"result": {"verdict": "needs_discussion", "findings": [
                {"location": "example.py:1", "severity": level} for level in ("high", "low")
            ]}}

        report = self.execute(["--mode", "review", "--file", "example.py"], read)
        self.assertTrue(report["ok"])
        saved = json.loads(Path(report["summary_file"]).read_text())
        items = saved["pre_audit"]["items"]
        self.assertEqual([row["id"] for row in items], ["F1", "F2"])
        self.assertTrue(all(row["audit_status"] == "PENDING_SECOND_REVIEW" for row in items))

    def test_read_change_fails_without_touching_source(self):
        def edit(cmd, prompt, directory, out, timeout):
            (directory / "example.py").write_text("oops", encoding="utf-8")
            return {}

        report = self.execute(["--mode", "review", "--file", "example.py"], edit)
        self.assertFalse(report["ok"])
        self.assertIn("modified", report["error"])
        self.assertEqual(self.source.read_text(), "value = 1\n")

    def test_new_files_in_patch_and_scope_check(self):
        def edit(cmd, prompt, directory, out, timeout):
            (directory / "added.py").write_text("x = 1\n", encoding="utf-8")
            return {"result": {"status": "completed", "summary": "Added file", "blockers": []}}

        for allowed in ("example.py", "added.py"):
            with self.subTest(allowed=allowed):
                report = self.execute(["--mode", "write", "--allow", allowed], edit)
                self.assertEqual(report["ok"], allowed == "added.py")
                self.assertEqual(report["changes"]["changed_files"], ["added.py"])
                self.assertFalse((self.root / "added.py").exists())
                self.assertEqual(workspace.git(Path(report["directory"]), "diff", "--cached"), b"")
                workspace.git(self.root, "apply", "--check", report["changes"]["patch_file"])

    def test_unaudited_test_result_is_rejected(self):
        def edit(cmd, prompt, directory, out, timeout):
            (directory / "example.py").write_text("value = 2\n", encoding="utf-8")
            return {"result": {"status": "completed", "summary": "Passed", "blockers": []}, "commands": []}

        report = self.execute(["--mode", "write", "--allow", "example.py", "--permit-check", "npm test"], edit)
        self.assertFalse(report["ok"])
        self.assertIn("command evidence", report["error"])


if __name__ == "__main__":
    unittest.main()
