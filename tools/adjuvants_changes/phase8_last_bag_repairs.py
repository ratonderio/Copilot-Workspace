"""Minimal rung edits for SOO 2026-10-30 F5/F6. Run once, then regenerate exports."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from l5x_patch import Patch

ROOT = Path(__file__).resolve().parents[2]
P = Patch(ROOT / 'projects/Adjuvants (1100102682)/current/Adjuvants_current.L5X')
MP = 'MainProgram'

def edit(routine, number, old, new, comment=None):
    original = P.get_rung(MP, routine, number)
    assert original.count(old) == 1, (routine, number, old)
    P.set_rung(MP, routine, number, original.replace(old, new), expect=original, comment=comment)

# A final transfer interrupted by Pause/pressure retains its lane and original
# pre-convey reference. SPG returns to ready after purge and resumes this lane.
edit('BLENDER_XFR', 121, 'OTE(BLENDER_XFR.TRANS.5)',
     '[NE(LAST_BAG.Phase,4),XIC(BLENDER_XFR.ABORT_PENDING),'
     'EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,1)XIC(SCH01_EMPTY),'
     'EQ(BLENDER_XFR.ACTIVE_CONVEY_HOPPER,2)XIC(SCH02_EMPTY)]OTE(BLENDER_XFR.TRANS.5)',
     'SOO F5/recovery: retain final-convey ownership and pre-convey weight through interruptions. Account after empty and purge; Abort keeps its existing exit.')
for n, rung in ((1,126),(2,128)):
    h = f'SCH0{n}'
    delta = f'BLENDER_XFR.{h}_DELIVERED_DELTA_WT'
    final = f'LAST_BAG.{h}_Final'
    edit('BLENDER_XFR', rung,
         f'GE({delta},BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP)',
         f'[XIO({final})GE({delta},BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP),XIC({final})GT({delta},0.0)]')
    edit('BLENDER_XFR', rung,
         f'LT({delta},BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP)',
         f'[XIO({final})LT({delta},BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP),XIC({final})LE({delta},0.0)]',
         'SOO F5: credit every positive settled final-charge decrease, including quantities below the normal delivery filter. Clamp nonpositive final deltas to zero; ACCOUNT_DONE prevents duplicate credit.')
    # Material remaining above Empty Hopper Weight must not disappear into the
    # unrelated residual deadband at completion or normal-load cleanup.
    for nr in (64 if n == 1 else 65, 86, 130 if n == 1 else 131):
        for op, contact in [('LE','XIC'),('GT','XIO')]:
            old=f'{op}(BLENDER_XFR.{h}_WEIGHT,BLENDER_XFR.RESIDUAL_WT_SP)'
            if old in P.get_rung(MP,'BLENDER_XFR',nr):
                edit('BLENDER_XFR',nr,old,f'{contact}({h}_EMPTY)')

edit('LAST_BAG',28,'GT(LAST_BAG.Hopper_Wt,BLENDER_XFR.RESIDUAL_WT_SP)',
     'XIC(BLENDER_XFR.WEIGHTS_VALID)XIO(LAST_BAG.Hopper_Empty)')
for nr in (31,32):
    edit('LAST_BAG',nr,'XIC(BLENDER_XFR.TRANS.7)',
         'XIC(BLENDER_XFR.TRANS.7)XIC(LAST_BAG.Hopper_Empty)XIO(BLENDER_XFR.ABORT_PENDING)EQ(BLENDER_XFR.ABORT_REASON,0)',
         'SOO F5/F6: only a completed, emptied final convey receives credit or advances to refill/completion. Interrupted transfers retain their target and original pre-convey reference; aborted transfers do not complete Last Bag.')

# SOO explicitly requires valid weight for discharge completion.
edit('UTILITY',21,']OTE(aa_conditions_stopping_xfr)',
     ']XIC(BLENDER_XFR.WEIGHTS_VALID)OTE(aa_conditions_stopping_xfr)')
P.save()
print('Last Bag repairs applied; regenerate derived exports before testing.')
