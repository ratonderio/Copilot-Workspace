# Adjuvants HMI build and test guide (Weintek), 2026-12-07

This is the working guide for finishing the Weintek screens and testing the current PLC (phase 19 L5X) from the panel: first the single campaign, then the paired (dual) campaign. It tells you what to bind, what the PLC needs before each button will do anything, and what you should see after each press.

Read with:

- [SHIP_REVIEW_2026-12-07.md](SHIP_REVIEW_2026-12-07.md): review findings and the proposed PLC changes (F1 to F9). Finding numbers below refer to it.
- [December 18 regular campaign checkout](../tests/REGULAR_CAMPAIGN_HMI_CHECKOUT.md) covers the current HMI findings and the six BBU route runs.
- [HMI_PLC_CONTRACT.md](HMI_PLC_CONTRACT.md): the full tag contract. Where this guide and the contract disagree, tell me; the PLC export is the authority.
- [../tests/HMI_TEST_PROCEDURE.md](../tests/HMI_TEST_PROCEDURE.md) and [../tests/TEST_MATRIX.md](../tests/TEST_MATRIX.md): the detailed row-by-row checks (B, L, C, F, G, LB, BG, PA rows). This guide points to them instead of repeating every row.

Nothing in this guide has been run on the Weintek panel or a controller. Expected values come from the ladder and the offline emulator. A difference on the bench is a finding, not a mistake on your part.

## 0. Order of work (the short version)

1. Put the values in (section 3.6) in the offline ACD, verify, and do the structural download to the bench controller (new UDT `SPG_DUAL_CONTROL` and arrays).
2. Build or rebind the screens in this order: Overview fixes (3.1), BBU/Bag Dump (3.2), Last Bag popup (3.3), Setpoints (3.6), Engineering SIM page (3.8). That is enough for every single-campaign test.
3. Run the single-campaign iterations S1 to S8 (section 6) with the SIM plant (section 4).
4. Build the Paired Campaign screen (3.4) and lane Last Bag popups (3.5).
5. Run the paired iterations D1 to D8 (section 7).
6. History screen (3.7), then the closing checks (section 8).

If something does not respond, use the troubleshooting table (section 9) before changing anything.

## 1. How the PLC is organized, in one page

Two modes, switched by `DUAL_ACTIVE`:

| | Single campaign (`DUAL_ACTIVE` = 0) | Paired campaign (`DUAL_ACTIVE` = 1) |
|---|---|---|
| What it does | One campaign, one destination, SCH01 and/or SCH02 alternate into it | Two campaigns: lane 1 SCH01 to Blender 7 (BDR01), lane 2 SCH02 to Blender 8 (BDR02), alternating on the shared blower |
| Campaign data | `BLENDER_XFR`, `LAST_BAG` | `DUAL_CAMPAIGN[0/1]`, `DUAL_LAST_BAG[0/1]`, `DUAL_CONTROL[0/1]` |
| Start / Pause / Resume / Abort / Accept | `SPG_BLP_XFR.Start_PB`, `.Pause_PB`, `.Resume_PB`, `.Abort_PB`, `.Accept_PB` | `DUAL_COMMAND[0/1].Start_PB`, `.Pause_PB`, `.Resume_PB`, `.Abort_PB`, `.Accept_PB` |
| BAG LOADED / BAG EMPTY / BGD buttons | `BLENDER_XFR.BBU0n_BAG_LOADED_PB`, `BBU1_Bag_Empty`, `BBU2_Bag_Empty`, `BLENDER_XFR.BGD_LOAD_READY_PB`, `BGD_TRANSFER_PB`, `BGD_END_PB` | **The same Overview tags.** `DUAL_PRE` passes BBU01 presses to lane 1 and BBU02/BGD presses to lane 2 |
| Status | `BLENDER_XFR.*` | `DUAL_CAMPAIGN[i].*`; `BLENDER_XFR` is only a facade for the owning lane (F6) |

Shared blower: `SPG_BLP_XFR` runs the convey (valves, blower, convey, purge) for whichever campaign owns the turn, in both modes.

State numbers. `BLENDER_XFR.HMI_STATE` and `DUAL_CAMPAIGN[i].HMI_STATE` are copies of a **bit word**, so they read 1, 2, 4, 8 and so on:

| HMI_STATE | Bit | Meaning on the panel |
|---|---|---|
| 1 | 0 | Idle |
| 2 | 1 | Running: refilling or waiting for a hopper |
| 4 | 2 | Preparing convey (weight settling) |
| 8 | 3 | Conveying SCH01 |
| 16 | 4 | Conveying SCH02 |
| 32 | 5 | Post-convey accounting |
| 64 | 6 | Saving history |

`SPG_BLP_XFR.STATES` is the same kind of bit word: 1 idle, 2 ready, 4 valves, 8 blower and airflow, 16 conveying, 32 purge, 64 high-pressure recovery.

## 2. Weintek ground rules

These keep you clear of the usual Weintek-to-Logix problems.

1. **Driver and tags.** Use the Rockwell EtherNet/IP free-tag-name driver and import tags from the L5X (or a Studio tag CSV) of **this** download. Every tag the HMI writes is controller-scoped (checked: the only program-scoped tags are trace and SIM helpers), so the import does not need program scope. Re-import after any download that adds tags (phase 18 added `CAMPAIGN_HIST_VIEW_SOURCE`).
2. **Pushbuttons: use "Set ON", not "Momentary".** Every command PB in this project is cleared by the PLC. "Set ON" writes a single 1 and lets the PLC clear it. "Momentary" also writes a 0 on release; on a very short tap both writes can land between two scans of the rung and the press is lost.
   - **Exception:** `CAMPAIGN_HIST_INC` and `CAMPAIGN_HIST_DEC` (history arrows). `UTILITY` r32/r33 use them as their own ONS storage bits, so the step happens when the tag goes back to **0**. Bind these two as **Momentary**; the step happens on release (existing behavior, test C3).
3. **Selections are maintained, commands are momentary.** `BLENDER_XFR.SCH01_SELECTED`, `.SCH02_SELECTED`, `.BAG_DUMP_SELECTED`, `DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED` are maintained BOOLs: use Toggle. `BLENDER_XFR.BLENDER_CONFIG` is a **SINT**: use two Set Word buttons (write constant 1 and 2) or a Multi-State Switch, with data format 8-bit signed.
4. **Do not write to bits inside DINTs.** Read-only bit lamps on `STATES.n` are fine. Never write `STATES`, `TRANS`, `DUAL_OWNER`, `DUAL_NEXT`, grants or history workspaces.
5. **State text.** For `HMI_STATE` and `SPG_BLP_XFR.STATES`, use a Word Lamp in **LSB** mode if your EBPro version offers it (state = lowest set bit, so 1 shows state 0, 2 shows state 1, up to 64 shows state 6). Otherwise use Value mode with 65 states, or seven bit lamps on `.STATES.0` to `.STATES.6`. For `WAIT_REASON`, `LAST_BAG.Phase`, `.Wait_Reason`, `.Reject_Reason`, `DUAL_OWNER`, `DUAL_NEXT`, use Word Lamps in Value mode with the texts in section 5.
6. **Numbers.** REAL tags: 32-bit float numeric objects. DINT: 32-bit signed. Set entry limits on the numeric input objects (they are your only range check before the PLC's own validity bits).
7. **Material name (STRING_24).** Use an ASCII Input object on `BLENDER_XFR.CAMPAIGN_MATERIAL` (and `DUAL_CAMPAIGN[i].CAMPAIGN_MATERIAL`). Bench check first: type `TEST1` and confirm in Studio that `.LEN` = 5 and `.DATA` holds the text. If the panel writes `.DATA` but leaves `.LEN` at 0, Studio will show an empty string and history will record nothing. Tell me and we will pick a fix. The material name is history-only; it never blocks Start, so this does not hold up any other test.
8. **Enable and visibility.** Use each object's security or visibility settings (interlock on a bit) to grey out or hide objects. The PLC permissives are authoritative regardless, so a missing interlock is cosmetic, never unsafe. For this week, interlock only where the table says **Lock**; everything else can stay enabled with a lamp beside it.
9. **Confirmation dialogs.** Weintek's per-object confirmation request is enough for Start, Abort, Accept, Hose Lineup, BAG EMPTY, Last Bag Request/Confirm, Dual Setup and Dual Exit.
10. **Never on an operator screen:** `SPG_BLP_XFR.Stop_PB` and `.SEQ_RST_PB` (hard service resets: no purge, no history), `all_to_auto`, any `SIM_*` tag, `HOSE_SWITCHES_INSTALLED`, `BBU_SWITCHES_INSTALLED`, `CIP_LINE_DRY_RELEASED`.

## 3. Screen-by-screen bindings

"Keep" means the object exists on your screenshots; "Rebind" means change its tag; "Remove" and "Add" are what they say.

### 3.1 Overview

| Object on screen | Action | Tag | Notes |
|---|---|---|---|
| Destination BDR7 / BDR8 | Keep / Rebind | `BLENDER_XFR.BLENDER_CONFIG` (SINT): write 1 for Blender 7 (BDR01), 2 for Blender 8 (BDR02) | **Lock** while `BLENDER_XFR.ENABLED` or `DUAL_ACTIVE` |
| INCLUDE SCH01 / SCH02 | Keep / Rebind | `BLENDER_XFR.SCH01_SELECTED`, `.SCH02_SELECTED` (Toggle) | **Lock** while `ENABLED` or `DUAL_ACTIVE` |
| BGD toggle | Keep / Rebind | `BLENDER_XFR.BAG_DUMP_SELECTED` (Toggle) | Requires SCH02 included (otherwise `CONFIG_VALID` = 0). **Lock** as above |
| HOSE LINEUP OK | Keep / Rebind | `BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB` (Set ON, confirm dialog) | Dialog: "I have connected every displayed hose. Confirm this lineup?" Hide in paired mode (setup confirms the fixed routes) |
| HOSES OK lamp | Keep / Rebind | `BLENDER_XFR.HOSE_LINEUP_CONFIRMED` | Goes off whenever destination or hoppers change |
| Route lines | Rebind | Visibility on `X01SCH01_X01BDR01_VISIBILITY`, `X01SCH02_X01BDR01_VISIBILITY`, `X01SCH01_X01BDR02_VISIBILITY`, `X01SCH02_X01BDR02_VISIBILITY` | PLC handles single, paired, CIP and hose-switch cases (UTILITY r52 to r55) |
| MATERIAL NAME | Keep / Rebind | `BLENDER_XFR.CAMPAIGN_MATERIAL` (ASCII) | See ground rule 7. Lock while `ENABLED` or `DUAL_ACTIVE` |
| # OF LOADS, # OF BAGS | **Remove** | (none) | No longer used; the PLC does not ask for bag or load counts |
| CAMPAIGN WEIGHT | Keep | `BLENDER_XFR.CAMPAIGN_WEIGHT` (single); in paired mode show the two lane weights on the Paired screen | |
| START | **Add** | `SPG_BLP_XFR.Start_PB` (Set ON, confirm) | Lamp "Ready to start" = `BLENDER_XFR.CONFIG_VALID` AND `CAMPAIGN_HOPPERS_EMPTY`. Hide in paired mode |
| PAUSE | Rebind | `SPG_BLP_XFR.Pause_PB` | Label it **STOP** if you follow the SOO wording (SOO Stop = Pause). Hide in paired mode |
| RESUME | Rebind | `SPG_BLP_XFR.Resume_PB` | SOO "Continue". Hide in paired mode |
| ABORT | Rebind | `SPG_BLP_XFR.Abort_PB` (confirm) | Hide in paired mode |
| ACCEPT ABORT | **Add** | `SPG_BLP_XFR.Accept_PB` (confirm) | Show only while `BLENDER_XFR.ABORT_PENDING`. Abort is not final until Accept |
| LAST BAG | **Add** | Opens the Last Bag popup (3.3) | Single mode only |
| CONVEY STATUS text | Rebind | Word Lamp on `SPG_BLP_XFR.STATES` (LSB) | Section 1 table |
| SYSTEM CONTROL text | Rebind | Word Lamp on `BLENDER_XFR.HMI_STATE` (LSB) plus a second Word Lamp on `BLENDER_XFR.WAIT_REASON` (Value) | Section 5 texts |
| Hopper weights | Keep | `BLENDER_XFR.SCH01_WEIGHT`, `.SCH02_WEIGHT` | |
| Empty indication | **Add** | `SCH01_EMPTY`, `SCH02_EMPTY` lamps beside each weight | "Empty" means at or below the Empty Hopper Weight |
| Start-blocked hint | **Add** (optional) | Lamp on `CAMPAIGN_HOPPERS_EMPTY` = 0 while idle: "Assigned hopper not empty" | |
| Paused / Abort lamps | **Add** | `BLENDER_XFR.CAMPAIGN_PAUSED`, `.ABORT_PENDING` | |
| PAIRED CAMPAIGN | **Add** | Navigation to the Paired screen (3.4); lamp `DUAL_ACTIVE` | When `DUAL_ACTIVE` = 1, show a banner "PAIRED CAMPAIGN ACTIVE: use the Paired screen" |
| ALARM RESET | Keep | `SPG_BLP_XFR.Alarm_Reset_PB` | Works in both modes |
| CIP MODE | Keep | (existing cleaning screens) | Out of scope for this test |

### 3.2 Bulk Bag Unloaders and Bag Dump screen

These buttons serve **both** modes; do not duplicate them on the Paired screen. In paired mode BBU01 belongs to lane 1, BBU02 and the bag dump to lane 2.

| Object | Tag | Notes |
|---|---|---|
| BBU01 BAG LOADED | `BLENDER_XFR.BBU01_BAG_LOADED_PB` | Lamp: single `BLENDER_XFR.BBU01_BAG_ACTIVE`; paired `DUAL_CAMPAIGN[0].BBU01_BAG_ACTIVE`. Optional "press now" lamp: single `LAST_BAG.BBU01_Arm_Window`, paired `DUAL_LAST_BAG[0].BBU01_Arm_Window` |
| BBU02 BAG LOADED | `BLENDER_XFR.BBU02_BAG_LOADED_PB` | Lamps as above with `BBU02` and index `[1]` |
| BBU01 BAG EMPTY (BAG CONFIRM EMPTY) | `BBU1_Bag_Empty` (controller BOOL, confirm) | Dialog: "Confirm the BBU01 bag is empty. This stops its feed and releases the hopper to convey." Lamps: `BBU01_MATERIAL_SEEN`, `BBU01_NO_FLOW` |
| BBU02 BAG EMPTY | `BBU2_Bag_Empty` (confirm) | Same, BBU02 |
| BAG DUMP LOADED | `BLENDER_XFR.BGD_LOAD_READY_PB` | This is the SOO "Load Ready": one press authorizes one prepared load (several manual bags). Reject lamp: single `BLENDER_XFR.BGD_LOAD_READY_REJECTED`, paired `DUAL_CAMPAIGN[1].BGD_LOAD_READY_REJECTED` |
| TRANSFER HOPPER | **Add** `BGD_TRANSFER_PB` (confirm) | Stops BGD discharge and conveys what SCH02 holds. Requires SCH02 not empty. Status: `BGD_TRANSFER_PENDING` (paired `DUAL_CONTROL[1].BGD_Transfer_Pending`) |
| END OPERATION | **Add** `BGD_END_PB` (confirm) | Loading finished; authorizes the final prepared load and ends after BGD empty, SCH02 empty and purge. Status: `BGD_END_REQUESTED` (paired `DUAL_CONTROL[1].BGD_End_Requested`) |
| BGD weight | `BLENDER_XFR.BGD01_WEIGHT` | |

Why the paired lamps differ: the PLC's lane copies of `BAG_ACTIVE` live in `DUAL_CAMPAIGN[i]`. If you do not want two lamp sets, show the single-mode lamps only and put the paired lamps on the Paired screen.

### 3.3 Last Bag popup (single mode)

| Object | Tag | Notes |
|---|---|---|
| Final quantity entry (lb) | `LAST_BAG.Target_Entry` (REAL) | Entry limits 0 to `LAST_BAG.Max_Qty_SP`; show the maximum beside it |
| Final hopper | `LAST_BAG.Hopper` (DINT, Set Word 1 or 2) | Only matters when both hoppers are in the campaign; the PLC sets it in a one-hopper campaign |
| LAST BAG | `LAST_BAG.Request_PB` (confirm) | |
| CONFIRM FINAL TARGET | `LAST_BAG.Confirm_PB` (confirm) | Show when `LAST_BAG.Phase` = 2 |
| CANCEL LAST BAG | `LAST_BAG.Cancel_PB` | Phases 1 and 2 only |
| CONVEY AND CONTINUE | `LAST_BAG.Convey_Continue_PB` | Show while `LAST_BAG.Convey_Continue_Avail` |
| Step and prompt | `LAST_BAG.Phase`, `.Wait_Reason` (Word Lamps, section 5) | |
| Rejected | `LAST_BAG.Request_Rejected` lamp and `.Reject_Reason` text | |
| Readouts | `LAST_BAG.Target`, `.Transferred`, `.Remaining`, `.Fill_Progress` | SOO required display |
| Indications | `LAST_BAG.High_Level_Hold`, `.Complete` | |

### 3.4 Paired Campaign screen (new)

Layout suggestion: one column per lane, a shared strip at the top.

**Shared strip**

| Object | Tag | Notes |
|---|---|---|
| Paired mode lamp | `DUAL_ACTIVE` | |
| Fixed routes graphic | Text: "Lane 1: SCH01 to Blender 7. Lane 2: SCH02 to Blender 8." Route lines follow the visibility tags automatically | |
| Lane 2 source | `DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED` (Toggle) | BBU02 when off, bag dump when on. **Set before SETUP**; frozen afterwards. **Lock** while `DUAL_ACTIVE` and either lane not Ended |
| Lane material names | `DUAL_CAMPAIGN[0].CAMPAIGN_MATERIAL`, `DUAL_CAMPAIGN[1].CAMPAIGN_MATERIAL` (ASCII) | **Set before SETUP**; the PLC snapshots and then restores them every scan, so edits after setup are ignored |
| SETUP PAIRED CAMPAIGN | `DUAL_SETUP_PB` (confirm) | Dialog must be the hose acknowledgment: "Confirm SCH01 is connected to Blender 7 and SCH02 to Blender 8." Setup also copies the current single-mode and Last Bag setpoints into both lanes |
| Setup rejected lamp | `DUAL_SETUP_REJECTED` | Latched by any setup press, cleared only by a successful setup. It means "the last setup attempt was refused", not "something is wrong now" |
| EXIT PAIRED MODE | `DUAL_EXIT_PB` (confirm) | Accepted only when both lanes have Ended, or neither has started, and no lane owns the blower |
| Blower owner | Word Lamp `DUAL_OWNER`: 0 "None", 1 "Lane 1", 2 "Lane 2" | Read only |
| Next turn | Word Lamp `DUAL_NEXT`: 1 "Lane 1", 2 "Lane 2" | Read only. This is the operator's only clue when a lane is ready and waiting for the other lane (that wait shows `WAIT_REASON` = 0) |
| Convey status | `SPG_BLP_XFR.STATES` (LSB) | |
| Alarm reset | `SPG_BLP_XFR.Alarm_Reset_PB` | |

**Per lane** (`i` = 0 for lane 1, 1 for lane 2; `n` = 1 or 2)

| Object | Tag | Notes |
|---|---|---|
| START | `DUAL_COMMAND[i].Start_PB` (confirm) | Accepted when the lane's hopper is empty (`DUAL_CONTROL[i].Empty`), `DUAL_CAMPAIGN[i].CONFIG_VALID`, lane idle, not already Started/Ended |
| STOP (pause) | `DUAL_COMMAND[i].Pause_PB` | |
| CONTINUE | `DUAL_COMMAND[i].Resume_PB` | Also required for each running lane after a power return or Program to Run |
| ABORT | `DUAL_COMMAND[i].Abort_PB` (confirm) | Before the lane starts, Abort then Accept **cancels** the lane (marks it Ended, no history) |
| ACCEPT ABORT | `DUAL_COMMAND[i].Accept_PB` (confirm) | Show while `DUAL_CAMPAIGN[i].ABORT_PENDING` |
| LAST BAG | Opens the lane popup (3.5) | |
| State | `DUAL_CAMPAIGN[i].HMI_STATE` (LSB) | |
| Wait reason | `DUAL_CAMPAIGN[i].WAIT_REASON` (Value, section 5) | |
| Lamps | `DUAL_CONTROL[i].Started`, `.Ended`, `.Empty`; `DUAL_CAMPAIGN[i].CAMPAIGN_PAUSED`, `.ABORT_PENDING`, `.SCH0n_TRANSFER_READY`, `.BBU0n_BAG_ACTIVE`, `.BBU0n_NO_FLOW` | |
| Weights | `DUAL_CAMPAIGN[i].SCH0n_WEIGHT`, `.CAMPAIGN_WEIGHT` | |
| Bag count | `DUAL_CAMPAIGN[i].BBU_BAGS_COMPLETED` (lane 2 also `.BGD_LOADS_COMPLETED`) | |

Lock all single-mode setup objects on the Overview while `DUAL_ACTIVE` (3.1). After Exit, the operator must reselect destination and hoppers and press HOSE LINEUP OK again; the PLC clears the single-mode selections during paired operation (F6).

Running one lane only: just start that lane. Since phase 18 a lane that is not running passes its turn. Cancelling the unused lane (ABORT, then ACCEPT) is optional; it marks the lane Ended so the pair can be exited or set up again without waiting.

### 3.5 Lane Last Bag popups

Same layout as 3.3, bound to `DUAL_LAST_BAG[i]`: `.Target_Entry`, `.Request_PB`, `.Confirm_PB`, `.Convey_Continue_PB`, `.Cancel_PB`, `.Phase`, `.Wait_Reason`, `.Reject_Reason`, `.Request_Rejected`, `.Target`, `.Transferred`, `.Remaining`, `.Fill_Progress`, `.High_Level_Hold`, `.Complete`, `.Convey_Continue_Avail`. No hopper selector (each lane has one hopper). The final bag is loaded with the normal BBU0n BAG LOADED button on the BBU screen.

### 3.6 Setpoints page (supervisor) and the values to enter now

Phase 19 (2026-12-07, engineer-approved) wrote the "Proposed ship default" column into the L5X, so the download carries a startable set; the "Before phase 19" column shows what was stored. Give supervisors this page for commissioning adjustments. Paired lanes receive copies **at DUAL SETUP**, so change values in single mode and set up the pair afterwards.

| Tag | PLC rule | Bench / SIM value | Before phase 19 | Proposed ship default (assumption), in the L5X since phase 19 |
|---|---|---|---|---|
| `X01SCH01_LDC01.EMPTYALM.SP` (lb) | Empty Hopper Weight; also the convey stop point | 1.0 | 10.0 (placeholder) | 5.0, same on both hoppers (the 10 lb is a placeholder, engineer 2026-12-07) |
| `X01SCH02_LDC01.EMPTYALM.SP` (lb) | as above | 1.0 | 1.0 | as above |
| `BLENDER_XFR.RESIDUAL_WT_SP` (lb) | >= **both** Empty Hopper Weights | 2.0 | 0.0 | Equal to the larger Empty Hopper Weight |
| `BLENDER_XFR.WEIGHT_STABILITY_BAND_SP` (lb) | > 0 | 0.5 | 0.0 | 1.0 |
| `BLENDER_XFR.WEIGHT_STABILITY_TIME_SP` (s) | > 0 (Last Bag also needs it) | 2.0 | 0.0 | 3.0 |
| `BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP` (lb) | >= 0 | 0.1 | 0.0 | 5.0 |
| `BLENDER_XFR.BBU_STALL_BAND_SP` (lb) | > 0 with a BBU source | 1.0 | 0.0 | 2.0 |
| `BLENDER_XFR.BBU_STALL_TIME_SP` (s) | > 0 with a BBU source | 5.0 | 0.0 | 20.0 |
| `BBU_MIN_DELIVERY_WT_SP` (lb, controller tag) | > 0 with a BBU source | 1.0 | 1.0 | 1.0 |
| `BLENDER_XFR.BGD_MIN_LOAD_WT_SP` (lb) | > `BGD_EMPTY_WT_SP` with BGD | 10.0 | 0.0 | 25.0 |
| `BLENDER_XFR.BGD_EMPTY_WT_SP` (lb) | | 1.0 | 0.0 | 5.0 |
| `BLENDER_XFR.BGD_EMPTY_TIME_SP` (s) | > 0 with BGD | 1.0 | 0.0 | 5.0 |
| `BLENDER_XFR.BGD_MIN_DELIVERY_WT_SP` (lb) | >= 0 | 1.0 | 0.0 | 1.0 |
| `BLENDER_XFR.BGD_STALL_BAND_SP` (lb) | > 0 with BGD | 0.5 | 0.0 | 2.0 |
| `X01ALK03_VFD.CMD_SPD.HA_SP` (Hz) | > 0 when SCH01 is used | 30 | **0.0** | 30 (matches ALK04) |
| `X01ALK04_VFD.CMD_SPD.HA_SP` (Hz) | > 0 when SCH02 is used | 30 | 30.0 | 30 |
| `LAST_BAG.Max_Qty_SP` (lb) | > 0, > tolerance | 400 | 0.0 | Below a full bag and below the hopper's usable capacity; 400 until the customer says otherwise |
| `LAST_BAG.Cutoff_SP` (lb) | >= 0 | 5 | 0.0 | 5 |
| `LAST_BAG.Settle_Time_SP` (s) | > 0 | 2 | 0.0 | 5 |
| `LAST_BAG.Tolerance_SP` (lb) | >= 0 and < max | 2 | 0.0 | 2 |

Ship defaults are engineering assumptions in place of customer values; record what you actually use in `COMMISSIONING_NOTES.md`. Bench values match the SIM baseline loader so the existing test rows stay valid.

Do not put the SPG timers (`SPG_BLP_XFR.TIMERS_PRE[...]`) or the pressure transmitter scaling on this page. **The stored transmitter scaling is broken (F8): until it is corrected, every convey faults the moment it starts, in SIM and in the field.** If you test before it is fixed, press `SIM_LOAD_BASELINE_PB`, which sets Scaled_Min/Max to 0/15 (bench only; it also overwrites the values above with bench values).

### 3.7 Campaign History

| Object | Tag | Notes |
|---|---|---|
| Record index | `CAMPAIGN_HIST_VIEW_INDX` (SINT, 0 to 99) | Numeric entry allowed; the PLC forces out-of-range values to 0 |
| Previous / Next | `CAMPAIGN_HIST_DEC` / `CAMPAIGN_HIST_INC` | **Momentary** (ground rule 2 exception) |
| Record fields | `CAMPAIGN_HIST_VIEW_CURRENT.DATETIME.Year` ... `.Second`, `.CAMPAIGN_MATERIAL`, `.CAMPAIGN_WEIGHT`, `.CAMPAIGN_SCH01_WEIGHT`, `.CAMPAIGN_SCH02_WEIGHT`, `.BBU_BAGS_COMPLETED`, `.BGD_LOADS_COMPLETED`, `.COMPLETED_SUCCESSFULLY`, `.ABORT_REASON` | Show "Aborted" when `COMPLETED_SUCCESSFULLY` = 0 |
| Latest record pointer | `BLENDER_XFR.CAMPAIGN_INDEX` | Next slot to be written |
| Source selector | `CAMPAIGN_HIST_VIEW_SOURCE` (DINT): Set Word 0 "Single", 1 "Lane 1", 2 "Lane 2" | Phase 18. Selects which history the same viewer shows. Show the matching latest pointer: `BLENDER_XFR.CAMPAIGN_INDEX`, `DUAL_CAMPAIGN[0].CAMPAIGN_INDEX` or `DUAL_CAMPAIGN[1].CAMPAIGN_INDEX` |

### 3.8 Engineering SIM page (password-protected)

| Object | Tag | Notes |
|---|---|---|
| SIM ENABLE | `SIM_ENABLED` (Toggle) | Big banner while on: "SIM ACTIVE: physical outputs isolated" |
| ENGINEER PERMIT | `SIM_TEST.Engineer_Permit` (Toggle) | |
| ALL TO AUTO | `all_to_auto` (Momentary is fine here; it is a maintained command the PLC does not clear, so release must write 0) | |
| PREPARE SIM SESSION | `SIM_HMI_PREP_PB` (Set ON) | Lamp `SIM_HMI_PREP_OK` = ready to prepare; `SIM_HMI_ACTIVE` = running |
| END SIM SESSION | `SIM_HMI_END_PB` (Set ON) | Only when idle |
| LOAD BASELINE (optional) | `SIM_LOAD_BASELINE_PB`; lamp `SIM_BASELINE_LOAD_OK` | Writes the bench values in 3.6 and **field values too** (F2). Bench only |
| SCH01 / SCH02 initial weight | `X01SCH01_LDC01.WT.SIM.Value`, `X01SCH02_LDC01.WT.SIM.Value` (REAL) | "Stuff a number" here to put material in a hopper |
| Bag masses | `SIM_ACTIVE_CASE.BBU01_Bag_Mass`, `.BBU02_Bag_Mass`, `.BGD_Load_Mass` (REAL) | Prep sets the BBU bags to 200; set the BGD load mass yourself (must be above `BGD_MIN_LOAD_WT_SP`) |
| PLACE BGD LOAD | `SIM_HMI_LOAD_BGD_PB` (Set ON) | Puts one simulated load in the bag dump |
| Plant speed | `SIM_PLANT.Fill_Rate_Per_s`, `.Convey_Rate_Per_s` | Defaults 20 and 30 lb/s; raise them to shorten tests |
| Fault injection | `SIM_PLANT.Forced_Faults` (DINT) | Bits: 4 dust fan, 8 dust filter high, 16 high pressure, 32 pressure zero, 64 blower feedback, 512 SCH01 no weight change, 1024 SCH02 no weight change. Write 0 to clear |

If you do not want to build this page yet, every one of these can be written from Studio's Monitor Tags while the HMI drives the process. That is a perfectly good way to run this week's tests.

## 4. Simulating with the HMI: what works and what does not

**Short answer to "can I just stuff numbers into SIM values":** for spot checks yes, for running campaigns no. Use the SIM plant session; it does the stuffing for you.

How the SIM works:

- `SIM_ENABLED` = 1 makes every device answer its own command (motor running feedback, valve open/closed proof) and stops every physical output in `Panel_1_DO`.
- The SIM plant (`SIM_PLANT`, started by `SIM_HMI_PREP_PB`) is a small mass model. When the PLC runs a BBU airlock, weight flows from the simulated bag into the hopper at the fill rate. When the PLC conveys, weight leaves the hopper at the convey rate, but only if the blower, valves and route are right. It reads `BLENDER_XFR`, which is also the paired facade, so it works in both modes.
- Your HMI presses (BAG LOADED, BAG EMPTY, Start and so on) are the real operator actions. The plant only replaces the physical material.

Why hand-written weights are not practical for whole campaigns: the PLC watches for weight rising during refill (stall/no-flow detection after `BBU_STALL_TIME_SP`), for material actually arriving (`MATERIAL_SEEN`), for weight falling during convey (SPG no-weight-change fault), and for stable weights before and after convey. Typing numbers fast enough and in the right pattern is a losing game.

Where stuffing a number **is** the right tool:

- Put 50 lb in SCH01 while idle and confirm Start is refused (`SCH01_EMPTY` = 0, `CAMPAIGN_HOPPERS_EMPTY` = 0). Test B4.
- Leave 1.5 lb in the final hopper and confirm Last Bag cannot confirm the target. Test L3.
- Make a bag bigger than a hopper (`BBU01_Bag_Mass` = 700) to see the high-level hold. Test B5.

### 4.1 Session start (do this after every download or Program to Run)

Every download and every Program to Run clears `SIM_ENABLED`, `SIM_HMI_ACTIVE` and the plant (first-scan rung). A single campaign in progress resets; paired lanes pause.

1. Controller isolated from field power, or output modules disconnected. (SIM suppresses outputs, but a forgotten SIM bit after a download is the classic surprise.)
2. `SIM_ENABLED` = 1, `SIM_TEST.Engineer_Permit` = 1.
3. The 3.6 values are in the L5X since phase 19. Until the pressure scaling (F8) is corrected, also press `SIM_LOAD_BASELINE_PB` (it fixes the scaling for SIM but replaces the 3.6 values with bench values; both are fine for the test rows).
4. `all_to_auto` = 1, then 0. Press `SPG_BLP_XFR.Alarm_Reset_PB`.
5. Check `SIM_HMI_PREP_OK` = 1. If it is 0: something is not idle (campaign, CIP, SPG), the autonomous SIM suite is on, or a plant parameter is zero.
6. Press `SIM_HMI_PREP_PB`. Expect `SIM_HMI_ACTIVE` = 1, `SIM_PLANT.Active` = 1, both hopper weights 0, `SCH01_EMPTY` = `SCH02_EMPTY` = 1, bag masses 200.
7. Optional speed-up: `SIM_PLANT.Fill_Rate_Per_s` = 40, `.Convey_Rate_Per_s` = 60.

To end: idle everything, press `SIM_HMI_END_PB`, then `SIM_ENABLED` = 0.

## 5. Code texts for Word Lamps

### `WAIT_REASON` (`BLENDER_XFR` and `DUAL_CAMPAIGN[i]`)

| Value | Operator text |
|---|---|
| 0 | (blank; while running and ready, in paired mode, see "Next turn") |
| 1 | SCH01 refilling |
| 2 | SCH02 refilling |
| 3 | BBU01: load the next bag, then press BAG LOADED |
| 4 | BBU02: load the next bag, then press BAG LOADED |
| 5 | Bag dump: prepare the next load, then press BAG DUMP LOADED (or TRANSFER / END) |
| 6 | SCH01 ready: hose lineup not confirmed |
| 7 | SCH02 ready: hose lineup not confirmed |
| 8 | Destination not selected |
| 9 | Waiting for dust collection (fan not proven or filter high) |
| 10 | Convey recovery required: restore air/route, then CONTINUE |
| 11 | Paused: press CONTINUE |
| 12 | Convey complete: accounting |
| 13 | Preparing convey: weight settling |
| 14 | Abort requested: press ACCEPT ABORT to confirm |
| 15 | BBU01: press BAG LOADED when the bag is hung |
| 16 | BBU02: press BAG LOADED when the bag is hung |
| 17 | Abort accepted: purging and ending |
| 18 | BBU01 bag loaded but SCH01 not filling (high level, no flow or dust collection): press BAG EMPTY when the bag is done |
| 19 | BBU02 bag loaded but SCH02 not filling: press BAG EMPTY when the bag is done |

### `LAST_BAG.Phase` / `DUAL_LAST_BAG[i].Phase`

0 Normal loading; 1 Finishing normal loads; 2 Confirm final target; 3 Final fill; 4 Final convey; 5 Complete.

### `LAST_BAG.Wait_Reason` / `DUAL_LAST_BAG[i].Wait_Reason`

| Value | Operator text |
|---|---|
| 1 | Finish the normal loads (press BAG EMPTY for each) |
| 2 | Confirm the final target |
| 3 | Final hopper not empty |
| 4 | Capturing start weight |
| 5 | Load the final bag, then press BAG LOADED |
| 6 | Final fill in progress |
| 7 | No flow: BAG EMPTY then load a new bag, CONVEY AND CONTINUE, or ABORT |
| 8 | Stopped short (high level): CONVEY AND CONTINUE or ABORT |
| 9 | Target reached: settling |
| 10 | Final convey |
| 11 | Last Bag complete |

### `LAST_BAG.Reject_Reason`

1 No campaign, or an abort is in progress; 2 Target or Last Bag settings invalid; 3 Hopper not usable.

### `BLENDER_XFR.ABORT_REASON` and history `ABORT_REASON`

0 None; 1 Operator abort; other values come from fault paths: show the number.

## 6. Single campaign: stage by stage, then the iterations

### 6.1 What the PLC expects at each stage

| Stage | You do | PLC needs (if nothing happens, check these) | You should see |
|---|---|---|---|
| A. Idle | Nothing | `DUAL_ACTIVE` = 0, no CIP running | `HMI_STATE` 1, `OPERATION_MODE` 0, hopper Empty lamps on |
| B. Select | Destination, INCLUDE SCH01 and/or SCH02, optional BGD, material | Idle (`STATES.0`, not `ENABLED`) | `BLENDER_XFR.CONVEY_CONFIG` 1 to 6 (1 SCH01 to BDR01, 2 SCH02 to BDR01, 3 both to BDR01, 4 SCH01 to BDR02, 5 SCH02 to BDR02, 6 both to BDR02); route lines appear; HOSES OK off |
| C. Hose lineup | HOSE LINEUP OK | A valid `CONVEY_CONFIG` | `HOSE_LINEUP_CONFIRMED` = 1, `HOSE_LINEUP_CONFIRMED_CONFIG` = `CONVEY_CONFIG`; `CONFIG_VALID` = 1 if the 3.6 values are valid |
| D. Start | START | `CONFIG_VALID` = 1 **and** `CAMPAIGN_HOPPERS_EMPTY` = 1 | `ENABLED` = 1, `HMI_STATE` 2, `OPERATION_MODE` 1, `WAIT_REASON` 15 (or 16), BAG LOADED window open |
| E. Bag loaded | BBUn BAG LOADED | Hopper in the campaign, no bag already active, arm window open | `BBUn_BAG_ACTIVE` = 1; after dust collection proves (a few seconds) the airlock runs, `WAIT_REASON` 1 or 2, weight rises |
| F. Bag runs out | Nothing yet | | About `BBU_STALL_TIME_SP` after the weight stops rising: `BBUn_NO_FLOW` = 1, `WAIT_REASON` 18 or 19. **No convey yet.** It waits indefinitely |
| G. Bag empty | BAG EMPTY | `BBUn_BAG_ACTIVE` and `BBUn_MATERIAL_SEEN` | `BBU_BAGS_COMPLETED` +1, `SCHn_TRANSFER_READY` = 1, `HMI_STATE` 4 (`WAIT_REASON` 13), then 8 or 16 while SPG runs 4, 8, 16, 32; weight falls to the Empty Hopper Weight; purge; `HMI_STATE` 32, then back to 2 |
| H. Next bag | Next BAG LOADED | | `WAIT_REASON` 3 or 15/16 prompts for it; with both hoppers, the other hopper may refill while one conveys, never both conveying |
| I. Last Bag | Last Bag popup: target, Request, Confirm, final BAG LOADED | `LAST_BAG.Settings_Valid`, target <= max, campaign running | Phase 1 (finish normal loads), 2 (confirm), 3 (final fill), 4 (final convey), 5 (complete) |
| J. Complete | Nothing | | `ENABLED` = 0, `HMI_STATE` 1, `CAMPAIGN_INDEX` +1, record with `COMPLETED_SUCCESSFULLY` = 1 |

Stop/Continue (pause), Abort and Accept can be used at any stage after D; see S6 and S7.

### 6.2 Iterations

Run these in order; each takes 2 to 5 minutes with default SIM rates. Detailed expected values are in `tests/HMI_TEST_PROCEDURE.md`; the right-hand column names the rows.

| ID | Scenario | Steps | Pass when | Rows |
|---|---|---|---|---|
| S1 | SCH01 to Blender 7, one bag, Last Bag 150 lb | Stages B to J with SCH01 only, destination 7 | About 199.5 lb normal plus 150 lb final; history record successful | B1a to B1i |
| S2 | SCH02 to Blender 8, same | SCH02 only, destination 8, BBU02 buttons | `CONVEY_CONFIG` 5; PLC sets the final hopper to 2 | B2 |
| S3 | Both hoppers to Blender 8 | Both INCLUDE, destination 8; BAG LOADED on both; BAG EMPTY on each when its bag runs out; Last Bag on hopper 2 | SCH01 conveys first while SCH02 refills, then SCH02; never two conveys at once | B3 |
| S4 | Start refused with material in the hopper | Idle: SCH01 SIM weight 5; SCH01 only; confirm; START. Then weight 0; START | First press does nothing (`CAMPAIGN_HOPPERS_EMPTY` = 0); second starts | B4 |
| S5 | Pause during refill and during convey | Pause 5 s into refill, Continue; later pause 8 s into convey, Continue | Refill stops and resumes; convey stops feed, purges, holds, then finishes the remainder; weight counted once | B6, B7, L10 |
| S6 | Abort and Accept | 8 s into a convey press ABORT (`WAIT_REASON` 14), then ACCEPT | Purge, campaign ends, record `COMPLETED_SUCCESSFULLY` = 0, `ABORT_REASON` = 1 | B8, B9 |
| S7 | Bag dump campaign | SCH02 only plus BGD; START (`WAIT_REASON` 5); `BGD_Load_Mass` = 150; PLACE BGD LOAD; when the BGD weight is stable press BAG DUMP LOADED; repeat once; then END OPERATION | Loads accumulate in SCH02 without conveying; END conveys once and completes | BG1, BG3 |
| S8 | Last Bag edge cases | Rejections, Cancel, high-level hold with Convey and Continue | As listed | L1 to L9 |

Do S1 three times in a row before moving on. That is your evidence that history, counters and re-arming survive repetition.

## 7. Paired campaign: stage by stage, then the iterations

### 7.1 What the PLC expects at each stage

| Stage | You do | PLC needs | You should see |
|---|---|---|---|
| P0. Preconditions | Finish or abort any single campaign; set the 3.6 values in single mode | Single campaign not ENABLED, no CIP, blender vessel cleaning closed, SPG idle or ready | |
| P1. Prepare | Lane material names; lane 2 source (BBU02 or bag dump) | Not yet set up (or both previous lanes Ended) | |
| P2. Setup | SETUP PAIRED CAMPAIGN (hose acknowledgment) | P0 conditions | `DUAL_ACTIVE` = 1, `DUAL_SETUP_REJECTED` = 0, `DUAL_OWNER` 0, `DUAL_NEXT` 1, both route lines (SCH01 to 7, SCH02 to 8) visible, Overview banner |
| P3. Start lanes | Lane 1 START and/or lane 2 START | Lane hopper empty, lane `CONFIG_VALID` | `DUAL_CONTROL[i].Started` = 1, lane `HMI_STATE` 2, lane `WAIT_REASON` 15 / 16 |
| P4. Bags | BBU01 BAG LOADED (lane 1), BBU02 BAG LOADED or bag dump (lane 2), using the BBU screen buttons | As single stage E, per lane | Lane `BBUn_BAG_ACTIVE`; both hoppers may refill at the same time (each lane has its own source); one conveys at a time |
| P5. Bag empty | BBU1 / BBU2 BAG EMPTY | | Lane `SCHn_TRANSFER_READY` = 1. Lane 1 gets the first turn: `DUAL_OWNER` 1, convey to Blender 7, purge, `DUAL_OWNER` 0, `DUAL_NEXT` 2 |
| P6. Alternate | Keep loading bags | The next lane must be ready; a paused lane holds its turn | Owner alternates 1, 2, 1, 2; a lane waiting for the other shows `WAIT_REASON` 0 and "Next turn" names the other lane |
| P7. Last Bag per lane | Lane popup: target, Request, Confirm, final BAG LOADED | As single stage I, per lane | Lane final readouts; the other lane keeps alternating |
| P8. Lane complete | | | `DUAL_CONTROL[i].Ended` = 1, lane `HMI_STATE` 1, lane history +1. The other lane continues alone |
| P9. Exit or new pair | EXIT PAIRED MODE, or SETUP again for a new pair | Both lanes Ended (or neither started), `DUAL_OWNER` 0 | Exit: `DUAL_ACTIVE` = 0, single-mode selections cleared; reselect and reconfirm hoses before a single campaign |

### 7.2 Iterations

| ID | Scenario | Steps | Pass when | Rows |
|---|---|---|---|---|
| D1 | Setup and exit without starting | P1, P2, then EXIT | `DUAL_ACTIVE` returns to 0; Overview single controls usable again after reselecting | PA1 |
| D2 | Both lanes, two bags each, then Last Bag on each | P1 to P9 with bag masses 200; Last Bag 50 lb lane 1, 80 lb lane 2 | Strict alternation; each lane's history has its own material and weight; no two conveys at once | PA1, PA7 |
| D3 | One lane only | (a) Setup; start lane 2 only; two bags and Last Bag. (b) Repeat with lane 1 only. (c) Setup; ABORT then ACCEPT on lane 2 before starting lane 1 | (a)/(b) the started lane conveys every bag and completes while the other lane sits unstarted (`DUAL_NEXT` flips to the running lane). (c) lane 2 Ended with no history; lane 1 completes. EXIT works after the running lane ends only if the other was cancelled or also ended | PA5, phase 18 |
| D4 | Pause holds the turn | Both running; pause lane 1 while lane 2 refills | Lane 2 finishes refilling but waits (`DUAL_NEXT` 1); CONTINUE lane 1 and alternation resumes | PA2 |
| D5 | Abort one lane | Both running; ABORT and ACCEPT on lane 1 mid-campaign | Lane 1 ends unsuccessful; lane 2 continues to completion | PA4 |
| D6 | Lane 2 from the bag dump | P1 with lane 2 source = bag dump; loads via PLACE BGD LOAD and BAG DUMP LOADED; END OPERATION | Lane 2 ends by End Operation; lane 1 Last Bag is independent | PA8 |
| D7 | Power return (observation only) | Both lanes running; Program then Run; re-enable `SIM_ENABLED` and the permit | Immediately after Run: both enabled lanes show paused, `DUAL_OWNER` and lane progress kept. Then end both lanes with ABORT and ACCEPT | PA6 |
| D8 | New pair after a pair | After D2, change lane material names, SETUP again | Accepted only after both lanes Ended; new materials frozen; old histories kept | PA9 |

D7 note: the first scan clears the SIM plant, and `SIM_HMI_PREP_PB` needs every sequence idle, so the plant cannot be restarted under paused lanes. That is why D7 stops at observing the paused state. The emulator test PA6 covers the Continue path; the real field check is a commissioning item.

## 8. Closing checks

- G1 to G4 in `tests/HMI_TEST_PROCEDURE.md` (outputs all 0 while SIM is on, end the session, SIM off).
- Write down every object you could not build or bind and why; that becomes the punch list.
- Before the production download: field values back in (F2), `SIM_ENABLED` = 0 in the ACD, pressure scaling checked (F8).

## 9. Troubleshooting: "I pressed it and nothing happened"

| Symptom | Check, in this order |
|---|---|
| START does nothing (single) | `DUAL_ACTIVE` = 0? `CONFIG_VALID`? If 0: `SEQUENCE_SETPOINTS_VALID` (3.6 values, airlock HA_SP for each selected hopper, `RESIDUAL_WT_SP` >= both empty weights), `HOSE_LINEUP_CONFIRMED` with the current `CONVEY_CONFIG`, destination selected, BGD selected without SCH02, CIP running, vessel cleaning open. Then `CAMPAIGN_HOPPERS_EMPTY` |
| Lane START does nothing | `DUAL_CONTROL[i].Empty`, `DUAL_CAMPAIGN[i].CONFIG_VALID` (lane setpoints come from setup time; re-setup after fixing values), lane already Started or Ended |
| Overview START, PAUSE, ABORT do nothing | Paired mode is active; those are cleared every scan. Use lane buttons |
| SETUP PAIRED refused | A single campaign still ENABLED, CIP active, blender vessel cleaning open, SPG not idle/ready, or the previous pair not fully Ended |
| EXIT refused | One lane started and not Ended, or a lane owns the blower |
| BAG LOADED ignored | Hopper not in the campaign, a bag already active, Last Bag phase 1 or 2 (normal loading closed), wrong BBU for the final hopper |
| BAG EMPTY ignored | No active bag, or no material seen yet on that bag |
| Hopper not refilling after BAG LOADED | `WAIT_REASON` 9: dust collector not proven or filter high; single mode refills one source at a time |
| Ready hopper never conveys (paired) | Look at "Next turn". If it names a lane that is paused, Continue it. If it names a lane that was never started, the phase 18 logic is not loaded (check the download) |
| Ready hopper never conveys (single) | `WAIT_REASON` 6/7 (hose), 8 (destination), 9 (dust), 10 (recovery), 11 (paused) |
| Last Bag rejected, reason 2 | `LAST_BAG.Settings_Valid` = 0 (zero max or settle time, tolerance >= max, stability time 0) or the entry is above the max |
| History arrows do nothing | They are Set ON instead of Momentary (ground rule 2) |
| Material name blank in history | STRING `.LEN` not written (ground rule 7) |
| Everything stopped after a download | SIM was cleared by the first scan; redo 4.1 |

## 10. Default assumptions used in this guide

See the table at the end of [SHIP_REVIEW_2026-12-07.md](SHIP_REVIEW_2026-12-07.md). The ones that change what you build:

- The SOO Stop button is `Pause_PB`; Continue is `Resume_PB`.
- No bag or load counts at setup.
- Hose lineup and bag status are operator confirmations (no switches installed).
- In paired mode a paused lane holds its turn; a lane that is not running (unstarted, cancelled or ended) does not (phase 18).
- Material name does not block Start.
