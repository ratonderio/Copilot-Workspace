# Current PLC Source

## 2026-11-03 update

The engineer supplied the October 30 SOO and requested Last Bag repairs plus the optional dual-campaign and bag-dump redesign. The latest implementation/status record is [SOO October 30 implementation plan](../records/SOO_2026-10-30_IMPLEMENTATION_PLAN.md). It supersedes older claims below where they conflict. The working L5X now includes Last Bag accounting/retention repairs, bag-dump accumulation/Transfer Hopper/End, independent paired campaigns, and the revised sequential wet CIP/DRY schedule. Pinch valves have no position switches (engineer confirmation, November 3): their checks verify commands only. Line drying remains disabled by default until the hopper backflow path is confirmed. The separate manual vessel-cleaning valve set remains an engineering open item; existing commands were preserved. Offline validation does not establish Studio/controller or HMI readiness. See the implementation record for current validation and release requirements.

## Authority

The files in this directory are the authoritative repository **working PLC representation**. They include a 2026-09-29 engineering edit candidate that has not been imported/verified in Studio 5000 or downloaded to the controller. Do not describe these edits as live controller behavior until that validation and deployment occur.

They are not automatically authoritative for intended behavior. Intended behavior is defined by the current project decision and sequence documentation.

## 2026-10-29 revision (baseline for November changes)

Base: Studio 5000 37.00 export `Adjuvants_2026_10_29.L5X` (ExportDate Thu Oct 29 11:37:36 2026, project created Oct 05 2026) supplied by the engineer. Semantic scrub against the previous `current/`: identical ladder except `BLENDER_XFR` r3 (R6 missing, re-applied); tag differences are runtime values only. Then `tools/adjuvants_changes/phase6_ha_sp_start_permissive.py` and `phase7_soo_2026_10_26.py` (bypass removed; SOO 26 Oct 2026 normal campaign and Last Bag), and `tools/regen_adjuvants_exports.py`. Not imported or verified in Studio; a structural download is required. Record: `../records/SOO_2026-10-26_IMPLEMENTATION_PLAN.md`. The previous file content below describes earlier revisions.

## 2026-09-30 baseline release candidate (superseded)

The working L5X now includes the Phase 1 repairs, 100-record history, `BYPASS_XFR` and bypass-aware SIM. It is still a repository working representation: not imported or verified in Studio 5000, not downloaded. SHA-256 and change summary: `../records/BASELINE_RELEASE_CANDIDATE_2026-09-30.md`. Edits were made by scripts in `tools/adjuvants_changes/` through `tools/l5x_patch.py`, then the four companion files were regenerated with `tools/regen_adjuvants_exports.py`.

## Promoted source

Working source: `Adjuvants_current.L5X`, based on the export made 2026-09-29 12:12:17 by Studio 5000 revision 37.00 and surgically edited afterward. Its synchronized companions are:

- `Adjuvants_current_logic.md`
- `Adjuvants_current_index.md`
- `Adjuvants_current_datatypes.md`
- `Adjuvants_current_tags.csv`

The 2026-09-28 source is retained under `../history/` and is historical. The current filenames are intentionally stable so Git can track successive promoted revisions.

The edit register, static verification and remaining commissioning gates are in `../records/IMPLEMENTATION_PROGRESS_2026-09-29.md`. The L5X `ExportDate` remains the original export metadata and does not timestamp the engineering edits.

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

## Current working-source fingerprint (phase 19, starting setpoint values)

Exact-byte SHA-256: `d93489a2cfcb47cfee405eb364b58ccf3a4be95c31e0331167f83cf55f3d4669` (LF-only file, so the normalized hash is identical).

`tools/adjuvants_changes/phase19_commissioning_setpoints.py` (engineer-approved 2026-12-07, review finding F1) wrote the HMI guide section 3.6 "proposed ship default" values into 18 stored REAL values (both Decorated and L5K data, cross-checked): both Empty Hopper Weights 5 lb, `BLENDER_XFR` stability/residual/delivery/BBU/BGD setpoints, `X01ALK03_VFD.CMD_SPD.HA_SP` 30 Hz and the four `LAST_BAG` settings. No logic change. Companions regenerated. Still not imported/verified/downloaded. Open blocker: `X01BLP01_PT.SCP` scaling (review F8).

## Working-source fingerprint (phase 18, paired turn skip and history source, superseded by phase 19)

Exact-byte SHA-256: `42e83f366da4e13561aef2319e68b2fd5c9fb9911305fb0e1485ebd86fd34414` (LF-only file, so the normalized hash is identical).

`tools/adjuvants_changes/phase18_turn_skip_history_source.py` (engineer-approved 2026-12-07, review findings F4 and F7): `MainProgram/DUAL_DISPATCH` r0/r2 now skip the turn of a lane that is not `ENABLED` (never started, cancelled or ended) instead of only an Ended lane; added controller DINT `CAMPAIGN_HIST_VIEW_SOURCE` and branched `MainProgram/UTILITY` r34 to copy single, lane 1 or lane 2 history into `CAMPAIGN_HIST_VIEW_CURRENT`; removed a duplicate `<Description>` on `DUAL_HISTORY_INDEX` left by phases 15/16 (Studio allows one). Companions regenerated with `tools/regen_adjuvants_exports.py`. Still not imported/verified/downloaded.

## Working-source fingerprint (phase 17, HMI line visibility, superseded by phase 18)

Exact-byte SHA-256: `d6fdb999c272aa74e2d8c2da5c6f74ab4418de6d8cfc641d9f3588cf4dcdffbf` (LF-only file, so the normalized hash is identical).

`tools/adjuvants_changes/phase17_line_visibility.py` restored the four HMI route-line visibility controller `BOOL` tags (`X01SCH01_X01BDR01_VISIBILITY`, `X01SCH02_X01BDR01_VISIBILITY`, `X01SCH01_X01BDR02_VISIBILITY`, `X01SCH02_X01BDR02_VISIBILITY`) and added `MainProgram/UTILITY` r52–r55 driving them across Single Mode (`CONVEY_CONFIG` 1–6), Paired Mode (`DUAL_ACTIVE`), Wet/Dry CIP line circuits, and `HOSE_SWITCHES_INSTALLED`. Companions regenerated with `tools/regen_adjuvants_exports.py`. Still not imported/verified/downloaded.

## Working-source fingerprint (phase 16, unrolled dual lanes, superseded by phase 17)

Exact-byte SHA-256: `183d7c324200535fc98718eb011b2f5058fdaba3b1fbe1bcc3f40daa008eb1c3` (LF-only file, so the normalized hash is identical).

`tools/adjuvants_changes/phase16_unroll_dual_lanes.py` unrolled the indexed `DUAL_LANE`, `DUAL_LAST_BAG`, and `DUAL_BGD_OPERATION` routines into concrete per-lane routines (`DUAL_LANE_1`, `DUAL_LAST_BAG_1`, `DUAL_LANE_2`, `DUAL_LAST_BAG_2`, `DUAL_BGD_2`), removed `DUAL_INDEX`, eliminated two-variable array subscripts from `r135`, cleared stale single-mode source PBs on `DUAL_SETUP_PB`, and added a 2-rung PB bridge (`DUAL_PRE` r14–r15) so existing Overview/BBU source buttons also feed Lane 1/Lane 2 in Paired Mode. Companions regenerated with `tools/regen_adjuvants_exports.py`. Still not imported/verified/downloaded. See `../docs/KNOWN_ISSUES.md` V1.

## November 3 working-source fingerprint (phase 15, superseded by phase 16)

Exact-byte SHA-256: `7aa664563a4e7cef242ad344c994f8531be993672e5bb09f01438eb799774bb6` (LF-only file, so the normalized hash is identical).

After the engineer's first Studio verify, `tools/adjuvants_changes/phase15_dual_history_index.py` fixed the two "Invalid array subscript specifier" errors in `DUAL_LANE` r135 (nested subscript replaced by scalar `DUAL_HISTORY_INDEX`, one new controller DINT). Companions regenerated with `tools/regen_adjuvants_exports.py`. Still not imported/verified/downloaded. See `../docs/KNOWN_ISSUES.md` V1.

## November 3 working-source fingerprint (phases 8 to 14, superseded by phase 15)

Exact-byte SHA-256: `115625b6c22b8daa4f57754a1954106bc62f1b2e2c2028ad248e6a54ed2bf6de`. UTF-8 with LF-normalized newlines: `115625b6c22b8daa4f57754a1954106bc62f1b2e2c2028ad248e6a54ed2bf6de`.

Phases 8–14 in tools/adjuvants_changes implement Last Bag repairs, bag-dump operation, paired campaigns, CIP/DRY matrices, independent wet confirmation and validation corrections. Replaying these scripts from baseline `8f428bcc1f797e6c107a523fab1d8cb5e056f0f6` reproduces the complete current L5X after newline normalization. Companions regenerated with tools/scrub_l5x.py. The task, module and AOI definitions remain unchanged. See ../records/SOO_2026-10-30_CHANGE_AUDIT.md and ../tests/SOO_2026-10-30_VALIDATION.md. This source has not been imported/verified/downloaded in Studio or commissioned.
