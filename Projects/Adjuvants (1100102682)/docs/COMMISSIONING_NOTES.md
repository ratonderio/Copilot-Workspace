# Commissioning Notes

Use this file for field-observed facts that may differ from design drawings or earlier requirements.

## Current consolidated observations

### Available signals

During commissioning/review, the project was simplified relative to earlier documentation.

Reported unavailable/removed signals have included BBU-related feedback previously assumed by older logic/designs, BBU door/bag-empty style signals used in earlier concepts, proof/feedback assumptions on some airlocks, and hose-proof assumptions present in earlier documentation.

Before relying on any such signal, verify the promoted current I/O/tags and actual installation.

### Scale-hopper simulation

Dry-run testing has required manual/simulated manipulation of scale-hopper level/weight behavior.

Simulation logic must remain clearly distinguishable from production logic.

### Solimar agitation

Scale-hopper Solimar pads should use pulsed operation according to the established project pattern.

`X01SCH04` is associated with Scale Hopper 1; verify current state logic before changing its command conditions.

### Shared blower

The dedicated convey lanes share a blower and are not intended to convey simultaneously.

### Bag dump

The bag-dump path is outside the immediate commissioning scope unless explicitly reintroduced.

## Future note format

### YYYY-MM-DD — Topic

**Observed:**

**Expected:**

**Decision / action:**

**Source:** field observation / customer / current PLC / drawing / other

**Status:** Confirmed / Open / Historical
