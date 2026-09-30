# Sequence of Operations

This document is a current engineering outline, not a rung-by-rung transcription.

Exact state numbers and exact tag names must be verified against the files under `../current/`.

The 2026-09-29 design direction restores the original flexible hopper-to-blender routing. The late-September single-lane-per-campaign simplification is superseded.

## Normal weighed campaign

**Current commissioning basis:** No hose or BBU bag/door switches are installed. The HMI shows required hose connection(s) and requires operator confirmation bound to the full destination/hopper `CONVEY_CONFIG`. Changing the selected route revokes it. Both BBU01 and BBU02 use HMI BAG LOADED to arm an authorized physical bag and BAG EMPTY to finish it once; hopper high only stops refill/makes transfer-ready, and refill stall is a no-flow condition. One bag may fill and discharge a hopper several times.

When both hoppers are ready initially, SCH01 takes first convey. After each transfer, the expected alternate has priority and the sequence waits if it still has work but is not ready; if it has no work, the remaining hopper continues. Refill of the opposite hopper may overlap convey; normal same-hopper refill may not.

### 1. Campaign setup

The operator establishes:

- one destination blender: `X01BDR01` or `X01BDR02`
- the scale hopper configuration: `X01SCH01`, `X01SCH02`, or both
- the applicable source configuration
- material/campaign information required by the HMI

Source relationships are:

```text
BBU01 -> SCH01
BBU02 -> SCH02
BGD01 -> SCH02 when the bag-dump source is selected/in scope
```

The destination side is flexible:

```text
SCH01 -> BDR01 or BDR02
SCH02 -> BDR01 or BDR02
```

If both scale hoppers are selected, they feed the same selected blender during that campaign.

Invalid source/hopper/destination combinations must not start.

### 2. Hose / route setup

The required hose path is established for every selected hopper.

Expected hose-station routes are:

| Valve | Route |
|---|---|
| `X01VLV07` | `X01SCH02` -> `X01BDR01` |
| `X01VLV08` | `X01SCH01` -> `X01BDR02` |
| `X01VLV09` | `X01SCH01` -> `X01BDR01` |
| `X01VLV10` | `X01SCH02` -> `X01BDR02` |

The control system must validate that the selected route is correctly established before transfer begins.

Do not assume the validation is a physical hose-proof switch. Commissioning observations indicate some previously assumed proof signals may not exist. The restored PLC/HMI and actual field I/O must determine whether route readiness is established by physical proof, valve feedback, operator acknowledgment, or another implemented mechanism.

### 3. Readiness

Before material movement begins, verify the actual permissives available in the installed system.

At minimum, the active operation must have coherent:

- campaign selection
- selected source/hopper relationship
- selected destination
- hose/route readiness
- applicable equipment permissives
- destination readiness
- blower availability
- required valve states
- source availability / hopper readiness

Do not create a false permissive by referencing feedback that is not physically installed.

### 4. Refill / prepare selected scale hopper(s)

`X01BBU01` supplies `X01SCH01`.

`X01BBU02` supplies `X01SCH02`, or `X01BGD01` supplies `X01SCH02` when the bag-dump source is selected.

Scale-hopper Solimar agitation uses the established pulse behavior where required.

Refill/material-receipt logic prepares each selected hopper independently from the one-at-a-time convey scheduler.

For a dual-hopper campaign, the restored pre-simplification design allows both hoppers to participate in the same campaign. Exact refill/convey overlap behavior must be verified from the restored `BLENDER_XFR` and source routines before it is changed.

### 5. Select the next hopper to convey

`BLENDER_XFR` owns the campaign-level transfer decision.

For a single-hopper campaign, the selected hopper continues to be used as required until its source work and retained material are complete.

For a dual-hopper campaign, the restored design uses next-hopper / Ping-Pong style selection:

1. choose an eligible transfer-ready hopper;
2. assign that hopper ownership of the next physical convey;
3. complete its convey and required purge;
4. release the shared convey resource;
5. hand ownership to the other hopper when required and ready;
6. repeat until campaign-completion conditions are met.

The exact initial priority, fallback behavior when the expected alternate hopper is not ready, and terminal behavior when one side is exhausted must be taken from the restored code/customer direction rather than invented.

Do not reimpose the superseded rule that a campaign may never change from one scale hopper to the other.

### 6. Acquire the shared convey resource

Before a convey starts:

- the selected hopper owns the current convey request
- the other hopper is not conveying
- the selected hopper-to-blender route is valid
- the selected blender route is correct
- the selected hopper has the material/readiness required by current logic
- the shared blower is available
- no incompatible bypass/CIP operation owns the same equipment

Only one scale hopper may own the shared convey/blower path at a time.

### 7. Perform the physical convey

`SPG_BLP_XFR` performs the physical transfer requested by `BLENDER_XFR`.

The physical sequence is expected to include the currently implemented equivalents of:

1. position the selected hopper/blender convey valves;
2. establish the selected route;
3. start the shared blower;
4. establish airflow / required convey conditions;
5. convey material from the active scale hopper;
6. complete the required line purge;
7. perform programmed high-pressure recovery if required;
8. return completion/status to `BLENDER_XFR`.

Exact state numbers and output mappings must be verified from the restored routine.

### 8. Record transferred weight

For normal weighed campaign delivery:

1. capture the selected scale hopper weight before the convey;
2. perform the convey;
3. capture the hopper weight again after the defined completion/settling point;
4. calculate the delivered weight delta;
5. add the valid delta to the campaign total exactly once.

If both hoppers participate, each hopper's valid delivered delta contributes to the same campaign total.

Source counts and delivered-weight accounting are separate. Do not infer campaign weight from bag count alone.

### 9. Purge, release, and select the next transfer

The required purge/settling sequence completes before the shared blower/convey resource is released.

`SPG_BLP_XFR` reports completion back to `BLENDER_XFR`.

`BLENDER_XFR` then determines whether:

- the same hopper requires another later transfer
- the other selected hopper should transfer next
- the system is waiting on refill/readiness
- source work is complete but retained hopper material remains
- the campaign is complete

### 10. Campaign completion

Campaign completion requires the current accepted source-work and retained-material conditions to be satisfied.

At the architectural level, the campaign must not complete merely because one hopper has finished if another selected hopper still has authorized source work or retained material requiring transfer.

The exact bag/load completion semantics must be reconstructed from the restored/current code before they are modified.

## Direct dump / bypass

**Implemented 2026-09-30 (`MainProgram/BYPASS_XFR`); not yet run on a controller.**

1. Operator selects bypass mode, source hopper (1 BBU01/SCH01, 2 BBU02/SCH02) and destination (1 BDR01, 2 BDR02). PLC grants the mode only when the campaign and both CIP modes are idle.
2. Operator confirms the hose route (no hose switches installed) and presses Start. Start needs a valid route, nonzero coherent setpoints, weights valid, vessels closed, no convey fault and SPG idle.
3. Phase 1: bypass calls the lane and enables SPG. SPG positions route valves, starts the blower and establishes airflow. No feed yet.
4. Phase 2: when SPG is in convey state 4, BBU feed runs through the existing refill devices. High hopper level holds feed (convey continues); feed resumes below `High_Resume_Weight_SP`.
5. End: feed stops, convey continues until the hopper is at or below `Line_Clear_Weight_SP` for the weight stability time, then the call drops, SPG purges, and bypass releases with `Complete` set. Timeout goes to recovery (`Fault_Reason` 3).
6. Pause: feed, blower, fan and airlocks stop; ownership kept. Resume requalifies route, valves and airflow. Abort: feed off, fault-aware purge, release with `Complete` clear; ignored during purge.
7. Faults, Stop or sequence reset and power-up leave `Recovery_Required` set (material may remain); bypass never resumes by itself.

Bypass never changes campaign weight, bag counts, convey counts, campaign index or history. State model, scan rules and as-built notes: `BYPASS_DESIGN_2026-09-30.md`.

### Earlier requirement statement (kept for traceability)

The direct dump-to-blender path is a distinct operating function intended to move material onward without normal scale-hopper weighing/accounting.

It must:

- use a valid route to the selected blender
- not conflict with an active normal convey
- not accidentally increment normal weighed campaign totals
- have explicit completion/stop/abort behavior

Restoring swappable hoses does not remove this requirement.

## Stop / pause / abort

**Required behavior:** Pause immediately inhibits new feed/refill/convey starts and turns the blower off. Active transfer ownership, preconvey weight, hopper material and campaign/source accounting remain for Resume. Resume must requalify route, valves, blower and airflow before material movement; the final weighed delta is committed once. Abort first stops upstream feed and new starts, purges when physical permissives allow, stops convey equipment, then commits campaign history with `COMPLETED_SUCCESSFULLY=0` and the `ABORT_REASON`. If purge cannot run, stop safely and indicate that material may remain in the line. The current code's exact implementation status is tracked in `IMPLEMENTATION_PROGRESS_2026-09-29.md`.

The current/restored PLC source must be reviewed to document exact behavior.

Before changing this behavior, establish:

- whether the current convey is allowed to finish
- whether purge completes
- what happens to retained material in either scale hopper
- what happens to next-hopper ownership
- what source work remains active/authorized
- what sequence state is retained/reset
- how the campaign is committed or abandoned
- what is required for restart

Do not invent these semantics from an unrelated revision.

## Wet CIP

Wet CIP remains pump-and-dump functionality.

The current accepted high-level sequence is:

1. select the required wet circuit(s);
2. position the non-drain route valves before water is acknowledged on;
3. keep every selected drain valve closed during water-on, fill/pump, wash, and dwell/cleaning;
4. perform the selected cleaning phase;
5. acknowledge water off and satisfy any required pump-off condition;
6. open the selected circuit drain valve(s);
7. begin the configurable drain time only after the required drain-open condition is established;
8. when drain time completes, close the selected drain valve(s);
9. establish the required drain-closed condition;
10. require the Complete acknowledgment before returning the sequence to idle/off.

"All circuits" operation is the literal union of the selected scale-hopper wet circuits and blender-line circuits.

The blender vessels remain distinct from the timed automatic line-flush cycle unless the approved vessel procedure explicitly includes them.

Exact state numbers, valve mappings, timeouts, and available proof signals must be verified from current PLC source.

## Dry CIP

With no installed hose switches, any selected BDR01-line, BDR02-line or All Circuits dry-CIP path requires a separate operator confirmation of its displayed hose connection(s). `CIP_DRY_HOSE_CONFIRM_PB` stores the selected circuit bitmask; changing any circuit selection invalidates the confirmation. All Circuits requires SCH01→BDR01 and SCH02→BDR02 at the same time. The existing dry-CIP valve, blower/fan, timed flush and Complete acknowledgment remain the physical sequence. This function covers much of a future purge-only need, but no new purge-only mode is part of this implementation.

Drying uses the applicable convey-air paths for the selected circuit(s).

Dry-CIP logic must:

- command the intended airflow path
- avoid opening unintended drain paths
- avoid opening an unintended blender-vessel path
- respect the same physical hose/route configuration where that affects airflow
- complete the required dry cycle before the sequence is acknowledged complete

Wet and dry circuit selection must be reviewed independently rather than assumed to be identical.
