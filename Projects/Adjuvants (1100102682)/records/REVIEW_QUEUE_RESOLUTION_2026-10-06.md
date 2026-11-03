# Review queue resolution (2026-10-06)

This closes out, as far as can be done without the engineer or the field, the 16 review prompts in `../docs/KNOWN_ISSUES.md` that were written before the baseline work. Evidence is the ladder text (queries and `tests/test_adjuvants_review_queue.py`) and the offline scan emulator. The emulator interprets ladder text; it is not a controller, Studio or field test, so "verified" below means "verified offline". One PLC change was made after the review (R6, below); everything else is reporting.

Status words: **Resolved** (offline evidence settles it), **Resolved, field open** (code is fine, a physical fact is still needed), **Finding** (behavior worth a decision), **Out of scope here** (needs the Weintek project or the customer).

| # | Item | Status | Result |
|---|---|---|---|
| 1 | Flexible-route `BLENDER_XFR` | Resolved | SCH01 only, SCH02 only and both hoppers each run to BDR01 and BDR02 with one history record and correct totals (six-route regression, golden trace from the pre-bypass ladder). No remnants of the one-lane-per-campaign simplification or of the Grouped/Ping-Pong selector: no tag or rung names them. |
| 2 | `SPG_BLP_XFR` | Resolved, with Finding H1 | Four hopper-to-blender valve combinations, one blower owner, valve proof, blower start, airflow, convey, purge and hand-back all verified. **H1** below. |
| 3 | Hose switching and route validation | Resolved, field open | `Valves` r2 matches the hose-station table (VLV09 SCH01-BDR01, VLV08 SCH01-BDR02, VLV07 SCH02-BDR01, VLV10 SCH02-BDR02), each with the other three held de-energized. Hose-proof inputs are read only behind `HOSE_SWITCHES_INSTALLED` in the sequence logic. Classification table in section 2. |
| 4 | Dual-hopper next-hopper behavior | Resolved | Scheduler documented in `../docs/SEQUENCE_OF_OPERATIONS.md` (new section). SCH01 first; alternate hopper next; waits for an expected alternate; continues alone when the other has no work; opposite-hopper refill overlaps a convey when its bag is armed; same-hopper refill never overlaps. |
| 5 | Shared blower ownership | Resolved | One writer each for `X01BLP01_M.MO`/`.AR`, `X01FAN01_M.MO` and `SPG_BLP_XFR.Enabled`; `ACTIVE_CONVEY_HOPPER` is released only after purge hand-back (trace: owner stays set until `BLENDER_XFR` state 5 begins after SPG purge completes); never both lane calls together in any scenario run. |
| 6 | Source-to-hopper mapping | Resolved | `ACTIVE_REFILL_SOURCE` is a single value (1 BBU01, 2 BBU02, 3 BGD01), so BBU02 and BGD01 can never feed SCH02 together. `SCH01_REFILL` tests source 1 only; nothing else feeds SCH01. |
| 7 | Unavailable or removed signals | Resolved, field open | Section 2. All BBU door and bag-empty inputs are gated by `BBU_SWITCHES_INSTALLED` (= 0), so no sequence depends on them. Airlock proof inputs are still used; **F5** below. |
| 8 | `TIMERS_PRE[9]` | Resolved | `TIMERS_PRE[9]` is read only as the valve open/close alarm seconds by the device rungs. The no-weight timer is `TIMERS[9]` with its preset taken from `TIMERS_PRE[11]` (default 10 s). Same index number, different arrays; no collision. |
| 9 | No-weight timing | Resolved | `SPG_BLP_XFR` r29, 37, 39 (`TIMERS[9]`, `SP[11..13]`, `TIMERS_PRE[11]`). |
| 10 | Solimar pulses | Resolved | `X01SCH04` (SCH01) and `X01SCH08` (SCH02) pulse 2 s on / 8 s off (their `On_Time_SP`, `Off_Time_SP`) only during their own lane's convey in SPG state 4; the other pad stays off. |
| 11 | Campaign accounting | Resolved | Documented in `../docs/SEQUENCE_OF_OPERATIONS.md` (new section). |
| 12 | Direct dump / bypass | Resolved, dormant | Implemented and offline-verified, but not approved for use (see `../docs/CURRENT_DECISIONS.md`). |
| 13 | Stop, Pause, Abort | Resolved, with decision D1 | Exact implemented behavior documented in `../docs/SEQUENCE_OF_OPERATIONS.md`. **D1** below. |
| 14 | HMI route prompts | Out of scope here | Needs the Weintek project. PLC side exposes `CONVEY_CONFIG`, `CONFIG_VALID`, `HOSE_LINEUP_CONFIRMED(_CONFIG)` per `HMI_PLC_CONTRACT`. |
| 15 | CIP regression | Resolved, W1 still open | Section 3. |
| 16 | Dead or obsolete UDT members | Resolved (report only) | `UDT_MEMBER_USAGE_2026-10-06.md`. Nothing removed; HMI search is a prerequisite. |

## 1. Findings that need an engineering decision (nothing was changed)

**H1. The programmed high-pressure recovery state (SPG state 6) is not reached by a high-high pressure alarm.** State 6 (airlock off, blower on, wait for pressure to fall, resume convey) is entered by `TRANS.7` after `X01BLP01_PT.HIHIALM.A` has been true for `TIMERS_PRE[4]` (3 s). But `SPG_BLP_XFR` r22 builds the call-valid timer `TIMERS[0]` with `XIO(aa_high_pressure_alm)`, and r6 sends state 4 to purge (`TRANS.6`) whenever `TIMERS[0].DN` drops. The alarm therefore ends the convey within a scan, 3 s before state 6 could start. Measured offline: 4 to 5 (purge) to 1 to 0, then, after the alarm is cleared and reset, the campaign restarts the convey and finishes with the correct total (199.5 over two conveys on a one-bag route). So the machine recovers safely, by purge and restart rather than by the in-place recovery. Decide whether that is acceptable. If the in-place recovery is wanted, the minimal change is to stop `XIO(aa_high_pressure_alm)` from dropping `TIMERS[0]` while the sequence is in states 4 or 6; that needs thought about what the alarm should do in other states. Characterized by `test_item2_finding_H1_hihi_pressure_goes_to_purge_not_to_state_6`.

**D1. Stop is a hard reset that abandons the campaign without a history record.** Pressing `SPG_BLP_XFR.Stop_PB` during refill or convey sets the sequence to idle in one scan: `ENABLED` and `CAMPAIGN_ACTIVE` off, convey stops with no purge, the active BBU bag flag is cleared, and no `CAMPAIGN_HISTORY` record is written (`CAMPAIGN_INDEX` unchanged). The hopper weight and campaign totals stay on display until the next Start clears them. Material may remain in the hopper and line. Abort is the path that purges and records an unsuccessful campaign. If Stop should also write an aborted record, or be hidden or guarded on the HMI, that is a decision. Characterized by `test_item13_stop_is_a_hard_reset_with_no_purge_and_no_history`.

## 2. Signals the logic depends on

| Signal | Used by the sequence? | Classification |
|---|---|---|
| BBU door switches (`X01BBU0n_ZS_ZSC`) | Only behind `BBU_SWITCHES_INSTALLED` | Not installed, not depended on |
| BBU bag-empty relays (`X01BBU0n_AA_YC`) | Only behind `BBU_SWITCHES_INSTALLED` | Replaced by the HMI BAG EMPTY button |
| Hose-proof switches (`X01VLV07..10_ZS_ZSC`) | Only in the `HOSE_SWITCHES_INSTALLED` branch of `UTILITY` r7 to r10 | Replaced by operator confirmation |
| Valve open/closed feedback (`ZSO`/`ZSC`) | Lineup proof in `Valves`, device alarms | Installed devices; field proof still listed (F2) |
| BBU airlock run proof (`X01ALK01_MCY.MI`, `X01ALK02_MCY.MI`, inputs `Local:4:I.Pt02`/`Pt03`) | **Yes**: command-versus-feedback alarm (`X01ALK01/02` r9), the stall timer (`BLENDER_XFR` r44, r48), the inlet valve follow (`X01SCH01` r4, `X01SCH05` r4) and BGD interlock | See F5 |
| Scale-hopper airlock VFD run feedback (`X01ALK03/04_VFD.MCY.MI`) | Device alarms and HMI state | From the PowerFlex; verify in the field |

**F5 (FIELD): confirm the BBU airlock proof inputs are wired.** The commissioning notes say proof on "some airlocks" was reported unavailable. If `Local:4:I.Pt02`/`Pt03` are not wired: the airlock mismatch alarm will nuisance-trip, the BBU no-flow (stall) detection never starts, and the inlet-valve follow term never closes. No code change is made without knowing which inputs exist.

## 3. CIP regression detail (item 15)

Verified in the emulator for wet CIP circuits SCH01, SCH02, BDR01 line, BDR02 line and All Circuits, and dry CIP SCH01, BDR01 line and All Circuits:

- Route valves are proven (`CIRCUIT_VALVES_OK`) in state 2, before the water-on acknowledgment in state 3.
- A drain valve never moves in states 3 or 4; each opens only in state 5, only after `WATER_OFF_OK`, and only for its own circuit (BFV01 for SCH01 and BDR01, BFV03 for SCH02 and BDR02, both for All Circuits).
- The drain timer (`CIP_MODE.TIMERS[2]`, `SPG_CIP` r15) runs only while `DRAIN_VALVES_OPEN_OK` (open feedback) and `WATER_OFF_OK` are true, and completion (r17) needs `DRAIN_VALVES_CLOSED_OK`; a drain that does not open or close in time raises CIP fault code 2 or 3. In the emulator both drains are closed (command and feedback) in states 6 and 0.
- All Circuits is the literal union (both drains open together).
- State 6 Complete acknowledgment returns the sequence to idle (state 0).
- Dry CIP never energizes a drain or either blender vessel route valve in any circuit.
- Still open: **W1** (wet blender-line circuits have no confirmation of their own; the test has to press the dry confirmation first). Needs the design decision described in `PRE_TEST_REVIEW_2026-10-05.md` section 5.

## 4. What is not covered

SPG state 6 (see H1), real hose-station behavior, real I/O, HMI, Studio runtime and every field item. The numbers quoted (timings, weights) are emulator values with the SIM baseline setpoints.

## 5. Change made: R6, Start blocked while a selected airlock's auto speed is 0

| Field | Content |
|---|---|
| Routine / location | `MainProgram/BLENDER_XFR` r3 (`SEQUENCE_SETPOINTS_VALID`) |
| Current behavior (before) | After a download `X01ALK03_VFD.CMD_SPD.HA_SP` and `X01ALK04_VFD.CMD_SPD.HA_SP` are 0. In Auto the airlock command equals `HA_SP` (`X01ALK03` r11), so a campaign started, filled the hopper and then could not convey, ending in recovery required with no hint |
| Required behavior | Start is blocked until the auto speed of each selected hopper's airlock is entered, the same convention as R5 (required setpoints at 0 block Start) |
| Minimal modification | Two OR-branches appended to r3: `[XIO(SCH01_SELECTED) ,GT(X01ALK03_VFD.CMD_SPD.HA_SP,0.0) ]` and the SCH02/ALK04 equivalent. `tools/adjuvants_changes/phase6_ha_sp_start_permissive.py` |
| Affected tags | `SEQUENCE_SETPOINTS_VALID`, `CONFIG_VALID` (read only by the Start permissive, `BLENDER_XFR` r4) |
| Side effects / scan | R6 itself does nothing mid-campaign (only Start reads the term). Separately, and as before R6, setting a selected hopper's airlock to 0 Hz during a convey stops the convey and the campaign pauses in recovery required. Bypass (dormant) is not changed. After a download the HMI must show airlock speed entry before Start can be used |
| Validation | Static test (`test_R6_setpoints_valid_requires_selected_airlock_auto_speed`), emulation tests for SCH01 only, SCH02 only, both, and mid-campaign change, procedure row B9; full suite re-run; Studio verify still required |
