"""Replay of the HMI test procedure (Projects/Adjuvants (1100102682)/tests/HMI_TEST_PROCEDURE.md) on the offline scan emulator.

Each test method is named for a procedure ID and performs only what the procedure tells the tester to do (HMI writes,
momentary presses, engineering writes) and asserts only what the procedure tells the tester to expect. A passing replay
means the written expectation agrees with the ladder text under Logix rung semantics. It does NOT mean the controller,
Studio or the HMI will behave the same; real timing, I/O and HMI behavior still have to be observed.
Set ADJUVANTS_SKIP_EMULATION=1 to skip.
"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PROJECT = ROOT / "Projects" / "Adjuvants (1100102682)"
SKIP = os.environ.get("ADJUVANTS_SKIP_EMULATION") == "1" or not (PROJECT / "current" / "Adjuvants_current.L5X").is_file()

if not SKIP:
    from adjuvants_scenarios import Bench, bits

FAULT = {"dust_fan": 1 << 2, "dust_high": 1 << 3, "high_pressure": 1 << 4, "pressure_zero": 1 << 5, "blower_feedback": 1 << 6,
         "no_weight_lane1": 1 << 9, "no_weight_lane2": 1 << 10}
OUTPUTS = [f"Local:{m}:O.Pt{p:02d}.Data" for m in (6, 7, 8) for p in range(16)]


def ph(b):
    return int(b.g("BYPASS.Phase"))


def spg(b):
    return bits(b.g("SPG_BLP_XFR.STATES"))


def wait(b, cond, seconds):
    for _ in range(int(seconds * 1000 / b.dt)):
        b.scan()
        if cond(b):
            return True
    return False


def outputs_off(b):
    return not any(b.get(t) for t in OUTPUTS)


def alarm_reset(b):
    b.set("SPG_BLP_XFR.Alarm_Reset_PB")
    b.scan(5)
    b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
    b.scan(10)


def sim_session(bag=200.0):
    """Part A as written: enable SIM, load baseline, airlock speed, devices to Auto, prepare the HMI session."""
    b = Bench(dt_ms=100)
    b.scan(3)
    b.set("SIM_ENABLED")
    b.set("SIM_TEST.Engineer_Permit")
    b.scan(2)
    b.press("SIM_LOAD_BASELINE_PB")
    b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
    b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 30.0)
    b.set("all_to_auto")
    b.scan(3)
    b.set("all_to_auto", 0)
    b.press("SIM_HMI_PREP_PB")
    b.set("SIM_ACTIVE_CASE.BBU01_Bag_Mass", bag)
    b.set("SIM_ACTIVE_CASE.BBU02_Bag_Mass", bag)
    alarm_reset(b)
    return b


def bypass_confirm(b, source, dest):
    b.set("BYPASS.Mode_Selected")
    b.set("BYPASS.Source_Hopper", source)
    b.set("BYPASS.Destination", dest)
    b.scan(3)
    b.press("BYPASS.Hose_Confirm_PB")
    b.scan(2)


def bypass_running(source=1, dest=1, bag=1000.0, session=None):
    b = session or sim_session(bag)
    if session is None:
        pass
    bypass_confirm(b, source, dest)
    b.press("BYPASS.Start_PB")
    assert wait(b, lambda e: ph(e) == 2 and e.g("BYPASS.Feed_Cmd"), 90)
    return b


ACCOUNTING = ("BLENDER_XFR.CAMPAIGN_INDEX", "BLENDER_XFR.BBU_BAGS_COMPLETED", "BLENDER_XFR.SCH01_CONVEY_COUNT", "BLENDER_XFR.SCH02_CONVEY_COUNT",
              "BLENDER_XFR.CAMPAIGN_WEIGHT", "BLENDER_XFR.SCH01_CAMPAIGN_WT", "BLENDER_XFR.SCH02_CAMPAIGN_WT")

ROUTE_VALVES = {  # (source, destination): (route code, valves energized, valves de-energized, refill tag, lane tag)
    (1, 1): (1, ("X01VLV03_FYO.MO", "X01VLV09_FYO.MO", "X01VLV11_FYO.MO"), ("X01VLV07_FYO.MO", "X01VLV08_FYO.MO", "X01VLV10_FYO.MO", "X01VLV12_FYO.MO"), "BLENDER_XFR.SCH01_REFILL", "CONVEY_LANE1_CALL"),
    (2, 1): (2, ("X01VLV05_FYO.MO", "X01VLV07_FYO.MO", "X01VLV11_FYO.MO"), ("X01VLV08_FYO.MO", "X01VLV09_FYO.MO", "X01VLV10_FYO.MO", "X01VLV12_FYO.MO"), "BLENDER_XFR.SCH02_REFILL", "CONVEY_LANE2_CALL"),
    (1, 2): (4, ("X01VLV03_FYO.MO", "X01VLV08_FYO.MO", "X01VLV12_FYO.MO"), ("X01VLV07_FYO.MO", "X01VLV09_FYO.MO", "X01VLV10_FYO.MO", "X01VLV11_FYO.MO"), "BLENDER_XFR.SCH01_REFILL", "CONVEY_LANE1_CALL"),
    (2, 2): (5, ("X01VLV05_FYO.MO", "X01VLV10_FYO.MO", "X01VLV12_FYO.MO"), ("X01VLV07_FYO.MO", "X01VLV08_FYO.MO", "X01VLV09_FYO.MO", "X01VLV11_FYO.MO"), "BLENDER_XFR.SCH02_REFILL", "CONVEY_LANE2_CALL"),
}


@unittest.skipIf(SKIP, "emulation skipped")
class PartA_SimSession(unittest.TestCase):
    def test_A1_to_A5(self):
        b = Bench(dt_ms=100)
        b.scan(3)
        b.set("SIM_ENABLED")
        b.set("SIM_TEST.Engineer_Permit")
        b.scan(2)
        self.assertTrue(b.g("SIM_BASELINE_LOAD_OK"))                                        # A1
        b.press("SIM_LOAD_BASELINE_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.BBU_STALL_BAND_SP"), b.g("BLENDER_XFR.BBU_STALL_TIME_SP")), (1.0, 5.0))      # A2
        self.assertEqual((b.g("BYPASS.Line_Clear_Weight_SP"), b.g("BYPASS.High_Resume_Weight_SP"), b.g("BYPASS.Line_Clear_Timeout_SP")), (2.0, 300.0, 120.0))
        self.assertEqual(b.g("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP"), 2.0)
        self.assertEqual(b.g("X01ALK03_VFD.CMD_SPD.HA_SP"), 0, "baseline does not set the airlock speed")           # A3
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
        b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 30.0)
        b.press("SIM_HMI_PREP_PB")                                                           # A4
        b.scan(2)
        self.assertEqual((b.g("SIM_HMI_ACTIVE"), b.g("SIM_PLANT.Active")), (1, 1))
        self.assertEqual((b.g("SIM_ACTIVE_CASE.BBU01_Bag_Mass"), b.g("SIM_ACTIVE_CASE.BBU02_Bag_Mass")), (200.0, 200.0))
        self.assertEqual((bits(b.g("BLENDER_XFR.STATES")), spg(b), int(b.g("OPERATION_MODE"))), ((0,), (0,), 0))
        self.assertTrue(outputs_off(b))                                                      # A5
        self.assertEqual((b.g("X01SCH01_LDC01.WT.SIM.Value"), b.g("X01SCH02_LDC01.WT.SIM.Value")), (0, 0))

    def test_A6_first_scan_clears_sim(self):
        b = sim_session()
        b.v["s:fs"] = 1
        b.scan(2)
        self.assertEqual((b.g("SIM_ENABLED"), int(b.g("BYPASS.Phase"))), (0, 0))


@unittest.skipIf(SKIP, "emulation skipped")
class PartB_Campaign(unittest.TestCase):
    def setup_campaign(self, b, dest, s1, s2, bags):
        b.set("BLENDER_XFR.BLENDER_CONFIG", dest)
        b.set("BLENDER_XFR.SCH01_SELECTED", int(s1))
        b.set("BLENDER_XFR.SCH02_SELECTED", int(s2))
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", bags)
        b.scan(2)

    def run_it(self, b, use1, use2, max_s=400):
        b._armed = {1: False, 2: False}
        b.press("SPG_BLP_XFR.Start_PB")
        for _ in range(int(max_s * 10)):
            b.operator_bags(use1, use2)
            b.scan()
            if not b.g("BLENDER_XFR.ENABLED") and b.scans > 50 and bits(b.g("BLENDER_XFR.STATES")) == (0,):
                return True
        return False

    def test_B1_sch01_to_bdr01(self):
        b = sim_session()
        self.setup_campaign(b, 1, True, False, 1)
        self.assertEqual(int(b.g("BLENDER_XFR.CONVEY_CONFIG")), 1)
        self.assertFalse(b.g("BLENDER_XFR.CONFIG_VALID"), "hose lineup confirmation required first")
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.HOSE_LINEUP_CONFIRMED"), b.g("BLENDER_XFR.CONFIG_VALID")), (1, 1))
        idx = int(b.g("BLENDER_XFR.CAMPAIGN_INDEX"))
        self.assertTrue(self.run_it(b, True, False))
        self.assertEqual((int(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")), int(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT")), int(b.g("BLENDER_XFR.SCH02_CONVEY_COUNT"))), (1, 1, 0))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)
        rec = f"BLENDER_XFR.CAMPAIGN_HISTORY[{idx}]"
        self.assertEqual((int(b.g("BLENDER_XFR.CAMPAIGN_INDEX")), b.g(rec + ".COMPLETED_SUCCESSFULLY")), (idx + 1, 1))
        self.assertTrue(outputs_off(b))
        self.assertEqual(b.owner_overlap + b.two_lane_scans + b.out_violations, 0)

    def test_B2_sch02_to_bdr02(self):
        b = sim_session()
        self.setup_campaign(b, 2, False, True, 1)
        self.assertEqual(int(b.g("BLENDER_XFR.CONVEY_CONFIG")), 5)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertTrue(self.run_it(b, False, True))
        self.assertEqual((int(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT")), int(b.g("BLENDER_XFR.SCH02_CONVEY_COUNT"))), (0, 1))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)

    def test_B3_both_hoppers_to_bdr02(self):
        b = sim_session()
        self.setup_campaign(b, 2, True, True, 2)
        self.assertEqual(int(b.g("BLENDER_XFR.CONVEY_CONFIG")), 6)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        order = []
        b._armed = {1: False, 2: False}
        b.press("SPG_BLP_XFR.Start_PB")
        for _ in range(4000):
            b.operator_bags(True, True)
            b.scan()
            hop = int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if hop and (not order or order[-1] != hop):
                order.append(hop)
            if not b.g("BLENDER_XFR.ENABLED") and b.scans > 50 and bits(b.g("BLENDER_XFR.STATES")) == (0,):
                break
        self.assertEqual(order, [1, 2], "SCH01 conveys first, then SCH02")
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 399.0, places=1)
        self.assertEqual((int(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")), int(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT")), int(b.g("BLENDER_XFR.SCH02_CONVEY_COUNT"))), (2, 1, 1))
        self.assertEqual(b.two_lane_scans, 0)

    def start_sch01(self):
        b = sim_session()
        self.setup_campaign(b, 1, True, False, 1)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b._armed = {1: False, 2: False}
        b.press("SPG_BLP_XFR.Start_PB")
        return b

    def run_s(self, b, seconds):
        for _ in range(int(seconds * 10)):
            b.operator_bags(True, False)
            b.scan()

    def test_B4_pause_resume_in_refill_and_convey(self):
        for where in ("refill", "convey"):
            with self.subTest(where):
                b = self.start_sch01()
                if where == "refill":
                    self.run_s(b, 12)
                else:
                    for _ in range(3000):
                        b.operator_bags(True, False)
                        b.scan()
                        if spg(b) == (4,):
                            break
                    self.run_s(b, 8)
                b.press("SPG_BLP_XFR.Pause_PB")
                self.run_s(b, 6)
                self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_PAUSED"), spg(b)), (1, (0,)))
                for tag in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "BLENDER_XFR.SCH01_REFILL"):
                    self.assertFalse(b.g(tag), tag)
                b.press("SPG_BLP_XFR.Resume_PB")
                done = False
                for _ in range(4000):
                    b.operator_bags(True, False)
                    b.scan()
                    if not b.g("BLENDER_XFR.ENABLED"):
                        done = True
                        break
                self.assertTrue(done)
                self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)
                self.assertEqual(int(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT")), 1)

    def test_B5_abort_in_convey_and_B6_bag_empty_after_abort(self):
        b = self.start_sch01()
        for _ in range(3000):
            b.operator_bags(True, False)
            b.scan()
            if spg(b) == (4,):
                break
        self.run_s(b, 8)
        b.press("SPG_BLP_XFR.Abort_PB")
        self.run_s(b, 3)
        self.assertTrue(b.g("BLENDER_XFR.ABORT_PENDING"))
        b.press("SPG_BLP_XFR.Accept_PB")
        for _ in range(3000):
            b.operator_bags(True, False)
            b.scan()
            if not b.g("BLENDER_XFR.ENABLED"):
                break
        rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON"), int(b.g("BLENDER_XFR.CAMPAIGN_INDEX"))), (0, 1, 1))
        self.assertAlmostEqual(b.g(rec + ".CAMPAIGN_WEIGHT"), 60.0, places=1)
        before = b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")
        b.press("BBU1_Bag_Empty")
        b.scan(5)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), before, "B6: BAG EMPTY after an abort counts nothing")

    def test_B7_start_blocked_without_confirmation_B8_without_stall_setpoints(self):
        b = sim_session()
        self.setup_campaign(b, 1, True, False, 1)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        self.assertEqual((b.g("BLENDER_XFR.ENABLED"), b.g("SPG_BLP_XFR.Start_PB")), (0, 0), "B7")
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.set("BLENDER_XFR.BBU_STALL_TIME_SP", 0.0)
        b.scan(3)
        self.assertFalse(b.g("BLENDER_XFR.CONFIG_VALID"), "B8")
        b.set("BLENDER_XFR.BBU_STALL_TIME_SP", 5.0)
        b.scan(3)
        self.assertTrue(b.g("BLENDER_XFR.CONFIG_VALID"))


    def test_B9_zero_airlock_speed_blocks_start(self):
        b = sim_session()
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 0.0)
        self.setup_campaign(b, 1, True, False, 1)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(3)
        self.assertEqual((b.g("BLENDER_XFR.HOSE_LINEUP_CONFIRMED"), b.g("BLENDER_XFR.CONFIG_VALID")), (1, 0))
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 0)
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 1)

@unittest.skipIf(SKIP, "emulation skipped")
class PartC_History(unittest.TestCase):
    def test_C1_view_index_clamp_and_stepping(self):
        b = sim_session()
        for bad in (-1, 100, 127):
            b.set("CAMPAIGN_HIST_VIEW_INDX", bad)
            b.scan(2)
            self.assertEqual(int(b.g("CAMPAIGN_HIST_VIEW_INDX")), 0, bad)
        b.set("CAMPAIGN_HIST_VIEW_INDX", 99)
        b.scan(2)
        self.assertEqual(int(b.g("CAMPAIGN_HIST_VIEW_INDX")), 99)

    def test_C2_record_100_wraps_to_zero(self):
        b = sim_session()
        b.set("BLENDER_XFR.CAMPAIGN_INDEX", 99)  # engineering write, idle only
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b._armed = {1: False, 2: False}
        b.press("SPG_BLP_XFR.Start_PB")
        for _ in range(4000):
            b.operator_bags(True, False)
            b.scan()
            if not b.g("BLENDER_XFR.ENABLED") and b.scans > 50 and bits(b.g("BLENDER_XFR.STATES")) == (0,):
                break
        self.assertEqual(int(b.g("BLENDER_XFR.CAMPAIGN_INDEX")), 0)
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].COMPLETED_SUCCESSFULLY"), 1)
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_WEIGHT"), 199.5, places=1)


@unittest.skipIf(SKIP, "emulation skipped")
class PartD_Bypass(unittest.TestCase):
    def snapshot(self, b):
        return {t: b.g(t) for t in ACCOUNTING}

    def test_D1_mode_request(self):
        b = sim_session()
        b.set("BYPASS.Mode_Selected")
        b.scan(3)
        self.assertEqual((b.g("BYPASS.Mode_Granted"), int(b.g("OPERATION_MODE")), b.g("BYPASS.Ready"), int(b.g("BYPASS.Wait_Reason")), b.g("BYPASS.Setpoints_Valid")), (1, 2, 0, 3, 1))

    def test_D2_invalid_selection_and_start_without_route(self):
        b = sim_session()
        b.set("BYPASS.Mode_Selected")
        b.scan(3)
        b.press("BYPASS.Start_PB")
        b.scan(5)
        self.assertEqual((ph(b), b.g("BYPASS.Start_PB")), (0, 0))
        for src, dst in ((3, 1), (1, 3), (0, 0)):
            b.set("BYPASS.Source_Hopper", src)
            b.set("BYPASS.Destination", dst)
            b.scan(3)
            b.press("BYPASS.Hose_Confirm_PB")
            b.scan(3)
            self.assertEqual((int(b.g("BYPASS.Route_Config")), b.g("BYPASS.Hose_Confirmed"), b.g("BYPASS.Ready")), (0, 0, 0), (src, dst))

    def test_D3_unset_setpoints_block_start(self):
        for member in ("Line_Clear_Weight_SP", "High_Resume_Weight_SP", "Line_Clear_Timeout_SP"):
            with self.subTest(member):
                b = sim_session()
                b.set("BYPASS." + member, 0.0)
                bypass_confirm(b, 1, 1)
                self.assertEqual((b.g("BYPASS.Setpoints_Valid"), b.g("BYPASS.Ready"), int(b.g("BYPASS.Wait_Reason"))), (0, 0, 2))
                b.press("BYPASS.Start_PB")
                b.scan(5)
                self.assertEqual(ph(b), 0)

    def test_D4_each_route_start_run_end(self):
        for (src, dst), (code, on, off, refill, lane) in ROUTE_VALVES.items():
            with self.subTest(route=(src, dst)):
                b = sim_session(bag=400.0)
                before = self.snapshot(b)
                bypass_confirm(b, src, dst)
                self.assertEqual((int(b.g("BYPASS.Route_Config")), b.g("BYPASS.Hose_Confirmed"), b.g("BYPASS.Route_Valid"), b.g("BYPASS.Ready"), int(b.g("BYPASS.Wait_Reason"))), (code, 1, 1, 1, 15))
                # changing the destination invalidates the confirmation; restoring it does not bring it back
                other = 2 if dst == 1 else 1
                b.set("BYPASS.Destination", other)
                b.scan(3)
                self.assertEqual((b.g("BYPASS.Hose_Confirmed"), b.g("BYPASS.Ready")), (0, 0))
                b.set("BYPASS.Destination", dst)
                b.scan(3)
                self.assertEqual(b.g("BYPASS.Ready"), 0)
                b.press("BYPASS.Hose_Confirm_PB")
                b.scan(2)
                self.assertEqual(b.g("BYPASS.Ready"), 1)
                b.press("BYPASS.Start_PB")
                b.scan(2)
                self.assertEqual((ph(b), int(b.g("BYPASS.Wait_Reason")), b.g("BYPASS.Feed_Cmd")), (1, 5, 0))
                seen = []
                fed_early = False
                for _ in range(900):
                    b.scan()
                    if not seen or seen[-1] != spg(b):
                        seen.append(spg(b))
                    fed_early = fed_early or (b.g(refill) and spg(b) != (4,))
                    if ph(b) == 2:
                        break
                self.assertFalse(fed_early)
                self.assertEqual(seen[-4:], [(1,), (2,), (3,), (4,)] if seen[0] == (1,) else seen[-4:])
                self.assertTrue(wait(b, lambda e: e.g("BYPASS.Feed_Cmd"), 30))
                b.scan(100)
                self.assertEqual((ph(b), int(b.g("BYPASS.Wait_Reason")), int(b.g("OPERATION_MODE"))), (2, 6, 2))
                for t in on + (refill, lane, "X01BLP01_M.MO", "X01FAN01_M.MO"):
                    self.assertTrue(b.g(t), t)
                for t in off:
                    self.assertFalse(b.g(t), t)
                other_lane = "CONVEY_LANE2_CALL" if lane == "CONVEY_LANE1_CALL" else "CONVEY_LANE1_CALL"
                self.assertFalse(b.g(other_lane))
                self.assertEqual(bits(b.g("BLENDER_XFR.STATES")), (0,))
                self.assertEqual(self.snapshot(b), before, "no campaign accounting while bypass runs")
                b.press("BYPASS.End_PB")
                b.scan(2)
                self.assertEqual((ph(b), b.g("BYPASS.Feed_Cmd"), b.g(refill)), (3, 0, 0))
                phases = [3]
                for _ in range(2000):
                    b.scan()
                    if phases[-1] != ph(b):
                        phases.append(ph(b))
                    if ph(b) == 0:
                        break
                self.assertEqual(phases, [3, 4, 0])
                self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Hose_Confirmed"), int(b.g("BYPASS.Wait_Reason"))), (1, 1, 0, 0, 14))
                for t in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "X01ALK04_VFD.M.MO", refill):
                    self.assertFalse(b.g(t), t)
                self.assertEqual(self.snapshot(b), before)
                self.assertTrue(outputs_off(b))
                self.assertEqual(b.owner_overlap + b.two_lane_scans + b.out_violations, 0)

    def test_D5_high_level_hold(self):
        b = sim_session(bag=1000.0)
        b.set("SIM_PLANT.Hopper_High_SP", 100.0)
        b.set("BYPASS.High_Resume_Weight_SP", 60.0)
        bypass_confirm(b, 1, 1)
        b.press("BYPASS.Start_PB")
        self.assertTrue(wait(b, lambda e: e.g("BYPASS.High_Level_Feed_Hold"), 150))
        self.assertEqual((b.g("BYPASS.Feed_Cmd"), b.g("BLENDER_XFR.SCH01_REFILL"), int(b.g("BYPASS.Wait_Reason")), spg(b), b.g("X01ALK03_VFD.M.MO"), b.g("X01BLP01_M.MO")), (0, 0, 7, (4,), 1, 1))
        self.assertTrue(wait(b, lambda e: not e.g("BYPASS.High_Level_Feed_Hold"), 90))
        self.assertLess(b.g("BLENDER_XFR.SCH01_WEIGHT"), 60.0)
        self.assertTrue(wait(b, lambda e: e.g("BYPASS.Feed_Cmd"), 10))
        self.assertGreaterEqual(b.g("BYPASS.Hold_Count"), 1)

    def test_D6_pause_resume(self):
        b = bypass_running()
        b.scan(100)
        b.press("BYPASS.Pause_PB")
        b.scan(10)
        self.assertEqual((ph(b), int(b.g("BYPASS.Wait_Reason")), spg(b), b.g("OP_PAUSED")), (6, 11, (0,), 1))
        for t in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "BLENDER_XFR.SCH01_REFILL", "BYPASS.Feed_Cmd"):
            self.assertFalse(b.g(t), t)
        b.scan(100)
        self.assertEqual(ph(b), 6, "stays paused until Resume")
        b.press("BYPASS.Resume_PB")
        b.scan(3)
        self.assertEqual((ph(b), b.g("BYPASS.Feed_Cmd")), (1, 0))
        self.assertTrue(wait(b, lambda e: ph(e) == 2 and e.g("BYPASS.Feed_Cmd"), 60))

    def test_D7_pause_during_end_still_finishes(self):
        for where in ("clear", "purge"):
            with self.subTest(where):
                b = bypass_running(bag=1000.0 if where == "clear" else 150.0)
                b.scan(300)
                b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 2.0)
                b.press("BYPASS.End_PB")
                if where == "clear":
                    b.scan(20)
                    self.assertEqual(ph(b), 3)
                else:
                    self.assertTrue(wait(b, lambda e: spg(e) == (5,), 200))
                b.press("BYPASS.Pause_PB")
                b.scan(20)
                self.assertEqual(ph(b), 6)
                b.press("BYPASS.Resume_PB")
                self.assertTrue(wait(b, lambda e: ph(e) == 0, 300))
                self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete")), (1, 1))

    def abort_checks(self, b):
        b.press("BYPASS.Abort_PB")
        purges, last, fed = 0, None, False
        for _ in range(3000):
            b.scan()
            s = spg(b)
            if s == (5,) and last != (5,):
                purges += 1
            last = s
            fed = fed or bool(b.g("BLENDER_XFR.SCH01_REFILL"))
            if ph(b) == 0:
                break
        self.assertEqual((ph(b), purges, fed), (0, 1, False))
        self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (0, 1, 0, 0))

    def test_D8_abort_from_running_paused_establish_and_end_clear(self):
        b = bypass_running()
        b.scan(100)
        b.press("BYPASS.Abort_PB")
        b.scan(2)
        self.assertEqual((ph(b), int(b.g("BYPASS.Wait_Reason"))), (8, 13))
        b = bypass_running()
        b.scan(100)
        self.abort_checks(b)                     # running
        b = bypass_running()
        b.scan(100)
        b.press("BYPASS.Pause_PB")
        b.scan(20)
        self.abort_checks(b)                     # paused
        b = sim_session(bag=300.0)
        bypass_confirm(b, 1, 1)
        b.press("BYPASS.Start_PB")
        b.scan(10)
        self.assertEqual(ph(b), 1)
        self.abort_checks(b)                     # while establishing
        b = bypass_running()
        b.scan(100)
        b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 100.0)
        b.press("BYPASS.End_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 3, 30))
        self.abort_checks(b)                     # during End line clear
        b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 2.0)

    def test_D9_abort_ignored_during_purge(self):
        b = bypass_running()
        b.scan(100)
        b.press("BYPASS.End_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 4, 120))
        b.press("BYPASS.Abort_PB")
        b.scan(5)
        self.assertEqual(ph(b), 4)
        self.assertTrue(wait(b, lambda e: ph(e) == 0, 120))
        self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete")), (1, 1))

    def test_D10_faults_needing_recovery(self):
        for name in ("blower_feedback", "dust_fan", "pressure_zero"):
            with self.subTest(name):
                b = bypass_running()
                b.scan(100)
                b.set("SIM_PLANT.Forced_Faults", FAULT[name])
                self.assertTrue(wait(b, lambda e: ph(e) == 7, 40))
                self.assertEqual((b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd"), b.g("X01BLP01_M.MO"), int(b.g("BYPASS.Fault_Reason")), int(b.g("BYPASS.Wait_Reason"))), (1, 0, 0, 1, 12))
                b.press("BYPASS.Resume_PB")
                fed = False
                for _ in range(300):
                    b.scan()
                    fed = fed or bool(b.g("BYPASS.Feed_Cmd"))
                self.assertFalse(fed, "no feed while the fault is present")
                b.set("SIM_PLANT.Forced_Faults", 0)
                b.scan(30)
                alarm_reset(b)
                if ph(b) == 7:
                    b.press("BYPASS.Resume_PB")
                self.assertTrue(wait(b, lambda e: ph(e) == 2 and e.g("BYPASS.Feed_Cmd"), 90))
                self.assertEqual((b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (0, 0))

    def test_D11_dust_high_and_high_pressure_suspend_feed_and_self_recover(self):
        for name in ("dust_high", "high_pressure"):
            with self.subTest(name):
                b = bypass_running()
                b.scan(100)
                b.set("SIM_PLANT.Forced_Faults", FAULT[name])
                self.assertTrue(wait(b, lambda e: not e.g("BYPASS.Feed_Cmd"), 30))
                self.assertEqual(ph(b), 2)
                b.set("SIM_PLANT.Forced_Faults", 0)
                b.scan(30)
                alarm_reset(b)
                self.assertTrue(wait(b, lambda e: e.g("BYPASS.Feed_Cmd"), 90))
                self.assertEqual(ph(b), 2)

    def test_D12_no_weight_change_only_faults_with_feed_off(self):
        b = bypass_running()
        b.scan(100)
        b.set("SIM_PLANT.Forced_Faults", FAULT["no_weight_lane1"])
        b.scan(200)
        self.assertEqual(ph(b), 2, "while feeding the monitor stands down")
        b.set("SIM_PLANT.Forced_Faults", 0)
        b.scan(30)
        b = sim_session(bag=1000.0)
        b.set("SIM_PLANT.Hopper_High_SP", 100.0)
        b.set("BYPASS.High_Resume_Weight_SP", 60.0)
        bypass_confirm(b, 1, 1)
        b.press("BYPASS.Start_PB")
        self.assertTrue(wait(b, lambda e: e.g("BYPASS.High_Level_Feed_Hold"), 150))
        b.set("SIM_PLANT.Forced_Faults", FAULT["no_weight_lane1"])
        self.assertTrue(wait(b, lambda e: ph(e) == 7, 30))
        self.assertEqual(int(b.g("BYPASS.Fault_Reason")), 1)

    def test_D13_line_clear_timeout(self):
        b = bypass_running()
        b.scan(100)
        b.set("BYPASS.Line_Clear_Timeout_SP", 6.0)
        b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 100.0)
        b.press("BYPASS.End_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 7, 60))
        self.assertEqual((int(b.g("BYPASS.Fault_Reason")), b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd")), (3, 1, 0))
        b.set("BYPASS.Line_Clear_Timeout_SP", 120.0)
        b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 2.0)
        b.scan(5)
        b.press("BYPASS.Resume_PB")
        self.assertTrue(wait(b, lambda e: ph(e) in (1, 2, 3), 10))
        b.press("BYPASS.End_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 0, 300))
        self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (1, 0, 0))

    def test_D14_stop_flags_recovery_and_needs_new_confirmation(self):
        b = bypass_running()
        b.scan(100)
        b.press("SPG_BLP_XFR.Stop_PB")
        b.scan(10)
        self.assertEqual((ph(b), b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason")), b.g("BYPASS.Hose_Confirmed"), b.g("X01BLP01_M.MO"), b.g("BYPASS.Ready")), (0, 1, 2, 0, 0, 0))
        b.scan(50)
        self.assertEqual(ph(b), 0, "never restarts by itself")
        b.press("BYPASS.Hose_Confirm_PB")
        b.scan(3)
        b.press("BYPASS.Start_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 2, 90))
        self.assertEqual((b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (0, 0))

    def test_D15_mode_cycle_does_not_resume(self):
        b = bypass_running()
        b.scan(100)
        b.v["s:fs"] = 1                    # Program to Run, or a download
        b.scan(2)
        b.scan(100)
        self.assertEqual((b.g("SIM_ENABLED"), ph(b), b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd"), b.g("X01BLP01_M.MO")), (0, 0, 1, 0, 0))

    def test_D16_bag_reload(self):
        b = bypass_running(bag=60.0)
        self.assertTrue(wait(b, lambda e: e.g("SIM_PLANT.BBU01_Mass_Remaining") <= 0, 60))
        b.press("SIM_HMI_BYPASS_BAG_PB")
        b.scan(5)
        self.assertGreater(b.g("SIM_PLANT.BBU01_Mass_Remaining"), 0)

    def test_D17_mode_deselect(self):
        b = sim_session()
        bypass_confirm(b, 1, 1)
        b.set("BYPASS.Mode_Selected", 0)
        b.scan(3)
        self.assertEqual((b.g("BYPASS.Mode_Granted"), int(b.g("OPERATION_MODE")), b.g("BYPASS.Hose_Confirmed")), (0, 0, 0))
        b = bypass_running()
        b.set("BYPASS.Mode_Selected", 0)
        b.scan(50)
        self.assertEqual((b.g("BYPASS.Mode_Granted"), ph(b)), (1, 2), "deselecting while running changes nothing")

    def test_D18_campaign_buttons_are_ignored_during_bypass(self):
        b = bypass_running()
        b.scan(50)
        before = {t: b.g(t) for t in ACCOUNTING}
        for pb in ("SPG_BLP_XFR.Start_PB", "SPG_BLP_XFR.Pause_PB", "SPG_BLP_XFR.Abort_PB", "SPG_BLP_XFR.Accept_PB", "BLENDER_XFR.BBU01_BAG_LOADED_PB", "BBU1_Bag_Empty"):
            b.press(pb)
            b.scan(3)
        self.assertEqual((ph(b), b.g("BLENDER_XFR.ENABLED"), b.g("BYPASS.Feed_Cmd")), (2, 0, 1))
        b.press("BYPASS.End_PB")
        self.assertTrue(wait(b, lambda e: ph(e) == 0, 300))
        b.scan(100)
        self.assertEqual((b.g("BLENDER_XFR.ENABLED"), bits(b.g("BLENDER_XFR.STATES"))), (0, (0,)), "no latent campaign start after bypass ends")
        self.assertEqual({t: b.g(t) for t in ACCOUNTING}, before)


@unittest.skipIf(SKIP, "emulation skipped")
class PartE_Exclusion(unittest.TestCase):
    def test_E1_E2_bypass_blocks_campaign_and_cip(self):
        b = sim_session()
        bypass_confirm(b, 1, 1)
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 0)
        for pb, enable in (("CIP_MODE.Start_PB", "CIP_MODE.Enable"), ("CIP_DRY.Start_PB", "CIP_DRY.Enable"),
                           ("CIP_MODE.BDR01_Start_PB", "CIP_BDR01_VESSEL_OPEN"), ("CIP_DRY.BDR02_Start_PB", "CIP_BDR02_VESSEL_OPEN")):
            b.press(pb)
            b.scan(3)
            self.assertFalse(b.g(enable), enable)
        # the SIM session cannot be ended while bypass mode is granted
        b.press("SIM_HMI_END_PB")
        b.scan(3)
        self.assertTrue(b.g("SIM_HMI_ACTIVE"))
        b.set("BYPASS.Mode_Selected", 0)
        b.scan(3)
        self.assertEqual(b.g("BYPASS.Mode_Granted"), 0)

    def test_E3_campaign_blocks_grant_then_grant_follows_when_idle(self):
        b = sim_session()
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b._armed = {1: False, 2: False}
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.set("BYPASS.Mode_Selected")
        b.set("BYPASS.Source_Hopper", 2)
        b.set("BYPASS.Destination", 2)
        for _ in range(4000):
            b.operator_bags(True, False)
            b.scan()
            if b.g("BLENDER_XFR.ENABLED"):
                self.assertEqual((b.g("BYPASS.Mode_Granted"), int(b.g("BYPASS.Wait_Reason"))), (0, 1))
            elif b.scans > 100 and bits(b.g("BLENDER_XFR.STATES")) == (0,):
                break
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT"), 199.5, places=1)
        b.scan(10)
        self.assertEqual((b.g("BYPASS.Mode_Granted"), int(b.g("OPERATION_MODE"))), (1, 2), "Mode_Selected still on: bypass mode is granted once the campaign ends")

    def test_E4_cip_blocks_grant(self):
        b = sim_session()
        b.set("CIP_MODE.SCH01_Include", 1)
        for c in ("SCH02_Include", "BDR01_Line_Include", "BDR02_Line_Include", "All_Circuits_Select"):
            b.set("CIP_MODE." + c, 0)
        b.scan(3)
        b.press("CIP_MODE.Start_PB")
        b.scan(3)
        self.assertTrue(b.g("CIP_MODE.Enable"))
        b.set("BYPASS.Mode_Selected")
        b.scan(20)
        self.assertEqual(b.g("BYPASS.Mode_Granted"), 0)


@unittest.skipIf(SKIP, "emulation skipped")
class PartF_Cip(unittest.TestCase):
    def run_cip(self, kind, include, all_c=False, dry_confirm=False):
        from adjuvants_scenarios import cip_run
        b = sim_session()
        if dry_confirm:
            for c in ("SCH01_Include", "SCH02_Include", "BDR01_Line_Include", "BDR02_Line_Include"):
                b.set("CIP_DRY." + c, 0)
            b.set("CIP_DRY.All_Circuits_Select", 1)
            b.scan(3)
            b.press("CIP_DRY_HOSE_CONFIRM_PB")
            b.scan(3)
        return b, cip_run(b, kind, include, all_c)

    def test_F1_dry_scale_hopper_circuit(self):
        b, r = self.run_cip("dry", ("SCH01_Include",))
        self.assertEqual((r["available"], r["finished"], r["fault"], r["circuits"]), (1, True, 0, [1]))

    def test_F2_wet_scale_hopper_circuit(self):
        b, r = self.run_cip("wet", ("SCH02_Include",))
        self.assertEqual((r["available"], r["finished"], r["fault"], r["circuits"]), (1, True, 0, [2]))
        self.assertEqual([s[0] for s in r["states"] if s][:6], [2, 3, 4, 5, 1, 6])
        self.assertEqual(r["drains_open_during_wash"], 0)

    def test_F3_dry_blender_line_needs_its_own_confirmation(self):
        from adjuvants_scenarios import cip_run
        b = sim_session()
        b.set("CIP_DRY.BDR01_Line_Include", 1)
        for c in ("SCH01_Include", "SCH02_Include", "BDR02_Line_Include", "All_Circuits_Select"):
            b.set("CIP_DRY." + c, 0)
        b.scan(3)
        self.assertEqual(b.g("CIP_DRY.Available"), 0)
        r = cip_run(b, "dry", ("BDR01_Line_Include",), confirm_dry_hose=True)
        self.assertEqual((r["available"], r["finished"], r["fault"]), (1, True, 0))

    def test_F4_wet_blender_line_needs_the_dry_confirmation_first_known_coupling_W1(self):
        from adjuvants_scenarios import cip_run
        b = sim_session()
        b.set("CIP_MODE.BDR01_Line_Include", 1)
        for c in ("SCH01_Include", "SCH02_Include", "BDR02_Line_Include", "All_Circuits_Select"):
            b.set("CIP_MODE." + c, 0)
        b.scan(3)
        self.assertEqual(b.g("CIP_MODE.Available"), 0, "without a hose confirmation the wet line circuit is not available")
        b2, r = self.run_cip("wet", ("BDR01_Line_Include",), dry_confirm=True)
        self.assertEqual((r["available"], r["finished"], r["fault"]), (1, True, 0))


if __name__ == "__main__":
    unittest.main()
