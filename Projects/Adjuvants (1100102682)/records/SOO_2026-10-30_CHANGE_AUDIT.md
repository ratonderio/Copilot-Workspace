# November 3 change and reference audit

Baseline: `8f428bcc1f797e6c107a523fab1d8cb5e056f0f6`. Working source SHA-256 (exact bytes): `115625b6c22b8daa4f57754a1954106bc62f1b2e2c2028ad248e6a54ed2bf6de`.

Parsed comparison: 324 added/changed/deleted program rungs; 261 added, 63 modified, 0 deleted. Definitions: 1 task, 3 programs, 100 routines, 2279 total rungs (including AOIs).

Complete parsed read/write references for the 138 tag roots touched by those rungs: [SOO_2026-10-30_changed_tag_references.csv](../reference/derived/SOO_2026-10-30_changed_tag_references.csv) (12395 rows). Includes indirect indexed paths, aggregate COP/CPS accesses, SIM/Mapping and device readers/writers. External HMI accesses are not discoverable from ladder; use the HMI contract. AOI parameter effects carry the parser certainty/extent fields. Module-defined tags and S:FS are not declared in the export tag CSV.

## Changed logic locations

| Program / routine | Rungs |
|---|---|
| Devices/X01ALK03 | 10–11 |
| Devices/X01ALK04 | 8, 11 |
| Devices/X01BFV01 | 4 |
| Devices/X01BFV03 | 4 |
| Devices/X01BLP01 | 4 |
| Devices/X01FAN01 | 4 |
| Devices/X01VLV01 | 4 |
| Devices/X01VLV02 | 4 |
| Devices/X01VLV03 | 4 |
| Devices/X01VLV05 | 4 |
| Devices/X01VLV11 | 4 |
| Devices/X01VLV12 | 4 |
| Devices/X02VLV01 | 4 |
| Devices/X02VLV02 | 4 |
| MainProgram/BGD_OPERATION | 0–4 |
| MainProgram/BLENDER_XFR | 4, 50, 53, 59, 63–65, 69, 71, 73, 75, 85–86, 103, 121, 126, 128, 130–131 |
| MainProgram/DUAL_BGD_OPERATION | 0–4 |
| MainProgram/DUAL_DISPATCH | 0–30 |
| MainProgram/DUAL_LANE | 0–145 |
| MainProgram/DUAL_LAST_BAG | 0–42 |
| MainProgram/DUAL_MODE_CONTROL | 0–10 |
| MainProgram/DUAL_PRE | 0–13 |
| MainProgram/LAST_BAG | 28, 31–32 |
| MainProgram/MainRoutine | 0–1, 3 |
| MainProgram/SIM_HMI_SESSION | 6 |
| MainProgram/SPG_CIP | 1–2, 4, 6, 10, 17–18, 24, 39–40, 42, 44, 46–47, 53, 58, 65–66 |
| MainProgram/UTILITY | 7, 10, 21, 39, 48–51 |
| Mapping/SIM_TEST_ASSERT | 4 |

## Datatypes, tags and physical boundaries

- Datatype additions: SPG_DUAL_CONTROL.
- Existing Datatype definitions modified: none.
- AOI additions: none.
- Existing AOI definitions modified: none.
- Tag additions: BGD_END_PB, BGD_END_REQUESTED, BGD_TRANSFER_PB, BGD_TRANSFER_PENDING, CIP_ALK03_SPEED_SP, CIP_ALK04_SPEED_SP, CIP_DRY_STOP_REQUESTED, CIP_LINE_DRY_RELEASED, CIP_WET_HOSE_CONFIRMED, CIP_WET_HOSE_CONFIRMED_CONFIG, CIP_WET_HOSE_CONFIRM_PB, CIP_WET_HOSE_SELECTION, CIP_WET_STOP_REQUESTED, DUAL_ACTIVE, DUAL_BGD_SELECTED, DUAL_CAMPAIGN, DUAL_COMMAND, DUAL_CONTROL, DUAL_EXIT_PB, DUAL_HISTORY_WORK, DUAL_INDEX, DUAL_LAST_BAG, DUAL_NEXT, DUAL_OWNER, DUAL_SETUP_PB, DUAL_SETUP_REJECTED.

Dual campaign types reuse the existing interfaces. SPG_DUAL_CONTROL is additive; no existing member was removed or renamed. Arrays contain independent 100-record histories: Studio memory/scan checks and an offline structural-change/download plan are required.

Intentional logical multi-writers: BLENDER_XFR status/refill/route interface and SPG_BLP_XFR.Enabled/Paused have mutually exclusive single/paired mode owners, plus exit reset. DUAL_DISPATCH clears its interface before setting selected-owner bits. DUAL_LANE is one indexed writer called for index 0 then 1. DUAL_MODE_CONTROL initializes state/transition/context fields only at accepted setup; DUAL_PRE fixes routing and weights, and locks material until both end. Physical output commands retain their existing Devices owners; output mapping retains SIM isolation.

No new timer or timer-array index is allocated. Existing per-circuit timers and per-campaign timer members are reused independently. MainTask order remains MainProgram → Devices → Mapping. No safety task, AOI definition, physical module configuration or personnel-protection logic was edited.
