# PLC Helper Roadmap

## Stage 0 — Repository foundation

- [ ] Add root README and agent instructions.
- [ ] Add conservative `.gitignore`.
- [ ] Initialize local Git repository.
- [ ] Review tracked files before any remote push.
- [ ] Decide whether company policy permits a private GitHub remote.
- [ ] Create first baseline commit.

## Stage 1 — Deterministic L5X inspection

Build a Python CLI that can:

- [ ] `overview <file>`
- [ ] `routine <file> <routine>`
- [ ] `writers <file> <tag>`
- [ ] `readers <file> <tag>`
- [ ] `tag <file> <tag>`
- [ ] `udt <file> <datatype>`

Success criterion: common structural questions no longer require manual XML searching.

## Stage 2 — Engineering analysis

- [ ] indexed timer/setpoint usage
- [ ] multiple-writer report
- [ ] routine call graph
- [ ] candidate state transition extraction
- [ ] PLC-aware diff
- [ ] alias handling
- [ ] AOI parameter/use inspection

## Stage 3 — Template catalog

Create metadata for reusable logic:

- purpose
- platform/version
- required AOIs
- required UDTs
- expected tags
- preferred use
- obsolete/replacement status
- associated HMI objects

Start with sequence templates and commonly used AOIs/UDTs.

## Stage 4 — Agent-assisted generation

Only after analysis tools are reliable:

- [ ] template retrieval
- [ ] proposed rung edits
- [ ] neutral-text generation
- [ ] L5X patch generation
- [ ] automatic semantic diff after patch

Default behavior should remain proposal-first, not silent modification.

## Stage 5 — Validation harness

- [ ] reusable project test matrix format
- [ ] simulation tag mapping
- [ ] state-transition test descriptions
- [ ] regression checks on generated L5X
- [ ] optional Studio 5000 SDK integration if available/appropriate

## Future — MCP/tool integration

Expose deterministic commands as tools to AI agents so the model can request:

- project overview
- writers/readers
- routine source
- datatype definition
- state map
- diff
- template match

The model should ask the tooling for facts rather than reconstruct them from giant XML dumps.
