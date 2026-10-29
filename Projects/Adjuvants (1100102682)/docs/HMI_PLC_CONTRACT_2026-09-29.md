# Adjuvants PLC/HMI tag contract — 2026-09-29

This contract uses Logix tags in the edited current export. The Weintek project is not available here; the HMI builder must bind these exact tags and use momentary commands. The screenshots supplied by the engineer show the intended equipment, sources, destination choice, bag indications and campaign controls, but do not establish actual tag bindings. PLC permissives remain authoritative even if an HMI button is shown enabled.

## Normal campaign setup and route

| PLC tag / datatype | HMI control and display | Enable/permissive and operator text |
|---|---|---|
| `BLENDER_XFR.BLENDER_CONFIG` / SINT | Select destination: 1 BDR01 (Blender 7), 2 BDR02 (Blender 8); show selected destination. | Edit only while `BLENDER_XFR.STATES.0` and not `BLENDER_XFR.ENABLED`. “Select the receiving blender.” |
| `BLENDER_XFR.SCH01_SELECTED`, `.SCH02_SELECTED`, `.BAG_DUMP_SELECTED` / BOOL | Select SCH01, SCH02, or both; optional BGD source for SCH02. Show fixed BBU01→SCH01 and BBU02/BGD01→SCH02. | At least one hopper; BGD requires SCH02. Lock during a campaign. “Select the scale hopper(s) and source.” |
| `BLENDER_XFR.BBU_BAGS_REQUESTED`, `.BGD_LOADS_REQUESTED` / DINT; `.CAMPAIGN_MATERIAL` / STRING_24 | Enter source budget and material; show requested/completed. | BBU budget >0 when a BBU source is used, BGD loads >0 when BGD selected. The BBU count is shared across selected BBUs. |
| `BLENDER_XFR.CONVEY_CONFIG` / SINT, read only | Show 1 SCH01→BDR01; 2 SCH02→BDR01; 3 both→BDR01; 4 SCH01→BDR02; 5 SCH02→BDR02; 6 both→BDR02. Show each required physical hose connection, not only the destination. | 0 means no valid route selection. “Connect SCH01 to BDR01” etc.; for 3/6 show both required connections. |
| `BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB` / BOOL, momentary write; `.HOSE_LINEUP_CONFIRMED` / BOOL and `.HOSE_LINEUP_CONFIRMED_CONFIG` / DINT, read only | Confirm hose lineup; show “Confirmed for configuration N” or “Hose lineup confirmation required.” | Enable only with `HOSE_SWITCHES_INSTALLED=0`, `STATES.0`, one valid `CONVEY_CONFIG` 1–6 and a visible route prompt. Dialog: “I have connected every displayed hose to the selected destination. Confirm this lineup?” PLC stores full route code; any changed destination/hopper set invalidates confirmation. Do not use an HMI maintained bit. |
| `BLENDER_XFR.CONFIG_VALID`, `.SCH01_CONNECTED`, `.SCH02_CONNECTED` / BOOL, read only | Show Start ready and per-selected-hopper route status. | When switches are absent, connected status is operator confirmation, **not** physical proof. “Start blocked: confirm current hose lineup” when invalid. |
| `SPG_BLP_XFR.Start_PB` / BOOL, momentary write | Start counted campaign. | Enable with `CONFIG_VALID`, BLENDER idle and no wet/dry CIP. Confirmation dialog: “Start counted campaign for [material], [route], [requested bags/loads]?” |

With `HOSE_SWITCHES_INSTALLED=1`, the PLC uses installed route `.MI` proof instead of the HMI confirmation path. The HMI should label the displayed proof basis (“operator confirmed” or “physical switch proved”). The installed-switch setting is an engineering configuration, not an operator toggle.

## BBU physical-bag interaction

| PLC tag / datatype | HMI control and display | Enable/permissive and operator text |
|---|---|---|
| `BLENDER_XFR.BBU01_BAG_LOADED_PB`, `.BBU02_BAG_LOADED_PB` / BOOL, momentary write | Separate BAG LOADED buttons for BBU01 and BBU02; show each `.BBU##_BAG_ACTIVE`, `.BBU##_BAG_CHANGE_REQUIRED`, and shared `.BBU_BAGS_UNASSIGNED`. | No-switch mode only. Enable after campaign Start when that hopper is selected, no active bag, and unassigned budget >0. “BBU01 bag loaded and ready to feed.” Pressing reserves exactly one authorized bag. If a change is required, press after replacing the empty bag. |
| `BBU1_Bag_Empty`, `BBU2_Bag_Empty` / controller BOOL, momentary write | Separate BAG EMPTY buttons; show active bag and material-seen status for each BBU. | No-switch mode only. Enable only when corresponding `.BBU##_BAG_ACTIVE` and `.BBU##_MATERIAL_SEEN` are true. Dialog: “Confirm the physical BBU## bag is empty. This counts one bag and stops its feed.” PLC self-clears the PB and increments `BBU_BAGS_COMPLETED` once. |
| `BLENDER_XFR.BBU01_NO_FLOW`, `.BBU02_NO_FLOW` / BOOL; `X01SCH01_LS_LSH.MI`, `X01SCH02_LS_LSH.MI` / BOOL | Show “BBU## no flow — refill stopped” and hopper-high separately. | Hopper high can stop refill and mark transfer ready; it never means the physical bag is empty. Stall does not count a bag. For zero material evidence, operator must correct the condition or Abort. |
| `BLENDER_XFR.BBU_BAGS_REQUESTED`, `.BBU_BAGS_COMPLETED`, `.BBU_BAGS_UNASSIGNED` / DINT | Show physical bags requested/completed/unassigned and per-BBU active status. | A single physical bag may supply several hopper fills/conveys. Never label `SCH##_CONVEY_COUNT` as bag count. |

`BBU_SWITCHES_INSTALLED` / BOOL is an engineering configuration and remains 0 for this installation. No door or bag-empty `.MI` may be presented as an installed proof. `BBU2_Bag_Empty` is a new controller tag and requires PLC/HMI deployment together.

## Operation, status and history

| PLC tag / datatype | HMI control and display | Enable/permissive and operator text |
|---|---|---|
| `SPG_BLP_XFR.Pause_PB`, `.Resume_PB`, `.Abort_PB`, `.Accept_PB` / BOOL, momentary write | Pause, Resume, Abort, Accept Abort. Show `BLENDER_XFR.CAMPAIGN_PAUSED`, `.ABORT_PENDING`, `.ABORT_REASON`, `ABORT_PURGE_COMPLETE`, `.CONVEY_RECOVERY_REQUIRED`. | Pause: “Stop feed and blower; retain this campaign.” Resume only when `CONFIG_VALID` and fault clear: “Recheck route, valves and airflow before feeding.” Abort dialog: “Stop feed and end this campaign after a permitted line purge?” Accept records reason 1 and ends only after purge completion or fault stop. Resume cannot cancel a pending Abort. |
| `BLENDER_XFR.HMI_STATE`, `.WAIT_REASON`, `.ACTIVE_CONVEY_HOPPER`, `.NEXT_HOPPER`; `SPG_BLP_XFR.STATE_WORD` / DINT/SINT | Plain-language state, active/next hopper, and wait/fault reason. | Distinguish “waiting for expected hopper,” “route confirmation required,” “paused,” “abort purge in progress,” and “purge blocked: material may remain.” Numeric codes are diagnostic support, not the operator message. |
| `BLENDER_XFR.SCH01_WEIGHT`, `.SCH02_WEIGHT`, `.SCH01_PRECONVEY_WT`, `.SCH02_PRECONVEY_WT`, `.SCH01_POSTCONVEY_WT`, `.SCH02_POSTCONVEY_WT`, `.CAMPAIGN_WEIGHT` / REAL | Show live hopper weights, completed delivered deltas/subtotals and current campaign weight. | Display partial in-process mass separately from committed delivered weight. Pause/Resume must not present a second bag or convey count for the same physical material. |
| `BLENDER_XFR.CAMPAIGN_INDEX` / DINT; `CAMPAIGN_HIST_VIEW_INDX` / SINT; `CAMPAIGN_HIST_INC`, `CAMPAIGN_HIST_DEC` / BOOL | History record browsing and completion/abort status. | Current export has indices 0–29; the combined offline package targets 0–99 and a larger-capacity view index. Never read outside the deployed array bounds. Display `COMPLETED_SUCCESSFULLY=0` and `ABORT_REASON` for aborted campaigns. |

## Dry-CIP no-switch route confirmation

| PLC tag / datatype | HMI control and display | Enable/permissive and operator text |
|---|---|---|
| `CIP_DRY.SCH01_Include`, `.SCH02_Include`, `.BDR01_Line_Include`, `.BDR02_Line_Include`, `.All_Circuits_Select` / BOOL | Select dry-CIP circuits; show selected circuits and required hoses. BDR01 line requires SCH01→BDR01, BDR02 line requires SCH02→BDR02, All Circuits requires both. | Edit only while dry CIP is idle and disabled. The scale-hopper-only circuits have no destination hose requirement in the present CIP routine. |
| `CIP_DRY_HOSE_CONFIRM_PB` / BOOL, momentary; `CIP_DRY_HOSE_CONFIRMED` / BOOL; `CIP_DRY_HOSE_SELECTION`, `CIP_DRY_HOSE_CONFIRMED_CONFIG` / DINT | Confirm all displayed dry-CIP hose paths; show current vs confirmed selection. | Enable only while CIP idle, BLENDER idle, and a blender-line or All Circuits path is selected. Dialog: “Confirm all displayed dry-CIP hose connections before starting airflow.” Any circuit-selection change invalidates immediately in the hose-status rungs. Confirmation expires at CIP reset/completion. |
| `CIP_DRY.Available`, `.CIRCUIT_VALVES_OK`, `.Fault_Code` / BOOL/DINT | Show ready, valve-proof status and fault text. | Start only when selected physical path/weight/vessel conditions are valid. No-switch hose confirmation is operator acknowledgment, not proof. |

## Engineering SIM page

| PLC tag / datatype | HMI control and display | Enable/permissive and operator text |
|---|---|---|
| `SIM_ENABLED` / BOOL; `SIM_TEST.Engineer_Permit` / BOOL | Engineering-only SIM enable and permit; prominent persistent “SIM ACTIVE — physical outputs isolated.” | Enable only on an isolated, authorized controller. First scan clears SIM enable and its export initial value is 0. Turning it on changes field input mapping and suppresses physical outputs. |
| `SIM_LOAD_BASELINE_PB` / BOOL; `SIM_BASELINE_LOAD_OK` / BOOL | Optional load of documented baseline setpoints while all sequences idle. | Baseline loader writes many test values; show confirmation dialog listing that effect. Do not use during a campaign. |
| `SIM_HMI_PREP_PB`, `SIM_HMI_END_PB` / BOOL; `SIM_HMI_PREP_OK`, `SIM_HMI_IDLE_OK`, `SIM_HMI_ACTIVE`, `SIM_PLANT.Active` / BOOL | Start/end HMI SIM session; show session readiness and live status. | Start requires SIM, Engineer Permit, idle sequences, valid plant parameters and autonomous suite off. Start clears simulated weights/masses/faults and defaults bag masses to 200. End requires idle; both PBs self-clear. The suite enable is **not** required for HMI-driven plant response. |
| `X01SCH01_LDC01.WT.SIM.Value`, `X01SCH02_LDC01.WT.SIM.Value` / REAL; `SIM_ACTIVE_CASE.BBU01_Bag_Mass`, `.BBU02_Bag_Mass`, `.BGD_Load_Mass` / REAL | Initial hopper weights and per-bag/load mass. | Set after preparing session and before campaign/Bag Loaded as applicable. HMI BAG LOADED/EMPTY remain real operator-sequence actions; plant mass/feedback responds to commands. |
| `SIM_PLANT.Heartbeat_ms` / DINT; `.Fill_Rate_Per_s`, `.Convey_Rate_Per_s`, `.Hopper_Capacity`, `.Hopper_High_SP` / REAL | Process speed/rates/capacity controls and values. | Keep positive/physically coherent values. Session readiness enforces heartbeat, capacity, high and rates. |
| `SIM_PLANT.Forced_Faults` / DINT bitmask | Engineering fault-injection switches with named status. | Inject only modeled field/process failures (valve proof, blower/fan, dust, pressure, no weight change). Reset on session prep/end. Do not write BLENDER/SPG states, `NEXT_HOPPER`, campaign complete or purge complete from HMI. |
| `SIM_HMI_LOAD_BGD_PB` / BOOL | Place one simulated BGD load. | Enable only in active HMI SIM with BGD campaign load requested and no active/present BGD load. |

The autonomous `SIM_TEST_*` runner/driver remains an engineering regression tool. Its case/phase commands are not required for manual HMI SIM and should not be placed on the normal operator screen.

## Bypass screen contract (defined, DORMANT: do not build or bind until the customer approves bypass)

Structure: controller tag `BYPASS` of type `SPG_BYPASS_CONTROL`. Bind only the members below for input; everything else is PLC-owned and read-only on the HMI. Full member descriptions are in `Adjuvants_current_datatypes.md`.

| Direction | Members |
|---|---|
| HMI writes | `Mode_Selected`, `Source_Hopper` (1 or 2), `Destination` (1 or 2), `Line_Clear_Weight_SP`, `High_Resume_Weight_SP`, `Line_Clear_Timeout_SP` |
| HMI momentary (PLC consumes/clears) | `Hose_Confirm_PB`, `Start_PB`, `End_PB`, `Pause_PB`, `Resume_PB`, `Abort_PB` |
| HMI reads | `Mode_Granted`, `Route_Config`, `Hose_Confirmed`, `Route_Valid`, `Setpoints_Valid`, `Ready`, `Active`, `Phase`, `Paused`, `End_Pending`, `Abort_Pending`, `Recovery_Required`, `Complete`, `Purge_Complete`, `Downstream_Air_Established`, `Feed_Cmd`, `High_Level_Feed_Hold`, `Line_Clear`, `Hold_Count`, `Wait_Reason`, `Fault_Reason` |

`Phase`: 0 idle, 1 establish downstream, 2 run, 3 end/clear, 4 purge, 6 paused, 7 recovery required, 8 abort purge.

`Wait_Reason`: 0 none, 1 mode not granted (system busy), 2 setpoints invalid, 3 route not confirmed, 4 system fault or alarm (start permissive missing), 5 establishing downstream, 6 feeding, 7 feed held (hopper high), 8 feed waiting (downstream air or dust), 9 End clearing hopper, 10 End purge, 11 paused, 12 recovery required, 13 abort purge, 14 complete, 15 ready.

`Fault_Reason`: 0 none, 1 SPG fault, 2 Stop or reset, 3 line-clear timeout, 4 abort with no valid route.

Rules for the screen:

- While `Mode_Granted` is set, `BLENDER_XFR.CONVEY_CONFIG` and `BDR01/BDR02_SELECTED` show the bypass route (even at idle), and campaign Start and CIP Start are rejected with no message on those screens. Show `OPERATION_MODE` as a banner on every operating screen.
- Mode selection alone commands nothing; show "Ready" only from `BYPASS.Ready`. Clear `Mode_Selected` when leaving the screen; leaving it on blocks campaigns and CIP while the system is idle.
- Changing source or destination invalidates `Hose_Confirmed`. Lock selections while `Active`.
- The hose confirmation must be for the route shown from `Route_Config` (1 SCH01-BDR01, 2 SCH02-BDR01, 4 SCH01-BDR02, 5 SCH02-BDR02).
- Show the recovery instruction when `Recovery_Required` is set: material may remain in the hopper or line.
- Abort is ignored during purge (`Phase` 4); show that.
- Campaign screens must ignore bypass totals; bypass never writes campaign weight, bag counts, convey counts or history.

Other 2026-09-30 contract changes:

- `OPERATION_MODE` (DINT, display only): 0 idle, 1 campaign, 2 bypass, 3 wet CIP, 4 dry CIP. Do not use it as an interlock.
- `CAMPAIGN_HISTORY` has 100 records; `CAMPAIGN_HIST_VIEW_INDX` valid range is 0 to 99 (out of range resets to 0). Existing 30 records are not migrated.
- `SIM_HMI_BYPASS_BAG_PB` (BOOL, momentary): places a new simulated source bag for the running bypass. SIM page only.
- Wet CIP relies on the campaign or dry-CIP hose confirmation (finding W1); do not present a wet-CIP-specific confirmation that the PLC does not have.
