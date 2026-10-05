"""Stop Point 3 static proofs for Direct Discharge Bypass (mechanical reference queries, not dynamic tests)."""
import re
import sys
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.analysis import build_references
from plc_helper.backends.extracted import load

PROJECT = Path(__file__).resolve().parents[1] / "Projects" / "Adjuvants (1100102682)"
LOGIC = PROJECT / "current" / "Adjuvants_current_logic.md"

# Tags that define counted-campaign accounting, history and scheduling ownership.
ACCOUNTING = re.compile(
    r"^(BLENDER_XFR\.(BBU_BAGS_\w+|BGD_LOADS_\w+|SCH0[12]_CONVEY_COUNT|CAMPAIGN_\w+|SCH0[12]_CAMPAIGN_WT|BGD_CAMPAIGN_WT|SCH0[12]_(PRE|POST)CONVEY_WT|SCH0[12]_DELIVERED_DELTA_WT|"
    r"STATES|TRANS|ACTIVE_CONVEY_HOPPER|NEXT_HOPPER|LAST_CONVEY_HOPPER|ACCOUNT_DONE|ACTIVE_REFILL_SOURCE|ABORT_\w+|ENABLED|BBU0[12]_\w+)|BLENDER_XFR_HISTORY_\w+|CAMPAIGN_HISTORY.*)",
    re.I)
PHYSICAL = re.compile(r"^(Local:|X\d\d\w+_(M|FYO|RLY|KC|HRN|VFD)\b|X01ALK0[34]_PF525:O)")


@unittest.skipUnless(LOGIC.is_file(), "Promoted source unavailable")
class BypassStaticProofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = load(PROJECT)
        build_references(cls.project)
        cls.text = {(r.key.split("/")[-1], n.number): n.text for r in cls.project.routines.values() for n in r.rungs}
        cls.writers = defaultdict(list)
        cls.readers = defaultdict(list)
        for ref in cls.project.references:
            entry = (ref.location.routine, ref.location.rung, ref.instruction)
            (cls.writers if ref.role == "write" else cls.readers)[ref.path.lower()].append(entry)

    def written_by(self, routine):
        out = set()
        for path, sites in self.writers.items():
            if any(r == routine for r, _, _ in sites):
                out.add(path)
        return out

    def test_bypass_routine_writes_only_bypass_intent(self):
        allowed = re.compile(r"^(bypass\.|operation_mode$|spg_blp_xfr\.paused$)")
        offenders = sorted(p for p in self.written_by("BYPASS_XFR") if not allowed.match(p))
        self.assertEqual(offenders, [])

    def test_bypass_routine_never_writes_accounting_history_or_hardware(self):
        for path in self.written_by("BYPASS_XFR"):
            self.assertIsNone(ACCOUNTING.match(path), path)
            self.assertIsNone(PHYSICAL.match(path), path)

    def test_no_bypass_tag_is_written_outside_bypass_routine(self):
        # Only the SIM baseline loader may write bypass tags, and only the three HMI-owned setpoints.
        outside = [(p, s) for p, sites in self.writers.items() if p.startswith("bypass.") for s in sites if s[0] != "BYPASS_XFR"]
        self.assertEqual({(p, s[0]) for p, s in outside},
                         {("bypass.line_clear_weight_sp", "SIM_TEST_SETUP"), ("bypass.high_resume_weight_sp", "SIM_TEST_SETUP"), ("bypass.line_clear_timeout_sp", "SIM_TEST_SETUP")})

    def test_bypass_reaches_campaign_tags_only_through_reads_and_documented_consumers(self):
        # Every non-BYPASS_XFR reader of bypass tags is one of the audited consumer routines.
        audited = {"BYPASS_XFR", "UTILITY", "BLENDER_XFR", "SPG_BLP_XFR", "SPG_CIP", "Valves", "X01SCH04",
                   "SIM_HMI_SESSION", "SIM_TEST_PLANT", "SIM_TEST_IO_OVERRIDE", "SIM_TEST_SETUP"}
        seen = {s[0] for p, sites in self.readers.items() if p.startswith("bypass.") for s in sites}
        self.assertLessEqual(seen, audited, seen - audited)

    def test_mutual_exclusion_terms_present(self):
        grant = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and t.endswith("OTL(BYPASS.Mode_Granted);") and "Mode_Selected" in t)
        self.assertIn("XIC(BLENDER_XFR.STATES.0)", grant)
        for needed in ("XIO(BLENDER_XFR.ENABLED)", "XIO(CIP_MODE.Enable)", "XIO(CIP_DRY.Enable)", "XIO(SPG_BLP_XFR.Enabled)", "XIO(CIP_BDR01_VESSEL_OPEN)"):
            self.assertIn(needed, grant)
        self.assertTrue(self.text[("BLENDER_XFR", 4)].startswith("XIO(BYPASS.Mode_Granted)"))
        for rung in (2, 40):
            self.assertTrue(self.text[("SPG_CIP", rung)].startswith("XIO(BYPASS.Mode_Granted)"), rung)
        for rung in (22, 23, 51, 52):
            self.assertIn("XIO(BYPASS.Mode_Granted) OTL(CIP_BDR0", self.text[("SPG_CIP", rung)])
        self.assertIn("XIC(BYPASS.Mode_Granted)", self.text[("UTILITY", 28)])
        for rung in range(13, 20):
            self.assertTrue(self.text[("UTILITY", rung)].startswith("XIO(BYPASS.Mode_Granted)"), rung)

    def test_single_writer_of_shared_convey_resources(self):
        def sites(tag):
            return sorted({(r, n) for r, n, _ in self.writers.get(tag.lower(), [])})

        self.assertEqual({r for r, _ in sites("SPG_BLP_XFR.Enabled")}, {"BLENDER_XFR"})
        self.assertEqual(len(sites("SPG_BLP_XFR.Enabled")), 1)
        self.assertEqual({r for r, _ in sites("X01BLP01_M.MO")}, {"X01BLP01"})
        self.assertEqual({r for r, _ in sites("X01FAN01_M.MO")}, {"X01FAN01"})
        self.assertEqual({r for r, _ in sites("SPG_BLP_XFR.STATES")}, {"SPG_BLP_XFR"})
        for tag in ("CONVEY_LANE1_CALL", "CONVEY_LANE2_CALL", "OP_PAUSED", "BLENDER_XFR.SCH01_REFILL", "BLENDER_XFR.SCH02_REFILL", "aa_CALL_signal"):
            self.assertEqual(len(sites(tag)), 1, tag)

    def test_both_convey_airlocks_cannot_be_commanded_by_bypass(self):
        # Lane 1 and lane 2 are disjoint route codes; Source_Hopper never reaches a device rung directly.
        self.assertFalse([s for s in self.readers.get("bypass.source_hopper", []) if s[0] != "BYPASS_XFR"])
        rung = self.text[("BLENDER_XFR", 162)] + self.text[("BLENDER_XFR", 163)]
        self.assertIn("EQ(BYPASS.Route_Config,1)", rung)
        self.assertIn("EQ(BYPASS.Route_Config,2)", rung)
        lane1 = self.text[("BLENDER_XFR", 162)]
        self.assertNotIn("Route_Config,2", lane1)
        self.assertNotIn("Route_Config,5", lane1)

    def test_feed_path_properties(self):
        feed = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and t.endswith("OTE(BYPASS.Feed_Cmd);"))
        self.assertIn("EQ(BYPASS.Phase,2)", feed)
        permission = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and t.endswith("OTE(BYPASS.Feed_Permission);"))
        for needed in ("XIC(BYPASS.Downstream_Air_Established)", "XIO(BYPASS.End_Pending)", "XIO(BYPASS.Abort_Pending)", "XIC(X02FAN01_MCY.High_TMR.DN)"):
            self.assertIn(needed, permission)
        # Feed_Cmd consumers outside the bypass routine: refill OTEs, no-weight handling, and (Phase 4) the SIM plant.
        consumers = {(r, n) for r, n, _ in self.readers["bypass.feed_cmd"] if r != "BYPASS_XFR"}
        self.assertEqual({c for c in consumers if not c[0].startswith("SIM_")}, {("BLENDER_XFR", 82), ("BLENDER_XFR", 83), ("SPG_BLP_XFR", 29), ("SPG_BLP_XFR", 41)})

    def test_high_level_hold_never_touches_convey_owner(self):
        sites = self.readers["bypass.high_level_feed_hold"] + self.writers["bypass.high_level_feed_hold"]
        self.assertTrue(sites)
        self.assertEqual({r for r, _, _ in sites}, {"BYPASS_XFR"})
        for output in ("Convey_Call", "Convey_Enable", "Downstream_Air_Established"):
            text = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and t.endswith(f"OTE(BYPASS.{output});"))
            self.assertNotIn("High_Level_Feed_Hold", text, output)

    def test_end_drops_feed_before_purge(self):
        t34 = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and "MOVE(4,BYPASS.Phase)" in t and "Line_Clear" in t)
        self.assertIn("EQ(BYPASS.Phase_Scan,3)", t34)
        call = next(t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and t.endswith("OTE(BYPASS.Convey_Call);"))
        self.assertNotIn("EQ(BYPASS.Phase,4)", call)

    def test_abort_reentry_cannot_restart_feed(self):
        moves_to_2 = [t for (r, n), t in self.text.items() if r == "BYPASS_XFR" and "MOVE(2,BYPASS.Phase)" in t]
        self.assertEqual(len(moves_to_2), 1)
        self.assertIn("EQ(BYPASS.Phase_Scan,1)", moves_to_2[0])


if __name__ == "__main__":
    unittest.main()
