"""Separate wet/dry hose confirmation, including live route checks.

Pinch position switches are not installed (engineer, November 3). Preserve
command checks for those valves and actual input proof where it exists.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch
P=Patch(Path(__file__).resolve().parents[2]/'Projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
MP='MainProgram'
assert '<Tag Name="CIP_WET_HOSE_CONFIRM_PB"' not in P.text
for name in ('CIP_DRY_HOSE_CONFIRM_PB','CIP_DRY_HOSE_CONFIRMED','CIP_DRY_HOSE_SELECTION','CIP_DRY_HOSE_CONFIRMED_CONFIG'):
    a,b=P.tag_span(name)
    P.add_controller_tags(P.text[a:b].replace('CIP_DRY','CIP_WET').replace('drying','wet cleaning').replace('Dry','Wet'))
for nr in range(37,41):
    text=P.get_rung(MP,'UTILITY',nr).replace('CIP_DRY_HOSE','CIP_WET_HOSE').replace('CIP_DRY.','CIP_MODE.')
    if nr==39: text=text.replace('[NE(', '[XIC(S:FS),NE(',1)
    P.append_rung(MP,'UTILITY',text,'Wet cleaning has its own route confirmation, invalidated by selection changes, reset, or power return.')
P.edit_rung(MP,'UTILITY',39,'[NE(', '[XIC(S:FS),NE(')

def hose(prefix,kind,lane):
    other=8 if lane==1 else 7
    route=9 if lane==1 else 10
    equal=''.join(f'[XIC({prefix}.{f})XIC(CIP_{kind}_HOSE_CONFIRMED_CONFIG.{i}),XIO({prefix}.{f})XIO(CIP_{kind}_HOSE_CONFIRMED_CONFIG.{i})]' for i,f in enumerate(('SCH01_Include','SCH02_Include','BDR01_Line_Include','BDR02_Line_Include','All_Circuits_Select')))
    return f'[XIC(HOSE_SWITCHES_INSTALLED)XIC(X01VLV{route:02}_ZS_ZSC.MI)XIO(X01VLV{other:02}_ZS_ZSC.MI),XIO(HOSE_SWITCHES_INSTALLED)XIC(CIP_{kind}_HOSE_CONFIRMED)'+equal+']'

for prefix,kind,available,matrix in [('CIP_MODE','WET',2,6),('CIP_DRY','DRY',40,44)]:
    for lane in (1,2):
        P.edit_rung(MP,'SPG_CIP',available,f'XIC(HOSE_SCH0{lane}_AT_BDR0{lane}_OK)',hose(prefix,kind,lane),count=2)
        P.edit_rung(MP,'SPG_CIP',matrix,f'EQ({prefix}.ACTIVE_CIRCUIT,{lane+2})',f'EQ({prefix}.ACTIVE_CIRCUIT,{lane+2})'+hose(prefix,kind,lane))
    P.set_rung(MP,'SPG_CIP',matrix,P.get_rung(MP,'SPG_CIP',matrix),comment='SOO valve matrix: existing ZSO/ZSC inputs prove positions. Engineer confirms no pinch-valve switches are installed; FYO.MO checks confirm commands only. Line circuits require their own hose confirmation or installed hose sensors. Commission actual valve movement; confirm hopper backflow path before enabling line drying.')
P.save()
print('Independent wet/dry hose confirmation and live line-route checks applied.')
