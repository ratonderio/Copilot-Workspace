# SOO October 30 — offline validation, November 3, 2026

Working L5X SHA-256 (exact bytes): `115625b6c22b8daa4f57754a1954106bc62f1b2e2c2028ad248e6a54ed2bf6de`. Baseline: `8f428bcc1f797e6c107a523fab1d8cb5e056f0f6`.

**Result:** 142 unique unittest cases (and 58 subtests) pass after Phase 19 (`phase19_commissioning_setpoints.py`). No controller, Studio 5000, real HMI, material or physical-plant acceptance test was performed.

| Module | Cases | Latest result |
|---|---:|---|
| test_adjuvants_bag_dump_operation.py | 4 | Pass |
| test_adjuvants_baseline_guards.py | 7 | Pass |
| test_adjuvants_cleaning_schedule.py | 6 | Pass |
| test_adjuvants_dual_campaign.py | 13 | Pass |
| test_adjuvants_hmi_procedure.py | 25 | Pass |
| test_adjuvants_integration.py | 1 | Pass |
| test_adjuvants_last_bag_repairs.py | 8 | Pass |
| test_adjuvants_line_visibility.py | 1 | Pass |
| test_adjuvants_review_queue.py | 19 | Pass |
| test_adjuvants_scan_emulation.py | 35 | Pass |
| test_adjuvants_soo_2026_10_26_static.py | 13 | Pass |
| test_cli.py | 2 | Pass |
| test_extracted.py | 3 | Pass |
| test_references.py | 5 | Pass |

## Phase 19 rerun (starting setpoint values), 2026-12-07

Working L5X SHA-256 after phase 19: `d93489a2cfcb47cfee405eb364b58ccf3a4be95c31e0331167f83cf55f3d4669`. Values only (18 REALs, Decorated and L5K cross-checked). Verifier passed; full suite 142 passed, 58 subtests passed. The suite presses `SIM_LOAD_BASELINE_PB`, so it does not exercise the stored values. A separate emulator run on the stored values without the loader showed Start, BAG LOADED, no-flow detection and Last Bag acceptance working, and every convey faulting at entry because of the stored `X01BLP01_PT.SCP` scaling (review F8). With 0 to 15 pass-through scaling applied at runtime, a full SCH01 campaign (two bags and a 150 lb Last Bag) completed successfully.

## Phase 18 rerun (paired turn skip, lane history viewer), 2026-12-07

Working L5X SHA-256 after phase 18: `42e83f366da4e13561aef2319e68b2fd5c9fb9911305fb0e1485ebd86fd34414`. `DUAL_DISPATCH` r0/r2 skip a lane that is not `ENABLED`; `CAMPAIGN_HIST_VIEW_SOURCE` plus branched `UTILITY` r34; duplicate `DUAL_HISTORY_INDEX` description removed. `verify_adjuvants_implementation.py` passed (89 tracked rung assertions, now including the duplicate-description check). Full suite: 142 passed, 58 subtests passed, including new PA10/PA11. Before the change, the emulator showed a lane started alone never conveying (lane 2) or stopping after one convey (lane 1). Studio re-verify, download and bench rows D3/D4 are still required.

## Phase 17 rerun (HMI route-line visibility tags)

Working L5X SHA-256 after phase 17: `d6fdb999c272aa74e2d8c2da5c6f74ab4418de6d8cfc641d9f3588cf4dcdffbf`. `tools/adjuvants_changes/phase17_line_visibility.py` added `X01SCH01_X01BDR01_VISIBILITY`, `X01SCH02_X01BDR01_VISIBILITY`, `X01SCH01_X01BDR02_VISIBILITY`, and `X01SCH02_X01BDR02_VISIBILITY` (`BOOL`) and `MainProgram/UTILITY` rungs 52–55. Inventory: 1 task, 3 programs, 102 routines, 2,474 rungs including AOIs (`2,447` program rungs). `verify_adjuvants_implementation.py`, `test_adjuvants_line_visibility.py`, `test_adjuvants_integration.py`, `test_adjuvants_soo_2026_10_26_static.py`, `test_adjuvants_baseline_guards.py`, and `StaticQueue` all passed after phase 17 (the four new tags have zero ladder readers, leaving phase 16 dynamic scan-emulation invariants unchanged). Studio re-verify and HMI compile are still required.

## Phase 16 rerun (unrolled dual lanes + Overview PB bridge)

Working L5X SHA-256 after phase 16: `183d7c324200535fc98718eb011b2f5058fdaba3b1fbe1bcc3f40daa008eb1c3`. `tools/adjuvants_changes/phase16_unroll_dual_lanes.py` replaced indexed `DUAL_LANE`, `DUAL_LAST_BAG`, and `DUAL_BGD_OPERATION` with concrete per-lane routines (`DUAL_LANE_1`, `DUAL_LAST_BAG_1`, `DUAL_LANE_2`, `DUAL_LAST_BAG_2`, `DUAL_BGD_2`), removed `DUAL_INDEX`, eliminated two-variable array subscripts from `r135`, cleared stale single-mode source PBs on `DUAL_SETUP_PB` (`DUAL_MODE_CONTROL` r1), and bridged Overview/BBU physical source buttons into Lane 1 / Lane 2 (`DUAL_PRE` r14–r15). Inventory: 1 task, 3 programs, 102 routines, 2,470 rungs including AOIs (`2,443` program rungs). `verify_adjuvants_implementation.py` passed all checks including zero nested or multi-variable array subscripts (`Tag[i].Member[j]`). All 139/139 `unittest` cases passed (11 in `test_adjuvants_dual_campaign.py`, including the Overview PB bridge test). Studio re-verify is still required.

## Phase 15 rerun (first Studio verify feedback)

Working L5X SHA-256 after phase 15: `7aa664563a4e7cef242ad344c994f8531be993672e5bb09f01438eb799774bb6`. Studio reported two "Invalid array subscript specifier" errors in `DUAL_LANE` r135; phase 15 replaced the nested subscript with scalar `DUAL_HISTORY_INDEX`. The verifier now rejects nested subscripts (confirmed to flag exactly the two old operands). Full suite rerun with one process per module: 138/138 pass, including all 10 paired-campaign cases. Studio re-verify is still required.

## Execution evidence

- Scan regression: 35/35; HMI procedure: 25/25; review queue: 19/19; paired/parser: 10/10. Other modules: 49/49 passing cases in the grouped run. The earlier grouped run contained obsolete review-queue CIP expectations; the complete corrected review-queue module then passed separately. Counts above are unique cases, excluding reruns and subtest multiplicity.
- Cleaning matrix tests exercise eight wet/dry circuit combinations plus controlled Stop, delayed feedback, independent confirmation, release/speed gates and loss of path permission. Existing tests now assert the October 30 drain/vessel schedule and fixed order, and require actual completion state 6 rather than treating a fault reset as success.
- Paired tests exercise normal alternation, distinct final quantities/history/material, retained owner/reference, pause, abort, cancelled unstarted lane, power return, paired BGD End and next-pair setup/source/material editing. Setup clears previous terminal transitions before evaluating a new Start.
- Source validation: XML parses; all 2,252 program rungs match their generated neutral-text exports; all ladder operands resolve; no one-leg branches. Inventory: 1 task, 3 programs, 100 routines, 2,279 total rungs including AOIs. Existing 16 module/system roots remain the expected tag-manifest diagnostics; no new unresolved root was introduced.
- Baseline guards verify physical output writers and SIM output gates. Task scheduling, module configuration and all existing AOI definitions compare unchanged against baseline. Existing UDT definitions remain unchanged; SPG_DUAL_CONTROL is additive.
- Phases 8 through 14 replay from the baseline to reproduce the entire final L5X exactly after newline normalization. Derived exports were regenerated from the final source.
- `git diff --check`: passed; no whitespace errors.

## Reproduce

Run from the repository root (Python standard library; no PLC connection):

```text
python -m unittest discover -s tests -v
python tools/verify_adjuvants_implementation.py
git diff --check
```

The full suite takes several minutes and may run faster with independent modules in separate processes. The edit scripts are one-time migrations; do not rerun them against an already-modified current L5X. Replay only against an isolated copy of the recorded baseline.

## Engineering limits and release work

The emulator evaluates the repository ladder and its SIM plant with fixed scan timing. HOA/alarm AOIs are no-ops; real controller instruction acceptance, prescan, hardware feedback, communication faults, pressure/airflow, mechanical response and HMI writes still need validation. Nested indexed operands were added to the emulator and operand validator so both independent histories can be addressed; a dedicated nested-index test passes.

The engineer confirmed there are no pinch-valve position switches. FYO.MO checks verify commands only. Keep CIP_LINE_DRY_RELEASED false until the hopper backflow path is confirmed. Commission the cleaning speeds and scale/Last Bag/BGD settings, validate passive dust exhaust with fan off, verify wet drain paths and manual Water Off/supply-off actions, and identify the separate manual vessel-cleaning valve set. The current HMI source is absent; the new contract must be implemented and tested in that project.

Added tags/arrays and SPG_DUAL_CONTROL require offline Studio import/Verify, memory/scan checks and structural download planning. No field release, download, push or publication was performed.
