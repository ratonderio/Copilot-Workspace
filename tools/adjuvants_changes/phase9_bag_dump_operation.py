"""SOO 30 October bag-dump accumulation and explicit End Operation."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch

P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
MP='MainProgram'
def edit(r,n,old,new): P.edit_rung(MP,r,n,old,new)
def boolean(name,desc):
    return f'<Tag Name="{name}" TagType="Base" DataType="BOOL" Radix="Decimal" Constant="false" ExternalAccess="Read/Write"><Description><![CDATA[{desc}]]></Description><Data Format="L5K"><![CDATA[0]]></Data><Data Format="Decorated"><DataValue DataType="BOOL" Radix="Decimal" Value="0"/></Data></Tag>'
P.add_controller_tags('\n'.join(boolean(n,d) for n,d in [
    ('BGD_TRANSFER_PB','HMI momentary: stop source discharge and transfer the accumulated SCH02 charge.'),
    ('BGD_END_PB','HMI momentary: authorize the final prepared BGD load and end after empty and purge.'),
    ('BGD_TRANSFER_PENDING','PLC: retained request to stop source before transferring SCH02.'),
    ('BGD_END_REQUESTED','PLC: no more prepared loads after this final load; retained through partial transfers.')]))
P.add_routine(MP,'BGD_OPERATION',[
    ('[XIC(S:FS),XIC(BLENDER_XFR.TRANS.1),XIO(BLENDER_XFR.ENABLED)][OTU(BGD_TRANSFER_PENDING),OTU(BGD_END_REQUESTED)];','Reset operation intent only at campaign boundaries; never on a partial hopper transfer.'),
    ('XIC(BGD_END_PB)[XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.BGD_SOURCE_SELECTED)XIO(BLENDER_XFR.ABORT_PENDING)OTL(BGD_END_REQUESTED),OTU(BGD_END_PB)];','End authorizes the final prepared load. Existing BGD empty setting is commissioned by the customer.'),
    ('XIC(BGD_TRANSFER_PB)[XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.BGD_SOURCE_SELECTED)XIO(BLENDER_XFR.ABORT_PENDING)XIO(SCH02_EMPTY)OTL(BGD_TRANSFER_PENDING),OTU(BGD_TRANSFER_PB)];','Retain manual transfer intent while the source stops; BLENDER_XFR owns transfer-ready.'),
    ('XIC(BLENDER_XFR.SCH02_TRANSFER_READY)OTU(BGD_TRANSFER_PENDING);',None),
    ('XIC(BGD_END_REQUESTED)XIC(BLENDER_XFR.CAMPAIGN_ACTIVE)XIC(BLENDER_XFR.BGD_SOURCE_SELECTED)XIO(BLENDER_XFR.ABORT_PENDING)XIO(BLENDER_XFR.BGD_LOAD_ACTIVE)XIC(BLENDER_XFR.WEIGHTS_VALID)GT(BLENDER_XFR.BGD01_WEIGHT,BLENDER_XFR.BGD_EMPTY_WT_SP)OTL(BLENDER_XFR.BGD_LOAD_READY_PB);','End Operation is also the loading-complete authorization for the final prepared load, including a load smaller than the usual minimum.')])
edit('BLENDER_XFR',50,'SUB(', 'JSR(BGD_OPERATION,0)SUB(')
edit('BLENDER_XFR',4,'[XIO(BLENDER_XFR.BGD_SOURCE_SELECTED),GT(BLENDER_XFR.BGD_LOADS_REQUESTED,0)]','')
edit('BLENDER_XFR',53,'LT(BLENDER_XFR.BGD_LOADS_COMPLETED,BLENDER_XFR.BGD_LOADS_REQUESTED)GE(BLENDER_XFR.BGD01_WEIGHT,BLENDER_XFR.BGD_MIN_LOAD_WT_SP)',
     '[XIO(BGD_END_REQUESTED)GE(BLENDER_XFR.BGD01_WEIGHT,BLENDER_XFR.BGD_MIN_LOAD_WT_SP),XIC(BGD_END_REQUESTED)GT(BLENDER_XFR.BGD01_WEIGHT,BLENDER_XFR.BGD_EMPTY_WT_SP)]XIO(BLENDER_XFR.ABORT_PENDING)XIC(BLENDER_XFR.WEIGHTS_VALID)')
edit('BLENDER_XFR',59,'XIC(BLENDER_XFR.BGD_LOAD_MATERIAL_SEEN)', '[XIC(BLENDER_XFR.BGD_LOAD_MATERIAL_SEEN),XIC(BGD_END_REQUESTED)]XIC(BLENDER_XFR.WEIGHTS_VALID)')
edit('BLENDER_XFR',63,' ,GT(BLENDER_XFR.SCH02_WEIGHT,BLENDER_XFR.RESIDUAL_WT_SP) OTL(BLENDER_XFR.SCH02_TRANSFER_READY)','')
for nr in (69,103):
    edit('BLENDER_XFR',nr,'LT(BLENDER_XFR.BGD_LOADS_COMPLETED,BLENDER_XFR.BGD_LOADS_REQUESTED)','XIO(BGD_END_REQUESTED)')
edit('BLENDER_XFR',71,'OTE(BLENDER_XFR.SCH02_REFILL_REQUIRED)', '[XIO(BLENDER_XFR.BAG_DUMP_SELECTED),XIO(BGD_TRANSFER_PENDING)]OTE(BLENDER_XFR.SCH02_REFILL_REQUIRED)')
edit('BLENDER_XFR',73,'XIC(BLENDER_XFR.BAG_DUMP_SELECTED) XIC(X01SCH02_LS_LSH.High_TMR.DN)',
     'XIC(BLENDER_XFR.BAG_DUMP_SELECTED)[XIC(X01SCH02_LS_LSH.High_TMR.DN),XIC(BGD_TRANSFER_PENDING)]XIO(BLENDER_XFR.SCH02_BGD_REFILL)')
for nr in (75,85):
    edit('BLENDER_XFR',nr,'GE(BLENDER_XFR.BGD_LOADS_COMPLETED,BLENDER_XFR.BGD_LOADS_REQUESTED)',
         'XIC(BGD_END_REQUESTED)XIC(BLENDER_XFR.WEIGHTS_VALID)LE(BLENDER_XFR.BGD01_WEIGHT,BLENDER_XFR.BGD_EMPTY_WT_SP)')
edit('SIM_HMI_SESSION',6,'LT(BLENDER_XFR.BGD_LOADS_COMPLETED,BLENDER_XFR.BGD_LOADS_REQUESTED)','XIO(BGD_END_REQUESTED)')
# The autonomous legacy harness still has a fixed test budget, but it must not
# interpret operator accumulation past that budget as a plant failure.
P.edit_rung('Mapping','SIM_TEST_ASSERT',4,'XIC(SIM_PLANT.Active)','XIC(SIM_PLANT.Active)XIO(SIM_HMI_ACTIVE)')
P.save()
print('Bag-dump operation applied; four new BOOL tags require offline import/verify.')
