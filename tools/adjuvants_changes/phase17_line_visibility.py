"""Restore HMI hose-route visibility BOOL tags (X01SCH0n_X01BDR0n_VISIBILITY) in UTILITY.

Adds the four controller BOOL tags expected by the Weintek HMI pipe-visibility
bindings and drives them in MainProgram/UTILITY rungs 52-55 across Single Mode
(CONVEY_CONFIG 1-6), Paired Mode (DUAL_ACTIVE), Wet/Dry CIP line circuits, and
future physical hose-switch proof mode (HOSE_SWITCHES_INSTALLED).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch


def bool_tag_xml(name: str, desc: str) -> str:
    return (
        f'<Tag Name="{name}" TagType="Base" DataType="BOOL" Radix="Decimal" '
        f'Constant="false" ExternalAccess="Read/Write">\n'
        f'<Description>\n<![CDATA[{desc}]]>\n</Description>\n'
        f'<Data Format="L5K">\n<![CDATA[0]]>\n</Data>\n'
        f'<Data Format="Decorated">\n'
        f'<DataValue DataType="BOOL" Radix="Decimal" Value="0"/>\n'
        f'</Data>\n'
        f'</Tag>'
    )


def main() -> int:
    l5x = Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X"
    P = Patch(l5x)

    tags = (
        ("X01SCH01_X01BDR01_VISIBILITY", "HMI pipe visibility: SCH01 to BDR01 (Blender 7 / X01VLV09 route)."),
        ("X01SCH02_X01BDR01_VISIBILITY", "HMI pipe visibility: SCH02 to BDR01 (Blender 7 / X01VLV07 route)."),
        ("X01SCH01_X01BDR02_VISIBILITY", "HMI pipe visibility: SCH01 to BDR02 (Blender 8 / X01VLV08 route)."),
        ("X01SCH02_X01BDR02_VISIBILITY", "HMI pipe visibility: SCH02 to BDR02 (Blender 8 / X01VLV10 route)."),
    )
    for name, _ in tags:
        assert f'<Tag Name="{name}"' not in P.text, f"{name} already exists"

    assert P.rung_count("MainProgram", "UTILITY") == 52, P.rung_count("MainProgram", "UTILITY")

    P.add_controller_tags("\n".join(bool_tag_xml(name, desc) for name, desc in tags))

    r52 = P.append_rung(
        "MainProgram",
        "UTILITY",
        "[XIC(HOSE_SWITCHES_INSTALLED)XIC(X01VLV09_ZS_ZSC.MI),XIO(HOSE_SWITCHES_INSTALLED)[XIC(DUAL_ACTIVE),XIC(CIP_MODE.Enable)[XIC(CIP_MODE.BDR01_Line_Include),XIC(CIP_MODE.All_Circuits_Run)],XIC(CIP_DRY.Enable)[XIC(CIP_DRY.BDR01_Line_Include),XIC(CIP_DRY.All_Circuits_Run)],XIO(DUAL_ACTIVE)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[EQ(BLENDER_XFR.CONVEY_CONFIG,1),EQ(BLENDER_XFR.CONVEY_CONFIG,3)]]]OTE(X01SCH01_X01BDR01_VISIBILITY);",
        comment="HMI hose-line visibility: SCH01 -> BDR01 (Blender 7, X01VLV09).",
    )
    r53 = P.append_rung(
        "MainProgram",
        "UTILITY",
        "[XIC(HOSE_SWITCHES_INSTALLED)XIC(X01VLV07_ZS_ZSC.MI),XIO(HOSE_SWITCHES_INSTALLED)XIO(DUAL_ACTIVE)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[EQ(BLENDER_XFR.CONVEY_CONFIG,2),EQ(BLENDER_XFR.CONVEY_CONFIG,3)]]OTE(X01SCH02_X01BDR01_VISIBILITY);",
        comment="HMI hose-line visibility: SCH02 -> BDR01 (Blender 7, X01VLV07).",
    )
    r54 = P.append_rung(
        "MainProgram",
        "UTILITY",
        "[XIC(HOSE_SWITCHES_INSTALLED)XIC(X01VLV08_ZS_ZSC.MI),XIO(HOSE_SWITCHES_INSTALLED)XIO(DUAL_ACTIVE)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[EQ(BLENDER_XFR.CONVEY_CONFIG,4),EQ(BLENDER_XFR.CONVEY_CONFIG,6)]]OTE(X01SCH01_X01BDR02_VISIBILITY);",
        comment="HMI hose-line visibility: SCH01 -> BDR02 (Blender 8, X01VLV08).",
    )
    r55 = P.append_rung(
        "MainProgram",
        "UTILITY",
        "[XIC(HOSE_SWITCHES_INSTALLED)XIC(X01VLV10_ZS_ZSC.MI),XIO(HOSE_SWITCHES_INSTALLED)[XIC(DUAL_ACTIVE),XIC(CIP_MODE.Enable)[XIC(CIP_MODE.BDR02_Line_Include),XIC(CIP_MODE.All_Circuits_Run)],XIC(CIP_DRY.Enable)[XIC(CIP_DRY.BDR02_Line_Include),XIC(CIP_DRY.All_Circuits_Run)],XIO(DUAL_ACTIVE)XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)[EQ(BLENDER_XFR.CONVEY_CONFIG,5),EQ(BLENDER_XFR.CONVEY_CONFIG,6)]]]OTE(X01SCH02_X01BDR02_VISIBILITY);",
        comment="HMI hose-line visibility: SCH02 -> BDR02 (Blender 8, X01VLV10).",
    )
    assert (r52, r53, r54, r55) == (52, 53, 54, 55), (r52, r53, r54, r55)

    P.save()
    print("Added X01SCH0n_X01BDR0n_VISIBILITY tags and MainProgram/UTILITY rungs 52-55.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
