"""Validated daily MW receipt view for wind pay-as-produced contracts only."""
from datetime import date, datetime, timedelta, timezone
import html
import math
import csv
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
from wind_charts import daily_tick, tenors


def delivery_hours(day):
    start=datetime.fromisoformat(day).replace(tzinfo=ZoneInfo('Europe/London'))
    end=start+timedelta(days=1)
    return (end.astimezone(timezone.utc)-start.astimezone(timezone.utc)).total_seconds()/3600


def rows(data):
    ppa=data.get('ppaReceipts')
    if not ppa:return [],[]
    if ppa['date']!=data['date']:raise ValueError('PPA snapshot date mismatch')
    if ppa.get('sourceTimezone','UTC') not in ('UTC','Etc/UTC'):
        raise ValueError('PPA SQL source timezone must be verified UTC')
    today=date.fromisoformat(data['date'])
    indexed={}
    for r in ppa['rows']:
        key=(r['day'],r['slot'])
        if key in indexed:raise ValueError('Duplicate PPA delivery-day/cycle')
        issue=datetime.fromisoformat(r['issue'].replace('Z','+00:00'))
        issue=issue.replace(tzinfo=timezone.utc) if issue.tzinfo is None else issue.astimezone(timezone.utc)
        expected_day=today if r['slot'].startswith('t') else today-timedelta(days=1)
        hour={'t00':0,'t06':6,'p18':18,'p12':12}[r['slot']]
        if issue.date()!=expected_day or issue.hour!=hour or issue.minute or issue.second:
            raise ValueError('PPA issue is not the exact required cycle')
        if not (today<date.fromisoformat(r['day'])<=today+timedelta(days=14)):
            raise ValueError('PPA delivery outside requested window')
        actual_hours=delivery_hours(r['day'])
        if r['hours']!=actual_hours:raise ValueError('PPA hours mismatch for UK delivery day')
        if r.get('mw') is not None and (not math.isfinite(r['mw']) or r['mw']<0):
            raise ValueError('Invalid PPA forecast MW')
        if r.get('mw') is not None and (r['completeSites']!=r['expectedSites'] or r['expectedSites']<=0
            or r['duplicatePeriods'] or r['duplicateContracts']):
            raise ValueError('Incomplete PPA portfolio labelled complete')
        indexed[key]=r
    result=[]
    comparisons=[('t00','reference'),('t00','p12')]
    if data.get('deliveryCycle')=='06':comparisons.append(('t06','t00'))
    for i in range(1,15):
        day=(today+timedelta(days=i)).isoformat()
        record={'day':day,'levels':{},'changes':{}}
        for slot in ('t00','p18','p12','t06'):
            record['levels'][slot]=indexed.get((day,slot),{}).get('mw')
        # Explicit user authorisation: whole-day 18z first, then whole-day 12z.
        # Never combine half-hours or pretend the 12z tail is an 18z forecast.
        reference_slot='p18' if record['levels']['p18'] is not None else 'p12' if record['levels']['p12'] is not None else None
        record['referenceSlot']=reference_slot
        record['levels']['reference']=record['levels'].get(reference_slot)
        for current,reference in comparisons:
            a,b=record['levels'][current],record['levels'][reference]
            actual_reference=reference_slot if reference=='reference' else reference
            ca,cb=indexed.get((day,current)),indexed.get((day,actual_reference))
            matched=ca and cb and ca['expectedSites']==cb['expectedSites'] and ca['hours']==cb['hours']
            record['changes'][current+'_vs_'+reference]=a-b if a is not None and b is not None and matched else None
        result.append(record)
    return result,comparisons


def tenor_rows(data):
    """Complete calendar tenors only; MW averages weighted by UK delivery hours."""
    daily,comparisons=rows(data)
    if not daily:return [],comparisons
    indexed={r['day']:r for r in daily}
    horizon=max(indexed)
    result=[]
    for name,start,end in tenors(data['date']):
        if start.isoformat()>horizon:continue
        days=[(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
        hours=[delivery_hours(d) for d in days]
        def weighted(group,key):
            values=[indexed.get(d,{}).get(group,{}).get(key) for d in days]
            if any(v is None for v in values):return None
            return sum(v*h for v,h in zip(values,hours))/sum(hours)
        levels={slot:weighted('levels',slot) for slot in ('t00','p18','p12','t06','reference')}
        changes={c+'_vs_'+r:weighted('changes',c+'_vs_'+r) for c,r in comparisons}
        complete={key:sum(indexed.get(d,{}).get('changes',{}).get(key) is not None for d in days)
                  for key in changes}
        cycles=[indexed.get(d,{}).get('referenceSlot') for d in days]
        mix={slot:cycles.count(slot) for slot in ('p18','p12') if slot in cycles}
        result.append({'tenor':name,'start':start.isoformat(),'end':end.isoformat(),
                       'days':len(days),'hours':sum(hours),'levels':levels,'changes':changes,
                       'referenceCycles':mix,'referenceComplete':all(c is not None for c in cycles),
                       'comparisonCompleteDays':complete})
    return result,comparisons


def tenor_section(data):
    records,comparisons=tenor_rows(data)
    if not records:return ''
    def fmt(v,signed=False):return 'Unavailable' if v is None else format(v,'+.1f' if signed else '.1f')
    headers=['Tenor / delivery','Reference source','Δ MW 0z vs reference','Δ MW 0z vs prior 12z']
    if data.get('deliveryCycle')=='06':headers.append('Δ MW 6z vs 0z')
    rendered=[]
    for r in records:
        mix=' + '.join(slot[1:]+'z ('+str(count)+'d)' for slot,count in r['referenceCycles'].items())
        if not r['referenceComplete']:mix='Incomplete: '+str(sum(r['referenceCycles'].values()))+'/'+str(r['days'])+' days'
        delivery=date.fromisoformat(r['start']).strftime('%d %b')+'–'+date.fromisoformat(r['end']).strftime('%d %b')
        values=[r['tenor']+' · '+delivery,mix or 'Unavailable']
        values += [fmt(r['changes'][c+'_vs_'+ref],True) for c,ref in comparisons]
        rendered.append('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in values)+'</tr>')
    from ppa_context import portfolio_header,backtest_html
    return '<section class="summary ppa ppa-tenors"><h2>Wind PPA changes · complete delivery tenors</h2>'+portfolio_header(data)+'<table><thead><tr>'+''.join('<th>'+html.escape(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(rendered)+'</tbody></table><p class="small">Changes are contracted Base-equivalent MW averages, weighted by actual UK delivery hours. Every day of the named tenor requires complete matching assets and settlement periods; partial weeks are unavailable. Bal-Wk and WE coincide on a Friday. Reference: prior-day 18z where a full day is covered, otherwise the full 12z day. No missing current or 6z day is filled from another run. Positive Δ is added forecast supply before trades, <b>not a confirmed change to net exposure or a prescribed hedge</b>.</p><p class="small">Asset/contract scenarios queried '+html.escape(data['ppaReceipts']['checkedAt'])+' UTC. These are total model changes unless curve/outage stability is separately verified; the saved current scenario parameter audit is retained.</p>'+backtest_html(data)+'</section>'


def section_legacy(data):
    records,comparisons=rows(data)
    if not records:
        return ('<section class="summary ppa"><h2>Wind PPA receipts · unavailable</h2><p>No verified same-date asset/contract snapshot attached. No national-wind scaling is substituted. Morning target: today 0z vs prior calendar day 18z, using 12z for whole days not fully covered by 18z; reference cycle must be identified per delivery day.</p></section>',[])
    ppa=data['ppaReceipts'];dates=[r['day'] for r in records]
    labels={'t00':'Today 0z','p18':'Previous day 18z','p12':'Previous day 12z','t06':'Today 6z',
            'reference':'Prior 18z / 12z-backed reference'}
    colors={'t00':'#2563eb','p18':'#f97316','p12':'#64748b','t06':'#8b5cf6','reference':'#f97316'}
    levels,revisions=go.Figure(),go.Figure()
    for slot in ('t00','reference','t06'):
        values=[r['levels'][slot] for r in records]
        if not any(v is not None for v in values):continue
        levels.add_trace(go.Scatter(x=dates,y=values,mode='lines+markers',name=labels[slot],connectgaps=False,
            customdata=[labels.get(r['referenceSlot'],'Unavailable') if slot=='reference' else labels[slot] for r in records],
            line={'color':colors[slot],'dash':'dash' if slot.startswith('p') else 'solid'},
            hovertemplate='%{x}<br>Contracted receipts: %{y:.1f} MW<br>Source: %{customdata}<extra>%{fullData.name}</extra>'))
    coverage=[]
    for current,reference in comparisons:
        key=current+'_vs_'+reference;values=[r['changes'][key] for r in records]
        days=[d for d,v in zip(dates,values) if v is not None]
        coverage.append(labels[current]+' vs '+labels[reference]+': '+
            (days[0]+'–'+days[-1]+f' ({len(days)} complete days)' if days else 'unavailable'))
        revisions.add_trace(go.Bar(x=dates,y=values,name=labels[current]+' vs '+labels[reference],
            customdata=[labels.get(r['referenceSlot'],'Unavailable') if reference=='reference' else labels[reference] for r in records],
            marker_color=colors[reference] if current=='t00' else colors[current],
            hovertemplate='%{x}<br>Receipt change: %{y:+.1f} MW<br>Reference: %{customdata}<extra>%{fullData.name}</extra>'))
    plots=[]
    for kind,fig,title,ytitle in [('levels',levels,'Expected pay-as-produced receipts','Contracted receipts (MW average)'),
            ('revisions',revisions,'Pay-as-produced forecast receipt changes','Receipt revision (MW average)')]:
        fig.update_layout(height=310,barmode='group',font={'family':'Arial','size':10},
            margin={'l':65,'r':10,'t':65,'b':60},legend={'orientation':'h','y':1.06},
            xaxis={'tickmode':'array','tickvals':dates,'ticktext':[daily_tick(d) for d in dates]},
            yaxis={'title':ytitle,'zeroline':True,'zerolinewidth':2},plot_bgcolor='#f8fafc')
        plots.append({'id':'ppa-daily-'+kind,'title':title,'figure':fig.to_plotly_json()})
    headers=['Delivery','0z receipts MW','Reference cycle','Reference MW','Δ MW vs reference','Δ MW vs prior 12z']
    if data.get('deliveryCycle')=='06':headers.append('Δ MW 6z vs 0z')
    table=[]
    def fmt(v,signed=False):return 'Unavailable' if v is None else format(v,'+.1f' if signed else '.1f')
    for record in records:
        values=[date.fromisoformat(record['day']).strftime('%a %d %b'),fmt(record['levels']['t00']),
                labels.get(record['referenceSlot'],'Unavailable'),fmt(record['levels']['reference'])]
        values += [fmt(record['changes'][c+'_vs_'+r],True) for c,r in comparisons]
        table.append('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in values)+'</tr>')
    changed=sum(x['changedPeriods'] for x in ppa.get('parameterChecks',[]))
    attribution=('Non-weather curve/outage parameters differ in '+str(changed)+' matched asset periods; revisions are total model changes, not isolated weather effects.' if changed else
        'Curve/outage parameter hashes match on the audited common intervals.' if ppa.get('parameterChecks') else
        'Curve/outage parameter stability is unverified; revisions are total model changes, not isolated weather effects.')
    generated=sorted({r['slot']+': '+str(r['generatedAt'])+' UTC' for r in ppa['rows'] if r.get('generatedAt')})
    section='<section class="summary ppa"><h2>Wind PPA receipts · 14-day delivery window</h2><p>Only active wind <b>pay_as_produced</b> contracts. Pay-as-forecast contracts and fixed base-load receipts are excluded; no double counting or national-wind elasticity.</p><table><thead><tr>'+''.join('<th>'+html.escape(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(table)+'</tbody></table><p class="small">'+html.escape('; '.join(coverage))+'. The primary reference uses a complete 18z day where available, otherwise the complete previous-day 12z day. The source cycle is identified for every date; this is a combined reference, not a full 18z forecast. No half-hour stitching. Days missing from both runs are unavailable, never zero or extrapolated.</p><p class="small">'+html.escape(attribution)+' Daily MW = contracted forecast energy divided by actual UK delivery-day hours (23/24/25); all settlement periods and all active assets required. The same delivery-day contractual shares are held fixed across scenarios.</p><p class="small">Positive Δ means additional expected supply before any trading offset, not a confirmed change to net exposure or a hedge recommendation. Previous calendar-day 18z/12z applies even over weekends; this operational comparison overrides the old Friday-only PPA baseline rule.</p><p class="small">Asset forecast generation: '+html.escape('; '.join(generated))+'. Queried '+html.escape(ppa['checkedAt'])+'. Database availability is not proof of incorporation into the exposure book.</p></section>'
    return section+tenor_section(data),plots


def section(data):
    from ppa_context import inventory_html
    if not data.get('ppaReceipts'):
        return '<section class="summary ppa"><h2>Wind PPA changes · unavailable</h2><p>No verified same-date asset/contract snapshot attached. No national-wind proxy is substituted.</p></section>',[]
    note='<p class="small">National UK wind revisions and contracted PPA revisions are different quantities: this site-level, allocation-weighted portfolio is not scaled from the national total. They can have opposite signs even on identical dates/cycles. Use the reference-source column: a tenor shown as 12z (2d) has no complete 18z reference.</p>'
    return tenor_section(data).replace('</table>','</table>'+note,1)+inventory_html(data),[]


def export_csv(data, path):
    records,_=rows(data)
    if not records:return
    flat=[dict(delivery=r['day'],reference_cycle=r['referenceSlot'],
               **{s+'_mw':v for s,v in r['levels'].items()},
               **{s+'_mw':v for s,v in r['changes'].items()}) for r in records]
    with path.open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=flat[0]);writer.writeheader();writer.writerows(flat)
    tenored,_=tenor_rows(data)
    tenor_flat=[dict(tenor=r['tenor'],start=r['start'],end=r['end'],days=r['days'],hours=r['hours'],
                    reference_18z_days=r['referenceCycles'].get('p18',0),
                    reference_12z_days=r['referenceCycles'].get('p12',0),
                    **{s+'_mw':v for s,v in r['levels'].items()},
                    **{s+'_mw':v for s,v in r['changes'].items()}) for r in tenored]
    if tenor_flat:
        with path.with_name(path.stem.replace('_daily','')+'_tenors.csv').open('w',newline='',encoding='utf-8') as file:
            writer=csv.DictWriter(file,fieldnames=tenor_flat[0]);writer.writeheader();writer.writerows(tenor_flat)
