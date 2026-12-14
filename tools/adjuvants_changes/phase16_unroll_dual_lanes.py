"""Unroll indexed Dual Campaign routines into concrete _1 / _2 routines and bridge Overview source PBs.

Replaces DUAL_LANE, DUAL_LAST_BAG, DUAL_BGD_OPERATION (and controller tag DUAL_INDEX)
with concrete per-lane routines:
- DUAL_LANE_1, DUAL_LAST_BAG_1 (Lane 1: SCH01 -> BDR01, index [0])
- DUAL_LANE_2, DUAL_LAST_BAG_2, DUAL_BGD_2 (Lane 2: SCH02 -> BDR02, index [1])

Also clears stale single-mode source PBs when entering Paired Mode and bridges
Overview/BBU screen physical BBU01, BBU02, and BGD01 momentary pushbuttons into
Lane 1 ([0]) and Lane 2 ([1]) in DUAL_PRE.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch


def extract_rungs(P: Patch, program: str, routine: str) -> list[tuple[str, str | None]]:
    rungs: list[tuple[str, str | None]] = []
    for n in range(P.rung_count(program, routine)):
        s, e = P._rung_span(program, routine, n)
        block = P.text[s:e]
        tm = re.search(r"<Text>\n<!\[CDATA\[(.*?)\]\]>\n</Text>", block, re.S)
        assert tm is not None, f"{program}/{routine} r{n} missing <Text>"
        cm = re.search(r"<Comment>\n<!\[CDATA\[(.*?)\]\]>\n</Comment>", block, re.S)
        comment = cm.group(1) if cm else None
        rungs.append((tm.group(1), comment))
    return rungs


def instantiate(rungs: list[tuple[str, str | None]], idx: int) -> list[tuple[str, str | None]]:
    out: list[tuple[str, str | None]] = []
    sub = f"[{idx}]"
    for text, comment in rungs:
        new_text = text.replace("[DUAL_INDEX]", sub)
        new_comment = comment.replace("[DUAL_INDEX]", sub) if comment is not None else None
        out.append((new_text, new_comment))
    return out


def main() -> int:
    l5x = Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X"
    P = Patch(l5x)

    assert '<Routine Name="DUAL_LANE" Type="RLL">' in P.text, "DUAL_LANE missing"
    assert '<Routine Name="DUAL_LANE_1" Type="RLL">' not in P.text, "phase16 already applied"

    lane_rungs = extract_rungs(P, "MainProgram", "DUAL_LANE")
    last_rungs = extract_rungs(P, "MainProgram", "DUAL_LAST_BAG")
    bgd_rungs = extract_rungs(P, "MainProgram", "DUAL_BGD_OPERATION")
    assert len(lane_rungs) == 146, len(lane_rungs)
    assert len(last_rungs) == 43, len(last_rungs)
    assert len(bgd_rungs) == 5, len(bgd_rungs)

    last_1 = instantiate(last_rungs, 0)
    last_2 = instantiate(last_rungs, 1)
    bgd_2 = instantiate(bgd_rungs, 1)

    lane_1 = instantiate(lane_rungs, 0)
    t50_1, c50_1 = lane_1[50]
    assert t50_1.startswith("JSR(DUAL_BGD_OPERATION,0)"), t50_1
    expected_t50_1 = (
        "SUB(DUAL_CAMPAIGN[0].BGD_WT_SAMPLE,DUAL_CAMPAIGN[0].WEIGHT_STABILITY_BAND_SP,"
        "DUAL_CAMPAIGN[0].BGD_WT_STABLE_LOW)"
        "ADD(DUAL_CAMPAIGN[0].BGD_WT_SAMPLE,DUAL_CAMPAIGN[0].WEIGHT_STABILITY_BAND_SP,"
        "DUAL_CAMPAIGN[0].BGD_WT_STABLE_HIGH);"
    )
    stripped_t50_1 = t50_1.removeprefix("JSR(DUAL_BGD_OPERATION,0)")
    assert stripped_t50_1 == expected_t50_1, stripped_t50_1
    lane_1[50] = (stripped_t50_1, c50_1)

    lane_2 = instantiate(lane_rungs, 1)
    t50_2, c50_2 = lane_2[50]
    assert "JSR(DUAL_BGD_OPERATION,0)" in t50_2, t50_2
    lane_2[50] = (t50_2.replace("JSR(DUAL_BGD_OPERATION,0)", "JSR(DUAL_BGD_2,0)"), c50_2)

    for rname, rlist in (
        ("DUAL_LANE_1", lane_1),
        ("DUAL_LAST_BAG_1", last_1),
        ("DUAL_LANE_2", lane_2),
        ("DUAL_LAST_BAG_2", last_2),
        ("DUAL_BGD_2", bgd_2),
    ):
        for idx, (txt, cmt) in enumerate(rlist):
            assert "DUAL_INDEX" not in txt, (rname, idx, txt)
            assert cmt is None or "DUAL_INDEX" not in cmt, (rname, idx, cmt)

    for rname, rlist in (
        ("DUAL_LANE_1", lane_1),
        ("DUAL_LAST_BAG_1", last_1),
        ("DUAL_LANE_2", lane_2),
        ("DUAL_LAST_BAG_2", last_2),
        ("DUAL_BGD_2", bgd_2),
    ):
        P.add_routine("MainProgram", rname, rlist)

    for old in ("DUAL_LANE", "DUAL_LAST_BAG", "DUAL_BGD_OPERATION"):
        P.remove_routine("MainProgram", old)

    P.set_rung(
        "MainProgram",
        "DUAL_DISPATCH",
        5,
        "JSR(DUAL_LAST_BAG_1,0)JSR(DUAL_LANE_1,0);",
        expect="MOVE(0,DUAL_INDEX)JSR(DUAL_LAST_BAG,0)JSR(DUAL_LANE,0);",
        comment="Execute concrete Lane 1 (SCH01 -> Blender 7) Last Bag and Campaign routines.",
    )
    P.set_rung(
        "MainProgram",
        "DUAL_DISPATCH",
        10,
        "JSR(DUAL_LAST_BAG_2,0)JSR(DUAL_LANE_2,0);",
        expect="MOVE(1,DUAL_INDEX)JSR(DUAL_LAST_BAG,0)JSR(DUAL_LANE,0);",
        comment="Execute concrete Lane 2 (SCH02 -> Blender 8) Last Bag and Campaign routines.",
    )

    P.remove_controller_tag("DUAL_INDEX")
    P.set_tag_description(
        "DUAL_HISTORY_INDEX",
        "Paired history scratch: copy of DUAL_CAMPAIGN[0/1].CAMPAIGN_INDEX used as the CAMPAIGN_HISTORY subscript in DUAL_LANE_1/DUAL_LANE_2 r135.",
    )

    P.edit_rung(
        "MainProgram",
        "DUAL_MODE_CONTROL",
        1,
        ",OTL(DUAL_ACTIVE),OTU(DUAL_SETUP_REJECTED)];",
        ",OTU(BLENDER_XFR.BBU01_BAG_LOADED_PB),OTU(BBU1_Bag_Empty),OTU(BLENDER_XFR.BBU02_BAG_LOADED_PB),OTU(BBU2_Bag_Empty),OTU(BLENDER_XFR.BGD_LOAD_READY_PB),OTU(BGD_TRANSFER_PB),OTU(BGD_END_PB),OTL(DUAL_ACTIVE),OTU(DUAL_SETUP_REJECTED)];",
    )

    r14 = P.append_rung(
        "MainProgram",
        "DUAL_PRE",
        "[XIC(BLENDER_XFR.BBU01_BAG_LOADED_PB)[OTL(DUAL_CAMPAIGN[0].BBU01_BAG_LOADED_PB),OTU(BLENDER_XFR.BBU01_BAG_LOADED_PB)],XIC(BBU1_Bag_Empty)[OTL(DUAL_CONTROL[0].BBU1_Bag_Empty),OTU(BBU1_Bag_Empty)]];",
        comment="Bridge Overview/BBU screen physical BBU01 momentary buttons into Lane 1 ([0]) during Paired Mode.",
    )
    assert r14 == 14, r14

    r15 = P.append_rung(
        "MainProgram",
        "DUAL_PRE",
        "[XIC(BLENDER_XFR.BBU02_BAG_LOADED_PB)[OTL(DUAL_CAMPAIGN[1].BBU02_BAG_LOADED_PB),OTU(BLENDER_XFR.BBU02_BAG_LOADED_PB)],XIC(BBU2_Bag_Empty)[OTL(DUAL_CONTROL[1].BBU2_Bag_Empty),OTU(BBU2_Bag_Empty)],XIC(BLENDER_XFR.BGD_LOAD_READY_PB)[OTL(DUAL_CAMPAIGN[1].BGD_LOAD_READY_PB),OTU(BLENDER_XFR.BGD_LOAD_READY_PB)],XIC(BGD_TRANSFER_PB)[OTL(DUAL_CONTROL[1].BGD_Transfer_PB),OTU(BGD_TRANSFER_PB)],XIC(BGD_END_PB)[OTL(DUAL_CONTROL[1].BGD_End_PB),OTU(BGD_END_PB)]];",
        comment="Bridge Overview/BBU screen physical BBU02 and BGD01 momentary buttons into Lane 2 ([1]) during Paired Mode.",
    )
    assert r15 == 15, r15

    P.save()
    print("Unrolled Dual Campaign routines (_1/_2), removed DUAL_INDEX, and added DUAL_PRE source PB bridge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
