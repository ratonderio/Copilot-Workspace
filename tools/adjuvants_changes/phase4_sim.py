"""Phase 4 (2026-09-30): SIM / HMI-driven test support for bypass, plus one SIM loader defect.

S1  SIM_TEST_SETUP: the baseline loader cleared SIM_LOAD_BASELINE_PB (r14) before r15 (BBU stall setpoints) could run,
    so those setpoints were never loaded. Order fixed; bypass baseline setpoints added; PB clear moved last.
S2  SIM plant responds to bypass: hopper fill from the bypass source bag, lane convey, airlock Hz/pressure, route-switch
    feedback from CONVEY_CONFIG, bypass bag reload PB. Campaign behavior is unchanged: every bypass term is an added OR leg.
S3  SIM_HMI_SESSION idle check includes bypass.
Nothing here writes BYPASS.Phase, SPG/BLENDER states, NEXT_HOPPER, purge/complete or any accounting tag.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from l5x_patch import Patch  # noqa: E402
from plc_helper.neutral_text import parse_rung  # noqa: E402

P = Patch(ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP, MAP = "MainProgram", "Mapping"
TOUCHED = []
RC = "BYPASS.Route_Config"
L1 = f"[EQ({RC},1) ,EQ({RC},4) ]"
L2 = f"[EQ({RC},2) ,EQ({RC},5) ]"


def edit(prog, routine, rung, old, new, count=1):
    P.edit_rung(prog, routine, rung, old, new, count)
    TOUCHED.append((prog, routine, rung))


# ---- S1: loader order (r14 <- stall setpoints, r15 <- bypass setpoints, r16 <- PB clear)
stall = P.get_rung(MP, "SIM_TEST_SETUP", 15)
clear = P.get_rung(MP, "SIM_TEST_SETUP", 14)
assert clear == "XIC(SIM_LOAD_BASELINE_PB)OTU(SIM_LOAD_BASELINE_PB);"
P.set_rung(MP, "SIM_TEST_SETUP", 14, stall)
P.set_rung(MP, "SIM_TEST_SETUP", 15, "XIC(SIM_LOAD_BASELINE_PB)XIC(SIM_BASELINE_LOAD_OK)[MOVE(2.0,BYPASS.Line_Clear_Weight_SP) ,MOVE(300.0,BYPASS.High_Resume_Weight_SP) ,MOVE(120.0,BYPASS.Line_Clear_Timeout_SP) ];",
           comment="Bypass baseline setpoints (SIM only; process engineering values remain open). Loader PB is cleared by the last rung.")
P.append_rung(MP, "SIM_TEST_SETUP", clear)
TOUCHED += [(MP, "SIM_TEST_SETUP", 14), (MP, "SIM_TEST_SETUP", 15), (MP, "SIM_TEST_SETUP", 16)]

# ---- S3: HMI session idle and bypass bag reload
edit(MP, "SIM_HMI_SESSION", 0, "XIC(BLENDER_XFR.STATES.0)XIO(BLENDER_XFR.ENABLED)", "XIC(BLENDER_XFR.STATES.0)XIO(BLENDER_XFR.ENABLED)XIO(BYPASS.Active)XIO(BYPASS.Mode_Granted)")
n = P.append_rung(MP, "SIM_HMI_SESSION",
                  f"XIC(SIM_ENABLED)XIC(SIM_TEST.Engineer_Permit)XIC(SIM_HMI_ACTIVE)XIC(SIM_PLANT.Active)XIC(SIM_HMI_BYPASS_BAG_PB)XIC(BYPASS.Active)[{L1} MOVE(SIM_ACTIVE_CASE.BBU01_Bag_Mass,SIM_PLANT.BBU01_Mass_Remaining) ,{L2} MOVE(SIM_ACTIVE_CASE.BBU02_Bag_Mass,SIM_PLANT.BBU02_Mass_Remaining) ];",
                  "HMI SIM: the operator places a new simulated source bag for the running bypass. The plant mass is the only thing changed.")
TOUCHED.append((MP, "SIM_HMI_SESSION", n))
n = P.append_rung(MP, "SIM_HMI_SESSION", "XIC(SIM_HMI_BYPASS_BAG_PB)OTU(SIM_HMI_BYPASS_BAG_PB);")
TOUCHED.append((MP, "SIM_HMI_SESSION", n))

# ---- S2: plant
edit(MAP, "SIM_TEST_PLANT", 2, "XIC(BLENDER_XFR.BBU01_BAG_ACTIVE)XIO(SIM_PLANT.BBU01_Bag_Active_Prev)", f"[XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) ,XIC(BYPASS.Active) {L1} ]XIO(SIM_PLANT.BBU01_Bag_Active_Prev)")
edit(MAP, "SIM_TEST_PLANT", 3, "XIC(BLENDER_XFR.BBU02_BAG_ACTIVE)XIO(SIM_PLANT.BBU02_Bag_Active_Prev)", f"[XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) ,XIC(BYPASS.Active) {L2} ]XIO(SIM_PLANT.BBU02_Bag_Active_Prev)")
edit(MAP, "SIM_TEST_PLANT", 25, "XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) OTE(SIM_PLANT.BBU01_Bag_Active_Prev)", f"[XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) ,XIC(BYPASS.Active) {L1} ] OTE(SIM_PLANT.BBU01_Bag_Active_Prev)")
edit(MAP, "SIM_TEST_PLANT", 25, "XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) OTE(SIM_PLANT.BBU02_Bag_Active_Prev)", f"[XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) ,XIC(BYPASS.Active) {L2} ] OTE(SIM_PLANT.BBU02_Bag_Active_Prev)")
edit(MAP, "SIM_TEST_PLANT", 12, "XIC(BLENDER_XFR.BBU01_BAG_ACTIVE)[ADD(", f"[XIC(BLENDER_XFR.BBU01_BAG_ACTIVE) ,XIC(BYPASS.Active) {L1} ][ADD(")
edit(MAP, "SIM_TEST_PLANT", 19, "XIC(BLENDER_XFR.BBU02_BAG_ACTIVE)[ADD(", f"[XIC(BLENDER_XFR.BBU02_BAG_ACTIVE) ,XIC(BYPASS.Active) {L2} ][ADD(")
edit(MAP, "SIM_TEST_PLANT", 22, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1)XIC(SPG_BLP_XFR.STATES.4)", f"[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) ,XIC(BYPASS.Convey_Enable) {L1} ]XIC(SPG_BLP_XFR.STATES.4)")
edit(MAP, "SIM_TEST_PLANT", 24, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)XIC(SPG_BLP_XFR.STATES.4)", f"[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) ,XIC(BYPASS.Convey_Enable) {L2} ]XIC(SPG_BLP_XFR.STATES.4)")
edit(MAP, "SIM_TEST_PLANT", 26, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1)MOVE(", f"[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1) ,XIC(BYPASS.Convey_Enable) {L1} ]MOVE(")
edit(MAP, "SIM_TEST_PLANT", 27, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)MOVE(", f"[EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2) ,XIC(BYPASS.Convey_Enable) {L2} ]MOVE(")
edit(MAP, "SIM_TEST_PLANT", 28, "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,0)MOVE(", "EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,0)XIO(BYPASS.Convey_Enable)MOVE(")

# ---- S2: simulated hose-route switch feedback follows the route in force (campaign CONVEY_CONFIG or bypass route)
for rung, old, codes in (
    (5, "EQ(BLENDER_XFR.BLENDER_CONFIG,1) XIC(BLENDER_XFR.SCH01_SELECTED)", (1, 3)),
    (6, "EQ(BLENDER_XFR.BLENDER_CONFIG,2) XIC(BLENDER_XFR.SCH01_SELECTED)", (4, 6)),
    (7, "EQ(BLENDER_XFR.BLENDER_CONFIG,1) XIC(BLENDER_XFR.SCH02_SELECTED)", (2, 3)),
    (8, "EQ(BLENDER_XFR.BLENDER_CONFIG,2) XIC(BLENDER_XFR.SCH02_SELECTED)", (5, 6)),
):
    edit(MAP, "SIM_TEST_IO_OVERRIDE", rung, old, f"[EQ(BLENDER_XFR.CONVEY_CONFIG,{codes[0]}) ,EQ(BLENDER_XFR.CONVEY_CONFIG,{codes[1]}) ]")

for prog, routine, n in dict.fromkeys(TOUCHED):
    parse_rung(P.get_rung(prog, routine, n))
P.save()
print(f"phase 4 written: {len(set(TOUCHED))} rungs edited/added")
