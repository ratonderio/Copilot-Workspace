"""Offline scan-emulation scenarios for the Adjuvants ladder (tools/plc_scan_emulator.py).

These interpret the repository's ladder text with Logix rung semantics and drive it the way an HMI would (SIM session,
operator setup and commands, engineering fault masks). They are NOT Studio verification, controller, bench or field tests.
Set ADJUVANTS_SKIP_EMULATION=1 to skip (the suite takes a few minutes).
"""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

PROJECT = ROOT / "Projects" / "Adjuvants (1100102682)"
GOLDEN = ROOT / "tests" / "fixtures" / "adjuvants_normal_baseline_prebypass.json"
SKIP = os.environ.get("ADJUVANTS_SKIP_EMULATION") == "1" or not (PROJECT / "current" / "Adjuvants_current.L5X").is_file()

if not SKIP:
    from adjuvants_scenarios import (CIRCUITS, ROUTES, Bench, bits, bypass_bench, bypass_select_and_start, cip_run, run_route)

ACCOUNTING = ("BLENDER_XFR.CAMPAIGN_WEIGHT", "BLENDER_XFR.BBU_BAGS_COMPLETED", "BLENDER_XFR.SCH01_CONVEY_COUNT", "BLENDER_XFR.SCH02_CONVEY_COUNT",
              "BLENDER_XFR.SCH01_CAMPAIGN_WT", "BLENDER_XFR.SCH02_CAMPAIGN_WT", "BLENDER_XFR.CAMPAIGN_INDEX", "BLENDER_XFR.CAMPAIGN_NUMBER",
              "BLENDER_XFR.BBU_BAGS_UNASSIGNED", "BLENDER_XFR.SCH01_PRECONVEY_WT", "BLENDER_XFR.SCH02_PRECONVEY_WT", "BLENDER_XFR.STATES",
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
    test.assertEqual(b.owner_overlap, 0, "campaign / bypass / CIP ownership overlapped")
    test.assertEqual(b.two_lane_scans, 0, "both convey lanes were called together")


@unittest.skipIf(SKIP, "emulation skipped")
class NormalCampaignRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {name: run_route(name) for name in ROUTES}
        cls.golden = json.loads(GOLDEN.read_text())

    def test_all_six_routes_complete_with_one_history_commit(self):
        for name, r in self.results.items():
            with self.subTest(route=name):
                self.assertTrue(r["finished"])
                self.assertEqual(r["history_commits"], 1)
                self.assertEqual(r["hist_success"], 1)
                self.assertEqual(r["hist_number"], 1)
                self.assertEqual(r["both_lanes_scans"], 0)
                self.assertEqual(r["same_hopper_refill_convey_scans"], 0)
                self.assertAlmostEqual(r["hist_weight"], r["campaign_weight"])

    def test_route_hopper_assignment_and_weights(self):
        single = {"SCH01_BDR01": (1, 0), "SCH01_BDR02": (1, 0), "SCH02_BDR01": (0, 1), "SCH02_BDR02": (0, 1)}
        for name, (c1, c2) in single.items():
            r = self.results[name]
            self.assertEqual((r["sch01_conveys"], r["sch02_conveys"]), (c1, c2), name)
            self.assertAlmostEqual(r["campaign_weight"], 199.5, places=1)
        for name in ("BOTH_BDR01", "BOTH_BDR02"):
            r = self.results[name]
            self.assertEqual((r["sch01_conveys"], r["sch02_conveys"], r["bags_completed"]), (1, 1, 2), name)
            self.assertAlmostEqual(r["sch01_weight"] + r["sch02_weight"], r["campaign_weight"], places=1)
            owners = [t[1][2] for t in r["transitions"] if t[1][2]]
            self.assertEqual([o for i, o in enumerate(owners) if i == 0 or owners[i - 1] != o], [1, 2], "SCH01 has initial priority, then SCH02")

    def test_behaviour_identical_to_prebypass_ladder(self):
        """The recorded trace comes from the ladder as it stood before bypass/SIM edits (same operator script)."""
        for name, now in self.results.items():
            with self.subTest(route=name):
                was = self.golden[name]
                for key in ("finished", "history_commits", "campaign_weight", "sch01_weight", "sch02_weight", "sch01_conveys", "sch02_conveys",
                            "bags_completed", "hist_weight", "hist_success", "hist_number"):
                    self.assertEqual(now[key], was[key], key)
                self.assertEqual([t[1] for t in now["transitions"]], [t[1] for t in was["transitions"]], "state sequence changed")
                for a, b in zip(now["transitions"], was["transitions"]):
                    self.assertLessEqual(abs(a[0] - b[0]), 0.3, f"timing moved at {b}")


def normal_bench(route=(1, True, False, 1)):
    b = Bench(dt_ms=100)
    b.start_sim_session()
    dest, s1, s2, bags = route
    b.set("BLENDER_XFR.BLENDER_CONFIG", dest)
    b.set("BLENDER_XFR.SCH01_SELECTED", int(s1))
    b.set("BLENDER_XFR.SCH02_SELECTED", int(s2))
    b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", bags)
    b.scan(2)
    b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
    b.scan(2)
    b._armed = {1: False, 2: False}
    b.press("SPG_BLP_XFR.Start_PB")
    return b


def step(b, seconds):
    for _ in range(int(seconds * 10)):
        b.operator_bags(True, False)
        b.scan()


def run_until(b, cond, seconds):
    return until(b, cond, seconds, pre=lambda x: x.operator_bags(True, False))


@unittest.skipIf(SKIP, "emulation skipped")
class NormalPauseAbort(unittest.TestCase):
    def test_pause_during_refill_and_convey_accounts_once(self):
        for where in ("refill", "convey"):
            with self.subTest(pause=where):
                b = normal_bench()
                if where == "refill":
                    step(b, 12)
                else:
                    run_until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (4,), 300)
                    step(b, 8)
                b.press("SPG_BLP_XFR.Pause_PB")
                step(b, 6)
                self.assertTrue(b.g("BLENDER_XFR.CAMPAIGN_PAUSED"))
                self.assertEqual(bits(b.g("SPG_BLP_XFR.STATES")), (0,))
                for device in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "X01ALK01_M.MO", "BLENDER_XFR.SCH01_REFILL"):
                    self.assertFalse(b.g(device), device)
                step(b, 10)
                b.press("SPG_BLP_XFR.Resume_PB")
                self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 400))
                self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT"), 199.5, places=1)
                self.assertEqual((b.g("BLENDER_XFR.SCH01_CONVEY_COUNT"), b.g("BLENDER_XFR.CAMPAIGN_INDEX")), (1, 1))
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
        self.assertEqual(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), 0)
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
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        self.assertFalse(b.g("BLENDER_XFR.CONFIG_VALID"))


@unittest.skipIf(SKIP, "emulation skipped")
class HistoryDepth(unittest.TestCase):
    def test_hundred_record_wrap_and_view_index(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=30.0)
        b.set("BLENDER_XFR.CAMPAIGN_INDEX", 98)
        for n in range(2):
            r = b.run_campaign(1, True, False, 1)
            self.assertTrue(r["finished"])
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 0, "99 -> 0 wrap")
        self.assertGreater(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[98].CAMPAIGN_WEIGHT"), 0)
        self.assertGreater(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_WEIGHT"), 0)
        self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[99].CAMPAIGN_NUMBER"), b.g("BLENDER_XFR.CAMPAIGN_HISTORY[98].CAMPAIGN_NUMBER") + 1)
        # third campaign writes record 0 with number continuing from record 99
        r = b.run_campaign(1, True, False, 1)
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
class BypassLaneCombinations(unittest.TestCase):
    ROUTE_VALVE = {1: "X01VLV09", 4: "X01VLV08", 2: "X01VLV07", 5: "X01VLV10"}

    def test_each_lane_and_destination(self):
        for source, dest, code in ((1, 1, 1), (2, 1, 2), (1, 2, 4), (2, 2, 5)):
            with self.subTest(source=source, destination=dest):
                b = bypass_bench(bag_mass=300.0)
                before = accounting(b)
                bypass_select_and_start(b, source, dest)
                self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 2 and e.g("BYPASS.Feed_Cmd"), 60))
                self.assertEqual(int(b.g("BLENDER_XFR.CONVEY_CONFIG")), code)
                for valve in self.ROUTE_VALVE.values():
                    self.assertEqual(bool(b.g(valve + "_FYO.MO")), valve == self.ROUTE_VALVE[code], valve)
                b.scan(100)
                lane1, lane2 = source == 1, source == 2
                self.assertEqual((bool(b.g("X01ALK03_VFD.M.MO")), bool(b.g("X01ALK04_VFD.M.MO"))), (lane1, lane2))
                self.assertEqual((bool(b.g("BLENDER_XFR.SCH01_REFILL")), bool(b.g("BLENDER_XFR.SCH02_REFILL"))), (lane1, lane2))
                self.assertEqual(int(b.g("OPERATION_MODE")), 2)
                self.assertGreater(b.g("BLENDER_XFR.SCH0%d_WEIGHT" % source), 0, "feed and convey together moved material into the hopper")
                b.press("BYPASS.End_PB")
                self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 0, 300))
                self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required")), (1, 1, 0))
                self.assertEqual(accounting(b), before, "bypass must not touch counted-campaign accounting or history")
                self.assertFalse(b.g("X01BLP01_M.MO"))
                self.assertFalse(b.g("SPG_BLP_XFR.Enabled"))
                invariants(self, b)


@unittest.skipIf(SKIP, "emulation skipped")
class BypassBehaviour(unittest.TestCase):
    def running(self, source=1, dest=1, bag=1000.0, high=None):
        b = bypass_bench(bag_mass=bag)
        if high:
            b.set("SIM_PLANT.Hopper_High_SP", high)
            b.set("BYPASS.High_Resume_Weight_SP", high * 0.6)
        bypass_select_and_start(b, source, dest)
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 2 and e.g("BYPASS.Feed_Cmd"), 60))
        return b

    def test_downstream_established_before_any_feed(self):
        b = bypass_bench(bag_mass=300.0)
        bypass_select_and_start(b, 1, 1)
        fed_early = False
        for _ in range(900):
            b.scan()
            if b.g("BLENDER_XFR.SCH01_REFILL") and bits(b.g("SPG_BLP_XFR.STATES")) != (4,):
                fed_early = True
            if int(b.g("BYPASS.Phase")) == 2:
                break
        self.assertFalse(fed_early, "BBU feed started before SPG reached convey state")
        self.assertEqual(bits(b.g("SPG_BLP_XFR.STATES")), (4,))

    def test_high_level_hold_keeps_convey_and_resumes_below_threshold(self):
        b = self.running(high=100.0)
        self.assertTrue(until(b, lambda e: e.g("BYPASS.High_Level_Feed_Hold"), 120))
        self.assertFalse(b.g("BYPASS.Feed_Cmd"))
        self.assertFalse(b.g("BLENDER_XFR.SCH01_REFILL"))
        self.assertEqual(bits(b.g("SPG_BLP_XFR.STATES")), (4,), "convey owner untouched by the hold")
        self.assertTrue(b.g("X01ALK03_VFD.M.MO") and b.g("X01BLP01_M.MO"))
        self.assertTrue(until(b, lambda e: not e.g("BYPASS.High_Level_Feed_Hold"), 60))
        self.assertLess(b.g("BLENDER_XFR.SCH01_WEIGHT"), 60.0)
        self.assertTrue(until(b, lambda e: e.g("BYPASS.Feed_Cmd"), 5))
        self.assertGreaterEqual(b.g("BYPASS.Hold_Count"), 1)
        invariants(self, b)

    def test_end_order_feed_off_then_clear_then_purge_then_release(self):
        b = self.running()
        b.scan(200)
        b.press("BYPASS.End_PB")
        seen, feed_after_end, call_dropped_before_clear = [], False, False
        for _ in range(3000):
            b.scan()
            phase = int(b.g("BYPASS.Phase"))
            if not seen or seen[-1] != phase:
                seen.append(phase)
            if phase >= 3 and b.g("BYPASS.Feed_Cmd"):
                feed_after_end = True
            if phase == 3 and not b.g("BYPASS.Convey_Call"):
                call_dropped_before_clear = True
            if phase == 0:
                break
        self.assertEqual(seen, [2, 3, 4, 0] if seen[0] == 2 else [3, 4, 0])
        self.assertFalse(feed_after_end)
        self.assertFalse(call_dropped_before_clear)
        self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete")), (1, 1))
        self.assertLessEqual(b.g("BLENDER_XFR.SCH01_WEIGHT"), 2.0)

    def test_end_before_downstream_ready_completes_without_feeding(self):
        b = bypass_bench(bag_mass=300.0)
        bypass_select_and_start(b, 1, 1)
        b.scan(20)
        b.press("BYPASS.End_PB")
        fed = False
        for _ in range(1500):
            b.scan()
            fed = fed or bool(b.g("BLENDER_XFR.SCH01_REFILL"))
            if int(b.g("BYPASS.Phase")) == 0:
                break
        self.assertFalse(fed)
        self.assertEqual((int(b.g("BYPASS.Phase")), b.g("BYPASS.Complete")), (0, 1))

    def test_pause_resume_requalifies_then_feeds_again(self):
        b = self.running()
        b.scan(100)
        b.press("BYPASS.Pause_PB")
        b.scan(10)
        self.assertEqual((int(b.g("BYPASS.Phase")), bits(b.g("SPG_BLP_XFR.STATES"))), (6, (0,)))
        for device in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "X01ALK01_M.MO", "BLENDER_XFR.SCH01_REFILL", "BYPASS.Feed_Cmd"):
            self.assertFalse(b.g(device), device)
        self.assertTrue(b.g("OP_PAUSED"))
        b.scan(100)
        b.press("BYPASS.Resume_PB")
        b.scan(3)
        self.assertEqual(int(b.g("BYPASS.Phase")), 1)
        self.assertFalse(b.g("BYPASS.Feed_Cmd"), "no feed until route, valves and airflow are requalified")
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 2 and e.g("BYPASS.Feed_Cmd"), 60))
        invariants(self, b)

    def test_pause_during_end_and_during_purge_still_finishes(self):
        for where in ("clear", "purge"):
            with self.subTest(pause=where):
                b = self.running(bag=1000.0 if where == "clear" else 150.0)
                b.scan(300)
                b.press("BYPASS.End_PB")
                if where == "clear":
                    b.scan(20)
                    self.assertEqual(int(b.g("BYPASS.Phase")), 3)
                else:
                    self.assertTrue(until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (5,), 200))
                b.press("BYPASS.Pause_PB")
                b.scan(20)
                self.assertEqual(int(b.g("BYPASS.Phase")), 6)
                b.press("BYPASS.Resume_PB")
                self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 0, 300))
                self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete")), (1, 1))

    def test_abort_from_running_and_from_paused_purges_once_and_never_refeeds(self):
        for origin in ("running", "paused"):
            with self.subTest(abort=origin):
                b = self.running()
                b.scan(100)
                if origin == "paused":
                    b.press("BYPASS.Pause_PB")
                    b.scan(20)
                b.press("BYPASS.Abort_PB")
                purges, fed = 0, False
                last = None
                for _ in range(3000):
                    b.scan()
                    s = bits(b.g("SPG_BLP_XFR.STATES"))
                    if s == (5,) and last != (5,):
                        purges += 1
                    last = s
                    fed = fed or bool(b.g("BLENDER_XFR.SCH01_REFILL"))
                    if int(b.g("BYPASS.Phase")) == 0:
                        break
                self.assertEqual(int(b.g("BYPASS.Phase")), 0)
                self.assertEqual(purges, 1)
                self.assertFalse(fed)
                self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required")), (0, 1, 0))
                invariants(self, b)

    def test_faults_require_recovery_and_resume_requalifies(self):
        for name, bit in (("blower feedback", 6), ("dust fan", 2), ("pressure LOLO", 5)):
            with self.subTest(fault=name):
                b = self.running()
                b.scan(100)
                b.set("SIM_PLANT.Forced_Faults", 1 << bit)
                self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 7, 40))
                self.assertEqual((b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd"), b.g("X01BLP01_M.MO"), int(b.g("BYPASS.Fault_Reason"))), (1, 0, 0, 1))
                b.press("BYPASS.Resume_PB")
                fed = False
                for _ in range(300):  # fault still present: SPG's own proofs must keep bypass from feeding
                    b.scan()
                    fed = fed or bool(b.g("BYPASS.Feed_Cmd")) or bool(b.g("BLENDER_XFR.SCH01_REFILL"))
                self.assertFalse(fed, "no BBU feed while the fault persists")
                if name == "blower feedback":
                    self.assertEqual(int(b.g("BYPASS.Phase")), 7, "CONVEY_FAULT_CLEAR refuses Resume while the blower alarm is active")
                clear_faults(b)
                if int(b.g("BYPASS.Phase")) == 7:
                    b.press("BYPASS.Resume_PB")
                self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 2 and e.g("BYPASS.Feed_Cmd"), 90))
                self.assertEqual((b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (0, 0))

    def test_dust_high_and_high_pressure_suspend_feed_and_self_recover(self):
        for name, bit in (("dust filter high level", 3), ("high pressure", 4)):
            with self.subTest(fault=name):
                b = self.running()
                b.scan(100)
                b.set("SIM_PLANT.Forced_Faults", 1 << bit)
                self.assertTrue(until(b, lambda e: not e.g("BYPASS.Feed_Cmd"), 30))
                self.assertEqual(int(b.g("BYPASS.Phase")), 2)
                self.assertFalse(until(b, lambda e: e.g("BYPASS.Feed_Cmd"), 10), "feed stays off while the fault is present")
                clear_faults(b)  # the alarms latch until the operator resets them, exactly as in a counted campaign
                self.assertTrue(until(b, lambda e: e.g("BYPASS.Feed_Cmd"), 90))
                self.assertEqual(int(b.g("BYPASS.Phase")), 2, "no Resume needed: bypass never left its run phase")

    def test_fault_during_abort_purge_repurges_after_resume(self):
        b = self.running()
        b.scan(100)
        b.press("BYPASS.Abort_PB")
        self.assertTrue(until(b, lambda e: bits(e.g("SPG_BLP_XFR.STATES")) == (5,), 60))
        b.set("SIM_PLANT.Forced_Faults", 1 << 6)
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 7, 30))
        self.assertEqual((b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Purge_Seen"), b.g("BYPASS.Abort_Pending")), (0, 0, 1))
        clear_faults(b)
        b.press("BYPASS.Resume_PB")
        saw_purge = False
        for _ in range(3000):
            b.scan()
            saw_purge = saw_purge or bits(b.g("SPG_BLP_XFR.STATES")) == (5,)
            if int(b.g("BYPASS.Phase")) == 0:
                break
        self.assertTrue(saw_purge, "purge must run again; a clean abort is never reported without it")
        self.assertEqual((b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required")), (1, 0))

    def test_no_weight_change_faults_when_feed_is_off(self):
        b = self.running(high=100.0)
        self.assertTrue(until(b, lambda e: e.g("BYPASS.High_Level_Feed_Hold"), 120))
        b.set("SIM_PLANT.Forced_Faults", 1 << 9)
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 7, 30))
        self.assertEqual(int(b.g("BYPASS.Fault_Reason")), 1)

    def test_no_weight_monitor_stands_down_while_feeding(self):
        b = self.running()
        b.set("SIM_PLANT.Forced_Faults", 1 << 9)
        b.scan(200)
        self.assertEqual(int(b.g("BYPASS.Phase")), 2, "feed + convey may hold weight level; monitor applies once feed is off")

    def test_stop_releases_and_flags_recovery(self):
        b = self.running()
        b.scan(100)
        b.press("SPG_BLP_XFR.Stop_PB")
        b.scan(10)
        self.assertEqual((int(b.g("BYPASS.Phase")), b.g("BYPASS.Recovery_Required"), b.g("X01BLP01_M.MO"), int(b.g("BYPASS.Fault_Reason"))), (0, 1, 0, 2))
        self.assertFalse(b.g("BYPASS.Hose_Confirmed"), "a new run needs a fresh hose confirmation")
        b.scan(50)
        self.assertEqual(int(b.g("BYPASS.Phase")), 0, "bypass never resumes by itself")

    def test_power_up_does_not_resume(self):
        b = self.running()
        b.scan(100)
        b.v["s:fs"] = 1
        b.scan(1)
        b.scan(100)
        self.assertEqual((int(b.g("BYPASS.Phase")), b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd"), b.g("X01BLP01_M.MO")), (0, 1, 0, 0))

    def test_route_change_while_active_is_ignored(self):
        b = self.running(1, 1)
        b.set("BYPASS.Source_Hopper", 2)
        b.set("BYPASS.Destination", 2)
        b.scan(100)
        self.assertEqual((int(b.g("BYPASS.Route_Config")), int(b.g("BYPASS.Phase"))), (1, 2))
        self.assertTrue(b.g("BLENDER_XFR.SCH01_REFILL") and not b.g("BLENDER_XFR.SCH02_REFILL"))

    def test_unset_setpoints_block_start(self):
        for member in ("Line_Clear_Weight_SP", "High_Resume_Weight_SP", "Line_Clear_Timeout_SP"):
            with self.subTest(unset=member):
                b = bypass_bench()
                b.set("BYPASS." + member, 0.0)
                b.set("BYPASS.Mode_Selected")
                b.set("BYPASS.Source_Hopper", 1)
                b.set("BYPASS.Destination", 1)
                b.scan(3)
                b.press("BYPASS.Hose_Confirm_PB")
                b.scan(2)
                b.press("BYPASS.Start_PB")
                b.scan(10)
                self.assertEqual(int(b.g("BYPASS.Phase")), 0)
                self.assertEqual(int(b.g("BYPASS.Wait_Reason")), 2)

    def test_unconfirmed_route_blocks_start(self):
        b = bypass_bench()
        b.set("BYPASS.Mode_Selected")
        b.set("BYPASS.Source_Hopper", 1)
        b.set("BYPASS.Destination", 1)
        b.scan(3)
        b.press("BYPASS.Start_PB")
        b.scan(10)
        self.assertEqual((int(b.g("BYPASS.Phase")), int(b.g("BYPASS.Wait_Reason"))), (0, 3))
        b.press("BYPASS.Hose_Confirm_PB")
        b.set("BYPASS.Destination", 2)
        b.scan(3)
        self.assertFalse(b.g("BYPASS.Hose_Confirmed"), "changing destination invalidates the confirmation")

    def test_bag_reload(self):
        b = self.running(bag=50.0)
        self.assertTrue(until(b, lambda e: e.g("SIM_PLANT.BBU01_Mass_Remaining") <= 0, 60))
        b.press("SIM_HMI_BYPASS_BAG_PB")
        b.scan(5)
        self.assertGreater(b.g("SIM_PLANT.BBU01_Mass_Remaining"), 0)

    def test_abort_in_every_early_phase_releases_cleanly(self):
        """Abort while establishing downstream (phase 1) and during End line clear (phase 3): one purge path, no feed, clean release."""
        for origin in ("establish", "end_clear"):
            with self.subTest(abort=origin):
                if origin == "establish":
                    b = bypass_bench(bag_mass=300.0)
                    bypass_select_and_start(b, 1, 1)
                    b.scan(10)
                    self.assertEqual(int(b.g("BYPASS.Phase")), 1)
                else:
                    b = self.running()
                    b.scan(100)
                    b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 100.0)  # line never proves clear while the abort arrives
                    b.press("BYPASS.End_PB")
                    self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 3, 30))
                b.press("BYPASS.Abort_PB")
                fed = False
                for _ in range(3000):
                    b.scan()
                    fed = fed or bool(b.g("BYPASS.Feed_Cmd")) or bool(b.g("BLENDER_XFR.SCH01_REFILL"))
                    if int(b.g("BYPASS.Phase")) == 0:
                        break
                self.assertEqual(int(b.g("BYPASS.Phase")), 0)
                self.assertFalse(fed)
                self.assertEqual((b.g("BYPASS.Purge_Complete"), b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason"))), (1, 0, 0))
                invariants(self, b)

    def test_abort_from_recovery_and_clean_release_clears_fault_code(self):
        b = self.running()
        b.scan(100)
        b.set("SIM_PLANT.Forced_Faults", 1 << 6)
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 7, 40))
        self.assertEqual(int(b.g("BYPASS.Fault_Reason")), 1)
        clear_faults(b)
        b.press("BYPASS.Abort_PB")
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 0, 120))
        self.assertEqual((b.g("BYPASS.Recovery_Required"), int(b.g("BYPASS.Fault_Reason")), b.g("BYPASS.Purge_Complete")), (0, 0, 1))
        self.assertFalse(b.g("BYPASS.Complete"), "an abort is not a normal completion")
        invariants(self, b)

    def test_abort_is_ignored_during_purge(self):
        b = self.running()
        b.scan(100)
        b.press("BYPASS.End_PB")
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 4, 120))
        b.press("BYPASS.Abort_PB")
        b.scan(5)
        self.assertEqual(int(b.g("BYPASS.Phase")), 4)
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 0, 120))
        self.assertEqual((b.g("BYPASS.Complete"), b.g("BYPASS.Purge_Complete")), (1, 1), "End still finishes as a normal completion")

    def test_line_clear_timeout_raises_fault_code_3(self):
        b = self.running()
        b.scan(100)
        b.set("BYPASS.Line_Clear_Timeout_SP", 6.0)
        b.set("BLENDER_XFR.WEIGHT_STABILITY_TIME_SP", 100.0)  # stability can never complete inside the timeout
        b.press("BYPASS.End_PB")
        self.assertTrue(until(b, lambda e: int(e.g("BYPASS.Phase")) == 7, 60))
        self.assertEqual((int(b.g("BYPASS.Fault_Reason")), b.g("BYPASS.Recovery_Required"), b.g("BYPASS.Feed_Cmd")), (3, 1, 0))
        invariants(self, b)


@unittest.skipIf(SKIP, "emulation skipped")
class ModeExclusion(unittest.TestCase):
    def test_bypass_blocks_campaign_and_cip_and_vessel_open(self):
        b = bypass_bench()
        b.set("BYPASS.Mode_Selected")
        b.set("BYPASS.Source_Hopper", 1)
        b.set("BYPASS.Destination", 1)
        b.scan(5)
        self.assertTrue(b.g("BYPASS.Mode_Granted"))
        b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
        b.set("BLENDER_XFR.SCH01_SELECTED", 1)
        b.set("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)
        b.scan(2)
        b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        b.scan(2)
        b.press("SPG_BLP_XFR.Start_PB")
        self.assertFalse(b.g("BLENDER_XFR.ENABLED"))
        for pb, enable in (("CIP_MODE.Start_PB", "CIP_MODE.Enable"), ("CIP_DRY.Start_PB", "CIP_DRY.Enable"), ("CIP_MODE.BDR01_Start_PB", "CIP_BDR01_VESSEL_OPEN"),
                           ("CIP_DRY.BDR02_Start_PB", "CIP_BDR02_VESSEL_OPEN")):
            b.press(pb)
            b.scan(3)
            self.assertFalse(b.g(enable), enable)
        invariants(self, b)

    def test_running_campaign_blocks_bypass_grant_and_is_unharmed_by_mode_selected(self):
        b = normal_bench()
        b.set("BYPASS.Mode_Selected")
        b.set("BYPASS.Source_Hopper", 2)
        b.set("BYPASS.Destination", 2)
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED") and e.scans > 100, 400))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT"), 199.5, places=1)
        self.assertEqual(b.g("BYPASS.Phase"), 0)
        invariants(self, b)

    def test_cip_running_blocks_bypass(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        b.set("CIP_MODE.SCH01_Include", 1)
        for c in CIRCUITS[1:]:
            b.set("CIP_MODE." + c, 0)
        b.set("CIP_MODE.All_Circuits_Select", 0)
        b.scan(3)
        b.press("CIP_MODE.Start_PB")
        b.scan(3)
        self.assertTrue(b.g("CIP_MODE.Enable"))
        b.set("BYPASS.Mode_Selected")
        b.set("BYPASS.Source_Hopper", 1)
        b.set("BYPASS.Destination", 1)
        b.scan(20)
        self.assertFalse(b.g("BYPASS.Mode_Granted"))
        invariants(self, b)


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
                 (("BDR02_Line_Include",), False, [4]), ((), True, [5])]
        for include, all_c, circuits in cases:
            with self.subTest(wet=include or "ALL"):
                b = Bench(dt_ms=200)
                b.start_sim_session()
                self.confirm_dry_all(b)  # wet line circuits reuse the hose confirmation (known coupling, see checkpoint doc W1)
                r = cip_run(b, "wet", include, all_c)
                self.assertEqual((r["available"], r["finished"], r["circuits"], r["fault"]), (1, True, circuits, 0))
                self.assertEqual([s[0] for s in r["states"] if s][:6], [2, 3, 4, 5, 1, 6])
                self.assertEqual(r["drains_open_during_wash"], 0)
                self.assertEqual(r["enable"], 0)
                invariants(self, b)

    def test_dry_cip_circuits_and_all_circuits(self):
        cases = [(("SCH01_Include",), False, [1]), (("SCH02_Include",), False, [2]), (("BDR01_Line_Include",), False, [3]),
                 (("BDR02_Line_Include",), False, [4]), ((), True, [5])]
        for include, all_c, circuits in cases:
            with self.subTest(dry=include or "ALL"):
                b = Bench(dt_ms=200)
                b.start_sim_session()
                r = cip_run(b, "dry", include, all_c)
                self.assertEqual((r["available"], r["finished"], r["circuits"], r["fault"]), (1, True, circuits, 0))
                self.assertEqual([s[0] for s in r["states"] if s][:4], [2, 3, 1, 6])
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
                    self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 400))
                    self.assertEqual(b.g("BLENDER_XFR.CAMPAIGN_INDEX"), 1, "exactly one history commit")
                    self.assertLessEqual(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT"), 1, "no duplicate accounting")
                    self.assertEqual((b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"), b.g("BLENDER_XFR.ACTIVE_REFILL_SOURCE"), b.g("SPG_BLP_XFR.Enabled")), (0, 0, 0))
                    rec = "BLENDER_XFR.CAMPAIGN_HISTORY[0]"
                    if action == "pause":
                        self.assertAlmostEqual(b.g(rec + ".CAMPAIGN_WEIGHT"), 199.5, places=1)
                        self.assertEqual(b.g(rec + ".COMPLETED_SUCCESSFULLY"), 1)
                    else:
                        self.assertEqual((b.g(rec + ".COMPLETED_SUCCESSFULLY"), b.g(rec + ".ABORT_REASON")), (0, 1))
                    invariants(self, b)

    def test_one_bag_spans_multiple_hopper_fills(self):
        b = Bench(dt_ms=100)
        b.start_sim_session(bag_mass=700.0)
        r = b.run_campaign(1, True, False, 1)
        self.assertEqual((r["sch01_conveys"], r["bags_completed"], r["history_commits"]), (2, 1, 1))
        self.assertAlmostEqual(r["campaign_weight"], 700.0, places=1)
        invariants(self, b)

    def test_route_confirmation_invalidated_by_any_route_change(self):
        b = Bench(dt_ms=100)
        b.start_sim_session()
        for tag, val in (("BLENDER_XFR.BLENDER_CONFIG", 1), ("BLENDER_XFR.SCH01_SELECTED", 1), ("BLENDER_XFR.BBU_BAGS_REQUESTED", 1)):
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
class BypassFuzz(unittest.TestCase):
    def test_random_operator_and_fault_sequences_hold_invariants(self):
        from adjuvants_scenarios import bypass_fuzz
        for seed in (1, 2, 3):
            with self.subTest(seed=seed):
                result = bypass_fuzz(seed)
                self.assertEqual(result["problems"], [], result["log_tail"])
                self.assertTrue(result["recovered"], result)


if __name__ == "__main__":
    unittest.main()
