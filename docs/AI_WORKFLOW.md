# AI-Assisted PLC Workflow

## Principle

Use deterministic software for structural facts and AI for interpretation.

```text
PLC/HMI source
      |
      v
Deterministic parsing / cross-reference
      |
      v
Compact project model
      |
      v
AI reasoning
      |
      v
Minimal change plan
      |
      v
Human review
      |
      v
Implementation
      |
      v
Compile / simulation / commissioning validation
```

## Phase 1 — Understand

Before asking for a fix, establish the current system model.

Useful outputs:

- project overview
- relevant routines
- state map
- relevant tags/UDTs/AOIs
- readers/writers
- relevant standard/template examples

Prompt intent:

> Explain the existing behavior. Do not propose changes yet.

## Phase 2 — Define the requirement

Record:

- current behavior
- required behavior
- constraints
- excluded behavior
- expected fault/abort behavior

Resolve terminology before generating logic.

## Phase 3 — Propose the smallest change

Prompt intent:

> Find the smallest semantic modification that satisfies the requirement while preserving the existing architecture and style.

The agent should identify exact affected logic before generating implementation.

## Phase 4 — Implement

Prefer targeted edits.

Preserve:

- comments
- naming
- routine organization
- state numbering unless change is necessary
- UDT/AOI conventions

## Phase 5 — Validate

At minimum consider:

- normal sequence
- already-true feedback
- missing feedback
- timeout
- Stop
- Reset
- power-cycle/restart where relevant
- manual/auto interactions
- simulation mode
- alternate equipment path where relevant
- multiple writers / scan order

Compilation is only one validation step.

## Phase 6 — Document

Update project documentation with decisions that would otherwise exist only in chat history.

Do not record every conversation. Record durable engineering facts and decisions.
