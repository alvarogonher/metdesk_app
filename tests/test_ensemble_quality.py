from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import country_view
import ensemble
import history_charts
import history
import shared_legend
from test_history import historical_fixture


def sample(published=3.):
    data=historical_fixture();issue=data['issues']['eceps']['t00']
    country_members={c:{'1':[2.]*14,'2':[0.]*14,'control':[4.]*14} for c in ('GB_met_emb','FR')}
    data['ensembleMembers']={'runs':{},'historyRuns':{issue:{'issue':issue,
        'countryMembers':country_members,'scopes':{'UK':deepcopy(country_members['GB_met_emb'])}}}}
    data['runHistory']['runs'][issue]['models']['eceps']['countryRuns']={
        c:{'issue':issue,'values':[published]*14} for c in country_members}
    return data,issue


class EnsembleQualityTests(unittest.TestCase):
    def test_zero_label_only_excluded_with_cross_country_mean_consistency(self):
        data,issue=sample();audit=ensemble.population_audit(data,issue)
        self.assertEqual(audit['ids'],['1'])
        self.assertEqual(audit['excluded'],['2'])
        self.assertEqual(audit['checkedPairs'],28)
        self.assertEqual(audit['status'],'mean_reconciled_subset')
        self.assertIn('inference',audit['note'])
        # A genuine zero in the published population must NOT be removed.
        data,issue=sample(published=2.)
        audit=ensemble.population_audit(data,issue)
        self.assertFalse(audit['ids'])
        self.assertFalse(audit['excluded'])
        self.assertEqual(audit['status'],'unverified')

    def test_band_edges_are_lines_and_hover_labels_both_percentiles(self):
        data,issue=sample()
        item=history_charts.daily_chart(data,'UK',['eceps'],{issue:data['runHistory']['runs'][issue]},issue,['control'],True)
        lower=next(t for t in item['figure']['data'] if t.get('name')=='EC P10 (lower edge)')
        upper=next(t for t in item['figure']['data'] if t.get('fill')=='tonexty')
        self.assertEqual(lower['mode'],'lines');self.assertEqual(upper['mode'],'lines')
        self.assertFalse(lower['showlegend'])
        self.assertEqual(lower['y'],[2.]*14)
        self.assertEqual(upper['y'],[2.]*14)
        self.assertIn('P10 (lower)',upper['hovertemplate'])
        self.assertIn('P90 (upper)',upper['hovertemplate'])
        self.assertTrue(any('control (unperturbed)' in t.get('name','') for t in item['figure']['data']))
        markup=shared_legend.legend_html([item,item])
        self.assertEqual(markup.count('EC ENS · 07_0z</span>'),1)
        self.assertNotIn('EC P10 (lower edge)',markup)
        self.assertIn('<rect',markup)

    def test_nested_bands_and_median_use_same_audited_population(self):
        data,issue=sample()
        # Two valid perturbed members and one zero-filled candidate; mean check.
        run=data['ensembleMembers']['historyRuns'][issue]
        for country,pop in run['countryMembers'].items():
            pop['3']=[6.]*14
            data['runHistory']['runs'][issue]['models']['eceps']['countryRuns'][country]['values']=[4.]*14
        run['scopes']['UK']=deepcopy(run['countryMembers']['GB_met_emb'])
        fig=history_charts.daily_chart(data,'UK',['eceps'],{issue:data['runHistory']['runs'][issue]},issue,
            spread=True,bands=[(5,95),(10,90),(25,75)],median=True)['figure']
        bands=[t for t in fig['data'] if t.get('fill')=='tonexty']
        self.assertEqual(len(bands),3)
        self.assertTrue(all(t['mode']=='lines' for t in bands))
        self.assertEqual([round(t['customdata'][0][0],1) for t in bands],[2.2,2.4,3.0])
        self.assertEqual([round(t['y'][0],1) for t in bands],[5.8,5.6,5.0])
        median=next(t for t in fig['data'] if 'P50 median' in t.get('name',''))
        self.assertEqual(median['y'],[4.]*14)

    def test_band_selection_is_respected(self):
        data,issue=sample()
        fig=history_charts.daily_chart(data,'UK',['eceps'],{issue:data['runHistory']['runs'][issue]},issue,
            spread=True,bands=[(25,75)],median=False)['figure']
        bands=[t for t in fig['data'] if t.get('fill')=='tonexty']
        self.assertEqual(len(bands),1)
        self.assertIn('P25–P75',bands[0]['name'])
        self.assertFalse(any('P50 median' in t.get('name','') for t in fig['data']))

    def test_live_zero_filled_population_is_explicitly_audited(self):
        if not backend.snapshots():self.skipTest('Load members first')
        data=backend.load_snapshot(backend.snapshots()[0]);issue='2026-12-08T00:00:00Z'
        if not data.get('ensembleMembers',{}).get('historyRuns',{}).get(issue):self.skipTest('8 Dec member regression fixture unavailable')
        audit=ensemble.population_audit(data,issue)
        self.assertEqual(len(audit['ids']),50)
        self.assertEqual(audit['excluded'],[str(i) for i in range(51,101)])
        # The exact8-Dec issue can be reindexed to a later display window;
        # verify the actual covered country/day population, not a stale count.
        populations=history.member_run(data,issue)['countryMembers']
        means=data['runHistory']['runs'][issue]['models']['eceps']['countryRuns']
        expected=sum(mean is not None and all(i<len(pop.get(m,[])) and pop[m][i] is not None for m in [*audit['ids'],'control'])
            for country,pop in populations.items() for i,mean in enumerate(means.get(country,{}).get('values',[])))
        self.assertGreater(expected,0)
        self.assertEqual(audit['checkedPairs'],expected)
        self.assertLess(audit['maxMeanResidualPct'],.05)


if __name__=='__main__':unittest.main()
