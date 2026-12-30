from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import run_matrix
import selected_comparison as sc
from test_history import historical_fixture


def sample():
    data=historical_fixture();data['runHistory']['issueDates']=['2026-12-04','2026-12-05','2026-12-06','2026-12-07']
    return data


class MatrixTests(unittest.TestCase):
    def late_data(self):
        data=sample();zero=data['issues']['eceps']['t00'];source=data['runHistory']['runs'][zero]
        for hour in ('12','18'):
            issue=data['date']+'T'+hour+':00:00Z'
            data['runHistory']['runs'][issue]=deepcopy(source)
            for record in data['runHistory']['runs'][issue]['models'].values():record['issue']=issue
        return data
    def test_eighteen_defaults_use_twelve_without_same_day_zero_or_six(self):
        data=self.late_data();state={};run_matrix.reset(state,data)
        today=[v for v in state['selected_model_runs'] if v.split('|')[1][:10]==data['date']]
        self.assertEqual(today,[run_matrix.cell('eceps',data['date']+'T'+h+':00:00Z') for h in ('12','18')])
        self.assertIn(run_matrix.cell('eceps',data['issues']['eceps']['y00']),state['selected_model_runs'])
    def test_checking_eighteen_removes_redundant_current_runs_but_later_manual_pick_is_respected(self):
        data=self.late_data();zero=run_matrix.cell('eceps',data['date']+'T00:00:00Z')
        six=run_matrix.cell('eceps',data['date']+'T06:00:00Z');twelve=run_matrix.cell('eceps',data['date']+'T12:00:00Z');eighteen=run_matrix.cell('eceps',data['date']+'T18:00:00Z')
        state={'selected_model_runs':[zero,six,twelve],'matrix_epoch':1}
        run_matrix.apply_event(state,data,{'epoch':1,'eventId':'add18','selected':[zero,six,twelve,eighteen]})
        self.assertEqual(state['selected_model_runs'],[twelve,eighteen])
        run_matrix.apply_event(state,data,{'epoch':1,'eventId':'manual0','selected':[zero,twelve,eighteen]})
        self.assertIn(zero,state['selected_model_runs'])
    def test_no_twelve_does_not_remove_only_long_horizon_zero(self):
        data=self.late_data();twelve=data['date']+'T12:00:00Z'
        data['runHistory']['runs'][twelve]['models']['eceps']['scopes']={'UK':[None]*14,'NWE':[None]*14}
        state={};run_matrix.reset(state,data)
        self.assertIn(run_matrix.cell('eceps',data['issues']['eceps']['t00']),state['selected_model_runs'])
    def test_grouped_date_header_and_hour_order_with_default_intersections(self):
        data=sample();state={};run_matrix.reset(state,data)
        spec=run_matrix.descriptor(data,state)
        self.assertEqual([m['label'] for m in spec['models']],list(backend.MODELS.values()))
        self.assertEqual(spec['days'][0],{'id':'2026-12-07','label':'Dec 7','cycles':['06','00'],'width':48})
        self.assertEqual(spec['cycles'],['18','12','06','00'])
        self.assertEqual(len(spec['selected']),4)
        for model in run_matrix.DEFAULT_MODELS:
            expected=[run_matrix.cell(model,data['issues']['eceps'][slot]) for slot in ('t06','t00','y06','y00')]
            self.assertEqual(sorted(value for value in spec['selected'] if value.startswith(model+'|')),sorted(expected))
        self.assertEqual(run_matrix.DEFAULT_MODELS,('eceps',))
        self.assertTrue(all(value.startswith('eceps|') for value in spec['selected']))
        self.assertNotIn(run_matrix.cell('eceps','2026-12-07T18:00:00Z'),spec['available'])

    def test_today_zero_six_remain_visible_while_older_empty_columns_are_hidden(self):
        data=sample();state={};run_matrix.reset(state,data)
        today=data['date'];zero=today+'T00:00:00Z';six=today+'T06:00:00Z'
        for model in backend.MODELS:
            data['runHistory']['runs'][six]['models'][model]['scopes']={'UK':[None]*14,'NWE':[None]*14}
        spec=run_matrix.descriptor(data,state)
        self.assertEqual(spec['days'][0]['cycles'],['06','00'])
        self.assertFalse(any(value.endswith(six) for value in spec['available']))
        data['runHistory']['runs'][six]['models']['gfsens']['scopes']['UK']=[5.]*14
        spec=run_matrix.descriptor(data,state)
        self.assertEqual(spec['days'][0]['cycles'],['06','00'])
        self.assertIn(run_matrix.cell('gfsens',six),spec['available'])
        self.assertNotIn(run_matrix.cell('eceps',six),spec['available'])
        for record in data['runHistory']['runs'].values():
            if record['date']==today:
                for source in record['models'].values():source['scopes']={'UK':[None]*14,'NWE':[None]*14}
        empty_today=run_matrix.descriptor(data,state)['days'][0]
        self.assertEqual(empty_today['id'],today)
        self.assertEqual(empty_today['cycles'],['06','00'])
        self.assertFalse(any(value.split('|',1)[1].startswith(today) for value in run_matrix.descriptor(data,state)['available']))

    def test_today_late_cycles_only_appear_when_available_and_today_is_wider(self):
        data=sample();state={};run_matrix.reset(state,data)
        spec=run_matrix.descriptor(data,state)
        self.assertGreater(spec['days'][0]['width'],spec['days'][1]['width'])
        source=data['runHistory']['runs'][data['issues']['eceps']['t00']]
        twelve=data['date']+'T12:00:00Z';eighteen=data['date']+'T18:00:00Z'
        data['runHistory']['runs'][twelve]=deepcopy(source)
        self.assertEqual(run_matrix.descriptor(data,state)['days'][0]['cycles'],['12','06','00'])
        data['runHistory']['runs'][eighteen]=deepcopy(source)
        self.assertEqual(run_matrix.descriptor(data,state)['days'][0]['cycles'],['18','12','06','00'])

    def test_latest_plus_reference_zero_six_defaults_are_independent_per_model(self):
        data=sample();six=data['issues']['eceps']['t06']
        data['runHistory']['runs'][six]['models']['magma']['scopes']={'UK':[None]*14,'NWE':[None]*14}
        state={};run_matrix.reset(state,data)
        available=run_matrix.available(data)
        for model in run_matrix.DEFAULT_MODELS:
            latest=max(v for v in available if v.startswith(model+'|'))
            expected={latest,*[run_matrix.cell(model,data['issues']['eceps'][slot]) for slot in ('t00','y06','y00')]}
            self.assertEqual(sorted(v for v in state['selected_model_runs'] if v.startswith(model+'|')),sorted(expected))
        self.assertNotIn(run_matrix.cell('magma',six),state['selected_model_runs'])
        self.assertIn(run_matrix.cell('eceps',six),state['selected_model_runs'])

    def test_latest_twelve_does_not_replace_reference_days_zero_and_six(self):
        data=sample();six=data['issues']['eceps']['t06'];twelve=six[:11]+'12:00:00Z'
        data['runHistory']['runs'][twelve]=deepcopy(data['runHistory']['runs'][six])
        state={};run_matrix.reset(state,data)
        for model in run_matrix.DEFAULT_MODELS:
            expected={run_matrix.cell(model,twelve),*[run_matrix.cell(model,data['issues']['eceps'][slot]) for slot in ('t00','y06','y00')]}
            self.assertEqual({v for v in state['selected_model_runs'] if v.startswith(model+'|')},expected)

    def test_missing_reference_six_does_not_select_another_reference_hour(self):
        data=sample();six=data['issues']['eceps']['y06']
        data['runHistory']['runs'][six]['models']['eceps']['scopes']={'UK':[None]*14,'NWE':[None]*14}
        state={};run_matrix.reset(state,data)
        expected={run_matrix.cell('eceps',data['issues']['eceps'][slot]) for slot in ('t06','t00','y00')}
        self.assertEqual(set(state['selected_model_runs']),expected)

    def test_defaults_handle_single_or_missing_model_runs(self):
        data=sample();keep=data['issues']['eceps']['t00']
        for issue,record in data['runHistory']['runs'].items():
            for model in ('eceps','gfsop'):
                if model=='gfsop' or issue!=keep:record['models'][model]['scopes']={'UK':[None]*14,'NWE':[None]*14}
        state={};run_matrix.reset(state,data)
        self.assertEqual(state['selected_model_runs'],[run_matrix.cell('eceps',keep)])
        self.assertFalse(any(v.startswith(('gfsop|','gfsens|')) for v in state['selected_model_runs']))

    def test_latest_zero_is_model_specific_and_deduplicated_with_reference_zero(self):
        data=sample();zero=data['issues']['eceps']['t00']
        data['runHistory']['runs'][zero]['models']['eceps']['scopes']={'UK':[None]*14,'NWE':[None]*14}
        state={};run_matrix.reset(state,data)
        expected={run_matrix.cell('eceps',data['issues']['eceps'][slot]) for slot in ('t06','y06','y00')}
        actual=state['selected_model_runs']
        self.assertEqual(set(actual),expected)
        self.assertEqual(len(actual),len(expected))
        self.assertNotIn(run_matrix.cell('eceps',zero),state['selected_model_runs'])

    def test_frontend_event_is_validated_deduplicated_and_reset_safe(self):
        data=sample();state={};run_matrix.reset(state,data)
        good=run_matrix.cell('magma','2026-12-07T00:00:00Z')
        event={'epoch':state['matrix_epoch'],'eventId':'click-1','selected':[good,'password|not-a-run']}
        self.assertTrue(run_matrix.apply_event(state,data,event))
        self.assertEqual(state['selected_model_runs'],[good])
        self.assertFalse(run_matrix.apply_event(state,data,event))
        run_matrix.reset(state,data)
        self.assertFalse(run_matrix.apply_event(state,data,event))
        self.assertFalse(run_matrix.apply_event(state,data,{'epoch':state['matrix_epoch'],'eventId':'x','selected':[{}]}))

    def test_cell_selection_keeps_only_exact_model_issue_combinations(self):
        data=sample();ec6=data['issues']['eceps']['t06'];ec0=data['issues']['eceps']['t00'];prior=data['issues']['eceps']['y00']
        cells=[run_matrix.cell('eceps',ec6),run_matrix.cell('eceps',ec0),run_matrix.cell('gfsens',ec0),run_matrix.cell('gfsens',prior)]
        selected=run_matrix.selected(data,cells);runs={issue:data['runHistory']['runs'][issue] for issue in selected}
        plan=sc.build(data,runs,{},list(backend.MODELS),[],selected_sources=selected)
        self.assertEqual(plan['modelAnchors']['eceps'],ec6)
        self.assertEqual(plan['modelAnchors']['gfsens'],ec0)
        self.assertEqual(plan['models'],['eceps','gfsens'])
        self.assertNotIn('magma',plan['models'])
        week=next(p for p in plan['products'] if p['name'].startswith('Wk+1'))
        self.assertIsNotNone(sc.values(data,plan,'gfsens','UK',week)[2])

    def test_unchecking_today_zero_never_adds_older_support_runs(self):
        data=sample();six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00'];prior='2026-12-06T00:00:00Z'
        data['runHistory']['runs'][prior]=deepcopy(data['runHistory']['runs'][zero])
        state={};run_matrix.reset(state,data)
        wanted=[run_matrix.cell(model,six) for model in backend.MODELS]
        self.assertTrue(run_matrix.apply_event(state,data,{'epoch':state['matrix_epoch'],'eventId':'uncheck-zero','selected':wanted}))
        self.assertEqual(set(state['selected_model_runs']),set(wanted))
        self.assertFalse(any(value.endswith(prior) for value in state['selected_model_runs']))


if __name__=='__main__':unittest.main()
