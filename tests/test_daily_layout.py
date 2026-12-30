import unittest
import charts
from comparison_app import latest_retrieval

class DailyLayoutTests(unittest.TestCase):
    def test_latest_source_time_not_a_new_derived_timestamp(self):
        data={'wind':{'retrievedAt':'2026-12-14T16:29:07Z'},'solar':{'retrievedAt':'2026-12-14T16:30:01Z'}}
        self.assertEqual(latest_retrieval(data,'2026-12-14T16:29:38Z'),data['solar']['retrievedAt'])
        self.assertIsNone(latest_retrieval({}))
    def test_latest_timestamp_compares_offsets_as_instants(self):
        data={'wind':{'retrievedAt':'2026-12-14T17:29:07+01:00'},'solar':{'retrievedAt':'2026-12-14T16:30:01Z'}}
        self.assertEqual(latest_retrieval(data),data['solar']['retrievedAt'])
    def test_axis_has_consistent_ticks_but_keeps_automatic_range(self):
        full=charts.daily_axis([], '2026-12-14')
        short=charts.daily_axis(['2026-12-16','2026-12-17'],'2026-12-14')
        self.assertEqual(full,short);self.assertTrue(full['autorange'])
        self.assertNotIn('range',full)
        self.assertEqual(len(full['tickvals']),14);self.assertEqual(full['tickangle'],0)
    def test_daily_labels_are_unpadded_and_month_boundaries_preserved(self):
        axis=charts.daily_axis(['2026-12-31','2027-01-01'])
        self.assertEqual(axis['ticktext'],['31 Dec<br>Thu','1 Jan<br>Fri'])
        self.assertNotIn('range',axis)
    def test_shared_card_height_is_compact(self):
        from pathlib import Path
        frontend=(Path(__file__).resolve().parents[1]/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        self.assertIn('Math.max(215,Math.min(300,Math.round(viewport()*.27)))',frontend)
        self.assertIn('metdesk-country-compact-size-v13',frontend)
        self.assertIn('right:32px',frontend)
        self.assertIn("countryName.className='country-name'",frontend)
        self.assertIn('panelPixels-bottomPixels-topPixels',frontend)
        self.assertIn("'margin.t':expanded?82:42",frontend)
        self.assertIn('function compactTenorTick(name)',frontend)
        self.assertEqual(frontend.count('(axis.tickvals||[]).map(compactTenorTick)'),2)
    def test_expanded_daily_gets_sixty_percent_with_any_tenor_panel(self):
        from pathlib import Path
        frontend=(Path(__file__).resolve().parents[1]/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        domains=frontend.split('function panelDomains',1)[1].split('async function applyMode',1)[0]
        expanded=domains.split('return revisions&&levels?',1)[0]
        self.assertIn('if(expanded&&(revisions||levels))',expanded)
        self.assertEqual(expanded.count('daily:[.4,1]'),3)
        self.assertIn('const domain=panelDomains(expanded,revisions,levels)',frontend)
        self.assertIn('daily:[0,1]',domains)
    def test_levels_share_outside_black_label_renderer(self):
        from pathlib import Path
        frontend=(Path(__file__).resolve().parents[1]/'country_grid_frontend/index.html').read_text(encoding='utf-8')
        self.assertIn('async function tenorLevelLabels',frontend)
        self.assertIn("const prefix='tenor-level-value-'",frontend)
        self.assertIn("correctValueLabelClearance(entry,'yaxis3',prefix)",frontend)
        self.assertIn("font:{size:expanded?12:10,color:'#000000'}",frontend)
        self.assertIn("expanded||(t.opacity??1)>=1",frontend)

if __name__=='__main__':unittest.main()
