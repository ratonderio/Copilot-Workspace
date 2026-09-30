# Combined offline change package — history 100 and bypass data

**Status (updated 2026-09-30): APPLIED to the working L5X.** History is 100 records and the bypass UDT, `BYPASS` tag and sequence are in place; `BYPASS_DESIGN_2026-09-30.md` section 10 lists where the as-built data differs from the minimum contract below (extra UDT members). The download is still a Studio-side structural change: existing 30 history records are not migrated. Historical text follows.

**Original status:** Prepared; not applied to the current L5X. Stage this as one Studio 5000 offline datatype/tag change with the future bypass sequence, then validate before download. The current export still has 30 history records and no active bypass mode. The new `BBU2_Bag_Empty`, dry-CIP confirmation and Abort purge status controller tags in the current engineering candidate also require coordinated deployment.

## 1. History expansion: exact source changes

The reference search covered the L5X UDT, decorated tag data, neutral-text rungs, current datatype/table exports and HMI-facing index tags. No other production history-array index writer was found.

| Source | Current | Required offline edit |
|---|---|---|
| `SPG_BLENDER_XFR.CAMPAIGN_HISTORY` UDT member | `SPG_DATA_HIST` dimension 30; description “last 30 campaigns” | Dimension 100; description “last 100 campaigns”. This changes the interface and needs a Studio structural download and external/HMI cross-reference. |
| `BLENDER_XFR` tag decorated data | `<ArrayMember Name="CAMPAIGN_HISTORY" ... Dimensions="30">` with elements 0–29 | Generate/import valid elements 0–99 with the same `SPG_DATA_HIST` structure and zero/default values for new elements. Do not change XML dimension alone while leaving only 30 decorated elements. |
| `BLENDER_XFR` r134 | `CAMPAIGN_INDEX >29` resets to 0 | Reset when `>99` (and when `<0`). |
| `BLENDER_XFR` r135 | Previous record at index 0 reads `[29]` | Read `[99]`; keep `CAMPAIGN_INDEX-1` for 1–99 and the existing one-copy/commit guard. |
| `BLENDER_XFR` r136 | Wrap at `>=30` | Wrap at `>=100`. |
| `CAMPAIGN_HIST_VIEW_INDX` controller tag | SINT; valid deployed values 0–29 | Keep SINT (0–99 fits), but update HMI metadata and clamp it before `UTILITY` r34. Change datatype only if an actual HMI client requires it. |
| `UTILITY` r32–34 | HMI back/forward wraps 0↔29; direct CPS uses view index | Wrap 0↔99; clamp an externally written view index into 0–99 **before** r34 CPS. Keep one reader/copy path. |
| `CAMPAIGN_HIST_VIEW_CURRENT` / `BLENDER_XFR_HISTORY_WORK` | One `SPG_DATA_HIST` record each | Preserve datatype and field order. `COMPLETED_SUCCESSFULLY` and `ABORT_REASON` already distinguish failed campaigns. |
| HMI and SIM | History browser assumes 0–29; `SIM_TEST.History_Index_Start/Delta` capture index | Browse 0–99 after PLC/HMI migration. The autonomous suite uses index delta, so wrap-around expectations need a 99→0 case. The obsolete `UTILITY` r28–29 test writes to `[0..29].CAMPAIGN_MATERIAL.LEN` were removed from the current candidate and must not be extended to 100. |

Migration must preserve the existing 30 records if the customer wants them retained. Studio's downloaded initial values may replace controller contents; export the existing records before download and define a restore/migration procedure. Verify last-record lookup and view navigation across 29→30 and 99→0, including index −1/100 rejection, and one successful/aborted commit each.

## 2. Minimum bypass data contract

Create one `SPG_BYPASS_CONTROL` UDT and controller tag `BYPASS` in the **same offline revision** as history expansion. The following members are the minimum planned interface; no active bypass instructions should be enabled until the accompanying sequence and HMI are reviewed together.

| Member / datatype | Direction and meaning |
|---|---|
| `Mode_Selected` / BOOL | HMI selects bypass while all operations idle. Selection alone never commands equipment. |
| `Source_Hopper` / SINT | HMI selection: 1 BBU01/SCH01 or 2 BBU02/SCH02. BGD is outside this bypass scope. |
| `Destination` / SINT | HMI selection: 1 BDR01 or 2 BDR02. Required hose prompt derives from this and source hopper. |
| `Route_Config`, `Confirmed_Route_Config` / SINT; `Hose_Confirm_PB`, `Hose_Confirmed` / BOOL | Complete 1/2/4/5 route code and operator confirmation in current no-switch installation; every source/destination change invalidates it. Future physical proof can use the same route-permissive boundary. |
| `Start_PB`, `End_PB`, `Pause_PB`, `Resume_PB`, `Abort_PB` / BOOL | Momentary HMI requests. End means feed off → hopper/line clear → purge → idle. Pause stops blower and feed; Abort follows fault-aware purge/termination. |
| `Phase`, `Wait_Reason`, `Fault_Reason` / DINT | One explicit bypass state and diagnostic reason; no second SPG blower owner. State numbers must be frozen with the ladder implementation. |
| `Active`, `Complete`, `Paused`, `End_Pending`, `Abort_Pending` / BOOL | Read-only latched/derived operation status. Complete is an event/status, not a normal counted-campaign history commit. |
| `Downstream_Air_Established`, `Feed_Permission`, `High_Level_Feed_Hold` / BOOL | Read-only interlocks. BBU feed can start only after SPG route/valve/blower/airflow proof. Hopper high stops feed without stopping downstream convey. Restart needs an approved low threshold/hysteresis. |
| `Line_Clear`, `Purge_Active`, `Purge_Complete` / BOOL | Read-only End/Abort progress. Line clear must use approved hopper residual/transfer timeout and physical feedback; never force purge through a failed interlock. |
| `Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP` / REAL | Adjustable commissioned thresholds in weight/time units. Numeric defaults are **open** until process engineering approves the material-specific residual and level hysteresis. Invalid/unset values block Start/End progression rather than silently assuming zero. |

An exclusive `OPERATION_MODE` / DINT owner is proposed: 0 idle, 1 counted campaign, 2 bypass, 3 wet CIP, 4 dry CIP. It is PLC-owned and read-only to HMI. A mode may acquire equipment only when the other three are idle/disabled and vessel manual paths are closed. Normal campaign Start must reject bypass active/selected Start; wet/dry CIP Start must reject bypass; bypass Start must reject `BLENDER_XFR.ENABLED`, active SPG normal convey, either CIP enabled/active, and manual vessel operations. The selected mode retains ownership through purge and fault handling; no mode may seize SPG mid-cycle.

`SPG_BLP_XFR` remains the sole physical convey/blower state machine. Bypass adds a mode-qualified request and hopper/destination owner input to its current route/valve/airflow sequence. It must not add parallel `X01BLP01_M.MO`, route-valve or transfer-airlock writers. Normal `BLENDER_XFR` scheduler and pre/post weighed accounting stay untouched in mode 1. In mode 2 only, selected BBU feed and same-hopper convey may run together after `Downstream_Air_Established`; hopper high holds feed while downstream air continues, and End blocks restart before line-clear and purge. No bypass event writes `BBU_BAGS_COMPLETED`, `SCH##_CONVEY_COUNT`, `CAMPAIGN_WEIGHT`, normal subtotals or `CAMPAIGN_HISTORY`.

## 3. Bypass HMI contract and stop boundary

The future screen writes only the BOOL/SINT/REAL input members above and displays all status/reason members, selected route, actual SPG state, hopper level/weight, blower/airflow and high-level hold. Start and End require confirmation dialogs showing source, hopper, destination and hose route. End text: “Stop upstream feed, clear the selected hopper/material path, purge, then stop.” Abort text must say if material may remain after a blocked purge. The PLC owns readiness and rejects conflicting commands. The current Weintek design is being revised separately; no visual screen work is part of this package.

The implementation stop boundary is **before** same-hopper simultaneous feed/convey. Do not activate `Feed_Permission` or reuse the normal campaign `SCH##_REFILL_REQUIRED` rungs until the approved residual threshold, pressure/airflow proof, high-level restart hysteresis, fail-state policy and offline UDT/HMI migration are validated.
