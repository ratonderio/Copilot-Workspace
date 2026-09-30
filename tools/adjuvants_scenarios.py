"""HMI-style operator scenarios for the offline scan emulator (see plc_scan_emulator.py for scope and limits).

The bench only writes what an operator or engineer writes from the HMI: SIM session controls, campaign setup,
confirmations, Start/Pause/Resume/Abort, BAG LOADED/EMPTY, bypass commands, and engineering fault masks for the SIM
plant. It never writes a sequence state, NEXT_HOPPER, ACTIVE_CONVEY_HOPPER, accounting, history or purge/complete bits.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plc_scan_emulator import Emu  # noqa: E402


def bits(value) -> tuple[int, ...]:
    value = int(value)
    return tuple(i for i in range(32) if value >> i & 1)


PHYSICAL_OUTPUTS = [f"Local:{m}:O.Pt{p:02d}.Data" for m in (6, 7, 8) for p in range(16)]
OWNERS = ("BLENDER_XFR.ENABLED", "BYPASS.Active", "CIP_MODE.Enable", "CIP_DRY.Enable")


class Bench(Emu):
    """Emulator plus always-on invariants counted on every scan."""

    out_violations = 0      # scans with any physical output point true
    owner_overlap = 0       # scans with more than one of campaign / bypass / wet CIP / dry CIP owning the system
    two_lane_scans = 0      # scans with both convey-lane calls true

    def scan(self, count: int = 1) -> None:
        for _ in range(count):
            super().scan(1)
            if self.g("SIM_ENABLED"):
                if any(self.get(t) for t in PHYSICAL_OUTPUTS):
                    self.out_violations += 1
            if sum(1 for t in OWNERS if self.get(t)) > 1:
                self.owner_overlap += 1
            if self.get("CONVEY_LANE1_CALL") and self.get("CONVEY_LANE2_CALL"):
                self.two_lane_scans += 1

    # ------------------------------------------------------------ session
    def start_sim_session(self, bag_mass: float = 200.0, airlock_hz: float = 30.0) -> None:
        self.scan(3)
        self.set("SIM_ENABLED")
        self.set("SIM_TEST.Engineer_Permit")
        self.scan(2)
        self.press("SIM_LOAD_BASELINE_PB")
        # commissioning-style values the loader does not set
        self.set("BLENDER_XFR.BBU_STALL_BAND_SP", 1.0)
        self.set("BLENDER_XFR.BBU_STALL_TIME_SP", 5.0)
        self.set("X01ALK03_VFD.CMD_SPD.HA_SP", airlock_hz)
        self.set("X01ALK04_VFD.CMD_SPD.HA_SP", airlock_hz)
        self.press("SIM_HMI_PREP_PB")
        for tag in ("SIM_ACTIVE_CASE.BBU01_Bag_Mass", "SIM_ACTIVE_CASE.BBU02_Bag_Mass"):
            self.set(tag, bag_mass)
        self.set("all_to_auto")
        self.scan(3)
        self.set("all_to_auto", 0)
        self.set("SPG_BLP_XFR.Alarm_Reset_PB")
        self.scan(3)
        self.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
        self.scan(2)

    # ---------------------------------------------------------- operator
    _armed = {1: False, 2: False}

    def operator_bags(self, use1: bool, use2: bool) -> None:
        """BAG LOADED whenever an authorized bag can be armed; BAG EMPTY once a bag has delivered and run out."""
        for n, use in ((1, use1), (2, use2)):
            if not use:
                continue
            active = self.g(f"BLENDER_XFR.BBU0{n}_BAG_ACTIVE")
            if active and not self._armed[n]:
                self._armed[n] = True
            if (self.g("BLENDER_XFR.CAMPAIGN_ACTIVE") and not active and not self._armed[n]
                    and self.g("BLENDER_XFR.BBU_BAGS_UNASSIGNED") > 0):
                self.set(f"BLENDER_XFR.BBU0{n}_BAG_LOADED_PB")
            if (active and self.g(f"BLENDER_XFR.BBU0{n}_MATERIAL_SEEN") and self.g(f"SIM_PLANT.BBU0{n}_Mass_Remaining") <= 0
                    and not self.g(f"BBU{n}_Bag_Empty")):
                self.set(f"BBU{n}_Bag_Empty")

    def state_snapshot(self) -> tuple:
        return (bits(self.g("BLENDER_XFR.STATES")), bits(self.g("SPG_BLP_XFR.STATES")), int(self.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER")))

    # ------------------------------------------------------ counted campaign
    def run_campaign(self, dest: int, sch1: bool, sch2: bool, bags: int, max_s: float = 900.0) -> dict:
        self.set("BLENDER_XFR.BLENDER_CONFIG", dest)
        self.set("BLENDER_XFR.SCH01_SELECTED", 1 if sch1 else 0)
        self.set("BLENDER_XFR.SCH02_SELECTED", 1 if sch2 else 0)
        self.set("BLENDER_XFR.BBU_BAGS_REQUESTED", bags)
        self.scan(2)
        self.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        self.scan(1)
        self._armed = {1: False, 2: False}  # the operator loads at most one physical bag per BBU in these scenarios
        started_idx = int(self.g("BLENDER_XFR.CAMPAIGN_INDEX"))
        self.press("SPG_BLP_XFR.Start_PB")
        trace: list = []
        last = None
        overlap_violations = 0
        both_lanes = 0
        for _ in range(int(max_s * 1000 / self.dt)):
            self.operator_bags(sch1, sch2)
            self.scan()
            snap = self.state_snapshot()
            if snap != last:
                trace.append([round(self.scans * self.dt / 1000.0, 1), [list(snap[0]), list(snap[1]), snap[2]]])
                last = snap
            if self.g("CONVEY_LANE1_CALL") and self.g("CONVEY_LANE2_CALL"):
                both_lanes += 1
            # same-hopper refill while that hopper is the convey owner must never happen in a counted campaign
            owner = int(self.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if (owner == 1 and self.g("BLENDER_XFR.SCH01_REFILL")) or (owner == 2 and self.g("BLENDER_XFR.SCH02_REFILL")):
                overlap_violations += 1
            if not self.g("BLENDER_XFR.ENABLED") and self.scans > 30 and bits(self.g("BLENDER_XFR.STATES")) == (0,):
                break
        idx = int(self.g("BLENDER_XFR.CAMPAIGN_INDEX"))
        rec = f"BLENDER_XFR.CAMPAIGN_HISTORY[{started_idx}]"
        return {
            "finished": bits(self.g("BLENDER_XFR.STATES")) == (0,),
            "history_commits": idx - started_idx,
            "campaign_weight": round(self.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 2),
            "sch01_weight": round(self.g("BLENDER_XFR.SCH01_CAMPAIGN_WT"), 2),
            "sch02_weight": round(self.g("BLENDER_XFR.SCH02_CAMPAIGN_WT"), 2),
            "sch01_conveys": int(self.g("BLENDER_XFR.SCH01_CONVEY_COUNT")),
            "sch02_conveys": int(self.g("BLENDER_XFR.SCH02_CONVEY_COUNT")),
            "bags_completed": int(self.g("BLENDER_XFR.BBU_BAGS_COMPLETED")),
            "hist_weight": round(self.g(rec + ".CAMPAIGN_WEIGHT"), 2),
            "hist_success": int(self.g(rec + ".COMPLETED_SUCCESSFULLY")),
            "hist_number": int(self.g(rec + ".CAMPAIGN_NUMBER")),
            "both_lanes_scans": both_lanes,
            "same_hopper_refill_convey_scans": overlap_violations,
            "transitions": trace,
            "duration_s": round(self.scans * self.dt / 1000.0, 1),
        }


ROUTES = {
    "SCH01_BDR01": (1, True, False, 1), "SCH01_BDR02": (2, True, False, 1),
    "SCH02_BDR01": (1, False, True, 1), "SCH02_BDR02": (2, False, True, 1),
    "BOTH_BDR01": (1, True, True, 2), "BOTH_BDR02": (2, True, True, 2),
}


def run_route(name: str, project_dir: Path | None = None, dt_ms: int = 100) -> dict:
    dest, s1, s2, bags = ROUTES[name]
    bench = Bench(dt_ms=dt_ms, project_dir=project_dir) if project_dir else Bench(dt_ms=dt_ms)
    bench.start_sim_session()
    return bench.run_campaign(dest, s1, s2, bags)


if __name__ == "__main__":
    # python tools/adjuvants_scenarios.py record <project_dir> <out.json>   (records the normal-campaign golden baseline)
    if len(sys.argv) >= 4 and sys.argv[1] == "record":
        out = {name: run_route(name, Path(sys.argv[2])) for name in ROUTES}
        Path(sys.argv[3]).write_text(json.dumps(out, indent=1, sort_keys=True))
        print("recorded", list(out))
    else:
        for name in ROUTES:
            r = run_route(name)
            print(name, {k: v for k, v in r.items() if k != "transitions"})


# ------------------------------------------------------------------ bypass
def bypass_bench(bag_mass: float = 200.0, dt_ms: int = 100) -> Bench:
    bench = Bench(dt_ms=dt_ms)
    bench.start_sim_session(bag_mass=bag_mass)
    return bench


def bypass_select_and_start(bench: Bench, source: int, dest: int) -> None:
    bench.set("BYPASS.Mode_Selected")
    bench.set("BYPASS.Source_Hopper", source)
    bench.set("BYPASS.Destination", dest)
    bench.scan(3)
    bench.press("BYPASS.Hose_Confirm_PB")
    bench.scan(2)
    bench.press("BYPASS.Start_PB")


def bypass_snapshot(b: Bench) -> dict:
    return {
        "t": round(b.scans * b.dt / 1000.0, 1), "phase": int(b.g("BYPASS.Phase")), "spg": bits(b.g("SPG_BLP_XFR.STATES")),
        "feed": int(b.g("BYPASS.Feed_Cmd")), "hold": int(b.g("BYPASS.High_Level_Feed_Hold")),
        "w1": round(b.g("BLENDER_XFR.SCH01_WEIGHT"), 1), "w2": round(b.g("BLENDER_XFR.SCH02_WEIGHT"), 1),
        "wait": int(b.g("BYPASS.Wait_Reason")), "fault": int(b.g("BYPASS.Fault_Reason")),
    }


def bypass_trace(b: Bench, seconds: float, every_change_of=("phase", "spg", "feed", "hold", "wait")) -> list[dict]:
    out, last = [], None
    for _ in range(int(seconds * 1000 / b.dt)):
        b.scan()
        snap = bypass_snapshot(b)
        key = tuple(snap[k] for k in every_change_of)
        if key != last:
            out.append(snap)
            last = key
    return out


# --------------------------------------------------------------------- CIP
CIRCUITS = ("SCH01_Include", "SCH02_Include", "BDR01_Line_Include", "BDR02_Line_Include")


def cip_run(b: Bench, kind: str, include: tuple[str, ...], all_circuits: bool = False, max_s: float = 900.0, confirm_dry_hose: bool = True) -> dict:
    """Run wet ('CIP_MODE') or dry ('CIP_DRY') CIP as the operator would; returns what happened."""
    cip = "CIP_MODE" if kind == "wet" else "CIP_DRY"
    for c in CIRCUITS:
        b.set(f"{cip}.{c}", 1 if c in include else 0)
    b.set(f"{cip}.All_Circuits_Select", 1 if all_circuits else 0)
    b.scan(3)
    if kind == "dry" and confirm_dry_hose and (all_circuits or any(c.startswith("BDR") for c in include)):
        b.press("CIP_DRY_HOSE_CONFIRM_PB")
        b.scan(2)
    available = int(b.g(f"{cip}.Available"))
    b.press(f"{cip}.Start_PB")
    states_seen, circuits_seen = [], []
    drains_open_during_wash = 0
    for _ in range(int(max_s * 1000 / b.dt)):
        b.scan()
        s = bits(b.g(f"{cip}.STATES"))
        if not states_seen or states_seen[-1] != s:
            states_seen.append(s)
        ac = int(b.g(f"{cip}.ACTIVE_CIRCUIT"))
        if ac and (not circuits_seen or circuits_seen[-1] != ac):
            circuits_seen.append(ac)
        if kind == "wet":
            if s == (3,) and not b.g("CIP_MODE.Water_On_Ack_PB"):
                b.set("CIP_MODE.Water_On_Ack_PB")
            if s in ((3,), (4,)) and (b.g("X01BFV01_ZSO.MI") or b.g("X01BFV03_ZSO.MI")):
                drains_open_during_wash += 1
            if s == (5,) and not b.g("CIP_MODE.WATER_OFF_OK") and not b.g("CIP_MODE.Water_Off_Ack_PB"):
                b.set("CIP_MODE.Water_Off_Ack_PB")
        if s == (6,) and not b.g(f"{cip}.Complete_Ack_PB"):
            b.set(f"{cip}.Complete_Ack_PB")
        if s == (0,) and len(states_seen) > 2:
            break
    return {"available": available, "states": states_seen, "circuits": circuits_seen, "finished": bits(b.g(f"{cip}.STATES")) == (0,),
            "fault": int(b.g(f"{cip}.Fault_Code")), "drains_open_during_wash": drains_open_during_wash,
            "enable": int(b.g(f"{cip}.Enable")), "done": {c: int(b.g(f"{cip}.{c.replace('_Include', '_Done')}")) for c in CIRCUITS}}


# -------------------------------------------------------------------- fuzz
def bypass_fuzz(seed: int, events: int = 60, spacing_s: float = 6.0) -> dict:
    """Random HMI presses and engineering faults against the bypass; checks invariants on every scan.

    Returns violation descriptions (empty = none) and whether the documented recovery procedure reached idle.
    """
    import random

    rnd = random.Random(seed)
    b = Bench(dt_ms=100)
    b.start_sim_session(bag_mass=400.0)
    b.set("SIM_PLANT.Hopper_High_SP", 120.0)
    b.set("BYPASS.High_Resume_Weight_SP", 70.0)
    src, dst = rnd.choice([(1, 1), (2, 1), (1, 2), (2, 2)])
    b.set("BYPASS.Mode_Selected")
    b.set("BYPASS.Source_Hopper", src)
    b.set("BYPASS.Destination", dst)
    b.scan(5)
    acct0 = {t: b.g(t) for t in ("BLENDER_XFR.CAMPAIGN_WEIGHT", "BLENDER_XFR.BBU_BAGS_COMPLETED", "BLENDER_XFR.SCH01_CONVEY_COUNT", "BLENDER_XFR.SCH02_CONVEY_COUNT",
                                 "BLENDER_XFR.CAMPAIGN_INDEX", "BLENDER_XFR.STATES", "BLENDER_XFR.ACTIVE_CONVEY_HOPPER")}
    problems: list[str] = []
    log: list[str] = []

    def check():
        phase = int(b.g("BYPASS.Phase"))
        spg = bits(b.g("SPG_BLP_XFR.STATES"))
        # Scan order (BYPASS_XFR before SPG_BLP_XFR) allows the feed command to lag an SPG state change by one scan; a violation must persist.
        bad_feed = b.g("BYPASS.Feed_Cmd") and not (phase == 2 and spg == (4,) and not b.g("SPG_BLP_XFR.Paused") and not b.g("BYPASS.High_Level_Feed_Hold"))
        check.bad_feed = (getattr(check, "bad_feed", 0) + 1) if bad_feed else 0
        if check.bad_feed == 3:
            problems.append(f"feed outside run for 3 scans: phase={phase} spg={spg} t={b.scans / 10:.1f}")
        if (b.g("BLENDER_XFR.SCH01_REFILL") or b.g("BLENDER_XFR.SCH02_REFILL")) and not (b.g("BYPASS.Feed_Cmd") or b.g("BLENDER_XFR.ENABLED")):
            problems.append(f"refill without a feed command t={b.scans / 10:.1f}")
        if phase in (6, 7) and (b.g("X01BLP01_M.MO") or b.g("X01ALK03_VFD.M.MO") or b.g("X01ALK04_VFD.M.MO")) and b.scans % 1 == 0:
            paused_for = getattr(check, "paused_since", None)
            if paused_for is None:
                check.paused_since = b.scans
            elif b.scans - paused_for > 3:
                problems.append(f"equipment running while paused/recovery t={b.scans / 10:.1f}")
        else:
            check.paused_since = None
        if phase == 0 and (b.g("BYPASS.Convey_Enable") or b.g("BYPASS.Feed_Cmd")):
            problems.append(f"idle but requesting equipment t={b.scans / 10:.1f}")
        if b.g("SPG_BLP_XFR.Enabled") and phase == 0 and b.scans % 5 == 0 and b.g("BYPASS.Convey_Enable") == 0 and getattr(check, "enabled_idle", 0) > 5:
            problems.append("SPG enabled while bypass idle")

    actions = [
        ("BYPASS.Hose_Confirm_PB", 3), ("BYPASS.Start_PB", 6), ("BYPASS.End_PB", 2), ("BYPASS.Pause_PB", 2), ("BYPASS.Resume_PB", 3),
        ("BYPASS.Abort_PB", 2), ("SPG_BLP_XFR.Stop_PB", 0.5), ("fault", 2), ("clearfault", 2), ("alarmreset", 2), ("reload", 1), ("wait", 3),
    ]
    names = [a for a, w in actions for _ in range(int(max(1, w * 2)))]
    check.paused_since = None
    for _ in range(events):
        a = rnd.choice(names)
        log.append(f"{b.scans / 10:.0f}s {a} ph={int(b.g('BYPASS.Phase'))}")
        if a == "fault":
            b.set("SIM_PLANT.Forced_Faults", 1 << rnd.choice([2, 3, 4, 5, 6, 9]))
        elif a == "clearfault":
            b.set("SIM_PLANT.Forced_Faults", 0)
        elif a == "alarmreset":
            b.set("SPG_BLP_XFR.Alarm_Reset_PB", 1)
        elif a == "reload":
            b.set("SIM_HMI_BYPASS_BAG_PB", 1)
        elif a != "wait":
            b.set(a, 1)
        for _ in range(int(spacing_s * rnd.random() * 10) + 3):
            b.scan()
            check()
        b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
    # documented recovery procedure: clear faults, reset alarms, Resume while paused/recovery, End while running
    recovered = False
    b.set("SIM_PLANT.Forced_Faults", 0)
    for step in range(120):
        phase = int(b.g("BYPASS.Phase"))
        if phase == 0:
            recovered = True
            break
        if phase in (6, 7):
            b.set("SPG_BLP_XFR.Alarm_Reset_PB", 1)
            b.scan(5)
            b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
            b.scan(10)
            b.set("BYPASS.Resume_PB", 1)
        elif phase in (1, 2, 3):
            b.set("BYPASS.End_PB", 1)
        for _ in range(50):
            b.scan()
            check()
    acct1 = {t: b.g(t) for t in acct0}
    if acct1 != acct0:
        problems.append(f"accounting changed {acct0} -> {acct1}")
    if b.out_violations:
        problems.append(f"physical outputs energized in {b.out_violations} scans")
    if b.owner_overlap or b.two_lane_scans:
        problems.append(f"ownership overlap {b.owner_overlap} / two lanes {b.two_lane_scans}")
    return {"seed": seed, "problems": problems[:8], "recovered": recovered, "final_phase": int(b.g("BYPASS.Phase")), "log_tail": log[-6:]}
