from copy import deepcopy
from pathlib import Path
import sys
import unittest

import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend
import charts
from test_backend import fixture


class ChartTests(unittest.TestCase):
    def test_regions_share_product_dates_and_earlier_cycle_plan(self):
        data = backend.view_for_cycle(fixture(), "06")
        plan = charts.periods(data)
        week = next(p for p in plan if p["name"].startswith("Wk+1 covered"))
        self.assertEqual(week["start"].isoformat(), "2026-12-14")
        self.assertEqual(week["end"].isoformat(), "2026-12-18")
        self.assertEqual(week["current"], "t00")
        self.assertIn("not a 6z update", week["qualifier"])
        uk = charts.detail_charts(data, "UK", ["eceps"])
        nwe = charts.detail_charts(data, "NWE", ["eceps"])
        self.assertEqual(uk["tenor-levels"]["figure"]["data"][0]["x"],
                         nwe["tenor-levels"]["figure"]["data"][0]["x"])

    def test_empty_auxiliary_is_not_filled_from_ec(self):
        data = backend.view_for_cycle(fixture(), "00")
        result = charts.detail_charts(data, "UK", ["gfsop"])
        self.assertTrue(all(v is None for v in result["daily-levels"]["figure"]["data"][0]["y"]))

    def test_duplicate_bar_annotations_are_not_present(self):
        data = backend.view_for_cycle(fixture(), "00")
        fig = charts.detail_charts(data, "UK", ["eceps"])["tenor-revisions"]["figure"]
        self.assertFalse(fig["layout"].get("annotations"))
        self.assertTrue(fig["data"][0]["text"])

    def test_calendar_weekend_bands_and_product_labels(self):
        data = fixture()
        fig = go.Figure(go.Scatter(x=data["dates"], y=[5] * 14))
        fig.update_xaxes(type="date", tickvals=data["dates"])
        charts.calendar_background(fig, data["date"])
        labels = [a.text.replace('<br>',' ') for a in fig.layout.annotations]
        self.assertIn("Wk-50 (ongoing)", labels)
        self.assertIn("WE-50", labels)
        self.assertIn("Wk-51 (Wk+1)", labels)
        self.assertIn("WE-51 (WE+1)", labels)
        self.assertEqual(len({a.y for a in fig.layout.annotations}),1)
        dark = [s for s in fig.layout.shapes if s.fillcolor == "#f1f3f5"]
        self.assertEqual(len(dark), 2)
        self.assertTrue(all(s.layer == "below" and s.opacity == 1 for s in dark))
        self.assertEqual(fig.layout.plot_bgcolor,'#ffffff')
        count = len(fig.layout.shapes)
        charts.calendar_background(fig, data["date"])
        self.assertEqual(len(fig.layout.shapes), count)

    def test_desk_series_use_actual_0z_6z_ids(self):
        data=backend.view_for_cycle(fixture(),'06')
        result=charts.detail_charts(data,'UK',['eceps'])
        names=[t['name'] for t in result['tenor-levels']['figure']['data']]
        self.assertTrue(any('2026-12-07_6z' in n for n in names))
        self.assertTrue(any('2026-12-07_0z' in n for n in names))
        self.assertTrue(all('current' not in n and ' · reference' not in n for n in names))

    def test_desk_selection_only_requires_used_inputs(self):
        data=fixture()
        current,reference=charts.desk_selection_requirements(data,data['issues']['eceps']['t06'])
        self.assertIn(data['issues']['eceps']['t00'],current)
        self.assertIn(data['issues']['eceps']['t06'],current)
        self.assertIn(data['issues']['eceps']['t00'],reference)
        self.assertIn(data['issues']['eceps']['y00'],reference)
        self.assertNotIn(data['issues']['eceps']['y06'],reference)

    def test_members_are_actual_ids_and_same_member_country_sums(self):
        payload = {"data": [{"dtg": "2026-12-08T12:00:00Z", "member": "mean", "value": 999},
                            {"dtg": "2026-12-08T12:00:00Z", "member": "1", "value": 1000},
                            {"dtg": "2026-12-08T12:00:00Z", "member": "control", "value": 2000}]}
        parsed = backend.parse_members(payload, ["2026-12-08"])
        self.assertEqual(parsed, {"1": [1.0], "control": [2.0]})
        countries = {c: deepcopy(parsed) for c in backend.COUNTRIES}
        self.assertEqual(backend.sum_member_countries(countries, ["2026-12-08"])["1"], [6.0])
        countries.pop("IE")
        self.assertEqual(backend.sum_member_countries(countries, ["2026-12-08"])["1"], [None])

    def test_member_duplicates_rejected(self):
        row = {"dtg": "2026-12-08T12:00:00Z", "member": "1", "value": 1000}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            backend.parse_members({"data": [row, row]}, ["2026-12-08"])


if __name__ == "__main__":
    unittest.main()
