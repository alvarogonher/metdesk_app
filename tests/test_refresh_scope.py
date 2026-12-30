from copy import deepcopy
from datetime import date,timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import unittest
import backend,history,solar,startup_refresh,weather_refresh,refresh_scope,request_cache
from cache_fixture import cached_fixture

class RefreshScopeTests(unittest.TestCase):
    def test_adapter_reload_preserves_active_scope_and_token_identity(self):
        import importlib
        variable=refresh_scope._MODELS
        with refresh_scope.selected(('eceps',)):
            importlib.reload(refresh_scope)
            self.assertIs(refresh_scope._MODELS,variable)
            self.assertTrue(refresh_scope.includes('eceps'))
            self.assertFalse(refresh_scope.includes('gfsens'))
        self.assertTrue(refresh_scope.includes('gfsens'))

    def test_staged_member_flag_survives_adapter_reload(self):
        import importlib
        variable=weather_refresh._DEFER_MEMBERS;token=variable.set(True)
        try:
            importlib.reload(weather_refresh)
            self.assertIs(weather_refresh._DEFER_MEMBERS,variable)
            self.assertTrue(weather_refresh._DEFER_MEMBERS.get())
        finally:variable.reset(token)
        self.assertFalse(weather_refresh._DEFER_MEMBERS.get())

    def test_scope_restores_even_on_failure_and_rejects_unknown_models(self):
        with self.assertRaises(RuntimeError):
            with refresh_scope.selected(('eceps',)):
                self.assertTrue(refresh_scope.includes('eceps'))
                self.assertFalse(refresh_scope.includes('magma'))
                raise RuntimeError('synthetic')
        self.assertTrue(refresh_scope.includes('magma'))
        with self.assertRaises(ValueError):
            with refresh_scope.selected(('gfsens',)):pass

    def test_ec_only_member_batch_never_fetches_other_cached_ensembles(self):
        data=cached_fixture();loaded=set()
        def fetch(path,issues,model):loaded.update((model,i) for i in issues);return path
        with refresh_scope.selected(('eceps',)),patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'snapshots',return_value=[]),patch.object(weather_refresh.member_loading,'needs_members',side_effect=lambda d,i,m:(m,i) not in loaded),patch.object(history,'collect_members',side_effect=fetch) as member_fetch,patch.object(request_cache,'can_request',return_value=True):
            weather_refresh.prefetch_wind(Path('wind.memory'))
        self.assertEqual(member_fetch.call_count,1)
        self.assertEqual({m for m,i in loaded},{'eceps'})

    def test_ec_history_only_discovers_and_fetches_ec_without_schedule(self):
        data=cached_fixture();issue=max(data['runHistory']['runs'])
        service=SimpleNamespace(api=Mock(return_value={'data':[issue]}),sum_country_values=lambda arrays:[sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)])
        def mean(model,run,dates,auth,country,**kwargs):
            self.assertEqual(model,'eceps')
            return {'issue':run,'values':[1.]*len(dates),'coverage':dates,'responseCreated':data['retrievedAt']}
        with refresh_scope.selected(('eceps',)),patch.object(backend,'load_snapshot',return_value=data),patch.object(backend,'save_snapshot',side_effect=lambda d:d),patch.object(backend,'engine',return_value=service),patch.object(backend,'auth_header',return_value='synthetic'),patch.object(backend,'snapshots',return_value=[]),patch.object(history,'cached_country_runs',return_value={}),patch.object(history,'fetch_mean_run',side_effect=mean) as fetch,patch.object(history,'schedule_all_cycles',side_effect=AssertionError('No MAGMA schedule')):
            result=history.collect(Path('synthetic.memory'))
        service.api.assert_called_once_with('/issues',{'model':'eceps'},'synthetic')
        self.assertEqual(fetch.call_count,len(backend.DISPLAY_COUNTRIES))
        self.assertIsNone(result['runHistory']['runs'][issue]['models']['gfsens']['issue'])

    def test_ec_wind_bypasses_legacy_all_model_collector(self):
        data=cached_fixture()
        with refresh_scope.selected(('eceps',)),patch.object(backend,'refresh_transaction'),patch.object(solar,'seed',return_value=data) as seed,patch.object(backend,'collect_live',side_effect=AssertionError('Would fetch MAGMA')),patch.object(backend,'save_snapshot',return_value=Path('wind.memory')),patch.object(backend,'load_snapshot',return_value=data),patch.object(history,'collect',side_effect=lambda p:p),patch.object(startup_refresh.country_view,'collect',side_effect=lambda p:p),patch.object(backend,'engine',return_value=SimpleNamespace(sum_country_values=lambda rows:[None]*len(data['dates']))):
            startup_refresh.collect(date(2026,12,16))
        seed.assert_called_once_with(date(2026,12,16),'wind')

    def test_ec_refresh_preserves_cached_other_model_arrays_and_magma_pairing(self):
        data=cached_fixture();issue=max(data['runHistory']['runs'])
        old=deepcopy(data);record=old['runHistory']['runs'][issue]
        record['models']['magma']['issue']=issue
        record['pairing']={'magmaArchiveUTC':issue,'method':'saved pairing'}
        cached={}
        for model in backend.MODELS:
            for country in backend.DISPLAY_COUNTRIES:
                cached[model,issue,country]={'issue':issue,'values':[2.]*len(data['dates']),'coverage':data['dates'],'countryRetrievedAt':data['retrievedAt']}
        service=SimpleNamespace(api=Mock(return_value={'data':[issue]}),sum_country_values=lambda arrays:[sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)])
        with refresh_scope.selected(('eceps',)),patch.object(backend,'load_snapshot',side_effect=lambda p:old if str(p)=='old.memory' else data),patch.object(backend,'save_snapshot',side_effect=lambda d:d),patch.object(backend,'engine',return_value=service),patch.object(backend,'auth_header',return_value='synthetic'),patch.object(backend,'snapshots',return_value=[Path('old.memory')]),patch.object(history,'cached_country_runs',return_value=cached),patch.object(history,'fetch_mean_run',side_effect=AssertionError('Already cached')),patch.object(history,'schedule_all_cycles',side_effect=AssertionError('No schedule')):
            result=history.collect(Path('new.memory'))
        saved=result['runHistory']['runs'][issue]
        self.assertEqual(saved['pairing'],record['pairing'])
        for model in backend.MODELS:
            self.assertEqual(saved['models'][model]['countryRuns']['GB_met_emb']['values'],[2.]*len(data['dates']))
        service.api.assert_called_once_with('/issues',{'model':'eceps'},'synthetic')

    def test_scoped_refresh_applies_to_every_stage_and_records_scope(self):
        order=[]
        def core(*a):
            self.assertFalse(refresh_scope.includes('gfsens'));order.append('core');return Path('wind.memory'),[]
        def members(*a):
            self.assertFalse(refresh_scope.includes('gfsens'));order.append('members');return Path('wind.memory'),[]
        with patch.object(weather_refresh,'wind_task',side_effect=core),patch.object(weather_refresh,'solar_task',side_effect=core),patch.object(weather_refresh,'temperature_task',return_value=({},[])),patch.object(weather_refresh,'prefetch_wind',side_effect=members),patch.object(request_cache,'can_request',return_value=True):
            result=weather_refresh.collect(date(2026,12,16),models=('eceps',))
        self.assertEqual(result['scope'],'ec_ens');self.assertEqual(order,['core','core','members','members'])
        self.assertTrue(refresh_scope.includes('gfsens'))

if __name__=='__main__':unittest.main()
