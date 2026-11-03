"""Corrections established by expanded cleaning/paired validation.

Retain physical output owners. Freeze material in the existing history workspace;
adapt only the HMI simulation load command for the indexed BGD campaign.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch
P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
for name in ('X01BLP01','X01FAN01'):
    P.edit_rung('Devices',name,4,'XIC(CIP_DRY.STATES.3)','XIC(CIP_DRY.STATES.3)XIC(CIP_DRY.CIRCUIT_VALVES_OK)EQ(CIP_DRY.Fault_Code,0)XIO(CIP_DRY_STOP_REQUESTED)')
for i,nr in [(0,0),(1,6)]:
    capture=f'CPS(DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL,DUAL_HISTORY_WORK[{i}].CAMPAIGN_MATERIAL,1)'
    P.edit_rung('MainProgram','DUAL_MODE_CONTROL',1,f'MOVE(1,DUAL_CAMPAIGN[{i}].STATES)',capture+f'MOVE(1,DUAL_CAMPAIGN[{i}].STATES)')
    old=P.get_rung('MainProgram','DUAL_PRE',nr)
    P.set_rung('MainProgram','DUAL_PRE',nr,f'CPS(DUAL_HISTORY_WORK[{i}].CAMPAIGN_MATERIAL,DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL,1)'+old,comment='Fixed route and material identity retained from accepted paired setup; scale weights remain owned by existing device routines.')
old=P.get_rung('MainProgram','SIM_HMI_SESSION',6)
old=old.replace('XIC(BLENDER_XFR.BGD_SOURCE_SELECTED)','[XIO(DUAL_ACTIVE)XIC(BLENDER_XFR.BGD_SOURCE_SELECTED),XIC(DUAL_ACTIVE)XIC(DUAL_CAMPAIGN[1].BGD_SOURCE_SELECTED)]')
old=old.replace('XIO(BGD_END_REQUESTED)','[XIO(DUAL_ACTIVE)XIO(BGD_END_REQUESTED),XIC(DUAL_ACTIVE)XIO(DUAL_CONTROL[1].BGD_End_Requested)]')
old=old.replace('GT(SIM_ACTIVE_CASE.BGD_Load_Mass,BLENDER_XFR.BGD_MIN_LOAD_WT_SP)','[XIO(DUAL_ACTIVE)GT(SIM_ACTIVE_CASE.BGD_Load_Mass,BLENDER_XFR.BGD_MIN_LOAD_WT_SP),XIC(DUAL_ACTIVE)GT(SIM_ACTIVE_CASE.BGD_Load_Mass,DUAL_CAMPAIGN[1].BGD_MIN_LOAD_WT_SP)]')
P.set_rung('MainProgram','SIM_HMI_SESSION',6,old,comment='SIM only: place one prepared BGD load for the active single or paired source. Load Ready remains an explicit operator command to that campaign.')
P.save()
print('Dry proof/fault motor gates, paired material lock, and paired BGD SIM loading applied.')
