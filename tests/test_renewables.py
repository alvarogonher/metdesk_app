from collections import OrderedDict
from copy import deepcopy
from datetime import date
from unittest.mock import patch
import json,unittest
import backend,renewables,renewables_view,selected_comparison,ensemble,history,weather_refresh
from cache_fixture import cached_fixture

def sources():
    wind=cached_fixture();solar=deepcopy(wind);solar['metric']='solar'
    return wind,solar

class RenewablesTests(unittest.TestCase):
    def test_exact_country_totals_and_nwe_use_same_five_countries(self):
        wind,solar=sources();before=deepcopy((wind,solar));data=renewables.build(wind,solar)
        issue=wind['issues']['eceps']['t00'];run=data['runHistory']['runs'][issue]['models']['eceps']
        self.assertEqual(run['scopes']['UK'],[10.]*14)
        self.assertEqual(run['scopes']['NWE'],[100.]*14)
        self.assertEqual(set(data['regions']['nwe']['countryBasket']),{'FR','DE','NL','BE','DK'})
        self.assertEqual((wind,solar),before)
    def test_missing_fuel_remains_missing_and_zero_is_valid(self):
        wind,solar=sources();issue=wind['issues']['eceps']['t00']
        solar['runHistory']['runs'][issue]['models']['eceps']['countryRuns']['GB_met_emb']['values'][:2]=[None,0.]
        data=renewables.build(wind,solar)
        self.assertEqual(data['runHistory']['runs'][issue]['models']['eceps']['scopes']['UK'][:2],[None,5.])
    def test_mismatched_exact_model_archives_are_not_combined(self):
        wind,solar=sources();issue=wind['issues']['eceps']['t00']
        solar['runHistory']['runs'][issue]['models']['magma']['issue']='2026-12-07T09:00:00Z'
        run=renewables.build(wind,solar)['runHistory']['runs'][issue]['models']['magma']
        self.assertIsNone(run['issue']);self.assertTrue(all(v is None for v in run['scopes']['UK']))
    def test_wrong_report_date_or_units_rejected(self):
        for field,value in [('date','2026-12-08'),('unit','MW')]:
            wind,solar=sources();solar[field]=value
            with self.assertRaises(ValueError):renewables.build(wind,solar)
    def test_members_combined_by_id_before_percentiles_not_sum_of_percentiles(self):
        wind,solar=sources();issue=wind['issues']['eceps']['t00']
        for data,pair in ((wind,(1.,9.)),(solar,(9.,1.))):
            countries={c:{'1':[pair[0]]*14,'2':[pair[1]]*14,'control':[5.]*14} for c in backend.DISPLAY_COUNTRIES}
            data['ensembleMembers']={'model':'eceps','runs':{},'historyRuns':{issue:{'issue':issue,'countryMembers':countries,'scopes':{'UK':countries['GB_met_emb']}}}}
        data=renewables.build(wind,solar);saved=history.member_run(data,issue)
        self.assertEqual(saved['countryMembers']['GB_met_emb']['1'],[10.]*14)
        self.assertEqual(saved['countryMembers']['GB_met_emb']['2'],[10.]*14)
        self.assertEqual(saved['scopes']['NWE']['1'],[50.]*14)
        self.assertEqual(ensemble.population_audit(data,issue)['ids'],['1','2'])
    def test_members_require_matching_issue_and_shared_audited_ids(self):
        wind,solar=sources();issue=wind['issues']['eceps']['t00']
        for data,ids in ((wind,('1','2')),(solar,('2','3'))):
            countries={'GB_met_emb':{m:[2.]*14 for m in ids}}
            data['ensembleMembers']={'runs':{},'historyRuns':{issue:{'issue':issue,'countryMembers':countries,'scopes':{'UK':countries['GB_met_emb']}}}}
        data=renewables.build(wind,solar)
        self.assertEqual(set(history.member_run(data,issue)['countryMembers']['GB_met_emb']),{'2'})
        solar['ensembleMembers']['historyRuns'][issue]['issue']='2026-12-07T06:00:00Z'
        self.assertIsNone(history.member_run(renewables.build(wind,solar),issue))
    def test_fuel_contributions_use_total_sources_and_reconcile(self):
        wind,solar=sources();data=renewables.build(wind,solar);data=__import__('country_view').enrich(data)
        runs=data['runHistory']['runs'];selected={i:{'eceps'} for i in runs}
        plan=selected_comparison.build(data,runs,{},['eceps'],[],selected_sources=selected)
        for scope in ('UK','NWE','DE'):
            for product in plan['products']:
                delta=selected_comparison.values(data,plan,'eceps',scope,product)[2]
                parts=renewables.contribution_values(data,plan,'eceps',scope,product)
                if delta is not None:self.assertAlmostEqual(sum(x['delta'] for x in parts.values()),delta)
        rows=renewables_view.attribution_rows(data,{'UK':plan},['UK'])
        self.assertTrue(any(r['Total Δ GW'] is not None for r in rows))
    def test_norm_is_sum_of_separate_country_norms(self):
        wind,solar=sources()
        for data,value in ((wind,1.),(solar,2.)):
            data['countryClimate']={c:{'values':[value]*14,'unit':'GW daily average'} for c in backend.DISPLAY_COUNTRIES}
        data=renewables.build(wind,solar)
        self.assertEqual(data['countryClimate']['GB_met_emb']['values'],[3.]*14)
        self.assertEqual(data['regions']['nwe']['seasonalNorm']['values'],[15.]*14)
    def test_removed_tab_never_builds_combined_forecasts_or_members(self):
        from streamlit.testing.v1 import AppTest
        wind,solar=sources()
        with patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]),patch.object(backend,'_solar_snapshots',OrderedDict()),patch.object(backend,'_solar_published',[]),patch.object(weather_refresh,'collect',side_effect=AssertionError('No tab downloads')),patch.object(renewables,'build',side_effect=AssertionError('No combined processing')):
            backend.save_snapshot(wind);backend.save_snapshot(solar)
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([t.label for t in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
        specs=[json.loads(c.proto.json_args) for c in app.tabs[2].get('component_instance')]
        grid=next(s for s in specs if 'cards' in s)
        self.assertEqual(len(grid['cards']),10);self.assertTrue(grid['show_revisions'])
        self.assertTrue(all(c['metric']=='solar' for c in grid['cards']))
        summaries=[s['text'] for s in specs if 'text' in s]
        self.assertTrue(all('Solar update' in s for s in summaries))
        self.assertNotIn('renewables',app.selectbox(key='risk_metric').options)
        self.assertFalse(any('/ Solar ' in s for s in summaries))
        self.assertTrue(any('Last retrieved' in m.value for m in app.sidebar.markdown))
        self.assertFalse(any('Beyond the selected6z horizon' in c.value or c.value.startswith('Loaded ') for c in app.caption))
        self.assertEqual([t.label for t in app.sidebar.toggle][:3],['Percentile bands','Members','P50 median'])

if __name__=='__main__':unittest.main()
