from datetime import date
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import country_grid
import history_charts
import startup_refresh
import summary_copy
import country_view
import selected_comparison
from test_history import historical_fixture
from test_countries import sample as country_fixture


class ManualRefreshTests(unittest.TestCase):
    def test_explicit_refresh_collects_primary_history_and_countries(self):
        day=date(2026,12,9)
        with patch.object(backend,'collect_live',return_value=Path('primary.json')) as live,\
             patch.object(startup_refresh.history,'collect',return_value=Path('history.json')) as history,\
             patch.object(startup_refresh.country_view,'collect',return_value=Path('countries.json')) as countries:
            self.assertEqual(startup_refresh.collect(day),Path('countries.json'))
        live.assert_called_once_with(day)
        history.assert_called_once_with(Path('primary.json'))
        countries.assert_called_once_with(Path('history.json'))

    def test_explicit_refresh_failure_does_not_retry_itself(self):
        with patch.object(backend,'collect_live',side_effect=RuntimeError('upstream failure')) as live:
            with self.assertRaises(RuntimeError):startup_refresh.collect(date(2026,12,9))
        self.assertEqual(live.call_count,1)


class SummaryCopyTests(unittest.TestCase):
    def test_shared_heading_format_dates_region_and_reference_order(self):
        issue='2026-12-14T00:00:00Z';refs=['2026-12-11T00:00:00Z','2026-12-11T06:00:00Z']
        self.assertEqual(summary_copy.update_heading('Wind','UK',issue,refs),'Wind update 🌬️ — 14 Dec, EC ENS UK 0z versus Fri 11 Dec 6z + Fri 11 Dec 0z:')
        self.assertEqual(summary_copy.update_heading('Temperature','NWE ex-UK',issue,refs),'Temperature update 🌡️ — 14 Dec, EC ENS NWE ex-UK 0z versus Fri 11 Dec 6z + Fri 11 Dec 0z:')
    def test_coloured_dots_and_wind_icon_are_in_both_clipboard_formats(self):
        marker,markup=history_charts.summary_marker(1)
        heading='EC ENS summary: 🌬️ Wind update — 9 Dec 0z:'
        result=summary_copy.descriptor(heading,[{'available':True,'text':marker+' WE up','html':markup+' WE up'}])
        for format in ('text','html'):
            self.assertIn('🟢',result[format]);self.assertIn('🌬️ Wind update',result[format])

    def test_html_and_plain_clipboard_formats_keep_same_summary(self):
        rows=[{'available':True,'text':'↑ WE: 10 GW, up 1 GW','html':'<span style="color:#16a34a">↑</span> <strong>WE</strong>: 10 GW, up 1 GW'},
              {'available':False,'text':'Wk+1 <unavailable>'}]
        result=summary_copy.descriptor('EC ENS summary: Wind update — 9 Dec 0z:',rows)
        self.assertIn('\n\n↑ WE: 10 GW, up 1 GW\nWk+1 <unavailable>',result['text'])
        self.assertIn('<strong>WE</strong>',result['html'])
        self.assertIn('color:#16a34a',result['html'])
        self.assertIn('Wk+1 &lt;unavailable&gt;',result['html'])
        self.assertNotIn('<unavailable>',result['html'])


class CountryGridTests(unittest.TestCase):
    def combined_cards(self,missing_spanish_reference=False,include_levels=False):
        original=country_fixture();current=original['issues']['eceps']['t00'];reference=original['issues']['eceps']['y00']
        original['runHistory']['runs'][reference]['models']['eceps']['countryRuns']['ES']['values']=[None if missing_spanish_reference else 3.]*14
        data=country_view.enrich(original);runs=data['runHistory']['runs'];items={};revisions={};levels={}
        for code in country_view.GRID_ORDER:
            items[code]=history_charts.daily_chart(data,code,['eceps'],{current:runs[current]},current)
            plan=selected_comparison.build(data,{current:runs[current]},{reference:runs[reference]},['eceps'],['eceps'],scopes=(code,))
            bars,_=selected_comparison.bars(data,code,plan);revisions[code]=bars['tenor-revisions'];levels[code]=bars['tenor-levels']
        return country_grid.cards(items,data,revisions=revisions,levels=levels if include_levels else None)

    def test_ten_cards_add_levels_below_revisions_without_fixed_height_growth(self):
        cards=self.combined_cards(include_levels=True)
        self.assertEqual(len(cards),10)
        for card in cards:
            fig=card['figure'];layout=fig['layout']
            self.assertEqual(layout['xaxis']['type'],'date')
            self.assertEqual(layout['xaxis2']['type'],'category')
            self.assertEqual(layout['xaxis3']['type'],'category')
            self.assertLess(layout['yaxis3']['domain'][1],layout['yaxis2']['domain'][0])
            self.assertLess(layout['yaxis2']['domain'][1],layout['yaxis']['domain'][0])
            self.assertIsNone(layout.get('height'))
            revisions=[t for t in fig['data'] if t['type']=='bar' and t.get('yaxis')=='y2']
            levels=[t for t in fig['data'] if t['type']=='bar' and t.get('yaxis')=='y3']
            self.assertTrue(revisions);self.assertTrue(levels)
            self.assertTrue(all(t['textposition']=='outside' for t in revisions))
            self.assertEqual({s['xref'] for s in layout['shapes'] if s.get('name','').startswith('tenor-weekend-')},{'x2','x3'})
        spain=next(c['figure'] for c in cards if c['id']=='ES')
        current=next(t for t in spain['data'] if t['type']=='bar' and t.get('yaxis')=='y3' and t.get('opacity')==1)
        reference=next(t for t in spain['data'] if t['type']=='bar' and t.get('yaxis')=='y3' and t.get('opacity')==.3)
        self.assertTrue(all(v==8. for v in current['y'] if v is not None))
        self.assertTrue(all(v==3. for v in reference['y'] if v is not None))
        self.assertEqual(reference['textposition'],'none')

    def test_unavailable_revision_note_remains_when_current_level_is_present(self):
        cards=self.combined_cards(missing_spanish_reference=True,include_levels=True)
        spain=next(c['figure'] for c in cards if c['id']=='ES')
        self.assertFalse(any(t['type']=='bar' and t.get('yaxis')=='y2' for t in spain['data']))
        self.assertTrue(any(t['type']=='bar' and t.get('yaxis')=='y3' for t in spain['data']))
        self.assertTrue(any(a.get('name')=='country-revision-unavailable' for a in spain['layout']['annotations']))

    def test_ten_cards_combine_daily_and_own_scope_tenor_revisions(self):
        result=self.combined_cards()
        self.assertEqual(len(result),10)
        for card in result:
            fig=card['figure'];self.assertEqual(fig['layout']['xaxis']['type'],'date')
            self.assertEqual(fig['layout']['xaxis2']['type'],'category')
            daily=[t for t in fig['data'] if t.get('yaxis')=='y' and t['type']=='scatter']
            bars=[t for t in fig['data'] if t.get('yaxis')=='y2' and t['type']=='bar']
            self.assertTrue(daily);self.assertTrue(bars)
            expected=5. if card['id']=='ES' else 0.
            self.assertTrue(all(v==expected for t in bars for v in t['y'] if v is not None))
            self.assertTrue(all(t['textposition']=='outside' and t['textfont']['size']==7 for t in bars))
            weekends=[s for s in fig['layout']['shapes'] if s.get('name','').startswith('tenor-weekend-')]
            self.assertTrue(weekends)
            self.assertTrue(all(s['xref']=='x2' and s['yref']=='y2 domain' for s in weekends))

    def test_missing_country_reference_is_not_a_zero_bar_or_another_scope(self):
        result=self.combined_cards(missing_spanish_reference=True)
        spain=next(c['figure'] for c in result if c['id']=='ES')
        self.assertFalse(any(t['type']=='bar' and any(v is not None for v in t['y']) for t in spain['data']))
        self.assertTrue(any(a.get('name')=='country-revision-unavailable' for a in spain['layout']['annotations']))
        germany=next(c['figure'] for c in result if c['id']=='DE')
        self.assertTrue(any(t['type']=='bar' for t in germany['data']))

    def test_ten_cards_have_inline_nwe_beside_uk_and_hidden_legends(self):
        data=historical_fixture();issue=data['issues']['eceps']['t00'];runs={issue:data['runHistory']['runs'][issue]}
        item=history_charts.daily_chart(data,'UK',['eceps'],runs,issue)
        items={code:item for code in ('NWE',*backend.DISPLAY_COUNTRIES)}
        result=country_grid.cards(items,data,{'DE':['Missing source run']})
        self.assertEqual([c['label'] for c in result],['UK','NWE ex-UK','Germany','France','Spain','Netherlands','Italy','Denmark','Belgium','Ireland'])
        self.assertTrue(all(c['flag'].startswith('data:image/svg+xml;base64,') for c in result))
        self.assertTrue(all(c['figure']['layout']['showlegend'] is False for c in result))
        self.assertEqual(next(c for c in result if c['id']=='DE')['notes'],['Missing source run'])
        self.assertTrue(item['figure']['data'])
        self.assertFalse(item['figure']['layout'].get('showlegend') is False)


if __name__=='__main__':unittest.main()
