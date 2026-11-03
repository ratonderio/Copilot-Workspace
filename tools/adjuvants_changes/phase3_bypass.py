"""Phase 3 (2026-09-30): Direct Discharge Bypass logic. See records/BYPASS_DESIGN_2026-09-30.md.

New routine MainProgram/BYPASS_XFR (owns bypass intent, drives no hardware) plus guarded OR-substitutions in
the existing consumers. SPG_BLP_XFR remains the only blower/convey owner. Run once after Phase 2.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from l5x_patch import Patch  # noqa: E402
from plc_helper.neutral_text import parse_rung  # noqa: E402

P = Patch(ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP, DEV, MAP = "MainProgram", "Devices", "Mapping"
TOUCHED: list[tuple[str, str, int]] = []


def edit(prog, routine, rung, old, new, count=1):
    P.edit_rung(prog, routine, rung, old, new, count)
    TOUCHED.append((prog, routine, rung))


def prefix(prog, routine, rung, text):
    cur = P.get_rung(prog, routine, rung)
    P.set_rung(prog, routine, rung, text + cur)
    TOUCHED.append((prog, routine, rung))


def replace_nop(prog, routine, rung, text, comment=None):
    assert P.get_rung(prog, routine, rung) == "NOP();", (routine, rung)
    P.set_rung(prog, routine, rung, text, comment=comment)
    TOUCHED.append((prog, routine, rung))


RC = "BYPASS.Route_Config"
L1 = f"[EQ({RC},1) ,EQ({RC},4) ]"
L2 = f"[EQ({RC},2) ,EQ({RC},5) ]"
PS = "BYPASS.Phase_Scan"

# ============================================================== BYPASS_XFR routine
R: list[tuple[str, str | None]] = []


def rung(text, comment=None):
    R.append((text, comment))


rung("MOVE(BYPASS.Phase,BYPASS.Phase_Scan);",
     "Direct Discharge Bypass. Owns bypass intent only: SPG_BLP_XFR remains the sole blower/convey owner and no physical output is written here. "
     "Every transition tests Phase_Scan (snapshot taken here) so at most one transition acts per scan; later rungs win when two fire.")
rung("GT(BYPASS.Line_Clear_Weight_SP,0.0)GT(BYPASS.High_Resume_Weight_SP,BYPASS.Line_Clear_Weight_SP)GT(BYPASS.Line_Clear_Timeout_SP,0.0)GT(BLENDER_XFR.WEIGHT_STABILITY_TIME_SP,0.0)OTE(BYPASS.Setpoints_Valid);",
     "Unset (zero) bypass setpoints block Start and Resume; nothing is silently assumed.")
rung("XIC(BYPASS.Mode_Selected)XIO(BYPASS.Mode_Granted)XIC(BLENDER_XFR.STATES.0)XIO(BLENDER_XFR.ENABLED)XIC(CIP_MODE.STATES.0)XIO(CIP_MODE.Enable)XIC(CIP_DRY.STATES.0)XIO(CIP_DRY.Enable)XIO(CIP_BDR01_VESSEL_OPEN)XIO(CIP_BDR02_VESSEL_OPEN)XIO(SPG_BLP_XFR.Enabled)[XIC(SPG_BLP_XFR.STATES.0) ,XIC(SPG_BLP_XFR.STATES.1) ]OTL(BYPASS.Mode_Granted);",
     "Grant bypass mode only while the counted campaign and both CIP modes are idle. While granted, campaign Start and CIP Start are rejected.")
rung("XIO(BYPASS.Mode_Selected)EQ(BYPASS.Phase,0)OTU(BYPASS.Mode_Granted);")
rung("XIO(BYPASS.Active)MOVE(0,BYPASS.Route_Config);", "Route code from the HMI selection; frozen while bypass is active so a mid-run HMI change cannot move the route.")
rung(f"XIO(BYPASS.Active)[EQ(BYPASS.Source_Hopper,1) EQ(BYPASS.Destination,1) MOVE(1,{RC}) ,EQ(BYPASS.Source_Hopper,2) EQ(BYPASS.Destination,1) MOVE(2,{RC}) ,EQ(BYPASS.Source_Hopper,1) EQ(BYPASS.Destination,2) MOVE(4,{RC}) ,EQ(BYPASS.Source_Hopper,2) EQ(BYPASS.Destination,2) MOVE(5,{RC}) ];")
rung(f"XIC(BYPASS.Hose_Confirm_PB)XIO(HOSE_SWITCHES_INSTALLED)XIC(BYPASS.Mode_Granted)XIO(BYPASS.Active)NE({RC},0)[OTL(BYPASS.Hose_Confirmed) ,MOVE({RC},BYPASS.Confirmed_Route_Config) ];",
     "No hose switches installed: operator confirms the displayed route. Operator acknowledgment, not physical proof.")
rung(f"[NE({RC},BYPASS.Confirmed_Route_Config) ,XIO(BYPASS.Mode_Granted) ]OTU(BYPASS.Hose_Confirmed);")
rung(f"[XIC(HOSE_SWITCHES_INSTALLED) [EQ({RC},1) XIC(HOSE_SCH01_AT_BDR01_OK) ,EQ({RC},2) XIC(HOSE_SCH02_AT_BDR01_OK) ,EQ({RC},4) XIC(HOSE_SCH01_AT_BDR02_OK) ,EQ({RC},5) XIC(HOSE_SCH02_AT_BDR02_OK) ] ,XIO(HOSE_SWITCHES_INSTALLED) XIC(BYPASS.Hose_Confirmed) NE({RC},0) EQ({RC},BYPASS.Confirmed_Route_Config) ]OTE(BYPASS.Route_Valid);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIC(BYPASS.Setpoints_Valid)XIC(BYPASS.Route_Valid)XIC(BLENDER_XFR.CONVEY_FAULT_CLEAR)XIO(SPG_BLP_XFR.Enabled)XIO(SPG_BLP_XFR.Paused)OTE(BYPASS.Ready);",
     "Start permissive. CONVEY_FAULT_CLEAR already covers control power, blower alarms, weights valid, dust high level and SPG idle/wait.")
rung("[EQ(BYPASS.Phase,4) ,EQ(BYPASS.Phase,8) ]XIC(SPG_BLP_XFR.STATES.5)OTL(BYPASS.Purge_Seen);", "SPG purge (state 5) has been observed since the call dropped.")
rung(f"EQ(BYPASS.Phase,3)[{L1} LE(BLENDER_XFR.SCH01_WEIGHT,BYPASS.Line_Clear_Weight_SP) XIO(X01SCH01_LS_LSH.High_TMR.DN) ,{L2} LE(BLENDER_XFR.SCH02_WEIGHT,BYPASS.Line_Clear_Weight_SP) XIO(X01SCH02_LS_LSH.High_TMR.DN) ][MUL(BLENDER_XFR.WEIGHT_STABILITY_TIME_SP,1000,BYPASS.Line_Clear_TMR.PRE) ,TON(BYPASS.Line_Clear_TMR,?,?) ];",
     "End: the selected hopper must stay at or below Line_Clear_Weight_SP for the weight stability time before the convey call is dropped.")
rung("EQ(BYPASS.Phase,3)[MUL(BYPASS.Line_Clear_Timeout_SP,1000,BYPASS.Line_Clear_Timeout_TMR.PRE) ,TON(BYPASS.Line_Clear_Timeout_TMR,?,?) ];")
rung("XIC(BYPASS.Line_Clear_TMR.DN)OTE(BYPASS.Line_Clear);")
rung(f"EQ(BYPASS.Phase,2)XIO(BYPASS.High_Level_Feed_Hold)[{L1} XIC(X01SCH01_LS_LSH.High_TMR.DN) ,{L2} XIC(X01SCH02_LS_LSH.High_TMR.DN) ][OTL(BYPASS.High_Level_Feed_Hold) ,ADD(BYPASS.Hold_Count,1,BYPASS.Hold_Count) ];",
     "Hopper high: hold BBU feed only. The convey owner (call, enable, SPG) is not touched.")
rung(f"[{L1} LT(BLENDER_XFR.SCH01_WEIGHT,BYPASS.High_Resume_Weight_SP) XIO(X01SCH01_LS_LSH.High_TMR.DN) ,{L2} LT(BLENDER_XFR.SCH02_WEIGHT,BYPASS.High_Resume_Weight_SP) XIO(X01SCH02_LS_LSH.High_TMR.DN) ]OTU(BYPASS.High_Level_Feed_Hold);",
     "Feed may resume only below High_Resume_Weight_SP with the level switch clear.")
rung("XIC(BYPASS.End_PB)[EQ(BYPASS.Phase_Scan,1) ,EQ(BYPASS.Phase_Scan,2) ,EQ(BYPASS.Phase_Scan,6) ,EQ(BYPASS.Phase_Scan,7) ]OTL(BYPASS.End_Pending);")
# ---- transitions (later rungs win)
rung(f"EQ({PS},0)XIC(BYPASS.Start_PB)XIC(BYPASS.Ready)[MOVE(1,BYPASS.Phase) ,OTU(BYPASS.Complete) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Abort_Pending) ,OTU(BYPASS.Recovery_Required) ,OTU(BYPASS.Purge_Seen) ,OTU(BYPASS.Purge_Complete) ,OTU(BYPASS.High_Level_Feed_Hold) ,CLR(BYPASS.Fault_Reason) ,CLR(BYPASS.Hold_Count) ];",
     "Phase 0 to 1: establish the downstream route, valves, blower and airflow. No feed yet.")
rung(f"EQ({PS},1)XIC(BYPASS.Downstream_Air_Established)XIO(BYPASS.End_Pending)MOVE(2,BYPASS.Phase);", "Phase 1 to 2 once SPG_BLP_XFR reports convey state (route, valves and airflow proven).")
rung(f"EQ({PS},1)XIC(BYPASS.Downstream_Air_Established)XIC(BYPASS.End_Pending)MOVE(3,BYPASS.Phase);")
rung(f"EQ({PS},2)XIC(BYPASS.End_Pending)MOVE(3,BYPASS.Phase);", "End: feed stops first (Feed_Cmd needs Phase 2), then the hopper and line are cleared.")
rung(f"EQ({PS},3)XIC(BYPASS.Line_Clear)XIC(BYPASS.Downstream_Air_Established)[MOVE(4,BYPASS.Phase) ,OTU(BYPASS.Purge_Seen) ];", "Phase 3 to 4: drop the call; SPG ends convey and runs its existing purge.")
rung(f"EQ({PS},3)XIC(BYPASS.Line_Clear_Timeout_TMR.DN)XIO(BYPASS.Line_Clear)[MOVE(7,BYPASS.Phase) ,MOVE(3,BYPASS.Fault_Reason) ,OTL(BYPASS.Recovery_Required) ];",
     "Hopper did not clear in time: recovery required. A clean completion is never reported.")
rung(f"EQ({PS},4)XIC(BYPASS.Purge_Seen)[XIC(SPG_BLP_XFR.STATES.0) ,XIC(SPG_BLP_XFR.STATES.1) ]XIO(SPG_BLP_XFR.TRANS.10)[MOVE(0,BYPASS.Phase) ,OTL(BYPASS.Complete) ,OTL(BYPASS.Purge_Complete) ,OTU(BYPASS.Recovery_Required) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Hose_Confirmed) ,OTU(BYPASS.High_Level_Feed_Hold) ,OTU(BYPASS.Purge_Seen) ];",
     "Purge finished: release ownership and report Complete. No counted-campaign tag is written.")
rung(f"EQ({PS},8)XIC(BYPASS.Purge_Seen)[XIC(SPG_BLP_XFR.STATES.0) ,XIC(SPG_BLP_XFR.STATES.1) ]XIO(SPG_BLP_XFR.TRANS.10)[MOVE(0,BYPASS.Phase) ,OTL(BYPASS.Purge_Complete) ,OTU(BYPASS.Recovery_Required) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Abort_Pending) ,OTU(BYPASS.Hose_Confirmed) ,OTU(BYPASS.High_Level_Feed_Hold) ,OTU(BYPASS.Purge_Seen) ];",
     "Abort purge finished: release ownership. Complete stays false for an abort.")
rung(f"[EQ({PS},1) ,EQ({PS},2) ,EQ({PS},3) ,EQ({PS},4) ]XIC(BYPASS.Pause_PB)XIO(BYPASS.Abort_Pending)MOVE(6,BYPASS.Phase);",
     "Pause: feed, blower, fan and airlocks stop (SPG Paused latched below); ownership retained. Ignored while an abort is pending.")
rung(f"[EQ({PS},6) ,EQ({PS},7) ]XIC(BYPASS.Resume_PB)XIC(BYPASS.Route_Valid)XIC(BYPASS.Setpoints_Valid)[XIO(BYPASS.Recovery_Required) ,XIC(BYPASS.Recovery_Required) XIC(BLENDER_XFR.CONVEY_FAULT_CLEAR) ][XIO(BYPASS.Abort_Pending) MOVE(1,BYPASS.Phase) ,XIC(BYPASS.Abort_Pending) MOVE(8,BYPASS.Phase) ]OTU(BYPASS.Recovery_Required);",
     "Resume always re-enters phase 1 so route, valves and airflow are requalified; a pending abort resumes its purge instead.")
rung(f"[EQ({PS},1) ,EQ({PS},2) ,EQ({PS},3) ,EQ({PS},4) ,EQ({PS},8) ]XIC(SPG_BLP_XFR.TRANS.10)[MOVE(7,BYPASS.Phase) ,MOVE(1,BYPASS.Fault_Reason) ,OTL(BYPASS.Recovery_Required) ,OTU(BYPASS.Complete) ,OTU(BYPASS.Purge_Complete) ];",
     "SPG_BLP_XFR fault interruption: stop and require recovery; material may remain.")
rung(f"[EQ({PS},1) ,EQ({PS},2) ,EQ({PS},3) ,EQ({PS},6) ,EQ({PS},7) ]XIC(BYPASS.Abort_PB)XIO(BYPASS.Abort_Pending)[OTL(BYPASS.Abort_Pending) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Purge_Seen) ,XIC(BYPASS.Route_Valid) MOVE(8,BYPASS.Phase) ,XIO(BYPASS.Route_Valid) MOVE(7,BYPASS.Phase) MOVE(4,BYPASS.Fault_Reason) OTL(BYPASS.Recovery_Required) ];",
     "Abort: feed off, requalify the route when it is still valid and purge once; otherwise stop with recovery required (purge blocked, material may remain).")
rung(f"[XIC(SPG_BLP_XFR.Stop_PB) ,XIC(SPG_BLP_XFR.SEQ_RST_PB) ]XIC(BYPASS.Active)[MOVE(0,BYPASS.Phase) ,MOVE(2,BYPASS.Fault_Reason) ,OTL(BYPASS.Recovery_Required) ,OTU(BYPASS.Complete) ,OTU(BYPASS.Purge_Complete) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Abort_Pending) ,OTU(BYPASS.Hose_Confirmed) ,OTU(BYPASS.High_Level_Feed_Hold) ,OTU(BYPASS.Purge_Seen) ];",
     "Shared Stop / sequence reset releases bypass immediately. Recovery_Required stays set until a later clean purge.")
rung("XIC(BYPASS.Mode_Granted)[EQ(BYPASS.Phase,6) ,EQ(BYPASS.Phase,7) ]OTL(SPG_BLP_XFR.Paused);", "Pause/recovery uses the existing SPG Paused path (SPG to idle, blower/fan/airlocks off).")
rung("XIC(BYPASS.Mode_Granted)[EQ(BYPASS.Phase,1) ,EQ(BYPASS.Phase,2) ,EQ(BYPASS.Phase,3) ,EQ(BYPASS.Phase,4) ,EQ(BYPASS.Phase,8) ]OTU(SPG_BLP_XFR.Paused);")
# ---- outputs (after transitions, so they reflect this scan's phase)
rung("NE(BYPASS.Phase,0)OTE(BYPASS.Active);")
rung("[EQ(BYPASS.Phase,6) ,EQ(BYPASS.Phase,7) ]OTE(BYPASS.Paused);")
rung("[EQ(BYPASS.Phase,1) ,EQ(BYPASS.Phase,2) ,EQ(BYPASS.Phase,3) ,EQ(BYPASS.Phase,8) ]OTE(BYPASS.Convey_Call);", "Call for the selected lane (UTILITY aa_CALL_signal). Dropped in phase 4 so SPG purges.")
rung("[EQ(BYPASS.Phase,1) ,EQ(BYPASS.Phase,2) ,EQ(BYPASS.Phase,3) ,EQ(BYPASS.Phase,4) ,EQ(BYPASS.Phase,8) ]OTE(BYPASS.Convey_Enable);", "Requests SPG_BLP_XFR Enabled (single OTE in BLENDER_XFR r145).")
rung("XIC(BYPASS.Active)XIC(BYPASS.Convey_Call)XIC(SPG_BLP_XFR.STATES.4)XIO(SPG_BLP_XFR.Paused)XIO(SPG_BLP_XFR.TRANS.10)OTE(BYPASS.Downstream_Air_Established);",
     "SPG state 4 is reached only after valve proof and airflow proof, so it is the approved downstream-established condition.")
rung("XIC(BYPASS.Downstream_Air_Established)XIC(X02FAN01_MCY.High_TMR.DN)XIO(X02FLT01_LS_LSH.ALM.A)XIC(BYPASS.Setpoints_Valid)XIC(BYPASS.Route_Valid)XIO(BYPASS.End_Pending)XIO(BYPASS.Abort_Pending)OTE(BYPASS.Feed_Permission);")
rung("EQ(BYPASS.Phase,2)XIC(BYPASS.Feed_Permission)XIO(BYPASS.High_Level_Feed_Hold)OTE(BYPASS.Feed_Cmd);", "Only phase 2 can feed: End, Pause, Abort and Recovery all remove it in the same scan.")
rung("[EQ(BYPASS.Phase,4) ,EQ(BYPASS.Phase,8) ]XIC(SPG_BLP_XFR.STATES.5)OTE(BYPASS.Purge_Active);")
rung("MOVE(0,OPERATION_MODE);", "Display-only operation mode: 0 idle, 1 campaign, 2 bypass, 3 wet CIP, 4 dry CIP. Interlocks use the source bits.")
rung("XIC(CIP_DRY.Enable)MOVE(4,OPERATION_MODE);")
rung("XIC(CIP_MODE.Enable)MOVE(3,OPERATION_MODE);")
rung("XIC(BLENDER_XFR.ENABLED)MOVE(1,OPERATION_MODE);")
rung("XIC(BYPASS.Mode_Granted)MOVE(2,OPERATION_MODE);")
rung("CLR(BYPASS.Wait_Reason);",
     "Wait_Reason: 1 mode not granted (system busy), 2 setpoints invalid, 3 route not confirmed, 4 system fault/alarm, 5 establishing downstream, 6 feeding, 7 feed held hopper high, "
     "8 feed waiting (downstream air/dust), 9 End clearing hopper, 10 End purge, 11 paused, 12 recovery required, 13 abort purge, 14 complete, 15 ready.")
rung("XIC(BYPASS.Mode_Selected)XIO(BYPASS.Mode_Granted)MOVE(1,BYPASS.Wait_Reason);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIC(BYPASS.Ready)MOVE(15,BYPASS.Wait_Reason);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIO(BYPASS.Ready)XIC(BYPASS.Setpoints_Valid)XIC(BYPASS.Route_Valid)MOVE(4,BYPASS.Wait_Reason);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIO(BYPASS.Route_Valid)MOVE(3,BYPASS.Wait_Reason);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIO(BYPASS.Setpoints_Valid)MOVE(2,BYPASS.Wait_Reason);")
rung("XIC(BYPASS.Mode_Granted)EQ(BYPASS.Phase,0)XIC(BYPASS.Complete)MOVE(14,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,1)MOVE(5,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,2)XIO(BYPASS.Feed_Cmd)MOVE(8,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,2)XIC(BYPASS.Feed_Cmd)MOVE(6,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,2)XIC(BYPASS.High_Level_Feed_Hold)MOVE(7,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,3)MOVE(9,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,4)MOVE(10,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,6)MOVE(11,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,7)MOVE(12,BYPASS.Wait_Reason);")
rung("EQ(BYPASS.Phase,8)MOVE(13,BYPASS.Wait_Reason);")
rung("[XIC(BYPASS.Hose_Confirm_PB) OTU(BYPASS.Hose_Confirm_PB) ,XIC(BYPASS.Start_PB) OTU(BYPASS.Start_PB) ,XIC(BYPASS.End_PB) OTU(BYPASS.End_PB) ,XIC(BYPASS.Pause_PB) OTU(BYPASS.Pause_PB) ,XIC(BYPASS.Resume_PB) OTU(BYPASS.Resume_PB) ,XIC(BYPASS.Abort_PB) OTU(BYPASS.Abort_PB) ];",
     "Momentary HMI commands are consumed (or discarded) every scan; none can queue.")
P.add_routine(MP, "BYPASS_XFR", R)

# ============================================================== MainRoutine order
P.set_rung(MP, "MainRoutine", 1, "JSR(BYPASS_XFR,0);", expect="JSR(UTILITY,0);")
P.set_rung(MP, "MainRoutine", 2, "JSR(UTILITY,0);", expect="JSR(BLENDER_XFR,0);")
P.set_rung(MP, "MainRoutine", 3, "JSR(BLENDER_XFR,0);", expect="JSR(SPG_BLP_XFR,0);")
P.set_rung(MP, "MainRoutine", 4, "JSR(SPG_BLP_XFR,0);", expect="JSR(SPG_CIP,0);")
P.append_rung(MP, "MainRoutine", "JSR(SPG_CIP,0);")

# ============================================================== UTILITY
edit(MP, "UTILITY", 4, "EQ(BLENDER_XFR.BLENDER_CONFIG,1)OTE(BLENDER_XFR.BDR01_SELECTED);",
     f"[EQ(BLENDER_XFR.BLENDER_CONFIG,1) XIO(BYPASS.Mode_Granted) ,XIC(BYPASS.Mode_Granted) [EQ({RC},1) ,EQ({RC},2) ] ]OTE(BLENDER_XFR.BDR01_SELECTED);")
edit(MP, "UTILITY", 6, "EQ(BLENDER_XFR.BLENDER_CONFIG,2)OTE(BLENDER_XFR.BDR02_SELECTED);",
     f"[EQ(BLENDER_XFR.BLENDER_CONFIG,2) XIO(BYPASS.Mode_Granted) ,XIC(BYPASS.Mode_Granted) [EQ({RC},4) ,EQ({RC},5) ] ]OTE(BLENDER_XFR.BDR02_SELECTED);")
for n in (7, 8, 9, 10):
    name = {7: "HOSE_SCH01_AT_BDR01_OK", 8: "HOSE_SCH01_AT_BDR02_OK", 9: "HOSE_SCH02_AT_BDR01_OK", 10: "HOSE_SCH02_AT_BDR02_OK"}[n]
    code = {7: 1, 8: 4, 9: 2, 10: 5}[n]
    edit(MP, "UTILITY", n, ",XIO(HOSE_SWITCHES_INSTALLED) XIC(BLENDER_XFR.HOSE_LINEUP_CONFIRMED)", ",XIO(HOSE_SWITCHES_INSTALLED) XIO(BYPASS.Mode_Granted) XIC(BLENDER_XFR.HOSE_LINEUP_CONFIRMED)")
    if n in (7, 10):
        edit(MP, "UTILITY", n, ",XIO(HOSE_SWITCHES_INSTALLED) XIO(CIP_DRY.TRANS.0)", ",XIO(HOSE_SWITCHES_INSTALLED) XIO(BYPASS.Mode_Granted) XIO(CIP_DRY.TRANS.0)")
    leg = f",XIO(HOSE_SWITCHES_INSTALLED) XIC(BYPASS.Mode_Granted) XIC(BYPASS.Hose_Confirmed) EQ({RC},BYPASS.Confirmed_Route_Config) EQ({RC},{code}) "
    edit(MP, "UTILITY", n, f"]OTE({name});", f"{leg}]OTE({name});")
for n in range(13, 20):
    prefix(MP, "UTILITY", n, "XIO(BYPASS.Mode_Granted)")
replace_nop(MP, "UTILITY", 28, f"XIC(BYPASS.Mode_Granted)MOVE({RC},BLENDER_XFR.CONVEY_CONFIG);",
            comment="Bypass route code in force (1 SCH01-BDR01, 2 SCH02-BDR01, 4 SCH01-BDR02, 5 SCH02-BDR02). Mutually exclusive with r13-r19 through BYPASS.Mode_Granted.")
edit(MP, "UTILITY", 20,
     "XIC(BLENDER_XFR.CUST_INTERLOCK)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[XIO(BLENDER_XFR.CAMPAIGN_PAUSED) ,XIC(BLENDER_XFR.ABORT_PENDING) XIO(BLENDER_XFR.CONVEY_RECOVERY_REQUIRED) ][XIC(BLENDER_XFR.BDR01_SELECTED) ,XIC(BLENDER_XFR.BDR02_SELECTED) ][XIC(BLENDER_XFR.STATES.3) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) ,XIC(BLENDER_XFR.STATES.4) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) ]OTE(aa_CALL_signal);",
     "XIC(BLENDER_XFR.CUST_INTERLOCK)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[XIC(BLENDER_XFR.BDR01_SELECTED) ,XIC(BLENDER_XFR.BDR02_SELECTED) ][[XIO(BLENDER_XFR.CAMPAIGN_PAUSED) ,XIC(BLENDER_XFR.ABORT_PENDING) XIO(BLENDER_XFR.CONVEY_RECOVERY_REQUIRED) ][XIC(BLENDER_XFR.STATES.3) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) ,XIC(BLENDER_XFR.STATES.4) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) ] ,XIC(BYPASS.Convey_Call) ]OTE(aa_CALL_signal);")

# ============================================================== BLENDER_XFR
prefix(MP, "BLENDER_XFR", 4, "XIO(BYPASS.Mode_Granted)")
edit(MP, "BLENDER_XFR", 82, "EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,1)XIC(BLENDER_XFR.SCH01_REFILL_REQUIRED)OTE(BLENDER_XFR.SCH01_REFILL);",
     f"[EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,1) XIC(BLENDER_XFR.SCH01_REFILL_REQUIRED) ,XIC(BYPASS.Feed_Cmd) {L1} ]OTE(BLENDER_XFR.SCH01_REFILL);")
edit(MP, "BLENDER_XFR", 83, "EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,2)XIC(BLENDER_XFR.SCH02_REFILL_REQUIRED)OTE(BLENDER_XFR.SCH02_REFILL);",
     f"[EQ(BLENDER_XFR.ACTIVE_REFILL_SOURCE,2) XIC(BLENDER_XFR.SCH02_REFILL_REQUIRED) ,XIC(BYPASS.Feed_Cmd) {L2} ]OTE(BLENDER_XFR.SCH02_REFILL);")
edit(MP, "BLENDER_XFR", 145,
     "[XIC(BLENDER_XFR.STATES.3) ,XIC(BLENDER_XFR.STATES.4) ]XIO(BLENDER_XFR.CONVEY_RECOVERY_REQUIRED)XIO(SPG_BLP_XFR.Paused)XIC(BLENDER_XFR.CONFIG_VALID)[XIO(BLENDER_XFR.ABORT_PENDING) EQ(BLENDER_XFR.ABORT_REASON,0) ,XIC(BLENDER_XFR.ABORT_PENDING) XIO(ABORT_PURGE_COMPLETE) ]OTE(SPG_BLP_XFR.Enabled);",
     "[[XIC(BLENDER_XFR.STATES.3) ,XIC(BLENDER_XFR.STATES.4) ]XIO(BLENDER_XFR.CONVEY_RECOVERY_REQUIRED)XIO(SPG_BLP_XFR.Paused)XIC(BLENDER_XFR.CONFIG_VALID)[XIO(BLENDER_XFR.ABORT_PENDING) EQ(BLENDER_XFR.ABORT_REASON,0) ,XIC(BLENDER_XFR.ABORT_PENDING) XIO(ABORT_PURGE_COMPLETE) ] ,XIC(BYPASS.Convey_Enable) XIO(SPG_BLP_XFR.Paused) ]OTE(SPG_BLP_XFR.Enabled);")
# campaign end clears every bag/load lifecycle flag (stale flags after Abort made BAG EMPTY / stall logic act outside a campaign)
edit(MP, "BLENDER_XFR", 137, ",CLR(BLENDER_XFR.WAIT_REASON) ];",
     ",CLR(BLENDER_XFR.WAIT_REASON) ,OTU(BLENDER_XFR.BBU01_BAG_ACTIVE) ,OTU(BLENDER_XFR.BBU02_BAG_ACTIVE) ,OTU(BLENDER_XFR.BBU01_MATERIAL_SEEN) ,OTU(BLENDER_XFR.BBU02_MATERIAL_SEEN) ,OTU(BLENDER_XFR.BBU01_BAG_CHANGE_REQUIRED) ,OTU(BLENDER_XFR.BBU02_BAG_CHANGE_REQUIRED) ,OTU(BLENDER_XFR.BBU01_NO_FLOW) ,OTU(BLENDER_XFR.BBU02_NO_FLOW) ,OTU(BLENDER_XFR.BGD_LOAD_ACTIVE) ,OTU(BLENDER_XFR.BGD_LOAD_MATERIAL_SEEN) ];")
for text, cm in (
    ("[XIC(BLENDER_XFR.STATES.3) ,XIC(BYPASS.Convey_Enable) " + L1 + " ]OTE(CONVEY_LANE1_CALL);",
     "SCH01 lane convey call: counted campaign BLENDER state 3 or bypass lane 1. Placed after the state rungs so consumers see the current scan."),
    ("[XIC(BLENDER_XFR.STATES.4) ,XIC(BYPASS.Convey_Enable) " + L2 + " ]OTE(CONVEY_LANE2_CALL);", "SCH02 lane convey call: BLENDER state 4 or bypass lane 2."),
    ("[XIC(BLENDER_XFR.CAMPAIGN_PAUSED) ,XIC(BYPASS.Paused) ]OTE(OP_PAUSED);", "Counted campaign or bypass is paused (device manual branches and solimar pads are gated on this)."),
):
    n = P.append_rung(MP, "BLENDER_XFR", text, cm)
    TOUCHED.append((MP, "BLENDER_XFR", n))

# ============================================================== SPG_BLP_XFR
edit(MP, "SPG_BLP_XFR", 3, "[XIC(BLENDER_XFR.STATES.3) ,XIC(BLENDER_XFR.STATES.4) ]", "[XIC(CONVEY_LANE1_CALL) ,XIC(CONVEY_LANE2_CALL) ]")
edit(MP, "SPG_BLP_XFR", 6, ",XIC(BLENDER_XFR.ABORT_PENDING) ]XIO(SPG_BLP_XFR.Paused)", ",XIC(BLENDER_XFR.ABORT_PENDING) ,XIC(BYPASS.Abort_Pending) ]XIO(SPG_BLP_XFR.Paused)")
edit(MP, "SPG_BLP_XFR", 10, "XIO(BLENDER_XFR.ABORT_PENDING) [", "XIO(BLENDER_XFR.ABORT_PENDING) XIO(BYPASS.Abort_Pending) [")
edit(MP, "SPG_BLP_XFR", 10, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) XIO(BLENDER_XFR.SCH02_CONNECTED) ]",
     f"EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) XIO(BLENDER_XFR.SCH02_CONNECTED) ,XIC(BYPASS.Convey_Enable) {L1} XIO(BLENDER_XFR.SCH01_CONNECTED) ,XIC(BYPASS.Convey_Enable) {L2} XIO(BLENDER_XFR.SCH02_CONNECTED) ]")
edit(MP, "SPG_BLP_XFR", 29, "XIC(SPG_BLP_XFR.STATES.4) TON(SPG_BLP_XFR.TIMERS[9],?,?)", "XIC(SPG_BLP_XFR.STATES.4) XIO(BYPASS.Feed_Cmd) TON(SPG_BLP_XFR.TIMERS[9],?,?)")
edit(MP, "SPG_BLP_XFR", 32, "XIO(BLENDER_XFR.ENABLED)[", "XIO(BLENDER_XFR.ENABLED)XIO(BYPASS.Active)[")
edit(MP, "SPG_BLP_XFR", 40, "[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) MOVE(BLENDER_XFR.SCH01_WEIGHT,SPG_BLP_XFR.SP[13]) ,EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) MOVE(BLENDER_XFR.SCH02_WEIGHT,SPG_BLP_XFR.SP[13]) ]",
     f"[[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) ,XIC(BYPASS.Convey_Enable) {L1} ] MOVE(BLENDER_XFR.SCH01_WEIGHT,SPG_BLP_XFR.SP[13]) ,[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) ,XIC(BYPASS.Convey_Enable) {L2} ] MOVE(BLENDER_XFR.SCH02_WEIGHT,SPG_BLP_XFR.SP[13]) ]")
replace_nop(MP, "SPG_BLP_XFR", 41, "XIC(BYPASS.Feed_Cmd)MOVE(SPG_BLP_XFR.SP[13],SPG_BLP_XFR.SP[11]);",
            comment="Bypass: feed and convey together may hold hopper weight level, so the no-weight baseline follows the weight while BBU feed is commanded. With feed off the normal no-weight rule applies.")

# ============================================================== Valves
edit(DEV, "Valves", 1, "EQ(BLENDER_XFR.BLENDER_CONFIG,1)", "XIC(BLENDER_XFR.BDR01_SELECTED)")
edit(DEV, "Valves", 1, "EQ(BLENDER_XFR.BLENDER_CONFIG,2)", "XIC(BLENDER_XFR.BDR02_SELECTED)")
edit(DEV, "Valves", 2, "XIC(BLENDER_XFR.STATES.3) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1)", "XIC(CONVEY_LANE1_CALL)")
edit(DEV, "Valves", 2, "XIC(BLENDER_XFR.STATES.4) EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)", "XIC(CONVEY_LANE2_CALL)")
edit(DEV, "Valves", 2, "XIC(X01SCH02_ZSC.MI)", "[XIC(X01SCH02_ZSC.MI) ,XIC(BYPASS.Convey_Enable) NE(BYPASS.Phase,1) ]")
edit(DEV, "Valves", 2, "XIC(X01SCH06_ZSC.MI)", "[XIC(X01SCH06_ZSC.MI) ,XIC(BYPASS.Convey_Enable) NE(BYPASS.Phase,1) ]")

# ============================================================== Devices: lane tags and pause gating
L3, L4 = "BLENDER_XFR.STATES.3", "BLENDER_XFR.STATES.4"
for routine, rg, lane in (("X01ALK03", 7, 3), ("X01ALK03", 10, 3), ("X01ALK04", 6, 4), ("X01ALK04", 11, 4), ("X01BFV02", 4, 3), ("X01BFV04", 4, 4), ("X01SCH01", 4, 3), ("X01SCH05", 4, 4),
                          ("X01VLV03", 4, 3), ("X01VLV05", 4, 4), ("X01VLV07", 4, 4), ("X01VLV08", 4, 3), ("X01VLV09", 4, 3), ("X01VLV10", 4, 4), ("X01SCH04", 4, 3), ("X01SCH08", 4, 4)):
    edit(DEV, routine, rg, f"XIC({L3 if lane == 3 else L4})", f"XIC(CONVEY_LANE{1 if lane == 3 else 2}_CALL)")
for routine, rg in (("X01ALK03", 10), ("X01ALK04", 11), ("X01ALK01", 5), ("X01ALK01", 7), ("X01ALK02", 5), ("X01ALK02", 7), ("X01BLP01", 4), ("X01FAN01", 4), ("X01SCH04", 4), ("X01SCH08", 4)):
    edit(DEV, routine, rg, "XIO(BLENDER_XFR.CAMPAIGN_PAUSED)", "XIO(OP_PAUSED)")
edit(DEV, "X01SCH04", 4, "XIC(BLENDER_XFR.ENABLED)", "[XIC(BLENDER_XFR.ENABLED) ,XIC(BYPASS.Active) ]")

# ============================================================== SPG_CIP
prefix(MP, "SPG_CIP", 2, "XIO(BYPASS.Mode_Granted)")
prefix(MP, "SPG_CIP", 40, "XIO(BYPASS.Mode_Granted)")
for n, v in ((22, "CIP_BDR01_VESSEL_OPEN"), (23, "CIP_BDR02_VESSEL_OPEN"), (51, "CIP_BDR01_VESSEL_OPEN"), (52, "CIP_BDR02_VESSEL_OPEN")):
    edit(MP, "SPG_CIP", n, f"XIO(CIP_DRY.Enable) OTL({v})", f"XIO(CIP_DRY.Enable) XIO(BYPASS.Mode_Granted) OTL({v})")

# ============================================================== validation
seen = set()
for prog, routine, n in TOUCHED:
    if (prog, routine, n) in seen:
        continue
    seen.add((prog, routine, n))
    parse_rung(P.get_rung(prog, routine, n))
for text, _ in R:
    parse_rung(text)
P.save()
print(f"phase 3 written: BYPASS_XFR {len(R)} rungs, {len(seen)} existing rungs edited/added")
