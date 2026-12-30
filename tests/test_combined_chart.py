from pathlib import Path
import sys
import unittest

import plotly.graph_objects as go

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import charts
import country_view
import combined_chart
import history_charts
import selected_comparison
from test_history import historical_fixture


class CombinedChartTests(unittest.TestCase):
    def test_daily_and_revision_axes_share_one_zoomable_figure(self):
        data=historical_fixture();issue=data['issues']['eceps']['t00'];ref=data['issues']['eceps']['y00']
        sources=data['runHistory']['runs']
        plan=selected_comparison.build(data,{issue:sources[issue]},{ref:sources[ref]},['eceps'],['eceps'])
        daily=history_charts.daily_chart(data,'UK',['eceps'],{issue:sources[issue]},issue)
        bars,_=selected_comparison.bars(data,'UK',plan)
        combo=combined_chart.build(daily,bars['tenor-revisions'],'UK')
        self.assertTrue(any(t['type']=='scatter' and t['yaxis']=='y' for t in combo['figure']['data']))
        self.assertTrue(any(t['type']=='bar' and t['yaxis']=='y2' for t in combo['figure']['data']))
        fig=go.Figure(combo['figure']);charts.calendar_background(fig,data['date'])
        self.assertTrue(all(s.yref=='y domain' for s in fig.layout.shapes if s.xref=='x'))
        self.assertTrue(all(a.yref=='y domain' for a in fig.layout.annotations if str(a.name or '').startswith('calendar-')))
        self.assertLess(combo['figure']['layout']['height'],700)
        weekend_indices=[i for i,p in enumerate(plan['products']) if p['name'].startswith('WE')]
        self.assertTrue(weekend_indices)
        for kind in ('tenor-levels','tenor-revisions'):
            shapes=bars[kind]['figure']['layout']['shapes']
            self.assertEqual(len(shapes),len(weekend_indices))
            self.assertEqual([s['x0'] for s in shapes],[i-.5 for i in weekend_indices])
            self.assertTrue(all(s['fillcolor']==charts.WEEKEND_BACKGROUND and s['opacity']==1 and s['layer']=='below' for s in shapes))
        revision_shapes=[s for s in fig.layout.shapes if str(s.name or '').startswith('tenor-weekend-')]
        self.assertEqual(len(revision_shapes),len(weekend_indices))
        self.assertTrue(all(s.xref=='x2' and s.yref=='y2 domain' for s in revision_shapes))
        daily_weekends=[s for s in fig.layout.shapes if s.xref=='x' and s.fillcolor==charts.WEEKEND_BACKGROUND]
        self.assertTrue(daily_weekends)
        self.assertEqual({s.fillcolor for s in revision_shapes},{s.fillcolor for s in daily_weekends})
        count=len(fig.layout.shapes)
        charts.calendar_background(fig,data['date'])
        self.assertEqual(len(fig.layout.shapes),count)

    def test_country_card_order_puts_nwe_beside_uk_and_ireland_fourth_row(self):
        self.assertEqual(country_view.GRID_ORDER,('GB_met_emb','NWE','DE','FR','ES','NL','IT','DK','BE','IE'))
        self.assertEqual([country_view.label(code) for code in country_view.GRID_ORDER],
            ['UK','NWE ex-UK','Germany','France','Spain','Netherlands','Italy','Denmark','Belgium','Ireland'])


if __name__=='__main__':unittest.main()
