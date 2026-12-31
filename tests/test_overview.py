from collections import OrderedDict
from copy import deepcopy
from datetime import date
from unittest.mock import patch
import json,unittest
import backend,overview_view,temperature,weather_refresh,bmrs
from cache_fixture import cached_fixture
from test_weather_controls import matching_temperature

class OverviewTests(unittest.TestCase):
    def setUp(self):
        for name,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
    def test_order_is_three_weather_rows_uk_then_nwe_and_unique_ids(self):
        cards=overview_view.cards(date(2026,12,15),{})
        self.assertEqual([(c['weather'],c['scope']) for c in cards],[(weather,scope) for weather in ('temperature','wind','solar') for scope in ('GB_met_emb','NWE')])
        self.assertEqual(len({c['id'] for c in cards}),6)
        self.assertEqual([c['unit'] for c in cards],['°C','°C','GW','GW','GW','GW'])
    def test_summary_titles_include_uk_and_eu_flags(self):
        import country_view
        for scope in ('GB_met_emb','NWE'):
            title=overview_view.scope_title(scope)
            self.assertIn('summary-scope-title',title)
            self.assertIn(country_view.label(scope),title)
            self.assertIn(country_view.flag_source(scope),title)
    def test_figures_are_exact_source_copies_and_source_not_mutated(self):
        views={m:{'cards':[{'id':s,'label':s,'metric':m,'figure':{'data':[{'y':[1.,None,2.]}],'layout':{}},'notes':[],'flag':'flag'} for s in ('GB_met_emb','NWE')]} for m in ('wind','solar','temperature')}
        before=deepcopy(views);cards=overview_view.cards(date(2026,12,15),views)
        self.assertEqual(cards[0]['figure'],views['temperature']['cards'][0]['figure'])
        cards[0]['figure']['data'][0]['y'][0]=99
        self.assertEqual(views,before)
    def test_partial_inputs_keep_layout_and_missing_weather_is_not_zero(self):
        cards=overview_view.cards(date(2026,12,15),{})
        self.assertTrue(all(not c['figure']['data'] for c in cards))
    def test_active_views_do_not_import_or_call_bmrs(self):
        import comparison_app
        for module in (overview_view,comparison_app):
            source=__import__('inspect').getsource(module)
            self.assertNotIn('import bmrs',source)
            self.assertNotIn('bmrs.',source)
    def test_selected_countries_and_duplicate_choices_preserve_two_columns(self):
        for scopes in (('FR','DE'),('BE','NWE'),('FR','FR')):
            cards=overview_view.cards(date(2026,12,15),{},scopes)
            self.assertEqual([c['scope'] for c in cards],list(scopes)*3)
            self.assertEqual(len({c['id'] for c in cards}),6)
    def test_app_overview_reuses_country_figures_and_summaries_no_collectors(self):
        from streamlit.testing.v1 import AppTest
        wind=cached_fixture();solar=deepcopy(wind);solar['metric']='solar';temp=matching_temperature(wind)
        with patch.object(temperature,'CACHE',{temp['date']:temp}),patch.object(weather_refresh,'collect',side_effect=AssertionError('No MetDesk download')),patch.object(bmrs,'fetch',side_effect=AssertionError('No BMRS download')),patch.object(bmrs,'make_card',side_effect=AssertionError('No BMRS chart')),patch.object(bmrs,'retrieved_at',side_effect=AssertionError('No BMRS timestamp')):
            backend.save_snapshot(wind);backend.save_snapshot(solar)
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.sidebar.selectbox(key='country_choice').set_value('FR')
            app.sidebar.selectbox(key='right_scope_choice').set_value('DE');app.run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            selected_specs=[json.loads(c.proto.json_args) for c in app.tabs[0].get('component_instance')]
            selected_grid=next(s for s in selected_specs if 'cards' in s)
            self.assertEqual([c['scope'] for c in selected_grid['cards']],['FR','DE']*3)
            self.assertFalse(any(b.key=='overview-load-bmrs' for b in app.button))
            self.assertFalse(any(c.value.startswith('Last loaded ·') for c in app.tabs[0].caption))
            for overview_index,tab_index in ((0,3),(2,1),(4,2)):
                source=next(json.loads(c.proto.json_args) for c in app.tabs[tab_index].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
                by_id={c['id']:c for c in source['cards']}
                for offset,scope in enumerate(('FR','DE')):
                    self.assertEqual(selected_grid['cards'][overview_index+offset]['figure'],by_id[scope]['figure'])
            selected_summaries=[s for s in selected_specs if 'text' in s]
            self.assertEqual(len(selected_summaries),6)
            app.sidebar.selectbox(key='country_choice').set_value('GB_met_emb')
            app.sidebar.selectbox(key='right_scope_choice').set_value('NWE');app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(any(c.value.startswith('Last loaded ·') for c in app.tabs[0].caption))
        self.assertFalse(any(b.key=='overview-load-bmrs' for b in app.button))
        self.assertEqual([t.label for t in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
        specs=[json.loads(c.proto.json_args) for c in app.tabs[0].get('component_instance')]
        grid=next(s for s in specs if 'cards' in s)
        self.assertEqual(grid['columns'],2);self.assertEqual(grid['chart_scale'],overview_view.CHART_SCALE)
        self.assertGreater(overview_view.CHART_SCALE,1);self.assertEqual(len(grid['cards']),6)
        self.assertTrue(all(c['metric']!='bmrs' for c in grid['cards']))
        for overview_index,tab_index in ((0,3),(2,1),(4,2)):
            source=next(json.loads(c.proto.json_args) for c in app.tabs[tab_index].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            for offset in (0,1):self.assertEqual(grid['cards'][overview_index+offset]['figure'],source['cards'][offset]['figure'])
        summaries=[s for s in specs if 'text' in s]
        self.assertEqual(len(summaries),6)
        self.assertTrue(all('Temperature update' in s['text'] for s in summaries[:2]))
        self.assertTrue(all('Wind update' in s['text'] for s in summaries[2:4]))
        self.assertTrue(all('Solar update' in s['text'] for s in summaries[4:]))
    def test_shared_frontend_supports_two_columns_without_changing_normal_grid(self):
        source=(backend.APP_DIR/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        self.assertIn('columns=args.columns===2?2:3',source)
        self.assertIn('Math.ceil(entries.length/columns)',source)
        self.assertIn('compactScale=Number(args.chart_scale)>0?Number(args.chart_scale):1',source)
        self.assertIn('*compactScale',source)
        self.assertIn('compactSize?.scale!==compactScale',source)
        self.assertFalse((backend.APP_DIR/'tightness.py').exists());self.assertFalse((backend.APP_DIR/'tightness_view.py').exists())

if __name__=='__main__':unittest.main()
