# Regular campaign HMI checkout for December 18

Run one regular campaign at a time from Overview, using the BBU sources. The six cases cover SCH01, SCH02, and both hoppers feeding each blender. Paired campaign is deferred for this handoff.

**PLC baseline.** Validate against the phase 19 [branch source](../current/SOURCE.md) in `unroll-dual-lanes` at `adc1634`. The December 8 Studio project export (exported December 13 at 07:49) used for the HMI import differs from this branch in three program rungs after whitespace normalization. Branch `DUAL_DISPATCH` r0 and r2 skip the turn of an unstarted, cancelled or ended lane, and `UTILITY` r34 uses `CAMPAIGN_HIST_VIEW_SOURCE` to select the history bank. The Studio export lacks that selector. Use the branch tag list when wiring its history-source control.

**Stored values.** The Studio export has SCH01 airlock auto speed at 0 Hz and Last Bag maximum and settling time at 0. Those values block Start when SCH01 is selected and block Last Bag for either hopper. Phase 19 stores 30 Hz for SCH01, a 400 lb Last Bag maximum, and a 5 s settling time. The branch also stores both empty thresholds at 5 lb, while the Studio export has 10 lb for SCH01 and 1 lb for SCH02. These are file snapshots. Check the actual bench or commissioned settings before troubleshooting a blocked Start or Last Bag request.

**Convey blocker.** An offline branch run using stored scaling reproduced `X01BLP01_PT.DEVICEALM.A` and `BLENDER_XFR.WAIT_REASON` 10 at convey entry. The stored pressure scaling has `Scaled_Min` 12 and `Scaled_Max` 8. Resolve and verify [ship review finding F8](../docs/SHIP_REVIEW_2026-12-07.md#f8-pressure-transmitter-scaling-blocks-every-convey) before customer operation. The six route regression cases use the bench SIM fixture, which loads temporary values.

## EasyBuilder findings and first changes

Observed in `adjuvants.26.12.08.cmtp`. Use the [Weintek build guide](../docs/HMI_BUILD_AND_TEST_GUIDE.md#3-screen-by-screen-bindings) for the full tag bindings and permissives.

| Screen and object | Observed | Change |
| --- | --- | --- |
| Overview 10, Start `SB_0` | `SPG_BLP_XFR.Start_PB` | Verify it is available with a confirmed route and assigned hoppers empty. |
| Overview 10, Target Weight `NE_0` | Editable `BLENDER_XFR.BBU_BAGS_COMPLETED` | Relabel **Final Addition (lb)** and bind as a REAL input to `LAST_BAG.Target_Entry`. Use the PLC's `LAST_BAG.Max_Qty_SP` limit. |
| Overview 10, Last Bag Weight `ND_4` | Reads `BLENDER_XFR.CAMPAIGN_WEIGHT` | Relabel **Campaign Delivered (lb)**. This total includes the normal transfers and final addition. |
| Overview 10, Last Bag | Project address search found no object bound to `LAST_BAG.Request_PB` | Add **Last Bag**, **Confirm Final Addition**, **Cancel Last Bag** and **Convey and Continue**. Use `LAST_BAG.Hopper` to choose the final hopper when both are selected, and `LAST_BAG.Final_Hopper` to display the accepted choice. |
| Overview 10, campaign messages | Numeric wait codes used for debugging | Put **Campaign Status** beside the existing campaign controls. Use `BLENDER_XFR.WAIT_REASON` for normal loading and `LAST_BAG.Wait_Reason` for final addition. Give abort, recovery and pause priority. Keep raw codes in diagnostics. Use the guide's [word lamp text](../docs/HMI_BUILD_AND_TEST_GUIDE.md#5-code-texts-for-word-lamps). |
| BBU and Bag Dump 106, Bag Dump Loaded `SB_5` | Momentary write to `BLENDER_XFR.BBU02_BAG_LOADED_PB`, the same tag as BBU02 Bag Loaded `SB_2` | Bind **Bag Dump Load Ready** to `BLENDER_XFR.BGD_LOAD_READY_PB` before operating with Bag Dump selected. The six BBU runs below use Bag Dump deselected. |

For both Overview 10 and BBU 106, use `BLENDER_XFR.BBU01_BAG_LOADED_PB` / `BBU1_Bag_Empty` for BBU01 and `BLENDER_XFR.BBU02_BAG_LOADED_PB` / `BBU2_Bag_Empty` for BBU02. Both windows should show the same PLC bag-active and change-required status. Preserve Bag Empty for an already authorized normal bag while Last Bag waits for the normal loads to clear.

Show the destination, accepted hopper and final addition before confirmation. In phases 1 and 2, Cancel returns to normal loading. In phase 2, Confirm requires the final hopper to be empty and the entry valid. During the last fill, offer Convey and Continue when `LAST_BAG.Convey_Continue_Avail` is true. Keep accepted target, delivered final quantity and remaining quantity visible. Verify that Abort is followed by the PLC's `BLENDER_XFR.ABORT_PENDING` prompt and the Confirm Abort action writes `SPG_BLP_XFR.Accept_PB`.

## Six-route checkout

Run the [SIM setup and checkout procedure](HMI_TEST_PROCEDURE.md) with the test controller. The 150 lb final addition and expected totals below are the bench fixture values. HMI checks are pending.

| Route | `CONVEY_CONFIG` | Final hopper | Expected total lb | HMI checkout |
| --- | ---: | --- | ---: | --- |
| B1 / Blender 7 with SCH01 | 1 | SCH01 | 349.5 | Pending |
| B1 / Blender 7 with SCH02 | 2 | SCH02 | 349.5 | Pending |
| B1 / Blender 7 with SCH01 and SCH02 | 3 | SCH02 | 549.0 | Pending |
| B2 / Blender 8 with SCH01 | 4 | SCH01 | 349.5 | Pending |
| B2 / Blender 8 with SCH02 | 5 | SCH02 | 349.5 | Pending |
| B2 / Blender 8 with SCH01 and SCH02 | 6 | SCH01 | 549.0 | Pending |

Start with B1/SCH01. Confirm the hose lineup, start from Overview, and verify Bag Loaded authorizes normal feed and Bag Empty releases the convey. Switch to screen 106 while a bag is authorized and verify the same bag state and buttons. Request and confirm Last Bag, load the final bag, verify its delivered weight within the fixture tolerance, and check for one successful history record. For both-hopper rows, run a normal load through each hopper and verify only one convey at a time. Exercise Cancel and Convey and Continue before closing the checkout.
