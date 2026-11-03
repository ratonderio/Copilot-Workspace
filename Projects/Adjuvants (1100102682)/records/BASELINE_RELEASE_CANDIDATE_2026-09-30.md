# Adjuvants Baseline Release Candidate (2026-09-30)

**Update 2026-10-06: Direct Discharge Bypass is implemented but DORMANT pending customer approval (see `../docs/CURRENT_DECISIONS.md`). Test the rest of this candidate first; the bypass sections of the test procedure are deferred.**

**Status: release candidate for Studio 5000 import and bench/field testing. It has NOT been imported into Studio, verified by the Logix compiler, downloaded to a controller, or tested on hardware.** Everything in the "Static and offline results" section was produced by repository tools that read the L5X text. The scan emulator interprets ladder text with Logix rung semantics and a fixed virtual scan time; it is an engineering aid, not a controller.

## 1. Source revision

| Item | Value |
|---|---|
| Working source | `Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X` |
| SHA-256 of the L5X | `d4ae61244f06518576a2c2059792f7d00a6a22c572b3715e216e4b39e2f4dd3e` |
| Starting point | commit `a2185c1` (2026-09-29 engineering candidate, Studio 5000 v37 export edited in place) |
| Branch / PR | `claude/zen-keller-prb537`, https://github.com/ratonderio/Copilot-Workspace/pull/1 |
| Size | 3 programs, 93 routines, 2033 rungs (was 92 routines, 1963 rungs) |
| Derived exports | `_logic.md`, `_tags.csv`, `_datatypes.md`, `_index.md`, regenerated from the L5X by `tools/regen_adjuvants_exports.py` (never hand edited) |

To confirm a checkout: `sha256sum` the L5X and compare; the commit that adds this file carries the exact tree.

## 2. What this candidate contains

1. **Phase 1 confirmed-defect repairs R1 to R5** (section 5 of `BASELINE_CHECKPOINT_2026-09-30.md`).
2. **Campaign history depth 100** (was 30).
3. **Direct Discharge Bypass** (`MainProgram/BYPASS_XFR`), designed to the decisions in `BYPASS_DESIGN_2026-09-30.md` (as-built notes added there).
4. **HMI-driven SIM support for bypass**, plus one SIM loader defect fix (S1 below).
5. **Post-review fixes B1 to B4** found by the offline scan emulator (section 4).

### 2.1 Phase 1 repairs

| ID | Where | Fix |
|---|---|---|
| R1 | `Mapping/Panel_1_DI` r54 | Removed the `TEST_DINT.10` term that could force blower-running feedback true with SIM off |
| R2 | `UTILITY` r29 | History view index clamped before it indexes the array (now 0 to 99) |
| R3 | `BLENDER_XFR` r36, r37 | BAG EMPTY counts only while `CAMPAIGN_ACTIVE` |
| R4 | `BLENDER_XFR` r11, r15 | Pause ignored while `ABORT_PENDING`, so the abort purge cannot be stranded |
| R5 | `BLENDER_XFR` r3 | Start blocked until BBU stall band, stall time and minimum delivery are entered (no-switch mode) |
| R6 (2026-10-06) | `BLENDER_XFR` r3 | Start blocked while a selected hopper's airlock auto speed (`X01ALK03/04_VFD.CMD_SPD.HA_SP`) is 0. L5X SHA-256 after R6: `98b1e1c0519c925c58f7cd74d8911d44aef5ceec544fcaec5ae8675625b2ee84` (the `d4ae6124…` value in section 1 is the merged baseline before R6) |

### 2.2 Direct Discharge Bypass (behavior)

- `SPG_BLP_XFR` remains the single blower, fan, route-valve and convey owner. `BYPASS_XFR` owns intent only and never drives a physical output.
- Lanes: BBU01 to SCH01 or BBU02 to SCH02, to BDR01 or BDR02. Route code in `BYPASS.Route_Config` (1 SCH01-BDR01, 2 SCH02-BDR01, 4 SCH01-BDR02, 5 SCH02-BDR02). BGD is excluded.
- HMI selects `Mode_Selected`, `Source_Hopper`, `Destination`, confirms the hose route (`Hose_Confirm_PB`), then `Start_PB`. PLC grants the mode (`Mode_Granted`) only when the campaign, wet CIP and dry CIP are idle; once granted it excludes all three.
- Phases: 1 establish downstream (no feed until SPG is in convey state 4), 2 run (BBU feed with permissives; feed and convey on the same hopper is allowed only here), 3 End clear (feed off, convey continues until the hopper is at or below `Line_Clear_Weight_SP` for the weight stability time), 4 purge (existing SPG purge), 6 paused, 7 recovery required, 8 abort purge.
- High hopper level holds feed while convey continues; feed resumes below `High_Resume_Weight_SP`.
- Pause stops feed, blower, fan and airlocks and keeps ownership. Resume requalifies route, valves and airflow. Abort is refused during purge (purge always finishes) and is fault-aware.
- Faults (SPG fault, line-clear timeout, Stop or sequence reset, power-up) go to phase 7 or idle with `Recovery_Required` set. Nothing resumes by itself after a power cycle.
- Bypass never writes campaign weight, bag counts, convey counts, campaign index, `BLENDER_XFR.STATES`, `ACTIVE_CONVEY_HOPPER` or `CAMPAIGN_HISTORY` (proved statically, section 4).
- `Fault_Reason`: 1 SPG fault, 2 Stop/reset, 3 line-clear timeout, 4 abort without a valid route. `Wait_Reason` codes are assigned in `BYPASS_XFR` r46 to r61 and listed in `../docs/HMI_PLC_CONTRACT.md`.

### 2.3 SIM support

`SIM_PLANT` responds to bypass (hopper fill from the simulated source bag, lane convey, airlock Hz and pressure, route-switch feedback from `CONVEY_CONFIG`); `SIM_HMI_BYPASS_BAG_PB` places a new simulated source bag. The operator drives the real sequence; SIM only alters field feedback and no state is forced. `SIM_HMI_SESSION` treats bypass as a non-idle mode.

S1 (defect): `SIM_TEST_SETUP` cleared `SIM_LOAD_BASELINE_PB` before the BBU stall setpoint rung could run, so those setpoints never loaded. Rung order fixed; bypass baseline setpoints (2.0 / 300.0 / 120.0) added. These are SIM values only.

### 2.4 Changed and added objects

| Kind | Objects |
|---|---|
| New routine | `MainProgram/BYPASS_XFR` (63 rungs) |
| New UDT | `SPG_BYPASS_CONTROL` |
| New controller tags | `BYPASS`, `OPERATION_MODE`, `CONVEY_LANE1_CALL`, `CONVEY_LANE2_CALL`, `OP_PAUSED`, `SIM_HMI_BYPASS_BAG_PB` |
| Changed UDT | `CAMPAIGN_HISTORY` array 30 to 100 (tag data, `BLENDER_XFR` r134 to r136, `UTILITY` r29/r32/r33, `SIM_TEST_RUNNER` r10) |
| Changed routines (rung counts vs `a2185c1`; `MainRoutine` counts include the rungs shifted by the JSR insert) | `UTILITY` 18, `BLENDER_XFR` 13 changed + 3 new, `SPG_BLP_XFR` 7, `SPG_CIP` 6, `MainRoutine` 4 + 1 new, `SIM_TEST_PLANT` 10, `SIM_TEST_IO_OVERRIDE` 4, `SIM_TEST_SETUP` 2 + 1, `SIM_HMI_SESSION` 1 + 2, `SIM_TEST_RUNNER` 1, `Panel_1_DI` 1, `Valves` 2 |
| Device routines (lane tags replace `BLENDER_XFR.STATES.3/.4`; `OP_PAUSED` replaces `CAMPAIGN_PAUSED`) | `X01ALK01`, `X01ALK02`, `X01ALK03`, `X01ALK04`, `X01BFV02`, `X01BFV04`, `X01BLP01`, `X01FAN01`, `X01SCH01`, `X01SCH04`, `X01SCH05`, `X01SCH08`, `X01VLV03`, `X01VLV05`, `X01VLV07` to `X01VLV10` |
| Legacy tags | none deleted |

Important consequences to know before reading the diff:

- `CONVEY_CONFIG` is now "the route code in force". While bypass mode is granted (from selection, even at idle) it follows `BYPASS.Route_Config`, so entering bypass mode invalidates the campaign hose confirmation. That is deliberate and conservative.
- Bypass feed reuses `BLENDER_XFR.SCH01_REFILL` and `SCH02_REFILL` through an added OR leg, so every refill device rung is unchanged and each refill tag still has one OTE.
- `SPG_BLP_XFR.Enabled` is still written at one place only (`BLENDER_XFR` r145), now with a bypass OR leg.
- The history array grew and the new UDT was added; both are structural (section 6).

## 3. Post-review fixes found by the emulator (B1 to B4)

| ID | Finding | Fix |
|---|---|---|
| B1 | With an empty hopper during End, the SPG no-weight monitor could fault a clean End | `SPG_BLP_XFR` r29 adds `XIO(BYPASS.Line_Clear_TMR.EN)` |
| B2 | Bypass state could survive a power-up | `BYPASS_XFR` rung 0 resets phase and flags on `S:FS` |
| B3 | A fault during the abort purge could falsely report a clean abort | Resume and the fault rung clear `Purge_Seen`, forcing the purge to run again |
| B4 | A clean release left an earlier `Fault_Reason` on the HMI | The End-purge and abort-purge completion rungs `CLR(BYPASS.Fault_Reason)` |

## 4. Static and offline results

All of these are repeatable from the repository. None of them is a controller, Studio or field result.

| Check | Result |
|---|---|
| `python3 tools/verify_adjuvants_implementation.py` | L5X XML well formed; dump synchronized for all 2006 program rungs; 86 changed neutral-text rungs parse; new HMI tags present; extracted project 3 programs, 93 routines, 2033 rungs, no diagnostics. The reference report lists only the usual I/O and `S:FS` roots with no declaration in the tags CSV |
| Static proofs (`tests/test_adjuvants_bypass_static.py`) | Single OTE writer for `X01BLP01_M`, `X01FAN01_M`, `SPG_BLP_XFR.STATES`, `.Enabled`, route valves, refill tags and lane tags; no bypass rung writes any accounting or history tag; lane tags built from one-hot sources; mutual-exclusion terms present in both directions |
| Normal-campaign regression (`NormalCampaignRegression`) | All six routes (SCH01, SCH02, both hoppers, each to BDR01 and BDR02) complete with one history commit, and a recorded trace matches a golden trace taken from the pre-bypass ladder exactly |
| Normal pause, abort, lifecycle | Pause and abort during refill and convey account once; abort records a partial unsuccessful history once; pause during pending abort does not strand the purge; a bag can span multiple fills; BGD load is distinct from BBU bags |
| History depth | Wraps at 100; view index clamps and wraps |
| Bypass (`BypassLaneCombinations`, `BypassBehaviour`) | Each of four lane/destination combinations gives the right route valve, one lane only, no physical output, and untouched accounting. Downstream established before any feed. High-level hold and resume hysteresis. End order feed off, line clear, purge, release. Pause and Resume requalify. Abort from phases 1, 2, 3, 6 and 7, ignored during purge, one purge only, never re-feeds. Fault, recovery, line-clear timeout (code 3), Stop, power-up, bag reload, unset setpoints and unconfirmed route block Start |
| Mode exclusion (`ModeExclusion`) | Bypass blocks campaign start, both CIP modes and vessel-open; a running campaign or CIP blocks the bypass grant; a left-on `Mode_Selected` never harms a running campaign |
| CIP regression (`CipRegression`) | Wet and dry CIP, single circuits and all circuits, complete; line circuits need hose confirmation in no-switch mode; CIP does not start during a campaign |
| SIM isolation (`SimIsolation`) | Outputs follow commands only with SIM off; no temporary test bit forces live blower feedback; first scan clears `SIM_ENABLED` |
| Fuzz (`BypassFuzz`, 3 seeds in the suite; 20 seeds run during development) | Random HMI presses and forced faults; per-scan invariants (no physical output in SIM, no two lanes, no owner overlap, no feed outside run, no refill without a command, accounting unchanged) held; the documented recovery procedure reached idle every time |

Run with `python3 -m unittest discover -s tests -p 'test_*.py'`. The emulation classes take several minutes; `ADJUVANTS_SKIP_EMULATION=1` skips them. The full suite result for this revision is recorded in `tests/TEST_MATRIX.md`.

Not covered by anything above: Logix compile, AOI behavior (the emulator treats the project's alarm/HOA AOIs as no-ops), real scan timing and task watchdog, real I/O polarity and latency, power-loss behavior of retained data, and every FIELD item below.

## 5. Verification still required

### 5.1 STUDIO and HMI VERIFICATION REQUIRED

1. Import the L5X (offline) and run Verify on every routine. The repository tools are not the Logix compiler. **Update 2026-10-05: the engineer reported that the project opened and built from the current L5X. Warnings, if any, were not captured here.**
2. Structural download plan: `CAMPAIGN_HISTORY` array resize and the new UDT `SPG_BYPASS_CONTROL` are data-type/tag structure changes. Do them offline, expect the existing 30 history records **not** to be migrated (the new records 31 to 100 start empty), and plan for that in the HMI and reports.
3. Confirm online edits are not attempted on the changed datatypes.
4. Weintek bindings: bypass screen per the contract in `../docs/HMI_PLC_CONTRACT.md`; history screen for 100 records and the view index range 0 to 99; `OPERATION_MODE` display; `SIM_HMI_BYPASS_BAG_PB`.
5. Lock HMI route selections while any mode is active (the PLC requires Abort to recover a mid-campaign configuration change).
6. Confirm the HMI does not write any PLC-owned `BYPASS` member (everything except the nine input members and three setpoints).

### 5.2 FIELD VERIFICATION REQUIRED

1. **Hopper inlet valve during convey.** The SCH01 lineup proof requires `X01SCH02_ZSC.MI` and SCH02 requires `X01SCH06_ZSC.MI` (inlet valve closed). Bypass relaxes that proof only in phases 2 and 3. Whether the inlet valve may be open during pressure convey is a physical question. If not, same-hopper feed and convey is not viable and bypass needs a different design.
2. `X01SCH06_ZSC.MI` installed proof and polarity.
3. BGD01 load-cell communication fault gating `WEIGHTS_VALID`.
4. Hose route against the physical hose station for all four route codes, and whether hose switches will be installed.
5. Pump-off proof for wet CIP.
6. Bypass thresholds `Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP` (process engineering; the SIM values are not process values).
7. `HA_SP` airlock frequency; `SPG_BLP_XFR.TIMERS_PRE[11]` (no-weight-change timeout in seconds, defaults to 10 when zero, drives `TIMERS[9]`); blower, dust and pressure thresholds.
8. Airlock, valve and blower behavior with feed and convey on the same hopper, including hopper pressure and dust.
9. Safety functions are outside this work. No GuardLogix, E-stop or personnel-protection logic was changed; any bypass screen or start must pass the site's established validation process.

## 6. Preserved quirks (deliberately not changed)

- `ONS(CAMPAIGN_HIST_INC/DEC)` uses the HMI button tag as its storage bit; the index moves on button release and once at first download.
- Wet CIP has no confirmation bound to its own circuit selection; with no hose switches it relies on the campaign confirmation or, accidentally, the dry-CIP confirmation (finding W1). A mirrored wet confirmation is proposed, not built.
- Bypass feed command can lag an SPG state change by one scan (BYPASS_XFR scans before SPG).
- Inverted outputs (`VLV03`, `VLV05`, `VLV07` to `VLV12`) de-energize in SIM, which is their unpowered state.
- `Mode_Selected` left on keeps bypass mode granted (when idle) and blocks campaigns and CIP. The HMI should clear it.
- `Recovery_Required` persists until a later clean purge or a new Start.
- A configuration change mid-campaign forces a controlled purge and needs Abort.
- `X01SCH04` requires `BLENDER_XFR.ENABLED`, `X01SCH08` does not.
- `TRANS.6` and `TRANS.7` together resolve to high-pressure state 6.

## 7. Known defects

No software defect is known in this candidate. The limitations are the items in sections 5 and 6 and these design boundaries:

- Bypass has no stall detection (an empty bag just stops delivering; the operator presses End) and no BAG LOADED/EMPTY buttons. It records nothing about bags.
- No numeric bypass thresholds are supplied; Start is blocked until they are entered.
- A separate purge-only mode is deferred (existing dry CIP is the nearest function).

## 8. Recommended testing order

1. Studio import and Verify (offline). Fix compile findings first; report them back so the repository source can be corrected.
2. Offline structural changes and download to a bench or spare controller, SIM on, all physical outputs isolated.
3. SIM, campaign first: one route per hopper and destination (regression), then pause, resume, abort. Compare against the pre-bypass behavior you already know.
4. SIM, history: run more than 30 campaigns or use the SIM runner, confirm record 100 wraps and the view index.
5. SIM, bypass: each lane/destination, hold and resume, End, Pause/Resume, Abort in each phase, forced faults, Stop, power cycle.
6. SIM, exclusion: attempt campaign and CIP during bypass and bypass during each.
7. SIM, CIP regression (wet and dry, all circuits).
8. Dry field checks with no material: hose confirmation, valve lineup, blower/fan permissives, resolve the inlet-valve question (5.2 item 1) before any bypass with material.
9. Field: bypass at low feed with an operator at the hopper, then normal rates, then campaigns.
10. Record results in `tests/TEST_MATRIX.md` (every entry starts as Not Run).
