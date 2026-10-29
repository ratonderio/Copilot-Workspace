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

`test_adjuvants_integration.py` (counts and sync), `test_adjuvants_baseline_guards.py` (Phase 1 repairs), `test_adjuvants_soo_2026_10_26_static.py` (bypass removal and Last Bag writer/reader proofs, SOO section 1 rules) and `test_adjuvants_scan_emulation.py` (offline scan emulation of the SOO of 26 Oct 2026, including Last Bag and a campaign fuzz; several minutes; set `ADJUVANTS_SKIP_EMULATION=1` to skip). The pre-bypass golden trace and the bypass suites were retired on 2026-10-29 (the behavior they pinned was intentionally changed; see Git history). Run: `python3 -m unittest discover -s tests -p 'test_*.py'`.
`test_adjuvants_hmi_procedure.py` replays every row of `Projects/Adjuvants (1100102682)/tests/HMI_TEST_PROCEDURE.md` on the emulator so the written expectations are checked against the ladder text.
`test_adjuvants_review_queue.py` holds the executable resolutions of the old `KNOWN_ISSUES.md` review prompts (route table, source mapping, signal gating, timers, Solimar, dual-hopper scheduler, Stop/high-pressure characterization, CIP drain rules). `tools/adjuvants_udt_usage.py` reports UDT members with no ladder reference (report only).
