"""Phase 3b (2026-09-30): defects found by running the bypass in the offline scan emulator.

B1  End with the hopper already at/below the clear weight: nothing is left to convey, so the SPG no-weight monitor must not run
    (it tripped during the line-clear debounce and sent a clean End to recovery). While material remains above the clear
    weight the normal no-weight rule still applies.

B2  Power-up reset of bypass ownership (first scan).
B3  Fault during abort purge must not leave Purge_Seen set; Resume clears Fault_Reason.
B4  Clean release clears Fault_Reason.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from l5x_patch import Patch  # noqa: E402
from plc_helper.neutral_text import parse_rung  # noqa: E402

P = Patch(ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP = "MainProgram"
P.edit_rung(MP, "SPG_BLP_XFR", 29, "XIC(SPG_BLP_XFR.STATES.4) XIO(BYPASS.Feed_Cmd) TON(", "XIC(SPG_BLP_XFR.STATES.4) XIO(BYPASS.Feed_Cmd) XIO(BYPASS.Line_Clear_TMR.EN) TON(")
parse_rung(P.get_rung(MP, "SPG_BLP_XFR", 29))

def find_rung(routine, marker):
    hits = [n for n in range(P.rung_count(MP, routine)) if marker in P.get_rung(MP, routine, n)]
    assert len(hits) == 1, (marker, hits)
    return hits[0]


# B3  A fault during the abort purge left Purge_Seen set, so Resume could report a clean abort purge without purging again.
#     Faults and Resume now clear it; Resume also clears Fault_Reason.
n = find_rung("BYPASS_XFR", "XIC(BYPASS.Resume_PB)XIC(BYPASS.Route_Valid)")
P.edit_rung(MP, "BYPASS_XFR", n, "]OTU(BYPASS.Recovery_Required);", "]OTU(BYPASS.Recovery_Required)OTU(BYPASS.Purge_Seen)CLR(BYPASS.Fault_Reason);")
n = find_rung("BYPASS_XFR", "MOVE(1,BYPASS.Fault_Reason)")
P.edit_rung(MP, "BYPASS_XFR", n, ",OTU(BYPASS.Purge_Complete) ];", ",OTU(BYPASS.Purge_Complete) ,OTU(BYPASS.Purge_Seen) ];")

# B4  A clean release (End purge or abort purge) must not leave an earlier fault code on the HMI.
for marker in ("EQ(BYPASS.Phase_Scan,4)XIC(BYPASS.Purge_Seen)", "EQ(BYPASS.Phase_Scan,8)XIC(BYPASS.Purge_Seen)"):
    n = find_rung("BYPASS_XFR", marker)
    P.edit_rung(MP, "BYPASS_XFR", n, ",OTU(BYPASS.Purge_Seen) ];", ",OTU(BYPASS.Purge_Seen) ,CLR(BYPASS.Fault_Reason) ];")

# B2  Power-up: bypass state is retentive but SPG/BLENDER reset on the first scan. Reset bypass too; if it was active,
#     flag recovery (material may remain). Inserted as rung 0 so the phase snapshot sees the reset.
P.insert_rung(MP, "BYPASS_XFR", 0,
              "XIC(S:FS)[MOVE(0,BYPASS.Phase) ,[XIC(BYPASS.Active) ,XIC(BYPASS.Convey_Enable) ] OTL(BYPASS.Recovery_Required) ,OTU(BYPASS.Complete) ,OTU(BYPASS.Purge_Complete) ,OTU(BYPASS.End_Pending) ,OTU(BYPASS.Abort_Pending) ,OTU(BYPASS.Hose_Confirmed) ,OTU(BYPASS.High_Level_Feed_Hold) ,OTU(BYPASS.Purge_Seen) ,OTU(BYPASS.Mode_Granted) ];",
              "First scan: SPG_BLP_XFR and BLENDER_XFR reset, so bypass releases ownership too and never resumes by itself. Recovery_Required is raised if it was running.")
parse_rung(P.get_rung(MP, "BYPASS_XFR", 0))
P.save()
print("phase 3b written")
