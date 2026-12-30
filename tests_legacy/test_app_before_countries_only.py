"""Archived two-tab UI regressions, superseded by the Countries-only layout."""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import history
import country_view
import run_matrix
import member_loading
import member_matrix
import selected_comparison
import startup_refresh


def start(default_advanced=False):
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
    if not default_advanced:
        # Most interaction regressions explicitly start with overlays off.
        app.session_state['advanced_defaults_version']=1
        app.session_state['advanced_display_version']=3
        app.session_state['member_curves']=False
        app.session_state['member_band']=False
    return app.run()


def set_cells(app,cells):
    """Exercise the same validated event reducer used by the local component."""
    data=backend.load_snapshot(backend.snapshots()[0]);epoch=app.session_state['matrix_epoch']+1
    state={'matrix_epoch':epoch,'matrix_event_id':None}
    assert run_matrix.apply_event(state,data,{'epoch':epoch,'eventId':'test-click-'+str(epoch),'selected':list(cells)})
    app.session_state['matrix_epoch']=epoch
    app.session_state['matrix_event_id']=state['matrix_event_id']
    app.session_state['selected_model_runs']=state['selected_model_runs']
    return app.run()


def figures(app):return [json.loads(c.proto.spec) for c in app.get('plotly_chart')]


def set_member_cells(app,cells,enable=True):
    data=country_view.enrich(backend.load_snapshot(backend.snapshots()[0]))
    sources=run_matrix.selected(data,app.session_state['selected_model_runs'])
    runs={issue:data['runHistory']['runs'][issue] for issue in sources}
    plan=selected_comparison.build(data,runs,{},list(backend.MODELS),[],selected_sources=sources)
    caps=member_matrix.catalog(data,plan)
    epoch=app.session_state['member_matrix_epoch']+1
    state={'member_matrix_epoch':epoch,'member_matrix_event_id':None,'selected_model_members':app.session_state['selected_model_members'],
           'selected_member_runs':app.session_state['selected_member_runs'],
           'selected_model_runs':app.session_state['selected_model_runs']}
    assert member_matrix.apply_event(state,caps,{'epoch':epoch,'eventId':'member-test-'+str(epoch),'selected':list(cells)})
    if enable:state.update(member_curves=True,member_band=True,member_median=True)
    for key,value in state.items():app.session_state[key]=value
    return app.run()


class MatrixAppTests(unittest.TestCase):
    def setUp(self):
        if not backend.snapshots():
            from cache_fixture import cached_fixture
            backend.save_snapshot(cached_fixture())
        self.data=backend.load_snapshot(backend.snapshots()[0])
        # Keep UI tests offline, including default advanced member autoload.
        loader=patch.object(member_loading,'ensure',side_effect=lambda path,*args:(path,[]))
        loader.start();self.addCleanup(loader.stop)

    def test_matrix_app_renders_without_network_or_secrets(self):
        with patch.object(backend,'collect_live',side_effect=AssertionError('Unexpected network')):
            app=start(default_advanced=True)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([t.label for t in app.tabs],['Comparison','Countries'])
        self.assertEqual(len(figures(app)),4)
        self.assertEqual([t.label for t in app.sidebar.toggle],['Percentile bands','P50 median','Members'])
        self.assertTrue(all(not t.disabled for t in app.sidebar.toggle))
        self.assertTrue(app.toggle(key='member_band').value)
        self.assertFalse(app.toggle(key='member_median').value)
        self.assertTrue(app.toggle(key='member_curves').value)
        latest=max(v for v in run_matrix.available(self.data) if v.startswith('eceps|') and v.endswith('T00:00:00Z'))
        self.assertEqual(app.session_state['selected_member_runs'],[latest])
        self.assertEqual(len(app.get('component_instance')),5)
        self.assertFalse(any('P50 median' in t.get('name','') for fig in figures(app) for t in fig['data']))

    def test_refresh_resets_matrix_to_current_defaults(self):
        path=backend.snapshots()[0]
        with patch.object(backend,'collect_live',return_value=path),patch.object(history,'collect',return_value=path),patch.object(country_view,'collect',return_value=path):
            app=start();app.button(key='refresh_wind').click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        expected={};run_matrix.reset(expected,self.data)
        self.assertEqual(app.session_state['selected_model_runs'],expected['selected_model_runs'])

    def test_new_app_session_and_selectors_never_refresh_automatically(self):
        path=backend.snapshots()[0]
        with patch.object(startup_refresh,'collect',return_value=path) as collect:
            app=start()
            app.selectbox(key='country_choice').set_value('ES').run()
            app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(collect.call_count,0)

    def test_manual_refresh_failure_retains_saved_snapshot(self):
        with patch.object(startup_refresh,'collect',side_effect=RuntimeError('sensitive upstream message')) as collect:
            app=start()
            app.button(key='refresh_wind').click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(collect.call_count,1)
        self.assertTrue(any('existing cached forecasts retained' in w.value for w in app.error))
        self.assertFalse(any('sensitive upstream' in w.value for w in app.error))
        self.assertEqual(len(figures(app)),4)

    def test_copyable_summary_and_nine_country_component_share_current_selection(self):
        app=start()
        specs=[json.loads(c.proto.json_args) for c in app.get('component_instance')]
        summaries=[spec for spec in specs if 'html' in spec and 'text' in spec]
        self.assertEqual(len(summaries),2)
        self.assertTrue(all('EC ENS summary: 🌬️ Wind update' in spec['text'] and '<strong>' in spec['html'] for spec in summaries))
        grid=next(spec for spec in specs if 'cards' in spec)
        self.assertEqual(len(grid['cards']),10)
        self.assertEqual([card['id'] for card in grid['cards'][:2]],['GB_met_emb','NWE'])
        self.assertEqual(grid['cards'][-1]['id'],'IE')
        self.assertTrue(all(card['figure']['layout']['showlegend'] is False for card in grid['cards']))
        self.assertTrue(all(card['figure']['layout']['xaxis2']['type']=='category' for card in grid['cards']))
        self.assertTrue(all(card['figure']['layout']['xaxis3']['type']=='category' for card in grid['cards']))
        self.assertTrue(any(t.get('yaxis')=='y2' and t['type']=='bar' for t in grid['cards'][0]['figure']['data']))
        self.assertTrue(any(t.get('yaxis')=='y3' and t['type']=='bar' for t in grid['cards'][0]['figure']['data']))
        self.assertTrue(all(value.startswith('eceps|') for value in app.session_state['selected_model_runs']))

    def test_summaries_share_country_section_and_are_absent_from_comparison(self):
        app=start()
        comparison=[json.loads(c.proto.json_args) for c in app.tabs[0].get('component_instance')]
        countries=[json.loads(c.proto.json_args) for c in app.tabs[1].get('component_instance')]
        self.assertFalse(any('html' in spec and 'text' in spec for spec in comparison))
        self.assertTrue('html' in countries[0] and 'html' in countries[1])
        self.assertIn('cards',countries[2])
        self.assertEqual(len([spec for spec in countries if 'html' in spec and 'text' in spec]),2)
        self.assertEqual(len([spec for spec in countries if 'cards' in spec]),1)
        self.assertTrue(any('EC ENS summaries' in m.value for m in app.tabs[1].markdown))
        app.selectbox(key='country_choice').set_value('ES').run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        summaries=[json.loads(c.proto.json_args) for c in app.tabs[1].get('component_instance') if 'html' in json.loads(c.proto.json_args)]
        self.assertEqual(len(summaries),2)

    def test_models_revisions_is_below_country_charts_and_selected_models_only(self):
        app=start()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        frame=app.tabs[1].dataframe[0].value
        self.assertEqual(list(frame.columns[:2]),['Flag','Country'])
        self.assertTrue(frame['Flag'].str.startswith('data:image/svg+xml;base64,').all())
        self.assertIn('background-color',app.tabs[1].dataframe[0].proto.arrow_data.styler.styles)
        self.assertEqual(len(frame),10)
        self.assertEqual(frame['Country'].nunique(),10)
        self.assertEqual(set(frame['Model']),{'EC ENS'})
        self.assertFalse(any('Not selected' in row for row in frame.values.tolist()))
        self.assertEqual([t.label for t in app.tabs],['Comparison','Countries'])
        self.assertEqual(list(frame['Country'][:3]),['NWE ex-UK','Germany','UK'])

    def test_country_tenor_panel_toggles_are_independent_and_do_not_change_data(self):
        def grid_args(app):
            return next(spec for c in app.tabs[1].get('component_instance') if 'cards' in (spec:=json.loads(c.proto.json_args)))
        with patch.object(startup_refresh,'collect',side_effect=AssertionError('Visibility must not refresh source data')):
            app=start();before=app.tabs[1].dataframe[0].value.copy()
            selected=list(app.session_state['selected_model_runs'])
            spec=grid_args(app)
            self.assertTrue(spec['show_revisions']);self.assertFalse(spec['show_levels'])
            app.toggle(key='country_show_levels').set_value(True).run()
            spec=grid_args(app)
            self.assertTrue(spec['show_revisions']);self.assertTrue(spec['show_levels'])
            app.toggle(key='country_show_revisions').set_value(False).run()
            spec=grid_args(app)
            self.assertFalse(spec['show_revisions']);self.assertTrue(spec['show_levels'])
            app.toggle(key='country_show_levels').set_value(False).run()
            spec=grid_args(app)
            self.assertFalse(spec['show_revisions']);self.assertFalse(spec['show_levels'])
            self.assertTrue(before.equals(app.tabs[1].dataframe[0].value))
            app.toggle(key='country_show_revisions').set_value(True).run()
            spec=grid_args(app)
            self.assertTrue(spec['show_revisions']);self.assertFalse(spec['show_levels'])
            self.assertEqual(list(app.session_state['selected_model_runs']),selected)
            self.assertFalse(app.exception,[e.message for e in app.exception])

    def test_country_revision_table_follows_model_run_selection_changes(self):
        app=start();available=sorted(v for v in run_matrix.available(self.data) if v.startswith('magma|'))
        if not available:self.skipTest('No MAGMA data in saved snapshot')
        cells=[*app.session_state['selected_model_runs'],*available[-2:]]
        app=set_cells(app,cells)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        frame=app.tabs[1].dataframe[0].value
        self.assertEqual(len(frame),20)
        self.assertEqual(set(frame['Model']),{'EC ENS','MAGMA'})
        app=set_cells(app,available[-2:])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        frame=app.tabs[1].dataframe[0].value
        self.assertEqual(len(frame),10)
        self.assertEqual(set(frame['Model']),{'MAGMA'})

    def test_exact_model_run_cells_filter_every_chart(self):
        current=self.data['date']+'T00:00:00Z';prior=self.data['referenceDate']+'T00:00:00Z'
        cells=[run_matrix.cell('gfsens',issue) for issue in (current,prior)]
        app=set_cells(start(),cells)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        for fig in figures(app):
            names=[t.get('name','') for t in fig['data']]
            self.assertFalse(any(n.startswith(('EC ENS ·','MAGMA ·','GFS op ·')) for n in names))
        self.assertTrue(any(t.get('name','').startswith('GFS ENS ·') for t in figures(app)[0]['data']))

    def test_current_zero_and_previous_zero_six_reference_and_long_tenors(self):
        if self.data['date']!='2026-12-08':self.skipTest('8 Dec live regression')
        cells=[run_matrix.cell(model,issue) for model in backend.MODELS for issue in
            (self.data['date']+'T00:00:00Z',self.data['referenceDate']+'T06:00:00Z',self.data['referenceDate']+'T00:00:00Z')]
        app=set_cells(start(),cells);text='\n'.join(json.loads(c.proto.json_args).get('text','') for c in app.get('component_instance'))
        self.assertIn('Wk+1, 14–20 Dec: 16.0 GW, up by 0.1 GW',text)
        self.assertIn('WE+1, 19–20 Dec: 16.3 GW, down by 0.5 GW',text)
        specs=figures(app)
        daily=[t for t in specs[0]['data'] if t.get('yaxis')=='y']
        revisions=[t for t in specs[0]['data'] if t.get('yaxis')=='y2']
        self.assertTrue(all(t['type']=='scatter' for t in daily))
        self.assertEqual(len(revisions),4)
        idx=revisions[0]['x'].index('Bal-Wk')
        self.assertAlmostEqual(revisions[0]['y'][idx],.54601,places=5)
        cells=set(app.session_state['selected_model_runs'])
        cells.remove(run_matrix.cell('eceps','2026-12-07T06:00:00Z'))
        app=set_cells(app,cells)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        ec=next(t for t in figures(app)[0]['data'] if t.get('yaxis')=='y2' and t['name'].startswith('EC ENS ·'))
        self.assertNotAlmostEqual(ec['y'][idx],.54601,places=5)

    def test_models_use_independent_newest_selected_cycles(self):
        zero=self.data['date']+'T00:00:00Z';six=self.data['date']+'T06:00:00Z';prior=self.data['referenceDate']+'T00:00:00Z'
        if six not in history.usable_runs(self.data):self.skipTest('No 6z yet')
        app=set_cells(start(),[run_matrix.cell('eceps',six),run_matrix.cell('eceps',zero),
                               run_matrix.cell('gfsens',zero),run_matrix.cell('gfsens',prior)])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        names=[t['name'] for t in figures(app)[0]['data'] if t.get('yaxis')=='y2']
        # A short 6z may cover no full tenor in the portable fixture. Its
        # independent anchor still must not switch to the GFS 0z anchor.
        sources=run_matrix.selected(self.data,app.session_state['selected_model_runs'])
        runs={issue:self.data['runHistory']['runs'][issue] for issue in sources}
        plan=selected_comparison.build(self.data,runs,{},list(backend.MODELS),[],selected_sources=sources)
        self.assertEqual(plan['modelAnchors']['eceps'],six)
        self.assertEqual(plan['modelAnchors']['gfsens'],zero)
        self.assertTrue(any(n.startswith('GFS ENS · '+zero[8:10]+'_0z') for n in names))

    def test_unchecking_today_zero_does_not_check_other_forecasts_on_rerun(self):
        app=start();before=set(app.session_state['selected_model_runs'])
        zero=self.data['date']+'T00:00:00Z'
        wanted={value for value in before if not value.endswith('|'+zero)}
        app=set_cells(app,wanted)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(set(app.session_state['selected_model_runs']),wanted)
        app.run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(set(app.session_state['selected_model_runs']),wanted)

    def test_country_selectors_and_grid_remain_independent(self):
        app=start();app.selectbox(key='country_choice').set_value('ES').run()
        app.selectbox(key='right_scope_choice').set_value('IT').run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(app.selectbox(key='country_choice').options),9)
        self.assertEqual(len(app.selectbox(key='right_scope_choice').options),10)
        markup=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser')
        self.assertFalse(markup.select('.basket-flags img'))
        self.assertEqual(len(figures(app)),4)
        app.selectbox(key='right_scope_choice').set_value('NWE').run()
        markup=BeautifulSoup('\n'.join(m.value for m in app.markdown),'html.parser')
        self.assertEqual(len(markup.select('.basket-flags img')),6)
        self.assertIn('Country view',[s.label for s in app.sidebar.selectbox])
        self.assertIn('Region / country view',[s.label for s in app.sidebar.selectbox])
        self.assertTrue(all(spec['layout']['showlegend'] for spec in figures(app)[4:]))

    def test_member_matrix_selection_auto_enables_settings_and_loads_without_button(self):
        path=backend.snapshots()[0]
        with patch.object(member_loading,'needs_members',return_value=True),patch.object(member_loading,'ensure',return_value=(path,[])) as ensure:
            app=set_member_cells(start(),[member_matrix.key('gfsens',self.data['date']+'T00:00:00Z')])
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(ensure.called)
            self.assertFalse(any('Load members' in b.label for b in app.button))
            self.assertTrue(app.toggle(key='member_band'))
            self.assertTrue(app.multiselect(key='selected_band_ranges'))

    def test_six_advanced_selection_loads_only_six_not_selected_zero_forecast(self):
        six=self.data['date']+'T06:00:00Z';zero=self.data['date']+'T00:00:00Z'
        if not history.member_run(self.data,six,'eceps'):self.skipTest('Load EC6z members')
        path=backend.snapshots()[0]
        app=set_cells(start(),[run_matrix.cell('eceps',six),run_matrix.cell('eceps',zero)])
        with patch.object(member_loading,'needs_members',return_value=True),patch.object(member_loading,'ensure',return_value=(path,[])) as ensure:
            app=set_member_cells(app,[member_matrix.key('eceps',six)])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([call.args[1] for call in ensure.call_args_list],[six])
        overlays=[t for t in figures(app)[0]['data'] if t.get('fill')=='tonexty' or 'P50 median' in t.get('name','') or 'member 1' in t.get('name','')]
        self.assertTrue(overlays)
        self.assertTrue(all('_6z ' in t['name'] and '0z tail' not in t['name'] for t in overlays))

    def test_advanced_controls_default_off_and_toggle_independently(self):
        issue=self.data['date']+'T00:00:00Z'
        if not history.member_run(self.data,issue,'gfsens'):self.skipTest('Load GFS member fixture')
        with patch.object(member_loading,'ensure',side_effect=AssertionError('No load while off')):
            app=set_member_cells(start(),[member_matrix.key('gfsens',issue)],enable=False)
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([t.label for t in app.sidebar.toggle],['Percentile bands','P50 median','Members'])
        self.assertTrue(all(not t.disabled for t in app.sidebar.toggle))
        self.assertTrue(all(not t.value for t in app.sidebar.toggle))
        self.assertFalse(any('P50 median' in t.get('name','') or t.get('fill')=='tonexty' or 'member 1' in t.get('name','') for t in figures(app)[0]['data']))
        app.toggle(key='member_median').set_value(True).run()
        names=[t.get('name','') for t in figures(app)[0]['data']]
        self.assertTrue(any('P50 median' in name for name in names))
        self.assertFalse(any('member 1' in name or 'P10–P90' in name for name in names))
        app.toggle(key='member_band').set_value(True).run()
        self.assertTrue(any(t.get('fill')=='tonexty' for t in figures(app)[0]['data']))
        app.toggle(key='member_curves').set_value(True).run()
        traces=figures(app)[0]['data']
        self.assertTrue(any('control (unperturbed)' in t.get('name','') for t in traces))
        member=next(t for t in traces if t.get('name','').endswith('member 1'))
        self.assertEqual(member['line']['color'],'#d8b4fe')
        self.assertLess(member['opacity'],.5)

    def test_advanced_controls_stay_visible_but_disabled_without_advanced_cells(self):
        issue=self.data['date']+'T00:00:00Z'
        app=set_member_cells(start(),[member_matrix.key('gfsens',issue)],enable=False)
        app=set_member_cells(app,[],enable=False)
        self.assertEqual([t.label for t in app.sidebar.toggle],['Percentile bands','P50 median','Members'])
        self.assertTrue(all(t.disabled for t in app.sidebar.toggle))
        self.assertTrue(app.multiselect(key='selected_band_ranges').disabled)

    def test_country_intro_and_retrieval_captions_are_removed(self):
        app=start()
        captions='\n'.join(c.value for c in app.caption)
        for removed in ('NWE first, then UK','Country supplement queried','Each country chart has its own interactive legend'):
            self.assertNotIn(removed,captions)

    def test_gfs_members_only_use_selected_model_and_run(self):
        issue=self.data['date']+'T00:00:00Z'
        if not history.member_run(self.data,issue,'gfsens'):self.skipTest('Load member fixture')
        app=start();cells=[value for value in app.session_state['selected_model_runs'] if value.startswith('gfsens|')]
        app=set_cells(app,cells)
        app=set_member_cells(app,[member_matrix.key('gfsens',issue)])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        names=[t.get('name','') for t in figures(app)[0]['data']]
        self.assertTrue(any(n.startswith('GFS ENS ·') and 'P10–P90' in n for n in names))
        self.assertFalse(any(n.startswith('EC ENS ·') for n in names))
        self.assertTrue(any('member 1' in n for n in names))
        self.assertTrue(any('P50 median' in n for n in names))
        caps=member_matrix.catalog(self.data)[member_matrix.key('gfsens',issue)]
        self.assertEqual(set(member_matrix.selected(app.session_state)['gfsens'][issue]),set(caps['ids']))
        self.assertTrue(any('control (unperturbed)' in n for n in names))
        for band in ('P5–P95','P10–P90','P25–P75'):
            self.assertTrue(any(band in n for n in names))
        app=set_member_cells(app,[])
        self.assertFalse(any(t.get('fill')=='tonexty' or 'P50 median' in t.get('name','') or 'member 1' in t.get('name','') for t in figures(app)[0]['data']))

    def test_member_picker_can_activate_run_when_forecast_matrix_is_empty(self):
        issue=self.data['date']+'T00:00:00Z'
        if not history.member_run(self.data,issue,'gfsens'):self.skipTest('Load GFS member fixture')
        app=set_cells(start(),[])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(len(app.get('component_instance')),2)
        app=set_member_cells(app,[member_matrix.key('gfsens',issue)])
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertIn(run_matrix.cell('gfsens',issue),app.session_state['selected_model_runs'])
        self.assertTrue(any('member 1' in t.get('name','') for t in figures(app)[0]['data']))


if __name__=='__main__':unittest.main()
