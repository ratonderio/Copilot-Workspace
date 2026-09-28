# GitHub Copilot Instructions — PLC Helper

Read and follow `/AGENTS.md` for all repository work.

## Repository role

This is an industrial controls engineering repository containing Rockwell Logix 5000 PLC reference code, FactoryTalk View ME material, reusable standards/templates, project documentation, and deterministic PLC analysis tooling.

## Copilot behavior

For PLC work:

- search existing code and templates before inventing a new pattern
- prefer minimal changes to existing logic
- preserve naming conventions, comments, routine organization, and state-machine architecture
- do not create helper rungs or BOOLs solely to make reasoning easier
- do not assume a tag, member, timer index, or AOI parameter exists
- do not assume a tag has only one writer
- do not treat an L5X file as ordinary application XML; understand the Logix semantics before editing it
- use deterministic repository tooling for structural facts whenever available

For Python/tooling work:

- keep parsers deterministic and testable
- prefer the Python standard library where reasonable
- separate XML parsing from PLC semantic analysis
- never make LLM access a requirement for basic parsing/cross-reference functions
- design CLI output for both humans and AI agents
- include tests using small sanitized L5X fixtures

## Before editing L5X

Provide or internally establish:

1. affected routine/rungs
2. current behavior
3. requested behavior
4. writers/readers relevant to the change
5. minimal edit
6. scan/state risks
7. validation steps

Do not rewrite unrelated rungs.

## Templates

Treat files under `Templates/`, `PLC_Logix5000/`, and other reusable libraries as reference implementations unless project-specific documentation says otherwise.

A template is evidence of preferred style, not permission to blindly paste code without reconciling tags, UDTs, AOIs, firmware/version, and project architecture.

## Project material

Treat `Projects/` as potentially sensitive. Do not copy project/customer identifiers into reusable templates or documentation.

Prefer sanitized fixtures in `tests/fixtures/`.
