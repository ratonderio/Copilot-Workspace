"""Phase 1 (2026-09-30) repairs R1-R5 from records/BASELINE_CHECKPOINT_2026-09-30.md.

Applied 2026-09-30. Applies the listed edits to Adjuvants_current.L5X with per-rung guards; run only
(engineer approved in-place L5X edits). Afterwards run tools/regen_adjuvants_exports.py.
Not idempotent: the guards fail loudly if the 2026-09-29 text is no longer present.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch  # noqa: E402

P = Patch(Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
MP, MAP = "MainProgram", "Mapping"

# R1
P.edit_rung(MAP, "Panel_1_DI", 54, " ,XIC(TEST_DINT.10) ]OTE(X01BLP01_MCY.MI);", " ]OTE(X01BLP01_MCY.MI);")

# R2
assert P.get_rung(MP, "UTILITY", 29) == "NOP();"
P.set_rung(MP, "UTILITY", 29, "[LT(CAMPAIGN_HIST_VIEW_INDX,0) ,GT(CAMPAIGN_HIST_VIEW_INDX,29) ]MOVE(0,CAMPAIGN_HIST_VIEW_INDX);",
           comment="Clamp HMI-written history view index to the deployed CAMPAIGN_HISTORY bounds before r32-r34 (array subscript protection)")

# R3
P.edit_rung(MP, "BLENDER_XFR", 36, "XIC(BLENDER_XFR.BBU01_BAG_ACTIVE)XIC(BLENDER_XFR.BBU01_MATERIAL_SEEN)",
            "XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.BBU01_BAG_ACTIVE)XIC(BLENDER_XFR.BBU01_MATERIAL_SEEN)")
P.edit_rung(MP, "BLENDER_XFR", 37, "XIC(BLENDER_XFR.BBU02_BAG_ACTIVE)XIC(BLENDER_XFR.BBU02_MATERIAL_SEEN)",
            "XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.BBU02_BAG_ACTIVE)XIC(BLENDER_XFR.BBU02_MATERIAL_SEEN)")

# R4
P.edit_rung(MP, "BLENDER_XFR", 11, "XIC(BLENDER_XFR.ENABLED)XIC(SPG_BLP_XFR.Pause_PB)",
            "XIC(BLENDER_XFR.ENABLED)XIO(BLENDER_XFR.ABORT_PENDING)XIC(SPG_BLP_XFR.Pause_PB)")
P.edit_rung(MP, "BLENDER_XFR", 15, "[XIC(BLENDER_XFR.ABORT_PENDING) XIC(SPG_BLP_XFR.Resume_PB) OTU(SPG_BLP_XFR.Resume_PB) ,",
            "[XIC(BLENDER_XFR.ABORT_PENDING) XIC(SPG_BLP_XFR.Resume_PB) OTU(SPG_BLP_XFR.Resume_PB) ,"
            "XIC(BLENDER_XFR.ABORT_PENDING) XIC(SPG_BLP_XFR.Pause_PB) OTU(SPG_BLP_XFR.Pause_PB) ,")

# R5
P.edit_rung(MP, "BLENDER_XFR", 3, "GE(BLENDER_XFR.RESIDUAL_WT_SP,X01SCH02_LDC01.EMPTYALM.SP)[XIO(BLENDER_XFR.BGD_SOURCE_SELECTED)",
            "GE(BLENDER_XFR.RESIDUAL_WT_SP,X01SCH02_LDC01.EMPTYALM.SP)[XIO(BLENDER_XFR.BBU_SOURCE_SELECTED) ,XIC(BBU_SWITCHES_INSTALLED) ,"
            "GT(BLENDER_XFR.BBU_STALL_BAND_SP,0.0) GT(BLENDER_XFR.BBU_STALL_TIME_SP,0.0) GT(BBU_MIN_DELIVERY_WT_SP,0.0) ]"
            "[XIO(BLENDER_XFR.BGD_SOURCE_SELECTED)")
P.save()
print("phase 1 repairs written")
