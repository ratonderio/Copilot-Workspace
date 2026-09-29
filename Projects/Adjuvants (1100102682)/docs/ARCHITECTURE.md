# Architecture

This is the durable high-level model of the Adjuvants controls system. It should describe relationships and ownership, not duplicate every rung.

## Platform

- PLC: Allen-Bradley CompactLogix 5069-L320ER
- Engineering environment: Studio 5000 / Logix Designer
- HMI: Weintek cMT3092X

## Convey architecture

The system has two scale-hopper material paths feeding a shared pressure-convey system.

```text
Source side:
BBU01 -> SCH01
BBU02 -> SCH02
BGD01 -> SCH02   (alternate source when selected/in scope)

Destination side:
SCH01 -> hose switching station -> BDR01 or BDR02
SCH02 -> hose switching station -> BDR01 or BDR02
```

The source-to-scale-hopper relationships are physically fixed. The scale-hopper-to-blender relationship is not fixed: the hose switching station allows either scale hopper to be connected to either blender.

Expected hose-station route mapping:

| Route valve | Material route |
|---|---|
| `X01VLV07` | `X01SCH02` -> `X01BDR01` |
| `X01VLV08` | `X01SCH01` -> `X01BDR02` |
| `X01VLV09` | `X01SCH01` -> `X01BDR01` |
| `X01VLV10` | `X01SCH02` -> `X01BDR02` |

Verify the exact tag usage and route logic against the promoted current PLC source after the restored `BLENDER_XFR` and `SPG_BLP_XFR` routines are scrubbed.

A campaign has one selected destination blender and may use:

- `X01SCH01` only
- `X01SCH02` only
- both `X01SCH01` and `X01SCH02`

When both scale hoppers participate in the same campaign, they share the same destination blender.

The shared convey blower is a mutual-exclusion resource. Only one scale hopper may perform the convey/purge operation at a time.

The restored architecture therefore separates:

- campaign-level selection and next-hopper scheduling
- per-hopper refill/readiness
- one-at-a-time ownership of the shared blower/convey path

The late-September single-lane-per-campaign simplification is superseded. Do not redesign the project around a permanently fixed scale-hopper-to-blender lane.

## Sequence ownership

### `BLENDER_XFR`

`BLENDER_XFR` owns the campaign-level decision making. It is responsible for determining:

- selected destination blender
- selected scale hopper or hoppers
- source configuration for each selected hopper
- which hopper is ready to transfer
- which hopper transfers next
- campaign accounting/completion
- when a physical convey should be requested

For dual-hopper campaigns, the intended pre-simplification model uses next-hopper / Ping-Pong style ownership rather than two independent convey sequences competing for the blower. Exact startup priority, fallback behavior, and state numbers must be verified against the restored routine before changing them.

### `SPG_BLP_XFR`

`SPG_BLP_XFR` owns the physical pressure-convey cycle for the hopper selected by `BLENDER_XFR`, including the applicable route lineup, blower operation, material convey, purge, and programmed pressure-recovery behavior.

`SPG_BLP_XFR` must never permit both scale-hopper convey paths to own the shared blower simultaneously.

## Major control concerns

### Campaign ownership

A campaign must have unambiguous ownership of:

- selected destination blender
- selected hopper set
- source feeding each selected hopper
- active convey hopper
- next hopper / handoff decision when both hoppers are selected
- campaign accounting/state
- shared blower resource
- selected hose/route configuration

### Hose switching / route validation

The physical route is swappable. Software must therefore validate the selected hopper-to-blender route rather than assuming a fixed lane.

Earlier drawings/designs included hose-proof assumptions, while commissioning observations reported that some expected proof signals were unavailable. Do not invent hose-proof inputs. Determine from the restored PLC/HMI and field I/O whether route validation uses physical proof switches, valve feedback, an operator hose acknowledgment, or another existing mechanism.

Whatever mechanism is actually available must prevent a convey from starting on an invalid hose/route configuration.

### Scale hoppers

Each scale hopper participates in refill/material receipt, level/weight evaluation, agitation, convey preparation, convey, purge/settling as applicable, and campaign accounting where the normal weighed path is used.

Refill ownership is hopper-specific even though convey ownership is shared.

### Shared blower

The blower is shared plant equipment and therefore must not be commanded by two independent hopper transfers simultaneously.

The current design intentionally avoids unnecessary target-pressure regulation complexity. Do not reintroduce the earlier target-pressure/deadband control concept unless explicitly requested.

### Direct dump / bypass path

The direct dump-to-blender function is a special operating path intended to move material onward without normal scale-hopper weighing/accounting.

It remains structurally distinct from normal weighed campaign delivery so that accounting semantics stay clear. The restored hose-routing architecture does not remove this function.

## Sequence UDT / state model

The promoted PLC source under `../current/` is authoritative for implemented state numbers and UDT members.

The engineer has restored earlier `BLENDER_XFR` and `SPG_BLP_XFR` routines for review. Do not copy state definitions from historical analyses into this document until those restored routines have been scrubbed and promoted.

As deterministic analysis tooling is built, maintain a reviewed table:

| Sequence | State | Purpose | Main outputs | Exit condition | Fault/abort path |
|---|---:|---|---|---|---|

## Shared-resource rule

When reviewing or modifying logic, explicitly identify all writers/owners of:

- blower run/speed command
- active convey hopper
- next-hopper selection
- route/hose selection
- blender route valves
- campaign active/status
- selected blender
- sequence state members

Multiple independent writers to these objects require explicit scan-order review.
