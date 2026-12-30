from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import country_view
import selected_comparison as comparison
import tenor_view
from test_countries import sample


def build(model='eceps',missing_german_reference=False):
    original=sample();current=original['issues']['eceps']['t00'];reference=original['issues']['eceps']['y00']
    spanish=original['runHistory']['runs'][reference]['models'][model]['countryRuns']['ES']
    spanish['values']=[3. if v is not None else None for v in spanish['values']]
    if missing_german_reference:
        original['runHistory']['runs'][reference]['models'][model]['countryRuns']['DE']['values'][0]=None
    data=country_view.enrich(original);runs=data['runHistory']['runs']
    plans={code:comparison.build(data,{current:runs[current]},{reference:runs[reference]},[model],[model],scopes=(code,))
           for code in country_view.GRID_ORDER}
    return data,plans,tenor_view.build(data,plans)


class TenorViewTests(unittest.TestCase):
    def test_each_tenor_contains_levels_and_signed_country_revisions(self):
        data,plans,sections=build()
        self.assertTrue(sections)
        for section in sections:
            self.assertEqual(len(section['rows']),10)
            self.assertEqual(section['rows'][0]['Country'],'UK')
            self.assertEqual(section['rows'][1]['Country'],'NWE ex-UK')
            spain=next(row for row in section['rows'] if row['Country']=='Spain')
            self.assertEqual(spain['Level (GW)'],8.)
            bars=section['revisions']['figure']['data']
            if spain['Reference (GW)'] is None:
                self.assertIsNone(spain['Revision (GW)'])
                self.assertEqual(spain['Direction'],'Unavailable')
                self.assertFalse(bars)
                self.assertEqual(len(section['levels']['figure']['data']),1)
            else:
                self.assertEqual((spain['Reference (GW)'],spain['Revision (GW)']),(3.,5.))
                self.assertEqual(spain['Direction'],'Higher')
                self.assertEqual(len(bars),1)
                self.assertEqual(bars[0]['x'][4],5.)
                self.assertEqual(bars[0]['marker']['color'],'#2563eb')
                self.assertEqual(bars[0]['text'][4],'+5.0')
                self.assertEqual(len(section['levels']['figure']['data']),2)

    def test_shared_dates_and_partial_week_are_identical_across_countries(self):
        data,plans,sections=build()
        covered=next(section for section in sections if section['product']['name']=='Wk+1 covered')
        self.assertTrue(covered['product']['partial'])
        self.assertEqual((covered['product']['start'],covered['product']['end']),('2026-12-14','2026-12-18'))
        self.assertEqual({(row['Delivery start'],row['Delivery end']) for row in covered['rows']},{('2026-12-14','2026-12-18')})

    def test_missing_reference_is_unavailable_not_zero_or_partial_average(self):
        data,plans,sections=build(missing_german_reference=True)
        bal=next(section for section in sections if section['product']['name']=='Bal-Wk')
        germany=next(row for row in bal['rows'] if row['Country']=='Germany')
        self.assertEqual(germany['Level (GW)'],4.)
        self.assertIsNone(germany['Reference (GW)']);self.assertIsNone(germany['Revision (GW)'])
        self.assertEqual(germany['Direction'],'Unavailable')
        self.assertIsNone(bal['revisions']['figure']['data'][0]['x'][2])
        france=next(row for row in bal['rows'] if row['Country']=='France')
        self.assertEqual(france['Revision (GW)'],0.)

    def test_only_selected_model_is_used(self):
        data,plans,sections=build(model='gfsens')
        for section in sections:
            self.assertTrue(all(row['Model']=='GFS ENS' for row in section['rows']))
            self.assertTrue(all(t['name'].startswith('GFS ENS') for kind in ('levels','revisions') for t in section[kind]['figure']['data']))

    def test_small_negative_delta_keeps_its_direction_and_label(self):
        self.assertEqual(tenor_view.label(-.01,True),'−<0.1')
        self.assertEqual(tenor_view.direction(-.01),'Lower')
        self.assertEqual(tenor_view.direction(None),'Unavailable')
        self.assertEqual(tenor_view.label(0.,True),'0.0')

    def test_matrix_has_vertical_gw_and_matched_country_top_tenor_bottom_axes(self):
        data,plans,sections=build();result=tenor_view.matrix(sections);count=len(sections)
        for kind in ('revisions','levels'):
            fig=result[kind]['figure'];layout=fig['layout']
            self.assertIn('GW',layout['yaxis']['title']['text'])
            self.assertEqual(layout['xaxis']['title']['text'],'Tenor')
            self.assertEqual(layout['xaxis2']['side'],'top')
            self.assertEqual(layout['xaxis2']['matches'],'x')
            self.assertTrue(all(not text for text in layout['xaxis2']['ticktext']))
            self.assertEqual(len(layout['xaxis']['tickvals']),count)
            self.assertEqual(layout['xaxis']['ticktext'],[s['product']['name'].replace(' covered','*') for s in sections])
            self.assertEqual(len(layout['xaxis2']['tickvals']),10*count)
            self.assertEqual(len(layout['images']),10*count)
            self.assertTrue(all(image['source'].startswith('data:image/svg+xml;base64,') and image['xref']=='x2' for image in layout['images']))
            bars=[t for t in fig['data'] if t['type']=='bar']
            self.assertTrue(bars)
            self.assertTrue(all(len(t['y'])==10*count and all(isinstance(x,(int,float)) for x in t['x']) for t in bars))
            self.assertTrue(any(t.get('xaxis')=='x2' for t in fig['data']))
        revisions=next(t for t in result['revisions']['figure']['data'] if t['type']=='bar')
        spanish=next(i for i,row in enumerate(revisions['customdata']) if row[:2]==['Spain',sections[0]['product']['name']])
        self.assertEqual(revisions['y'][spanish],5.)
        for i,row in enumerate(revisions['customdata']):
            self.assertEqual(result['revisions']['figure']['layout']['images'][i]['name'],row[0]+' · '+row[1])

    def test_matrix_missing_revision_is_not_changed_to_zero(self):
        data,plans,sections=build(missing_german_reference=True)
        matrix=tenor_view.matrix(sections);bar=next(t for t in matrix['revisions']['figure']['data'] if t['type']=='bar')
        index=next(i for i,row in enumerate(bar['customdata']) if row[:2]==['Germany','Bal-Wk'])
        self.assertIsNone(bar['y'][index])
        self.assertEqual(bar['text'][index],'')
        self.assertEqual(index,9) # missing ranking value goes last in its tenor

    def test_revision_and_level_country_orders_are_independently_high_to_low(self):
        data,plans,sections=build();result=tenor_view.matrix(sections)
        self.assertEqual(result['rankingModel'],'EC ENS')
        self.assertEqual(result['revisions']['countryOrder'][0]['countries'][0],'Spain')
        self.assertEqual(result['levels']['countryOrder'][0]['countries'][:3],['NWE ex-UK','Italy','Spain'])
        for kind,name in (('revisions','EC ENS'),('levels','EC ENS · current')):
            bar=next(t for t in result[kind]['figure']['data'] if t['type']=='bar' and t['name']==name)
            for start in range(0,len(bar['y']),10):
                values=[v for v in bar['y'][start:start+10] if v is not None]
                self.assertEqual(values,sorted(values,reverse=True))

    def test_ranking_uses_first_selected_model_when_ec_is_not_selected(self):
        data,plans,sections=build(model='gfsens');result=tenor_view.matrix(sections)
        self.assertEqual(result['rankingModel'],'GFS ENS')
        self.assertEqual(result['revisions']['countryOrder'][0]['countries'][0],'Spain')

    def test_matrix_colours_follow_models_for_positive_and_negative_revisions(self):
        data,plans,ec=build();data,plans,gfs=build(model='gfsens')
        for section in ec:
            row=next(row for row in section['rows'] if row['Country']=='Spain')
            row.update({'Level (GW)':1.,'Reference (GW)':3.,'Revision (GW)':-2.,'Direction':'Lower'})
        sections=[dict(a,rows=a['rows']+b['rows']) for a,b in zip(ec,gfs)]
        result=tenor_view.matrix(sections)
        bars=[t for t in result['revisions']['figure']['data'] if t['type']=='bar']
        self.assertEqual([(t['name'],t['marker']['color']) for t in bars],[('EC ENS','#2563eb'),('GFS ENS','#9333ea')])
        self.assertIn(-2.,bars[0]['y'])
        self.assertTrue(all(t['marker']['color'] in ('#2563eb','#9333ea') for t in result['levels']['figure']['data'] if t['type']=='bar'))


if __name__=='__main__':unittest.main()
