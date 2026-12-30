from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history_charts
import selection
from test_history import historical_fixture


class SelectionTests(unittest.TestCase):
    def test_six_support_runs_enabled_once_and_can_be_unticked(self):
        from copy import deepcopy
        data=historical_fixture();six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00']
        prior='2026-12-06T00:00:00Z'
        data['runHistory']['runs'][prior]=deepcopy(data['runHistory']['runs'][zero])
        state={'selected_run_'+six:True}
        selection.activate_six_support(state,data)
        self.assertTrue(state['selected_run_'+zero])
        self.assertTrue(state['selected_run_'+prior])
        state['selected_run_'+prior]=False
        selection.activate_six_support(state,data)
        self.assertFalse(state['selected_run_'+prior])

    def test_zero_defaults_include_prior_working_day_six_and_zero(self):
        data=historical_fixture();data['runHistory']['runs'].pop(data['issues']['eceps']['t06'])
        state={};anchor,reference=selection.reset_run_state(state,data)
        self.assertEqual(anchor,'2026-12-07T00:00:00Z')
        self.assertEqual(reference,'2026-12-04T00:00:00Z')
        self.assertTrue(state['selected_run_2026-12-04T06:00:00Z'])
        self.assertTrue(state['selected_run_2026-12-04T00:00:00Z'])
        self.assertEqual(selection.previous_working_day('2026-12-07'),'2026-12-04')

    def test_reset_removes_stale_headline_and_unselected_dates(self):
        data=historical_fixture()
        state={'headline_run':'2026-12-05T06:00:00Z','cmp_run_2026-12-05T00:00:00Z':True,
               'reference_old':'desk','ref_model_magma':True,'cmp_model_eceps':True}
        anchor,reference=selection.reset_run_state(state,data)
        self.assertEqual(anchor,'2026-12-07T00:00:00Z')
        self.assertEqual(reference,'2026-12-04T00:00:00Z')
        self.assertEqual(state['headline_run'],anchor)
        self.assertNotIn('cmp_run_2026-12-05T00:00:00Z',state)
        self.assertNotIn('reference_old',state)
        self.assertTrue(state['ref_model_magma'])
        self.assertEqual(set(k for k,v in state.items() if k.startswith('selected_run_') and v),
                         {'selected_run_'+anchor,'selected_run_'+reference,'selected_run_2026-12-04T06:00:00Z'})

    def test_zero_only_selects_previous_zero_and_long_tenors(self):
        data=historical_fixture();data['runHistory']['runs'].pop(data['issues']['eceps']['t06'])
        anchor,reference=selection.default_runs(data)
        self.assertEqual(anchor,'2026-12-07T00:00:00Z')
        self.assertEqual(reference,'2026-12-04T00:00:00Z')
        data['runHistory']['runs'][reference]['models']['eceps']['scopes']['UK']=[10.]*14
        data['runHistory']['runs'][reference]['models']['eceps']['scopes']['NWE']=[60.]*14
        products=history_charts.custom_products(data,anchor,reference)
        self.assertTrue(any(p['name']=='Wk+1' for p in products))
        self.assertTrue(any(p['name']=='WE+1' for p in products))


if __name__=='__main__':unittest.main()
