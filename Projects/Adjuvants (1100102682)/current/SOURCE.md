# Current PLC Source

## Authority

The files in this directory are the authoritative repository **working PLC representation**. They include a 2026-09-29 engineering edit candidate that has not been imported/verified in Studio 5000 or downloaded to the controller. Do not describe these edits as live controller behavior until that validation and deployment occur.

They are not automatically authoritative for intended behavior. Intended behavior is defined by the current project decision and sequence documentation.

## 2026-10-29 revision (current)

Base: Studio 5000 37.00 export `Adjuvants_2026_10_29.L5X` (ExportDate Thu Oct 29 11:37:36 2026, project created Oct 05 2026) supplied by the engineer. Semantic scrub against the previous `current/`: identical ladder except `BLENDER_XFR` r3 (R6 missing, re-applied); tag differences are runtime values only. Then `tools/adjuvants_changes/phase6_ha_sp_start_permissive.py` and `phase7_soo_2026_10_26.py` (bypass removed; SOO 26 Oct 2026 normal campaign and Last Bag), and `tools/regen_adjuvants_exports.py`. Not imported or verified in Studio; a structural download is required. Record: `../docs/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`. The previous file content below describes earlier revisions.

## 2026-09-30 baseline release candidate (superseded)

The working L5X now includes the Phase 1 repairs, 100-record history, `BYPASS_XFR` and bypass-aware SIM. It is still a repository working representation: not imported or verified in Studio 5000, not downloaded. SHA-256 and change summary: `../docs/BASELINE_RELEASE_CANDIDATE_2026-09-30.md`. Edits were made by scripts in `tools/adjuvants_changes/` through `tools/l5x_patch.py`, then the four companion files were regenerated with `tools/regen_adjuvants_exports.py`.

## Promoted source

Working source: `Adjuvants_current.L5X`, based on the export made 2026-09-29 12:12:17 by Studio 5000 revision 37.00 and surgically edited afterward. Its synchronized companions are:

- `Adjuvants_current_logic.md`
- `Adjuvants_current_index.md`
- `Adjuvants_current_datatypes.md`
- `Adjuvants_current_tags.csv`

The 2026-09-28 source is retained under `../history/` and is historical. The current filenames are intentionally stable so Git can track successive promoted revisions.

The edit register, static verification and remaining commissioning gates are in `../docs/IMPLEMENTATION_PROGRESS_2026-09-29.md`. The L5X `ExportDate` remains the original export metadata and does not timestamp the engineering edits.

## Promotion workflow

When a new controller export becomes the working authority:

1. Preserve the dated source/export under `../history/<dated snapshot>/`.
2. Scrub/extract it using the established process.
3. Replace the corresponding stable files in this directory.
4. Update this file with the promoted source date/name.
5. Review `git diff`.
6. Update project documentation if architecture or accepted decisions changed.
7. Commit the promoted source as one coherent revision.

Do not copy several competing dated exports into `current/`.
