---
applyTo: "**/*.py"
---

# Python Tooling Instructions

Python in this repository exists primarily to make PLC project facts deterministic and easy to inspect.

## Design principles

- Use the standard library where practical.
- Prefer `xml.etree.ElementTree` or another justified XML parser for L5X.
- Keep raw XML parsing separate from PLC semantic modeling.
- Functions should accept paths/data and return structured Python objects where possible.
- CLI formatting should be a separate layer.
- Do not require an LLM or external service for core analysis.
- Fail loudly on malformed/unsupported structures rather than silently inventing results.
- Preserve source locations such as routine and rung numbers when available.

## Initial command goals

- `overview`
- `routine`
- `writers`
- `readers`
- `timer-usage`
- `diff`
- `state-map`
- `trace`

## Testing

Add sanitized representative fixtures under `tests/fixtures/`.

Tests should cover:

- controller/program scope
- nested tag/member references
- MOV/COP/CLR and coil-type writes
- state values
- AOI invocations
- comments/descriptions
- multiple writers
- aliases where feasible
- malformed/unsupported input
