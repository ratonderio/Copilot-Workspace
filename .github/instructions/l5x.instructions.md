---
applyTo: "**/*.L5X,**/*.L5K"
---

# Rockwell Logix Source Instructions

Read `/AGENTS.md` first.

L5X/L5K files represent executable industrial controller logic. Changes must be narrow, explainable, and aligned with the surrounding project.

## Before editing

- identify the export type (controller, program, routine, AOI, datatype, tags, etc.)
- inspect existing routines/patterns that implement similar behavior
- identify affected tags and datatype members
- identify known writers to state/output/command tags
- identify relevant readers/interlocks/permissives
- verify indexed timer/setpoint usage before assigning an index
- preserve comments and descriptions where possible

## Ladder generation

Prefer:

- existing rung structure
- branch edits when appropriate
- existing standard AOIs/UDTs
- established tag names
- established timer/alarm conventions

Avoid:

- unnecessary helper bits
- redundant rungs
- duplicated coils/writers
- needless latch/unlatch pairs
- speculative instructions or members
- unnecessary state-machine expansion

## Review

For every generated logic change, make it possible for the engineer to answer:

- What changed?
- Where?
- Why?
- What existing behavior could it affect?
- How should it be tested?
