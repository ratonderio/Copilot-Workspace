---
applyTo: "Projects/**/*.md"
---

# Project Documentation Instructions

Project documentation is the durable human-readable system model.

Do not write documentation as an AI transcript.

Prefer concise engineering statements that remain useful months later.

## Separate facts from decisions

Use clear distinctions:

- **Current behavior** — verified from current code or commissioning.
- **Requirement** — requested behavior.
- **Decision** — chosen engineering approach.
- **Open question** — unresolved item.
- **Historical** — old behavior no longer authoritative.

## Do not silently merge versions

If multiple project snapshots disagree, identify which snapshot/document is authoritative.

## Recommended project documentation

- `README.md` — project purpose, authoritative source, current status
- `docs/SEQUENCE_OF_OPERATIONS.md`
- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/COMMISSIONING_NOTES.md`
- `docs/KNOWN_ISSUES.md`
- `tests/TEST_MATRIX.md`

Keep dates on decisions and commissioning observations when useful.
