from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history
import member_matrix as mm
import selected_comparison as sc
import selection
import run_matrix
from test_history import historical_fixture


def sample():
    data=historical_fixture();issue=data['issues']['eceps']['t06']
    plan=sc.build(data,{issue:data['runHistory']['runs'][issue]}, {},['eceps','gfsens'],[])
    return data,plan


class MemberMatrixTests(unittest.TestCase):
    def test_empty_by_default_and_only_real_ensemble_rows(self):
        data,plan=sample();state={};caps,removed=mm.sync(state,data,plan)
        spec=mm.descriptor(state,caps)
        self.assertFalse(spec['selected']);self.assertFalse(removed)
        self.assertEqual([m['id'] for m in spec['models']],list(backend.ENSEMBLE_KEYS))
        issue=data['issues']['eceps']['t06']
        self.assertIn('1',spec['cells'][mm.key('eceps',issue)]['ids'])
        self.assertNotIn('control',spec['cells'][mm.key('eceps',issue)]['ids'])  # fixture has no control
        self.assertNotIn(mm.key('gfsop',issue),spec['cells'])
        self.assertEqual(spec['days'][0]['cycles'],['06','00'])

    def test_advanced_selection_leaves_toggles_off_and_rejects_bad_cells(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        state['member_band']=False;state['member_median']=False;state['member_curves']=False
        issue=data['issues']['eceps']['t06'];good=mm.key('eceps',issue)
        event={'epoch':state['member_matrix_epoch'],'eventId':'one','selected':[good,mm.key('gfsop',issue),mm.cell('eceps',issue,'9999')]}
        self.assertTrue(mm.apply_event(state,caps,event))
        self.assertEqual(state['selected_member_runs'],[good])
        self.assertIn(mm.key('eceps',issue),state['selected_model_runs'])
        self.assertFalse(state['member_curves']);self.assertFalse(state['member_band']);self.assertFalse(state['member_median'])
        self.assertEqual(state['selected_band_ranges'],['P5–P95','P10–P90','P25–P75'])
        self.assertEqual(set(mm.selected(state)['eceps'][issue]),set(caps[good]['ids']))
        self.assertFalse(mm.apply_event(state,caps,event))
        stale={**event,'eventId':'two','epoch':state['member_matrix_epoch']-1}
        self.assertFalse(mm.apply_event(state,caps,stale))

    def test_unchecking_last_member_leaves_no_overlay_model(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'one','selected':[mm.key('eceps',data['issues']['eceps']['t06'])]})
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'two','selected':[]})
        self.assertFalse(any(mm.selected(state).values()))

    def test_forecast_model_deselection_clears_unavailable_member_cells(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        good=mm.key('eceps',data['issues']['eceps']['t06'])
        state['selected_member_runs']=[good]
        state['selected_model_runs']=[]
        caps,removed=mm.sync(state,data,plan)
        self.assertEqual(removed,{good})

    def test_no_saved_current_population_uses_provisional_ids_not_fake_data(self):
        data,plan=sample();plan['modelAnchors']['eceps']=data['issues']['eceps']['t00']
        caps=mm.catalog(data,plan)
        cap=caps[mm.key('eceps',data['issues']['eceps']['t00'])]
        self.assertTrue(cap['provisional'])
        self.assertIn('1',cap['ids'])
        self.assertFalse(history.member_run(data,data['issues']['eceps']['t00']))

    def test_all_members_are_independent_across_selected_dates_and_runs(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00']
        picks=[mm.key('eceps',six),mm.key('eceps',zero)]
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'two-runs','selected':picks})
        self.assertEqual(set(mm.selected(state)['eceps']),{zero,six})
        for issue in (zero,six):self.assertEqual(set(mm.selected(state)['eceps'][issue]),set(caps[mm.key('eceps',issue)]['ids']))
        self.assertEqual(set(state['selected_member_runs']),set(picks))

    def test_six_member_cell_only_enables_matching_forecast_not_support_dates(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        run=mm.key('eceps',data['issues']['eceps']['t06'])
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'six-only','selected':[run]})
        self.assertEqual(state['selected_model_runs'],[run])

    def test_all_includes_control_and_reexpands_after_exact_issue_loading(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        issue=data['issues']['eceps']['t00'];run=mm.key('eceps',issue)
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'all','selected':[run]})
        caps[run].update(ids=['1','2','3','control'],provisional=False)
        with patch.object(mm,'catalog',return_value=caps):mm.sync(state,data,plan)
        self.assertEqual(set(mm.selected(state)['eceps'][issue]),{'1','2','3','control'})
        self.assertEqual(state['selected_member_runs'],[run])

    def test_new_checked_run_does_not_override_display_preferences(self):
        data,plan=sample();state={};caps,_=mm.sync(state,data,plan)
        state.update(member_band=False,member_median=False,selected_band_ranges=['P10–P90'])
        run=next(iter(caps))
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'restore','selected':[run]})
        self.assertFalse(state['member_band']);self.assertFalse(state['member_median'])
        self.assertEqual(state['selected_band_ranges'],['P10–P90'])

    def test_current_working_zero_default_only_on_all_off(self):
        data,plan=sample();state={'selected_model_runs':list(run_matrix.available(data))}
        caps,_=mm.sync(state,data,plan)
        self.assertEqual(state['selected_member_runs'],[mm.key('eceps',data['issues']['eceps']['t00'])])
        self.assertTrue(state['member_band'])
        self.assertFalse(state['member_median']);self.assertTrue(state['member_curves'])
        self.assertNotIn('all_member_curves',state)
        self.assertEqual(state['selected_band_ranges'],['P5–P95','P10–P90','P25–P75'])
        mm.apply_event(state,caps,{'epoch':state['member_matrix_epoch'],'eventId':'uncheck-default','selected':[]})
        state['member_band']=False
        mm.sync(state,data,plan)
        self.assertEqual(state['selected_member_runs'],[])
        self.assertFalse(state['member_band'])

    def test_previous_working_day_members_are_not_selected_by_default(self):
        for day in ('2026-12-05','2026-12-06','2026-12-07'):
            data,_=sample();data['date']=day
            caps={}
            for issue in (day+'T00:00:00Z','2026-12-04T00:00:00Z'):
                caps[mm.key('eceps',issue)]={'model':'eceps','issue':issue,'ids':['1'],'provisional':True}
            state={'selected_model_runs':list(caps)}
            with patch.object(mm,'catalog',return_value=caps):mm.sync(state,data)
            self.assertEqual(state['selected_member_runs'],[mm.key('eceps',day+'T00:00:00Z')])
            self.assertTrue(state['member_curves']);self.assertNotIn('all_member_curves',state)

    def test_old_two_zero_session_default_drops_previous_day_once(self):
        data,_=sample();prior=selection.previous_working_day(data['date'])+'T00:00:00Z'
        state={'selected_model_runs':list(run_matrix.available(data)),'advanced_defaults_version':2,
            'member_matrix_version':3,'member_toggle_version':1,'advanced_display_version':3,
            'member_matrix_signature':(data['date'],tuple(data['runHistory'].get('issueDates',[]))),
            'selected_member_runs':sorted([mm.key('eceps',data['date']+'T00:00:00Z'),mm.key('eceps',prior)]),
            'member_band':False,'member_median':True,'member_curves':False}
        mm.sync(state,data)
        self.assertEqual(state['advanced_defaults_version'],3)
        self.assertEqual(state['selected_member_runs'],[mm.key('eceps',data['date']+'T00:00:00Z')])
        self.assertFalse(state['member_band']);self.assertTrue(state['member_median']);self.assertFalse(state['member_curves'])

    def test_updated_defaults_migrate_once_then_preserve_manual_member_switches(self):
        data,_=sample();state={'selected_model_runs':list(run_matrix.available(data)),
            'advanced_defaults_version':1,'all_member_curves':True,'member_curves':False,
            'member_band':False,'member_median':True}
        mm.sync(state,data)
        self.assertEqual(state['advanced_defaults_version'],3)
        self.assertEqual(state['selected_member_runs'],[mm.key('eceps',data['issues']['eceps']['t00'])])
        self.assertTrue(state['member_curves']);self.assertNotIn('all_member_curves',state)
        self.assertFalse(state['member_band']);self.assertTrue(state['member_median'])
        state.update(member_curves=False,selected_member_runs=[])
        mm.sync(state,data)
        self.assertFalse(state['member_curves'])
        self.assertEqual(state['selected_member_runs'],[])

    def test_members_default_migrates_once_without_changing_selected_issues(self):
        data,plan=sample();state={'selected_model_runs':list(run_matrix.available(data))}
        mm.sync(state,data,plan)
        selected=list(state['selected_member_runs'])
        state.update(advanced_display_version=2,member_curves=False,member_band=False,member_median=True)
        mm.sync(state,data,plan)
        self.assertTrue(state['member_curves'])
        self.assertEqual(state['selected_member_runs'],selected)
        self.assertFalse(state['member_band']);self.assertTrue(state['member_median'])
        state['member_curves']=False
        mm.sync(state,data,plan)
        self.assertFalse(state['member_curves'])

    def test_display_preferences_only_reset_once_on_migration(self):
        data,plan=sample();state={'member_band':True,'member_median':True}
        mm.sync(state,data,plan)
        self.assertTrue(state['member_band']);self.assertFalse(state['member_median'])
        state['member_band']=False
        mm.sync(state,data,plan)
        self.assertFalse(state['member_band'])


if __name__=='__main__':unittest.main()
