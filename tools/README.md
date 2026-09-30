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
