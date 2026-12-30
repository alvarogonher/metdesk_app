from collections import OrderedDict
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch
import unittest
import backend,history,member_matrix,weather_refresh,request_cache,temperature,ensemble,run_matrix
from cache_fixture import cached_fixture
from test_ensemble_risk import member_fixture
from test_temperature import sample as temp_sample

class BulkMemberTests(unittest.TestCase):
    def test_prefetch_loads_latest_and_previous_working_zero_independent_of_requested_display(self):
        data=cached_fixture();loaded=set();calls=[]
        latest_zero=max(i for i in data['runHistory']['runs'] if i.endswith('T00:00:00Z'))
        previous_zero=weather_refresh.previous_zero_issue(data['runHistory']['runs'],data['date'])
        self.assertEqual(latest_zero,'2026-12-07T00:00:00Z')
        self.assertEqual(previous_zero,'2026-12-04T00:00:00Z')
        def needs(data,issue,model):return (model,issue) not in loaded
        def collect(path,issues,model):
            calls.append((model,issues));loaded.update((model,i) for i in issues);return path
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(weather_refresh.member_loading,'needs_members',side_effect=needs),patch.object(history,'collect_members',side_effect=collect),patch.object(request_cache,'can_request',return_value=True):
            path,warnings=weather_refresh.prefetch_wind(Path('wind.memory'),requested=['eceps|'+max(data['runHistory']['runs'])])
        self.assertFalse(warnings)
        self.assertEqual([model for model,issues in calls],list(backend.ENSEMBLE_KEYS))
        self.assertTrue(all(issues==[latest_zero,previous_zero] for model,issues in calls))
        self.assertEqual(len(loaded),2*len(backend.ENSEMBLE_KEYS))
    def test_default_member_issues_skip_weekends_and_6z(self):
        issues=['2026-12-11T00:00:00Z','2026-12-11T06:00:00Z','2026-12-13T00:00:00Z',
                '2026-12-14T00:00:00Z','2026-12-14T06:00:00Z']
        self.assertEqual(weather_refresh.default_member_issues(issues,'2026-12-14'),
                         ['2026-12-14T00:00:00Z','2026-12-11T00:00:00Z'])
        self.assertEqual(weather_refresh.default_member_issues(issues,'2026-12-15'),[])
        self.assertEqual(weather_refresh.default_member_issues(issues[:1],'2026-12-11'),['2026-12-11T00:00:00Z'])
        self.assertEqual(weather_refresh.previous_zero_issue(issues,'2026-12-14'),'2026-12-11T00:00:00Z')
        self.assertIsNone(weather_refresh.previous_zero_issue(issues,'2026-12-16'))
    def test_default_member_loading_never_falls_back_to_previous_day_zero(self):
        calls=[]
        def capture(path,issues,model):
            calls.append((model,issues));return path
        data=cached_fixture();data['runHistory']['runs'].pop(data['date']+'T00:00:00Z',None)
        self.assertEqual(weather_refresh.default_member_issues(data['runHistory']['runs'],data['date']),[])
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(weather_refresh.member_loading,'needs_members',return_value=True),patch.object(history,'collect_members',side_effect=capture),patch.object(request_cache,'can_request',return_value=True):
            weather_refresh.prefetch_wind(Path('wind.memory'))
        self.assertEqual(calls,[])
        self.assertIsNone(weather_refresh.latest_zero_issue(['2026-12-04T00:00:00Z'],'2026-12-07'))
        self.assertEqual(weather_refresh.latest_zero_issue(['2026-12-04T00:00:00Z','2026-12-07T00:00:00Z'],'2026-12-07'),'2026-12-07T00:00:00Z')
    def test_quota_pause_keeps_finished_model_and_does_not_send_remaining(self):
        data=cached_fixture();loaded=set()
        def collect(path,issues,model):loaded.update((model,i) for i in issues);return path
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(weather_refresh.member_loading,'needs_members',side_effect=lambda d,i,m:(m,i) not in loaded),patch.object(history,'collect_members',side_effect=collect) as fetch,patch.object(request_cache,'can_request',side_effect=[True,False]):
            path,warnings=weather_refresh.prefetch_wind(Path('wind.memory'))
        self.assertEqual(fetch.call_count,1);self.assertEqual(path,Path('wind.memory'))
        self.assertTrue(any('Quota safety pause' in w for w in warnings))
    def test_all_ensemble_bundles_roundtrip_and_audit_without_cross_model_fallback(self):
        data=member_fixture();issue=max(data['runHistory']['runs'])
        for model,key in backend.ENSEMBLE_KEYS.items():
            if model=='eceps':continue
            bundle=deepcopy(data['ensembleMembers']);bundle['model']=model
            for record in bundle['historyRuns'].values():
                record['scopes']['NWE']=backend.sum_member_countries(record['countryMembers'],data['dates'])
            data[key]=bundle
        with patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]):
            path=backend.save_snapshot(data);restored=backend.load_snapshot(path)
        for model in backend.ENSEMBLE_KEYS:
            self.assertEqual(history.member_run(restored,issue,model)['issue'],issue)
            self.assertEqual(ensemble.population_audit(restored,issue,model)['ids'],['1','2'])
        self.assertIsNone(history.member_run(restored,issue,'gfsop'))
    def test_temperature_loads_latest_and_previous_working_zero_not_older_runs(self):
        data=temp_sample();latest_zero=max(i for i in data['runs'] if i.endswith('T00:00:00Z'))
        previous_zero=weather_refresh.previous_zero_issue(data['runs'],data['date'])
        self.assertEqual(previous_zero,'2026-12-11T00:00:00Z')
        for record in data['runs'].values():record['hasMembers']=False
        def fetch(issue,*args,**kwargs):
            result=deepcopy(data['runs'][issue]);result['hasMembers']=True;return result
        with patch.object(temperature,'CACHE',{}),patch.object(temperature,'collect',return_value=data),patch.object(temperature,'fetch_run',side_effect=fetch) as loader,patch.object(backend,'auth_header',return_value='synthetic-test-auth'),patch.object(request_cache,'can_request',return_value=True):
            value,warnings=weather_refresh.temperature_task(date.fromisoformat(data['date']),[latest_zero])
        self.assertFalse(warnings)
        self.assertEqual([call.args[0] for call in loader.call_args_list],[latest_zero,previous_zero])
        self.assertTrue(value['runs'][latest_zero]['hasMembers'])
        self.assertTrue(value['runs'][previous_zero]['hasMembers'])
        self.assertFalse(any(record['hasMembers'] for issue,record in value['runs'].items() if issue not in (latest_zero,previous_zero)))
    def test_temperature_loads_previous_working_zero_when_latest_is_complete(self):
        data=temp_sample();latest_zero=max(i for i in data['runs'] if i.endswith('T00:00:00Z'))
        previous_zero=weather_refresh.previous_zero_issue(data['runs'],data['date'])
        for issue,record in data['runs'].items():record['hasMembers']=issue==latest_zero
        def fetch(issue,*args,**kwargs):
            self.assertEqual(issue,previous_zero)
            result=deepcopy(data['runs'][issue]);result['hasMembers']=True;return result
        with patch.object(temperature,'CACHE',{}),patch.object(temperature,'fetch_run',side_effect=fetch) as loader,patch.object(backend,'auth_header',return_value='synthetic-test-auth'),patch.object(request_cache,'can_request',return_value=True):
            value,warnings=weather_refresh.prefetch_temperature(data)
        self.assertFalse(warnings)
        loader.assert_called_once()
        self.assertTrue(value['runs'][latest_zero]['hasMembers'])
        self.assertTrue(value['runs'][previous_zero]['hasMembers'])
        self.assertFalse(any(record['hasMembers'] for issue,record in value['runs'].items() if issue not in (latest_zero,previous_zero)))
    def test_temperature_skips_older_missing_runs_when_default_zeros_are_complete(self):
        data=temp_sample();latest_zero=max(i for i in data['runs'] if i.endswith('T00:00:00Z'))
        previous_zero=weather_refresh.previous_zero_issue(data['runs'],data['date'])
        for issue,record in data['runs'].items():record['hasMembers']=issue in (latest_zero,previous_zero)
        with patch.object(temperature,'CACHE',{}),patch.object(temperature,'fetch_run',side_effect=AssertionError('No older member load')),patch.object(backend,'auth_header',return_value='synthetic-test-auth'),patch.object(request_cache,'can_request',return_value=True):
            value,warnings=weather_refresh.prefetch_temperature(data)
        self.assertFalse(warnings)
        self.assertTrue(all(issue in (latest_zero,previous_zero) or not record['hasMembers'] for issue,record in value['runs'].items()))
    def test_weather_pipelines_run_sequentially_instead_of_parallel_bulk_collectors(self):
        order=[]
        def task(name,result):
            def execute(*args):order.append(name);return result,[]
            return execute
        with patch.object(weather_refresh,'wind_task',side_effect=task('wind',Path('wind.memory'))),patch.object(weather_refresh,'solar_task',side_effect=task('solar',Path('solar.memory'))),patch.object(weather_refresh,'temperature_task',side_effect=task('temperature',{})):
            result=weather_refresh.collect(date(2026,12,15))
        self.assertEqual(order,['wind','solar','temperature']);self.assertTrue(all(r['ok'] for r in result['results'].values()))
    def test_single_member_toggle_migration_preserves_enabled_previous_all_mode(self):
        data=cached_fixture();issue=max(data['runHistory']['runs'])
        state={'selected_model_runs':list(run_matrix.available(data)),'selected_member_runs':['eceps|'+issue],
            'member_matrix_version':3,'advanced_defaults_version':2,'advanced_display_version':3,
            'member_curves':False,'all_member_curves':True}
        member_matrix.sync(state,data)
        self.assertTrue(state['member_curves']);self.assertNotIn('all_member_curves',state)
        self.assertEqual(state['selected_member_runs'],['eceps|'+issue])

if __name__=='__main__':unittest.main()
