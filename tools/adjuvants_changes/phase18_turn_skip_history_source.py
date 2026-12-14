"""Phase 18 (engineer-approved 2026-12-07; review findings F4, F7, plus an L5X defect).

F4  MainProgram/DUAL_DISPATCH r0/r2: skip the turn of a lane that is not ENABLED
    (never started, or already ended) instead of only an Ended lane. A lane that
    was set up but not started no longer blocks the running lane forever. A
    paused or not-ready ENABLED lane still holds its turn (SOO strict alternation).

F7  MainProgram/UTILITY r34: add controller DINT CAMPAIGN_HIST_VIEW_SOURCE
    (0 single, 1 paired lane 1, 2 paired lane 2) so the existing history viewer
    (CAMPAIGN_HIST_VIEW_INDX -> CAMPAIGN_HIST_VIEW_CURRENT) can browse lane
    histories. Any other value behaves as 0.

L5X DUAL_HISTORY_INDEX carried two <Description> elements (phase 15 wrote a
    one-line description that phase 16's set_tag_description did not match, so
    a second one was inserted). Remove the stale phase-15 description.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch

L5X = Path(__file__).resolve().parents[2] / "Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X"

R0_OLD = "EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,1)XIC(DUAL_CONTROL[0].Ended)MOVE(2,DUAL_NEXT);"
R0_NEW = "EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,1)XIO(DUAL_CAMPAIGN[0].ENABLED)MOVE(2,DUAL_NEXT);"
R2_OLD = "EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,2)XIC(DUAL_CONTROL[1].Ended)MOVE(1,DUAL_NEXT);"
R2_NEW = "EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,2)XIO(DUAL_CAMPAIGN[1].ENABLED)MOVE(1,DUAL_NEXT);"
TURN_COMMENT = ("A lane that is not running (not yet started, cancelled or ended) passes its turn. "
                "A paused or not-ready running lane keeps its turn (strict alternation while both campaigns are active).")

R34_OLD = "CPS(BLENDER_XFR.CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1);"
R34_NEW = ("[NE(CAMPAIGN_HIST_VIEW_SOURCE,1)NE(CAMPAIGN_HIST_VIEW_SOURCE,2)"
           "CPS(BLENDER_XFR.CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)"
           ",EQ(CAMPAIGN_HIST_VIEW_SOURCE,1)"
           "CPS(DUAL_CAMPAIGN[0].CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)"
           ",EQ(CAMPAIGN_HIST_VIEW_SOURCE,2)"
           "CPS(DUAL_CAMPAIGN[1].CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)];")
R34_COMMENT = ("HMI history viewer: CAMPAIGN_HIST_VIEW_SOURCE selects single-campaign history (0) "
               "or paired lane 1 (1) / lane 2 (2) history; any other value shows single.")

SOURCE_DESC = ("HMI history view source: 0 single campaign (BLENDER_XFR), 1 paired lane 1 (DUAL_CAMPAIGN[0]), "
               "2 paired lane 2 (DUAL_CAMPAIGN[1]). Other values show single. Read by UTILITY r34.")

STALE_DESC = ("<Description><![CDATA[DUAL_LANE r135 scratch: copy of DUAL_CAMPAIGN[DUAL_INDEX].CAMPAIGN_INDEX used as the "
              "CAMPAIGN_HISTORY subscript (Logix rejects nested array subscripts). Written and read only in that rung.]]></Description>")


def main() -> int:
    P = Patch(L5X)
    assert '<Tag Name="CAMPAIGN_HIST_VIEW_SOURCE"' not in P.text, "phase 18 already applied"

    P.set_rung("MainProgram", "DUAL_DISPATCH", 0, R0_NEW, expect=R0_OLD, comment=TURN_COMMENT)
    P.set_rung("MainProgram", "DUAL_DISPATCH", 2, R2_NEW, expect=R2_OLD, comment=TURN_COMMENT)

    P.add_controller_tags(
        '<Tag Name="CAMPAIGN_HIST_VIEW_SOURCE" TagType="Base" DataType="DINT" Radix="Decimal" '
        'Constant="false" ExternalAccess="Read/Write">\n'
        f'<Description>\n<![CDATA[{SOURCE_DESC}]]>\n</Description>\n'
        '<Data Format="L5K">\n<![CDATA[0]]>\n</Data>\n'
        '<Data Format="Decorated">\n<DataValue DataType="DINT" Radix="Decimal" Value="0"/>\n</Data>\n'
        '</Tag>'
    )
    P.set_rung("MainProgram", "UTILITY", 34, R34_NEW, expect=R34_OLD, comment=R34_COMMENT)

    P.replace_once(STALE_DESC, "")

    P.save()
    print("Phase 18: DUAL_DISPATCH r0/r2 turn skip, CAMPAIGN_HIST_VIEW_SOURCE + UTILITY r34, DUAL_HISTORY_INDEX description.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
