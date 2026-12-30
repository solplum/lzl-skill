"""Offline checks for Swarm routing and native board evidence."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import coordination
import swarm


class SwarmTests(unittest.TestCase):
    def setUp(self):
        self.plan = swarm.assignments("gemini-4-neon-high", [])

    def test_native_instructions_and_effort_overrides(self):
        plan = swarm.assignments("gemini-4-carbon-high", ["routine=low", "complex=xhigh"])
        self.assertEqual(plan["monitor"], "gemini-helium-medium")
        self.assertEqual(plan["coordinator"], "gemini-4-carbon-high")
        brief = swarm.instruction("Check totals", plan)
        for model in ("gemini-helium-low", "gemini-4-neon-xhigh", "gemini-4-carbon-high", "gemini-helium-medium"):
            self.assertIn(model, brief)
        self.assertTrue(brief.endswith("Check totals"))

    def test_invalid_assignments_fail(self):
        for flags in (["verifier=xhigh"], ["routine=high", "routine=low"], ["unknown=high"], ["complex=max"]):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                swarm.assignments("gemini-4-neon-high", flags)

    def test_mixed_roster_is_the_only_source_of_assignments(self):
        board = """Swarm board "Import checks" · 3 posts
Roster · 4 members, 1 waiting
  🐝 coordinator  Gemini Neon (High)      ● working
  🐝 routine      Gemini Helium (Medium)  ○ waiting
  🐝 complex-a    Gemini Neon (High)      ● working
  🐝 verifier     Gemini Carbon (High)    ● working
Posts · 3 total
  🐝 verifier     Gemini Neon (High)      ○ waiting"""
        rows = swarm.roster(board, self.plan)
        self.assertEqual(set(rows), {"coordinator", "routine", "complex-a", "verifier"})
        self.assertTrue(all(row["check"] == "match" for row in rows.values()))
        self.assertEqual(coordination.indicators(board, rows)["member_models_visible"], ["Carbon", "Helium", "Neon"])
        self.assertEqual(swarm.roster("Read " + board, self.plan), {})

    def test_shared_model_and_missing_evidence(self):
        board = """Swarm board "Checks"
Roster · 3 members, all on Gemini Neon (High)
  🐝 coordinator  ● working
  🐝 verifier     ○ waiting
  🐝 other        ○ waiting"""
        rows = swarm.roster(board, self.plan)
        self.assertEqual(rows["coordinator"]["check"], "match")
        self.assertEqual(rows["verifier"]["check"], "mismatch")
        self.assertEqual(rows["other"]["check"], "unverified")
        self.assertNotIn("routine", rows)
        partial = board.replace(", all on Gemini Neon (High)", "")
        self.assertEqual(swarm.roster(partial, self.plan)["verifier"]["check"], "unverified")

    def test_boost_and_teamwork_keep_the_original_task(self):
        for mode in ("boost", "teamwork", "swarm"):
            session = {"submission": "pending", "swarm_requested": self.plan}
            with self.subTest(mode=mode), patch.object(coordination, "inspect", return_value=session), \
                    patch.object(coordination, "wait_for", return_value="Antigravity CLI"), \
                    patch.object(coordination, "snapshot", return_value=f"> /{mode}   Native command · tab Complete"), \
                    patch.object(coordination.time, "sleep"), patch.object(coordination, "terminal") as term:
                coordination.submit(mode + "-example", "Check totals")
                texts = [c.kwargs["text"] for c in term.call_args_list if "load-buffer" in c.args]
                expected = swarm.instruction("Check totals", self.plan) if mode == "swarm" else "Check totals"
                self.assertEqual(texts, [" " + expected])


if __name__ == "__main__":
    unittest.main()
