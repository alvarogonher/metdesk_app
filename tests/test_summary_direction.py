import unittest
import summary_copy,selected_comparison,renewables
from test_selected_comparison import sample
from test_renewables import sources

class SummaryDirectionTests(unittest.TestCase):
    def test_heavy_arrows_have_metric_independent_sign_colours(self):
        for value,glyph,name,color in ((1,'⬆','up-arrow','#16a34a'),(-1,'⬇','down-arrow','#dc2626'),(0,'↔','unchanged','#94a3b8')):
            plain,rich=summary_copy.direction_marker(value)
            self.assertEqual(plain,glyph);self.assertIn(name,rich);self.assertIn(color,rich)
            self.assertIn('<svg',rich);self.assertIn('<path fill="'+color+'"',rich)
            if value:self.assertIn('H7V23H17V13H24',rich)
            self.assertIn(color,summary_copy.movement_html(value,'a change'))
    def test_wind_and_solar_use_same_red_down_summary(self):
        for metric in ('wind','solar'):
            args=sample();data=args[0];data['metric']=metric;plan=selected_comparison.build(*args)
            row=next(r for r in selected_comparison.summary_lines(data,'UK',plan) if r['available'])
            self.assertTrue(row['text'].startswith('⬇ '));self.assertIn('color:#dc2626',row['html'])
            self.assertIn('down-arrow',row['html']);self.assertNotIn('🟠',row['html']);self.assertNotIn('🔵',row['html'])
    def test_renewables_summary_uses_same_marker_as_actual_total_delta(self):
        wind,solar=sources();data=renewables.build(wind,solar);runs=data['runHistory']['runs']
        plan=selected_comparison.build(data,runs,{},['eceps'],[])
        rows=selected_comparison.summary_lines(data,'UK',plan)
        for row in rows:
            if not row['available']:continue
            marker,_=summary_copy.direction_marker(row['change'])
            self.assertTrue(row['text'].startswith(marker+' '))
            self.assertIn('color:'+summary_copy.direction_color(row['change']),row['html'])
    def test_copy_formats_keep_arrows_and_rich_colours(self):
        marker,rich=summary_copy.direction_marker(-1)
        result=summary_copy.descriptor('Wind update',[{'text':marker+' lower','html':rich+summary_copy.movement_html(-1,'lower')}])
        self.assertIn('⬇',result['text']);self.assertIn('⬇',result['html']);self.assertIn('#dc2626',result['html'])

if __name__=='__main__':unittest.main()
