"""Indexed campaign instances with a single physical convey owner.

Run once after phase9. Retains original rung numbers in the reusable lane engine
for comparison with BLENDER_XFR; excludes autonomous SIM helpers and trace AOI.
"""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch

ROOT=Path(__file__).resolve().parents[2]
P=Patch(ROOT/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
assert '<Tag Name="DUAL_ACTIVE"' not in P.text, 'phase10 already applied'
MP='MainProgram'
I='DUAL_INDEX'
C=f'DUAL_CAMPAIGN[{I}]'
L=f'DUAL_LAST_BAG[{I}]'
S=f'DUAL_COMMAND[{I}]'
K=f'DUAL_CONTROL[{I}]'

def scalar(name,dt,value=0,desc=''):
    return f'<Tag Name="{name}" TagType="Base" DataType="{dt}" Radix="Decimal" Constant="false" ExternalAccess="Read/Write"><Description><![CDATA[{desc}]]></Description><Data Format="L5K"><![CDATA[{value}]]></Data><Data Format="Decorated"><DataValue DataType="{dt}" Radix="Decimal" Value="{value}"/></Data></Tag>'

def array_clone(old,new):
    a,b=P.tag_span(old); block=P.text[a:b]; root=ET.fromstring(block)
    dt=root.get('DataType')
    raw=root.find('Data[@Format="L5K"]').text.strip()
    dec=root.find('Data[@Format="Decorated"]')
    struct=ET.tostring(dec[0],encoding='unicode')
    return (f'<Tag Name="{new}" TagType="Base" DataType="{dt}" Dimensions="2" Constant="false" ExternalAccess="Read/Write">'
            f'<Description><![CDATA[Paired campaigns: index 0 SCH01 to Blender 7; index 1 SCH02 to Blender 8. Separate {old} context.]]></Description>'
            f'<Data Format="L5K"><![CDATA[[{raw},{raw}]]]></Data><Data Format="Decorated"><Array DataType="{dt}" Dimensions="2">'
            +''.join(f'<Element Index="[{i}]">{struct}</Element>' for i in (0,1))+'</Array></Data></Tag>')

fields=['Started','Ended','Empty','Grant','Abort_Purge_Complete','History_Commit_Done',
        'BBU1_Bag_Empty','BBU2_Bag_Empty','BGD_End_PB','BGD_Transfer_PB','BGD_End_Requested','BGD_Transfer_Pending']
members=[]
for i,f in enumerate(fields):
    host=f'ZZDUAL{i//8}'
    if i%8==0: members.append(f'<Member Name="{host}" DataType="SINT" Dimension="0" Radix="Decimal" Hidden="true" ExternalAccess="Read/Write"/>')
    members.append(f'<Member Name="{f}" DataType="BIT" Dimension="0" Radix="Decimal" Hidden="false" Target="{host}" BitNumber="{i%8}" ExternalAccess="Read/Write"/>')
P.add_datatype('<DataType Name="SPG_DUAL_CONTROL" Family="NoFamily" Class="User"><Description><![CDATA[Named per-lane command and ownership lifecycle for paired campaigns.]]></Description><Members>'+''.join(members)+'</Members></DataType>')
dec='<Structure DataType="SPG_DUAL_CONTROL">'+''.join(f'<DataValueMember Name="{f}" DataType="BOOL" Value="0"/>' for f in fields)+'</Structure>'
P.add_controller_tags('<Tag Name="DUAL_CONTROL" TagType="Base" DataType="SPG_DUAL_CONTROL" Dimensions="2" Constant="false" ExternalAccess="Read/Write"><Data Format="L5K"><![CDATA[[[0,0],[0,0]]]]></Data><Data Format="Decorated"><Array DataType="SPG_DUAL_CONTROL" Dimensions="2">'+''.join(f'<Element Index="[{i}]">{dec}</Element>' for i in (0,1))+'</Array></Data></Tag>')
for old,new in [('BLENDER_XFR','DUAL_CAMPAIGN'),('LAST_BAG','DUAL_LAST_BAG'),('SPG_BLP_XFR','DUAL_COMMAND'),('BLENDER_XFR_HISTORY_WORK','DUAL_HISTORY_WORK')]:
    P.add_controller_tags(array_clone(old,new))
for n,t,v,d in [('DUAL_ACTIVE','BOOL',0,'PLC: paired operation owns production; Exit only after both lanes end.'),
                ('DUAL_SETUP_PB','BOOL',0,'HMI momentary: confirm both fixed routes and freeze paired setup.'),
                ('DUAL_EXIT_PB','BOOL',0,'HMI momentary: return to single-campaign mode after both lanes end or before either starts.'),
                ('DUAL_SETUP_REJECTED','BOOL',0,'PLC: setup/exit rejected because ownership or idle conditions were not met.'),
                ('DUAL_BGD_SELECTED','BOOL',0,'PLC: lane 2 source selection frozen at paired setup.'),
                ('DUAL_INDEX','DINT',0,'PLC routine index: 0 SCH01, 1 SCH02; assigned immediately before each lane call.'),
                ('DUAL_OWNER','DINT',0,'PLC shared convey owner: 0 none, 1 SCH01, 2 SCH02; retained through interrupted transfer.'),
                ('DUAL_NEXT','DINT',1,'PLC next convey turn; an unready or paused active lane retains its turn.')]:
    P.add_controller_tags(scalar(n,t,v,d))

mapping={'BLENDER_XFR_HISTORY_COMMIT_DONE':K+'.History_Commit_Done',
         'BLENDER_XFR_HISTORY_WORK':f'DUAL_HISTORY_WORK[{I}]','ABORT_PURGE_COMPLETE':K+'.Abort_Purge_Complete',
         'BBU1_Bag_Empty':K+'.BBU1_Bag_Empty','BBU2_Bag_Empty':K+'.BBU2_Bag_Empty',
         'BGD_END_PB':K+'.BGD_End_PB','BGD_TRANSFER_PB':K+'.BGD_Transfer_PB',
         'BGD_END_REQUESTED':K+'.BGD_End_Requested','BGD_TRANSFER_PENDING':K+'.BGD_Transfer_Pending',
         'CAMPAIGN_HOPPERS_EMPTY':K+'.Empty','BLENDER_XFR':C,'LAST_BAG':L,'SPG_BLP_XFR':S}
pat=re.compile(r'\b('+ '|'.join(sorted(mapping,key=len,reverse=True))+r')\b')
def transform(text): return pat.sub(lambda m:mapping[m.group()],text)
def source_rungs(name):
    a,b=P._routine_span(MP,name)
    r=ET.fromstring(P.text[a:b])
    return [(x.findtext('Text').strip(),x.findtext('Comment')) for x in r.findall('./RLLContent/Rung')]

lane=[]
for n,(text,comment) in enumerate(source_rungs('BLENDER_XFR')):
    if n>145: break
    if n==144: text='NOP();'; comment='Per-lane history and state remain visible in DUAL_CAMPAIGN[index]; no shared trace writer.'
    if n==0: text=text.replace('[XIC(S:FS) ,XIC(SPG_BLP_XFR.SEQ_RST_PB) ]','XIC(SPG_BLP_XFR.SEQ_RST_PB)')
    if n in (91,92,93,94):
        text=text.replace('MOVE(',f'XIC({K}.Grant)MOVE(',1)
    if n==8: text=text.replace('OTE(BLENDER_XFR.TRANS.1)',f'XIO({K}.Started)XIO({K}.Ended)OTE(BLENDER_XFR.TRANS.1)')
    if n==50: text=text.replace('JSR(BGD_OPERATION,0)','JSR(DUAL_BGD_OPERATION,0)')
    lane.append((transform(text),'\n'.join(line.rstrip() for line in comment.split('\n')) if comment else comment))
P.add_routine(MP,'DUAL_LANE',lane)
last=[]
for n,(text,comment) in enumerate(source_rungs('LAST_BAG')):
    if n==0: text=text.replace('[XIC(S:FS) ,XIO(BLENDER_XFR.ENABLED) ]','XIO(BLENDER_XFR.ENABLED)')
    last.append((transform(text),comment))
P.add_routine(MP,'DUAL_LAST_BAG',last)
bgd=[]
for n,(text,comment) in enumerate(source_rungs('BGD_OPERATION')):
    if n==0: text=text.replace('XIC(S:FS),','')
    bgd.append((transform(text),comment))
P.add_routine(MP,'DUAL_BGD_OPERATION',bgd)

# Derive settings from the real UDT, avoiding guessed members. Copy only
# commissioned setpoints, never live state/history, at paired setup.
root=ET.fromstring(P.text)
udt=root.find('.//DataType[@Name="SPG_BLENDER_XFR"]')
settings=[m.get('Name') for m in udt.findall('./Members/Member') if m.get('Name').endswith('_SP')]
setup=[]
for i in (0,1):
    cc=f'DUAL_CAMPAIGN[{i}]'; ss=f'DUAL_COMMAND[{i}]'; kk=f'DUAL_CONTROL[{i}]'; ll=f'DUAL_LAST_BAG[{i}]'
    setup += [f'MOVE(1,{cc}.STATES)',f'OTU({cc}.ENABLED)',f'MOVE(1,{ss}.STATES)',f'CLR({ss}.TRANS)',f'OTU({ss}.Paused)',
              f'OTU({kk}.Started)',f'OTU({kk}.Ended)',f'OTU({kk}.History_Commit_Done)',f'OTU({kk}.BGD_End_Requested)',f'OTU({kk}.BGD_Transfer_Pending)']
    setup += [f'MOVE(BLENDER_XFR.{s},{cc}.{s})' for s in settings]
    setup += [f'MOVE(LAST_BAG.{s},{ll}.{s})' for s in ('Max_Qty_SP','Cutoff_SP','Settle_Time_SP','Tolerance_SP')]
    setup += [f'MOVE(0,{ll}.Phase)',f'OTL({cc}.HOSE_LINEUP_CONFIRMED)',f'MOVE({1 if i==0 else 5},{cc}.HOSE_LINEUP_CONFIRMED_CONFIG)']
ready='XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable)XIO(CIP_BDR01_VESSEL_OPEN)XIO(CIP_BDR02_VESSEL_OPEN)[XIC(SPG_BLP_XFR.STATES.0),XIC(SPG_BLP_XFR.STATES.1)][XIO(DUAL_ACTIVE)XIO(BLENDER_XFR.ENABLED),XIC(DUAL_ACTIVE)XIC(DUAL_CONTROL[0].Ended)XIC(DUAL_CONTROL[1].Ended)]'
control=[
 ('XIC(DUAL_SETUP_PB)OTL(DUAL_SETUP_REJECTED);',None),
 ('XIC(DUAL_SETUP_PB)'+ready+'['+','.join(setup)+',MOVE(0,DUAL_OWNER),MOVE(1,DUAL_NEXT),XIC(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED)OTL(DUAL_BGD_SELECTED),XIO(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED)OTU(DUAL_BGD_SELECTED),OTL(DUAL_ACTIVE),OTU(DUAL_SETUP_REJECTED)];','Both fixed hose routes are confirmed by Setup. All per-lane history is retained; no paired setup while either previous lane is unfinished.'),
 ('XIC(DUAL_SETUP_PB)OTU(DUAL_SETUP_PB);',None),
 ('XIC(DUAL_EXIT_PB)XIC(DUAL_ACTIVE)[XIC(DUAL_CONTROL[0].Ended)XIC(DUAL_CONTROL[1].Ended),XIO(DUAL_CONTROL[0].Started)XIO(DUAL_CONTROL[1].Started)]EQ(DUAL_OWNER,0)[OTU(DUAL_ACTIVE),MOVE(1,BLENDER_XFR.STATES),OTU(BLENDER_XFR.ENABLED),CLR(BLENDER_XFR.ACTIVE_CONVEY_HOPPER),OTU(BLENDER_XFR.SCH01_REFILL),OTU(BLENDER_XFR.SCH02_REFILL),OTU(BLENDER_XFR.SCH02_BGD_REFILL),OTU(SPG_BLP_XFR.Enabled)];','Exit releases production ownership only after the pair ends, or before either lane starts.'),
 ('XIC(DUAL_EXIT_PB)OTU(DUAL_EXIT_PB);',None),
 ('XIC(DUAL_ACTIVE)[OTU(SPG_BLP_XFR.Start_PB),OTU(SPG_BLP_XFR.Stop_PB),OTU(SPG_BLP_XFR.Pause_PB),OTU(SPG_BLP_XFR.Resume_PB),OTU(SPG_BLP_XFR.Abort_PB),OTU(SPG_BLP_XFR.Accept_PB),OTU(SPG_BLP_XFR.SEQ_RST_PB)];','Paired mode accepts each lane command through DUAL_COMMAND[index]; legacy single-campaign commands cannot reset the shared owner.'),
 ('XIC(S:FS)XIC(DUAL_ACTIVE)['+','.join(f'XIC(DUAL_CAMPAIGN[{i}].ENABLED)[OTL(DUAL_CAMPAIGN[{i}].CAMPAIGN_PAUSED),OTL(DUAL_COMMAND[{i}].Paused)]' for i in (0,1))+'];','Power return retains paired context and route ownership, inhibits feed and requires operator Continue.')]
for i in (0,1):
    control.append((f'XIC(DUAL_ACTIVE)XIO(DUAL_CONTROL[{i}].Started)XIO(DUAL_CONTROL[{i}].Ended)XIC(DUAL_COMMAND[{i}].Abort_PB)OTL(DUAL_CAMPAIGN[{i}].ABORT_PENDING);','An unstarted paired lane can be cancelled using the same Abort/Accept handshake.'))
    control.append((f'XIC(DUAL_ACTIVE)XIO(DUAL_CONTROL[{i}].Started)XIC(DUAL_CAMPAIGN[{i}].ABORT_PENDING)NE(DUAL_CAMPAIGN[{i}].ABORT_REASON,0)[OTL(DUAL_CONTROL[{i}].Ended),OTU(DUAL_CAMPAIGN[{i}].ABORT_PENDING)];','No production campaign was started, so cancellation has no material/history commit.'))
P.add_routine(MP,'DUAL_MODE_CONTROL',control)

pre=[]
for i in (0,1):
    n=i+1; cc=f'DUAL_CAMPAIGN[{i}]'; kk=f'DUAL_CONTROL[{i}]'; ss=f'DUAL_COMMAND[{i}]'
    pre.append((f'[MOVE({n},{cc}.BLENDER_CONFIG),MOVE({1 if i==0 else 5},{cc}.CONVEY_CONFIG),'+
                f'OTE({cc}.SCH0{n}_SELECTED),OTU({cc}.SCH0{2 if n==1 else 1}_SELECTED),OTE({cc}.BDR0{n}_SELECTED),OTU({cc}.BDR0{2 if n==1 else 1}_SELECTED),'+
                ','.join(f'MOVE(BLENDER_XFR.{h}_WEIGHT,{cc}.{h}_WEIGHT)' for h in ('SCH01','SCH02','BGD01'))+'];','Fixed lane routing; weights remain written by the existing scale routines.'))
    pre.append((f'XIC(SCH0{n}_EMPTY)OTE({kk}.Empty);',None))
    pre.append((f'XIC(HOSE_SCH0{n}_AT_BDR0{n}_OK)OTE({cc}.SCH0{n}_CONNECTED);',None))
    pre.append((f'[XIC({cc}.BDR01_SELECTED),XIC({cc}.BDR02_SELECTED)]OTE({cc}.CUST_INTERLOCK);','Same destination-valid interlock as UTILITY r22, evaluated independently for each fixed lane.'))
    pre.append((f'EQ(DUAL_OWNER,{n})[MOVE(SPG_BLP_XFR.STATES,{ss}.STATES),MOVE(SPG_BLP_XFR.TRANS,{ss}.TRANS)];',None))
    pre.append((f'NE(DUAL_OWNER,{n})[MOVE(1,{ss}.STATES),CLR({ss}.TRANS)];','Only the granted lane receives physical convey completion/fault events.'))
pre += [('OTU(DUAL_CAMPAIGN[0].BAG_DUMP_SELECTED);',None),('XIC(DUAL_BGD_SELECTED)OTE(DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED);',None)]
P.add_routine(MP,'DUAL_PRE',pre)

dispatch=[]
for i in (0,1):
    n=i+1; cc=f'DUAL_CAMPAIGN[{i}]'; kk=f'DUAL_CONTROL[{i}]'
    dispatch.append((f'EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,{n})XIC({kk}.Ended)MOVE({2 if n==1 else 1},DUAL_NEXT);','An ended lane is skipped; paused or not-started lanes retain their turn.'))
    dispatch.append((f'EQ(DUAL_OWNER,0)EQ(DUAL_NEXT,{n})XIC({cc}.ENABLED)XIO({cc}.CAMPAIGN_PAUSED)XIC({cc}.SCH0{n}_TRANSFER_READY)[XIC(SPG_BLP_XFR.STATES.0),XIC(SPG_BLP_XFR.STATES.1)]MOVE({n},DUAL_OWNER);',None))
for i in (0,1):
    n=i+1; cc=f'DUAL_CAMPAIGN[{i}]'; kk=f'DUAL_CONTROL[{i}]'
    dispatch.append((f'EQ(DUAL_OWNER,{n})OTE({kk}.Grant);',None))
    dispatch.append((f'MOVE({i},DUAL_INDEX)JSR(DUAL_LAST_BAG,0)JSR(DUAL_LANE,0);','One indexed engine owns each context; index is explicit immediately before both calls.'))
    dispatch.append((f'XIC({cc}.TRANS.1)OTL({kk}.Started);',None))
    dispatch.append((f'XIC({kk}.Started)XIC({cc}.STATES.0)XIO({cc}.ENABLED)OTL({kk}.Ended);',None))
    dispatch.append((f'EQ(DUAL_OWNER,{n})[XIC({kk}.Ended),XIC({cc}.TRANS.7)XIO({cc}.SCH0{n}_TRANSFER_READY)][MOVE(0,DUAL_OWNER),MOVE({2 if n==1 else 1},DUAL_NEXT)];','Release only after emptied convey/purge/accounting or terminal abort. Partial/interrupted transfer keeps the route.'))
# Map source demand independently. Existing device OTE writers remain unchanged.
dispatch += [
 ('[XIC(DUAL_CAMPAIGN[0].SCH01_REFILL)OTE(BLENDER_XFR.SCH01_REFILL),XIC(DUAL_CAMPAIGN[1].SCH02_REFILL)OTE(BLENDER_XFR.SCH02_REFILL),XIC(DUAL_CAMPAIGN[1].SCH02_BGD_REFILL)OTE(BLENDER_XFR.SCH02_BGD_REFILL)];',None),
 ('[XIC(DUAL_CAMPAIGN[0].START_DUST_COLLECTION),XIC(DUAL_CAMPAIGN[1].START_DUST_COLLECTION)]OTE(BLENDER_XFR.START_DUST_COLLECTION);',None),
 ('[XIC(DUAL_CAMPAIGN[1].BGD_LOAD_ACTIVE)OTE(BLENDER_XFR.BGD_LOAD_ACTIVE),XIC(DUAL_BGD_SELECTED)OTE(BLENDER_XFR.BAG_DUMP_SELECTED),MOVE(DUAL_CAMPAIGN[1].BGD_EMPTY_WT_SP,BLENDER_XFR.BGD_EMPTY_WT_SP)];',None),
    ('[MOVE(2,BLENDER_XFR.STATES),OTE(BLENDER_XFR.ENABLED),CLR(BLENDER_XFR.ACTIVE_CONVEY_HOPPER),OTU(BLENDER_XFR.CAMPAIGN_PAUSED),OTU(BLENDER_XFR.ABORT_PENDING),OTU(BLENDER_XFR.CONVEY_RECOVERY_REQUIRED),OTU(BLENDER_XFR.CONFIG_VALID),OTU(BLENDER_XFR.HOSE_LINEUP_CONFIRMED),OTU(BLENDER_XFR.SCH01_SELECTED),OTU(BLENDER_XFR.SCH02_SELECTED),OTU(ABORT_PURGE_COMPLETE),OTU(SPG_BLP_XFR.Enabled),OTU(SPG_BLP_XFR.Paused)];','Paired mode holds production ownership while either lane is pending, even between physical convey grants.')]
for i in (0,1):
    n=i+1
    for member in (f'BBU0{n}_BAG_ACTIVE',f'BBU0{n}_BAG_CHANGE_REQUIRED',f'BBU0{n}_NO_FLOW'):
        dispatch.append((f'XIC(DUAL_CAMPAIGN[{i}].{member})OTE(BLENDER_XFR.{member});','Per-source status for existing devices and SIM plant.'))
dispatch.append(('[XIC(DUAL_CAMPAIGN[0].CAMPAIGN_ACTIVE),XIC(DUAL_CAMPAIGN[1].CAMPAIGN_ACTIVE)]OTE(BLENDER_XFR.CAMPAIGN_ACTIVE);',None))
for i in (0,1):
    n=i+1; cc=f'DUAL_CAMPAIGN[{i}]'; ss=f'DUAL_COMMAND[{i}]'
    vals=['STATES','ACTIVE_CONVEY_HOPPER','CAMPAIGN_PAUSED','ABORT_PENDING','ABORT_REASON','CONVEY_RECOVERY_REQUIRED','CONFIG_VALID','BLENDER_CONFIG','CONVEY_CONFIG','HOSE_LINEUP_CONFIRMED','HOSE_LINEUP_CONFIRMED_CONFIG','SCH01_SELECTED','SCH02_SELECTED']
    # MOVE is valid for scalar BOOL as well as integer data in the source's
    # controller revision, but explicit XIC/OTE preserves established BOOL style.
    bools={'CAMPAIGN_PAUSED','ABORT_PENDING','CONVEY_RECOVERY_REQUIRED','CONFIG_VALID','HOSE_LINEUP_CONFIRMED','SCH01_SELECTED','SCH02_SELECTED'}
    actions=[f'XIC({cc}.{v})OTE(BLENDER_XFR.{v})' if v in bools else f'MOVE({cc}.{v},BLENDER_XFR.{v})' for v in vals]
    actions += [f'XIC({ss}.Enabled)OTE(SPG_BLP_XFR.Enabled)',f'XIC({ss}.Paused)OTE(SPG_BLP_XFR.Paused)',f'XIC(DUAL_CONTROL[{i}].Abort_Purge_Complete)OTE(ABORT_PURGE_COMPLETE)']
    # Conditional OTEs in two owner branches would clear the other lane. Use
    # latch/unlatch of already cleared facade bits within the selected branch.
    actions=[a.replace(')OTE(',')OTL(') for a in actions]
    dispatch.append((f'EQ(DUAL_OWNER,{n})['+','.join(actions)+'];','Physical facade follows the retained owner; independent context/history is never copied over single-campaign history.'))
dispatch += [('EQ(DUAL_OWNER,1)XIC(DUAL_CAMPAIGN[0].STATES.3)OTE(CONVEY_LANE1_CALL);',None),
             ('EQ(DUAL_OWNER,2)XIC(DUAL_CAMPAIGN[1].STATES.4)OTE(CONVEY_LANE2_CALL);',None),
             ('XIC(BLENDER_XFR.CAMPAIGN_PAUSED)OTE(OP_PAUSED);',None),
             ('XIC(DUAL_CAMPAIGN[0].WEIGHTS_VALID)XIC(DUAL_CAMPAIGN[1].WEIGHTS_VALID)OTE(BLENDER_XFR.WEIGHTS_VALID);','Maintain the existing UTILITY valid-empty indications from current scale validity in paired mode.')]
P.add_routine(MP,'DUAL_DISPATCH',dispatch)

# Both fixed routes remain independently available to lane readiness while
# UTILITY's single destination is the active physical owner.
for nr,route in [(7,1),(10,2)]:
    text=P.get_rung(MP,'UTILITY',nr)
    text=text.replace('[XIC(HOSE_SWITCHES_INSTALLED)', '[XIC(DUAL_ACTIVE)XIO(HOSE_SWITCHES_INSTALLED),XIC(HOSE_SWITCHES_INSTALLED)',1)
    P.set_rung(MP,'UTILITY',nr,text)
P.edit_rung(MP,'MainRoutine',0,'JSR(aa_SIM_TEST_PRE,0);','JSR(aa_SIM_TEST_PRE,0)JSR(DUAL_MODE_CONTROL,0);')
P.set_rung(MP,'MainRoutine',1,'[XIO(DUAL_ACTIVE)JSR(LAST_BAG,0),XIC(DUAL_ACTIVE)JSR(DUAL_PRE,0)];')
P.set_rung(MP,'MainRoutine',3,'[XIO(DUAL_ACTIVE)JSR(BLENDER_XFR,0),XIC(DUAL_ACTIVE)JSR(DUAL_DISPATCH,0)];')
P.save()
print('Dual campaign candidate written. Regenerate and validate before use.')
