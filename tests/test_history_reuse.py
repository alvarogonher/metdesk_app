from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch,Mock
from urllib.error import HTTPError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history
from test_backend import fixture


def primary():
    data=fixture();issue=data['issues']['eceps']['t00']
    data['rawRuns']={'eceps':{'t00':{'issue':issue,'values':[5.]*14,'coverage':data['dates'],'responseCreated':data['retrievedAt']}}}
    for country in backend.COUNTRIES:
        data['regions']['nwe']['countryRuns'][country]={'eceps':{'t00':{'issue':issue,'values':[10.]*14}}}
    return data


class HistoryReuseTests(unittest.TestCase):
    def test_recent_partial_runs_revalidate_after_ttl_but_complete_and_old_runs_reuse(self):
        data={'dates':['2026-12-16','2026-12-17']}
        run={'issue':'2026-12-15T12:00:00Z','values':[1.,None],'countryRetrievedAt':'2026-12-15T18:30:00Z'}
        now=datetime(2026,12,15,19,0,tzinfo=timezone.utc)
        self.assertTrue(history.stale_partial_run(data,run,now))
        self.assertFalse(history.stale_partial_run(data,{**run,'values':[1.,2.]},now))
        self.assertFalse(history.stale_partial_run(data,{**run,'countryRetrievedAt':'2026-12-15T18:59:30Z'},now))
        self.assertFalse(history.stale_partial_run(data,run,datetime(2026,12,17,19,0,tzinfo=timezone.utc)))
        self.assertFalse(history.missing_native_dates(run,data['dates'],{'2026-12-16'}))
        self.assertTrue(history.missing_native_dates(run,data['dates'],set(data['dates'])))
    def test_partial_cache_updates_when_more_native_days_arrive_and_survives_failure(self):
        for fail in (False,True):
            data=primary();issue=data['issues']['eceps']['t00']
            data['rawRuns']['eceps']['t00']['values']=[5.]*4+[None]*10
            service=Mock()
            service.api.side_effect=lambda endpoint,params,auth:{'data':[issue] if endpoint=='/issues' else [d+'T12:00:00Z' for d in data['dates']]}
            service.sum_country_values=lambda arrays:[sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)]
            def fetch(model,model_issue,dates,auth,country,**kwargs):
                if model=='eceps' and country=='GB_met_emb' and not fail:return {'issue':model_issue,'values':[5.]*14}
                raise HTTPError('https://supplier/endpoint',500,'Server error',None,None)
            with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(backend,'engine',return_value=service),patch.object(backend,'auth_header',return_value='synthetic'),patch.object(history,'schedule_all_cycles',return_value={'completionUTC':{'00':'07:40','06':'13:04','12':'19:40','18':'01:04'}}),patch.object(history,'stale_partial_run',side_effect=lambda data,run,now:bool(run and any(v is None for v in run['values']))),patch.object(history,'fetch_mean_run',side_effect=fetch),patch.object(backend,'save_snapshot',side_effect=lambda d:d):
                result=history.collect(Path('primary.memory'))
            actual=result['runHistory']['runs'][issue]['models']['eceps']['countryRuns']['GB_met_emb']['values']
            self.assertEqual(actual,[5.]*4+[None]*10 if fail else [5.]*14)
    def test_primary_exact_issue_countries_are_not_erased_by_archive_failures(self):
        data=primary();issue=data['issues']['eceps']['t00']
        service=Mock();service.api.side_effect=HTTPError('https://supplier/endpoint',500,'Server error',None,None)
        service.sum_country_values=lambda arrays:[sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)]
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),\
             patch.object(backend,'engine',return_value=service),patch.object(backend,'auth_header',return_value='not-a-real-credential'),\
             patch.object(history,'schedule_all_cycles',return_value={'completionUTC':{'00':'07:40','06':'13:04','12':'19:40','18':'01:04'}}),\
             patch.object(history,'fetch_mean_run',side_effect=service.api.side_effect),patch.object(backend,'save_snapshot',side_effect=lambda d:d):
            result=history.collect(Path('primary.json'))
        run=result['runHistory']['runs'][issue]['models']['eceps']
        self.assertEqual(run['scopes']['UK'],[5.]*14)
        self.assertEqual(run['scopes']['NWE'],[60.]*14)
        self.assertEqual(run['retrievedAt'],data['retrievedAt'])
        self.assertTrue(any('HTTP 500' in warning for warning in result['runHistory']['warnings']))
        self.assertNotIn('ES',run['countryRuns'])

    def test_saved_exact_issue_reindexes_dates_without_relabelling_or_filling(self):
        data=primary();old=deepcopy(data);issue=data['issues']['eceps']['t00']
        old['dates']=['2026-12-07',*data['dates'][:-1]]
        old['retrievedAt']='2026-12-07T08:00:00Z'
        old['runHistory']={'runs':{issue:{'models':{'eceps':{'issue':issue,'retrievedAt':old['retrievedAt'],
            'countryRuns':{'ES':{'issue':issue,'values':list(range(14))},'IT':{'issue':'2026-12-06T00:00:00Z','values':[99]*14}}}}}}}
        with patch.object(backend,'load_snapshot',return_value=old):
            cached=history.cached_country_runs(data,[Path('old.json')])
        saved=cached[('eceps',issue,'ES')]
        self.assertEqual(saved['values'],[*range(1,14),None])
        self.assertEqual(saved['issue'],issue)
        self.assertEqual(saved['countryRetrievedAt'],old['retrievedAt'])
        self.assertNotIn(('eceps',issue,'IT'),cached)

    def test_primary_data_wins_over_older_cached_duplicate(self):
        data=primary();old=deepcopy(data);issue=data['issues']['eceps']['t00']
        old['runHistory']={'runs':{issue:{'models':{'eceps':{'issue':issue,'retrievedAt':'2026-12-07T01:00:00Z',
            'countryRuns':{'GB_met_emb':{'issue':issue,'values':[99.]*14}}}}}}}
        with patch.object(backend,'load_snapshot',return_value=old):
            cached=history.cached_country_runs(data,[Path('old.json')])
        self.assertEqual(cached[('eceps',issue,'GB_met_emb')]['values'],[5.]*14)


if __name__=='__main__':unittest.main()
