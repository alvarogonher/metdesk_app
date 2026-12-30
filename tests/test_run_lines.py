from copy import deepcopy
import unittest
import run_lines,history_charts,backend,chart_style
from test_history import historical_fixture

ZERO='2026-12-14T00:00:00Z';SIX='2026-12-14T06:00:00Z'

class MeanRunStyleTests(unittest.TestCase):
    def test_latest_six_solid_zero_dotted_overlap_solid_tail(self):
        runs={ZERO:[1.,2.,3.,4.,5.],SIX:[7.,8.,None,None,None]};before=deepcopy(runs)
        latest=run_lines.mean_segments(SIX,runs)
        self.assertEqual(latest,[{'values':runs[SIX],'dash':'solid','part':'latest-6z'}])
        parts=run_lines.mean_segments(ZERO,runs)
        self.assertEqual([p['dash'] for p in parts],['dot','solid'])
        self.assertEqual(parts[0]['values'],[1.,2.,None,None,None])
        self.assertEqual(parts[1]['values'],[None,2.,3.,4.,5.])
        self.assertEqual(runs,before)
    def test_zero_only_stays_solid_and_unmodified(self):
        self.assertEqual(run_lines.mean_segments(ZERO,{ZERO:[1.,2.]})[0]['values'],[1.,2.])
        self.assertEqual(run_lines.mean_segments(ZERO,{ZERO:[1.,2.]})[0]['dash'],'solid')
    def test_six_without_zero_still_solid(self):
        self.assertEqual(run_lines.mean_segments(SIX,{SIX:[1.,None]})[0]['dash'],'solid')
    def test_unavailable_six_for_this_country_does_not_dot_zero(self):
        runs={ZERO:[1.,2.],SIX:[None,None]}
        self.assertEqual(run_lines.mean_segments(ZERO,runs),[{'values':[1.,2.],'dash':'solid','part':'whole'}])
    def test_prior_days_zero_is_dotted_as_an_older_selected_run(self):
        prior='2026-12-11T00:00:00Z';runs={prior:[1.,2.],ZERO:[3.,4.],SIX:[5.,None]}
        self.assertEqual(run_lines.mean_segments(prior,runs)[0]['dash'],'dot')
        self.assertEqual(run_lines.mean_segments(prior,runs)[0]['values'],[1.,2.])
    def test_newer_twelve_does_not_relabel_old_six_latest(self):
        runs={ZERO:[1.,2.],SIX:[3.,4.],'2026-12-14T12:00:00Z':[5.,6.]}
        self.assertEqual(run_lines.mean_segments(SIX,runs)[0]['dash'],'dot')
        self.assertEqual(len(run_lines.mean_segments(ZERO,runs)),1)
        self.assertEqual(run_lines.mean_segments(ZERO,runs)[0]['dash'],'dot')
        self.assertEqual(run_lines.mean_segments('2026-12-14T12:00:00Z',runs)[0]['dash'],'solid')
    def test_twelve_six_zero_styles_follow_recency_not_cycle(self):
        twelve='2026-12-14T12:00:00Z'
        runs={ZERO:[1.,2.,3.,4.],SIX:[7.,8.,None,None],twelve:[5.,6.,7.,8.]}
        before=deepcopy(runs)
        for issue,width,dash in ((twelve,3.8,'solid'),(SIX,3.8,'dot'),(ZERO,2.,'dot')):
            self.assertEqual(chart_style.ranked_mean_style(issue,runs)['width'],width)
            parts=run_lines.mean_segments(issue,runs)
            self.assertEqual(len(parts),1);self.assertEqual(parts[0]['dash'],dash)
            self.assertEqual(parts[0]['values'],runs[issue])
        self.assertEqual(runs,before)
    def test_eighteen_or_previous_day_latest_also_gets_recency_roles(self):
        twelve='2026-12-14T12:00:00Z';eighteen='2026-12-14T18:00:00Z'
        runs={ZERO:[1.,2.],SIX:[3.,4.],twelve:[5.,6.],eighteen:[7.,8.]}
        self.assertEqual(run_lines.mean_segments(eighteen,runs)[0]['dash'],'solid')
        self.assertEqual(chart_style.ranked_mean_style(twelve,runs)['width'],3.8)
        self.assertEqual(run_lines.mean_segments(twelve,runs)[0]['dash'],'dot')
        self.assertEqual(chart_style.ranked_mean_style(SIX,runs)['width'],2.)
        self.assertEqual(chart_style.ranked_mean_style(eighteen,runs)['width'],3.8)
        self.assertEqual(run_lines.mean_segments(ZERO,runs)[0]['dash'],'dot')
    def test_latest_can_roll_across_dates_without_being_today_zero_or_six(self):
        old='2026-12-13T12:00:00Z';new='2026-12-13T18:00:00Z'
        runs={old:[1.,2.],new:[3.,4.]}
        self.assertEqual(run_lines.mean_segments(new,runs)[0]['dash'],'solid')
        self.assertEqual(run_lines.mean_segments(old,runs)[0]['dash'],'dot')
        self.assertEqual(chart_style.ranked_mean_style(new,runs)['opacity'],1.)
    def test_generation_twelve_and_other_model_selection_keep_separate_style_order(self):
        data=historical_fixture();zero=data['issues']['eceps']['t00'];six=data['issues']['eceps']['t06']
        twelve=zero[:10]+'T12:00:00Z';data['runHistory']['runs'][twelve]=deepcopy(data['runHistory']['runs'][zero])
        for model in backend.MODELS:data['runHistory']['runs'][twelve]['models'][model]['issue']=twelve
        runs=data['runHistory']['runs'];selection={zero:{'eceps','gfsens'},six:{'eceps'},twelve:{'eceps'}}
        fig=history_charts.daily_chart(data,'UK',['eceps','gfsens'],runs,twelve,selection_map=selection)['figure']
        traces=[t for t in fig['data'] if t.get('meta',{}).get('meanLinePart')]
        ec=[t for t in traces if t['name'].startswith('EC ENS')]
        by_issue={t['meta']['issue']:t for t in ec}
        self.assertEqual([(by_issue[i]['line']['width'],by_issue[i]['line']['dash']) for i in (twelve,six,zero)],[(3.8,'solid'),(3.8,'dot'),(2.,'dot')])
        gfs=next(t for t in traces if t['name'].startswith('GFS ENS'))
        self.assertEqual((gfs['line']['width'],gfs['line']['dash']),(3.8,'solid'))
    def test_missing_points_remain_missing_and_zero_value_is_covered(self):
        runs={ZERO:[1.,None,3.,4.,5.],SIX:[0.,2.,None,4.,None]}
        parts=run_lines.mean_segments(ZERO,runs)
        self.assertEqual(parts[0]['values'],[1.,None,None,4.,None])
        self.assertTrue(all(p['values'][1] is None for p in parts))
        self.assertEqual(run_lines.mean_segments(SIX,runs)[0]['values'],runs[SIX])
        self.assertEqual([next((p['values'][i] for p in parts if p['values'][i] is not None),None) for i in range(5)],runs[ZERO])
    def test_generation_mean_parts_keep_one_legend_and_same_issue_hover(self):
        for metric in ('wind','solar'):
            data=historical_fixture();data['metric']=metric;runs=history_charts.history.usable_runs(data)
            zero=data['issues']['eceps']['t00'];six=data['issues']['eceps']['t06'];before=deepcopy(data)
            fig=history_charts.daily_chart(data,'UK',['eceps'],runs,six)['figure']
            z=[t for t in fig['data'] if t.get('meta',{}).get('issue')==zero]
            s=[t for t in fig['data'] if t.get('meta',{}).get('issue')==six]
            self.assertEqual([t['line']['dash'] for t in z],['dot','solid'])
            self.assertEqual(sum(bool(t.get('showlegend')) for t in z),1)
            self.assertEqual(s[0]['line']['dash'],'solid')
            self.assertTrue(all(zero[:10] in t['hovertemplate'] for t in z))
            self.assertEqual(data,before)

if __name__=='__main__':unittest.main()
