from collections import OrderedDict
from copy import deepcopy
from datetime import date,datetime,timedelta
from unittest.mock import patch
import json,unittest
import backend,weather_controls,temperature,country_view,charts
from cache_fixture import cached_fixture
from test_temperature import sample

def matching_temperature(wind):
    result=sample();shift=date.fromisoformat(wind['date'])-date.fromisoformat(result['date'])
    result['date']=wind['date']
    result['dates']=[(date.fromisoformat(d)+shift).isoformat() for d in result['dates']]
    runs={}
    for issue,run in result['runs'].items():
        changed=(datetime.fromisoformat(issue.replace('Z','+00:00'))+shift).isoformat().replace('+00:00','Z')
        run['issue']=changed;runs[changed]=run
    result['runs']=runs
    return result

class SharedWeatherControlsTests(unittest.TestCase):
    def setUp(self):
        for name,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
    def test_black_delta_renderer_is_shared_by_wind_solar_temperature(self):
        frontend=(backend.APP_DIR/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        label_function=frontend.split('async function tenorDeltaLabels',1)[1].split('async function applyMode',1)[0]
        self.assertNotIn("if(!['solar','temperature'].includes",label_function)
        self.assertIn("const color='#000000'",label_function)
        self.assertIn("name:'tenor-delta-value-'",label_function)
        self.assertIn("'textfont.color':'#000000'",frontend)
        self.assertIn("'outsidetextfont.color':'#000000'",frontend)
        self.assertIn("bgcolor:'rgba(0,0,0,0)'",label_function)
        self.assertIn("yanchor:value<0?'top':'bottom'",label_function)
        self.assertIn('yshift:value<0?-6:6',label_function)
        self.assertIn('getBoundingClientRect()',label_function)
        self.assertIn('const correction=Math.ceil',label_function)
        self.assertIn('panelPixels-bottomPixels-topPixels',label_function)
        self.assertIn('.card:not(.expanded) .legend{display:none!important}',frontend)
        self.assertIn("showlegend:false,'margin.t':42",frontend)
        self.assertNotIn('showlegend:zoomed',frontend)
    def test_union_retains_solar_only_and_temperature_only_exact_issues(self):
        wind=cached_fixture();solar=deepcopy(wind);solar['metric']='solar'
        issue=max(solar['runHistory']['runs']);del wind['runHistory']['runs'][issue]
        temp=sample();extra='2026-12-14T12:00:00Z';temp['runs'][extra]=deepcopy(next(iter(temp['runs'].values())))
        catalog=weather_controls.catalog(date(2026,12,14),{'wind':wind,'solar':solar},temp)
        picks={'cells':['eceps|'+issue,'eceps|'+extra,'ecaifs|'+extra],'member_runs':['eceps|'+extra]}
        self.assertIn(issue,weather_controls.generation_selection(solar,picks))
        self.assertNotIn(issue,weather_controls.generation_selection(wind,picks))
        self.assertIn(extra,catalog['runHistory']['runs'])
        self.assertEqual(weather_controls.temperature_selection(temp,picks),([extra],[extra]))
    def test_solar_reaggregates_cached_means_members_norm_without_ireland(self):
        data=cached_fixture();data['metric']='solar';issue=max(data['runHistory']['runs'])
        for record in data['runHistory']['runs'].values():
            for model,run in record['models'].items():run['countryRuns']['IE']['values']=[None]*len(data['dates'])
        data['countryClimate']={c:{'values':[1.]*len(data['dates']),'unit':'GW daily average'} for c in backend.SOLAR_COUNTRIES}
        countries={c:{'1':[2.]*len(data['dates']),'control':[3.]*len(data['dates'])} for c in backend.SOLAR_COUNTRIES}
        data['ensembleMembers']={'model':'eceps','unit':'GW daily average','historyRuns':{issue:{'issue':issue,'countryMembers':countries,'scopes':{'UK':{}}}}}
        original=deepcopy(data)
        result=backend.load_snapshot(backend.save_snapshot(data))
        run=result['runHistory']['runs'][issue]['models']['eceps']
        for i,value in enumerate(run['scopes']['NWE']):
            expected=[run['countryRuns'][c]['values'][i] for c in backend.SOLAR_COUNTRIES]
            self.assertEqual(value,sum(expected) if all(v is not None for v in expected) else None)
        self.assertEqual(set(result['regions']['nwe']['countryBasket']),backend.SOLAR_COUNTRIES)
        self.assertEqual(result['ensembleMembers']['historyRuns'][issue]['scopes']['NWE']['1'],[10.]*len(data['dates']))
        self.assertEqual(result['regions']['nwe']['seasonalNorm']['values'],[5.]*len(data['dates']))
        self.assertEqual(data,original);self.assertEqual(backend.COUNTRIES,{'IE','FR','DE','NL','BE','DK'})
    def test_solar_missing_denmark_is_not_filled_or_replaced_by_ireland(self):
        data=cached_fixture();data['metric']='solar'
        for record in data['runHistory']['runs'].values():
            for run in record['models'].values():run['countryRuns']['DK']['values']=[None]*len(data['dates'])
        result=backend.load_snapshot(backend.save_snapshot(data))
        self.assertTrue(all(v is None for r in result['runHistory']['runs'].values() for v in r['models']['eceps']['scopes']['NWE']))
    def test_one_control_set_changes_all_three_grids_without_fetching(self):
        from streamlit.testing.v1 import AppTest
        wind=cached_fixture();solar=deepcopy(wind);solar['metric']='solar'
        backend.save_snapshot(wind);backend.save_snapshot(solar);temp=matching_temperature(wind)
        with patch.object(temperature,'CACHE',{temp['date']:temp}),patch.object(temperature,'fetch_run',side_effect=AssertionError('No control-change downloads')):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(len([t for t in app.toggle if t.label=='Members']),1)
            app.toggle(key='member_curves').set_value(False)
            app.toggle(key='member_band').set_value(False)
            app.toggle(key='country_show_revisions').set_value(False)
            app.toggle(key='country_show_levels').set_value(True).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            grids=[json.loads(c.proto.json_args) for c in app.get('component_instance') if 'cards' in json.loads(c.proto.json_args)]
            self.assertEqual(len(grids),4)  # Wind, Solar, Temperature, Overview.
            self.assertTrue(all(not g['show_revisions'] and g['show_levels'] for g in grids))
            axes=[card['figure']['layout']['xaxis'] for grid in grids for card in grid['cards'] if card.get('metric')!='bmrs']
            for axis in axes:
                self.assertTrue(axis['autorange'])
                for field in ('tickvals','ticktext','tickangle'):
                    self.assertEqual(axis[field],axes[0][field])
            for grid in grids:
                for card in grid['cards']:
                    self.assertFalse(any(' member ' in t.get('name','') or t.get('name','').endswith(' control') for t in card['figure']['data']))
    def test_shared_ec_selection_and_one_decimal_blue_deltas(self):
        from streamlit.testing.v1 import AppTest
        wind=cached_fixture();solar=deepcopy(wind);solar['metric']='solar';temp=matching_temperature(wind)
        backend.save_snapshot(wind);backend.save_snapshot(solar)
        issue=max(temp['runs'])
        with patch.object(temperature,'CACHE',{temp['date']:temp}):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            app.session_state['selected_model_runs']=['eceps|'+issue];app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            for tab in app.tabs[1:4]:
                grid=next(json.loads(c.proto.json_args) for c in tab.get('component_instance') if 'cards' in json.loads(c.proto.json_args))
                for card in grid['cards']:
                    traces=card['figure']['data']
                    means=[t for t in traces if t.get('name','').startswith('EC ENS ·') and t.get('type')=='scatter']
                    self.assertTrue(all(t['name'].endswith(charts.legend_run_id(issue)) for t in means))
                    for trace in traces:
                        if trace.get('type')=='bar' and trace.get('yaxis')=='y2':
                            self.assertEqual(trace['marker']['color'],'#2563eb')
                            self.assertTrue(all(not text or len(text.split('.')[-1])==1 for text in trace.get('text',[])))
    def test_temperature_weekends_shaded_only_on_daily_subplot(self):
        from streamlit.testing.v1 import AppTest
        data=sample();start=date.fromisoformat(data['dates'][0]);data['dates']=[(start+timedelta(days=i)).isoformat() for i in range(14)]
        for run in data['runs'].values():
            for pop in run['countries'].values():
                for member,values in pop.items():pop[member]=values*7
        with patch.object(temperature,'CACHE',{data['date']:data}):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(data['date']);app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        grid=next(json.loads(c.proto.json_args) for c in app.tabs[3].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
        for card in grid['cards']:
            shaded=[s for s in card['figure']['layout'].get('shapes',[]) if s.get('fillcolor')==charts.WEEKEND_BACKGROUND]
            self.assertEqual(len(shaded),2)
            self.assertTrue(all(s['xref']=='x' and s['yref']=='y domain' for s in shaded))

if __name__=='__main__':unittest.main()
