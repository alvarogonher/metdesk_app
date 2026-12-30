from collections import OrderedDict
from copy import deepcopy
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from unittest.mock import Mock,patch
import gzip,json,os,unittest
import backend,local_cache,memory_store,request_cache,temperature
from cache_fixture import cached_fixture
from test_temperature import sample

def wind():
    data=cached_fixture();data['retrievedAt']=datetime.now(timezone.utc).isoformat()
    return data

def temp():
    data=sample();day=date.fromisoformat(data['date'])
    data['retrievedAt']=datetime.now(timezone.utc).isoformat()
    data['dates']=[(day+timedelta(days=i)).isoformat() for i in range(1,15)]
    for run in data['runs'].values():
        for pop in run['countries'].values():
            for member in pop:pop[member]=pop[member]+[None]*12
    return data

class LocalCacheTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory();self.addCleanup(folder.cleanup);self.root=Path(folder.name)
        self.original_settings=local_cache.settings
        self.cfg={'enabled':True,'directory':str(self.root),'retentionHours':72}
        p=patch.object(local_cache,'settings',return_value=self.cfg);p.start();self.addCleanup(p.stop)

    def test_roundtrip_keeps_issue_times_members_and_missing_values(self):
        for metric,data in (('wind',wind()),('temperature',temp())):
            original=deepcopy(data);self.assertTrue(local_cache.save(metric,data))
            kind,restored=local_cache._read(self.root/(metric+'_'+data['date']+'.json.gz'))
            self.assertEqual(kind,metric);self.assertEqual(restored['retrievedAt'],original['retrievedAt'])
            self.assertEqual(restored.get('runs',restored.get('runHistory')),original.get('runs',original.get('runHistory')))
            self.assertEqual(data,original)

    def test_solar_checkpoint_keeps_strict_five_country_basket(self):
        data=wind();data['metric']='solar'
        data['regions']['nwe']['countryBasket']={c:backend.DISPLAY_COUNTRIES[c] for c in sorted(backend.SOLAR_COUNTRIES)}
        local_cache.save('solar',data)
        kind,restored=local_cache._read(self.root/('solar_'+data['date']+'.json.gz'))
        self.assertEqual(kind,'solar')
        self.assertEqual(set(restored['regions']['nwe']['countryBasket']),backend.SOLAR_COUNTRIES)
        self.assertEqual(restored['retrievedAt'],data['retrievedAt'])

    def test_disabled_does_not_read_or_write(self):
        self.cfg['enabled']=False
        with patch.object(Path,'mkdir',side_effect=AssertionError('No disk write')),patch.object(Path,'read_bytes',side_effect=AssertionError('No disk read')):
            self.assertFalse(local_cache.save('wind',wind()))
            local_cache.checkpoint_budget(request_cache.new_state())
            local_cache.restore_budget(request_cache.new_state())
        self.assertFalse(list(self.root.iterdir()))

    def test_corruption_version_and_expired_timestamp_are_rejected(self):
        data=wind();local_cache.save('wind',data);path=self.root/('wind_'+data['date']+'.json.gz')
        original=path.read_bytes();envelope=json.loads(gzip.decompress(original))
        envelope['sha256']='invalid';path.write_bytes(gzip.compress(json.dumps(envelope).encode()))
        with self.assertRaises(ValueError):local_cache._read(path)
        envelope=json.loads(gzip.decompress(original));envelope['version']=999
        path.write_bytes(gzip.compress(json.dumps(envelope).encode()))
        with self.assertRaises(ValueError):local_cache._read(path)
        data['retrievedAt']=(datetime.now(timezone.utc)-timedelta(hours=73)).isoformat()
        local_cache.save('wind',data)
        with self.assertRaises(ValueError):local_cache._read(path)

    def test_credentials_and_nonfinite_values_never_written(self):
        for field,value in (('token','private'),('headers',{'Authorization':'private'}),('secret','private')):
            data=wind();data[field]=value
            with self.assertRaises(ValueError):local_cache.save('wind',data)
        with self.assertRaises(ValueError):local_cache._json({'note':'xoxb-'+'a'*25})
        data=temp();data['runs'][max(data['runs'])]['countries']['GB']['mean'][0]=float('nan')
        with self.assertRaises(ValueError):local_cache.save('temperature',data)
        self.assertFalse(list(self.root.iterdir()))

    def test_budget_same_hour_survives_restart_without_lowering_live_state(self):
        import time
        old=request_cache.new_state();old.update(hour=int(time.time()//3600),weightedHits=2999.5,requests=3001,cacheHits=12,failures=1,blockedUntil=(int(time.time()//3600)+1)*3600,blockEndpoint='/get/metdesk/cwg/v2/latest',blockHttpCode=429)
        local_cache.checkpoint_budget(old);new=request_cache.new_state();local_cache.restore_budget(new)
        self.assertEqual(new['weightedHits'],2999.5);self.assertEqual(new['blockedUntil'],old['blockedUntil'])
        self.assertEqual(new['entries'],OrderedDict())
        new['weightedHits']=3000.;local_cache.restore_budget(new);self.assertEqual(new['weightedHits'],3000.)
        old['hour']-=1;local_cache.checkpoint_budget(old);fresh=request_cache.new_state();local_cache.restore_budget(fresh)
        self.assertEqual(fresh['weightedHits'],0.)
        self.assertNotIn('entries',json.loads((self.root/'request_budget.json').read_text())['state'])

    def test_api_attempt_is_checkpointed_before_network_and_write_failure_blocks_it(self):
        store=request_cache.new_state();send=Mock(return_value='{}')
        def failure(s):raise OSError('private detail')
        with patch.object(request_cache,'state',return_value=store),patch.object(local_cache,'checkpoint_budget',side_effect=failure):
            with self.assertRaises(request_cache.BudgetCheckpointError) as error:
                request_cache.read('https://api.metdesk.com/get/metdesk/powergen/v2/issues','private-auth',send)
        send.assert_not_called();self.assertNotIn('private',str(error.exception))
        self.assertEqual(store['weightedHits'],1.)

    def test_bootstrap_restores_without_api_calls_and_runs_once(self):
        data=wind();t=temp();local_cache.save('wind',data);local_cache.save('temperature',t)
        budget=request_cache.new_state();store={'wind_lock':RLock()}
        with patch.object(memory_store,'get',return_value=store),patch.object(request_cache,'state',return_value=budget),patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]),patch.object(backend,'_solar_snapshots',OrderedDict()),patch.object(backend,'_solar_published',[]),patch.object(temperature,'CACHE',OrderedDict()),patch.object(backend,'auth_header',side_effect=AssertionError('No auth/API')),patch.object(backend,'engine',side_effect=AssertionError('No engine/API')):
            local_cache.bootstrap_once();local_cache.bootstrap_once()
            self.assertEqual(len(backend.snapshots()),1)
            restored=backend.load_snapshot(backend.snapshots()[0]);self.assertEqual(restored['retrievedAt'],data['retrievedAt'])
            self.assertEqual(temperature.CACHE[t['date']],t)
            self.assertEqual(len(store['local_cache_status']['restored']),2)

    def test_corrupted_budget_fails_closed_and_bad_forecast_is_skipped(self):
        (self.root/'request_budget.json').write_text('broken')
        (self.root/'wind_2026-12-16.json.gz').write_bytes(b'broken')
        store={'wind_lock':RLock()};budget=request_cache.new_state()
        with patch.object(memory_store,'get',return_value=store),patch.object(request_cache,'state',return_value=budget),patch.object(local_cache,'save_current',return_value=[]):
            local_cache.bootstrap_once()
        self.assertEqual(budget['weightedHits'],request_cache.LOCAL_HOURLY_BUDGET)
        self.assertEqual(store['local_cache_status']['skipped'],1)
        self.assertTrue(store['local_cache_status']['warnings'])

    def test_forecast_write_failure_keeps_ram_and_reports_safe_warning(self):
        data=wind();outcome={'date':data['date'],'results':{'wind':{'ok':True,'path':'wind.memory'},'solar':{'ok':False},'temperature':{'ok':False}}}
        with patch.object(backend,'load_snapshot',return_value=data),patch.object(local_cache,'save',side_effect=OSError('private token detail')):
            warnings=local_cache.save_current(outcome)
        self.assertEqual(len(warnings),1);self.assertNotIn('private',warnings[0]);self.assertIn('local checkpoint failed',warnings[0]);self.assertNotIn('retained',warnings[0])

    def test_prune_only_owned_dated_files_and_bounds_retention(self):
        keep=self.root/'personal.json.gz';keep.write_bytes(b'keep')
        for i in range(6):
            path=self.root/('wind_2026-12-'+str(i+1).zfill(2)+'.json.gz');path.write_bytes(b'example')
        local_cache.prune()
        self.assertTrue(keep.exists());self.assertEqual(len(list(self.root.glob('wind_*.json.gz'))),4)

    def test_settings_include_workspace_cache_directory(self):
        with patch.dict(os.environ,{'METDESK_LOCAL_CACHE':'1','METDESK_LOCAL_CACHE_DIR':str(self.root),'METDESK_WORKSPACE_CACHE_DIR':'/Workspace/Users/test/metdesk_cache/'}):
            cfg=self.original_settings()
        self.assertTrue(cfg['enabled'])
        self.assertEqual(cfg['workspace'],'/Workspace/Users/test/metdesk_cache')

    def test_workspace_sync_survives_restart_and_prunes_remote_owned_files(self):
        import workspace_store,time
        remote={}
        def upload(root,name,raw):
            self.assertEqual(root,'/Workspace/test/cache');remote[name]=(raw,int(time.time()*1000))
        def list_files(root):return [(name,len(raw),modified) for name,(raw,modified) in remote.items()]
        def download(root,name):return remote[name][0]
        def delete(root,name):remote.pop(name,None)
        self.cfg['workspace']='/Workspace/test/cache'
        data=wind()
        with patch.object(workspace_store,'upload',side_effect=upload),patch.object(workspace_store,'list_files',side_effect=list_files),patch.object(workspace_store,'download',side_effect=download),patch.object(workspace_store,'delete',side_effect=delete):
            self.assertTrue(local_cache.save('wind',data))
            self.assertIn('wind_'+data['date']+'.json.gz',remote)
            for path in self.root.iterdir():path.unlink()
            store={'wind_lock':RLock()};budget=request_cache.new_state()
            with patch.object(memory_store,'get',return_value=store),patch.object(request_cache,'state',return_value=budget),patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]),patch.object(backend,'_solar_snapshots',OrderedDict()),patch.object(backend,'_solar_published',[]),patch.object(temperature,'CACHE',OrderedDict()),patch.object(backend,'auth_header',side_effect=AssertionError('No auth/API')),patch.object(backend,'engine',side_effect=AssertionError('No engine/API')):
                local_cache.bootstrap_once()
                self.assertEqual(len(backend.snapshots()),1)
                self.assertEqual(backend.load_snapshot(backend.snapshots()[0])['retrievedAt'],data['retrievedAt'])
            base=int(time.time()*1000)-100000
            for i in range(6):
                remote['wind_2026-12-'+str(i+1).zfill(2)+'.json.gz']=(b'old',base+i*1000)
            remote['personal.json.gz']=(b'keep',time.time()*1000)
            local_cache.prune()
            self.assertEqual(len([name for name in remote if name.startswith('wind_')]),4)
            self.assertIn('personal.json.gz',remote)

    def test_workspace_sync_failure_keeps_local_cache_without_leaking_details(self):
        import workspace_store
        data=wind();local_cache.save('wind',data)
        self.cfg['workspace']='/Workspace/test/cache'
        store={'wind_lock':RLock()};budget=request_cache.new_state()
        with patch.object(workspace_store,'list_files',side_effect=RuntimeError('private token detail')),patch.object(memory_store,'get',return_value=store),patch.object(request_cache,'state',return_value=budget),patch.object(backend,'_snapshots',OrderedDict()),patch.object(backend,'_published',[]),patch.object(backend,'_solar_snapshots',OrderedDict()),patch.object(backend,'_solar_published',[]),patch.object(temperature,'CACHE',OrderedDict()),patch.object(backend,'auth_header',side_effect=AssertionError('No auth/API')),patch.object(backend,'engine',side_effect=AssertionError('No engine/API')):
            local_cache.bootstrap_once()
            warnings=store['local_cache_status']['warnings']
            self.assertTrue(any('Workspace cache restore incomplete (RuntimeError)' in warning for warning in warnings))
            self.assertFalse(any('private' in warning for warning in warnings))
            self.assertEqual(len(backend.snapshots()),1)

if __name__=='__main__':unittest.main()
