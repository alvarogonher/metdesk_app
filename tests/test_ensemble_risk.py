from collections import OrderedDict
from copy import deepcopy
from datetime import date
from datetime import timedelta
from unittest.mock import patch
import json,unittest
import backend,ensemble_risk as risk,ensemble_risk_view as view,temperature,weather_refresh,history,renewables
from cache_fixture import cached_fixture
from test_weather_controls import matching_temperature

def simple_feed():
    return {'metric':'wind','unit':'GW','model':'eceps','issue':'2026-12-15T06:00:00Z',
        'dates':['2026-12-17','2026-12-18'],'ids':['1','2'],'populations':{'GB_met_emb':{'1':[0.,10.],'2':[10.,0.],'control':[100.,100.],'mean':[50.,50.]}},
        'norms':{'GB_met_emb':[5.,5.]}}

def daily(feed,index=0):
    day=feed['dates'][index]
    return {'label':day,'start':day,'end':day,'dates':[day]}

def member_fixture():
    data=cached_fixture()
    members={}
    for issue in data['runHistory']['runs']:
        members[issue]={'issue':issue,'retrievedAt':data['retrievedAt'],
            'countryMembers':{c:{'1':[2.]*14,'2':[8.]*14,'control':[5.]*14} for c in backend.DISPLAY_COUNTRIES},
            'scopes':{'UK':{'1':[2.]*14,'2':[8.]*14},'NWE':{'1':[12.]*14,'2':[48.]*14}}}
    data['ensembleMembers']={'model':'eceps','unit':'GW daily average','runs':{},'historyRuns':members}
    data['countryClimate']={c:{'values':[4.]*14,'unit':'GW daily average','retrievedAt':data['retrievedAt']} for c in backend.DISPLAY_COUNTRIES}
    return data

class RiskMathTests(unittest.TestCase):
    def test_tail_bounds_are_reference_quantiles_not_own_quantiles(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        current['populations']['GB_met_emb']['1'][0]=20.
        rows,refs=risk.tail_compare(current,reference,'GB_met_emb',[daily(current)])
        row=rows[0]
        self.assertAlmostEqual(row['referenceP5'],.5)
        self.assertAlmostEqual(row['referenceP95'],9.5)
        self.assertEqual(row['aboveP95'],100.)
        self.assertEqual(refs[0]['aboveP95'],50.)
        self.assertEqual(row['deltaAboveP95'],50.)
        self.assertEqual(row['belowP5'],0.)
        self.assertNotEqual(row['p95'],row['referenceP95'])
        reference['populations']['GB_met_emb']['1'][0]=None
        rows,_=risk.tail_compare(current,reference,'GB_met_emb',[daily(current)])
        self.assertIsNone(rows[0]['aboveP95'])

    def test_zero_run_defaults_use_previous_working_day_not_latest_6z(self):
        issues=['2026-12-14T00:00:00Z','2026-12-11T00:00:00Z','2026-12-14T06:00:00Z','2026-12-13T00:00:00Z']
        self.assertEqual(view.default_runs(date(2026,12,14),issues),('2026-12-14T00:00:00Z','2026-12-11T00:00:00Z'))
        self.assertEqual(view.default_runs(date(2026,12,15),issues),(None,'2026-12-14T00:00:00Z'))
        self.assertEqual(view.default_runs(date(2026,12,14),issues[:1]),('2026-12-14T00:00:00Z',None))

    def test_wk2_distribution_uses_covered_dates_without_changing_full_contract_products(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        product={'label':'Wk+2','start':'2026-12-17','end':'2026-12-23','dates':[(date(2026,12,17)+timedelta(days=i)).isoformat() for i in range(7)]}
        original=deepcopy(product)
        covered=risk.distribution_products(current,reference,'GB_met_emb',[product])[0]
        self.assertEqual(covered['dates'],current['dates']);self.assertTrue(covered['partial'])
        self.assertEqual(covered['fullEnd'],'2026-12-23')
        row=risk.statistics(current,'GB_met_emb',covered,5.)
        self.assertEqual(row['values'],[5.,5.]);self.assertEqual(row['complete'],2)
        self.assertFalse(risk.statistics(current,'GB_met_emb',product,5.)['available'])
        self.assertEqual(product,original)
    def test_wk2_current_and_reference_share_identical_complete_native_dates(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['1'][0]=None
        period={'label':'Wk+2','start':'2026-12-17','end':'2026-12-19','dates':['2026-12-17','2026-12-18','2026-12-19']}
        covered=risk.distribution_products(current,reference,'GB_met_emb',[period])[0]
        self.assertEqual(covered['dates'],['2026-12-18'])
        a=risk.statistics(current,'GB_met_emb',covered,5.)
        b=risk.statistics(reference,'GB_met_emb',covered,5.)
        self.assertTrue(a['available'] and b['available']);self.assertEqual(a['dates'],b['dates'])
        self.assertEqual(a['expected'],2)
    def test_wk2_can_show_current_only_without_reference_and_does_not_relax_other_tenors(self):
        current=simple_feed();period={'label':'Wk+2','start':'2026-12-17','end':'2026-12-19','dates':['2026-12-17','2026-12-18','2026-12-19']}
        other={**period,'label':'Wk+1'}
        products=risk.distribution_products(current,None,'GB_met_emb',[other,period])
        self.assertEqual(products[0],other);self.assertEqual(products[1]['dates'],current['dates'])
        self.assertIsNone(risk.compare(current,None,'GB_met_emb',[products[1]],5.)[0]['deltaBelow'])
    def test_wk2_covered_dates_do_not_join_disconnected_blocks_or_invent_empty_data(self):
        current=simple_feed();current['dates']=['2026-12-17','2026-12-19','2026-12-20']
        current['populations']['GB_met_emb']={'1':[1.,2.,3.],'2':[4.,5.,6.]}
        period={'label':'Wk+2','start':'2026-12-17','end':'2026-12-23','dates':[(date(2026,12,17)+timedelta(days=i)).isoformat() for i in range(7)]}
        self.assertEqual(risk.distribution_products(current,None,'GB_met_emb',[period])[0]['dates'],['2026-12-19','2026-12-20'])
        current['populations']={}
        self.assertEqual(risk.distribution_products(current,None,'GB_met_emb',[period])[0],period)
    def test_member_period_means_before_percentiles_not_mean_daily_quantiles(self):
        feed=simple_feed();period={'label':'Two days','start':feed['dates'][0],'end':feed['dates'][-1],'dates':feed['dates']}
        row=risk.statistics(feed,'GB_met_emb',period,5.)
        self.assertTrue(row['available']);self.assertEqual(row['values'],[5.,5.])
        self.assertEqual((row['p10'],row['p50'],row['p90'],row['spread']),(5.,5.,5.,0.))
        self.assertEqual((row['below'],row['above'],row['equal']),(0.,0.,100.))
    def test_strict_thresholds_and_unrounded_shares(self):
        feed=simple_feed();row=risk.statistics(feed,'GB_met_emb',daily(feed),0.)
        self.assertEqual((row['below'],row['above'],row['equal']),(0.,50.,50.))
        self.assertEqual((row['belowNormal'],row['aboveNormal']),(50.,50.))
    def test_incomplete_member_is_not_dropped_or_zero_filled(self):
        feed=simple_feed();feed['populations']['GB_met_emb']['2'][0]=None
        row=risk.statistics(feed,'GB_met_emb',daily(feed),5.)
        self.assertEqual((row['complete'],row['expected']),(1,2))
        self.assertFalse(row['available']);self.assertIsNone(row['p50']);self.assertIsNone(row['below'])
    def test_nan_bool_or_negative_generation_suppresses_period(self):
        for invalid in (float('nan'),True,-1.):
            feed=simple_feed();feed['populations']['GB_met_emb']['1'][0]=invalid
            self.assertFalse(risk.statistics(feed,'GB_met_emb',daily(feed),5.)['available'])
    def test_absent_date_and_empty_population_are_unavailable(self):
        feed=simple_feed();product=daily(feed);product['dates']+=['2026-12-19']
        self.assertFalse(risk.statistics(feed,'GB_met_emb',product,5.)['available'])
        feed['ids']=[];self.assertIsNone(risk.statistics(feed,'GB_met_emb',daily(feed),5.)['below'])
    def test_missing_normal_does_not_hide_valid_threshold_probabilities(self):
        feed=simple_feed();feed['norms']['GB_met_emb'][0]=None
        row=risk.statistics(feed,'GB_met_emb',daily(feed),5.)
        self.assertEqual(row['below'],50.);self.assertIsNone(row['belowNormal'])
    def test_same_dates_prob_changes_and_population_mismatch(self):
        feed=simple_feed();ref=deepcopy(feed);ref['issue']='2026-12-15T00:00:00Z'
        ref['populations']['GB_met_emb']['2'][0]=1.
        row=risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]
        self.assertEqual(row['deltaBelow'],-50.);self.assertEqual(row['deltaAbove'],50.)
        self.assertEqual(row['deltaBelowNormal'],-50.);self.assertEqual(row['deltaAboveNormal'],50.)
        ref['ids']=['1'];row=risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]
        self.assertIsNone(row['deltaBelow']);self.assertIn('differs',row['comparisonStatus'])
    def test_reference_holes_no_tail_fill_and_normal_change_suppression(self):
        feed=simple_feed();ref=deepcopy(feed);ref['issue']='2026-12-15T00:00:00Z'
        ref['norms']['GB_met_emb'][0]=6.
        row=risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]
        self.assertEqual(row['deltaBelow'],0.);self.assertIsNone(row['deltaBelowNormal'])
        ref['populations']['GB_met_emb']['1'][0]=None
        self.assertIsNone(risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]['deltaBelow'])
    def test_later_reference_and_different_model_are_not_compared(self):
        feed=simple_feed();ref=deepcopy(feed)
        self.assertIsNone(risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]['deltaBelow'])
        ref.update(issue='2026-12-15T00:00:00Z',model='gfsens')
        self.assertIsNone(risk.compare(feed,ref,'GB_met_emb',[daily(feed)],5.)[0]['deltaBelow'])
    def test_tenor_slots_include_whole_contract_dates_without_partial_label(self):
        data=cached_fixture();products=risk.periods(data,'Tenors')
        self.assertIn('WE+1',[p['label'] for p in products]);self.assertIn('Wk+2',[p['label'] for p in products])
        for p in products:
            self.assertEqual(p['dates'][0],p['start']);self.assertEqual(p['dates'][-1],p['end'])
            self.assertNotIn('covered',p['label'])

class RiskFeedTests(unittest.TestCase):
    def test_country_and_nwe_same_member_sums_exclude_control_and_preserve_sources(self):
        data=member_fixture();before=deepcopy(data);issue=max(data['runHistory']['runs'])
        feed=risk.generation_feed(data,'eceps',issue)
        self.assertEqual(feed['ids'],['1','2']);self.assertNotIn('control',feed['populations']['GB_met_emb'])
        self.assertEqual(feed['populations']['NWE']['1'],[12.]*14)
        self.assertEqual(feed['norms']['NWE'],[24.]*14);self.assertEqual(data,before)
        self.assertEqual(feed['retrievedAt'],data['retrievedAt'])
    def test_wind_missing_ireland_not_solar_and_no_regional_fallback(self):
        data=member_fixture();issue=max(data['runHistory']['runs'])
        del data['ensembleMembers']['historyRuns'][issue]['countryMembers']['IE']
        wind=risk.generation_feed(data,'eceps',issue)
        self.assertTrue(all(v is None for v in wind['populations']['NWE']['1']))
        data['metric']='solar';solar=risk.generation_feed(data,'eceps',issue)
        self.assertEqual(solar['populations']['NWE']['1'],[10.]*14)
    def test_failed_population_audit_never_falls_back_to_unverified_raw_ids(self):
        data=member_fixture();issue=max(data['runHistory']['runs'])
        with patch.object(risk.ensemble,'population_audit',return_value={'ids':[],'note':'Unverified','status':'unverified'}):
            self.assertEqual(risk.generation_feed(data,'eceps',issue)['ids'],[])
    def test_missing_exact_issue_never_uses_another_cached_run(self):
        data=member_fixture();feed=risk.generation_feed(data,'eceps','2020-01-01T00:00:00Z')
        self.assertEqual(feed['ids'],[]);self.assertIsNone(feed['retrievedAt'])
    def test_temperature_negative_values_weighted_nwe_and_control_excluded(self):
        data=matching_temperature(cached_fixture());issue=max(data['runs'])
        for record in data['runs'].values():
            record['countries']={c:{'1':[-2.]*len(data['dates']),'2':[2.]*len(data['dates']),'mean':[0.]*len(data['dates']),'control':[100.]*len(data['dates'])} for c in temperature.COUNTRIES}
        before=deepcopy(data);feed=risk.temperature_feed(data,'eceps',issue)
        self.assertEqual(feed['ids'],['1','2']);self.assertIn('BE',feed['populations'])
        self.assertAlmostEqual(feed['populations']['NWE']['1'][0],-2.)
        self.assertEqual(risk.statistics(feed,'GB_met_emb',daily(feed),0.)['below'],50.)
        self.assertEqual(data,before)
        with self.assertRaises(ValueError):risk.temperature_feed(data,'gfsens',issue)
    def test_renewables_pairs_members_before_percentiles_and_reports_component_audits(self):
        wind=member_fixture();solar=deepcopy(wind);solar['metric']='solar'
        for run in solar['ensembleMembers']['historyRuns'].values():
            for pop in run['countryMembers'].values():pop['1']=[8.]*14;pop['2']=[2.]*14
        combined=renewables.build(wind,solar);issue=max(combined['runHistory']['runs'])
        feed=risk.generation_feed(combined,'eceps',issue)
        self.assertEqual(feed['populations']['GB_met_emb']['1'],[10.]*14)
        row=risk.statistics(feed,'GB_met_emb',daily(feed),11.)
        self.assertEqual((row['p10'],row['p90']),(10.,10.));self.assertEqual(row['below'],100.)
        self.assertEqual(set(feed['componentAudits']),{'wind','solar'})
        for pop in combined['ensembleMembers']['historyRuns'][issue]['countryMembers'].values():del pop['2']
        incomplete=risk.generation_feed(combined,'eceps',issue)
        self.assertEqual(incomplete['ids'],['1','2'])
        self.assertFalse(risk.statistics(incomplete,'GB_met_emb',daily(incomplete),11.)['available'])

class RiskViewTests(unittest.TestCase):
    def test_risk_view_has_no_exposure_proxy_or_placeholder(self):
        import inspect
        source=inspect.getsource(view)
        self.assertNotIn('Exposure-change estimate',source)
        self.assertNotIn('data-exposure-estimate',source)
        self.assertNotIn('exposureProxy',source)
    def setUp(self):
        for name,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
    def test_chart_gaps_and_export_units_are_not_filled(self):
        feed=simple_feed();feed['populations']['GB_met_emb']['2'][0]=None
        rows,_=risk.tail_compare(feed,None,'GB_met_emb',[daily(feed)])
        fig=view.fan_chart(rows,'GW',date(2026,12,15))
        self.assertIsNone(fig.data[0].y[0]);self.assertFalse(fig.data[0].connectgaps)
        self.assertIsNone(view.table_rows(rows,'GW')[0]['Below reference P5 %'])
        self.assertEqual(view.probability_chart(rows).data[0].zmin,0)
        self.assertEqual(view.probability_chart(rows).data[0].zmax,100)
        self.assertEqual(view.probability_chart(rows).data[0].text[0][0],'')
    def test_probability_changes_are_signed_percentage_points_on_symmetric_scale(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['2'][0]=1.
        rows,_=risk.tail_compare(current,reference,'GB_met_emb',[daily(current)])
        fig=view.probability_chart(rows,view.PROBABILITY_VIEWS[0])
        self.assertEqual([list(group) for group in fig.data[0].z],[[0.],[0.],[-50.],[50.]])
        self.assertEqual((fig.data[0].zmin,fig.data[0].zmax,fig.data[0].zmid),(-100,100,0))
        self.assertEqual(fig.data[0].text[0][0],'0.0')
        self.assertEqual(fig.data[0].text[1][0],'0.0')
        self.assertEqual(fig.data[0].colorbar.title.text,'Δ pp')
        self.assertIn('pp',fig.data[0].hovertemplate)
    def test_missing_reference_or_population_change_keeps_delta_heatmap_blank_not_zero(self):
        current=simple_feed()
        rows=risk.compare(current,None,'GB_met_emb',[daily(current)],5.)
        fig=view.probability_chart(rows,view.PROBABILITY_VIEWS[0])
        self.assertTrue(all(group[0] is None for group in fig.data[0].z))
        self.assertTrue(all(group[0]=='' for group in fig.data[0].text))
        reference=deepcopy(current);reference.update(issue='2026-12-15T00:00:00Z',ids=['1'])
        rows=risk.compare(current,reference,'GB_met_emb',[daily(current)],5.)
        self.assertTrue(all(group[0] is None for group in view.probability_chart(rows,view.PROBABILITY_VIEWS[0]).data[0].z))
    def test_absolute_probability_displays_remain_available_and_use_correct_run(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['2'][0]=1.
        rows,refs=risk.tail_compare(current,reference,'GB_met_emb',[daily(current)])
        self.assertEqual(view.probability_chart(rows,view.PROBABILITY_VIEWS[1],refs).data[0].z[0][0],50.)
        self.assertEqual(view.probability_chart(rows,view.PROBABILITY_VIEWS[2],refs).data[0].z[0][0],50.)
        missing=view.probability_chart(rows,view.PROBABILITY_VIEWS[2])
        self.assertIsNone(missing.data[0].z[0][0])
    def test_daily_overlay_contains_members_bands_and_medians_for_exact_two_runs(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['1']=[4.,6.]
        periods=[daily(current,i) for i in range(2)]
        rows=risk.compare(current,None,'GB_met_emb',periods,5.)
        ref_rows=risk.compare(reference,None,'GB_met_emb',periods,5.)
        fig=view.fan_chart(rows,'GW',date(2026,12,15),ref_rows,current,reference,'GB_met_emb',True)
        members=[t for t in fig.data if isinstance(t.meta,dict) and 'member' in t.meta]
        self.assertEqual(len(members),4)
        self.assertEqual({t.meta['issue'] for t in members},{current['issue'],reference['issue']})
        self.assertEqual({t.line.dash for t in members if t.meta['role']=='Reference'},{'dash'})
        self.assertEqual({t.line.color for t in members if t.meta['role']=='Current'},{'#2563eb'})
        medians=[t for t in fig.data if isinstance(t.meta,dict) and t.meta.get('statistic')=='p50']
        self.assertEqual(len(medians),2)
        reference_median=next(t for t in medians if t.meta['role']=='Reference')
        self.assertEqual(list(reference_median.y),[7.,3.]);self.assertEqual(reference_median.line.dash,'dash')
        self.assertTrue(all(not t.connectgaps for t in members))
    def test_reference_overlay_does_not_fill_missing_native_days_or_draw_absent_population(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['2'][0]=None
        periods=[daily(current,i) for i in range(2)]
        rows=risk.compare(current,None,'GB_met_emb',periods,5.)
        refs=risk.compare(reference,None,'GB_met_emb',periods,5.)
        fig=view.fan_chart(rows,'GW',date(2026,12,15),refs,current,reference,'GB_met_emb',True)
        members=[t for t in fig.data if isinstance(t.meta,dict) and t.meta.get('role')=='Reference' and 'member' in t.meta]
        self.assertTrue(all(t.y[0] is None for t in members))
        reference['ids']=[];refs=risk.compare(reference,None,'GB_met_emb',periods,5.)
        fig=view.fan_chart(rows,'GW',date(2026,12,15),refs,current,reference,'GB_met_emb',True)
        self.assertFalse(any(t.name.startswith('Reference') for t in fig.data))
    def test_distribution_curves_normalize_each_run_and_omit_incomplete_reference(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        row=risk.statistics(current,'GB_met_emb',daily(current),5.)
        ref=risk.statistics(reference,'GB_met_emb',daily(current),5.)
        fig=view.distribution_chart(row,ref,'GW')
        self.assertEqual(len(fig.data),2)
        self.assertEqual(len([s for s in fig.layout.shapes if s.line.color in view.RUN_COLORS.values()]),6)
        self.assertEqual({t.type for t in fig.data},{'scatter'})
        self.assertEqual({t.fill for t in fig.data},{'tozeroy'})
        self.assertEqual({t.line.shape for t in fig.data},{'spline'})
        self.assertEqual(list(fig.data[0].x),list(fig.data[1].x))
        for trace in fig.data:
            area=sum((b-a)*(ya+yb)/2 for a,b,ya,yb in zip(trace.x,trace.x[1:],trace.y,trace.y[1:]))
            self.assertAlmostEqual(area,1.,places=6)
            self.assertTrue(all(y>=0 for y in trace.y))
        self.assertEqual(fig.layout.height,270)
        self.assertTrue(all(not a.text.startswith(('Current P','Reference P')) for a in fig.layout.annotations))
        ref['available']=False;self.assertEqual(len(view.distribution_chart(row,ref,'GW').data),1)
    def test_p5_and_p95_shift_bands_are_independent_and_match_direction(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        row=risk.statistics(current,'GB_met_emb',daily(current),0.)
        ref=risk.statistics(reference,'GB_met_emb',daily(current),0.)
        row.update(p5=2.,p95=8.);ref.update(p5=1.,p95=9.)
        fig=view.distribution_chart(row,ref,'GW')
        bands={s.name:s for s in fig.layout.shapes if s.type=='rect'}
        self.assertEqual((bands['P5 shift'].x0,bands['P5 shift'].x1),(1.,2.))
        self.assertEqual(bands['P5 shift'].fillcolor,'rgba(249,115,22,.16)')
        self.assertEqual((bands['P95 shift'].x0,bands['P95 shift'].x1),(8.,9.))
        self.assertEqual(bands['P95 shift'].fillcolor,'rgba(249,115,22,.16)')
        fig=view.distribution_chart(ref,row,'GW')
        bands={s.name:s for s in fig.layout.shapes if s.type=='rect'}
        self.assertEqual(bands['P5 shift'].fillcolor,'rgba(37,99,235,.16)')
        self.assertEqual(bands['P95 shift'].fillcolor,'rgba(37,99,235,.16)')
        row['available']=False
        self.assertFalse(any(s.type=='rect' for s in view.distribution_chart(row,ref,'GW').layout.shapes))
    def test_normal_in_shared_legend_and_percentile_labels_in_two_top_rows(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        row=risk.statistics(current,'GB_met_emb',daily(current),0.)
        ref=risk.statistics(reference,'GB_met_emb',daily(current),0.)
        fig=view.distribution_chart(row,ref,'GW')
        normal=next(s for s in fig.layout.shapes if s.name=='Normal')
        self.assertTrue(normal.showlegend)
        self.assertFalse(any(a.text=='Normal' for a in fig.layout.annotations))
        current_labels=[a for a in fig.layout.annotations if a.font.color==view.RUN_COLORS['Current']]
        ref_labels=[a for a in fig.layout.annotations if a.font.color==view.RUN_COLORS['Reference']]
        self.assertEqual(len(current_labels),3);self.assertEqual(len(ref_labels),3)
        self.assertEqual({a.y for a in current_labels},{1.21})
        self.assertEqual({a.y for a in ref_labels},{1.07})
        self.assertEqual({a.yshift for a in current_labels},{0})
        self.assertEqual({a.yshift for a in ref_labels},{0})
        self.assertTrue(all(a.y>1 for a in current_labels+ref_labels))
        self.assertTrue(all(a.yref=='paper' and a.yanchor=='bottom' for a in current_labels+ref_labels))
        self.assertEqual(fig.layout.margin.t,104)
        self.assertEqual(fig.layout.height,270)
    def test_smoothing_handles_constant_zero_and_negative_temperature_without_changing_samples(self):
        row={'available':True,'values':[0.,0.],'expected':2};original=deepcopy(row)
        x,curves,bw=view.smooth_distributions(row,None,'GW')
        self.assertEqual(row,original);self.assertEqual(x[0],0.)
        self.assertGreater(bw,0.);self.assertTrue(all(risk.finite(y) for y in curves[0]))
        row['values']=[-10.,-10.]
        x,curves,bw=view.smooth_distributions(row,None,'°C')
        self.assertLess(x[0],-10.)
    def test_tenor_stack_order_and_empty_histogram_placeholder(self):
        self.assertEqual([p['label'] for p in view.tenor_products(cached_fixture())],list(view.TENOR_ORDER))
        current=simple_feed();period=daily(current);period['dates']+=['2026-12-19']
        row=risk.statistics(current,'GB_met_emb',period,5.)
        fig=view.distribution_chart(row,None,'GW')
        self.assertFalse(fig.data)
        self.assertTrue(any('Full-tenor member coverage unavailable' in a.text for a in fig.layout.annotations))
    def test_column_thresholds_are_independent_even_with_duplicate_scope(self):
        current=simple_feed();periods=[daily(current)]
        a=view.side_results(current,None,('GB_met_emb','GB_met_emb'),(5.,11.),periods)
        self.assertEqual((a[0][0]['below'],a[1][0]['below']),(50.,100.))
        b=view.side_results(current,None,('GB_met_emb','GB_met_emb'),(5.,-1.),periods)
        self.assertEqual(a[0],b[0]);self.assertEqual(b[1][0]['below'],0.)
        self.assertEqual(a[1][0]['p50'],b[1][0]['p50'])
    def test_member_table_displays_independent_run_values_no_paired_delta_and_blanks_holes(self):
        current=simple_feed();reference=deepcopy(current);reference['issue']='2026-12-15T00:00:00Z'
        reference['populations']['GB_met_emb']['2'][0]=None
        rows=view.member_period_rows(current,reference,'GB_met_emb',daily(current))
        a='Current '+view.charts.run_id(current['issue']);b='Reference '+view.charts.run_id(reference['issue'])
        self.assertEqual(rows[1][a],10.);self.assertIsNone(rows[1][b])
        self.assertEqual(set(rows[0]),{'Member ID',a,b})
    def test_new_tab_no_network_and_default_runs_tenors_without_threshold_or_detail(self):
        from streamlit.testing.v1 import AppTest
        wind=member_fixture();solar=deepcopy(wind);solar['metric']='solar';temp=matching_temperature(wind)
        # This UI fixture must cover the same14-day window to exercise all5
        # temperature tenors. The basic parser fixture deliberately has2days.
        temp['dates']=list(wind['dates'])
        for run in temp['runs'].values():
            for population in run['countries'].values():
                for member,values in population.items():population[member]=(values*7)[:14]
        with patch.object(temperature,'CACHE',{temp['date']:temp}),patch.object(weather_refresh,'collect',side_effect=AssertionError('No automatic downloads')),patch.object(history,'collect_members',side_effect=AssertionError('No member fetch')):
            backend.save_snapshot(wind);backend.save_snapshot(solar)
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.tabs[-1].label,'Ensemble Risk & Probability')
            self.assertEqual(len(app.tabs[-1].get('plotly_chart')),16)
            risk_captions=[c.value for c in app.tabs[-1].caption]
            self.assertFalse(any('Tail probabilities use the comparison' in c for c in risk_captions))
            self.assertTrue(any('Current ' in c and 'Reference ' in c and ' members · retrieved ' in c for c in risk_captions))
            self.assertFalse(any(c.startswith('Current ') and 'Reference ' not in c for c in risk_captions))
            self.assertFalse(any(c.startswith('Reference ') and 'Current ' not in c for c in risk_captions))
            download_labels=[b.label for b in app.tabs[-1].get('download_button')]
            self.assertIn('Download member comparison CSV',download_labels)
            self.assertNotIn('Download ensemble risk CSV',download_labels)
            self.assertIn('P5 GW',app.tabs[-1].dataframe[0].value)
            self.assertIn('P95 GW',app.tabs[-1].dataframe[0].value)
            self.assertEqual(app.radio(key='risk_period').value,'Tenors')
            self.assertEqual(app.selectbox(key='risk_issue').value,wind['date']+'T00:00:00Z')
            expected_reference=view.default_runs(date.fromisoformat(wind['date']),list(wind['runHistory']['runs']))[1]
            self.assertEqual(app.selectbox(key='risk_reference').value,expected_reference)
            self.assertFalse(app.tabs[-1].number_input)
            self.assertFalse(app.tabs[-1].metric)
            self.assertFalse(any(s.key=='risk_distribution_period' for s in app.selectbox))
            exposure_blocks=[m.value for m in app.tabs[-1].markdown if 'data-exposure-estimate' in m.value]
            self.assertFalse(exposure_blocks)
            self.assertFalse(app.toggle(key='risk_show_members').value)
            self.assertEqual(json.loads(app.tabs[-1].get('plotly_chart')[1].proto.spec)['data'][0]['zmin'],0)
            self.assertEqual(json.loads(app.tabs[-1].get('plotly_chart')[2].proto.spec)['data'][0]['zmin'],-100)
            titles=[json.loads(chart.proto.spec)['layout']['title']['text'].split(' · ')[0] for chart in app.tabs[-1].get('plotly_chart')[3:8]]
            self.assertEqual([t.removesuffix(' covered') for t in titles],list(view.TENOR_ORDER))
            self.assertEqual(titles[-1],'Wk+2 covered')
            self.assertEqual(len(json.loads(app.tabs[-1].get('plotly_chart')[7].proto.spec)['data']),2)
            self.assertEqual(len([box for box in app.selectbox if box.key=='risk_probability_view']),0)
            self.assertIn('Reference P50 GW',app.tabs[-1].dataframe[0].value)
            self.assertTrue(any(c.startswith('Reference ') for c in app.tabs[-1].dataframe[1].value.columns))
            app.selectbox(key='country_choice').set_value('FR')
            app.selectbox(key='right_scope_choice').set_value('DE')
            app.radio(key='risk_period').set_value('Daily');app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn('Below reference P5 %',app.tabs[-1].dataframe[0].value)
            self.assertIn('Above reference P95 %',app.tabs[-1].dataframe[2].value)
            self.assertTrue(any(m.value=='#### France' for m in app.tabs[-1].markdown))
            app.selectbox(key='risk_reference').set_value('');app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(app.tabs[-1].dataframe[0].value['Below reference P5 %'].isna().all())
            self.assertEqual(app.radio(key='risk_period').value,'Daily')
            app.selectbox(key='country_choice').set_value('GB_met_emb')
            app.selectbox(key='right_scope_choice').set_value('NWE')
            app.selectbox(key='risk_metric').set_value('temperature');app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.selectbox(key='risk_issue').value,temp['date']+'T00:00:00Z')
            self.assertEqual(app.selectbox(key='risk_reference').value,expected_reference)
            exposure_blocks=[m.value for m in app.tabs[-1].markdown if 'data-exposure-estimate' in m.value]
            self.assertFalse(exposure_blocks)

if __name__=='__main__':unittest.main()
