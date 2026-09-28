# Current Decisions

This file contains the project decisions that an agent should treat as current until the engineer changes them.

Last consolidated: 2026-09-28.

## Campaign structure

**Confirmed**

- One campaign uses one dedicated material lane.
- A campaign consists of one BBU, its directly associated scale hopper, and one selected blender.
- Do not automatically switch between the two scale-hopper lanes during a campaign.
- The two dedicated convey lanes share the same convey blower and must not convey simultaneously.
- The BBU-to-scale-hopper relationship is fixed by physical installation; it is not a selectable route.

## Direct dump / bypass behavior

**Confirmed**

- A "dump to blender" operation is a bypass path intended to move material onward without normal scale-hopper weighing/accounting.
- Do not treat bypassed material as a normal weighed campaign transfer unless a later requirement explicitly changes that boundary.

## Bag dump

**Confirmed for the present commissioning scope**

- The bag-dump path is not part of the current commissioning work.
- Do not expand or redesign BGD campaign logic unless the engineer explicitly brings it back into scope.

## Blower control

**Confirmed**

- Keep blower control simple.
- The operator/system may use manual or automatic speed/setpoint behavior as currently defined by the project.
- The earlier target-pressure/deadband regulation concept is superseded and should not be reintroduced without an explicit new requirement.

## Device feedback / available signals

**Current commissioning basis; verify against current code and field notes before relying on a drawing**

- Earlier design documentation showed more feedback/proof signals than were available during commissioning.
- Do not assume BBU door/bag-empty signals, airlock proof switches, or hose proof switches exist merely because an older document or P&ID shows them.
- Use `COMMISSIONING_NOTES.md` and current I/O/source as the authority for what is actually available.

## Valve feedback alarm timing

**Confirmed**

- `SPG_BLP_XFR.TIMERS_PRE[9]` is reserved as the setpoint used for valve open/close feedback alarm timing.
- Any no-weight/no-change timer must use a different timer/setpoint index.
- Before assigning another indexed timer, search all current references.

## Scale-hopper agitation

**Confirmed**

- Solimar pads should pulse rather than remain continuously energized where the project uses that agitation pattern.
- `X01SCH04` belongs to Scale Hopper 1 and its use must remain aligned with the actual convey/refill sequence.

## Change strategy

**Confirmed engineering approach**

- Preserve the customer's/current project's basic architecture.
- Prefer targeted repairs over large sequence rewrites.
- Do not resurrect superseded Ping-Pong/grouped strategy logic from older analyses.
- When old documentation disagrees with this file, treat the old statement as historical until explicitly re-confirmed.

## Open decisions

The following should not be invented by an agent:

- exact final bag-vs-scale-hopper-load accounting semantics if the current code and latest customer direction still disagree
- exact pause/abort recovery behavior where material remains in a hopper or convey line
- final simulation strategy after production logic has been stabilized
- any currently unavailable field-feedback signal that would require hardware/I/O changes
