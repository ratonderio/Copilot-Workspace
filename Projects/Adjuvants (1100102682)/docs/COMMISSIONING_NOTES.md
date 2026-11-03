# Commissioning Notes

Use this file for field-observed facts that may differ from design drawings, intended sequence, or earlier requirements.

## Current consolidated observations

### 2026-10-29 — Solimar pads and hopper CIP water valves

**Engineer confirmation:** `X01SCH04` and `X01SCH08` are the SCH01 and SCH02 Solimar pads (P&ID and PLC agree; the PLC pulses `X01SCH04_FYO`/`X01SCH08_FYO` during the hopper's own convey). The hopper CIP water inlet valves have **no P&ID tags** and no PLC I/O; they are manual. The customer SOO draft of 26 Oct 2026 wrongly uses `X01SCH04`/`X01SCH08` for the CIP water inlets.

**Status:** Confirmed.


### 2026-09-29 — Routing architecture restored

**Observed / engineering direction:**

The late-September simplification to one fixed material lane per campaign is no longer the design basis.

The intended architecture is again:

- `X01SCH01` may convey to either `X01BDR01` or `X01BDR02`
- `X01SCH02` may convey to either `X01BDR01` or `X01BDR02`
- one campaign may use one or both scale hoppers
- both selected hoppers feed the same selected blender
- the scale hoppers convey one at a time through the shared blower

The re-imported `BLENDER_XFR` and `SPG_BLP_XFR` routines are present in `../current/Adjuvants_current.L5X` and its extracted logic for reconciliation.

**Status:** Confirmed design direction; restored routines available for implementation review.

### Available signals

During commissioning/review, several signals assumed by older documentation were reported unavailable or removed.

Reported unavailable/removed signals have included:

- BBU-related feedback assumed by earlier concepts
- BBU door / bag-empty style signals
- proof/feedback assumptions on some airlocks
- hose-proof assumptions present in earlier documentation

Before relying on any such signal, verify the promoted current I/O/tags and actual installation.

Restoring swappable hoses does **not** by itself restore nonexistent hose-proof switches. The route must still be validated using whatever mechanism actually exists in the installed system and HMI, such as available valve feedback, a maintained selection, an operator acknowledgment, or verified physical proof inputs if they are later confirmed.

### Scale-hopper simulation

Dry-run testing has required manual/simulated manipulation of scale-hopper level/weight behavior.

Simulation logic must remain clearly distinguishable from production logic.

After the restored routines are promoted, simulation must be rechecked for:

- either hopper to either blender
- single-hopper campaigns
- dual-hopper campaigns
- one-at-a-time convey ownership
- route changes / hose-selection permissives
- campaign completion and weight accounting

### Solimar agitation

Scale-hopper Solimar pads should use pulsed operation according to the established project pattern.

`X01SCH04` is associated with Scale Hopper 1; verify current state logic before changing its command conditions.

### Shared blower

Both scale-hopper convey paths share the same blower.

They are not intended to convey simultaneously. Any dual-hopper campaign must serialize physical convey/purge ownership even if the inactive hopper is refilling or otherwise preparing for its next transfer.

### Bag dump

The physical/source relationship remains:

```text
BGD01 -> SCH02
```

The bag-dump path may remain outside the immediate commissioning test scope, but the restored architecture must not erase or contradict its role as an alternate source for `X01SCH02`.

Do not expand or redesign BGD logic until it is explicitly brought into the active commissioning scope.

### Direct dump / bypass

The later customer-requested direct dump-to-blender / bypass behavior remains a separate functional requirement unless explicitly withdrawn.

Restoring the original hose-routing architecture does not imply that bypass material should be included in normal scale-hopper weight accounting.

### 2026-09-30 - Bypass and baseline release candidate

Bypass is implemented in the working L5X but has not been run on a controller. Before any bypass with material: resolve whether the hopper inlet valve may be open during pressure convey (the normal lineup proof requires it closed; bypass relaxes that only in phases 2 and 3), enter the three bypass thresholds, and confirm the hose route for the code shown by `Route_Config`. In SIM, use the HMI session; bypass source bags are placed with `SIM_HMI_BYPASS_BAG_PB`. Follow the testing order in `../records/BASELINE_RELEASE_CANDIDATE_2026-09-30.md` section 8.

## Historical note

### 2026-09-29 — Current no-switch operating basis

**Engineer-confirmed:** No physical hose-position switches, BBU door switches, or BBU bag-empty switches are installed for this implementation. The HMI must present the required hose connection(s) for the complete selected route and obtain explicit operator confirmation. The HMI must provide BAG LOADED and BAG EMPTY for BBU01 and BBU02. Hopper-high and refill stall are not physical bag-empty indications. Physical proof remains a future option after field installation and validation.

**Commissioning checks:** Prove every selected hopper-to-blender route and route-change invalidation before enabling material movement. Verify blower off on Pause, requalification on Resume, conditional purge and failed history on Abort, no physical output energization in SIM, and no double count after partial convey. The current Weintek source is unavailable; its Logix tag contract is documented separately.

The 2026-09-24 through 2026-09-28 "one campaign = one BBU + one scale hopper + one blender" simplification should now be treated as a superseded design detour, not as an as-built physical limitation.

Any actual field observations made during that period, especially missing signals and equipment behavior, remain valid commissioning evidence unless contradicted by later field verification.

## Future note format

### YYYY-MM-DD — Topic

**Observed:**

**Expected:**

**Decision / action:**

**Source:** field observation / customer / current PLC / drawing / other

**Status:** Confirmed / Open / Historical
