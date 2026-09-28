# Known Issues / Review Queue

This is a working queue, not a defect verdict. Close items only after verification against the promoted current source and, where applicable, field behavior.

## 1. Reconcile current source with simplified single-lane campaign architecture

Verify that no superseded grouped/Ping-Pong logic still affects production behavior.

Look for alternating hopper ownership, strategy/mode remnants, cross-lane campaign switching, stale helper bits/UDT members, and HMI controls that imply a removed strategy.

## 2. Shared blower ownership

Verify there is no path that permits both dedicated lanes to command convey simultaneously.

Identify every writer to blower run/speed commands and every state transition that acquires/releases the blower.

## 3. BBU / scale hopper fixed mapping

Verify logic does not permit a BBU to be assigned to the wrong scale hopper.

## 4. Valve alarm timer index

`SPG_BLP_XFR.TIMERS_PRE[9]` is reserved for valve open/close feedback alarm timing.

Verify no unrelated timer function reuses index 9.

## 5. No-weight / weight-change timing

Identify the actual timer/index used for no-weight or no-change detection.

If it is not cleanly assigned, choose an unused index only after a complete reference search.

## 6. Removed/unavailable field signals

Audit logic for stale dependencies on signals reported unavailable during commissioning.

Classify every remaining reference as valid installed signal, simulation-only signal, stale/obsolete reference, or open field-verification item.

## 7. Solimar pulse behavior

Verify scale-hopper Solimar outputs use the intended pulse pattern and are active in the correct sequence states.

## 8. Bag vs. scale-hopper-load accounting

Reconstruct current implemented behavior before another change.

Document:

- event that begins a bag
- event that completes a bag
- event that begins a hopper load
- event that completes a hopper load
- relationship between bag count and hopper load count
- timeout behavior
- campaign-completion condition

## 9. Stop / abort behavior

Reconstruct exact stop/abort behavior from current source and document it in `SEQUENCE_OF_OPERATIONS.md`.

## 10. Dead/obsolete UDT members

After the current architecture is stable, identify likely unused members.

Do not remove a UDT member solely because ladder cross-reference is empty; check HMI/external usage first.
