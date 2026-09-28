# Architecture

This is the durable high-level model of the Adjuvants controls system. It should describe relationships and ownership, not duplicate every rung.

## Platform

- PLC: Allen-Bradley CompactLogix 5069-L320ER
- Engineering environment: Studio 5000 / Logix Designer
- HMI: Weintek cMT3092X

## Convey architecture

There are two dedicated material lanes built around scale hoppers.

```text
Lane 1:
BBU 1 -> Scale Hopper 1 -> shared convey blower -> selected blender

Lane 2:
BBU 2 -> Scale Hopper 2 -> shared convey blower -> selected blender
```

The BBU-to-scale-hopper relationship is physically fixed.

The shared blower is a mutual-exclusion resource. Only one dedicated lane may convey at a time.

A campaign uses one lane rather than dynamically alternating between the two lanes.

## Major control concerns

### Campaign ownership

A campaign must have unambiguous ownership of:

- source BBU
- scale hopper
- destination blender
- campaign accounting/state
- shared blower resource

### Scale hopper

The scale hopper participates in refill/material receipt, level/weight evaluation, agitation, convey preparation, convey, purge/settling as applicable, and campaign accounting where the normal weighed path is used.

### Shared blower

The blower is shared plant equipment and therefore must not be commanded by two independent lane sequences simultaneously.

The current design intentionally avoids unnecessary target-pressure regulation complexity.

### Bypass / dump-to-blender path

The direct dump/bypass function is a special operating path.

It should remain structurally distinct from normal weighed campaign delivery so that accounting semantics remain clear.

## Sequence UDT / state model

The current PLC source under `../current/` is authoritative for implemented state numbers and UDT members.

Do not copy state definitions from older Adjuvants analyses into this document without verifying them against the promoted current source.

As deterministic analysis tooling is built, add a reviewed table:

| Sequence | State | Purpose | Main outputs | Exit condition | Fault/abort path |
|---|---:|---|---|---|---|

## Shared-resource rule

When reviewing or modifying logic, explicitly identify all writers/owners of:

- blower run/speed command
- shared route valves
- campaign active/status
- selected blender route
- sequence state members

Multiple independent writers to these objects require explicit scan-order review.
