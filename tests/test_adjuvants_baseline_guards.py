"""Static regression guards for the Adjuvants baseline (not a substitute for dynamic testing)."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.analysis import build_references
from plc_helper.backends.extracted import load

PROJECT = Path(__file__).resolve().parents[1] / "Projects" / "Adjuvants (1100102682)"
LOGIC = PROJECT / "current" / "Adjuvants_current_logic.md"


@unittest.skipUnless(LOGIC.is_file(), "Promoted source unavailable")
class AdjuvantsBaselineGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = load(PROJECT)
        build_references(cls.project)
        cls.rungs = [(r.key, rung.number, rung.text) for r in cls.project.routines.values() for rung in r.rungs]

    def test_no_temporary_test_tags_in_logic(self):
        pattern = re.compile(r"\b(TEST_DINT|Chris_Test|steve_test\w*|Steve_test\w*|SCH01_DRY_RUN)\b|AFI\(")
        hits = [(k, n) for k, n, t in self.rungs if pattern.search(t)]
        self.assertEqual(hits, [])

    def test_physical_outputs_are_sim_gated(self):
        for key, number, text in self.rungs:
            if re.search(r"OTE\(Local:\d+:O\.", text):
                never_true = "XIC(ab_Spare_DO)XIO(ab_Spare_DO)" in text  # contradictory contacts: spare point, cannot energize
                self.assertTrue(never_true or "XIO(SIM_ENABLED)" in text, (key, number))
            for member in ("Start", "Stop", "FreqCommand", "ClearFaults"):
                if re.search(rf"(OTE|MUL|MOVE)\([^;]*PF525:O\.{member}\b", text):
                    self.assertIn("SIM_ENABLED", text, (key, number, member))

    def test_single_writer_of_physical_outputs(self):
        writers = {}
        for ref in self.project.references:
            if ref.role == "write" and (ref.path.startswith("Local:") and ":O." in ref.path):
                writers.setdefault(ref.path, set()).add((ref.location.routine, ref.location.rung))
        self.assertTrue(writers)
        self.assertEqual([p for p, w in writers.items() if len(w) != 1], [])

    def test_history_index_is_clamped_before_use(self):
        text = "\n".join(t for k, n, t in self.rungs if k.endswith("UTILITY") and n == 29)
        self.assertIn("CAMPAIGN_HIST_VIEW_INDX", text)

    def test_spg_timers_have_executing_instruction(self):
        writers = {}
        for ref in self.project.references:
            m = re.fullmatch(r"SPG_BLP_XFR\.TIMERS\[(\d+)\]\.DN", ref.path)
            if m:
                writers.setdefault(m.group(1), set()).add(ref.role)
        self.assertEqual([i for i, roles in writers.items() if "read" in roles and "write" not in roles], [])


if __name__ == "__main__":
    unittest.main()
