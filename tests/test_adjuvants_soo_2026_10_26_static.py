"""Static proofs for the 2026-10-29 revision (SOO of 26 Oct 2026; bypass removed). Mechanical reference queries only."""
import re
import sys
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from plc_helper.analysis import build_references
from plc_helper.backends.extracted import load

PROJECT = Path(__file__).resolve().parents[1] / "Projects" / "Adjuvants (1100102682)"
CURRENT = PROJECT / "current"
LOGIC = CURRENT / "Adjuvants_current_logic.md"
PHYSICAL = re.compile(r"^(local:|x\d\d\w+_(m|fyo|rly|kc|hrn|vfd)\b|x01alk0[34]_pf525:o)", re.I)


@unittest.skipUnless(LOGIC.is_file(), "Promoted source unavailable")
class Soo20261026StaticProofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = load(PROJECT)
        build_references(cls.project)
        cls.text = {(r.key.split("/")[-1], n.number): n.text.replace(" ", "") for r in cls.project.routines.values() for n in r.rungs}
        cls.writers = defaultdict(list)
        cls.readers = defaultdict(list)
        for ref in cls.project.references:
            entry = (ref.location.routine, ref.location.rung, ref.instruction)
            (cls.writers if ref.role == "write" else cls.readers)[ref.path.lower()].append(entry)

    def sites(self, path):
        return sorted({(r, n, i) for r, n, i in self.writers.get(path.lower(), [])})

    # ------------------------------------------------------------------ bypass removal
    def test_bypass_is_gone_from_every_artifact(self):
        for name in ("Adjuvants_current.L5X", "Adjuvants_current_logic.md", "Adjuvants_current_tags.csv", "Adjuvants_current_datatypes.md", "Adjuvants_current_index.md"):
            body = (CURRENT / name).read_text(encoding="utf-8-sig")
            for word in ("BYPASS.", "BYPASS_XFR", "SPG_BYPASS_CONTROL", "SIM_HMI_BYPASS_BAG_PB", '"BYPASS"'):
                self.assertNotIn(word, body, (name, word))
        self.assertFalse([k for k in self.project.routines if k.endswith("/BYPASS_XFR")])

    def test_main_routine_scan_order(self):
        main = next(r for r in self.project.routines.values() if r.container == "Program:MainProgram" and r.name == "MainRoutine")
        jsr = [n.text.replace(" ", "") for n in main.rungs]
        self.assertEqual(jsr[:5], ["JSR(aa_SIM_TEST_PRE,0)JSR(DUAL_MODE_CONTROL,0);", "[XIO(DUAL_ACTIVE)JSR(LAST_BAG,0),XIC(DUAL_ACTIVE)JSR(DUAL_PRE,0)];", "JSR(UTILITY,0);", "[XIO(DUAL_ACTIVE)JSR(BLENDER_XFR,0),XIC(DUAL_ACTIVE)JSR(DUAL_DISPATCH,0)];", "JSR(SPG_BLP_XFR,0);"])

    def test_campaign_status_bits_have_one_writer_per_exclusive_mode(self):
        expected = {"CONVEY_LANE1_CALL": ("BLENDER_XFR", 162), "CONVEY_LANE2_CALL": ("BLENDER_XFR", 163), "OP_PAUSED": ("BLENDER_XFR", 164)}
        for dual_rung, (tag, (routine, rung)) in enumerate(expected.items(),27):
            self.assertEqual(self.sites(tag), [(routine, rung, "OTE"), ("DUAL_DISPATCH", dual_rung, "OTE")], tag)
            self.assertEqual(self.text[(routine, rung)].count("["), 0, f"{tag} should be a plain campaign rung")
        for tag in ("SCH01_EMPTY", "SCH02_EMPTY", "CAMPAIGN_HOPPERS_EMPTY"):
            sites = self.sites(tag)
            self.assertEqual(len(sites), 1, tag)
            self.assertEqual(sites[0][0], "UTILITY", tag)

    def test_physical_owners_unchanged(self):
        for tag, count in (("SPG_BLP_XFR.Enabled", 1), ("X01BLP01_M.MO", 1), ("X01FAN01_M.MO", 1)):
            self.assertEqual(len([s for s in self.sites(tag) if s[2] == "OTE"]), count, tag)
        self.assertEqual({r for r, _, _ in self.sites("SPG_BLP_XFR.STATES")}, {"SPG_BLP_XFR"})

    # ------------------------------------------------------------------ LAST_BAG boundary
    def test_last_bag_routine_writes_only_its_own_tag_and_the_final_bag_release(self):
        written = {p for p, sites in self.writers.items() if any(r == "LAST_BAG" for r, _, _ in sites)}
        allowed = re.compile(r"^(last_bag\.|blender_xfr\.bbu0[12]_bag_active$)")
        self.assertEqual(sorted(p for p in written if not allowed.match(p)), [])
        for path in ("blender_xfr.bbu01_bag_active", "blender_xfr.bbu02_bag_active"):
            self.assertEqual({i for r, _, i in self.writers[path] if r == "LAST_BAG"}, {"OTU"}, path)
        self.assertFalse([p for p in written if PHYSICAL.match(p)])

    def test_last_bag_phase_has_one_owner(self):
        self.assertEqual({r for r, _, _ in self.sites("LAST_BAG.Phase")}, {"LAST_BAG"})
        for tag in ("LAST_BAG.Transferred", "LAST_BAG.Remaining", "LAST_BAG.Target", "LAST_BAG.Complete", "LAST_BAG.Release", "LAST_BAG.Fill_Permitted"):
            self.assertEqual({r for r, _, _ in self.sites(tag)}, {"LAST_BAG"}, tag)
        hmi_written = {p for p, sites in self.writers.items() if p.startswith("last_bag.") and any(r != "LAST_BAG" for r, _, _ in sites)}
        self.assertEqual(hmi_written, {"last_bag.max_qty_sp", "last_bag.cutoff_sp", "last_bag.settle_time_sp", "last_bag.tolerance_sp"})  # SIM baseline loader only
        self.assertEqual({r for p in hmi_written for r, _, _ in self.writers[p]}, {"SIM_TEST_SETUP"})

    def test_final_credit_reads_the_campaign_accounting_once(self):
        credit = [t for (r, _), t in self.text.items() if r == "LAST_BAG" and "ADD(LAST_BAG.Transferred" in t]
        self.assertEqual(len(credit), 1)
        self.assertIn("XIC(BLENDER_XFR.TRANS.7)", credit[0])
        self.assertIn("SCH01_DELIVERED_DELTA_WT", credit[0])

    # ------------------------------------------------------------------ SOO section 1 rules
    def test_start_requires_assigned_hoppers_empty(self):
        self.assertIn("XIC(CAMPAIGN_HOPPERS_EMPTY)OTE(BLENDER_XFR.TRANS.1)", self.text[("BLENDER_XFR", 8)])
        self.assertNotIn("BBU_BAGS_REQUESTED", self.text[("BLENDER_XFR", 4)])

    def test_convey_ends_at_empty_hopper_weight(self):
        rung = self.text[("UTILITY", 21)]
        self.assertIn("LE(BLENDER_XFR.SCH01_WEIGHT,X01SCH01_LDC01.EMPTYALM.SP)", rung)
        self.assertIn("LE(BLENDER_XFR.SCH02_WEIGHT,X01SCH02_LDC01.EMPTYALM.SP)", rung)

    def test_bbu_convey_release_is_bag_empty_or_last_bag_only(self):
        for hopper in ("SCH01", "SCH02"):
            for routine, rung, instr in self.writers[f"blender_xfr.{hopper.lower()}_transfer_ready"]:
                if instr != "OTL" or routine != "BLENDER_XFR":
                    continue
                text = self.text[(routine, rung)]
                why = (f"Bag_Empty" in text and "BAG_ACTIVE" in text) or "LAST_BAG.Release" in text or "BGD_COMPLETE_EVENT" in text \
                    or "TRANS.7" in text or "LAST_BAG.Requested" in text
                self.assertTrue(why, (hopper, rung, text))
                if "LS_LSH.High_TMR.DN" in text:
                    self.assertIn("XIC(BLENDER_XFR.BAG_DUMP_SELECTED)[XIC(X01SCH02_LS_LSH.High_TMR.DN),XIC(BGD_TRANSFER_PENDING)]XIO(BLENDER_XFR.SCH02_BGD_REFILL)", text, (hopper, rung))
        for rung in (45, 49):
            self.assertNotIn("TRANSFER_READY", self.text[("BLENDER_XFR", rung)])

    def test_bag_budget_no_longer_drives_the_campaign(self):
        # Only the legacy autonomous SIM_TEST bag-change helpers (SIM_ENABLED, no SIM_PLANT session) still read the old budget.
        readers = {(r, n) for r, n, _ in self.readers["blender_xfr.bbu_bags_unassigned"] if r == "BLENDER_XFR" and "XIC(SIM_ENABLED)" not in self.text[(r, n)]}
        self.assertEqual(readers, set())
        self.assertIn("XIC(LAST_BAG.Complete)", self.text[("BLENDER_XFR", 85)])

    def test_pause_during_convey_purges_instead_of_forcing_idle(self):
        self.assertIn("XIO(SPG_BLP_XFR.STATES.4)XIO(SPG_BLP_XFR.STATES.5)OTL(SPG_BLP_XFR.Paused)", self.text[("BLENDER_XFR", 11)])

    def test_incomplete_convey_keeps_the_turn(self):
        self.assertIn("XIC(BLENDER_XFR.SCH01_TRANSFER_READY)MOVE(1,BLENDER_XFR.NEXT_HOPPER)", self.text[("BLENDER_XFR", 130)])
        self.assertIn("XIC(BLENDER_XFR.SCH02_TRANSFER_READY)MOVE(2,BLENDER_XFR.NEXT_HOPPER)", self.text[("BLENDER_XFR", 131)])


if __name__ == "__main__":
    unittest.main()
