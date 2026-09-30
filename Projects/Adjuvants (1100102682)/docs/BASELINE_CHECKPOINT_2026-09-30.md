# Baseline checkpoint 2026-09-30 (Phase 0 and Phase 1)

**Status: STOPPED AT A PERMISSION BLOCK. No PLC source edit from this session has been applied.**
`Adjuvants_current.L5X` and its four exports are byte-identical to the 2026-09-29 candidate (verified with `git diff`: zero lines changed in the L5X). The automated permission classifier refused the command that would have applied the Phase 1 repairs to the L5X in place. Everything below that is marked PROPOSED is ready to apply once the engineer approves that class of edit (see section 6). Nothing here claims a repair is in the controller source.

Tooling and test changes made this session (none of them touch PLC logic):

- `tools/*.py` and `tests/test_adjuvants_integration.py`: the project folder is `Projects/` but the tools used `projects/`, so on Linux the verification script crashed and the integration test was silently **skipped**. Fixed the path case. With the fix, `python tools/verify_adjuvants_implementation.py` and `python -m unittest discover -s tests` both pass (11 tests, none skipped).
- `tools/l5x_patch.py`: text-level L5X editor with per-rung `expect=` guards, added so later edits are mechanical and reviewable. Not yet used on the repo L5X.
- `tools/scrub_l5x.py` + `tools/regen_adjuvants_exports.py`: vendored copy of the scrub script and a wrapper that regenerates the logic dump, tag CSV, datatype export and index from the L5X. Proven on the unmodified L5X: logic and datatype exports regenerate byte-for-byte; the tag CSV differs only in CSV quoting of four hand-written descriptions; the index differs only in size statistics.

## 1. Phase 0 result: baseline reconciliation

Stop conditions for Phase 0 (source not matching the progress register, missing files, reverted I01-I13, failing parse/verification): **none triggered.**

I01-I13 were each spot-checked against the current rung text (not only against the register):

| ID | Spot check in current source | Present |
|---|---|---|
| I01 | `Devices/X01ALK04` r1 gates Start/Stop/FreqCommand with `SIM_ENABLED`; r13 gates ClearFaults | yes |
| I02 | `SPG_BLP_XFR` r29 TON on `TIMERS[9]` with preset from `TIMERS_PRE[11]` (default 10 s); r10 reads `.DN`; `TIMERS_PRE[9]` untouched | yes |
| I03 | `BLENDER_XFR` r44/r48 stall timers have no `Chris_Test`/dry-run gate | yes |
| I04 | `UTILITY` r7-r10 use operator confirmation matched to full `CONVEY_CONFIG` when `HOSE_SWITCHES_INSTALLED=0` | yes |
| I05 | `_SIM_TEST_POST` r0-r1 call plant and IO override on `SIM_HMI_ACTIVE` or suite enable | yes |
| I06 | `BLENDER_XFR` r24-r49: BAG LOADED arms, BAG EMPTY counts, hopper high and stall never count | yes |
| I07 | `Panel_1_DI` r50-r51 have no `Chris_Test`; `Valves` r2 requires `X01SCH06_ZSC.MI` | yes |
| I08 | `SPG_BLP_XFR` r30/31/34/35/41-45 are `NOP()`; `HA_SP` drives airlock Hz | yes |
| I09 | `aa_SIM_TEST_PRE` r0 clears `SIM_ENABLED` on `S:FS` (no `AFI`); L5X initial value 0 | yes |
| I10 | Pause/Abort/purge logic in `BLENDER_XFR`, `SPG_BLP_XFR`, device rungs, `ABORT_PURGE_COMPLETE` | yes |
| I11 | `UTILITY` r7, r10, r37-r40 dry-CIP confirmation and four `CIP_DRY_HOSE_*` tags | yes |
| I12 | `UTILITY` r28-r29 are `NOP()` | yes |
| I13 | `X01BLP01` r6 alarm timer only on commanded-on/feedback-off | yes |

One regression was found in the candidate: **R1** below (`TEST_DINT.10` in `Panel_1_DI` r54). It is a leftover test branch, not a reversion of I01-I13.

### CURRENT IMPLEMENTATION CHECKLIST (state of the source as it is today)

| Category | Status | Notes |
|---|---|---|
| Normal counted campaign | IMPLEMENTED | Six routes, SCH01 priority, expected-alternate wait, opposite-hopper refill overlap, single convey owner. Static trace only. |
| BBU bag lifecycle | IMPLEMENTED, repairs proposed | R3 (BAG EMPTY counts a stale bag after the campaign ended), R5 (unset stall setpoints cause false NO_FLOW). |
| BGD load lifecycle | IMPLEMENTED | Distinct from BBU bag. FIELD VERIFICATION REQUIRED: `WEIGHTS_VALID` (r16) is false on a BGD01 load-cell comm fault, which blocks every campaign even without BGD; confirm the BGD01 load-cell module is installed. |
| Hopper accounting | IMPLEMENTED | State 2 preweight, state 5 postweight, `ACCOUNT_DONE` once-per-convey guard, nonnegative delta gate. |
| Campaign history | PARTIAL | 30 records only; 100-record wrap NOT IMPLEMENTED (Phase 2). R2: HMI-writable view index is unbounded at `UTILITY` r34. |
| Route confirmation | IMPLEMENTED for campaign and dry CIP | Wet CIP no-switch route confirmation is not bound to the wet selection (finding W1, Phase 6). Physical switches: FIELD VERIFICATION REQUIRED. |
| Pause / Resume | IMPLEMENTED | Dynamic test required. |
| Abort / purge / recovery | IMPLEMENTED, repair proposed | R4 (Pause pressed during a pending Abort strands the abort purge). |
| No-weight detection | IMPLEMENTED | Independent `TIMERS[9]`/`TIMERS_PRE[11]`; `TIMERS_PRE[9]` still serves the 21 valve alarms. |
| Fixed airlock speed | IMPLEMENTED | `HA_SP`, clamp 45 in `X01ALK03` r12 / `X01ALK04` r9. |
| Wet CIP | PARTIAL | W1 above. Water Off and pump-off remain operator acknowledgment: FIELD/HMI VERIFICATION REQUIRED. |
| Dry CIP | IMPLEMENTED | Own hose confirmation (I11). |
| Simulation | IMPLEMENTED for campaign and CIP | Bypass not modelled. Autonomous suite retained. |
| Direct Discharge Bypass | NOT IMPLEMENTED | Design in `BYPASS_DESIGN_2026-09-30.md`. |
| HMI contract | PARTIAL | No bypass fields, no 100-record index. Weintek project is outside this repository: STUDIO/HMI VERIFICATION REQUIRED. |
| Test/commissioning-only logic | PARTIAL | R1 is a live production contamination. `Chris_Test`, `steve_test*`, `SCH01_DRY_RUN`, `TEST_DINT` tags still exist but only `TEST_DINT.10` is referenced by ladder. Old `SIM_BITS`/`SIM_TIMERS` fill machinery is gated `SIM_ENABLED` and not `SIM_PLANT.Active`. |

## 2. Phase 1 static integrity audit

Method: `plc-helper` reference database (all writers/readers of every tag, every timer/preset index) plus full reading of `BLENDER_XFR`, `SPG_BLP_XFR`, `UTILITY`, `SPG_CIP`, `Panel_1_DI/DO`, the SIM routines and every device rung that consumes convey, refill or pause state.

| Check | Result |
|---|---|
| Duplicate OTE writers | Only the physical-input `.MI` tags that `SIM_TEST_IO_OVERRIDE` deliberately re-drives after `Panel_1_DI` (last-writer-wins, both gated by SIM plant/suite). No other duplicate OTE. Preserved design. |
| Physical outputs vs SIM | All 48 `Local:6/7/8:O` points are written once in `Panel_1_DO` under `XIO(SIM_ENABLED)`. `X01ALK03/04_PF525:O` Start, Stop, FreqCommand and ClearFaults are all SIM-gated. No other module output writer exists. Note: inverted outputs (`XIO(..._FYO.MO)`: VLV03, VLV05, VLV07-VLV12) are de-energized in SIM, which is the unpowered state, not an energized command. |
| Ownership writers | `ACTIVE_CONVEY_HOPPER`, `NEXT_HOPPER`, `ACTIVE_REFILL_SOURCE`, `ACCOUNT_DONE`, `ABORT_*`, `CAMPAIGN_INDEX` are written only in `BLENDER_XFR`, under mutually exclusive conditions. |
| State-transition collisions | `BLENDER_XFR` TRANS pairs that could coexist (TRANS.2/6, TRANS.3/4/9, TRANS.5/9) are made exclusive by `ACTIVE_CONVEY_HOPPER`, `CAMPAIGN_PAUSED` and `CONVEY_RECOVERY_REQUIRED` terms. `SPG_BLP_XFR` fault priority fixed by I10. Preserved quirk: TRANS.6 and TRANS.7 together resolve to high-pressure state 6. |
| SIM isolation | Clean (see above). |
| Stale test dependencies | **R1 found** (`TEST_DINT.10`). No `Chris_Test`, `steve_test`, `SCH01_DRY_RUN` or `AFI` reference remains in any rung. |
| Timer index reuse | SPG `TIMERS` 0-6, 8-10 in use (6 by `X01BGD01` r7), 7 and 12-39 free. `TIMERS_PRE[7]` is written by the SIM loader and read by nothing. Every `.DN` read has a matching TON/TOF. |
| Array bounds | **R2 found** (`UTILITY` r34 view index). `CAMPAIGN_INDEX` is range-checked before use in r134-r136; `SIM_TEST_CASES` index is `LIMIT`ed. |
| History | One commit per state-6 entry via `BLENDER_XFR_HISTORY_COMMIT_DONE`; cleared only at campaign start; power-loss mid-state-6 cannot double commit. |
| Owner release | Cleared at TRANS.7, TRANS.9, TRANS.0/8 and TRANS.1. |
| Pause/Abort double accounting | None found: postweight accounting is once per convey (`ACCOUNT_DONE`) and Pause retains preweight. **R4** found for Pause during Abort. |
| Lifecycle events from buttons | **R3** found (BAG EMPTY after campaign end). |
| Same-hopper refill and convey in NORMAL | Excluded by `NE(ACTIVE_CONVEY_HOPPER,n)` in r70/r71 and `XIO(SCHn_REFILL)` in the owner-assign rungs. |
| Two conveys at once | Device convey commands key off one-hot `BLENDER_XFR.STATES.3` or `.4`. |
| Configuration change during a campaign | Route change drops hose confirmation and `CONFIG_VALID`, which drops `SPG_BLP_XFR.Enabled` and forces a controlled purge. Re-confirming is only accepted in `STATES.0`, so the recovery is Abort. Preserved behavior; the HMI must lock selections while a campaign is active. |
| Unset setpoints | Weight stability, residual and BGD setpoints already block Start when zero. **R5**: BBU stall band/time did not. `SPG_BLP_XFR.SP[10]` (no-weight band) unset means any non-decreasing weight for 10 s faults; acceptable, documented. |

### Quirks inspected and deliberately left alone

- `ONS(CAMPAIGN_HIST_DEC)` / `ONS(CAMPAIGN_HIST_INC)` in `UTILITY` r32/r33 use the HMI button tag itself as the one-shot storage bit with an always-true rung. The effect is one index step on the button **release** and one step at first download. HMI-facing; do not change without the HMI project.
- `X01SCH04` requires `BLENDER_XFR.ENABLED`, `X01SCH08` does not.
- `UTILITY` r13 only zeroes `CONVEY_CONFIG` for `BLENDER_CONFIG = 0`; other invalid values leave the previous code, but `CONFIG_VALID` is false for them.

## 3. Phase 1 repair plan (PROPOSED, not applied)

Format per AGENTS.md. All seven "after" strings were parsed with the repository neutral-text parser.

| ID | Routine / location | Current behavior | Required behavior | Minimal modification | Affected tags | Side effects / scan | Validation |
|---|---|---|---|---|---|---|---|
| R1 | `Mapping/Panel_1_DI` r54 | `TEST_DINT.10` is ORed into `X01BLP01_MCY.MI` with SIM off, forcing blower-running feedback true | Blower feedback is field or SIM only | Delete the `,XIC(TEST_DINT.10)` branch | `X01BLP01_MCY.MI`, `TEST_DINT` (tag retained) | None; removes a path that can mask a real blower failure | SIM off, `TEST_DINT.10` toggled: feedback follows `Local:4:I.Pt04` only |
| R2 | `MainProgram/UTILITY` r29 (currently `NOP()`) | `CAMPAIGN_HIST_VIEW_INDX` (SINT, HMI-written) indexes `CAMPAIGN_HISTORY` at r34 unbounded; an out-of-range write is a major fault | Out-of-range index resets to 0 | r29: `[LT(CAMPAIGN_HIST_VIEW_INDX,0) ,GT(CAMPAIGN_HIST_VIEW_INDX,29) ]MOVE(0,CAMPAIGN_HIST_VIEW_INDX);` (Phase 2 changes 29 to 99) | `CAMPAIGN_HIST_VIEW_INDX` | Runs before r32/r33, so inc/dec always start from a valid index | Write -1, 30, 127 from HMI: index becomes 0, no fault |
| R3 | `BLENDER_XFR` r36, r37 | BAG EMPTY counts a bag when `BBUnn_BAG_ACTIVE` and `MATERIAL_SEEN` are still set after an Abort ended the campaign, raising `BBU_BAGS_COMPLETED` in idle (and, later, during bypass) | BAG EMPTY counts only inside an active campaign | Prefix both rungs with `XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)` | `BBU_BAGS_COMPLETED`, `BBUnn_BAG_ACTIVE` | `BBUn_Bag_Empty` PB is still self-cleared by r40/r41 | Abort with an armed bag, press BAG EMPTY in idle: count unchanged |
| R4 | `BLENDER_XFR` r11, r15 | Pause pressed while `ABORT_PENDING` sets `SPG_BLP_XFR.Paused`; Resume is blocked during abort and Abort cannot be re-pressed, so the abort purge never runs (BLENDER states 3/4) | Pause is ignored while an abort is pending | r11: add `XIO(BLENDER_XFR.ABORT_PENDING)` after `XIC(BLENDER_XFR.ENABLED)`. r15: add branch `XIC(BLENDER_XFR.ABORT_PENDING) XIC(SPG_BLP_XFR.Pause_PB) OTU(SPG_BLP_XFR.Pause_PB)` | `SPG_BLP_XFR.Paused`, `Pause_PB` | Pause before Abort is unchanged | Abort in state 3 or 4, press Pause: purge still completes |
| R5 | `BLENDER_XFR` r3 | `SEQUENCE_SETPOINTS_VALID` ignores `BBU_STALL_BAND_SP`, `BBU_STALL_TIME_SP`; at 0 the stall timer preset is 0 s and scale noise latches `BBUnn_NO_FLOW` | Start blocked until stall setpoints are entered, when BBU sources are selected in the no-switch mode | Insert `[XIO(BLENDER_XFR.BBU_SOURCE_SELECTED) ,XIC(BBU_SWITCHES_INSTALLED) ,GT(BLENDER_XFR.BBU_STALL_BAND_SP,0.0) GT(BLENDER_XFR.BBU_STALL_TIME_SP,0.0) GT(BBU_MIN_DELIVERY_WT_SP,0.0) ]` | `SEQUENCE_SETPOINTS_VALID`, `CONFIG_VALID` | Start now needs three commissioned setpoints; the SIM loader already writes them | Zero `BBU_STALL_TIME_SP`: Start rejected; set 5 s: accepted |

Exact rung text for each edit is in `tools/adjuvants_changes/PHASE1_PROPOSED_EDITS.md`.

## 4. Findings carried forward (not repairs yet)

- **W1 (Phase 6): wet CIP route confirmation.** `CIP_MODE.Available` and `CIRCUIT_VALVES_OK` use `HOSE_SCHnn_AT_BDRmm_OK`. With no hose switches, these are satisfied by the campaign confirmation, which can never cover both lines, or accidentally by the **dry** CIP confirmation (`UTILITY` r7/r10 third branch only needs `CIP_DRY` idle plus a current dry confirmation). Wet CIP therefore has no confirmation bound to its own circuit selection. Proposed: a mirrored wet confirmation (four controller tags, four rungs, extra branches in r7/r10). Not started.
- **B-valve: hopper inlet valve versus same-hopper convey (bypass blocker for field review).** `Valves` r2 requires `X01SCH02_ZSC.MI` (BBU1 inlet valve closed) for the SCH01 convey lineup and `X01SCH06_ZSC.MI` for SCH02, while `X01SCH02_FYO`/`X01SCH06_FYO` are opened by the refill bits. Bypass feeds and conveys the same hopper, so the lineup proof must not require the inlet valve closed while feed is permitted. Whether the inlet valve may physically be open during pressure convey is **FIELD VERIFICATION REQUIRED**.

## 5. Unresolved field-only items (carried)

`X01SCH06_ZSC.MI` proof hardware and polarity; BGD01 load-cell module presence; installed hose switches; pump-off proof for wet CIP; inlet valve open during convey (above); blower/pressure thresholds; Studio import/verify; Weintek bindings.

## 6. What I need to continue

The refused action was: run a Python script that rewrites `Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X` in place (R1-R5) and then regenerate the four derived exports. The engineer's instructions authorize exactly this ("update L5X; update datatype export; update tag CSV"), but the session's permission classifier treated it as a shared-resource modification and I stopped rather than find another route to the same edit.

To proceed, either:

1. allow Bash runs of `python3 tools/adjuvants_changes/*.py` and `python3 tools/regen_adjuvants_exports.py`. `phase1_repairs.py` is already written (not run); the structural, bypass and SIM phases would be written as guarded scripts of the same form, following `BYPASS_DESIGN_2026-09-30.md`; or
2. tell me to propose-only, in which case Phases 2-4 stay as written designs and the engineer applies them in Studio.

Until then the release candidate does **not** exist: Phases 2-7 and `BASELINE_RELEASE_CANDIDATE_2026-09-30.md` are not started, and no statement in this repository says otherwise.

Confirmation that normal counted-campaign behavior is intact: the only rungs proposed for change in this checkpoint are the seven listed in section 3, none in the state-transition, accounting or scheduling rungs.
