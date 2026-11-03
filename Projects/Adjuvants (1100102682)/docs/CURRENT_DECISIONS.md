# Current Decisions

## 2026-11-03 update

The engineer supplied the October 30 SOO and requested Last Bag repairs plus the optional dual-campaign and bag-dump redesign. The latest implementation/status record is [SOO October 30 implementation plan](../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md). It supersedes older claims below where they conflict. The working L5X now includes Last Bag accounting/retention repairs, bag-dump accumulation/Transfer Hopper/End, independent paired campaigns, and the revised sequential wet CIP/DRY schedule. Pinch valves have no position switches (engineer confirmation, November 3): their checks verify commands only. Line drying remains disabled by default until the hopper backflow path is confirmed. The separate manual vessel-cleaning valve set remains an engineering open item; existing commands were preserved. Offline validation does not establish Studio/controller or HMI readiness. See the implementation record for current validation and release requirements.

This file contains the project decisions that an agent should treat as current until the engineer changes them.

Last consolidated: 2026-09-29. **Read the 2026-10-29 section at the end first: it supersedes the bypass, bag-budget, hopper-high release and Pause wording above.**

## Campaign routing

**Confirmed**

- A campaign has one selected destination blender.
- A campaign may use `X01SCH01`, `X01SCH02`, or both scale hoppers.
- Either scale hopper may feed either blender through the swappable hose-routing station.
- When both scale hoppers participate in one campaign, both feed the same selected blender.
- The two scale-hopper convey paths share the same convey blower and must not convey simultaneously.
- The late-September "one campaign = one fixed lane" simplification is superseded.

Expected restored route mapping:

| Configuration | Route |
|---:|---|
| 0 | None |
| 1 | `X01SCH01` -> `X01BDR01` |
| 2 | `X01SCH02` -> `X01BDR01` |
| 3 | `X01SCH01` and `X01SCH02` -> `X01BDR01` |
| 4 | `X01SCH01` -> `X01BDR02` |
| 5 | `X01SCH02` -> `X01BDR02` |
| 6 | `X01SCH01` and `X01SCH02` -> `X01BDR02` |

`MainProgram/UTILITY` rungs 13-19 in the current export implement this exact `CONVEY_CONFIG` mapping.

## Source-to-hopper relationships

**Confirmed**

- `X01BBU01` supplies `X01SCH01`.
- `X01BBU02` supplies `X01SCH02`.
- `X01BGD01` is an alternate source for `X01SCH02` when selected/in scope.
- A swappable destination hose does not make the BBU-to-scale-hopper relationship selectable.
- Do not create a route that feeds `X01SCH01` from `X01BBU02` or `X01BGD01`.

## Dual-hopper operation

**Confirmed design basis; implementation traced in the current export**

- `BLENDER_XFR` owns the campaign and selects which scale hopper transfers next.
- `SPG_BLP_XFR` performs one physical convey at a time.
- A completed convey must complete its required purge/release sequence before the other hopper acquires the shared convey resource.
- The restored pre-simplification concept is next-hopper / Ping-Pong operation, not two independent lane sequences.
- Do not reintroduce the older Grouped-vs-Ping-Pong operator strategy selector unless explicitly requested.
- Do not retain the later prohibition on automatic cross-hopper handoff.
- SCH01 has startup priority if both hoppers are ready. When the expected alternate still has work but is not ready, wait for it; if it has no work, the remaining hopper continues. Opposite-hopper refill may overlap a convey; same-hopper refill may not during a normal convey.

## Hose switching / route permissives

**Confirmed current installation and method**

- The hopper-to-blender route is physically swappable.
- The selected hose/route must be correct before a convey may start.
- No physical hose-proof switches are currently installed. With `HOSE_SWITCHES_INSTALLED=0`, the HMI operator confirms the complete destination/hopper `CONVEY_CONFIG`; a changed route invalidates it and blocks Start/convey. The HMI must label this as operator acknowledgment, not physical proof.
- The physical hose-switch branch is reserved for later installation and field validation.

Expected hose-station route mapping:

| Valve | Route |
|---|---|
| `X01VLV07` | `X01SCH02` -> `X01BDR01` |
| `X01VLV08` | `X01SCH01` -> `X01BDR02` |
| `X01VLV09` | `X01SCH01` -> `X01BDR01` |
| `X01VLV10` | `X01SCH02` -> `X01BDR02` |

## Campaign accounting

**Confirmed at the architectural level**

- Normal campaign delivery is accounted from material transferred from the scale hopper(s) toward the selected blender.
- Pre-convey/post-convey scale-hopper weight delta is the intended basis for transferred mass where the normal weighed path is used.
- If both hoppers participate, each hopper's delivered amount contributes to the same campaign total.
- Source-count semantics and hopper-transfer semantics are separate concepts.
- Physical BBU bags are counted only by operator BAG EMPTY in the current no-switch path. BAG LOADED arms an authorized bag. Hopper high and refill stall do not count a physical bag; one bag may span multiple hopper fills and conveys.

## Direct dump / bypass behavior

**Confirmed**

- A "dump to blender" operation is a bypass path intended to move material onward without normal scale-hopper weighing/accounting.
- Do not treat bypassed material as a normal weighed campaign transfer unless a later requirement explicitly changes that boundary.
- Restoring swappable hopper-to-blender routing does not remove the bypass requirement.

## Bag dump

**Confirmed topology; commissioning scope remains limited**

- `X01BGD01` is an alternate source for `X01SCH02`, not a third scale-hopper lane.
- Preserve the source option in architecture and route validation even when BGD is not part of the immediate test plan.
- Do not expand or redesign BGD lifecycle/accounting logic unless the engineer explicitly brings it back into scope.

## Blower control

**Confirmed**

- Keep blower control simple.
- The operator/system may use manual or automatic speed/setpoint behavior as currently defined by the project.
- The earlier target-pressure/deadband regulation concept is superseded and should not be reintroduced without an explicit new requirement.
- Only one scale-hopper convey path may own the blower at a time.

## Device feedback / available signals

**Current commissioning basis; verify against current code and field notes before relying on a drawing**

- Earlier design documentation showed more feedback/proof signals than were available during commissioning.
- Do not assume BBU door/bag-empty signals, airlock proof switches, or hose-proof switches exist merely because an older document or P&ID shows them.
- Use `COMMISSIONING_NOTES.md`, current I/O, and the restored/current source as the authority for what is actually available.

## Valve feedback alarm timing

**Confirmed**

- `SPG_BLP_XFR.TIMERS_PRE[9]` is reserved as the setpoint used for valve open/close feedback alarm timing.
- Any no-weight/no-change timer must use a different timer/setpoint index.
- Before assigning another indexed timer, search all current references.

## Scale-hopper agitation

**Confirmed**

- Solimar pads should pulse rather than remain continuously energized where the project uses that agitation pattern.
- `X01SCH04` belongs to Scale Hopper 1 and its use must remain aligned with the actual convey/refill sequence.

## CIP

**Confirmed high-level behavior**

- Wet CIP remains pump-and-dump.
- Non-drain route valves position before water-on acknowledgment.
- Selected drain valves remain closed during water-on / fill / wash / dwell and open only after water-off and any required pump-off condition.
- Drain timing begins only after the required drain-open condition is established.
- Selected drains close before automatic completion.
- "All circuits" behavior is the literal union of the selected scale-hopper and blender-line circuits.
- Blender vessels remain distinct from the timed automatic line-flush cycle unless explicitly selected/controlled by the approved vessel procedure.
- Wet/dry state 6 Complete acknowledgment returns the sequence to the idle/off state.
- Dry CIP uses the applicable convey-air paths without unintentionally opening drain or vessel paths.

Exact state numbers and implemented proof logic must be verified from current PLC source.

## Change strategy

**Confirmed engineering approach**

- Restore the original flexible hopper-to-blender routing without discarding later valid commissioning findings.
- Prefer targeted repairs over large sequence rewrites.
- Use the restored `BLENDER_XFR` and `SPG_BLP_XFR` as the starting implementation evidence once scrubbed.
- Do not rebuild the project around the superseded single-lane-per-campaign simplification.
- Do not resurrect the superseded Grouped operating strategy unless explicitly requested.
- Do not resurrect superseded target-pressure/deadband blower regulation.
- Preserve comments and existing state-machine structure where practical.

## Open verification items

The following should not be invented by an agent:

- confirm the physical route for each `CONVEY_CONFIG` against the installed hose station
- any currently unavailable field-feedback signal that would require hardware/I/O changes
- Studio import/verify, HMI binding and state-wise commissioning of the current implementation candidate
- SCH02 valve `X01SCH06_ZSC.MI` installed proof and polarity
- approved bypass line-clear residual and high-level feed-resume thresholds before bypass activation

## 2026-09-29 implementation decisions

The engineer's current instruction and the merged customer sequence supersede the open implementation-method questions above where they conflict. The current commissioning basis has **no hose switches and no BBU door or bag-empty switches**. With `HOSE_SWITCHES_INSTALLED=0`, the operator must confirm the complete `CONVEY_CONFIG` (destination plus selected hopper set) on the HMI. A route change invalidates that confirmation; Start and convey require current confirmation. A later installed-switch path may use physical proof.

Both BBU sources use HMI **BAG LOADED** to arm an authorized physical bag and **BAG EMPTY** to finish it once. Hopper high only ends a refill and may make the hopper transfer-ready; stall is a no-flow condition, never proof of an empty bag. A physical bag may span multiple hopper fills. The requested bag budget remains shared across selected BBUs.

Pause stops upstream feed and the blower, retains campaign configuration, source counts, hopper material and unfinished transfer ownership, and requires route/valve/blower/airflow requalification on Resume. Abort stops feed, purges the line if physical conditions permit, terminates the campaign and commits history with `COMPLETED_SUCCESSFULLY=0`; a blocked purge must retain a useful material/fault indication. Bypass End stops feed, clears the hopper/material path to an approved condition, purges, then returns idle without normal campaign accounting.

Normal transfer airlocks run at their adjustable VFD `HA_SP` frequency. Obsolete target-pressure/deadband calculations must not block transfer; high-pressure recovery stays. Target campaign history depth is 100 records, grouped with bypass structural changes for one offline package where practical. HMI-driven SIM runs the real production sequence with simulated plant feedback and isolated physical outputs. A separate purge-only mode is deferred; review `CIP_DRY` first.

The current customer sequence defines SCH01 initial priority if both hoppers are ready. After a transfer, wait for the expected alternate when it still has work but is not ready; continue on the remaining hopper when the other has no work. Opposite-hopper refill may overlap convey, while a normal same-hopper refill may not.

## 2026-09-30 baseline release-candidate decisions

Resolved by the engineer; they supersede older wording above (including "bypass has not been activated" and the 30-record history).

- **Bypass is implemented** as `MainProgram/BYPASS_XFR`. `SPG_BLP_XFR` is the single blower/convey owner; bypass is only an additional requester. Lane is the existing BBU01 to SCH01 or BBU02 to SCH02, to BDR01 or BDR02. BGD is not a bypass source.
- Bypass never touches counted-campaign weight, bag counts, convey counts, campaign index or history. It is mutually exclusive with the campaign and both CIP modes (the PLC grants the mode; the HMI only requests it).
- Feed and convey on the same hopper are allowed only in bypass, and only after SPG has established convey/airflow. Normal campaigns keep the rule that a hopper does not refill during its own convey.
- End: stop feed, keep convey until the hopper is at or below `Line_Clear_Weight_SP` for the weight stability time, then purge and release. Timeout goes to recovery (nothing is falsely reported clean). Pause keeps ownership; Resume requalifies. Abort is fault-aware and is ignored during purge.
- Numeric bypass thresholds remain open for process engineering. Start is blocked while any is zero.
- History depth is 100 records; the 30 existing records are not migrated by the structural download.
- `CONVEY_CONFIG` is the route code in force; entering bypass therefore invalidates the campaign hose confirmation. Accepted.
- SIM: the operator drives the real sequence; SIM changes field feedback only and forces no state. Bypass baseline SIM setpoints (2.0 / 300.0 / 120.0) are SIM values, not process values.
- Legacy tags are retained. No broad refactor was done.
- Open by decision: wet CIP confirmation (W1) is preserved, not fixed; hopper inlet valve versus convey is a field question.

## 2026-10-06 bypass status (SUPERSEDED 2026-10-29: bypass removed)

- **Bypass is implemented but dormant.** The customer has not approved it; the sequence of operations was sent for approval on 2026-10-05 and the function may never be used. Do not bind the bypass HMI controls or test bypass in the field until the customer approves. No campaign or CIP function depends on it: it does nothing unless `BYPASS.Mode_Selected` is written, and the extra gating terms in the campaign and CIP start permissives are inert while it is idle.
- Keep the code. It is tested offline and cheap to carry; removing it would be a structural change.
- If the customer declines, removal is a scripted revert of the Phase 3 and Phase 4 edits plus the UDT and tags; ask before doing it.

## 2026-10-29 decisions (SOO customer review draft of 26 Oct 2026)

Engineer instruction 2026-10-29 plus the SOO draft sent for approval after the customer meeting. Implementation record: `../records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`. They supersede older wording above where they conflict.

- **Bypass is removed.** It is no longer desired. `BYPASS_XFR`, `SPG_BYPASS_CONTROL`, `BYPASS` and `SIM_HMI_BYPASS_BAG_PB` are gone; the "dump to blender" requirement is withdrawn. Do not reintroduce it without a new instruction.
- **Empty Hopper Weight** is `X01SCHnn_LDC01.EMPTYALM.SP` (customer-configurable, a status setting, never a tare). Every hopper assigned to a campaign must be at or below it to Start; an unassigned hopper does not block. Convey discharge ends at or below it, then the timed purge runs.
- **BAG EMPTY is the only normal convey release** for a BBU hopper. Hopper high and refill stall stop refill only; stall never counts a bag. One Bag Loaded/Bag Empty pair serves one hopper load (open question 2 in the plan document: bags larger than the hopper).
- **A campaign runs until Last Bag.** `BBU_BAGS_REQUESTED` no longer limits arming or ends a campaign and is not required at Start (tag kept for HMI and history).
- **Strict alternation** while both hoppers are selected; SCH01 has startup priority; an incomplete convey keeps the turn.
- **Last Bag / final quantity** is implemented as `MainProgram/LAST_BAG` (tag `LAST_BAG`). Settings: `Max_Qty_SP` and `Settle_Time_SP` must be nonzero; `Cutoff_SP`, `Tolerance_SP`. Proposed items implemented as proposed: Convey and Continue, Cancel before confirmation, half-of-Remaining minimum refill.
- **Pause (HMI Stop/Continue)** during a running convey stops the discharge airlock and lets SPG finish the purge before holding; the partial delivery is accounted once and the hopper keeps its turn. The hard `SPG_BLP_XFR.Stop_PB` is unchanged (D1) and is not the SOO Stop.
- **`X01SCH04` / `X01SCH08` are the Solimar pads** (confirmed by the engineer). The SOO draft naming them hopper CIP water valves is an error; those water valves have no P&ID tags and no PLC I/O.
- **Deferred until approved or decided:** the optional dual campaign (SOO section 3), the bag-dump Load Ready accumulation / Transfer Hopper / End Operation rework (section 3, marked Open), and the fixed-order wet CIP and drying sequences (sections 5 to 8, open flow paths). Existing CIP and bag-dump behavior is unchanged.
- R6 (Start blocked while a selected hopper's `HA_SP` is 0) is kept; it was missing from the Oct 29 Studio project and was re-applied.
