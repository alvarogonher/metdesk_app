"""App summary presentation follows the approved concise Slack format."""
from datetime import date
import unittest
import summary_copy,selected_comparison,temperature
from test_selected_comparison import sample
from test_temperature import sample as temperature_sample

class SlackSummaryFormatTests(unittest.TestCase):
    def test_title_and_current_cycle_only_are_bold_dates_and_references_plain(self):
        heading=summary_copy.update_heading('Wind','UK','2026-12-15T06:00:00Z',
            ['2026-12-15T00:00:00Z','2026-12-14T00:00:00Z'])
        self.assertEqual(heading,'Wind update 🌬️ — 15 Dec, EC ENS UK 6z versus today 0z:')
        descriptor=summary_copy.descriptor(heading,[])
        self.assertIn('<strong>Wind update</strong>',descriptor['html'])
        self.assertIn('EC ENS UK <strong>6z</strong> versus today 0z:',descriptor['html'])
        self.assertNotIn('<strong>15 Dec',descriptor['html'])
    def test_generation_rows_have_slack_tenors_one_decimal_and_no_extra_prose(self):
        args=sample();data=args[0];plan=selected_comparison.build(*args)
        for metric in ('wind','solar','renewables'):
            data['metric']=metric
            rows=selected_comparison.summary_lines(data,'UK',plan)
            self.assertEqual([r['tenor'] for r in rows],['Bal-Wk','WE','Wk+1','WE+1'])
            for row in rows:
                if not row['available']:continue
                self.assertIn(f'{row["level"]:.1f} GW',row['text'])
                self.assertIn('<strong>',row['html'])
                for obsolete in ('up by','down by','covered days only','Wind +','snapshot retrieved','more solar','less solar'):
                    self.assertNotIn(obsolete,row['text'])
    def test_temperature_uses_signed_changes_short_dates_and_no_coverage_sentence(self):
        data=temperature_sample();result=temperature.summary(data,sorted(data['runs']),'GB')
        for row in result['rows']:
            self.assertNotIn('full-week comparison unavailable',row['text'])
            self.assertNotIn('earlier 0z comparison',row['text'])
            if row['available']:
                delta=row['change'];number='0.0' if round(delta,1)==0 else f'{delta:+.1f}'
                if abs(delta)>1e-9:self.assertIn(number+'°C',row['text'])
                self.assertNotIn(' °C',row['text'])
        self.assertEqual(summary_copy.delivery_dates(date(2026,12,17),date(2026,12,20)),'17–20 Dec')
    def test_divergence_is_plain_qualitative_only_and_requires_same_sources(self):
        left=[{'available':True,'tenor':'WE','change':1.,'comparison':('same',)}]
        right=[{'available':True,'tenor':'WE','change':-1.,'comparison':('same',)}]
        row=summary_copy.divergence_row(left,right,temperature=True)
        self.assertEqual(row['text'],'Rest of NWE — divergence only: WE: UK warmer; NWE cooler.')
        self.assertNotIn('<strong>',row['html'])
        right[0]['comparison']=('different',)
        self.assertIsNone(summary_copy.divergence_row(left,right))
        right[0].update(comparison=('same',),change=2.)
        self.assertIsNone(summary_copy.divergence_row(left,right))

if __name__=='__main__':unittest.main()
