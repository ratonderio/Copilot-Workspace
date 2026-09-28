# Sequence of Operations

This document is a current engineering outline, not a rung-by-rung transcription.

Exact state numbers and exact tag names must be verified against the files under `../current/`.

## Normal campaign

### 1. Campaign setup

Establish one dedicated source lane, its associated scale hopper, one destination blender, and the material/campaign information required by the current HMI.

Invalid combinations must not start.

### 2. Readiness

Before material movement begins, verify the actual permissives available in the installed system.

Do not assume a feedback/proof input exists based solely on an older drawing.

### 3. Refill scale hopper

The selected BBU supplies its physically associated scale hopper.

Refill logic must not create a second selectable BBU-to-hopper relationship.

Scale-hopper Solimar agitation should use the established pulse behavior.

### 4. Acquire shared convey resource

Before convey:

- the selected lane owns the shared blower
- the other lane is not conveying
- route/destination conditions are correct
- the selected hopper has the readiness/material required by current logic

### 5. Convey to blender

The selected scale hopper conveys to the selected blender.

Normal weighed campaign delivery uses scale-hopper weight/accounting behavior implemented by the current project.

### 6. Purge / complete transfer

Complete the currently required purge/settling actions before releasing the shared blower resource or declaring the transfer complete.

### 7. Continue or complete campaign

The same dedicated lane continues as required for the campaign.

Do not alternate automatically to the other scale-hopper lane.

Campaign completion and accounting behavior must match the latest accepted bag/load definition. If current source and customer intent differ, document the conflict before modifying logic.

## Direct dump / bypass

The direct dump-to-blender path bypasses normal scale-hopper weighing/accounting.

Treat it as a distinct function rather than forcing it through normal campaign delivery calculations.

## Stop / pause / abort

The current PLC source must be reviewed to document exact behavior.

Before changing this behavior, establish:

- whether the current convey is allowed to finish
- whether purge completes
- what happens to retained material
- what sequence state is retained/reset
- how the campaign is committed or abandoned
- what is required for restart

Do not invent these semantics from older project revisions.

## CIP

CIP remains project functionality but should be reviewed against the promoted PLC source before this section is expanded.

Older Adjuvants analyses contain useful history but are not automatically authoritative after the later structural simplification.
