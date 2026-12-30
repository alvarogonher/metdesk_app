from collections import OrderedDict
from copy import deepcopy
from datetime import date
from unittest.mock import patch
import json,unittest
import backend,weather_controls,weather_refresh,history,temperature,charts
from test_ensemble_risk import member_fixture
from test_weather_controls import matching_temperature

class MemberDisplayTests(unittest.TestCase):
    def test_members_shows_all_selected_runs_and_off_hides_them(self):
        issues=['2026-12-14T00:00:00Z','2026-12-15T00:00:00Z','2026-12-15T06:00:00Z']
        for enabled,expected in ((True,[True]*3),(False,[False]*3)):
            settings={'members':enabled}
            self.assertEqual([weather_controls.member_lines_enabled(settings,i,issues) for i in issues],expected)
            self.assertFalse(weather_controls.member_lines_enabled(settings,'2026-12-16T00:00:00Z',issues))
        self.assertTrue(weather_controls.member_lines_enabled({'members':True},issues[0],issues[:1]))
    def test_shared_toggles_apply_to_all_weather_and_overview_without_downloads(self):
        from streamlit.testing.v1 import AppTest
        for name,value in [('_snapshots',OrderedDict()),('_published',[]),('_solar_snapshots',OrderedDict()),('_solar_published',[])]:
            p=patch.object(backend,name,value);p.start();self.addCleanup(p.stop)
        wind=member_fixture();solar=deepcopy(wind);solar['metric']='solar';temp=matching_temperature(wind)
        issues=sorted(temp['runs']);latest=issues[-1]
        def pack(app):
            self.assertFalse(app.exception,[e.message for e in app.exception])
            cards=[]
            for tab in app.tabs[1:4]:
                cards.append(next(json.loads(c.proto.json_args)['cards'][0] for c in tab.get('component_instance') if 'cards' in json.loads(c.proto.json_args)))
            overview=next(json.loads(c.proto.json_args)['cards'] for c in app.tabs[0].get('component_instance') if 'cards' in json.loads(c.proto.json_args))
            self.assertEqual(overview[0]['figure'],cards[2]['figure'])
            self.assertEqual(overview[2]['figure'],cards[0]['figure'])
            self.assertEqual(overview[4]['figure'],cards[1]['figure'])
            return [[t for t in card['figure']['data'] if ' member ' in t.get('name','') or ' control' in t.get('name','')] for card in cards],[[t for t in card['figure']['data'] if t.get('fill')=='tonexty' or 'P50' in t.get('name','')] for card in cards]
        with patch.object(temperature,'CACHE',{temp['date']:temp}),patch.object(weather_refresh,'collect',side_effect=AssertionError('No automatic refresh')),patch.object(history,'collect_members',side_effect=AssertionError('No member fetch')):
            backend.save_snapshot(wind);backend.save_snapshot(solar)
            app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=120)
            app.session_state['weather_report_date']=date.fromisoformat(wind['date']);app.run()
            self.assertEqual(app.toggle(key='member_curves').label,'Members')
            self.assertFalse(any(t.label in ('Recent Members','All Selected Members') for t in app.toggle))
            app.session_state['selected_model_runs']=['eceps|'+i for i in issues]
            app.session_state['selected_member_runs']=['eceps|'+i for i in issues]
            app.session_state['member_curves']=True
            app.session_state['member_band']=True;app.session_state['member_median']=True;app.run()
            all_traces,all_bands=pack(app)
            self.assertTrue(all(traces for traces in all_traces))
            for group in all_traces:
                old=next(t for t in group if charts.legend_run_id(issues[0]) in t['name'] and 'member 1' in t['name'])
                self.assertEqual(old['line']['color'],'#fb923c')
                self.assertTrue(any(charts.legend_run_id(latest) in t['name'] for t in group))
            app.toggle(key='member_curves').set_value(False).run()
            off,off_bands=pack(app)
            self.assertTrue(all(not traces for traces in off));self.assertEqual(off_bands,all_bands)
            app.toggle(key='member_curves').set_value(True).run()
            restored,restored_bands=pack(app)
            self.assertEqual(restored,all_traces);self.assertEqual(restored_bands,all_bands)

if __name__=='__main__':unittest.main()
