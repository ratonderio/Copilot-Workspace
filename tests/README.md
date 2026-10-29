# Tests

Use small sanitized fixtures representing real Logix constructs.

Do not use customer production exports as automated-test fixtures unless company policy explicitly allows it.

Initial fixtures should cover:

- simple ladder routine
- state-machine routine
- nested UDT members
- multiple tag writers
- AOI invocation
- timer array/index references

## Adjuvants suites

`test_adjuvants_integration.py` (counts and sync), `test_adjuvants_baseline_guards.py` (Phase 1 repairs), `test_adjuvants_bypass_static.py` (writer/reader proofs) and `test_adjuvants_scan_emulation.py` (offline scan emulation; several minutes; set `ADJUVANTS_SKIP_EMULATION=1` to skip). The golden trace in `fixtures/adjuvants_normal_baseline_prebypass.json` was recorded from the pre-bypass ladder. Run: `python3 -m unittest discover -s tests -p 'test_*.py'`.
`test_adjuvants_hmi_procedure.py` replays every row of `Projects/Adjuvants (1100102682)/tests/HMI_TEST_PROCEDURE.md` on the emulator so the written expectations are checked against the ladder text.
`test_adjuvants_review_queue.py` holds the executable resolutions of the old `KNOWN_ISSUES.md` review prompts (route table, source mapping, signal gating, timers, Solimar, dual-hopper scheduler, Stop/high-pressure characterization, CIP drain rules). `tools/adjuvants_udt_usage.py` reports UDT members with no ladder reference (report only).
