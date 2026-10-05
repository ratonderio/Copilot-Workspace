"""R6 (2026-10-06): Start is blocked until the auto airlock speed of every selected hopper is entered.

Problem: after a download `X01ALK03_VFD.CMD_SPD.HA_SP` and `X01ALK04_VFD.CMD_SPD.HA_SP` are 0 and nothing sets them. In Auto the
airlock command is HA_SP (`X01ALK03` r11), so a campaign starts, fills the hopper and then never conveys; the operator sees a
recovery-required stop with no hint. Same convention as R5: required setpoints at 0 block Start.

Change: `BLENDER_XFR` r3 (SEQUENCE_SETPOINTS_VALID) gains `[XIO(SCH01_SELECTED), GT(ALK03 HA_SP,0)]` and the SCH02/ALK04 equivalent.
SEQUENCE_SETPOINTS_VALID is read only by the Start permissive (r4), so a later change cannot disturb a running campaign.
Not idempotent: the guard fails if r3 no longer has the expected tail. Afterwards run tools/regen_adjuvants_exports.py.
Bypass is untouched (dormant).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from l5x_patch import Patch  # noqa: E402
from plc_helper.neutral_text import parse_rung  # noqa: E402

P = Patch(ROOT / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X")
tail = "GT(BLENDER_XFR.BGD_STALL_BAND_SP,0.0) ]OTE(BLENDER_XFR.SEQUENCE_SETPOINTS_VALID);"
assert P.get_rung("MainProgram", "BLENDER_XFR", 3).endswith(tail)
P.edit_rung("MainProgram", "BLENDER_XFR", 3, tail,
            "GT(BLENDER_XFR.BGD_STALL_BAND_SP,0.0) ]"
            "[XIO(BLENDER_XFR.SCH01_SELECTED) ,GT(X01ALK03_VFD.CMD_SPD.HA_SP,0.0) ]"
            "[XIO(BLENDER_XFR.SCH02_SELECTED) ,GT(X01ALK04_VFD.CMD_SPD.HA_SP,0.0) ]"
            "OTE(BLENDER_XFR.SEQUENCE_SETPOINTS_VALID);")
parse_rung(P.get_rung("MainProgram", "BLENDER_XFR", 3))
P.save()
print("R6 written: BLENDER_XFR r3")
