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

    def test_history_depth_is_100_everywhere(self):
        datatypes = (PROJECT / "current" / "Adjuvants_current_datatypes.md").read_text(encoding="utf-8")
        self.assertIn("| CAMPAIGN_HISTORY | SPG_DATA_HIST | 100 |", datatypes)
        by_rung = {(k.split("/")[-1], n): t for k, n, t in self.rungs}
        self.assertIn("GT(BLENDER_XFR.CAMPAIGN_INDEX,99)", by_rung[("BLENDER_XFR", 134)])
        self.assertIn("CAMPAIGN_HISTORY[99]", by_rung[("BLENDER_XFR", 135)])
        self.assertIn("GE(BLENDER_XFR.CAMPAIGN_INDEX,100)", by_rung[("BLENDER_XFR", 136)])
        self.assertIn("GT(CAMPAIGN_HIST_VIEW_INDX,99)", by_rung[("UTILITY", 29)])
        self.assertIn("MOVE(99,CAMPAIGN_HIST_VIEW_INDX)", by_rung[("UTILITY", 32)])
        self.assertEqual(by_rung[("UTILITY", 33)].count(",99)"), 2)
        self.assertIn("ADD(SIM_TEST.History_Index_Delta,100,", by_rung[("SIM_TEST_RUNNER", 10)])
        for text in by_rung.values():
            self.assertNotRegex(text, r"CAMPAIGN_HISTORY\[(29|30)\]")

    def test_history_array_has_100_decorated_and_l5k_elements(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(PROJECT / "current" / "Adjuvants_current.L5X").getroot()
        tag = next(t for t in root.iter("Tag") if t.get("Name") == "BLENDER_XFR")
        array = next(a for a in tag.iter("ArrayMember") if a.get("Name") == "CAMPAIGN_HISTORY")
        self.assertEqual((array.get("Dimensions"), len(array.findall("Element"))), ("100", 100))
        l5k = next(d for d in tag.findall("Data") if d.get("Format") == "L5K").text
        self.assertEqual(l5k.count("[[0,0,0,0,0,0,0],"), 100)


if __name__ == "__main__":
    unittest.main()
