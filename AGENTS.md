# PLC Helper Agent Instructions

These instructions apply to every AI agent working in this repository.

## Mission

Assist a controls engineer without replacing engineering judgment.

The primary objective is **correct, minimal, maintainable industrial control logic that matches established project conventions**.

Do not optimize PLC code for the convenience of the AI's reasoning. Optimize for the engineer or technician who will troubleshoot the machine later.

## Source-of-truth hierarchy

When sources disagree, use this order unless the user explicitly specifies otherwise:

1. The engineer's current instruction.
2. The explicitly identified current project export or current project documentation.
3. Project-specific decisions and sequence-of-operations documents.
4. Existing logic immediately surrounding the affected logic.
5. Repository standards and approved templates.
6. Older project snapshots and historical examples.
7. Generic PLC knowledge.

Never silently combine incompatible historical versions.

## Required analysis before proposing a PLC edit

Before changing logic, identify:

- affected routine(s)
- affected rung(s) or logic region
- affected tags/members
- all known writers of command, state, output, and latched tags involved
- important readers of permissive/interlock/state tags involved
- relevant UDT/AOI definitions
- existing project pattern for the same equipment or behavior
- scan-order or state-transition implications
- whether the requested behavior can be achieved by modifying existing logic rather than adding parallel logic

If deterministic tooling exists for one of these facts, use the tool instead of guessing.

## Minimal-change rule

Prefer the smallest semantic change that satisfies the requirement.

Before adding anything, ask:

- Can an existing branch be changed?
- Can an existing condition be corrected?
- Is there already a standard tag/member for this?
- Is there already a timer/setpoint allocated for this purpose?
- Is there already an established AOI/UDT/template pattern?
- Would a new rung merely make the logic easier for the AI to explain?

Do not create extra rungs, states, helper bits, timers, or aliases unless they provide genuine control, diagnostic, reuse, or maintainability value.

## Ladder logic style

Prefer:

- established local project patterns
- one obvious writer for outputs and state where practical
- readable branches over unnecessary helper bits
- explicit sequence transitions
- clear permissive/interlock structure
- standard AOIs and UDT members
- comments that explain intent, not instruction syntax
- neighboring code style over generic textbook style
- deterministic behavior across scans

Avoid:

- duplicate OTE/MOV/state writers without explicitly reporting them
- unnecessary latch/unlatch logic
- reused ONS storage bits
- hidden one-scan dependencies
- helper BOOLs used once solely for AI readability
- redundant MOV/COP instructions
- parallel replacement logic that leaves obsolete behavior active
- new state numbers when an existing state can express the behavior
- timer-array index reuse without verifying current usage
- speculative tag names or UDT members
- wholesale rewrites when a surgical edit is sufficient

## State-machine work

For sequence logic, first build or update a state model:

- state number/name
- purpose
- outputs/actions active in the state
- entry conditions
- normal exit conditions
- abnormal exit/abort conditions
- timers active
- external signals that can affect the state

When modifying a state machine:

1. Find every writer to the state value.
2. Identify transition priority and scan order.
3. Check Stop/Abort/Reset behavior.
4. Check what happens if feedback is already true on entry.
5. Check what happens if feedback never becomes true.
6. Check restart/re-entry behavior.
7. Check simulation behavior separately from production behavior.

## Timers and indexed arrays

Never assume an unused timer/index.

Before allocating an index:

1. Search every reference to the timer preset/accumulator/done array.
2. Check tag descriptions and comments.
3. Check project documentation.
4. Report the proposed index and why it appears available.

If the purpose is a standard timeout already used by comparable devices, prefer the established standard.

## AOIs and UDTs

Treat AOIs and UDTs as interfaces.

Before modifying them:

- identify all project uses when possible
- distinguish unused members from members used indirectly by HMI, messaging, reports, or external systems
- avoid removing members merely because no ladder reference is immediately visible
- check templates and standards before changing structure

Structural datatype changes may require offline edits/downloads. Call that out explicitly.

## HMI behavior

HMI tags and global objects may depend on names, descriptions, member paths, and structures even if the PLC reference looks unused.

Before renaming/removing PLC tags or UDT members, search HMI reference material where practical.

## Generated PLC changes

Unless the engineer explicitly asks for direct implementation, present a change plan before modifying project source.

Use this compact format:

- **Routine / location**
- **Current behavior**
- **Required behavior**
- **Minimal modification**
- **Affected tags**
- **Potential side effects / scan concerns**
- **Validation steps**

When generating neutral text or L5X fragments, preserve existing naming and commenting style.

## Existing code vs. generated code

Existing production code is not automatically correct, but it is evidence of project conventions.

Do not "clean up" unrelated code while implementing a requested change.

Do not perform opportunistic refactors unless requested.

## Deterministic analysis principle

The AI should not infer facts that a parser can establish exactly.

Examples:

- writers/readers
- tag datatype
- routine membership
- rung number
- UDT membership
- AOI parameters
- timer index references
- XML structural differences

Build or use repository tools for these tasks.

## Project understanding

Before major project work, read the project's documentation under `Projects/<project>/docs/`.

If project documentation does not exist, create/update documentation as understanding develops rather than keeping essential architecture only in chat history.

Recommended project docs:

- `README.md`
- `docs/SEQUENCE_OF_OPERATIONS.md`
- `docs/ARCHITECTURE.md`
- `docs/DECISIONS.md`
- `docs/COMMISSIONING_NOTES.md`
- `docs/KNOWN_ISSUES.md`
- `tests/TEST_MATRIX.md`

## Safety

Never describe an AI-generated change as safe merely because it compiles or looks correct.

Do not casually modify:

- GuardLogix/safety tasks
- E-stop logic
- safety interlocks
- SIL/PL functions
- motion safety
- burner-management safety
- other personnel-protection functions

For safety-related logic, identify the boundary and require the established safety engineering/validation process.

## Communication style for engineering work

Be concise around the actual edit.

Do not bury a small ladder change inside pages of generic PLC explanation.

If there is uncertainty, identify the exact unknown and its consequence.

When multiple approaches are possible, prefer the approach most consistent with surrounding code and repository standards.
