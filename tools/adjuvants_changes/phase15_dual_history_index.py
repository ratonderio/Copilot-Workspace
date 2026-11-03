"""DUAL_LANE r135: remove nested array subscripts rejected by Studio verify.

Logix does not accept an array reference inside another subscript
(DUAL_CAMPAIGN[DUAL_INDEX].CAMPAIGN_HISTORY[DUAL_CAMPAIGN[DUAL_INDEX].CAMPAIGN_INDEX]).
Copy the lane's CAMPAIGN_INDEX into a scalar DINT in the same rung and index
with that, matching the single-lane BLENDER_XFR r135 pattern. r134 still clamps
the source index to 0..99 before this rung.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch
P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
assert '<Tag Name="DUAL_HISTORY_INDEX"' not in P.text, 'phase15 already applied'
MP,R,N='MainProgram','DUAL_LANE',135
C='DUAL_CAMPAIGN[DUAL_INDEX]'
nested=f'{C}.CAMPAIGN_HISTORY[{C}.CAMPAIGN_INDEX'
old=P.get_rung(MP,R,N)
head=f'XIC({C}.STATES.6)XIO(DUAL_CONTROL[DUAL_INDEX].History_Commit_Done)'
assert old.startswith(head) and old.count(nested)==2, old[:200]
new=head+f'MOVE({C}.CAMPAIGN_INDEX,DUAL_HISTORY_INDEX)'+old[len(head):]
new=new.replace(nested,f'{C}.CAMPAIGN_HISTORY[DUAL_HISTORY_INDEX')
P.set_rung(MP,R,N,new,expect=old)
desc='DUAL_LANE r135 scratch: copy of DUAL_CAMPAIGN[DUAL_INDEX].CAMPAIGN_INDEX used as the CAMPAIGN_HISTORY subscript (Logix rejects nested array subscripts). Written and read only in that rung.'
P.add_controller_tags(f'<Tag Name="DUAL_HISTORY_INDEX" TagType="Base" DataType="DINT" Radix="Decimal" Constant="false" ExternalAccess="Read/Write"><Description><![CDATA[{desc}]]></Description><Data Format="L5K"><![CDATA[0]]></Data><Data Format="Decorated"><DataValue DataType="DINT" Radix="Decimal" Value="0"/></Data></Tag>')
P.save()
print('DUAL_LANE r135 now indexes CAMPAIGN_HISTORY through scalar DUAL_HISTORY_INDEX.')
