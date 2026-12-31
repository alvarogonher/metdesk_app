from pathlib import Path
import sys
import unittest
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import model_revisions
from test_tenor_view import build


class ModelRevisionTableTests(unittest.TestCase):
    def test_numeric_rows_include_flags_next_to_country_names(self):
        data,plans,sections=build()
        products=[section['product'] for section in sections]
        rows=model_revisions.rows(data,plans,products,numeric=True)
        self.assertEqual(list(rows[0])[:2],['Flag','Country'])
        self.assertTrue(all(row['Flag'].startswith('data:image/svg+xml;base64,') for row in rows))
        spain=next(row for row in rows if row['Country']=='Spain')
        self.assertEqual(spain[model_revisions.column(products[0])],5.)

    def test_signed_gradient_is_centered_on_zero_with_neutral_missing(self):
        self.assertIn('#ffffff',model_revisions.gradient(0.,2.))
        self.assertIn('#63be7b',model_revisions.gradient(2.,2.))
        self.assertIn('#f8696b',model_revisions.gradient(-2.,2.))
        self.assertIn('#f1f3f5',model_revisions.gradient(None,2.))
        self.assertIn('#f1f3f5',model_revisions.gradient(float('nan'),2.))
        self.assertNotEqual(model_revisions.gradient(1.,2.),model_revisions.gradient(2.,2.))
        self.assertNotEqual(model_revisions.gradient(-1.,2.),model_revisions.gradient(-2.,2.))

    def test_styler_uses_one_raw_gw_scale_for_all_tenors(self):
        frame=pd.DataFrame({'Country':['UK','France','Germany','Ireland'],
                            'A':[1.,-1.,0.,None],'B':[2.,-2.,1.,-1.]})
        style=model_revisions.styled(frame,['A','B']);computed=style._compute()
        self.assertEqual(computed.ctx[(0,1)],computed.ctx[(2,2)])
        self.assertEqual(computed.ctx[(1,1)],computed.ctx[(3,2)])
        self.assertIn(('background-color','#63be7b'),computed.ctx[(0,2)])
        self.assertIn(('background-color','#f8696b'),computed.ctx[(1,2)])
        self.assertIn(('background-color','#ffffff'),computed.ctx[(2,1)])
        self.assertIn(('background-color','#f1f3f5'),computed.ctx[(3,1)])
        self.assertEqual(style._display_funcs[(0,1)](1.),'🟢 +1.0')
        self.assertEqual(style._display_funcs[(3,1)](float('nan')),'Unavailable')

    def test_solar_styler_uses_same_green_positive_red_negative_markers_and_scale(self):
        frame=pd.DataFrame({'Country':['UK','France'],'A':[1.,-1.]})
        wind=model_revisions.styled(frame,['A'],metric='wind');solar=model_revisions.styled(frame,['A'],metric='solar')
        computed=solar._compute()
        self.assertEqual(computed.ctx[(0,1)],wind._compute().ctx[(0,1)])
        self.assertEqual(computed.ctx[(1,1)],wind._compute().ctx[(1,1)])
        self.assertEqual(solar._display_funcs[(0,1)](1.),'🟢 +1.0')
        self.assertEqual(solar._display_funcs[(1,1)](-1.),'🔴 -1.0')
        self.assertEqual(solar._display_funcs[(0,1)](0.),'⚪ 0.0')

    def table(self,**kwargs):
        data,plans,sections=build(**kwargs)
        products=[section['product'] for section in sections]
        return model_revisions.rows(data,plans,products),products

    def test_all_ten_countries_but_only_selected_model_rows(self):
        rows,products=self.table()
        self.assertEqual(len(rows),10)
        self.assertEqual(len({row['Country'] for row in rows}),10)
        self.assertEqual({row['Model'] for row in rows},{'EC ENS'})
        self.assertEqual([row['Country'] for row in rows],['NWE ex-UK','Germany','UK','France','Spain','Netherlands','Italy','Denmark','Belgium','Ireland'])
        self.assertTrue(all('Not selected' not in row.values() for row in rows))

    def test_each_country_uses_its_own_revision(self):
        rows,products=self.table();column=model_revisions.column(products[0])
        spain=next(row for row in rows if row['Country']=='Spain' and row['Model']=='EC ENS')
        germany=next(row for row in rows if row['Country']=='Germany' and row['Model']=='EC ENS')
        self.assertEqual(spain[column],'🟢 +5.0')
        self.assertEqual(germany[column],'⚪ 0.0')
        self.assertEqual(spain['Latest selected issue / archive'],'2026-12-07T00:00:00Z')

    def test_missing_reference_is_distinct_from_unselected_and_unchanged(self):
        rows,products=self.table(missing_german_reference=True)
        column=model_revisions.column(next(p for p in products if p['name']=='Bal-Wk'))
        german_ec=next(row for row in rows if row['Country']=='Germany' and row['Model']=='EC ENS')
        self.assertEqual(german_ec[column],'Unavailable')
        self.assertFalse(any(row['Model']=='MAGMA' for row in rows))

    def test_selected_non_ec_model_is_not_substituted_with_ec(self):
        rows,products=self.table(model='gfsens');column=model_revisions.column(products[0])
        spain=next(row for row in rows if row['Country']=='Spain' and row['Model']=='GFS ENS')
        self.assertEqual(spain[column],'🟢 +5.0')
        self.assertFalse(any(row['Model']=='EC ENS' for row in rows))


if __name__=='__main__':unittest.main()
