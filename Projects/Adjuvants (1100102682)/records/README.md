# Project records

Dated, point-in-time engineering records: implementation plans, review write-ups, baselines and parsed reference audits. They are kept because they explain *why* the PLC looks the way it does, but they are not the current description of the system.

- **Current intended behavior:** `../docs/` (start with `SEQUENCE_OF_OPERATIONS.md` and `CURRENT_DECISIONS.md`).
- **Current PLC source:** `../current/` (see `SOURCE.md`).
- **Here:** the evidence trail. Where a record disagrees with `docs/` or `current/`, the record is older and loses, unless it is marked *Current* below and `docs/` has not caught up yet (report that as a discrepancy).

Filenames are unchanged from when they lived in `docs/`, so Git history and old commit messages still line up (`git log --follow`). New records go here, not in `docs/`, named `<TOPIC>_<YYYY-MM-DD>.md`.

## Index (newest first)

| Record | Status | What it is |
|---|---|---|
| `SOO_2026-10-30_IMPLEMENTATION_PLAN.md` | **Current** | Implementation record for the 30 Oct SOO: Last Bag repairs, bag dump, paired campaigns, CIP/DRY schedule, state models, release requirements |
| `SOO_2026-10-30_CHANGE_AUDIT.md` | **Current** (for phases 8 to 14) | Parsed rung inventory and changed-tag references vs. baseline `8f428bc` |
| `BAG_DUMP_REFERENCE_AUDIT_2026-11-02.md` | Reference | Parsed readers/writers of bag-dump tags before phase 9 |
| `LAST_BAG_REFERENCE_AUDIT_2026-11-02.md` | Reference | Parsed readers/writers of Last Bag tags before phase 8 |
| `SOO_2026-10-26_IMPLEMENTATION_PLAN.md` | Partly current | 26 Oct SOO review; Last Bag state/writer design still applies; bypass removal record |
| `REVIEW_QUEUE_RESOLUTION_2026-10-06.md` | Reference | Resolution of the 16 original review prompts; decision D1 (hard Stop) lives here |
| `UDT_MEMBER_USAGE_2026-10-06.md` | Superseded snapshot | Unreferenced UDT members as of 6 Oct (rerun `tools/adjuvants_udt_usage.py`) |
| `PRE_TEST_REVIEW_2026-10-05.md` | Superseded | Pre-HMI-test review of the 30 Sep candidate |
| `BASELINE_RELEASE_CANDIDATE_2026-09-30.md` | Superseded | 30 Sep release candidate summary |
| `BASELINE_CHECKPOINT_2026-09-30.md` | Superseded | Phase 0/1 checkpoint, repairs R1 to R5 |
| `BYPASS_DESIGN_2026-09-30.md` | Historical | Direct Discharge Bypass design; bypass removed 29 Oct |
| `OFFLINE_STRUCTURAL_CHANGE_PACKAGE_2026-09-29.md` | Historical | 100-record history and bypass structural change package (applied) |
| `IMPLEMENTATION_PROGRESS_2026-09-29.md` | Historical | Change register for the first engineering candidate |
| `IMPLEMENTATION_REVIEW_2026-09-29.md` | Historical | Original reconciliation and execution plan |

The HMI/PLC tag contract is a living interface spec and stays in `../docs/HMI_PLC_CONTRACT.md`.
