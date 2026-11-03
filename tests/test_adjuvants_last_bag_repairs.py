"""SOO October 30 regressions. Rung fixtures plus full HMI-driven scan cases."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from adjuvants_scenarios import Bench
from plc_scan_emulator import Emu


class LastBagRepairTests(unittest.TestCase):
    def rung(self, b, routine, number):
        nodes = dict(b.rungs[('mainprogram', routine.lower())])[number]
        b.run_seq(nodes, True)

    def test_small_positive_final_delivery_and_nonpositive_deltas(self):
        for n in (1, 2):
            for final, delta, expected in ((1, 3.5, 3.5), (1, 0, 0), (1, -1, 0), (0, 3.5, 0), (0, 5, 5)):
                with self.subTest(hopper=n, final=final, delta=delta):
                    b = Emu()
                    h = f'SCH0{n}'
                    for k,v in {'BLENDER_XFR.STATES':32, 'BLENDER_XFR.POSTCONVEY_STABLE_TMR.DN':1,
                                'BLENDER_XFR.ACCOUNT_DONE':0,'BLENDER_XFR.ACTIVE_CONVEY_HOPPER':n,
                                'BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP':5, f'LAST_BAG.{h}_Final':final,
                                f'BLENDER_XFR.{h}_DELIVERED_DELTA_WT':delta,
                                'BLENDER_XFR.CAMPAIGN_WEIGHT':0, f'BLENDER_XFR.{h}_CAMPAIGN_WT':0}.items(): b.set(k,v)
                    self.rung(b,'BLENDER_XFR',124+2*n)
                    self.rung(b,'BLENDER_XFR',124+2*n)
                    self.assertEqual(b.g('BLENDER_XFR.CAMPAIGN_WEIGHT'),expected)
                    self.assertEqual(b.g(f'BLENDER_XFR.{h}_DELIVERED_DELTA_WT'),expected)

    def test_final_convey_retains_owner_until_empty_or_abort(self):
        for n in (1,2):
            for empty,abort,expected in ((0,0,0),(1,0,1),(0,1,1)):
                b=Emu()
                for k,v in {'BLENDER_XFR.STATES':1<<(n+2),'BLENDER_XFR.ACTIVE_CONVEY_HOPPER':n,
                            'LAST_BAG.Phase':4,'SPG_BLP_XFR.TRANS.8':1,'SPG_BLP_XFR.TRANS.10':0,
                            'SPG_BLP_XFR.Paused':0,'BLENDER_XFR.CONVEY_RECOVERY_REQUIRED':0,
                            f'SCH0{n}_EMPTY':empty,'BLENDER_XFR.ABORT_PENDING':abort}.items(): b.set(k,v)
                self.rung(b,'BLENDER_XFR',121)
                self.assertEqual(b.g('BLENDER_XFR.TRANS.5'),expected)

    def test_residual_deadband_does_not_release_transfer_or_complete(self):
        for n in (1,2):
            b=Emu(); h=f'SCH0{n}'
            for k,v in {'BLENDER_XFR.TRANS.7':1,'BLENDER_XFR.ACTIVE_CONVEY_HOPPER':n,
                        f'BLENDER_XFR.{h}_WEIGHT':1.5,'BLENDER_XFR.RESIDUAL_WT_SP':2,
                        f'{h}_EMPTY':0,f'BLENDER_XFR.{h}_TRANSFER_READY':1}.items(): b.set(k,v)
            self.rung(b,'BLENDER_XFR',129+n)
            self.assertEqual(b.g(f'BLENDER_XFR.{h}_TRANSFER_READY'),1)
            self.assertEqual(b.g('BLENDER_XFR.NEXT_HOPPER'),n)

    def test_invalid_weight_never_establishes_discharge_complete(self):
        for n in (1,2):
            b=Emu()
            b.set('BLENDER_XFR.STATES',1<<(n+2))
            b.set('BLENDER_XFR.ACTIVE_CONVEY_HOPPER',n)
            b.set(f'BLENDER_XFR.SCH0{n}_WEIGHT',0)
            b.set(f'X01SCH0{n}_LDC01.EMPTYALM.SP',1)
            b.set('BLENDER_XFR.WEIGHTS_VALID',0)
            self.rung(b,'UTILITY',21)
            self.assertFalse(b.g('aa_conditions_stopping_xfr'))

    def test_abort_cannot_credit_or_complete_last_bag(self):
        for n in (1,2):
            b=Emu()
            for k,v in {'LAST_BAG.Phase_Scan':4,'LAST_BAG.Phase':4,'LAST_BAG.Final_Hopper':n,
                        'LAST_BAG.Hopper_Empty':1,'LAST_BAG.Transferred':0,'LAST_BAG.Target':7,
                        'LAST_BAG.Remaining':7,'LAST_BAG.Tolerance_SP':2,
                        'BLENDER_XFR.TRANS.7':1,'BLENDER_XFR.LAST_CONVEY_HOPPER':n,
                        f'BLENDER_XFR.SCH0{n}_DELIVERED_DELTA_WT':7,
                        'BLENDER_XFR.ABORT_PENDING':1,'BLENDER_XFR.ABORT_REASON':1}.items(): b.set(k,v)
            self.rung(b,'LAST_BAG',31); self.rung(b,'LAST_BAG',32)
            self.assertEqual(b.g('LAST_BAG.Transferred'),0)
            self.assertEqual(b.g('LAST_BAG.Phase'),4)

    def test_small_target_completes_on_both_hoppers(self):
        for n in (1,2):
            b=Bench(dt_ms=100); b.start_sim_session()
            b.set('BLENDER_XFR.MIN_VALID_DELIVERED_WT_SP',5)
            result=b.run_campaign(1,n==1,n==2,{1:0,2:0},(n,7.0),max_s=400)
            self.assertTrue(result['finished'],result)
            self.assertGreaterEqual(result['final_transferred'],5)
            self.assertLessEqual(result['final_transferred'],9)
            self.assertEqual(result['hist_success'],1)
            self.assertEqual(b.out_violations,0)

    def test_pause_in_residual_band_retains_original_reference_and_credits_once(self):
        for n in (1,2):
            b=Bench(dt_ms=100); b.start_sim_session()
            b.setup_campaign(1,n==1,n==2); b.operator_init({1:0,2:0},(n,7.0))
            b.press('SPG_BLP_XFR.Start_PB')
            for _ in range(2000):
                b.operator_step(); b.scan()
                if b.g('LAST_BAG.Phase')==4 and b.g('SPG_BLP_XFR.STATES.4'): break
            else: self.fail('final discharge never started')
            ref=b.g(f'BLENDER_XFR.SCH0{n}_PRECONVEY_WT')
            b.set(f'X01SCH0{n}_LDC01.WT.SIM.Value',1.5)
            b.set('SPG_BLP_XFR.Pause_PB'); b.scan(300)
            self.assertEqual(b.g('LAST_BAG.Phase'),4)
            self.assertEqual(b.g('LAST_BAG.Transferred'),0)
            self.assertEqual(b.g('BLENDER_XFR.ACTIVE_CONVEY_HOPPER'),n)
            self.assertEqual(b.g(f'BLENDER_XFR.SCH0{n}_PRECONVEY_WT'),ref)
            b.press('SPG_BLP_XFR.Resume_PB')
            for _ in range(4000):
                b.operator_step(); b.scan()
                if not b.g('BLENDER_XFR.ENABLED'): break
            else: self.fail('Resume failed to finish')
            self.assertGreaterEqual(b.g('LAST_BAG.Transferred'),5)
            self.assertAlmostEqual(b.g('LAST_BAG.Transferred'),b.g('BLENDER_XFR.CAMPAIGN_WEIGHT'))

    def test_pressure_interruption_preserves_final_reference_until_recovery(self):
        b=Bench(dt_ms=100); b.start_sim_session()
        b.setup_campaign(1,True,False); b.operator_init({1:0},(1,150.0))
        b.press('SPG_BLP_XFR.Start_PB')
        for _ in range(2500):
            b.operator_step(); b.scan()
            if b.g('LAST_BAG.Phase')==4 and b.g('SPG_BLP_XFR.STATES.4'): break
        else: self.fail('final discharge never started')
        ref=b.g('BLENDER_XFR.SCH01_PRECONVEY_WT')
        b.set('SIM_PLANT.P_Air',13.0)
        b.scan(600)
        self.assertEqual(b.g('LAST_BAG.Transferred'),0)
        self.assertEqual(b.g('BLENDER_XFR.SCH01_PRECONVEY_WT'),ref)
        self.assertEqual(b.g('BLENDER_XFR.ACTIVE_CONVEY_HOPPER'),1)
        b.set('SIM_PLANT.P_Air',3.0)
        b.set('SPG_BLP_XFR.Alarm_Reset_PB'); b.scan(5)
        b.set('SPG_BLP_XFR.Alarm_Reset_PB',0)
        b.press('SPG_BLP_XFR.Resume_PB')
        for _ in range(5000):
            b.operator_step(); b.scan()
            if not b.g('BLENDER_XFR.ENABLED'): break
        else: self.fail('pressure recovery did not finish final quantity')
        self.assertAlmostEqual(b.g('LAST_BAG.Transferred'),150.0,delta=2)


if __name__ == '__main__': unittest.main()
