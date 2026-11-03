# SOO 26 Oct 2026: review, plan and implementation record (2026-10-29)

Inputs:

- **Studio export** `Adjuvants_2026_10_29.L5X` (ExportDate Thu Oct 29 11:37:36 2026, project created Oct 05 2026, Studio 37.00). Promoted as the new working base.
- **Customer SOO draft** "Customer review draft, 26 October 2026" (`Adjuvants_Sequence_of_Operations_for_Approval_2026-10-26.docx`), sent for approval after the customer meeting. Text extract: `../reference/derived/SOO_2026-10-26_customer_review_draft.md`.
- **Engineer instruction (2026-10-29):** the bypass routine is no longer desired; update the program to the new SOO so the next implementation can be opened in Logix and tested through the HMI emulation. `X01SCH04`/`X01SCH08` are Solimar pads (the SOO naming them hopper CIP water valves is an SOO error); the hopper CIP water valves have no P&ID tags.

Result: `current/Adjuvants_current.L5X` (as committed, LF line endings: SHA-256 `26a6e3ee3ec8585c839b96247d3c39dd700305ea8d42f66bd515f776408e9719`; a Windows checkout with CRLF conversion hashes differently) and all four scrub files regenerated. Edits are scripted (`tools/adjuvants_changes/phase6_ha_sp_start_permissive.py`, then `phase7_soo_2026_10_26.py`). Not yet imported in Studio; **structural download required** (section 6).

## 1. Scrub of the new export (what changed since the last session)

A semantic diff (rung text with whitespace normalized, tags with data, datatypes, AOIs, tasks) of the Oct 29 export against the repository `current/` found:

| Finding | Detail | Action |
|---|---|---|
| One logic difference | `BLENDER_XFR` r3 lacks the R6 terms (`[XIO(SCH01_SELECTED),GT(X01ALK03_VFD.CMD_SPD.HA_SP,0.0)]` and the SCH02/ALK04 pair). The Studio project was created Oct 5 from the earlier import; R6 was applied in the repository on Oct 6 and never imported. | R6 re-applied (phase6 script, unchanged). **If dropping R6 was intentional, say so and I will revert it.** |
| No other ladder, routine, datatype, AOI or task changes | Formatting only (CRLF line endings, Studio spacing inside rungs, alphabetical tag order). | None |
| Tag values | Runtime state only: live weights (8.0 / 2.0 lb), `BLENDER_XFR.STATES` = 1, PF525 comm fault codes 516 on both VFDs, SIM enables off, alarm timers. `SPG_BLP_XFR.TIMERS[9].PRE` 10000 to 2000 is recomputed every scan from `TIMERS_PRE[11]` (r29), so it is not a setpoint change. | Kept as exported (they are initial values only) |

## 2. Requirement review: SOO draft against the program

Status: **Done** = implemented in this revision; **Met** = already true; **Deferred** = not implemented, reason given; **Conflict** = SOO disagrees with the plant or the program.

### Section 1, normal campaign

| SOO item | Before this revision | Status |
|---|---|---|
| N1 setup: destination, material, one or both hoppers; BGD alternate for SCH02, one source at a time | Implemented (`CONVEY_CONFIG`, single `ACTIVE_REFILL_SOURCE`) | Met |
| N2 Ready: all assigned hoppers empty on their load cells (Empty Hopper Weight); unassigned hopper material does not block; hose lineup; cleaning and production exclusive | No empty check at Start | **Done**: `SCH01_EMPTY`, `SCH02_EMPTY`, `CAMPAIGN_HOPPERS_EMPTY` (UTILITY r45 to r47) gate the Start transition (`BLENDER_XFR` r8). Empty Hopper Weight = existing `X01SCHnn_LDC01.EMPTYALM.SP` (customer-configurable, already the convey stop point). Checked only at Start so a filling hopper never drops `CONFIG_VALID` mid-campaign |
| N2 "empty threshold is a status setting; does not tare" | `EMPTYALM.SP` is an alarm setpoint, never a tare | Met |
| N3 Bag Loaded authorizes refill; same hopper never refills and conveys together | Implemented | Met |
| N4 Bag Empty stops feed, is retained until the transfer completes, may be entered during the other hopper's convey | Implemented (`TRANSFER_READY` latched until TRANS 7) | Met |
| N5 a hopper conveys only after its Bag Empty and when it owns the turn | Hopper **high level** (r72/r73) and **refill stall** (r45/r49) also released a convey | **Done**: high level and stall now only stop refill. BAG EMPTY is the only normal release. New `WAIT_REASON` 18/19: "bag authorized, not refilling: waiting for BAG EMPTY" |
| N5 SCH01 startup priority; retain alternating order and show waiting reason | Alternation skipped a hopper once the bag budget was used up | **Done** as a consequence of removing the budget: strict alternation while both hoppers are selected; an incomplete convey (Pause, high pressure) keeps the turn (r130/r131) |
| N6 convey to Empty Hopper Weight, then timed purge, blower and route retained | Convey stopped at `<` the setting | **Done**: `<=` (UTILITY r21), "at or below" per the SOO |
| N7 clear the consumed Bag Loaded/Bag Empty, release for the next refill, next hopper's turn | Implemented | Met |
| Campaign completion by Last Bag; no bag count in the SOO | Completion by `BBU_BAGS_REQUESTED` shared budget | **Done**: the budget no longer limits arming or ends the campaign; `BBU_BAGS_REQUESTED` is no longer required at Start. BBU completion = Last Bag complete (r85). The tags remain (HMI/history) |

### Section 2, Last Bag and final quantity

All of F1 to F6, quantity limits, insufficient material, high level, Convey and Continue: **Done** in new routine `MainProgram/LAST_BAG` (tag `LAST_BAG`, UDT `SPG_LAST_BAG`). Behavior summary in `../docs/SEQUENCE_OF_OPERATIONS.md`; state model in section 4 below.

### Section 3, optional two-blender operation and bag dump

| SOO item | Status |
|---|---|
| Dual campaign (SCH01 to Blender 7 and SCH02 to Blender 8 as two concurrent campaigns, each with its own Start, Bag Loaded/Empty, Last Bag, Stop/Continue, Abort, completion, history) | **Deferred.** This is a second campaign context, not a configuration: every `BLENDER_XFR` campaign member (states, pause, abort, accounting, history, Last Bag) would need a per-lane copy, plus a shared-blower arbiter and a second history writer. It is marked Optional and is not yet approved. Recommended design when approved: section 7 |
| Bag dump: several prepared loads accumulate in SCH02 before one convey; convey release on SCH02 high level or an operator Transfer Hopper request; End Operation | **Partly met, rest deferred.** One Load Ready per prepared load already exists, and SCH02 high level still releases a bag-dump convey (r73 keeps that leg for `BAG_DUMP_SELECTED`). Still old: each completed BGD load also releases a convey (r63), completion is by `BGD_LOADS_REQUESTED`, and there is no Transfer Hopper or End Operation command. The SOO marks the loading method **Open** |

### Section 4, operator controls and recovery

| SOO item | Status |
|---|---|
| Stop / Continue (Proposed controlled pause): stop feed, no new transfers; a running convey stops material feed and purges while air and route remain; progress retained | **Done**: Pause during SPG convey (state 4) or purge (5) no longer forces SPG idle; the call drops, the discharge airlock stops at once (`OP_PAUSED`), SPG finishes the purge, the partial delivery is accounted once and the hopper keeps its turn. Before: blower off immediately, no purge. HMI "Stop/Continue" must bind `SPG_BLP_XFR.Pause_PB` / `Resume_PB`, **not** `Stop_PB` (hard reset, finding D1) |
| Abort with confirmation; permitted purge; aborted record; retained hopper material not declared empty or transferred | Implemented (`Abort_PB` + `Accept_PB`) | Met |
| Valve feedback, HAND/AUTO/OFF | Implemented | Met |
| Recovery: an interrupted convey retains its assignment; final transfer credits its measured discharge once | Met, and Last Bag credits each completed final convey at TRANS 7 |
| Restart after power loss needs an operator command | First scan resets the sequences | Met |
| Campaign display (arrangement, next turn, waiting reason, empty indication, Last Bag figures) | **Done** on the PLC side (tags listed in `../docs/HMI_PLC_CONTRACT.md`, 2026-10-29 section); HMI screens still to build |

### Sections 5 to 8, wet CIP and drying

**Deferred.** The SOO reorders CIP into a fixed SCH01, Blender 7 line, SCH02, Blender 8 line sequence with a hopper wash (rotary valve running, drain open) and a line fill/flush/drain per pair, and drying as hopper dry then line dry per pair. The current `SPG_CIP` uses operator-selected circuits. This is a rewrite of `SPG_CIP` (65 rungs), and the SOO itself says to resolve the open flow paths (hopper wet vent, line-drain path, hopper isolation during line drying, dust fan) "before programming release". Existing CIP is unchanged and still passes its regression tests.

### Discrepancies to raise with the customer (SOO revision)

1. **`X01SCH04` / `X01SCH08` are the SCH01/SCH02 Solimar pads, not hopper CIP water inlets** (engineer, 2026-10-29; PLC routines and tag descriptions agree). Sections 7 and 8 and the D0 and approval tables must be corrected. The hopper CIP water valves have no P&ID tags; give them tags (or describe them as untagged manual valves) in the revision.
2. **One physical bag per hopper load.** N3 to N7 tie one Bag Loaded/Bag Empty pair to one hopper fill and convey. The earlier confirmed decision was that one bag may span several hopper fills. With this SOO, if a bag does not fit in the hopper, high level stops refill and the operator must press Bag Empty to convey, then Bag Loaded again for the rest of the same bag, and the bag counter counts it twice. Confirm that bags fit the hopper, or define the partial-bag action.
3. **"Stop" wording.** Section 4 Stop/Continue is a pause. The PLC also has a hard Stop (`SPG_BLP_XFR.Stop_PB`: no purge, no history, D1). Keep the hard Stop off the operator screen, or ask the customer whether they want one.
4. **Last Bag with bag dump.** Last Bag adds its final charge through a BBU (F3 "new Bag Loaded"). A bag-dump campaign completes by End Operation (section 3 table). Confirm that a mixed campaign (SCH01 from BBU01, SCH02 from BGD01) ends with Last Bag on SCH01 and End Operation on the bag dump.
5. **Small remainders.** F4 refills "Remaining less the cutoff allowance". If Remaining is smaller than the allowance this would add nothing and loop. Proposed rule (implemented, Proposed): below twice the allowance, refill half of Remaining. Commissioning to confirm.
6. **Partial Last Bag bag.** When the final quantity completes, the final bag is released without counting it as emptied ("a partly used source bag remains under operator control"). Confirm this is acceptable for bag reporting.

## 3. Plan (as executed)

| Step | What | Where |
|---|---|---|
| 0 | Promote the Oct 29 export as `current/Adjuvants_current.L5X`; re-apply R6 | phase6 script |
| 1 | Remove bypass: routine, UDT `SPG_BYPASS_CONTROL`, tags `BYPASS`, `SIM_HMI_BYPASS_BAG_PB`, every bypass leg (UTILITY r4, r6 to r10, r13 to r20, r28; BLENDER_XFR r4, r82, r83, r145, r162 to r164; SPG_BLP_XFR r6, r10, r29, r32, r40, r41; SPG_CIP r2, r22, r23, r40, r51, r52; Valves r2; X01SCH04 r4; SIM rungs). `CONVEY_LANE1/2_CALL` and `OP_PAUSED` stay as campaign-only status (many device readers); `OPERATION_MODE` keeps its display role (its writers moved from the bypass routine to UTILITY r41 to r44, without value 2) | phase7 A |
| 2 | Normal campaign per SOO section 1 and 4 (table above) | phase7 B |
| 3 | Last Bag routine, UDT, tag; SIM baseline loads Last Bag SIM settings (SIM_TEST_SETUP r15, formerly the bypass setpoints) | phase7 C |
| 4 | Regenerate scrub files; static verifier (adds a check that every rung operand resolves to a defined tag and UDT member); rebuild the test suites and the HMI test procedure | tools, tests |

Scan order is unchanged in shape: `aa_SIM_TEST_PRE`, **`LAST_BAG`** (in the slot the bypass routine used), `UTILITY`, `BLENDER_XFR`, `SPG_BLP_XFR`, `SPG_CIP`.

## 4. Last Bag state model (`LAST_BAG.Phase`)

| Phase | Purpose | Active | Entry | Normal exit | Abnormal exit |
|---|---|---|---|---|---|
| 0 | Normal loading | BAG LOADED windows open for both BBUs | Campaign start, Cancel | `Request_PB` accepted (active campaign, not aborting, valid target <= `Max_Qty_SP`, BBU-fed hopper of this campaign) to 1; otherwise `Request_Rejected` and `Reject_Reason` 1/2/3 | none |
| 1 | F1/F2 finish normal loads | BAG LOADED windows closed; authorized bags and transfers finish; retained material without a bag is conveyed (r74/r75) | Request | `Normal_Loads_Clear` (no bag, nothing transfer-ready, hoppers drained, convey idle) to 2 | Cancel to 0; Abort/Stop end the campaign |
| 2 | F3 confirm | Target adjustable; HMI shows destination, hopper, target, maximum | Phase 1 done | `Confirm_PB` with the final hopper empty: Target, Remaining = target, Transferred = 0, to 3 | Cancel to 0 |
| 3 | F4 final fill | Stable start weight captured (`WEIGHT_STABILITY_*`), then refill (needs a new BAG LOADED) until `Start_Wt + Fill_Add` (`Fill_Add` = Remaining less `Cutoff_SP`, at least Remaining/2), settle `Settle_Time_SP`, Release | Confirm, or a final convey that left Remaining above tolerance | `Release` (settled at the cutoff, or Convey and Continue) latches the hopper transfer-ready (BLENDER r72/r73), to 4 | High level before the target: `High_Level_Hold`, refill stays off, Convey and Continue or Abort; no flow or bag emptied: Convey and Continue, or BAG EMPTY then a new BAG LOADED |
| 4 | F5 final convey | Normal turn, pre-convey weight, convey to Empty Hopper Weight, purge, post-convey weight | Release | TRANS 7 for the final hopper: credit its delivered weight to `Transferred`, `Remaining` = Target less Transferred (min 0). Hopper emptied: Remaining <= `Tolerance_SP` to 5, else to 3. Material left (incomplete convey): stays 4 and conveys again | Pause, high pressure: partial credit, convey again |
| 5 | F6 complete | Final bag released (not counted); BBU source work complete (r85), campaign completes normally | Remaining within tolerance | Campaign end resets to 0 | |

Writers: `LAST_BAG` writes only `LAST_BAG.*` plus `OTU` of the final hopper's `BBU0n_BAG_ACTIVE` in phase 5. `BLENDER_XFR` keeps every refill, transfer-ready, accounting and history writer and reads `Requested`, `SCHnn_Final`, `BBUnn_Arm_Window`, `Fill_Permitted`, `Release`, `Complete`. HMI momentary commands are turned into one-scan `_Cmd` bits at the top of the routine, so a press written mid-scan is not lost.

## 5. Verification done (offline only)

Full suite: **110 tests pass** (`tests/TEST_MATRIX.md`, 2026-10-29 section). Development found and fixed two defects of this revision before release: bypass removal had left four one-leg branches (`BLENDER_XFR` r82, r83, r145, `UTILITY` r20; now checked by the verifier), and the Last Bag wait code showed "no flow" instead of "load the final bag" when a stale `NO_FLOW` remained from the previous bag. Summary: XML parse; full L5X-to-dump synchronization; every rung operand resolves to a defined tag and member (negative-tested); static proofs (`tests/test_adjuvants_soo_2026_10_26_static.py`); offline scan emulation of all six routes with Last Bag, SOO section 1 rules, Last Bag paths (rejections, finishing loads, confirm, cancel, cutoff, high-level hold with Convey and Continue, bag running out, pause, abort, stop), pause/abort lifecycle, history wrap, CIP regression and a randomized operator/fault fuzz with invariants (no SIM outputs, never two lanes, never same-hopper refill during its convey, Transferred and campaign weight never decrease, no refill while paused, final refill only when permitted, recovery to idle). **None of this is Studio, controller, HMI or field validation.**

## 6. Deployment notes

- **Structural download required**: new UDT `SPG_LAST_BAG` and tag `LAST_BAG`; removed UDT `SPG_BYPASS_CONTROL` and tags `BYPASS`, `SIM_HMI_BYPASS_BAG_PB`; new BOOL tags `SCH01_EMPTY`, `SCH02_EMPTY`, `CAMPAIGN_HOPPERS_EMPTY`. Not an online edit.
- After the download set `LAST_BAG.Max_Qty_SP` and `Settle_Time_SP` (zero blocks Last Bag), `Cutoff_SP`, `Tolerance_SP`, and the Empty Hopper Weights `X01SCH01_LDC01.EMPTYALM.SP` / `X01SCH02_LDC01.EMPTYALM.SP`. In SIM, `SIM_LOAD_BASELINE_PB` loads 400 / 5 / 2 / 2 and empty weights 1.0 (SIM values only).
- HMI: remove the bypass screen; drop the bag-count entry from the campaign setup; add the Last Bag screen and the empty indications (contract updated). Bind Stop/Continue to Pause/Resume.
- The autonomous `SIM_TEST_*` harness (not the HMI-driven SIM) still reads the old bag budget and was not updated; use the HMI SIM session for testing.

## 7. Recommended design for the deferred dual campaign (for when it is approved)

Keep `SPG_BLP_XFR` as the single convey owner and add a second campaign instance rather than widening `BLENDER_XFR`: a lane-fixed campaign UDT instance per hopper (states, pause/abort, accounting, history pointer, Last Bag), a small arbiter that grants the shared convey to the next lane in strict alternation and holds it through purge, and per-lane history records tagged with the destination. The existing route table already contains both fixed routes (config 1 and 5). Decide first whether history stays one array (records tagged by lane) or becomes two.
