from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from types import SimpleNamespace
from unittest.mock import Mock,patch
from urllib.error import HTTPError
from io import BytesIO
import json,unittest
import request_cache,metdesk_http,temperature,backend,history

BASE='https://api.metdesk.com/get/metdesk/powergen/v2'
NOW=datetime(2026,12,14,16,30,tzinfo=timezone.utc).timestamp()
def payload(rows=None):
    rows=[{'dtg':'2026-12-15T12:00:00Z','member':'mean','value':123.456}] if rows is None else rows
    return json.dumps({'request':{'status':'OK','data_count':len(rows),'created':'2026-12-14T16:00:00Z'},'data':rows})

class RequestCacheTests(unittest.TestCase):
    def setUp(self):
        self.store=request_cache.new_state();self.clock=NOW
        for p in (patch.object(request_cache,'state',return_value=self.store),patch.object(request_cache.time,'time',side_effect=lambda:self.clock),patch.object(metdesk_http,'retry_pause')):
            p.start();self.addCleanup(p.stop)
    def test_nine_countries_share_one_dtgs_request_including_in_flight(self):
        send=Mock(return_value=payload(['2026-12-15T12:00:00Z']))
        url=BASE+'/dtgs?model=eceps&issue=2026-12-11T00:00:00Z&element=wind&interval=base'
        with ThreadPoolExecutor(max_workers=9) as pool:
            results=list(pool.map(lambda _:request_cache.read(url,'private',send),range(9)))
        self.assertEqual(send.call_count,1);self.assertEqual(len(set(results)),1)
        self.assertEqual(request_cache.usage()['cacheHits'],8)
    def test_cached_payload_is_byte_identical_and_query_order_independent(self):
        text=payload();send=Mock(return_value=text)
        a=BASE+'/forecasts?model=eceps&issue=2026-12-11T00:00:00Z&element=wind&location=DE'
        b=BASE+'/forecasts?location=DE&element=wind&issue=2026-12-11T00:00:00Z&model=eceps'
        self.assertEqual(request_cache.read(a,'private',send),text)
        self.assertEqual(request_cache.read(b,'private',send),text);self.assertEqual(send.call_count,1)
        self.assertNotIn('private',repr(self.store))
    def test_element_country_members_and_principal_are_not_mixed(self):
        send=Mock(return_value=payload());url=BASE+'/forecasts?issue=2026-12-11T00:00:00Z&element=wind&location=DE&members=0'
        variants=[url,url.replace('wind','solar'),url.replace('DE','FR'),url.replace('members=0','members=1')]
        for u in variants:request_cache.read(u,'one',send)
        request_cache.read(url,'two',send)
        self.assertEqual(send.call_count,5)
    def test_discovery_refreshes_after_sixty_seconds(self):
        send=Mock(return_value=payload(['issue']));url=BASE+'/issues?model=eceps'
        request_cache.read(url,'',send);self.clock+=59;request_cache.read(url,'',send)
        self.assertEqual(send.call_count,1)
        self.clock+=2;request_cache.read(url,'',send);self.assertEqual(send.call_count,2)
    def test_recent_run_refreshes_while_old_run_remains_reusable(self):
        send=Mock(return_value=payload());old=BASE+'/forecasts?issue=2026-12-11T00:00:00Z';recent=old.replace('11T00','14T06')
        for u in (old,recent):request_cache.read(u,'',send)
        self.clock+=121
        for u in (old,recent):request_cache.read(u,'',send)
        self.assertEqual(send.call_count,3)
    def test_invalid_empty_and_failed_responses_are_not_cached(self):
        for result in ('not json',payload([]),payload([{'value':float('nan')}]),json.dumps({'request':{'status':'OK','data_count':99},'data':[1]})):
            send=Mock(return_value=result);url=BASE+'/issues?model=eceps'
            request_cache.read(url,'',send);request_cache.read(url,'',send);self.assertEqual(send.call_count,2)
    def test_implicit_latest_is_not_cached(self):
        send=Mock(return_value=payload());url=BASE+'/latest?model=magma'
        request_cache.read(url,'',send);request_cache.read(url,'',send)
        self.assertEqual(send.call_count,2)
    def test_weighted_budget_and_clock_hour_reset(self):
        send=Mock(return_value=payload())
        with patch.object(request_cache,'LOCAL_HOURLY_BUDGET',1.):
            for i in range(4):request_cache.read(BASE+'/latest?issue=2026-12-14T06:00:00Z&location='+str(i),'',send)
            self.assertEqual(request_cache.usage()['weightedHits'],1.)
            with self.assertRaises(request_cache.LocalBudgetExceeded):request_cache.read(BASE+'/issues','',send)
            self.clock=(int(self.clock//3600)+1)*3600
            request_cache.read(BASE+'/issues','',send)
        self.assertEqual(send.call_count,5)
    def test_quota_message_even_http200_pauses_both_feeds(self):
        send=Mock(return_value=json.dumps({'request':{'status':'Error','message':'Hourly request limit reached'},'data':[]}))
        with self.assertRaises(request_cache.LocalBudgetExceeded):request_cache.read(BASE+'/issues','',send)
        with self.assertRaises(request_cache.LocalBudgetExceeded):request_cache.read('https://api.metdesk.com/get/metdesk/cwg/v2/issues','',send)
        self.assertEqual(send.call_count,1)
        status=request_cache.budget_status()
        self.assertEqual(status['pauseReason'],'provider_quota')
        self.assertEqual(status['weightedHits'],1.)
        self.assertEqual(status['providerEndpoint'],'/get/metdesk/powergen/v2/issues')
        self.assertEqual(status['providerHTTPCode'],200)
        self.assertNotIn('private',json.dumps(status))
    def test_local_guard_is_not_reported_as_provider_limit_and_diagnostics_do_not_reset(self):
        self.store.update(hour=int(self.clock//3600),weightedHits=3000.,requests=3000,cacheHits=200,failures=1)
        status=request_cache.budget_status()
        self.assertEqual(status['pauseReason'],'local_safety_budget')
        self.assertEqual(self.store['weightedHits'],3000.)
        self.assertIsNone(status['providerHoldUntilUTC'])
        self.assertIn('provider hold',str(request_cache.LocalBudgetExceeded('provider')))
        self.assertNotIn('provider hold',str(request_cache.LocalBudgetExceeded()))
    def test_quota_message_even_http500_is_not_retried(self):
        body=json.dumps({'request':{'message':'Hourly request limit reached'}}).encode()
        send=Mock(side_effect=HTTPError(BASE+'/issues',500,'private',{},BytesIO(body)))
        service=metdesk_http.install(SimpleNamespace(read_url=send))
        with self.assertRaises(request_cache.LocalBudgetExceeded):service.read_url(BASE+'/issues','')
        self.assertEqual(send.call_count,1)
    def test_transport_cache_is_bounded(self):
        send=Mock(return_value=payload())
        with patch.object(request_cache,'MAX_ENTRIES',2):
            for i in range(3):request_cache.read(BASE+'/issues?model='+str(i),'',send)
        self.assertEqual(len(self.store['entries']),2)
    def test_recent_temperature_uses_exact_latest_without_dtgs(self):
        issue=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).isoformat().replace('+00:00','Z')
        with patch.object(temperature,'api',return_value=json.loads(payload([]))) as api:
            result=temperature.fetch_run(issue,['2026-12-15'],'offline',['GB'],members=True)
        api.assert_called_once();self.assertEqual(api.call_args.args[0],'/latest')
        self.assertEqual(api.call_args.args[1]['issue'],issue)
        self.assertEqual(api.call_args.args[1]['members'],1);self.assertEqual(result['issue'],issue)
    def test_temperature_does_not_fallback_after_server_auth_or_quota_error(self):
        issue=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).isoformat().replace('+00:00','Z')
        for code in (500,401,403,429):
            with patch.object(temperature,'api',side_effect=temperature.CWGRequestError('/latest',code,1)) as api:
                with self.assertRaises(temperature.CWGRequestError):temperature.fetch_run(issue,[],'offline',['GB'])
            self.assertEqual(api.call_count,1)
    def test_hot_upgrade_does_not_stack_retry_wrappers(self):
        from functools import wraps
        send=Mock(return_value=payload())
        @wraps(send)
        def old(url,auth):return send(url,auth)
        old._metdesk_app_retry=True
        service=metdesk_http.install(SimpleNamespace(read_url=old))
        self.assertEqual(service.read_url._metdesk_app_version,3)
        service.read_url(BASE+'/issues','')
        self.assertEqual(send.call_count,1)
    def test_all_nine_country_generation_values_preserved_with_zero_warm_calls(self):
        from urllib.parse import urlsplit,parse_qs,urlencode
        def send(url,auth):
            if urlsplit(url).path.endswith('/dtgs'):return payload(['2026-12-15T12:00:00Z'])
            return payload()
        reader=Mock(side_effect=send);service=metdesk_http.install(SimpleNamespace(read_url=reader))
        def api(path,params,auth):return json.loads(service.read_url(BASE+path+'?'+urlencode(params),auth))
        service.api=api
        with patch.object(backend,'engine',return_value=service):
            def collect():return {element:{country:history.fetch_mean_run('gfsens','2026-12-11T00:00:00Z',['2026-12-15'],'offline',country,element=element) for country in backend.DISPLAY_COUNTRIES} for element in ('wind','solar')}
            cold=collect();self.assertEqual(reader.call_count,20)
            warm=collect();self.assertEqual(reader.call_count,20)
        self.assertEqual(cold,warm)
        self.assertTrue(all(run['values']==[.123456] for countries in warm.values() for run in countries.values()))
    def test_missing_recent_latest_falls_back_only_to_same_issue(self):
        issue=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).isoformat().replace('+00:00','Z')
        responses=[temperature.CWGRequestError('/latest',404,1),{'data':['2026-12-15T00:00:00Z']},json.loads(payload([]))]
        with patch.object(temperature,'api',side_effect=responses) as api:
            result=temperature.fetch_run(issue,['2026-12-15'],'offline',['GB'])
        self.assertEqual([call.args[0] for call in api.call_args_list],['/latest','/dtgs','/forecasts'])
        self.assertTrue(all(call.args[1]['issue']==issue for call in api.call_args_list))
        self.assertEqual(result['issue'],issue)

if __name__=='__main__':unittest.main()
