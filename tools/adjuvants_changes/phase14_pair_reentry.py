"""Clear terminal transition at new paired setup; unlock ended-pair material edits."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch
P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
for i,nr in [(0,0),(1,6)]:
    P.edit_rung('MainProgram','DUAL_MODE_CONTROL',1,f'MOVE(1,DUAL_CAMPAIGN[{i}].STATES)',f'CLR(DUAL_CAMPAIGN[{i}].TRANS)MOVE(1,DUAL_CAMPAIGN[{i}].STATES)')
    old=P.get_rung('MainProgram','DUAL_PRE',nr)
    restore=f'CPS(DUAL_HISTORY_WORK[{i}].CAMPAIGN_MATERIAL,DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL,1)'
    assert old.startswith(restore)
    P.set_rung('MainProgram','DUAL_PRE',nr,'[[XIO(DUAL_CONTROL[0].Ended),XIO(DUAL_CONTROL[1].Ended)]'+restore+','+old[len(restore):-1]+'];',comment='Freeze material while either paired lane is unfinished; after both end the engineer may enter the next pair. Fixed route and weight mapping continue every scan.')
P.set_rung('MainProgram','DUAL_PRE',13,'[XIO(DUAL_CONTROL[0].Ended),XIO(DUAL_CONTROL[1].Ended)][XIC(DUAL_BGD_SELECTED)OTL(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED),XIO(DUAL_BGD_SELECTED)OTU(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED)];',expect='XIC(DUAL_BGD_SELECTED)OTE(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED);',comment='Keep lane 2 source fixed until both campaigns end; allow next-pair source selection before Setup.')
# Retain the old SPG comment, removing its trailing blank exposed by the diff.
P.text=P.text.replace('BLP_XFR STATE 1 & BLP_XFR Enabled & BLENDER_XFR STATE 3 or STATE 4 & \n','BLP_XFR STATE 1 & BLP_XFR Enabled & BLENDER_XFR STATE 3 or STATE 4 &\n')
P.save()
print('New paired setup clears previous terminal transitions before lane evaluation.')
