# Source Authority

## 2026-11-03 update

The engineer supplied the October 30 SOO and requested Last Bag repairs plus the optional dual-campaign and bag-dump redesign. The latest implementation/status record is [SOO October 30 implementation plan](../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md). It supersedes older claims below where they conflict. The working L5X now includes Last Bag accounting/retention repairs, bag-dump accumulation/Transfer Hopper/End, independent paired campaigns, and the revised sequential wet CIP/DRY schedule. Pinch valves have no position switches (engineer confirmation, November 3): their checks verify commands only. Line drying remains disabled by default until the hopper backflow path is confirmed. The separate manual vessel-cleaning valve set remains an engineering open item; existing commands were preserved. Offline validation does not establish Studio/controller or HMI readiness. See the implementation record for current validation and release requirements.

The Adjuvants project has accumulated multiple code revisions, design notes, drawings, commissioning observations, and earlier AI analyses. Agents must not flatten those into one undifferentiated source.

Use this authority model.

## 1. Engineer's explicit current instruction

The 2026-09-29 direct implementation instruction establishes the present no-switch hose and BBU basis; full-route operator confirmation; HMI BAG LOADED/EMPTY semantics; blower-off Pause; conditional-purge Abort with unsuccessful history; fixed `HA_SP` airlock speed; 100-record history target; HMI-driven plant simulation; and bypass End ordering. These decisions supersede older open questions in this repository. The merged customer SOO supplied with that instruction is the current sequence reference, but its unapproved questions do not override the engineer's explicit answers.

**2026-10-29:** the engineer withdrew the Direct Discharge Bypass and directed implementation of the customer SOO review draft of 26 Oct 2026 (`../reference/derived/SOO_2026-10-26_customer_review_draft.md`) for HMI-emulation testing. That draft is the current sequence reference, with two engineer corrections: `X01SCH04`/`X01SCH08` are Solimar pads, and the hopper CIP water valves are untagged. Its Proposed items are implemented as proposed and its Open items stay open; it is not yet customer-approved. The 2026-10-29 Studio export (`Adjuvants_2026_10_29.L5X`) is the promoted PLC base. See `../records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`.

A current instruction from the engineer overrides repository assumptions for the task at hand.

As of 2026-09-29, the explicit engineering direction is to restore the original flexible hopper-to-blender routing:

- either scale hopper may feed either blender
- one campaign may use one or both scale hoppers
- both hoppers, when selected, feed the same campaign destination
- physical convey remains one hopper at a time through the shared blower

The 2026-09-24 through 2026-09-28 fixed-lane/single-hopper-per-campaign simplification is therefore historical unless the engineer explicitly reinstates it.

If an instruction appears to conflict with an established safety boundary or physical fact, report the conflict rather than silently reconciling it.

## 2. Current accepted project decisions

`CURRENT_DECISIONS.md` defines currently accepted design intent.

A decision may intentionally differ from current PLC behavior because the PLC has not yet been updated.

## 3. Latest accepted sequence / customer direction

Use the latest sequence document and explicit customer/engineer approvals to define intended operation.

For the restored routing baseline, the important original sequence facts are:

- `BBU01` supplies `SCH01`
- `BBU02` supplies `SCH02`
- `BGD01` may supply `SCH02`
- either `SCH01` or `SCH02` may feed either blender
- both scale hoppers may participate in the same campaign
- scale-hopper transfers are serialized one at a time
- the campaign sequence selects what transfers next

A sequence document that is explicitly presented as "decisions required" is evidence of the existing/programmed scheme, not proof that every listed open decision has customer approval.

## 4. Current commissioning/as-built observations

`COMMISSIONING_NOTES.md` records what was actually observed on site or confirmed about installed equipment.

For questions such as "does this switch physically exist?" a current verified field observation has more authority than an older design drawing or historical requirement.

Restoring flexible routing does not make previously unavailable BBU, airlock, or hose-proof signals physically exist.

## 5. Current PLC representation

Files under `../current/` define what the promoted repository PLC representation does. The 2026-09-29 direct edits are an engineering candidate, not evidence of a controller download. Use `../records/IMPLEMENTATION_PROGRESS_2026-09-29.md` to distinguish edited behavior from commissioned behavior.

Code is evidence of implementation, not proof of intended behavior.

A rung comment describes intent but does not prove that the instructions implement that intent.

The restored `BLENDER_XFR` and `SPG_BLP_XFR` routines are present in `../current/Adjuvants_current.L5X` and its extracted logic. Use those current routines for implemented state numbers, tags, and comments.

## 6. Current P&ID/process drawings

Raw drawings are under `../reference/raw/`. AI-facing extracted facts belong under `../reference/derived/`.

Drawings are strong evidence for intended physical topology and instrumentation at their revision date. They do not automatically prove the final installed/as-built configuration.

Use the drawings to understand the four hopper-to-blender route possibilities and physical valve topology, but use commissioning evidence to determine whether a shown proof/input actually exists.

## 7. Organizational templates and standards

Repository templates and global standards define preferred style and standard implementation patterns.

They do not override a project-specific physical constraint or current accepted project decision.

## 8. Historical snapshots and older analyses

Anything under `../history/`, older review documents, old AI writeups, and superseded design proposals are historical evidence only.

Historical material may become relevant again when the engineer deliberately restores an older architecture, but it must still be checked against:

- the current explicit instruction
- current field observations
- the promoted restored PLC source
- later valid requirements that were not part of the rollback

Do not restore every old assumption merely because the flexible-routing architecture was restored.

In particular, the routing rollback does not automatically restore:

- nonexistent field proof signals
- the superseded Grouped operating strategy
- the superseded target-pressure/deadband blower-control concept
- obsolete simulation/test scaffolding

## Required conflict behavior

When two material sources disagree, state:

- Source A and its claim
- Source B and its claim
- which source is newer/more authoritative under this hierarchy
- whether the conflict can be resolved
- what must be verified if it cannot

Do not silently choose the interpretation that makes the existing ladder look correct.

When a newer instruction intentionally restores an older design feature, distinguish between:

- the feature being deliberately restored
- unrelated old assumptions that remain superseded
- field observations that remain valid
- exact implementation details still waiting on code verification

## Status labels

- **Confirmed** — currently accepted design or verified field fact.
- **Implemented** — observed in the promoted current PLC/HMI source.
- **Inferred** — strongly suggested but not directly confirmed.
- **Open** — requires engineering/customer/field confirmation.
- **Historical** — previously relevant but no longer current.
