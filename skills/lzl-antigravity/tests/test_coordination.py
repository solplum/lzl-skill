"""Offline regression tests for native session control. No tmux or agy required."""
import argparse
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import coordination as native


class NativeTests(unittest.TestCase):
    def test_worker_outlives_parent_turn(self):
        view = native.indicators("● Agent(investigator) · Gemini Neon  Working\n"
                                 "? for shortcuts · 1 subagent · /agents")
        self.assertEqual(view["view"], "active")
        self.assertEqual(view["visible_subagents"], 1)
        self.assertEqual(view["member_models_visible"], ["Neon"])

    def test_board_and_interview_are_distinct(self):
        view = native.indicators("Swarm board · 8 posts\nRoster · 5 members, all on Gemini Neon (High)")
        self.assertEqual(view["view"], "board")
        interview = native.indicators("● Agent(teamwork: Coordinator) · Gemini Example  Waiting\n"
                                      "Question 1/1: Choose scope\n1 needs you")
        self.assertEqual(interview["view"], "needs_input")
        self.assertEqual(interview["outside_selection"], ["Example"])
        self.assertEqual(native.indicators("unrecognized screen")["view"], "unknown")

    def test_interactive_permissions(self):
        for write in (False, True):
            args = argparse.Namespace(cwd=Path.cwd(), model="carbon", effort="high", write=write)
            cmd = native.launch_options(args)
            self.assertIn("--sandbox", cmd)
            self.assertIn("gemini-4-carbon-high", cmd)
            self.assertNotIn("--disable-slash-commands", cmd)
            deny = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["deny"]
            self.assertEqual("write_file(*)" in deny, not write)
            self.assertEqual("command(*)" in deny, not write)

    def test_no_repeat_or_automatic_trust(self):
        for state in ("pending", "editing", "sent"):
            with self.subTest(state=state), patch.object(native, "inspect", return_value={"submission": state, "requested_model": "gemini-4-neon-high"}), \
                    patch.object(native, "snapshot", return_value="Do you trust the contents of this project?"), \
                    patch.object(native, "terminal") as call:
                with self.assertRaises(ValueError):
                    native.submit("boost-example", "Inspect the fixture")
                call.assert_not_called()

    def test_does_not_select_similarly_named_skill(self):
        with patch.object(native, "inspect", return_value={"submission": "pending", "requested_model": "gemini-4-neon-high"}), \
                patch.object(native, "wait_for", return_value="Antigravity CLI"), \
                patch.object(native, "snapshot", return_value="> /boost\n> /other-boost   alias\ntab Complete"), \
                patch.object(native.time, "sleep"), patch.object(native, "terminal") as call:
            with self.assertRaisesRegex(ValueError, "not available"):
                native.submit("boost-example", "Inspect the fixture")
            self.assertFalse(any("Enter" in c.args or "Tab" in c.args for c in call.call_args_list))


if __name__ == "__main__":
    unittest.main()
