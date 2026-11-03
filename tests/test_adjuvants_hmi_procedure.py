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


def lb(b):
    return int(b.g("LAST_BAG.Phase"))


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
    b.set("CIP_ALK03_SPEED_SP", 20.0)
    b.set("CIP_ALK04_SPEED_SP", 20.0)
    b.set("CIP_LINE_DRY_RELEASED", 1)  # offline fixture; field permit stays off pending engineering release
    b.set("all_to_auto")
    b.scan(3)
    b.set("all_to_auto", 0)
    b.press("SIM_HMI_PREP_PB")
    b.set("SIM_ACTIVE_CASE.BBU01_Bag_Mass", bag)
    b.set("SIM_ACTIVE_CASE.BBU02_Bag_Mass", bag)
    alarm_reset(b)
    return b


def campaign(b, dest, s1, s2):
    """B*a/B*b: write the configuration, press HOSE_LINEUP_CONFIRM_PB, then Start."""
    b.set("BLENDER_XFR.BLENDER_CONFIG", dest)
    b.set("BLENDER_XFR.SCH01_SELECTED", int(s1))
    b.set("BLENDER_XFR.SCH02_SELECTED", int(s2))
    b.scan(2)
    b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
    b.scan(2)
    b.press("SPG_BLP_XFR.Start_PB")
    b.scan(3)


def fill_and_empty(b, n, seconds=120):
    """Press BAG LOADED, wait for the SIM bag to run out (no flow), press BAG EMPTY."""
    b.press(f"BLENDER_XFR.BBU0{n}_BAG_LOADED_PB")
    assert wait(b, lambda e: e.g(f"BLENDER_XFR.BBU0{n}_NO_FLOW"), seconds), "SIM bag should run out"
    b.press(f"BBU{n}_Bag_Empty")


def last_bag(b, target, hopper=None, bag_seconds=200):
    """L-rows: enter the target, request, confirm, load the final bag; Convey and Continue when offered; new bag when asked."""
    if hopper:
        b.set("LAST_BAG.Hopper", hopper)
    b.set("LAST_BAG.Target_Entry", target)
    b.press("LAST_BAG.Request_PB")
    assert wait(b, lambda e: lb(e) == 2, 600)
    b.press("LAST_BAG.Confirm_PB")
    n = int(b.g("LAST_BAG.Final_Hopper"))
    for _ in range(int(bag_seconds * 10)):
        b.scan()
        w = int(b.g("LAST_BAG.Wait_Reason"))
        if w == 5:
            b.press(f"BLENDER_XFR.BBU0{n}_BAG_LOADED_PB")
        if w in (7, 8):
            if b.g(f"BLENDER_XFR.BBU0{n}_BAG_ACTIVE") and b.g(f"SIM_PLANT.BBU0{n}_Mass_Remaining") <= 0:
                b.press(f"BBU{n}_Bag_Empty")
            b.press("LAST_BAG.Convey_Continue_PB")
        if not b.g("BLENDER_XFR.ENABLED"):
            return True
    return False


@unittest.skipIf(SKIP, "emulation skipped")
class PartA_SimSession(unittest.TestCase):
    def test_A1_to_A5(self):
        b = Bench(dt_ms=100)
        b.scan(3)
        b.set("SIM_ENABLED")
        b.set("SIM_TEST.Engineer_Permit")
        b.scan(2)
        self.assertEqual(b.g("SIM_BASELINE_LOAD_OK"), 1)
        b.press("SIM_LOAD_BASELINE_PB")
        self.assertEqual((b.g("BLENDER_XFR.BBU_STALL_BAND_SP"), b.g("BLENDER_XFR.BBU_STALL_TIME_SP"), b.g("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP")), (1.0, 5.0, 2.0))
        self.assertEqual((b.g("LAST_BAG.Max_Qty_SP"), b.g("LAST_BAG.Cutoff_SP"), b.g("LAST_BAG.Settle_Time_SP"), b.g("LAST_BAG.Tolerance_SP")), (400.0, 5.0, 2.0, 2.0))
        self.assertEqual((b.g("X01SCH01_LDC01.EMPTYALM.SP"), b.g("X01SCH02_LDC01.EMPTYALM.SP")), (1.0, 1.0))
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
        b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 30.0)
        b.set("all_to_auto")
        b.scan(3)
        b.set("all_to_auto", 0)
        alarm_reset(b)
        self.assertTrue(b.g("SIM_HMI_PREP_OK"))
        b.press("SIM_HMI_PREP_PB")
        self.assertEqual((b.g("SIM_HMI_ACTIVE"), b.g("SIM_PLANT.Active")), (1, 1))
        self.assertEqual((b.g("SIM_ACTIVE_CASE.BBU01_Bag_Mass"), b.g("SIM_ACTIVE_CASE.BBU02_Bag_Mass")), (200.0, 200.0))
        self.assertEqual((bits(b.g("BLENDER_XFR.STATES")), spg(b), b.g("OPERATION_MODE"), b.g("LAST_BAG.Phase")), ((0,), (0,), 0, 0))
        self.assertEqual((b.g("SCH01_EMPTY"), b.g("SCH02_EMPTY")), (1, 1))
        self.assertTrue(outputs_off(b))

    def test_A6_first_scan_clears_sim(self):
        b = sim_session()
        b.v["s:fs"] = 1
        b.scan(1)
        self.assertEqual(b.g("SIM_ENABLED"), 0)


@unittest.skipIf(SKIP, "emulation skipped")
class PartB_Campaign(unittest.TestCase):
    def test_B1_sch01_to_bdr01_one_bag_then_last_bag(self):
        b = sim_session()
        # B1a
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.SCH02_SELECTED", 0)
        b.scan(3)
        self.assertEqual((b.g("BLENDER_XFR.CONVEY_CONFIG"), b.g("BLENDER_XFR.CONFIG_VALID"), b.g("CAMPAIGN_HOPPERS_EMPTY")), (1, 0, 1))
        # B1b
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.HOSE_LINEUP_CONFIRMED"), b.g("BLENDER_XFR.CONFIG_VALID")), (1, 1))
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(3)
        self.assertEqual((b.g("BLENDER_XFR.ENABLED"), bits(b.g("BLENDER_XFR.STATES")), b.g("LAST_BAG.BBU01_Arm_Window"), b.g("OPERATION_MODE")), (1, (1,), 1, 1))
        # B1c
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"))
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.SCH01_WEIGHT") >= 199.0, 30))
        # B1d: the bag runs out; no convey without BAG EMPTY
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.BBU01_NO_FLOW"), 20))
        b.scan(20)
        self.assertEqual((b.g("BLENDER_XFR.SCH01_REFILL"), b.g("BLENDER_XFR.SCH01_TRANSFER_READY"), b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("BLENDER_XFR.WAIT_REASON")), (0, 0, 0, 18))
        # B1e
        b.press("BBU1_Bag_Empty")
        self.assertEqual((b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), b.g("BLENDER_XFR.SCH01_TRANSFER_READY")), (1, 0, 1))
        seen = []
        for _ in range(900):
            b.scan()
            s = spg(b)
            if not seen or seen[-1] != s:
                seen.append(s)
            if b.g("BLENDER_XFR.SCH01_CONVEY_COUNT") == 1 and bits(b.g("BLENDER_XFR.STATES")) == (1,):
                break
        self.assertEqual(seen[:6], [(0,), (1,), (2,), (3,), (4,), (5,)])
        self.assertLessEqual(b.g("BLENDER_XFR.SCH01_WEIGHT"), 1.0, "convey ends at the Empty Hopper Weight")
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)
        b.scan(30)
        self.assertEqual((b.g("BLENDER_XFR.ENABLED"), b.g("BLENDER_XFR.WAIT_REASON")), (1, 3), "the campaign stays open: load the next bag, or Last Bag")
        # B1f to B1h: Last Bag
        b.set("LAST_BAG.Target_Entry", 150.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 2, 5))
        self.assertEqual((b.g("LAST_BAG.Final_Hopper"), b.g("LAST_BAG.Wait_Reason")), (1, 2))
        b.press("LAST_BAG.Confirm_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Target"), b.g("LAST_BAG.Remaining"), b.g("LAST_BAG.Wait_Reason")), (3, 150.0, 150.0, 4))
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 10))
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(2)
        self.assertEqual(b.g("LAST_BAG.Wait_Reason"), 6)
        self.assertAlmostEqual(b.g("LAST_BAG.Fill_Target_Wt") - b.g("LAST_BAG.Start_Wt"), 145.0, places=1)
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Fill_Target_Reached"), 30))
        self.assertTrue(wait(b, lambda e: lb(e) == 4, 10), "settle, then release")
        self.assertTrue(wait(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300))
        self.assertLessEqual(abs(b.g("LAST_BAG.Transferred") - 150.0), 2.0)
        self.assertLessEqual(b.g("LAST_BAG.Remaining"), 2.0)
        rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g("BLENDER_XFR.CAMPAIGN_INDEX")), (1, 1))
        self.assertAlmostEqual(b.g(rec + ".CAMPAIGN_WEIGHT"), b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"))
        self.assertLessEqual(abs(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT") - 349.5), 2.0)
        self.assertEqual(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), 0)
        self.assertTrue(outputs_off(b))

    def test_B2_sch02_to_bdr02(self):
        b = sim_session()
        campaign(b, 2, False, True)
        self.assertEqual(b.g("BLENDER_XFR.CONVEY_CONFIG"), 5)
        fill_and_empty(b, 2)
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.SCH02_CONVEY_COUNT") == 1, 200))
        self.assertTrue(last_bag(b, 150.0))
        self.assertEqual(b.g("LAST_BAG.Final_Hopper"), 2)
        self.assertEqual(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT"), 0)
        self.assertLessEqual(abs(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT") - 349.5), 2.0)

    def test_B3_both_hoppers_to_bdr02_alternate(self):
        b = sim_session()
        campaign(b, 2, True, True)
        self.assertEqual(b.g("BLENDER_XFR.CONVEY_CONFIG"), 6)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.press("BLENDER_XFR.BBU02_BAG_LOADED_PB")
        self.assertEqual((b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), b.g("BLENDER_XFR.BBU02_BAG_ACTIVE")), (1, 1))
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.ACTIVE_REFILL_SOURCE") != 0, 30), "refill starts once dust collection runs")
        self.assertEqual(b.g("BLENDER_XFR.ACTIVE_REFILL_SOURCE"), 1, "SCH01 refills first")
        order, overlap, both = [], 0, 0
        pressed = {1: False, 2: False}
        for _ in range(3000):
            for n in (1, 2):
                if not pressed[n] and b.g(f"BLENDER_XFR.BBU0{n}_NO_FLOW"):
                    b.press(f"BBU{n}_Bag_Empty")
                    pressed[n] = True
            b.scan()
            owner = int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if owner and (not order or order[-1] != owner):
                order.append(owner)
            overlap += 1 if (owner == 1 and b.g("BLENDER_XFR.SCH02_REFILL")) else 0
            both += 1 if (b.g("CONVEY_LANE1_CALL") and b.g("CONVEY_LANE2_CALL")) else 0
            if b.g("BLENDER_XFR.SCH02_CONVEY_COUNT") == 1 and bits(b.g("BLENDER_XFR.STATES")) == (1,):
                break
        self.assertEqual(order, [1, 2])
        self.assertGreater(overlap, 0, "SCH02 refills while SCH01 conveys")
        self.assertEqual(both, 0)
        self.assertTrue(last_bag(b, 150.0, hopper=2))
        self.assertLessEqual(abs(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT") - 549.0), 2.0)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), 2)

    def test_B4_start_needs_assigned_hoppers_empty(self):
        b = sim_session()
        b.set("X01SCH01_LDC01.WT.SIM.Value", 5.0)
        b.set("X01SCH02_LDC01.WT.SIM.Value", 50.0)
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.SCH02_SELECTED", 0)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertEqual((b.g("SCH01_EMPTY"), b.g("SCH02_EMPTY"), b.g("CAMPAIGN_HOPPERS_EMPTY"), b.g("BLENDER_XFR.CONFIG_VALID")), (0, 0, 0, 1))
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 0)
        b.set("X01SCH01_LDC01.WT.SIM.Value", 0.0)
        b.scan(3)
        self.assertEqual(b.g("CAMPAIGN_HOPPERS_EMPTY"), 1, "SCH02 is not assigned: its material does not block")
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 1)

    def test_B5_hopper_high_waits_for_bag_empty(self):
        b = sim_session(bag=700.0)
        campaign(b, 1, True, False)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(wait(b, lambda e: e.g("X01SCH01_LS_LSH.High_TMR.DN"), 60))
        b.scan(100)
        self.assertEqual((b.g("BLENDER_XFR.SCH01_REFILL"), b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("BLENDER_XFR.WAIT_REASON")), (0, 0, 18))
        b.press("BBU1_Bag_Empty")
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.SCH01_CONVEY_COUNT") == 1, 200))
        self.assertEqual(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), 0)

    def test_B6_pause_resume_during_refill(self):
        b = sim_session()
        campaign(b, 1, True, False)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(50)
        b.press("SPG_BLP_XFR.Pause_PB")
        b.scan(20)
        self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_PAUSED"), b.g("OP_PAUSED"), b.g("BLENDER_XFR.WAIT_REASON")), (1, 1, 11))
        for t in ("BLENDER_XFR.SCH01_REFILL", "X01ALK01_M.MO", "X01BLP01_M.MO"):
            self.assertFalse(b.g(t), t)
        b.scan(100)
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.SCH01_REFILL"), 10))

    def test_B7_pause_during_convey_purges_then_holds_then_continues(self):
        b = sim_session()
        campaign(b, 1, True, False)
        fill_and_empty(b, 1)
        self.assertTrue(wait(b, lambda e: spg(e) == (4,), 60))
        b.scan(80)
        b.press("SPG_BLP_XFR.Pause_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_PAUSED"), b.g("X01ALK03_VFD.M.MO"), b.g("X01BLP01_M.MO")), (1, 0, 1))
        self.assertTrue(wait(b, lambda e: spg(e) == (5,), 5))
        self.assertTrue(wait(b, lambda e: spg(e) in ((0,), (1,)) and bits(e.g("BLENDER_XFR.STATES")) == (1,), 30))
        b.scan(30)
        self.assertEqual((b.g("X01BLP01_M.MO"), b.g("BLENDER_XFR.SCH01_TRANSFER_READY"), b.g("BLENDER_XFR.WAIT_REASON")), (0, 1, 11))
        partial = b.g("BLENDER_XFR.CAMPAIGN_WEIGHT")
        self.assertTrue(20.0 < partial < 150.0, partial)
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(wait(b, lambda e: e.g("BLENDER_XFR.SCH01_CONVEY_COUNT") == 2 and bits(e.g("BLENDER_XFR.STATES")) == (1,), 200))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)

    def test_B8_abort_in_convey_and_B9_bag_empty_after_abort(self):
        b = sim_session()
        campaign(b, 1, True, False)
        fill_and_empty(b, 1)
        self.assertTrue(wait(b, lambda e: spg(e) == (4,), 60))
        b.scan(80)
        b.press("SPG_BLP_XFR.Abort_PB")
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.WAIT_REASON"), 14)
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(wait(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 60))
        rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON")), (0, 1))
        self.assertTrue(40.0 < b.g(rec + ".CAMPAIGN_WEIGHT") < 120.0)
        before = b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")
        b.press("BBU1_Bag_Empty")
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), before)

    def test_B10_start_blocked_without_confirmation_B11_without_stall_setpoints(self):
        b = sim_session()
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.scan(2)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 0)
        b.set("BLENDER_XFR.BBU_STALL_TIME_SP", 0.0)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 0)
        b.set("BLENDER_XFR.BBU_STALL_TIME_SP", 5.0)
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 1)

    def test_B12_zero_airlock_speed_blocks_start(self):
        b = sim_session()
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 0.0)
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.HOSE_LINEUP_CONFIRMED"), b.g("BLENDER_XFR.CONFIG_VALID")), (1, 0))
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 1)


@unittest.skipIf(SKIP, "emulation skipped")
class PartL_LastBag(unittest.TestCase):
    def test_L1_rejections(self):
        b = sim_session()
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Request_Rejected"), b.g("LAST_BAG.Reject_Reason")), (0, 1, 1))
        campaign(b, 1, True, True)
        for target, hopper, reason in ((500.0, 1, 2), (100.0, 3, 3)):
            b.set("LAST_BAG.Target_Entry", target)
            b.set("LAST_BAG.Hopper", hopper)
            b.press("LAST_BAG.Request_PB")
            b.scan(1)
            self.assertEqual((lb(b), b.g("LAST_BAG.Reject_Reason")), (0, reason), (target, hopper))
        b.set("LAST_BAG.Max_Qty_SP", 0.0)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.set("LAST_BAG.Hopper", 1)
        b.scan(1)
        self.assertEqual(b.g("LAST_BAG.Settings_Valid"), 0)
        b.press("LAST_BAG.Request_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Reject_Reason")), (0, 2))
        b.set("LAST_BAG.Max_Qty_SP", 400.0)
        b.press("LAST_BAG.Request_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Request_Rejected")), (2, 0))

    def test_L2_request_finishes_normal_loads_first_L4_target_adjust_L6_final_bbu_only(self):
        b = sim_session()
        campaign(b, 1, True, True)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.press("BLENDER_XFR.BBU02_BAG_LOADED_PB")
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.set("LAST_BAG.Hopper", 1)
        b.press("LAST_BAG.Request_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Wait_Reason"), b.g("LAST_BAG.BBU01_Arm_Window"), b.g("LAST_BAG.BBU02_Arm_Window")), (1, 1, 0, 0))
        pressed = {1: False, 2: False}
        for _ in range(6000):
            for n in (1, 2):
                if not pressed[n] and b.g(f"BLENDER_XFR.BBU0{n}_NO_FLOW"):
                    b.press(f"BBU{n}_Bag_Empty")
                    pressed[n] = True
            b.scan()
            if lb(b) == 2:
                break
        self.assertEqual(lb(b), 2)
        self.assertEqual((b.g("BLENDER_XFR.SCH01_CONVEY_COUNT"), b.g("BLENDER_XFR.SCH02_CONVEY_COUNT")), (1, 1))
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), 0, "no bag before the target is confirmed")
        b.set("LAST_BAG.Target_Entry", 120.0)
        b.press("LAST_BAG.Confirm_PB")
        b.scan(1)
        self.assertEqual((lb(b), b.g("LAST_BAG.Target"), b.g("LAST_BAG.Remaining")), (3, 120.0, 120.0))
        b.set("LAST_BAG.Target_Entry", 50.0)
        b.scan(2)
        self.assertEqual(b.g("LAST_BAG.Target"), 120.0, "the confirmed target is retained")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 10))
        b.press("BLENDER_XFR.BBU02_BAG_LOADED_PB")
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.BBU02_BAG_ACTIVE"), 0)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(2)
        self.assertEqual((b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), b.g("LAST_BAG.Wait_Reason")), (1, 6))

    def test_L3_confirm_needs_the_hopper_empty_L5_cancel(self):
        b = sim_session()
        campaign(b, 1, True, False)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 2, 5))
        b.set("X01SCH01_LDC01.WT.SIM.Value", 1.5)
        b.scan(5)
        b.press("LAST_BAG.Confirm_PB")
        b.scan(2)
        self.assertEqual((lb(b), b.g("LAST_BAG.Wait_Reason"), b.g("LAST_BAG.Hopper_Empty")), (2, 3, 0))
        b.press("LAST_BAG.Cancel_PB")
        b.scan(2)
        self.assertEqual(lb(b), 0)
        b.set("X01SCH01_LDC01.WT.SIM.Value", 0.0)
        b.scan(3)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(2)
        self.assertEqual(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), 1, "normal loading is open again")

    def test_L7_high_level_hold_then_convey_and_continue(self):
        b = sim_session(bag=1000.0)
        b.set("LAST_BAG.Max_Qty_SP", 600.0)
        campaign(b, 1, True, False)
        b.set("LAST_BAG.Target_Entry", 550.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 2, 5))
        b.press("LAST_BAG.Confirm_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 10))
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.High_Level_Hold"), 60))
        b.scan(20)
        self.assertEqual((lb(b), b.g("LAST_BAG.Wait_Reason"), b.g("LAST_BAG.Convey_Continue_Avail"), b.g("BLENDER_XFR.SCH01_REFILL")), (3, 8, 1, 0))
        b.press("LAST_BAG.Convey_Continue_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 4, 5))
        self.assertTrue(wait(b, lambda e: lb(e) == 3, 200), "partial transfer credited, refill for the rest")
        first = b.g("LAST_BAG.Transferred")
        self.assertTrue(350.0 < first < 450.0, first)
        self.assertAlmostEqual(b.g("LAST_BAG.Remaining"), 550.0 - first, places=3)
        self.assertEqual(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), 1, "final bag authorization retained")
        self.assertTrue(wait(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 400))
        self.assertLessEqual(abs(b.g("LAST_BAG.Transferred") - 550.0), 2.0)
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY"), 1)

    def test_L8_final_bag_runs_out(self):
        b = sim_session(bag=100.0)
        campaign(b, 1, True, False)
        self.assertTrue(last_bag(b, 150.0, bag_seconds=500))
        self.assertLessEqual(abs(b.g("LAST_BAG.Transferred") - 150.0), 2.0)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), 1, "the emptied final bag counts once; the second, partly used one does not")

    def test_L9_abort_during_the_final_hold_keeps_material(self):
        b = sim_session(bag=1000.0)
        b.set("LAST_BAG.Max_Qty_SP", 600.0)
        campaign(b, 1, True, False)
        b.set("LAST_BAG.Target_Entry", 550.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 2, 5))
        b.press("LAST_BAG.Confirm_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 10))
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.High_Level_Hold"), 60))
        b.press("SPG_BLP_XFR.Abort_PB")
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(wait(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 60))
        b.scan(1)
        self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY"), lb(b)), (0, 0))
        self.assertGreater(b.g("BLENDER_XFR.SCH01_WEIGHT"), 300.0)
        self.assertEqual(b.g("SCH01_EMPTY"), 0, "a new campaign on SCH01 is blocked until the hopper is cleared")

    def test_L10_pause_during_final_fill(self):
        b = sim_session()
        campaign(b, 1, True, False)
        b.set("LAST_BAG.Target_Entry", 150.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(wait(b, lambda e: lb(e) == 2, 5))
        b.press("LAST_BAG.Confirm_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 10))
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(wait(b, lambda e: e.g("LAST_BAG.Fill_Progress") > 40.0, 30))
        target = b.g("LAST_BAG.Fill_Target_Wt")
        b.press("SPG_BLP_XFR.Pause_PB")
        b.scan(50)
        self.assertEqual((b.g("BLENDER_XFR.SCH01_REFILL"), lb(b), b.g("LAST_BAG.Fill_Target_Wt")), (0, 3, target))
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(wait(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300))
        self.assertLessEqual(abs(b.g("LAST_BAG.Transferred") - 150.0), 2.0)


@unittest.skipIf(SKIP, "emulation skipped")
class PartC_History(unittest.TestCase):
    def test_C1_view_index_clamp_and_stepping(self):
        b = sim_session()
        for bad in (-1, 100, 127):
            b.set("CAMPAIGN_HIST_VIEW_INDX", bad)
            b.scan(2)
            self.assertEqual(b.g("CAMPAIGN_HIST_VIEW_INDX"), 0, bad)
        b.set("CAMPAIGN_HIST_VIEW_INDX", 99)
        b.scan(2)
        self.assertEqual(b.g("CAMPAIGN_HIST_VIEW_INDX"), 99)

    def test_C2_record_100_wraps_to_zero(self):
        b = sim_session(bag=30.0)
        b.set("BLENDER_XFR.CAMPAIGN_INDEX", 99)
        campaign(b, 1, True, False)
        self.assertTrue(last_bag(b, 20.0))
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 0)
        self.assertGreater(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_WEIGHT"), 0)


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
        self.assertGreater(r["drains_open_during_wash"], 0)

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

    def test_F4_wet_blender_line_needs_its_own_confirmation(self):
        from adjuvants_scenarios import cip_run
        b = sim_session()
        b.set("CIP_MODE.BDR01_Line_Include", 1)
        for c in ("SCH01_Include", "SCH02_Include", "BDR02_Line_Include", "All_Circuits_Select"):
            b.set("CIP_MODE." + c, 0)
        b.scan(3)
        self.assertEqual(b.g("CIP_MODE.Available"), 0, "without a hose confirmation the wet line circuit is not available")
        b2, r = self.run_cip("wet", ("BDR01_Line_Include",))
        self.assertEqual((r["available"], r["finished"], r["fault"]), (1, True, 0))


if __name__ == "__main__":
    unittest.main()
