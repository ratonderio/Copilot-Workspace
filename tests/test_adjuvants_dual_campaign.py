"""Independent paired campaigns through HMI commands and the real ladder SIM."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from adjuvants_scenarios import Bench
from plc_scan_emulator import Emu

class DualBench(Bench):
    def configure(self,targets=(50.,80.)):
        self.start_sim_session()
        self.targets=targets
        self.requested=[False,False]
        self.violations=[]
        self.press('DUAL_SETUP_PB'); self.scan(5)
        for i in (0,1): self.press(f'DUAL_COMMAND[{i}].Start_PB')

    def operate(self):
        for i in (0,1):
            c=f'DUAL_CAMPAIGN[{i}]'; l=f'DUAL_LAST_BAG[{i}]'; n=i+1
            phase=self.g(l+'.Phase')
            if self.g(c+'.CAMPAIGN_ACTIVE') and phase==0 and not self.requested[i]:
                self.set(l+'.Target_Entry',self.targets[i]); self.set(l+'.Request_PB'); self.requested[i]=True
            if phase==2: self.set(l+'.Confirm_PB')
            if phase==3 and self.g(l+'.Wait_Reason')==5: self.set(c+f'.BBU0{n}_BAG_LOADED_PB')
            if phase==3 and self.g(l+'.Convey_Continue_Avail'): self.set(l+'.Convey_Continue_PB')
        self.scan()
        for n in (1,2):
            if self.g(f'BLENDER_XFR.SCH0{n}_REFILL') and self.g(f'CONVEY_LANE{n}_CALL'):
                self.violations.append('same hopper refill/convey')
        if self.g('SPG_BLP_XFR.STATES.4'):
            owner=self.g('DUAL_OWNER')
            if owner not in (1,2) or self.g('BLENDER_XFR.BLENDER_CONFIG')!=owner:
                self.violations.append('route owner mismatch')

class PairedCampaignTests(unittest.TestCase):
    def wait(self,b,condition,seconds=600):
        for _ in range(int(seconds*1000/b.dt)):
            b.operate()
            if condition(): return
        self.fail(str([(b.g(f'DUAL_CAMPAIGN[{i}].STATES'),b.g(f'DUAL_LAST_BAG[{i}].Phase'),b.g(f'DUAL_CAMPAIGN[{i}].WAIT_REASON')) for i in (0,1)]))

    def complete(self,b):
        self.wait(b,lambda:all(b.g(f'DUAL_CONTROL[{i}].Ended') for i in (0,1)))
        self.assertEqual((b.out_violations,b.owner_overlap,b.two_lane_scans),(0,0,0))
        self.assertEqual(b.violations,[])

    def test_independent_final_quantities_history_and_pair_lock(self):
        b=DualBench(dt_ms=100); b.configure()
        b.press('DUAL_SETUP_PB'); b.scan(2)
        self.assertTrue(b.g('DUAL_SETUP_REJECTED'))
        b.press('DUAL_EXIT_PB'); self.assertTrue(b.g('DUAL_ACTIVE'))
        self.complete(b)
        for i,target in enumerate(b.targets):
            self.assertAlmostEqual(b.g(f'DUAL_LAST_BAG[{i}].Transferred'),target,delta=2)
            self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_INDEX'),1)
            self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY'),1)
            self.assertAlmostEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_HISTORY[0].CAMPAIGN_WEIGHT'),target,delta=2)
        b.press('DUAL_EXIT_PB'); b.scan(4)
        self.assertFalse(b.g('DUAL_ACTIVE'))
        self.assertTrue(b.g('BLENDER_XFR.STATES.0'))

    def test_paused_next_lane_holds_turn_while_other_fills(self):
        b=DualBench(dt_ms=100); b.configure()
        b.press('DUAL_COMMAND[0].Pause_PB')
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[1].SCH02_TRANSFER_READY'))
        self.assertEqual(b.g('DUAL_OWNER'),0)
        self.assertEqual(b.g('DUAL_NEXT'),1)
        self.assertEqual(b.g('DUAL_CAMPAIGN[1].SCH02_CONVEY_COUNT'),0)
        b.press('DUAL_COMMAND[0].Resume_PB'); self.complete(b)

    def test_pause_final_convey_preserves_owner_and_reference(self):
        b=DualBench(dt_ms=100); b.configure((7.,80.))
        self.wait(b,lambda:b.g('DUAL_OWNER')==1 and b.g('SPG_BLP_XFR.STATES.4'))
        ref=b.g('DUAL_CAMPAIGN[0].SCH01_PRECONVEY_WT')
        b.set('X01SCH01_LDC01.WT.SIM.Value',1.5)
        b.press('DUAL_COMMAND[0].Pause_PB'); b.scan(300)
        self.assertEqual(b.g('DUAL_OWNER'),1)
        self.assertEqual(b.g('DUAL_LAST_BAG[0].Transferred'),0)
        self.assertEqual(b.g('DUAL_CAMPAIGN[0].SCH01_PRECONVEY_WT'),ref)
        b.press('DUAL_COMMAND[0].Resume_PB'); self.complete(b)

    def test_abort_one_lane_does_not_abort_other(self):
        b=DualBench(dt_ms=100); b.configure()
        self.wait(b,lambda:b.g('DUAL_OWNER')==1 and b.g('SPG_BLP_XFR.STATES.4'))
        b.press('DUAL_COMMAND[0].Abort_PB'); b.press('DUAL_COMMAND[0].Accept_PB')
        self.complete(b)
        self.assertEqual(b.g('DUAL_CAMPAIGN[0].CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY'),0)
        self.assertEqual(b.g('DUAL_CAMPAIGN[1].CAMPAIGN_HISTORY[0].COMPLETED_SUCCESSFULLY'),1)

    def test_unstarted_lane_can_be_cancelled_with_confirmation(self):
        b=DualBench(dt_ms=100); b.start_sim_session(); b.targets=(50.,80.); b.requested=[False,False]; b.violations=[]
        b.press('DUAL_SETUP_PB'); b.scan(5)
        b.press('DUAL_COMMAND[0].Abort_PB'); b.scan(5)
        self.assertFalse(b.g('DUAL_CONTROL[0].Ended'))
        b.press('DUAL_COMMAND[0].Accept_PB'); b.scan(5)
        self.assertTrue(b.g('DUAL_CONTROL[0].Ended'))
        b.press('DUAL_COMMAND[1].Start_PB'); self.complete(b)

    def test_power_return_retains_final_reference_and_requires_continue(self):
        b=DualBench(dt_ms=100); b.configure()
        self.wait(b,lambda:b.g('DUAL_OWNER')==1 and b.g('SPG_BLP_XFR.STATES.4'))
        ref=b.g('DUAL_CAMPAIGN[0].SCH01_PRECONVEY_WT')
        remain=b.g('DUAL_LAST_BAG[0].Remaining')
        b.set('S:FS'); b.scan()
        self.assertEqual(b.g('DUAL_OWNER'),1)
        self.assertEqual(b.g('DUAL_CAMPAIGN[0].SCH01_PRECONVEY_WT'),ref)
        self.assertEqual(b.g('DUAL_LAST_BAG[0].Remaining'),remain)
        for i in (0,1): self.assertTrue(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_PAUSED'))
        self.assertFalse(b.g('BLENDER_XFR.SCH01_REFILL') or b.g('BLENDER_XFR.SCH02_REFILL'))
        self.assertFalse(b.g('X01ALK03_VFD.M.MO') or b.g('X01ALK04_VFD.M.MO'))

    def test_two_normal_bags_each_alternate_then_independent_last_bags(self):
        b=DualBench(dt_ms=200); b.configure(); b.requested=[True,True]
        loaded=[0,0]; active_before=[False,False]; final_requested=[False,False]
        turns=[]; old_owner=0
        for _ in range(6000):
            for i in (0,1):
                n=i+1; c=f'DUAL_CAMPAIGN[{i}]'
                active=b.g(c+f'.BBU0{n}_BAG_ACTIVE')
                if active and not active_before[i] and b.g(f'DUAL_LAST_BAG[{i}].Phase')==0: loaded[i]+=1
                active_before[i]=active
                if loaded[i]<2 and not active and not b.g(c+f'.SCH0{n}_TRANSFER_READY') and b.g(c+'.ACTIVE_CONVEY_HOPPER')==0:
                    b.set(c+f'.BBU0{n}_BAG_LOADED_PB')
                if active and b.g(c+f'.BBU0{n}_MATERIAL_SEEN') and b.g(f'SIM_PLANT.BBU0{n}_Mass_Remaining')<=0:
                    b.set(f'DUAL_CONTROL[{i}].BBU{n}_Bag_Empty')
                if loaded[i]==2 and not final_requested[i]:
                    b.requested[i]=False; final_requested[i]=True
            b.operate()
            owner=int(b.g('DUAL_OWNER'))
            if owner and owner!=old_owner: turns.append(owner)
            old_owner=owner
            if all(b.g(f'DUAL_CONTROL[{i}].Ended') for i in (0,1)): break
        self.assertEqual(turns[:4],[1,2,1,2])
        for i in (0,1):
            self.assertTrue(b.g(f'DUAL_CONTROL[{i}].Ended'))
            self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].BBU_BAGS_COMPLETED'),2)
            self.assertAlmostEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_WEIGHT'),400+b.targets[i],delta=3)
        self.assertEqual(b.violations,[])

    def test_paired_bag_dump_end_and_lane1_last_bag_are_independent(self):
        b=DualBench(dt_ms=100); b.start_sim_session(); b.targets=(50.,0.); b.requested=[False,True]; b.violations=[]
        b.set('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED',1)
        b.press('DUAL_SETUP_PB'); b.scan(5)
        for i in (0,1): b.press(f'DUAL_COMMAND[{i}].Start_PB')
        b.scan(5); b.set('SIM_ACTIVE_CASE.BGD_Load_Mass',100); b.press('SIM_HMI_LOAD_BGD_PB')
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[1].BGD_WT_STABLE_TMR.DN') and b.g('DUAL_CAMPAIGN[1].BGD01_WEIGHT')>=100)
        b.press('DUAL_CONTROL[1].BGD_End_PB')
        self.complete(b)
        self.assertEqual(b.g('DUAL_CAMPAIGN[1].BGD_LOADS_COMPLETED'),1)
        self.assertAlmostEqual(b.g('DUAL_CAMPAIGN[1].CAMPAIGN_WEIGHT'),100,delta=2)
        self.assertAlmostEqual(b.g('DUAL_LAST_BAG[0].Transferred'),50,delta=2)

    def test_pair_setup_freezes_material_and_new_pair_preserves_history(self):
        b=DualBench(dt_ms=200); b.start_sim_session(); b.targets=(50.,80.); b.requested=[False,False]; b.violations=[]
        for i in (0,1):
            b.set(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL.LEN',1)
            b.set(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL.DATA[0]',65+i)
        b.press('DUAL_SETUP_PB'); b.scan(4)
        for i in (0,1):
            b.set(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL.DATA[0]',90)
            b.press(f'DUAL_COMMAND[{i}].Start_PB')
        self.complete(b)
        for i in (0,1): self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_HISTORY[0].CAMPAIGN_MATERIAL.DATA[0]'),65+i)
        for i in (0,1): b.set(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL.DATA[0]',67+i)
        b.set('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED',1)
        b.scan(3)
        for i in (0,1): self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_MATERIAL.DATA[0]'),67+i)
        self.assertTrue(b.g('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED'))
        b.set('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED',0)
        b.press('DUAL_SETUP_PB'); b.scan(3)
        self.assertFalse(b.g('DUAL_SETUP_REJECTED'))
        b.set('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED',1); b.scan(2)
        self.assertFalse(b.g('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED'),'source remains locked within the new pair')
        b.requested=[False,False]
        for i in (0,1): b.press(f'DUAL_COMMAND[{i}].Start_PB')
        self.complete(b)
        for i in (0,1):
            self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_INDEX'),2)
            self.assertEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_HISTORY[1].CAMPAIGN_MATERIAL.DATA[0]'),67+i)

    def test_overview_physical_source_buttons_bridge_into_paired_lanes(self):
        b=DualBench(dt_ms=200); b.start_sim_session(); b.targets=(50.,80.); b.requested=[True,True]; b.violations=[]
        b.press('DUAL_SETUP_PB'); b.scan(5)
        for i in (0,1): b.press(f'DUAL_COMMAND[{i}].Start_PB')
        b.scan(3)
        # 1) Normal BBU01 and BBU02 bags loaded/emptied via single-mode Overview/BBU tags
        b.press('BLENDER_XFR.BBU01_BAG_LOADED_PB'); b.press('BLENDER_XFR.BBU02_BAG_LOADED_PB')
        b.scan(2)
        self.assertFalse(b.g('BLENDER_XFR.BBU01_BAG_LOADED_PB'))
        self.assertFalse(b.g('BLENDER_XFR.BBU02_BAG_LOADED_PB'))
        self.assertTrue(b.g('DUAL_CAMPAIGN[0].BBU01_BAG_ACTIVE'))
        self.assertTrue(b.g('DUAL_CAMPAIGN[1].BBU02_BAG_ACTIVE'))
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[0].BBU01_MATERIAL_SEEN') and b.g('DUAL_CAMPAIGN[1].BBU02_MATERIAL_SEEN') and b.g('SIM_PLANT.BBU01_Mass_Remaining')<=0 and b.g('SIM_PLANT.BBU02_Mass_Remaining')<=0)
        b.press('BBU1_Bag_Empty'); b.press('BBU2_Bag_Empty')
        b.scan(2)
        self.assertFalse(b.g('BBU1_Bag_Empty'))
        self.assertFalse(b.g('BBU2_Bag_Empty'))
        self.assertEqual(b.g('DUAL_CAMPAIGN[0].BBU_BAGS_COMPLETED'),1)
        self.assertEqual(b.g('DUAL_CAMPAIGN[1].BBU_BAGS_COMPLETED'),1)
        # Complete both campaigns with Last Bag using Overview BBU01/BBU02 BAG LOADED buttons
        b.requested=[False,False]
        for _ in range(3000):
            for i in (0,1):
                c=f'DUAL_CAMPAIGN[{i}]'; l=f'DUAL_LAST_BAG[{i}]'; n=i+1
                phase=b.g(l+'.Phase')
                if b.g(c+'.CAMPAIGN_ACTIVE') and phase==0 and not b.requested[i]:
                    b.set(l+'.Target_Entry',b.targets[i]); b.set(l+'.Request_PB'); b.requested[i]=True
                if phase==2: b.set(l+'.Confirm_PB')
                if phase==3 and b.g(l+'.Wait_Reason')==5: b.set(f'BLENDER_XFR.BBU0{n}_BAG_LOADED_PB')
                if phase==3 and b.g(l+'.Convey_Continue_Avail'): b.set(l+'.Convey_Continue_PB')
            b.scan()
            if all(b.g(f'DUAL_CONTROL[{i}].Ended') for i in (0,1)): break
        for i,target in enumerate(b.targets):
            self.assertTrue(b.g(f'DUAL_CONTROL[{i}].Ended'))
            self.assertAlmostEqual(b.g(f'DUAL_LAST_BAG[{i}].Transferred'),target,delta=2)
            self.assertAlmostEqual(b.g(f'DUAL_CAMPAIGN[{i}].CAMPAIGN_WEIGHT'),200+target,delta=3)
        # 2) Paired BGD01 Load Ready, Transfer Hopper, and End via Overview tags
        b.press('DUAL_EXIT_PB'); b.scan(4)
        b.set('DUAL_CAMPAIGN[1].BAG_DUMP_SELECTED',1)
        b.press('DUAL_SETUP_PB'); b.scan(5)
        for i in (0,1): b.press(f'DUAL_COMMAND[{i}].Start_PB')
        b.scan(3)
        b.set('SIM_ACTIVE_CASE.BGD_Load_Mass',300); b.press('SIM_HMI_LOAD_BGD_PB')
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[1].BGD_WT_STABLE_TMR.DN') and b.g('DUAL_CAMPAIGN[1].BGD01_WEIGHT')>=300)
        b.press('BLENDER_XFR.BGD_LOAD_READY_PB'); b.scan(2)
        self.assertFalse(b.g('BLENDER_XFR.BGD_LOAD_READY_PB'))
        self.assertTrue(b.g('DUAL_CAMPAIGN[1].BGD_LOAD_ACTIVE'))
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[1].SCH02_WEIGHT')>50)
        b.press('BGD_TRANSFER_PB'); b.scan(2)
        self.assertFalse(b.g('BGD_TRANSFER_PB'))
        b.requested=[False,True]; b.targets=(50.,0.)
        self.wait(b,lambda:b.g('DUAL_CAMPAIGN[1].SCH02_CONVEY_COUNT')==1 and b.g('DUAL_CAMPAIGN[1].BGD_LOADS_COMPLETED')==1)
        b.press('BGD_END_PB'); b.scan(2)
        self.assertFalse(b.g('BGD_END_PB'))
        self.assertTrue(b.g('DUAL_CONTROL[1].BGD_End_Requested'))
        self.complete(b)
        self.assertAlmostEqual(b.g('DUAL_CAMPAIGN[1].CAMPAIGN_WEIGHT'),300,delta=2)
        self.assertAlmostEqual(b.g('DUAL_LAST_BAG[0].Transferred'),50,delta=2)
        self.assertEqual((b.out_violations,b.owner_overlap,b.two_lane_scans),(0,0,0))


    def test_single_started_lane_runs_alone_without_cancelling_other(self):
        """Phase 18 (F4): a set-up but never-started lane passes its turn; the running lane keeps conveying."""
        for lane in (1,0):
            b=DualBench(dt_ms=100); b.start_sim_session(); b.targets=(50.,80.); b.requested=[True,True]; b.violations=[]
            b.press('DUAL_SETUP_PB'); b.scan(5)
            b.press(f'DUAL_COMMAND[{lane}].Start_PB'); b.scan(5)
            n=lane+1; c=f'DUAL_CAMPAIGN[{lane}]'
            for _ in range(2):
                count=b.g(f'{c}.SCH0{n}_CONVEY_COUNT')
                b.press(f'{c}.BBU0{n}_BAG_LOADED_PB')
                self.wait(b,lambda:b.g(f'{c}.BBU0{n}_NO_FLOW'),seconds=120)
                b.press(f'DUAL_CONTROL[{lane}].BBU{n}_Bag_Empty')
                self.wait(b,lambda:b.g(f'{c}.SCH0{n}_CONVEY_COUNT')>count and b.g('DUAL_OWNER')==0,seconds=180)
            self.assertFalse(b.g(f'DUAL_CONTROL[{1-lane}].Started'))
            self.assertEqual(b.g(f'{c}.SCH0{n}_CONVEY_COUNT'),2)
            self.assertEqual((b.out_violations,b.owner_overlap,b.two_lane_scans),(0,0,0))

    def test_history_view_source_selects_single_or_lane_history(self):
        """Phase 18 (F7): CAMPAIGN_HIST_VIEW_SOURCE 0/1/2 selects the record copied to CAMPAIGN_HIST_VIEW_CURRENT."""
        b=DualBench(dt_ms=100); b.scan(3)
        for source,weight in ((0,11.0),(1,22.0),(2,33.0)):
            tag=('BLENDER_XFR' if source==0 else f'DUAL_CAMPAIGN[{source-1}]')+'.CAMPAIGN_HISTORY[4].CAMPAIGN_WEIGHT'
            b.set(tag,weight)
        b.set('CAMPAIGN_HIST_VIEW_INDX',4)
        for source,weight in ((1,22.0),(2,33.0),(0,11.0),(7,11.0)):
            b.set('CAMPAIGN_HIST_VIEW_SOURCE',source); b.scan(2)
            self.assertEqual(b.g('CAMPAIGN_HIST_VIEW_CURRENT.CAMPAIGN_WEIGHT'),weight,source)

class NestedIndexTests(unittest.TestCase):
    def test_nested_history_index_and_expression(self):
        b=Emu.__new__(Emu); b.v={}; b._pcache={}
        b.set('lane',1); b.set('campaign[1].index',3)
        b.set('campaign[1].history[2].weight',7.5)
        self.assertEqual(b.g('campaign[lane].history[campaign[lane].index-1].weight'),7.5)
        self.assertEqual(b.expr('campaign[lane].history[campaign[lane].index-1].weight+2'),9.5)

if __name__=='__main__': unittest.main()
