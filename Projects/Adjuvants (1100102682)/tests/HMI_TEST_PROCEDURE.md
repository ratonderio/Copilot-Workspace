# Adjuvants HMI Test Procedure (SIM), 2026-10-29

Scope: functional check of the 2026-10-29 revision (customer SOO review draft of 26 Oct 2026; bypass removed; Last Bag added) from the HMI with the PLC in SIM. This is a SIM test. Nothing here proves field I/O, wiring, polarity or real process behavior.

How this was prepared: every row below was replayed on the offline scan emulator (`tests/test_adjuvants_hmi_procedure.py`, one test per row group). That checks that the written expectations agree with the ladder text; it does not mean the controller or HMI will match. A difference is a finding. Times are emulator times and approximate.

## 0. Conventions

- **Write** = enter a value (HMI numeric entry, or Studio Controller Tags if the HMI has no object yet). **Press** = momentary button; the PLC clears every pushbutton tag, so a press that is not accepted does nothing later. **Read** = observe the tag.
- Fault bits for `SIM_PLANT.Forced_Faults` (DINT): dust fan 4, dust filter high 8, high pressure 16, pressure zero 32, blower feedback 64, no weight change SCH01 512, SCH02 1024. Write 0 to clear.
- To simulate material already in a hopper, write `X01SCH01_LDC01.WT.SIM.Value` / `X01SCH02_LDC01.WT.SIM.Value` (lb).
- `BLENDER_XFR.STATES` bits: 0 idle, 1 refill / wait for hopper, 2 acquire convey, 3 convey SCH01, 4 convey SCH02, 5 post-convey, 6 history commit.
- `SPG_BLP_XFR.STATES` bits: 0 idle, 1 ready, 2 valves, 3 blower and airflow, 4 convey, 5 purge, 6 high-pressure recovery.
- `BLENDER_XFR.WAIT_REASON` (selection): 1/2 refilling, 3/4 bag change: load the next BBU01/BBU02 bag, 11 paused, 12 post-convey, 13 acquiring convey, 14 abort pending, 15/16 waiting for BAG LOADED, **18/19 bag loaded but not refilling (high level, no flow, dust collection): press BAG EMPTY when the bag is done**.
- `LAST_BAG.Phase`: 0 normal loading, 1 finishing normal loads, 2 confirm target, 3 final fill, 4 final convey, 5 complete.
- `LAST_BAG.Wait_Reason`: 1 finish normal loads, 2 confirm target, 3 final hopper not empty, 4 capturing start weight, 5 load the final bag, 6 filling, 7 no flow, 8 stopped short (Convey and Continue or Abort), 9 settling, 10 final convey, 11 complete.
- `LAST_BAG.Reject_Reason`: 1 no campaign or abort in progress, 2 settings or target invalid, 3 hopper not usable.
- The SOO "Stop / Continue" buttons are `SPG_BLP_XFR.Pause_PB` / `Resume_PB`. `SPG_BLP_XFR.Stop_PB` is the hard reset (no purge, no history); do not use it except where a row says so.
- Stop at the first unexpected result, record it with the capture list (section 8) and send it back. Later rows in the same part depend on earlier ones.

## 1. Pre-flight (P)

| ID | Do | Expect | Pass |
|---|---|---|---|
| P1 | Confirm the controller is isolated (field power off, or output modules disconnected) | Required before SIM is enabled | [ ] |
| P2 | Read `HOSE_SWITCHES_INSTALLED`, `BBU_SWITCHES_INSTALLED` | Both 0 | [ ] |
| P3 | Import the November 3 working L5X, verify, and plan the structural **download** (paired arrays and SPG_DUAL_CONTROL added), Run. Note any verify warnings | Zero errors. Send me any warnings | [ ] |
| P4 | Remember: every Program to Run change and every download clears `SIM_ENABLED`; single campaigns reset, paired enabled contexts pause with retained owner/progress | After one, redo section 2 | [ ] |

## 2. SIM session (A)

| ID | Do | Expect | Pass |
|---|---|---|---|
| A1 | Write `SIM_ENABLED` = 1, `SIM_TEST.Engineer_Permit` = 1 | `SIM_BASELINE_LOAD_OK` = 1 | [ ] |
| A2 | Press `SIM_LOAD_BASELINE_PB` | `BBU_STALL_BAND_SP` 1.0, `BBU_STALL_TIME_SP` 5.0, `WEIGHT_STABILITY_TIME_SP` 2.0, empty weights `X01SCH01_LDC01.EMPTYALM.SP` = `X01SCH02_LDC01.EMPTYALM.SP` = 1.0. Last Bag: `Max_Qty_SP` 400, `Cutoff_SP` 5, `Settle_Time_SP` 2, `Tolerance_SP` 2 (SIM values, not process values) | [ ] |
| A3 | Write `X01ALK03_VFD.CMD_SPD.HA_SP` = 30 and `X01ALK04_VFD.CMD_SPD.HA_SP` = 30 | Not set by the baseline; 0 blocks Start (B12) | [ ] |
| A3b | Offline fixture only: cleaning speeds `CIP_ALK03_SPEED_SP` and `CIP_ALK04_SPEED_SP` = 20 Hz; `CIP_LINE_DRY_RELEASED` = 1 for simulated dry-line cases | Field settings require commissioning; field line permit stays off until backflow path confirmed | [ ] |
| A4 | All devices to Auto (`all_to_auto` = 1 for a moment, then 0). Press `SPG_BLP_XFR.Alarm_Reset_PB` | No active alarms; `SIM_HMI_PREP_OK` = 1 | [ ] |
| A5 | Press `SIM_HMI_PREP_PB` | `SIM_HMI_ACTIVE` = 1, `SIM_PLANT.Active` = 1, bag masses 200. Both sequences idle, `OPERATION_MODE` = 0, `LAST_BAG.Phase` = 0, `SCH01_EMPTY` = `SCH02_EMPTY` = 1. All 48 outputs (`Local:6/7/8:O` points 0 to 15) are 0, and stay 0 for the whole procedure | [ ] |
| A6 | (Optional) Program then Run | `SIM_ENABLED` = 0. Redo section 2 | [ ] |

## 3. Normal campaign (B)

### B1: SCH01 to BDR01, one bag, then Last Bag 150 lb

| ID | Do | Expect | Pass |
|---|---|---|---|
| B1a | Write `BLENDER_CONFIG` = 1, `SCH01_SELECTED` = 1, `SCH02_SELECTED` = 0. **No bag count** | `CONVEY_CONFIG` = 1, `CONFIG_VALID` = 0 (confirmation needed), `CAMPAIGN_HOPPERS_EMPTY` = 1 | [ ] |
| B1b | Press `HOSE_LINEUP_CONFIRM_PB`, then `SPG_BLP_XFR.Start_PB` | `CONFIG_VALID` = 1; `ENABLED` = 1, `STATES` bit 1, `LAST_BAG.BBU01_Arm_Window` = 1, `OPERATION_MODE` = 1 | [ ] |
| B1c | Press `BBU01_BAG_LOADED_PB` | `BBU01_BAG_ACTIVE` = 1; hopper fills to about 200 lb (about 20 s) | [ ] |
| B1d | Wait until the SIM bag is empty and do **not** press BAG EMPTY | About 5 s after the weight stops rising: `BBU01_NO_FLOW` = 1, refill off, **no convey**, `WAIT_REASON` = 18. It waits indefinitely | [ ] |
| B1e | Press `BBU1_Bag_Empty` | `BBU_BAGS_COMPLETED` = 1, `BBU01_BAG_ACTIVE` = 0, `SCH01_TRANSFER_READY` = 1. SPG 1, 2, 3, 4, 5, 1 (convey about 27 s, purge about 5 s). Convey stops when `SCH01_WEIGHT` <= 1.0 (Empty Hopper Weight). `CAMPAIGN_WEIGHT` about 199.5. Campaign stays open (`ENABLED` = 1, `WAIT_REASON` = 3: load the next bag) | [ ] |
| B1f | Write `LAST_BAG.Target_Entry` = 150, press `LAST_BAG.Request_PB` | Phase 1 then 2 at once (no normal load left), `Final_Hopper` = 1, `Wait_Reason` = 2 | [ ] |
| B1g | Press `LAST_BAG.Confirm_PB` | Phase 3, `Target` = `Remaining` = 150, `Transferred` = 0. `Wait_Reason` 4 (about 2 s) then 5 | [ ] |
| B1h | Press `BBU01_BAG_LOADED_PB` | `Wait_Reason` 6; `Fill_Target_Wt` = `Start_Wt` + 145 (150 less the 5 lb cutoff). Refill stops there, `Wait_Reason` 9 (2 s settle), phase 4, convey and purge, then a short top-up refill for the remainder and a second small convey | [ ] |
| B1i | Wait | Campaign completes: `ENABLED` = 0, `CAMPAIGN_INDEX` +1, record `COMPLETED_SUCCESSFULLY` = 1. `LAST_BAG.Transferred` within 2 lb of 150, `Remaining` <= 2. `CAMPAIGN_WEIGHT` about 349.5. `BBU01_BAG_ACTIVE` = 0. Outputs all 0 | [ ] |

### B2 to B12

| ID | Do | Expect | Pass |
|---|---|---|---|
| B2 | B1 with `BLENDER_CONFIG` = 2, SCH02 only, BBU02 buttons (`BBU02_BAG_LOADED_PB`, `BBU2_Bag_Empty`), then Last Bag 150 | `CONVEY_CONFIG` = 5, `Final_Hopper` = 2 (set by the PLC), SCH01 never conveys, total about 349.5 | [ ] |
| B3 | `BLENDER_CONFIG` = 2, both hoppers, confirm, Start. Press BAG LOADED on both BBUs right away. Press each BAG EMPTY when its bag runs out (no flow). Then Last Bag 150 with `LAST_BAG.Hopper` = 2 | `CONVEY_CONFIG` = 6. Both bags authorized; once dust collection is running (a few seconds) SCH01 refills first. SCH01 conveys first **while SCH02 refills**, then SCH02. Never both lanes at once. Total about 549, 2 bags | [ ] |
| B4 | Idle. Write SCH01 SIM weight 5 and SCH02 SIM weight 50. Select SCH01 only, confirm, press Start. Then write SCH01 weight 0 and press Start | First: `SCH01_EMPTY` = 0, `CAMPAIGN_HOPPERS_EMPTY` = 0, `CONFIG_VALID` = 1, Start does nothing. Second: starts; SCH02 material does not matter because SCH02 is not assigned | [ ] |
| B5 | Write `SIM_ACTIVE_CASE.BBU01_Bag_Mass` = 700 before A5 (or after a campaign). Run B1a to B1c | At hopper high (about 400 lb): refill stops, no convey, `WAIT_REASON` = 18. Press BAG EMPTY: SCH01 conveys; the bag is counted and the next refill needs a new BAG LOADED | [ ] |
| B6 | B1a to B1c, Pause (`Pause_PB`) about 5 s into the refill; wait 10 s; Resume | Paused: `CAMPAIGN_PAUSED` = 1, `OP_PAUSED` = 1, `WAIT_REASON` 11, refill, BBU airlock and blower off. Resume: refill restarts | [ ] |
| B7 | B1 to B1e; about 8 s into the convey press Pause; wait; Resume | SCH01 discharge airlock stops at once, blower keeps running, SPG goes to purge (bit 5) then idle; blower off; campaign holds in bit 1 with `SCH01_TRANSFER_READY` = 1 and part of the weight credited. Resume: SCH01 conveys the rest; total about 199.5 for the bag (two conveys) | [ ] |
| B8 | B1 to B1e; 8 s into the convey press `Abort_PB` (`WAIT_REASON` 14), then `Accept_PB` | Purge, campaign ends; record `COMPLETED_SUCCESSFULLY` = 0, `ABORT_REASON` = 1, partial weight (about 60) | [ ] |
| B9 | Right after B8 press `BBU1_Bag_Empty` | `BBU_BAGS_COMPLETED` unchanged | [ ] |
| B10 | Select a route without confirming the hose; press Start | Nothing starts | [ ] |
| B11 | Write `BBU_STALL_TIME_SP` = 0 and confirm the hose | `CONFIG_VALID` = 0. Restore 5.0: `CONFIG_VALID` = 1 | [ ] |
| B12 | Write `X01ALK03_VFD.CMD_SPD.HA_SP` = 0, SCH01 only, confirm | `HOSE_LINEUP_CONFIRMED` = 1, `CONFIG_VALID` = 0. Restore 30: `CONFIG_VALID` = 1 | [ ] |

## 4. Last Bag (L)

| ID | Do | Expect | Pass |
|---|---|---|---|
| L1 | Idle: write `Target_Entry` = 100, press `Request_PB`. Then start a both-hopper campaign and request with target 500 (above the 400 maximum), then target 100 with `Hopper` = 3. Then write `Max_Qty_SP` = 0 and request with target 100, `Hopper` = 1. Restore 400 and request again | Rejections with `Request_Rejected` = 1 and `Reject_Reason` 1, then 2, then 3, then 2 (`Settings_Valid` = 0). The last request is accepted: phase 2 (no normal load active), `Request_Rejected` = 0 | [ ] |
| L2 | Both-hopper campaign: press BAG LOADED on both BBUs, then Last Bag target 100, `Hopper` = 1. Press each BAG EMPTY when its bag runs out | Phase 1, `Wait_Reason` 1, both `Arm_Window` = 0. Both authorized loads convey (SCH01 then SCH02), then phase 2 | [ ] |
| L4 | In phase 2 press `BBU01_BAG_LOADED_PB`; change `Target_Entry` to 120; press Confirm; then change `Target_Entry` to 50 | BAG LOADED ignored before confirmation. After Confirm: `Target` = `Remaining` = 120. Changing the entry afterwards does not change `Target` | [ ] |
| L6 | At `Wait_Reason` 5 press `BBU02_BAG_LOADED_PB`, then `BBU01_BAG_LOADED_PB` | BBU02 ignored (not the final hopper); BBU01 accepted, `Wait_Reason` 6 | [ ] |
| L3 | SCH01-only campaign, Last Bag target 100 (phase 2). Write SCH01 SIM weight 1.5, press Confirm | Not accepted: phase 2, `Wait_Reason` 3, `Hopper_Empty` = 0 (above the 1.0 lb empty weight) | [ ] |
| L5 | Same state: press `LAST_BAG.Cancel_PB`; write SCH01 weight 0; press `BBU01_BAG_LOADED_PB` | Phase 0; the bag is accepted (normal loading open again) | [ ] |
| L7 | Bag mass 1000, `Max_Qty_SP` = 600. SCH01 campaign, Last Bag target 550, Confirm, final BAG LOADED | At about 400 lb: `High_Level_Hold` = 1, refill off, phase 3, `Wait_Reason` 8, `Convey_Continue_Avail` = 1, target retained. Press `Convey_Continue_PB`: phase 4, convey; then phase 3 with `Transferred` about 400 and `Remaining` = 550 less that, `BBU01_BAG_ACTIVE` still 1 (authorization retained); refill for the rest; completes with `Transferred` within 2 of 550 | [ ] |
| L8 | Bag mass 100, SCH01 campaign, Last Bag 150, Confirm, final BAG LOADED. When the bag runs out press `BBU1_Bag_Empty`, then `Convey_Continue_PB`; at `Wait_Reason` 5 press BAG LOADED again | The 100 lb charge conveys and is credited; a second bag completes the 150. `BBU_BAGS_COMPLETED` = 1 (only the emptied bag) | [ ] |
| L9 | L7 up to the high-level hold, then `Abort_PB` and `Accept_PB` | Campaign ends unsuccessful, `LAST_BAG.Phase` = 0, the hopper keeps its material (about 400 lb, `SCH01_EMPTY` = 0): a new SCH01 campaign cannot start until it is cleared (SOO: approved manual procedure) | [ ] |
| L10 | B1 Last Bag 150: during the final fill (about 40 lb in) press Pause, wait 5 s, Resume | Refill stops, phase stays 3, `Fill_Target_Wt` unchanged; after Resume it finishes within 2 lb of 150 | [ ] |

## 5. History (C)

| ID | Do | Expect | Pass |
|---|---|---|---|
| C1 | Write `CAMPAIGN_HIST_VIEW_INDX` = -1, 100, 127, then 99 | The first three become 0; 99 stays | [ ] |
| C2 | Idle: write `BLENDER_XFR.CAMPAIGN_INDEX` = 99, run a short campaign (bag mass 30, Last Bag 20) | Record stored at 99; `CAMPAIGN_INDEX` becomes 0 | [ ] |
| C3 | Step `CAMPAIGN_HIST_INC` / `DEC` on the HMI | One step per press, on release (existing behavior) | [ ] |

## 6. CIP regression (F)

Wet CIP needs the two acknowledgements as prompted by the screen (`Water_On_Ack_PB` in state 3, `Water_Off_Ack_PB` in state 5 unless `WATER_OFF_OK`), and `Complete_Ack_PB` at state 6 for both.

| ID | Do | Expect | Pass |
|---|---|---|---|
| F1 | Dry CIP: `CIP_DRY.SCH01_Include` = 1, all other includes 0, `CIP_DRY.Start_PB` | `Available` = 1. States 2, 3, 4 (stop airflow), 1, 6, 0. No fault | [ ] |
| F2 | Wet CIP: `CIP_MODE.SCH02_Include` = 1 only, `CIP_MODE.Start_PB` | States 2, 3, 4, 5, 1, 6, 0. Selected hopper drain BFV03 stays open during wash and drain; BFV01 stays closed. Close/prove BFV03 before completion. No fault | [ ] |
| F3 | Dry CIP, BDR01 line only: before confirming, `CIP_DRY.Available` = 0. Press `CIP_DRY_HOSE_CONFIRM_PB`, then Start | Becomes available after the confirmation, and completes | [ ] |
| F4 | Wet CIP, BDR01 line only, without any hose confirmation | `CIP_MODE.Available` = 0. Press `CIP_WET_HOSE_CONFIRM_PB` for the current wet selection. Wet becomes available and completes independently of dry confirmation | [ ] |
| F5 | Optional: All Circuits wet and dry | Four sequential circuits 1,3,2,4; completion held for acknowledgment. Hopper drain stays open during wash; line drain stays closed until Water Off | [ ] |

## 7. Closing checks (G)

| ID | Do | Expect | Pass |
|---|---|---|---|
| G1 | All 48 outputs while SIM is still on | All 0 | [ ] |
| G2 | Press `SIM_HMI_END_PB` | Session ends, `SIM_PLANT.Active` = 0, forced faults cleared | [ ] |
| G3 | Write `SIM_ENABLED` = 0 | Field inputs map normally again | [ ] |
| G4 | List every row you could not run because the HMI had no object for it | Needed for the Weintek screen list | [ ] |

## 8. Capture list (send this with any failed row)

- Row ID, what you did, what you saw.
- `LAST_BAG` whole structure (Phase, Wait_Reason, Reject_Reason, Final_Hopper, Target, Transferred, Remaining, Start_Wt, Fill_Target_Wt, Fill_Progress, Start_Captured, Fill_Permitted, Fill_Target_Reached, High_Level_Hold, Convey_Continue_Avail, Convey_Continue_Accepted, Release, Complete, Normal_Loads_Clear, Hopper_Empty, arm windows).
- `BLENDER_XFR.STATES`, `ENABLED`, `CAMPAIGN_ACTIVE`, `CAMPAIGN_PAUSED`, `CONVEY_CONFIG`, `CONFIG_VALID`, `WAIT_REASON`, `NEXT_HOPPER`, `ACTIVE_CONVEY_HOPPER`, `ACTIVE_REFILL_SOURCE`, `SCH01_WEIGHT`, `SCH02_WEIGHT`, `SCHnn_TRANSFER_READY`, `BBUnn_BAG_ACTIVE`, `BBUnn_NO_FLOW`, `BBUnn_MATERIAL_SEEN`.
- `SCH01_EMPTY`, `SCH02_EMPTY`, `CAMPAIGN_HOPPERS_EMPTY`, `CONVEY_LANE1_CALL`, `CONVEY_LANE2_CALL`, `OP_PAUSED`, `OPERATION_MODE`.
- `SPG_BLP_XFR.STATES`, `Enabled`, `Paused`, `TRANS`, `SP[0..13]`, `TIMERS_PRE[0..11]`.
- `SIM_PLANT.Forced_Faults`, `SIM_PLANT.Faults`, `SIM_PLANT.Active`, `SIM_HMI_ACTIVE`, `SIM_PLANT.BBU0n_Mass_Remaining`.
- Route valves, `X01BLP01_M.MO`, `X01FAN01_M.MO`, `X01ALK03_VFD.M.MO`, `X01ALK04_VFD.M.MO`.
- Studio alarm or fault list entries and the time of day.


## November 3 expanded acceptance cases

Execute LB1–LB8, BG1–BG4, PA1–PA9 and CL1–CL6 in TEST_MATRIX.md. Observe real HMI bindings and actual outputs/feedback in addition to emulator expectations. Verify material labels and independent histories, paused turn retention, per-lane Abort, power return, paired BGD End, wet/dry independent confirmations, all eight active valve matrices, delayed motor-off outlet retention, lost-proof motor stop, and manual Water Off/drain behavior. No physical acceptance result has been recorded.
