import unittest
import chart_style
from copy import deepcopy
from datetime import date
from unittest.mock import patch
import json
import backend,country_view,history_charts,renewables,temperature
from test_ensemble_risk import member_fixture
from test_weather_controls import matching_temperature

class SharedChartStyleTests(unittest.TestCase):
    def test_latest_and_historical_means_match_wind_widths_and_opacity(self):
        self.assertEqual(chart_style.mean_style(True,3,4),{'width':3.8,'opacity':1})
        self.assertEqual(chart_style.mean_style(False,0,4),{'width':2.0,'opacity':.35})
    def test_ec_members_and_control_match_wind_exactly(self):
        self.assertEqual(chart_style.member_style('eceps','1'),{'line':{'color':'#60a5fa','width':.8},'opacity':.25})
        self.assertEqual(chart_style.member_style('eceps','control'),{'line':{'color':'#94a3b8','width':1.5},'opacity':.65})
        self.assertEqual(chart_style.member_style('gfsens','1')['line']['color'],'#60a5fa')
    def test_band_edges_and_opacity_match_wind_for_each_range(self):
        for pair,opacity in [((5,95),.035),((10,90),.07),((25,75),.12)]:
            style=chart_style.band_style('eceps',*pair)
            self.assertEqual(style['line'],{'width':.8,'color':'rgba(37,99,235,.25)'})
            self.assertEqual(style['fillcolor'],f'rgba(37,99,235,{opacity})')
        self.assertEqual(chart_style.median_line('#2563eb'),{'color':'#2563eb','width':1.8,'dash':'dot'})
    def test_past_members_bands_and_median_are_orange_without_changing_geometry(self):
        for model in ('eceps','gfsens'):
            for member in ('1','control'):
                original=chart_style.member_style(model,member)
                older=chart_style.member_style(model,member,historical=True)
                self.assertEqual(older['line']['color'],'#f59e0b' if member=='control' else '#fb923c')
                self.assertEqual(older['line']['width'],original['line']['width'])
                self.assertEqual(older['opacity'],original['opacity'])
            for lo,hi in ((5,95),(10,90),(25,75)):
                self.assertIn('249,115,22',chart_style.band_style(model,lo,hi,historical=True)['fillcolor'])
            self.assertEqual(chart_style.median_line('#9333ea',historical=True),{'color':'#f97316','width':1.8,'dash':'dot'})
    def test_generation_overlays_old_and_same_day_earlier_runs_orange_all_fuels(self):
        wind=member_fixture();solar=deepcopy(wind);solar['metric']='solar'
        combined=renewables.build(wind,solar)
        for source in (wind,solar,combined):
            data=country_view.enrich(source);before=deepcopy(data)
            runs=data['runHistory']['runs'];latest=max(runs);earlier=min(runs)
            self.assertEqual(latest[:10],max(i for i in runs if i<latest)[:10])
            configs={i:{'members':['1','control'],'spread':True,'bands':[(10,90)],'median':True} for i in runs}
            fig=history_charts.daily_chart(data,'GB_met_emb',['eceps'],runs,latest,
                ensemble_options={'eceps':{'runs':configs}},selection_map={i:{'eceps'} for i in runs})['figure']
            for issue in (earlier,max(i for i in runs if i<latest),latest):
                label=history_charts.charts.legend_run_id(issue)
                old=issue<latest
                member=next(t for t in fig['data'] if label+' member 1' in t['name'])
                median=next(t for t in fig['data'] if label+' P50 median' in t['name'])
                band=next(t for t in fig['data'] if label+' P10–P90' in t['name'])
                self.assertEqual(member['line']['color'],'#fb923c' if old else '#60a5fa')
                self.assertEqual(median['line']['color'],'#f97316' if old else '#2563eb')
                self.assertIn('249,115,22' if old else '37,99,235',band['fillcolor'])
                self.assertEqual(list(member['y']),data['ensembleMembers']['historyRuns'][issue]['countryMembers']['GB_met_emb']['1'])
            self.assertEqual(data,before)
    def test_newest_is_per_model_and_member_selection_not_newer_mean(self):
        data=country_view.enrich(member_fixture());runs=data['runHistory']['runs'];latest=max(runs);older=max(i for i in runs if i<latest)
        config={'members':['1'],'spread':True,'bands':[(10,90)],'median':True}
        def chart(selection,issue):
            return history_charts.daily_chart(data,'GB_met_emb',['eceps','gfsens'],runs,latest,
                ensemble_options={'eceps':{'runs':{issue:config}}},selection_map=selection)['figure']
        # A newer selected GFS mean must not turn the latest selected EC orange.
        fig=chart({older:{'eceps'},latest:{'gfsens'}},older)
        member=next(t for t in fig['data'] if ' member 1' in t['name'])
        self.assertEqual(member['line']['color'],'#60a5fa')
        # A newer selected mean alone must NOT recolour the latest selected
        # member distribution; Advanced member picks define the colour anchor.
        fig=chart({older:{'eceps'},latest:{'eceps'}},older)
        member=next(t for t in fig['data'] if ' member 1' in t['name'])
        self.assertEqual(member['line']['color'],'#60a5fa')
    def test_temperature_and_overview_use_same_past_run_colours_without_fetch(self):
        from streamlit.testing.v1 import AppTest
        from collections import OrderedDict
        wind=member_fixture();temp=matching_temperature(wind)
        for name,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
        issues=sorted(temp['runs']);latest=issues[-1];past=issues[0]
        with patch.object(temperature,'CACHE',{temp['date']:temp}),patch.object(temperature,'collect',side_effect=AssertionError('No automatic downloads')):
            backend.save_snapshot(wind)
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            app.session_state['selected_model_runs']=['eceps|'+i for i in issues]
            app.session_state['selected_member_runs']=['eceps|'+i for i in issues]
            app.session_state['member_curves']=True;app.session_state['member_band']=True;app.session_state['member_median']=True
            app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            both_cards=next(json.loads(c.proto.json_args)['cards'] for c in app.tabs[3].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            both_overview=next(json.loads(c.proto.json_args)['cards'] for c in app.tabs[0].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            app.session_state['selected_member_runs']=['eceps|'+past];app.run()
            single_cards=next(json.loads(c.proto.json_args)['cards'] for c in app.tabs[3].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            single_median=next(t for t in single_cards[0]['figure']['data'] if t.get('name')==history_charts.charts.legend_run_id(past)+' P50')
            self.assertEqual(single_median['line']['color'],'#2563eb')
        self.assertFalse(app.exception,[e.message for e in app.exception])
        cards=both_cards
        traces=cards[0]['figure']['data']
        for issue in (past,latest):
            label=history_charts.charts.legend_run_id(issue);old=issue<latest
            member=next(t for t in traces if label+' member 1'==t.get('name'))
            median=next(t for t in traces if label+' P50'==t.get('name'))
            band=next(t for t in traces if label+' P10–P90'==t.get('name'))
            self.assertEqual(member['line']['color'],'#fb923c' if old else '#60a5fa')
            self.assertEqual(median['line']['color'],'#f97316' if old else '#2563eb')
            self.assertIn('249,115,22' if old else '37,99,235',band['fillcolor'])
        overview=both_overview
        self.assertEqual(overview[0]['figure'],cards[0]['figure'])

if __name__=='__main__':unittest.main()
