# Adjuvants — 1100102682

This folder is the AI/Git working context for the Adjuvants controls project.

## Current source

`current/` contains the single repository PLC working representation: the engineer's 2026-10-29 Studio export plus scripted phases 8 to 15 (SOO of 30 Oct 2026: Last Bag repairs, bag dump, optional paired campaigns, CIP/DRY schedule; phase 15 fixes the first Studio verify errors). It is not yet Studio-verified or downloaded (structural download required). See `current/SOURCE.md`.

Current files:

- `Adjuvants_current.L5X`
- `Adjuvants_current_logic.md`
- `Adjuvants_current_index.md`
- `Adjuvants_current_datatypes.md`
- `Adjuvants_current_tags.csv`
- `SOURCE.md`

Do not use a dated snapshot under `history/` as current unless the engineer explicitly asks for historical comparison.

## Project documentation

`docs/` holds the living documents only: the six template docs plus `docs/HMI_PLC_CONTRACT.md` (Weintek tag contract) and `docs/OPERATIONS_WALKTHROUGH.md` (HMI tags, state machines, step-by-step single, bag-dump, paired, wet CIP and dry operation with rung references, orphan tag review). For finishing the Weintek screens and testing from the panel, start with `docs/HMI_BUILD_AND_TEST_GUIDE.md`; the matching ship-readiness review and proposed PLC changes are in `docs/SHIP_REVIEW_2026-12-07.md`. Start with `docs/SEQUENCE_OF_OPERATIONS.md`, which tracks the 30 Oct customer SOO, the as-built behavior and every deviation/open item.

`records/` holds dated implementation plans, reviews, baselines and reference audits; `records/README.md` indexes them and marks which are current. The current implementation record is `records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md`; offline validation is `tests/SOO_2026-10-30_VALIDATION.md`; HMI/SIM testing is `tests/HMI_TEST_PROCEDURE.md`. Customer SOO text extracts are under `reference/derived/`.

Read these before making significant PLC recommendations:

1. `docs/SOURCE_AUTHORITY.md`
2. `docs/CURRENT_DECISIONS.md`
3. `docs/ARCHITECTURE.md`
4. `docs/SEQUENCE_OF_OPERATIONS.md`
5. `docs/KNOWN_ISSUES.md`
6. `docs/COMMISSIONING_NOTES.md`

The PLC source tells you what the controller presently does. Project documentation tells you what the system is presently intended to do. When they disagree, report the discrepancy rather than silently changing one to match the other.

## Reference material

`reference/raw/` contains local drawings/screenshots and is intentionally excluded from Git.

`reference/derived/` contains compact human-readable facts extracted from those references. Derived notes are useful context, but they must retain the identity/revision of the source from which they were derived.

## Records vs. history

`records/` is tracked in Git (engineering write-ups). `history/` is ignored by Git (local dated source snapshots). Never move documents into `history/`.

## Historical snapshots

`history/` contains dated source snapshots and is intentionally excluded from Git.

Git history should represent the evolution of the promoted files under `current/`. Historical snapshots exist as a separate forensic backup, not as competing sources of truth.

## Change discipline

For PLC logic work:

- analyze first
- identify exact affected routines/rungs/tags
- find all relevant writers/readers
- propose the smallest semantic change
- preserve established project style
- do not rewrite unrelated logic
- do not treat successful parsing/compilation as functional validation
