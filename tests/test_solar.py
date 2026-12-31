from collections import OrderedDict
from copy import deepcopy
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend,history,solar,model_revisions,selected_comparison,summary_copy,weather_refresh
from cache_fixture import cached_fixture
from test_backend import fixture
from view_state import NamespacedState

def sample():
    data=cached_fixture();data['metric']='solar'
    return data

class SolarTests(unittest.TestCase):
    def setUp(self):
        for key,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,key,value);p.start();self.addCleanup(p.stop)
    def test_solar_and_wind_ram_caches_are_isolated(self):
        wind=backend.save_snapshot(fixture());generation=fixture();generation['metric']='solar'
        solar_path=backend.save_snapshot(generation)
        self.assertEqual(backend.snapshots(),[wind]);self.assertEqual(backend.snapshots('solar'),[solar_path])
        self.assertEqual(backend.load_snapshot(solar_path)['metric'],'solar')
        self.assertNotIn('metric',backend.load_snapshot(wind))
    def test_solar_seed_is_generation_not_temperature_or_irradiance(self):
        data=solar.seed(date(2026,12,14))
        self.assertEqual(data['metric'],'solar');self.assertEqual(data['unit'],'GW daily average')
        self.assertEqual(set(data['regions']['nwe']['countryBasket']),{'FR','DE','NL','BE','DK'})
        backend.validate(data)
    def test_exact_solar_mean_and_unit_conversion_and_zero(self):
        calls=[]
        def api(path,params,auth):
            calls.append((path,params))
            if path=='/dtgs':return {'data':['2026-12-15T12:00:00Z'],'request':{'created':'now'}}
            return {'data':[{'dtg':'2026-12-15T12:00:00Z','member':'control','value':9999},
                            {'dtg':'2026-12-15T12:00:00Z','member':'mean','value':0}], 'request':{'created':'now'}}
        with patch.object(backend,'engine',return_value=SimpleNamespace(api=api)):
            result=history.fetch_mean_run('eceps','2026-12-14T00:00:00Z',['2026-12-15'],'offline',element='solar')
        self.assertEqual(result['values'],[0.]);self.assertTrue(all(p['element']=='solar' for _,p in calls))
        self.assertEqual(calls[-1][1]['mean'],1)
    def test_wind_cache_cannot_supply_a_same_issue_solar_country(self):
        data=solar.seed(date(2026,12,14));wind=cached_fixture()
        with patch.object(backend,'load_snapshot',return_value=wind):cached=history.cached_country_runs(data,[Path('wind.memory')])
        self.assertFalse(cached)
    def test_solar_rollback_does_not_replace_wind_or_publish_partial_data(self):
        old=backend.save_snapshot(fixture())
        with self.assertRaises(RuntimeError):
            with backend.refresh_transaction():
                backend.save_snapshot(solar.seed(date(2026,12,14)))
                raise RuntimeError('supplier failed')
        self.assertEqual(backend.snapshots(),[old]);self.assertEqual(backend.snapshots('solar'),[])
    def test_solar_style_and_header_have_solar_units_and_direction_colours(self):
        self.assertEqual(summary_copy.update_heading('Solar','UK','2026-12-14T00:00:00Z'),'Solar update ☀️ — 14 Dec, EC ENS UK 0z versus reference unavailable:')
        self.assertIn('#63be7b',model_revisions.gradient(1,1,'solar'))
        self.assertIn('#f8696b',model_revisions.gradient(-1,1,'solar'))
        self.assertEqual(model_revisions.gradient(1,1,'solar'),model_revisions.gradient(1,1))
        self.assertEqual(model_revisions.gradient(-1,1,'solar'),model_revisions.gradient(-1,1))
        self.assertNotIn('#f99e42',model_revisions.gradient(1,1,'solar'))
        self.assertNotIn('#63a0e6',model_revisions.gradient(-1,1,'solar'))
    def test_control_state_is_namespaced(self):
        root={'selected_model_runs':['wind']};state=NamespacedState(root,'solar_')
        state['selected_model_runs']=['solar'];state.setdefault('member_band',True)
        self.assertEqual(root['selected_model_runs'],['wind'])
        self.assertEqual(root['solar_selected_model_runs'],['solar'])
        self.assertEqual(set(state),{'selected_model_runs','member_band'})
    def test_solar_ui_has_ten_cards_no_fetch_and_independent_controls(self):
        from streamlit.testing.v1 import AppTest
        data=sample();backend.save_snapshot(data);backend.save_snapshot(cached_fixture())
        with patch.object(solar,'collect',side_effect=AssertionError('No tab-switch fetch')):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(data['date']);app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([t.label for t in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
        specs=[json.loads(c.proto.json_args) for c in app.tabs[2].get('component_instance')]
        grid=next(s for s in specs if 'cards' in s)
        self.assertEqual(len(grid['cards']),10);self.assertTrue(all(c['metric']=='solar' for c in grid['cards']))
        self.assertTrue(grid['show_revisions']);self.assertFalse(grid['show_levels'])
        self.assertFalse(app.toggle(key='member_curves').value)
        self.assertTrue(all(s['text'].startswith('Solar update ☀️') for s in specs if 'text' in s))
        bars=[t for c in grid['cards'] for t in c['figure']['data'] if t.get('yaxis')=='y2' and t['type']=='bar']
        self.assertTrue(bars)
        self.assertTrue(all(t['marker']['color']=='#2563eb' for t in bars))
        self.assertTrue(app.tabs[1].get('component_instance'))
        self.assertIn('selected_model_runs',app.session_state)
        self.assertEqual(len([t for t in app.toggle if t.label=='Members']),1)

if __name__=='__main__':unittest.main()
