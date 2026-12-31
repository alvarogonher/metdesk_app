from datetime import date
import math,unittest
import pandas as pd
import temperature_table as table

class TemperatureTableTests(unittest.TestCase):
    def test_one_decimal_signed_and_no_negative_zero(self):
        self.assertEqual(table.number(.764),'+0.8')
        self.assertEqual(table.number(-1.26),'-1.3')
        self.assertEqual(table.number(-.001),'0.0')
        self.assertEqual(table.number(0),'0.0')
        self.assertEqual(table.formatted(None),'Unavailable')
        self.assertEqual(table.formatted(float('nan')),'Unavailable')
    def test_green_positive_red_negative_and_symmetric_white_zero(self):
        self.assertTrue(table.formatted(1).startswith('🟢'))
        self.assertTrue(table.formatted(-1).startswith('🔴'))
        self.assertTrue(table.formatted(0).startswith('⚪'))
        self.assertIn('#ffffff',table.gradient(0,2))
        self.assertIn('#63be7b',table.gradient(2,2))
        self.assertIn('#f8696b',table.gradient(-2,2))
        self.assertNotIn('#63a0e6',table.gradient(-2,2))
        self.assertIn('#f1f3f5',table.gradient(None,2))
    def test_styler_retains_raw_values_and_uses_one_scale(self):
        frame=pd.DataFrame({'Country':['UK','NWE ex-UK'],'WE':[.345,-.567],'Wk+1':[2.,None]})
        style=table.styled(frame,['WE','Wk+1']);text=style.to_html()
        self.assertIn('+0.3',text);self.assertIn('-0.6',text);self.assertIn('Unavailable',text)
        self.assertIn(table.gradient(.345,2).split(';')[0],text)
        self.assertEqual(frame['WE'].tolist(),[.345,-.567])
        self.assertEqual(table.TABLE_ORDER[:3],('NWE ex-UK','Germany','UK'))
    def test_columns_have_delivery_dates_and_celsius(self):
        self.assertEqual(table.column('WE',date(2026,12,19),date(2026,12,20)),'WE · 19–20 Dec · Δ °C')

if __name__=='__main__':unittest.main()
