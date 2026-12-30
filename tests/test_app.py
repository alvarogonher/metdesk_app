from pathlib import Path
from datetime import date
from collections import OrderedDict
import json
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import member_loading
import startup_refresh
import temperature
import weather_refresh
from cache_fixture import cached_fixture

def start():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
    if backend.snapshots():app.session_state['weather_report_date']=date.fromisoformat(backend.load_snapshot(backend.snapshots()[0])['date'])
    return app.run()

def grid_args(app):
    return next(json.loads(c.proto.json_args) for c in app.tabs[1].get('component_instance') if 'cards' in json.loads(c.proto.json_args))

class CountriesAppTests(unittest.TestCase):
    def setUp(self):
        for name,value in [('_snapshots',OrderedDict()),('_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
        backend.save_snapshot(cached_fixture())
        p=patch.object(member_loading,'ensure',side_effect=lambda path,*args:(path,[]));p.start();self.addCleanup(p.stop)
        p=patch.object(temperature,'collect',return_value={});p.start();self.addCleanup(p.stop)
        p=patch.object(weather_refresh,'solar_task',return_value=(Path('solar.memory'),[]));p.start();self.addCleanup(p.stop)
    def test_only_countries_tab_and_no_removed_comparison_charts(self):
        app=start()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([t.label for t in app.tabs],['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
        self.assertEqual(len(app.get('plotly_chart')),0)
        self.assertEqual(len(app.tabs[1].dataframe),1)
        self.assertFalse(any('Run timing & sources' in h.value for h in app.subheader))
        captions={c.value for c in app.caption}
        for removed in (
            'EC ENS only loads EC means and members across all weather feeds and listed dates. All models loads the full model set. Display selections never trigger downloads. Member resume follows your last refresh scope (EC ENS by default).',
            'These settings apply to every tab. Temperatures support EC ENS only.',
            'Mean-run emphasis follows recency per model: latest selected run thick/solid, previous thick/dotted, older runs thinner/dotted. Native forecast gaps and horizons stay unchanged.',
            'Refresh loads all available listed model runs and ensemble members, independently of display selections. Advanced selects which exact model/runs to display; deterministic models have no member ensemble.',
            'Compare distributions by selecting both member runs in Advanced: the most recent selected member run per model is blue; earlier member runs use orange members, percentile bands and P50 medians. Selecting a newer mean alone does not recolour them. Mean-run line colours are unchanged.',
            'Members shows every member of every run selected in Advanced. Bands and P50 remain independent. Most recent selected member run per model is blue; earlier selected runs are orange.'):
            self.assertNotIn(removed,captions)
        self.assertEqual([h.value for h in app.sidebar.subheader],['Models × forecast runs','Advanced × forecast runs'])
    def test_country_and_region_selectors_sit_below_last_retrieved(self):
        app=start()
        items=list(app.sidebar.children.values())
        status=next(item for item in items if any('Last retrieved' in m.value for m in getattr(item,'markdown',())))
        self.assertEqual([s.key for s in status.selectbox],['country_choice','right_scope_choice'])
        self.assertIn('Last retrieved',status.markdown[0].value)
        controls=next(item for item in items if getattr(item,'label','').startswith('Weather controls'))
        self.assertFalse(any(s.key in ('country_choice','right_scope_choice') for s in controls.selectbox))
        self.assertLess(items.index(status),items.index(controls))
    def test_shared_summaries_and_ten_country_cards_remain(self):
        app=start();specs=[json.loads(c.proto.json_args) for c in app.tabs[1].get('component_instance')]
        self.assertEqual(len([s for s in specs if 'html' in s and 'text' in s]),2)
        grid=grid_args(app)
        self.assertEqual(len(grid['cards']),10)
        self.assertEqual([c['id'] for c in grid['cards'][:2]],['GB_met_emb','NWE'])
        self.assertEqual(grid['cards'][-1]['id'],'IE')
        self.assertTrue(grid['show_revisions']);self.assertFalse(grid['show_levels'])
        self.assertFalse(app.toggle(key='member_curves').value)
        self.assertTrue(app.toggle(key='member_band').value)
        self.assertFalse(app.toggle(key='member_median').value)
    def test_visibility_toggles_preserve_data_and_selected_runs(self):
        app=start();before=app.tabs[1].dataframe[0].value.copy();selected=list(app.session_state['selected_model_runs'])
        for revisions,levels in [(False,False),(False,True),(True,True),(True,False)]:
            app.toggle(key='country_show_revisions').set_value(revisions)
            app.toggle(key='country_show_levels').set_value(levels).run()
            grid=grid_args(app);self.assertEqual((grid['show_revisions'],grid['show_levels']),(revisions,levels))
            self.assertTrue(before.equals(app.tabs[1].dataframe[0].value))
            self.assertEqual(list(app.session_state['selected_model_runs']),selected)
            self.assertFalse(app.exception)
    def test_selector_changes_do_not_refresh_or_remove_grid(self):
        with patch.object(startup_refresh,'collect',side_effect=AssertionError('No automatic fetch')):
            app=start();app.selectbox(key='country_choice').set_value('ES').run();app.run()
        self.assertFalse(app.exception)
        self.assertEqual(len(grid_args(app)['cards']),10)
        self.assertEqual(set(app.tabs[1].dataframe[0].value['Model']),{'EC ENS'})
    def test_manual_refresh_failure_retains_memory_cache(self):
        with patch.object(startup_refresh,'collect',side_effect=RuntimeError('private upstream details')):
            app=start();app.button(key='refresh_wind').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Wind refresh failed' in e.value for e in app.error))
        self.assertFalse(any('private upstream details' in e.value for e in app.error))
        self.assertEqual(len(grid_args(app)['cards']),10)
    def test_revision_table_flags_order_and_download_remain(self):
        app=start();frame=app.tabs[1].dataframe[0].value
        self.assertEqual(list(frame.columns[:2]),['Flag','Country'])
        self.assertEqual(list(frame['Country'][:3]),['NWE ex-UK','Germany','UK'])
        self.assertEqual(len(frame),10)
        self.assertIn('background-color',app.tabs[1].dataframe[0].proto.arrow_data.styler.styles)
        self.assertTrue(any(b.label=='Download selected country/model revisions CSV' for b in app.get('download_button')))
    def test_report_date_selector_removed_and_cached_date_auto_resolved(self):
        from streamlit.testing.v1 import AppTest
        with patch.object(temperature,'CACHE',{}),patch('local_cache.bootstrap_once'),patch.object(backend,'_solar_snapshots',OrderedDict()),patch.object(backend,'_solar_published',[]):
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(app.date_input),0)
        expanders=[getattr(item,'label','') for item in app.get('expander')]
        self.assertFalse(any('report date' in str(label).lower() for label in expanders))
        self.assertEqual(app.session_state['matrix_report_date'],'2026-12-07')
        self.assertEqual(len(grid_args(app)['cards']),10)

class ReportDateTests(unittest.TestCase):
    def test_report_dates_use_cache_override_and_london_today(self):
        from datetime import datetime,timezone
        from unittest.mock import patch
        import comparison_app
        wind=Path('wind_2026-12-07_20261207T130000000000Z_abc.memory')
        solar=Path('solar_2026-12-08_20261208T130000000000Z_abc.memory')
        now=datetime(2026,12,30,12,0,tzinfo=timezone.utc)
        state={}
        with patch.object(comparison_app.st,'session_state',state),patch.object(comparison_app.temperature,'CACHE',{'2026-12-09T08:00:00Z':{}}):
            with patch.object(comparison_app.backend,'snapshots',side_effect=lambda metric='wind':[wind] if metric=='wind' else [solar]):
                self.assertEqual(comparison_app.report_dates(now=now),(date(2026,12,9),date(2026,12,30)))
            with patch.object(comparison_app.backend,'snapshots',return_value=[wind]),patch.object(comparison_app.temperature,'CACHE',{}):
                self.assertEqual(comparison_app.report_dates(now=now),(date(2026,12,7),date(2026,12,30)))
            state['weather_report_date']=date(2026,12,14)
            self.assertEqual(comparison_app.report_dates(now=now),(date(2026,12,14),date(2026,12,14)))
            state['weather_report_date']='2026-12-13'
            self.assertEqual(comparison_app.report_dates(now=now),(date(2026,12,13),date(2026,12,13)))
            del state['weather_report_date']
            with patch.object(comparison_app.backend,'snapshots',return_value=[]),patch.object(comparison_app.temperature,'CACHE',{}):
                summer=datetime(2026,7,1,23,30,tzinfo=timezone.utc)
                self.assertEqual(comparison_app.report_dates(now=summer),(date(2026,7,2),date(2026,7,2)))

if __name__=='__main__':unittest.main()
