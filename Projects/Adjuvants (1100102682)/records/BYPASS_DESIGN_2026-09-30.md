# Direct Discharge Bypass: implementation design (2026-09-30)

**REMOVED 2026-10-29.** The engineer withdrew the bypass; `phase7_soo_2026_10_26.py` removed the routine, UDT, tags and every bypass leg. This document is historical.

**Status: APPLIED (Phase 3, 2026-09-30). The as-built deviations are listed in section 10; where they differ from sections 2 to 9, section 10 governs.** It turns the contract in `OFFLINE_STRUCTURAL_CHANGE_PACKAGE_2026-09-29.md` into a rung-level change list, derived from a full read of the 2026-09-29 candidate. It supersedes that package only where it says so explicitly (section 9).

Governing decisions (from the engineer, not reopened here): `SPG_BLP_XFR` stays the only blower/convey owner; bypass uses the existing physical lane (BBU01 to SCH01 or BBU02 to SCH02, to BDR01 or BDR02); BGD is not part of bypass; bypass never touches counted-campaign accounting or history; Pause and Abort follow the 2026-09-29 semantics.

## 1. Approach in one paragraph

Add one small state machine, routine `MainProgram/BYPASS_XFR`, that owns bypass intent and never drives hardware. It produces a handful of PLC-owned bits. The existing consumers (`SPG_BLP_XFR`, route valves, airlocks, blower, fan, refill devices) are pointed at those bits by OR-ing them into the conditions that today read `BLENDER_XFR.STATES.3/.4` and `SCHnn_REFILL`. No second writer is added to any physical output rung, `X01BLP01_M`, `X01FAN01_M`, `SPG_BLP_XFR.STATES` or any route valve. The SPG sequence (valves, blower, airflow, convey, purge, high-pressure recovery) runs unchanged.

## 2. New data (single offline revision with the 100-record history change)

| Item | Type | Notes |
|---|---|---|
| `SPG_BYPASS_CONTROL` (UDT) | new | Members per package section 2. Additions needed by this design: `Resume_Phase` DINT, `Convey_Call`, `Convey_Enable`, `Feed_Cmd`, `Setpoints_Valid`, `Ready`, `Recovery_Required` BOOL, `Purge_Seen` BOOL, `Hold_Count` DINT (bypass-only diagnostic), timers `Line_Clear_TMR`, `Line_Clear_Timeout_TMR`. Use SINT BIT hosts like the existing UDTs. |
| `BYPASS` | controller tag | Only HMI-written members: `Mode_Selected`, `Source_Hopper`, `Destination`, `Hose_Confirm_PB`, `Start_PB`, `End_PB`, `Pause_PB`, `Resume_PB`, `Abort_PB`, and the three REAL setpoints. Everything else is PLC-owned. |
| `OPERATION_MODE` | controller DINT | 0 idle, 1 campaign, 2 bypass, 3 wet CIP, 4 dry CIP. Display and reporting only. Interlocks use the source bits directly so scan order cannot matter. |
| `CONVEY_LANE1_CALL`, `CONVEY_LANE2_CALL` | controller BOOL | "SCH01/SCH02 lane is in a convey state": `BLENDER_XFR.STATES.3/.4` or bypass lane. One OTE each, in `UTILITY`. |
| `OP_PAUSED` | controller BOOL | `BLENDER_XFR.CAMPAIGN_PAUSED` or `BYPASS.Paused`. One OTE, in `UTILITY`. |

Routine order in `MainRoutine`: `aa_SIM_TEST_PRE`, **`BYPASS_XFR`**, `UTILITY`, `BLENDER_XFR`, `SPG_BLP_XFR`, `SPG_CIP`. `BYPASS_XFR` runs before `UTILITY` so its outputs are current in the same scan; it reads SPG state as left by the previous scan, exactly as `BLENDER_XFR` does today.

## 3. State model (BYPASS.Phase)

| Phase | Name | Actions active | Entry | Normal exit | Abnormal exit |
|---|---|---|---|---|---|
| 0 | Idle | none | power-up, release | `Start_PB` with `Ready` goes to 1 | none |
| 1 | Establish downstream | `Convey_Call`, `Convey_Enable`; SPG walks states 1, 2, 3, 4 (valves, blower, airflow); **no feed** | Start, or Resume | SPG `STATES.4` (this is the approved "downstream route and airflow established"): `Downstream_Air_Established`, goes to 2 (or 3 if `End_Pending`) | Pause to 6; Abort to 8; SPG `TRANS.10`/`TRANS.0` to 7 |
| 2 | Run | above plus `Feed_Cmd` when permitted | phase 1 done | `End_PB` goes to 3 | Pause to 6; Abort to 8; fault to 7 |
| 3 | End: clear | feed off, convey continues | `End_PB` | hopper at or below `Line_Clear_Weight_SP` for the weight-stability time (`Line_Clear`) goes to 4 | `Line_Clear_Timeout_SP` expires to 7 (`Fault_Reason` = line clear timeout; nothing falsely reported clean); Pause to 6; Abort to 8 |
| 4 | Purge | `Convey_Call` dropped; SPG ends convey and runs its existing purge (state 5) | line clear | SPG purge complete (`Purge_Seen` and SPG `STATES.0/1`): `Purge_Complete`, `Complete`, release to 0 | SPG `TRANS.10`, high-pressure timeout or blower alarm during purge: to 7 with `Purge_Complete` = 0 |
| 6 | Paused | SPG `Paused` set, feed off, blower and fan off, airlocks off, manual branches blocked via `OP_PAUSED`; mode owner retained | Pause | Resume (fault clear and setpoints valid) goes to 1 | Abort to 8 |
| 7 | Recovery required | feed off, `Recovery_Required` | fault or timeout | Resume only when `CONVEY_FAULT_CLEAR` | Abort to 8 |
| 8 | Abort | feed off; call held so SPG requalifies then purges via the abort term; `Abort_Pending` | Abort from any phase | SPG purge complete goes to 0, `Complete` = 0 | fault to 7, flagged "purge blocked, material may remain" |

Scan-priority rules inside `BYPASS_XFR` (written so no two transitions can fire in one scan): fault and Abort are evaluated before Pause, Pause before End, End before normal progress, and `Phase` is written by a single MOVE chain with `Phase` as the guard in every rung, one per scan.

Feed permission, phase 2 only: `Feed_Cmd` = `Downstream_Air_Established` and SPG `STATES.4` and not `SPG_BLP_XFR.Paused` and not `High_Level_Feed_Hold` and `X02FAN01_MCY.High_TMR.DN` and not `X02FLT01_LS_LSH.ALM.A` and `Setpoints_Valid`. Abort, End, Pause, phases other than 2 and leaving SPG state 4 (high-pressure state 6, purge, fault) all drop it in the same scan.

High-level hold: latch on the source hopper `X0nSCHnn_LS_LSH.High_TMR.DN`; clear only when hopper weight is below `High_Resume_Weight_SP` **and** the switch timer is not done. The convey owner (`Convey_Call`, `Convey_Enable`, SPG) is untouched by the hold. `Hold_Count` increments per hold for diagnostics only.

Setpoints (`Setpoints_Valid`): `Line_Clear_Weight_SP > 0`, `High_Resume_Weight_SP > Line_Clear_Weight_SP`, `Line_Clear_Timeout_SP > 0`. Unset (zero) blocks Start and End progression; no default is assumed. Numeric values remain an open process decision.

Ready (Start permissive): `Mode_Selected`; source 1 or 2; destination 1 or 2; route confirmation valid (physical proof if `HOSE_SWITCHES_INSTALLED`, otherwise `Hose_Confirmed` with `Confirmed_Route_Config = Route_Config`); `BLENDER_XFR.STATES.0` and not `ENABLED`; `CIP_MODE`/`CIP_DRY` idle and not `Enable`; `CIP_VESSELS_CLOSED_OK`; SPG `Enabled` = 0 with SPG `STATES.0/1`; `CONVEY_FAULT_CLEAR`; `WEIGHTS_VALID`; `Setpoints_Valid`; SPG not `Paused`.

## 4. Change list by routine (all guarded edits)

**`UTILITY`**
- r4, r6 `BDR01/02_SELECTED`: normal `EQ(BLENDER_CONFIG,n)` gated `XIO(BYPASS.Active)`, new OR leg `XIC(BYPASS.Active) EQ(BYPASS.Destination,n)`. Keeps the existing single OTE.
- r13-r19 (`CONVEY_CONFIG` writers): add `XIO(BYPASS.Active)`. New writer rung in NOP r28: `XIC(BYPASS.Active)MOVE(BYPASS.Route_Config,CONVEY_CONFIG)`. `CONVEY_CONFIG` becomes "route code in force". Side effect: entering bypass drops the campaign hose confirmation (`BLENDER_XFR` r6), which is the conservative outcome and is documented.
- r7-r10 (`HOSE_*_OK`): add `XIO(BYPASS.Active)` to the campaign and dry-CIP no-switch legs; add a bypass leg comparing `Route_Config`, `Confirmed_Route_Config`, `Hose_Confirmed`. Physical-switch leg unchanged.
- r20 (`aa_CALL_signal`): add second leg `XIC(BYPASS.Convey_Call) XIO(CIP_MODE.Enable) XIO(CIP_DRY.Enable)`.
- r21 (`aa_conditions_stopping_xfr`): **unchanged** on purpose; it reads only `BLENDER_XFR.STATES`, so a bypass lane can never trigger the hopper-empty stop.
- New OTE rungs (append): `CONVEY_LANE1_CALL`, `CONVEY_LANE2_CALL`, `OP_PAUSED`, `OPERATION_MODE` moves.

**`BLENDER_XFR`**: r4 add `XIO(BYPASS.Active)`; r8 add `XIO(BYPASS.Active) XIO(BYPASS.Mode_Selected)`; r82, r83 add a second leg `XIC(BYPASS.Feed_Cmd) EQ(BYPASS.Source_Hopper,n)` (still one OTE each); r145 add a second leg `XIC(BYPASS.Convey_Enable) XIO(SPG_BLP_XFR.Paused)` (still the only `SPG_BLP_XFR.Enabled` writer).

**`SPG_BLP_XFR`**: r3 replace `BLENDER_XFR.STATES.3/.4` with the lane-call tags; r6 add `XIC(BYPASS.Abort_Pending)`; r10 add `XIO(BYPASS.Abort_Pending)` next to the campaign abort term and replace the two `ACTIVE_CONVEY_HOPPER` tests with lane tags; r32, r33 add `XIO(BYPASS.Active)` so the campaign clean-up cannot clear a bypass pause; r40 select hopper weight by lane; no-weight monitor: r29 add `XIO(BYPASS.Feed_Cmd)` to the TON run condition and a NOP rung (r41) that re-baselines `SP[11]` and resets `TIMERS[9]` while `Feed_Cmd` is true (feed and convey together can legitimately hold weight level; with feed off the existing 10 s rule applies).

**Devices** (replace `XIC(BLENDER_XFR.STATES.3)` with `CONVEY_LANE1_CALL`, `.4` with `CONVEY_LANE2_CALL`): `X01ALK03` r7,r10; `X01ALK04` r6,r11; `X01BFV02` r4; `X01BFV04` r4; `X01SCH01` r4; `X01SCH04` r4 (also accept `BYPASS.Active` in place of `BLENDER_XFR.ENABLED`); `X01SCH05` r4; `X01SCH08` r4; `X01VLV03` r4; `X01VLV05` r4; `X01VLV07`, `X01VLV08`, `X01VLV09`, `X01VLV10` r4; `Devices/Valves` r1 (use `BDR0n_SELECTED` instead of `BLENDER_CONFIG`) and r2 (lane tags). Pause gating: replace `BLENDER_XFR.CAMPAIGN_PAUSED` with `OP_PAUSED` in `X01ALK01` r5,r7; `X01ALK02` r5,r7; `X01ALK03` r10; `X01ALK04` r11; `X01BLP01` r4; `X01FAN01` r4; `X01SCH04` r4; `X01SCH08` r4 (BGD devices unchanged).

**`Devices/Valves` r2 bypass lineup (FIELD VERIFICATION REQUIRED).** The normal SCH01 convey proof requires `X01SCH02_ZSC.MI` (BBU1 inlet valve closed); SCH02 requires `X01SCH06_ZSC.MI`. Those valves are opened by the refill bits, so bypass feed would break the proof and trip the SPG valve-proof fault. Design: in phase 1 the closed proof is still required (clean lineup before feed); in phases 2 and 3 it is replaced by a bypass-only `OR` with the `BYPASS.Active` flag. Whether the inlet valve may be open during pressure convey is a physical question that only the field can answer; if not, bypass cannot feed and convey the same hopper and needs a different design.

**`SPG_CIP`**: r2 and r40 (`Available`) add `XIO(BYPASS.Active) XIO(BYPASS.Mode_Selected)`; r22, r23, r51, r52 (vessel open) add `XIO(BYPASS.Active)`.

**`MainRoutine`**: one new rung `JSR(BYPASS_XFR,0)` ahead of `UTILITY` (insert renumbers, so do it last).

**History 100 (same revision)**: per the package table: UDT dimension, 70 decorated and L5K elements, `BLENDER_XFR` r134 to r136 constants (29 to 99, 30 to 100, `[29]` to `[99]`), `UTILITY` r29/r32/r33 (29 to 99), `SIM_TEST_RUNNER` r10 (30 to 100). Existing 30 records are not migrated by a download.

## 5. Static proof obligations (Stop Point 3) and how each will be demonstrated

| Obligation | Proof method |
|---|---|
| Cannot start while campaign/CIP owns the system | `Ready` contains the campaign, both CIP and vessel terms; reference query shows no other bypass Start path |
| Campaign cannot start while bypass owns | `BLENDER_XFR` r4 and r8 terms; CIP `Available` terms |
| Never two convey airlocks | lane tags are built from one-hot sources; `Source_Hopper` is 1 or 2, never both; query writers of `CONVEY_LANE1/2_CALL` |
| One blower owner | writers of `X01BLP01_M.*`, `X01FAN01_M.*`, `SPG_BLP_XFR.STATES` and `.Enabled` are unchanged in count |
| No accounting change | writers of `BBU_BAGS_COMPLETED`, `*_CONVEY_COUNT`, `CAMPAIGN_WEIGHT`, `*_CAMPAIGN_WT`, `CAMPAIGN_HISTORY`, `BLENDER_XFR.STATES`, `ACTIVE_CONVEY_HOPPER` contain no bypass rung (scripted query) |
| High hold does not release owner | `High_Level_Feed_Hold` appears only in the `Feed_Cmd` rung |
| End requests purge after feed is off | phase 3 to 4 rung is gated by `Feed_Cmd` = 0 and drops `Convey_Call` |
| Abort cannot restart feed | `Feed_Cmd` requires phase 2; phase 8 never re-enters 2 |

## 6. SIM and HMI-driven test support

- `Mapping/SIM_TEST_PLANT` r12 and r19: fill also when `BYPASS.Feed_Cmd` for that lane; bypass source mass loads from `SIM_ACTIVE_CASE.BBUnn_Bag_Mass` on the `Feed_Cmd` rising edge, with a new `SIM_HMI_BYPASS_BAG_PB` (self-clearing) to reload a bag. r22/r24/r26-r28: use lane tags instead of `ACTIVE_CONVEY_HOPPER`. Pressure already follows airlock Hz.
- `Mapping/SIM_TEST_IO_OVERRIDE` r5-r8: derive simulated route-switch feedback from `CONVEY_CONFIG` rather than `BLENDER_CONFIG`.
- `SIM_HMI_SESSION` r0: idle check adds bypass idle. `SIM_TEST_SETUP` baseline: add bypass setpoints (2.0, 300.0, 120.0).
- Nothing in the simulation writes `BYPASS.Phase`, SPG states, `Purge_Complete` or any accounting tag.

## 7. Items that stay open

Numeric `Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP` (process engineering); the inlet-valve question above; no bypass stall detection (an empty bag just stops delivering; operator presses End); bypass has no BAG LOADED/EMPTY buttons and records nothing about bags.

## 8. Risk notes

`BYPASS_XFR` reading SPG state from the previous scan adds one scan of latency to `Downstream_Air_Established`; the feed permission also requires `SPG_BLP_XFR.STATES.4` directly. The edits touch about 50 existing rungs, all of them substitutions of an existing condition with an OR, none of them in the campaign scheduler or accounting rungs.

## 9. Differences from the 2026-09-29 offline package

`Resume_Phase`, `Convey_*`, `Feed_Cmd`, `Setpoints_Valid`, `Ready`, `Recovery_Required`, `Purge_Seen`, `Hold_Count` and two timers are added to the UDT; `CONVEY_LANE*_CALL` and `OP_PAUSED` are added as controller tags; `OPERATION_MODE` is display-only.

## 10. As-built notes (2026-09-30)

What changed between this design and the applied logic, in the order a reader is likely to trip over them:

| Design said | As built | Why |
|---|---|---|
| `Resume_Phase` member | Removed. Resume goes to phase 1 (or 8 when `Abort_Pending`) and `Purge_Seen` is cleared | A stored resume phase is a second state; requalifying from phase 1 is the safer single path |
| Phase written by a MOVE chain guarded on `Phase` | `Phase_Scan` snapshot is taken at scan start and every transition tests it; later rungs win | Guarantees one transition per scan without depending on rung order |
| `Mode_Selected` alone excludes other modes | PLC-owned `Mode_Granted` (only while campaign and both CIP modes idle) does the excluding | HMI cannot take the system by merely writing a bit |
| `Convey_*` only | `Convey_Call`, `Convey_Enable`, `Feed_Permission`, `Feed_Cmd`, `Purge_Active`, `Purge_Seen`, `Purge_Complete`, `Line_Clear` added; timers `Line_Clear_TMR`, `Line_Clear_Timeout_TMR` | See `SPG_BYPASS_CONTROL` in `Adjuvants_current_datatypes.md` |
| No power-up rule | Rung 0 resets phase and flags on `S:FS`; `Recovery_Required` is set if bypass was active | Bypass never resumes after a power cycle |
| Line-clear via weight only | Also `XIO(BYPASS.Line_Clear_TMR.EN)` in `SPG_BLP_XFR` r29 (B1) so an emptied hopper cannot trip the no-weight monitor during End | Found by emulation |
| Fault during abort purge | Fault rung clears `Purge_Seen`; Resume clears `Purge_Seen` and `Fault_Reason` (B3) so the purge must run again | A clean abort is never reported without a purge |
| Clean release | End purge (r24) and abort purge (r25) also `CLR(BYPASS.Fault_Reason)` (B4) | Stale fault code on the HMI |
| Abort during phase 4 | Ignored (purge always finishes). Abort with no valid route goes to recovery with `Fault_Reason` 4 | Decided during build |
| `UTILITY` gating on `Active` | The route code and destination in `UTILITY` r4, r6, r7 to r10, r13 to r19 and r28 are gated on `BYPASS.Mode_Granted`, not `BYPASS.Active`. `CONVEY_CONFIG` and `BDR0n_SELECTED` therefore follow `Route_Config` from the moment the mode is granted (even idle) until it is released | The route must be stable while the operator confirms hoses; a campaign confirmation can never satisfy a bypass route. Consequence: the campaign screen shows the bypass route while the mode is granted |
| `BLENDER_XFR` r137 | Also clears bag/load lifecycle flags at campaign end | Prevents stale lifecycle state leaking into the next mode |
| Lane/pause tags in `UTILITY` | Appended at `BLENDER_XFR` r162 to r164 | Kept `UTILITY` numbering stable; still one OTE each |

Fault codes: 1 SPG fault, 2 Stop or sequence reset, 3 line-clear timeout, 4 abort without a valid route. Wait codes are in `BYPASS_XFR` r46 to r61.

The inlet-valve lineup question (section 4, `Valves` r2) remains FIELD VERIFICATION REQUIRED.
