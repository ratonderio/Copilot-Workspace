# Adjuvants ship-readiness review, 2026-12-07

Scope: SOO (customer review draft of 30 Oct 2026 plus `SEQUENCE_OF_OPERATIONS.md`) against the current working L5X (phase 17, `current/Adjuvants_current.L5X`), with the goal of finishing the Weintek HMI and testing main and paired campaigns this week. Companion document: [HMI_BUILD_AND_TEST_GUIDE.md](HMI_BUILD_AND_TEST_GUIDE.md).

Evidence used: neutral rung text and tag exports in `current/`, `tools/adjuvants_rung_query.py`, the offline scan emulator, and the repository test suite (140 tests and 58 subtests passed on 2026-12-07). The emulator is an engineering aid; nothing below has been proven on a controller, in Studio or with the Weintek panel.

This review itself did not modify the L5X. **Update, same day:** the engineer approved F4 and F7; both were implemented as `tools/adjuvants_changes/phase18_turn_skip_history_source.py`, which also removed a duplicate `<Description>` on `DUAL_HISTORY_INDEX` (see F10). The other PLC changes below remain change plans awaiting approval.

## Summary

The paired-lane unroll (phase 16) is a faithful copy of `BLENDER_XFR`: a rung-by-rung comparison of `DUAL_LANE_1`/`DUAL_LANE_2` against `BLENDER_XFR` shows only the intended substitutions (lane context, grant contacts, per-lane BGD intent, per-lane history index, SIM rungs dropped). No unroll errors were found.

The logic is in a testable state. What stands between you and a successful HMI test is mostly **values and HMI bindings**, plus one paired-mode behavior that will look like a hang on the panel.

| ID | Priority | Type | One line |
|---|---|---|---|
| F1 | **Done, phase 19** | Values | Exported campaign and Last Bag setpoints are zero: Start and Last Bag are impossible until they are entered |
| F2 | Must know | Values | `SIM_LOAD_BASELINE_PB` overwrites field values (pressure scaling, alarm limits, empty weights, timers); fine on the bench, must not leak into the production ACD |
| F4 | **Implemented, phase 18** | PLC | Paired mode: a lane that was never started blocks the other lane's turn forever, with `WAIT_REASON` = 0 |
| F6 | Must, HMI | HMI | In paired mode `BLENDER_XFR` status tags are a facade; the HMI must show `DUAL_*` tags and lock single-mode setup controls |
| F7 | **Implemented, phase 18** | PLC | No paired history viewer; Weintek cannot index `DUAL_CAMPAIGN[i].CAMPAIGN_HISTORY[n]` dynamically without help |
| F5 | Could | PLC | Single-mode BAG LOADED / BAG EMPTY presses can very occasionally be lost (read early, cleared later in the same scan) |
| F8 | **Must fix, blocks every convey** | Values | Stored `X01BLP01_PT.SCP` scaling (Scaled_Min 12 > Scaled_Max 8) keeps the PT device alarm permanently on, which faults SPG on entering convey |
| F3 | Could (pre-existing) | PLC | No load-cell communication-loss interlock: `WEIGHTS_VALID` can never go false |
| F9 | Note | Cleanup | Legacy timer SIM is dead weight; leave it in place for this release |
| F10 | **Fixed, phase 18** | L5X | `DUAL_HISTORY_INDEX` had two `<Description>` elements, which Studio's importer rejects |

## F1: setpoints are zero in the export (values written in phase 19)

**Facts.** In the current export every `BLENDER_XFR.*_SP` is 0.0, every `LAST_BAG.*_SP` is 0.0, `X01ALK03_VFD.CMD_SPD.HA_SP` = 0.0 (ALK04 = 30.0), `X01SCH01_LDC01.EMPTYALM.SP` = 10.0 and `X01SCH02_LDC01.EMPTYALM.SP` = 1.0.

**Consequences.**

- `BLENDER_XFR` r3 `SEQUENCE_SETPOINTS_VALID` needs stability band and time > 0, `RESIDUAL_WT_SP` >= **both** Empty Hopper Weights, BBU stall band/time > 0, `BBU_MIN_DELIVERY_WT_SP` > 0, a positive airlock speed for each selected hopper, and the BGD set when BGD is selected. With zeros, `CONFIG_VALID` = 0 and Start does nothing.
- `LAST_BAG` r10 `Settings_Valid` needs `Max_Qty_SP` > 0, `Settle_Time_SP` > 0 and `Tolerance_SP` < `Max_Qty_SP`. With zeros every request is rejected with `Reject_Reason` = 2.
- `DUAL_MODE_CONTROL` r1 copies the single-campaign and Last Bag setpoints into both lanes **at setup**. Values entered after setup do not reach the lanes until the next setup.
- With SCH01 empty weight 10 lb, `RESIDUAL_WT_SP` must be at least 10 lb.

**Action (no logic change).** Enter the values in the guide's Setpoints table (section 3.6), in the offline ACD before download so the download carries them, and build the supervisor Setpoints page so they can be adjusted at commissioning. The engineer confirmed SCH01's 10 lb is only a placeholder (2026-12-07): set both hoppers to the same commissioned value.

## F2: the SIM baseline loader overwrites field values

`SIM_LOAD_BASELINE_PB` (`SIM_TEST_SETUP` r2 to r15) writes a complete, coherent bench set. That is convenient, and the existing `tests/HMI_TEST_PROCEDURE.md` A2 relies on it. It also writes values that belong to the field:

- `X01BLP01_PT.SCP.Scaled_Min/Max` = 0/15 and all four PT alarm limits and delays
- `X01SCH0n_LDC01.EMPTYALM.SP` = 1.0, capacity and tolerance alarms, `X01BGD01_LDC01` alarms
- `SPG_BLP_XFR.TIMERS_PRE[0..10]` (purge `[3]` becomes 5 s instead of 30 s; valve-proof alarm `[9]` becomes 10 s instead of 3 s)
- BBU valve proof timer setpoints

**Default approach.** Use it on the bench; it is the fastest route to a valid start. Before the production download, either do not upload tag values from the bench controller, or re-enter the field values afterward. If you ever "Upload" or save online values into the production ACD after SIM testing, check these tags first. No logic change proposed.

## F4: an unstarted paired lane blocks the other lane (implemented in phase 18)

**Routine / location.** `MainProgram/DUAL_DISPATCH` r0 and r2 (turn skip).

**Current behavior.** The turn is skipped only for a lane that has **Ended**:

```
r0: EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,1)XIC(DUAL_CONTROL[0].Ended)MOVE(2,DUAL_NEXT);
r2: EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,2)XIC(DUAL_CONTROL[1].Ended)MOVE(1,DUAL_NEXT);
```

A lane that was set up but never started is neither Ended nor able to take a turn. Emulator result on the current L5X (setup, start one lane only, BAG LOADED, BAG EMPTY): lane 2 alone **never conveys** (`DUAL_NEXT` stays 1); lane 1 alone conveys once and then waits forever (`DUAL_NEXT` = 2). In both cases the lane shows transfer ready with `WAIT_REASON` = 0, so the panel gives the operator no reason. Today's only escape is to cancel the unused lane with Abort then Accept (`DUAL_MODE_CONTROL` r7 to r10).

**Required behavior.** The SOO says "Wait for the next active campaign when it is not ready or is paused" and asks for "strict alternating turns while both campaigns are active". A lane that has not been started is not active, so the turn should pass to the running lane. A paused or not-ready active lane must still hold its turn (test PA2), and that does not change.

**Minimal modification.** In each rung, replace one contact:

```
r0: EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,1)XIO(DUAL_CAMPAIGN[0].ENABLED)MOVE(2,DUAL_NEXT);
r2: EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,2)XIO(DUAL_CAMPAIGN[1].ENABLED)MOVE(1,DUAL_NEXT);
```

`ENABLED` is latched at lane Start (lane r9) and unlatched only when the lane returns to idle (lane r137, after history), so "not ENABLED" covers both "not yet started" and "Ended". A paused lane stays ENABLED and keeps its turn.

**Affected tags.** `DUAL_NEXT` (writers: `DUAL_MODE_CONTROL` r1 setup, `DUAL_DISPATCH` r0/r2 and the release rungs). No new tags, no structural change; an online edit is possible.

**Side effects / scan concerns.**

- When neither lane is enabled, r0 and r2 both fire in the same scan (1 to 2 to 1). This already happens today once both lanes are Ended and is harmless; no grant rung can fire without an enabled lane.
- If the operator starts lane 2 a little after lane 1, lane 1 may take two turns in a row before lane 2 is enabled. That matches "alternating while both campaigns are active".
- A lane started while the other lane holds `DUAL_NEXT` waits for that lane's turn as usual.

**Validation (done offline).** On a scratch copy with only this change: either lane run alone repeated five conveys with no output, owner-overlap or two-lane violations. The full `PairedCampaignTests` class (10 tests: alternation, paused lane holds its turn, per-lane abort, unstarted-lane cancel, power return, paired BGD, new pair) also passed on the patched copy. **To do:** Studio verify, then bench rows D2 and D3 in the HMI guide.

Implemented in phase 18 together with `PairedCampaignTests.test_single_started_lane_runs_alone_without_cancelling_other`. The rung comment, which had described the old behavior as intended, was rewritten. **To do:** Studio verify, then bench rows D3 and D4 in the HMI guide.

## F5: single-mode BBU button race (optional)

`BLENDER_XFR` reads `BBU0n_BAG_LOADED_PB` at r24/r25 and `BBU1/2_Bag_Empty` at r36/r37, but clears them unconditionally at r38 to r41. On a CompactLogix 5380, HMI writes arrive asynchronously to the scan, so a press that lands between the read and the clear is lost. The window is a few rungs of a single scan, so this is rare; the operator sees no BAG ACTIVE lamp and presses again. `LAST_BAG` already uses a race-free PB to Cmd pattern (r2 to r5). In paired mode the Overview buttons pass through the `DUAL_PRE` bridge (OTL into the lane, OTU of the source in the same rung) before the lane reads them, which closes the window, so **the HMI should always bind the Overview tags**, never the `DUAL_CAMPAIGN[i]` PBs directly.

**Proposed (only if a lost press is observed):** copy the `LAST_BAG` PB to Cmd pattern for the four single-mode PBs. That adds four BOOLs and is not needed to ship; it is recorded so the decision is explicit.

## F6: paired mode on the HMI (HMI work, no PLC change)

While `DUAL_ACTIVE` = 1, `BLENDER_XFR` is not scanned as a campaign. `DUAL_DISPATCH` writes it as a facade for the owning lane so devices, SPG and the SIM plant keep working. Consequences for the panel:

- `BLENDER_XFR.HMI_STATE`, `.WAIT_REASON`, `.CAMPAIGN_WEIGHT`, `.CAMPAIGN_MATERIAL` are stale or show only the owning lane. Show `DUAL_CAMPAIGN[i].*` instead.
- `BLENDER_XFR.BLENDER_CONFIG` follows the owner; `SCH01_SELECTED`, `SCH02_SELECTED` and `HOSE_LINEUP_CONFIRMED` are cleared every scan (`DUAL_DISPATCH` r17). After Exit the operator must reselect destination and hoppers and reconfirm the hose lineup. Lock the single setup objects while `DUAL_ACTIVE`.
- `DUAL_MODE_CONTROL` r5 clears every `SPG_BLP_XFR` command PB except Alarm Reset each scan. The Overview PAUSE/RESUME/ABORT/START do nothing in paired mode; hide or disable them and show per-lane commands.

## F7: paired history viewer (implemented in phase 18)

**Routine / location.** `MainProgram/UTILITY` r34.

**Current behavior.** `CPS(BLENDER_XFR.CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1);` browses only single-mode history.

**Required behavior.** SOO: each paired campaign keeps its own history; the panel must be able to show it. Weintek's Rockwell tag driver cannot reliably build `DUAL_CAMPAIGN[i].CAMPAIGN_HISTORY[n]` from a runtime index.

**Minimal modification.** Add one controller DINT `CAMPAIGN_HIST_VIEW_SOURCE` (0 single, 1 lane 1, 2 lane 2; HMI writes it) and branch r34:

```
[NE(CAMPAIGN_HIST_VIEW_SOURCE,1)NE(CAMPAIGN_HIST_VIEW_SOURCE,2)CPS(BLENDER_XFR.CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)
,EQ(CAMPAIGN_HIST_VIEW_SOURCE,1)CPS(DUAL_CAMPAIGN[0].CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)
,EQ(CAMPAIGN_HIST_VIEW_SOURCE,2)CPS(DUAL_CAMPAIGN[1].CAMPAIGN_HISTORY[CAMPAIGN_HIST_VIEW_INDX],CAMPAIGN_HIST_VIEW_CURRENT,1)];
```

Constant lane subscripts plus one variable subscript per operand, the same form phase 15 established as Studio-safe. Any other value of the source tag behaves as 0.

**Affected tags.** New `CAMPAIGN_HIST_VIEW_SOURCE`; `CAMPAIGN_HIST_VIEW_CURRENT` (single writer stays r34). Adding a controller tag can be done online.

**Side effects.** None on sequencing; display only. `CAMPAIGN_HIST_VIEW_INDX` range check (r29) already keeps the index at 0 to 99 for all three arrays (all are 100 records).

**Validation.** Offline: `PairedCampaignTests.test_history_view_source_selects_single_or_lane_history` (sources 0, 1, 2 and an out-of-range 7). Bench: write source 1, index 0 after paired test D2; the view must show lane 1's material and weight.

**Fallback without PLC change:** a lane history page with fixed-index rows (`DUAL_CAMPAIGN[0].CAMPAIGN_HISTORY[0]` to `[9]`). It works for commissioning but stops being useful once the index wraps.

## F10: duplicate tag description (fixed in phase 18)

Phase 15 wrote `DUAL_HISTORY_INDEX` with a one-line `<Description>`; phase 16 called `Patch.set_tag_description`, whose pattern only matched multi-line descriptions, so it inserted a second `<Description>`. The L5X schema allows one per tag and Studio's import is expected to reject it. Phase 18 removed the stale one, `tools/l5x_patch.py` now matches either layout, and `tools/verify_adjuvants_implementation.py` fails on any element with more than one `<Description>`. It was the only occurrence in the file.

## F8: pressure transmitter scaling (blocks every convey)

The export stores `X01BLP01_PT.SCP` Input_Min 9.0, Input_Max 2.0, Scaled_Min 12.0, Scaled_Max 8.0 (`Mapping/Panel_1_AI` r2 scales `Local:9:I.Ch00.Data` with them). These values are unchanged since the first import (September) and came from the engineer's controller.

**Why it blocks.** `Devices/X01BLP01` r11 raises `X01BLP01_PT.DEVICEALM` when `MI > Scaled_Max` **or** `MI < Scaled_Min`. With Scaled_Min 12 above Scaled_Max 8, every value satisfies one side, so the device alarm is permanently on (the export itself stores `DEVICEALM.A` = 1). `SPG_BLP_XFR` r10 faults on `STATES.4` with `DEVICEALM.A`, so every convey trips to recovery (`WAIT_REASON` 10) the moment it starts. This holds in SIM too, because r11 compares the SIM pressure against the same limits. The test suite never saw it because every test presses `SIM_LOAD_BASELINE_PB`, which sets Scaled 0/15. Emulator, phase 19 values only: SPG reaches state 16 and faults 0.1 s later.

**What the hardware says.** The 5069-IF8/B in slot 9, channel 0, is configured 4 to 20 mA → 0 to 15 engineering units, so `Ch00.Data` already arrives in pressure units (0 to 15). The stored alarm limits (HIHI 12, HI 10, LO 2, LOLO 1) also assume 0 to 15.

**Proposed fix (values only, awaiting approval):** `X01BLP01_PT.SCP.Input_Min` 0, `.Input_Max` 15, `.Scaled_Min` 0, `.Scaled_Max` 15 (a pass-through). Emulator with phase 19 values plus this scaling: a full SCH01 campaign (two bags and a 150 lb Last Bag, 546 lb) completed successfully with no output, owner or two-lane violations. The engineering units of the 0 to 15 range (psig is assumed) and the alarm limits must still be confirmed against the transmitter nameplate at commissioning. This affects the blower high-pressure protection (equipment protection), so check it on the bench with an injected signal before relying on it.

## F3: load-cell communication loss (pre-existing, optional)

No rung writes `X01SCH01_LDC01.COMM.Fault.ALM.A` or the SCH02/BGD equivalents, so `BLENDER_XFR.WEIGHTS_VALID` is always true and a dead load-cell module freezes the last weight instead of stopping the sequence. A GSV module-fault rung per load cell, following the existing `X01ALK03` r14 pattern, would close this. It is not new and not needed for HMI testing; record it as a known issue unless you want it in this release.

## F9: legacy SIM

The timer-based SIM (`SIM_TIMERS`, `SIM_BBU0n`, `BLENDER_XFR` r146 to r161, `LDC01` r16/r17) only runs when `SIM_PLANT.Active` is off. The mass-model plant session (`SIM_HMI_PREP_PB`) supersedes it and works in single and paired mode. Removing the legacy rungs now would be a structural cleanup with no functional gain for shipping. Leave it; use only the plant session (guide section 4). Track removal as post-ship cleanup.

## Open items with default assumptions used for testing

| Item | Default used | Why |
|---|---|---|
| Unstarted paired lane | Skipped (F4, phase 18); cancelling it is optional | SOO "while both campaigns are active" |
| Paused paired lane | Holds the turn | SOO strict alternation; test PA2 |
| Hose lineup | Operator confirmation; no hose switches (`HOSE_SWITCHES_INSTALLED` = 0) | SOO deviation; commissioning notes |
| BBU bag status | Operator BAG LOADED / BAG EMPTY; no switches | Same |
| Operator Stop | `Pause_PB`; hard `Stop_PB` never on an operator screen | SOO section 4, contract |
| Bag and load counts at setup | Not requested; remove "# OF BAGS / # OF LOADS" | SOO of 26 Oct; contract |
| Material name | History only, not a start permissive | `CONFIG_VALID` does not read it |
| Last Bag Cancel and Convey and Continue | Shown on the HMI | "Proposed" in SOO; already implemented |
| Setpoints | Guide section 3.6 table | Customer has not supplied values |
| Cleaning items (SOO section 10 deviations) | Unchanged | Out of scope for this release test |
