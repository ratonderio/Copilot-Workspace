# SOO 30 October 2026 implementation — 3 November 2026

Source: user-supplied `Adjuvants_Sequence_of_Operations_for_Approval_2026-10-30.docx`, extracted under `reference/derived/`. The engineer requests implementation, including the optional dual-campaign and bag-dump redesign. The document is a customer review draft, not evidence of customer approval. Open physical arrangements remain unresolved.

## Last Bag minimal change plan

- **Routine / location:** MainProgram/BLENDER_XFR r121, r126/r128, r130/r131; LAST_BAG r28, r31/r32. Related empty-status consistency: BLENDER_XFR r64/r65/r86 and UTILITY r21.
- **Current behavior:** Normal delivery filtering zeros small final charges. Residual threshold clears transfer-ready before actual empty. Interrupted final convey is credited and loses its original pre-convey reference.
- **Required behavior:** F5/F6 credit actual positive settled weight decrease once after the final transfer empties and purges. Retain reference/route through an interruption, then refill only from valid empty. Abort ends unsuccessfully without Last Bag completion.
- **Minimal modification:** Final-only positive-delta accounting branch; retain active final convey at r121 until valid empty (existing Abort exit retained); use existing empty bits for transfer release and campaign-drained checks; gate Last Bag credit/transition on empty and no Abort. No new state, rung, timer, tag, AOI or UDT.
- **Affected tags:** LAST_BAG phase/remaining/transferred and existing hopper flags; BLENDER_XFR delivered deltas, campaign totals/counts, ACCOUNT_DONE, TRANS.5/.7, transfer-ready, active hopper and pre-convey weights; SCH01_EMPTY/SCH02_EMPTY. Exact reader/writer audit: `LAST_BAG_REFERENCE_AUDIT_2026-11-02.md`.
- **Potential side effects / scan concerns:** LAST_BAG executes before UTILITY and BLENDER_XFR and consumes prior-scan TRANS.7. BLENDER_XFR owns accounting and convey state; LAST_BAG owns its phase/quantity. Retaining states 3/4 lets SPG restart the same route after purge/Resume without recapturing pre-convey weight. Normal delivery filtering remains in place. Valid-empty consistency can retain work previously discarded in the residual deadband.
- **Validation steps:** Both hoppers: sub-minimum delivery, zero/negative delta, repeated scans, partial convey at 1.5 lb with empty=1/residual=2, Pause/Resume retaining weight reference, pressure recovery, invalid scale, Abort, normal 150 lb final quantity and all six routes. Verify source/extract synchronization and defined operands. Studio verify and controller/HMI commissioning remain separate.

## State model retained

| Phase | Purpose/actions | Entry and normal exit | Interruptions/timers |
|---|---|---|---|
| 0 | Normal bag operation | Campaign start/reset; accepted Request -> 1 | Start permissives; Abort/Stop owned by campaign |
| 1 | Finish authorized normal loads | Request; loads clear -> 2 | Requires each Bag Empty and purge; Cancel -> 0 |
| 2 | Confirm final target | Loads clear; valid target and empty + Confirm -> 3 | Cancel -> 0 |
| 3 | Capture empty reference, fill, settle | Confirmation or completed partial convey; Release -> 4 | Start_Stable_TMR/Settle_TMR; high-level/no-flow hold; Pause inhibits source; Abort ends campaign |
| 4 | Convey/purge and settled accounting | Transfer-ready accepted; emptied completion -> 3 or 5 | Keep original pre-convey weight and lane through Pause/fault; SPG purge and campaign stability timers; Abort exit retained |
| 5 | Final quantity complete | Remaining <= tolerance after emptied transfer | Release final bag and campaign completion; disabled/reset -> 0 |

## Requirements reconciliation and remaining work

| SOO | Discrepancy/disposition |
|---|---|
| N1–N7 | Existing single-campaign routes and bag handshakes retained. Residual/empty consistency repaired in this package. |
| F1–F6 | Two review defects plus interrupted-transfer reference/credit timing repaired. Small-remainder half-fill rule remains a commissioning proposal; settings and physical cutoff must be validated. |
| Section 3 dual campaigns | Engineer explicitly included redesign. Implemented independent indexed lifecycle/Last Bag/history and shared convey ownership in phase10; additional material lock and SIM support in phase13. |
| Bag dump | Engineer explicitly included redesign. Implemented accumulation/Transfer Hopper/End Operation in phase9. Engineer accepted one Load Ready per prepared load and existing configurable BGD empty setting; commissioning establishes its numerical value. |
| Section 4 | Final interrupted-reference retention repaired. HMI Stop/Continue uses Pause/Resume; hard Stop remains a separate reset and must not be presented as controlled Stop. |
| Sections 5–8 | Fixed pair order and valve matrices implemented in phase11. Engineer supplied vent/drain/fan instructions; line-dry permit defaults off pending hopper backflow confirmation. Existing separate manual vessel-cleaning commands retained pending its exact valve-set decision. Phase12 separates wet/dry hose confirmation; phase13 inhibits dry motors on lost path proof or fault. |
| Section 7 water valves | October 30 correctly identifies untagged manual hopper CIP water inlets; older Q3 naming discrepancy is resolved in this SOO. No automatic I/O exists for those valves. |
| Section 9 | Approval fields are blank; implementation and offline tests do not establish customer acceptance or commissioning. |

## Expanded implementation design — implemented working candidate

The engineer explicitly included these functions on November 2. Phase9 implements bag dump; phase10 implements paired campaigns. The following design and the implementation records below describe the current candidate.

### Dual campaign ownership

Preserve the existing flexible single-campaign arrangement as its own mode. Add a paired mode selectable only when both campaign contexts and CIP/DRY are idle. Freeze SCH01→BDR01 and SCH02→BDR02 hose confirmations and each material identity before either Start is accepted. Reset/reconfigure the pair only after both contexts have ended.

Each lane requires its own Start, Pause/Continue, Abort/Accept, normal bag handshake, Last Bag instance, final quantities, completion/abort result, and history context. A single global `BLENDER_XFR.CAMPAIGN_PAUSED`, `ABORT_REASON`, `CAMPAIGN_MATERIAL`, `LAST_BAG`, or `CONVEY_CONFIG` cannot represent these requirements. The original BLENDER_XFR and paired dispatch execute under mutually exclusive MainRoutine mode guards. In paired mode, BLENDER_XFR is an explicitly documented physical-device interface; campaign quantities/history remain in indexed contexts.

Campaign intent is stored in per-lane contexts and arbitrated as follows: Retain one `SPG_BLP_XFR` physical convey owner and existing device output writers. Arbiter priority is lane 1 initially, then strict alternating completed convey/purge. A paused/not-ready next lane retains its turn; an ended lane is skipped. Hold owner, destination and original pre-convey reference through interrupted convey and recovery. An Abort finishes the permitted stopping action and releases only that lane. No grant to the opposite route before the current route has cleared. Shared faults inhibit both convey requests without erasing either context.

The device interface needs selected-owner route/permissive/accounting inputs and independent source-refill requests. Mechanical reader/writer extraction must cover all current `BLENDER_XFR`, `LAST_BAG`, route, refill and SPG inputs before replacement; the Last Bag audit alone is insufficient for this redesign. New context datatypes and tags require offline Studio import/verify and download planning, plus HMI bindings.

Validation matrix: independent Start and empty checks; both material identities retained; delayed lane 2 readiness; simultaneous refill requests; lane 1 paused while lane 2 refills; strict turn hold; independent final quantities; lane 1 complete then lane 2 repeated transfers; per-lane Abort; shared fault during purge; restart retains lock until operator recovery; attempted new setup while either lane active rejected; one history record per campaign; no overlapping blower/route owners or same-hopper refill/convey; single-campaign routes remain functional.

### Bag dump state and interface

Use the existing BGD weight, stall, high-level, prepared-load authorization and refill owner where possible. Add distinct Transfer Hopper and End Operation momentary commands and retained End status. Keep discharge closed while loading. Load Ready authorizes one prepared load, not each individual bag. High level interrupts BGD discharge while preserving its authorization; resume retained contents after SCH02 conveys and becomes available. Releasing a source load at r63 must no longer itself release SCH02 convey. Transfer Hopper must first stop source discharge, then latch transfer-ready; high level and End also release convey.

Replace BGD count-based completion in r69/r75/r85 with End plus BGD empty, SCH02 valid empty, no retained load and completed convey/purge. Preserve counts as diagnostics/history rather than a stopping budget. Do not clear End at a partial transfer. A mixed BBU01/BGD arrangement needs both source endings before campaign completion. Clarify the operator-approved prepared-load signal and commission the BGD empty-weight threshold before release.

Validation matrix: several prepared loads accumulate without convey; high level halfway through a load; retained BGD discharge resumes; manual Transfer Hopper while source running; End with prepared load, with empty BGD, and during active convey; no premature completion with residual SCH02 material; Pause/Resume and Abort during each stage; zero/invalid scale signal; source exclusion BBU02 versus BGD01; history and mixed-source completion.

## Engineer clarifications received during implementation

- Drying does not require the dust-collection fan. Current X02FAN01 automatic demand comes from production START_DUST_COLLECTION (Devices/X02FAN01 r7), not CIP_DRY; do not confuse X01FAN01 pressure dilute fan with the dust collector.
- Hopper wash drains through the BFV drains. CIP water valves are manual. A needed hopper vent uses the hopper dust-collection valve; physical suitability remains a commissioning check.
- Hopper drying: VLV03/05 closed, hopper air and dust vent open. Separate line drying: VLV03/05 open; confirm the hopper backflow path before release.
- Bag dump: one Load Ready per prepared load accepted; retain existing configurable BGD_EMPTY_WT_SP until commissioning sets it.

## Bag-dump implementation record

- **Routine/location:** new BGD_OPERATION (5 rungs), called at BLENDER_XFR r50; existing r4,53,59,63,69,71,73,75,85,103; SIM_HMI_SESSION r6 and Mapping/SIM_TEST_ASSERT r4.
- **Current/required:** count budget/per-load convey replaced with repeated load accumulation and explicit Transfer Hopper/End.
- **Minimal modification:** retain existing load lifecycle, source owner, scale stability, high-level, empty timer, transfer-ready and history writers. Four new BOOLs provide the two missing HMI commands and retained intent; no UDT member renaming.
- **Affected tags:** BGD_TRANSFER_PB, BGD_END_PB, BGD_TRANSFER_PENDING, BGD_END_REQUESTED; existing BGD lifecycle/counts/weights, SCH02_REFILL_REQUIRED and TRANSFER_READY.
- **Scan concerns:** command processing precedes existing BGD acceptance. A transfer request inhibits source demand; transfer-ready latches only after the refill command is off. High level retains a partly discharged prepared load. End authorizes its remaining material before final SCH02 purge/completion. PLC-owned pending bits reset only at campaign boundaries.
- **Validation:** prepared load authorization; two loads accumulated with no convey; Transfer Hopper during source discharge retains and resumes that load; End authorizes the final prepared load; high-level partial transfer and retained End; no automatic end at the old budget. New tags require offline Studio import/verify and HMI integration.


## Paired implementation record and state model

- **Routine/location:** MainRoutine r0/r1/r3; new DUAL_MODE_CONTROL r0–10, DUAL_PRE r0–13, DUAL_DISPATCH r0–30, indexed DUAL_LANE r0–145, DUAL_LAST_BAG r0–42 and DUAL_BGD_OPERATION r0–4. DUAL_LANE retains the corresponding BLENDER_XFR rung numbers. UTILITY r7/r10 retain both confirmed fixed hose routes.
- **Current/required:** one global campaign cannot hold two materials, independent Pause/Abort/Last Bag, quantities, or history. Paired mode preserves these independently while sharing the existing blower sequence.
- **Modification:** two elements of existing campaign, Last Bag, sequence-command and history-work UDTs; one small named lifecycle UDT. One indexed lane engine is called for index 0, then 1. DUAL_OWNER is 0/1/2 and DUAL_NEXT is 1/2. No new timer or timer index; each campaign instance owns its existing timers. Setup snapshots material into the existing history workspace; DUAL_PRE restores it throughout the pair.
- **Affected tags/interfaces:** DUAL_CAMPAIGN[0..1], DUAL_LAST_BAG[0..1], DUAL_COMMAND[0..1], DUAL_CONTROL[0..1], DUAL_HISTORY_WORK[0..1]; DUAL_ACTIVE/OWNER/NEXT/SETUP_PB/EXIT_PB/SETUP_REJECTED/BGD_SELECTED. The existing SPG_BLENDER_XFR, SPG_LAST_BAG, SPG_SEQUENCE_LARGE and SPG_DATA_HIST definitions are unchanged; SPG_DUAL_CONTROL is new. Physical output writers remain in Devices.
- **Scan concerns:** MainRoutine calls mode control, single Last Bag or dual pre-scan, UTILITY, single campaign or dual dispatch, SPG convey, then CIP. Devices and Mapping follow. DUAL_DISPATCH clears the physical interface, then sets it from the retained owner; these deliberate reset/set writers are mode guarded. Only the owner receives SPG state/transition feedback. Shared equipment faults still act through SPG; a partial transfer retains its owner/reference. First scan pauses enabled paired campaigns and retains their contexts. Setup while either prior lane is unfinished is rejected. Unstarted lanes can be cancelled with Abort/Accept without creating a production history record.
- **Validation:** independent final totals/history; normal-bag alternation; pause of next lane; interrupted final transfer; single-lane Abort; unstarted cancellation; paired BGD End; power-return retention; setup/material locks and new-pair history. See tests/test_adjuvants_dual_campaign.py and the validation record.

| Campaign state | Purpose/actions | Normal transition | Abnormal behavior / timers |
|---|---|---|---|
| 0 idle | Await own Start; assigned hopper must be valid-empty | Start -> 1 | Setup/end lock; equipment/setpoint/route permissives |
| 1 arbitrate/refill | Own source handshake and refill; wait for shared turn | Ready + Grant -> 2 | Paused/unready next lane retains turn; ended lane skipped |
| 2 settle before convey | Capture selected hopper pre-convey weight | Stable -> 3 (lane 1) or 4 (lane 2) | Existing scale-stability timer; Pause/Abort handling retained |
| 3/4 convey | Own SPG feedback only; fixed route | Empty/purge completion -> 5 | SPG has position/air/convey/purge/recovery timers; final interruption retains original reference |
| 5 settle/account | Account measured discharge once | Stable -> 1 or 6 | Existing stability timer, ACCOUNT_DONE; aborted final transfer cannot complete Last Bag |
| 6 history | Commit one record to that lane's 100-record history | -> 0, Ended | Abort reason records unsuccessful result; other lane continues |

## Cleaning implementation record and state model

- **Routine/location:** SPG_CIP r1/2/4/6/10/17/18/24 and r39/40/42/44/46/47/53/58, plus r65/66; UTILITY r39 and new r48–51; existing Device output rungs for BFV01/03, VLV03/05, VLV01/02, VLV11/12, X02VLV01/02, ALK03/04, BLP01/FAN01. Exact changed rung inventory is in the generated reference audit.
- **Current/required:** previous All Circuits selected simultaneous circuit 5, hopper drains were closed during wash, line fill isolation was open, rotary valves lacked cleaning demands, dry line outlets were wrong, and Stop immediately reset. New order is circuit IDs 1,3,2,4: SCH01, Blender 7 line, SCH02, Blender 8 line. Selected subsets follow that same order. Circuit 5 is no longer selected.
- **Modification:** revise existing selection/valve branches; use existing wash/drain/dry/position timers. Add wet/dry Stop intent, two independent cleaning-speed settings, line-dry engineering release, and wet confirmation/snapshot tags following the existing dry pattern. Dry state 4 retains the outlet while waiting for motor-off feedback. Motor-demand branches require current path proof and no dry fault. No physical I/O or fictitious pinch-valve feedback added.
- **Scan concerns:** position timeout measures missing path proof, not the separate stable-position delay (previously equal presets could trip falsely). Wet Stop retains the circuit until Water Off acknowledgment and completed drain/closure. Dry Stop drops motor demands and waits for BLP01/FAN01 feedback off before closing the path; failed-off feedback holds the path for operator intervention. Manual vessel Stop cannot remove automatic dry-line outlet demand. Water acknowledgments certify manual valves/supply are off; no automatic pump-off feedback exists in this export. S:FS resets cleaning, clears confirmations and requires SOP recovery/reconfirmation; it does not automatically restart cleaning.
- **Validation:** all four wet/dry valve-command matrices; fixed All order; installed proof use; own hose confirmations and invalidation; manual Water Off/drain Stop; delayed motor-off outlet hold; proof-loss motor inhibition; positive cleaning-speed and line-release gates; no automatic dust-fan demand. Existing physical SIM output isolation and ownership assertions remain active.

| Wet state | Actions / exit | Dry state | Actions / exit |
|---|---|---|---|
| 0 idle | Explicit Start with empty/route/ownership checks | 0 idle | Explicit Start plus commissioned speed/line permit |
| 1 select | Next included circuit in 1,3,2,4 order | 1 select | Same order; no simultaneous paths |
| 2 position | Prove path then hold existing stable delay | 2 position | Prove dry path then stable delay |
| 3 Water On | Hopper rotary runs, hopper drain open; manual acknowledgment | 3 dry | Blower/dilute fan; selected hopper rotary only; dry timer with feedback/proof |
| 4 wash | Existing wash timer while path proved | 4 stop airflow | Retain path until both motor feedbacks off; then select next, or idle after Stop |
| 5 Water Off/drain | Ack off, prove drain open, time drain, close/prove; advance or stop | 6 complete | Motors off; completion held until acknowledged |
| 6 complete | Automatic outputs off; completion held until acknowledged | — | — |

| Active path | Open commands | Closed commands |
|---|---|---|
| Hopper wet | Selected dust vent and BFV low-point drain; selected rotary at cleaning speed through drain | Source inlet, hopper air, convey air, line isolation, routes/outlets/vessel inlet |
| Line wet fill/flush | Fixed route and line water outlet | Source inlet, air branches, isolation, drain, vessel inlet and blender dust |
| Line wet drain | Fixed route/outlet plus isolation and BFV drain after Water Off | Source inlet, air branches, vessel inlet |
| Hopper dry | Hopper air and dust vent; selected rotary | Source inlet, convey air, isolation, drain, route/outlet/vessel inlet |
| Line dry | Convey air, VLV03/05, fixed route, vessel inlet, blender dust | Source inlet, hopper air/vent, drain, line water outlet |

The inactive path remains isolated. X02FAN01 has no automatic cleaning/drying demand. Pinch-valve command checks are not proof of actual position: no switches are installed, as confirmed by the engineer November 3. Existing ZSO/ZSC feedback remains required for the valves that have it. Hose-switch tags are separate from pinch-position feedback.

## Release requirements and unresolved physical details

1. Import and Verify in Studio 5000 v37; inspect memory/scan time and warnings. Added arrays/UDT require offline structural-change/download planning. No AOI definition or safety-task logic was changed. Offline emulator tests do not execute HOA/alarm AOIs or model real valves, airflow or controller prescan.
2. Implement and validate the new HMI bindings in the actual HMI project (not present in this repository). Use the updated HMI contract and test procedure. Show paired contexts separately; do not present the physical BLENDER_XFR interface as both campaign histories. Bind operator Stop/Continue to Pause/Resume; keep hard reset service-only.
3. Commission cleaning rotary speeds, Last Bag/empty/cutoff settings and the existing BGD empty-weight setting. Production cleaning speeds remain zero and CIP_LINE_DRY_RELEASED remains false in the export.
4. Confirm the hopper backflow path before enabling line drying. Verify passive exhaust through dust collection with the dust fan stopped and protection against wash water. Confirm actual BFV drain flow and manual Water Off/supply-off procedure.
5. Identify the precise separate manual blender-cleaning valve set before approving that procedure. Existing commands were preserved rather than guessing hardware. This is distinct from the automatic wet/dry matrices implemented here.
6. Complete controller/HMI bench tests, physical valve/route tests, fault/restart and material mass-balance commissioning. The supplied SOO is an approval draft with blank approval fields; no customer acceptance is inferred.


## Final offline validation — November 3

138 unique unittest cases pass after the corrective runs, including 10 paired campaign/parser cases and 6 cleaning-schedule cases. The final source-lock/material re-entry and paired BGD cases were rerun after the last semantic change and pass. Full rung/XML/export synchronization, operand resolution, single physical output writers/SIM isolation, and script replay passed. Details and test groups: [validation record](../tests/SOO_2026-10-30_VALIDATION.md). Exact rung inventory and all parsed references to affected tag roots: [change audit](SOO_2026-10-30_CHANGE_AUDIT.md).

The two Last Bag defects were corrected in existing rungs. The larger requested redesign adds 261 program rungs (including one reusable 146-rung indexed campaign engine and one 43-rung indexed Last Bag engine) and modifies 63 existing rungs. No existing AOI or UDT definition changed; the new lifecycle UDT and independent arrays are additive. This scope is materially larger than the Last Bag repair alone because the engineer included independent campaigns and cleaning redesign.
