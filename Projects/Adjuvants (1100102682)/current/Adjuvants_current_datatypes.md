# Data types and AOI signatures


## User-defined types


### SPG_AI
_Analog Input UDT V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| MI | REAL | 0 | Process value |
| SIM | SPG_SIM | 0 | Simulation enable bit |
| Proc_SP | REAL | 0 | Process setpoint (Target value) |
| Proc_DB | REAL | 0 | Process setpoint deadband |
| High_Proc_SP | REAL | 0 | High process setpoint |
| High_TMR_SP | REAL | 0 | High process timer setpoint |
| High_TMR | TIMER | 0 | High process timer |
| Low_Proc_SP | REAL | 0 | Low process setpoint |
| Low_TMR_SP | REAL | 0 | Low process timer setpoint |
| Low_TMR | TIMER | 0 | Low process timer |
| System_Number | DINT | 0 | System number for alm and HOA |
| HIHIALM | SPG_ALARM | 0 | High high alarm |
| HIHIALM_Rst | SPG_ALM_RST | 0 | High high alarm reset control |
| HIALM | SPG_ALARM | 0 | High alarm |
| HIALM_Rst | SPG_ALM_RST | 0 | High alarm reset control |
| LOALM | SPG_ALARM | 0 | Low alarm |
| LOALM_Rst | SPG_ALM_RST | 0 | Low alarm reset control |
| LOLOALM | SPG_ALARM | 0 | Low low alarm |
| LOLOALM_Rst | SPG_ALM_RST | 0 | Low low alarm reset control |
| DEVICEALM | SPG_ALARM | 0 | Device alarm |
| DEVALM_Rst | SPG_ALM_RST | 0 | Device alarm reset control |
| SCP | SPG_SCP | 0 | Scale with Parameters |

### SPG_ALARM
_Alarm UDT
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| A | BIT | 0 | Alarm |
| Reset_Ack | BIT | 0 | Alarm Reset/Ack |
| Show_Alarm | BIT | 0 | Show alarm banner |
| Extra_Bit | BIT | 0 | Extra bit |
| SP | REAL | 0 | Setpoint |
| ATMR_SP | REAL | 0 | Alarm Time Setpoint (From HMI) |
| ATMR | TIMER | 0 | Alarm Timer |

### SPG_ALARM_HOA_RESET_ACK
_Structure for Alarm and HOA
Indication and Reset
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Alarm_Array | DINT | 1000 | Alarm Array: If an alarm is active, the alarm logic increments the corresponding index value by 1
ALARM_ARRAY[10] = SYSTEM #10 ALARM COUNTER |
| Ack_Array | DINT | 1000 | Alarm Acknowledged Array: If an alarm is acknowledged, the alarm logic increments the corresponding index value by 1
ALARM__ACK_ARRAY[10] = SYSTEM #10 ALARM ACKNOWLEDGE COUNTER |
| Reset | SPG_BOOL_ARRAY | 0 | BOOL array latched by HMI to reset corresponding alarms.
RESET_ARRAY[10] = SYSTEM #10 ALARM RESET |
| Reset_Ack | SPG_BOOL_ARRAY | 0 | BOOL array latched by HMI to ACKNOWLEDGE corresponding alarms. ACK_ARRAY[10] = SYSTEM #10 ALARM RESET |
| Show_Alarm_Banners | SPG_BOOL_ARRAY | 0 | BOOL array energized to display all the devices on the screen who's alarm is indicated and reset |
| Total_Alarm_Count | DINT | 0 | Global Alarm Count |
| Temp_Alarm_Count | DINT | 0 | Temp Global Alarm Count
Used to determine when an alarm horn should sound |
| HOA_Array | DINT | 1000 |  |
| All2Auto | SPG_BOOL_ARRAY | 0 | BOOL array energized to set all devices on a screen to Auto |
| All2Off | SPG_BOOL_ARRAY | 0 | BOOL array energized to set all devices on a screen to Off |
| Show_HOA_Controls | SPG_BOOL_ARRAY | 0 | BOOL array energized to display all the devices on a screen who's HOA control is indicated and set |
| Null_Array | SPG_BOOL_ARRAY | 0 | Null Array Used to Clear Alarm Bit Arrays |
| Null_DINT | DINT | 0 |  |
| Finder_TMR | TIMER | 0 | Finder Timer |
| Alm_Finder_Index | DINT | 0 | Alarm Finder Index |
| Alm_Finder_ArraySize | DINT | 0 | Alarm Finder Array Size |
| Alm_Finder_Array | SPG_FINDER | 50 | Alarm Finder Array |
| Alm_Finder_Remaining | DINT | 0 | Alarm Finder Unfilled Elements |
| HOA_Finder_Index | DINT | 0 | HOA Finder Index |
| HOA_Finder_ArraySize | DINT | 0 | HOA Finder Array Size |
| HOA_Finder_Array | SPG_FINDER | 50 | HOA Finder Array |
| HOA_Finder_Remaining | DINT | 0 | HOA Finder Unfilled Elements |

### SPG_AO
_SPG Analog Out
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| MO | REAL | 0 | Analog mapped output |
| HA_SP | REAL | 0 | Auto setpoint |
| HH_SP | REAL | 0 | Hand setpoint |
| HOA_Rst | SPG_HOA_RST | 0 | HOA reset control |
| AR | BIT | 0 | Auto run |
| Interlock | BIT | 0 | Interlock Ok |
| HOA | SPG_HOA | 0 | HOA |
| System_Number | DINT | 0 | System number |
| SCP | SPG_SCP | 0 | Scale with Parameters |

### SPG_AREA_BEACON
_SPG Area Beacon
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Alarm_Horn | BIT | 0 | Sound the Alarm Horn |
| Alarm_Horn_Found | BIT | 0 | Sound alarm horn found bit |
| Alarm_Silence_PB | BIT | 0 | Alarm Silence
Push Button |
| Alarm_Silence_Latch | BIT | 0 | Alarm Silence Push Button
Latched Bit |
| Alarm_Silence_Scan_Index_0 | BIT | 0 | Alarm silence the
beacon or horn for an area
The Scan Index has been set to 0 |
| DI_Alarm_Mask | BOOL | 512 | Digital Alarm Mask |
| AI_Alarm_Mask | BOOL | 512 | Analog Alarm Mask |
| Alarm_DI_Horn_Silenced | BOOL | 512 | Alarm Horn or Beacon
Silenced For DI
Memory Bit Array |
| Alarm_AI_Horn_Silenced | BOOL | 512 | Alarm Horn or Beacon
Silenced For AI
Memory Bit Array |

### SPG_BBU_SIM

| Member | Type | Dim | Description |
|---|---|---|---|
| FILLS_PER_BAG_SP | DINT | 0 |  |
| FILL_COUNT | DINT | 0 |  |
| REFILL_DONE_OS | BIT | 0 |  |
| NEW_BAG_PB | BIT | 0 |  |
| AUTO_CHANGE_ENABLE | BIT | 0 |  |

### SPG_BLENDER_XFR

| Member | Type | Dim | Description |
|---|---|---|---|
| ENABLED | BIT | 0 | BLENDER TRANSFER IS ENABLED AND SEQUENCE IS ACTIVE |
| STATES | DINT | 0 |  |
| HMI_STATE | DINT | 0 |  |
| TRANS | DINT | 0 |  |
| CUST_INTERLOCK | BIT | 0 | CUSTOMER - BLENDER READY FOR TRANSFER |
| CAMPAIGN_WEIGHT | REAL | 0 | TOTALIZED WEIGHT FOR SCH01 & SCH02 DURING CURRENT CAMPAIGN |
| CAMPAIGN_MATERIAL | STRING_24 | 0 | CURRENT MATERIAL FOR CAMPAIGN HISTORY |
| CAMPAIGN_NUMBER | INT | 0 | CURRENT CAMPAIGN NUMBER |
| CAMPAIGN_HISTORY | SPG_DATA_HIST | 100 | HISTORY OF THE LAST 100 CAMPAIGNS |
| CAMPAIGN_INDEX | DINT | 0 | CURRENT CAMPAIGN INDEX FOR CAMPAIGN HISTORY |
| CAMPAIGN_ACTIVE | BIT | 0 | CAMPAIGN STATE MACHINE SEQUENCE ACTIVE |
| CAMPAIGN_PAUSED | BIT | 0 | CAMPAIGN IS PAUSED |
| SCH01_CAMPAIGN_WT | REAL | 0 | TOTALIZED WEIGHT FOR SCH01 DURING CURRENT CAMPAIGN |
| SCH02_CAMPAIGN_WT | REAL | 0 | TOTALIZED WEIGHT FOR SCH02 DURING CURRENT CAMPAIGN |
| BGD_CAMPAIGN_WT | REAL | 0 | WEIGHT FED FROM BGD DURING CURRENT CAMPAIGN |
| BLENDER_CONFIG | SINT | 0 | 0 - None
1 - (X01BDR01)
2 - (X01BDR02) |
| CONVEY_CONFIG | SINT | 0 | 0 - None
1 - BDR1 SCH1
2 - BDR1 SCH2
3 - BDR1 SCH1 SCH2
4 - BDR2 SCH1
5 - BDR2 SCH2
6 - BDR2 SCH1 SCH2 |
| BAG_DUMP_SELECTED | BIT | 0 | BAG DUMP SELECTED FOR SCALE HOPPER 2 FILL |
| BDR01_SELECTED | BIT | 0 | BDR01 (BLENDER 7) SELECTED FOR CAMPAIGN |
| BDR02_SELECTED | BIT | 0 | BDR02 (BLENDER 8) SELECTED FOR CAMPAIGN |
| SCH01_SELECTED | BIT | 0 | SCH01 SELECTED FOR CURRENT CAMPAIGN |
| SCH02_SELECTED | BIT | 0 | SCH02 SELECTED FOR CURRENT CAMPAIGN |
| SCH01_CONNECTED | BIT | 0 | HOSE FOR SCH01 TRANSFER CONNECTED |
| SCH02_CONNECTED | BIT | 0 | HOSE FOR SCH02 TRANSFER CONNECTED |
| CONVEY_DEFAULT_VALVES_OK | BIT | 0 | DEFAULT VALVES FOR CONVEY OK |
| CONVEY_BDR_VALVES_OK | BIT | 0 | VALVES FOR CONVEY PER BLENDER CONFIGURATION OK |
| CONVEY_SCH_VALVES_OK | BIT | 0 | VALVES REQUIRED FOR CONVEY PER SCALE HOPPER CONFIGURATION VALVES OK |
| CONVEY_CONFIG_VALVES_OK | BIT | 0 | VALVES REQUIRED FOR CONVEY PER BLENDER TRANSFER CONFIGURATION OK |
| SCH01_WEIGHT | REAL | 0 | SCALE HOPPER 1 CURRENT WEIGHT |
| SCH02_WEIGHT | REAL | 0 | SCALE HOPPER 2 CURRENT WEIGHT |
| BGD01_WEIGHT | REAL | 0 | BAG DUMP CURRENT WEIGHT |
| SCH01_REFILL | BIT | 0 | SCH01 REQUIRES REFILL |
| SCH02_REFILL | BIT | 0 | SCH02 REQUIRES REFILL FROM BBU |
| SCH02_BGD_REFILL | BIT | 0 | SCH02 REQUIRES REFILL FROM BAG DUMP |
| SCH01_REFILL_START_WT | REAL | 0 | SCALE HOPPER 1 START WEIGHT AFTER REFILL |
| SCH02_REFILL_START_WT | REAL | 0 | SCALE HOPPER 2 START WEIGHT AFTER REFILL |
| SCH01_REFILL_END_WT | REAL | 0 | SCALE HOPPER 1 END WEIGHT AFTER CONVEY |
| SCH02_REFILL_END_WT | REAL | 0 | SCALE HOPPER 2 END WEIGHT AFTER CONVEY |
| SCH01_REFILL_DELTA_WT | REAL | 0 | SCALE HOPPER 1 DELTA BETWEEN REFILL START AND STOP |
| SCH02_REFILL_DELTA_WT | REAL | 0 | SCALE HOPPER 12 DELTA BETWEEN REFILL START AND STOP |
| ACTIVE_REFILL_SOURCE | SINT | 0 | CURRENT REFILL SOURCE |
| LAST_REFILL_SOURCE | SINT | 0 | PREVIOUS REFILL SOURCE |
| BGD_REFILL_UPDATE_DONE | BIT | 0 | BGD01 REFILL SEQUENCE UPDATE IS COMPLETE |
| START_DUST_COLLECTION | BIT | 0 | START DUST COLLECTION FAN |
| HOSE_CONNECTION_ACK | BIT | 0 | HMI hose-confirmation acknowledgment |
| SCH02_BGD_CYCLE_ACTIVE | BIT | 0 | SCH2 BGD load participates in current cycle |
| BBU01_REFILL_STARTED | BIT | 0 | BBU1 refill request has started |
| BBU02_REFILL_STARTED | BIT | 0 | BBU2 refill request has started |
| BGD_REFILL_STARTED | BIT | 0 | BGD discharge has started or SCH2 was already high |
| BBU01_MATERIAL_SEEN | BIT | 0 | Valid delivery evidence for armed BBU01 bag |
| BBU02_MATERIAL_SEEN | BIT | 0 | Valid delivery evidence for armed BBU02 bag |
| CONFIG_VALID | BIT | 0 | Coherent campaign setup and initial permissives |
| SEQUENCE_SETPOINTS_VALID | BIT | 0 | Stability, residual, delta, and BGD thresholds are coherent |
| BBU_SOURCE_SELECTED | BIT | 0 | At least one selected hopper uses a BBU |
| BGD_SOURCE_SELECTED | BIT | 0 | SCH02 uses BGD01 |
| SOURCE_WORK_COMPLETE | BIT | 0 | All requested physical source units completed |
| HOPPERS_DRAINED | BIT | 0 | No retained selected-hopper material |
| CAMPAIGN_COMPLETE_READY | BIT | 0 | Completion transition permissive |
| NEXT_HOPPER | SINT | 0 | Preferred next hopper, 1 or 2 |
| ACTIVE_CONVEY_HOPPER | SINT | 0 | Locked convey owner, 0, 1, or 2 |
| LAST_CONVEY_HOPPER | SINT | 0 | Last successfully accounted hopper |
| CONVEY_RECOVERY_REQUIRED | BIT | 0 | Faulted locked route requires recovery |
| CONVEY_FAULT_CLEAR | BIT | 0 | Recovery permissive |
| ACCOUNT_DONE | BIT | 0 | One-time state-5 accounting guard |
| BBU_BAGS_REQUESTED | DINT | 0 | Requested physical BBU bags |
| BBU_BAGS_COMPLETED | DINT | 0 | Completed physical BBU bags |
| BBU_BAGS_UNASSIGNED | DINT | 0 | Requested bags not yet armed to a BBU |
| BBU01_ARM_ELIGIBLE | BIT | 0 | BBU01 may arm one reserved bag |
| BBU02_ARM_ELIGIBLE | BIT | 0 | BBU02 may arm one reserved bag |
| BBU01_BAG_ACTIVE | BIT | 0 | Physical bag armed at BBU01 |
| BBU02_BAG_ACTIVE | BIT | 0 | Physical bag armed at BBU02 |
| BBU01_BAG_CHANGE_REQUIRED | BIT | 0 | Authorized BBU01 bag replacement prompt |
| BBU02_BAG_CHANGE_REQUIRED | BIT | 0 | Authorized BBU02 bag replacement prompt |
| BBU01_DOOR_OPEN_SEEN | BIT | 0 | Door-open phase of BBU01 bag change observed |
| BBU02_DOOR_OPEN_SEEN | BIT | 0 | Door-open phase of BBU02 bag change observed |
| BBU01_EMPTY_COUNT_OS | BIT | 0 | BBU01 bag empty one shot |
| BBU02_EMPTY_COUNT_OS | BIT | 0 | BBU02 bag empty one shot |
| BGD_LOADS_REQUESTED | DINT | 0 | Requested BGD operator loads |
| BGD_LOADS_COMPLETED | DINT | 0 | Completed BGD operator loads |
| BGD_LOAD_READY_PB | BIT | 0 | Momentary HMI load-ready command |
| BGD_LOAD_READY_ACCEPTED | BIT | 0 | One-scan HMI acceptance indication |
| BGD_LOAD_READY_REJECTED | BIT | 0 | One-scan HMI rejection indication |
| BGD_LOAD_ACTIVE | BIT | 0 | One BGD load is armed |
| BGD_LOAD_MATERIAL_SEEN | BIT | 0 | Valid BGD discharge evidence |
| BGD_LOAD_START_WT | REAL | 0 | Accepted load starting weight |
| BGD_LOAD_END_WT | REAL | 0 | Completed load ending weight |
| BGD_LOAD_DELTA_WT | REAL | 0 | BGD source diagnostic delta |
| BGD_WT_SAMPLE | REAL | 0 | Stability comparison sample |
| BGD_WT_STABLE_LOW | REAL | 0 | Calculated lower stability bound |
| BGD_WT_STABLE_HIGH | REAL | 0 | Calculated upper stability bound |
| BGD_DELIVERY_EVIDENCE_WT | REAL | 0 | Starting weight minus minimum delivery evidence |
| BGD_WT_STABLE_TMR | TIMER | 0 | BGD load-ready stability timer |
| BGD_EMPTY_TMR | TIMER | 0 | BGD empty debounce timer |
| BGD_COMPLETE_OS | BIT | 0 | One shot for BGD dump completion |
| BGD_COMPLETE_EVENT | BIT | 0 | One-scan load-completion event |
| SCH01_SOURCE_WORK_AVAILABLE | BIT | 0 | Armed BBU01 bag can feed |
| SCH02_SOURCE_WORK_AVAILABLE | BIT | 0 | Armed BBU02 bag or BGD load can feed |
| SCH01_REFILL_REQUIRED | BIT | 0 | SCH01 refill required |
| SCH02_REFILL_REQUIRED | BIT | 0 | SCH02 refill required |
| SCH01_TRANSFER_READY | BIT | 0 | SCH01 contains authorized transferable material |
| SCH02_TRANSFER_READY | BIT | 0 | SCH02 contains authorized transferable material |
| SCH01_USABLE_MATERIAL | BIT | 0 | SCH01 weight exceeds residual threshold |
| SCH02_USABLE_MATERIAL | BIT | 0 | SCH02 weight exceeds residual threshold |
| SCH01_PRECONVEY_WT | REAL | 0 | Stable SCH01 pre-convey snapshot |
| SCH02_PRECONVEY_WT | REAL | 0 | Stable SCH02 pre-convey snapshot |
| SCH01_POSTCONVEY_WT | REAL | 0 | Stable SCH01 post-convey snapshot |
| SCH02_POSTCONVEY_WT | REAL | 0 | Stable SCH02 post-convey snapshot |
| SCH01_DELIVERED_DELTA_WT | REAL | 0 | Accepted SCH01 delivered weight |
| SCH02_DELIVERED_DELTA_WT | REAL | 0 | Accepted SCH02 delivered weight |
| CONVEY_WT_SAMPLE | REAL | 0 | State 2/5 stability sample |
| CONVEY_WT_STABLE_LOW | REAL | 0 | Calculated lower stability bound |
| CONVEY_WT_STABLE_HIGH | REAL | 0 | Calculated upper stability bound |
| PRECONVEY_STABLE_TMR | TIMER | 0 | Pre-convey stability timer |
| POSTCONVEY_STABLE_TMR | TIMER | 0 | Post-convey stability timer |
| WEIGHT_STABILITY_BAND_SP | REAL | 0 | Allowed weight movement |
| WEIGHT_STABILITY_TIME_SP | REAL | 0 | Required stable time, seconds |
| RESIDUAL_WT_SP | REAL | 0 | Material-retained threshold |
| MIN_VALID_DELIVERED_WT_SP | REAL | 0 | Minimum accepted convey delta |
| BGD_MIN_LOAD_WT_SP | REAL | 0 | Minimum accepted BGD load |
| BGD_EMPTY_WT_SP | REAL | 0 | BGD empty threshold |
| BGD_EMPTY_TIME_SP | REAL | 0 | BGD empty debounce, seconds |
| SCH01_CONVEY_COUNT | DINT | 0 | Diagnostic cycle count |
| SCH02_CONVEY_COUNT | DINT | 0 | Diagnostic cycle count |
| BGD_MIN_DELIVERY_WT_SP | REAL | 0 | Minimum evidence of BGD movement |
| ABORT_PENDING | BIT | 0 |  |
| ABORT_REASON | DINT | 0 |  |
| BGD_STALL_WT_SAMPLE | REAL | 0 |  |
| BGD_STALL_WT_LOW | REAL | 0 |  |
| BGD_STALL_WT_HIGH | REAL | 0 |  |
| BGD_STALL_BAND_SP | REAL | 0 |  |
| WEIGHTS_VALID | BIT | 0 |  |
| SCH01_WORK_EXPECTED | BIT | 0 |  |
| SCH02_WORK_EXPECTED | BIT | 0 |  |
| WAIT_REASON | DINT | 0 |  |
| HOSE_LINEUP_CONFIRM_PB | BIT | 0 |  |
| HOSE_LINEUP_CONFIRMED | BIT | 0 |  |
| HOSE_LINEUP_CONFIRMED_CONFIG | DINT | 0 |  |
| BBU01_BAG_LOADED_PB | BIT | 0 |  |
| BBU02_BAG_LOADED_PB | BIT | 0 |  |
| BBU01_NO_FLOW | BIT | 0 |  |
| BBU02_NO_FLOW | BIT | 0 |  |
| BBU01_STALL_WT_SAMPLE | REAL | 0 |  |
| BBU02_STALL_WT_SAMPLE | REAL | 0 |  |
| BBU01_STALL_WT_HIGH | REAL | 0 |  |
| BBU02_STALL_WT_HIGH | REAL | 0 |  |
| BBU01_STALL_TMR | TIMER | 0 |  |
| BBU02_STALL_TMR | TIMER | 0 |  |
| BBU01_STALL_OS | BIT | 0 |  |
| BBU02_STALL_OS | BIT | 0 |  |
| BBU_STALL_BAND_SP | REAL | 0 |  |
| BBU_STALL_TIME_SP | REAL | 0 |  |

### SPG_BOOL_ARRAY
_SPG BOOL ARRAY
Used for Alarm and HOA Indication and Reset
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| ARRAY | BOOL | 1024 |  |

### SPG_LAST_BAG
_Last Bag / final quantity control (SOO 26 Oct 2026 section 2). HMI writes the _PB members, Hopper, Target_Entry and the _SP settings; LAST_BAG routine owns the rest._

| Member | Type | Dim | Description |
|---|---|---|---|
| Request_PB | BIT | 0 | HMI momentary: request Last Bag (enter Target_Entry and, with both hoppers, Hopper first) |
| Confirm_PB | BIT | 0 | HMI momentary: confirm the final target once normal loads have cleared |
| Convey_Continue_PB | BIT | 0 | HMI momentary: Convey and Continue a partial final charge (offered when Convey_Continue_Avail) |
| Cancel_PB | BIT | 0 | HMI momentary: cancel Last Bag before the target is confirmed (Proposed) |
| Request_Cmd | BIT | 0 | One-scan Request (PLC) |
| Confirm_Cmd | BIT | 0 | One-scan Confirm (PLC) |
| Convey_Continue_Cmd | BIT | 0 | One-scan Convey and Continue (PLC) |
| Cancel_Cmd | BIT | 0 | One-scan Cancel (PLC) |
| Requested | BIT | 0 | Last Bag requested: normal bags stopped (phase 1 to 5) |
| Settings_Valid | BIT | 0 | Maximum, cutoff allowance, settling time and tolerance are coherent |
| Entry_Valid | BIT | 0 | Target_Entry is positive and at or below Max_Qty_SP |
| Request_Rejected | BIT | 0 | Last request was rejected; see Reject_Reason |
| SCH01_Final | BIT | 0 | SCH01 is in its final fill or final convey (phase 3 or 4) |
| SCH02_Final | BIT | 0 | SCH02 is in its final fill or final convey (phase 3 or 4) |
| BBU01_Arm_Window | BIT | 0 | BAG LOADED for BBU01 may authorize a bag |
| BBU02_Arm_Window | BIT | 0 | BAG LOADED for BBU02 may authorize a bag |
| Normal_Loads_Clear | BIT | 0 | All normal loads of the campaign are finished |
| Hopper_Empty | BIT | 0 | Final hopper at or below its Empty Hopper Weight |
| Start_Captured | BIT | 0 | Stable starting weight captured for the current final refill |
| Fill_Permitted | BIT | 0 | Final refill may run (read by BLENDER_XFR refill-required) |
| Fill_Target_Reached | BIT | 0 | Quantity cutoff reached for the current final refill |
| High_Level_Hold | BIT | 0 | Final refill stopped by high level before the target |
| Convey_Continue_Avail | BIT | 0 | Convey and Continue may be pressed |
| Convey_Continue_Accepted | BIT | 0 | Convey and Continue accepted for the current partial charge |
| Release | BIT | 0 | Release the final charge to convey (read by BLENDER_XFR r72/r73) |
| Complete | BIT | 0 | Final quantity delivered within tolerance |
| Hopper | DINT | 0 | HMI: final-charge hopper 1 SCH01/BBU01, 2 SCH02/BBU02 (set by the PLC in a one-hopper campaign) |
| Final_Hopper | DINT | 0 | Final-charge hopper accepted at the request (PLC) |
| Phase | DINT | 0 | 0 normal, 1 finishing normal loads, 2 confirm target, 3 final fill, 4 final convey, 5 complete |
| Phase_Scan | DINT | 0 | Phase snapshot at the top of the routine |
| Wait_Reason | DINT | 0 | HMI wait code; see LAST_BAG routine |
| Reject_Reason | DINT | 0 | 1 no campaign or aborting, 2 entry or settings invalid, 3 hopper invalid |
| Target_Entry | REAL | 0 | HMI: required final addition, lb (adjustable until confirmed) |
| Max_Qty_SP | REAL | 0 | Maximum Final Quantity, lb (below a nominal full bag and within hopper capacity; zero blocks Last Bag) |
| Cutoff_SP | REAL | 0 | Feed cutoff allowance, lb (material still arriving after refill stops) |
| Settle_Time_SP | REAL | 0 | Settling time after the final refill stops, s (zero blocks Last Bag) |
| Tolerance_SP | REAL | 0 | Completion tolerance on Remaining Final Quantity, lb |
| Target | REAL | 0 | Original Final Target, lb (confirmed) |
| Transferred | REAL | 0 | Final Quantity Transferred, lb |
| Remaining | REAL | 0 | Remaining Final Quantity, lb (minimum zero) |
| Hopper_Wt | REAL | 0 | Final hopper weight, lb |
| Start_Wt | REAL | 0 | Stable starting weight of the current final refill, lb |
| Start_Sample | REAL | 0 | Starting-weight stability sample |
| Start_Wt_Low | REAL | 0 | Starting-weight stability band low |
| Start_Wt_High | REAL | 0 | Starting-weight stability band high |
| Fill_Add | REAL | 0 | Weight to add in the current final refill, lb |
| Fill_Min_Add | REAL | 0 | Half of Remaining (lower limit for Fill_Add) |
| Fill_Target_Wt | REAL | 0 | Hopper weight at which the final refill stops, lb |
| Fill_Progress | REAL | 0 | Weight added in the current final refill, lb |
| Start_Stable_TMR | TIMER | 0 | Starting-weight stability timer |
| Settle_TMR | TIMER | 0 | Settling timer after the final refill stops |

### SPG_CIP

| Member | Type | Dim | Description |
|---|---|---|---|
| STATES | DINT | 0 |  |
| TRANS | DINT | 0 |  |
| Flush_Time_Remaining | DINT | 0 |  |
| Enable | BIT | 0 |  |
| Start_PB | BIT | 0 |  |
| Stop_PB | BIT | 0 |  |
| BDR01_Start_PB | BIT | 0 |  |
| BDR01_Stop_PB | BIT | 0 |  |
| BDR02_Start_PB | BIT | 0 |  |
| BDR02_Stop_PB | BIT | 0 |  |
| SCH01_Include | BIT | 0 |  |
| SCH02_Include | BIT | 0 |  |
| BDR01_Line_Include | BIT | 0 |  |
| BDR02_Line_Include | BIT | 0 |  |
| Water_On_Ack_PB | BIT | 0 |  |
| Water_On_Ack_HMI | BIT | 0 |  |
| Water_Off_Ack_PB | BIT | 0 |  |
| Water_Off_Ack_HMI | BIT | 0 |  |
| WATER_OFF_OK | BIT | 0 |  |
| Active | BIT | 0 |  |
| Available | BIT | 0 |  |
| Complete | BIT | 0 |  |
| Complete_Ack_PB | BIT | 0 |  |
| CIRCUIT_VALVES_OK | BIT | 0 |  |
| SCH01_Done | BIT | 0 |  |
| SCH02_Done | BIT | 0 |  |
| BDR01_Line_Done | BIT | 0 |  |
| BDR02_Line_Done | BIT | 0 |  |
| BDR01_Vessel_Open | BIT | 0 |  |
| BDR02_Vessel_Open | BIT | 0 |  |
| All_Circuits_Select | BIT | 0 |  |
| All_Circuits_Run | BIT | 0 |  |
| CIP_VESSELS_CLOSED_OK | BIT | 0 |  |
| ACTIVE_CIRCUIT | SINT | 0 |  |
| TIMERS | TIMER | 4 |  |
| TIMERS_PRE | REAL | 4 |  |
| SCH01_Flush_Time | REAL | 0 |  |
| SCH02_Flush_Time | REAL | 0 |  |
| BDR01_Line_Flush_Time | REAL | 0 |  |
| BDR02_Line_Flush_Time | REAL | 0 |  |
| All_Circuits_Flush_Time | REAL | 0 |  |
| All_Circuits_Drain_Dwell_Time | REAL | 0 |  |
| SCH01_Drain_Dwell_Time | REAL | 0 |  |
| SCH02_Drain_Dwell_Time | REAL | 0 |  |
| BDR01_Line_Drain_Dwell_Time | REAL | 0 |  |
| BDR02_Line_Drain_Dwell_Time | REAL | 0 |  |
| DRAIN_VALVES_OPEN_OK | BIT | 0 |  |
| DRAIN_VALVES_CLOSED_OK | BIT | 0 |  |
| DRAIN_TIME_DONE | BIT | 0 |  |
| Fault_Code | DINT | 0 |  |

### SPG_DATA_HIST

| Member | Type | Dim | Description |
|---|---|---|---|
| DATETIME | SPG_DATE_TIME | 0 |  |
| CAMPAIGN_NUMBER | INT | 0 |  |
| CAMPAIGN_MATERIAL | STRING_24 | 0 |  |
| CAMPAIGN_WEIGHT | REAL | 0 |  |
| CAMPAIGN_SCH01_WEIGHT | REAL | 0 |  |
| CAMPAIGN_SCH02_WEIGHT | REAL | 0 |  |
| BBU_BAGS_REQUESTED | DINT | 0 |  |
| BBU_BAGS_COMPLETED | DINT | 0 |  |
| BGD_LOADS_REQUESTED | DINT | 0 |  |
| BGD_LOADS_COMPLETED | DINT | 0 |  |
| COMPLETED_SUCCESSFULLY | BIT | 0 |  |
| ABORT_REASON | DINT | 0 |  |

### SPG_DATE_TIME

| Member | Type | Dim | Description |
|---|---|---|---|
| Year | DINT | 0 |  |
| Month | DINT | 0 |  |
| Day | DINT | 0 |  |
| Hour | DINT | 0 |  |
| Minute | DINT | 0 |  |
| Second | DINT | 0 |  |
| Microsecond | DINT | 0 |  |

### SPG_DI
_SPG Digital Input V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| MI | BIT | 0 | Mapped input |
| SIM | SPG_SIM | 0 | Simulation Enabled |
| ALM | SPG_ALARM | 0 | Alarm |
| ALM_Rst | SPG_ALM_RST | 0 | Alarm reset control |
| High_TMR | TIMER | 0 | Above level or On timer |
| Low_TMR | TIMER | 0 | Below level or Off timer |
| High_TMR_SP | REAL | 0 | High timer preset |
| Low_TMR_SP | REAL | 0 | Low timer preset |
| System_Number | DINT | 0 | System number |
| LineStatus_Upstream | INT | 0 | Upstream line animation status for HMI |
| LineStatus_Downstream | INT | 0 | Downstream line animation status for HMI |

### SPG_DIAGNOSTICS
_SPG Diagnostics
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Active_TMR | TIMER | 0 |  |
| Cycles_Counter | COUNTER | 0 |  |
| Cycles_Previous | DINT | 0 |  |
| Hours_Current | DINT | 0 |  |
| Hours_Previous | DINT | 0 |  |
| Min_Current | DINT | 0 |  |
| Min_Previous | DINT | 0 |  |
| History_Reset_PB | BIT | 0 |  |
| Previous_Date_Time | STRING_24 | 0 |  |

### SPG_DO
_Digital Output
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| MO | BIT | 0 | Mapped output |
| AR | BIT | 0 | Auto run |
| Interlock | BIT | 0 | Interlock Ok |
| HOA | SPG_HOA | 0 | HOA word |
| HOA_Rst | SPG_HOA_RST | 0 | HOA reset control |
| On_Time_SP | REAL | 0 | On timer setpoint |
| Off_Time_SP | REAL | 0 | Off timer setpoint |
| Delay_Time_SP | REAL | 0 | Delay time setpoint |
| TMR | TIMER | 0 | Output timer |
| Delay_TMR | TIMER | 0 | Output delay timer |
| System_Number | DINT | 0 | System number |
| LineStatus_Upstream | INT | 0 | Upstream line animation status for HMI |
| LineStatus_Downstream | INT | 0 | Downstream line animation status for HMI |

### SPG_ENET_FAULT
_SPG Ethernet Fault
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Code | DINT | 0 |  |
| Fault | SPG_DI | 0 |  |

### SPG_FINDER
_SPG Finder
Used to find where active alarms or HOA controls are
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| System_Number | DINT | 0 | System number of device |
| Program | STRING_40 | 0 | Program that contains routine |
| Routine | STRING_40 | 0 | Routine that contains alarm |

### SPG_HMI_DEVICE_TEXT
_SPG HMI Device Text
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Name | STRING_20 | 0 | Device Name |
| Desc | STRING_50 | 0 | Device Description |
| HMI_State | DINT | 0 | State for Weintek display |
| ALM | BIT | 0 | General Alarm |
| Auto_Mode | BIT | 0 | Switch between Auto and Manual |
| Manual_Op | BIT | 0 | Manual operation - open valve, start motor |
| Off | BIT | 0 | Device if OFF |
| Manual_PB | BIT | 0 |  |
| Auto_PB | BIT | 0 |  |
| Off_PB | BIT | 0 |  |

### SPG_HOA
_SPG HOA Structure
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| HOA | INT | 0 | HOA Word |
| HA | BIT | 0 | HOA Auto |
| HH | BIT | 0 | HOA Hand |
| HH2 | BIT | 0 | HOA Hand Button2 |
| HH3 | BIT | 0 | HOA Hand Button3 |
| Show_HOA | BIT | 0 | Show HOA |

### SPG_JOG
_Jog UDT 
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Count | COUNTER | 0 | Jog Counter |
| Count_SP | REAL | 0 | Jog Counter Setpoint |
| TMR | TIMER | 0 | Jog Timer |
| TMR_SP | REAL | 0 | Jog Timer Setpoint |

### SPG_PLC_INFO
_SPG PLC Info
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| ProductRev | INT | 0 | Product Revision
low byte - major firware revision
high byte - minor revision |
| ProductRev_Int | SINT | 2 |  |
| Major_Rev | INT | 0 | Firware Major Revision |
| Minor_Rev | INT | 0 | Firmware Minor Revision |
| Status | INT | 0 | PLC Status Bits |
| Status_Run_Mode | BIT | 0 | PLC in Run Mode |
| Status_Program_Mode | BIT | 0 | PLC in Program Mode |
| Status_Faulted | BIT | 0 | PLC is faulted |
| Status_Keyswitch_Run_Pos | BIT | 0 | PLC Keyswitch is in Run Position |
| Status_Keyswitch_Program_Pos | BIT | 0 | PLC Keyswitch is in Program Position |
| Status_Keyswitch_Remote_Pos | BIT | 0 | PLC Keyswitch is in Remote Position |
| Program_Name | STRING_40 | 0 | Program Name |
| Get_PLC_Data_Tmr | TIMER | 0 | Delay Timer to Get PLC Data |

### SPG_PREACT
_Scale Preacts UDT V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| SP | REAL | 0 | Raw Preact Setpoint |
| WT_Diff | REAL | 0 | Target Weight Preact Difference |
| Speed | REAL | 0 | Preact Device Speed Setpoint |

### SPG_RECIPE

| Member | Type | Dim | Description |
|---|---|---|---|
| MATERIAL_NAME | STRING_24 | 0 |  |
| CAMPAIGN_TGT_WT | REAL | 0 |  |
| BBU01_BAG_COUNT | SINT | 0 |  |
| BBU02_BAG_COUNT | SINT | 0 |  |
| BGD_BAG_COUNT | SINT | 0 |  |

### SPG_SCALES
_Scales UDT 
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| WT | SPG_WT | 0 | Weight |
| PREACTS | SPG_PREACT | 3 | Preacts |
| JOG | SPG_JOG | 0 | Jog |
| ROC | SPG_ROC | 0 | Rate of Change |
| COMM | SPG_ENET_FAULT | 0 | Deivce Communications |
| System_Number | DINT | 0 | System number for alm and HOA |
| EMPTYALM | SPG_ALARM | 0 | Scale Empty alarm |
| EMPTYALM_Rst | SPG_ALM_RST | 0 | Scale Empty alarm reset control |
| CAPACITYALM | SPG_ALARM | 0 | Scale Capacity alarm |
| CAPACITYALM_Rst | SPG_ALM_RST | 0 | Scale Capacity alarm reset control |
| ZEROTOLALM | SPG_ALARM | 0 | Scale Zero Tolerance alarm |
| ZEROTOLALM_Rst | SPG_ALM_RST | 0 | Scale Zero Tolerance alarm reset control |
| HITOLALM | SPG_ALARM | 0 | Above Tolerenace alarm |
| HITOLALM_Rst | SPG_ALM_RST | 0 | Above Tolerance alarm reset control |
| LOTOLALM | SPG_ALARM | 0 | Below Tolerenace alarm |
| LOTOLALM_Rst | SPG_ALM_RST | 0 | Below Tolerance alarm reset control |
| Low_TMR | TIMER | 0 |  |
| High_TMR | TIMER | 0 |  |
| Low_TMR_SP | REAL | 0 |  |
| High_TMR_SP | REAL | 0 |  |

### SPG_SCALES_DATA
_Weight Data UDT V3.1 2021-08-06_

| Member | Type | Dim | Description |
|---|---|---|---|
| Target | REAL | 0 | Target Weight |
| Actual | REAL | 0 | Actual Weight |
| High_Tol_WT | REAL | 0 | High Tolerance Weight |
| Low_Tol_WT | REAL | 0 | Low Tolerance Weight |
| Preact_F2S | REAL | 0 | Fast to Slow Preact |
| Preact_S2S | REAL | 0 | Slow to Stop Preact |
| Rate_Fast | REAL | 0 | Fast Rate |
| Rate_Slow | REAL | 0 | Slow Rate |
| Tol_Check | INT | 0 | Tolerance Check |
| Jog_Count | INT | 0 | Jog Count |
| Source | INT | 0 | Source |
| Destination | INT | 0 | Destination |
| Time_Start | STRING | 0 | Time Start Stamp |
| Time_End | STRING | 0 | Time Stop Stamp |

### SPG_SCALES_HISTORY
_Weight History UDT V3.1 2021-08-06_

| Member | Type | Dim | Description |
|---|---|---|---|
| Data | SPG_SCALES_DATA | 0 | Incomming Data |
| History | SPG_SCALES_DATA | 21 | Data History |
| Discard | SPG_SCALES_DATA | 0 | Discard Data |
| FIFO | CONTROL | 0 | First In First Out |
| Clear_Hist_PB | BIT | 0 | Clear History PB |

### SPG_SCREEN_ALARM_HOA
_SPG Screen Alarms & HOA
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Total_Alarm_Count | DINT | 0 | Total Screen Alarm Count |
| Total_AlarmAck_Count | DINT | 0 | Total Acknowledged Screen Alarm Count |
| Show_Alarms_PB | BIT | 0 | Show All the Alarm Banners on a Screen |
| Show_HOAs_PB | BIT | 0 | Show all the HOA'd Devices on A Screen |
| Alarm_Horn | BIT | 0 | Sound the alarm horn |
| Alarms_Present | BIT | 0 | Alarms present on screen |
| Alarms_Acknowledged | BIT | 0 | Alarms are present on screen but all have been acknowledged |
| Alarm_ResetAck_PB | BIT | 0 | Alarm Reset / Acknowledged
Push Button |
| Alarm_ResetAck_Latch | BIT | 0 | Alarm Reset / Acknowledged
Latched Memory Bit |
| Alarm_Silence_PB | BIT | 0 | Alarm Silence Push Button
Latched Bit |
| Alarm_Silence_Latch | BIT | 0 |  |
| Alarm_ResetAck_Unlatch_TMR | TIMER | 0 | Alarm Reset / Acknowledged
Unlatch Timer for the
Push Button |
| Alarm_Silence_Unlatch_TMR | TIMER | 0 |  |
| System_Number_01 | DINT | 0 | Screen System Numbers
.
System 01 |
| System_Number_02 | DINT | 0 | Screen System Numbers . System 02 |
| System_Number_03 | DINT | 0 | Screen System Numbers . System 03 |
| System_Number_04 | DINT | 0 | Screen System Numbers . System 04 |
| System_Number_05 | DINT | 0 | Screen System Numbers . System 05 |
| System_Number_06 | DINT | 0 | Screen System Numbers . System 06 |
| System_Number_07 | DINT | 0 | Screen System Numbers . System 07 |
| System_Number_08 | DINT | 0 | Screen System Numbers . System 08 |
| System_Number_09 | DINT | 0 | Screen System Numbers . System 09 |
| System_Number_10 | DINT | 0 | Screen System Numbers . System 10 |
| Sim_Present | BIT | 0 | An Input on the Screen is in SIM Mode |
| Sim_Found | BIT | 0 | An input on the screen has been found in the SIM mode |
| HOA_NotAllAuto | BIT | 0 | Not All Devices on a Screen are in Auto |
| HOA_NotAllAuto_Found | BIT | 0 | A Not All Devices on a Screen are in Auto Has Been Found |
| HOA_AllToAuto_PB | BIT | 0 | Set All Devices on a Screen to Auto |
| HOA_AllToAuto_Latch | BIT | 0 | Set All Devices on a Screen to Auto
Latched Bit |
| HOA_AllToOff_PB | BIT | 0 | Set All Devices on a Screen to OFF |
| HOA_AllToOff_Latch | BIT | 0 | Set All Devices on a Screen to OFF
Unlatch Timer |
| HOA_AllToAuto_Unlatch_TMR | TIMER | 0 | Set All Devices on a Screen to Auto
Unlatch Timer |
| HOA_AllToOff_Unlatch_TMR | TIMER | 0 | Set All Devices on a Screen to OFF
Unlatch Timer |
| Name_Long | STRING_50 | 0 | Screen Name
LongText
(Used for HMI) |
| Name_Short | STRING_20 | 0 | Screen Name
Short Text
(Used for HMI) |
| Temp_Alarm_Count | DINT | 0 | Temporary alarm count used to determine if a new alarm has occured |
| Temp2_Alarm_Count | DINT | 0 | Temporary alarm count used to determine if a new alarm has occured for acknowledge alarms |

### SPG_SEQUENCE_LARGE
_SPG Sequence Large
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Enabled | BIT | 0 | System Enabled |
| Paused | BIT | 0 | Sequence Paused |
| Available | BIT | 0 | Sequence Available |
| Start_PB | BIT | 0 | Start Push Button |
| Stop_PB | BIT | 0 | Stop
Push Button |
| Pause_PB | BIT | 0 | Sequence Pause
Push Button |
| Resume_PB | BIT | 0 | Sequence Resume
Push Button |
| Abort_PB | BIT | 0 | Sequence Abort
Push Button |
| Accept_PB | BIT | 0 | Sequence Accept
Push Button |
| Alarm_Reset_PB | BIT | 0 | Sequence Alarm Reset Push Button |
| SEQ_RST_PB | BIT | 0 | Sequence Reset
Push Button |
| STATES | DINT | 0 | STATES |
| TRANS | DINT | 0 | TRANSITIONS |
| STATE_WORD | DINT | 0 | State Value
for display on HMI |
| STATE_PREV | DINT | 0 | Previous State Value for Data History |
| TIMERS | TIMER | 40 | TIMERS |
| TIMERS_PRE | REAL | 40 | TIMERS PRESET |
| PROCESS_ALARMS | SPG_ALARM | 20 | PROCESS ALARMS |
| PROCESS_ALARMS_Rst | SPG_ALM_RST | 20 | Process Alarm Reset AOI Tag |
| SP | REAL | 40 | Setup parameters for the system |
| STRINGS | STRING | 10 | STRINGS USED IN THE SEQUENCE |
| ALM_HORN_HORN_SILENCED | BIT | 0 | Process Alarm Horn Silenced |
| ACTIVE_PROCESS_ALARM | DINT | 0 | Active Process Alarm |

### SPG_SEQUENCE_SMALL
_SPG Sequence Small
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Enabled | BIT | 0 | System Enabled |
| Paused | BIT | 0 | System Paused |
| Available | BIT | 0 | System Available |
| Start_PB | BIT | 0 | Start Push Button |
| Stop_PB | BIT | 0 | Stop Push Button |
| Pause_PB | BIT | 0 | Pause Push Button |
| Resume_PB | BIT | 0 | Sequence Resume
Push Button |
| Abort_PB | BIT | 0 | Sequence Abort
Push Button |
| Accept_PB | BIT | 0 | Sequence Accept
Push Button |
| SEQ_RST_PB | BIT | 0 | Sequence Reset
Push Button |
| STATES | DINT | 0 | STATES |
| TRANS | DINT | 0 | TRANSITIONS |
| STATE_WORD | DINT | 0 | State Value
for display on HMI |
| STATE_PREV | DINT | 0 | Previous State Value for Data History |

### SPG_SETPOINTS

| Member | Type | Dim | Description |
|---|---|---|---|
| SCH01 | REAL | 0 |  |

### SPG_SIM
_SPG Simulation
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Enabled | BIT | 0 |  |
| MI | BIT | 0 |  |
| Value | REAL | 0 |  |

### SPG_SIM_PLANT

| Member | Type | Dim | Description |
|---|---|---|---|
| Active | BIT | 0 | Plant model active for current case |
| Heartbeat_ms | DINT | 0 | Recommended 100 ms |
| Tick_s | REAL | 0 | `Heartbeat_ms / 1000.0` |
| Hopper_Capacity | REAL | 0 | Recommended simulation value 300 lb |
| Hopper_High_SP | REAL | 0 | Recommended 295 lb |
| Fill_Rate_Per_s | REAL | 0 | BBU/BGD-to-hopper simulation rate |
| Convey_Rate_Per_s | REAL | 0 | Hopper-to-blender simulation rate |
| SCH01_Room | REAL | 0 | Working value |
| SCH02_Room | REAL | 0 | Working value |
| SCH01_Transfer_Step | REAL | 0 | Working value |
| SCH02_Transfer_Step | REAL | 0 | Working value |
| BBU01_Mass_Remaining | REAL | 0 | Current physical simulated bag BBU01 |
| BBU02_Mass_Remaining | REAL | 0 | Current physical simulated bag BBU02 |
| BGD_Mass_Remaining | REAL | 0 | Current physical simulated load |
| BBU01_Bag_Active_Prev | BIT | 0 | New-arm edge detection |
| BBU02_Bag_Active_Prev | BIT | 0 | New-arm edge detection |
| BGD_Load_Active_Prev | BIT | 0 | New-load edge detection |
| BGD_Load_Present | BIT | 0 | Operator has placed the next simulated load |
| P_Air | REAL | 0 | Empty-line pressure, recommended 3.0 psig |
| K_Approach | REAL | 0 | First-order pressure factor, recommended 0.30 |
| K_Feed | REAL | 0 | Feed contribution, recommended 0.06 |
| Load_Factor | REAL | 0 | Recommended 10.0 |
| Pressure_Target | REAL | 0 | Working value |
| Active_Airlock_Hz | REAL | 0 | Working value |
| Faults | DINT | 0 | Active fault mask |
| Forced_Faults | DINT | 0 | Faults requested by runner |
| Convey_Occurrence | DINT | 0 | SCH01 count plus SCH02 count |
| CIP_Circuit_Count | DINT | 0 | Completed circuit diagnostic |

### SPG_SIM_TEST_CASE

| Member | Type | Dim | Description |
|---|---|---|---|
| Enabled | BIT | 0 | Include in suite |
| Test_ID | DINT | 0 | Human-readable stable identifier |
| Name | STRING_40 | 0 | 1 campaign, 2 wet CIP, 3 dry CIP |
| Scenario_Type | SINT | 0 | 1 campaign, 2 wet CIP, 3 dry CIP |
| Expected_Outcome | SINT | 0 | 1 complete, 2 start rejected, 3 recover and complete, 4 abort, 5 blocked |
| Requires_Fix_Mask | DINT | 0 | Blocker bits that must be corrected before execution |
| Blender_Config | SINT | 0 | 1 BDR01, 2 BDR02 |
| SCH01_Selected | BIT | 0 | Campaign selection |
| SCH02_Selected | BIT | 0 | Campaign selection |
| Bag_Dump_Selected | BIT | 0 | Use BGD as SCH02 source |
| BBU_Bags_Requested | DINT | 0 | Shared physical BBU bag request |
| BGD_Loads_Requested | DINT | 0 | Physical BGD load request |
| BBU01_Bag_Mass | REAL | 0 | Simulated mass per newly armed BBU01 bag |
| BBU02_Bag_Mass | REAL | 0 | Simulated mass per newly armed BBU02 bag |
| BGD_Load_Mass | REAL | 0 | Simulated mass per accepted BGD load |
| SCH01_Initial_Weight | REAL | 0 | Starting retained mass SCH01 |
| SCH02_Initial_Weight | REAL | 0 | Starting retained mass SCH02 |
| Expected_BBU_Completed | DINT | 0 | Final assertion |
| Expected_BGD_Completed | DINT | 0 | Final assertion |
| Expected_SCH01_Weight | REAL | 0 | Final delivered subtotal SCH01 |
| Expected_SCH02_Weight | REAL | 0 | Final delivered subtotal SCH02 |
| Expected_Campaign_Weight | REAL | 0 | Final delivered total |
| Expected_History_Delta | DINT | 0 | 0 for rejection, 1 for completed or aborted history |
| Weight_Tolerance | REAL | 0 | Final REAL comparison tolerance |
| Settle_Time_s | REAL | 0 | Time before Start or outcome verification |
| Test_Timeout_s | REAL | 0 | Whole-test timeout |
| Fault_Mask | DINT | 0 | Bits applied to `SIM_PLANT.Faults` |
| Fault_Trigger_Sequence | SINT | 0 | 1 blender, 2 blower, 3 wet CIP, 4 dry CIP |
| Fault_Trigger_State | DINT | 0 | One-hot state word to trigger in |
| Fault_Trigger_Occurrence | DINT | 0 | Minimum combined convey count or circuit count |
| Fault_Duration_s | REAL | 0 | 0 means hold until test ends |
| Auto_Resume | BIT | 0 | Pulse Resume when the fault has cleared and recovery is permitted |
| Auto_Bag_Change | BIT | 0 | Simulate door open/reclose lifecycle |
| Auto_BGD_Load | BIT | 0 | Assemble and acknowledge requested BGD loads |
| CIP_SCH01_Include | BIT | 0 | Wet/dry CIP selection SCH01 |
| CIP_SCH02_Include | BIT | 0 | Wet/dry CIP selection SCH02 |
| CIP_BDR01_Include | BIT | 0 | Wet/dry CIP selection BDR01 |
| CIP_BDR02_Include | BIT | 0 | Wet/dry CIP selection BDR02 |
| CIP_All_Circuits | BIT | 0 | Literal-union mode |

### SPG_SIM_TEST_CONTROL

| Member | Type | Dim | Description |
|---|---|---|---|
| Enable | BIT | 0 | Master test-harness enable |
| Engineer_Permit | BIT | 0 | Second deliberate enable; never drive from the normal operator HMI |
| Auto_Run | BIT | 0 | Advance to the next enabled case after a pass |
| Run_PB | BIT | 0 | Run selected case |
| Stop_PB | BIT | 0 | Stop the runner; does not act as a process abort |
| Reset_PB | BIT | 0 | Clear runner status while all process sequences are idle |
| Run_OS | BIT | 0 | `ONS` storage run |
| Reset_OS | BIT | 0 | `ONS` storage reset |
| Record_OS | BIT | 0 | `ONS` storage record |
| Selected_Index | DINT | 0 | Index into `SIM_TEST_CASES[0..31]` |
| Phase | DINT | 0 | 0 idle, 10 load, 20 setup, 30 settle/start, 40 run, 50 verify, 60 record, 70 teardown, 80 suite complete, 900 failed |
| Step | DINT | 0 | Scenario-specific substep |
| Status | SINT | 0 | 0 idle, 1 running, 2 passed, 3 failed, 4 blocked, 5 stopped |
| Failure_Code | DINT | 0 | First failed assertion or timeout code |
| Failure_Phase | DINT | 0 | Phase captured on failure |
| Failure_BLENDER_State | DINT | 0 | `BLENDER_XFR.STATES` captured on failure |
| Failure_BLP_State | DINT | 0 | `SPG_BLP_XFR.STATES` captured on failure |
| Failure_CIP_State | DINT | 0 | Active CIP state captured on failure |
| Test_Timer | TIMER | 0 | Whole-test timeout |
| Phase_Timer | TIMER | 0 | Setup, verification, and temporary fault timing |
| Fault_Timer | TIMER | 0 | Fault duration |
| Fault_Injected | BIT | 0 | Fault has fired for this test |
| Fault_Cleared | BIT | 0 | Temporary fault has cleared |
| Completion_Seen | BIT | 0 | State 6 or equivalent completion observed |
| History_Index_Start | DINT | 0 | Campaign history index before Start |
| History_Index_Delta | DINT | 0 | Normalized 0..99 delta |
| Tests_Run | DINT | 0 | Suite statistic |
| Tests_Passed | DINT | 0 | Suite statistic |
| Tests_Failed | DINT | 0 | Suite statistic |
| Tests_Blocked | DINT | 0 | Suite statistic |
| Assertion_Failed | BIT | 0 | First-failure guard |
| Assigned_Bag_Check | DINT | 0 | Working bag conservation total |
| Expected_Weight_Low | REAL | 0 | Working tolerance bound |
| Expected_Weight_High | REAL | 0 | Working tolerance bound |
| Subtotal_Weight_Low | REAL | 0 | Working tolerance bound |
| Subtotal_Weight_High | REAL | 0 | Working tolerance bound |

### SPG_SIM_TEST_RESULT

| Member | Type | Dim | Description |
|---|---|---|---|
| Test_ID | DINT | 0 | Copied from case |
| Name | STRING_40 | 0 | Copied from case |
| Status | SINT | 0 | 2 pass, 3 fail, 4 blocked, 5 stopped |
| Failure_Code | DINT | 0 | Zero on pass |
| Failure_Phase | DINT | 0 | Captured phase |
| Final_BLENDER_State | DINT | 0 | State word |
| Final_BLP_State | DINT | 0 | State word |
| Final_CIP_State | DINT | 0 | State word |
| BBU_Bags_Completed | DINT | 0 | Observed result |
| BGD_Loads_Completed | DINT | 0 | Observed result |
| SCH01_Cycles | DINT | 0 | Observed result |
| SCH02_Cycles | DINT | 0 | Observed result |
| SCH01_Weight | REAL | 0 | Observed subtotal |
| SCH02_Weight | REAL | 0 | Observed subtotal |
| Campaign_Weight | REAL | 0 | Observed total |
| History_Index_Delta | DINT | 0 | Observed commit count |
| Elapsed_ms | DINT | 0 | Test timer accumulator |

### SPG_VFD
_SPG VFD
V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| M | SPG_DO | 0 | VFD RUN / START |
| MCY | SPG_DI | 0 | VFD RUNNING / ACTIVE |
| CMD_SPD | SPG_AO | 0 | VFD COMMAND SPEED |
| FBK_SPD | SPG_AI | 0 | VFD FEEDBACK SPEED |
| AMP | SPG_AI | 0 | AMPS FROM THE DRIVE |
| PWR | SPG_AI | 0 | POWER FROM THE DRIVE |
| VFD_FLT | SPG_ENET_FAULT | 0 | VFD FAULT |
| COMM | SPG_ENET_FAULT | 0 | COMMUNICATIONS FAULT |

### SPG_WT
_Weight UDT V3.1 2020-09-14_

| Member | Type | Dim | Description |
|---|---|---|---|
| Gross | REAL | 0 | Gross Weight |
| Tare | REAL | 0 | Tared Weight |
| Net | REAL | 0 | Net Weight |
| Target | REAL | 0 | Target Weight |
| Target_Net_Diff | REAL | 0 | Target Net Difference Weight |
| High_Tol_SP | REAL | 0 | High Tolerenace Setpoint |
| Low_Tol_SP | REAL | 0 | Low Tolerenace Setpoint |
| High_Tol_WT | REAL | 0 | High Tolerenace Weight |
| Low_Tol_WT | REAL | 0 | Low Tolerenace Weight |
| Tol_Check | INT | 0 | Tolerance Check Integer (-1 = Under, 0 = Within, 1 = Above) |
| Auto_Adjust_Mode | BIT | 0 | Auto Adjust Mode |
| Auto_Refill_Mode | BIT | 0 | Auto Refill Mode |
| Refill_Start_WT | REAL | 0 | Refill Start Weight |
| Refill_Stop_WT | REAL | 0 | Refill Stop Weight |
| SIM | SPG_SIM | 0 | Simulation Weight |

### STATE_TRACE_EVENT

| Member | Type | Dim | Description |
|---|---|---|---|
| EventNumber | DINT | 0 | Incrementing trace event number |
| PreviousState | DINT | 0 | State word from the previous scan |
| TransitionWord | DINT | 0 | Complete transition mask during the event |
| CurrentState | DINT | 0 | State word after the transition logic |
| SequenceScan | DINT | 0 | AOI execution count when the event occurred |
| StateChanged | BIT | 0 | True when the state changed |
| TransitionDetected | BIT | 0 | True when a nonzero transition change was detected |

### STRING_20
_A short string of up to 20 characters_

| Member | Type | Dim | Description |
|---|---|---|---|
| LEN | DINT | 0 |  |
| DATA | SINT | 20 |  |

### STRING_24
_A short string of up to 24 characters_

| Member | Type | Dim | Description |
|---|---|---|---|
| LEN | DINT | 0 |  |
| DATA | SINT | 24 |  |

### STRING_40
_A short string of up to 40 characters_

| Member | Type | Dim | Description |
|---|---|---|---|
| LEN | DINT | 0 |  |
| DATA | SINT | 40 |  |

### STRING_50
_A short string of up to 50 characters_

| Member | Type | Dim | Description |
|---|---|---|---|
| LEN | DINT | 0 |  |
| DATA | SINT | 50 |  |

### SPG_DUAL_CONTROL
_Named per-lane command and ownership lifecycle for paired campaigns._

| Member | Type | Dim | Description |
|---|---|---|---|
| Started | BIT | 0 |  |
| Ended | BIT | 0 |  |
| Empty | BIT | 0 |  |
| Grant | BIT | 0 |  |
| Abort_Purge_Complete | BIT | 0 |  |
| History_Commit_Done | BIT | 0 |  |
| BBU1_Bag_Empty | BIT | 0 |  |
| BBU2_Bag_Empty | BIT | 0 |  |
| BGD_End_PB | BIT | 0 |  |
| BGD_Transfer_PB | BIT | 0 |  |
| BGD_End_Requested | BIT | 0 |  |
| BGD_Transfer_Pending | BIT | 0 |  |


## Add-On Instruction parameters


### SPG_ALM_RST

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| ALARM | InOut | SPG_ALARM | true | Device Alarm AOI |
| SYSTEM_NUMBER | InOut | DINT | true | Device Alarm
System Number |
| ALARM_HOA_RESET_ACK | InOut | SPG_ALARM_HOA_RESET_ACK | true | Global Alarm Indication UDT |

### SPG_HOA_RST

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| HOA | InOut | SPG_HOA | true |  |
| SYSTEM_NUMBER | InOut | DINT | true |  |
| ALARM_HOA_RESET_ACK | InOut | SPG_ALARM_HOA_RESET_ACK | true |  |

### SPG_ROC

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| PROCESS_VALUE | Input | REAL | true | VALUE FROM THE PROCESS
(WEIGHT, PRESSURE, ETC) |
| DELTA_T | Input | REAL | true | AMOUNT OF TIME IN MILLISECONDS BETWEEN SAMPLES
(THIS SHOULD BE THE SAME TIME AS THE PERIODIC TASK EXECUTION TIME) |
| SAMPLE_NUM | Input | DINT | true | NUMBER OF SAMPLES TO USE TO DETERMINE RATE OF CHANGE |
| OUTPUT_SECOND | Output | REAL | false | AVERAGE RATE OF CHANGE
PER SECOND |
| OUTPUT_MINUTE | Output | REAL | false | AVERAGE RATE OF CHANGE
PER MINUTE |
| OUTPUT_HOUR | Output | REAL | false | AVERAGE RATE OF CHANGE
PER HOUR |

### SPG_SCP

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| Input | Input | REAL | true |  |
| Input_Min | Input | REAL | true |  |
| Input_Max | Input | REAL | true |  |
| Scaled_Min | Input | REAL | true |  |
| Scaled_Max | Input | REAL | true |  |
| Output | Output | REAL | true |  |

### STATE_MACHINE_TRACE

| Parameter | Usage | Type | Required | Description |
|---|---|---|---|---|
| Enable | Input | BOOL | true |  |
| Reset | Input | BOOL | true |  |
| StateWord | Input | DINT | true | Current sequence state word |
| TransitionWord | Input | DINT | true | Current sequence transition word |
| RecordStateChanges | Input | BOOL | true | Record state changes |
| RecordTransitions | Input | BOOL | true | Record newly observed nonzero transition masks |
| FreezeWhenFull | Input | BOOL | true | Stop recording after 100 records instead of wrapping |
| WriteIndex | Output | DINT | false | Array index where the next record will be written |
| RecordCount | Output | DINT | false | Number of valid records, maximum 100 |
| EventNumber | Output | DINT | false | Total number of events recorded since reset |
| Wrapped | Output | BOOL | false | Circular buffer has wrapped at least once |
| BufferFull | Output | BOOL | false | Buffer contains 100 valid records |
| EventRecorded | Output | BOOL | false | Pulses for one scan when a record is written |
| StateChanged | Output | BOOL | false | Current state differs from the previous scan |
| TransitionDetected | Output | BOOL | false | A changed, nonzero transition mask was detected |
| TraceBuffer | InOut | STATE_TRACE_EVENT | true | External trace array |