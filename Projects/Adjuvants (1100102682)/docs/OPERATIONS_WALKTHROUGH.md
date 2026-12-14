# Adjuvants operations and logic walkthrough

Purpose: let an engineer stand at the HMI, press a button, and know which PLC tag was written, which routine and rung acts on it, what the PLC is now waiting for, which indicators should change, and what the operator does next.

Living document. Last traced against `current/Adjuvants_current.L5X` SHA-256 `42e83f36...86fd34414` (phases 8 to 18; phase 16 unrolled `DUAL_*` into `_1`/`_2` routines and added the `DUAL_PRE` PB bridge; phase 17 added `X01SCH0n_X01BDR0n_VISIBILITY` in `UTILITY` r52–r55; phase 18 changed the paired turn skip in `DUAL_DISPATCH` r0/r2 and added `CAMPAIGN_HIST_VIEW_SOURCE` to `UTILITY` r34). Rung numbers refer to `current/Adjuvants_current_logic.md`. When the L5X changes, re-check the rungs cited here. Known open items from the first Studio verify (V1 to V4) are in `KNOWN_ISSUES.md`.

Status boundaries (read these first):

- This is the **repository working candidate**. It has not been imported/verified in Studio 5000, downloaded, or commissioned. The live controller may differ.
- The Weintek HMI project is **not** in the repository. "HMI tag" in this document means a PLC tag that the HMI is expected to write or display, per `HMI_PLC_CONTRACT.md` and the ladder itself. Actual screen bindings must be checked in the HMI project.
- The customer SOO (30 Oct 2026) is an approval draft. Where the code implements a "Proposed" item, it is noted.
- Rung references use the form `ROUTINE rNN`.
- "Momentary PB" means the HMI writes 1 and the PLC clears it. The HMI must not hold these bits.

---

## 1. Plant at a glance

```text
BBU01 ──(ALK01 feeder)──> SCH01 ──(ALK03 discharge rotary)──┐
                                                              ├─ hose station ─> BDR01 (Blender 7)
BBU02 ──(ALK02 feeder)──┐                                     │                 BDR02 (Blender 8)
BGD01 ──(BGD03 pinch)───┴─> SCH02 ──(ALK04 discharge rotary)──┘
                 shared convey blower X01BLP01 + dilute fan X01FAN01 (one convey at a time)
```

| Route code `BLENDER_XFR.CONVEY_CONFIG` | Hopper(s) | Destination | Route pinch valve(s) |
|---:|---|---|---|
| 0 | none / invalid | none | none |
| 1 | SCH01 | BDR01 | X01VLV09 |
| 2 | SCH02 | BDR01 | X01VLV07 |
| 3 | SCH01 + SCH02 | BDR01 | VLV09 (SCH01 turn), VLV07 (SCH02 turn) |
| 4 | SCH01 | BDR02 | X01VLV08 |
| 5 | SCH02 | BDR02 | X01VLV10 |
| 6 | SCH01 + SCH02 | BDR02 | VLV08 (SCH01 turn), VLV10 (SCH02 turn) |

Computed in `UTILITY r13–r19` from `BLENDER_CONFIG` (1 = BDR01, 2 = BDR02) and `SCH01_SELECTED` / `SCH02_SELECTED`.

Key equipment per lane (tag descriptions in the export still say "BBU1/BBU2" for many hopper devices; read "BBU1" as the SCH01 lane):

| Function | SCH01 lane | SCH02 lane |
|---|---|---|
| Source feeder rotary + seal purge | X01ALK01_M / _FYO | X01ALK02_M / _FYO |
| BBU agitator relay | X01BBU01_YI_RLY | X01BBU02_YI_RLY |
| BBU outlet butterfly | X01BBU04_FYO | X01BBU08_FYO |
| Hopper inlet valve | X01SCH02_FYO | X01SCH06_FYO (also BGD) |
| Hopper dust vent | X01SCH01_FYO | X01SCH05_FYO |
| Hopper drying air | X01SCH03_FYO | X01SCH07_FYO |
| Solimar pads (pulsed) | X01SCH04_FYO | X01SCH08_FYO |
| Discharge rotary (VFD) + seal purge | X01ALK03_VFD / _FYO | X01ALK04_VFD / _FYO |
| Convey-air branch | X01BFV02 | X01BFV04 |
| Low-point drain | X01BFV01 | X01BFV03 |
| Line isolation pinch (no switch) | X01VLV03 | X01VLV05 |
| Line water outlet / vent | X01VLV01 | X01VLV02 |
| Blender inlet pinch (no switch) | X01VLV11 (BDR01) | X01VLV12 (BDR02) |
| Blender dust valve | X02VLV01 (BDR01) | X02VLV02 (BDR02) |
| High level switch | X01SCH01_LS_LSH | X01SCH02_LS_LSH |
| Load cell | X01SCH01_LDC01 → `BLENDER_XFR.SCH01_WEIGHT` | X01SCH02_LDC01 → `BLENDER_XFR.SCH02_WEIGHT` |

Bag dump: X01BGD01 Solimar pads (pulsed), X01BGD02 discharge valve, X01BGD03 pinch, load cell X01BGD01_LDC01 → `BLENDER_XFR.BGD01_WEIGHT`. Dust collection: X02FAN01 fan, X02FLT01 filter high level.

---

## 2. Scan order and what each routine owns

One continuous task: `MainProgram` → `Devices` → `Mapping`.

`MainProgram/MainRoutine`:

| Rung | Calls | Notes |
|---|---|---|
| r0 | `aa_SIM_TEST_PRE`, `DUAL_MODE_CONTROL` | SIM housekeeping, paired-mode setup/exit |
| r1 | `LAST_BAG` if not `DUAL_ACTIVE`, else `DUAL_PRE` | Single Last Bag, or paired fixed-route prep |
| r2 | `UTILITY` | Route code, hose OK bits, empty bits, mode display, history browse |
| r3 | `BLENDER_XFR` if not `DUAL_ACTIVE`, else `DUAL_DISPATCH` | Campaign engine (single) or paired arbiter + two lane engines |
| r4 | `SPG_BLP_XFR` | Physical convey cycle (single owner of the blower sequence) |
| r5 | `SPG_CIP` | Wet CIP and Dry sequences, manual vessel open/close |

Consequence of order: `LAST_BAG` runs **before** `BLENDER_XFR`, so it sees `BLENDER_XFR.TRANS.n` pulses from the previous scan (each once). `UTILITY` runs before `BLENDER_XFR`, so route and empty bits are current. `SPG_BLP_XFR` sees `BLENDER_XFR` state from this scan. Devices act on everything after the sequences.

### Routine responsibilities

| Routine | Responsible for | Does not do |
|---|---|---|
| `UTILITY` (56) | `CONVEY_CONFIG`, `BDR0n_SELECTED`, hose OK bits (`HOSE_SCHxx_AT_BDRxx_OK`), `X01SCH0n_X01BDR0n_VISIBILITY` (r52–r55), `SCHnn_CONNECTED`, `aa_CALL_signal` (convey call for SPG timer 0), `aa_conditions_stopping_xfr` (hopper reached empty weight), `SCH01_EMPTY` / `SCH02_EMPTY` / `CAMPAIGN_HOPPERS_EMPTY`, `OPERATION_MODE` display, wet/dry CIP hose confirmations, all-to-auto/manual, history view browsing, SIM heartbeat | Never commands hardware directly |
| `BLENDER_XFR` (165) | Single campaign: config validation, hose lineup confirm, Start, Pause/Resume, Abort/Accept, bag handshakes (BAG LOADED / BAG EMPTY), refill source arbitration, BGD load lifecycle, transfer-ready, next-hopper alternation, pre/post convey settle and accounting, history commit, `SPG_BLP_XFR.Enabled`, `CONVEY_LANE1/2_CALL`, `OP_PAUSED`, `WAIT_REASON` | Does not run the blower sequence |
| `LAST_BAG` (43) | Final-quantity intent: phases 0–5, target/remaining/transferred, BAG LOADED windows, `Fill_Permitted`, `Release`, `Complete` | Never drives hardware; BLENDER_XFR keeps all refill/accounting writers |
| `BGD_OPERATION` (5, called from BLENDER_XFR r50) | Bag-dump Transfer Hopper and End Operation commands and retained intent | Load lifecycle stays in BLENDER_XFR |
| `SPG_BLP_XFR` (47) | One physical convey: position valves → start blower → convey → purge → high-pressure recovery; faults (TRANS 10), no-weight-change fault | Does not decide which hopper or when |
| `SPG_CIP` (67) | Wet CIP (`CIP_MODE`) and Dry (`CIP_DRY`) state machines, circuit ordering, valve-position proof, water acknowledgments, drain timing, faults, manual blender vessel open/close | Device outputs are still written in Devices |
| `DUAL_MODE_CONTROL` (11) | Paired setup/exit, legacy command suppression in paired mode, power-return pause, cancel of unstarted lanes | |
| `DUAL_PRE` (16) | Pins lane 0 = SCH01→BDR01 (config 1) and lane 1 = SCH02→BDR02 (config 5), freezes material, feeds each lane its weights, empty and hose bits, routes SPG feedback only to the owner, and bridges Overview/BBU source PBs (r14–r15) into `[0]`/`[1]` | |
| `DUAL_DISPATCH` (31) | Convey turn arbiter (`DUAL_OWNER`, `DUAL_NEXT`), calls `DUAL_LAST_BAG_1` + `DUAL_LANE_1` then `DUAL_LAST_BAG_2` + `DUAL_LANE_2`, then writes the owner lane into the `BLENDER_XFR` "facade" that Devices and SPG read | |
| `DUAL_LANE_1` / `DUAL_LANE_2` (146 each) | Concrete per-lane copies of BLENDER_XFR (same rung numbers) operating on `DUAL_CAMPAIGN[0]` and `DUAL_CAMPAIGN[1]` | |
| `DUAL_LAST_BAG_1` / `DUAL_LAST_BAG_2` (43 each) | Concrete per-lane copies of LAST_BAG on `DUAL_LAST_BAG[0]` and `DUAL_LAST_BAG[1]` | |
| `DUAL_BGD_2` (5) | Concrete Lane-2 copy of BGD_OPERATION on `[1]` (called by `DUAL_LANE_2` r50) | |
| `Devices/*` | One routine per device: HOA, alarms, auto demand (`.AR`), output command (`.MO`), feedback timers, SIM feedback | |
| `Devices/Valves` (3) | `CONVEY_DEFAULT_VALVES_OK`, `CONVEY_BDR_VALVES_OK`, `CONVEY_SCH_VALVES_OK` (SPG timer 1 permissive) | |
| `Mapping/Panel_1_*` | Physical I/O mapping; outputs suppressed while `SIM_ENABLED` | |
| `SIM_*`, `Mapping/SIM_TEST_*`, `aa_SIM_TEST_PRE`, `_SIM_TEST_POST` | HMI-driven plant simulation and the autonomous regression suite (see section 12) | |

---

## 3. Mode ownership and mutual exclusion

`OPERATION_MODE` (`UTILITY r41–r44`, display only): 0 idle, 1 campaign (also paired), 3 wet CIP, 4 dry CIP. Value 2 (bypass) is retired.

| To start... | Blocked by |
|---|---|
| Single campaign (`BLENDER_XFR r4/r8`) | `CIP_MODE.Enable`, `CIP_DRY.Enable`, `CIP_BDR01/02_VESSEL_OPEN`, `DUAL_ACTIVE` (BLENDER_XFR is not even scanned) |
| Paired setup (`DUAL_MODE_CONTROL r1`) | CIP/DRY enabled, a vessel open, SPG not in state 0/1, single campaign enabled, previous pair not ended |
| Wet CIP / Dry (`SPG_CIP r2/r40`) | `BLENDER_XFR.STATES.0` false (includes paired mode, which forces the facade to state 2), SPG not idle, the other CIP mode, a vessel open |
| Manual vessel open (`SPG_CIP r22/23, r51/52`) | Campaign enabled/not idle, SPG not idle, CIP or DRY enabled |

Paired mode keeps `BLENDER_XFR.ENABLED` true the whole time `DUAL_ACTIVE` is set (`DUAL_DISPATCH r17`), so CIP stays unavailable until you press `DUAL_EXIT_PB`.

---

## 4. Starting conditions (common to all production)

Check these on the HMI or in Studio before pressing anything. Values in **bold** are what the PLC requires.

### 4.1 Global conditions

| Tag | Required | Why / where |
|---|---|---|
| `SIM_ENABLED` | **0** on a live plant | First scan clears it (`aa_SIM_TEST_PRE r0`); 1 isolates physical outputs |
| Devices in Auto | `<device>.Auto_Mode` = 1 | Every device auto demand rung starts with `.Auto_Mode`. `all_to_auto` (HMI PB, `UTILITY r23`) latches all; `all_to_manual` (`r24`) puts all in Off |
| `aa_Ctrl_Power` | 1 | Hard-wired true (`UTILITY r0`); SPG fault if false |
| `aa_blower_aux_alm` (= `X01BLP01_MCY.ALM.A`) | 0 | Blocks convey, faults SPG |
| `aa_high_pressure_alm` (= `X01BLP01_PT.HIHIALM.A`) | 0 at start | Blocks call timer |
| `X02FLT01_LS_LSH.ALM.A` | 0 | Dust filter high level: blocks refill, convey and SPG start |
| `BLENDER_XFR.WEIGHTS_VALID` | 1 | No COMM fault on SCH01, SCH02 **and** BGD01 load cells (`BLENDER_XFR r16`). A BGD01 comm fault blocks BBU campaigns too |
| `HOSE_SWITCHES_INSTALLED` | 0 (this site) | Selects HMI hose confirmation instead of switch proof |
| `BBU_SWITCHES_INSTALLED` | 0 (this site) | Selects HMI BAG LOADED/BAG EMPTY instead of door/bag-empty switches |
| `CIP_BDR01_VESSEL_OPEN`, `CIP_BDR02_VESSEL_OPEN` | 0 | Manual vessel cleaning open blocks production |

### 4.2 Setpoints that gate Start (`BLENDER_XFR.SEQUENCE_SETPOINTS_VALID`, r3)

| Setpoint | Rule |
|---|---|
| `BLENDER_XFR.WEIGHT_STABILITY_BAND_SP`, `.WEIGHT_STABILITY_TIME_SP` | > 0 |
| `BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP` | ≥ 0 |
| `BLENDER_XFR.RESIDUAL_WT_SP` | ≥ both `X01SCH01_LDC01.EMPTYALM.SP` and `X01SCH02_LDC01.EMPTYALM.SP` |
| BBU source: `BBU_STALL_BAND_SP`, `BBU_STALL_TIME_SP`, `BBU_MIN_DELIVERY_WT_SP` (controller tag) | > 0 |
| BGD source: `BGD_MIN_LOAD_WT_SP` > `BGD_EMPTY_WT_SP`; `BGD_EMPTY_TIME_SP` > 0; `BGD_MIN_DELIVERY_WT_SP` ≥ 0; `BGD_STALL_BAND_SP` > 0 | |
| SCH01 selected: `X01ALK03_VFD.CMD_SPD.HA_SP` | > 0 (R6) |
| SCH02 selected: `X01ALK04_VFD.CMD_SPD.HA_SP` | > 0 (R6) |

Empty Hopper Weight: `X01SCH01_LDC01.EMPTYALM.SP` / `X01SCH02_LDC01.EMPTYALM.SP`. It is a status threshold, not a tare. It defines `SCH01_EMPTY` / `SCH02_EMPTY` (`UTILITY r45/r46`), the Start check, and the end of each convey discharge (`UTILITY r21`).

### 4.3 SPG convey timers and settings (`SPG_BLP_XFR`)

| Index | Meaning |
|---|---|
| `TIMERS_PRE[0]` | Call delay: `aa_CALL_signal` must be on this long before SPG leaves state 1 |
| `TIMERS_PRE[1]` | Valves-in-position settle (needs all three `CONVEY_*_VALVES_OK`) |
| `TIMERS_PRE[2]` | Airflow established (X01FAN01 and X01BLP01 running, no HIHI) |
| `TIMERS_PRE[3]` | Purge time |
| `TIMERS_PRE[4]` / `[5]` | High pressure made / lost (enter / leave state 6) |
| `TIMERS_PRE[8]` | Max time in high-pressure recovery before fault |
| `TIMERS_PRE[9]` | Reserved: valve open/close feedback alarm time (copied to device ZSO/ZSC alarms) |
| `TIMERS_PRE[10]` | Loss-of-valve-proof off-delay during convey/purge before fault |
| `TIMERS_PRE[11]` | No-weight-change time (forced to 10 s if ≤ 0, r29) |
| `SP[10]` | Weight drop required within `TIMERS_PRE[11]` during convey |

### 4.4 Last Bag settings (`LAST_BAG.Settings_Valid`, r10)

`Max_Qty_SP` > 0, `Settle_Time_SP` > 0, `Cutoff_SP` ≥ 0, 0 ≤ `Tolerance_SP` < `Max_Qty_SP`, and `BLENDER_XFR.WEIGHT_STABILITY_TIME_SP` > 0. If any is wrong, every Last Bag request is rejected with reason 2. Paired lanes copy these at setup.

---

## 5. State machine reference

### 5.1 `BLENDER_XFR.STATES` (single campaign; `DUAL_CAMPAIGN[i].STATES` is identical)

`HMI_STATE` is a copy of the `STATES` bit word (r20), so it reads 1, 2, 4, 8, 16, 32, 64 for states 0–6.

| State | Name | What is happening | Normal exit | Abnormal exit |
|---|---|---|---|---|
| 0 | Idle | Configure, confirm hoses, wait for Start | TRANS 1: Start + `CONFIG_VALID` + `CAMPAIGN_HOPPERS_EMPTY` (r8) | |
| 1 | Arbitrate / refill | Bag handshakes, refills, choose next convey hopper | TRANS 2: `ACTIVE_CONVEY_HOPPER` set (r91–r95) / TRANS 6: complete or aborted (r88) | |
| 2 | Pre-convey settle | Weight must stay inside band for stability time; captures pre-convey weight | TRANS 3 (SCH01, r118) or TRANS 4 (SCH02, r119) | TRANS 9 if paused (r120) |
| 3 | SCH01 convey | `CONVEY_LANE1_CALL`; SPG owns hardware | TRANS 5: SPG purge done (r121) | TRANS 9: abort with recovery required and SPG idle (r120) |
| 4 | SCH02 convey | `CONVEY_LANE2_CALL` | TRANS 5 (r121) | TRANS 9 (r120) |
| 5 | Post-convey settle / account | Settle, compute delta, credit once (`ACCOUNT_DONE`) | TRANS 7 → state 1 (r129) | |
| 6 | History | Write one `CAMPAIGN_HISTORY[CAMPAIGN_INDEX]` record | TRANS 8 → state 0 (r136) | |

TRANS 0 (r0) is first scan, an invalid state word, `SPG_BLP_XFR.SEQ_RST_PB`, or `SPG_BLP_XFR.Stop_PB`. It goes straight to idle with **no history and no purge**.

### 5.2 `SPG_BLP_XFR.STATES` (`STATE_WORD` for HMI)

| State | Name | Devices commanded | Exit |
|---|---|---|---|
| 0 | Idle | none | TRANS 1: `Enabled` |
| 1 | Wait for call | none | TRANS 3: not paused, lane call, call timer `[0]` done, X02FAN01 running (High_TMR.DN), no filter high (r3). TRANS 2 (back to 0) if `Enabled` drops |
| 2 | Position valves | BFV02/04 convey air, VLV03/05 isolation, route pinch, blender inlet + dust valve, hopper inlet closed, vent open | TRANS 4: valves-in-position timer `[1]` done (r4) |
| 3 | Start blower | + X01BLP01, X01FAN01, airlock seal purge | TRANS 5: valves OK + airflow timer `[2]` (r5) |
| 4 | Convey | + discharge rotary ALK03/ALK04 at `HA_SP` (only if not paused and VLV03/05 commanded open), Solimar pads pulse | TRANS 6 → purge: hopper at empty weight (`aa_conditions_stopping_xfr`), call lost, disabled, dust high, or Abort pending (r6). TRANS 7 → state 6 on high pressure made (r7) |
| 5 | Purge | Rotary off, blower on | TRANS 8 → state 1 after purge timer `[3]` (r8) |
| 6 | High-pressure recovery | Rotary off, blower on | TRANS 9 → state 4 after pressure lost timer `[5]` (r9) |
| TRANS 10 | Fault | → state 0 | (r10) Disabled while positioning; valve proof lost in 4/5 (TOF `[10]`); control power; blower aux alarm; state 6 too long `[8]`; no weight drop `[9]`; PT device or LOLO alarm in state 4; route not connected in state 4 |

`SPG_BLP_XFR.Paused` forces SPG to state 0 (r12). A campaign fault (TRANS 10) latches `CONVEY_RECOVERY_REQUIRED` and `CAMPAIGN_PAUSED` in BLENDER_XFR (r12).

### 5.3 `LAST_BAG.Phase`

| Phase | Meaning | Exit |
|---|---|---|
| 0 | Normal bag operation | Request accepted → 1 |
| 1 | Finishing authorized normal loads (no new BAG LOADED) | `Normal_Loads_Clear` → 2; Cancel → 0 |
| 2 | Confirm final target | Confirm with valid entry and final hopper empty → 3; Cancel → 0 |
| 3 | Capture start weight, fill, settle | `Release` and hopper transfer-ready → 4 |
| 4 | Final convey, purge, settled accounting | Emptied, non-aborted convey of the final hopper: Remaining ≤ Tolerance → 5, else → 3 |
| 5 | Final quantity complete | Campaign end resets to 0 |

### 5.4 `BLENDER_XFR.WAIT_REASON` (also `DUAL_CAMPAIGN[i].WAIT_REASON`)

Cleared every scan at r96, then written by r97–r113; **the last rung that writes wins**, so higher-numbered rungs have priority.

| Code | Rung | Meaning / operator text |
|---:|---|---|
| 1 / 2 | r97/r98 | Expected hopper SCH01 / SCH02 is refilling |
| 18 / 19 | r97/r98 | Bag authorized, hopper not refilling (high level, no flow, dust collection or another refill in progress): **press BAG EMPTY when the bag is done** |
| 15 / 16 | r99/r100 | Waiting for BAG LOADED on BBU01 / BBU02 |
| 3 / 4 | r101/r102 | Previous bag emptied, bag change required: load a new bag and press BAG LOADED |
| 5 | r103 | Bag dump: waiting for a prepared load (Load Ready) |
| 6 / 7 | r104/r105 | SCH01 / SCH02 ready but route not confirmed/connected |
| 8 | r106 | Customer interlock (destination not selected) |
| 9 | r107 | Dust collection not running or filter high level |
| 13 | r108 | Pre-convey weight settling (state 2) |
| 12 | r109 | Post-convey settling / accounting (state 5) |
| 10 | r110 | Convey recovery required (fault): clear fault, Resume |
| 11 | r111 | Paused |
| 14 | r112 | Abort in progress (press Accept after purge) |
| 17 | r113 | Abort accepted, campaign ending |

`LAST_BAG.Wait_Reason` codes are in section 6.9.

---

## 6. Walkthrough A: standard (single) campaign

Example: SCH01 + SCH02 → Blender 7 (`CONVEY_CONFIG` 3), BBU sources.

### 6.1 Setup (state 0)

| # | Operator does | HMI writes | PLC response | Watch on HMI |
|---|---|---|---|---|
| 1 | Select destination | `BLENDER_XFR.BLENDER_CONFIG` = 1 (BDR01) or 2 (BDR02) | `UTILITY r4/r6` set `BDR01_SELECTED` / `BDR02_SELECTED`; r22 sets `CUST_INTERLOCK` | Destination |
| 2 | Select hopper(s) | `BLENDER_XFR.SCH01_SELECTED`, `.SCH02_SELECTED` (maintained) | `UTILITY r13–r19` compute `CONVEY_CONFIG`; r47 `CAMPAIGN_HOPPERS_EMPTY` | `CONVEY_CONFIG`, required hose connections |
| 3 | (Optional) bag dump on SCH02 | `BLENDER_XFR.BAG_DUMP_SELECTED` | `BLENDER_XFR r1/r2`: `BBU_SOURCE_SELECTED` / `BGD_SOURCE_SELECTED` | `HMI_BITS.0` (BGD selected, idle), `.1` (BGD selected, running) |
| 4 | Enter material | `BLENDER_XFR.CAMPAIGN_MATERIAL` (STRING) | Copied into history at the end | |
| 5 | Physically connect hoses, then confirm | `BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB` (momentary) | `BLENDER_XFR r5`: only in state 0 with exactly one destination and config 1–6; latches `HOSE_LINEUP_CONFIRMED`, stores `HOSE_LINEUP_CONFIRMED_CONFIG`. r7 clears the PB. r6 drops the confirmation if the route code changes, at TRANS 0, or at TRANS 8 | `HOSE_LINEUP_CONFIRMED`, `HOSE_LINEUP_CONFIRMED_CONFIG` |
| 6 | Verify ready | (none) | `UTILITY r7–r12` derive `HOSE_SCH0x_AT_BDR0x_OK` → `SCH01_CONNECTED` / `SCH02_CONNECTED`; `BLENDER_XFR r4` derives `CONFIG_VALID` | `CONFIG_VALID`, `CAMPAIGN_HOPPERS_EMPTY`, `SCH01_EMPTY`, `SCH02_EMPTY`, `SEQUENCE_SETPOINTS_VALID` |

`CONFIG_VALID` (r4) = no CIP/DRY, no vessel open, `CUST_INTERLOCK`, `SEQUENCE_SETPOINTS_VALID`, `WEIGHTS_VALID`, a destination, at least one hopper, each selected hopper connected, BGD only with SCH02, and current hose confirmation.

**Logic waiting on:** `CONFIG_VALID` and `CAMPAIGN_HOPPERS_EMPTY`. An **unselected** hopper with material does not block Start.

### 6.2 Start (state 0 → 1)

| Operator | HMI writes | PLC |
|---|---|---|
| Press Start | `SPG_BLP_XFR.Start_PB` | `BLENDER_XFR r8` TRANS 1 if state 0, not enabled, `CONFIG_VALID`, `CAMPAIGN_HOPPERS_EMPTY`. r9 latches `ENABLED`, clears PB. If rejected, r10 clears PB silently (no reject flag) |

On TRANS 1:

- r21 clears campaign counters and bag/BGD/transfer flags, wait/abort reasons.
- r22/r23: `NEXT_HOPPER` = 1 if SCH01 selected, else 2 (SCH01 startup priority).
- `LAST_BAG r1` clears last campaign's final-charge figures; `BGD_OPERATION r0` clears Transfer/End intent.
- State 1. `CAMPAIGN_ACTIVE` = 1 (r19), `OPERATION_MODE` = 1.

**Indicators:** `HMI_STATE` = 2 (state 1), `WAIT_REASON` = 15 (waiting for BAG LOADED on BBU01).

### 6.3 Authorize a bag: BAG LOADED

| Operator | HMI writes | PLC |
|---|---|---|
| Hang the bag, press BAG LOADED for BBU01 | `BLENDER_XFR.BBU01_BAG_LOADED_PB` (BBU02: `.BBU02_BAG_LOADED_PB`) | `r24` `BBU01_ARM_ELIGIBLE` when campaign active, SCH01 selected, no bag active, `LAST_BAG.BBU01_Arm_Window` open (phase 0, or final charge on this hopper). `r26` latches `BBU01_BAG_ACTIVE`, clears change-required/material-seen/no-flow. `r40` clears the PB when no bag change is pending |

For the **second and later** bags on the same BBU, BAG EMPTY latched `BBU01_BAG_CHANGE_REQUIRED`; then BAG LOADED goes through `r38` (latches `BBU01_DOOR_OPEN_SEEN`, clears the PB) and `r24` arms on the next scan.

**Indicators:** `BBU01_BAG_ACTIVE` = 1, `WAIT_REASON` → 1 (refilling) when refill starts.

### 6.4 Refill (state 1)

Refill arbitration (one source at a time; BBU01 and BBU02 never fill simultaneously):

1. `r70` `SCH01_REFILL_REQUIRED`: campaign active, not paused, SCH01 selected, BBU01 bag active, no no-flow, **not** transfer-ready, high level not made (`X01SCH01_LS_LSH.High_TMR.DN` = 0), SCH01 not the active convey hopper, and (outside the Last Bag final charge, or `LAST_BAG.Fill_Permitted`). SCH02 equivalent is `r71` (also blocked by `BGD_TRANSFER_PENDING` on a BGD campaign).
2. `r76` `START_DUST_COLLECTION` → `Devices/X02FAN01 r7` off-delay → X02FAN01 runs.
3. `r80/r81` assign `ACTIVE_REFILL_SOURCE` (1 = BBU01, 2 = BBU02, 3 = BGD) only when no source is active, not paused, **X02FAN01 proven running** and no filter high level. With both hoppers requiring refill, `NEXT_HOPPER` decides.
4. `r82–r84` produce `SCH01_REFILL`, `SCH02_REFILL`, `SCH02_BGD_REFILL`.
5. `r77–r79` drop the source when refill is no longer required, paused, high level, bag inactive, no flow, fan lost or filter high.

Devices on `SCH01_REFILL` (not paused): X01ALK01 feeder + seal purge, X01BBU01 agitator, X01BBU04 outlet butterfly, X01SCH02 inlet valve open, X01SCH01 dust vent open. SCH02 lane: X01ALK02, X01BBU02_YI, X01BBU08, X01SCH06, X01SCH05.

While refilling:

- `r31/r34` capture `SCHnn_REFILL_START_WT`; `r32/r35` latch `BBU0n_MATERIAL_SEEN` once the weight rises by `BBU_MIN_DELIVERY_WT_SP`. **BAG EMPTY is only accepted after material is seen.**
- `r42–r45` / `r46–r49` stall detection: if the feeder runs but the weight does not rise by `BBU_STALL_BAND_SP` within `BBU_STALL_TIME_SP`, `BBU0n_NO_FLOW` latches. That stops refill only; it never counts a bag or releases a convey.
- High level stops refill only (r70/r71). It does **not** release the convey for BBU material.

**Indicators:** `SCHnn_REFILL`, `ACTIVE_REFILL_SOURCE`, `SCH01_WEIGHT`, `X01SCH01_LS_LSH` status, `BBU01_MATERIAL_SEEN`, `BBU01_NO_FLOW`. `WAIT_REASON` 1/2 while filling, 18/19 when the bag is active but the hopper is not filling.

### 6.5 Release for convey: BAG EMPTY (normal convey authorization)

| Operator | HMI writes | PLC |
|---|---|---|
| Press BAG EMPTY for BBU01 when the bag has finished | `BBU1_Bag_Empty` (controller BOOL; BBU02: `BBU2_Bag_Empty`) | `BLENDER_XFR r36` (needs campaign active, `BBU01_BAG_ACTIVE`, `BBU01_MATERIAL_SEEN`): ONS → `BBU_BAGS_COMPLETED` +1, unlatch `BBU01_BAG_ACTIVE` (feed stops), latch `BBU01_BAG_CHANGE_REQUIRED` unless Last Bag requested, and latch `SCH01_TRANSFER_READY` if not the final charge and `SCH01_WEIGHT` > `RESIDUAL_WT_SP`. `r40` clears the PB |

It may be pressed while the other hopper is conveying. Pressing it with less than `RESIDUAL_WT_SP` in the hopper counts the bag but does not make the hopper transfer-ready; that small quantity waits for the next bag.

### 6.6 Turn selection (state 1 → 2)

- `r89/r90` skip the expected hopper if it has no work (`SCHnn_WORK_EXPECTED` false) and the other does.
- `r91/r92` set `ACTIVE_CONVEY_HOPPER` to `NEXT_HOPPER` when it is transfer-ready, not refilling, connected, `CUST_INTERLOCK`, and `CONVEY_FAULT_CLEAR` (r17: control power, no blower aux or HIHI, weights valid, no filter high, SPG in state 0 or 1).
- `r93/r94` first convey of a two-hopper campaign (`LAST_CONVEY_HOPPER` = 0).
- `r95` TRANS 2 → state 2.

If the expected hopper is not ready, the PLC **waits** for it (strict alternation) and shows why in `WAIT_REASON`.

### 6.7 Pre-convey settle (state 2 → 3/4)

`r114–r117` require the active hopper weight to stay within ±`WEIGHT_STABILITY_BAND_SP` for `WEIGHT_STABILITY_TIME_SP`. Then `r118` (SCH01) stores `SCH01_PRECONVEY_WT`, TRANS 3 → state 3; `r119` for SCH02 → state 4. `WAIT_REASON` = 13.

### 6.8 Convey and purge (states 3/4, SPG 1 → 6)

1. `BLENDER_XFR r145` sets `SPG_BLP_XFR.Enabled` (state 3/4, no recovery, not paused, `CONFIG_VALID`, no abort; or abort pending and abort purge not complete). `r162/r163` set `CONVEY_LANE1_CALL` / `CONVEY_LANE2_CALL`.
2. `UTILITY r20` `aa_CALL_signal` → SPG call timer `[0]` (r22).
3. SPG 0 → 1 → 2 (position). Devices: route pinch (VLV09 for SCH01→BDR01), VLV03 isolation, BFV02 convey air, blender inlet VLV11, blender dust X02VLV01 and X02VLV03, SCH01 vent open, SCH02 inlet closed. `Devices/Valves r0–r2` must prove `CONVEY_DEFAULT_VALVES_OK`, `CONVEY_BDR_VALVES_OK`, `CONVEY_SCH_VALVES_OK`. Pinch valves have no switches, so only their **commands** are checked.
4. SPG 2 → 3: blower X01BLP01 and dilute fan X01FAN01 start. Airflow timer `[2]`.
5. SPG 3 → 4: ALK03 discharge rotary runs at `X01ALK03_VFD.CMD_SPD.HA_SP`; X01SCH04 Solimar pads pulse. No-weight-change monitor (`TIMERS[9]`, `SP[10]`).
6. Hopper reaches empty weight → `aa_conditions_stopping_xfr` → SPG 4 → 5 purge; rotary stops, blower keeps running for `TIMERS_PRE[3]`.
7. High pressure (HIHI for `[4]`) → state 6 recovery; returns to 4 after `[5]`; fault if longer than `[8]`.
8. Purge done → SPG TRANS 8 → state 1. `BLENDER_XFR r121` TRANS 5 → state 5.

**Indicators:** `SPG_BLP_XFR.STATE_WORD`, `ACTIVE_CONVEY_HOPPER`, `X01BLP01_PT` pressure, hopper weight dropping.

### 6.9 Post-convey accounting and next turn (state 5 → 1)

- `r122–r124` settle again; `r125` stores `SCH01_POSTCONVEY_WT` and `SCH01_DELIVERED_DELTA_WT` = pre − post.
- `r126` credits `SCH01_CAMPAIGN_WT`, `CAMPAIGN_WEIGHT`, `SCH01_CONVEY_COUNT` if delta ≥ `MIN_VALID_DELIVERED_WT_SP` (final charge: any positive delta); otherwise zeroes the delta. `ACCOUNT_DONE` prevents double credit. SCH02: r127/r128.
- `r129` TRANS 7. `r130/r131`: emptied hopper drops transfer-ready and hands the turn to the other hopper if it has work; a hopper still above empty keeps transfer-ready and keeps the turn (incomplete convey).
- `r132` clears `ACTIVE_CONVEY_HOPPER`. State 1.

**Operator next step:** BAG LOADED on the BBU whose bag was emptied (`WAIT_REASON` 3/4).

### 6.10 Pause (SOO "Stop") and Continue

| Operator | HMI writes | PLC |
|---|---|---|
| Stop | `SPG_BLP_XFR.Pause_PB` | `BLENDER_XFR r11`: latch `CAMPAIGN_PAUSED` (→ `OP_PAUSED`), clear `ACTIVE_REFILL_SOURCE`. If SPG is **not** conveying/purging (states 4/5), also latch `SPG_BLP_XFR.Paused` (SPG to 0 at once). If it is conveying, the rotary and pads stop (`OP_PAUSED`), the call drops, SPG purges, the partial delivery is accounted once, and the hopper keeps its turn |
| Continue | `SPG_BLP_XFR.Resume_PB` | `r18`: needs `CONFIG_VALID`, no abort; with recovery required, also `CONVEY_FAULT_CLEAR`. Clears pause, recovery and `SPG.Paused` |

`WAIT_REASON` = 11. Feeders, agitators, airlocks and pads are all gated by `OP_PAUSED` in Devices.

For a final-charge convey (Last Bag phase 4) interrupted by Pause or a fault, `r121` holds the campaign in state 3/4 until the hopper is actually empty, keeping the original pre-convey weight; after Continue, SPG restarts the same route.

### 6.11 Abort

| Step | Operator | HMI writes | PLC |
|---|---|---|---|
| 1 | Abort (confirm dialog) | `SPG_BLP_XFR.Abort_PB` | `r13`: latch `ABORT_PENDING`, `CAMPAIGN_PAUSED`; clear `SPG.Paused` so SPG may purge; latch recovery if `CONFIG_VALID` is false; stop refill. If conveying, SPG goes to purge (r6), rotary off |
| 2 | wait | | Purge completes → `ABORT_PURGE_COMPLETE` (r119), state returns to 1 |
| 3 | Accept | `SPG_BLP_XFR.Accept_PB` | `r14`: `ABORT_REASON` = 1. `r88` TRANS 6 once no convey/refill and SPG idle → history with `COMPLETED_SUCCESSFULLY` = 0 → idle |

Resume and Pause are ignored while abort is pending (r15). Hopper material is **not** declared transferred; clear it by the manual procedure before the next Start (the Start check requires the assigned hopper empty).

**Hard Stop / reset (`SPG_BLP_XFR.Stop_PB`, `SEQ_RST_PB`)** resets both machines to idle with no purge and no history. Keep it on a service screen; it is not the SOO Stop.

**Power loss (single campaign)** has the same effect as a hard reset: first scan (`S:FS`) sends `BLENDER_XFR` and `SPG_BLP_XFR` to idle and `LAST_BAG` to phase 0, with no history record. Paired lanes behave differently (section 8.2). See observation 11.

### 6.12 Last Bag (final quantity)

| # | Operator | HMI writes | PLC | `LAST_BAG.Wait_Reason` |
|---|---|---|---|---|
| F1 | Enter final quantity and (two-hopper campaign) final hopper, press LAST BAG | `LAST_BAG.Target_Entry` (lb), `LAST_BAG.Hopper` (1/2; PLC sets it for a one-hopper campaign, r7), `LAST_BAG.Request_PB` | `r2` converts PB to `Request_Cmd`. `r13` accepts (campaign active, no abort, `Entry_Valid`, BBU-fed selected hopper) → phase 1. `r14` on rejection sets `Request_Rejected` and `Reject_Reason` (1 no campaign/abort, 2 settings/target invalid, 3 hopper not usable). BAG LOADED windows close (r37/r38) | 1 |
| F2 | Finish each authorized normal bag with BAG EMPTY | `BBUn_Bag_Empty` | Bag counted without bag-change request (r36). Retained material with no bag is released automatically (`BLENDER_XFR r74/r75`). `r12` `Normal_Loads_Clear` when no bag active, nothing ready, selected hoppers empty, no convey/refill, SPG idle → phase 2 | 1 |
| F3 | Check destination/hopper/target, press CONFIRM | `LAST_BAG.Confirm_PB` (Cancel: `Cancel_PB` in phases 1–2) | `r17`: needs `Entry_Valid` and final hopper empty → copies `Target`, `Remaining` = target, phase 3 | 2 (3 if hopper not empty) |
| F4a | wait | | `r18–r21` capture stable `Start_Wt` | 4 |
| F4b | Hang final bag, press BAG LOADED | `BLENDER_XFR.BBU0n_BAG_LOADED_PB` | Arm window open for the final hopper's BBU only. Refill runs under `Fill_Permitted` (r39) toward `Fill_Target_Wt` = `Start_Wt` + (`Remaining` − `Cutoff_SP`, but at least half of `Remaining`, Proposed) | 5 then 6 |
| F4c | wait | | `r25` cutoff reached → `Fill_Target_Reached`; refill stops; `Settle_TMR` (r27); `Release` (r40) | 9 |
| F4 alt | High level or no flow before target | | `r26` `High_Level_Hold`; `r28` `Convey_Continue_Avail`. Operator: `LAST_BAG.Convey_Continue_PB` (Proposed), or BAG EMPTY then a new BAG LOADED on no flow, or Abort | 7 (no flow), 8 (stopped short) |
| F5 | wait | | `BLENDER_XFR r72/r73` latch transfer-ready on `Release`; `r30` phase 4; normal turn, convey to empty, purge, settled accounting | 10 |
| F6 | wait | | `r31` adds the delta to `Transferred`, recomputes `Remaining` (min 0) only for an emptied, non-aborted convey of the final hopper. `r32`: Remaining ≤ `Tolerance_SP` → phase 5, `Complete`; else back to phase 3 for another fill on the same retained bag | 11 when complete |

Completion: `r33` releases the partly used final bag (`BBU0n_BAG_ACTIVE` off, not counted). `BLENDER_XFR r85` `SOURCE_WORK_COMPLETE` (Last Bag complete, no bag active) + `r86` `HOPPERS_DRAINED` + `r87` → `CAMPAIGN_COMPLETE_READY` → TRANS 6 → history with `COMPLETED_SUCCESSFULLY` = 1 → idle.

**Displays required by the SOO:** `LAST_BAG.Target`, `.Transferred`, `.Remaining`, `.Fill_Progress`, `.Fill_Target_Wt`, `.Start_Wt`, `.Phase`, `.Wait_Reason`, `.High_Level_Hold`, `.Convey_Continue_Avail`, `.Complete`.

### 6.13 History

Committed in state 6 (r134–r136) into `BLENDER_XFR.CAMPAIGN_HISTORY[0..99]`, then `CAMPAIGN_INDEX` advances (wraps at 100). HMI browse: `CAMPAIGN_HIST_INC` / `CAMPAIGN_HIST_DEC` (ONS in `UTILITY r32/r33`), `CAMPAIGN_HIST_VIEW_INDX` (clamped 0–99 by r29), view copy `CAMPAIGN_HIST_VIEW_CURRENT` (r34). `CAMPAIGN_HIST_VIEW_SOURCE` selects the array r34 copies from: 0 single (`BLENDER_XFR`), 1 lane 1 (`DUAL_CAMPAIGN[0]`), 2 lane 2 (`DUAL_CAMPAIGN[1]`); other values show single (phase 18).

---

## 7. Walkthrough B: bag dump on SCH02 (single campaign)

Setup as section 6.1 with `SCH02_SELECTED` and `BAG_DUMP_SELECTED`. SCH02 is then fed only by BGD01; BBU02 is excluded (r1, r25, r67).

| # | Operator | HMI writes | PLC | Watch |
|---|---|---|---|---|
| 1 | Start | `SPG_BLP_XFR.Start_PB` | As 6.2 | `WAIT_REASON` 5 |
| 2 | Fill BGD01 manually (one or many bags) | | Discharge stays closed; `r50–r52` track stable BGD weight | `BGD01_WEIGHT` |
| 3 | Load Ready | `BLENDER_XFR.BGD_LOAD_READY_PB` | `r53` accepts if campaign active, BGD source, no load active, weight ≥ `BGD_MIN_LOAD_WT_SP` (after End: > `BGD_EMPTY_WT_SP`), stable, no abort, no BGD refill. `r55` latches `BGD_LOAD_ACTIVE`. Otherwise `r54` latches `BGD_LOAD_READY_REJECTED` | `BGD_LOAD_ACTIVE`, `BGD_LOAD_READY_REJECTED` |
| 4 | wait | | Refill source 3 → `SCH02_BGD_REFILL`: BGD03 pinch open, BGD02 discharge valve (only while ALK02 is stopped), BGD01 pads pulse, SCH06 inlet and SCH05 vent open. `r58` material seen; `r59–r63` BGD at empty weight for `BGD_EMPTY_TIME_SP` → load complete, `BGD_CAMPAIGN_WT` and `BGD_LOADS_COMPLETED` update. SCH02 is **not** released; loads accumulate | `SCH02_WEIGHT`, `BGD_LOADS_COMPLETED` |
| 5 | Repeat 2–3 as needed | | | |
| 6a | Convey now | `BGD_TRANSFER_PB` | `BGD_OPERATION r2` latches `BGD_TRANSFER_PENDING` (SCH02 not empty); `BLENDER_XFR r71` stops BGD refill; `r73` latches `SCH02_TRANSFER_READY` once BGD refill is off; `BGD_OPERATION r3` clears pending | `BGD_TRANSFER_PENDING` |
| 6b | or automatic | | SCH02 high level releases the convey (r73) and pauses BGD discharge with the load retained | |
| 7 | wait | | Convey and purge as 6.7–6.9; a retained BGD load resumes afterward | |
| 8 | End Operation | `BGD_END_PB` | `BGD_OPERATION r1` latches `BGD_END_REQUESTED`; `r4` auto-authorizes the final prepared load if BGD01 > empty weight; `BLENDER_XFR r75` releases SCH02 when BGD is empty | `BGD_END_REQUESTED` |
| 9 | wait | | `r85` `SOURCE_WORK_COMPLETE` (End + BGD empty + no load) and `r86` drained → history → idle | |

A mixed campaign (SCH01 from BBU01 + SCH02 from BGD01) needs **both** Last Bag complete and BGD End. Last Bag cannot be requested on SCH02 when it is BGD-fed (reject reason 3).

`BGD_STALL_ALM` (`Devices/X01BGD03 r6–r9`): discharge running with no weight loss → alarm, refill source 3 drops (r79). Reset with `SPG_BLP_XFR.Alarm_Reset_PB`.

---

## 8. Walkthrough C: paired (dual) campaigns

Fixed routes: lane index 0 = SCH01 → Blender 7 (config 1), lane index 1 = SCH02 → Blender 8 (config 5). Each lane is a full campaign with its own bag handshakes, Last Bag, Pause/Abort and 100-record history; the blower alternates between them.

### 8.1 Setup

| # | Operator | HMI writes | PLC |
|---|---|---|---|
| 1 | Enter both materials | `DUAL_CAMPAIGN[0].CAMPAIGN_MATERIAL`, `DUAL_CAMPAIGN[1].CAMPAIGN_MATERIAL` | |
| 2 | (Optional) bag dump for lane 2 | `DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED` | Copied to `DUAL_BGD_SELECTED` at setup |
| 3 | Connect SCH01→BDR01 and SCH02→BDR02 hoses, press Setup (this is also the hose acknowledgment) | `DUAL_SETUP_PB` | `DUAL_MODE_CONTROL r0` latches `DUAL_SETUP_REJECTED`; `r1` clears it and sets up if CIP/DRY off, vessels closed, SPG idle, single campaign not enabled and any previous pair ended: initializes both lane contexts, copies single-mode setpoints and Last Bag settings, sets hose confirmations (1 and 5), `DUAL_OWNER` 0, `DUAL_NEXT` 1, latches `DUAL_ACTIVE` |

From the next scan `MainRoutine` runs `DUAL_PRE`/`DUAL_DISPATCH` instead of `LAST_BAG`/`BLENDER_XFR`. Legacy `SPG_BLP_XFR.*_PB` production commands are cleared every scan (`DUAL_MODE_CONTROL r5`); only `SPG_BLP_XFR.Alarm_Reset_PB` remains shared. Material and lane-2 source are frozen until both lanes end (`DUAL_PRE r0/r6/r13`).

Commission settings in single mode before Setup: paired lanes only copy them.

### 8.2 Per-lane operation

| Action | HMI writes (lane i = 0 or 1) |
|---|---|
| Start | `DUAL_COMMAND[i].Start_PB` (needs lane `CONFIG_VALID`, `DUAL_CONTROL[i].Empty`, not already started/ended; once per pair) |
| Stop / Continue | `DUAL_COMMAND[i].Pause_PB` / `.Resume_PB` |
| Abort / Accept | `DUAL_COMMAND[i].Abort_PB` / `.Accept_PB` |
| BAG LOADED | lane 0 `DUAL_CAMPAIGN[0].BBU01_BAG_LOADED_PB`; lane 1 `DUAL_CAMPAIGN[1].BBU02_BAG_LOADED_PB` (Overview `BLENDER_XFR.BBU0n_BAG_LOADED_PB` also bridged by `DUAL_PRE` r14–r15) |
| BAG EMPTY | lane 0 `DUAL_CONTROL[0].BBU1_Bag_Empty`; lane 1 `DUAL_CONTROL[1].BBU2_Bag_Empty` (Overview `BBU1/2_Bag_Empty` also bridged by `DUAL_PRE` r14–r15) |
| Last Bag | `DUAL_LAST_BAG[i].Target_Entry`, `.Request_PB`, `.Confirm_PB`, `.Convey_Continue_PB`, `.Cancel_PB` |
| Lane-2 BGD | `DUAL_CAMPAIGN[1].BGD_LOAD_READY_PB`, `DUAL_CONTROL[1].BGD_Transfer_PB`, `.BGD_End_PB` (Overview `BLENDER_XFR.BGD_LOAD_READY_PB`, `BGD_TRANSFER_PB`, `BGD_END_PB` also bridged by `DUAL_PRE` r15) |

The lane sequence is section 6/7 rung for rung (`DUAL_LANE_1` and `DUAL_LANE_2` keep BLENDER_XFR rung numbers), with these differences:

- Convey selection (`DUAL_LANE_1`/`DUAL_LANE_2` r91–r94) also needs `DUAL_CONTROL[i].Grant`.
- `DUAL_DISPATCH r0–r3`: when no lane owns the blower, `DUAL_NEXT` lane gets `DUAL_OWNER` if it is enabled, not paused, transfer-ready and SPG is idle. A lane that is **not running** (`ENABLED` off: not yet started, cancelled or ended) is skipped. A paused or not-ready running lane keeps its turn and the other lane waits (phase 18; before it, an unstarted lane also kept its turn).
- `r8/r13`: ownership is released only after an emptied convey's accounting (TRANS 7 with transfer-ready off) or the lane ends; the turn then passes to the other lane. A partial convey keeps the route.
- `DUAL_PRE r4/r5, r10/r11`: only the owner lane sees SPG states/transitions.
- `DUAL_DISPATCH r14–r30` build the `BLENDER_XFR` facade for Devices and SPG: refills from both lanes, owner's states, route and pause/abort bits.
- Refill: lanes are independent, so BBU01 and BBU02 **can** refill at the same time in paired mode (each lane has its own `ACTIVE_REFILL_SOURCE`).
- On power return, every enabled lane is paused (`DUAL_MODE_CONTROL r6`); press Continue on each lane after recovery.
- An unstarted lane can be cancelled with Abort then Accept (`r7–r10`), which marks it Ended without a history record.

Since phase 18 a single started lane runs on its own; cancelling the unused lane is optional (it marks the lane Ended so the pair can be exited or set up again).

### 8.3 Displays

`DUAL_ACTIVE`, `DUAL_OWNER` (0 none, 1 lane 1, 2 lane 2), `DUAL_NEXT`, `DUAL_SETUP_REJECTED`, per lane `DUAL_CAMPAIGN[i].HMI_STATE`, `.WAIT_REASON`, `.CAMPAIGN_PAUSED`, `.ABORT_REASON`, `.CAMPAIGN_WEIGHT`, `.CAMPAIGN_HISTORY[0..99]`, `.CAMPAIGN_INDEX`, `DUAL_CONTROL[i].Started` / `.Ended` / `.Empty`, `DUAL_LAST_BAG[i].*` as section 6.12. There is no PLC browse helper for paired history; the HMI must index `DUAL_CAMPAIGN[i].CAMPAIGN_HISTORY` directly within 0–99.

### 8.4 Exit

`DUAL_EXIT_PB` (`DUAL_MODE_CONTROL r3`): only with `DUAL_OWNER` 0 and either both lanes ended or neither started. Returns BLENDER_XFR to idle and clears `DUAL_ACTIVE`. CIP is unavailable until you exit.

---

## 9. Walkthrough D: wet CIP (`CIP_MODE`)

Fixed order: circuit 1 SCH01 hopper → 3 Blender 7 line → 2 SCH02 hopper → 4 Blender 8 line. Selected subsets keep that order. Circuit 5 (simultaneous) is no longer selected.

### 9.1 Starting conditions (`SPG_CIP r2` → `CIP_MODE.Available`)

- Campaign idle (`BLENDER_XFR.STATES.0`), SPG state 0/1, dry not enabled, `CIP_VESSELS_CLOSED_OK` (r0: vessels not opened manually, VLV11/VLV12 not commanded, X02VLV01/02 closed, both blender OK-to-start switches made), `WEIGHTS_VALID`.
- Each included hopper at or below its Empty Hopper Weight. Line circuits also need the matching hopper empty.
- Line circuits (or All): wet hose confirmation `CIP_WET_HOSE_CONFIRMED` for the current selection.
- Hopper circuits (or All): `CIP_ALK03_SPEED_SP` / `CIP_ALK04_SPEED_SP` > 0. **Both are 0 in the export, so hopper and All wet CIP are unavailable until commissioned.**

### 9.2 Sequence

| # | Operator | HMI writes | PLC (`SPG_CIP`) | Watch |
|---|---|---|---|---|
| 0 | SOP prep (material removed, SCH01→BDR01 and SCH02→BDR02 hoses, water/drains) | | | |
| 1 | Select circuits | `CIP_MODE.SCH01_Include`, `.SCH02_Include`, `.BDR01_Line_Include`, `.BDR02_Line_Include` or `.All_Circuits_Select` | `UTILITY r48` builds `CIP_WET_HOSE_SELECTION` | |
| 2 | Confirm hoses (line/All only) | `CIP_WET_HOSE_CONFIRM_PB` | `UTILITY r49` latches `CIP_WET_HOSE_CONFIRMED` + snapshot; `r50` invalidates on selection change, first scan or TRANS 0 | `CIP_WET_HOSE_CONFIRMED` |
| 3 | Start | `CIP_MODE.Start_PB` | `r3`: if Available, latch `Enable`, record `All_Circuits_Run`, → state 1. PB always cleared | `CIP_MODE.STATES`, `OPERATION_MODE` 3 |
| 4 | wait | | `r4` picks `ACTIVE_CIRCUIT` → state 2 (position). `r6` `CIRCUIT_VALVES_OK` per matrix below, blower must be off. `r34` settle timer `TIMERS_PRE[0]` → state 3 | `ACTIVE_CIRCUIT`, `CIRCUIT_VALVES_OK` |
| 5 | Open the manual water valve, press Water On | prompt `CIP_MODE.Water_On_Ack_HMI` (r8); write `CIP_MODE.Water_On_Ack_PB` | `r9`: valves OK → state 4 | |
| 6 | wait | | `r35` wash/flush timer (`<circuit>_Flush_Time`), `Flush_Time_Remaining` → state 5 (r10) | `Flush_Time_Remaining` |
| 7 | Close the water valve (and pump off), press Water Off | prompt `CIP_MODE.Water_Off_Ack_HMI` (r11); write `CIP_MODE.Water_Off_Ack_PB` | `r12` latch `WATER_OFF_OK`. Line circuit: VLV03/05 and BFV01/03 now open. `r13` drain proven open → `r15/r16` drain timer (`<circuit>_Drain_Dwell_Time`) → drain commanded closed → `r14` closed proven → `r17` circuit Done → state 1 | `WATER_OFF_OK`, `DRAIN_TIME_DONE` |
| 8 | Repeat for the next circuit | | | |
| 9 | Acknowledge completion | `CIP_MODE.Complete_Ack_PB` | All Done → state 6 (`Complete`); ack → TRANS 0 → idle | `CIP_MODE.Complete` |

Wet valve schedule as implemented (`SPG_CIP r6` and Device rungs):

| Circuit | Commanded open / running | Must be proven closed / off |
|---|---|---|
| 1 SCH01 hopper | SCH01 dust vent; BFV01 drain (until drain time done); ALK03 at `CIP_ALK03_SPEED_SP` in states 3–5 | SCH02 inlet, SCH03 air, BFV02 convey air, VLV03, VLV09, VLV07/08, VLV01 outlet, VLV11, X02VLV01, blower |
| 3 Blender 7 line | VLV09 route, VLV01 outlet; after Water Off: VLV03 + BFV01 drain | SCH01 vent, SCH02 inlet, SCH03, BFV02, VLV07/08, VLV11, X02VLV01, blower |
| 2 SCH02 hopper | SCH05 vent; BFV03 drain; ALK04 at `CIP_ALK04_SPEED_SP` | Mirror of circuit 1 |
| 4 Blender 8 line | VLV10, VLV02; after Water Off: VLV05 + BFV03 | Mirror of circuit 3 |

Stop and faults:

- `CIP_MODE.Stop_PB` (or any nonzero `Fault_Code`) latches `CIP_WET_STOP_REQUESTED` (r1). From states 2–4 it goes to state 5: the operator still acknowledges Water Off and the drain completes; then TRANS 0 to idle. The circuit is **not** marked done.
- `Fault_Code`: 1 positioning timeout (state 2), 2 drain did not prove open, 3 drain did not prove closed (timeout `TIMERS_PRE[3]`), 4 valve proof lost in states 3/4. Cleared by `SPG_BLP_XFR.Alarm_Reset_PB` or a new start.
- There is no PLC output for the hopper CIP water valves or X01VLV04/X01VLV06; the acknowledgments are the operator's word.

---

## 10. Walkthrough E: dry (`CIP_DRY`)

Same order (1, 3, 2, 4). Started separately after wet CIP and the SOP water-removal check.

### 10.1 Starting conditions (`SPG_CIP r40` → `CIP_DRY.Available`)

As wet, plus: line circuits need `CIP_LINE_DRY_RELEASED` = 1 (engineering release; **0 in the export** pending the hopper backflow-path confirmation) and the dry hose confirmation `CIP_DRY_HOSE_CONFIRMED` (`UTILITY r37–r40`, `CIP_DRY_HOSE_CONFIRM_PB`). Hopper circuits need the cleaning speeds > 0.

### 10.2 Sequence

| # | Operator | HMI writes | PLC |
|---|---|---|---|
| 1 | Select circuits | `CIP_DRY.SCH01_Include`, `.SCH02_Include`, `.BDR01_Line_Include`, `.BDR02_Line_Include`, `.All_Circuits_Select` | |
| 2 | Confirm hoses (line/All) | `CIP_DRY_HOSE_CONFIRM_PB` | `CIP_DRY_HOSE_CONFIRMED` |
| 3 | Start | `CIP_DRY.Start_PB` | `r41` → state 1, `Enable`; `r42` select circuit → state 2 |
| 4 | wait | | `r44` `CIRCUIT_VALVES_OK`; `r61` settle → state 3 |
| 5 | wait | | State 3: X01BLP01 + X01FAN01 run (Devices r4) while valves OK, `Fault_Code` = 0, no Stop. Hopper circuit also runs its discharge rotary. `r62` dry timer counts only with both motors proven running |
| 6 | wait | | `r46` circuit Done → state 4 (motors drop, path held); `r66` once blower and fan feedback are off → TRANS 7 → state 1 → next circuit |
| 7 | Acknowledge | `CIP_DRY.Complete_Ack_PB` | State 6 → idle |

Dry valve schedule (`r44`):

| Circuit | Open / running | Closed |
|---|---|---|
| 1 SCH01 hopper | SCH01 vent, SCH03 hopper air, ALK03 rotary, blower/fan | SCH02 inlet, BFV02, BFV01, VLV03, VLV09, VLV01, VLV11, X02VLV01, VLV07/08 |
| 3 Blender 7 line | BFV02 convey air, VLV03, VLV09, VLV11 blender inlet, X02VLV01 blender dust, blower/fan | SCH01 vent, SCH02 inlet, SCH03, BFV01, VLV01 |
| 2 / 4 | Mirror on SCH05/SCH07/ALK04/BFV04/VLV05/VLV10/VLV12/X02VLV02 | |

X02FAN01 (dust collector) is not commanded by drying.

Stop and faults: `CIP_DRY.Stop_PB` latches `CIP_DRY_STOP_REQUESTED` (r39); `r65` jumps to state 4 so motors drop while the outlet path is held; TRANS 0 after both motor feedbacks are off. `Fault_Code` 1 positioning timeout, 4 valve proof lost in state 3, 5 blower/fan feedback missing in state 3. A dry fault does **not** auto-request Stop (unlike wet); motors drop by their interlock and the dry timer pauses until `Alarm_Reset_PB`.

### 10.3 Manual blender vessel cleaning

`CIP_MODE.BDR01_Start_PB` / `.BDR01_Stop_PB` (also `CIP_DRY.BDR01_*`; BDR02 equivalents) latch/unlatch `CIP_BDR01_VESSEL_OPEN` (`SPG_CIP r22/23, r51/52`) only when production, SPG, CIP and DRY are idle. It opens VLV11, X02VLV01, X02VLV03 (and VLV12, X02VLV02, X02VLV04, X01CIP01, X01CIP02 for BDR02). The exact approved valve set is still an open item.

---

## 11. Production device command summary

| Device | Commanded when (Auto) |
|---|---|
| X01ALK01 / ALK02 feeders, BBU agitators, BBU04/08 | `SCH01_REFILL` / `SCH02_REFILL`, not paused |
| X01SCH02 / SCH06 inlet | Lane refill (SCH06 also BGD refill) |
| X01SCH01 / SCH05 vent | Lane refill or lane convey call; wet/dry hopper circuit |
| X01SCH03 / SCH07 hopper air | Dry hopper circuit only |
| X01SCH04 / SCH08 pads | Lane call + SPG state 4, not paused (pulsed) |
| X01ALK03 / ALK04 rotary | Lane call + SPG state 4 + VLV03/05 commanded + not paused; wet hopper states 3–5; dry hopper state 3 |
| X01ALK03 / ALK04 seal purge (FYO) | ALK03: lane call + SPG 3/4 (+ delay). ALK04: lane call + SPG 3/4/5/6 (+ delay) |
| X01BFV02 / BFV04 convey air | SPG 2–6 + lane call (route codes with that hopper); dry line circuit |
| X01VLV03 / VLV05 isolation | `SPG.Enabled` + lane call; wet line drain; dry line circuit |
| Route pinch VLV07/08/09/10 | `SPG.Enabled` + lane call + route code; wet/dry line circuit (VLV09/10) |
| X01VLV11 / X02VLV01 / X02VLV03 (BDR01 side) | `SPG.Enabled` + config 1–3; BDR01 vessel open; (VLV11, X02VLV01) dry line circuit 3 |
| X01VLV12 / X02VLV02 / X02VLV04 / X01CIP01 / X01CIP02 (BDR02 side) | `SPG.Enabled` + config 4–6; BDR02 vessel open; (VLV12, X02VLV02) dry circuit 4 |
| X01BLP01 / X01FAN01 | SPG 3–6, not paused; dry state 3 with valves OK, no fault, no Stop |
| X02FAN01 dust collector | `START_DUST_COLLECTION` off-delay |
| BGD01 pads / BGD02 / BGD03 | `SCH02_BGD_REFILL` (BGD02 only with ALK02 stopped; BGD01/03 not paused) |
| X01BFV01 / BFV03 drains | Wet hopper circuit until drain done; wet line circuit state 5 after Water Off until drain done |
| X01VLV01 / VLV02 outlet | Wet line circuit |

---

## 12. HMI tag list

### 12.1 Operator commands (momentary; PLC clears)

| Area | Tags |
|---|---|
| Single campaign | `SPG_BLP_XFR.Start_PB`, `.Pause_PB`, `.Resume_PB`, `.Abort_PB`, `.Accept_PB`, `BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB` |
| Bags | `BLENDER_XFR.BBU01_BAG_LOADED_PB`, `.BBU02_BAG_LOADED_PB`, `BBU1_Bag_Empty`, `BBU2_Bag_Empty` |
| Last Bag | `LAST_BAG.Request_PB`, `.Confirm_PB`, `.Convey_Continue_PB`, `.Cancel_PB` |
| Bag dump | `BLENDER_XFR.BGD_LOAD_READY_PB`, `BGD_TRANSFER_PB`, `BGD_END_PB` |
| Paired | `DUAL_SETUP_PB`, `DUAL_EXIT_PB`, `DUAL_COMMAND[i].Start_PB/.Pause_PB/.Resume_PB/.Abort_PB/.Accept_PB`, `DUAL_CAMPAIGN[0].BBU01_BAG_LOADED_PB`, `DUAL_CAMPAIGN[1].BBU02_BAG_LOADED_PB`, `DUAL_CONTROL[0].BBU1_Bag_Empty`, `DUAL_CONTROL[1].BBU2_Bag_Empty`, `DUAL_LAST_BAG[i].*_PB`, `DUAL_CAMPAIGN[1].BGD_LOAD_READY_PB`, `DUAL_CONTROL[1].BGD_Transfer_PB/.BGD_End_PB` (Overview BBU/BGD PBs also bridged in `DUAL_PRE` r14–r15) |
| Wet CIP | `CIP_MODE.Start_PB`, `.Stop_PB`, `.Water_On_Ack_PB`, `.Water_Off_Ack_PB`, `.Complete_Ack_PB`, `CIP_WET_HOSE_CONFIRM_PB` |
| Dry | `CIP_DRY.Start_PB`, `.Stop_PB`, `.Complete_Ack_PB`, `CIP_DRY_HOSE_CONFIRM_PB` |
| Vessel cleaning | `CIP_MODE.BDR01_Start_PB/.BDR01_Stop_PB/.BDR02_Start_PB/.BDR02_Stop_PB` (and `CIP_DRY.*` duplicates) |
| Shared | `SPG_BLP_XFR.Alarm_Reset_PB`, `all_to_auto`, `all_to_manual`, `CAMPAIGN_HIST_INC`, `CAMPAIGN_HIST_DEC` |
| Service only | `SPG_BLP_XFR.Stop_PB`, `.SEQ_RST_PB`, `DUAL_COMMAND[i].Stop_PB/.SEQ_RST_PB` (hard reset, no purge, no history) |

### 12.2 Operator selections and entries (maintained)

`BLENDER_XFR.BLENDER_CONFIG`, `.SCH01_SELECTED`, `.SCH02_SELECTED`, `.BAG_DUMP_SELECTED`, `.CAMPAIGN_MATERIAL`; `LAST_BAG.Target_Entry`, `.Hopper`; `DUAL_CAMPAIGN[i].CAMPAIGN_MATERIAL`, `DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED`, `DUAL_LAST_BAG[i].Target_Entry`; `CIP_MODE.*_Include`, `.All_Circuits_Select`; `CIP_DRY.*_Include`, `.All_Circuits_Select`; `CAMPAIGN_HIST_VIEW_INDX`.

### 12.3 Supervisor / engineering settings

`X01SCH01_LDC01.EMPTYALM.SP`, `X01SCH02_LDC01.EMPTYALM.SP`; `BLENDER_XFR.WEIGHT_STABILITY_BAND_SP`, `.WEIGHT_STABILITY_TIME_SP`, `.MIN_VALID_DELIVERED_WT_SP`, `.RESIDUAL_WT_SP`, `.BBU_STALL_BAND_SP`, `.BBU_STALL_TIME_SP`, `BBU_MIN_DELIVERY_WT_SP`, `.BGD_MIN_LOAD_WT_SP`, `.BGD_EMPTY_WT_SP`, `.BGD_EMPTY_TIME_SP`, `.BGD_MIN_DELIVERY_WT_SP`, `.BGD_STALL_BAND_SP`; `X01ALK03_VFD.CMD_SPD.HA_SP`, `X01ALK04_VFD.CMD_SPD.HA_SP`; `LAST_BAG.Max_Qty_SP`, `.Cutoff_SP`, `.Settle_Time_SP`, `.Tolerance_SP`; `SPG_BLP_XFR.TIMERS_PRE[0..11]`, `.SP[10]`; `CIP_MODE.TIMERS_PRE[0]`, `[3]`, `<circuit>_Flush_Time`, `<circuit>_Drain_Dwell_Time`; `CIP_DRY.TIMERS_PRE[0]`, `[3]`, `<circuit>_Flush_Time` (dry time); `CIP_ALK03_SPEED_SP`, `CIP_ALK04_SPEED_SP`, `CIP_LINE_DRY_RELEASED`; device HOA and alarm setpoints. Engineering configuration (not operator): `HOSE_SWITCHES_INSTALLED`, `BBU_SWITCHES_INSTALLED`, `ALK_ZS_INSTALLED`.

### 12.4 Indicators (read only)

| Area | Tags |
|---|---|
| Readiness | `BLENDER_XFR.CONFIG_VALID`, `.SEQUENCE_SETPOINTS_VALID`, `.WEIGHTS_VALID`, `.CONVEY_CONFIG`, `.HOSE_LINEUP_CONFIRMED`, `.HOSE_LINEUP_CONFIRMED_CONFIG`, `.SCH01_CONNECTED`, `.SCH02_CONNECTED`, `SCH01_EMPTY`, `SCH02_EMPTY`, `CAMPAIGN_HOPPERS_EMPTY`, `OPERATION_MODE`, `X01SCH01_X01BDR01_VISIBILITY`, `X01SCH02_X01BDR01_VISIBILITY`, `X01SCH01_X01BDR02_VISIBILITY`, `X01SCH02_X01BDR02_VISIBILITY` |
| Campaign | `BLENDER_XFR.HMI_STATE`, `.WAIT_REASON`, `.CAMPAIGN_ACTIVE`, `.ENABLED`, `.ACTIVE_CONVEY_HOPPER`, `.NEXT_HOPPER`, `.ACTIVE_REFILL_SOURCE`, `.CAMPAIGN_PAUSED`, `.ABORT_PENDING`, `.ABORT_REASON`, `ABORT_PURGE_COMPLETE`, `.CONVEY_RECOVERY_REQUIRED`, `SPG_BLP_XFR.STATE_WORD` |
| Bags | `.BBU01_BAG_ACTIVE`, `.BBU02_BAG_ACTIVE`, `.BBU0n_MATERIAL_SEEN`, `.BBU0n_NO_FLOW`, `.BBU0n_BAG_CHANGE_REQUIRED`, `.BBU_BAGS_COMPLETED`, `X01SCH0n_LS_LSH` high level |
| Weights | `.SCH01_WEIGHT`, `.SCH02_WEIGHT`, `.BGD01_WEIGHT`, `.SCHnn_PRECONVEY_WT`, `.SCHnn_POSTCONVEY_WT`, `.SCHnn_DELIVERED_DELTA_WT`, `.SCHnn_CAMPAIGN_WT`, `.CAMPAIGN_WEIGHT`, `.SCHnn_CONVEY_COUNT` |
| Bag dump | `.BGD_LOAD_ACTIVE`, `.BGD_LOAD_READY_REJECTED`, `.BGD_LOADS_COMPLETED`, `.BGD_CAMPAIGN_WT`, `BGD_TRANSFER_PENDING`, `BGD_END_REQUESTED`, `BGD_STALL_ALM.A`, `HMI_BITS.0/.1` |
| Last Bag | `LAST_BAG.Phase`, `.Wait_Reason`, `.Target`, `.Transferred`, `.Remaining`, `.Fill_Progress`, `.Fill_Target_Wt`, `.Start_Wt`, `.Hopper_Empty`, `.Entry_Valid`, `.Settings_Valid`, `.High_Level_Hold`, `.Convey_Continue_Avail`, `.Request_Rejected`, `.Reject_Reason`, `.Complete` |
| History | `BLENDER_XFR.CAMPAIGN_INDEX`, `CAMPAIGN_HIST_VIEW_SOURCE` (HMI writes 0/1/2), `CAMPAIGN_HIST_VIEW_CURRENT`, `BLENDER_XFR.CAMPAIGN_HISTORY[]` |
| Paired | Section 8.3 |
| Wet CIP | `CIP_MODE.STATES`, `.Available`, `.Enable`, `.Active`, `.ACTIVE_CIRCUIT`, `.CIRCUIT_VALVES_OK`, `.Water_On_Ack_HMI`, `.Water_Off_Ack_HMI`, `.WATER_OFF_OK`, `.DRAIN_TIME_DONE`, `.Flush_Time_Remaining`, `.Fault_Code`, `.Complete`, `.<circuit>_Done`, `CIP_WET_HOSE_CONFIRMED`, `CIP_WET_STOP_REQUESTED`, `CIP_VESSELS_CLOSED_OK` |
| Dry | `CIP_DRY.*` equivalents, `CIP_DRY_HOSE_CONFIRMED`, `CIP_DRY_STOP_REQUESTED` |
| Clock | `CURRENT_DATE_TIME`, `CUR_DATE_TIME` |

Pinch valves (VLV03/05/07–12, BGD03) have no position switches: show them as "commanded open/closed", not proven.

---

## 13. Orphan and legacy tag review

Method: every controller and program tag in `Adjuvants_current_tags.csv` was checked against every ladder rung (routines and Devices/Mapping; AOI internals excluded) for reads and writes, and against the HMI contract. UDT members were checked with `tools/adjuvants_udt_usage.py`. External HMI reads are invisible to this check, so "no ladder reference" means "orphan candidate", not "safe to delete". Removing tags or UDT members is an offline structural change; check the HMI project first.

### 13.1 No ladder reference at all

| Tag | Type | Assessment |
|---|---|---|
| `Chris_Test`, `steve_test1`, `steve_test2`, `steve_test_1`, `Steve_test_6`, `TEST_DINT` (Mapping), `Device_States` (Mapping) | scratch | Test leftovers. Remove after confirming no HMI binding |
| `X01ALK03_M`, `X01ALK03_MCY`, `X01ALK04_M`, `X01ALK04_MCY` | SPG_DO/DI | Superseded by the VFD structures (`X01ALK03_VFD.M`, `.MCY`). Likely orphans; confirm no HMI faceplate uses them |
| `aa_blower_aux`, `aa_convey_valve_proofs`, `ab_STATE_PLACE_HOLDER` | BOOL | Unused helper bits |
| `BLP_NO_WEIGHT_MONITOR_ACTIVE`, `BLP_PRESSURE_CONFIG_OK` | BOOL | Left from the superseded target-pressure/deadband concept (SPG r3 comment still mentions "pressure config") |
| `BLENDER_XFR_BGD_STALL_ALM` | BOOL | Superseded by `BGD_STALL_ALM` |
| `SCH01_DRY_RUN`, `SCH01/02_SCALE_CONNECTION_OK`, `SCH01/02_SCALE_ENTRY_STATUS` | | Unused; scale validity now comes from `LDC01.COMM.Fault` |
| `X02FLT01_HIGH_LEVEL`, `X02FLT01_HIGH_LEVEL_BANNER` | BOOL | Unused; logic uses `X02FLT01_LS_LSH.ALM.A` and `DUST_HIGH_LEVEL_STOP_ACTIVE`. Possibly an HMI banner; check |
| `PLC_INFO` | SPG_PLC_INFO | Template structure with nothing populating it. Check HMI diagnostics screen |
| `*_TRACE_RECORD_COUNT` (4, MainProgram) | DINT | Not wired to the trace AOIs |

### 13.2 Written by ladder, never read by ladder (HMI display or orphan)

| Tag | Assessment |
|---|---|
| `OPERATION_MODE`, `HMI_BITS`, `CURRENT_DATE_TIME`, `CUR_DATE_TIME`, `CAMPAIGN_HIST_VIEW_CURRENT`, `DUAL_SETUP_REJECTED` | HMI displays; keep |
| `X00PNL01`, `X01BDR01_ZS`, `X01BDR02_ZS` (HMI device text) | Only touched by all-to-auto/manual; keep if HMI faceplates exist |
| `aa_hi_press_switch` | Duplicate of `aa_high_pressure_alm` (`UTILITY r2/r3`); orphan candidate |

### 13.3 Read by ladder, never written by ladder

These must be HMI/engineering inputs or are effectively constants: `HOSE_SWITCHES_INSTALLED`, `BBU_SWITCHES_INSTALLED`, `ALK_ZS_INSTALLED`, `CIP_LINE_DRY_RELEASED`, `CIP_ALK03_SPEED_SP`, `CIP_ALK04_SPEED_SP`, `LineStatus_Convey` (status color constant), `ZZ_ALARM_INDICATION`, trace enables, `sim_timer_update_val`. Spare `ab_Spare_DI/DO` are I/O placeholders. `aa_STATE_PLACE_HOLDER` is only used as a dummy contact in the ALK03/04 SIM amp rungs (r42/r41) and is never set, so those SIM branches never execute.

### 13.4 Members retained only for compatibility or history

| Member | Status |
|---|---|
| `BLENDER_XFR.BBU_BAGS_REQUESTED`, `.BBU_BAGS_UNASSIGNED` | No longer limit the campaign. Still copied at Start, written to history, and read by the legacy (non-plant) SIM rungs 156–160 and SIM_TEST. Do not ask for them on the HMI |
| `BLENDER_XFR.BGD_LOADS_REQUESTED` | History and SIM only; no longer a stopping budget |
| `BLENDER_XFR.BBU01/02_DOOR_OPEN_SEEN` | Still used: it is the "new bag loaded after a change" latch in no-switch mode (r38) |
| Unreferenced `SPG_BLENDER_XFR` members: `CONVEY_CONFIG_VALVES_OK`, `SCH01/02_REFILL_END_WT`, `LAST_REFILL_SOURCE`, `BGD_REFILL_UPDATE_DONE`, `HOSE_CONNECTION_ACK`, `SCH02_BGD_CYCLE_ACTIVE`, `BGD_REFILL_STARTED`, `BGD_STALL_WT_HIGH`, `BBU01/02_STALL_OS` | Orphan candidates in the UDT. A UDT edit is an offline change; low value unless the HMI is being rebuilt anyway |
| `SPG_CIP.CIP_VESSELS_CLOSED_OK` member | Unused; the controller tag `CIP_VESSELS_CLOSED_OK` is used instead |
| `SPG_SEQUENCE_LARGE`: `Available`, `STATE_PREV`, `PROCESS_ALARMS(_Rst)`, `STRINGS`, `ALM_HORN_HORN_SILENCED`, `ACTIVE_PROCESS_ALARM` | Template members; leave |

---

## 14. Review observations (no changes made)

Found while tracing; each needs engineering judgment before any edit.

| # | Observation | Location | Consequence | Suggested check |
|---|---|---|---|---|
| 1 | BAG LOADED and BAG EMPTY presses can be lost. The PB is read at r24/r36 and cleared at r40/r41 every scan. An HMI write that lands between those rungs is cleared before it is used. `LAST_BAG` avoids this with PB→Cmd at the top of the routine | `BLENDER_XFR r24–r41`, `DUAL_LANE_1`/`DUAL_LANE_2` same | Occasionally the operator has to press twice | Bench test rapid presses; consider the LAST_BAG PB→Cmd pattern |
| 2 | The PLC does not lock destination, hopper or BGD selections during a campaign. A change invalidates the hose confirmation (r6), which can only be re-confirmed in state 0 | `BLENDER_XFR r5/r6`, `UTILITY r13–r19` | Campaign cannot Resume or convey; only Abort recovers. An active convey faults (SPG r10) | HMI must disable those selectors while `BLENDER_XFR.ENABLED` |
| 3 | Seal-purge asymmetry: ALK03_FYO runs in SPG states 3/4, ALK04_FYO in 3/4/5/6 | `Devices/X01ALK03 r7`, `X01ALK04 r6` | One lane loses seal purge during purge/recovery | Confirm intent |
| 4 | X01CIP01 and X01CIP02 both open for BDR02 routes (config 4–6, BDR02 vessel). Every other pair splits BDR01/BDR02 | `Devices/X01CIP01 r4`, `X01CIP02 r4` | Possible copy error; X01CIP01 may never open for BDR01 | Check P&ID |
| 5 | Wet Stop pressed between circuits (state 1) still selects the next circuit, then forces Water Off acknowledgment and a full drain on a circuit that never got water | `SPG_CIP r1, r4, r10` | Nuisance, extra cycle time | Decide if Stop in state 1 should go straight to idle |
| 6 | Dry faults do not request Stop (wet does). Motors drop by interlock and the sequence holds in state 3 until Alarm Reset | `SPG_CIP r39, r47–r50` | Different recovery behavior between wet and dry | Document in SOP or align |
| 7 | Paired mode: an unstarted lane kept its turn, so a single running lane stalled | `DUAL_DISPATCH r0–r3` | Operator confusion | **Fixed in phase 18** (turn skip on `XIO(ENABLED)`). Still show `DUAL_NEXT`: a paused lane holds the turn by design |
| 8 | Open engineer notes remain in comments: "!!!!! ?? !!!!!" on `UTILITY r5`, and "Need to review this one; not sure I want X02FAN01 as a condition" on `BLENDER_XFR r77` | | Unresolved intent | Resolve or remove the note |
| 9 | Device descriptions on X01ALK03/04 and X01SCH01–08 say "BBU1/BBU2 airlock/valve" | tag descriptions | Misleading in Studio and HMI alarm text | Cosmetic rename of descriptions |
| 10 | In single mode only one refill source runs at a time, and every refill needs X02FAN01 proven running | `BLENDER_XFR r77–r81` | Throughput, not a defect. Paired mode lanes refill independently | Awareness |
| 11 | Power loss behaves differently by mode (already KNOWN_ISSUES V2). Single campaign: first scan resets `BLENDER_XFR` to idle with no history and `LAST_BAG` to phase 0, so progress and the final target are lost. Paired: lanes pause and retain context (`DUAL_MODE_CONTROL r6`) | `BLENDER_XFR r0`, `LAST_BAG r0` | After a power dip mid-campaign in single mode, the operator must clear hopper material and start a new campaign; the record of the interrupted one is gone | Decide whether single mode should retain like paired mode (SOO section 4) |

---

## 15. HMI-driven simulation (bench use)

For testing these walkthroughs without the plant. Engineering only.

1. On an isolated controller, set `SIM_ENABLED` = 1 and `SIM_TEST.Engineer_Permit` = 1. Physical outputs are suppressed in `Mapping/Panel_1_DO`; load cells and the blower PT read `.SIM.Value`.
2. Optional: `SIM_LOAD_BASELINE_PB` loads documented test setpoints (all sequences idle).
3. `SIM_HMI_PREP_PB` starts a session (`SIM_HMI_SESSION`): clears simulated weights/faults, sets bag masses to 200. Watch `SIM_HMI_PREP_OK`, `SIM_HMI_ACTIVE`, `SIM_PLANT.Active`.
4. Set starting hopper weights (`X01SCH0n_LDC01.WT.SIM.Value`) and `SIM_ACTIVE_CASE.BBU0n_Bag_Mass` / `.BGD_Load_Mass`. Adjust `SIM_PLANT.Fill_Rate_Per_s`, `.Convey_Rate_Per_s`, `.Hopper_Capacity`, `.Hopper_High_SP`.
5. Drive the real sequence with the real HMI tags from sections 6–10. `SIM_TEST_PLANT` (Mapping) supplies feedback. `SIM_HMI_LOAD_BGD_PB` places a simulated BGD load.
6. Fault injection: `SIM_PLANT.Forced_Faults` bitmask.
7. `SIM_HMI_END_PB` ends the session (idle only). First scan always clears SIM.

`SIM_TEST_RUNNER`, `SIM_TEST_DRIVER`, `SIM_TEST_SETUP`, `SIM_TEST_ASSERT`, `SIM_TEST_RESULTS` form an autonomous regression suite (`SIM_TEST.Enable`); they are not part of operation and do not run while an HMI session is active.
