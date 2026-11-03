"""October 30 valve schedule and engineer clarifications; offline ladder scans.

Motor feedback injection represents coast-down. No sequence states are written.
Command checks on pinch valves cannot establish actual mechanical position.
"""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from adjuvants_scenarios import Bench, CIRCUITS

class CleaningSchedule(unittest.TestCase):
    def wait(self,b,condition,seconds=100):
        self.assertTrue(b.run(seconds,until=lambda _:condition()),b.state_snapshot())

    def setup(self,kind,circuit):
        b=Bench(dt_ms=100); b.start_sim_session()
        p='CIP_MODE' if kind=='wet' else 'CIP_DRY'
        fields={1:'SCH01_Include',2:'SCH02_Include',3:'BDR01_Line_Include',4:'BDR02_Line_Include'}
        for c in CIRCUITS: b.set(p+'.'+c,int(c==fields[circuit]))
        b.set(p+'.All_Circuits_Select',0); b.scan(3)
        if circuit>2:
            b.press('CIP_WET_HOSE_CONFIRM_PB' if kind=='wet' else 'CIP_DRY_HOSE_CONFIRM_PB'); b.scan(3)
        return b,p

    def start(self,b,p):
        self.assertTrue(b.g(p+'.Available'))
        b.press(p+'.Start_PB'); self.wait(b,lambda:b.g(p+'.STATES.3'))
        b.scan(3)

    def commands(self,b,opened=(),closed=()):
        for name in opened: self.assertTrue(b.g(name+'_FYO.MO'),name)
        for name in closed: self.assertFalse(b.g(name+'_FYO.MO'),name)

    def test_all_four_wet_and_dry_valve_matrices_and_cleaning_speed(self):
        for kind in ('wet','dry'):
            for c in (1,2,3,4):
                with self.subTest(kind=kind,circuit=c):
                    b,p=self.setup(kind,c); self.start(b,p)
                    n=1 if c in (1,3) else 2
                    iso='X01VLV03' if n==1 else 'X01VLV05'
                    vent='X01SCH01' if n==1 else 'X01SCH05'
                    hair='X01SCH03' if n==1 else 'X01SCH07'
                    source='X01SCH02' if n==1 else 'X01SCH06'
                    drain='X01BFV01' if n==1 else 'X01BFV03'
                    air='X01BFV02' if n==1 else 'X01BFV04'
                    route='X01VLV09' if n==1 else 'X01VLV10'
                    vessel='X01VLV11' if n==1 else 'X01VLV12'
                    dust='X02VLV01' if n==1 else 'X02VLV02'
                    outlet='X01VLV01' if n==1 else 'X01VLV02'
                    self.commands(b,closed=(source,'X01VLV07','X01VLV08'))
                    if c<=2:
                        self.commands(b,opened=(vent,),closed=(iso,route,vessel,dust,outlet,air))
                        self.commands(b,opened=(drain,) if kind=='wet' else (hair,),closed=(hair,) if kind=='wet' else (drain,))
                        alk=f'X01ALK0{n+2}_VFD'
                        self.assertTrue(b.g(alk+'.M.MO'))
                        self.assertEqual(b.g(alk+'.CMD_SPD.MO'),20.)
                    elif kind=='wet':
                        self.commands(b,opened=(route,outlet),closed=(iso,drain,vent,hair,air,vessel,dust))
                        b.press(p+'.Water_On_Ack_PB'); self.wait(b,lambda:b.g(p+'.STATES.5'))
                        self.commands(b,closed=(iso,drain))
                        b.press(p+'.Water_Off_Ack_PB'); b.scan(3)
                        self.commands(b,opened=(iso,drain))
                    else:
                        self.commands(b,opened=(iso,route,vessel,dust,air),closed=(drain,vent,hair,outlet))
                    self.assertFalse(b.g('X02FAN01_M.MO'),'drying/washing has no dust-fan demand')
                    self.assertEqual((b.out_violations,b.owner_overlap,b.two_lane_scans),(0,0,0))

    def test_wet_stop_waits_for_manual_water_off_then_drain(self):
        b,p=self.setup('wet',3); self.start(b,p)
        b.press(p+'.Water_On_Ack_PB'); b.scan(5)
        b.press(p+'.Stop_PB'); b.scan(20)
        self.assertTrue(b.g(p+'.Enable')); self.assertTrue(b.g(p+'.STATES.5'))
        self.assertFalse(b.g(p+'.DRAIN_TIME_DONE'))
        self.commands(b,opened=('X01VLV09','X01VLV01'),closed=('X01VLV03','X01BFV01'))
        b.press(p+'.Water_Off_Ack_PB')
        self.wait(b,lambda:b.g(p+'.STATES.0'))
        self.assertFalse(b.g(p+'.BDR01_Line_Done'),'interrupted wash is not complete')

    def test_dry_stop_holds_line_path_until_motor_feedback_off(self):
        b,p=self.setup('dry',3); self.start(b,p)
        self.wait(b,lambda:b.g('X01BLP01_MCY.MI'))
        b.press(p+'.Stop_PB')
        for _ in range(20):
            b.set('X01BLP01_MCY.MI',1); b.set('X01FAN01_MCY.MI',1); b.scan()
            self.assertTrue(b.g(p+'.STATES.4'))
            self.assertFalse(b.g('X01BLP01_M.MO'))
            self.commands(b,opened=('X01VLV03','X01VLV09','X01VLV11','X02VLV01'))
        self.wait(b,lambda:b.g(p+'.STATES.0'))
        self.assertFalse(b.g(p+'.BDR01_Line_Done'))

    def test_line_release_and_positive_cleaning_speed_are_required(self):
        b,p=self.setup('dry',3); b.set('CIP_LINE_DRY_RELEASED',0); b.scan(2)
        self.assertFalse(b.g(p+'.Available')); b.press(p+'.Start_PB')
        self.assertFalse(b.g(p+'.Enable'))
        for kind in ('wet','dry'):
            b,p=self.setup(kind,1); b.set('CIP_ALK03_SPEED_SP',0); b.scan(2)
            self.assertFalse(b.g(p+'.Available'))

    def test_wet_confirmation_is_independent_and_selection_change_invalidates(self):
        b,p=self.setup('wet',3)
        b.set('CIP_DRY.BDR01_Line_Include',1); b.set('CIP_DRY.All_Circuits_Select',0); b.scan(3)
        self.assertTrue(b.g('CIP_MODE.Available')); self.assertFalse(b.g('CIP_DRY.Available'))
        b.press('CIP_DRY_HOSE_CONFIRM_PB'); b.scan(2)
        self.assertTrue(b.g('CIP_DRY.Available'))
        b.set('CIP_MODE.BDR01_Line_Include',0); b.set('CIP_MODE.BDR02_Line_Include',1); b.scan(2)
        self.assertFalse(b.g('CIP_WET_HOSE_CONFIRMED')); self.assertFalse(b.g('CIP_MODE.Available'))
        self.assertTrue(b.g('CIP_DRY.Available'))

    def test_lost_line_release_stops_dry_motor_without_marking_done(self):
        b,p=self.setup('dry',3); self.start(b,p)
        self.wait(b,lambda:b.g('X01BLP01_MCY.MI'))
        b.set('CIP_LINE_DRY_RELEASED',0); b.scan(5)
        self.assertFalse(b.g('X01BLP01_M.MO'))
        self.assertFalse(b.g(p+'.BDR01_Line_Done'))
        self.assertEqual(b.g(p+'.Fault_Code'),4)

if __name__=='__main__': unittest.main()
