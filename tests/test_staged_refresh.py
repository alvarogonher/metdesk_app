from datetime import date
from pathlib import Path
from unittest.mock import patch
import unittest
import backend,temperature,weather_refresh,request_cache

class StagedRefreshTests(unittest.TestCase):
    def test_all_core_feeds_finish_before_any_member_batch(self):
        order=[]
        def core(name,value):
            def f(*a,**k):order.append('core-'+name);return value
            return f
        def members(path,*a):order.append('members-'+('wind' if 'wind' in str(path) else 'solar'));return path,[]
        def temp_members(data):order.append('members-temperature');return data,[]
        with patch.object(weather_refresh.startup_refresh,'collect',side_effect=core('wind',Path('wind.memory'))),patch.object(weather_refresh.solar,'collect',side_effect=core('solar',Path('solar.memory'))),patch.object(temperature,'collect',side_effect=core('temperature',{})),patch.object(weather_refresh,'prefetch_wind',side_effect=members),patch.object(weather_refresh,'prefetch_temperature',side_effect=temp_members),patch.object(request_cache,'can_request',return_value=True):
            result=weather_refresh.collect(date(2026,12,16))
        self.assertEqual(order,['core-wind','core-solar','core-temperature','members-wind','members-solar','members-temperature'])
        self.assertTrue(all(r['ok'] for r in result['results'].values()))
    def test_budget_pause_retains_all_successful_core_paths(self):
        with patch.object(weather_refresh.startup_refresh,'collect',return_value=Path('wind.memory')),patch.object(weather_refresh.solar,'collect',return_value=Path('solar.memory')),patch.object(temperature,'collect',return_value={}),patch.object(request_cache,'can_request',return_value=False),patch.object(weather_refresh,'prefetch_wind') as member_fetch:
            result=weather_refresh.collect(date(2026,12,16))
        self.assertTrue(all(r['ok'] for r in result['results'].values()))
        self.assertEqual(result['results']['wind']['path'],'wind.memory')
        self.assertTrue(all('paused' in r['warnings'][0] for r in result['results'].values()))
        member_fetch.assert_not_called()
    def test_member_failure_does_not_invalidate_loaded_mean_forecasts(self):
        with patch.object(weather_refresh.startup_refresh,'collect',return_value=Path('wind.memory')),patch.object(weather_refresh.solar,'collect',return_value=Path('solar.memory')),patch.object(temperature,'collect',return_value={}),patch.object(request_cache,'can_request',return_value=True),patch.object(weather_refresh,'prefetch_wind',side_effect=request_cache.LocalBudgetExceeded()):
            result=weather_refresh.collect(date(2026,12,16))
        self.assertTrue(result['results']['wind']['ok']);self.assertTrue(result['results']['solar']['ok'])
        self.assertIn('core forecasts retained',result['results']['wind']['warnings'][0])
    def test_resume_uses_cached_runs_without_discovery_or_mean_or_climate_collectors(self):
        when=date(2026,12,16)
        def paths(metric):return [Path(metric+'_2026-12-16_cached.memory')]
        with patch.object(backend,'snapshots',side_effect=paths),patch.object(temperature,'CACHE',{'2026-12-16':{'date':'2026-12-16','runs':{}}}),patch.object(weather_refresh.startup_refresh,'collect',side_effect=AssertionError('No core refresh')),patch.object(weather_refresh.solar,'collect',side_effect=AssertionError('No core refresh')),patch.object(temperature,'collect',side_effect=AssertionError('No core refresh')),patch.object(weather_refresh,'prefetch_wind',side_effect=lambda path:(path,[])) as generation,patch.object(weather_refresh,'prefetch_temperature',side_effect=lambda data:(data,[])),patch.object(request_cache,'can_request',return_value=True):
            result=weather_refresh.resume_members(when)
        self.assertEqual(generation.call_count,2);self.assertEqual(result['mode'],'members_only')
        self.assertTrue(all(r['ok'] for r in result['results'].values()))

if __name__=='__main__':unittest.main()
