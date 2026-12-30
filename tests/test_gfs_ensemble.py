from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import charts
import ensemble
import history
import history_charts
from test_history import historical_fixture


class GfsEnsembleTests(unittest.TestCase):
    def test_fetches_mean_not_control_and_asks_for_mean_only(self):
        calls=[]
        def api(path,params,auth):
            calls.append((path,params))
            if path=='/dtgs':return {'data':['2026-12-09T12:00:00Z'],'request':{'created':'2026-12-08T15:00:00Z'}}
            return {'data':[{'dtg':'2026-12-09T12:00:00Z','member':'control','value':9999},
                            {'dtg':'2026-12-09T12:00:00Z','member':'mean','value':4000}],
                    'request':{'created':'2026-12-08T15:00:01Z'}}
        with patch.object(backend,'engine',return_value=SimpleNamespace(api=api)):
            run=history.fetch_mean_run('gfsens','2026-12-08T06:00:00Z',['2026-12-09','2026-12-10'],'test-auth')
        self.assertEqual(run['values'],[4.,None])
        self.assertEqual(calls[-1][1]['mean'],1)
        self.assertEqual(calls[-1][1]['members'],0)
        self.assertEqual(calls[-1][1]['model'],'gfsens')

    def test_model_specific_population_and_overlays_never_mix_with_ec(self):
        data=historical_fixture();issue=data['issues']['eceps']['t00']
        for model,key,member,control in [('eceps','ensembleMembers',2.,4.),('gfsens','gfsEnsembleMembers',10.,14.)]:
            countries={c:{'1':[member]*14,'2':[0.]*14,'control':[control]*14} for c in ('GB_met_emb','FR')}
            data[key]={'model':model,'unit':'GW daily average','runs':{},'historyRuns':{
                issue:{'issue':issue,'countryMembers':countries,'scopes':{'UK':deepcopy(countries['GB_met_emb'])}}}}
            data['runHistory']['runs'][issue]['models'][model]['countryRuns']={
                c:{'issue':issue,'values':[(member+control)/2]*14} for c in countries}
        ec=ensemble.population_audit(data,issue,'eceps');gfs=ensemble.population_audit(data,issue,'gfsens')
        self.assertEqual(ec['ids'],['1']);self.assertEqual(gfs['ids'],['1'])
        self.assertEqual(gfs['status'],'mean_reconciled_subset')
        self.assertNotEqual(history.member_run(data,issue,'eceps'),history.member_run(data,issue,'gfsens'))
        item=history_charts.daily_chart(data,'UK',['gfsens'],{issue:data['runHistory']['runs'][issue]},issue,
            ensemble_options={'gfsens':{'members':['control'],'spread':True,'bands':[(10,90)],'median':True}})
        names=[t.get('name','') for t in item['figure']['data']]
        self.assertFalse(any(n.startswith('EC ENS ·') for n in names))
        band=next(t for t in item['figure']['data'] if t.get('fill')=='tonexty')
        self.assertTrue(band['name'].startswith('GFS ENS ·'))
        self.assertEqual(band['y'],[10.]*14)
        self.assertIn('37,99,235',band['fillcolor'])

    def test_old_snapshots_get_empty_ensemble_placeholder_not_gfs_op_copy(self):
        data=historical_fixture()
        for record in data['runHistory']['runs'].values():record['models'].pop('gfsens')
        new=backend.wind_only(data)
        for record in new['runHistory']['runs'].values():
            self.assertIsNone(record['models']['gfsens']['issue'])
            self.assertTrue(all(v is None for v in record['models']['gfsens']['scopes']['UK']))
        self.assertNotEqual(charts.COLORS['gfsop'],charts.COLORS['gfsens'])

    def test_live_saved_gfs_member_population_is_separate_and_audited(self):
        if not backend.snapshots():self.skipTest('Load GFS ensemble first')
        data=backend.load_snapshot(backend.snapshots()[0]);issue='2026-12-08T06:00:00Z'
        if not history.member_run(data,issue,'gfsens'):self.skipTest('No GFS ensemble regression snapshot')
        audit=ensemble.population_audit(data,issue,'gfsens')
        self.assertEqual(len(audit['ids']),30)
        self.assertEqual(audit['excluded'],[str(i) for i in range(31,101)])
        self.assertGreaterEqual(audit['checkedPairs'],45)
        self.assertLess(audit['maxMeanResidualPct'],.05)


if __name__=='__main__':unittest.main()
