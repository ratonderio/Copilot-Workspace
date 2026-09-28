# Repository Map

This document explains how the existing engineering library and new AI/tooling layer fit together.

## Preserve existing engineering libraries

Do not perform a mass reorganization at repository creation time.

The existing library contains mature categories such as:

- device setup parameters
- FactoryTalk View ME assets
- Logix 5000 AOIs
- reusable code
- sequence libraries
- UDTs
- operator manual templates
- PLC templates
- project material

These files already encode years of organizational knowledge. The first goal is to make them discoverable to agents, not to rename them.

## New root-level control files

Add:

```text
README.md
AGENTS.md
.gitignore
.github/
docs/
tools/
tests/
```

These form the AI/Git/tooling layer around the current library.

## Long-term normalization

Do not duplicate files solely to satisfy a new ideal structure.

There is currently overlap between general Logix libraries and the `Templates/PLC/Logix5000` tree. Keep both initially.

Later, create a catalog identifying:

- canonical template
- historical/legacy copy
- vendor example
- project example
- deprecated item
- documentation-only resource

Only consolidate duplicates after comparing their content and intended usage.

## Projects

Project folders are working contexts, not reusable standards.

Each project should eventually look approximately like:

```text
Projects/<project>/
├── README.md
├── source/
├── exports/
├── docs/
│   ├── SEQUENCE_OF_OPERATIONS.md
│   ├── ARCHITECTURE.md
│   ├── DECISIONS.md
│   ├── COMMISSIONING_NOTES.md
│   └── KNOWN_ISSUES.md
├── analysis/
└── tests/
    └── TEST_MATRIX.md
```

Existing projects do not need to be moved immediately. Adopt this layout as projects are touched.

## Tooling

`tools/` should contain deterministic PLC-analysis code.

Do not mix project-specific hacks into generic tools.

If a project needs temporary logic, place it under that project's `analysis/` area until it is generalized and tested.
