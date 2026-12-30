from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import charts
import selected_comparison as sc
import history_charts
from test_history import historical_fixture


def sample():
    data=historical_fixture()
    runs=data['runHistory']['runs']
    current=data['issues']['eceps']['t00'];six=data['issues']['eceps']['y06'];zero=data['issues']['eceps']['y00']
    for model in backend.MODELS:
        runs[six]['models'][model]['scopes']['UK']=[20.,20.]+[None]*12
    return data,{current:runs[current]},{six:runs[six],zero:runs[zero]},list(backend.MODELS),list(backend.MODELS)


class SelectedComparisonTests(unittest.TestCase):
    def test_unavailable_later_tenors_stay_on_axis_without_zero_bars(self):
        args=sample();data=args[0]
        for records in (args[1],args[2]):
            for record in records.values():
                for run in record['models'].values():
                    for scope,values in run['scopes'].items():run['scopes'][scope]=values[:5]+[None]*(len(values)-5)
        plan=sc.build(*args)
        names=[p['name'] for p in plan['products']]
        self.assertIn('WE+1',names);self.assertIn('Wk+2',names)
        for name in ('WE+1','Wk+2'):
            product=next(p for p in plan['products'] if p['name']==name)
            self.assertTrue(product['unavailable']);self.assertEqual(product['days'],[])
            self.assertEqual(sc.values(data,plan,'eceps','UK',product),(None,None,None))
        figures,_=sc.bars(data,'UK',plan)
        for item in figures.values():
            self.assertIn('WE+1',item['figure']['layout']['xaxis']['tickvals'])
            self.assertIn('Wk+2',item['figure']['layout']['xaxis']['tickvals'])
            for trace in item['figure']['data']:
                for name in ('WE+1','Wk+2'):self.assertIsNone(trace['y'][names.index(name)])
    def test_empty_country_still_keeps_all_tenor_axis_slots(self):
        args=sample();data=args[0];plan=sc.build(*args)
        for record in plan['runs'].values():
            for run in record['models'].values():run['scopes']['UK']=[None]*len(data['dates'])
        figures,_=sc.bars(data,'UK',plan)
        axis=figures['tenor-revisions']['figure']['layout']['xaxis']
        self.assertIn('WE+1',axis['tickvals']);self.assertIn('Wk+2',axis['tickvals'])
        self.assertEqual(axis['range'],[-.5,len(plan['products'])-.5])
    def test_summary_emoji_dots_keep_colour_in_plain_text_and_rich_copy(self):
        for change,arrow,color in ((1,'🟢','#16a34a'),(-1,'🔴','#dc2626'),(0,'⚪','#94a3b8')):
            plain,markup=history_charts.summary_marker(change)
            self.assertEqual(plain,arrow);self.assertIn(arrow,markup);self.assertIn(color,markup)
        args=sample();data=args[0];plan=sc.build(*args)
        row=next(row for row in sc.summary_lines(data,'UK',plan) if row['available'])
        self.assertTrue(row['text'].startswith('⬇ '))
        self.assertIn('#dc2626',row['html'])
        self.assertIn('down-arrow',row['html'])

    def test_summary_heading_reports_selected_ec_issue_and_mixed_references(self):
        args=sample();data=args[0];plan=sc.build(*args)
        self.assertEqual(sc.summary_heading(data,plan),
            'Wind update 🌬️ — 7 Dec, EC ENS UK 0z versus Fri 4 Dec 6z + Fri 4 Dec 0z:')
    def test_twelve_uses_same_day_six_then_zero_as_reference_without_filling_current(self):
        data=historical_fixture();zero=data['issues']['eceps']['t00'];six=data['issues']['eceps']['t06'];twelve=zero[:10]+'T12:00:00Z'
        record=deepcopy(data['runHistory']['runs'][zero])
        record['models']['eceps']['issue']=twelve
        record['models']['eceps']['scopes']={'UK':[8.]*14,'NWE':[80.]*14}
        data['runHistory']['runs'][twelve]=record
        selected={i:data['runHistory']['runs'][i] for i in (zero,six,twelve)}
        plan=sc.build(data,selected,{},['eceps'],[])
        self.assertEqual(plan['referenceSlots']['eceps'][:5],[six]*5)
        self.assertEqual(plan['referenceSlots']['eceps'][5:],[zero]*9)
        self.assertEqual(plan['currentSlots']['eceps'],[twelve]*14)
        data['metric']='solar'
        record['models']['eceps']['scopes']={'UK':[8.]*4+[None]*10,'NWE':[80.]*4+[None]*10}
        plan=sc.build(data,selected,{},['eceps'],[])
        week=next(r for r in sc.summary_lines(data,'UK',plan) if r['tenor']=='Wk+1')
        self.assertFalse(week['available']);self.assertIn('current EC ENS 12z coverage incomplete: Solar',week['text'])
        self.assertNotIn('reference incomplete',week['text'])
        self.assertTrue(all(i is None for i in plan['currentSlots']['eceps'][4:]))

    def test_summary_heading_uses_ec_anchor_not_newer_other_model(self):
        data=historical_fixture();runs=data['runHistory']['runs']
        zero=data['issues']['eceps']['t00'];six=data['issues']['eceps']['t06'];prior=data['issues']['eceps']['y00']
        chosen={zero:{'eceps'},six:{'gfsop'},prior:{'eceps'}}
        plan=sc.build(data,{i:runs[i] for i in chosen},{},list(backend.MODELS),[],selected_sources=chosen)
        self.assertEqual(sc.summary_heading(data,plan),
            'Wind update 🌬️ — 7 Dec, EC ENS UK 0z versus Fri 4 Dec 0z:')

    def test_summary_heading_handles_no_reference_or_disabled_ec(self):
        data=historical_fixture();issue=data['issues']['eceps']['t00'];runs={issue:data['runHistory']['runs'][issue]}
        plan=sc.build(data,runs,{},['eceps'],[])
        self.assertEqual(sc.summary_heading(data,plan),'Wind update 🌬️ — 7 Dec, EC ENS UK 0z versus reference unavailable:')
        plan=sc.build(data,runs,{},['gfsop'],[])
        self.assertEqual(sc.summary_heading(data,plan),'EC ENS summary')

    def six_sample(self):
        data=historical_fixture();runs=data['runHistory']['runs']
        six=data['issues']['eceps']['t06'];zero=data['issues']['eceps']['t00'];prior='2026-12-04T00:00:00Z'
        runs[prior]=deepcopy(runs[zero]);runs[prior]['date']='2026-12-04'
        for model,source in runs[prior]['models'].items():
            source['issue']=prior;source['scopes']['UK']=[9.]*14;source['scopes']['NWE']=[90.]*14
        return data,{six:runs[six]},{zero:runs[zero],prior:runs[prior]},list(backend.MODELS),list(backend.MODELS)

    def test_six_tail_uses_zero_vs_friday_zero_on_monday_not_zero_vs_itself(self):
        args=self.six_sample();data=args[0];plan=sc.build(*args)
        for model in backend.MODELS:
            self.assertEqual(plan['currentSlots'][model][:6],[data['issues']['eceps']['t06']]*5+[data['issues']['eceps']['t00']])
            self.assertEqual(plan['referenceSlots'][model][:6],[data['issues']['eceps']['t00']]*5+['2026-12-04T00:00:00Z'])
        week=next(p for p in plan['products'] if p['name']=='Wk+1')
        self.assertEqual(sc.values(data,plan,'eceps','UK',week),(5.,9.,-4.))
        row=next(r for r in sc.summary_lines(data,'UK',plan) if r['tenor']=='Wk+1')
        self.assertIn('not a 6z update',row['text'])
        self.assertIn('Fri 4 Dec 0z',row['text'])
        bal=next(p for p in plan['products'] if p['name']=='Bal-Wk')
        self.assertAlmostEqual(sc.values(data,plan,'eceps','UK',bal)[2],(5*1-4)/6)
        audit=sc.daily_audit(data,plan)
        tail=next(r for r in audit if r['Model']=='EC ENS' and r['Delivery']=='2026-12-13')
        self.assertTrue(tail['0z-backed tail'])
        self.assertEqual(tail['Current source'],'2026-12-07_0z')
        self.assertEqual(tail['Reference'],'2026-12-04_0z')

    def test_six_tail_needs_selected_support_and_does_not_fill_interior(self):
        data,comparison,refs,models,reference_models=self.six_sample()
        refs.pop('2026-12-04T00:00:00Z')
        plan=sc.build(data,comparison,refs,models,reference_models)
        self.assertIsNone(plan['referenceSlots']['eceps'][6])
        self.assertEqual(plan['currentSlots']['eceps'][6],data['issues']['eceps']['t00'])
        comparison[data['issues']['eceps']['t06']]['models']['eceps']['scopes']['UK'][1]=None
        plan=sc.build(data,comparison,refs,models,reference_models)
        self.assertIsNone(plan['currentSlots']['eceps'][1])

    def test_day_by_day_6z_then_0z_reference_for_all_selected_models(self):
        args=sample();data=args[0];plan=sc.build(*args)
        six=data['issues']['eceps']['y06'];zero=data['issues']['eceps']['y00']
        for model in backend.MODELS:
            self.assertEqual(plan['referenceSlots'][model][:3],[six,six,zero])
            product=next(p for p in plan['products'] if p['name']=='Bal-Wk')
            new,old,delta=sc.values(data,plan,model,'UK',product)
            self.assertEqual(new,5.)
            self.assertAlmostEqual(old,(20*2+10*4)/6)
            self.assertAlmostEqual(delta,5-(20*2+10*4)/6)
            self.assertIn('6z (2d)',sc.reference_mix(data,plan,model,product))
            self.assertIn('0z (4d)',sc.reference_mix(data,plan,model,product))
        charts,missing=sc.bars(data,'UK',plan)
        self.assertEqual(len(charts['tenor-revisions']['figure']['data']),len(backend.MODELS))
        self.assertFalse(missing)

    def test_revision_and_level_colors_match_by_model(self):
        args=sample();data=args[0];plan=sc.build(*args)
        bars,_=sc.bars(data,'UK',plan)
        for model in backend.MODELS:
            label=backend.MODELS[model]
            matching=[t for kind in ('tenor-levels','tenor-revisions') for t in bars[kind]['figure']['data'] if t['name'].startswith(label+' ·')]
            self.assertGreaterEqual(len(matching),3)
            self.assertTrue(all(t['marker']['color']==charts.COLORS[model] for t in matching))

    def test_short_series_full_hover_and_delta_label_headroom(self):
        args=sample();data=args[0];plan=sc.build(*args)
        bars,_=sc.bars(data,'UK',plan)
        for item in bars.values():
            for trace in item['figure']['data']:
                self.assertNotIn('2026-',trace['name'])
                self.assertNotIn('(by day)',trace['name'])
                self.assertNotIn('MAGMA · EC',trace['name'])
                self.assertIn(plan['anchor'],trace['hovertemplate'])
                self.assertEqual(trace['textfont']['size'],11)
                self.assertEqual(trace['constraintext'],'none')
                self.assertFalse(trace['cliponaxis'])
                lo,hi=item['figure']['layout']['yaxis']['range']
                self.assertTrue(all(lo<v<hi or v==0 for v in trace['y'] if v is not None))

    def test_anchor_is_latest_selected_not_latest_available(self):
        data,comparison,refs,models,reference_models=sample()
        plan=sc.build(data,{},refs,models,reference_models)
        self.assertEqual(plan['anchor'],data['issues']['eceps']['y06'])
        self.assertNotEqual(plan['anchor'],data['issues']['eceps']['t06'])
        self.assertTrue(all(slot==data['issues']['eceps']['y00'] for slot in plan['referenceSlots']['eceps'][:2]))

    def test_deselecting_6z_recomputes_revision_against_0z(self):
        data,comparison,refs,models,reference_models=sample()
        refs.pop(data['issues']['eceps']['y06'])
        plan=sc.build(data,comparison,refs,models,reference_models)
        bal=next(p for p in plan['products'] if p['name']=='Bal-Wk')
        self.assertEqual(sc.values(data,plan,'eceps','UK',bal)[2],-5.)
        self.assertTrue(all(s!=data['issues']['eceps']['y06'] for s in plan['referenceSlots']['eceps']))

    def test_auxiliary_missing_6z_uses_selected_0z_not_ec_values(self):
        data,comparison,refs,models,reference_models=sample()
        six=data['issues']['eceps']['y06'];zero=data['issues']['eceps']['y00']
        refs[six]['models']['magma']['scopes']['NWE'][0]=None
        plan=sc.build(data,comparison,refs,models,reference_models)
        self.assertEqual(plan['referenceSlots']['magma'][0],zero)
        self.assertEqual(plan['referenceSlots']['eceps'][0],six)

    def test_missing_current_is_never_filled_from_a_reference(self):
        args=sample();data,comparison=args[:2]
        source=next(iter(comparison.values()))
        source['models']['eceps']['scopes']['UK'][0]=None
        plan=sc.build(*args)
        self.assertIsNone(plan['referenceSlots']['eceps'][0])
        # Another selected model may still have that day; never fill EC with it.
        product=next(p for p in plan['products'] if data['dates'][0] in p['days'])
        self.assertIsNone(sc.values(data,plan,'eceps','UK',product)[0])

    def test_no_empty_revision_trace_or_reserved_slot_for_absent_model(self):
        data,comparison,refs,models,reference_models=sample()
        for source in refs.values():source['models']['gfsop']['issue']=None
        plan=sc.build(data,comparison,refs,models,reference_models)
        chart,missing=sc.bars(data,'UK',plan)
        self.assertEqual(len(chart['tenor-revisions']['figure']['data']),len(backend.MODELS)-1)
        self.assertTrue(any('GFS op' in msg for msg in missing))

    def test_single_selected_run_still_has_levels_but_no_invented_delta(self):
        data,comparison,refs,models,reference_models=sample()
        plan=sc.build(data,comparison,{},models,reference_models)
        charts,missing=sc.bars(data,'UK',plan)
        self.assertTrue(charts['tenor-levels']['figure']['data'])
        self.assertFalse(charts['tenor-revisions']['figure']['data'])
        self.assertTrue(missing)


if __name__=='__main__':unittest.main()
