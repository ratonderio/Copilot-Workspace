# Architecture

## 2026-11-03 update

The engineer supplied the October 30 SOO and requested Last Bag repairs plus the optional dual-campaign and bag-dump redesign. The latest implementation/status record is [SOO October 30 implementation plan](../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md). It supersedes older claims below where they conflict. The working L5X now includes Last Bag accounting/retention repairs, bag-dump accumulation/Transfer Hopper/End, independent paired campaigns, and the revised sequential wet CIP/DRY schedule. Pinch valves have no position switches (engineer confirmation, November 3): their checks verify commands only. Line drying remains disabled by default until the hopper backflow path is confirmed. The separate manual vessel-cleaning valve set remains an engineering open item; existing commands were preserved. Offline validation does not establish Studio/controller or HMI readiness. See the implementation record for current validation and release requirements.

## Last Bag and bypass removal (2026-10-29)

`LAST_BAG` is a final-charge intent routine in the scan slot the bypass routine used (`aa_SIM_TEST_PRE`, `LAST_BAG`, `UTILITY`, `BLENDER_XFR`, `SPG_BLP_XFR`, `SPG_CIP`). It writes only `LAST_BAG.*` (plus releasing the final bag at completion) and never drives hardware. `BLENDER_XFR` keeps every refill, transfer-ready, accounting and history writer and reads `LAST_BAG` status (`Requested`, `SCHnn_Final`, BAG LOADED windows, `Fill_Permitted`, `Release`, `Complete`). Final quantity is credited from the campaign's own settled pre/post weights at TRANS 7. The Direct Discharge Bypass was removed; `CONVEY_LANE1/2_CALL` and `OP_PAUSED` remain as campaign-only status read by devices. Physical outputs, `X01BLP01_M`, `X01FAN01_M`, `SPG_BLP_XFR.STATES` and `.Enabled` keep a single writer. `SCH01_EMPTY`, `SCH02_EMPTY` and `CAMPAIGN_HOPPERS_EMPTY` (UTILITY) are the Empty Hopper Weight indications.

## Bypass (2026-09-30, REMOVED 2026-10-29)

Historical: `BYPASS_XFR` was a fourth requester of the shared convey resource. See `../records/BYPASS_DESIGN_2026-09-30.md`.

## Current implementation boundary (2026-09-29)

`BLENDER_XFR` owns the counted campaign, source budget, next-hopper scheduler, weighed delivery and history commit. `SPG_BLP_XFR` alone owns one physical convey/purge cycle through the shared blower. `UTILITY` resolves `CONVEY_CONFIG` for the selected destination and hopper set. With no installed hose switches, an HMI operator confirmation of that complete configuration is the route permissive. The existing `HOSE_SWITCHES_INSTALLED` selector retains a future physical-proof path.

BBU01 feeds SCH01; BBU02 or BGD01 feeds SCH02. HMI BAG LOADED/EMPTY events represent physical BBU bags, which may span multiple hopper fills. Normal counted transfers never refill their active hopper during its own convey. Bypass must share the SPG physical owner, allow same-hopper feed/convey only in bypass after airflow proof, and keep its events outside counted-campaign weight, bag and history totals. Normal campaign, wet CIP, dry CIP and bypass are mutually exclusive modes.

HMI-driven SIM invokes the real sequence and equipment-command logic while `SIM_PLANT` supplies field response through mapped simulated feedback. Physical outputs must be suppressed whenever `SIM_ENABLED` is true. The autonomous `SIM_TEST_*` suite may remain as a separate engineering regression tool.

Dry CIP has a separate no-switch hose-confirmation snapshot of its circuit selection. It can require SCH01→BDR01, SCH02→BDR02, or both at once; a normal campaign's single `CONVEY_CONFIG` cannot express the All Circuits hose arrangement. Abort retains SPG as the physical purge owner, including when Abort follows a Pause. `ABORT_PURGE_COMPLETE` separates an actual purge completion from an idle SPG after Pause or a blocked-purge fault.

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

The current PLC export confirms this route mapping in `Devices/X01VLV07` through `X01VLV10` and `MainProgram/UTILITY` rungs 7-19. The route-proof implementation remains under review.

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

Removed 2026-10-29 (engineer instruction). Historical only.

## Sequence UDT / state model

The promoted PLC source under `../current/` is authoritative for implemented state numbers and UDT members.

The restored `BLENDER_XFR` and `SPG_BLP_XFR` routines are included in the current export. State definitions should be taken from that source, with the documented discrepancies retained for review.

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
