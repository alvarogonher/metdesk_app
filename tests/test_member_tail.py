"""Advanced member overlays must never acquire another run's tail."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import history_charts
from test_history import historical_fixture


def sample(model):
    data=historical_fixture();six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00']
    bundle={'model':model,'unit':'GW daily average','runs':{},'historyRuns':{}}
    for issue,values in ((six,[6.]*5+[None]*9),(zero,[4.]*14)):
        population={'1':values,'control':values}
        bundle['historyRuns'][issue]={'issue':issue,'scopes':{'UK':deepcopy(population),'NWE':deepcopy(population)},
                                    'countryMembers':{'DE':deepcopy(population)}}
        data['runHistory']['runs'][issue]['models'][model]['scopes']['DE']=deepcopy(values)
    data['ensembleMembers' if model=='eceps' else 'gfsEnsembleMembers']=bundle
    return data,six,zero


def overlay_figure(data,model,scope,picks,selection_map=None):
    six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00']
    runs={issue:data['runHistory']['runs'][issue] for issue in (six,zero)}
    config={'members':['1','control'],'spread':True,'bands':[(5,95),(10,90),(25,75)],'median':True}
    fig=history_charts.daily_chart(data,scope,[model],runs,six,
        ensemble_options={model:{'runs':{issue:config for issue in picks}}},
        selection_map=selection_map if selection_map is not None else {six:{model},zero:{model}})['figure']
    return [t for t in fig['data'] if t.get('fill')=='tonexty' or 'P50 median' in t.get('name','')
            or 'member 1' in t.get('name','') or 'control (unperturbed)' in t.get('name','')]


class IndependentMemberRunTests(unittest.TestCase):
    def test_member_and_control_lines_keep_hover_but_never_fill_legend(self):
        for model in ('eceps','gfsens'):
            data,six,zero=sample(model)
            traces=overlay_figure(data,model,'UK',[six])
            individual=[t for t in traces if 'member 1' in t['name'] or 'control (unperturbed)' in t['name']]
            self.assertEqual(len(individual),2)
            self.assertTrue(all(t.get('showlegend') is False for t in individual))
            self.assertTrue(all('Source issue:' in t['hovertemplate'] for t in individual))
            self.assertTrue(all(t.get('showlegend') is not False for t in traces if t.get('fill')=='tonexty' or 'P50 median' in t['name']))
    def test_percentile_bands_use_paler_fills_without_changing_ranges(self):
        data,six,zero=sample('eceps')
        bands=[t for t in overlay_figure(data,'eceps','UK',[six]) if t.get('fill')=='tonexty']
        self.assertEqual([float(t['fillcolor'].rstrip(')').split(',')[-1]) for t in bands],[.035,.07,.12])
        self.assertTrue(all(t['y']==[6.]*5+[None]*9 for t in bands))

    def test_six_only_has_no_zero_tail_even_with_zero_forecast_selected(self):
        for model in ('eceps','gfsens'):
            for scope in ('UK','NWE','DE'):
                with self.subTest(model=model,scope=scope):
                    data,six,zero=sample(model);original=deepcopy(data)
                    overlays=overlay_figure(data,model,scope,[six])
                    self.assertEqual(len(overlays),6) # three bands, median, member, control
                    for trace in overlays:
                        self.assertIn('_6z ',trace['name'])
                        self.assertEqual(trace['x'],data['dates'])
                        self.assertEqual(trace['y'],[6.]*5+[None]*9)
                        self.assertNotIn('0z tail',trace['name'])
                    self.assertEqual(data,original)

    def test_zero_only_retains_full_horizon_without_six_overlays(self):
        for model in ('eceps','gfsens'):
            data,six,zero=sample(model)
            overlays=overlay_figure(data,model,'UK',[zero])
            self.assertEqual(len(overlays),6)
            self.assertTrue(all('_0z ' in t['name'] and t['y']==[4.]*14 for t in overlays))

    def test_both_picks_show_two_independent_unchanged_populations(self):
        for model in ('eceps','gfsens'):
            data,six,zero=sample(model)
            six_only=overlay_figure(data,model,'UK',[six])
            zero_only=overlay_figure(data,model,'UK',[zero])
            both=overlay_figure(data,model,'UK',[six,zero])
            self.assertEqual(len(both),12)
            self.assertEqual([t for t in both if '_6z ' in t['name']],six_only)
            zero_in_both=[t for t in both if '_0z ' in t['name']]
            # Adding a newer selected member run intentionally recolours the
            # earlier run orange. Every data/hover/coverage/style-geometry field
            # must otherwise remain identical to its standalone blue overlay.
            def without_run_colour(traces):
                result=deepcopy(traces)
                for trace in result:
                    trace.pop('fillcolor',None)
                    trace.get('line',{}).pop('color',None)
                return result
            self.assertEqual(without_run_colour(zero_in_both),without_run_colour(zero_only))
            self.assertIn('249,115,22',zero_in_both[0]['fillcolor'])
            self.assertIn('37,99,235',zero_only[0]['fillcolor'])
            self.assertTrue(all('0z tail' not in t['name'] for t in both))

    def test_unchecked_forecast_run_has_no_advanced_overlays(self):
        data,six,zero=sample('eceps')
        overlays=overlay_figure(data,'eceps','UK',[six,zero],{six:{'eceps'},zero:{'gfsop'}})
        self.assertEqual(len(overlays),6)
        self.assertTrue(all('_6z ' in t['name'] for t in overlays))

    def test_missing_interior_six_point_stays_blank_without_zero_substitution(self):
        data,six,zero=sample('eceps')
        data['ensembleMembers']['historyRuns'][six]['scopes']['UK']['1'][2]=None
        overlays=overlay_figure(data,'eceps','UK',[six])
        member=next(t for t in overlays if t['name'].endswith('member 1'))
        self.assertIsNone(member['y'][2])
        self.assertEqual(member['y'][5:],[None]*9)


if __name__=='__main__':unittest.main()
