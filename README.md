# PLC Helper

PLC Helper is a controls-engineering workspace for reusable Rockwell Automation / Logix 5000 standards, HMI reference material, project examples, deterministic analysis tools, and AI-assisted engineering.

The repository is intentionally **not** organized around a specific AI product. GitHub Copilot, ChatGPT/Codex, Claude, or future agents may work against the same source of truth.

## Repository goals

1. Preserve known-good Coperion/SPG-style controls patterns.
2. Give AI agents reliable examples of how this codebase is actually engineered.
3. Use deterministic tools for facts that should not be inferred by an LLM:
   - tag readers and writers
   - cross references
   - routine extraction
   - timer/index usage
   - project structure
   - PLC-aware diffs
4. Use AI primarily for reasoning:
   - sequence understanding
   - fault analysis
   - minimal-change design
   - code review
   - documentation
5. Keep humans able to understand and troubleshoot every change.

## Existing reference libraries

The existing top-level engineering libraries remain authoritative reference material and should not be reorganized merely for AI convenience.

Typical areas include:

- `PLC_Logix5000/` — AOIs, code examples, sequences, and UDTs.
- `HMI_ViewME/` — FactoryTalk View ME screens, global objects, and related assets.
- `Device Setup Parameters/` — setup references for field devices.
- `Templates/` — reusable project, sequence, PLC, HMI, and documentation templates.
- `Projects/` — project-specific working material.

## Agent instructions

AI agents must read `AGENTS.md` before proposing or making changes.

GitHub Copilot-specific behavior is defined in:

- `.github/copilot-instructions.md`
- `.github/instructions/l5x.instructions.md`
- `.github/instructions/python.instructions.md`
- `.github/instructions/project-docs.instructions.md`

## Safety and validation

AI-generated logic is a proposal until reviewed by a qualified controls engineer and validated in the appropriate development/test environment.

Compilation is not functional validation. Simulation is not machinery validation. Safety logic requires the normal engineering and safety lifecycle independent of AI assistance.

## First tooling milestones

The first deterministic tools should be built in this order:

1. `overview` — controller/task/program/routine/tag/UDT/AOI inventory.
2. `routine` — extract a routine into compact human-readable form.
3. `writers` — identify all known writers to a tag/member.
4. `readers` — identify all known readers of a tag/member.
5. `timer-usage` — inventory timer arrays/indices and their references.
6. `diff` — semantic comparison of two L5X exports.
7. `state-map` — extract candidate state transitions from sequence routines.
8. `trace` — dependency tracing around an output, permissive, or state member.

See `docs/ROADMAP.md`.
