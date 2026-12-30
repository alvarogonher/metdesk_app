from copy import deepcopy
from datetime import date,timedelta
import unittest
import temperature,summary_copy
from test_temperature import sample

class TemperatureSummaryExposureTests(unittest.TestCase):
    def data(self):
        data=sample();day=date.fromisoformat(data['date'])
        data['dates']=[(day+timedelta(days=i)).isoformat() for i in range(1,15)]
        for issue,record in data['runs'].items():
            for population in record['countries'].values():
                for member in population:population[member]=[10. if issue.startswith(data['date']) else 7.]*14
        return data
    def test_keeps_original_summary_format_and_appends_exact_same_mean_delta_kth_day(self):
        data=self.data();original=deepcopy(data)
        report=temperature.summary(data,sorted(data['runs']),'GB')
        row=report['rows'][0];days=len(row['comparison'][0])
        self.assertEqual(row['exposureKthPerDay'],row['change']*1000/days)
        self.assertIn('°C warmer (vs ',row['text'])
        self.assertIn(' · ⬆ ',row['text']);self.assertTrue(row['text'].endswith(' kth/d'))
        self.assertIn('color:#16a34a',row['html']);self.assertIn('color:#2563eb',row['html'])
        self.assertNotIn('Exposure',row['text']);self.assertNotIn('longer',row['text'])
        self.assertEqual(data,original)
        copied=summary_copy.descriptor(report['heading'],report['rows'])
        self.assertIn(row['text'],copied['text']);self.assertIn(row['html'],copied['html'])
    def test_cooler_red_and_missing_reference_no_invented_volume(self):
        data=self.data()
        for pop in data['runs'][data['date']+'T00:00:00Z']['countries'].values():pop['mean']=[4.]*14
        row=temperature.summary(data,sorted(data['runs']),'GB')['rows'][0]
        self.assertLess(row['exposureKthPerDay'],0)
        self.assertIn(' · ⬇ -',row['text']);self.assertIn('color:#dc2626',row['html'])
        rows=temperature.summary(data,[data['date']+'T00:00:00Z'],'GB')['rows']
        self.assertTrue(all(r['exposureKthPerDay'] is None and 'kth/d' not in r['text'] for r in rows))
        rows=temperature.summary(data,sorted(data['runs']),'FR')['rows']
        self.assertTrue(all(r['exposureKthPerDay'] is None and 'kth/d' not in r['text'] for r in rows))

if __name__=='__main__':unittest.main()
