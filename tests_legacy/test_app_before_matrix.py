"""Archived pre-matrix UI tests; active coverage is in tests/test_app.py."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend
import history
import country_view


class StreamlitSmokeTests(unittest.TestCase):
    def test_gfs_ens_members_work_with_ec_model_disabled(self):
        from streamlit.testing.v1 import AppTest
        import json
        data=backend.load_snapshot(backend.snapshots()[0]);issue=data['date']+'T00:00:00Z'
        if not history.member_run(data,issue,'gfsens'):self.skipTest('Load GFS ensemble members first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        app.toggle(key='model_eceps').set_value(False).run()
        app.toggle(key='model_gfsens').set_value(True).run()
        app.toggle(key='members_gfsens').set_value(True).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(app.multiselect(key='selected_gfs_members').options)
        app.multiselect(key='selected_gfs_members').set_value(['1','control']).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        fig=json.loads(app.get('plotly_chart')[0].proto.spec)
        names=[t.get('name','') for t in fig['data']]
        self.assertTrue(any(n.startswith('GFS ENS ·') and 'P10–P90' in n for n in names))
        self.assertTrue(any(n.startswith('GFS ENS ·') and 'control (unperturbed)' in n for n in names))
        self.assertFalse(any(n.startswith('EC ENS ·') for n in names))

    def test_12z_and_18z_history_selection(self):
        from streamlit.testing.v1 import AppTest
        paths=backend.snapshots()
        if not paths or not backend.load_snapshot(paths[0]).get('runHistory'):
            self.skipTest('Load history first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        dates=backend.load_snapshot(paths[0])['runHistory']['issueDates']
        app.toggle(key='selected_run_'+dates[-1]+'T00:00:00Z').set_value(False).run()
        for cycle in ('12','18'):
            issue=dates[-2]+'T'+cycle+':00:00Z'
            app.toggle(key='selected_run_'+issue).set_value(True).run()
            app.toggle(key='selected_run_'+dates[-2]+'T12:00:00Z').set_value(True).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(app.session_state['headline_run'],issue)
        self.assertNotIn('Overview',[t.label for t in app.tabs])
        self.assertEqual(app.tabs[0].label,'Comparison')
        self.assertFalse(any(t.label=='Bar values' for t in app.toggle))

    def test_app_renders_saved_wind_without_network_or_secrets(self):
        from streamlit.testing.v1 import AppTest
        if not backend.snapshots():
            self.skipTest("Create a local wind-only snapshot first")
        with patch.object(backend, "collect_live", side_effect=AssertionError("Unexpected network call")):
            app = AppTest.from_file(str(backend.APP_DIR / "app.py"), default_timeout=90).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(len(app.tabs), 5)
            self.assertTrue(app.dataframe)
            for model in backend.MODELS:
                self.assertTrue(app.toggle(key='model_'+model).value)
                self.assertEqual(len([t for t in app.toggle if t.label==backend.MODELS[model]]),1)
            self.assertFalse(app.exception, [e.message for e in app.exception])

    def test_refresh_button_selects_new_snapshot_without_widget_state_error(self):
        from streamlit.testing.v1 import AppTest
        paths = backend.snapshots()
        if not paths:
            self.skipTest("Create a local wind-only snapshot first")
        with patch.object(backend, "collect_live", return_value=paths[0]) as refresh, patch.object(history,"collect",return_value=paths[0]),patch.object(country_view,'collect',return_value=paths[0]):
            app = AppTest.from_file(str(backend.APP_DIR / "app.py"), default_timeout=90).run()
            app.button(key="refresh_wind").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertFalse(app.error, [e.value for e in app.error])
            refresh.assert_called_once()
            import selection
            anchor,reference=selection.default_runs(backend.load_snapshot(paths[0]))
            self.assertEqual(app.session_state['headline_run'],anchor)
            self.assertTrue(app.toggle(key='selected_run_'+reference).value)

    def test_paired_models_and_real_member_controls(self):
        from streamlit.testing.v1 import AppTest
        if not backend.snapshots():
            self.skipTest("Create a local wind-only snapshot first")
        with patch.object(backend, "collect_live", side_effect=AssertionError("Unexpected refresh")), \
             patch.object(history, "collect_members", side_effect=AssertionError("Unexpected member fetch")):
            app = AppTest.from_file(str(backend.APP_DIR / "app.py"), default_timeout=90).run()
            app.toggle(key="model_magma").set_value(True).run()
            app.toggle(key="model_gfsop").set_value(True).run()
            app.toggle(key="members_gfsens").set_value(True).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            if app.multiselect(key='selected_gfs_members').options:
                app.multiselect(key="selected_gfs_members").set_value(["1", "2"]).run()
                self.assertFalse(app.exception, [e.message for e in app.exception])

    def test_member_toggles_above_runs_and_autoload_without_button(self):
        from streamlit.testing.v1 import AppTest
        import member_loading
        if not backend.snapshots():self.skipTest('Load wind first')
        path=backend.snapshots()[0]
        with patch.object(member_loading,'needs_members',return_value=True),patch.object(member_loading,'ensure',return_value=(path,[])) as ensure:
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
            app.toggle(key='members_eceps').set_value(True).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(ensure.called)
            self.assertIn('eceps',ensure.call_args.args[2])
            labels=[t.label for t in app.toggle]
            first_run=next(i for i,label in enumerate(labels) if label.startswith('2026-'))
            self.assertLess(labels.index('EC ENS members'),first_run)
            self.assertLess(labels.index('GFS ENS members'),first_run)
            self.assertFalse(any('Load members' in b.label for b in app.button))

    def test_reference_comparison_controls_and_permanent_calendar(self):
        from streamlit.testing.v1 import AppTest
        if not backend.snapshots():self.skipTest('Load wind first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        labels=[t.label for t in app.toggle]
        self.assertNotIn('Darker weekends',labels)
        self.assertNotIn('Product background labels',labels)
        self.assertFalse(any(x.label=='Issue dates' for x in app.multiselect))
        self.assertIn('2026-12-07_6z',labels)
        self.assertFalse(any('UK higher /' in x.value for x in app.warning))
        app.toggle(key='model_eceps').set_value(False).run()
        app.toggle(key='model_gfsop').set_value(True).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])

    def test_selected_previous_zero_keeps_week1_weekend1_and_no_hidden_runs(self):
        from streamlit.testing.v1 import AppTest
        data=backend.load_snapshot(backend.snapshots()[0])
        if data['date']!='2026-12-08':self.skipTest('8 Dec live regression snapshot required')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        text='\n'.join(x.value for x in app.markdown)
        from bs4 import BeautifulSoup
        plain=BeautifulSoup(text,'html.parser').get_text()
        self.assertIn('Wk+1, 14–20 Dec: 16.0 GW, up by 0.1 GW (vs Mon 7 Dec 0z)',plain)
        self.assertIn('WE+1, 19–20 Dec: 16.3 GW, down by 0.5 GW (vs Mon 7 Dec 0z)',plain)
        self.assertIn('<strong>Wk+2 covered</strong>',text)
        self.assertTrue(app.toggle(key='selected_run_2026-12-07T06:00:00Z').value)
        self.assertNotIn('Runs used',text)
        self.assertEqual(app.session_state['headline_run'],'2026-12-08T00:00:00Z')
        self.assertTrue(app.toggle(key='selected_run_2026-12-07T00:00:00Z').value)
        self.assertFalse(app.toggle(key='selected_run_2026-12-05T00:00:00Z').value)
        self.assertEqual(len([t for t in app.toggle if t.label=='2026-12-07_6z']),1)
        import json
        rendered=app.get('plotly_chart')
        self.assertEqual(len(rendered),15)
        specs=[json.loads(x.proto.spec) for x in rendered]
        self.assertTrue(all(t['type']=='scatter' for t in specs[0]['data']))
        self.assertTrue(all(t['type']=='bar' for t in specs[1]['data']))
        self.assertEqual(len(specs[1]['data']),len(backend.MODELS))
        self.assertTrue(all(any(v is not None for v in t['y']) for t in specs[1]['data']))
        # Latest-selected daily plan must be reflected in the actual bar/summary.
        bal_index=list(specs[1]['data'][0]['x']).index('Bal-Wk')
        self.assertAlmostEqual(specs[1]['data'][0]['y'][bal_index],.54601,places=5)
        self.assertIn('up by 0.5 GW',plain)
        self.assertTrue(all(t['type']=='bar' for t in specs[2]['data']))
        for spec in specs:
            self.assertFalse(any('2026-12-05' in t.get('name','') for t in spec['data']))
        summaries=[BeautifulSoup(x.value,'html.parser') for x in app.markdown if 'class="compact-summary"' in x.value]
        self.assertEqual(len(summaries),2)
        import history_charts
        expected=next(row['text'] for row in history_charts.summary_lines(data,'NWE',
            '2026-12-08T00:00:00Z','2026-12-07T00:00:00Z') if row['tenor']=='Wk+1')
        self.assertTrue(any(expected in s.get_text() for s in summaries))
        for s in summaries:
            self.assertEqual(len(s.select('.summary-line')),5)
            self.assertTrue(s.select('.summary-line strong'))

    def test_latest_selected_and_reference_changes_update_ui(self):
        from streamlit.testing.v1 import AppTest
        data=backend.load_snapshot(backend.snapshots()[0])
        if data['date']!='2026-12-08':self.skipTest('8 Dec live regression snapshot required')
        import json
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        app.toggle(key='selected_run_2026-12-07T06:00:00Z').set_value(False).run()
        specs=[json.loads(x.proto.spec) for x in app.get('plotly_chart')]
        index=list(specs[1]['data'][0]['x']).index('Bal-Wk')
        import history_charts
        product=next(p for p in history_charts.custom_products(data,'2026-12-08T00:00:00Z','2026-12-07T00:00:00Z') if p['name']=='Bal-Wk')
        expected=history_charts.product_values(data,'2026-12-08T00:00:00Z','eceps','UK',product)-history_charts.product_values(data,'2026-12-07T00:00:00Z','eceps','UK',product)
        self.assertAlmostEqual(specs[1]['data'][0]['y'][index],expected,places=5)
        app.toggle(key='selected_run_2026-12-07T06:00:00Z').set_value(True).run()
        app.toggle(key='selected_run_2026-12-08T00:00:00Z').set_value(False).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state['headline_run'],'2026-12-07T06:00:00Z')
        self.assertFalse(any(s.key=='headline_run' for s in app.selectbox))

    def test_selected_six_keeps_long_tenors_as_explicit_zero_vs_yesterday_zero(self):
        from streamlit.testing.v1 import AppTest
        data=backend.load_snapshot(backend.snapshots()[0]);six=data['date']+'T06:00:00Z'
        if six not in history.usable_runs(data):self.skipTest('6z run not loaded')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        app.toggle(key='selected_run_'+six).set_value(True).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state['headline_run'],six)
        from selection import six_support_ids
        for issue in six_support_ids(six):
            if issue in history.usable_runs(data):self.assertTrue(app.toggle(key='selected_run_'+issue).value)
        from bs4 import BeautifulSoup
        text=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser').get_text()
        self.assertIn('Wk+1',text)
        self.assertIn('earlier 0z vs yesterday 0z; not a 6z update',text)

    def test_country_selector_and_nine_country_grid(self):
        from streamlit.testing.v1 import AppTest
        import json
        if not backend.snapshots():self.skipTest('Load wind first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        self.assertIn('Countries',[t.label for t in app.tabs])
        self.assertEqual(len(app.selectbox(key='country_choice').options),9)
        app.selectbox(key='country_choice').set_value('ES').run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        rendered=app.get('plotly_chart')
        self.assertEqual(len(rendered),15)
        specs=[json.loads(c.proto.spec) for c in rendered]
        self.assertTrue(all(t['type']=='scatter' for spec in specs[6:] for t in spec['data']))
        self.assertTrue(all(spec['layout']['showlegend'] is True for spec in specs[6:]))
        self.assertFalse(any('class="common-country-legend"' in m.value for m in app.markdown))
        data=country_view.enrich(backend.load_snapshot(backend.snapshots()[0]))
        anchor=app.session_state['headline_run']
        expected=data['runHistory']['runs'][anchor]['models']['eceps']['scopes']['ES']
        trace=next(t for t in specs[0]['data'] if t['name']=='EC ENS · 08_0z')
        self.assertEqual(trace['y'],expected)
        self.assertEqual(set(data['regions']['nwe']['countryBasket']),backend.COUNTRIES)

    def test_right_region_country_selector_and_flags(self):
        from streamlit.testing.v1 import AppTest
        from bs4 import BeautifulSoup
        import json
        if not backend.snapshots():self.skipTest('Load wind first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        self.assertEqual(app.selectbox(key='right_scope_choice').value,'NWE')
        self.assertEqual(len(app.selectbox(key='right_scope_choice').options),10)
        page=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser')
        self.assertEqual(len(page.select('.basket-flags img')),6)
        app.selectbox(key='right_scope_choice').set_value('IT').run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        page=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser')
        self.assertFalse(page.select('.basket-flags img'))
        data=country_view.enrich(backend.load_snapshot(backend.snapshots()[0]))
        issue=app.session_state['headline_run']
        specs=[json.loads(c.proto.spec) for c in app.get('plotly_chart')]
        right=next(t for t in specs[3]['data'] if t['name']=='EC ENS · '+issue[8:10]+'_'+str(int(issue[11:13]))+'z')
        self.assertEqual(right['y'],data['runHistory']['runs'][issue]['models']['eceps']['scopes']['IT'])
        # Both selectors may show the same country, without duplicate chart keys.
        app.selectbox(key='country_choice').set_value('IT').run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        app.selectbox(key='right_scope_choice').set_value('NWE').run()
        page=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser')
        self.assertEqual(len(page.select('.basket-flags img')),6)

    def test_one_model_toggle_removes_every_run_in_every_chart(self):
        from streamlit.testing.v1 import AppTest
        import json
        if not backend.snapshots():self.skipTest('Load wind first')
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=90).run()
        for model in backend.MODELS:
            app.toggle(key='model_'+model).set_value(False).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            for chart in app.get('plotly_chart'):
                spec=json.loads(chart.proto.spec)
                self.assertFalse(any(t.get('name','').startswith(backend.MODELS[model]+' ·') for t in spec['data']))
            app.toggle(key='model_'+model).set_value(True).run()


if __name__ == "__main__":
    unittest.main()
