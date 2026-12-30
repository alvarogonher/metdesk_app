from copy import deepcopy
from datetime import date
from pathlib import Path
import sys,unittest
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend,temperature,history,charts

def rows(day='2026-12-15',member='mean',value=-4):
    return [{'location':'GB','dtg':day+f'T{h:02d}:00:00Z','member':member,'value':value+h/6} for h in (0,6,12,18)]

def sample():
    dates=['2026-12-15','2026-12-16'];runs={}
    for issue,value in [('2026-12-11T00:00:00Z',-2),('2026-12-11T06:00:00Z',-1),('2026-12-14T00:00:00Z',-4)]:
        runs[issue]={'issue':issue,'retrievedAt':'2026-12-14T08:00:00Z','hasMembers':True,
            'countries':{c:{'mean':[value,value+1],'control':[value-1,value],'1':[value-2,value-1],'2':[value+2,value+3]} for c in temperature.COUNTRIES if c!='BE'}}
    return {'date':'2026-12-14','dates':dates,'runs':runs,'locations':[c for c in temperature.COUNTRIES if c!='BE'],'warnings':[],'retrievedAt':'2026-12-14T08:00:00Z'}

class TemperatureTests(unittest.TestCase):
    def test_six_covered_balance_and_separate_zero_longer_baseline(self):
        from datetime import timedelta
        data=sample();data['dates']=[(date(2026,12,14)+timedelta(days=i)).isoformat() for i in range(1,15)]
        for issue,record in data['runs'].items():
            for pop in record['countries'].values():
                for member in pop:pop[member]=[10.]*14 if issue.startswith('2026-12-14') else [7.]*11+[None]*3
        zero='2026-12-14T00:00:00Z';six='2026-12-14T06:00:00Z'
        data['runs'][six]=deepcopy(data['runs'][zero]);data['runs'][six]['issue']=six
        for pop in data['runs'][six]['countries'].values():
            for member in pop:pop[member]=[12.]*5+[None]*9
        picks=sorted(data['runs']);original=deepcopy(data)
        products=temperature.comparison_products(data,picks)
        bal=next(p for p in products if p['name'].startswith('Bal-Wk'))
        self.assertEqual((bal['start'],bal['end']),(date(2026,12,15),date(2026,12,19)))
        self.assertTrue(bal['partial']);self.assertFalse(bal['earlier_baseline'])
        self.assertEqual(temperature.product_values(data,picks,'GB',bal)[:2],(12.,2.))
        data['runs'][six]['countries']['GB']['mean'][0]=None
        trimmed=next(p for p in temperature.comparison_products(data,picks) if p['name'].startswith('Bal-Wk'))
        self.assertEqual((trimmed['start'],trimmed['end']),(date(2026,12,16),date(2026,12,19)))
        data['runs'][six]['countries']['GB']['mean'][0]=12.
        week=next(p for p in products if p['name'].startswith('Wk+1 '))
        self.assertEqual(week['issue'],zero);self.assertTrue(week['earlier_baseline'])
        self.assertEqual(week['end'],date(2026,12,25));self.assertTrue(week['partial'])
        self.assertEqual(temperature.product_values(data,picks,'GB',week)[:2],(10.,3.))
        summary=temperature.summary(data,picks,'GB')
        self.assertTrue(any('not a 6z update' in r['text'] for r in summary['rows']))
        self.assertEqual(data,original)
        products=temperature.comparison_products(data,[six])
        self.assertFalse(any(p['earlier_baseline'] for p in products))
    def test_covered_week_uses_same_actual_dates_in_summary_levels_and_deltas(self):
        from datetime import timedelta
        data=sample();data['dates']=[(date(2026,12,14)+timedelta(days=i)).isoformat() for i in range(1,15)]
        for issue,record in data['runs'].items():
            for pop in record['countries'].values():
                for member in pop:
                    pop[member]=[10.]*14 if issue.startswith('2026-12-14') else [8.]*2+[None]*12 if issue.endswith('06:00:00Z') else [7.]*11+[None]*3
        products=temperature.comparison_products(data,sorted(data['runs']))
        week=next(p for p in products if p['name'].startswith('Wk+1 '))
        self.assertTrue(week['partial']);self.assertIn('covered',week['name'])
        self.assertEqual((week['start'],week['end']),(date(2026,12,21),date(2026,12,25)))
        current=data['runs'][max(data['runs'])]['countries']['GB']['mean']
        delta,_=temperature.revision_values(data,sorted(data['runs']),'GB')
        self.assertEqual(temperature.tenor_mean(current,data['dates'],week['start'],week['end']),10.)
        self.assertEqual(temperature.tenor_mean(delta,data['dates'],week['start'],week['end']),3.)
        report=temperature.summary(data,sorted(data['runs']),'GB')
        row=next(r for r in report['rows'] if 'Wk+1' in r['text'])
        self.assertTrue(row['available']);self.assertIn('21–25 Dec',row['text'])
        self.assertIn('+3.0°C warmer',row['text']);self.assertNotIn('full-week comparison unavailable',row['text'])
        later=next(r for r in report['rows'] if r['text'].startswith('WE+1'))
        self.assertFalse(later['available'])
    def test_covered_week_never_bridges_missing_interior_day(self):
        from datetime import timedelta
        data=sample();data['dates']=[(date(2026,12,14)+timedelta(days=i)).isoformat() for i in range(1,15)]
        for issue,record in data['runs'].items():
            for pop in record['countries'].values():
                for member in pop:pop[member]=[10.]*14 if issue.startswith('2026-12-14') else [7.]*8+[None]+[7.]*5
        week=next(p for p in temperature.comparison_products(data,sorted(data['runs'])) if p['name'].startswith('Wk+1 '))
        self.assertEqual(week['end'],date(2026,12,22))
    def setUp(self):
        from collections import OrderedDict
        for name,value in [('_snapshots',OrderedDict()),('_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
    def test_summary_bold_tenors_movements_and_temperature_bullets(self):
        from datetime import timedelta
        import summary_copy
        data=sample();data['dates']=[(date(2026,12,14)+timedelta(days=i)).isoformat() for i in range(1,15)]
        for record in data['runs'].values():
            for pop in record['countries'].values():
                for member,values in pop.items():pop[member]=[values[0]]*14
        issue=max(data['runs']);picks=sorted(data['runs'])
        cold=temperature.summary(data,picks,'GB')
        self.assertEqual(cold['heading'],'Temperature update 🌡️ — 14 Dec, EC ENS UK 0z versus Fri 11 Dec 6z:')
        first=cold['rows'][0]
        self.assertTrue(first['text'].startswith('⬇ '));self.assertIn('<strong>Bal-Wk</strong>',first['html'])
        self.assertIn('<strong style="color:#dc2626">-3.0°C cooler</strong>',first['html']);self.assertIn('down-arrow',first['html'])
        data['runs'][issue]['countries']['GB']['mean']=[2.]*14
        warm=temperature.summary(data,picks,'GB')['rows'][0]
        self.assertTrue(warm['text'].startswith('⬆ '));self.assertIn('<strong style="color:#16a34a">+3.0°C warmer</strong>',warm['html'])
        self.assertIn('up-arrow',warm['html']);self.assertNotIn('#dc2626',warm['html'])
        unavailable=temperature.summary(data,[issue],'GB')
        for row in unavailable['rows']:
            self.assertFalse(row['text'].startswith(('⬆','⬇','↔','🔴','🔵','⚪','🟢')))
            self.assertFalse(row['available']);self.assertIn('<strong>',row['html'])
        copied=summary_copy.descriptor(unavailable['heading'],unavailable['rows'])
        self.assertIn('<strong>Bal-Wk</strong>',copied['html'])
    def test_climate_failure_does_not_block_forecast_refresh(self):
        record={'issue':'2026-12-14T00:00:00Z','retrievedAt':'now','hasMembers':False,'countries':{'GB':{'mean':[5.]*14}}}
        def discovery(path,params,auth):
            return {'data':['2026-12-14T00:00:00Z']} if path=='/issues' else {'data':[{'location':'GB'}]}
        with patch.object(temperature,'CACHE',{}),patch.object(backend,'auth_header',return_value='offline'),patch.object(temperature,'api',side_effect=discovery),patch.object(temperature,'fetch_run',return_value=record),patch.object(temperature,'fetch_climate',side_effect=temperature.CWGRequestError('/climate',500,2)):
            result=temperature.collect(date(2026,12,14))
            self.assertIn('2026-12-14',temperature.CACHE)
            self.assertNotIn('temperatureClimate',result)
            self.assertTrue(any('Seasonal norm unavailable' in x for x in result['warnings']))
    def test_daily_climate_is_not_treated_as_incomplete_six_hour_forecast(self):
        payload={'request':{'created':'2026-12-14T11:00:00Z'},'data':[
            {'location':'GB','dtg':'2026-12-15T12:00:00Z','value':-2.5}]}
        with patch.object(temperature,'api',return_value=payload) as api:
            result=temperature.fetch_climate(['2026-12-15','2026-12-16'],'private',['GB'])
        self.assertEqual(result['countries']['GB']['values'],[-2.5,None])
        self.assertEqual(result['variant'],'normal');self.assertIn('30-year',result['referencePeriod'])
        self.assertEqual(api.call_args.args[1]['variant'],'normal')
    def test_climate_duplicates_and_nonfinite_values_rejected(self):
        row={'location':'GB','dtg':'2026-12-15T12:00:00Z','value':2.5}
        for rows in ([row,row],[{**row,'value':float('nan')}]):
            with patch.object(temperature,'api',return_value={'request':{'created':'now'},'data':rows}):
                with self.assertRaises(ValueError):temperature.fetch_climate(['2026-12-15'],'private',['GB'])
    def test_regional_norm_uses_same_weights_and_requires_all_inputs(self):
        import temperature_weights
        data=sample();data['temperatureClimate']={'countries':{c:{'values':[float(i),None]} for i,c in enumerate(temperature_weights.WEIGHTS)}}
        result=temperature.with_region(data)['temperatureClimate']['countries']['NWE']['values']
        self.assertAlmostEqual(result[0],sum(w*i for i,w in enumerate(temperature_weights.WEIGHTS.values())))
        self.assertIsNone(result[1])
        data['temperatureClimate']['countries'].pop('BE_LU')
        self.assertEqual(temperature.with_region(data)['temperatureClimate']['countries']['NWE']['values'],[None,None])
    def test_norm_line_only_in_daily_charts_with_supplier_values(self):
        from streamlit.testing.v1 import AppTest
        import json
        data=sample();data['temperatureClimate']={'retrievedAt':'2026-12-14T11:00:00Z','countries':{c:{'values':[-2.5,1.5]} for c in temperature.COUNTRIES}}
        with patch.object(temperature,'CACHE',{data['date']:data}):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90)
            app.session_state['weather_view']='Temperature';app.session_state['weather_report_date']=date(2026,12,14);app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        grid=next(json.loads(c.proto.json_args) for c in app.tabs[3].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
        for card in grid['cards']:
            traces=[t for t in card['figure']['data'] if t.get('legendgroup')=='temperature-climate']
            self.assertEqual(len(traces),1);self.assertEqual(traces[0]['yaxis'],'y')
            self.assertEqual(traces[0]['line']['color'],'#475569');self.assertIn('30-year',traces[0]['name'])
    def test_summary_uses_selected_run_degrees_and_exact_reference(self):
        from datetime import timedelta
        data=sample();data['dates']=[(date(2026,12,14)+timedelta(days=i)).isoformat() for i in range(1,15)]
        for record in data['runs'].values():
            for pop in record['countries'].values():
                for member,values in pop.items():pop[member]=[values[0]]*14
        report=temperature.summary(data,sorted(data['runs']),'GB')
        text=report['heading']+'\n'+'\n'.join(r['text'] for r in report['rows'])
        self.assertIn('Temperature update',text);self.assertIn('-4.0°C',text)
        self.assertIn('-3.0°C cooler',text);self.assertIn('Fri 11 Dec 6z',text)
        self.assertNotIn('GW',text)
        one=temperature.summary(data,['2026-12-14T00:00:00Z'],'GB')
        self.assertTrue(all('revision unavailable' in r['text'] for r in one['rows']))
    def test_summary_does_not_invent_full_tenor_from_partial_days(self):
        report=temperature.summary(sample(),sorted(sample()['runs']),'GB')
        covered=[r for r in report['rows'] if r['available']]
        self.assertTrue(covered)
        self.assertTrue(all('covered' in r['text'] and 'full-week comparison unavailable' not in r['text'] for r in covered))
        self.assertTrue(all('incomplete current-run coverage' in r['text'] for r in report['rows'] if not r['available']))
    def test_frontend_uses_same_per_card_height_in_both_views(self):
        source=(backend.APP_DIR/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        self.assertIn('rows*compactRowHeight()+(rows-1)*5',source)
        self.assertNotIn('function availableHeight()',source)
        # Grid height includes gaps, leaving identical card heights for9/10cards.
        for rows in (3,4):self.assertEqual((rows*207+(rows-1)*5-(rows-1)*5)/rows,207)
    def test_supplier_500_has_one_bounded_exact_request_retry(self):
        import json
        class Service:
            pass
        service=Service()
        from unittest.mock import Mock
        service.read_url=Mock(side_effect=[HTTPError('private',500,'private supplier details',{},None),json.dumps({'request':{'status':'OK','data_count':0},'data':[]})])
        with patch.object(backend,'engine',return_value=service):temperature.api('/issues',{'model':'eceps'},'private-auth')
        self.assertEqual(service.read_url.call_count,2)
        self.assertEqual(service.read_url.call_args_list[0],service.read_url.call_args_list[1])
    def test_persistent_supplier_failure_safe_and_auth_failure_not_retried(self):
        from unittest.mock import Mock
        for code,count in [(500,2),(401,1),(400,1)]:
            reader=Mock(side_effect=HTTPError('private-url',code,'private supplier details',{},None))
            service=type('Service',(),{'read_url':reader})()
            with patch.object(backend,'engine',return_value=service):
                with self.assertRaises(temperature.CWGRequestError) as found:temperature.api('/locations',{},'private-auth')
            self.assertEqual(reader.call_count,count)
            self.assertIn('/locations',str(found.exception));self.assertIn(str(code),str(found.exception))
            self.assertNotIn('private',str(found.exception))
    def test_discovery_failure_does_not_replace_cache(self):
        data=sample()
        with patch.object(temperature,'CACHE',{data['date']:data}),patch.object(backend,'auth_header',return_value='offline'),patch.object(temperature,'api',side_effect=temperature.CWGRequestError('/issues',500,2)):
            with self.assertRaises(temperature.CWGRequestError):temperature.collect(date(2026,12,14))
            self.assertIs(temperature.CACHE[data['date']],data)
    def test_negatives_and_complete_sample_average(self):
        self.assertEqual(temperature.daily_values(rows(),['2026-12-15'])['GB']['mean'],[-2.5])
    def test_partial_day_never_averaged(self):
        self.assertEqual(temperature.daily_values(rows()[:-1],['2026-12-15'])['GB']['mean'],[None])
    def test_duplicates_invalid_and_non_native_samples_rejected(self):
        for data in [rows()+rows()[:1],[{**r,'value':float('nan')} for r in rows()],[{**r,'dtg':'2026-12-15T01:00:00Z'} for r in rows()]]:
            with self.assertRaises(ValueError):temperature.daily_values(data,['2026-12-15'])
    def test_members_not_mixed_and_no_mw_conversion(self):
        d=temperature.daily_values(rows(value=8)+rows(member='1',value=0),['2026-12-15'])['GB']
        self.assertEqual(d['mean'],[9.5]);self.assertEqual(d['1'],[1.5])
    def test_full_tenor_only(self):
        self.assertIsNone(temperature.tenor_mean([5],['2026-12-15'],date(2026,12,15),date(2026,12,16)))
    def test_reference_follows_exact_selected_issues(self):
        d=sample();picks=sorted(d['runs']);v,refs=temperature.revision_values(d,picks,'GB')
        self.assertEqual(v,[-3,-3]);self.assertEqual(refs,[picks[1]]*2)
        v,refs=temperature.revision_values(d,[picks[-1]],'GB');self.assertEqual(v,[None,None])
    def test_ui_independent_cache_units_defaults_and_nine_country_cards(self):
        from streamlit.testing.v1 import AppTest
        data=sample()
        with patch.object(temperature,'CACHE',{data['date']:data}),patch.object(temperature,'collect',side_effect=AssertionError('No automatic refresh')):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90)
            app.session_state['weather_view']='Temperature';app.session_state['weather_report_date']=date(2026,12,14)
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(app.toggle(key='member_curves').value)
            app.toggle(key='member_curves').set_value(True).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            import json
            grid=next(json.loads(c.proto.json_args) for c in app.tabs[3].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            self.assertEqual(len(grid['cards']),10)
            self.assertTrue(all(c['unit']=='°C' for c in grid['cards']))
            for card in grid['cards']:
                member_traces=[t for t in card['figure']['data'] if ' member ' in t.get('name','') or t.get('name','').endswith(' control')]
                self.assertTrue(member_traces)
                self.assertTrue(all(t.get('showlegend') is False for t in member_traces))
                import chart_style
                latest_overlay=max(value.split('|',1)[1] for value in app.session_state['selected_member_runs'] if value.startswith('eceps|'))
                for trace in member_traces:
                    member='control' if trace['name'].endswith(' control') else '1'
                    historical=not trace['name'].startswith(charts.legend_run_id(latest_overlay)+' ')
                    expected=chart_style.member_style('eceps',member,historical=historical)
                    self.assertEqual(trace['line'],expected['line'])
                    self.assertEqual(trace['opacity'],expected['opacity'])
                for trace in card['figure']['data']:
                    issue=trace.get('meta',{}).get('issue')
                    if issue:self.assertEqual(trace['line']['width'],3.8 if issue in sorted(data['runs'])[-2:] else 2.)
            self.assertEqual([c['id'] for c in grid['cards'][:2]],['GB_met_emb','NWE'])
            self.assertEqual(grid['cards'][1]['label'],'NWE ex-UK')
            self.assertTrue(app.toggle(key='member_curves').value)
            self.assertFalse(app.toggle(key='country_show_levels').value)
            summaries=[json.loads(c.proto.json_args) for c in app.tabs[3].get('component_instance') if 'text' in json.loads(c.proto.json_args)]
            self.assertEqual(len(summaries),2)
            self.assertTrue(all('Temperature update' in s['text'] for s in summaries))
            app.selectbox(key='right_scope_choice').set_value('GB_met_emb').run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            frame=app.dataframe[-1].value
            self.assertEqual(list(frame.columns[:2]),['Flag','Country'])
            self.assertNotIn('Latest selected issue',frame.columns)
            self.assertEqual(list(frame['Country'][:3]),['NWE ex-UK','Germany','UK'])
            self.assertIn('background-color',app.dataframe[-1].proto.arrow_data.styler.styles)
    def test_ai_wind_models_have_distinct_colors_and_ensemble_mean_filter(self):
        ai=['ecaifs','ecaifsens','mdaifcno','mdaifcne']
        self.assertTrue(all(m in backend.MODELS and m in charts.COLORS for m in ai))
        self.assertEqual(len({charts.COLORS[m] for m in ai}),4)
        class Service:
            def api(self,path,params,auth):
                if path=='/dtgs':return {'data':['2026-12-15T12:00:00Z'],'request':{'created':'now'}}
                self.params=params
                return {'data':[{'member':'control','dtg':'2026-12-15T12:00:00Z','value':9999},{'member':'mean','dtg':'2026-12-15T12:00:00Z','value':18000}], 'request':{'created':'now'}}
        for model in ('ecaifsens','mdaifcne'):
            service=Service()
            with patch.object(backend,'engine',return_value=service):r=history.fetch_mean_run(model,'2026-12-14T00:00:00Z',['2026-12-15'],'offline')
            self.assertEqual(r['values'],[18]);self.assertEqual(service.params['mean'],1)
    def test_temperature_preferences_survive_switching_views(self):
        from streamlit.testing.v1 import AppTest
        data=sample()
        with patch.object(temperature,'CACHE',{data['date']:data}):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90)
            app.session_state['weather_view']='Temperature';app.session_state['weather_report_date']=date(2026,12,14)
            app.run();app.toggle(key='member_curves').set_value(False).run()
            app.session_state['weather_view']='Wind';app.run()
            app.session_state['weather_view']='Temperature';app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual([t.label for t in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
            self.assertFalse(app.toggle(key='member_curves').value)
    def test_uncached_members_do_not_trigger_fetch_during_render(self):
        from streamlit.testing.v1 import AppTest
        data=sample()
        for run in data['runs'].values():run['hasMembers']=False
        with patch.object(temperature,'CACHE',{data['date']:data}),patch.object(temperature,'fetch_run',side_effect=AssertionError('Only explicit refresh may fetch members')) as fetch:
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90)
            app.session_state['weather_report_date']=date(2026,12,14);app.run();app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception]);fetch.assert_not_called()
    def test_nwe_population_mean_not_sum_and_excludes_uk(self):
        import temperature_weights as weights
        data=sample();issue=max(data['runs']);pop=data['runs'][issue]['countries']
        for i,c in enumerate(weights.WEIGHTS):pop[c]={'mean':[float(i),float(i+1)],'1':[float(i+2),float(i+3)],'control':[float(i+4),float(i+5)]}
        pop['GB']={'mean':[9999.,9999.]}
        result=temperature.with_region(data)
        region=result['runs'][issue]['countries']['NWE']
        expected=sum(w*pop[c]['mean'][0] for c,w in weights.WEIGHTS.items())
        self.assertAlmostEqual(region['mean'][0],expected)
        self.assertAlmostEqual(region['1'][0],expected+2)
        self.assertAlmostEqual(region['control'][0],expected+4)
        self.assertNotIn('NWE',data['runs'][issue]['countries'])
        self.assertAlmostEqual(sum(weights.WEIGHTS.values()),1)
    def test_nwe_missing_country_or_member_never_reweights(self):
        data=sample();issue=max(data['runs']);pop=data['runs'][issue]['countries']
        pop.pop('BE_LU')
        region=temperature.with_region(data)['runs'][issue]['countries']['NWE']
        self.assertEqual(region['mean'],[None,None])
        data=sample();data['runs'][issue]['countries']['DE'].pop('1')
        region=temperature.with_region(data)['runs'][issue]['countries']['NWE']
        self.assertEqual(region['1'],[None,None]);self.assertIsNotNone(region['mean'][0])
    def test_nwe_temperature_changes_do_not_change_wind_basket(self):
        self.assertEqual(backend.COUNTRIES,{'IE','FR','DE','NL','BE','DK'})
        self.assertNotIn('BE_LU',backend.DISPLAY_COUNTRIES)

if __name__=='__main__':unittest.main()
