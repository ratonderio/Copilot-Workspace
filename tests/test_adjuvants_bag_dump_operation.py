"""HMI-driven accumulation and End Operation; no sequence-state injection."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from adjuvants_scenarios import Bench

class BagDumpOperation(unittest.TestCase):
    def wait(self,b,condition,seconds=300):
        for _ in range(int(seconds*1000/b.dt)):
            b.scan()
            if condition(): return
        self.fail('timeout: '+str(b.state_snapshot()))

    def start(self):
        b=Bench(dt_ms=100); b.start_sim_session()
        for k,v in {'BLENDER_XFR.BLENDER_CONFIG':1,'BLENDER_XFR.SCH01_SELECTED':0,
                    'BLENDER_XFR.SCH02_SELECTED':1,'BLENDER_XFR.BAG_DUMP_SELECTED':1,
                    'BLENDER_XFR.BGD_LOADS_REQUESTED':0}.items(): b.set(k,v)
        b.scan(3); b.press('BLENDER_XFR.HOSE_LINEUP_CONFIRM_PB'); b.scan(3)
        b.press('SPG_BLP_XFR.Start_PB'); b.scan(5)
        self.assertTrue(b.g('BLENDER_XFR.ENABLED'))
        return b

    def load(self,b,mass=100):
        b.set('SIM_ACTIVE_CASE.BGD_Load_Mass',mass)
        b.press('SIM_HMI_LOAD_BGD_PB')
        self.wait(b,lambda:b.g('BLENDER_XFR.BGD_WT_STABLE_TMR.DN') and b.g('BLENDER_XFR.BGD01_WEIGHT')>=mass)
        b.press('BLENDER_XFR.BGD_LOAD_READY_PB')

    def test_several_loads_accumulate_then_end_conveys_once(self):
        b=self.start()
        for count in (1,2):
            self.load(b)
            self.wait(b,lambda:b.g('BLENDER_XFR.BGD_LOADS_COMPLETED')==count)
            b.scan(30)
            self.assertEqual(b.g('BLENDER_XFR.SCH02_CONVEY_COUNT'),0)
            self.assertTrue(b.g('BLENDER_XFR.ENABLED'))
        b.press('BGD_END_PB')
        self.wait(b,lambda:not b.g('BLENDER_XFR.ENABLED'))
        self.assertEqual(b.g('BLENDER_XFR.SCH02_CONVEY_COUNT'),1)
        self.assertAlmostEqual(b.g('BLENDER_XFR.CAMPAIGN_WEIGHT'),199.5,delta=1)
        self.assertEqual(b.out_violations,0)

    def test_transfer_hopper_preserves_retained_source_load(self):
        b=self.start(); self.load(b,300)
        self.wait(b,lambda:b.g('BLENDER_XFR.SCH02_WEIGHT')>50)
        b.press('BGD_TRANSFER_PB')
        self.wait(b,lambda:b.g('BLENDER_XFR.SCH02_CONVEY_COUNT')==1)
        self.assertTrue(b.g('BLENDER_XFR.BGD_LOAD_ACTIVE'))
        self.wait(b,lambda:b.g('BLENDER_XFR.BGD_LOADS_COMPLETED')==1)
        self.assertTrue(b.g('BLENDER_XFR.ENABLED'))
        b.press('BGD_END_PB'); self.wait(b,lambda:not b.g('BLENDER_XFR.ENABLED'))
        self.assertEqual(b.g('BLENDER_XFR.SCH02_CONVEY_COUNT'),2)

    def test_end_authorizes_prepared_load_without_load_ready(self):
        b=self.start(); b.set('SIM_ACTIVE_CASE.BGD_Load_Mass',100)
        b.press('SIM_HMI_LOAD_BGD_PB'); b.scan(40)
        self.assertFalse(b.g('BLENDER_XFR.BGD_LOAD_ACTIVE'))
        b.press('BGD_END_PB'); self.wait(b,lambda:not b.g('BLENDER_XFR.ENABLED'))
        self.assertEqual(b.g('BLENDER_XFR.BGD_LOADS_COMPLETED'),1)
        self.assertEqual(b.g('BLENDER_XFR.SCH02_CONVEY_COUNT'),1)

    def test_high_level_retains_source_then_end_finishes_remaining_load(self):
        b=self.start(); self.load(b,700)
        self.wait(b,lambda:b.g('X01SCH02_LS_LSH.High_TMR.DN'))
        self.assertTrue(b.g('BLENDER_XFR.BGD_LOAD_ACTIVE'))
        b.press('BGD_END_PB')
        self.wait(b,lambda:not b.g('BLENDER_XFR.ENABLED'),600)
        self.assertEqual(b.g('BLENDER_XFR.BGD_LOADS_COMPLETED'),1)
        self.assertGreaterEqual(b.g('BLENDER_XFR.SCH02_CONVEY_COUNT'),2)
        self.assertAlmostEqual(b.g('BLENDER_XFR.CAMPAIGN_WEIGHT'),699.5,delta=2)

if __name__=='__main__': unittest.main()
