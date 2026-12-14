"""Verify HMI route-line visibility tags (X01SCH0n_X01BDR0n_VISIBILITY) across all modes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from adjuvants_scenarios import Bench, CIRCUITS


class LineVisibilityTests(unittest.TestCase):
    def vis(self, b):
        return (
            int(b.g("X01SCH01_X01BDR01_VISIBILITY")),
            int(b.g("X01SCH02_X01BDR01_VISIBILITY")),
            int(b.g("X01SCH01_X01BDR02_VISIBILITY")),
            int(b.g("X01SCH02_X01BDR02_VISIBILITY")),
        )

    def test_single_paired_and_cip_line_visibility(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()

        # Single mode: CONVEY_CONFIG 0..6
        cases = (
            (0, 0, 0, (0, 0, 0, 0)),
            (1, 1, 0, (1, 0, 0, 0)),
            (1, 0, 1, (0, 1, 0, 0)),
            (1, 1, 1, (1, 1, 0, 0)),
            (2, 1, 0, (0, 0, 1, 0)),
            (2, 0, 1, (0, 0, 0, 1)),
            (2, 1, 1, (0, 0, 1, 1)),
        )
        for bdr, s1, s2, expected in cases:
            b.set("BLENDER_XFR.BLENDER_CONFIG", bdr)
            b.set("BLENDER_XFR.SCH01_SELECTED", s1)
            b.set("BLENDER_XFR.SCH02_SELECTED", s2)
            b.scan(2)
            self.assertEqual(self.vis(b), expected, (bdr, s1, s2))

        # Reset single selection before paired/CIP checks
        b.set("BLENDER_XFR.BLENDER_CONFIG", 0)
        b.set("BLENDER_XFR.SCH01_SELECTED", 0)
        b.set("BLENDER_XFR.SCH02_SELECTED", 0)
        b.scan(2)
        self.assertEqual(self.vis(b), (0, 0, 0, 0))

        # Paired mode: SCH01->BDR01 and SCH02->BDR02 visible, cross-routes hidden
        b.press("DUAL_SETUP_PB")
        b.scan(3)
        self.assertTrue(b.g("DUAL_ACTIVE"))
        self.assertEqual(self.vis(b), (1, 0, 0, 1))
        b.press("DUAL_EXIT_PB")
        b.scan(3)
        self.assertFalse(b.g("DUAL_ACTIVE"))
        self.assertEqual(self.vis(b), (0, 0, 0, 0))

        # Wet CIP and Dry CIP line circuits
        for kind in ("wet", "dry"):
            p = "CIP_MODE" if kind == "wet" else "CIP_DRY"
            confirm = "CIP_WET_HOSE_CONFIRM_PB" if kind == "wet" else "CIP_DRY_HOSE_CONFIRM_PB"
            for include, all_c, expected in (
                (("BDR01_Line_Include",), 0, (1, 0, 0, 0)),
                (("BDR02_Line_Include",), 0, (0, 0, 0, 1)),
                ((), 1, (1, 0, 0, 1)),
            ):
                for c in CIRCUITS:
                    b.set(f"{p}.{c}", int(c in include))
                b.set(f"{p}.All_Circuits_Select", all_c)
                b.scan(2)
                b.press(confirm)
                b.scan(2)
                self.assertTrue(b.g(f"{p}.Available"), (kind, include, all_c))
                b.press(f"{p}.Start_PB")
                b.scan(3)
                self.assertTrue(b.g(f"{p}.Enable"))
                self.assertEqual(self.vis(b), expected, (kind, include, all_c))
                b.set(f"{p}.STATES", 1)
                b.set(f"{p}.Enable", 0)
                b.scan(3)

        # Physical switch proof mode (disable SIM so Panel_1_DI maps Local:3:I.Pt05.Data -> X01VLV08_ZS_ZSC.MI)
        b.set("SIM_ENABLED", 0)
        b.set("HOSE_SWITCHES_INSTALLED", 1)
        b.set("Local:3:I.Pt05.Data", 1)
        b.scan(3)
        self.assertEqual(self.vis(b), (0, 0, 1, 0))


if __name__ == "__main__":
    unittest.main()
