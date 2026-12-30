from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import country_view
import history_charts
import selected_comparison
from test_history import historical_fixture


def sample():
    data=historical_fixture()
    for issue,record in data['runHistory']['runs'].items():
        for model,run in record['models'].items():
            run['countryRuns']={}
            for n,code in enumerate(backend.DISPLAY_COUNTRIES):
                values=[float(n+1) if v is not None else None for v in run['scopes']['UK']]
                run['countryRuns'][code]={'issue':run['issue'],'values':values}
    data['countryClimate']={'ES':{'values':[4.]*14,'retrievedAt':data['retrievedAt'],
                                'unit':'GW daily average','referencePeriod':'Supplier unspecified'}}
    return data


class CountryTests(unittest.TestCase):
    def test_exact_nine_country_population_and_unchanged_nwe(self):
        self.assertEqual(len(backend.DISPLAY_COUNTRIES),9)
        original=sample();basket=deepcopy(original['regions']['nwe'])
        enriched=country_view.enrich(original)
        self.assertEqual(enriched['regions']['nwe'],basket)
        self.assertNotIn('ES',backend.COUNTRIES)
        self.assertNotIn('IT',backend.COUNTRIES)
        self.assertNotIn('countryViews',original)

    def test_country_lines_use_own_values_and_selected_models_runs(self):
        data=country_view.enrich(sample())
        selected=data['issues']['eceps']['t00']
        runs={selected:data['runHistory']['runs'][selected]}
        for code in backend.DISPLAY_COUNTRIES:
            chart=history_charts.daily_chart(data,code,['eceps'],runs,selected)['figure']
            trace=next(t for t in chart['data'] if t['name'].startswith('EC ENS ·'))
            self.assertEqual(trace['y'],runs[selected]['models']['eceps']['countryRuns'][code]['values'])
            self.assertFalse(any(t.get('name','').startswith(('MAGMA','GFS op')) for t in chart['data']))

    def test_country_plan_does_not_depend_on_an_unrelated_country_gap(self):
        data=country_view.enrich(sample());a=data['issues']['eceps']['t00'];b=data['issues']['eceps']['y00']
        runs=data['runHistory']['runs']
        runs[a]['models']['eceps']['scopes']['NWE']=[None]*14
        plan=selected_comparison.build(data,{a:runs[a]},{b:runs[b]},['eceps'],['eceps'],scopes=('ES',))
        self.assertTrue(plan['products'])
        p=plan['products'][0]
        current,old,delta=selected_comparison.values(data,plan,'eceps','ES',p)
        self.assertEqual(current,8.)
        self.assertEqual(old,8.)
        self.assertEqual(delta,0.)

    def test_missing_country_is_blank_not_nwe_or_uk_substitute(self):
        original=sample();issue=original['issues']['eceps']['t00']
        original['runHistory']['runs'][issue]['models']['eceps']['countryRuns'].pop('ES')
        data=country_view.enrich(original)
        self.assertTrue(all(v is None for v in data['runHistory']['runs'][issue]['models']['eceps']['scopes']['ES']))
        self.assertTrue(all(v is None for v in data['runHistory']['runs'][issue]['models']['magma']['scopes']['ES']))

    def test_country_norm_and_members_are_country_specific(self):
        data=country_view.enrich(sample());issue=data['issues']['eceps']['t06']
        bundle=data['ensembleMembers']['runs']['t06']
        bundle['countryMembers']={'ES':{'1':[2.]*5+[None]*9,'2':[8.]*5+[None]*9}}
        chart=history_charts.daily_chart(data,'ES',['eceps'],{issue:data['runHistory']['runs'][issue]},issue,['1'],True)['figure']
        normal=next(t for t in chart['data'] if t.get('name')=='MetDesk seasonal norm')
        self.assertEqual(normal['y'],[4.]*14)
        member=next(t for t in chart['data'] if t.get('name','').endswith('member 1'))
        self.assertEqual(member['y'],[2.]*5+[None]*9)

    def test_all_country_flag_assets_parse(self):
        from xml.etree import ElementTree
        for code in backend.DISPLAY_COUNTRIES:
            name='uk' if code=='GB_met_emb' else code.lower()
            self.assertTrue(ElementTree.parse(backend.APP_DIR/'assets'/f'{name}.svg').getroot().tag.endswith('svg'))


if __name__=='__main__':unittest.main()
