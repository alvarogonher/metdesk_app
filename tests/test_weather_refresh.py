from datetime import date
from pathlib import Path
import sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import weather_refresh,temperature,backend

class CombinedRefreshTests(unittest.TestCase):
    def setUp(self):
        self.prefetch=weather_refresh.prefetch_wind
        p=patch.object(weather_refresh,'prefetch_wind',side_effect=lambda path,*args:(path,[]))
        p.start();self.addCleanup(p.stop)
        p=patch.object(weather_refresh,'solar_task',return_value=(Path('solar.memory'),[]))
        p.start();self.addCleanup(p.stop)
    def test_refresh_from_temperature_loads_wind_for_same_session(self):
        from collections import OrderedDict
        from copy import deepcopy
        from streamlit.testing.v1 import AppTest
        from cache_fixture import cached_fixture
        from test_temperature import sample
        import member_loading
        wind_data=cached_fixture();day=date.fromisoformat(wind_data['date'])
        temp_data=sample();temp_data['date']=day.isoformat()
        def wind(d):return backend.save_snapshot(wind_data)
        def temp(d):temperature.CACHE[d.isoformat()]=deepcopy(temp_data);return temp_data
        with patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]),patch.object(temperature,'CACHE',{}),patch.object(weather_refresh.startup_refresh,'collect',side_effect=wind) as w,patch.object(temperature,'collect',side_effect=temp) as t,patch.object(member_loading,'ensure',side_effect=lambda path,*args:(path,[])):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90)
            app.session_state['weather_view']='Temperature';app.session_state['weather_report_date']=day
            app.run();app.button(key='refresh_wind').click().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(backend.snapshots());self.assertIn(day.isoformat(),temperature.CACHE)
            app.session_state['weather_view']='Wind';app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual([tab.label for tab in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
            self.assertTrue(app.tabs[1].get('component_instance'))
            self.assertTrue(app.tabs[3].get('component_instance'))
            w.assert_called_once_with(day);t.assert_called_once_with(day)
    def test_both_pipelines_receive_same_date(self):
        day=date(2026,12,14)
        with patch.object(weather_refresh.startup_refresh,'collect',return_value=Path('wind.memory')) as wind,patch.object(temperature,'collect',return_value={}) as temp:
            r=weather_refresh.collect(day)
        wind.assert_called_once_with(day);temp.assert_called_once_with(day)
        self.assertTrue(r['results']['wind']['ok']);self.assertTrue(r['results']['temperature']['ok'])
    def test_temperature_500_does_not_discard_successful_wind(self):
        with patch.object(weather_refresh.startup_refresh,'collect',return_value=Path('wind.memory')),patch.object(temperature,'collect',side_effect=temperature.CWGRequestError('/issues',500,2)):
            r=weather_refresh.collect(date(2026,12,14))['results']
        self.assertTrue(r['wind']['ok']);self.assertFalse(r['temperature']['ok']);self.assertIn('/issues',r['temperature']['error'])
        self.assertTrue(r['solar']['ok'])
    def test_solar_failure_does_not_stop_wind_or_temperature(self):
        with patch.object(weather_refresh,'solar_task',side_effect=RuntimeError('private auth details')),patch.object(weather_refresh.startup_refresh,'collect',return_value=Path('wind.memory')),patch.object(temperature,'collect',return_value={}):
            r=weather_refresh.collect(date(2026,12,14))['results']
        self.assertFalse(r['solar']['ok']);self.assertTrue(r['wind']['ok']);self.assertTrue(r['temperature']['ok'])
        self.assertNotIn('private',r['solar']['error'])
    def test_wind_failure_does_not_stop_temperature_and_is_sanitised(self):
        with patch.object(weather_refresh.startup_refresh,'collect',side_effect=RuntimeError('private auth details')),patch.object(temperature,'collect',return_value={}) as temp:
            r=weather_refresh.collect(date(2026,12,14))['results']
        self.assertFalse(r['wind']['ok']);self.assertTrue(r['temperature']['ok']);temp.assert_called_once()
        self.assertNotIn('private',r['wind']['error'])
    def test_two_shared_scoped_refresh_buttons_in_temperature_view(self):
        from streamlit.testing.v1 import AppTest
        with patch.object(temperature,'CACHE',{}),patch('local_cache.bootstrap_once'):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_view']='Temperature'
            app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len([b for b in app.button if 'Refresh' in b.label]),2)
        self.assertEqual(app.button(key='refresh_wind').label,'Refresh all models')
        self.assertEqual(app.button(key='refresh_ec_ens').label,'Refresh EC ENS only')
        self.assertTrue(any('wind and temperatures' in i.value for i in app.info))
    def test_wind_prefetch_happens_at_refresh_not_view_render(self):
        from cache_fixture import cached_fixture
        data=cached_fixture();zero=max(i for i in data['runHistory']['runs'] if i[11:13]=='00')
        loaded=set()
        def needs(data,issue,model):return issue==zero and model=='eceps' and not loaded
        def collect(*args,**kwargs):loaded.add(True);return Path('members.memory')
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(weather_refresh.member_loading,'needs_members',side_effect=needs),patch.object(weather_refresh.history,'collect_members',side_effect=collect) as fetch:
            path,warnings=self.prefetch(Path('wind.memory'))
        fetch.assert_called_once_with(Path('wind.memory'),[zero],model='eceps')
        self.assertEqual(path,Path('members.memory'));self.assertFalse(warnings)

if __name__=='__main__':unittest.main()
