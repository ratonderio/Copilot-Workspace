# Adjuvants Test Matrix

| ID | Area | Scenario | Preconditions | Operator/Test Action | Expected Result | Status | Notes |
|---|---|---|---|---|---|---|---|
| A001 | Campaign | SCH01 to BDR01 and BDR02 | Valid route; destination ready | Run one campaign to each blender | SCH01 conveys only to the selected blender | Not Run | |
| A002 | Campaign | SCH02 to BDR01 and BDR02 | Valid route; destination ready | Run one campaign to each blender | SCH02 conveys only to the selected blender | Not Run | |
| A003 | Shared blower | Prevent simultaneous convey | Dual-hopper campaign; both ready | Start campaign | Only one hopper owns convey/blower; handoff follows purge | Not Run | |
| A004 | Mapping | Fixed BBU-to-hopper ownership | Normal configuration | Inspect/attempt invalid association | Logic never routes a BBU to the opposite hopper | Not Run | |
| A005 | Convey | Normal hopper convey | Hopper transfer-ready | Allow convey | Expected valves/blower/airlock sequence completes | Not Run | |
| A006 | Convey | Missing required feedback | Convey requested | Hold one valid installed feedback false | Sequence waits/faults per current design; no unsafe advance | Not Run | |
| A007 | Alarm | Valve-open timeout | Valve commanded open | Withhold open feedback where feedback exists | Standard valve feedback timeout/alarm occurs | Not Run | |
| A008 | Alarm | Valve-close timeout | Valve commanded closed | Withhold close feedback where feedback exists | Standard valve feedback timeout/alarm occurs | Not Run | |
| A009 | Timer allocation | Valve timer index integrity | Current code loaded | Review/execute affected logic | `TIMERS_PRE[9]` is not reused for unrelated no-weight timing | Not Run | |
| A010 | Agitation | SCH1 Solimar pulse | SCH1 in applicable state | Observe `X01SCH04` command | Output pulses according to intended pattern | Not Run | |
| A011 | Stop | Stop during refill | Refill active | Press Stop | Behavior matches documented stop semantics | Not Run | Requires exact current behavior documentation |
| A012 | Stop | Stop during convey | Convey active | Press Stop | Convey/purge/campaign behavior matches documented semantics | Not Run | |
| A013 | Accounting | Bag/load count normal cycle | Dry-run accounting test configured | Simulate required material events | Counts change exactly once per defined event | Not Run | Definition must be finalized |
| A014 | Accounting | No duplicate count on state re-entry | Relevant bag/load active | Stop/resume or re-enter state | No duplicate completion count | Not Run | |
| A015 | Bypass | Dump-to-blender | n/a | n/a | n/a | Removed | Bypass removed 2026-10-29 (engineer) |
| A016 | Start | Assigned hoppers must be empty | Material above Empty Hopper Weight in an assigned hopper | Press Start | Start blocked; unassigned hopper material does not block | Not Run | HMI procedure B4 |
| A017 | Convey release | BAG EMPTY is the normal release | Bag loaded, hopper high or bag stalled | Wait, then press BAG EMPTY | No convey until BAG EMPTY; convey to Empty Hopper Weight, purge | Not Run | B1d, B5 |
| A018 | Last Bag | Final quantity within tolerance | Campaign running | Request, confirm, final bag | Final Quantity Transferred within tolerance of the target; campaign completes and writes history | Not Run | B1f to B1i, L-rows |
| A019 | Last Bag | High level before target | Final fill, bag larger than remaining hopper room | Convey and Continue | Partial charge credited once, refill toward remaining, completes | Not Run | L7 |
| A020 | Pause | Stop/Continue during convey | Convey running | Pause, then Resume | Discharge airlock stops, line purges, hopper keeps turn; total accounted once | Not Run | B7 |

## How to read Status

`Not Run` means not run on a controller, in Studio or in the field. Nothing in this table has been run there. The second table records the **offline scan emulation** and static checks (`tools/plc_scan_emulator.py`, `tests/`), which interpret the ladder text; they are an engineering aid and do not satisfy the Not Run rows above.

## Offline results for the 2026-10-29 revision

Full repository suite, `python3 -m pytest tests` on 2026-10-29: **110 tests pass** (40 subtests), about 18 minutes. Not a controller, Studio, HMI or field result.

| Suite | Tests | Covers |
|---|---|---|
| `tools/verify_adjuvants_implementation.py` | script | XML, full L5X/dump sync, removed and new tags, every operand resolves to a defined tag and UDT/AOI member (negative-tested), no one-leg branches |
| `test_adjuvants_soo_2026_10_26_static.py` | 13 | Bypass gone from every artifact; scan order; single writers for lane/pause/empty status; LAST_BAG write boundary and phase ownership; Start needs empty hoppers; convey stops at Empty Hopper Weight; BBU convey release only by BAG EMPTY or Last Bag; budget no longer read; Pause purge rule; incomplete convey keeps the turn |
| `test_adjuvants_scan_emulation.py` | 35 | Six routes with Last Bag; pause in refill and convey; abort paths; SOO s1 rules; Last Bag rejections, loads finish, confirm/empty, cancel, high-level Convey and Continue, waiting at high level, final bag running out, pause in final fill, Stop; history wrap; CIP regression; SIM isolation; campaign fuzz (4 seeds, 12 more seeds run during development, all clean) |
| `test_adjuvants_hmi_procedure.py` | 25 | Every row group of `HMI_TEST_PROCEDURE.md` (2026-10-29) replayed |
| `test_adjuvants_review_queue.py` | 19 | Earlier review-queue resolutions adapted to the new SOO |
| Others (`baseline_guards`, `integration`, `cli`, `extracted`, `references`) | 18 | Phase 1 guards, project counts (93 routines, 2018 rungs), tooling |

## Offline results for the 2026-09-30 baseline release candidate (previous candidate; bypass rows retired)

Full repository suite on the candidate: `python3 -m unittest discover -s tests -p 'test_*.py'` ran 133 tests, OK as of 2026-10-06 (78 original, 35 HMI procedure replay, 20 review-queue and R6 checks). L5X SHA-256 and change summary: `docs/BASELINE_RELEASE_CANDIDATE_2026-09-30.md`.

| ID | Area | Scenario | Offline evidence | Offline result | Controller / field |
|---|---|---|---|---|---|
| B001 | Regression | Six normal routes (SCH01, SCH02, both; BDR01, BDR02) complete, one history commit each | `NormalCampaignRegression` | Pass; trace identical to pre-bypass golden trace | Not Run |
| B002 | Regression | Pause/abort in refill, convey, short states; account once; owner released | `NormalPauseAbort`, `NormalLifecycle` | Pass | Not Run |
| B003 | History | 100-record wrap; view index clamp | `HistoryDepth` | Pass | Not Run |
| B004 | Bypass | Four lane/destination combinations: right route valve, one lane, no output in SIM, accounting untouched | `BypassLaneCombinations` | Pass | Not Run |
| B005 | Bypass | Downstream established before feed; high hold/resume; End order; Pause/Resume; Stop; power-up | `BypassBehaviour` | Pass | Not Run |
| B006 | Bypass | Abort from phases 1, 2, 3, 6, 7; ignored in purge; one purge; never re-feeds; fault during abort purge re-purges | `BypassBehaviour` | Pass | Not Run |
| B007 | Bypass | Faults (blower feedback, dust fan, pressure LOLO, dust high, high pressure, no weight change, line-clear timeout) | `BypassBehaviour` | Pass | Not Run |
| B008 | Bypass | Unset setpoints or unconfirmed route block Start | `BypassBehaviour` | Pass | Not Run |
| B009 | Exclusion | Bypass vs campaign vs wet/dry CIP in both directions | `ModeExclusion`, `test_adjuvants_bypass_static.py` | Pass | Not Run |
| B010 | CIP | Wet and dry, every circuit and all circuits | `CipRegression` | Pass | Not Run |
| B011 | SIM | Outputs follow commands only with SIM off; first scan clears SIM; no test bit forces blower feedback | `SimIsolation` | Pass | Not Run |
| B012 | Stress | Random presses and faults, per-scan invariants, recovery procedure reaches idle | `BypassFuzz` (3 seeds; 20 run in development) | Pass | Not Run |
| B013 | Static | Single writers, no accounting writers in bypass, sync of dump and L5X | `test_adjuvants_bypass_static.py`, `verify_adjuvants_implementation.py` | Pass | n/a |
| R001 | Review queue | Items 1 to 16 of the pre-baseline review prompts | `tests/test_adjuvants_review_queue.py` (static and emulation) and `docs/REVIEW_QUEUE_RESOLUTION_2026-10-06.md` | Pass offline; H1 and D1 are characterized, not fixed | Not Run |
| F001 | Field | Hopper inlet valve open during same-hopper convey | none | n/a | Not Run (blocker for bypass with material) |
| F002 | Field | `X01SCH06_ZSC.MI` proof and polarity | none | n/a | Not Run |
| F003 | Field | Bypass thresholds entered and proven against process | none | n/a | Not Run |
| F004 | Studio | Import, Verify, structural download, Weintek bindings | none | n/a | Import and build reported successful by the engineer 2026-10-05 (warnings not recorded); download and bindings Not Run |
| H001 | HMI SIM | Full HMI procedure `HMI_TEST_PROCEDURE.md` (sections 1 to 8) | `tests/test_adjuvants_hmi_procedure.py` replays every row on the emulator | Pass (emulator) | Not Run |
