# Sequence of Operations

**Basis:** customer review draft *Adjuvants Sequence of Operations for Approval*, 30 October 2026 (text extract: `../reference/derived/SOO_2026-10-30_customer_review_draft.md`). The approval fields in that draft are blank, so it is requirements evidence, not customer acceptance.

**As-built source:** `../current/Adjuvants_current.L5X` (see `../current/SOURCE.md` for the fingerprint). Everything marked *Implemented* here is offline-tested only. It has not been imported/verified in Studio 5000, downloaded or commissioned.

**How to read this:** requirement IDs (N, F, W, D) follow the customer draft. Each section states the required behavior, then how the PLC implements it. Where they differ, the difference is listed in [section 10](#10-deviations-and-open-items) rather than smoothed over. Exact rung text comes from `../current/Adjuvants_current_logic.md` or `python tools/adjuvants_rung_query.py`; do not trust a rung number in prose over the parser.

Design records behind this document: `../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md` (current implementation record, state models, release requirements) and `../records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md` (Last Bag state/writer design).

## 1 Arrangements and equipment

| Arrangement | Routing | Completion | Status |
|---|---|---|---|
| Normal campaign | One or both hoppers alternate into one selected blender | Last Bag delivers the entered final quantity | Implemented (`BLENDER_XFR`, `LAST_BAG`) |
| Optional paired campaigns | SCH01 to Blender 7, SCH02 to Blender 8, alternating conveys | Separate Last Bag and completion per campaign | Implemented (`DUAL_*` routines) |
| Bag dump | BGD01 supplies SCH02 instead of BBU02 | Operator End Operation | Implemented (`BGD_OPERATION`, `DUAL_BGD_2`) |

| Source | Receiving hopper | Destinations |
|---|---|---|
| X01BBU01 | X01SCH01 | X01BDR01 (Blender 7) or X01BDR02 (Blender 8) |
| X01BBU02 or X01BGD01 (one at a time) | X01SCH02 | X01BDR01 or X01BDR02 |

Hose-station routes: `X01VLV09` SCH01 to BDR01, `X01VLV08` SCH01 to BDR02, `X01VLV07` SCH02 to BDR01, `X01VLV10` SCH02 to BDR02. No hose or BBU bag/door switches are installed (`BBU_SWITCHES_INSTALLED` false); the operator confirms the displayed hose lineup, bound to the selected `CONVEY_CONFIG`, and changing the route revokes it. The shared blower serves one convey and purge at a time.

**Empty Hopper Weight.** Each hopper's empty status is its valid load-cell weight at or below `X01SCHnn_LDC01.EMPTYALM.SP` (`SCH01_EMPTY`/`SCH02_EMPTY`). It gates Start, ends each discharge and is used for Last Bag. It is a status threshold only; it never tares the scale.

## 2 Normal campaign (N1 to N7)

1. **N1 Setup.** Destination, material, one or both hoppers, source for SCH02 (BBU02 or BGD01). Invalid combinations do not start.
2. **N2 Ready to start.** Every assigned hopper must be empty (`CAMPAIGN_HOPPERS_EMPTY`); an unassigned hopper's material does not block. Hose lineup confirmed for the full `CONVEY_CONFIG`; equipment, setpoint (`SEQUENCE_SETPOINTS_VALID`) and route permissives true. Production and cleaning are mutually exclusive. No bag count is entered.
3. **N3 Bag Loaded.** Authorizes one bag for that BBU. Refill runs when its hopper is free (not transfer-ready, not conveying). The same hopper never refills and conveys at once.
4. **N4 Bag Empty.** Stops that feed, counts the bag and releases the hopper for convey. Accepted while the other hopper conveys. Hopper high stops refill only (`WAIT_REASON` 18); a refill stall is a no-flow wait (19). Neither releases a convey on its own.
5. **N5 Next convey.** SCH01 first when both are selected, then strict alternation. If the expected hopper is not ready, the campaign waits and shows why; when only one hopper still has work, it continues alone.
6. **N6 Convey and purge.** Position route, establish air, run the discharge rotary until the hopper is empty, stop discharge, timed line purge with blower and route retained. The opposite hopper may refill meanwhile.
7. **N7 Repeat.** Consumed Bag Loaded/Bag Empty clear, the hopper is released for refill and the turn passes.

**As implemented (`BLENDER_XFR`):**

- *Scheduler.* `NEXT_HOPPER` initialised at Start (r22/r23). With both selected and no convey yet, the first transfer goes to SCH01 if ready, else SCH02 (r93/r94). At TRANS.7 (r130/r131) `LAST_CONVEY_HOPPER` records the convey and the turn passes to the alternate if it still has work. `ACTIVE_CONVEY_HOPPER` is set at hand-over (r91 to r94) and cleared at TRANS.7/TRANS.9 after accounting and purge. `ACTIVE_REFILL_SOURCE` (1 BBU01, 2 BBU02, 3 BGD01) is a single value, so only one source refills at a time.
- *Accounting.* Settled pre-convey weight captured once in state 2 (r114 onward). In state 5, once post-convey weight is stable, delivered = pre minus post (r125 to r128). Normal deliveries below `MIN_VALID_DELIVERED_WT_SP` count as zero; Last Bag final transfers credit any positive settled decrease. `ACCOUNT_DONE` prevents double counting. Bags are counted only by Bag Empty; one bag may span several hopper fills.
- *History.* One record per campaign in state 6 into the 100-record `CAMPAIGN_HISTORY` (r134 to r136).

## 3 Last Bag and final quantity (F1 to F6)

Routine `LAST_BAG`, tag `LAST_BAG` (`SPG_LAST_BAG`); paired lanes use `DUAL_LAST_BAG[0..1]`. Phases: 0 normal, 1 finish authorized loads, 2 confirm, 3 fill/settle, 4 convey/account, 5 complete.

1. **F1 Request.** Enter `Target_Entry` (lb) and, with two hoppers, `Hopper` (1 or 2); press `Request_PB`. Accepted only during an active, non-aborting campaign with valid settings, `0 < Target_Entry <= Max_Qty_SP` and a BBU-fed hopper. Otherwise `Request_Rejected` with `Reject_Reason` 1 (no campaign/aborting), 2 (settings/entry) or 3 (hopper). New Bag Loaded windows close; authorized bags finish.
2. **F2 Finish normal loads.** Each remaining load needs its Bag Empty and convey; leftover material with no bag is conveyed. `Cancel_PB` in phases 1 and 2 returns to normal loading (Proposed).
3. **F3 Confirm.** Target adjustable until `Confirm_PB`; the final hopper must be empty. `Target` and `Remaining` = entry, `Transferred` = 0. A new Bag Loaded for the final hopper's BBU (only that BBU) is required before filling.
4. **F4 Fill.** Stable start weight captured, then refill stops at `Start_Wt + Fill_Add`, where `Fill_Add` = Remaining less `Cutoff_SP` but at least half of Remaining (Proposed). Settle `Settle_Time_SP`, then release to convey.
5. **F5 Convey and account.** Normal turn, convey to empty, purge, settled post weight. Each completed final convey adds its measured positive decrease once to `Transferred`; `Remaining` = Target less Transferred, minimum 0. An interrupted final transfer (Pause, pressure recovery, fault) keeps its original pre-convey reference and route and is credited only once that transfer finishes.
6. **F6 Continue or complete.** Remaining above `Tolerance_SP` refills the same hopper (phase 3, final bag authorization retained); otherwise phase 5, the final bag is released and the campaign completes with a successful history record. Abort ends the campaign unsuccessfully and cannot complete Last Bag.

**Stopped short.** High level: `High_Level_Hold`, refill stays off, target retained, `Convey_Continue_Avail` offers Convey and Continue (Proposed) or Abort. No flow or bag emptied: refill off, same choices. A Bag Empty during the final fill counts the bag but does not release the convey; a new Bag Loaded continues the fill. Example from the draft: target 1,800 lb, partial transfer 1,200 lb, next refill adds 600 lb above the stable start weight.

**Settings.** `Max_Qty_SP` and `Settle_Time_SP` nonzero (zero blocks Last Bag), `Cutoff_SP >= 0`, `0 <= Tolerance_SP < Max_Qty_SP`. All require commissioning. HMI wait codes: `LAST_BAG.Wait_Reason` (see `../tests/HMI_TEST_PROCEDURE.md` section 0).

## 4 Optional paired campaigns

**Required:** fixed routes SCH01 to Blender 7 and SCH02 to Blender 8, both hoses confirmed at setup, assignments fixed until the pair ends. Each campaign has its own Start, Bag Loaded/Empty, Last Bag, Stop/Continue, Abort and completion. Conveys alternate complete convey-and-purge cycles; one hopper may refill while the other conveys. A paused or unready next campaign keeps its turn; an ended one is skipped. Both must end before a new pair is set up. Shared-equipment faults can stop both.

**As implemented:**

- *Mode.* `DUAL_SETUP_PB` is accepted only when production and CIP/DRY are idle; it confirms both fixed routes, snapshots each material and freezes lane 2's source (`DUAL_BGD_SELECTED`). `DUAL_EXIT_PB` returns to single mode only after both lanes end or before either starts. Rejections set `DUAL_SETUP_REJECTED`. Material and source edits are locked while either lane is unfinished.
- *Contexts.* Lane index 0 = SCH01/Blender 7, 1 = SCH02/Blender 8: `DUAL_CAMPAIGN`, `DUAL_LAST_BAG`, `DUAL_COMMAND`, `DUAL_CONTROL`, `DUAL_HISTORY_WORK`. Concrete per-lane routines (`DUAL_LANE_1`, `DUAL_LAST_BAG_1`, then `DUAL_LANE_2`, `DUAL_LAST_BAG_2`, and `DUAL_BGD_2`) execute with literal `[0]`/`[1]` subscripts (rung numbers mirror `BLENDER_XFR`). Each lane writes its own 100-record history. `DUAL_PRE` r14–r15 also bridge presses of Overview/BBU source buttons (`BLENDER_XFR.BBU0n_BAG_LOADED_PB`, `BBU1/2_Bag_Empty`, `BLENDER_XFR.BGD_LOAD_READY_PB`, `BGD_TRANSFER_PB`, `BGD_END_PB`) into `[0]`/`[1]` when `DUAL_ACTIVE` is true.
- *Arbitration.* `DUAL_OWNER` (0 none, 1, 2) holds the single `SPG_BLP_XFR` convey and is retained through an interrupted transfer; `DUAL_NEXT` starts at lane 1 and alternates after each completed convey/purge. `DUAL_DISPATCH` maps only the owner onto the physical `BLENDER_XFR` interface. Physical output writers stay in Devices.
- *Abort/cancel.* Abort finishes the permitted stop/purge and releases only that lane. An unstarted lane can be cancelled with Abort/Accept without writing a production history record.
- *Power return.* First scan pauses enabled paired campaigns and keeps their contexts (`DUAL_MODE_CONTROL` r6); each needs an operator Continue.
- *Side effect relied on.* In paired mode `DUAL_DISPATCH` r17 forces `BLENDER_XFR.ENABLED` and a nonzero state, which is what blocks manual vessel cleaning during a pair. If that rung changes, recheck SPG_CIP r22/r51.

## 5 Bag dump

**Required:** BGD01 is an alternate source for SCH02. Several manually filled BGD01 loads accumulate in SCH02 before one convey. Discharge stays closed while loading; one Load Ready authorizes a prepared load (several bags). Discharge stops at the BGD empty-weight setting or SCH02 high level; a retained load finishes when SCH02 is available again. Convey release is SCH02 high level or Transfer Hopper (after source discharge stops). End Operation authorizes the last prepared load, clears SCH02 through convey and purge and ends.

**As implemented (`BGD_OPERATION`, called at `BLENDER_XFR` r50):** `BGD_TRANSFER_PB` sets `BGD_TRANSFER_PENDING`, which stops source demand, and transfer-ready latches only after refill is off. `BGD_END_PB` sets `BGD_END_REQUESTED`, retained through partial transfers. High level interrupts BGD discharge but keeps its authorization. Completion requires End, BGD empty, SCH02 valid empty, no retained load and completed convey/purge; the old bag-count budget no longer ends the operation (counts stay as history/diagnostics). The engineer accepted one Load Ready per prepared load and the existing configurable `BGD_EMPTY_WT_SP`. A mixed BBU01 + BGD01 campaign needs both sources ended.

## 6 Operator controls and recovery

| Control | Required | Implemented |
|---|---|---|
| Start | After assigned-hopper empty checks and route/equipment readiness | As required (single and per lane) |
| Bag Loaded / Bag Empty | Separate momentary commands, retained status per BBU | As required |
| Stop / Continue | Controlled pause; stop feed and new transfers; finish purge if air/route available; retain progress | `SPG_BLP_XFR.Pause_PB` / Resume (`DUAL_COMMAND[n]` per lane). A running convey stops its discharge airlock, finishes purge, accounts the partial delivery and keeps the turn. Resume requalifies route, valves, blower and airflow. |
| Abort | Confirmed; stop feed, permitted purge, end as aborted; retained material not declared empty | `Abort_PB` then `Accept_PB`. Purges when permitted, otherwise `CONVEY_RECOVERY_REQUIRED`. History with `COMPLETED_SUCCESSFULLY` = 0 and `ABORT_REASON`. Bag Empty after Abort counts nothing. |
| Hard Stop / sequence reset | Not in the customer draft | `SPG_BLP_XFR.Stop_PB`: one-scan reset, no purge, no history record (decision D1). Service-only; must not be presented on the HMI as the SOO Stop. |
| Valve feedback | Installed open/closed feedback proves position; pinch and butterfly valves alike | ZSO/ZSC proof used where installed. Pinch valves have no position switches (engineer, 3 Nov), so their checks verify command only. See 10.2. |
| HAND / AUTO / OFF | Per device, subject to interlocks and sequence ownership | Existing HOA AOIs unchanged |

**Recovery.** Protective trips and loss of air/route override a requested purge. An interrupted convey keeps its campaign, route and (for Last Bag) pre-convey reference; another campaign is admitted only after that route clears. High pressure during convey stops, purges and returns SPG to idle; after alarm reset the campaign restarts the convey (SPG state 6 is not reached). After Abort, retained material is cleared by the manual procedure. Power-loss restart: see 10.3.

## 7 Wet CIP (W0 to W7)

**Required order:** SCH01, Blender 7 line, SCH02, Blender 8 line; each hopper and its line finish before the next pair. Selected subsets keep that order. Drying is a separately started operation.

1. **W0 Prepare.** Production stopped, material removed, SCH01 to Blender 7 and SCH02 to Blender 8 hoses, water/drain lineup confirmed by operator acknowledgment (`CIP_WET_HOSE_CONFIRM_PB`, bound to `CIP_WET_HOSE_SELECTION`; changing selection invalidates it). Vessels isolated from automatic wet cleaning.
2. **W1 Position hopper.** Close source inlet, air branches and line isolation; open the low-point drain and the wet vent. Positions proven before the rotary starts or Water On is requested.
3. **W2 Wash hopper.** Discharge rotary at its cleaning speed (`CIP_ALK03_SPEED_SP` / `CIP_ALK04_SPEED_SP`, must be positive); operator opens the untagged hopper CIP water valve and acknowledges Water On; wash timer with drain open. Source feeders stopped.
4. **W3 Hopper drain.** Operator closes water and acknowledges Water Off; drain stays open for the drain time, then closes.
5. **W4 Position line.** Close VLV03 (VLV05) and drains; open fixed route VLV09 (VLV10) and outlet VLV01 (VLV02); vessel inlet VLV11 (VLV12) closed. Water at manual VLV04 (VLV06).
6. **W5 Fill/flush.** Water On acknowledged; fill/flush timer with isolation and drains closed, outlet open, rotaries stopped.
7. **W6 Line drain.** Water Off acknowledged, then open VLV03 (VLV05) and BFV01 (BFV03) and drain with route and outlet open; close and restore isolation. Repeat W1 to W6 for SCH02 / Blender 8.
8. **W7 Complete.** Automatic outputs off, completion held until acknowledged.

**As implemented (`SPG_CIP`, `CIP_MODE`):** circuit IDs 1, 3, 2, 4 = SCH01, Blender 7 line, SCH02, Blender 8 line. All Circuits no longer selects the old simultaneous circuit 5.

| State | Action / exit |
|---|---|
| 0 idle | Explicit Start with empty, route and ownership checks |
| 1 select | Next included circuit in 1, 3, 2, 4 order |
| 2 position | Prove path, then the existing stable-position delay (position timeout measures missing proof only) |
| 3 Water On | Hopper: rotary runs, drain open; wait for manual acknowledgment |
| 4 wash | Wash timer while path proved |
| 5 Water Off / drain | Acknowledge off, prove drain open, time drain, close and prove; advance or stop |
| 6 complete | Outputs off; held until acknowledged |

**Wet Stop** (`CIP_WET_STOP_REQUESTED`, also set by a fault code) retains the circuit through manual Water Off and a completed drain/closure. Water acknowledgments are the only evidence the manual valves are shut; there is no automatic pump-off feedback. First scan resets cleaning and clears confirmations; recovery follows the SOP with reconfirmation, and cleaning never restarts automatically.

## 8 Drying (D0 to D3) and blender vessel cleaning

**Required order** as wet CIP; only the active path gets blower air; stop airflow before changing routes.

1. **D0 Prepare.** Wet complete, free water drained, hopper CIP water valves and VLV04/VLV06 manually closed, exhaust path confirmed, valves positioned before the blower starts. Dry hose confirmation `CIP_DRY_HOSE_CONFIRM_PB` (bitmask in `CIP_DRY_HOSE_CONFIRMED_CONFIG`), independent of the wet confirmation.
2. **D1 Dry hopper.** Hopper air branch and dust/exhaust open; source inlet and line isolation closed; blower for the hopper dry time; rotary runs (Proposed) to expose its pockets.
3. **D2 Dry line.** Convey air, line isolation VLV03 (VLV05), fixed route, blender inlet and blender dust valve open; hopper air, line water outlet and drains closed. Blower for line dry time, then stop before repositioning.
4. **D3 Complete.** Blower and rotaries stopped, valves to completion positions, Dry Complete held until acknowledged.

**As implemented (`CIP_DRY`):** same circuit order, no simultaneous paths. Line drying requires `CIP_LINE_DRY_RELEASED`, which is false in the export until the hopper backflow path is confirmed (10.4). Motor demands require current path proof and no dry fault (`CIP_DRY_VALVE_PROOF_LOST` drops them). State 4 holds the outlet until BLP01 and FAN01 feedback are both off; **Dry Stop** (`CIP_DRY_STOP_REQUESTED`) drops motor demand and keeps the path open until feedback confirms airflow stopped, and failed-off feedback holds the path for the operator. X02FAN01 (dust collector) has no automatic drying demand; its automatic demand comes only from production `START_DUST_COLLECTION`. Do not confuse it with X01FAN01, the pressure dilute fan.

**Separate blender vessel cleaning.** Independent Start/Stop per blender (`CIP_MODE.BDR0n_Start_PB` / `Stop_PB`, also on `CIP_DRY`) latch `CIP_BDR0n_VESSEL_OPEN` only when production and automatic CIP/DRY are idle (SPG_CIP r22/r51). The manual Stop cannot remove the automatic dry-line outlet demand. The exact vessel-cleaning valve set is still open (10.5); existing commands were preserved.

## 9 Valve schedules as implemented

Active path only; the inactive path stays isolated. Valve tags per path are in the customer draft section 7 (e.g. SCH01 path: dust X01SCH01, inlet X01SCH02, hopper air X01SCH03, rotary X01ALK03, drain X01BFV01, convey air X01BFV02, isolation X01VLV03, route X01VLV09, outlet X01VLV01, vessel inlet X01VLV11, blender dust X02VLV01).

| Active path | Open / running | Closed / stopped |
|---|---|---|
| Hopper wet (wash and drain) | Dust vent, low-point BFV drain, rotary at cleaning speed | Source inlet, hopper air, convey air, line isolation, route, outlet, vessel inlet, blender dust, blower |
| Line wet fill/flush | Fixed route, line water outlet | Source inlet, air branches, isolation, drain, vessel inlet, blender dust, rotaries, blower |
| Line wet drain | Fixed route, outlet, isolation, BFV drain (after Water Off) | Source inlet, air branches, vessel inlet, blender dust |
| Hopper dry | Hopper air, dust vent, selected rotary, blower | Source inlet, convey air, isolation, drain, route, outlet, vessel inlet |
| Line dry | Convey air, isolation VLV03/05, fixed route, vessel inlet, blender dust, blower | Source inlet, hopper air, dust vent, drain, line water outlet, rotary |

Always: X01BGD03 closed, source feeders X01ALK01/X01ALK02 stopped, cross-routes X01VLV07/X01VLV08 closed during cleaning.

## 10 Deviations and open items

Items here are where the PLC and the customer draft disagree, or where the draft itself leaves the behavior open. They need a customer or engineering answer, not a silent code change.

| # | Topic | Customer draft says | PLC does | Needed |
|---|---|---|---|---|
| 10.1 | Hopper dust valve during wet wash/drain | Section 8 table: **Closed**. W1 text: "establish the wet vent"; W2: "protect dust collection from wash water" | **Open** (Devices X01SCH01/X01SCH05 r4 on active wet circuit 1/2), per engineer instruction that the wet vent is the dust valve | Customer to correct the table or name a different vent. Confirm the dust collector is protected from wash water/mist. |
| 10.2 | Pinch valve position proof | Apply the same proof requirements to pinch and butterfly valves | No pinch switches installed; command-only checks | Customer acknowledgement that VLV03/05 etc. are unproven, or install switches |
| 10.3 | Restart after power loss | Operator command and valid conditions; interrupted convey retains its assignment | **Paired:** campaigns paused and retained. **Single:** first scan resets `BLENDER_XFR` to idle (r0 to r137), clearing bag-active flags, refill owner and Last Bag progress with **no history record** | Engineering decision: retain-and-pause single campaigns like paired mode, or accept and document the loss (and write an aborted record). Not changed. |
| 10.4 | Line-drying hopper backflow | Open: confirm isolation against air back through the stopped rotary | `CIP_LINE_DRY_RELEASED` defaults false | Field confirmation, then set the release |
| 10.5 | Manual vessel-cleaning valve set | Open | Existing commands preserved | Identify exact valve set |
| 10.6 | Hopper CIP water valves | Manual, untagged; verify solenoids | Manual acknowledgments only | Verify; automation needs I/O, sequence, HMI and schedule changes |
| 10.7 | Passive dry exhaust with fan off | Confirm adequacy | No automatic X02FAN01 demand | Commissioning airflow check |
| 10.8 | Hard Stop | Not defined | One-scan reset, no history (D1) | Keep service-only on HMI |
| 10.9 | Commissioning values | Empty weights, purge, cutoff, settle, tolerance, max final qty, BGD empty weight, cleaning speeds | Production cleaning speeds 0; other values as exported | Commission before release |

Release gates (Studio import/verify, structural download, HMI implementation, bench and field tests) are listed in `../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md`, "Release requirements".
