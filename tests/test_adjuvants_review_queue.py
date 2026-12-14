"""Executable resolutions for the old KNOWN_ISSUES review queue (items 1 to 16, see records/REVIEW_QUEUE_RESOLUTION_2026-10-06.md).

Static checks read the ladder text; dynamic checks run the offline scan emulator (an engineering aid, NOT a controller test).
Set ADJUVANTS_SKIP_EMULATION=1 to skip the dynamic checks.
"""
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PROJECT = ROOT / "Projects" / "Adjuvants (1100102682)"
LOGIC = PROJECT / "current" / "Adjuvants_current_logic.md"
HAVE = LOGIC.is_file()
SKIP = os.environ.get("ADJUVANTS_SKIP_EMULATION") == "1" or not HAVE

RUNG = re.compile(r"^Rung (\d+): (.*)$")
HEAD = re.compile(r"^### (.+?)  \(RLL\)")


def rungs():
    out, hdr = [], None
    for line in LOGIC.read_text(encoding="utf-8").splitlines():
        m = HEAD.match(line)
        if m:
            hdr = m.group(1)
            continue
        m = RUNG.match(line)
        if m and hdr:
            out.append((hdr, int(m.group(1)), m.group(2)))
    return out


def writers(tag):
    """Rungs with an output instruction targeting `tag` (OTE/OTL/OTU)."""
    pat = re.compile(r"\b(OTE|OTL|OTU)\(" + re.escape(tag) + r"\)")
    return [(h, n) for h, n, t in rungs() if pat.search(t)]


@unittest.skipUnless(HAVE, "logic dump missing")
class StaticQueue(unittest.TestCase):
    def test_item3_route_table_matches_hose_station(self):
        text = {(h, n): t for h, n, t in rungs()}
        valves = text[("Devices / Valves", 2)].replace(" ", "")  # spacing carries no meaning in neutral text
        sch1, sch2 = valves.split(",XIC(CONVEY_LANE2_CALL)")[0], "XIC(CONVEY_LANE2_CALL)" + valves.split(",XIC(CONVEY_LANE2_CALL)")[1]
        for lane, destination_valve, wanted in ((sch1, "BDR01_SELECTED", "X01VLV09"), (sch1, "BDR02_SELECTED", "X01VLV08"),
                                                (sch2, "BDR01_SELECTED", "X01VLV07"), (sch2, "BDR02_SELECTED", "X01VLV10")):
            leg = lane.split(f"XIC(BLENDER_XFR.{destination_valve})")[1].split(",")[0].split("]")[0]
            self.assertTrue(leg.startswith(f"XIC({wanted}_FYO.MO)"), (destination_valve, wanted, leg[:60]))
            for other in {"X01VLV07", "X01VLV08", "X01VLV09", "X01VLV10"} - {wanted}:
                self.assertIn(f"XIO({other}_FYO.MO)", leg)

    def test_item3_hose_proof_inputs_only_under_installed_switch_gate(self):
        proof = re.compile(r"X01VLV(07|08|09|10)_ZS_ZSC\.MI")
        for h, n, t in rungs():
            if proof.search(t) and h.startswith("MainProgram"):
                self.assertIn("HOSE_SWITCHES_INSTALLED", t, (h, n))

    def test_item5_item6_single_refill_source_value_makes_sch02_feeds_exclusive(self):
        text = {(h, n): t for h, n, t in rungs()}
        self.assertEqual(writers("BLENDER_XFR.SCH02_BGD_REFILL"), [("MainProgram / BLENDER_XFR", 84), ("MainProgram / DUAL_MODE_CONTROL", 3), ("MainProgram / DUAL_DISPATCH", 14)])
        self.assertIn('[XIO(DUAL_ACTIVE)JSR(BLENDER_XFR,0),XIC(DUAL_ACTIVE)JSR(DUAL_DISPATCH,0)]',text[("MainProgram / MainRoutine",3)])
        self.assertIn('EQ(DUAL_CAMPAIGN[0].ACTIVE_REFILL_SOURCE,3)',text[("MainProgram / DUAL_LANE_1",84)])
        self.assertIn('EQ(DUAL_CAMPAIGN[0].ACTIVE_REFILL_SOURCE,2)',text[("MainProgram / DUAL_LANE_1",83)])
        self.assertIn('EQ(DUAL_CAMPAIGN[1].ACTIVE_REFILL_SOURCE,3)',text[("MainProgram / DUAL_LANE_2",84)])
        self.assertIn('EQ(DUAL_CAMPAIGN[1].ACTIVE_REFILL_SOURCE,2)',text[("MainProgram / DUAL_LANE_2",83)])
        self.assertIn("EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,3)", text[("MainProgram / BLENDER_XFR", 84)])
        self.assertIn("EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,2)", text[("MainProgram / BLENDER_XFR", 83)])
        # SCH01 can only be fed from BBU01: its refill rung tests source 1 only (the bypass leg is an additional, mutually exclusive owner)
        self.assertNotIn("ACTIVE_REFILL_SOURCE,2)", text[("MainProgram / BLENDER_XFR", 82)])
        self.assertNotIn("ACTIVE_REFILL_SOURCE,3)", text[("MainProgram / BLENDER_XFR", 82)])
        self.assertNotIn("BGD", text[("MainProgram / BLENDER_XFR", 82)])

    def test_item5_shared_blower_has_one_writer_per_output(self):
        for tag in ("X01BLP01_M.MO", "X01BLP01_M.AR", "X01FAN01_M.MO"):
            self.assertEqual(len(writers(tag)), 1, (tag, writers(tag)))
        self.assertEqual(writers('SPG_BLP_XFR.Enabled'), [('MainProgram / BLENDER_XFR',145),('MainProgram / DUAL_MODE_CONTROL',3),('MainProgram / DUAL_DISPATCH',17),('MainProgram / DUAL_DISPATCH',25),('MainProgram / DUAL_DISPATCH',26)])
        text = {(h,n):t for h,n,t in rungs()}
        self.assertIn('[XIO(DUAL_ACTIVE)JSR(BLENDER_XFR,0),XIC(DUAL_ACTIVE)JSR(DUAL_DISPATCH,0)]',text[('MainProgram / MainRoutine',3)])
        self.assertTrue(text[('MainProgram / DUAL_DISPATCH',25)].startswith('EQ(DUAL_OWNER,1)'))
        self.assertTrue(text[('MainProgram / DUAL_DISPATCH',26)].startswith('EQ(DUAL_OWNER,2)'))

    def test_item7_bbu_door_and_bag_empty_inputs_are_gated_by_the_installed_switch_selector(self):
        probe = re.compile(r"X01BBU0[12]_(ZS_ZSC|AA_YC)\.(MI|High_TMR|Low_TMR)")
        for h, n, t in rungs():
            if h.startswith("MainProgram / BLENDER_XFR") and probe.search(t):
                self.assertIn("BBU_SWITCHES_INSTALLED", t, (h, n))
            if h in ("Devices / X01BBU01_ZS", "Devices / X01BBU02_ZS") and n == 3:
                self.assertTrue(t.startswith("XIC(BBU_SWITCHES_INSTALLED)"))

    def test_R6_setpoints_valid_requires_selected_airlock_auto_speed(self):
        text = {(h, n): t for h, n, t in rungs()}
        r3 = text[("MainProgram / BLENDER_XFR", 3)]
        self.assertIn("[XIO(BLENDER_XFR.SCH01_SELECTED) ,GT(X01ALK03_VFD.CMD_SPD.HA_SP,0.0) ]", r3)
        self.assertIn("[XIO(BLENDER_XFR.SCH02_SELECTED) ,GT(X01ALK04_VFD.CMD_SPD.HA_SP,0.0) ]", r3)
        readers = [(h, n) for h, n, t in rungs() if re.search(r'X(?:IC|IO)\((?:BLENDER_XFR|DUAL_CAMPAIGN\[[01]\])\.SEQUENCE_SETPOINTS_VALID\)',t)]
        self.assertEqual(len(readers), 3)
        self.assertEqual(set(readers), {("MainProgram / BLENDER_XFR", 4), ("MainProgram / DUAL_LANE_1", 4), ("MainProgram / DUAL_LANE_2", 4)}, "only each campaign Start permissive reads it")

    def test_item8_item9_timer_index_assignment(self):
        text = {(h, n): t for h, n, t in rungs()}
        r29 = text[("MainProgram / SPG_BLP_XFR", 29)]
        self.assertIn("MUL(SPG_BLP_XFR.TIMERS_PRE[11],1000,SPG_BLP_XFR.TIMERS[9].PRE)", r29)  # no-weight timer: TIMERS[9] from TIMERS_PRE[11]
        users_pre9 = {h for h, n, t in rungs() if "SPG_BLP_XFR.TIMERS_PRE[9]" in t and not h.startswith("MainProgram / SIM_")}
        self.assertTrue(all(h.startswith("Devices / ") or h == "MainProgram / SPG_BLP_XFR" for h in users_pre9), users_pre9)
        for h, n, t in rungs():
            if "SPG_BLP_XFR.TIMERS_PRE[9]" in t and h.startswith("Devices / "):
                self.assertRegex(t, r"MOVE\(SPG_BLP_XFR\.TIMERS_PRE\[9\],\w+\.ALM\.ATMR_SP\)")  # valve open/close alarm seconds only

    def test_item10_solimar_outputs_are_pulsed_and_lane_specific(self):
        text = {(h, n): t for h, n, t in rungs()}
        sch04, sch08 = text[("Devices / X01SCH04", 4)], text[("Devices / X01SCH08", 4)]
        self.assertIn("CONVEY_LANE1_CALL", sch04)
        self.assertIn("CONVEY_LANE2_CALL", sch08)
        for t in (sch04, sch08):
            self.assertIn("XIC(SPG_BLP_XFR.STATES.4)", t)
            self.assertIn("TON(", t)  # on/off pulse timers
            self.assertIn("On_Time_SP", t)
            self.assertIn("Off_Time_SP", t)


@unittest.skipIf(SKIP, "emulation skipped")
class DynamicQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global bits, sim_session, spg, outputs_off, alarm_reset, wait, step, run_until, normal_bench
        from adjuvants_scenarios import bits
        from test_adjuvants_hmi_procedure import sim_session, spg, outputs_off, alarm_reset, wait
        from test_adjuvants_scan_emulation import normal_bench, step, run_until

    def test_item1_item4_dual_hopper_priority_overlap_and_ownership(self):
        """Both BBUs loaded up front: SCH01 conveys first, the alternate hopper refills during a convey, strict alternation after."""
        b = normal_bench(route=(1, True, True), bags={1: 2, 2: 1}, final=None)
        order, overlap, same_hopper, both_lanes = [], 0, 0, 0
        for _ in range(4000):
            b.operator_step()
            b.scan()
            owner = int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if owner and (not order or order[-1] != owner):
                order.append(owner)
            if (owner == 1 and b.g("BLENDER_XFR.SCH02_REFILL")) or (owner == 2 and b.g("BLENDER_XFR.SCH01_REFILL")):
                overlap += 1
            if (owner == 1 and b.g("BLENDER_XFR.SCH01_REFILL")) or (owner == 2 and b.g("BLENDER_XFR.SCH02_REFILL")):
                same_hopper += 1
            both_lanes += 1 if (b.g("CONVEY_LANE1_CALL") and b.g("CONVEY_LANE2_CALL")) else 0
        self.assertEqual(order, [1, 2, 1], "SCH01 has startup priority, then strict alternation")
        self.assertGreater(overlap, 0, "opposite-hopper refill overlaps a convey")
        self.assertEqual((same_hopper, both_lanes), (0, 0), "never the same hopper, never two lanes")

    def test_item4_last_bag_ends_a_dual_hopper_campaign_when_one_hopper_has_no_more_work(self):
        b = normal_bench(route=(1, True, True), bags={1: 1, 2: 0}, final=(1, 100.0))
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED") and e.scans > 50, 900))
        self.assertEqual(int(b.g("BLENDER_XFR.BBU_BAGS_COMPLETED")), 1)
        self.assertEqual((int(b.g("BLENDER_XFR.CAMPAIGN_INDEX")), int(b.g("BLENDER_XFR.CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY"))), (1, 1))
        self.assertEqual(int(b.g("BLENDER_XFR.SCH02_CONVEY_COUNT")), 0)

    def test_item13_stop_is_a_hard_reset_with_no_purge_and_no_history(self):
        for where in ("refill", "convey"):
            with self.subTest(where):
                b = normal_bench()
                if where == "refill":
                    step(b, 12)
                else:
                    run_until(b, lambda e: spg(e) == (4,), 300)
                    step(b, 8)
                b.press("SPG_BLP_XFR.Stop_PB")
                step(b, 3)
                self.assertEqual((b.g("BLENDER_XFR.ENABLED"), b.g("BLENDER_XFR.CAMPAIGN_ACTIVE"), bits(b.g("BLENDER_XFR.STATES")), spg(b)), (0, 0, (0,), (0,)))
                for tag in ("X01BLP01_M.MO", "X01FAN01_M.MO", "X01ALK03_VFD.M.MO", "BLENDER_XFR.SCH01_REFILL"):
                    self.assertFalse(b.g(tag), tag)
                self.assertEqual(int(b.g("BLENDER_XFR.CAMPAIGN_INDEX")), 0, "Stop abandons the campaign: no history record is written")
                self.assertEqual(int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER")), 0)
                b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
                b.scan(2)
                self.assertTrue(b.g("BLENDER_XFR.CONFIG_VALID"), "a new campaign can be configured and started afterwards")

    def test_item2_high_pressure_alarm_in_convey_purges_then_resumes_and_accounts_once_per_convey(self):
        b = normal_bench()
        run_until(b, lambda e: spg(e) == (4,), 300)
        step(b, 5)
        b.set("SIM_PLANT.Forced_Faults", 1 << 4)
        seen = []
        for _ in range(300):
            b.operator_step()
            b.scan()
            if not seen or seen[-1] != spg(b):
                seen.append(spg(b))
        self.assertEqual(seen[:4], [(4,), (5,), (1,), (0,)], "convey stops, purges, returns to idle")
        b.set("SIM_PLANT.Forced_Faults", 0)
        step(b, 30)
        alarm_reset(b)
        done = run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600)
        self.assertTrue(done)
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 349.5, places=1, msg="200 lb bag (split over two conveys) plus 150 lb Last Bag")
        self.assertGreaterEqual(int(b.g("BLENDER_XFR.SCH01_CONVEY_COUNT")), 3)
        self.assertEqual(int(b.g("BLENDER_XFR.CAMPAIGN_INDEX")), 1)

    def test_item2_finding_H1_hihi_pressure_goes_to_purge_not_to_state_6(self):
        """CHARACTERIZATION of current behavior (finding H1, decision needed): a high-high pressure alarm drops the call timer
        (SPG_BLP_XFR r22 needs XIO(aa_high_pressure_alm)), so TRANS.6 (purge) fires within a scan, long before the 3 s
        TRANS.7 timer could enter the programmed high-pressure state 6. If the engineer restores state 6 this test must change."""
        b = normal_bench()
        run_until(b, lambda e: spg(e) == (4,), 300)
        step(b, 5)
        b.set("SIM_PLANT.P_Air", 13.0)  # SIM page: pushes simulated line pressure above X01BLP01_PT.HIHIALM.SP (12.0)
        states = []
        for _ in range(600):
            b.operator_step()
            b.scan()
            if not states or states[-1] != spg(b):
                states.append(spg(b))
        self.assertEqual(states[:3], [(4,), (5,), (1,)])
        self.assertNotIn((6,), states)

    def test_R6_zero_airlock_auto_speed_blocks_start_only_for_selected_hoppers(self):
        b = sim_session()
        def configure(s1, s2):
            b.set("BLENDER_XFR.BLENDER_CONFIG", 1)
            b.set("BLENDER_XFR.SCH01_SELECTED", s1)
            b.set("BLENDER_XFR.SCH02_SELECTED", s2)
            b.scan(2)
            b.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
            b.scan(2)
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 0.0)
        configure(1, 0)
        self.assertEqual((b.g("BLENDER_XFR.SEQUENCE_SETPOINTS_VALID"), b.g("BLENDER_XFR.CONFIG_VALID")), (0, 0))
        b.press("SPG_BLP_XFR.Start_PB")
        b.scan(5)
        self.assertEqual(b.g("BLENDER_XFR.ENABLED"), 0)
        configure(0, 1)  # SCH02 only: ALK03 at 0 Hz is irrelevant
        self.assertEqual((b.g("BLENDER_XFR.SEQUENCE_SETPOINTS_VALID"), b.g("BLENDER_XFR.CONFIG_VALID")), (1, 1))
        b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 0.0)
        configure(0, 1)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 0)
        configure(1, 1)  # both selected: either airlock at 0 blocks
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 0)
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 30.0)
        b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 30.0)
        b.scan(3)
        self.assertEqual(b.g("BLENDER_XFR.CONFIG_VALID"), 1)

    def test_R6_only_the_start_permissive_reads_the_new_term(self):
        """R6 does nothing mid-campaign. An unselected hopper's airlock speed is irrelevant to a running campaign; zeroing the SELECTED
        airlock during a convey stops the convey and the campaign pauses in recovery (existing behavior, not caused by R6)."""
        b = normal_bench()  # SCH01 only
        run_until(b, lambda e: spg(e) == (4,), 300)
        b.set("X01ALK04_VFD.CMD_SPD.HA_SP", 0.0)  # SCH02 airlock, not selected
        self.assertEqual(b.g("BLENDER_XFR.SEQUENCE_SETPOINTS_VALID"), 1)
        self.assertTrue(run_until(b, lambda e: not e.g("BLENDER_XFR.ENABLED"), 600))
        self.assertAlmostEqual(b.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 349.5, places=1)
        b = normal_bench()
        run_until(b, lambda e: spg(e) == (4,), 300)
        b.set("X01ALK03_VFD.CMD_SPD.HA_SP", 0.0)
        step(b, 2)
        self.assertEqual((b.g("BLENDER_XFR.SEQUENCE_SETPOINTS_VALID"), b.g("BLENDER_XFR.ENABLED"), b.g("BLENDER_XFR.ABORT_PENDING")), (0, 1, 0))

    def test_item10_solimar_pulses_only_during_own_lane_convey(self):
        for route, tag, other in (((1, True, False), "X01SCH04_FYO.MO", "X01SCH08_FYO.MO"), ((2, False, True), "X01SCH08_FYO.MO", "X01SCH04_FYO.MO")):
            with self.subTest(tag):
                b = normal_bench(route, final=(1 if route[1] else 2, 150.0))
                edges, last, outside, other_edges = 0, 0, 0, 0
                for _ in range(5000):
                    b.operator_step()
                    b.scan()
                    v = int(b.g(tag))
                    edges += 1 if v != last else 0
                    last = v
                    outside += 1 if (v and spg(b) != (4,)) else 0
                    other_edges += int(b.g(other))
                    if not b.g("BLENDER_XFR.ENABLED") and b.scans > 50:
                        break
                self.assertGreaterEqual(edges, 4, "pulses (on and off) during the convey")
                self.assertEqual((outside, other_edges), (0, 0))

    def cip_timeline(self, kind, include, all_c=False):
        from adjuvants_scenarios import CIRCUITS
        b = sim_session()
        cip = "CIP_MODE" if kind == "wet" else "CIP_DRY"
        for c in CIRCUITS:
            b.set(f"{cip}.{c}", 1 if c in include else 0)
        b.set(f"{cip}.All_Circuits_Select", 1 if all_c else 0)
        b.scan(3)
        if all_c or any(c.startswith("BDR") for c in include):
            b.press("CIP_DRY_HOSE_CONFIRM_PB" if kind=='dry' else "CIP_WET_HOSE_CONFIRM_PB")
            b.scan(2)
        b.press(f"{cip}.Start_PB")
        rows = []
        for _ in range(9000):
            s = bits(b.g(f"{cip}.STATES"))
            if s == (3,) and kind == "wet":
                b.set("CIP_MODE.Water_On_Ack_PB")
            if s == (5,) and kind == "wet" and not b.g("CIP_MODE.WATER_OFF_OK"):
                b.set("CIP_MODE.Water_Off_Ack_PB")
            if s == (6,):
                b.set(f"{cip}.Complete_Ack_PB")
            b.scan()
            # State and outputs must come from the same completed scan.
            rows.append({"state": bits(b.g(f"{cip}.STATES")), "circuit":int(b.g(f"{cip}.ACTIVE_CIRCUIT")), "bfv01": int(b.g("X01BFV01_FYO.MO")), "bfv01_open": int(b.g("X01BFV01_ZSO.MI")), "bfv03": int(b.g("X01BFV03_FYO.MO")),
                         "bfv03_open": int(b.g("X01BFV03_ZSO.MI")), "water_off_ok": int(b.g("CIP_MODE.WATER_OFF_OK")), "vlv11": int(b.g("X01VLV11_FYO.MO")),
                         "vlv12": int(b.g("X01VLV12_FYO.MO")), "valves_ok": int(b.g(f"{cip}.CIRCUIT_VALVES_OK"))})
            if s == (0,) and len(rows) > 50:
                break
        self.assertTrue(any(r['state']==(6,) for r in rows),'cycle must complete, not merely return idle')
        return rows

    def test_item15_wet_cip_drain_rules(self):
        for include, drain in ((("SCH01_Include",), "bfv01"), (("SCH02_Include",), "bfv03"), (("BDR01_Line_Include",), "bfv01"), (("BDR02_Line_Include",), "bfv03")):
            with self.subTest(include):
                rows = self.cip_timeline("wet", include)
                wrong = "bfv03" if drain == "bfv01" else "bfv01"
                self.assertTrue(any(r[drain] for r in rows), "selected drain opens")
                self.assertFalse(any(r[wrong] for r in rows), "only the selected circuit's drain opens")
                for r in rows:
                    if r[drain]:
                        if include[0].startswith('BDR'):
                            self.assertEqual(r["state"], (5,), "line drain only after fill/flush")
                            self.assertTrue(r["water_off_ok"], "line drain only after water-off")
                        else:
                            self.assertIn(r['state'],((2,),(3,),(4,),(5,)),'hopper drain stays open through positioning/wash/drain')
                self.assertTrue(any(r["state"] == (2,) and r["valves_ok"] for r in rows), "route valves proven before water-on acknowledgment")
                first_ack_state = next(i for i, r in enumerate(rows) if r["state"] == (3,))
                self.assertTrue(rows[first_ack_state]["valves_ok"])
                for r in rows:
                    if r["state"] in ((6,), (0,)):
                        self.assertEqual((r["bfv01"], r["bfv03"], r["bfv01_open"], r["bfv03_open"]), (0, 0, 0, 0), "drains closed before completion")

    def test_item15_all_circuits_wet_is_sequential_pair_order(self):
        rows = self.cip_timeline("wet", (), all_c=True)
        self.assertTrue(any(r["bfv01"] for r in rows) and any(r["bfv03"] for r in rows))
        self.assertFalse(any(r["bfv01"] and r["bfv03"] for r in rows), "only the active circuit drain opens")
        self.assertEqual(list(dict.fromkeys(r['circuit'] for r in rows if r['circuit'])),[1,3,2,4])

    def test_item15_dry_cip_closes_drains_and_opens_only_selected_line_vessel(self):
        for include, all_c in ((("SCH01_Include",), False), (("BDR01_Line_Include",), False), ((), True)):
            with self.subTest(include or "ALL"):
                rows = self.cip_timeline("dry", include, all_c)
                for r in rows:
                    active=r['state'] in ((2,),(3,),(4,))
                    self.assertEqual((r["bfv01"], r["bfv03"], r["vlv11"], r["vlv12"]), (0,0,int(active and r['circuit']==3),int(active and r['circuit']==4)))


if __name__ == "__main__":
    unittest.main()
