# Adjuvants HMI Test Procedure (SIM), 2026-10-05

Scope: functional check of the baseline release candidate from the HMI with the PLC in SIM. This is a SIM test. Nothing here proves field I/O, wiring, polarity or real process behavior.

How this was prepared: every step and expectation below was replayed on the offline scan emulator (`tests/test_adjuvants_hmi_procedure.py`, 35 tests, all passing). That checks that the written expectations agree with the ladder text. It does not mean the controller or HMI will match; if reality differs from a row, that difference is a finding. Times below are from the emulator and are approximate; real timing should be close because the SIM plant runs on real timers, but do not fail a row for being 30 percent slower.

## 0. Conventions

- **Write** = enter a value (HMI numeric entry, or Studio Controller Tags if the HMI has no object for that tag yet).
- **Press** = momentary button. The PLC clears every `BYPASS` and campaign pushbutton on the next scan, so a press that is not accepted does nothing later. If a button stays lit after a press, record it.
- **Read** = observe the tag on the HMI or in Studio.
- Fault injection bits for `SIM_PLANT.Forced_Faults` (DINT bitmask): dust fan 4, dust filter high 8, high pressure 16, pressure zero 32, blower feedback 64, no weight change SCH01 512, SCH02 1024. Write 0 to clear.
- Campaign BLENDER_XFR `STATES` bits: 0 idle, 1 refill / wait for hopper, 2 acquire convey resource, 3 convey SCH01, 4 convey SCH02, 5 post-convey release, 6 history commit.
- `SPG_BLP_XFR.STATES` bits: 0 idle, 1 ready, 2 valve positioning, 3 blower and airflow start, 4 convey, 5 purge, 6 high-pressure recovery.
- `BYPASS.Phase`: 0 idle, 1 establish downstream, 2 run, 3 End clear, 4 purge, 6 paused, 7 recovery required, 8 abort purge.
- `BYPASS.Wait_Reason`: 1 mode not granted (system busy), 2 setpoints invalid, 3 route not confirmed, 4 system fault or alarm (not ready), 5 establishing downstream, 6 feeding, 7 feed held (hopper high), 8 feed waiting (downstream air or dust), 9 End clearing hopper, 10 End purge, 11 paused, 12 recovery required, 13 abort purge, 14 complete, 15 ready.
- `BYPASS.Fault_Reason`: 1 SPG fault, 2 Stop or sequence reset, 3 line-clear timeout, 4 abort with no valid route.
- Stop the run at the first unexpected result, record it with the capture list in section 9, and send it back. Do not continue past a failed row in the same part; the later rows depend on it.

Pass/fail: tick the box when the expectation is met, write what you saw when it is not.

## 1. Pre-flight (P)

| ID | Do | Expect | Pass |
|---|---|---|---|
| P1 | Confirm the controller is isolated (field power off, or output modules disconnected) | Required before SIM is enabled. SIM suppresses output writes, but do not rely on that for the first run | [ ] |
| P2 | Read `HOSE_SWITCHES_INSTALLED`, `BBU_SWITCHES_INSTALLED` | Both 0 for this installation | [ ] |
| P3 | Controller in Run. Note any Studio verify warnings from your build | Zero errors (you reported the build succeeded). Send me any warnings | [ ] |
| P4 | Remember: every Program to Run change and every download clears `SIM_ENABLED` and resets bypass to idle | After one, redo section 2 | [ ] |

## 2. SIM session (A)

| ID | Do | Expect | Pass |
|---|---|---|---|
| A1 | Write `SIM_ENABLED` = 1, `SIM_TEST.Engineer_Permit` = 1 | Read `SIM_BASELINE_LOAD_OK` = 1, `SIM_HMI_PREP_OK` = 1 | [ ] |
| A2 | Press `SIM_LOAD_BASELINE_PB` | `BLENDER_XFR.BBU_STALL_BAND_SP` 1.0, `BBU_STALL_TIME_SP` 5.0, `WEIGHT_STABILITY_TIME_SP` 2.0. `BYPASS.Line_Clear_Weight_SP` 2.0, `High_Resume_Weight_SP` 300.0, `Line_Clear_Timeout_SP` 120.0 (SIM values, not process values) | [ ] |
| A3 | Write `X01ALK03_VFD.CMD_SPD.HA_SP` = 30 and `X01ALK04_VFD.CMD_SPD.HA_SP` = 30 | The baseline does not set these. Since R6 a campaign cannot Start while a selected hopper's airlock auto speed is 0 (`CONFIG_VALID` stays 0, see B9). **Bypass (dormant) has no such check: at 0 Hz it keeps feeding and nothing moves, with no fault** | [ ] |
| A4 | Put every device in Auto (HOA faceplates, or write engineering tag `all_to_auto` = 1 for a moment then 0). Press `SPG_BLP_XFR.Alarm_Reset_PB` | No active alarms | [ ] |
| A5 | Press `SIM_HMI_PREP_PB` | `SIM_HMI_ACTIVE` = 1, `SIM_PLANT.Active` = 1, `SIM_ACTIVE_CASE.BBU01_Bag_Mass` and `BBU02_Bag_Mass` = 200. `BLENDER_XFR.STATES` bit 0 only, `SPG_BLP_XFR.STATES` bit 0 only, `OPERATION_MODE` = 0, both hopper weights 0 | [ ] |
| A6 | Check all 48 physical outputs (`Local:6:O`, `Local:7:O`, `Local:8:O`, points 0 to 15) | All 0 for the rest of this procedure while `SIM_ENABLED` = 1. Re-check after each part | [ ] |

## 3. Normal campaign regression (B)

These must behave exactly as before the bypass work. Start each from idle.

| ID | Do | Expect | Pass |
|---|---|---|---|
| B1a | Write `BLENDER_XFR.BLENDER_CONFIG` = 1, `SCH01_SELECTED` = 1, `SCH02_SELECTED` = 0, `BBU_BAGS_REQUESTED` = 1 | `CONVEY_CONFIG` = 1. `CONFIG_VALID` = 0 (hose confirmation required) | [ ] |
| B1b | Press `HOSE_LINEUP_CONFIRM_PB`, then `SPG_BLP_XFR.Start_PB` | `HOSE_LINEUP_CONFIRMED` = 1, `CONFIG_VALID` = 1, `ENABLED` = 1, `STATES` bit 1 | [ ] |
| B1c | When BAG LOADED is expected, press `BLENDER_XFR.BBU01_BAG_LOADED_PB` | `BBU01_BAG_ACTIVE` = 1, refill runs, hopper fills toward 200 (about 20 s) | [ ] |
| B1d | When the SIM bag is empty (`SIM_PLANT.BBU01_Mass_Remaining` = 0, hopper stops filling), press `BBU1_Bag_Empty` | `BBU_BAGS_COMPLETED` = 1 once | [ ] |
| B1e | Watch the convey | BLENDER bit 2, then bit 3. SPG goes 1, 2, 3, 4, 5, 1 (valves, blower, convey about 27 s, purge about 5 s). VLV09 and VLV11 on, SCH01 airlock on | [ ] |
| B1f | Wait for completion (about 66 s from Start) | `ENABLED` = 0, `STATES` bit 0. `CAMPAIGN_WEIGHT` about 199.5, `SCH01_CONVEY_COUNT` = 1, `CAMPAIGN_INDEX` +1, `CAMPAIGN_HISTORY[n].COMPLETED_SUCCESSFULLY` = 1 | [ ] |
| B2 | Repeat with `BLENDER_CONFIG` = 2, SCH02 only, BBU02 buttons (`BBU02_BAG_LOADED_PB`, `BBU2_Bag_Empty`) | `CONVEY_CONFIG` = 5, `SCH02_CONVEY_COUNT` = 1, weight about 199.5, BLENDER bit 4 during convey | [ ] |
| B3 | `BLENDER_CONFIG` = 2, SCH01 and SCH02 selected, `BBU_BAGS_REQUESTED` = 2, confirm, Start, load and empty both BBUs as prompted | `CONVEY_CONFIG` = 6. SCH01 conveys first, then SCH02 (about 127 s total). Never both lanes at once. Weight about 399, 2 bags, 1 convey each | [ ] |
| B4 | Start B1 again. Press `SPG_BLP_XFR.Pause_PB` during refill, then again during convey (in separate runs). Wait 10 s, press `Resume_PB` | Paused: `CAMPAIGN_PAUSED` = 1, SPG bit 0, blower, fan, airlock and refill off. After Resume the route is requalified, the campaign finishes with weight about 199.5 and exactly 1 convey | [ ] |
| B5 | Start B1, wait for convey, press `Abort_PB`, then `Accept_PB` | Purge, campaign ends, history record has `COMPLETED_SUCCESSFULLY` = 0, `ABORT_REASON` = 1, partial weight (about 60 when aborted 8 s into convey) | [ ] |
| B6 | Immediately after B5 press `BBU1_Bag_Empty` | `BBU_BAGS_COMPLETED` does not change; `BBU01_BAG_ACTIVE` = 0 | [ ] |
| B7 | Select a route but do not press hose confirm. Press Start | Nothing starts; `ENABLED` stays 0 | [ ] |
| B8 | Write `BBU_STALL_TIME_SP` = 0 and confirm the hose | `CONFIG_VALID` = 0. Restore 5.0 | [ ] |
| B9 | Write `X01ALK03_VFD.CMD_SPD.HA_SP` = 0, select SCH01 only, confirm the hose, press Start | `HOSE_LINEUP_CONFIRMED` = 1 but `CONFIG_VALID` = 0 and Start does nothing. Only the airlock of a selected hopper matters (SCH01 uses ALK03, SCH02 uses ALK04). Restore 30 and `CONFIG_VALID` becomes 1 | [ ] |

## 4. History (C)

| ID | Do | Expect | Pass |
|---|---|---|---|
| C1 | Write `CAMPAIGN_HIST_VIEW_INDX` = -1, then 100, then 127. Then 99 | The first three each become 0; 99 stays 99. (Valid range is 0 to 99.) | [ ] |
| C2 | With the controller idle, engineering-write `BLENDER_XFR.CAMPAIGN_INDEX` = 99, then run B1 | Record is stored at index 99 and `CAMPAIGN_INDEX` becomes 0. Reads of record 99 on the history screen work | [ ] |
| C3 | Step `CAMPAIGN_HIST_INC` / `DEC` on the HMI | Index moves one per press, on release. Existing HMI behavior, unchanged | [ ] |

Reminder: after a download the first 30 records keep old values only if the project was downloaded with values; records 30 to 99 start empty.

## 5. Direct Discharge Bypass (D)

**DEFERRED while the customer has not approved bypass (2026-10-06). Skip sections 5 and 6 until it does; the rows stay valid.** Section 6 rows E1, E2, E2b and E4 involve bypass mode; E3 is also a bypass row. Run sections 1 to 4, 7 and 8 in the meantime. The closing check G2 still needs `BYPASS.Mode_Selected` = 0, which it is by default.

HMI controls (all in `BYPASS`): `Mode_Selected`, `Source_Hopper`, `Destination`, `Hose_Confirm_PB`, `Start_PB`, `End_PB`, `Pause_PB`, `Resume_PB`, `Abort_PB`, and the three setpoints. Stop uses `SPG_BLP_XFR.Stop_PB`. Everything else is read only.

### 5.1 Mode and permissives

| ID | Do | Expect | Pass |
|---|---|---|---|
| D1 | Write `BYPASS.Mode_Selected` = 1 | `Mode_Granted` = 1 within a scan, `OPERATION_MODE` = 2, `Ready` = 0, `Wait_Reason` = 3 (route not confirmed), `Setpoints_Valid` = 1 | [ ] |
| D2 | With no route chosen press `Start_PB`. Then try (Source, Destination) = (3,1), (1,3), (0,0) and press `Hose_Confirm_PB` each time | Phase stays 0. `Route_Config` = 0, `Hose_Confirmed` = 0, `Ready` = 0. Bypass supports only hopper 1 or 2 and destination 1 or 2 | [ ] |
| D3 | Write one setpoint at a time to 0 (`Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP`), choose a valid route and confirm | `Setpoints_Valid` = 0, `Ready` = 0, `Wait_Reason` = 2, Start does nothing. Restore the baseline values | [ ] |

### 5.2 Each route, start to End (repeat for the four rows)

| Run | Source | Destination | `Route_Config` | Valves energized (plus VLV03/05 lane valve) | Refill tag | Lane |
|---|---|---|---|---|---|---|
| D4a | 1 (BBU01/SCH01) | 1 (BDR01) | 1 | VLV03, VLV09, VLV11 | `BLENDER_XFR.SCH01_REFILL` | `CONVEY_LANE1_CALL` |
| D4b | 2 (BBU02/SCH02) | 1 (BDR01) | 2 | VLV05, VLV07, VLV11 | `SCH02_REFILL` | `CONVEY_LANE2_CALL` |
| D4c | 1 | 2 (BDR02) | 4 | VLV03, VLV08, VLV12 | `SCH01_REFILL` | `CONVEY_LANE1_CALL` |
| D4d | 2 | 2 | 5 | VLV05, VLV10, VLV12 | `SCH02_REFILL` | `CONVEY_LANE2_CALL` |

All other route valves (VLV07 to VLV12 not listed) must be de-energized, and the other lane call must be 0.

Record `BLENDER_XFR.CAMPAIGN_INDEX`, `BBU_BAGS_COMPLETED`, `SCH01_CONVEY_COUNT`, `SCH02_CONVEY_COUNT`, `CAMPAIGN_WEIGHT` before you start.

| ID | Do | Expect | Pass |
|---|---|---|---|
| D4.1 | Write Mode_Selected, Source, Destination; press `Hose_Confirm_PB` | `Route_Config` per table, `Hose_Confirmed` = 1, `Route_Valid` = 1, `Ready` = 1, `Wait_Reason` = 15. `CONVEY_CONFIG` shows the same code (bypass owns it while the mode is granted) | [ ] |
| D4.2 | Change `Destination` to the other value, then back | `Hose_Confirmed` drops to 0 on the first change and stays 0 when you change back; `Ready` = 0. Press `Hose_Confirm_PB` again to recover | [ ] |
| D4.3 | Press `Start_PB` | Phase 1, `Wait_Reason` 5, `Feed_Cmd` = 0. SPG steps 1, 2, 3, 4. **No refill command before SPG bit 4** | [ ] |
| D4.4 | Wait (about 7 s to phase 2 with baseline timers) | Phase 2, `Wait_Reason` 6, `Feed_Cmd` = 1, `Downstream_Air_Established` = 1, refill tag = 1, valves per table, blower, fan, dust fan and lane airlock running, `OPERATION_MODE` = 2 | [ ] |
| D4.5 | Run 60 s | `BLENDER_XFR.STATES` stays bit 0; all the accounting tags you recorded are unchanged; no campaign history written | [ ] |
| D4.6 | Press `End_PB` | Phase 3 immediately, `Feed_Cmd` = 0 in the same scan, refill off, convey continues, `Wait_Reason` 9 | [ ] |
| D4.7 | Wait (about 5 s clear, 5 s purge) | Phase 4 (`Wait_Reason` 10, SPG bit 5), then phase 0. `Complete` = 1, `Purge_Complete` = 1, `Recovery_Required` = 0, `Hose_Confirmed` = 0, `Wait_Reason` 14. All equipment off. Accounting tags unchanged | [ ] |
| D4.8 | Check the 48 outputs | All 0 | [ ] |

### 5.3 Hold, Pause, Abort, faults

| ID | Do | Expect | Pass |
|---|---|---|---|
| D5 | Write `SIM_PLANT.Hopper_High_SP` = 100, `BYPASS.High_Resume_Weight_SP` = 60, `SIM_ACTIVE_CASE.BBU01_Bag_Mass` = 1000 before pressing Start, then run route D4a | After about 45 s: `High_Level_Feed_Hold` = 1, `Wait_Reason` 7, `Feed_Cmd` = 0, refill off, **convey keeps running** (SPG bit 4, airlock and blower on). About 5 s later weight is below 60: hold clears, `Feed_Cmd` = 1, `Hold_Count` >= 1 | [ ] |
| D6 | In phase 2 press `Pause_PB`, wait 10 s, press `Resume_PB` | Phase 6, `Wait_Reason` 11, SPG bit 0, `OP_PAUSED` = 1, blower, fan, airlocks, refill and feed all off, stays paused indefinitely. After Resume: phase 1 (no feed yet), then phase 2 and feed again | [ ] |
| D7 | Press `End_PB`, then `Pause_PB` during phase 3 (use a 1000 lb bag so the clear takes a while) and again in a second run during phase 4. Then `Resume_PB` | Phase 6. After Resume the End finishes: phase 0 with `Complete` = 1 and `Purge_Complete` = 1 | [ ] |
| D8a | Press `Abort_PB` from phase 2 | Phase 8, `Wait_Reason` 13, feed never restarts, exactly one purge (SPG bit 5 once, about 5 s), then phase 0. `Complete` = 0, `Purge_Complete` = 1, `Recovery_Required` = 0, `Fault_Reason` = 0 | [ ] |
| D8b | Same from phase 6 (paused) | Same as D8a | [ ] |
| D8c | Same during phase 1 (press Abort right after Start) | Same as D8a | [ ] |
| D8d | Same during phase 3: write `BLENDER_XFR.WEIGHT_STABILITY_TIME_SP` = 100 first so the clear cannot finish, press End, then Abort. Restore 2.0 afterwards | Same as D8a | [ ] |
| D9 | Press `Abort_PB` during phase 4 (purge) | Ignored: phase stays 4, the End completes normally (`Complete` = 1) | [ ] |
| D10 | In phase 2 write `Forced_Faults` = 64 (blower feedback). Repeat with 4 (dust fan) and 32 (pressure zero) | Within about 40 s: phase 7, `Wait_Reason` 12, `Fault_Reason` = 1, `Recovery_Required` = 1, feed and blower off. Press `Resume_PB` with the fault still present: no feed. Write `Forced_Faults` = 0, press `SPG_BLP_XFR.Alarm_Reset_PB`, press `Resume_PB` if still in phase 7: phase 1 then 2, `Fault_Reason` = 0, `Recovery_Required` = 0 | [ ] |
| D11 | In phase 2 write `Forced_Faults` = 8 (dust filter high), then separately 16 (high pressure) | Feed stops within 30 s, **phase stays 2**. Write 0 and press `Alarm_Reset_PB` (these alarms latch until reset): feed resumes with no Resume press | [ ] |
| D12 | With feed running write `Forced_Faults` = 512 (no weight change SCH01): nothing happens for 20 s (feed and convey can legitimately hold weight level). Clear it. Then use D5 to reach a hold (feed off) and write 512 again | Second case: phase 7, `Fault_Reason` = 1 after the 10 s no-weight timer (`SPG_BLP_XFR.TIMERS_PRE[11]`) | [ ] |
| D13 | Write `BYPASS.Line_Clear_Timeout_SP` = 6 and `WEIGHT_STABILITY_TIME_SP` = 100, run D4a, press End | After about 6 s: phase 7, `Fault_Reason` = 3, `Recovery_Required` = 1, feed off. Restore 120 and 2.0, press Resume, then End: completes with `Complete` = 1, `Recovery_Required` = 0, `Fault_Reason` = 0 | [ ] |
| D14 | In phase 2 press `SPG_BLP_XFR.Stop_PB` | Immediately phase 0, equipment off, `Recovery_Required` = 1, `Fault_Reason` = 2, `Hose_Confirmed` = 0, `Ready` = 0. Does not restart by itself. Confirm the hose and Start: runs normally and clears `Recovery_Required` | [ ] |
| D15 | In phase 2 switch the controller Program, then Run (this also clears SIM) | Phase 0, `Recovery_Required` = 1, nothing running, `SIM_ENABLED` = 0. Redo section 2 before continuing | [ ] |
| D16 | Run D4a with a 60 lb bag; when `SIM_PLANT.BBU01_Mass_Remaining` hits 0 press `SIM_HMI_BYPASS_BAG_PB` | Mass remaining returns to the configured bag mass. Bypass has no stall alarm: with the bag empty it keeps requesting feed until you press End (known limit) | [ ] |
| D17 | At idle with the mode granted write `Mode_Selected` = 0. Then repeat while running | Idle: `Mode_Granted` = 0, `OPERATION_MODE` = 0, `Hose_Confirmed` = 0. Running: nothing changes until the run ends | [ ] |
| D18 | During a bypass run press the campaign buttons: `SPG_BLP_XFR.Start_PB`, `Pause_PB`, `Abort_PB`, `Accept_PB`, `BBU01_BAG_LOADED_PB`, `BBU1_Bag_Empty`. Then End the bypass and wait 10 s | All ignored; bypass unchanged. After End no campaign starts by itself and the accounting tags are unchanged | [ ] |

## 6. Mutual exclusion (E)

(Bypass rows, deferred with section 5.)

| ID | Do | Expect | Pass |
|---|---|---|---|
| E1 | Grant bypass mode (D1). On the campaign screen set a valid route, confirm hose, press Start | Campaign does not start (`ENABLED` = 0). There is no wait text on the campaign screen for this; `OPERATION_MODE` = 2 is the clue | [ ] |
| E2 | In the same state press wet CIP and dry CIP Start, and the BDR01/BDR02 vessel-open buttons | None is accepted (`CIP_MODE.Enable`, `CIP_DRY.Enable`, `CIP_BDR01_VESSEL_OPEN`, `CIP_BDR02_VESSEL_OPEN` stay 0) | [ ] |
| E2b | Press `SIM_HMI_END_PB` with the mode granted | Not accepted (`SIM_HMI_ACTIVE` stays 1). Clear `Mode_Selected` first | [ ] |
| E3 | Start a campaign (B1). While it runs write `BYPASS.Mode_Selected` = 1 | `Mode_Granted` = 0, `Wait_Reason` 1, campaign finishes normally. **When it finishes, with `Mode_Selected` still 1, bypass mode is granted automatically** (`OPERATION_MODE` = 2) and campaigns and CIP are blocked until you clear it | [ ] |
| E4 | Start a wet CIP circuit; write `Mode_Selected` = 1 | `Mode_Granted` = 0 while CIP runs | [ ] |

## 7. CIP regression (F)

Wet CIP needs the two acknowledgements as prompted by the screen (`Water_On_Ack_PB` in state 3, `Water_Off_Ack_PB` in state 5 unless `WATER_OFF_OK`), and `Complete_Ack_PB` at state 6 for both.

| ID | Do | Expect | Pass |
|---|---|---|---|
| F1 | Dry CIP: `CIP_DRY.SCH01_Include` = 1, all other includes 0, `CIP_DRY.Start_PB` | `Available` = 1. States 2, 3, 1, 6, 0 (about 6 s). No fault | [ ] |
| F2 | Wet CIP: `CIP_MODE.SCH02_Include` = 1 only, `CIP_MODE.Start_PB` | States 2, 3, 4, 5, 1, 6, 0 (about 14 s). Drains (`X01BFV01`, `X01BFV03` open) never open during states 3 and 4. No fault | [ ] |
| F3 | Dry CIP, BDR01 line only: before confirming, `CIP_DRY.Available` = 0. Press `CIP_DRY_HOSE_CONFIRM_PB`, then Start | Becomes available after the confirmation, and completes | [ ] |
| F4 | Wet CIP, BDR01 line only, without any hose confirmation | `CIP_MODE.Available` = 0. **Known coupling (finding W1):** to enable a wet line circuit you must first set `CIP_DRY` to All Circuits and press `CIP_DRY_HOSE_CONFIRM_PB` (or have a current campaign confirmation for that route). Then the wet circuit runs to completion | [ ] |
| F5 | Optional: All Circuits wet and dry | Five circuits in order, complete, drains safe | [ ] |

## 8. Closing checks (G)

| ID | Do | Expect | Pass |
|---|---|---|---|
| G1 | All 48 outputs while SIM is still on | All 0 | [ ] |
| G2 | Clear `BYPASS.Mode_Selected`, press `SIM_HMI_END_PB` | Session ends, `SIM_PLANT.Active` = 0, forced faults cleared | [ ] |
| G3 | Write `SIM_ENABLED` = 0 | Field inputs map normally again | [ ] |
| G4 | List every row you could not run because the HMI had no object for it | Needed for the Weintek screen list | [ ] |

## 9. Capture list (send this with any failed row)

- Row ID, what you did, what you saw.
- `BYPASS` whole structure (Phase, Wait_Reason, Fault_Reason, Mode_Selected, Mode_Granted, Route_Config, Hose_Confirmed, Route_Valid, Ready, Setpoints_Valid, Active, Feed_Cmd, Feed_Permission, Downstream_Air_Established, Convey_Call, Convey_Enable, High_Level_Feed_Hold, Line_Clear, Purge_Seen, Purge_Complete, Complete, Recovery_Required, End_Pending, Abort_Pending, Paused).
- `SPG_BLP_XFR.STATES`, `Enabled`, `Paused`, `TRANS`, `SP[0..13]`, `TIMERS_PRE[0..11]`.
- `BLENDER_XFR.STATES`, `ENABLED`, `CAMPAIGN_ACTIVE`, `CONVEY_CONFIG`, `CONVEY_FAULT_CLEAR`, `WEIGHTS_VALID`, `WAIT_REASON`, `SCH01_WEIGHT`, `SCH02_WEIGHT`.
- `CONVEY_LANE1_CALL`, `CONVEY_LANE2_CALL`, `OP_PAUSED`, `OPERATION_MODE`.
- `SIM_PLANT.Forced_Faults`, `SIM_PLANT.Faults`, `SIM_PLANT.Active`, `SIM_HMI_ACTIVE`.
- The route valves, `X01BLP01_M.MO`, `X01FAN01_M.MO`, `X01ALK03_VFD.M.MO`, `X01ALK04_VFD.M.MO`.
- Any Studio alarm or fault list entries and the time of day.
