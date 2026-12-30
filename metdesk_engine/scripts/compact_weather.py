"""EC-led report: one Slack/PDF summary, volume-aware regions, exceptions only."""
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import html
import json

import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from plotly.utils import PlotlyJSONEncoder
from capacity_weights import totals as capacity_totals, weighted_revision
from wind_reference import with_reference,prior_values,description as reference_description,relevant_tenors

from wind_charts import (figures, clock, daily_tick, label, revision_direction,
                         shade_weekends, tenors, tenor_mean, period_mean, whole_label,trim_daily_revisions,COLORS)


def primary_view(source):
    """EC charts and coverage must not disappear when an auxiliary model is missing."""
    view = dict(source)
    view['wind'] = dict(source['wind'], magma=source['wind']['eceps'])
    view['issues'] = dict(source['issues'], magma=source['issues']['eceps'])
    return view


def mean(source, slot, start, end):
    if slot=='previous':return period_mean(source['dates'],prior_values(source),start,end)
    return tenor_mean(primary_view(source),'eceps',slot,start,end)


def auxiliary_view(data, source, model, scope):
    if model=='magma':
        values = source.get('wind',{}).get('magma',{})
        issues = source.get('issues',{}).get('magma',{})
    else:
        gfs = data.get('crossChecks',{}).get('gfsop',{})
        values = gfs.get('scopes',{}).get(scope,{})
        issues = gfs.get('issues',{})
    # Identical EC horizon for the model revision comparison (not extra GFS tail).
    masked = {s:[v if e is not None else None for v,e in zip(
        values.get(s,[None]*len(data['dates'])),source['wind']['eceps'][s])]
        for s in source['wind']['eceps']}
    view = dict(source, wind={'eceps':masked,'magma':masked},
                issues={'eceps':issues,'magma':issues})
    return view


def selected_periods(data):
    data=with_reference(data);rows=[];blended=False
    for name,start,end in relevant_tenors(data):
        title=name.split(' (')[0]
        if title not in ('Bal-Wk','WE','Wk+1','WE+1'):continue
        current='t06' if data.get('deliveryCycle')=='06' else 't00'
        reference='t00' if current=='t06' else 'previous';qualifier=''
        level,old=mean(data,current,start,end),mean(data,reference,start,end)
        if current=='t06' and (level is None or old is None):
            current,reference='t00','previous';qualifier='earlier 0z baseline, not a 6z update'
            level,old=mean(data,current,start,end),mean(data,reference,start,end)
        if level is None or old is None:continue
        if current=='t06' and title=='Bal-Wk':
            covered=[day for day,v in zip(data['dates'],data['wind']['eceps']['t06']) if v is not None]
            if covered and covered[-1]<end.isoformat():qualifier='6z with 0z tail';blended=True
        change=level-old
        rows.append({'tenor':title,'delivery':f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}',
            'start':start,'end':end,'level':level,'change':change,'direction':revision_direction(change),
            'qualifier':qualifier,'current':current,'reference':reference,
            'referenceDescription':reference_description(data,start,end) if reference=='previous' else 'today 0z'})
    return {'rows':rows,'qualification':'Bal-Wk uses the preceding 0z tail beyond the shorter 6z horizon.' if blended else ''}


def model_checks(data, selected):
    """Three-way levels/revisions over identical tenors; no invented tolerance."""
    data=with_reference(data);rows=[]
    scopes={'UK':data, **({'NWE':next(iter(data['regions'].values()))} if data.get('regions') else {})}
    for scope,source in scopes.items():
        for row in selected:
            start,end=row['start'],row['end'];current,reference=row['current'],row['reference']
            ec_now,ec_old=mean(source,current,start,end),mean(source,reference,start,end)
            if ec_now is None or ec_old is None:
                continue
            values={'EC ENS':{'level':ec_now,'delta':ec_now-ec_old}}
            for key,name in [('magma','MAGMA'),('gfsop','GFS op')]:
                view=auxiliary_view(data,source,key,scope)
                now,old=mean(view,current,start,end),mean(view,reference,start,end)
                values[name]=None if now is None or old is None else {'level':now,'delta':now-old}
            available={m:v for m,v in values.items() if v is not None}
            signs={m:revision_direction(v['delta']) for m,v in available.items()}
            disagrees=[m for m in ('MAGMA','GFS op') if m in signs and signs[m]!=signs['EC ENS']]
            rows.append({'scope':scope,'tenor':row['tenor'],'delivery':row['delivery'],
                'current':current,'reference':reference,'values':values,'disagrees':disagrees,
                'threeWay':len(available)==3,'allAgree':len(available)==3 and len(set(signs.values()))==1,
                'auxiliariesAgree':signs.get('MAGMA')==signs.get('GFS op') if all(m in signs for m in ('MAGMA','GFS op')) else None})
    return rows


def delta_text(value):
    if revision_direction(value)=='unchanged':return 'unchanged'
    if abs(value)<.05:return ('up' if value>0 else 'down')+' <0.1 GW'
    return ('up ' if value>0 else 'down ')+whole_label(abs(value))+' GW'


def reference_label(data,row):
    if row['reference']!='previous':return 'vs today 0z'
    ref=date.fromisoformat(data['referenceDate']) if data.get('referenceDate') else None
    prefix=ref.strftime('%a ')+str(ref.day)+ref.strftime(' %b') if ref else 'prior reference day'
    return 'vs '+prefix+' '+row['referenceDescription'].replace('prior ','')


def fallback_comparisons(data):
    """Explicit dated 0z comparisons for the tail not covered by prior 6z."""
    if data.get('deliveryCycle')=='06':return []
    source=with_reference(data);groups=[]
    for day,slot,now in zip(source['dates'],source['referenceSlots'],source['wind']['eceps']['t00']):
        if slot!='y00' or now is None:continue
        current=date.fromisoformat(day)
        if groups and groups[-1][-1]+timedelta(days=1)==current:groups[-1].append(current)
        else:groups.append([current])
    result=[]
    for days in groups:
        start,end=days[0],days[-1]
        a,b=mean(source,'t00',start,end),mean(source,'y00',start,end)
        if a is None or b is None:continue
        delivery=f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
        result.append({'delivery':delivery,'level':a,'change':a-b,
            'referenceLabel':reference_label(source,{'reference':'previous','referenceDescription':'prior 0z'})})
    return result


def covered_week_comparisons(data):
    """User-approved partial Wk+1, explicitly dated, never a full-week delta."""
    source=with_reference(data);result=[]
    scopes=[source,*source.get('regions',{}).values()]
    for name,start,end in relevant_tenors(source):
        if name.split(' (')[0]!='Wk+1':continue
        if all(mean(s,'t00',start,end) is not None and mean(s,'y00',start,end) is not None for s in scopes):continue
        days=[];day=start
        while day<=end:
            if not all(mean(s,'t00',day,day) is not None and mean(s,'y00',day,day) is not None for s in scopes):break
            days.append(day);day+=timedelta(days=1)
        if not days:continue
        last=days[-1];a,b=mean(source,'t00',start,last),mean(source,'y00',start,last)
        result.append({'tenor':'Wk+1 covered','start':start,'end':last,
            'delivery':f'{start:%a} {start.day}–{last:%a} {last.day} {last:%b}' if start.month==last.month else f'{start:%a} {start.day} {start:%b}–{last:%a} {last.day} {last:%b}',
            'level':a,'change':a-b,'direction':revision_direction(a-b),'current':'t00','reference':'y00',
            'referenceDescription':'prior 0z','qualifier':('earlier 0z comparison, not a 6z update; ' if data.get('deliveryCycle')=='06' else '')+'partial Wk+1; flagged dates only',
            'referenceLabel':reference_label(source,{'reference':'previous','referenceDescription':'prior 0z'})})
    return result


def summary(data):
    data=with_reference(data)
    brief=selected_periods(data)
    covered=covered_week_comparisons(data)
    checks=model_checks(data,brief['rows'])
    reference='today 0z' if data.get('deliveryCycle')=='06' else 'prior 6z, with prior 0z for uncovered days'
    heading='Wind update :windgenerator: — '+str(date.fromisoformat(data['date']).day)+' '+date.fromisoformat(data['date']).strftime('%b')
    heading+=', EC ENS UK '+('6z' if data.get('deliveryCycle')=='06' else '0z')+' versus '+reference+':'
    lines=[]
    for row in brief['rows']:
        marker={'higher':':up-green: ','lower':':down-red: ','unchanged':''}[row['direction']]
        qualifier=' — '+row['qualifier'] if row['qualifier'] else ''
        lines.append(marker+row['tenor']+', '+row['delivery']+': '+whole_label(row['level'])+' GW, '+delta_text(row['change'])+' ('+reference_label(data,row)+')'+qualifier)
    for row in covered:
        marker={'higher':':up-green: ','lower':':down-red: ','unchanged':''}[row['direction']]
        lines.append(marker+row['tenor']+', '+row['delivery']+': '+whole_label(row['level'])+' GW, '+delta_text(row['change'])+' ('+row['referenceLabel']+') — '+row['qualifier'])
    fallback=fallback_comparisons(data)
    fallback_lines=['0z fallback · '+r['delivery']+': '+whole_label(r['level'])+' GW, '+delta_text(r['change'])+' ('+r['referenceLabel']+'; dates not covered by 6z, not a full-tenor substitute).' for r in fallback]
    groups={};missing=[]
    for item in checks:
        if item['disagrees']:
            key=(item['scope'],item['delivery'],item['current'],item['reference'],
                 tuple((m,v['delta']) for m,v in item['values'].items() if m=='EC ENS' or m in item['disagrees']))
            if key not in groups:groups[key]=dict(item,tenors=[])
            groups[key]['tenors'].append(item['tenor'])
        for name,value in item['values'].items():
            if value is None:missing.append(name+' '+item['scope']+' '+item['tenor'])
    alerts=list(groups.values());model_lines=[];slack_lines=[]
    for scope in ('UK','NWE'):
        scoped=[a for a in alerts if a['scope']==scope]
        if not scoped:continue
        model_lines.append(scope);slack_lines.append('*'+scope+'*')
        for alert in scoped:
            tenor=' / '.join(alert['tenors'])
            ec='EC ENS '+delta_text(alert['values']['EC ENS']['delta'])
            pieces=[m+' '+delta_text(alert['values'][m]['delta']) for m in alert['disagrees']]
            model_lines.append('• '+tenor+' ('+ec+'): '+ '; '.join(pieces)+'.')
            highlighted=['*'+m+' '+delta_text(alert['values'][m]['delta'])+'*' for m in alert['disagrees']]
            slack_lines.append('• '+tenor+' ('+ec+'): '+ '; '.join(highlighted)+'.')
    unavailable='Unavailable (not agreement): '+', '.join(missing)+'.' if missing else ''
    if unavailable:model_lines.append(unavailable);slack_lines.append(unavailable)
    model_text='\n'.join(model_lines)
    # Rest-of-NWE headline now calls out only a divergence from the UK EC story.
    regional_alerts={}
    nwe=next(iter(data.get('regions',{}).values()),None)
    if nwe:
        for row in brief['rows']:
            a,b=mean(nwe,row['current'],row['start'],row['end']),mean(nwe,row['reference'],row['start'],row['end'])
            if a is None or b is None:continue
            uk_direction=revision_direction(row['change']);nwe_direction=revision_direction(a-b)
            if uk_direction!=nwe_direction:
                regional_alerts.setdefault((uk_direction,nwe_direction,row['current'],row['reference']),[]).append(row['tenor'])
    rest=' '.join(' / '.join(names)+': UK '+u+'; NWE '+n+'.' for (u,n,_,_),names in regional_alerts.items())
    text=heading+'\n\n'+'\n'.join(lines)
    if fallback_lines:text+='\n\n'+'\n'.join(fallback_lines)
    if rest:text+='\n\nRest of NWE — divergence only: '+rest
    if model_text:text+='\n\nModel cross-check — discrepancies only:\n'+'\n'.join(slack_lines)
    policy='Morning comparison: today 0z vs '+data.get('referenceDate','prior reference day')+' 6z where available; prior 0z for uncovered days. Tenors can mix both references; the PDF table shows the mix.'
    text+='\n\n'+policy
    if brief['qualification']:text+='\n\n'+brief['qualification']
    return dict(brief,heading=heading,checks=checks,modelText=model_text,modelAlerts=alerts,
                modelUnavailable=unavailable,regional=rest,text=text,referencePolicy=policy,fallbackLines=fallback_lines,coveredRows=covered)


def regional_rows(data, brief):
    data=with_reference(data)
    nwe=next(iter(data.get('regions',{}).values()),None)
    if not nwe:return []
    rows=[]
    for row in brief['rows']:
        current,reference=row['current'],row['reference'];start,end=row['start'],row['end']
        u0,u1=mean(data,reference,start,end),mean(data,current,start,end)
        n0,n1=mean(nwe,reference,start,end),mean(nwe,current,start,end)
        if any(v is None for v in (u0,u1,n0,n1)):continue
        du,dn=u1-u0,n1-n0;denom=u0+n0
        item=dict(row,ukDelta=du,nweDelta=dn,ukReference=u0,nweReference=n0,
            ukPercent=100*du/u0 if u0 else None,nwePercent=100*dn/n0 if n0 else None,
            combinedDelta=du+dn,ukContributionPP=100*du/denom if denom else None,
            nweContributionPP=100*dn/denom if denom else None)
        item.update(weighted_revision(data,du,dn,u0,n0) or {})
        rows.append(item)
    return rows


def region_figures(data, brief):
    data=with_reference(data)
    nwe=next(iter(data.get('regions',{}).values()),None)
    if not nwe:return []
    current='t06' if data.get('deliveryCycle')=='06' else 't00'
    reference='t00' if current=='t06' else 'previous'
    daily=go.Figure();tenor=go.Figure();rows=regional_rows(data,brief)
    for scope,source,color in [('UK',data,'#2563eb'),('NWE ex-UK',nwe,'#f97316')]:
        old=prior_values(source) if reference=='previous' else source['wind']['eceps'][reference];new=source['wind']['eceps'][current]
        deltas=[a-b if a is not None and b is not None else None for a,b in zip(new,old)]
        daily.add_trace(go.Bar(x=data['dates'],y=deltas,name=scope,marker_color=color,
            hovertemplate='%{x}<br>Physical revision: %{y:+.2f} GW<extra>%{fullData.name}</extra>'))
        key='ukDelta' if scope=='UK' else 'nweDelta'
        tenor.add_trace(go.Bar(x=[r['tenor'] for r in rows],y=[r[key] for r in rows],name=scope,
            marker_color=color,customdata=[[r['delivery'],r['current'],r['reference']] for r in rows],
            hovertemplate='%{x} (%{customdata[0]})<br>Physical revision: %{y:+.2f} GW<br>%{customdata[1]} vs %{customdata[2]}<extra>%{fullData.name}</extra>'))
    result=[]
    for kind,fig in [('daily',daily),('tenor',tenor)]:
        fig.update_layout(height=310,barmode='group',font={'family':'Arial','size':11},
            margin={'l':60,'r':15,'t':65,'b':60},legend={'orientation':'h','y':1.08},
            yaxis={'title':'Wind revision (GW)','zeroline':True,'zerolinewidth':2},plot_bgcolor='#f8fafc')
        if kind=='daily':fig.update_xaxes(tickmode='array',tickvals=data['dates'],ticktext=[daily_tick(d) for d in data['dates']])
        result.append({'id':'regional-'+kind+'-impact','title':'EC ENS · UK vs NWE physical '+kind+' revisions',
             'figure':fig.to_plotly_json()})
    cap=capacity_totals(data)
    if cap:
        daily_weighted=[]
        for i,day in enumerate(data['dates']):
            u0,u1=(prior_values(data) if reference=='previous' else data['wind']['eceps'][reference])[i],data['wind']['eceps'][current][i]
            n0,n1=(prior_values(nwe) if reference=='previous' else nwe['wind']['eceps'][reference])[i],nwe['wind']['eceps'][current][i]
            daily_weighted.append(weighted_revision(data,u1-u0,n1-n0,u0,n0)
                                  if all(v is not None for v in (u0,u1,n0,n1)) else None)
        weighted_charts=[]
        for kind,values,x in [('daily',daily_weighted,data['dates']),('tenor',rows,[r['tenor'] for r in rows])]:
            fig=go.Figure()
            for scope,key,color in [('UK','ukCapacityWeightedPP','#2563eb'),('NWE ex-UK','nweCapacityWeightedPP','#f97316')]:
                fig.add_trace(go.Bar(x=x,y=[r.get(key) if r else None for r in values],name=scope,
                    marker_color=color,customdata=[[r.get('capacityWeightedLeader','Unavailable'),
                        r.get('current',current)+' vs '+r.get('reference',reference)] if r else ['Unavailable','Unavailable'] for r in values],
                    hovertemplate='%{x}<br>Capacity-weighted contribution: %{y:+.2f} pp<br>Larger absolute weighted revision: %{customdata[0]}<br>Comparison: %{customdata[1]}<extra>%{fullData.name}</extra>'))
            fig.update_layout(height=310,barmode='group',font={'family':'Arial','size':11},
                margin={'l':68,'r':15,'t':65,'b':60},legend={'orientation':'h','y':1.08},
                yaxis={'title':'Capacity-weighted revision (pp)','zeroline':True,'zerolinewidth':2},plot_bgcolor='#f8fafc')
            if kind=='daily':fig.update_xaxes(tickmode='array',tickvals=x,ticktext=[daily_tick(d) for d in x])
            weighted_charts.append({'id':'regional-'+kind+'-capacity-weighted',
                'title':'EC ENS · capacity-weighted '+kind+' relative revisions','figure':fig.to_plotly_json()})
        bound=max(.1,max((abs(y) for p in weighted_charts for trace in p['figure']['data'] for y in trace['y'] if y is not None),default=0)*1.15)
        for p in weighted_charts:p['figure']['layout']['yaxis']['range']=[-bound,bound]
        # Physical daily above weighted daily (left); physical tenor above weighted tenor (right).
        result=[result[0],weighted_charts[0],result[1],weighted_charts[1]]
    return result


def ppa_content(data):
    from ppa_report import section
    return section(data)


def display_tenors(data):
    covered={r['tenor'].replace(' covered',''):r for r in covered_week_comparisons(data)}
    result=[]
    for name,start,end in relevant_tenors(data):
        short=name.split(' (')[0];partial=covered.get(short)
        if partial:
            start,end=partial['start'],partial['end']
            name=short+' covered · '+f'{start.day}–{end.day} {end:%b}'
        result.append((name,start,end))
    return result


def ec_figures(data,contracts=None):
    """Keep raw forecast levels; replace obsolete 0z-vs-0z revision overlays."""
    charts=[p for p in figures(primary_view(data)) if p['id'].startswith('eceps-')]
    data=with_reference(data)
    dates=data['dates'];contracts=display_tenors(data) if contracts is None else contracts
    for chart in charts:
        if chart['id'].endswith('tenor-levels'):
            fig=go.Figure(layout=deepcopy(chart['figure']['layout']))
            fig.layout.annotations=()
            for slot in ('y00','y06','t00','t06'):
                if not data['issues']['eceps'].get(slot):continue
                values=[mean(data,slot,start,end) for _,start,end in contracts]
                if not any(v is not None for v in values):continue
                fig.add_trace(go.Bar(x=[t[0] for t in contracts],y=values,name=label(data,'eceps',slot),
                    marker_color=COLORS[slot],text=['' if v is None else whole_label(v) for v in values],
                    textposition='outside',textfont={'size':10},cliponaxis=False,
                    customdata=[[start.isoformat(),end.isoformat()] for _,start,end in contracts],
                    hovertemplate='%{x}<br>Delivery: %{customdata[0]} to %{customdata[1]}<br>Mean wind: %{y:.3f} GW<extra>%{fullData.name}</extra>'))
            categories=[t[0] for t in contracts]
            fig.update_xaxes(categoryarray=categories,tickvals=categories,ticktext=categories,range=[-.5,len(categories)-.5])
            fig.update_yaxes(autorange=True,range=None)
            chart['figure']=fig.to_plotly_json()
            continue
        if not chart['id'].endswith('revisions'):continue
        daily='daily-' in chart['id']
        fig=go.Figure(layout=deepcopy(chart['figure']['layout']))
        # Assignment clears inherited legacy annotations; update_layout([]) merges
        # rather than removes them and used to duplicate the new bar labels.
        fig.layout.annotations=()
        for current,reference,color,name in [('t00','previous','#2563eb','0z vs prior 6z / 0z reference'),
                ('t06','t00','#f97316','6z vs today 0z')]:
            if not data['issues']['eceps'].get(current):continue
            if daily:
                now=data['wind']['eceps'][current]
                old=prior_values(data) if reference=='previous' else data['wind']['eceps'][reference]
                values=[a-b if a is not None and b is not None else None for a,b in zip(now,old)]
                refs=[('prior '+s[1:]+'z' if s else 'Unavailable') for s in data['referenceSlots']] if reference=='previous' else ['today 0z']*len(dates)
                x=dates
            else:
                values=[];refs=[];x=[];bar_labels=[]
                for tenor,start,end in contracts:
                    a,b=mean(data,current,start,end),mean(data,reference,start,end)
                    values.append(a-b if a is not None and b is not None else None)
                    bar_labels.append(whole_label(a-b,True)+(f'<br><span style="font-size:9px;color:#94a3b8">({100*(a-b)/b:+.1f}%)</span>' if b>0 else '')
                                      if a is not None and b is not None else '')
                    refs.append(reference_description(data,start,end) if reference=='previous' else 'today 0z')
                    x.append(tenor)
            if not any(v is not None for v in values):continue
            fig.add_trace(go.Bar(x=x,y=values,name=name,marker_color=color,customdata=refs,
                text=None if daily else bar_labels,
                textposition='none' if daily else 'outside',textfont={'size':12},cliponaxis=False,
                hovertemplate='%{x}<br>Revision: %{y:+.3f} GW<br>Reference: %{customdata}<extra>%{fullData.name}</extra>'))
        fig.update_yaxes(autorange=True,range=None)
        if not daily:
            categories=[t[0] for t in contracts]
            fig.update_xaxes(categoryarray=categories,tickvals=categories,ticktext=categories,range=[-.5,len(categories)-.5])
        chart['figure']=fig.to_plotly_json()
        if daily:trim_daily_revisions(chart,dates)
        chart['caption']='Morning reference uses the prior 6z by delivery day, backed by prior 0z where unavailable. Both regions and all models use the same reference-day selection.'
    return charts


def model_matrix(data):
    """All three models and every named tenor starting within the 14-day window."""
    data=with_reference(data);records=[]
    scopes={'UK':data,**({'NWE':next(iter(data['regions'].values()))} if data.get('regions') else {})}
    for name,start,end in display_tenors(data):
        record={'tenor':name,'start':start.isoformat(),'end':end.isoformat(),
                'reference':reference_description(data,start,end),'scopes':{}}
        for scope,source in scopes.items():
            values={}
            for key,model in [('eceps','EC ENS'),('magma','MAGMA'),('gfsop','GFS op')]:
                view=source if key=='eceps' else auxiliary_view(data,source,key,scope)
                a,b=mean(view,'t00',start,end),mean(view,'previous',start,end)
                values[model]=a-b if a is not None and b is not None else None
            ec=values['EC ENS']
            record['scopes'][scope]={'revisions':values,'disagrees':[m for m,v in values.items()
                if m!='EC ENS' and ec is not None and v is not None and revision_direction(v)!=revision_direction(ec)]}
        records.append(record)
    return records


def matrix_html(data):
    records=model_matrix(data);headers=['<th>Region / model · Δ GW</th>'];refs=['<th>Prior-day reference</th>']
    for r in records:
        start,end=date.fromisoformat(r['start']),date.fromisoformat(r['end'])
        delivery=f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
        headers.append('<th>'+html.escape(r['tenor'])+'<br>'+html.escape(delivery)+'</th>')
        refs.append('<th class="reference-mix">'+html.escape(r['reference'])+'</th>')
    rendered=[]
    for scope in ('UK','NWE'):
        for model in ('EC ENS','MAGMA','GFS op'):
            css='ec-model-cell' if model=='EC ENS' else ''
            cells=['<td><b>'+scope+' · '+model+'</b></td>']
            for r in records:
                value=r['scopes'].get(scope,{}).get('revisions',{}).get(model)
                text='Unavailable' if value is None else (('+' if value>0 else '−')+'<0.1' if 1e-9<abs(value)<.05 else whole_label(value,True))
                direction=revision_direction(value) if value is not None else None
                marker='<span class="revision-dot revision-'+direction+'" aria-label="'+direction+'"></span> ' if direction else ''
                cells.append('<td>'+marker+html.escape(text)+'</td>')
            rendered.append('<tr class="'+css+'">'+''.join(cells)+'</tr>')
    return '<section class="summary model-matrix" id="model-revision-matrix"><h2>Morning 0z revisions · models by tenor</h2><table><thead><tr>'+''.join(headers)+'</tr><tr>'+''.join(refs)+'</tr></thead><tbody>'+''.join(rendered)+'</tbody></table><p class="small">Signed paired morning Δ GW. Wk+1: flagged dates only, identical current/reference coverage. Afternoon 6z-vs-0z is separate. Green/red dots mean higher/lower; grey means unchanged.</p></section>'


def regional_method_inline(data,regional):
    cap=capacity_totals(data)
    if not cap:return '<div class="regional-method">Verified installed-capacity weights unavailable.</div>'
    winners='; '.join(r['tenor']+': '+r['capacityWeightedLeader'] for r in regional if 'capacityWeightedLeader' in r)
    return '<div class="regional-method"><b>Methodology · capacity-weighted relative revision</b><p>ΔG = current − reference wind forecast (GW). Regional r = 100 × ΔG / reference GW. Weight w = regional installed wind MW / combined UK+NWE installed wind MW. Contribution c = r × w, displayed in <b>percentage points (pp)</b>; compare |c| to identify the larger weighted move. The two contributions sum to the capacity-weighted mean relative revision (%).</p><p>'+f'UK capacity {cap["UK"]:,.0f} MW / {cap["total"]:,.0f} MW → weight {100*cap["ukWeight"]:.2f}%; NWE {cap["NWE"]:,.0f} MW → {100*cap["nweWeight"]:.2f}%.'+' <b>Larger absolute weighted move:</b> '+html.escape(winners)+'.</p><p class="small">Source: WindEurope H1 2026, Table 2 p15, as of 30 June 2026. Dated external country-fleet weights, not a verified MetDesk model fleet or current December capacity. This is not combined-generation % change, capacity-factor change, or a price-impact estimate. Both regions use identical delivery dates and update references; longer tenors may be the explicitly earlier 0z comparison.</p></div>'


def capacity_method_html(data,regional):
    cap=capacity_totals(data)
    if not cap:return ''
    ref=data['capacityReference'];example=next((r for r in regional if 'ukCapacityWeightedPP' in r),None)
    worked=''
    if example:
        comparison='6z vs today 0z' if example['current']=='t06' else '0z vs '+example['referenceDescription']
        worked='<p><b>Worked example · '+html.escape(example['tenor']+' · '+comparison)+':</b> UK '+f'{example["ukPercent"]:+.2f}% × {100*cap["ukWeight"]:.2f}% = <b>{example["ukCapacityWeightedPP"]:+.2f} pp</b>; NWE {example["nwePercent"]:+.2f}% × {100*cap["nweWeight"]:.2f}% = <b>{example["nweCapacityWeightedPP"]:+.2f} pp</b>. Larger absolute capacity-weighted revision: <b>{example["capacityWeightedLeader"]}</b>.</p>'
    return '<section class="summary capacity-method"><h2>How the UK / NWE capacity-weighted change is calculated</h2><ol><li><b>Physical revision:</b> ΔG = current forecast GW − reference forecast GW, using the same delivery dates and update baseline in UK and NWE.</li><li><b>Relative revision:</b> r = 100 × ΔG / reference forecast GW. This is the ordinary regional percentage, before weighting.</li><li><b>Installed-capacity weight:</b> w = regional installed wind MW / (UK installed wind MW + six-country NWE installed wind MW). UK '+f'{cap["UK"]:,.0f} MW / {cap["total"]:,.0f} MW = {100*cap["ukWeight"]:.2f}%; NWE {cap["NWE"]:,.0f} MW / {cap["total"]:,.0f} MW = {100*cap["nweWeight"]:.2f}%.'+'</li><li><b>Capacity-weighted contribution:</b> c = r × w, displayed in <b>percentage points (pp)</b>. Compare |c UK| with |c NWE| to identify the larger capacity-weighted move. Adding the contributions gives the capacity-weighted mean relative revision (%).</li></ol>'+worked+'<p class="small">This is a capacity-weighted mean of regional forecast revisions, not the percentage change in combined generation, not ΔGW divided by installed capacity, and not a price-impact estimate. Capacity weights are fixed across forecasts so a changed forecast cannot change its own weight. Source: '+html.escape(ref['title'])+', as of '+html.escape(ref['asOf'])+'. '+html.escape(ref['scopeCaveat'])+'</p></section>'


def model_alert_html(brief):
    columns=[]
    for scope in ('UK','NWE'):
        alerts=[a for a in brief['modelAlerts'] if a['scope']==scope]
        if not alerts:continue
        items=[]
        for a in alerts:
            ec=delta_text(a['values']['EC ENS']['delta'])
            pieces=['<strong class="model-disagreement">'+html.escape(m+' '+delta_text(a['values'][m]['delta']))+'</strong>'
                    for m in a['disagrees']]
            qualifier=' · earlier 0z comparison' if a['current']=='t00' and '6z' in brief['heading'] else ''
            items.append('<li><b>'+html.escape(' / '.join(a['tenors']))+'</b><span class="alert-qualifier">'+html.escape(qualifier)+'</span>'+\
                         '<br><span class="ec-reference">EC ENS '+html.escape(ec)+' → </span>'+ '; '.join(pieces)+'</li>')
        columns.append('<div><h3>'+scope+'</h3><ul>'+''.join(items)+'</ul></div>')
    if not columns and not brief['modelUnavailable']:return ''
    return '<div class="model-alerts"><h3>Model cross-check — discrepancies only:</h3><div class="model-alerts-grid">'+''.join(columns)+\
        '</div>'+('<p class="small">'+html.escape(brief['modelUnavailable'])+'</p>' if brief['modelUnavailable'] else '')+'</div>'


def render(data):
    data=with_reference(data)
    brief=summary(data);plots=[]
    def card(p):
        return '<article class="card"><header><h2>'+html.escape(p['title'])+'</h2><button data-chart="'+p['id']+'">Expand</button></header><div id="'+p['id']+'"></div></article>'
    def block(identifier,title,items,extra=''):
        plots.extend(items)
        ordered=[items[i] for i in (0,2,1,3)] if len(items)==4 else items
        return '<section class="model-block" id="'+identifier+'"><h2 class="model-heading">'+title+'</h2>'+''.join(
            '<div class="chart-pair">'+''.join(card(p) for p in ordered[i:i+2])+'</div>' for i in range(0,len(ordered),2))+extra+'</section>'
    opening=[]
    for row in brief['rows']:
        opening.append('<p class="tenor-line"><span class="tldr-marker tldr-'+row['direction']+'"></span> '+
            html.escape(row['tenor']+', '+row['delivery']+': '+whole_label(row['level'])+' GW, ')+
            '<b class="tldr-change">'+html.escape(delta_text(row['change']))+'</b> '+html.escape('('+reference_label(data,row)+')')+(' — '+html.escape(row['qualifier']) if row['qualifier'] else '')+'</p>')
    for row in brief['coveredRows']:
        opening.append('<p class="tenor-line"><span class="tldr-marker tldr-'+row['direction']+'"></span> '+
            html.escape(row['tenor']+', '+row['delivery']+': '+whole_label(row['level'])+' GW, ')+
            '<b class="tldr-change">'+html.escape(delta_text(row['change']))+'</b> '+
            html.escape('('+row['referenceLabel']+') — '+row['qualifier'])+'</p>')
    opening.extend('<p class="small">'+html.escape(line)+'</p>' for line in brief['fallbackLines'])
    title=brief['heading'].replace(':windgenerator:','·')
    tldr='<section class="summary tldr" id="weather-tldr"><h2>'+html.escape(title)+'</h2>'+''.join(opening)+\
        ('<p><b>Rest of NWE — divergence only:</b> '+html.escape(brief['regional'])+'</p>' if brief['regional'] else '')+\
        '<p class="small">'+html.escape(brief['referencePolicy'])+'</p>'+\
        '</section>'
    matrix=matrix_html(data)
    from latest_models import figures as latest_figures
    latest_plots=latest_figures(data);plots.extend(latest_plots)
    latest=data.get('latestAuxiliary',{})
    latest_note=('Latest auxiliary retrieval '+clock(latest['retrievedAt'],True)+': '+
        '; '.join(('MAGMA '+clock(run['issue'],True)) if key=='magma' else 'GFS op '+run['issue'] for key,run in latest.get('models',{}).items())+
        '. EC is the saved report cycle. Lines are asynchronous latest levels, not the paired morning revisions above.' if latest.get('retrievedAt') else
        'Latest auxiliary snapshot unavailable; no latest-model agreement is inferred.')
    norm_note='Solid slate line: MetDesk seasonal norm. Averaging period and capacity adjustment are not specified by the supplier; not verified as a 5-, 10- or 30-year norm.'
    first_models='<section class="first-page-models"><div class="chart-pair">'+''.join(card(p) for p in latest_plots)+'</div><p class="small">'+html.escape(norm_note)+'</p><p class="small">'+html.escape(latest_note)+'</p></section>'
    # Only additional details: physical regional scale and periods not in the four Slack lines.
    rows=regional_rows(data,brief);details=[]
    for row in rows:
        contrib=(f' Capacity-weighted revision: UK {row["ukCapacityWeightedPP"]:+.2f} pp / NWE {row["nweCapacityWeightedPP"]:+.2f} pp. Larger absolute weighted change: <b>{row["capacityWeightedLeader"]}</b>.'
                 if 'ukCapacityWeightedPP' in row else ' Installed-capacity weights unavailable; no capacity-weighted percentage is inferred.')
        details.append('<li><b>'+html.escape(row['tenor'])+'</b>: '+f'NWE {row["nweDelta"]:+.1f} GW; UK + NWE combined {row["combinedDelta"]:+.1f} GW.'+contrib+'</li>')
    for name,start,end in tenors(data['date']):
        if name.split(' (')[0] in {r['tenor'] for r in brief['rows']}:continue
        a,b=mean(data,'t00',start,end),mean(data,'previous',start,end)
        if a is not None and b is not None:
            details.append('<li>'+html.escape(name)+f' · earlier 0z: UK {a:.1f} GW ({a-b:+.1f} GW).</li>')
    cap=capacity_totals(data)
    capacity_note=(f'Capacity weights: UK {cap["UK"]/1000:.3f} GW ({100*cap["ukWeight"]:.1f}%) / NWE ex-UK {cap["NWE"]/1000:.3f} GW ({100*cap["nweWeight"]:.1f}%), WindEurope H1 2026, as of '+data['capacityReference']['asOf']+'. '
                   'Weighted contribution (pp) = regional forecast revision (%) × regional share of installed capacity. Larger move is ranked by absolute weighted contribution; it is not a price-impact estimate.' if cap else
                   'Installed-capacity reference unavailable. Physical GW changes remain valid; no capacity-weighted percentage is fabricated.')
    additional='<section class="summary additional"><h2>Additional UK / NWE detail · physical volume and capacity weights</h2><ul>'+''.join(details)+'</ul><p class="small">'+html.escape(capacity_note)+'</p></section>'
    contracts=display_tenors(data)
    body=block('model-eceps','UK · EC ENS wind generation and revisions',ec_figures(data,contracts))
    for key,source in data.get('regions',{}).items():
        items=ec_figures(source,contracts)
        for p in items:p['id']=key+'-'+p['id'];p['title']='NWE · '+p['title']
        body+=block('model-'+key+'-eceps','NWE excluding UK · EC ENS wind generation and revisions',items)
    regional=region_figures(data,brief)
    if regional:body+=block('regional-impact','EC ENS · UK / NWE volume-aware comparison',regional,regional_method_inline(data,rows))
    ppa,ppa_plots=ppa_content(data)
    if ppa_plots:body+=block('ppa-charts','Wind PPA pay-as-produced receipts',ppa_plots)
    body+=ppa
    # Three-model evidence retained as a compact exception table, not full MAGMA/GFS chart sections.
    model_evidence=''
    pairing=[]
    for slot,pair in data.get('alignment',{}).get('pairs',{}).items():
        pairing.append('<li>'+html.escape(label(data,'eceps',slot))+': '+html.escape(pair.get('method','unavailable'))+' pairing → MAGMA '+clock(pair['magmaIssue'],True)+'.</li>')
    gfs=data.get('crossChecks',{}).get('gfsop',{})
    gfs_note='GFS op retrieved '+clock(gfs['retrievedAt'],True)+'. '+gfs.get('pairing','') if gfs.get('retrievedAt') else 'GFS op not present in this saved snapshot; not treated as model agreement.'
    timing='<section class="timing"><h2>Matched forecast timing</h2><p><b>Morning reference selection:</b> '+html.escape(brief['referencePolicy'])+' UK, NWE and every model use the same EC-selected daily reference slots; a missing auxiliary model is unavailable, not independently switched to another cycle. The existing Friday reference-day rule remains on weekend/Monday national-wind reports.</p><ul>'+''.join(pairing)+'</ul><p>'+html.escape(gfs_note)+'</p><p>MAGMA hourly snapshots are paired approximately to EC scheduled completion unless verified availability is supplied. GFS op uses the same nominal initialization cycle, not an asserted common publication time. Revision direction and level differences are distinct;agreement is not a confidence score.</p>'+model_evidence+\
        '<p>Bal-Wk alone may retain the corresponding 0z tail beyond the shorter 6z horizon. Other partial tenors are unavailable or explicitly earlier 0z comparisons. No missing country is zero. NWE excludes UK: IE, FR, DE, NL, BE, DK. Seasonal norm reference years and capacity adjustment are unspecified.</p></section>'
    if cap:
        ref=data['capacityReference']
        timing=timing.replace('</section>','<p><b>Installed-capacity reference:</b> <a href="'+html.escape(ref['source'],quote=True)+'">'+html.escape(ref['title'])+'</a>; as of '+html.escape(ref['asOf'])+', published '+html.escape(ref['publishedAt'])+'. '+html.escape(ref['scopeCaveat'])+' The weighting methodology is on the UK/NWE comparison page.</p></section>')
    from run_weather import STYLE
    css=STYLE+'''.tldr p{margin:7px 0}.tldr h2{font-size:19px}.tldr-marker{display:inline-block;width:9px;height:9px;border-radius:50%;background:#94a3b8}.tldr-higher{background:#16a34a}.tldr-lower{background:#dc2626}.small{font-size:11px;color:#64748b}table{width:100%;border-collapse:collapse;font-size:11px}td,th{padding:5px;border-bottom:1px solid #e2e8f0;text-align:right}td:first-child,th:first-child{text-align:left}.additional{font-size:12px}.additional h2{font-size:17px}.model-alerts{border-top:1px solid #cbd5e1;margin-top:8px;padding-top:5px}.model-alerts h3{margin:3px 0;font-size:1.05em}.model-alerts-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 20px}.model-alerts-grid ul{display:block!important;list-style:none;padding:0;margin:3px 0}.model-alerts-grid li{border-left:3px solid #dc2626;background:#fff7ed;margin:5px 0;padding:4px 7px;break-inside:avoid}.model-disagreement{color:#b91c1c}.ec-reference{color:#475569}'''
    css+='''.model-matrix{break-inside:avoid}.model-matrix h2{font-size:17px}.model-matrix .ec-model-cell{background:#eff6ff;color:#1d4ed8}.model-matrix .model-disagreement{background:#fff1f2;color:#b91c1c;font-weight:700}.model-matrix th{text-align:center}.model-matrix td{white-space:normal}.capacity-method{break-inside:avoid}.capacity-method h2{font-size:18px}.capacity-method li{margin:5px 0}.capacity-method p{margin:7px 0}@media print{.model-matrix{font-size:8pt;padding:4px 0;margin:0}.model-matrix h2{font-size:12pt}.model-matrix td,.model-matrix th{font-size:7.5pt;padding:3px 4px}.model-matrix .small{font-size:7pt;line-height:1.15}.capacity-method{font-size:9pt;line-height:1.3}.capacity-method .small{font-size:8pt}.calculation-details{break-before:page}.additional{font-size:8pt}}'''
    css+='''.revision-dot{display:inline-block;width:7px;height:7px;border-radius:50%;vertical-align:middle}.revision-higher{background:#16a34a}.revision-lower{background:#dc2626}.revision-unchanged{background:#94a3b8}'''
    for p in plots:
        p['figure']['layout'].setdefault('legend',{})['bgcolor']='rgba(0,0,0,0)'
        shade_weekends(p)
    encoded=json.dumps(plots,cls=PlotlyJSONEncoder,ensure_ascii=False).replace('</','<\\/')
    warnings=''.join('<p class="notice">'+html.escape(w)+'</p>' for w in data.get('warnings',[]))
    script='''const config={responsive:true,displaylogo:false};window.weatherReady=Promise.all(plots.map(p=>Plotly.newPlot(p.id,p.figure.data,p.figure.layout,config)));document.querySelectorAll('[data-chart]').forEach(b=>b.onclick=()=>{const p=plots.find(p=>p.id===b.dataset.chart);document.getElementById('zoom-dialog').showModal();Plotly.newPlot('expanded-plot',p.figure.data,{...p.figure.layout,height:650},config)});document.getElementById('close-zoom').onclick=()=>document.getElementById('zoom-dialog').close();'''
    supplement_meta=('<p>GFS revision snapshots retrieved '+html.escape(clock(gfs['retrievedAt'],True))+'</p>' if gfs.get('retrievedAt') else '')
    if data.get('ppaReceipts'):supplement_meta+='<p>PPA asset data queried '+html.escape(data['ppaReceipts']['checkedAt'])+' UTC</p>'
    if data.get('reportCompleteness')=='wind_complete_ppa_pending':
        supplement_meta+='<p><b>WIND-ONLY UPDATE · current 0z PPA forecast pending; unavailable deltas are not zero.</b></p>'
    css+='''.first-page-models .card h2{font-size:12px}.first-page-models .small{margin:3px 0}.reference-mix{font-weight:400;font-size:9px;color:#64748b}.regional-method{font-size:11px;line-height:1.25;border-top:1px solid #cbd5e1;padding-top:5px;margin-top:5px}.regional-method p{margin:4px 0}.regional-method .small{font-size:10px}.inventory-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.inventory-grid table{font-size:10px}.ppa-backtest{margin-top:12px;border-top:1px solid #cbd5e1;padding-top:5px}.ppa-backtest h3{margin:4px 0}.ppa-backtest p{margin:5px 0}@media print{.first-page-models{break-inside:avoid}.first-page-models .small{font-size:6.5pt;line-height:1.1}.first-page-models .card h2{font-size:8pt}.summary.ppa{font-size:9pt;line-height:1.25}.summary.ppa h2{font-size:15pt}.summary.ppa td,.summary.ppa th{font-size:8pt;padding:4px}.summary.ppa .small{font-size:8pt;line-height:1.2}.summary.ppa-inventory .small{font-size:7pt}.inventory-grid td,.inventory-grid th{font-size:7.5pt!important;padding:2px 3px!important}.inventory-grid{gap:15px}.regional-method{font-size:7.5pt}.regional-method .small{font-size:6.8pt}}'''
    source_timing='<section class="timing source-timing"><h2>Source retrieval audit</h2><p>Primary forecast retrieved '+html.escape(clock(data['retrievedAt'],True))+'</p>'+supplement_meta+'</section>'
    pending_banner='<p><b>WIND-ONLY UPDATE · current 0z PPA forecast pending; unavailable deltas are not zero.</b></p>' if data.get('reportCompleteness')=='wind_complete_ppa_pending' else ''
    if data.get('deliveryCycle')=='06' and data.get('ppaReceipts') and not any(r.get('slot')=='t06' and r.get('mw') is not None for r in data['ppaReceipts']['rows']):
        pending_banner='<p><b>6z national-wind update · PPA 6z asset forecasts unavailable at the query time; PPA 0z comparisons remain earlier data, not a 6z update.</b></p>'
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>MetDesk Weather | '+data['date']+'</title><style>'+css+'</style><script>'+get_plotlyjs().replace('</script','<\\/script')+'</script></head><body><div class="hero"><h1>MetDesk Weather · '+data['date']+'</h1>'+pending_banner+'</div><main>'+tldr+matrix+first_models+warnings+body+timing+source_timing+'<p class="footer">Forecast supply only; not net exposure after hedges or an instruction to trade.</p></main><dialog id="zoom-dialog"><button id="close-zoom">Close</button><div id="expanded-plot"></div></dialog><script>const plots='+encoded+';'+script+'</script></body></html>'
