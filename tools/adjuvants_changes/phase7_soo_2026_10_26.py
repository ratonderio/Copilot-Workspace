"""Phase 7 (2026-10-29): align Adjuvants_current.L5X with the customer SOO draft of 26 Oct 2026.

Run against the promoted 2026-10-29 Studio export after phase6 (R6) has been re-applied, then
tools/regen_adjuvants_exports.py. Plan and rationale: records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md.

A. Remove the Direct Discharge Bypass (no longer desired): routine BYPASS_XFR, UDT SPG_BYPASS_CONTROL, tags BYPASS
   and SIM_HMI_BYPASS_BAG_PB, and every bypass leg in other rungs. CONVEY_LANE1_CALL / CONVEY_LANE2_CALL / OP_PAUSED
   are kept as campaign-only status (they have many device readers); OPERATION_MODE keeps its display role.
B. Normal campaign (SOO section 1/4): assigned hoppers must be empty (load cell <= Empty Hopper Weight) to Start; convey
   ends at <= Empty Hopper Weight; BAG EMPTY is the only normal convey authorization (hopper high and refill stall stop
   refill only); the campaign is open-ended until Last Bag (BBU_BAGS_REQUESTED no longer limits or ends it); strict
   alternation keeps the same hopper after an incomplete convey; Pause during convey stops feed and purges first.
C. Last Bag / final quantity (SOO section 2): new routine LAST_BAG, UDT SPG_LAST_BAG, tag LAST_BAG.

Edits compare rung text with spaces removed (Studio spacing differs between exports; spaces carry no meaning in
neutral text) and fail unless each pattern matches the expected number of times.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from l5x_patch import Patch  # noqa: E402
from plc_helper.neutral_text import parse_rung  # noqa: E402

P = Patch(ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP, DV, MAP = "MainProgram", "Devices", "Mapping"
touched: list[tuple[str, str, int]] = []


def sq(s: str) -> str:
    return s.replace(" ", "")


def sub(prog: str, routine: str, n: int, pairs, comment: str | None = None) -> None:
    """Apply (old, new[, count]) replacements to one rung, space-insensitively."""
    cur = sq(P.get_rung(prog, routine, n))
    for pair in pairs:
        old, new, count = (*pair, 1) if len(pair) == 2 else pair
        if cur.count(sq(old)) != count:
            raise ValueError(f"{prog}/{routine} r{n}: '{old}' found {cur.count(sq(old))} times (want {count})\n{cur}")
        cur = cur.replace(sq(old), sq(new))
    parse_rung(cur)
    P.set_rung(prog, routine, n, cur, comment=comment)
    touched.append((prog, routine, n))


def put(prog: str, routine: str, n: int, expect_contains: str, text: str, comment: str | None = None) -> None:
    """Replace a whole rung; `expect_contains` guards against editing the wrong rung."""
    cur = sq(P.get_rung(prog, routine, n))
    if sq(expect_contains) not in cur:
        raise ValueError(f"{prog}/{routine} r{n}: guard '{expect_contains}' not found\n{cur}")
    parse_rung(text)
    P.set_rung(prog, routine, n, text, comment=comment)
    touched.append((prog, routine, n))


assert 'Name="BYPASS_XFR"' in P.text and 'Name="LAST_BAG"' not in P.text, "run once, on the promoted export plus R6"
assert "GT(X01ALK03_VFD.CMD_SPD.HA_SP,0.0)" in P.get_rung(MP, "BLENDER_XFR", 3), "apply phase6 (R6) first"

BX = "BLENDER_XFR"
SP = "SPG_BLP_XFR"
LB = "LAST_BAG"

# =============================================================== A. bypass removal
sub(MP, "MainRoutine", 1, [("JSR(BYPASS_XFR,0)", "JSR(LAST_BAG,0)")])
P.remove_routine(MP, "BYPASS_XFR")

# BLENDER_XFR
sub(MP, BX, 4, [("XIO(BYPASS.Mode_Granted)", "")])
# Removing a bypass leg must not leave a one-leg branch (Studio does not allow them), so the brackets go too.
sub(MP, BX, 82, [("[EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,1)XIC(BLENDER_XFR.SCH01_REFILL_REQUIRED),XIC(BYPASS.Feed_Cmd)[EQ(BYPASS.Route_Config,1),EQ(BYPASS.Route_Config,4)]]",
                  "EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,1)XIC(BLENDER_XFR.SCH01_REFILL_REQUIRED)")])
sub(MP, BX, 83, [("[EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,2)XIC(BLENDER_XFR.SCH02_REFILL_REQUIRED),XIC(BYPASS.Feed_Cmd)[EQ(BYPASS.Route_Config,2),EQ(BYPASS.Route_Config,5)]]",
                  "EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,2)XIC(BLENDER_XFR.SCH02_REFILL_REQUIRED)")])
sub(MP, BX, 145, [("[[XIC(BLENDER_XFR.STATES.3),XIC(BLENDER_XFR.STATES.4)]", "[XIC(BLENDER_XFR.STATES.3),XIC(BLENDER_XFR.STATES.4)]"),
                  ("XIC(BLENDER_XFR.ABORT_PENDING)XIO(ABORT_PURGE_COMPLETE)],XIC(BYPASS.Convey_Enable)XIO(SPG_BLP_XFR.Paused)]OTE(SPG_BLP_XFR.Enabled)",
                   "XIC(BLENDER_XFR.ABORT_PENDING)XIO(ABORT_PURGE_COMPLETE)]OTE(SPG_BLP_XFR.Enabled)")])
put(MP, BX, 162, "OTE(CONVEY_LANE1_CALL)", "XIC(BLENDER_XFR.STATES.3)OTE(CONVEY_LANE1_CALL);",
    comment="SCH01 lane convey call (BLENDER state 3). Placed after the state rungs so device consumers see the current scan.")
put(MP, BX, 163, "OTE(CONVEY_LANE2_CALL)", "XIC(BLENDER_XFR.STATES.4)OTE(CONVEY_LANE2_CALL);",
    comment="SCH02 lane convey call (BLENDER state 4).")
put(MP, BX, 164, "OTE(OP_PAUSED)", "XIC(BLENDER_XFR.CAMPAIGN_PAUSED)OTE(OP_PAUSED);",
    comment="Campaign is paused (device manual branches, airlocks and Solimar pads are gated on this).")

# SPG_BLP_XFR
sub(MP, SP, 6, [(",XIC(BYPASS.Abort_Pending)", "")])
sub(MP, SP, 10, [("XIO(BYPASS.Abort_Pending)", ""),
                 (",XIC(BYPASS.Convey_Enable)[EQ(BYPASS.Route_Config,1),EQ(BYPASS.Route_Config,4)]XIO(BLENDER_XFR.SCH01_CONNECTED)"
                  ",XIC(BYPASS.Convey_Enable)[EQ(BYPASS.Route_Config,2),EQ(BYPASS.Route_Config,5)]XIO(BLENDER_XFR.SCH02_CONNECTED)", "")])
sub(MP, SP, 29, [("XIO(BYPASS.Feed_Cmd)XIO(BYPASS.Line_Clear_TMR.EN)", "")])
sub(MP, SP, 32, [("XIO(BYPASS.Active)", "")])
put(MP, SP, 40, "MOVE(BLENDER_XFR.SCH01_WEIGHT,SPG_BLP_XFR.SP[13])",
    "[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) MOVE(BLENDER_XFR.SCH01_WEIGHT,SPG_BLP_XFR.SP[13]) ,EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) MOVE(BLENDER_XFR.SCH02_WEIGHT,SPG_BLP_XFR.SP[13]) ];")
put(MP, SP, 41, "XIC(BYPASS.Feed_Cmd)", "NOP();", comment="")

# UTILITY
put(MP, "UTILITY", 4, "OTE(BLENDER_XFR.BDR01_SELECTED)", "EQ(BLENDER_XFR.BLENDER_CONFIG,1)OTE(BLENDER_XFR.BDR01_SELECTED);")
put(MP, "UTILITY", 6, "OTE(BLENDER_XFR.BDR02_SELECTED)", "EQ(BLENDER_XFR.BLENDER_CONFIG,2)OTE(BLENDER_XFR.BDR02_SELECTED);")
for n, cfg in ((7, 1), (8, 4), (9, 2), (10, 5)):
    sub(MP, "UTILITY", n, [("XIO(BYPASS.Mode_Granted)", "", 2 if n in (7, 10) else 1),
                           (f",XIO(HOSE_SWITCHES_INSTALLED)XIC(BYPASS.Mode_Granted)XIC(BYPASS.Hose_Confirmed)EQ(BYPASS.Route_Config,BYPASS.Confirmed_Route_Config)EQ(BYPASS.Route_Config,{cfg})", "")])
for n in range(13, 20):
    sub(MP, "UTILITY", n, [("XIO(BYPASS.Mode_Granted)", "")])
sub(MP, "UTILITY", 20, [("][[XIO(BLENDER_XFR.CAMPAIGN_PAUSED),", "][XIO(BLENDER_XFR.CAMPAIGN_PAUSED),"),
                        ("XIC(BLENDER_XFR.STATES.4)EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)],XIC(BYPASS.Convey_Call)]OTE(aa_CALL_signal)",
                         "XIC(BLENDER_XFR.STATES.4)EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)]OTE(aa_CALL_signal)")])
put(MP, "UTILITY", 28, "BYPASS.Route_Config", "NOP();", comment="")
# OPERATION_MODE was written in BYPASS_XFR r41-r45; keep the display tag alive (HMI may read it) without the bypass value.
P.append_rung(MP, "UTILITY", "MOVE(0,OPERATION_MODE);", comment="Operating mode display (moved from the removed bypass routine): 0 idle, 1 campaign, 3 wet CIP, 4 dry CIP. Display only; interlocks use the source bits.")
P.append_rung(MP, "UTILITY", "XIC(CIP_DRY.Enable)MOVE(4,OPERATION_MODE);")
P.append_rung(MP, "UTILITY", "XIC(CIP_MODE.Enable)MOVE(3,OPERATION_MODE);")
P.append_rung(MP, "UTILITY", "XIC(BLENDER_XFR.ENABLED)MOVE(1,OPERATION_MODE);")

# SPG_CIP
for n in (2, 22, 23, 40, 51, 52):
    sub(MP, "SPG_CIP", n, [("XIO(BYPASS.Mode_Granted)", "")])

# Devices
sub(DV, "Valves", 2, [("[XIC(X01SCH02_ZSC.MI),XIC(BYPASS.Convey_Enable)NE(BYPASS.Phase,1)]", "XIC(X01SCH02_ZSC.MI)"),
                      ("[XIC(X01SCH06_ZSC.MI),XIC(BYPASS.Convey_Enable)NE(BYPASS.Phase,1)]", "XIC(X01SCH06_ZSC.MI)")])
sub(DV, "X01SCH04", 4, [("[XIC(BLENDER_XFR.ENABLED),XIC(BYPASS.Active)]", "XIC(BLENDER_XFR.ENABLED)")])

# SIM (HMI session, baseline loader, plant model)
sub(MP, "SIM_HMI_SESSION", 0, [("XIO(BYPASS.Active)XIO(BYPASS.Mode_Granted)", "")])
assert "SIM_HMI_BYPASS_BAG_PB" in P.get_rung(MP, "SIM_HMI_SESSION", 11)
P.remove_last_rung(MP, "SIM_HMI_SESSION", 11)
P.remove_last_rung(MP, "SIM_HMI_SESSION", 10)
put(MP, "SIM_TEST_SETUP", 15, "BYPASS.Line_Clear_Weight_SP",
    "XIC(SIM_LOAD_BASELINE_PB)XIC(SIM_BASELINE_LOAD_OK)[MOVE(400.0,LAST_BAG.Max_Qty_SP) ,MOVE(5.0,LAST_BAG.Cutoff_SP) ,MOVE(2.0,LAST_BAG.Settle_Time_SP) ,MOVE(2.0,LAST_BAG.Tolerance_SP) ];",
    comment="Last Bag SIM baseline settings (SIM values for the 400 lb SIM hopper high level, not process values).")
for n, hop in ((2, 1), (3, 2), (12, 1), (19, 2), (25, 1), (25, 2)):
    pair = "[EQ(BYPASS.Route_Config,1),EQ(BYPASS.Route_Config,4)]" if hop == 1 else "[EQ(BYPASS.Route_Config,2),EQ(BYPASS.Route_Config,5)]"
    sub(MAP, "SIM_TEST_PLANT", n, [(f"[XIC(BLENDER_XFR.BBU0{hop}_BAG_ACTIVE),XIC(BYPASS.Active){pair}]", f"XIC(BLENDER_XFR.BBU0{hop}_BAG_ACTIVE)")])
for n, hop in ((22, 1), (24, 2), (26, 1), (27, 2)):
    pair = "[EQ(BYPASS.Route_Config,1),EQ(BYPASS.Route_Config,4)]" if hop == 1 else "[EQ(BYPASS.Route_Config,2),EQ(BYPASS.Route_Config,5)]"
    sub(MAP, "SIM_TEST_PLANT", n, [(f"[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,{hop}),XIC(BYPASS.Convey_Enable){pair}]", f"EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,{hop})")])
sub(MAP, "SIM_TEST_PLANT", 28, [("XIO(BYPASS.Convey_Enable)", "")])

P.remove_controller_tag("BYPASS")
P.remove_controller_tag("SIM_HMI_BYPASS_BAG_PB")
P.remove_datatype("SPG_BYPASS_CONTROL")
P.set_tag_description("CONVEY_LANE1_CALL", "SCH01 lane is in a convey state (BLENDER state 3). Single writer: BLENDER_XFR r162.")
P.set_tag_description("CONVEY_LANE2_CALL", "SCH02 lane is in a convey state (BLENDER state 4). Single writer: BLENDER_XFR r163.")
P.set_tag_description("OP_PAUSED", "Campaign is paused. Single writer: BLENDER_XFR r164.")
P.set_tag_description("OPERATION_MODE", "PLC-owned display value: 0 idle, 1 counted campaign, 3 wet CIP, 4 dry CIP (2 was bypass, removed). Interlocks use the source bits, not this tag.")

# ======================================================== B. normal campaign (SOO s1, s4)
sub(MP, BX, 4, [("[XIO(BLENDER_XFR.BBU_SOURCE_SELECTED),GT(BLENDER_XFR.BBU_BAGS_REQUESTED,0)]", "")],
    comment="Sequence Config Validation. SOO 2026-10-26: a BBU campaign has no bag count; it runs until Last Bag delivers the final quantity (LAST_BAG).")
sub(MP, BX, 8, [("XIC(BLENDER_XFR.CONFIG_VALID)", "XIC(BLENDER_XFR.CONFIG_VALID)XIC(CAMPAIGN_HOPPERS_EMPTY)")],
    comment="If configuration is valid, every hopper assigned to the campaign is empty on its load cell (Empty Hopper Weight) and Start is pressed, STATE 0 -> TRANS 1 -> STATE 1. Material in an unassigned hopper does not block Start.")
# Pause: if the convey is running (SPG 4) or purging (SPG 5) do not force SPG idle. The call drops with CAMPAIGN_PAUSED
# (UTILITY r20), the discharge airlock stops on OP_PAUSED, SPG purges and the partial convey is accounted once.
sub(MP, BX, 11, [("OTL(SPG_BLP_XFR.Paused)", "XIO(SPG_BLP_XFR.STATES.4)XIO(SPG_BLP_XFR.STATES.5)OTL(SPG_BLP_XFR.Paused)")],
    comment="Pause Campaign (HMI Stop/Continue). Stops source feed and new transfers. A running convey stops its discharge airlock and finishes the line purge while air and route remain (SPG keeps its own fault exits); the partial delivery is accounted and the hopper conveys again after Resume. Otherwise SPG goes idle at once.")
for n, b in ((24, 1), (25, 2)):
    sub(MP, BX, n, [("GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", f"XIC(LAST_BAG.BBU0{b}_Arm_Window)")])
for n, b in ((26, 1), (27, 2)):
    put(MP, BX, n, f"OTL(BLENDER_XFR.BBU0{b}_BAG_ACTIVE)",
        f"XIC(BLENDER_XFR.BBU0{b}_ARM_ELIGIBLE)XIO(BLENDER_XFR.BBU0{b}_BAG_ACTIVE)[OTL(BLENDER_XFR.BBU0{b}_BAG_ACTIVE) ,OTU(BLENDER_XFR.BBU0{b}_BAG_CHANGE_REQUIRED) ,OTU(BLENDER_XFR.BBU0{b}_DOOR_OPEN_SEEN) ,OTU(BLENDER_XFR.BBU0{b}_MATERIAL_SEEN) ,OTU(BLENDER_XFR.BBU0{b}_NO_FLOW) ];",
        comment=f"BBU0{b} bag authorized (BAG LOADED accepted inside LAST_BAG.BBU0{b}_Arm_Window). The shared bag budget (BBU_BAGS_REQUESTED/UNASSIGNED) was removed 2026-10-29: Last Bag ends the campaign.")
for n in (28, 29):
    put(MP, BX, n, "GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,1)", "NOP();",
        comment="Shared-bag-budget arming removed 2026-10-29 (see r26/r27). Rung kept so later rung numbers do not move.")
for n, b, h in ((36, 1, 1), (37, 2, 2)):
    sub(MP, BX, n, [(f"GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)OTL(BLENDER_XFR.BBU0{b}_BAG_CHANGE_REQUIRED)", f"XIO(LAST_BAG.Requested)OTL(BLENDER_XFR.BBU0{b}_BAG_CHANGE_REQUIRED)"),
                    (f"GT(BLENDER_XFR.SCH0{h}_WEIGHT,BLENDER_XFR.RESIDUAL_WT_SP)OTL(BLENDER_XFR.SCH0{h}_TRANSFER_READY)", f"XIO(LAST_BAG.SCH0{h}_Final)GT(BLENDER_XFR.SCH0{h}_WEIGHT,BLENDER_XFR.RESIDUAL_WT_SP)OTL(BLENDER_XFR.SCH0{h}_TRANSFER_READY)")],
        comment=(f"BAG EMPTY (BBU{b}_Bag_Empty) for the active bag that has delivered material: count the bag once, stop its feed and release SCH0{h} for convey (the normal convey authorization). "
                 f"During a Last Bag final charge the release comes from LAST_BAG instead (quantity cutoff or Convey and Continue). A new BAG LOADED is required while normal loading is open.") if n == 36 else None)
for n, h in ((45, 1), (49, 2)):
    sub(MP, BX, n, [(f"[OTL(BLENDER_XFR.BBU0{h}_NO_FLOW),GT(BLENDER_XFR.SCH0{h}_WEIGHT,BLENDER_XFR.RESIDUAL_WT_SP)OTL(BLENDER_XFR.SCH0{h}_TRANSFER_READY)]", f"OTL(BLENDER_XFR.BBU0{h}_NO_FLOW)")],
        comment="Refill stall: no-flow indication only; it stops refill but never releases a convey or proves an empty bag (BAG EMPTY does)." if n == 45 else None)
sub(MP, BX, 68, [("GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIO(LAST_BAG.Requested),XIC(LAST_BAG.SCH01_Final)")])
sub(MP, BX, 69, [("[XIC(BLENDER_XFR.BBU02_BAG_ACTIVE),GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)]", "[XIC(BLENDER_XFR.BBU02_BAG_ACTIVE),XIO(LAST_BAG.Requested),XIC(LAST_BAG.SCH02_Final)]")])
for n, h in ((70, 1), (71, 2)):
    sub(MP, BX, n, [(f"OTE(BLENDER_XFR.SCH0{h}_REFILL_REQUIRED)", f"[XIO(LAST_BAG.SCH0{h}_Final),XIC(LAST_BAG.Fill_Permitted)]OTE(BLENDER_XFR.SCH0{h}_REFILL_REQUIRED)")],
        comment=f"SCH0{h} refill conditions. During the Last Bag final charge the refill also needs LAST_BAG.Fill_Permitted (start weight captured, below the fill target, no high-level hold).")
put(MP, BX, 72, "XIC(X01SCH01_LS_LSH.High_TMR.DN)",
    "XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.SCH01_SELECTED)XIC(LAST_BAG.Release)XIC(LAST_BAG.SCH01_Final)NE(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1)OTL(BLENDER_XFR.SCH01_TRANSFER_READY);",
    comment="SOO 2026-10-26: hopper high stops refill only; BAG EMPTY releases a normal convey (r36). A Last Bag final charge is released by the quantity cutoff or Convey and Continue (LAST_BAG.Release).")
put(MP, BX, 73, "XIC(X01SCH02_LS_LSH.High_TMR.DN)",
    "XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.SCH02_SELECTED)[XIC(BLENDER_XFR.BAG_DUMP_SELECTED) XIC(X01SCH02_LS_LSH.High_TMR.DN) ,XIC(LAST_BAG.Release) XIC(LAST_BAG.SCH02_Final) ]NE(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)OTL(BLENDER_XFR.SCH02_TRANSFER_READY);",
    comment="SCH02 release: bag-dump source on SCH02 high level (SOO bag dump convey release), or a Last Bag final charge (LAST_BAG.Release). A BBU02 normal convey is released by BAG EMPTY (r37).")
sub(MP, BX, 74, [("EQ(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIC(LAST_BAG.Requested)XIO(LAST_BAG.SCH01_Final)")],
    comment="Retained SCH01 material with no authorized bag once Last Bag stops normal loading: convey it so the normal loads clear before the final charge.")
sub(MP, BX, 75, [("XIO(BLENDER_XFR.BAG_DUMP_SELECTED)EQ(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIO(BLENDER_XFR.BAG_DUMP_SELECTED)XIC(LAST_BAG.Requested)XIO(LAST_BAG.SCH02_Final)")])
sub(MP, BX, 85, [("GE(BLENDER_XFR.BBU_BAGS_COMPLETED,BLENDER_XFR.BBU_BAGS_REQUESTED)EQ(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIC(LAST_BAG.Complete)")],
    comment="Work Complete conditions. BBU source: Last Bag final quantity delivered and no bag authorized. Bag dump: requested loads completed (unchanged; SOO End Operation not yet implemented).")
sub(MP, BX, 97, [("XIO(BLENDER_XFR.SCH01_TRANSFER_READY)XIC(BLENDER_XFR.SCH01_REFILL)MOVE(1,BLENDER_XFR.WAIT_REASON)",
                  "XIO(BLENDER_XFR.SCH01_TRANSFER_READY)[XIC(BLENDER_XFR.SCH01_REFILL)MOVE(1,BLENDER_XFR.WAIT_REASON),XIO(BLENDER_XFR.SCH01_REFILL)XIC(BLENDER_XFR.BBU01_BAG_ACTIVE)XIO(LAST_BAG.SCH01_Final)MOVE(18,BLENDER_XFR.WAIT_REASON)]")],
    comment="Wait reasons for the expected hopper: 1/2 refilling; 18/19 bag authorized but not refilling (hopper high, no flow or dust collection): waiting for BAG EMPTY (the Last Bag final charge uses LAST_BAG.Wait_Reason instead).")
sub(MP, BX, 98, [("XIO(BLENDER_XFR.SCH02_TRANSFER_READY)[XIC(BLENDER_XFR.SCH02_REFILL),XIC(BLENDER_XFR.SCH02_BGD_REFILL)]MOVE(2,BLENDER_XFR.WAIT_REASON)",
                  "XIO(BLENDER_XFR.SCH02_TRANSFER_READY)[[XIC(BLENDER_XFR.SCH02_REFILL),XIC(BLENDER_XFR.SCH02_BGD_REFILL)]MOVE(2,BLENDER_XFR.WAIT_REASON),XIO(BLENDER_XFR.SCH02_REFILL)XIO(BLENDER_XFR.SCH02_BGD_REFILL)XIC(BLENDER_XFR.BBU02_BAG_ACTIVE)XIO(LAST_BAG.SCH02_Final)MOVE(19,BLENDER_XFR.WAIT_REASON)]")])
sub(MP, BX, 99, [("GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIC(LAST_BAG.BBU01_Arm_Window)")])
sub(MP, BX, 100, [("GT(BLENDER_XFR.BBU_BAGS_UNASSIGNED,0)", "XIC(LAST_BAG.BBU02_Arm_Window)")])
# After a convey, alternate only if the hopper emptied; an incomplete convey (pause, high pressure) keeps the turn.
for n, me, other in ((130, 1, 2), (131, 2, 1)):
    sub(MP, BX, n, [(f",XIC(BLENDER_XFR.SCH0{other}_WORK_EXPECTED)MOVE({other},BLENDER_XFR.NEXT_HOPPER)",
                     f",XIO(BLENDER_XFR.SCH0{me}_TRANSFER_READY)XIC(BLENDER_XFR.SCH0{other}_WORK_EXPECTED)MOVE({other},BLENDER_XFR.NEXT_HOPPER),XIC(BLENDER_XFR.SCH0{me}_TRANSFER_READY)MOVE({me},BLENDER_XFR.NEXT_HOPPER)")],
        comment=(f"After a convey of SCH0{me}: record LAST_CONVEY_HOPPER; SCH0{me} stays transfer-ready only if material remains above RESIDUAL_WT_SP (incomplete convey). "
                 f"An emptied hopper gives the turn to SCH0{other} when it has work (strict alternation); an incomplete convey keeps the turn on SCH0{me}."))

sub(MP, "UTILITY", 21, [("LT(BLENDER_XFR.SCH01_WEIGHT,X01SCH01_LDC01.EMPTYALM.SP)", "LE(BLENDER_XFR.SCH01_WEIGHT,X01SCH01_LDC01.EMPTYALM.SP)"),
                        ("LT(BLENDER_XFR.SCH02_WEIGHT,X01SCH02_LDC01.EMPTYALM.SP)", "LE(BLENDER_XFR.SCH02_WEIGHT,X01SCH02_LDC01.EMPTYALM.SP)")],
    comment="Convey discharge ends when the active hopper reaches its Empty Hopper Weight (load cell at or below X01SCHnn_LDC01.EMPTYALM.SP); SPG then purges.")
P.append_rung(MP, "UTILITY", "XIC(BLENDER_XFR.WEIGHTS_VALID)LE(BLENDER_XFR.SCH01_WEIGHT,X01SCH01_LDC01.EMPTYALM.SP)OTE(SCH01_EMPTY);",
              comment="Hopper empty indication (SOO 2026-10-26): valid load cell at or below the customer Empty Hopper Weight (X01SCHnn_LDC01.EMPTYALM.SP). A status setting only; it never tares the scale.")
P.append_rung(MP, "UTILITY", "XIC(BLENDER_XFR.WEIGHTS_VALID)LE(BLENDER_XFR.SCH02_WEIGHT,X01SCH02_LDC01.EMPTYALM.SP)OTE(SCH02_EMPTY);")
P.append_rung(MP, "UTILITY", "[XIC(BLENDER_XFR.SCH01_SELECTED) ,XIC(BLENDER_XFR.SCH02_SELECTED) ][XIO(BLENDER_XFR.SCH01_SELECTED) ,XIC(SCH01_EMPTY) ][XIO(BLENDER_XFR.SCH02_SELECTED) ,XIC(SCH02_EMPTY) ]OTE(CAMPAIGN_HOPPERS_EMPTY);",
              comment="Every hopper assigned to the campaign is empty: Start permissive (BLENDER_XFR r8) and HMI ready indication.")

# ============================================================ C. Last Bag routine
L = "LAST_BAG."
B = "BLENDER_XFR."
rungs: list[tuple[str, str | None]] = [
    ("[XIC(S:FS) ,XIO(BLENDER_XFR.ENABLED) ][MOVE(0,LAST_BAG.Phase) ,OTU(LAST_BAG.Start_Captured) ,OTU(LAST_BAG.Fill_Target_Reached) ,OTU(LAST_BAG.High_Level_Hold) ,OTU(LAST_BAG.Convey_Continue_Accepted) ,OTU(LAST_BAG.Complete) ];",
     "Last Bag / final quantity (SOO 26 Oct 2026, section 2). Owns the final-charge intent only: BLENDER_XFR keeps the refill, transfer-ready and accounting writers and reads Fill_Permitted, Release, SCHnn_Final and the BAG LOADED windows from here. "
     "Runs before UTILITY and BLENDER_XFR, so it sees campaign states, TRANS pulses and accounting as left by the previous scan (each TRANS pulse exactly once). No campaign enabled: phase 0."),
    ("XIC(BLENDER_XFR.TRANS.1)[CLR(LAST_BAG.Target) ,CLR(LAST_BAG.Transferred) ,CLR(LAST_BAG.Remaining) ,CLR(LAST_BAG.Fill_Progress) ,CLR(LAST_BAG.Final_Hopper) ,OTU(LAST_BAG.Request_Rejected) ,CLR(LAST_BAG.Reject_Reason) ];",
     "Campaign Start clears the previous final-charge figures (they stay displayed after a campaign until the next Start)."),
    ("XIC(LAST_BAG.Request_PB)OTU(LAST_BAG.Request_PB)OTE(LAST_BAG.Request_Cmd);",
     "HMI momentary commands become one-scan commands here, so a press written at any point of the scan is acted on exactly once."),
    ("XIC(LAST_BAG.Confirm_PB)OTU(LAST_BAG.Confirm_PB)OTE(LAST_BAG.Confirm_Cmd);", None),
    ("XIC(LAST_BAG.Convey_Continue_PB)OTU(LAST_BAG.Convey_Continue_PB)OTE(LAST_BAG.Convey_Continue_Cmd);", None),
    ("XIC(LAST_BAG.Cancel_PB)OTU(LAST_BAG.Cancel_PB)OTE(LAST_BAG.Cancel_Cmd);", None),
    ("MOVE(LAST_BAG.Phase,LAST_BAG.Phase_Scan);",
     "Phase: 0 normal loading, 1 Last Bag requested - finishing normal loads, 2 confirm target, 3 final fill, 4 final convey, 5 final quantity complete. Every transition tests Phase_Scan so at most one acts per scan."),
    ("EQ(LAST_BAG.Phase,0)[XIC(BLENDER_XFR.SCH01_SELECTED) XIO(BLENDER_XFR.SCH02_SELECTED) MOVE(1,LAST_BAG.Hopper) ,XIO(BLENDER_XFR.SCH01_SELECTED) XIC(BLENDER_XFR.SCH02_SELECTED) MOVE(2,LAST_BAG.Hopper) ];",
     "A dedicated one-hopper campaign uses its assigned hopper; with both hoppers the operator selects the final-charge hopper."),
    ("[EQ(LAST_BAG.Final_Hopper,1) MOVE(BLENDER_XFR.SCH01_WEIGHT,LAST_BAG.Hopper_Wt) ,EQ(LAST_BAG.Final_Hopper,2) MOVE(BLENDER_XFR.SCH02_WEIGHT,LAST_BAG.Hopper_Wt) ];",
     "Final-charge hopper weight and empty indication (UTILITY SCHnn_EMPTY: load cell at or below the Empty Hopper Weight)."),
    ("[EQ(LAST_BAG.Final_Hopper,1) XIC(SCH01_EMPTY) ,EQ(LAST_BAG.Final_Hopper,2) XIC(SCH02_EMPTY) ]OTE(LAST_BAG.Hopper_Empty);", None),
    ("GT(LAST_BAG.Max_Qty_SP,0.0)GE(LAST_BAG.Cutoff_SP,0.0)GT(LAST_BAG.Settle_Time_SP,0.0)GE(LAST_BAG.Tolerance_SP,0.0)LT(LAST_BAG.Tolerance_SP,LAST_BAG.Max_Qty_SP)GT(BLENDER_XFR.WEIGHT_STABILITY_TIME_SP,0.0)OTE(LAST_BAG.Settings_Valid);",
     "Commissioned settings: Maximum Final Quantity, feed cutoff allowance, settling time and completion tolerance. An unset (zero) maximum or settling time blocks Last Bag; nothing is assumed."),
    ("XIC(LAST_BAG.Settings_Valid)GT(LAST_BAG.Target_Entry,0.0)LE(LAST_BAG.Target_Entry,LAST_BAG.Max_Qty_SP)OTE(LAST_BAG.Entry_Valid);",
     "Accept a positive final addition at or below the Maximum Final Quantity."),
    ("XIC(BLENDER_XFR.STATES.1)XIO(BLENDER_XFR.BBU01_BAG_ACTIVE)XIO(BLENDER_XFR.BBU02_BAG_ACTIVE)XIO(BLENDER_XFR.BGD_LOAD_ACTIVE)XIO(BLENDER_XFR.SCH01_TRANSFER_READY)XIO(BLENDER_XFR.SCH02_TRANSFER_READY)"
     "[XIO(BLENDER_XFR.SCH01_SELECTED) ,XIO(BLENDER_XFR.SCH01_USABLE_MATERIAL) ][XIO(BLENDER_XFR.SCH02_SELECTED) ,XIO(BLENDER_XFR.SCH02_USABLE_MATERIAL) ]"
     "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,0)EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,0)[XIC(SPG_BLP_XFR.STATES.0) ,XIC(SPG_BLP_XFR.STATES.1) ]OTE(LAST_BAG.Normal_Loads_Clear);",
     "F2: every normal load of the campaign is finished: no bag authorized, nothing waiting to convey, both hoppers drained, shared convey idle after its purge."),
    ("EQ(LAST_BAG.Phase_Scan,0)XIC(LAST_BAG.Request_Cmd)XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIO(BLENDER_XFR.ABORT_PENDING)EQ(BLENDER_XFR.ABORT_REASON,0)XIC(LAST_BAG.Entry_Valid)"
     "[EQ(LAST_BAG.Hopper,1) XIC(BLENDER_XFR.SCH01_SELECTED) ,EQ(LAST_BAG.Hopper,2) XIC(BLENDER_XFR.SCH02_SELECTED) XIO(BLENDER_XFR.BAG_DUMP_SELECTED) ]"
     "[MOVE(LAST_BAG.Hopper,LAST_BAG.Final_Hopper) ,MOVE(1,LAST_BAG.Phase) ,OTU(LAST_BAG.Request_Rejected) ,CLR(LAST_BAG.Reject_Reason) ];",
     "F1: Last Bag request (enter Target_Entry and Hopper first). Needs an active campaign that is not aborting and a BBU-fed hopper of this campaign. New normal bags stop (BAG LOADED windows close); bags already authorized and their transfers finish."),
    ("EQ(LAST_BAG.Phase_Scan,0)XIC(LAST_BAG.Request_Cmd)EQ(LAST_BAG.Phase,0)[OTL(LAST_BAG.Request_Rejected) ,"
     "[EQ(LAST_BAG.Hopper,1) XIO(BLENDER_XFR.SCH01_SELECTED) ,EQ(LAST_BAG.Hopper,2) XIO(BLENDER_XFR.SCH02_SELECTED) ,EQ(LAST_BAG.Hopper,2) XIC(BLENDER_XFR.BAG_DUMP_SELECTED) ,LT(LAST_BAG.Hopper,1) ,GT(LAST_BAG.Hopper,2) ] MOVE(3,LAST_BAG.Reject_Reason) ,"
     "XIO(LAST_BAG.Entry_Valid) MOVE(2,LAST_BAG.Reject_Reason) ,[XIO(BLENDER_XFR.CAMPAIGN_ACTIVE) ,XIC(BLENDER_XFR.ABORT_PENDING) ,NE(BLENDER_XFR.ABORT_REASON,0) ] MOVE(1,LAST_BAG.Reject_Reason) ];",
     "Request rejected: 1 no active campaign or abort in progress, 2 settings or target entry invalid, 3 hopper is not a BBU-fed hopper of this campaign (highest number listed last wins lowest priority)."),
    ("[EQ(LAST_BAG.Phase_Scan,1) ,EQ(LAST_BAG.Phase_Scan,2) ]XIC(LAST_BAG.Cancel_Cmd)MOVE(0,LAST_BAG.Phase);",
     "Proposed: Cancel before the target is confirmed returns to normal loading."),
    ("EQ(LAST_BAG.Phase_Scan,1)XIC(LAST_BAG.Normal_Loads_Clear)XIO(LAST_BAG.Cancel_Cmd)MOVE(2,LAST_BAG.Phase);",
     "F2 to F3: normal loads cleared. HMI shows destination, final hopper, target and maximum entry for adjustment and confirmation."),
    ("EQ(LAST_BAG.Phase_Scan,2)XIC(LAST_BAG.Confirm_Cmd)XIO(LAST_BAG.Cancel_Cmd)XIC(LAST_BAG.Entry_Valid)XIC(LAST_BAG.Hopper_Empty)"
     "[MOVE(LAST_BAG.Target_Entry,LAST_BAG.Target) ,CLR(LAST_BAG.Transferred) ,MOVE(LAST_BAG.Target_Entry,LAST_BAG.Remaining) ,CLR(LAST_BAG.Fill_Progress) ,OTU(LAST_BAG.Start_Captured) ,OTU(LAST_BAG.Fill_Target_Reached) ,OTU(LAST_BAG.High_Level_Hold) ,OTU(LAST_BAG.Convey_Continue_Accepted) ,MOVE(3,LAST_BAG.Phase) ];",
     "F3: target confirmed with the final hopper empty. Remaining Final Quantity starts at the confirmed target, which is retained to the end. A new BAG LOADED for the final source bag is required before filling."),
    ("[SUB(LAST_BAG.Start_Sample,BLENDER_XFR.WEIGHT_STABILITY_BAND_SP,LAST_BAG.Start_Wt_Low) ,ADD(LAST_BAG.Start_Sample,BLENDER_XFR.WEIGHT_STABILITY_BAND_SP,LAST_BAG.Start_Wt_High) ];",
     "F4: stable starting weight once the hopper is empty (same band and time as the campaign pre/post convey weights)."),
    ("[LT(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt_Low) ,GT(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt_High) ]MOVE(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Sample);", None),
    ("EQ(LAST_BAG.Phase,3)XIO(LAST_BAG.Start_Captured)XIC(LAST_BAG.Hopper_Empty)GE(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt_Low)LE(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt_High)[MUL(BLENDER_XFR.WEIGHT_STABILITY_TIME_SP,1000,LAST_BAG.Start_Stable_TMR.PRE) ,TON(LAST_BAG.Start_Stable_TMR,?,?) ];", None),
    ("EQ(LAST_BAG.Phase_Scan,3)XIO(LAST_BAG.Start_Captured)XIC(LAST_BAG.Start_Stable_TMR.DN)[MOVE(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt) ,OTL(LAST_BAG.Start_Captured) ];", None),
    ("EQ(LAST_BAG.Phase,3)[CPT(LAST_BAG.Fill_Add,LAST_BAG.Remaining-LAST_BAG.Cutoff_SP) ,CPT(LAST_BAG.Fill_Min_Add,LAST_BAG.Remaining*0.5) ];",
     "Refill adds the Remaining Final Quantity less the feed cutoff allowance above the starting weight. Proposed: when Remaining is under twice the allowance, half of Remaining is used so a short refill still runs (commissioning to confirm)."),
    ("EQ(LAST_BAG.Phase,3)LT(LAST_BAG.Fill_Add,LAST_BAG.Fill_Min_Add)MOVE(LAST_BAG.Fill_Min_Add,LAST_BAG.Fill_Add);", None),
    ("EQ(LAST_BAG.Phase,3)XIC(LAST_BAG.Start_Captured)[ADD(LAST_BAG.Start_Wt,LAST_BAG.Fill_Add,LAST_BAG.Fill_Target_Wt) ,SUB(LAST_BAG.Hopper_Wt,LAST_BAG.Start_Wt,LAST_BAG.Fill_Progress) ];",
     "Fill target weight and current refill progress (HMI)."),
    ("EQ(LAST_BAG.Phase,3)XIC(LAST_BAG.Start_Captured)GE(LAST_BAG.Hopper_Wt,LAST_BAG.Fill_Target_Wt)OTL(LAST_BAG.Fill_Target_Reached);",
     "Quantity cutoff reached: the final refill stops (BLENDER_XFR r70/r71 read Fill_Permitted)."),
    ("EQ(LAST_BAG.Phase,3)XIO(LAST_BAG.Fill_Target_Reached)[EQ(LAST_BAG.Final_Hopper,1) XIC(X01SCH01_LS_LSH.High_TMR.DN) ,EQ(LAST_BAG.Final_Hopper,2) XIC(X01SCH02_LS_LSH.High_TMR.DN) ]OTL(LAST_BAG.High_Level_Hold);",
     "High level before the target: refill stops and stays inhibited, the target is retained, the HMI offers Convey and Continue or Abort."),
    ("EQ(LAST_BAG.Phase,3)XIC(LAST_BAG.Fill_Target_Reached)XIO(BLENDER_XFR.SCH01_REFILL)XIO(BLENDER_XFR.SCH02_REFILL)[MUL(LAST_BAG.Settle_Time_SP,1000,LAST_BAG.Settle_TMR.PRE) ,TON(LAST_BAG.Settle_TMR,?,?) ];",
     "Refill stopped at the cutoff: the weight settles before the convey is released."),
    ("EQ(LAST_BAG.Phase,3)XIC(LAST_BAG.Start_Captured)XIO(LAST_BAG.Fill_Target_Reached)[XIC(LAST_BAG.High_Level_Hold) ,EQ(LAST_BAG.Final_Hopper,1) [XIO(BLENDER_XFR.BBU01_BAG_ACTIVE) ,XIC(BLENDER_XFR.BBU01_NO_FLOW) ] ,EQ(LAST_BAG.Final_Hopper,2) [XIO(BLENDER_XFR.BBU02_BAG_ACTIVE) ,XIC(BLENDER_XFR.BBU02_NO_FLOW) ] ]"
     "XIO(BLENDER_XFR.SCH01_REFILL)XIO(BLENDER_XFR.SCH02_REFILL)GT(LAST_BAG.Hopper_Wt,BLENDER_XFR.RESIDUAL_WT_SP)OTE(LAST_BAG.Convey_Continue_Avail);",
     "Convey and Continue is offered when the final refill has stopped short of the target (high level, no flow, or the bag was emptied) and the hopper holds a charge."),
    ("EQ(LAST_BAG.Phase_Scan,3)XIC(LAST_BAG.Convey_Continue_Cmd)XIC(LAST_BAG.Convey_Continue_Avail)OTL(LAST_BAG.Convey_Continue_Accepted);",
     "Proposed Convey and Continue: transfer the partial charge; its measured decrease is credited once and the hopper refills toward the remaining target. The final bag authorization is retained."),
    ("EQ(LAST_BAG.Phase_Scan,3)XIC(LAST_BAG.Release)[EQ(LAST_BAG.Final_Hopper,1) XIC(BLENDER_XFR.SCH01_TRANSFER_READY) ,EQ(LAST_BAG.Final_Hopper,2) XIC(BLENDER_XFR.SCH02_TRANSFER_READY) ]MOVE(4,LAST_BAG.Phase);",
     "F5: BLENDER_XFR latched the final hopper transfer-ready on Release. The normal turn, settled pre-convey weight, convey to Empty Hopper Weight, purge and settled post-convey weight follow."),
    ("EQ(LAST_BAG.Phase_Scan,4)XIC(BLENDER_XFR.TRANS.7)EQ(BLENDER_XFR.LAST_CONVEY_HOPPER,LAST_BAG.Final_Hopper)[EQ(LAST_BAG.Final_Hopper,1) ADD(LAST_BAG.Transferred,BLENDER_XFR.SCH01_DELIVERED_DELTA_WT,LAST_BAG.Transferred) ,"
     "EQ(LAST_BAG.Final_Hopper,2) ADD(LAST_BAG.Transferred,BLENDER_XFR.SCH02_DELIVERED_DELTA_WT,LAST_BAG.Transferred) ,SUB(LAST_BAG.Target,LAST_BAG.Transferred,LAST_BAG.Remaining) ,LT(LAST_BAG.Remaining,0.0) MOVE(0.0,LAST_BAG.Remaining) ];",
     "F5: credit the settled weight decrease of each completed final convey once (BLENDER_XFR accounting, TRANS 7) and update Remaining Final Quantity, minimum zero. A convey stopped early (pause, high pressure) is credited for what it moved and conveys again."),
    ("EQ(LAST_BAG.Phase_Scan,4)XIC(BLENDER_XFR.TRANS.7)EQ(BLENDER_XFR.LAST_CONVEY_HOPPER,LAST_BAG.Final_Hopper)[EQ(LAST_BAG.Final_Hopper,1) XIO(BLENDER_XFR.SCH01_TRANSFER_READY) ,EQ(LAST_BAG.Final_Hopper,2) XIO(BLENDER_XFR.SCH02_TRANSFER_READY) ]"
     "[LE(LAST_BAG.Remaining,LAST_BAG.Tolerance_SP) [MOVE(5,LAST_BAG.Phase) ,OTL(LAST_BAG.Complete) ] ,GT(LAST_BAG.Remaining,LAST_BAG.Tolerance_SP) [MOVE(3,LAST_BAG.Phase) ,OTU(LAST_BAG.Start_Captured) ,OTU(LAST_BAG.Fill_Target_Reached) ,OTU(LAST_BAG.High_Level_Hold) ,OTU(LAST_BAG.Convey_Continue_Accepted) ,CLR(LAST_BAG.Fill_Progress) ] ];",
     "F6: hopper emptied: complete when Remaining is within the completion tolerance, otherwise refill the same hopper toward the remaining quantity for its next turn."),
    ("EQ(LAST_BAG.Phase,5)[EQ(LAST_BAG.Final_Hopper,1) OTU(BLENDER_XFR.BBU01_BAG_ACTIVE) ,EQ(LAST_BAG.Final_Hopper,2) OTU(BLENDER_XFR.BBU02_BAG_ACTIVE) ];",
     "Final quantity delivered: the partly used final bag returns to operator control (not counted as an emptied bag); the campaign completes through BLENDER_XFR SOURCE_WORK_COMPLETE (r85)."),
    ("NE(LAST_BAG.Phase,0)OTE(LAST_BAG.Requested);", "Status read by BLENDER_XFR (after the transitions, so it reflects this scan's phase)."),
    ("[EQ(LAST_BAG.Phase,3) ,EQ(LAST_BAG.Phase,4) ]EQ(LAST_BAG.Final_Hopper,1)OTE(LAST_BAG.SCH01_Final);", None),
    ("[EQ(LAST_BAG.Phase,3) ,EQ(LAST_BAG.Phase,4) ]EQ(LAST_BAG.Final_Hopper,2)OTE(LAST_BAG.SCH02_Final);", None),
    ("[EQ(LAST_BAG.Phase,0) ,XIC(LAST_BAG.SCH01_Final) ]OTE(LAST_BAG.BBU01_Arm_Window);",
     "BAG LOADED windows: any time during normal loading; during the final charge only for the final hopper's BBU."),
    ("[EQ(LAST_BAG.Phase,0) ,XIC(LAST_BAG.SCH02_Final) ]OTE(LAST_BAG.BBU02_Arm_Window);", None),
    ("EQ(LAST_BAG.Phase,3)XIC(LAST_BAG.Start_Captured)XIO(LAST_BAG.Fill_Target_Reached)XIO(LAST_BAG.High_Level_Hold)XIO(LAST_BAG.Convey_Continue_Accepted)OTE(LAST_BAG.Fill_Permitted);", None),
    ("EQ(LAST_BAG.Phase,3)[XIC(LAST_BAG.Settle_TMR.DN) ,XIC(LAST_BAG.Convey_Continue_Accepted) ]OTE(LAST_BAG.Release);",
     "Final convey release: quantity cutoff reached and settled, or Convey and Continue accepted."),
    ("CLR(LAST_BAG.Wait_Reason);",
     "Wait_Reason: 1 finishing normal loads (BAG EMPTY and convey each), 2 confirm the target, 3 final hopper not empty, 4 capturing the starting weight, 5 waiting for the final BAG LOADED, 6 filling toward the target, "
     "7 no flow: BAG EMPTY then BAG LOADED a new bag, Convey and Continue, or Abort, 8 stopped short: Convey and Continue or Abort, 9 target reached, settling, 10 final convey and purge, 11 final quantity complete."),
    ("[EQ(LAST_BAG.Phase,1) MOVE(1,LAST_BAG.Wait_Reason) ,EQ(LAST_BAG.Phase,2) XIC(LAST_BAG.Hopper_Empty) MOVE(2,LAST_BAG.Wait_Reason) ,[EQ(LAST_BAG.Phase,2) ,EQ(LAST_BAG.Phase,3) XIO(LAST_BAG.Start_Captured) ] XIO(LAST_BAG.Hopper_Empty) MOVE(3,LAST_BAG.Wait_Reason) ,"
     "EQ(LAST_BAG.Phase,3) XIC(LAST_BAG.Hopper_Empty) XIO(LAST_BAG.Start_Captured) MOVE(4,LAST_BAG.Wait_Reason) ,XIC(LAST_BAG.Fill_Permitted) [EQ(LAST_BAG.Final_Hopper,1) XIO(BLENDER_XFR.BBU01_BAG_ACTIVE) ,EQ(LAST_BAG.Final_Hopper,2) XIO(BLENDER_XFR.BBU02_BAG_ACTIVE) ] MOVE(5,LAST_BAG.Wait_Reason) ,"
     "XIC(LAST_BAG.Fill_Permitted) [EQ(LAST_BAG.Final_Hopper,1) XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) ,EQ(LAST_BAG.Final_Hopper,2) XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) ] MOVE(6,LAST_BAG.Wait_Reason) ,"
     "XIC(LAST_BAG.Fill_Permitted) [EQ(LAST_BAG.Final_Hopper,1) XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) XIC(BLENDER_XFR.BBU01_NO_FLOW) ,EQ(LAST_BAG.Final_Hopper,2) XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) XIC(BLENDER_XFR.BBU02_NO_FLOW) ] MOVE(7,LAST_BAG.Wait_Reason) ,"
     "XIC(LAST_BAG.Convey_Continue_Avail) MOVE(8,LAST_BAG.Wait_Reason) ,EQ(LAST_BAG.Phase,3) XIC(LAST_BAG.Fill_Target_Reached) MOVE(9,LAST_BAG.Wait_Reason) ,EQ(LAST_BAG.Phase,4) MOVE(10,LAST_BAG.Wait_Reason) ,EQ(LAST_BAG.Phase,5) MOVE(11,LAST_BAG.Wait_Reason) ];", None),
]
for text, _ in rungs:
    parse_rung(text)
P.add_routine(MP, "LAST_BAG", rungs)

# ------------------------------------------------------------------ data: UDT + tags
BO, D, R, T = "BOOL", "DINT", "REAL", "TIMER"
members = [
    ("Request_PB", BO, "HMI momentary: request Last Bag (enter Target_Entry and, with both hoppers, Hopper first)"),
    ("Confirm_PB", BO, "HMI momentary: confirm the final target once normal loads have cleared"),
    ("Convey_Continue_PB", BO, "HMI momentary: Convey and Continue a partial final charge (offered when Convey_Continue_Avail)"),
    ("Cancel_PB", BO, "HMI momentary: cancel Last Bag before the target is confirmed (Proposed)"),
    ("Request_Cmd", BO, "One-scan Request (PLC)"),
    ("Confirm_Cmd", BO, "One-scan Confirm (PLC)"),
    ("Convey_Continue_Cmd", BO, "One-scan Convey and Continue (PLC)"),
    ("Cancel_Cmd", BO, "One-scan Cancel (PLC)"),
    ("Requested", BO, "Last Bag requested: normal bags stopped (phase 1 to 5)"),
    ("Settings_Valid", BO, "Maximum, cutoff allowance, settling time and tolerance are coherent"),
    ("Entry_Valid", BO, "Target_Entry is positive and at or below Max_Qty_SP"),
    ("Request_Rejected", BO, "Last request was rejected; see Reject_Reason"),
    ("SCH01_Final", BO, "SCH01 is in its final fill or final convey (phase 3 or 4)"),
    ("SCH02_Final", BO, "SCH02 is in its final fill or final convey (phase 3 or 4)"),
    ("BBU01_Arm_Window", BO, "BAG LOADED for BBU01 may authorize a bag"),
    ("BBU02_Arm_Window", BO, "BAG LOADED for BBU02 may authorize a bag"),
    ("Normal_Loads_Clear", BO, "All normal loads of the campaign are finished"),
    ("Hopper_Empty", BO, "Final hopper at or below its Empty Hopper Weight"),
    ("Start_Captured", BO, "Stable starting weight captured for the current final refill"),
    ("Fill_Permitted", BO, "Final refill may run (read by BLENDER_XFR refill-required)"),
    ("Fill_Target_Reached", BO, "Quantity cutoff reached for the current final refill"),
    ("High_Level_Hold", BO, "Final refill stopped by high level before the target"),
    ("Convey_Continue_Avail", BO, "Convey and Continue may be pressed"),
    ("Convey_Continue_Accepted", BO, "Convey and Continue accepted for the current partial charge"),
    ("Release", BO, "Release the final charge to convey (read by BLENDER_XFR r72/r73)"),
    ("Complete", BO, "Final quantity delivered within tolerance"),
    ("Hopper", D, "HMI: final-charge hopper 1 SCH01/BBU01, 2 SCH02/BBU02 (set by the PLC in a one-hopper campaign)"),
    ("Final_Hopper", D, "Final-charge hopper accepted at the request (PLC)"),
    ("Phase", D, "0 normal, 1 finishing normal loads, 2 confirm target, 3 final fill, 4 final convey, 5 complete"),
    ("Phase_Scan", D, "Phase snapshot at the top of the routine"),
    ("Wait_Reason", D, "HMI wait code; see LAST_BAG routine"),
    ("Reject_Reason", D, "1 no campaign or aborting, 2 entry or settings invalid, 3 hopper invalid"),
    ("Target_Entry", R, "HMI: required final addition, lb (adjustable until confirmed)"),
    ("Max_Qty_SP", R, "Maximum Final Quantity, lb (below a nominal full bag and within hopper capacity; zero blocks Last Bag)"),
    ("Cutoff_SP", R, "Feed cutoff allowance, lb (material still arriving after refill stops)"),
    ("Settle_Time_SP", R, "Settling time after the final refill stops, s (zero blocks Last Bag)"),
    ("Tolerance_SP", R, "Completion tolerance on Remaining Final Quantity, lb"),
    ("Target", R, "Original Final Target, lb (confirmed)"),
    ("Transferred", R, "Final Quantity Transferred, lb"),
    ("Remaining", R, "Remaining Final Quantity, lb (minimum zero)"),
    ("Hopper_Wt", R, "Final hopper weight, lb"),
    ("Start_Wt", R, "Stable starting weight of the current final refill, lb"),
    ("Start_Sample", R, "Starting-weight stability sample"),
    ("Start_Wt_Low", R, "Starting-weight stability band low"),
    ("Start_Wt_High", R, "Starting-weight stability band high"),
    ("Fill_Add", R, "Weight to add in the current final refill, lb"),
    ("Fill_Min_Add", R, "Half of Remaining (lower limit for Fill_Add)"),
    ("Fill_Target_Wt", R, "Hopper weight at which the final refill stops, lb"),
    ("Fill_Progress", R, "Weight added in the current final refill, lb"),
    ("Start_Stable_TMR", T, "Starting-weight stability timer"),
    ("Settle_TMR", T, "Settling timer after the final refill stops"),
]
UDT = "SPG_LAST_BAG"


def zero(dtype):
    return "0.00000000e+000" if dtype == R else ("[0,0,0]" if dtype == T else "0")


out = [f'<DataType Name="{UDT}" Family="NoFamily" Class="User">', "<Description>",
       "<![CDATA[Last Bag / final quantity control (SOO 26 Oct 2026 section 2). HMI writes the _PB members, Hopper, Target_Entry and the _SP settings; LAST_BAG routine owns the rest.]]>",
       "</Description>", "<Members>"]
prefix, ordinal, i, l5k = "ZZZZZZZZZZ" + UDT[:10], 0, 0, []
while i < len(members):
    name, dtype, desc = members[i]
    if dtype == BO:
        run = []
        while i < len(members) and members[i][1] == BO and len(run) < 8:
            run.append(members[i])
            i += 1
        host = f"{prefix}{ordinal}"
        out.append(f'<Member Name="{host}" DataType="SINT" Dimension="0" Radix="Decimal" Hidden="true" ExternalAccess="Read/Write"/>')
        ordinal += 1
        l5k.append("0")
        for bit, (n, _, d) in enumerate(run):
            out += [f'<Member Name="{n}" DataType="BIT" Dimension="0" Radix="Decimal" Hidden="false" Target="{host}" BitNumber="{bit}" ExternalAccess="Read/Write">',
                    f"<Description>\n<![CDATA[{d}]]>\n</Description>\n</Member>"]
            ordinal += 1
    else:
        radix = {D: "Decimal", R: "Float", T: "NullType"}[dtype]
        out += [f'<Member Name="{name}" DataType="{dtype}" Dimension="0" Radix="{radix}" Hidden="false" ExternalAccess="Read/Write">',
                f"<Description>\n<![CDATA[{desc}]]>\n</Description>\n</Member>"]
        ordinal += 1
        l5k.append(zero(dtype))
        i += 1
out += ["</Members>", "</DataType>"]
P.replace_once('<DataType Name="SPG_CIP" Family="NoFamily" Class="User">', "\n".join(out) + '\n<DataType Name="SPG_CIP" Family="NoFamily" Class="User">')

dec = []
for name, dtype, _ in members:
    if dtype == BO:
        dec.append(f'<DataValueMember Name="{name}" DataType="BOOL" Value="0"/>')
    elif dtype == D:
        dec.append(f'<DataValueMember Name="{name}" DataType="DINT" Radix="Decimal" Value="0"/>')
    elif dtype == R:
        dec.append(f'<DataValueMember Name="{name}" DataType="REAL" Radix="Float" Value="0.0"/>')
    else:
        dec += [f'<StructureMember Name="{name}" DataType="TIMER">', '<DataValueMember Name="PRE" DataType="DINT" Radix="Decimal" Value="0"/>',
                '<DataValueMember Name="ACC" DataType="DINT" Radix="Decimal" Value="0"/>', '<DataValueMember Name="EN" DataType="BOOL" Value="0"/>',
                '<DataValueMember Name="TT" DataType="BOOL" Value="0"/>', '<DataValueMember Name="DN" DataType="BOOL" Value="0"/>', "</StructureMember>"]


def bool_tag(name, desc):
    return (f'<Tag Name="{name}" TagType="Base" DataType="BOOL" Radix="Decimal" Constant="false" ExternalAccess="Read/Write" OpcUaAccess="None">\n'
            f'<Description>\n<![CDATA[{desc}]]>\n</Description>\n<Data Format="L5K">\n<![CDATA[0]]>\n</Data>\n<Data Format="Decorated">\n<DataValue DataType="BOOL" Radix="Decimal" Value="0"/>\n</Data>\n</Tag>')


for existing in (LB, "SCH01_EMPTY", "SCH02_EMPTY", "CAMPAIGN_HOPPERS_EMPTY"):
    assert f'<Tag Name="{existing}" ' not in P.text, existing
P.add_controller_tags("\n".join([
    (f'<Tag Name="LAST_BAG" TagType="Base" DataType="{UDT}" Constant="false" ExternalAccess="Read/Write" OpcUaAccess="None">\n'
     "<Description>\n<![CDATA[Last Bag / final quantity. HMI writes Request_PB, Confirm_PB, Convey_Continue_PB, Cancel_PB, Hopper, Target_Entry and the _SP settings; everything else is PLC-owned (LAST_BAG routine).]]>\n</Description>\n"
     f'<Data Format="L5K">\n<![CDATA[[{",".join(l5k)}]]]>\n</Data>\n<Data Format="Decorated">\n<Structure DataType="{UDT}">\n' + "\n".join(dec) + "\n</Structure>\n</Data>\n</Tag>"),
    bool_tag("SCH01_EMPTY", "SCH01 load cell valid and at or below its Empty Hopper Weight (X01SCH01_LDC01.EMPTYALM.SP). Single writer: UTILITY."),
    bool_tag("SCH02_EMPTY", "SCH02 load cell valid and at or below its Empty Hopper Weight (X01SCH02_LDC01.EMPTYALM.SP). Single writer: UTILITY."),
    bool_tag("CAMPAIGN_HOPPERS_EMPTY", "Every hopper assigned to the campaign is empty: Start permissive and HMI ready indication. Single writer: UTILITY."),
]))

from plc_helper.model import Branch  # noqa: E402


def one_leg(nodes):
    for node in nodes:
        if isinstance(node, Branch):
            if len(node.legs) < 2:
                return True
            if any(one_leg(leg) for leg in node.legs):
                return True
    return False


import re as _re  # noqa: E402
single = [m.group(1)[:80] for m in _re.finditer(r"<Text>\n<!\[CDATA\[(.*?)\]\]>\n</Text>", P.text, _re.S) if one_leg(parse_rung(m.group(1)))]
assert not single, single
programs = P.text[P.text.index("<Programs>"):]
leftover = [w for w in ("BYPASS", "BBU_BAGS_UNASSIGNED,0)", "BBU_BAGS_UNASSIGNED,1)") if w in programs]
assert leftover == ["BBU_BAGS_UNASSIGNED,0)"], leftover  # only the legacy autonomous SIM_TEST harness still reads the old budget
assert "BYPASS" not in P.text.replace("bypass", ""), "bypass reference left in the L5X"
P.save()
print(f"phase 7 written: {len(touched)} rung edits, LAST_BAG routine {len(rungs)} rungs, UDT {UDT} {len(members)} members")
