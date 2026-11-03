# Pre-test review (2026-10-05)

Purpose: compare the merged baseline release candidate (`main` at `4d05c63`, L5X SHA-256 `d4ae6124…dd3e`) with the project goals, hunt for blockers before HMI testing, and point to the explicit test routine. No PLC logic was changed in this review. Evidence is static reading of the ladder, repository queries, and offline scan emulation. None of it is controller, Studio-runtime or field evidence.

Status of the build: the engineer reported on 2026-10-05 that the project opened and built from the current L5X. Warnings, if any, were not captured.

## 1. Goals versus current state

| Goal | State | Evidence |
|---|---|---|
| Baseline, not a redesign; legacy tags kept; no broad refactor | Met. 91 existing rungs changed (including rungs shifted by the `MainRoutine` insert), 70 added, none removed; no tag deleted | Rung diff against `a2185c1` |
| Phase 1 confirmed defects repaired | Met (R1 to R5) | `BASELINE_CHECKPOINT_2026-09-30.md`, guard tests |
| History 30 to 100 | Met in source; download will not migrate old records | `HistoryDepth` tests, procedure C1, C2 |
| Bypass: `SPG_BLP_XFR` is the single blower/convey owner | Met. One writer each for blower, fan, route valves, `SPG` states and `Enabled`; refill tags keep one OTE | Static proofs; duplicate-OTE scan against the original source shows no new multi-writer OTE |
| Bypass: existing lanes only, BGD excluded | Met; sources other than 1 or 2 and destinations other than 1 or 2 give no route | Procedure D2 |
| Bypass: no counted accounting or history | Met. No bypass rung writes any accounting or history tag; accounting is unchanged across four routes and across chained bypass, campaign, bypass, campaign runs | Static proofs, procedure D4.5, chain probe |
| Bypass: mutually exclusive with campaign and CIP | Met in both directions, including vessel-open and the SIM session | Procedure E1 to E4 |
| Feed and convey on the same hopper only in bypass | Met in logic. Whether the hardware allows it is a field question (section 3, item 1) | Normal regression shows no same-hopper refill during convey |
| HMI-driven SIM; operator drives the real sequence; no state forced | Met. SIM only changes field feedback; SIM routines write no sequence state | Static test, procedure section 2 |
| Normal campaign unchanged | Met offline: six routes match a golden trace recorded from the pre-bypass ladder | `NormalCampaignRegression` |
| CIP regression and exclusion | Met offline for dry and wet circuits. Finding W1 (wet line circuits borrow the dry confirmation) is still open | Procedure F1 to F4 |
| Explicit HMI test routine | Done: `tests/HMI_TEST_PROCEDURE.md`, about 70 rows, replayed on the emulator | `tests/test_adjuvants_hmi_procedure.py` |
| Honest labeling of what is tested | Maintained; every doc says offline emulation is not a controller test | |

## 2. What was looked for and not found

Searched this review, with the result:

- **Stale pushbuttons that fire later.** Every `BYPASS` pushbutton is consumed or discarded in the same scan (`BYPASS_XFR` r62). Campaign Start/Abort/Accept are also cleared every scan. Pressing campaign buttons during bypass, and bypass buttons out of phase, leaves nothing queued (D2, D18).
- **Stuck pause after Stop or power cycle.** `SPG_BLP_XFR.Paused` is cleared when bypass is idle (r32), so Pause then Stop then restart works (probe and D14).
- **Cross-mode leftovers.** Bypass, campaign, bypass, campaign in one session: accounting correct, no stuck flags, no ownership overlap.
- **New duplicate writers.** None. The new multiple-MOVE targets are the intended state words (`Phase`, `Wait_Reason`, `Fault_Reason`, `OPERATION_MODE`, `Route_Config`) and the SIM bag-mass reload.
- **Timer collisions.** `SPG_BLP_XFR.TIMERS[9]` is the no-weight timer (preset from `TIMERS_PRE[11]`, default 10 s); `TIMERS_PRE[9]` is the valve-alarm seconds read by the device rungs. Different things sharing an index number; no conflict. Known-issue items 8 and 9 are resolved by this reading.
- **Array bounds.** History indices are range-checked; the new view index clamp covers -128 to 127.

## 3. Blockers and traps, ranked

### Could change the outcome of the project

1. **Hopper inlet valve open during same-hopper convey (FIELD).** The normal lineup proof needs the BBU inlet valve closed (`X01SCH02_ZSC`, `X01SCH06_ZSC`). Bypass ignores that proof in phases 2 to 4 and 8, because feed opens the valve. SIM will happily pass. Someone who knows the physical hopper must say whether the inlet valve can be open under pressure convey. If not, same-hopper bypass needs a different design, not a tweak.
2. **Wet CIP hose confirmation (W1, DESIGN).** There is no wet-CIP confirmation. A wet blender-line circuit is only available if a campaign confirmation or the dry-CIP all-circuits confirmation happens to be current. The tester sees `CIP_MODE.Available` = 0 with no message. Procedure F4 documents the workaround. Decision needed (section 5).

### Will trip a tester but are known and explained

3. **(Fixed 2026-10-06 by R6, campaign only.) Airlock speed `HA_SP` is 0 after a download and the baseline loader does not set it.** At 0 Hz nothing conveys. Bypass shows normal feeding and no fault (the no-weight monitor stands down while feeding) and the hopper just fills to the bag mass. In the emulator a campaign convey does not complete and the campaign ends up in recovery required (campaign wait reason 10). Procedure A3 sets it. (Pre-existing behavior.)
4. **Devices must be in Auto.** In Manual the commands do nothing and nothing says so (A4). (Pre-existing.)
5. **`BYPASS.Mode_Selected` left on silently blocks campaigns, CIP and ending the SIM session.** No message appears on the campaign or CIP screens. `OPERATION_MODE` = 2 is the only clue; show it as a banner on every operating screen. When a campaign finishes with `Mode_Selected` still on, bypass mode is granted automatically.
6. **While the mode is granted, the campaign screen shows the bypass route.** `CONVEY_CONFIG` and `BDR01/02_SELECTED` follow `Route_Config` from selection (even at idle) and return when the mode is released. Entering bypass mode therefore drops the campaign hose confirmation.
7. **`SIM_LOAD_BASELINE_PB` rewrites the bypass thresholds with SIM values (2.0, 300.0, 120.0).** Do not press it after entering real values.
8. **Program to Run, download or power cycle:** `SIM_ENABLED` clears and bypass returns to idle with `Recovery_Required` set if it was running. By design.
9. **Bypass has no stall detection.** With an empty bag it keeps requesting feed until End. Known limit; operator watches weight.
10. **The new `BYPASS` thresholds are zero until entered** (Start is blocked with `Wait_Reason` 2). `WEIGHT_STABILITY_TIME_SP` is shared with the campaign and must also be nonzero.

### Studio/HMI side, not checkable here

11. Weintek objects for the bypass screen do not exist yet in this repository; use Studio Controller Tags for any row without an HMI object and record which rows needed that (procedure G4).
12. Structural download (history array resize, new UDT) is an offline change; old history records beyond what the download preserves are not migrated.
13. Confirm the HMI never writes a PLC-owned `BYPASS` member. Only `Mode_Selected`, `Source_Hopper`, `Destination`, the three setpoints, and the six pushbuttons are inputs.

## 4. Documentation corrections made in this review

- `BYPASS_DESIGN` as-built table and the release candidate document said route and destination followed bypass "while `BYPASS.Active`". The source gates on `BYPASS.Mode_Granted`. The docs now match the source.
- `HMI_PLC_CONTRACT`: `Wait_Reason` wording aligned to the PLC comment in `BYPASS_XFR` r46; added the `CONVEY_CONFIG` banner rule.
- Release candidate, known issues and test matrix record the engineer's build report.

## 5. Decision requested: W1 wet CIP confirmation (change plan, not applied)

| Field | Content |
|---|---|
| Routine / location | `MainProgram/UTILITY` r7 to r10 (hose OK bits), `SPG_CIP` wet circuit availability; new rungs near the dry confirmation rungs |
| Current behavior | Wet line circuits have no confirmation of their own; availability depends on the campaign confirmation or the dry-CIP all-circuits confirmation |
| Required behavior | A wet circuit selection is confirmed by the operator the same way as dry CIP, and a selection change invalidates it |
| Minimal modification (recommended) | Mirror the dry pattern: four tags (`CIP_WET_HOSE_CONFIRM_PB`, `CIP_WET_HOSE_CONFIRMED`, `CIP_WET_HOSE_SELECTION`, `CIP_WET_HOSE_CONFIRMED_CONFIG`), a snapshot rung, a confirm rung and an invalidate rung, plus one extra OR branch in each of the two wet-relevant hose OK rungs (r7, r10). One HMI button |
| Alternative | Leave as is and relabel the dry confirmation on the HMI as the shared "CIP hose confirmation" |
| Affected tags | the four new tags; `HOSE_SCH01_AT_BDR01_OK`, `HOSE_SCH02_AT_BDR02_OK` |
| Side effects | New controller tags need an offline/Studio import; HMI button; wet CIP operator procedure changes |
| Validation | Extend the CIP emulation tests; procedure F4 changes to use the new button; Studio verify |

Nothing else found in this review needs a PLC change before testing. If you want W1 done first I will implement it with the same scripted, guarded, regenerated-exports process used before and re-run every suite.
