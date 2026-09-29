# Current Decisions

This file contains the project decisions that an agent should treat as current until the engineer changes them.

Last consolidated: 2026-09-29.

## Campaign routing

**Confirmed**

- A campaign has one selected destination blender.
- A campaign may use `X01SCH01`, `X01SCH02`, or both scale hoppers.
- Either scale hopper may feed either blender through the swappable hose-routing station.
- When both scale hoppers participate in one campaign, both feed the same selected blender.
- The two scale-hopper convey paths share the same convey blower and must not convey simultaneously.
- The late-September "one campaign = one fixed lane" simplification is superseded.

Expected restored route mapping:

| Configuration | Route |
|---:|---|
| 0 | None |
| 1 | `X01SCH01` -> `X01BDR01` |
| 2 | `X01SCH02` -> `X01BDR01` |
| 3 | `X01SCH01` and `X01SCH02` -> `X01BDR01` |
| 4 | `X01SCH01` -> `X01BDR02` |
| 5 | `X01SCH02` -> `X01BDR02` |
| 6 | `X01SCH01` and `X01SCH02` -> `X01BDR02` |

Verify the exact `CONVEY_CONFIG` implementation and numeric mapping against the restored `BLENDER_XFR` routine before editing production logic.

## Source-to-hopper relationships

**Confirmed**

- `X01BBU01` supplies `X01SCH01`.
- `X01BBU02` supplies `X01SCH02`.
- `X01BGD01` is an alternate source for `X01SCH02` when selected/in scope.
- A swappable destination hose does not make the BBU-to-scale-hopper relationship selectable.
- Do not create a route that feeds `X01SCH01` from `X01BBU02` or `X01BGD01`.

## Dual-hopper operation

**Confirmed design basis; exact implementation to be verified from restored routines**

- `BLENDER_XFR` owns the campaign and selects which scale hopper transfers next.
- `SPG_BLP_XFR` performs one physical convey at a time.
- A completed convey must complete its required purge/release sequence before the other hopper acquires the shared convey resource.
- The restored pre-simplification concept is next-hopper / Ping-Pong operation, not two independent lane sequences.
- Do not reintroduce the older Grouped-vs-Ping-Pong operator strategy selector unless explicitly requested.
- Do not retain the later prohibition on automatic cross-hopper handoff.
- Startup priority, "expected hopper not ready" fallback, and whether refill may overlap the other hopper's convey must be verified against the restored code and current customer intent before further redesign.

## Hose switching / route permissives

**Confirmed physical intent; implementation method requires verification**

- The hopper-to-blender route is physically swappable.
- The selected hose/route must be correct before a convey may start.
- Do not assume hose-proof switches exist merely because older drawings or analyses show them.
- Determine the actual route-validation mechanism from current I/O, the restored PLC/HMI, and field observations.
- If route validation is operator acknowledgment rather than physical proof, preserve that distinction in both logic and documentation.

Expected hose-station route mapping:

| Valve | Route |
|---|---|
| `X01VLV07` | `X01SCH02` -> `X01BDR01` |
| `X01VLV08` | `X01SCH01` -> `X01BDR02` |
| `X01VLV09` | `X01SCH01` -> `X01BDR01` |
| `X01VLV10` | `X01SCH02` -> `X01BDR02` |

## Campaign accounting

**Confirmed at the architectural level**

- Normal campaign delivery is accounted from material transferred from the scale hopper(s) toward the selected blender.
- Pre-convey/post-convey scale-hopper weight delta is the intended basis for transferred mass where the normal weighed path is used.
- If both hoppers participate, each hopper's delivered amount contributes to the same campaign total.
- Source-count semantics and hopper-transfer semantics are separate concepts.
- Exact current bag-vs-scale-hopper-load counting behavior must be reconstructed from the restored/current code before another accounting change.

## Direct dump / bypass behavior

**Confirmed**

- A "dump to blender" operation is a bypass path intended to move material onward without normal scale-hopper weighing/accounting.
- Do not treat bypassed material as a normal weighed campaign transfer unless a later requirement explicitly changes that boundary.
- Restoring swappable hopper-to-blender routing does not remove the bypass requirement.

## Bag dump

**Confirmed topology; commissioning scope remains limited**

- `X01BGD01` is an alternate source for `X01SCH02`, not a third scale-hopper lane.
- Preserve the source option in architecture and route validation even when BGD is not part of the immediate test plan.
- Do not expand or redesign BGD lifecycle/accounting logic unless the engineer explicitly brings it back into scope.

## Blower control

**Confirmed**

- Keep blower control simple.
- The operator/system may use manual or automatic speed/setpoint behavior as currently defined by the project.
- The earlier target-pressure/deadband regulation concept is superseded and should not be reintroduced without an explicit new requirement.
- Only one scale-hopper convey path may own the blower at a time.

## Device feedback / available signals

**Current commissioning basis; verify against current code and field notes before relying on a drawing**

- Earlier design documentation showed more feedback/proof signals than were available during commissioning.
- Do not assume BBU door/bag-empty signals, airlock proof switches, or hose-proof switches exist merely because an older document or P&ID shows them.
- Use `COMMISSIONING_NOTES.md`, current I/O, and the restored/current source as the authority for what is actually available.

## Valve feedback alarm timing

**Confirmed**

- `SPG_BLP_XFR.TIMERS_PRE[9]` is reserved as the setpoint used for valve open/close feedback alarm timing.
- Any no-weight/no-change timer must use a different timer/setpoint index.
- Before assigning another indexed timer, search all current references.

## Scale-hopper agitation

**Confirmed**

- Solimar pads should pulse rather than remain continuously energized where the project uses that agitation pattern.
- `X01SCH04` belongs to Scale Hopper 1 and its use must remain aligned with the actual convey/refill sequence.

## CIP

**Confirmed high-level behavior**

- Wet CIP remains pump-and-dump.
- Non-drain route valves position before water-on acknowledgment.
- Selected drain valves remain closed during water-on / fill / wash / dwell and open only after water-off and any required pump-off condition.
- Drain timing begins only after the required drain-open condition is established.
- Selected drains close before automatic completion.
- "All circuits" behavior is the literal union of the selected scale-hopper and blender-line circuits.
- Blender vessels remain distinct from the timed automatic line-flush cycle unless explicitly selected/controlled by the approved vessel procedure.
- Wet/dry state 6 Complete acknowledgment returns the sequence to the idle/off state.
- Dry CIP uses the applicable convey-air paths without unintentionally opening drain or vessel paths.

Exact state numbers and implemented proof logic must be verified from current PLC source.

## Change strategy

**Confirmed engineering approach**

- Restore the original flexible hopper-to-blender routing without discarding later valid commissioning findings.
- Prefer targeted repairs over large sequence rewrites.
- Use the restored `BLENDER_XFR` and `SPG_BLP_XFR` as the starting implementation evidence once scrubbed.
- Do not rebuild the project around the superseded single-lane-per-campaign simplification.
- Do not resurrect the superseded Grouped operating strategy unless explicitly requested.
- Do not resurrect superseded target-pressure/deadband blower regulation.
- Preserve comments and existing state-machine structure where practical.

## Open decisions / verification items

The following should not be invented by an agent:

- exact `CONVEY_CONFIG` mapping until confirmed in the restored routine
- exact hose-connection validation method with the installed hardware
- exact dual-hopper startup priority and fallback behavior when the expected next hopper is not ready
- whether cross-hopper refill/convey overlap remains enabled in the restored implementation
- exact final bag-vs-scale-hopper-load accounting semantics
- exact pause/abort recovery behavior where material remains in a hopper or convey line
- final simulation strategy after the restored production logic has been stabilized
- any currently unavailable field-feedback signal that would require hardware/I/O changes
