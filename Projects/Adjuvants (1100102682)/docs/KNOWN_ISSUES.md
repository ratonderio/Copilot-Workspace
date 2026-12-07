# Known Issues / Review Queue

## 2026-12-07 ship-readiness review

Full text and change plans: [SHIP_REVIEW_2026-12-07.md](SHIP_REVIEW_2026-12-07.md). HMI build and test steps: [HMI_BUILD_AND_TEST_GUIDE.md](HMI_BUILD_AND_TEST_GUIDE.md). The engineer approved F4 and F7 the same day; they are implemented in `phase18_turn_skip_history_source.py` (not yet Studio verified).

| ID | Item | Status |
|---|---|---|
| F1 | Campaign and Last Bag setpoints, and `X01ALK03_VFD.CMD_SPD.HA_SP`, were zero in the export: Start and Last Bag were impossible. Empty Hopper Weights differ (SCH01 10 lb was a placeholder, SCH02 1 lb) | Fixed in phase 19: HMI guide section 3.6 defaults written to the L5X (both empty weights 5 lb) |
| F2 | `SIM_LOAD_BASELINE_PB` overwrites field values (PT scaling and alarms, empty weights, SPG timers) | Open; bench only, do not carry into the production ACD |
| F3 | No load-cell communication-loss interlock (`LDC01 COMM.Fault.ALM.A` never written) | Open, pre-existing; optional |
| F4 | Paired: an unstarted lane blocks the other lane's turn with `WAIT_REASON` 0 (`DUAL_DISPATCH` r0/r2). Confirmed on the emulator | Fixed in phase 18 (`XIO(DUAL_CAMPAIGN[i].ENABLED)`); Studio verify and bench D3 pending |
| F5 | Single-mode BAG LOADED / BAG EMPTY press can be lost (read r24/r36, cleared r38 to r41) | Optional PB to Cmd change; not needed to ship |
| F6 | Paired mode: `BLENDER_XFR` is a facade; HMI must show `DUAL_*` and lock single setup | HMI work |
| F7 | No paired history viewer | Fixed in phase 18 (`CAMPAIGN_HIST_VIEW_SOURCE`, `UTILITY` r34); HMI binding pending |
| F8 | Stored `X01BLP01_PT.SCP` scaling (Scaled_Min 12 > Scaled_Max 8) keeps `X01BLP01_PT.DEVICEALM` permanently on; SPG faults every convey on entry, in SIM and field | **Blocking.** Proposed pass-through 0 to 15 (module already scales 4 to 20 mA to 0 to 15); awaiting approval |
| F9 | Legacy timer SIM is dead weight | Leave for this release; post-ship cleanup |
| F10 | `DUAL_HISTORY_INDEX` had two `<Description>` elements (Studio import error expected) | Fixed in phase 18; verifier now rejects duplicates |

## 2026-11-03 update

The engineer supplied the October 30 SOO and requested Last Bag repairs plus the optional dual-campaign and bag-dump redesign. The latest implementation/status record is [SOO October 30 implementation plan](../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md). It supersedes older claims below where they conflict. The working L5X now includes Last Bag accounting/retention repairs, bag-dump accumulation/Transfer Hopper/End, independent paired campaigns, and the revised sequential wet CIP/DRY schedule. Pinch valves have no position switches (engineer confirmation, November 3): their checks verify commands only. Line drying remains disabled by default until the hopper backflow path is confirmed. The separate manual vessel-cleaning valve set remains an engineering open item; existing commands were preserved. Offline validation does not establish Studio/controller or HMI readiness. See the implementation record for current validation and release requirements.

### First Studio verify (engineer, 3 November)

| ID | Item | Status |
|---|---|---|
| V1 | `DUAL_LANE` r135: "Invalid array subscript specifier" on the ADD and CPS history operands. Logix rejects an array reference inside another subscript; the offline emulator and operand validator had been extended to accept it, which hid the error. | Fixed in two steps: `phase15_dual_history_index.py` introduced scalar `DUAL_HISTORY_INDEX`, and `phase16_unroll_dual_lanes.py` unrolled `[DUAL_INDEX]` into literal `[0]` / `[1]` routines (`DUAL_LANE_1` and `DUAL_LANE_2`), eliminating `Tag[i].Member[j]` two-variable subscripts completely. `verify_adjuvants_implementation.py` now rejects both nested and multi-variable subscripts. Re-verify in Studio. |
| V2 | Single-campaign power loss: first scan resets `BLENDER_XFR` to idle with no history record and discards Last Bag progress; paired campaigns pause and retain (`DUAL_MODE_CONTROL` r6). SOO section 4 expects an interrupted convey to keep its assignment and restart on operator command. | Engineering decision needed; not changed. See `SEQUENCE_OF_OPERATIONS.md` 10.3. |
| V3 | SOO 30 Oct is internally inconsistent on the hopper dust valve during wet wash (section 8 table Closed; W1/W2 text and engineer instruction require a wet vent). PLC opens it. | Customer to correct; see SOO 10.1. |
| V4 | `CIP_WET_HOSE_CONFIRM_PB`, `CIP_WET_HOSE_CONFIRMED` and `CIP_WET_HOSE_SELECTION` descriptions say "dry-CIP" (copied from the dry tags). Cosmetic, but HMIs can display descriptions. | Open; description-only edit. |

## 2026-10-29 revision status (SOO draft of 26 Oct 2026, bypass removed)

Open items after this revision (none closed until Studio import/verify and bench/field tests). Detail and SOO questions: `../records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`.

| ID | Item | Type |
|---|---|---|
| S2 | Studio import/verify of the 2026-10-29 L5X; structural download (`SPG_LAST_BAG`/`LAST_BAG` added, `SPG_BYPASS_CONTROL`/`BYPASS` removed); Weintek bindings (Last Bag screen, empty indications, bypass screen removed, bag-count entry removed, Stop/Continue bound to Pause/Resume) | STUDIO/HMI |
| Q3 | SOO draft names `X01SCH04`/`X01SCH08` as hopper CIP water valves; they are the Solimar pads, and the water valves are untagged. Correct in the SOO revision | SOO |
| Q4 | One bag per hopper load (SOO N3 to N7): a bag larger than the hopper needs BAG EMPTY at high level and a second BAG LOADED for the same physical bag (counted twice). Confirm bag size against hopper capacity | SOO/PROCESS |
| Q5 | Last Bag small-remainder rule (refill at least half of Remaining when Remaining is under twice the cutoff allowance) is Proposed | PROCESS |
| Q6 | Last Bag in a mixed BBU01 + BGD01 campaign; bag-dump End Operation not implemented | SOO |
| P1 | Last Bag settings `Max_Qty_SP`, `Cutoff_SP`, `Settle_Time_SP`, `Tolerance_SP` and the Empty Hopper Weights need commissioning values (zero maximum or settling time blocks Last Bag) | PROCESS |
| X1 | Deferred by scope: optional dual campaign (SOO s3), bag-dump accumulation/Transfer Hopper/End Operation (s3, Open), fixed-order wet CIP and drying (s5 to s8, open flow paths) | SCOPE |
| T1 | Autonomous `SIM_TEST_*` harness still uses the removed bag budget; use the HMI SIM session | TEST TOOL |
| R6 | Re-applied 2026-10-29 (missing from the Oct 29 Studio project) | FIXED |
| F2, F3, F5, H1, D1, W1, Q1 | Unchanged from the table below | as below |
| F1, F4, Q2 | Closed: bypass removed | CLOSED |

## 2026-09-30 baseline release candidate status

Items 1 to 6, 12, 13 and 15 below were review prompts for the restored architecture; the 2026-09-30 candidate has static and offline-emulation evidence for them (see `../records/BASELINE_RELEASE_CANDIDATE_2026-09-30.md` and `tests/TEST_MATRIX.md`) but **none is closed until Studio import/verify and bench/field tests are done**. Bypass (item 12) is now implemented. Open items after this revision:

| ID | Item | Type |
|---|---|---|
| F1 | Hopper inlet valve open during same-hopper convey (`Valves` r2 lineup proof relaxed only in bypass phases 2 to 4 and 8). Deferred: bypass is dormant pending customer approval | FIELD, deferred |
| F2 | `X01SCH06_ZSC.MI` installed proof and polarity | FIELD |
| F3 | BGD01 load-cell communication fault gating `WEIGHTS_VALID` | FIELD |
| F4 | Bypass thresholds `Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP` (deferred with bypass) | PROCESS, deferred |
| F5 | BBU airlock run-proof inputs `Local:4:I.Pt02`/`Pt03` wired? Used by the airlock mismatch alarm, BBU stall timer and inlet valve follow | FIELD |
| R6 | Start is now blocked while a selected hopper's airlock auto speed (`HA_SP`) is 0 (was a silent no-convey after a download). Applied 2026-10-06 | FIXED |
| H1 | High-high pressure alarm in convey purges and restarts; SPG state 6 in-place recovery is never reached (call timer drops first). Behavior is safe and accounted correctly. Decision: keep or restore state 6 | DESIGN |
| D1 | Stop is a hard reset: no purge, no history record, bag flag cleared. Decision: keep, guard on the HMI, or write an aborted record | DESIGN |
| W1 | Wet CIP confirmation is not bound to its own circuit selection (relies on campaign or dry-CIP confirmation) | DESIGN, preserved |
| S1 | Studio import/verify: engineer reported the project opens and builds from the L5X (2026-10-05; warnings not captured). Still open: structural download (history 100, `SPG_BYPASS_CONTROL`), Weintek bindings | STUDIO/HMI |
| Q1 | `ONS` storage on the HMI history inc/dec tags | preserved quirk |
| Q2 | `Mode_Selected` left on blocks campaigns and CIP while idle | operator note |

No software defect is known in the candidate. Purge-only mode remains deferred. The review prompts below (items 1 to 16) were worked through on 2026-10-06; results and evidence are in `../records/REVIEW_QUEUE_RESOLUTION_2026-10-06.md` and `tests/test_adjuvants_review_queue.py`; they are kept as the original questions.

## 2026-09-29 implementation status

The engineer has resolved the former open questions about installed hose and BBU bag/door switches (none), complete-route HMI confirmation, BAG LOADED/EMPTY behavior, blower-off Pause, conditional-purge Abort, fixed `HA_SP` airlock frequency, 100-record history target, and HMI-driven SIM. The edited current L5X implements the ladder/tag changes recorded in `../records/IMPLEMENTATION_PROGRESS_2026-09-29.md`; do not read the older question wording below as still undecided. The 100-record history and bypass UDT remain a combined **pending offline package**. Studio import/verify, six-route and dual-hopper dynamic tests, field proof of `X01SCH06_ZSC.MI`, and Weintek binding remain open validation items. A separate purge-only mode is deferred; existing `CIP_DRY` already provides selected timed airflow but follows a CIP route/proof/acknowledgment sequence.

This is a working queue, not a defect verdict. Close items only after verification against the promoted current source and, where applicable, field behavior.

The 2026-09-29 design direction restores swappable hopper-to-blender routing and permits one or both scale hoppers in the same campaign. The previously documented single-lane-per-campaign simplification is superseded.

## 1. Reconcile restored `BLENDER_XFR` with the flexible-route architecture

The re-imported `BLENDER_XFR` is present in the current export. Verify that it supports:

- `X01SCH01` only
- `X01SCH02` only
- both scale hoppers in one campaign
- `X01BDR01` or `X01BDR02` as the single campaign destination
- automatic next-hopper selection for dual-hopper campaigns
- campaign completion after required source work and hopper transfers are complete

Identify any remnants of the later one-lane-per-campaign simplification.

## 2. Reconcile restored `SPG_BLP_XFR`

The re-imported `SPG_BLP_XFR` is present in the current export.

Verify:

- route valve selection for all four hopper-to-blender combinations
- one-at-a-time blower ownership
- valve positioning
- blower start / airflow establishment
- convey
- purge
- programmed high-pressure recovery
- completion handoff back to `BLENDER_XFR`

Use the current export for its implemented state numbers.

## 3. Hose switching / route validation

Verify the route table against current code and the physical hose station:

| Valve | Expected route |
|---|---|
| `X01VLV07` | `X01SCH02` -> `X01BDR01` |
| `X01VLV08` | `X01SCH01` -> `X01BDR02` |
| `X01VLV09` | `X01SCH01` -> `X01BDR01` |
| `X01VLV10` | `X01SCH02` -> `X01BDR02` |

Determine how the installed system proves or acknowledges hose position.

Earlier designs assumed hose-proof inputs, while commissioning notes reported that hose-proof assumptions may not match installed I/O. Classify each route interlock as:

- valid installed proof
- valve-position feedback
- operator acknowledgment / maintained selection
- simulation-only
- stale/obsolete
- open field-verification item

No convey should start with an invalid or ambiguous route.

## 4. Dual-hopper next-hopper / Ping-Pong behavior

Reconstruct the exact scheduler from the restored `BLENDER_XFR`.

Document:

- initial hopper selection
- when `NEXT_HOPPER` or equivalent ownership is assigned
- when ownership changes
- whether the other hopper may refill during convey/purge
- behavior if the expected alternate hopper is not ready
- terminal behavior when one hopper/source is exhausted
- how single-hopper campaigns bypass dual-hopper handoff logic

Do not reintroduce a Grouped-vs-Ping-Pong mode selector unless explicitly requested.

## 5. Shared blower ownership

Verify there is no path that permits both scale hoppers to command convey simultaneously.

Identify every writer to:

- blower run command
- blower speed command
- active hopper / convey ownership
- route valves
- purge state

Confirm that shared-resource ownership is released only after the required convey/purge sequence is complete.

## 6. Source-to-hopper mapping

Verify the fixed source relationships:

```text
BBU01 -> SCH01
BBU02 -> SCH02
BGD01 -> SCH02
```

The destination hoses are swappable; the source-to-hopper relationships are not.

Verify `X01SCH02` cannot be fed by both BBU02 and BGD01 simultaneously unless an explicit operating rule exists.

## 7. Removed/unavailable field signals

Audit restored logic for stale dependencies on signals reported unavailable during commissioning.

Pay particular attention to:

- BBU door switches
- BBU bag-empty signals
- airlock proof inputs
- hose proof inputs

Classify every remaining reference as valid installed signal, simulation-only signal, stale/obsolete reference, or open field-verification item.

## 8. Valve alarm timer index

`SPG_BLP_XFR.TIMERS_PRE[9]` is reserved for valve open/close feedback alarm timing.

Verify no unrelated timer function reuses index 9.

## 9. No-weight / weight-change timing

Identify the actual timer/index used for no-weight or no-change detection.

If it is not cleanly assigned, choose an unused index only after a complete reference search.

## 10. Solimar pulse behavior

Verify scale-hopper Solimar outputs use the intended pulse pattern and are active in the correct sequence states.

Confirm `X01SCH04` remains associated with Scale Hopper 1.

## 11. Campaign accounting

Reconstruct the restored/current implemented behavior before another accounting change.

Document:

- pre-convey weight capture
- post-convey/settled weight capture
- delivered-weight delta calculation
- point where the delta is committed to campaign total
- event that begins/completes a bag or source unit
- event that begins/completes a hopper load
- relationship between source count and hopper load count
- timeout behavior
- campaign-completion condition
- behavior when both hoppers contribute to one campaign

## 12. Direct dump / bypass

Verify the later direct dump-to-blender requirement still exists alongside the restored routing logic.

Confirm bypass behavior:

- does not accidentally increment normal weighed campaign totals
- cannot conflict with an active normal convey
- uses a valid destination route
- has explicit start/stop/abort semantics

## 13. Stop / pause / abort behavior

Reconstruct exact stop/abort behavior from current source and document it in `SEQUENCE_OF_OPERATIONS.md`.

For dual-hopper campaigns, specifically document:

- active hopper at stop
- next-hopper ownership
- whether purge finishes
- what happens to material retained in either hopper
- what happens to partially completed source work
- what is retained/reset for restart
- how campaign history is committed or abandoned

## 14. HMI configuration and route prompts

Verify the HMI no longer assumes one fixed lane per campaign.

The operator interface should accurately represent:

- destination blender
- SCH01 / SCH02 / both selection
- source choice for SCH02 if BGD is in scope
- required hose setup / acknowledgment
- active hopper
- next hopper / waiting reason where useful
- campaign counters and delivered weight

Remove or relabel any control introduced solely for the superseded fixed-lane simplification.

## 15. CIP regression review

Restoring older transfer routines must not regress the later CIP corrections.

Verify:

- route valves positioned before water acknowledgment
- drains closed during water-on / fill / wash / dwell
- water/pump off before drain opening
- selected drain open timing
- drain closure before completion
- all-circuits literal-union behavior
- state-6 Complete acknowledgment
- dry-CIP airflow route behavior

## 16. Dead/obsolete UDT members

After the restored architecture is stable, identify likely unused members.

Do not remove a UDT member solely because ladder cross-reference is empty; check HMI/external usage first.

In particular, do not remove next-hopper, route-selection, or dual-hopper members merely because they became unused during the temporary single-lane simplification.
