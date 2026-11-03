"""HMI-style operator scenarios for the offline scan emulator (see plc_scan_emulator.py for scope and limits).

The bench only writes what an operator or engineer writes from the HMI: SIM session controls, campaign setup,
confirmations, Start/Pause/Resume/Abort, BAG LOADED/EMPTY, Last Bag commands, and engineering fault masks for the SIM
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
OWNERS = ("BLENDER_XFR.ENABLED", "CIP_MODE.Enable", "CIP_DRY.Enable")


class Bench(Emu):
    """Emulator plus always-on invariants counted on every scan."""

    out_violations = 0      # scans with any physical output point true
    owner_overlap = 0       # scans with more than one of campaign / wet CIP / dry CIP owning the system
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
        # Offline engineering fixture only; production defaults remain zero/off.
        self.set("CIP_ALK03_SPEED_SP", 20.0)
        self.set("CIP_ALK04_SPEED_SP", 20.0)
        self.set("CIP_LINE_DRY_RELEASED", 1)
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
    def operator_init(self, bags: dict[int, int], final: tuple[int, float] | None, convey_continue: bool = True) -> None:
        """SOO 2026-10-26 operator: `bags` normal bags per BBU, then Last Bag `final` = (hopper, target lb) or None."""
        self._plan = {1: bags.get(1, 0), 2: bags.get(2, 0)}
        self._loaded = {1: 0, 2: 0}
        self._was_active = {1: False, 2: False}
        self._final = final
        self._requested = False
        self._final_bags = 0
        self._cc = convey_continue

    def operator_step(self) -> None:
        """One scan of operator behavior: load a bag when the hopper is free, BAG EMPTY when the SIM bag is exhausted or the
        hopper is high, request Last Bag after the last normal bag is loaded, confirm, load the final bag, Convey and Continue."""
        phase = int(self.g("LAST_BAG.Phase"))
        final_hopper = int(self.g("LAST_BAG.Final_Hopper"))
        for n in (1, 2):
            active = bool(self.g(f"BLENDER_XFR.BBU0{n}_BAG_ACTIVE"))
            if active and not self._was_active[n]:
                if phase == 0:
                    self._loaded[n] += 1
                else:
                    self._final_bags += 1
            self._was_active[n] = active
            free = (not self.g(f"BLENDER_XFR.SCH0{n}_TRANSFER_READY") and int(self.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER")) != n
                    and self.g("BLENDER_XFR.CAMPAIGN_ACTIVE"))
            if phase == 0 and not active and free and self._loaded[n] < self._plan[n]:
                self.set(f"BLENDER_XFR.BBU0{n}_BAG_LOADED_PB")
            in_final = phase in (3, 4) and final_hopper == n
            exhausted = self.g(f"SIM_PLANT.BBU0{n}_Mass_Remaining") <= 0
            high = self.g(f"X01SCH0{n}_LS_LSH.High_TMR.DN")
            if active and self.g(f"BLENDER_XFR.BBU0{n}_MATERIAL_SEEN") and not self.g(f"BBU{n}_Bag_Empty"):
                if exhausted or (high and not in_final):
                    self.set(f"BBU{n}_Bag_Empty")
        if self._final and phase == 0 and not self._requested and self._loaded == self._plan and self.g("BLENDER_XFR.CAMPAIGN_ACTIVE"):
            self.set("LAST_BAG.Hopper", self._final[0])
            self.set("LAST_BAG.Target_Entry", self._final[1])
            self.set("LAST_BAG.Request_PB")
            self._requested = True
        if phase == 2 and self.g("LAST_BAG.Hopper_Empty"):
            self.set("LAST_BAG.Confirm_PB")
        if phase == 3:
            wait = int(self.g("LAST_BAG.Wait_Reason"))
            n = final_hopper
            if wait == 5 and not self.g(f"BLENDER_XFR.BBU0{n}_BAG_ACTIVE"):
                self.set(f"BLENDER_XFR.BBU0{n}_BAG_LOADED_PB")
            if self._cc and wait in (7, 8):
                self.set("LAST_BAG.Convey_Continue_PB")

    def state_snapshot(self) -> tuple:
        return (bits(self.g("BLENDER_XFR.STATES")), bits(self.g("SPG_BLP_XFR.STATES")), int(self.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER")), int(self.g("LAST_BAG.Phase")))

    def setup_campaign(self, dest: int, sch1: bool, sch2: bool) -> None:
        self.set("BLENDER_XFR.BLENDER_CONFIG", dest)
        self.set("BLENDER_XFR.SCH01_SELECTED", 1 if sch1 else 0)
        self.set("BLENDER_XFR.SCH02_SELECTED", 1 if sch2 else 0)
        self.scan(2)
        self.press("BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB")
        self.scan(1)

    # ------------------------------------------------------ counted campaign
    def run_campaign(self, dest: int, sch1: bool, sch2: bool, bags: dict[int, int], final: tuple[int, float] | None, max_s: float = 1500.0,
                     convey_continue: bool = True, pre=None) -> dict:
        self.setup_campaign(dest, sch1, sch2)
        self.operator_init(bags, final, convey_continue)
        started_idx = int(self.g("BLENDER_XFR.CAMPAIGN_INDEX"))
        self.press("SPG_BLP_XFR.Start_PB")
        trace: list = []
        last = None
        same_hopper = 0
        transferred_drop = 0
        prev_transferred = 0.0
        for _ in range(int(max_s * 1000 / self.dt)):
            self.operator_step()
            if pre:
                pre(self)
            self.scan()
            snap = self.state_snapshot()
            if snap != last:
                trace.append([round(self.scans * self.dt / 1000.0, 1), [list(snap[0]), list(snap[1]), snap[2], snap[3]]])
                last = snap
            owner = int(self.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
            if (owner == 1 and self.g("BLENDER_XFR.SCH01_REFILL")) or (owner == 2 and self.g("BLENDER_XFR.SCH02_REFILL")):
                same_hopper += 1
            tr = self.g("LAST_BAG.Transferred")
            if self.g("BLENDER_XFR.ENABLED") and tr < prev_transferred - 1e-6:
                transferred_drop += 1
            prev_transferred = tr
            if not self.g("BLENDER_XFR.ENABLED") and self.scans > 30 and bits(self.g("BLENDER_XFR.STATES")) == (0,):
                break
        idx = int(self.g("BLENDER_XFR.CAMPAIGN_INDEX"))
        rec = f"BLENDER_XFR.CAMPAIGN_HISTORY[{started_idx}]"
        return {
            "finished": bits(self.g("BLENDER_XFR.STATES")) == (0,) and not self.g("BLENDER_XFR.ENABLED"),
            "history_commits": idx - started_idx,
            "campaign_weight": round(self.g("BLENDER_XFR.CAMPAIGN_WEIGHT"), 2),
            "sch01_weight": round(self.g("BLENDER_XFR.SCH01_CAMPAIGN_WT"), 2),
            "sch02_weight": round(self.g("BLENDER_XFR.SCH02_CAMPAIGN_WT"), 2),
            "sch01_conveys": int(self.g("BLENDER_XFR.SCH01_CONVEY_COUNT")),
            "sch02_conveys": int(self.g("BLENDER_XFR.SCH02_CONVEY_COUNT")),
            "bags_completed": int(self.g("BLENDER_XFR.BBU_BAGS_COMPLETED")),
            "normal_bags_loaded": dict(self._loaded),
            "final_bags_loaded": self._final_bags,
            "final_target": round(self.g("LAST_BAG.Target"), 2),
            "final_transferred": round(self.g("LAST_BAG.Transferred"), 2),
            "final_remaining": round(self.g("LAST_BAG.Remaining"), 2),
            "hist_weight": round(self.g(rec + ".CAMPAIGN_WEIGHT"), 2),
            "hist_success": int(self.g(rec + ".COMPLETED_SUCCESSFULLY")),
            "both_lanes_scans": self.two_lane_scans,
            "same_hopper_refill_convey_scans": same_hopper,
            "transferred_decreases": transferred_drop,
            "out_violations": self.out_violations,
            "transitions": trace,
            "duration_s": round(self.scans * self.dt / 1000.0, 1),
        }


# name: (destination, SCH01, SCH02, normal bags per BBU, Last Bag (hopper, target))
ROUTES = {
    "SCH01_BDR01": (1, True, False, {1: 1}, (1, 150.0)), "SCH01_BDR02": (2, True, False, {1: 1}, (1, 150.0)),
    "SCH02_BDR01": (1, False, True, {2: 1}, (2, 150.0)), "SCH02_BDR02": (2, False, True, {2: 1}, (2, 150.0)),
    "BOTH_BDR01": (1, True, True, {1: 1, 2: 1}, (2, 150.0)), "BOTH_BDR02": (2, True, True, {1: 1, 2: 1}, (1, 150.0)),
}


def run_route(name: str, project_dir: Path | None = None, dt_ms: int = 100) -> dict:
    dest, s1, s2, bags, final = ROUTES[name]
    bench = Bench(dt_ms=dt_ms, project_dir=project_dir) if project_dir else Bench(dt_ms=dt_ms)
    bench.start_sim_session()
    return bench.run_campaign(dest, s1, s2, bags, final)


if __name__ == "__main__":
    for name in ROUTES:
        r = run_route(name)
        print(name, {k: v for k, v in r.items() if k != "transitions"})


# --------------------------------------------------------------------- CIP
CIRCUITS = ("SCH01_Include", "SCH02_Include", "BDR01_Line_Include", "BDR02_Line_Include")


def cip_run(b: Bench, kind: str, include: tuple[str, ...], all_circuits: bool = False, max_s: float = 900.0, confirm_dry_hose: bool = True) -> dict:
    """Run wet ('CIP_MODE') or dry ('CIP_DRY') CIP as the operator would; returns what happened."""
    cip = "CIP_MODE" if kind == "wet" else "CIP_DRY"
    for c in CIRCUITS:
        b.set(f"{cip}.{c}", 1 if c in include else 0)
    b.set(f"{cip}.All_Circuits_Select", 1 if all_circuits else 0)
    b.scan(3)
    if confirm_dry_hose and (all_circuits or any(c.startswith("BDR") for c in include)):
        b.press("CIP_DRY_HOSE_CONFIRM_PB" if kind == "dry" else "CIP_WET_HOSE_CONFIRM_PB")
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
def campaign_fuzz(seed: int, events: int = 70, spacing_s: float = 6.0) -> dict:
    """Random HMI presses and engineering faults against a running campaign (normal loading and Last Bag).

    Invariants are checked on every scan; afterwards the documented recovery (clear faults, Alarm Reset, Resume, then
    Abort + Accept if still stuck) must bring the campaign back to idle. Returns violation descriptions (empty = none).
    """
    import random

    rnd = random.Random(seed)
    b = Bench(dt_ms=100)
    b.start_sim_session(bag_mass=rnd.choice([120.0, 200.0, 600.0]))
    dest, s1, s2 = rnd.choice([(1, True, False), (2, False, True), (1, True, True), (2, True, True)])
    b.set("LAST_BAG.Max_Qty_SP", 500.0)
    b.setup_campaign(dest, s1, s2)
    b.press("SPG_BLP_XFR.Start_PB")
    b.scan(5)
    problems: list[str] = []
    log: list[str] = []
    state = {"tr": 0.0, "cw": 0.0, "paused_refill": 0, "final_refill": 0}

    def t():
        return f"t={b.scans / 10:.1f}"

    def check():
        enabled = b.g("BLENDER_XFR.ENABLED")
        tr, cw = b.g("LAST_BAG.Transferred"), b.g("BLENDER_XFR.CAMPAIGN_WEIGHT")
        if enabled and tr < state["tr"] - 1e-6:
            problems.append(f"Final Quantity Transferred decreased {state['tr']} -> {tr} {t()}")
        if enabled and cw < state["cw"] - 1e-6:
            problems.append(f"campaign weight decreased {state['cw']} -> {cw} {t()}")
        state["tr"], state["cw"] = (tr, cw) if enabled else (0.0, 0.0)
        if b.g("LAST_BAG.Remaining") < 0:
            problems.append(f"negative Remaining {t()}")
        owner = int(b.g("BLENDER_XFR.ACTIVE_CONVEY_HOPPER"))
        if (owner == 1 and b.g("BLENDER_XFR.SCH01_REFILL")) or (owner == 2 and b.g("BLENDER_XFR.SCH02_REFILL")):
            problems.append(f"same-hopper refill during its convey {t()}")
        refilling = b.g("BLENDER_XFR.SCH01_REFILL") or b.g("BLENDER_XFR.SCH02_REFILL") or b.g("BLENDER_XFR.SCH02_BGD_REFILL")
        state["paused_refill"] = state["paused_refill"] + 1 if (refilling and b.g("BLENDER_XFR.CAMPAIGN_PAUSED")) else 0
        if state["paused_refill"] == 3:
            problems.append(f"refill while paused {t()}")
        fh = int(b.g("LAST_BAG.Final_Hopper"))
        final_refill = int(b.g("LAST_BAG.Phase")) in (3, 4) and b.g(f"BLENDER_XFR.SCH0{fh}_REFILL") if fh in (1, 2) else False
        state["final_refill"] = state["final_refill"] + 1 if (final_refill and not b.g("LAST_BAG.Fill_Permitted")) else 0
        if state["final_refill"] == 3:
            problems.append(f"final refill without Fill_Permitted {t()}")

    actions = [("BLENDER_XFR.BBU01_BAG_LOADED_PB", 4), ("BLENDER_XFR.BBU02_BAG_LOADED_PB", 4), ("BBU1_Bag_Empty", 4), ("BBU2_Bag_Empty", 4),
               ("SPG_BLP_XFR.Pause_PB", 2), ("SPG_BLP_XFR.Resume_PB", 3), ("SPG_BLP_XFR.Abort_PB", 0.5), ("SPG_BLP_XFR.Accept_PB", 0.5),
               ("lastbag", 2), ("LAST_BAG.Confirm_PB", 3), ("LAST_BAG.Convey_Continue_PB", 3), ("LAST_BAG.Cancel_PB", 0.5),
               ("fault", 1.5), ("clearfault", 2), ("alarmreset", 2), ("wait", 6)]
    names = [a for a, w in actions for _ in range(int(max(1, w * 2)))]
    for _ in range(events):
        a = rnd.choice(names)
        log.append(f"{b.scans / 10:.0f}s {a} st={bits(b.g('BLENDER_XFR.STATES'))} lb={int(b.g('LAST_BAG.Phase'))}")
        if a == "fault":
            b.set("SIM_PLANT.Forced_Faults", 1 << rnd.choice([2, 3, 4, 5, 6, 9, 10]))
        elif a == "clearfault":
            b.set("SIM_PLANT.Forced_Faults", 0)
        elif a == "alarmreset":
            b.set("SPG_BLP_XFR.Alarm_Reset_PB", 1)
        elif a == "lastbag":
            b.set("LAST_BAG.Hopper", rnd.choice([1, 2]))
            b.set("LAST_BAG.Target_Entry", rnd.choice([40.0, 150.0, 450.0, 900.0]))
            b.set("LAST_BAG.Request_PB")
        elif a != "wait":
            b.set(a, 1)
        for _ in range(int(spacing_s * rnd.random() * 10) + 3):
            b.scan()
            check()
        b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
    recovered = False
    b.set("SIM_PLANT.Forced_Faults", 0)
    for step in range(60):
        if not b.g("BLENDER_XFR.ENABLED") and bits(b.g("BLENDER_XFR.STATES")) == (0,):
            recovered = True
            break
        b.set("SPG_BLP_XFR.Alarm_Reset_PB", 1)
        b.scan(5)
        b.set("SPG_BLP_XFR.Alarm_Reset_PB", 0)
        b.scan(10)
        if step < 20:
            b.set("SPG_BLP_XFR.Resume_PB", 1)
        else:
            b.set("SPG_BLP_XFR.Abort_PB", 1)
            b.scan(3)
            b.set("SPG_BLP_XFR.Accept_PB", 1)
        for _ in range(100):
            b.scan()
            check()
    if b.out_violations:
        problems.append(f"physical outputs energized in {b.out_violations} scans")
    if b.owner_overlap or b.two_lane_scans:
        problems.append(f"ownership overlap {b.owner_overlap} / two lanes {b.two_lane_scans}")
    return {"seed": seed, "problems": problems[:8], "recovered": recovered, "log_tail": log[-8:]}
