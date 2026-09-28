# Source Authority

The Adjuvants project has accumulated multiple code revisions, design notes, drawings, commissioning observations, and earlier AI analyses. Agents must not flatten those into one undifferentiated source.

Use this authority model.

## 1. Engineer's explicit current instruction

A current instruction from the engineer overrides repository assumptions for the task at hand.

If the instruction appears to conflict with an established safety boundary or physical fact, report the conflict rather than silently reconciling it.

## 2. Current accepted project decisions

`CURRENT_DECISIONS.md` defines currently accepted design intent.

A decision may intentionally differ from current PLC behavior because the PLC has not yet been updated.

## 3. Current commissioning/as-built observations

`COMMISSIONING_NOTES.md` records what was actually observed on site or confirmed about installed equipment.

For questions such as "does this switch physically exist?" a current verified field observation has more authority than an older design drawing.

## 4. Current PLC representation

Files under `../current/` define what the PLC currently does.

Code is evidence of implementation, not proof of intended behavior.

A rung comment describes intent but does not prove that the instructions implement that intent.

## 5. Current P&ID/process drawings

Raw drawings are under `../reference/raw/`. AI-facing extracted facts belong under `../reference/derived/`.

Drawings are strong evidence for intended physical topology and instrumentation at their revision date. They do not automatically prove the final installed/as-built configuration.

## 6. Organizational templates and standards

Repository templates and global standards define preferred style and standard implementation patterns.

They do not override a project-specific physical constraint or current accepted project decision.

## 7. Historical snapshots and older analyses

Anything under `../history/`, older review documents, old AI writeups, and superseded design proposals are historical evidence only.

Never allow an older "confirmed" statement to override a newer project decision merely because the older document is more detailed.

## Required conflict behavior

When two material sources disagree, state:

- Source A and its claim
- Source B and its claim
- which source is newer/more authoritative under this hierarchy
- whether the conflict can be resolved
- what must be verified if it cannot

Do not silently choose the interpretation that makes the existing ladder look correct.

## Status labels

- **Confirmed** — currently accepted design or verified field fact.
- **Implemented** — observed in the current PLC/HMI source.
- **Inferred** — strongly suggested but not directly confirmed.
- **Open** — requires engineering/customer/field confirmation.
- **Historical** — previously relevant but no longer current.
