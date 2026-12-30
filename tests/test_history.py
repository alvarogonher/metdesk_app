from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history
import history_charts
from test_backend import fixture


def historical_fixture():
    data=backend.view_for_cycle(fixture(),"06");runs={}
    for slot in ("t00","t06","y00","y06"):
        issue=data['issues']['eceps'][slot]
        models={}
        for model in backend.MODELS:
            models[model]={'issue':issue,'retrievedAt':data['retrievedAt'],'scopes':{
                'UK':deepcopy(data['wind']['eceps'][slot]),'NWE':deepcopy(data['regions']['nwe']['wind']['eceps'][slot])}}
        runs[issue]={'date':issue[:10],'cycle':issue[11:13],'models':models}
    data['runHistory']={'runs':runs}
    data['ensembleMembers']={'runs':{'t06':{'issue':data['issues']['eceps']['t06'],'scopes':{
        scope:{'1':[6.]*5+[None]*9,'2':[8.]*5+[None]*9} for scope in ('UK','NWE')}}}}
    return data


class HistoryTests(unittest.TestCase):
    def test_summary_format_and_regional_calculation(self):
        data=historical_fixture();anchor=data['issues']['eceps']['t00'];ref=data['issues']['eceps']['y00']
        uk=history_charts.summary_lines(data,'UK',anchor,ref)
        nwe=history_charts.summary_lines(data,'NWE',anchor,ref)
        self.assertEqual(uk[0]['text'],'🔴 Bal-Wk, 8–13 Dec: 5.0 GW, down by 5.0 GW (vs Fri 4 Dec 0z)')
        self.assertEqual(nwe[0]['level'],60.)
        self.assertEqual(nwe[0]['change'],0.)
        self.assertIn('unchanged',nwe[0]['text'])
        self.assertTrue(any(row['tenor']=='WE+1' for row in uk))
        self.assertTrue(any(row['tenor']=='Wk+2' for row in uk))
        self.assertIn('<strong>Bal-Wk</strong>',uk[0]['html'])
        self.assertIn('<strong>down by 5.0 GW</strong>',uk[0]['html'])

    def test_revision_bar_colours_follow_unrounded_sign(self):
        self.assertEqual(history_charts.revision_colors([1,-1,0,None,1e-5,-1e-5]),
                         ['#16a34a','#dc2626','#94a3b8','#94a3b8','#16a34a','#dc2626'])
        data=historical_fixture();anchor=data['issues']['eceps']['t00'];ref=data['issues']['eceps']['y00']
        bars,_=history_charts.custom_bars(data,'UK',['eceps'],anchor,ref)
        for trace in bars['tenor-revisions']['figure']['data']:
            self.assertEqual(list(trace['marker']['color']),history_charts.revision_colors(trace['y']))

    def test_daily_chart_contains_only_selected_run_model_pairs(self):
        data=historical_fixture();runs=history.usable_runs(data)
        anchor=data['issues']['eceps']['t00'];ref=data['issues']['eceps']['y06']
        fig=history_charts.daily_chart(data,'UK',['eceps'],{anchor:runs[anchor]},anchor,
            reference_models=['magma'],reference_runs={ref:runs[ref]})['figure']
        names=[t.get('name','') for t in fig['data']]
        self.assertEqual(len(names),2)
        self.assertIn('EC ENS · 07_0z',names)
        self.assertIn('MAGMA · 04_6z',names)
        self.assertNotIn('EC ENS · 04_0z',names)

    def test_18z_magma_pair_is_next_day_01_archive(self):
        issue='2026-12-06T18:00:00Z'
        actual,pair=history.pair_magma(issue,['2026-12-07T00:00:00Z','2026-12-07T01:00:00Z','2026-12-07T16:00:00Z'],
            {'18':'01:04'},datetime(2026,12,7,16,tzinfo=timezone.utc))
        self.assertEqual(actual,'2026-12-07T01:00:00Z')
        self.assertIn('approximate',pair['method'])

    def test_unaligned_latest_magma_is_not_substituted(self):
        actual,_=history.pair_magma('2026-12-07T00:00:00Z',['2026-12-07T14:00:00Z'],
            {'00':'07:40'},datetime(2026,12,7,16,tzinfo=timezone.utc))
        self.assertIsNone(actual)

    def test_run_toggles_filter_dates_and_cycles(self):
        data=historical_fixture()
        selected=history_charts.selected_runs(data,['00'],['2026-12-04'])
        self.assertEqual(list(selected),['2026-12-04T00:00:00Z'])

    def test_member_overlay_only_on_selected_ec_line_model(self):
        data=historical_fixture();anchor=data['issues']['eceps']['t06'];runs=history.usable_runs(data)
        result=history_charts.daily_chart(data,'UK',['magma'],runs,anchor,['1'],True)['figure']
        self.assertTrue(all('member' not in t.get('name','').lower() and 'P10' not in t.get('name','') for t in result['data']))
        result=history_charts.daily_chart(data,'UK',['eceps'],runs,anchor,['1'],True)['figure']
        self.assertTrue(any(t.get('name','').endswith('member 1') for t in result['data']))

    def test_latest_zero_and_six_are_both_thick(self):
        data=historical_fixture();runs=history.usable_runs(data)
        result=history_charts.daily_chart(data,'UK',['eceps'],runs,data['issues']['eceps']['y00'])['figure']
        for trace in result['data']:
            if trace.get('name','').startswith('EC ENS · 07_'):
                self.assertEqual(trace['line']['width'],3.8)
                self.assertEqual(trace['opacity'],1)
            elif trace.get('name','').startswith('EC ENS · 04_'):
                self.assertEqual(trace['line']['width'],2.0)

    def test_different_reference_model_does_not_invent_same_model_revision(self):
        data=historical_fixture();anchor=data['issues']['eceps']['t06'];ref=data['issues']['eceps']['t00']
        bars,_=history_charts.custom_bars(data,'UK',['gfsop'],anchor,ref,reference_models=['eceps'])
        self.assertTrue(all(v is None for t in bars['tenor-revisions']['figure']['data'] for v in t['y']))

    def test_only_latest_zero_is_emphasized_if_six_missing(self):
        data=historical_fixture();data['runHistory']['runs'].pop(data['issues']['eceps']['t06'])
        runs=history.usable_runs(data)
        result=history_charts.daily_chart(data,'UK',['eceps'],runs,data['issues']['eceps']['t00'])['figure']
        current=[t for t in result['data'] if t.get('name','').startswith('EC ENS · 07_')]
        self.assertEqual(len(current),1)
        self.assertIn('_0z',current[0]['name'])
        self.assertEqual(current[0]['line']['width'],3.8)

    def test_custom_bars_have_values_but_no_members(self):
        data=historical_fixture();anchor=data['issues']['eceps']['t06'];ref=data['issues']['eceps']['t00']
        bars,products=history_charts.custom_bars(data,'UK',['eceps'],anchor,ref)
        self.assertEqual(products[0]['end'],'2026-12-12')
        self.assertTrue(products[0]['partial'])
        for chart in bars.values():
            self.assertTrue(all(t['type']=='bar' and t['text'] for t in chart['figure']['data']))

    def test_short_revision_labels_and_lower_level_legend(self):
        data=historical_fixture();anchor=data['issues']['eceps']['t00'];ref=data['issues']['eceps']['y00']
        bars,_=history_charts.custom_bars(data,'UK',['eceps'],anchor,ref)
        axis=bars['tenor-revisions']['figure']['layout']['xaxis']
        self.assertEqual(axis['ticktext'][0],'Bal-Wk 08-13')
        self.assertTrue(all('<br>' not in t and 'Dec' not in t for t in axis['ticktext']))
        levels=bars['tenor-levels']['figure']['layout']
        self.assertLess(levels['legend']['y'],-.2)
        self.assertEqual(levels['legend']['yanchor'],'top')
        self.assertGreaterEqual(levels['margin']['b'],140)
        self.assertGreaterEqual(levels['legend']['font']['size'],11)


if __name__=='__main__':unittest.main()
