# Adjuvants reconciliation and implementation review — 2026-09-29

**Implementation update:** This document is the original execution plan and static baseline, not a live description of the edited L5X. The engineer's later 2026-09-29 instruction resolved no-switch hose and BBU operation, Pause/Abort, fixed airlock Hz, HMI SIM and history depth. `IMPLEMENTATION_PROGRESS_2026-09-29.md` records the actual current edits and verification. `../docs/HMI_PLC_CONTRACT.md` and `OFFLINE_STRUCTURAL_CHANGE_PACKAGE_2026-09-29.md` hold the HMI and pending combined offline contract. Findings D01–D12 below should be read against that progress register before proposing another edit.

## 1. Executive summary

**Current implementation.** The current controller export implements one destination blender per campaign, SCH01 and/or SCH02 selection, fixed BBU01→SCH01 and BBU02/BGD01→SCH02 sources, a single `ACTIVE_CONVEY_HOPPER`, alternating `NEXT_HOPPER` scheduling, stable pre/post hopper weighing, and a shared `SPG_BLP_XFR` convey/purge sequence. Opposite-hopper refill can overlap a convey, but refill of the active convey hopper is inhibited. Wet and dry CIP are separate state machines in `SPG_CIP`.

**Fit to requested operation.** The flexible normal-campaign architecture is substantially present. Direct Discharge Bypass is absent. Physical-bag accounting in the no-BBU-switch path does not match the stated physical-bag distinction. Hose confirmation and physical route proof are inconsistent when hose switches are unavailable. No-weight detection is incomplete. The HMI-session simulator cannot presently run the plant model because its call is gated by the autonomous test-harness enable. These are barriers to trustworthy acceptance testing and bypass work.

**Highest-priority findings.** `Devices/X01ALK04` rung 1 can issue real VFD Start/Frequency commands with `SIM_ENABLED`, unlike `X01ALK03` rung 2. `BLENDER_XFR` rung 48 gates SCH02 stall detection with `Chris_Test.5`. `SPG_BLP_XFR` rung 10 reads `TIMERS[9].DN` although no `TON/TOF` for timer 9 exists. `UTILITY` rungs 7–12 still require hose-switch `.MI` even when `HOSE_SWITCHES_INSTALLED` is false. Each needs resolution before a realistic simulated or field run. This review is static; no controller download or live process test was performed.

### Source inventory and authority

| Source | Current status |
|---|---|
| `current/Adjuvants_current.L5X` and matching `Adjuvants_current_{logic,index,datatypes,tags}` files | Current working PLC representation. L5X metadata: controller `Adjuvants`, 5069-L320ER, Studio 5000 revision 37.00, export 2026-09-29 12:12:17. |
| `history/adjuvants l5x 20260929/Adjuvants_current.L5X` and `history/adjuvants l5x 20260928/` | Prior snapshots; useful only for provenance. Current export has later metadata and restored routines. |
| `docs/{SOURCE_AUTHORITY,CURRENT_DECISIONS,ARCHITECTURE,SEQUENCE_OF_OPERATIONS,COMMISSIONING_NOTES,KNOWN_ISSUES}.md` | Current intent and field-observation context, subject to the audit below. |
| `reference/raw/adjuvants - flow.pdf`, `adjuvants - P&ID.pdf`, `main hmi screen.bmp`, `cip wash screen.bmp` | Reference drawings/screenshots. PDF metadata is dated 2026-07-26; text objects include the hopper, airlock, route-valve and pressure-blower devices, but there is no revision-verified drawing-to-I/O topology register. Screenshots show two hoppers, two blenders, hose-valve indications and four CIP selections, but do not prove current HMI tag bindings or installed I/O. |
| Repository `HMI_ViewME/` XML | Generic FactoryTalk View ME material, not a current Weintek cMT3092X Adjuvants project. No current Weintek export, HMI tag database, or latest customer-issued SOO was found in this repository. Therefore HMI/external dependencies and customer wording cannot be certified here. |
| `PLC_Logix5000/` and `templates/` | Generic patterns, not project source. |

The explicit task and `../docs/CURRENT_DECISIONS.md` define intended behavior. The L5X defines implemented behavior. Unavailable as-built proof and HMI facts remain open; no historical version was substituted for them.

## 2. Verified current architecture

`MainProgram/MainRoutine` calls `aa_SIM_TEST_PRE`, `UTILITY`, `BLENDER_XFR`, `SPG_BLP_XFR`, then `SPG_CIP` (rungs 0–4). The continuous task then runs `Devices` and `Mapping` (`_index.md`, task order). This means campaign decisions occur before device commands and physical input mapping in each scan; most field feedback observed by the sequence is one scan old. `Mapping/_SIM_TEST_POST` runs after physical input and output mapping.

The controller tag table identifies `BLENDER_XFR` as `SPG_BLENDER_XFR`, `SPG_BLP_XFR` as `SPG_SEQUENCE_LARGE`, and both `CIP_MODE`/`CIP_DRY` as `SPG_CIP`. `SPG_SEQUENCE_LARGE` allocates 40 `TIMERS`, 40 `TIMERS_PRE` values and 40 `SP` values; the presence of an array element does not establish that its function is implemented or that its preset is free. Simulation uses `SPG_SIM_PLANT`, `SPG_SIM_TEST_CASE`, `SPG_SIM_TEST_CONTROL`, `SPG_SIM_TEST_RESULT` and `SPG_BBU_SIM` (`_tags.csv`, `_datatypes.md`). These UDTs are external interfaces; no member removal is justified from ladder use alone.

`UTILITY` rungs 4, 6, 13–19 decode `BLENDER_CONFIG` 1=BDR01/Blender 7, 2=BDR02/Blender 8 and `CONVEY_CONFIG` 0=none; 1/2/3=SCH01/SCH02/both→BDR01; 4/5/6=SCH01/SCH02/both→BDR02. `Devices/X01VLV07`–`X01VLV10` rung 4 selects the appropriate valve: VLV07 SCH02→BDR01, VLV08 SCH01→BDR02, VLV09 SCH01→BDR01, VLV10 SCH02→BDR02. `Devices/X01ALK01`/`X01BBU01_YI` command SCH01 refill; `X01ALK02`/`X01BBU02_YI` command SCH02 BBU refill; `X01BGD03` commands SCH02 BGD refill.

`BLENDER_XFR` rungs 70–84 serialize refill using `ACTIVE_REFILL_SOURCE` (1 BBU01, 2 BBU02, 3 BGD01). Rungs 70–71 prohibit refill of the hopper whose `ACTIVE_CONVEY_HOPPER` is selected; they do not prohibit the other hopper's refill while one hopper conveys. Rungs 77–79 release a refill source on lost demand, pause, high level, inactive source bag/load, unavailable `X02FAN01` feedback, dust high level, and (for BGD) stall alarm. Rungs 80–81 reacquire a source based on `NEXT_HOPPER` preference. Only one refill source is assigned at a time.

`BLENDER_XFR` rungs 22–23 initialize `NEXT_HOPPER` to SCH01 if selected, otherwise SCH02. In state 1, rungs 89–90 switch preference only when the expected hopper has **no work expected**. Rungs 91–92 lock an eligible preferred hopper in `ACTIVE_CONVEY_HOPPER`; rungs 93–94 offer an initial dual-hopper fallback when `LAST_CONVEY_HOPPER=0`. If both are ready on startup, rung 91 selects SCH01 and the later fallback rungs see a nonzero owner. After accounting, rungs 130–131 prefer the other hopper if it still has work; otherwise they retain the same one. When the other hopper has work but is not ready, the scheduler waits rather than taking a ready just-conveyed hopper. This is a throughput/priority policy to confirm, not a demonstrated defect. One owner value (0/1/2) controls state 3 or 4 and `SPG_BLP_XFR.Enabled` (rung 145), so there is no normal automatic path to simultaneous physical conveys.

`UTILITY` rungs 7–12 derive `SCH01_CONNECTED`/`SCH02_CONNECTED` from route-switch `.MI` bits and blender selection. `BLENDER_XFR` rungs 4–6 also maintain `HOSE_LINEUP_CONFIRMED` for an operator path when switches are declared absent. However, `CONFIG_VALID` still requires the selected `SCH##_CONNECTED` bits, and the connection rungs still require a positive route-switch `.MI`. Operator confirmation records only `BLENDER_CONFIG`; changing the hopper selection with the same blender does not invalidate it. `Panel_1_DI` rungs 38–41 map the four `.MI` bits to Local:3 inputs or SIM input bits. Installed-switch status is not proven by a tag's existence.

Normal mass accounting is based on selected hopper weight (`BLENDER_XFR` rungs 114–128), not nominal bag mass: state 2 stabilizes/captures pre-convey weight; state 5 stabilizes/captures post-convey weight; rungs 126/128 add a valid delta to the respective subtotal and `CAMPAIGN_WEIGHT`. `ACCOUNT_DONE` guards each state-5 pass; rungs 130–132 clear the owner afterward. BGD source weight is separately diagnostic (`BGD_CAMPAIGN_WT`, rungs 61–63), not added to `CAMPAIGN_WEIGHT`. Completion requires `SOURCE_WORK_COMPLETE`, both selected hoppers at or below `RESIDUAL_WT_SP` with transfer-ready false, no active refill/convey, and blower sequence idle/wait (rungs 85–88). State 6 copies one history record and latches `BLENDER_XFR_HISTORY_COMMIT_DONE` before advancing index (rungs 134–136). This is one commit per ordinary state-6 entry; interrupted writes/power recovery have not been verified on a controller.

`BBU_SWITCHES_INSTALLED=1` makes bag arming require closed-door and bag-not-empty timed inputs (`BLENDER_XFR` rungs 24–25); bag completion uses the BBU empty timer (rungs 36–37), and door-open evidence is required for a replacement (rungs 38–39). With it false, arming bypasses those inputs, bag completion can be inferred from hopper high or stall (rungs 36–37,45,49), and Bag Loaded PBs substitute for door-open evidence only when a bag-change prompt exists. SCH01 also reads `BBU1_Bag_Empty` in rung 36; no matching SCH02 manual empty condition was found. `ALK_ZS_INSTALLED` separately bypasses refill-airlock closed proof in `Devices/X01ALK01/02` rung 4 and gates associated proof alarms in their `_ZS` rung 3. The actual setting and physical installation of these signals must be checked in the field.

Scale-hopper Solimar outputs are correctly associated: `X01SCH04` is SCH01 and `X01SCH08` is SCH02. Their device rungs 4–6 use positive `On_Time_SP`/`Off_Time_SP`, TON/Delay timers and timer `.TT` to pulse the output during the respective BLENDER state 3/4 with SPG state 4. `Panel_1_DO` rungs 19–20 map them to separate physical outputs. The pulse setpoint values and actual response still require a commissioning test.

### Shared resource writer/reader register

| Resource | Command writers and key readers |
|---|---|
| Blower run `X01BLP01_M.MO`, convey fan `X01FAN01_M.MO` | Their device rung 4 is the automatic command writer, driven by SPG states 3–6 and dry CIP state 3. `Panel_1_DO` rungs 40–41 map to hardware. `SPG_BLP_XFR` rungs 24/10 and `CIP_DRY` rungs 47/62 read feedback. Manual HOA branches can also command them. |
| Blower speed | No variable blower-speed command was found in the physical blower routine; the speed values here belong to transfer airlock VFDs. `X01ALK03/04_VFD.CMD_SPD.MO` is written in their device rungs 11/8 from `HA_SP` (auto) or `HH_SP` (manual), clamped to 45 in rungs 12/9. `SPG_BLP_XFR.SP[7]` is not connected to those VFD commands. |
| SCH01/SCH02 convey airlocks | `Devices/X01ALK03` rungs 7,10 and `X01ALK04` rungs 6,11 drive gates/motors only in BLENDER states 3/4 plus appropriate SPG states. Manual HOA is an additional path. |
| Refill airlocks | `Devices/X01ALK01/02` rungs 5,7 read `SCH01_REFILL`/`SCH02_REFILL` from `BLENDER_XFR` rungs 82–83; BGD valve `X01BGD03` rung 4 reads `SCH02_BGD_REFILL` (rung 84). |
| Route and blender valves | Each device's rung 4 is the automatic writer; `Devices/Valves` rungs 0–2 aggregate position proof for SPG timer 1. `SPG_CIP` rungs 6/44 read CIP proof. HOA/manual branches must be considered during testing. |
| Dust collection | `BLENDER_XFR.START_DUST_COLLECTION` rung 76 drives `X02FAN01_M.Delay_TMR` and run command in `Devices/X02FAN01` rungs 7/4. `BLENDER_XFR` rungs 77–81/107 and SPG rung 3 read its running feedback/high-level input. `X01FAN01` is the convey-air fan, not the dust collector. |
| Convey/scheduler/refill ownership | `BLENDER_XFR` rungs 21,91–94,132–133,137 write `ACTIVE_CONVEY_HOPPER`; rungs 22–23,89–90,130–131 write `NEXT_HOPPER`; rungs 11,13,21,77–81,137 write `ACTIVE_REFILL_SOURCE`. The test driver writes setup/configuration and operator command tags, not these ownership fields during an ordinary run. |
| Campaign totals/history | `BLENDER_XFR` rung 21 clears totals; rungs 126/128 add delivered delta; rungs 134–136 commit history. Test setup can load setpoints and test driver can change campaign configuration before a run. No second production history writer was found. |

## 3. Document accuracy audit

| File | Assessment and precise correction |
|---|---|
| `current/SOURCE.md`, project `README.md` | **Needs update; corrected.** Both now identify the stable `Adjuvants_current` L5X and extracted filenames while preserving the export date as provenance. |
| `docs/SOURCE_AUTHORITY.md` | **Needs update; corrected.** Section 5 said restored routines were awaiting promotion. They are in current source. Authority hierarchy remains sound. |
| `docs/CURRENT_DECISIONS.md` | **Mostly correct; corrected.** The six `CONVEY_CONFIG` numbers are now verified by `UTILITY` rungs 13–19, so their “verify mapping” qualifier was outdated. Physical route validation, bag semantics and recovery remain open. |
| `docs/ARCHITECTURE.md` | **Mostly correct; corrected.** Text awaiting routine scrub was stale. Architecture matches the L5X; route-proof mechanism remains unresolved. |
| `docs/COMMISSIONING_NOTES.md` | **Needs source-status update; corrected.** Restored routines are now available. Missing-signal statements are reported observations, not an I/O acceptance record. |
| `docs/SEQUENCE_OF_OPERATIONS.md` | **Correct as intended outline, with implementation mismatches.** Sections “Record transferred weight” and “Campaign completion” match rungs 114–136/85–88. “Hose / route setup” is not met by the present no-switch route logic. The bag lifecycle is deliberately left undefined; it cannot yet be treated as a verified current sequence. “Direct dump / bypass” is requested but absent. |
| `docs/KNOWN_ISSUES.md` | **Correct as a queue; stale scrub wording corrected.** Items 1/2 can now be evaluated from current code. Items 8/9 are not independent completed functions: timer 9 no-weight detection is incomplete. |
| `tests/TEST_MATRIX.md` | **Needs update; partly corrected.** A001–A003 assumed fixed Lane 1/Lane 2; the rows now name flexible routes and dual-hopper ownership. Remaining rows are unrun and incomplete; the acceptance matrix below supplies the needed expansion. |
| `reference/README.md`, `reference/derived/README.md` | **Correct as repository handling rules.** Derived drawing facts have not been populated, so drawing-to-I/O validation is still open. |
| Historical snapshots | **Historical/superseded.** The fixed-lane simplification in older files must not be carried forward. Older hose-switch assumptions are not evidence of installed hardware. |

## 4. State machine review

State values below are one-hot `STATES.n` bits, not integers. `TRANS.n` rungs execute before state-setting rungs in each sequence. Output commands are generally produced later in the `Devices` program, so fault/transition and output timing should be checked over successive scans.

### `BLENDER_XFR` — `MainProgram/BLENDER_XFR`

| State | Purpose and entry | Main actions/outputs | Exit and abnormal behavior |
|---|---|---|---|
| 0 idle | `TRANS.0` initial/reset or `TRANS.8` after history (rungs 0,137). | Accepts Start only with `CONFIG_VALID` (rungs 4,8–10); hose confirmation rungs 5–7. | `TRANS.1` enables campaign→1 (rungs 8–9,138). |
| 1 wait/schedule | `TRANS.1`, `TRANS.7` after accounting or `TRANS.9` after paused preconvey (rung 138). | Bag/load/refill logic, `NEXT_HOPPER`, `ACTIVE_REFILL_SOURCE`, dust demand, readiness and wait reason (rungs 24–113). | Eligible owner→`TRANS.2`→2 (91–95,139); complete or accepted abort→`TRANS.6`→6 (85–88,143). Pause stops refill; abort requires Accept (11–18). |
| 2 stable preconvey | `TRANS.2` (139). | Sample and stabilize selected hopper weight (114–117). | Stable weight and route/customer interlock→`TRANS.3` SCH01→3 or `TRANS.4` SCH02→4 (118–119,140–141); pause→`TRANS.9`→1 and releases owner (120,133,138). No explicit stability timeout. |
| 3 SCH01 convey | `TRANS.3` (140). | Enables SPG via rung 145; SCH01 valve/airlock device commands. | SPG purge complete `TRANS.8`→BLENDER `TRANS.5`→5 (121–122,142). SPG fault sets campaign pause/recovery (12); abort remains pending until Accept (13–15). |
| 4 SCH02 convey | `TRANS.4` (141). | Same shared SPG owner, SCH02 device path. | Same `TRANS.5`→5 and fault/abort handling as 3. |
| 5 stable postconvey/account | `TRANS.5` (142). | Stabilize weight, compute and add one valid delta (123–129). | `ACCOUNT_DONE`→`TRANS.7`→1; owner cleared and `NEXT_HOPPER` set (130–132,138). Postweight has no explicit timeout. |
| 6 history/complete | `TRANS.6` (143). | Copy history once under `BLENDER_XFR_HISTORY_COMMIT_DONE`; advance circular index (134–136). | `TRANS.8`→0 (137). Accepted abort also reaches this state, recording nonzero `ABORT_REASON`. |

Pause in BLENDER state 2 returns to wait and releases the owner (rungs 120,133). Pause during BLENDER state 3/4 drops `aa_CALL_signal` in `UTILITY` rung 20; once SPG call timer 0 drops, SPG state 4 transitions to purge (rungs 6,17), with the transfer airlock stopped by the `Paused` interlock in device rungs 10/11. On SPG purge completion, BLENDER proceeds to state 5 and may account that partial convey despite `CAMPAIGN_PAUSED` (rungs 121–129), then waits in state 1. If SPG was still in state 2/3 when Pause was pressed, its proof/airflow transitions (rungs 4–5) have no `Paused` check, so it can continue to start the blower and advance toward state 4 before purging. This sequence takes multiple scans because `UTILITY` precedes BLENDER and SPG. A power-cycle restart path and acceptable line-clearing outcome are not defined by the current documents.

`Abort_PB` first latches `ABORT_PENDING` and Pause (BLENDER r13); `Accept_PB` sets `ABORT_REASON=1` (r14), while `Resume_PB` cancels the pending request (r15). An accepted abort in SPG states 2, 3 or 4 requests purge through `TRANS.6` (SPG r6), even if the blower had not started in state 2; the blower/fan auto commands include purge state 5. An accepted abort from BLENDER wait state 1 goes to history state 6 once refill/convey owners are zero and SPG is idle/wait (BLENDER r88). Abort during postconvey state 5 still allows accounting before that history path. Whether these behaviors are acceptable requires process approval.

### `SPG_BLP_XFR` — `MainProgram/SPG_BLP_XFR`

| State | Purpose and entry | Main actions/outputs | Exit and abnormal behavior |
|---|---|---|---|
| 0 idle | Initialization, disabled wait or `TRANS.10` fault (rungs 0,10,12). | No automatic blower command. | `Enabled`→`TRANS.1`→1 (1,13). |
| 1 wait for call | `TRANS.1` or purge complete `TRANS.8` (13). | Call timer 0 (22); no physical convey yet. | Disabled→`TRANS.2`→0; BLENDER state 3/4, call timer, dust feedback and pressure config→`TRANS.3`→2 (2–3,12,14). |
| 2 position valves | `TRANS.3` (14). | Device valve commands respond to BLENDER state and SPG state; proof timer 1 needs all three aggregate proofs (23). | Timer 1→`TRANS.4`→3 (4,15); disable/abort or fault→0 via `TRANS.10`. |
| 3 start blower | `TRANS.4` (15). | `X01BLP01` and `X01FAN01` automatic run; airflow timer 2 requires both feedbacks and no high-high pressure (24). | Valve timer 1 and airflow timer 2→`TRANS.5`→4 (5,16); disable/abort/fault→0. |
| 4 convey | `TRANS.5` or high-pressure recovery `TRANS.9` (16). | Selected transfer airlock motor runs unless paused; blower/fan stay commanded. | Empty/stop condition, lost call/enable, dust high, abort→`TRANS.6`→5 (6,17); sustained high pressure timer 4→`TRANS.7`→6 (7,18); `TRANS.10` fault→0 (10,12). |
| 5 purge | `TRANS.6` (17). | Blower/fan remain commanded; selected airlock motor off; purge timer 3 (25). | Timer 3→`TRANS.8`→1 (8,13); fault→0 (10,12). |
| 6 high-pressure clear | `TRANS.7` (18). | Blower/fan remain commanded; airlock motor off; timeout 8 (28). | Pressure below high-high for timer 5→`TRANS.9`→4 (9,16); timer 8 or other fault→0 (10,12). |

Timer 9 is reset in rungs 37/39 and its `.DN` is read by fault transition rung 10, but no timer instruction executes it. `SP[10]` is the no-weight band, `SP[11]` sampled reference, `SP[12]` threshold, `SP[13]` current hopper weight (rungs 37–40). There is **no no-weight timer preset** in this export. `TIMERS_PRE[9]` instead feeds many device valve-feedback alarm timers; see defect D02.

### `CIP_MODE` wet — `MainProgram/SPG_CIP` rungs 0–37

| State | Purpose and entry | Main actions/outputs | Exit and abnormal behavior |
|---|---|---|---|
| 0 off | `TRANS.0` on init, Stop, loss of BLENDER idle while enabled, or Complete Ack (1,24). | Start checks BLENDER/SPG idle, dry off, vessels closed, selected circuit weight/hose requirements (2–3). | Valid Start→`TRANS.1`→1 (3,25). |
| 1 choose circuit | `TRANS.1` or prior circuit `TRANS.7` (25). | Picks 1 SCH01, 2 SCH02, 3 BDR01 line, 4 BDR02 line, or 5 literal all-circuits union (4). | Selected circuit→`TRANS.2`→2; all selected done→`TRANS.6`→6 (4–5,26,30). |
| 2 position/verify | `TRANS.2` (26). | Non-drain route valves command through device rungs; `CIRCUIT_VALVES_OK` includes selected closed drains and vessel-closed proof (6); settle timer 0 (34). | Timer 0→`TRANS.3`→3 (7,27). Fault code 1 if proof wait times out (18–19); fault code records but no automatic fault-state transition. |
| 3 water-on acknowledge | `TRANS.3` (27). | `Water_On_Ack_HMI` true; drains closed in proof (6,8). | `Water_On_Ack_PB` and proof→`TRANS.4`→4 (9,28). Lost proof records fault 4 (36,20). |
| 4 flush/wash | `TRANS.4` (28). | Flush timer 1 runs only while proof holds (35); drains remain closed. | Timer 1 and vessels not open→`TRANS.5`→5 (10,29). Lost proof records fault 4. |
| 5 water-off/drain | `TRANS.5` (29). | Water Off Ack latches `WATER_OFF_OK`; selected drains open in device `X01BFV01/03` rung 4, open proof then timer 2; timer done drops drain open command, closed proof then Done bits (11–17). | Closed proof and drain time→`TRANS.7`→1 (17,25). Open/closed proof timeouts record fault 2/3; Stop→0. No separate pump-off feedback is checked in rungs 11–17. |
| 6 complete | `TRANS.6` (30). | `Complete` HMI status (32). | `Complete_Ack_PB`→`TRANS.0`→0 (1,24). |

### `CIP_DRY` — `MainProgram/SPG_CIP` rungs 39–64

| State | Purpose and entry | Main actions/outputs | Exit and abnormal behavior |
|---|---|---|---|
| 0 off | `TRANS.0` init/Stop/invalid BLENDER idle/Complete Ack (39,53). | Start checks BLENDER/SPG idle, wet off, vessels closed, weight/hose requirements (40–41). | Valid Start→`TRANS.1`→1 (41,54). |
| 1 choose circuit | `TRANS.1` or prior circuit `TRANS.7` (54). | Selects circuit 1–4 or 5 union (42). | `TRANS.2`→2; all done `TRANS.6`→6 (42–43,55,57). |
| 2 position/verify | `TRANS.2` (55). | Valve proof includes the selected dry air path, closed drains, and vessels closed (44); timer 0 (61). | Proof timer→`TRANS.3`→3 (45,56). Timeout records fault 1 (47–48). |
| 3 dry-air run | `TRANS.3` (56). | Blower and convey-air fan command from their device rung 4; timer 1 needs valve proof and both running feedbacks (62). | Timer 1→Done bits and `TRANS.7`→1 (46,54). Missing blower/fan feedback records fault 5; lost valve proof records fault 4 (47–49,63). |
| 6 complete | `TRANS.6` (57). | `Complete` status (59). | Complete Ack→`TRANS.0`→0 (39,53). |

Wet and dry starts exclude each other and a normal campaign by `Enable`/BLENDER idle checks. Their fault codes provide diagnostics but generally do not halt the state machine automatically; the affected proof or timer prevents advancement. Stop returns immediately to idle. Dry circuits 1/2 and 3/4 open the appropriate air path, with drains closed; union circuit 5 commands the union of those paths. Vessel controls are separately interlocked in `SPG_CIP` rungs 22–23/51–52. A field check is still needed for Water Off and pump-off procedure and actual valve fail positions.

## 5. Defect and discrepancy register

“Online?” means whether the proposed ladder-only repair is technically plausible as an online edit; it is not a recommendation to apply it online. New UDT members require offline download. Every row still requires normal change control and functional validation.

### Confirmed implementation defects

| ID | Severity | Routine / rung / tag | Observed implementation vs expected behavior; why it matters | Recommended correction | Online? | Verification test |
|---|---|---|---|---|---|---|
| D01 | Critical | `Devices/X01ALK04` r1; `X01ALK04_PF525:O.*` | Start/Stop/FreqCommand use `X01ALK04_VFD.M.MO` even with SIM on; SCH01 counterpart `X01ALK03` r2 gates real outputs. A simulated SCH02 run can command real hardware. | Apply equivalent SIM gating to SCH02 VFD output, then check every physical output mapping. | Yes, ladder; validate offline first | SIM on, command SCH02 convey, verify all physical drive output words stay stop/zero. |
| D02 | High | `SPG_BLP_XFR` r10,37–40; `TIMERS[9]`, `SP[10..13]` | No-weight logic resets timer 9 and reads its `.DN` as a fault, but never runs a timer. There is no no-weight timeout. `TIMERS_PRE[9]` is instead used for open/close valve alarm timing in 21 device routines (e.g. `X01BFV01` r6, `X01SCH01` r6, `X02VLV04` r6); setup r7 loads it. | Complete no-weight timer using a verified separate preset/index, or use a dedicated named timer; leave preset 9 assigned to valve alarms. | Unknown until timer allocation | Hold selected hopper weight constant during transfer; verify timed real fault, while valve alarm timing stays independent. |
| D03 | High | `BLENDER_XFR` r48; `Chris_Test.5` | SCH02 BBU stall timer cannot run unless a temporary test bit is true; SCH01 r44 uses the production dry-run guard. SCH02 no-flow inference can be disabled silently. | Replace temporary gate with the approved production condition after bag-lifecycle decision; compare both hoppers. | Yes | No-switch SCH02 refill with no weight change, test bit false: stall must be detected. |
| D04 | High | `UTILITY` r7–12; `BLENDER_XFR` r4–6 | With `HOSE_SWITCHES_INSTALLED=0`, a route still needs positive route `.MI`; operator confirmation alone cannot satisfy `SCH##_CONNECTED`. Confirmation records blender only and remains latched if hopper selection changes. Field switches were reported possibly absent. | Resolve installed hardware; implement route validation coherently for each selected hopper and destination, with explicit operator acknowledgment where no proof exists. | Unknown (HMI/I/O contract) | Each of four routes; absent switches; change hopper selection after confirmation; invalid lineup must block convey. |
| D05 | High | `Mapping/_SIM_TEST_POST` r0–1; `SIM_HMI_SESSION` r3,5 | HMI session sets `SIM_PLANT.Active` then clears `SIM_TEST.Enable`; plant model and feedback override require `SIM_TEST.Enable`. HMI-driven test therefore gets no plant response. | Gate plant/IO simulation on the authorized HMI session as well as autonomous suite, after fixing physical-output gates. | Yes, ladder; HMI work separate | Prepare HMI SIM session and run normal SCH01 campaign without manipulating internal states; weight, level and feedback must change. |
| D06 | High | `BLENDER_XFR` r36–37,45,49 | When `BBU_SWITCHES_INSTALLED=0`, hopper high or stall with retained weight increments `BBU_BAGS_COMPLETED` and clears bag-active. One physical bag may span several fills, so high level cannot prove bag completion; source counts and completion can become false. | Separate hopper-full/ready from physical bag-empty confirmation; define manual/available bag-empty event for both BBUs. | Likely yes for ladder; HMI contract may change | One bag spanning 2+ hopper fills, then one bag-empty action: exactly one bag completion. |
| D07 | Medium | `Mapping/Panel_1_DI` r50–51; `Chris_Test.1/.2` | Test bits OR directly into production hopper-high mapped inputs regardless of SIM. They can stop refill/mark transfer ready in production. | Remove or confine to engineered SIM feedback path after checking HMI/external use. | Yes | SIM off with test bits true: live hopper level must follow installed input only. |
| D08 | Medium | `Devices/Valves` r2; `Chris_Test.8` | The SCH02 proof condition is in a parallel branch with an empty path, so `X01SCH06_ZSC.MI` is never required. Whether that proof is installed remains open, but the apparent conditional is ineffective. | Resolve installed proof, then either require it or remove misleading branch/comment. | Yes | SCH02 valve not closed: proof behaves per approved I/O basis. |
| D09 | Medium | `BLENDER_XFR` r4–6; `BLENDER_CONFIG`, hopper selection | `CONFIG_VALID` accepts selected hoppers individually but confirmation latch tracks only blender. A confirmed single-hopper setup can be changed to both without re-acknowledgment, provided connection inputs happen to read true. | Bind confirmation to full route/hopper configuration or reset on any selected-path change. | Yes plus HMI text | Confirm SCH01, add SCH02 before Start: start blocked until both paths confirmed. |
| D10 | Medium | `SPG_BLP_XFR` r30–31,34–35,41–45; `SP[0..9]` | Target-pressure/deadband regulation remains in ladder and `BLP_PRESSURE_CONFIG_OK` can block a production convey. Its `SP[7]` working frequency is not connected to transfer VFD speed (`X01ALK03/04` device speed r11/8 read `HA_SP`), so it is obsolete computation/gating rather than actual closed-loop speed control. | Remove regulation-dependent permissive and calculations after confirming fixed `HA_SP` contract; keep high-pressure protection. | Yes | Change pressure inside normal range: airlock Hz remains setpoint; bad obsolete target/deadband cannot block start; high pressure still recovers. |
| D11 | Medium | `BLENDER_XFR` r30/33 and `aa_SIM_TEST_PRE` r0 | AFI disables old bag material-seen branches (alternate delta branches r32/35 exist). First-scan clear of `SIM_ENABLED` is AFI-disabled, unlike other SIM session bits. The latter leaves SIM enable retention on startup uncertain. | Remove/label dead branches only after HMI/external check; define SIM startup behavior explicitly and verify physical-output gating. | Yes | Power cycle with SIM previously enabled; inspect SIM state and physical outputs. |
| D12 | Medium | `SPG_BLP_XFR` r6–18; `TRANS.6/.7/.8/.10` | State-setting rungs execute in order 12–18. If fault `TRANS.10` and purge-done `TRANS.8` occur in the same scan, rung 12 sets idle then rung 13 overwrites it with wait. If fault coincides with high-pressure `TRANS.7`, rung 18 overwrites idle with state 6; `TRANS.6`/`.7` simultaneously gives state 6 priority over purge. A one-scan fault can therefore lose intended idle priority. | Make fault/abort/high-pressure transition priority explicit and mutually exclusive before state writes; retain purge behavior by approved recovery policy. | Yes | Inject loss of power/feedback on purge timer done and high-pressure transition scans; trace final state and alarm/recovery. |

### Requested function not implemented

| ID | Severity | Location | Gap; why it matters | Recommended correction | Online? | Verification test |
|---|---|---|---|---|---|---|
| F01 | High | Current tags/routines (no bypass tag/sequence reference) | Direct Discharge Bypass has no mode, commands, line-clear/end, or accounting boundary. | Extend campaign/SPG ownership as in §6. | No if UDT changes | Full bypass matrix in §8. |
| F02 | Medium | `SPG_CIP` r11–17 | Water Off is operator acknowledgment; no pump-off feedback is evaluated before drain command. Whether this violates the approved pump-and-dump procedure depends on missing customer SOO/installed pump I/O. | Confirm exact pump-off requirement and add only available proof or required acknowledgment. | Unknown | Attempt drain with pump still running. |
| F03 | Medium | `BLENDER_XFR` r96–113; HMI export absent | PLC provides numeric `WAIT_REASON`, but current Weintek text/controls cannot be verified. | Publish HMI contract and bind plain-language states, faults, counts and confirmation. | HMI download | HMI screens show each wait/fault in normal and SIM runs. |

### Documentation mismatch / commissioning cleanup / open decision

| ID | Severity | Location | Observation; expected action | Online? | Verification test |
|---|---|---|---|---|---|
| M01 | Low | `current/SOURCE.md`, project `README.md`, docs awaiting scrub | Stale source filenames/status corrected in this review. | N/A | Open paths and compare export metadata. |
| C01 | Medium | `SCH01_DRY_RUN`; `Devices/X01SCH01_LDC01` r2–3; `BLENDER_XFR` r44 | Dry-run weight override in rung 2 is immediately overwritten by rung 3, while dry-run disables SCH01 stall timer. Treat as commissioning cleanup after external reference check. | Yes | SIM off, dry-run true: verify current weight and stall response, then remove path under approved test plan. |
| C02 | Medium | `SIM_TIMERS/SP`, `SIM_BBU01/02`, `SIM_BITS.13/.14/.24/.25`; BLENDER r146–161 | Autonomous old fill/bag machinery remains alongside `SIM_PLANT`. These rungs are gated `SIM_ENABLED` and `!SIM_PLANT.Active`, but can still supply another behavior if plant is off. Classify/deprecate only after HMI/external check. | Unknown | HMI session uses plant model only; no auto bag replacement. |
| O01 | High | Installed route switches and `HOSE_SWITCHES_INSTALLED` | Source contains physical I/O mapping, but field presence/reliability is unresolved. Verify each switch and selected-route indication on the actual machine. | N/A | Four physical route prove/absence checks. |
| O02 | High | `BBU_SWITCHES_INSTALLED`, bag-empty/HMI contract | Decide how a physical bag is declared empty when switches are absent, including SCH02 (no `BBU2_Bag_Empty` path was found). | Unknown | Multi-fill physical bag acceptance test. |
| O03 | Medium | BLENDER r89–94,130–131 | Expected alternate hopper with outstanding work but not ready blocks a ready same hopper. Confirm desired scheduling/throughput policy. | Yes if changed | Dual hopper alternate not ready, one side exhausted, initial both ready. |
| O04 | High | Pause/Abort/power recovery | Whether paused convey may keep blower on, whether abort finishes purge, and recovery of material retained in a line need approved behavior. | Unknown | Pause/abort at every BLENDER/SPG state, power interruption drill. |

## 6. Bypass gap analysis

**Reuse.** `BLENDER_XFR` already selects a destination/hopper, validates customer/route/readiness, and owns one active hopper. `SPG_BLP_XFR` already positions valves, establishes air, conveys, handles high pressure and purges. Device auto commands already follow BLENDER states 3/4 and SPG states. These are the safest integration points; `SPG_BLP_XFR` should remain the only automatic blower/convey owner.

**Smallest coherent extension.** Add an exclusive operation mode and bypass command/status contract (source BBU01/SCH01 or BBU02/SCH02, destination, Start/End/Pause/Resume/Abort, phase and wait/fault reason). Keep BGD out of bypass unless explicitly authorized. Acquire hopper/destination route in `BLENDER_XFR` and request one SPG physical convey; add a bypass-specific feed permission that becomes true only after SPG state 4/airflow proof. In bypass, the selected BBU feed and same-hopper convey deliberately run together. Current `SCH##_REFILL_REQUIRED` rungs 70–71 and `SCH##_REFILL` rungs 82–83 prohibit that and must be extended in a mode-qualified way. Hopper high must suspend upstream feed without clearing the downstream convey owner; resume feed below a defined restart threshold if run remains active. Define End as feed-off first, then hopper/line clear, then SPG purge, then release and idle. The current SPG empty trigger (`UTILITY` r21) needs mode-specific line-clear logic because ongoing feed can prevent the hopper from becoming empty until End.

**Accounting boundary.** Do not run pre/post weighed transfer and `ACCOUNT_DONE` path for bypass; do not change `BBU_BAGS_COMPLETED`, `SCH##_CONVEY_COUNT`, subtotals, `CAMPAIGN_WEIGHT`, or `BLENDER_XFR_HISTORY_COMMIT_DONE`. Bag Loaded/Empty during bypass should be tracked separately or displayed as bypass events; do not borrow the counted-campaign request/completed counters. Require explicit mode guards at campaign Start, wet/dry CIP Start, and manual vessel controls. Add HMI setup/operation/status and alarm displays only after the tag contract is approved.

**Decisions needed before implementation.** Define normal End vs Pause vs Abort while material is in hopper/line, acceptable purge and residual thresholds, restart after fault or power loss, high-level hysteresis, and whether continuous downstream air is retained on pause. These have physical consequences and are not derivable from current code. No new blower sequence or parallel output writer is justified.

## 7. Implementation plan

| Stage | Prerequisite; exact scope | PLC/HMI/download and risk | Gate before next stage |
|---|---|---|---|
| 0. Evidence and contract | Obtain current customer SOO, Weintek HMI project/tag export, four hose-switch field checks, BBU switch/bag-empty basis and current source revision acknowledgment. Freeze mode, bag, Pause/Abort and bypass End semantics. Update drawings-derived notes. | Docs/HMI contract only; no PLC download. Risk: decision ambiguity. | Signed route/I/O matrix and bag-lifecycle examples. |
| 1. Production defects | Repair `X01ALK04` r1 physical SIM gate; resolve `Chris_Test` gates/bypasses (`BLENDER_XFR` r48, `Devices/Valves` r2, `Panel_1_DI` r50–51); repair no-weight timer and independent preset; resolve SPG simultaneous-transition priority in rungs 6–18. | Ladder likely online-edit capable, but controller validation/download policy unknown. High risk. | Output isolation in SIM, SCH02 stall, no-weight fault, valve timer and transition-collision tests. |
| 2. Normal counted campaign | Fix route confirmation per installed hardware, physical bag events, and HMI operator prompts; verify dual-hopper fallback/overlap, retained-material completion, one history commit, state-wise recovery. Routines: `UTILITY`, `BLENDER_XFR`, BBU devices/HMI. | Possible UDT/HMI changes require offline PLC/HMI download. High risk. | Four single routes + both dual destinations; multi-fill bag; mass balance; pause/abort/history. |
| 3. Fixed airlock speed | In `SPG_BLP_XFR` r30–31,34–35,41–45 remove obsolete target-pressure logic after reviewing `X01ALK03/04_VFD.CMD_SPD.HA_SP`, retain high pressure timers 4/5/8. Update simulator pressure response. | Ladder/setpoint/HMI cleanup, likely online-edit capable unless UDT removed. Medium risk. | Set Hz fixed during transfer; high pressure enters/recover state 6; invalid obsolete setpoints no longer block start. |
| 4. Bypass data/HMI | Add mode and bypass command/status fields with a reviewed HMI screen contract and exclusive start permissives. | UDT structural change likely offline download; HMI download. Medium risk. | Invalid/overlapping operation Start rejected; no normal accounting touched. |
| 5. Bypass sequence | Extend `BLENDER_XFR` feed/convey owner and SPG request/line-clear logic; mode-qualified same-hopper feed only after airflow; End feed-first/clear/purge; fault and power-loss rules. | Offline likely if new state/UDT fields; high risk. | Complete BBU01/02→both destinations, high hold/resume, End, Pause/Abort/fault; campaign totals unchanged. |
| 6. CIP regression | Trace `SPG_CIP` and route/drain device proof with the actual HMI and water/pump procedure; retest all-circuit union, vessel isolation, acknowledgments, mutual exclusion with bypass. | Targeted ladder/HMI edits only if defects verified; unknown download. High process risk. | Wet/dry individual+union tests and drain fail tests pass. |
| 7. HMI-driven simulator migration | First fix physical-output isolation. Enable `SIM_PLANT`/IO override for authorized HMI session; make simulation respond to real device commands. Simplify fault masks; remove old `BLENDER_XFR` r146–161 auto fill/bag machinery and autonomous `SIM_TEST_*` only after PLC/HMI/external cross-reference and replacement tests. | Removing routines/tags/UDT members needs offline download; HMI revisions needed. Medium risk. | Normal campaigns, bypass and CIP run end-to-end from HMI without internal state forcing; faults arise from withheld/altered feedback. |
| 8. Acceptance | Execute matrix below with recorded trend/trace/history and technician signoff, then repeat critical cases on real I/O under commissioning procedure. | No design download unless discrepancies found. | All cases pass and as-built docs updated. |

### Simulation / HMI testing simplification plan

**Current architecture.** `aa_SIM_TEST_PRE` calls setup, HMI session and autonomous runner/driver. The runner uses `SIM_TEST_CASES`, phases and `SIM_ACTIVE_CASE`; driver writes normal configuration and operator PB tags, automatically acknowledges CIP, changes bags, and injects faults (`SIM_TEST_DRIVER` r0–17). `SIM_TEST_PLANT` creates hopper weight, BBU/BGD mass and pressure response; `SIM_TEST_IO_OVERRIDE` provides selected simulated inputs; `SIM_TEST_ASSERT/RESULTS` grade tests. Mapping calls these only under suite enable (`_SIM_TEST_POST` r0–3). Separately `BLENDER_XFR` r146–161 uses `SIM_TIMERS`, `SIM_BITS`, `SIM_BBU01/02` to orchestrate fills, simulated bag empty and bag replacement while the plant model is inactive. `SIM_HMI_SESSION` r0–9 appears intended to support manual HMI workflow but is blocked as described in D05.

**Classification and migration:**

| Item | Class | Exact dependency and action |
|---|---|---|
| `SIM_ENABLED`, `SIM_PLANT`, `SIM_HEARTBEAT_TIMER`, mapped `.SIM` feedback | 1 required, simplify | Keep explicit engineering enable, plant weight/level/motor/valve/pressure response. Fix `_SIM_TEST_POST` r0–1 HMI-session gate and `X01ALK04` physical gate first. `SIM_PLANT` r7–24 already responds to production refill/convey commands; r29–35 supplies pressure. |
| `SIM_HMI_SESSION`, `SIM_HMI_ACTIVE`, `SIM_HMI_PREP_PB/END_PB/LOAD_BGD_PB` | 2 useful, simplify | Keep preparation, authorization and plant-side BGD load action (r0–9); remove dependence on suite enable. Avoid resetting operator campaign setup unexpectedly. |
| `SIM_PLANT.Faults/Forced_Faults`, selected proof/run/pressure/flow overrides | 3 engineering fault testing | Keep a small, documented fault mask that changes simulated inputs/process rates, e.g. `SIM_TEST_IO_OVERRIDE` r5–13 and plant r22/24/34–35. Do not set production fault bits or state transitions directly. |
| `SIM_TEST_CASES`, `SIM_ACTIVE_CASE`, `SIM_TEST`, `SIM_TEST_RESULTS`, `SIM_TEST_SETUP/RUNNER/DRIVER/ASSERT/RESULTS` | 4 candidate obsolete for normal testing; 5 external use unknown | `aa_SIM_TEST_PRE` r1,3–4 and `_SIM_TEST_POST` r2–3 show all PLC call sites. Driver r0–17 automates HMI actions, including CIP acknowledgments and bag changes. Retain temporarily as engineering regression aid, then remove only after current Weintek tags, produced/consumed connections, external clients and full cross-reference are checked. Structural UDT/tag deletion requires offline download. |
| `SIM_BBU01/02`, `SIM_BITS.13/.14/.24/.25`, `SIM_TIMERS/SP` | 4 candidate obsolete; 5 external use unknown | `BLENDER_XFR` r146–161 is the old auto fill/bag path; `UTILITY` r27 and `Panel_1_DI` SIM mapping consume bits. Replace with `SIM_PLANT` responding to real refill commands and explicit HMI bag events. Do not delete before HMI/external check. |
| `SCH01_DRY_RUN`, `Chris_Test`, `AFI` branches | 4 commissioning cleanup; 5 external use unknown | Exact ladder references: `SCH01_DRY_RUN` in `X01SCH01_LDC01` r2 and BLENDER r44; `Chris_Test.1/.2` in `Panel_1_DI` r50–51, `.5` BLENDER r48, `.8` `Devices/Valves` r2; AFI in `aa_SIM_TEST_PRE` r0 and BLENDER r30/33. Remove test dependencies from production only after functionality and external tag references are checked. |

**HMI controls.** Normal screens should write existing destination/hopper/source, material, quantity, Start, Pause, Resume, Abort/Accept, Bag Loaded/Empty, BGD Load Ready and CIP acknowledge controls. An engineering SIM page may set SIM enable/session, initial weight/level, bag/load mass, feed/convey rate, feedback delays, route proof or operator confirmation, and fault masks. It should not force `BLENDER_XFR.STATES`, `NEXT_HOPPER`, completion, or purge skip. Display `BLENDER_XFR.HMI_STATE`, `WAIT_REASON`, source/owner/next hopper, selected route and proof basis, `SPG_BLP_XFR.STATE_WORD`, active CIP state/fault code, weight snapshots/delta/subtotals, bag/load lifecycle, current history index and SIM status in plain language.

**Fault injection worth keeping.** Valve fails to prove, blower/fan fails to run, dust unavailable/high, high/low pressure, no weight change, stuck hopper level and lost route confirmation. Inject each by changing only simulated field feedback or simulated process response. Add a visible SIM-active indication and a hard isolation check for every physical output.

**Offline scope.** Merely changing rung conditions may be online-edit capable. Adding/removing UDT members, deleting test UDTs/tags, changing I/O mapping structure, or a clean project replacement requires an offline download; Weintek screen/tag changes need an HMI download. No deletion is approved by this review because current HMI/external cross-reference is unavailable.

## 8. HMI-driven acceptance-test matrix

Run each with normal operator controls and simulated plant feedback; record BLENDER/SPG/CIP trace buffers, weigh snapshots, history index/record and physical-output isolation. Repeat critical tests with actual I/O during commissioning.

| IDs | HMI action / scenario | Required observation |
|---|---|---|
| N01–N04 | SCH01→BDR01/BDR02; SCH02→BDR01/BDR02 | Correct hose/valves, stable pre/post weight, one purge, correct subtotal and total; invalid route blocks Start/convey. |
| N05–N06 | Both hoppers→BDR01/BDR02 | Initial SCH01 priority when both ready, alternating owner after purge, no simultaneous convey, both subtotals in one campaign/history. |
| N07–N08 | Expected alternate not ready; one source finishes early | Documented wait/fallback; other source/refill and final retained-material cleanup; no premature completion. |
| N09–N11 | One physical bag across multiple fills; BBU switches installed/not installed; BGD load | Bag count changes once per physical bag, hopper fill/convey counts separate; BGD load count separate; campaign weight equals accepted hopper deltas. |
| N12–N14 | Pause during refill/preconvey/convey, then Resume; Abort during each | Feed/air/owner/restart behavior matches approved state contract, no double accounting/history. |
| N15–N19 | Valve proof failure, blower failure, high pressure, no weight change, dust unavailable/lost route | Real sequence detects actual simulated failure; wait/fault reason visible; approved recovery/abort works. |
| B01–B04 | Bypass BBU01/02 through SCH01/02 to either destination | Downstream air proven before feed; one shared SPG owner; same-hopper feed+convey only in bypass; campaign totals/history unchanged. |
| B05–B09 | Hopper high hold/resume; End; Pause; Abort; route/blower fault | Feed stops first, hopper/line clears, purge finishes; fault and power-loss policy observed; no normal accounting. |
| W01–W05 | Wet SCH01, SCH02, BDR01 line, BDR02 line, All Circuits | Route before Water On, drains closed through wash, Water Off/pump-off before drain, timer only after open proof, close proof then Complete Ack→0; union covers four circuits, vessels separate. |
| D01–D05 | Dry same five selections | Air path and blower/fan feedback correct; drains/vessels closed; Complete Ack→0. |
| X01–X03 | Attempt campaign/bypass/wet/dry overlap; power recovery; SIM isolation | Conflicting Start rejected; retained ownership/recovery defined; no real output is energized by simulated commands. |

## 9. First code changes to make before bypass

1. **Physical SIM isolation:** `Devices/X01ALK04` rung 1 should mirror the proven `SIM_ENABLED` output gate in `Devices/X01ALK03` rung 2. Audit other direct module-output writes. This precedes all HMI-driven SIM testing.
2. **Restore reliable production monitoring:** resolve `BLENDER_XFR` rung 48 (`Chris_Test.5`) and `SPG_BLP_XFR` rungs 10,37–40 (`TIMERS[9]` no-weight timer), preserving `TIMERS_PRE[9]` for valve alarm timing. Test both hoppers and all valve alarm classes.
3. **Route and bag contract, then surgical ladder repair:** field-check `UTILITY` rungs 7–12/`BLENDER_XFR` rungs 4–6 and approve no-switch route confirmation; agree physical bag-empty event before changing `BLENDER_XFR` rungs 36–49. These two semantics determine whether normal campaigns are trustworthy. After them, remove obsolete pressure regulation and stabilize normal counted campaign before bypass implementation.

No PLC logic was edited for this review.

## 10. Open questions requiring evidence outside this repository

1. What are the exact current customer SOO revision and approved pump-off, BBU bag-empty, bypass End/Pause/Abort/power-loss requirements? The current customer-issued document is absent.
2. Which of the four hose proof switches, BBU door/bag-empty inputs, and airlock proof inputs are installed and commissioned? PLC I/O addresses alone do not establish as-built presence.
3. What are the current Weintek tag bindings, screens, security and external clients for the candidate simulation/test and UDT fields? No current HMI export or produced/consumed/external reference inventory was supplied.
4. Is the expected-alternate-not-ready policy intentionally a wait, and is blower/fan-on pause during an active convey acceptable? The ladder defines these outcomes; accepted process behavior is not documented.

Until these are resolved, online/offline implementation scope and deletion safety remain partly unknown. The register separates verified code behavior from requested final operation and proposed repairs.
