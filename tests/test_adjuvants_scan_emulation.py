"""Offline scan-emulation scenarios for the Adjuvants ladder (tools/plc_scan_emulator.py).

These interpret the repository's ladder text with Logix rung semantics and drive it the way an HMI would (SIM session,
operator setup and commands, engineering fault masks). They are NOT Studio verification, controller, bench or field tests.
Expectations follow the customer SOO draft of 26 Oct 2026 (BAG EMPTY releases a normal convey, Last Bag ends the campaign).
Set ADJUVANTS_SKIP_EMULATION=1 to skip (the suite takes a few minutes).
"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

PROJECT = ROOT / "Projects" / "Adjuvants (1100102682)"
SKIP = os.environ.get("ADJUVANTS_SKIP_EMULATION") == "1" or not (PROJECT / "current" / "Adjuvants_current.L5X").is_file()

if not SKIP:
    from adjuvants_scenarios import CIRCUITS, ROUTES, Bench, bits, campaign_fuzz, cip_run, run_route

ACCOUNTING = ("BLENDER_XFR.CAMPAIGN_WEIGHT", "BLENDER_XFR.BBU_BAGS_COMPLETED", "BLENDER_XFR.SCH01_CONVEY_COUNT", "BLENDER_XFR.SCH02_CONVEY_COUNT",
              "BLENDER_XFR.SCH01_CAMPAIGN_WT", "BLENDER_XFR.SCH02_CAMPAIGN_WT", "BLENDER_XFR.CAMPAIGN_INDEX", "BLENDER_XFR.CAMPAIGN_NUMBER",
              "BLENDER_XFR.SCH01_PRECONVEY_WT", "BLENDER_XFR.SCH02_PRECONVEY_WT", "BLENDER_XFR.STATES",
              "BLENDER_XFR.ACTIVE_CONVEY_HOPPER", "BLENDER_XFR.NEXT_HOPPER", "BLENDER_XFR_HISTORY_COMMIT_DONE")


def accounting(b):
    return {t: b.g(t) for t in ACCOUNTING}


def until(b, cond, seconds, pre=None):
    for _ in range(int(seconds * 1000 / b.dt)):
        if pre:
            pre(b)
        b.scan()
        if cond(b):
            return True
    return False


def clear_faults(b):
    b.set("SIM_PLANT.Forced_Faults", 0)
    b.scan(30)
    b.set("SPG_BLP_XFR.Alarm_Reset_PB")
    b.scan(5)
    b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
    b.scan(20)


def invariants(test, b):
    test.assertEqual(b.out_violations, 0, "a physical output point was energized in SIM")
    test.assertEqual(b.owner_overlap, 0, "campaign / CIP ownership overlapped")
    test.assertEqual(b.two_lane_scans, 0, "both convey lanes were called together")


@unittest.skipIf(SKIP, "emulation skipped")
class NormalCampaignRegression(unittest.TestCase):
    """Every route, one normal bag per selected BBU, then Last Bag 150 lb (ROUTES in adjuvants_scenarios)."""

    @classmethod
    def setUpClass(cls):
        cls.results = {name: run_route(name) for name in ROUTES}

    def test_all_six_routes_complete_with_one_history_commit(self):
        for name, r in self.results.items():
            with self.subTest(route=name):
                self.assertTrue(r["finished"])
                self.assertEqual(r["history_commits"], 1)
                self.assertEqual(r["hist_success"], 1)
                self.assertEqual((r["both_lanes_scans"], r["same_hopper_refill_convey_scans"], r["transferred_decreases"], r["out_violations"]), (0, 0, 0, 0))
                self.assertAlmostEqual(r["hist_weight"], r["campaign_weight"])

    def test_route_hopper_assignment_weights_and_final_quantity(self):
        single = {"SCH01_BDR01": (1, 0), "SCH01_BDR02": (1, 0), "SCH02_BDR01": (0, 1), "SCH02_BDR02": (0, 1)}
        for name, (c1, c2) in single.items():
            r = self.results[name]
            self.assertEqual((r["sch01_conveys"] > 0, r["sch02_conveys"] > 0), (bool(c1), bool(c2)), name)
            self.assertAlmostEqual(r["campaign_weight"], 199.5 + 150.0, places=1, msg=name)
        for name in self.results:
            r = self.results[name]
            self.assertEqual(r["final_target"], 150.0, name)
            self.assertLessEqual(abs(r["final_transferred"] - 150.0), 2.0, name)  # completion tolerance (SIM 2.0 lb)
            self.assertEqual(r["final_bags_loaded"], 1, name)
        for name in ("BOTH_BDR01", "BOTH_BDR02"):
            r = self.results[name]
            self.assertEqual(r["bags_completed"], 2, name)
            self.assertAlmostEqual(r["sch01_weight"] + r["sch02_weight"], r["campaign_weight"], places=1)
            owners = [t[1][2] for t in r["transitions"] if t[1][2]]
            self.assertEqual([o for i, o in enumerate(owners) if i == 0 or owners[i - 1] != o][:2], [1, 2], "SCH01 has initial priority, then SCH02")


def normal_bench(route=(1, True, False), bags=None, final=(1, 150.0), bag_mass=200.0):
    """SIM session, campaign set up and started; the operator loads one bag per selected BBU, then Last Bag `final`."""
    b = Bench(dt_ms=100)
    b.start_sim_session(bag_mass=bag_mass)
    dest, s1, s2 = route[:3]
    b.setup_campaign(dest, s1, s2)
    b.operator_init(bags or {1: int(s1), 2: int(s2)}, final)
    b.press("SPG_BLP_XFR.Start_PB")
    return b


def step(b, seconds):
    for _ in range(int(seconds * 10)):
        b.operator_step()
        b.scan()


def run_until(b, cond, seconds):
    return until(b, cond, seconds, pre=lambda x: x.operator_step())


@unittest.skipIf(SKIP, "emulation skipped")
class NormalPauseAbort(unittest.TestCase):
    def test_pause_during_refill_stops_everything_and_accounts_once(self):
        b = normal_bench()
        step(b, 12)
        self.assertTrue(b.g("BLENDER_XFR.SCH01_REFILL"))
        b.press("SPG_BLP_XFR.Pause_PB")
        step(b, 6)
        self.assertTrue(b.g("BLENDER_XFR.CAMPAIGN_PAUSED"))
        self.assertEqual(bits(b.g("SPG_BLP_XFR.STATES")), (0,))
        for device in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "X01ALK01_M.MO", "BLENDER_XFR.SCH01_REFILL"):
            self.assertFalse(b.g(device), device)
        step(b, 10)
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT"), 349.5, places=1)
        self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY"), b.g("BLENDER_XFR.CAMPAIGN_INDEX")), (1, 1))
        invariants(self, b)

    def test_pause_during_convey_stops_feed_then_purges_and_resumes_the_same_hopper(self):
        """SOO s4 Stop/Continue: material feed stops, the line purges while air and route remain, then the campaign holds."""
        b = normal_bench()
        run_until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (4,), 300)
        step(b, 8)
        b.press("SPG_BLP_XFR.Pause_PB")
        b.scan(2)
        self.assertFalse(b.g("X01ALK03_VFD.M.MO"), "discharge airlock stops at once")
        self.assertTrue(b.g("X01BLP01_M.MO"), "blower keeps running for the purge")
        self.assertTrue(until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (5,), 10), "line purge")
        self.assertTrue(until(b, lambda e: bits(e.g("BLENDER_XFR.STATES")) == (1,) and not e.g("X01BLP01_M.MO"), 60))
        partial = b.g("BLENDER_XFR.SCH01_CAMPAIGN_WT")
        self.assertGreater(partial, 20.0)
        self.assertTrue(b.g("BLENDER_XFR.SCH01_TRANSFER_READY"), "material remains: still released for convey")
        self.assertEqual(b.g("BLENDER_XFR.NEXT_HOPPER"), 1)
        step(b, 10)
        self.assertEqual(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), 0, "no new transfer while paused")
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT"), 349.5, places=1)
        invariants(self, b)

    def test_abort_during_convey_records_partial_unsuccessful_history_once(self):
        b = normal_bench()
        run_until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (4,), 300)
        step(b, 8)
        b.press("SPG_BLP_XFR.Abort_PB")
        step(b, 3)
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300))
        rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON"), b.g("BLENDER_XFR.CAMPAIGN_INDEX")), (0, 1, 1))
        self.assertAlmostEqual(b.g(rec + ".CAMPAIGN_WEIGHT"), 60.0, places=1)
        self.assertEqual(bits(b.g("BLENDER_XFR.STATES")), (0,))
        b.scan(1)  # LAST_BAG runs before BLENDER_XFR: it sees the campaign end one scan later
        self.assertEqual((b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("LAST_BAG.Phase")), (0, 0))
        invariants(self, b)

    def test_abort_during_refill_commits_empty_unsuccessful_record(self):
        b = normal_bench()
        step(b, 12)
        b.press("SPG_BLP_XFR.Abort_PB")
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300))
        rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON"), b.g(rec + ".CAMPAIGN_WEIGHT")), (0, 1, 0))
        self.assertFalse(b.g("BLENDER_XFR.SCH01_REFILL"))

    def test_pause_during_pending_abort_does_not_strand_purge(self):
        b = normal_bench()
        run_until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (4,), 300)
        step(b, 8)
        b.press("SPG_BLP_XFR.Abort_PB")
        b.press("SPG_BLP_XFR.Pause_PB")
        step(b, 3)
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300))

    def test_bag_empty_after_abort_does_not_count(self):
        b = normal_bench()
        step(b, 12)
        b.press("SPG_BLP_XFR.Abort_PB")
        b.press("SPG_BLP_XFR.Accept_PB")
        run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300)
        before = b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")
        b.press("BBU1_Bag_Empty")
        b.scan(5)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), before)
        self.assertFalse(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), "campaign end clears the bag lifecycle flags")

    def test_unset_stall_setpoints_block_start(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.set("BLENDER_XFR.BBU_STALL_TIME_SP", 0.0)
        b.setup_campaign(1, True, False)
        b.scan(2)
        self.assertFalse(b.g("BLENDER_XFR.CONFIG_VALID"))


@unittest.skipIf(SKIP, "emulation skipped")
class NormalSequenceSoo(unittest.TestCase):
    """SOO 26 Oct 2026 section 1 rules."""

    def test_start_needs_assigned_hoppers_empty_but_not_unassigned(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.set("X01SCH02_LDC01.WT.SIM.Value", 50.0)  # material in SCH02, which is not assigned
        b.setup_campaign(1, True, False)
        b.scan(3)
        self.assertTrue(b.g("CAMPAIGN_HOPPERS_EMPTY"))
        b.set("X01SCH01_LDC01.WT.SIM.Value", 5.0)  # assigned SCH01 above its 1.0 lb Empty Hopper Weight
        b.scan(3)
        self.assertFalse(b.g("SCH01_EMPTY") or b.g("CAMPAIGN_HOPPERS_EMPTY"))
        self.assertTrue(b.g("BLENDER_XFR.CONFIG_VALID"), "configuration itself is still valid")
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        self.assertFalse(b.g("BLENDER_XFR.ENABLED"))
        b.set("X01SCH01_LDC01.WT.SIM.Value", 1.0)  # at the setting counts as empty
        b.scan(3)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(3)
        self.assertTrue(b.g("BLENDER_XFR.ENABLED"))

    def test_high_level_stops_refill_and_waits_for_bag_empty(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=700.0)
        b.setup_campaign(1, True, False)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(until(b, lambda e: e.g("X01SCH01_LS_LSH.High_TMR.DN"), 120))
        b.scan(30)
        self.assertFalse(b.g("BLENDER_XFR.SCH01_REFILL"))
        self.assertFalse(b.g("BLENDER_XFR.SCH01_TRANSFER_READY"), "hopper high alone does not release a convey")
        self.assertEqual((b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("BLENDER_XFR.WAIT_REASON")), (0, 18))
        b.press("BBU1_Bag_Empty")
        self.assertTrue(until(b, lambda e: e.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER") == 1, 30))
        self.assertTrue(until(b, lambda e: e.g("BLENDER_XFR.SCH01_CONVEY_COUNT") == 1, 200))
        self.assertLessEqual(b.g("BLENDER_XFR.SCH01_WEIGHT"), 1.0, "convey ends at the Empty Hopper Weight")
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), 1)
        self.assertFalse(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"), "the next refill needs a new BAG LOADED")
        invariants(self, b)

    def test_refill_stall_is_no_flow_only(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=50.0)
        b.setup_campaign(1, True, False)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        self.assertTrue(until(b, lambda e: e.g("BLENDER_XFR.BBU01_NO_FLOW"), 120))
        b.scan(50)
        self.assertFalse(b.g("BLENDER_XFR.SCH01_TRANSFER_READY"))
        self.assertEqual(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), 0)
        self.assertEqual(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), 0, "a stall never counts a bag")

    def test_strict_alternation_waits_for_the_alternate_hopper(self):
        b = normal_bench(route=(1, True, True), bags={1: 2, 2: 1}, final=None)
        self.assertTrue(run_until(b, lambda e: e.g("BLENDER_XFR.SCH02_CONVEY_COUNT") == 1, 400))
        order = []
        for _ in range(3000):
            b.operator_step()
            b.scan()
            owner = int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if owner and (not order or order[-1] != owner):
                order.append(owner)
        self.assertEqual(order, [1], "SCH01 conveys its second bag")
        self.assertEqual(b.g("BLENDER_XFR.NEXT_HOPPER"), 2, "then the turn is SCH02's: it waits for a BBU02 bag")
        self.assertTrue(b.g("BLENDER_XFR.ENABLED"), "an open campaign never completes without Last Bag")
        invariants(self, b)


@unittest.skipIf(SKIP, "emulation skipped")
class LastBag(unittest.TestCase):
    """SOO 26 Oct 2026 section 2."""

    def test_request_is_rejected_with_a_reason(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        b.scan(2)
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Request_Rejected"), b.g("LAST_BAG.Reject_Reason")), (0, 1, 1), "no campaign")
        b.setup_campaign(1, True, True)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        for target, hopper, reason in ((500.0, 1, 2), (0.0, 1, 2), (100.0, 3, 3)):
            with self.subTest(target=target, hopper=hopper):
                b.set("LAST_BAG.Target_Entry", target)
                b.set("LAST_BAG.Hopper", hopper)
                b.press("LAST_BAG.Request_PB")
                b.scan(2)
                self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Reject_Reason")), (0, reason))
        b.set("LAST_BAG.Max_Qty_SP", 0.0)
        b.set("LAST_BAG.Hopper", 1)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        b.scan(2)
        self.assertEqual((b.g("LAST_BAG.Settings_Valid"), b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Reject_Reason")), (0, 0, 2), "unset maximum blocks Last Bag")

    def test_request_stops_new_bags_finishes_authorized_loads_then_asks_for_confirmation(self):
        b = normal_bench(route=(1, True, True), bags={1: 1, 2: 1}, final=None)
        self.assertTrue(run_until(b, lambda e: e.g("BLENDER_XFR.BBU01_BAG_ACTIVE") and e.g("BLENDER_XFR.BBU02_BAG_ACTIVE"), 120))
        b.set("LAST_BAG.Hopper", 1)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        b.scan(2)
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Wait_Reason")), (1, 1))
        self.assertFalse(b.g("LAST_BAG.BBU01_Arm_Window") or b.g("LAST_BAG.BBU02_Arm_Window"))
        self.assertTrue(run_until(b, lambda e: e.g("LAST_BAG.Phase") == 2, 600), "normal loads finish with their BAG EMPTY and convey")
        self.assertEqual((b.g("BLENDER_XFR.SCH01_CONVEY_COUNT"), b.g("BLENDER_XFR.SCH02_CONVEY_COUNT"), b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")), (1, 1, 2))
        b.press("BLENDER_XFR.BBU02_BAG_LOADED_PB")
        b.scan(3)
        self.assertFalse(b.g("BLENDER_XFR.BBU02_BAG_ACTIVE"), "no new normal bag after Last Bag")
        self.assertEqual(b.g("LAST_BAG.Wait_Reason"), 2)
        b.set("LAST_BAG.Target_Entry", 120.0)  # adjustable until confirmed
        b.press("LAST_BAG.Confirm_PB")
        b.scan(2)
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Target"), b.g("LAST_BAG.Remaining"), b.g("LAST_BAG.Transferred")), (3, 120.0, 120.0, 0.0))
        self.assertTrue(run_until(b, lambda e: e.g("LAST_BAG.Wait_Reason") == 5, 30), "waits for the final BAG LOADED")
        b.press("BLENDER_XFR.BBU02_BAG_LOADED_PB")
        b.scan(3)
        self.assertFalse(b.g("BLENDER_XFR.BBU02_BAG_ACTIVE"), "only the final hopper's BBU may load")
        invariants(self, b)

    def test_confirm_needs_the_final_hopper_empty(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.setup_campaign(1, True, False)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(until(b, lambda e: e.g("LAST_BAG.Phase") == 2, 10))
        b.set("X01SCH01_LDC01.WT.SIM.Value", 1.5)  # above the 1.0 lb empty setting, below the 2.0 lb residual
        b.scan(5)
        b.press("LAST_BAG.Confirm_PB")
        b.scan(3)
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Wait_Reason")), (2, 3))
        b.set("X01SCH01_LDC01.WT.SIM.Value", 0.5)
        b.scan(5)
        b.press("LAST_BAG.Confirm_PB")
        b.scan(3)
        self.assertEqual(b.g("LAST_BAG.Phase"), 3)

    def test_cancel_before_confirmation_reopens_normal_loading(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.setup_campaign(1, True, False)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.set("LAST_BAG.Target_Entry", 100.0)
        b.press("LAST_BAG.Request_PB")
        self.assertTrue(until(b, lambda e: e.g("LAST_BAG.Phase") == 2, 10))
        b.press("LAST_BAG.Cancel_PB")
        b.scan(2)
        self.assertEqual(b.g("LAST_BAG.Phase"), 0)
        b.press("BLENDER_XFR.BBU01_BAG_LOADED_PB")
        b.scan(3)
        self.assertTrue(b.g("BLENDER_XFR.BBU01_BAG_ACTIVE"))

    def test_high_level_hold_then_convey_and_continue_reaches_the_target(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=1000.0)
        b.set("LAST_BAG.Max_Qty_SP", 600.0)
        r = b.run_campaign(1, True, False, {1: 0}, (1, 550.0))
        self.assertTrue(r["finished"])
        self.assertEqual((r["hist_success"], r["final_bags_loaded"]), (1, 1), "the final bag authorization is retained across partial transfers")
        self.assertGreaterEqual(r["sch01_conveys"], 2, "a partial charge at high level, then the remainder")
        self.assertLessEqual(abs(r["final_transferred"] - 550.0), 2.0)
        self.assertEqual(r["transferred_decreases"], 0)
        invariants(self, b)

    def test_high_level_waits_for_the_operator(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=1000.0)
        b.set("LAST_BAG.Max_Qty_SP", 600.0)
        b.setup_campaign(1, True, False)
        b.operator_init({1: 0}, (1, 550.0), convey_continue=False)
        b.press("SPG_BLP_XFR.Start_PB")
        self.assertTrue(run_until(b, lambda e: e.g("LAST_BAG.High_Level_Hold"), 300))
        step(b, 30)
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Wait_Reason"), b.g("LAST_BAG.Convey_Continue_Avail")), (3, 8, 1))
        self.assertFalse(b.g("BLENDER_XFR.SCH01_REFILL") or b.g("BLENDER_XFR.SCH01_TRANSFER_READY"))
        self.assertEqual(b.g("LAST_BAG.Target"), 550.0)
        b.press("SPG_BLP_XFR.Abort_PB")
        b.press("SPG_BLP_XFR.Accept_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 300), "Abort is the other choice")
        b.scan(1)  # LAST_BAG sees the campaign end one scan later
        self.assertEqual((b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY"), b.g("LAST_BAG.Phase")), (0, 0))
        self.assertGreater(b.g("BLENDER_XFR.SCH01_WEIGHT"), 300.0, "retained hopper material is not transferred automatically")

    def test_final_bag_runs_out_then_convey_and_continue_and_a_new_bag(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=100.0)
        r = b.run_campaign(1, True, False, {1: 0}, (1, 150.0))
        self.assertTrue(r["finished"])
        self.assertEqual(r["final_bags_loaded"], 2)
        self.assertLessEqual(abs(r["final_transferred"] - 150.0), 2.0)
        invariants(self, b)

    def test_pause_during_final_fill_keeps_the_start_weight_and_target(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.setup_campaign(1, True, False)
        b.operator_init({1: 0}, (1, 150.0))
        b.press("SPG_BLP_XFR.Start_PB")
        self.assertTrue(run_until(b, lambda e: e.g("LAST_BAG.Fill_Progress") > 40.0, 300))
        start, target = b.g("LAST_BAG.Start_Wt"), b.g("LAST_BAG.Fill_Target_Wt")
        b.press("SPG_BLP_XFR.Pause_PB")
        step(b, 10)
        self.assertFalse(b.g("BLENDER_XFR.SCH01_REFILL"))
        self.assertEqual((b.g("LAST_BAG.Phase"), b.g("LAST_BAG.Start_Wt"), b.g("LAST_BAG.Fill_Target_Wt")), (3, start, target))
        b.press("SPG_BLP_XFR.Resume_PB")
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600))
        self.assertLessEqual(abs(b.g("LAST_BAG.Transferred") - 150.0), 2.0)

    def test_stop_is_still_a_hard_reset_of_the_final_charge(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.setup_campaign(1, True, False)
        b.operator_init({1: 0}, (1, 150.0))
        b.press("SPG_BLP_XFR.Start_PB")
        self.assertTrue(run_until(b, lambda e: e.g("LAST_BAG.Phase") == 3, 300))
        b.press("SPG_BLP_XFR.Stop_PB")
        b.scan(3)
        self.assertEqual((b.g("BLENDER_XFR.ENABLED"), b.g("LAST_BAG.Phase"), b.g("BLENDER_XFR.SCH01_REFILL")), (0, 0, 0))


@unittest.skipIf(SKIP, "emulation skipped")
class HistoryDepth(unittest.TestCase):
    def test_hundred_record_wrap_and_view_index(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=30.0)
        b.set("BLENDER_XFR.CAMPAIGN_INDEX", 98)
        for n in range(2):
            r = b.run_campaign(1, True, False, {1: 0}, (1, 20.0))
            self.assertTrue(r["finished"])
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 0, "99 -> 0 wrap")
        self.assertGreater(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[98].CAMPAIGN_WEIGHT"), 0)
        self.assertGreater(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_WEIGHT"), 0)
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_NUMBER"), b.g("BLENDER_XFR.CAMPAIGN_HISTORY[98].CAMPAIGN_NUMBER") + 1)
        # third campaign writes record 0 with number continuing from record 99
        r = b.run_campaign(1, True, False, {1: 0}, (1, 20.0))
        self.assertTrue(r["finished"])
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 1)
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_NUMBER"), b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_NUMBER") + 1)
        invariants(self, b)

    def test_view_index_clamp_and_wrap(self):
        b = Bench(dt_ms=100)
        b.scan(3)
        for bad in (-5, 100, 127):
            b.set("CAMPAIGN_HIST_VIEW_INDX", bad)
            b.scan(2)
            self.assertEqual(b.g("CAMPAIGN_HIST_VIEW_INDX"), 0, bad)
        # UTILITY r32/r33 use the HMI button as their own one-shot storage: a step happens when the tag reads 0 (button release)
        b.set("CAMPAIGN_HIST_VIEW_INDX", 99)
        b.set("CAMPAIGN_HIST_INC", 0)
        b.scan(1)
        self.assertEqual(b.g("CAMPAIGN_HIST_VIEW_INDX"), 0, "99 -> 0")
        b.set("CAMPAIGN_HIST_DEC", 0)
        b.scan(1)
        self.assertEqual(b.g("CAMPAIGN_HIST_VIEW_INDX"), 99, "0 -> 99")




@unittest.skipIf(SKIP, "emulation skipped")
class CipRegression(unittest.TestCase):
    def confirm_dry_all(self, b):
        for c in CIRCUITS:
            b.set("CIP_DRY." + c, 0)
        b.set("CIP_DRY.All_Circuits_Select", 1)
        b.scan(3)
        b.press("CIP_DRY_HOSE_CONFIRM_PB")
        b.scan(3)

    def test_wet_cip_circuits_and_all_circuits(self):
        cases = [(("SCH01_Include",), False, [1]), (("SCH02_Include",), False, [2]), (("BDR01_Line_Include",), False, [3]),
                 (("BDR02_Line_Include",), False, [4]), ((), True, [1,3,2,4])]
        for include, all_c, circuits in cases:
            with self.subTest(wet=include or "ALL"):
                b = Bench(dt_ms=200)
                b.start_sim_session()
                r = cip_run(b, "wet", include, all_c)
                self.assertEqual((r["available"], r["finished"], r["circuits"], r["fault"]), (1, True, circuits, 0))
                self.assertEqual([s[0] for s in r["states"] if s][:5], [2, 3, 4, 5, 1])
                self.assertIn((6,),r["states"],"must reach completion, not a fault reset")
                self.assertEqual(r["drains_open_during_wash"]>0, any(c in (1,2) for c in circuits))
                self.assertEqual(r["enable"], 0)
                invariants(self, b)

    def test_dry_cip_circuits_and_all_circuits(self):
        cases = [(("SCH01_Include",), False, [1]), (("SCH02_Include",), False, [2]), (("BDR01_Line_Include",), False, [3]),
                 (("BDR02_Line_Include",), False, [4]), ((), True, [1,3,2,4])]
        for include, all_c, circuits in cases:
            with self.subTest(dry=include or "ALL"):
                b = Bench(dt_ms=200)
                b.start_sim_session()
                r = cip_run(b, "dry", include, all_c)
                self.assertEqual((r["available"], r["finished"], r["circuits"], r["fault"]), (1, True, circuits, 0))
                self.assertEqual([s[0] for s in r["states"] if s][:4], [2, 3, 4, 1])
                self.assertIn((6,),r["states"],"must reach completion, not a fault reset")
                invariants(self, b)

    def test_line_circuits_need_hose_confirmation_in_no_switch_mode(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        for cip in ("CIP_MODE", "CIP_DRY"):
            for c in CIRCUITS:
                b.set(f"{cip}.{c}", 1 if c == "BDR01_Line_Include" else 0)
            b.set(f"{cip}.All_Circuits_Select", 0)
        b.scan(3)
        self.assertEqual((b.g("CIP_MODE.Available"), b.g("CIP_DRY.Available")), (0, 0))

    def test_cip_does_not_start_during_campaign(self):
        b = normal_bench()
        step(b, 5)
        b.set("CIP_MODE.SCH01_Include", 1)
        b.press("CIP_MODE.Start_PB")
        b.press("CIP_DRY.Start_PB")
        b.scan(5)
        self.assertFalse(b.g("CIP_MODE.Enable") or b.g("CIP_DRY.Enable"))
        invariants(self, b)


@unittest.skipIf(SKIP, "emulation skipped")
class NormalLifecycle(unittest.TestCase):
    def test_pause_and_abort_in_short_states_account_once_and_release_owner(self):
        for state, label in ((2, "preconvey"), (5, "postconvey")):
            for action in ("pause", "abort"):
                with self.subTest(state=label, action=action):
                    b = normal_bench()
                    self.assertTrue(run_until(b, lambda e: bits(e.g("BLENDER_XFR.STATES")) == (state,), 300))
                    if action == "abort":
                        b.press("SPG_BLP_XFR.Abort_PB")
                        b.scan(2)
                        b.press("SPG_BLP_XFR.Accept_PB")
                    else:
                        b.press("SPG_BLP_XFR.Pause_PB")
                        step(b, 8)
                        self.assertTrue(b.g("BLENDER_XFR.CAMPAIGN_PAUSED"))
                        b.press("SPG_BLP_XFR.Resume_PB")
                    self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600))
                    self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 1, "exactly one history commit")
                    self.assertEqual((b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("BLENDER_XFR.ACTIVE_REFILL_SOURCE"), b.g("SPG_BLP_XFR.Enabled")), (0, 0, 0))
                    rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
                    if action == "pause":
                        self.assertAlmostEqual(b.g(rec + ".CAMPAIGN_WEIGHT"), 349.5, places=1)
                        self.assertEqual(b.g(rec + ".COMPLETED_SUCCESSFULLY"), 1)
                    else:
                        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON")), (0, 1))
                    invariants(self, b)

    def test_route_confirmation_invalidated_by_any_route_change(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        for tag, val in (("BLENDER_XFR.BLENDER_CONFIG", 1), ("BLENDER_XFR.SCH01_SELECTED", 1)):
            b.set(tag, val)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertTrue(b.g("BLENDER_XFR.CONFIG_VALID"))
        for change in (("BLENDER_XFR.SCH02_SELECTED", 1), ("BLENDER_XFR.BLENDER_CONFIG", 2)):
            with self.subTest(change=change):
                b.set(*change)
                b.scan(2)
                self.assertFalse(b.g("BLENDER_XFR.HOSE_LINEUP_CONFIRMED"))
                self.assertFalse(b.g("BLENDER_XFR.CONFIG_VALID"))
                b.set(change[0], 0 if change[0].endswith("SELECTED") else 1)
                b.scan(2)
                b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
                b.scan(2)

    def test_bgd_load_is_distinct_from_bbu_bag(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.set("SIM_ACTIVE_CASE.BGD_Load_Mass", 200.0)
        for tag, val in (("BLENDER_XFR.BLENDER_CONFIG", 1), ("BLENDER_XFR.SCH01_SELECTED", 0), ("BLENDER_XFR.SCH02_SELECTED", 1),
                         ("BLENDER_XFR.BAG_DUMP_SELECTED", 1), ("BLENDER_XFR.BGD_LOADS_REQUESTED", 1), ("BLENDER_XFR.BBU_BAGS_REQUESTED", 0)):
            b.set(tag, val)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        b.press("SIM_HMI_LOAD_BGD_PB")
        self.assertTrue(until(b, lambda e: e.g("BLENDER_XFR.BGD_WT_STABLE_TMR.DN") and e.g("BLENDER_XFR.BGD01_WEIGHT") >= e.g("BLENDER_XFR.BGD_MIN_LOAD_WT_SP"), 30))
        b.press("BLENDER_XFR.BGD_LOAD_READY_PB")
        self.assertTrue(b.g("BLENDER_XFR.BGD_LOAD_ACTIVE"))
        b.press("BGD_END_PB")  # SOO October 30: explicit end, no count-based completion
        self.assertTrue(until(b, lambda e: not e.g("BLENDER_XFR.ENABLED") and e.scans > 100, 400))
        self.assertEqual((b.g("BLENDER_XFR.BGD_LOADS_COMPLETED"), b.g("BLENDER_XFR.BBU_BAGS_COMPLETED"), b.g("BLENDER_XFR.SCH02_CONVEY_COUNT")), (1, 0, 1))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 199.5, places=1)
        self.assertAlmostEqual(b.g("BLENDER_XFR.BGD_CAMPAIGN_WT"), 200.0, places=1)
        invariants(self, b)


@unittest.skipIf(SKIP, "emulation skipped")
class SimIsolation(unittest.TestCase):
    def test_outputs_follow_commands_only_when_sim_is_off(self):
        """Non-vacuous isolation check: the same manual command energizes a real point with SIM off and not with SIM on."""
        results = {}
        for sim in (0, 1):
            b = Bench(dt_ms=100)
            b.scan(3)
            b.set("SIM_ENABLED", sim)
            b.set("X01SCH03.Manual_PB", 1)
            b.scan(5)
            results[sim] = (b.g("X01SCH03_FYO.MO"), b.g("Local:6:O.Pt02.Data"))
        self.assertEqual(results[0], (1, 1))
        self.assertEqual(results[1], (1, 0))

    def test_no_temporary_test_bit_forces_live_blower_feedback(self):
        b = Bench(dt_ms=100)
        b.scan(3)
        b.set("TEST_DINT", 1 << 10)
        b.scan(5)
        self.assertFalse(b.g("X01BLP01_MCY.MI"))

    def test_first_scan_clears_sim_enable(self):
        b = Bench(dt_ms=100)
        b.scan(2)
        b.set("SIM_ENABLED")
        b.v["s:fs"] = 1
        b.scan(1)
        self.assertFalse(b.g("SIM_ENABLED"))


@unittest.skipIf(SKIP, "emulation skipped")
class CampaignFuzz(unittest.TestCase):
    def test_random_operator_and_fault_sequences_hold_invariants(self):
        for seed in (1, 2, 3, 4):
            with self.subTest(seed=seed):
                result = campaign_fuzz(seed)
                self.assertEqual(result["problems"], [], result["log_tail"])
                self.assertTrue(result["recovered"], result)


if __name__ == "__main__":
    unittest.main()
