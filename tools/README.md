# PLC Helper Tools

This folder will contain deterministic analysis tools.

Do not start with code generation.

Recommended first CLI interface:

```text
plc-helper overview <L5X>
plc-helper routine <L5X> <routine>
plc-helper writers <L5X> <tag>
plc-helper readers <L5X> <tag>
plc-helper timer-usage <L5X>
plc-helper diff <old.L5X> <new.L5X>
```

The implementation should eventually live in a Python package rather than one giant script.

For the 2026-09-29 Adjuvants engineering candidate, run `python tools/verify_adjuvants_implementation.py` to parse the L5X, compare edited rungs to the neutral-text dump, check new HMI tags, and load the extracted project. This is a static consistency check; Studio 5000 import/verify and controller tests remain separate gates.

## Adjuvants tooling (added 2026-09-30)

| Tool | Purpose |
|---|---|
| `l5x_patch.py` | Text-level L5X editor (`Patch`): guarded rung edits, insert/append rung, add or remove routine, tags and datatypes, remove trailing rungs, set tag descriptions. Preserves BOM and line endings; edits fail unless the expected text matches. |
| `adjuvants_changes/phase*.py` | The exact scripted edits applied to `Adjuvants_current.L5X`, in order (phase 1, 2, 2b, 3, 3b fixes B1 to B4, 4, 6 R6). On 2026-10-29 the engineer's Studio export became the base; phase 6 was re-applied and `phase7_soo_2026_10_26.py` removed the bypass and implemented the SOO of 26 Oct 2026 (Last Bag). Phases 8 to 14 implement the SOO of 30 Oct 2026; `phase15_dual_history_index.py` fixes the nested-subscript Studio errors in `DUAL_LANE` r135; `phase16_unroll_dual_lanes.py` unrolls `DUAL_LANE`/`DUAL_LAST_BAG`/`DUAL_BGD_OPERATION` into concrete `_1`/`_2` routines, removes `DUAL_INDEX`, and bridges Overview physical source PBs in `DUAL_PRE`; `phase17_line_visibility.py` restores the `X01SCH0n_X01BDR0n_VISIBILITY` HMI route-line visibility tags in `UTILITY` r52–r55; `phase18_turn_skip_history_source.py` lets a not-running paired lane pass its turn (`DUAL_DISPATCH` r0/r2), adds the `CAMPAIGN_HIST_VIEW_SOURCE` history selector (`UTILITY` r34) and removes a duplicate tag description; `phase19_commissioning_setpoints.py` writes the starting setpoint values (both data formats, cross-checked). Re-running one against an already-edited L5X is refused by the guards. |
| `regen_adjuvants_exports.py` | Regenerates the logic, tags, datatypes and index exports from the L5X. Always run after an L5X edit. |
| `adjuvants_rung_query.py` | Find rungs by routine and regex term (writers/readers, rung numbers). |
| `verify_adjuvants_implementation.py` | Static consistency check (XML, dump sync, expected and removed tags, every rung operand resolves to a defined tag and UDT/AOI member, no nested or multi-variable array subscripts, extracted project). Run before handing an L5X to Studio. |
| `plc_scan_emulator.py` | Offline scan emulator with Logix rung semantics. An engineering aid only; it is not a controller, Studio or bench test. AOIs are treated as no-ops. |
| `adjuvants_scenarios.py` | Bench, SOO-style operator (BAG LOADED/EMPTY, Last Bag), routes, CIP and campaign fuzz scenarios built on the emulator. |
| `adjuvants_udt_usage.py` | Reports UDT members that no rung references (report only; HMI use is invisible to it, so never remove members from this alone). |
