# Project Name

## Purpose

Describe the system/project briefly.

## Current source

`current/` contains the stable filenames representing the promoted current PLC/HMI source.

See `current/SOURCE.md`.

## Source authority

See `docs/SOURCE_AUTHORITY.md`.

## Current decisions

See `docs/CURRENT_DECISIONS.md`.

## Recommended project layout

```text
project/
├── README.md
├── .gitignore
├── current/
│   └── SOURCE.md
├── docs/
│   ├── SOURCE_AUTHORITY.md
│   ├── CURRENT_DECISIONS.md
│   ├── ARCHITECTURE.md
│   ├── SEQUENCE_OF_OPERATIONS.md
│   ├── COMMISSIONING_NOTES.md
│   └── KNOWN_ISSUES.md
├── records/        # dated plans, reviews, audits (tracked)
│   └── README.md
├── reference/
│   ├── README.md
│   ├── raw/        # ignored
│   └── derived/    # tracked
├── history/        # ignored
├── analysis/
└── tests/
    └── TEST_MATRIX.md
```

Keep `docs/` for living documents (the six above plus any long-lived interface spec). Put dated implementation plans, reviews, baselines and audits in `records/`, indexed in `records/README.md`. Do not put them in `history/`; it is ignored by Git.

Promote exactly one working source representation into `current/`.

Use Git history for the evolution of `current/`. Use `history/` only for local dated snapshots/forensics.
