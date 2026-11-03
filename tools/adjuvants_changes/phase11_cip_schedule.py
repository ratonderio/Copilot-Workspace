"""SOO October 30 cleaning matrix, fixed pair order, controlled stops.

Manual water valves use existing acknowledgments. No fictitious valve feedback
is created: installed ZSO/ZSC tags are used, otherwise command-only checks are
explicitly annotated and require the documented physical validation.
"""
from pathlib import Path
import sys,re,xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch
P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
assert '<Tag Name="CIP_LINE_DRY_RELEASED"' not in P.text
MP='MainProgram'; DP='Devices'
def setr(n,text,comment): P.set_rung(MP,'SPG_CIP',n,text,comment=comment)
def edit(n,old,new): P.edit_rung(MP,'SPG_CIP',n,old,new)
def dev(name,old,new,n=4): P.edit_rung(DP,name,n,old,new)
for name,dt,desc in [
 ('CIP_WET_STOP_REQUESTED','BOOL','PLC: retain wet Stop through manual Water Off and draining.'),
 ('CIP_DRY_STOP_REQUESTED','BOOL','PLC: retain dry Stop until blower feedback is off; hold the outlet meanwhile.'),
 ('CIP_LINE_DRY_RELEASED','BOOL','Engineering release after confirming the line-drying hopper backflow path. Default off; not a position-proof substitute.'),
 ('CIP_ALK03_SPEED_SP','REAL','Commissioned SCH01 rotary-valve cleaning speed in Hz; positive value required for hopper CIP/DRY.'),
 ('CIP_ALK04_SPEED_SP','REAL','Commissioned SCH02 rotary-valve cleaning speed in Hz; positive value required for hopper CIP/DRY.')]:
 radix='Float' if dt=='REAL' else 'Decimal'
 P.add_controller_tags(f'<Tag Name="{name}" TagType="Base" DataType="{dt}" Radix="{radix}" Constant="false" ExternalAccess="Read/Write"><Description><![CDATA[{desc}]]></Description><Data Format="L5K"><![CDATA[0]]></Data><Data Format="Decorated"><DataValue DataType="{dt}" Radix="{radix}" Value="0"/></Data></Tag>')

order=[('SCH01',1),('BDR01_Line',3),('SCH02',2),('BDR02_Line',4)]
for prefix,n in [('CIP_MODE',4),('CIP_DRY',42)]:
 legs=[]
 for j,(field,circuit) in enumerate(order):
  leg=''.join(f'[XIO({prefix}.All_Circuits_Run)XIO({prefix}.{prev}_Include),XIC({prefix}.{prev}_Done)]' for prev,_ in order[:j])
  leg+=f'[XIC({prefix}.All_Circuits_Run),XIC({prefix}.{field}_Include)]XIO({prefix}.{field}_Done)MOVE({circuit},{prefix}.ACTIVE_CIRCUIT)'
  legs.append(leg)
 setr(n,f'XIC({prefix}.STATES.1)XIC({prefix}.Enable)['+','.join(legs)+f']OTE({prefix}.TRANS.2);','SOO fixed pair order: SCH01, Blender 7 line, SCH02, Blender 8 line. All Circuits means four sequential circuits, never simultaneous airflow/water paths.')
 for field,airlock in [('SCH01','03'),('SCH02','04')]:
  availability=2 if prefix=='CIP_MODE' else 40
  old=f'OTE({prefix}.Available)'
  edit(availability,old,f'[XIO({prefix}.All_Circuits_Select)XIO({prefix}.{field}_Include),GT(CIP_ALK{airlock}_SPEED_SP,0.0)]'+old)
 edit(2 if prefix=='CIP_MODE' else 40,f'OTE({prefix}.Available)',f'XIC(BLENDER_XFR.WEIGHTS_VALID)OTE({prefix}.Available)')
edit(40,'OTE(CIP_DRY.Available)','[XIO(CIP_DRY.All_Circuits_Select)XIO(CIP_DRY.BDR01_Line_Include)XIO(CIP_DRY.BDR02_Line_Include),XIC(CIP_LINE_DRY_RELEASED)]OTE(CIP_DRY.Available)')
edit(18,'XIC(CIP_MODE.STATES.2) XIO(CIP_MODE.TIMERS[0].DN)','XIC(CIP_MODE.STATES.2) XIO(CIP_MODE.CIRCUIT_VALVES_OK)')
edit(47,'XIC(CIP_DRY.STATES.2) XIO(CIP_DRY.TIMERS[0].DN)','XIC(CIP_DRY.STATES.2) XIO(CIP_DRY.CIRCUIT_VALVES_OK)')

# Keep wet Stop in the existing drain state until water is acknowledged off and
# the drain period and final closure complete. Faults request the same action.
old=P.get_rung(MP,'SPG_CIP',1)
old=old.replace(' ,XIC(CIP_MODE.Stop_PB)','')
old=old.replace(' ]OTE(CIP_MODE.TRANS.0)',',XIC(CIP_WET_STOP_REQUESTED)XIC(CIP_MODE.STATES.5)XIC(CIP_MODE.WATER_OFF_OK)XIC(CIP_MODE.DRAIN_TIME_DONE)XIC(CIP_MODE.DRAIN_VALVES_CLOSED_OK)]OTE(CIP_MODE.TRANS.0)')
setr(1,'[[XIC(CIP_MODE.Stop_PB),NE(CIP_MODE.Fault_Code,0)]XIC(CIP_MODE.Enable)OTL(CIP_WET_STOP_REQUESTED),'+old[:-1]+'];','Controlled wet Stop retains the circuit, requests Water Off, then drains. Protective hardware trips still override automatic commands.')
setr(10,'[XIC(CIP_MODE.STATES.4)XIC(CIP_MODE.TIMERS[1].DN),XIC(CIP_WET_STOP_REQUESTED)[XIC(CIP_MODE.STATES.2),XIC(CIP_MODE.STATES.3),XIC(CIP_MODE.STATES.4)]]XIO(CIP_BDR01_VESSEL_OPEN)XIO(CIP_BDR02_VESSEL_OPEN)OTE(CIP_MODE.TRANS.5);','Normal wash completion or Stop moves to Water Off/drain; manual valves cannot be closed by PLC logic.')
edit(17,'XIC(CIP_MODE.STATES.5)','XIO(CIP_WET_STOP_REQUESTED)XIC(CIP_MODE.STATES.5)')
edit(24,'CLR(CIP_MODE.STATES)','OTU(CIP_WET_STOP_REQUESTED)CLR(CIP_MODE.STATES)')

# Dry state 4 is a genuine stop-airflow state: retain the active valve path while
# outputs stop, wait for motor feedback off, then select the next path or reset.
old=P.get_rung(MP,'SPG_CIP',39).replace('XIO(CIP_DRY.STATES.3)','XIO(CIP_DRY.STATES.3)XIO(CIP_DRY.STATES.4)',1)
old=old.replace(' ,XIC(CIP_DRY.Stop_PB)','')
old=old.replace(' ]OTE(CIP_DRY.TRANS.0)',',XIC(CIP_DRY_STOP_REQUESTED)XIC(CIP_DRY.STATES.4)XIO(X01BLP01_MCY.MI)XIO(X01FAN01_MCY.MI)]OTE(CIP_DRY.TRANS.0)')
setr(39,'[XIC(CIP_DRY.Stop_PB)XIC(CIP_DRY.Enable)OTL(CIP_DRY_STOP_REQUESTED),'+old[:-1]+'];','Dry Stop holds the outlet until the convey blower and dilute fan feedback are off.')
old=P.get_rung(MP,'SPG_CIP',46)
old=old.replace(' ,OTE(CIP_DRY.TRANS.7)',' ,CLR(CIP_DRY.STATES)OTL(CIP_DRY.STATES.4)')
setr(46,old,'Dry time complete: mark the circuit done, stop airflow, and retain the outlet before selecting another circuit.')
edit(53,'CLR(CIP_DRY.STATES)','OTU(CIP_DRY_STOP_REQUESTED)CLR(CIP_DRY.STATES)')
edit(58,'XIC(CIP_DRY.STATES.3)','XIC(CIP_DRY.STATES.3),XIC(CIP_DRY.STATES.4)')
P.append_rung(MP,'SPG_CIP','XIC(CIP_DRY.Enable)XIC(CIP_DRY_STOP_REQUESTED)[XIC(CIP_DRY.STATES.1),XIC(CIP_DRY.STATES.2),XIC(CIP_DRY.STATES.3)][CLR(CIP_DRY.STATES),OTL(CIP_DRY.STATES.4)];','Stop retains the current path while motor commands drop.')
P.append_rung(MP,'SPG_CIP','XIC(CIP_DRY.STATES.4)XIO(CIP_DRY_STOP_REQUESTED)XIO(X01BLP01_MCY.MI)XIO(X01FAN01_MCY.MI)OTE(CIP_DRY.TRANS.7);','The next scan releases the path only after stopped feedback. No new timer/index is allocated.')

# Valve commands, retaining existing single output writers and HOA interlocks.
for hopper,drain,iso,line,vent,outlet,route,vessel,dust,alk in [
 (1,'X01BFV01','X01VLV03',3,'X01SCH01','X01VLV01','X01VLV09','X01VLV11','X02VLV01','X01ALK03'),
 (2,'X01BFV03','X01VLV05',4,'X01SCH05','X01VLV02','X01VLV10','X01VLV12','X02VLV02','X01ALK04')]:
 n=hopper
 old=f'XIC(CIP_MODE.STATES.5) XIC(CIP_MODE.WATER_OFF_OK) XIO(CIP_MODE.DRAIN_TIME_DONE) [EQ(CIP_MODE.ACTIVE_CIRCUIT,{hopper}) ,EQ(CIP_MODE.ACTIVE_CIRCUIT,{line}) ,EQ(CIP_MODE.ACTIVE_CIRCUIT,5) ]'
 new=f'XIC(CIP_MODE.Active)XIO(CIP_MODE.DRAIN_TIME_DONE)[EQ(CIP_MODE.ACTIVE_CIRCUIT,{hopper}),EQ(CIP_MODE.ACTIVE_CIRCUIT,{line})XIC(CIP_MODE.STATES.5)XIC(CIP_MODE.WATER_OFF_OK)]'
 dev(drain,old,new)
 old=f'XIC(CIP_MODE.Active) [EQ(CIP_MODE.ACTIVE_CIRCUIT,{line}) ,EQ(CIP_MODE.ACTIVE_CIRCUIT,5) ]'
 dev(iso,old,f'XIC(CIP_MODE.STATES.5)XIC(CIP_MODE.WATER_OFF_OK)XIO(CIP_MODE.DRAIN_TIME_DONE)EQ(CIP_MODE.ACTIVE_CIRCUIT,{line})')
 dev(outlet,f' ,XIC(CIP_DRY.Active) [EQ(CIP_DRY.ACTIVE_CIRCUIT,{line}) ,EQ(CIP_DRY.ACTIVE_CIRCUIT,5) ]','')
 dev(outlet,f'[XIC(CIP_MODE.Active) [EQ(CIP_MODE.ACTIVE_CIRCUIT,{line}) ,EQ(CIP_MODE.ACTIVE_CIRCUIT,5) ] ]',f'XIC(CIP_MODE.Active) [EQ(CIP_MODE.ACTIVE_CIRCUIT,{line}) ,EQ(CIP_MODE.ACTIVE_CIRCUIT,5) ]')
 for name in (vessel,dust):
  dev(name,f'XIC(CIP_BDR0{n}_VESSEL_OPEN)',f'XIC(CIP_BDR0{n}_VESSEL_OPEN),XIC(CIP_DRY.Active)EQ(CIP_DRY.ACTIVE_CIRCUIT,{line})')
 # Water and drying expose rotary-valve pockets; use separately commissioned
 # cleaning speed, leaving the production HA_SP behavior unchanged.
 def unique_rung(needle):
  matches=[nr for nr in range(P.rung_count(DP,alk)) if needle in P.get_rung(DP,alk,nr)]
  assert len(matches)==1,(alk,needle,matches)
  return matches[0]
 motor_rung=unique_rung(f'OTE({alk}_VFD.M.MO)')
 old=P.get_rung(DP,alk,motor_rung)
 prod=f'XIC(CONVEY_LANE{n}_CALL) XIC(SPG_BLP_XFR.STATES.4) XIO(SPG_BLP_XFR.Paused) XIC({iso}_FYO.MO)'
 clean=f'[XIC(CIP_MODE.Active)EQ(CIP_MODE.ACTIVE_CIRCUIT,{hopper})XIC(CIP_MODE.CIRCUIT_VALVES_OK)XIO(CIP_MODE.DRAIN_TIME_DONE)[XIC(CIP_MODE.STATES.3),XIC(CIP_MODE.STATES.4),XIC(CIP_MODE.STATES.5)],XIC(CIP_DRY.STATES.3)EQ(CIP_DRY.ACTIVE_CIRCUIT,{hopper})XIC(CIP_DRY.CIRCUIT_VALVES_OK)]'
 assert prod in old
 P.set_rung(DP,alk,motor_rung,old.replace(prod,f'[{prod},{clean}]'),comment='Production convey or selected hopper cleaning demand. Cleaning requires its proved valve path and uses the commissioned cleaning speed.')
 speed_move=f'MOVE({alk}_VFD.CMD_SPD.HA_SP,{alk}_VFD.CMD_SPD.MO)'
 dev(alk,speed_move,f'[XIO(CIP_MODE.Enable)XIO(CIP_DRY.Enable){speed_move},[XIC(CIP_MODE.Enable),XIC(CIP_DRY.Enable)]MOVE(CIP_ALK{alk[-2:]}_SPEED_SP,{alk}_VFD.CMD_SPD.MO)]',unique_rung(speed_move))

# Rebuild position proof from the schedule and actual available tags.
tags={t.get('Name') for t in ET.fromstring(P.text).findall('.//Controller/Tags/Tag')}
def proof(name,opened):
 tag=f'{name}_'+('ZSO' if opened else 'ZSC')
 return f'XIC({tag}.MI)' if tag in tags else f'{"XIC" if opened else "XIO"}({name}_FYO.MO)'
wet=[]; dry=[]
for hopper,line,drain,air,source,vent,iso,route,outlet,vessel,dust in [
 (1,3,'X01BFV01','X01BFV02','X01SCH02','X01SCH01','X01VLV03','X01VLV09','X01VLV01','X01VLV11','X02VLV01'),
 (2,4,'X01BFV03','X01BFV04','X01SCH06','X01SCH05','X01VLV05','X01VLV10','X01VLV02','X01VLV12','X02VLV02')]:
 hopperair='X01SCH03' if hopper==1 else 'X01SCH07'
 common=proof(source,False)+proof('X01VLV07',False)+proof('X01VLV08',False)
 wet.append(f'EQ(CIP_MODE.ACTIVE_CIRCUIT,{hopper})'+common+proof(vent,True)+proof(hopperair,False)+proof(air,False)+proof(iso,False)+proof(route,False)+proof(outlet,False)+proof(vessel,False)+proof(dust,False)+f'[XIO(CIP_MODE.DRAIN_TIME_DONE){proof(drain,True)},XIC(CIP_MODE.DRAIN_TIME_DONE){proof(drain,False)}]')
 draining='XIC(CIP_MODE.STATES.5)XIC(CIP_MODE.WATER_OFF_OK)XIO(CIP_MODE.DRAIN_TIME_DONE)'
 notdraining='[XIO(CIP_MODE.STATES.5),XIO(CIP_MODE.WATER_OFF_OK),XIC(CIP_MODE.DRAIN_TIME_DONE)]'
 wet.append(f'EQ(CIP_MODE.ACTIVE_CIRCUIT,{line})'+common+proof(vent,False)+proof(hopperair,False)+proof(air,False)+proof(route,True)+proof(outlet,True)+proof(vessel,False)+proof(dust,False)+f'[{draining}{proof(iso,True)}{proof(drain,True)},{notdraining}{proof(iso,False)}{proof(drain,False)}]')
 dry.append(f'EQ(CIP_DRY.ACTIVE_CIRCUIT,{hopper})'+common+proof(vent,True)+proof(hopperair,True)+proof(air,False)+proof(drain,False)+proof(iso,False)+proof(route,False)+proof(outlet,False)+proof(vessel,False)+proof(dust,False))
 dry.append(f'EQ(CIP_DRY.ACTIVE_CIRCUIT,{line})XIC(CIP_LINE_DRY_RELEASED)'+common+proof(vent,False)+proof(hopperair,False)+proof(air,True)+proof(drain,False)+proof(iso,True)+proof(route,True)+proof(outlet,False)+proof(vessel,True)+proof(dust,True))
annotation='SOO valve matrix. Installed ZSO/ZSC inputs prove positions. Pinch valves lacking feedback in this export are command checks only; field confirmation/mapping is required before release.'
setr(6,'XIC(CIP_MODE.Active)XIO(X01BLP01_MCY.MI)XIO(CIP_BDR01_VESSEL_OPEN)XIO(CIP_BDR02_VESSEL_OPEN)['+','.join(wet)+']OTE(CIP_MODE.CIRCUIT_VALVES_OK);',annotation)
setr(44,'XIC(CIP_DRY.Active)XIO(CIP_BDR01_VESSEL_OPEN)XIO(CIP_BDR02_VESSEL_OPEN)['+','.join(dry)+']OTE(CIP_DRY.CIRCUIT_VALVES_OK);',annotation)

# Manual cleaning Stop cannot remove a valve path owned by automatic line drying:
# the device demand above ORs drying with the separate manual cleaning latch.
P.save()
print('CIP/DRY schedule applied. Commission cleaning speeds and line-drying release; manual water acknowledgments remain required.')
