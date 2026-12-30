from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend


def fixture():
    dates = [(date(2026, 12, 7) + timedelta(days=i)).isoformat() for i in range(1, 15)]
    issues = {"eceps": {"t00": "2026-12-07T00:00:00Z", "t06": "2026-12-07T06:00:00Z",
                        "y00": "2026-12-04T00:00:00Z", "y06": "2026-12-04T06:00:00Z"},
              "magma": {"t00": "2026-12-07T08:00:00Z", "t06": "2026-12-07T13:00:00Z",
                        "y00": "2026-12-04T07:00:00Z", "y06": "2026-12-04T13:00:00Z"}}
    values = {"t00": [5.] * 14, "t06": [6.] * 5 + [None] * 9,
              "y00": [10.] * 11 + [None] * 3, "y06": [10.] * 2 + [None] * 12}
    data = {"date": "2026-12-07", "referenceDate": "2026-12-04", "referenceMode": "last_friday",
            "retrievedAt": "2026-12-07T13:00:00Z", "dates": dates, "unit": "GW daily average",
            "issues": issues, "wind": {m: deepcopy(values) for m in ("eceps", "magma")},
            "deliveryCycle": "00", "warnings": [], "alignment": {"pairs": {}}}
    nwe = deepcopy(data)
    nwe["countryBasket"] = {c: c for c in backend.COUNTRIES}
    nwe["countryRuns"] = {c: {m: {s: {"values": [10. if v is not None else None for v in values[s]]}
                            for s in backend.SLOTS} for m in ("eceps", "magma")} for c in backend.COUNTRIES}
    nwe["wind"] = {m: {s: [60. if v is not None else None for v in values[s]]
                       for s in backend.SLOTS} for m in ("eceps", "magma")}
    data["regions"] = {"nwe": nwe}
    return data


class BackendTests(unittest.TestCase):
    def test_graphic_flag_assets_are_valid_svg(self):
        from xml.etree import ElementTree
        uk=ElementTree.parse(backend.APP_DIR/'assets/uk.svg').getroot()
        eu=ElementTree.parse(backend.APP_DIR/'assets/eu.svg').getroot()
        self.assertEqual(uk.attrib['viewBox'],'0 0 60 30')
        self.assertEqual(len(eu.findall('{http://www.w3.org/2000/svg}use')),12)

    def test_validates_exact_dates_units_and_country_sum(self):
        self.assertEqual(backend.validate(fixture())["referenceDate"], "2026-12-04")

    def test_no_ppa_data_in_snapshot(self):
        data = fixture()
        data["ppaReceipts"] = {"private": "not wind"}
        data["regions"]["nwe"]["ppaInventory"] = ["private"]
        cleaned = backend.wind_only(data)
        self.assertNotIn("ppaReceipts", cleaned)
        self.assertNotIn("ppaInventory", cleaned["regions"]["nwe"])

    def test_rejects_nested_credentials(self):
        data = fixture(); data["rawRuns"] = {"Authorization": "do-not-save"}
        with self.assertRaises(ValueError): backend.wind_only(data)

    def test_missing_country_is_not_zero(self):
        data = fixture()
        data["regions"]["nwe"]["countryRuns"].pop("IE")
        with self.assertRaisesRegex(ValueError, "Incomplete country"): backend.validate(data)

    def test_wrong_nwe_population_rejected(self):
        data = fixture(); data["regions"]["nwe"]["countryBasket"]["GB"] = "UK"
        with self.assertRaisesRegex(ValueError, "NWE must"): backend.validate(data)

    def test_naive_retrieval_timestamp_rejected(self):
        data = fixture(); data["retrievedAt"] = "2026-12-07T13:00:00"
        with self.assertRaisesRegex(ValueError, "timezone"): backend.validate(data)

    def test_nonfinite_generation_rejected(self):
        data = fixture(); data["wind"]["eceps"]["t00"][0] = float("nan")
        with self.assertRaisesRegex(ValueError, "Invalid wind"): backend.validate(data)

    def test_wrong_cycle_not_substituted(self):
        data = fixture(); data["issues"]["eceps"]["t06"] = None
        data["wind"]["eceps"]["t06"] = [None] * 14
        self.assertFalse(backend.cycle_available(data, "06"))
        self.assertTrue(backend.cycle_available(data, "00"))

    def test_daily_reference_uses_friday6_then_friday0(self):
        data = backend.view_for_cycle(fixture(), "00")
        rows = backend.daily_rows(data)
        uk = [r for r in rows if r["Region"] == "UK"]
        self.assertEqual(uk[0]["Morning reference"], "2026-12-04 06z")
        self.assertEqual(uk[2]["Morning reference"], "2026-12-04 00z")
        self.assertIsNone(uk[-1]["0z Δ GW"])

    def test_covered_week1_never_averages_missing_weekend(self):
        data = backend.view_for_cycle(fixture(), "00")
        row = next(r for r in backend.opening_rows(data) if r["tenor"] == "Wk+1 covered")
        self.assertEqual(row["start"], date(2026, 12, 14))
        self.assertEqual(row["end"], date(2026, 12, 18))
        self.assertEqual(row["change"], -5)


if __name__ == "__main__":
    unittest.main()
