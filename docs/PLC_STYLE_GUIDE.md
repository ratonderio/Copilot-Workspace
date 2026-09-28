# PLC Programming Style Guide

This guide is intentionally a starting point. Refine it by extracting rules from known-good project and template code.

## Core principle

Controls code should be easy to understand online while equipment is running.

A compact solution is preferred when it remains diagnostically clear.

## Existing patterns first

Before creating new logic:

1. Search the current project for the same equipment/behavior.
2. Search reusable sequence/code templates.
3. Search AOIs and UDT standards.
4. Follow the closest established pattern.

Do not introduce a new architectural style because it is familiar from conventional software engineering.

## Ladder organization

Prefer:

- logical grouping by device/sequence purpose
- consistent rung comments
- straightforward branches
- localized command/permissive/alarm logic
- one clear state-machine owner
- standard sequence UDT conventions
- standard HMI/status interfaces

Avoid logic fragmentation unless separation is meaningful for troubleshooting.

## Rung count

Rung count is not a goal by itself, but unnecessary rungs increase visual and maintenance overhead.

Do not split a simple ladder expression across multiple helper rungs solely to make AI reasoning easier.

Create intermediate bits when they have an engineering purpose such as:

- reuse in several places
- diagnostics
- HMI display
- clear named permissive/interlock
- scan/state storage
- interface boundary

## Writers

Multiple writers to the same tag are a high-risk pattern.

When unavoidable, document and review:

- routine execution order
- instruction types
- state/condition exclusivity
- last-writer behavior

## State logic

For enumerated sequence states:

- make transition conditions explicit
- preserve predictable transition priority
- handle stop/abort/reset consistently
- avoid transient states unless they provide real behavior
- document timers and outputs associated with each state

## One-shots

Each one-shot storage bit must have a clear, unique purpose.

Never reuse ONS storage merely because another rung appears mutually exclusive.

## Timers

Prefer established preset arrays/UDT members when they represent standard configurable behavior.

Before allocating a new indexed timer/setpoint, search the entire current project and relevant template.

Use a new timer when its timing state must be independent.

## Latches

Use OTL/OTU only when retained state is intentional and the unlatch path is obvious and reliable.

Do not use latching simply to work around an incomplete sequence model.

## Alarms

Prefer standard alarm structures and acknowledgement/reset conventions.

Alarm logic should distinguish:

- command/request
- expected feedback
- timeout
- suppression/permissive conditions
- reset/acknowledgement behavior

## Simulation

Simulation logic must be clearly separable from production behavior.

Simulation should not obscure the actual production sequence.

Do not allow temporary simulation writers to remain enabled unintentionally.

## Comments

Good comments explain:

- why the rung exists
- state/process intent
- unusual exception
- commissioning/customer requirement

Bad comments merely restate instruction syntax.

## Change discipline

Do not refactor unrelated code during a functional change.

A change should be reviewable as a small diff whenever practical.
