# Adjuvants — 1100102682

This folder is the AI/Git working context for the Adjuvants controls project.

## Current source

`current/` contains the single repository PLC working representation. It is the **2026-10-29 revision**: the engineer's 2026-10-29 Studio export plus R6, with the Direct Discharge Bypass removed and the customer SOO review draft of 26 Oct 2026 implemented for the normal campaign and Last Bag / final quantity. It is not yet Studio-verified or downloaded (structural download required). Start with `docs/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`, then test from `tests/HMI_TEST_PROCEDURE.md`.

Current files:

- `Adjuvants_current.L5X`
- `Adjuvants_current_logic.md`
- `Adjuvants_current_index.md`
- `Adjuvants_current_datatypes.md`
- `Adjuvants_current_tags.csv`
- `SOURCE.md`

Do not use a dated snapshot under `history/` as current unless the engineer explicitly asks for historical comparison.

## Project documentation

The original reconciliation/execution plan is `docs/IMPLEMENTATION_REVIEW_2026-09-29.md`. The edited engineering candidate and its remaining validation are recorded in `docs/IMPLEMENTATION_PROGRESS_2026-09-29.md`. `docs/HMI_PLC_CONTRACT_2026-09-29.md` defines the Weintek tag behavior; `docs/OFFLINE_STRUCTURAL_CHANGE_PACKAGE_2026-09-29.md` holds the pending 100-record history and bypass structural changes.

Current testing entry points: `docs/SOO_2026-10-26_IMPLEMENTATION_PLAN.md` (requirement review, what changed, what is deferred, SOO questions for the customer) and `tests/HMI_TEST_PROCEDURE.md` (HMI/SIM test routine, 2026-10-29 revision). The customer SOO text extract is `reference/derived/SOO_2026-10-26_customer_review_draft.md`. Older entry points (`BASELINE_RELEASE_CANDIDATE_2026-09-30.md`, `PRE_TEST_REVIEW_2026-10-05.md`) describe the previous candidate.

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
