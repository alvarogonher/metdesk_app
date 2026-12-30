"""Pure chart/tenor calculations for the standalone MetDesk weather skill."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import plotly.graph_objects as go

SLOTS = ('y00', 'y06', 't00', 't06')
COMPARISONS = (('t00', 'y00', '#2563eb'), ('t00', 'y06', '#94a3b8'),
               ('t06', 't00', '#f97316'))
COLORS = {'y00':'#cbd5e1', 'y06':'#64748b', 't00':'#2563eb', 't06':'#f97316','w00':'#8b5cf6'}
NAMES = {'eceps':'EC ENS', 'magma':'MAGMA'}
COUNTRY_COLORS={'GB_met_emb':'#2563eb','IE':'#14b8a6','FR':'#eab308','DE':'#f97316',
                'NL':'#ef4444','BE':'#06b6d4','DK':'#8b5cf6'}


def whole_label(value,signed=False):
    rounded=float(f'{float(value):.1f}')
    return f'{rounded:+.1f}' if signed and rounded else f'{abs(rounded) if rounded==0 else rounded:.1f}'


def daily_tick(value):
    day=date.fromisoformat(value)
    return f'{day.day} '+day.strftime('%b<br>%a')


def add_seasonal_norm(fig,data):
    normal=data.get('seasonalNorm')
    if not normal:return
    values=normal.get('values',[])
    if len(values)!=len(data['dates']):raise ValueError('Seasonal norm dates must align with forecasts')
    if not any(value is not None for value in values):return
    fig.add_trace(go.Scatter(x=data['dates'],y=values,name='MetDesk seasonal norm',mode='lines',
        connectgaps=False,line={'color':'#475569','width':2.5,'dash':'solid'},
        hovertemplate='<b>%{x}</b><br>MetDesk seasonal norm: <b>%{y:.1f} GW</b><br>Reference period and capacity adjustment unspecified<extra></extra>'))


def shade_weekends(chart):
    """Shade calendar weekends within this chart's actual visible daily range."""
    if 'daily-' not in chart['id']:return
    axis=chart['figure']['layout'].get('xaxis',{})
    dates=axis.get('tickvals',[])
    weekends=[date.fromisoformat(day) for day in dates if date.fromisoformat(day).weekday()>=5]
    blocks=[]
    for day in weekends:
        if blocks and day==blocks[-1][1]+timedelta(days=1):blocks[-1][1]=day
        else:blocks.append([day,day])
    shapes=chart['figure']['layout'].setdefault('shapes',[])
    for start,end in blocks:
        shapes.append({'type':'rect','xref':'x','yref':'paper','x0':(datetime.combine(start,datetime.min.time())-timedelta(hours=12)).isoformat(),
            'x1':(datetime.combine(end,datetime.min.time())+timedelta(hours=12)).isoformat(),
            'y0':0,'y1':1,'fillcolor':'#cbd5e1','opacity':.55,'line':{'width':0},'layer':'below'})


def trim_daily_revisions(chart,dates):
    valid={str(day)[:10] for trace in chart['figure']['data']
           for day,value in zip(trace.get('x',[]),trace.get('y',[])) if value is not None}
    if not valid:return
    shown=[day for day in dates if min(valid)<=day<=max(valid)]
    chart['figure']['layout']['xaxis'].update(tickvals=shown,ticktext=[daily_tick(day) for day in shown],
        range=[(datetime.fromisoformat(shown[0])-timedelta(hours=12)).isoformat(),
               (datetime.fromisoformat(shown[-1])+timedelta(hours=12)).isoformat()])
    values=[float(value) for trace in chart['figure']['data'] for value in trace.get('y',[]) if value is not None]
    low=min(0,min(values));high=max(0,max(values));padding=max(.3,(high-low)*.12)
    chart['figure']['layout']['yaxis']['range']=[low-padding,high+padding]


def chart_periods(data):
    return tenors(data['date'])


def tenor_mean(data,model,slot,start,end):
    """Bal-Wk 06Z update: retain its preceding 00Z forecast beyond its tail."""
    values=paired_values(data,model,slot)
    balance=next((c for c in tenors(data['date']) if c[0]=='Bal-Wk'),None)
    if slot in ('t06','y06') and balance and (start,end)==balance[1:]:
        baseline=slot[0]+'00'
        if not data['issues'][model].get(slot) or not data['issues'][model].get(baseline):return None
        covered=[day for day,value in zip(data['dates'],data['wind']['eceps'][slot]) if value is not None]
        if not covered or covered[0]>start.isoformat():return None
        old=paired_values(data,model,baseline)
        # Fill the short-horizon tail only; missing interior days stay missing.
        values=[old[i] if value is None and day>covered[-1] else value
                for i,(day,value) in enumerate(zip(data['dates'],values))]
    return period_mean(data['dates'],values,start,end)


def tenor_label(data,model,slot):
    return label(data,model,slot)


def timestamp(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def clock(value, dated=False):
    dt = timestamp(value).astimezone(ZoneInfo('Europe/London'))
    return dt.strftime('%d %b %Y %H:%M %Z' if dated else '%H:%M %Z')


def label(data, model, slot):
    issue = data['issues'][model].get(slot)
    if slot=='w00':
        reference=data['issues']['eceps'].get(slot)
        day=timestamp(reference).strftime('%a %d %b') if reference else 'Last working day'
        return day+' '+('00Z' if model=='eceps' else (clock(issue) if issue else 'unavailable')+' snapshot')
    day = 'Today' if slot.startswith('t') else 'Yesterday'
    if slot.startswith('y') and data.get('referenceMode')=='last_friday':
        reference=data['issues']['eceps'].get(slot)
        day=timestamp(reference).strftime('%a %d %b') if reference else 'Last Friday'
    if model == 'eceps':
        return day + ' ' + slot[1:] + 'Z'
    return day + ' ' + (clock(issue) if issue else 'unavailable') + ' snapshot'


def paired_values(data, model, slot):
    values = data['wind'][model][slot]
    other = 'magma' if model == 'eceps' else 'eceps'
    return [v if v is not None and o is not None else None
            for v,o in zip(values, data['wind'][other][slot])]


def tenors(report_date):
    today = date.fromisoformat(report_date)
    tomorrow = today + timedelta(days=1)
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    result = []
    if tomorrow <= sunday:
        result.append(('Bal-Wk', tomorrow, sunday))
    saturday = monday + timedelta(days=5)
    if saturday >= tomorrow:
        result.append((f'WE (WE{saturday.isocalendar().week})', saturday, sunday))
    for n in range(1,4):
        start = monday + timedelta(days=7*n)
        week = start.isocalendar().week
        result.extend([(f'Wk+{n} (Wk{week})', start, start+timedelta(days=6)),
                       (f'WE+{n} (WE{week})', start+timedelta(days=5), start+timedelta(days=6))])
    return result


def period_mean(dates, values, start, end):
    mapping = dict(zip(dates, values))
    selected = [mapping.get((start+timedelta(days=i)).isoformat())
                for i in range((end-start).days+1)]
    return sum(selected)/len(selected) if selected and all(v is not None for v in selected) else None


def timing(data, slot):
    pair = data['alignment']['pairs'].get(slot)
    if not pair:
        return 'Alignment unavailable'
    kind = 'Verified availability' if pair['method']=='actual' else 'Scheduled completion (approximate)'
    return f"{kind}: {clock(pair['anchor'],True)}; snapshot gap: {pair['gapMinutes']:g} min"


def model_agreement(data, current='t00', references=None):
    """Compare revision direction and levels over exactly matched complete tenors."""
    if references is None:
        references=('y00','y06')+(('w00',) if 'w00' in data['wind']['eceps'] else ())
    result=[]
    for name,start,end in tenors(data['date']):
        levels={m:tenor_mean(data,m,current,start,end) for m in NAMES}
        if any(v is None for v in levels.values()):
            continue
        comparisons=[]
        for reference in references:
            old={m:tenor_mean(data,m,reference,start,end) for m in NAMES}
            if any(v is None for v in old.values()):
                continue
            revisions={m:levels[m]-old[m] for m in NAMES}
            signs={m:0 if abs(v)<1e-9 else (1 if v>0 else -1) for m,v in revisions.items()}
            if signs['eceps']==signs['magma']:
                direction={-1:'both lower',0:'both unchanged',1:'both higher'}[signs['eceps']]
                agreement='Agree on direction — '+direction
            elif signs['eceps'] and signs['magma']:
                agreement='Disagree on direction — opposite revisions'
            else:
                agreement='Mixed — one model unchanged'
            comparisons.append({'reference':reference,'assessment':agreement,'revisions':revisions})
        result.append({'tenor':name,'start':start.isoformat(),'end':end.isoformat(),'levels':levels,
                       'levelGap':levels['eceps']-levels['magma'],'comparisons':comparisons})
    return result


def revision_direction(value):
    return 'higher' if value>1e-9 else 'lower' if value<-1e-9 else 'unchanged'


def regional_ec_comparison(uk,nwe,current='t00',reference='y00'):
    """Use matching periods; subtract UK only for legacy baskets containing it."""
    assert uk['dates']==nwe['dates'],'Regional comparison dates must align'
    result=[]
    for name,start,end in tenors(uk['date']):
        levels={scope:tenor_mean(source,'eceps',current,start,end) for scope,source in [('UK',uk),('NWE',nwe)]}
        old={scope:tenor_mean(source,'eceps',reference,start,end) for scope,source in [('UK',uk),('NWE',nwe)]}
        if any(value is None for value in [*levels.values(),*old.values()]):continue
        changes={scope:levels[scope]-old[scope] for scope in levels}
        includes_uk='GB_met_emb' in nwe.get('countryBasket',{'GB_met_emb':'UK'})
        rest=changes['NWE']-changes['UK'] if includes_uk else changes['NWE']
        u=revision_direction(changes['UK']);n=revision_direction(changes['NWE']);r=revision_direction(rest)
        if u==n and u==r and u!='unchanged':assessment=f'Both {u}; wider NWE move, not UK-only'
        elif u==n and u!='unchanged':assessment=f'Both {u} in total; NWE excluding UK is {r}'
        elif u==n:assessment='UK and NWE unchanged'
        elif u!='unchanged' and r!=u:assessment=f'UK {u}, NWE {n}; UK-specific relative to the wider basket'
        else:assessment=f'UK {u}, NWE {n}; no shared regional direction'
        result.append({'tenor':name,'levels':levels,'revisions':changes,'restNweRevision':rest,'assessment':assessment})
    return result


def slack_weather_summary(data):
    from compact_weather import summary
    return summary(data)['text']


def slack_weather_summary_legacy(data):
    """EC leads, UK/NWE direction next, MAGMA cross-check last."""
    current='t06' if data.get('deliveryCycle')=='06' else 't00'
    reference='t00' if current=='t06' else 'y00'
    ref=label(data,'eceps',reference).replace('00Z','0z').replace('06Z','6z')
    regions=data.get('regions',{})
    if not regions:return 'EC ENS regional comparison unavailable: NWE is not included.'
    nwe=next(iter(regions.values()));cross=regional_ec_comparison(data,nwe,current,reference)
    baseline=regional_ec_comparison(data,nwe,'t00','y00') if current=='t06' else cross
    selected=[];rows=[];checks=[]
    contracts=tenors(data['date'])
    for prefix in ('Bal-Wk','WE (','Wk+1','WE+1'):
        item=next((x for x in cross if x['tenor'].startswith(prefix)),None)
        run,old=current,reference;qualifier=''
        if item is None and current=='t06':
            item=next((x for x in baseline if x['tenor'].startswith(prefix)),None)
            run,old='t00','y00';qualifier=' [earlier 0z baseline, not a 6z update]'
        if item is None:continue
        selected.append(item)
        contract=next(c for c in contracts if c[0]==item['tenor']);start,end=contract[1:]
        delivery=f'{start.day} {start:%b}–{end.day} {end:%b}'
        title='This weekend' if prefix=='WE (' else prefix
        r=item['revisions'];levels=item['levels']
        rows.append(f'• {title} ({delivery}): UK {levels["UK"]:.1f} GW ({r["UK"]:+.1f} GW){qualifier}.')
        mg=[]
        for scope,source in [('UK',data),('NWE',nwe)]:
            actual=tenor_mean(source,'magma',run,start,end);previous=tenor_mean(source,'magma',old,start,end)
            if actual is None or previous is None:continue
            change=actual-previous;agrees=revision_direction(change)==revision_direction(r[scope])
            if scope=='UK':mg.append(f'UK {change:+.1f} GW ({"same" if agrees else "different"} direction)')
        if mg:checks.append(f'{title}: '+', '.join(mg)+'.')
    if not selected:return 'EC ENS regional comparison unavailable for matching coverage.'
    if all('wider NWE move' in x['assessment'] and revision_direction(x['revisions']['UK'])=='lower' for x in selected):
        assessment='Rest of NWE: EC ENS also cuts wind outside the UK across these periods—a wider regional downgrade, not UK-only.'
    elif all('wider NWE move' in x['assessment'] and revision_direction(x['revisions']['UK'])=='higher' for x in selected):
        assessment='Rest of NWE: EC ENS also raises wind outside the UK across these periods—a wider regional upgrade, not UK-only.'
    else:assessment='Rest of NWE: '+ '; '.join(x['tenor']+' '+revision_direction(x['restNweRevision']) for x in selected)+'.'
    text=f'EC ENS — UK forecast levels; changes versus {ref}:\n'+'\n'.join(rows)+'\n\n'+assessment
    if checks:text+='\n\nMAGMA UK cross-check:\n'+'\n'.join(checks)
    if current=='t06':text+='\nBal-Wk uses the 0z baseline beyond the shorter 6z horizon; uncovered longer tenors retain their explicitly labelled earlier 0z comparison.'
    return text


def weather_tldr(data):
    """PDF/HTML opening brief; UK figures, qualitative ex-UK NWE, then MAGMA."""
    current='t06' if data.get('deliveryCycle')=='06' else 't00'
    reference='t00' if current=='t06' else 'y00'
    regions=data.get('regions',{});nwe=next(iter(regions.values()),None)
    rows=[];regional={'follows':[],'diverges':[]};agreement={'supports':[],'differs':[]};blended=False
    for prefix,title in [('Bal-Wk','Bal-Wk'),('WE (','WE'),('Wk+1','Wk+1'),('WE+1','WE+1')]:
        contract=next((c for c in tenors(data['date']) if c[0].startswith(prefix)),None)
        if not contract:continue
        name,start,end=contract;run,old=current,reference;qualifier=''
        level=tenor_mean(data,'eceps',run,start,end);previous=tenor_mean(data,'eceps',old,start,end)
        if (level is None or previous is None) and current=='t06':
            run,old='t00','y00';qualifier='earlier 0z baseline, not a 6z update'
            level=tenor_mean(data,'eceps',run,start,end);previous=tenor_mean(data,'eceps',old,start,end)
        if level is None or previous is None:continue
        change=level-previous
        if run=='t06' and name=='Bal-Wk':
            covered=[d for d,v in zip(data['dates'],paired_values(data,'eceps',run)) if v is not None]
            if covered and covered[-1]<end.isoformat():
                qualifier='6z with 0z tail';blended=True
        rows.append({'tenor':title,'delivery':f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}',
            'level':level,'change':change,'direction':revision_direction(change),'qualifier':qualifier,'current':run,'reference':old})
        if nwe:
            cross=next((r for r in regional_ec_comparison(data,nwe,run,old) if r['tenor']==name),None)
            if cross:
                uk_direction=revision_direction(change);nwe_direction=revision_direction(cross['restNweRevision'])
                if uk_direction==nwe_direction:regional['follows'].append(title+' (both '+uk_direction+')')
                else:regional['diverges'].append(title+' (UK '+uk_direction+'; rest of NWE '+nwe_direction+')')
        magma=tenor_mean(data,'magma',run,start,end);magma_old=tenor_mean(data,'magma',old,start,end)
        if magma is not None and magma_old is not None:
            group='supports' if revision_direction(magma-magma_old)==revision_direction(change) else 'differs'
            agreement[group].append(title)
    rest=[]
    if regional['follows']:rest.append('Follows the UK direction for '+', '.join(regional['follows'])+'.')
    if regional['diverges']:rest.append('Diverges for '+', '.join(regional['diverges'])+'.')
    checks=[]
    if agreement['supports']:checks.append('supports the EC ENS UK revision direction for '+', '.join(agreement['supports']))
    if agreement['differs']:checks.append('differs in revision direction for '+', '.join(agreement['differs']))
    return {'heading':'EC ENS UK '+('6z vs today’s 0z' if current=='t06' else '0z vs '+label(data,'eceps',reference)),
        'rows':rows,'regional':' '.join(rest) if rest else 'Matching regional comparison unavailable.',
        'magma':'; '.join(checks)+'.' if checks else 'Matching model comparison unavailable.',
        'qualification':'Bal-Wk uses the preceding 0z baseline beyond the shorter 6z horizon; longer tenors are labelled earlier 0z where necessary.' if blended else ''}


def figures(data):
    result = []
    dates = data['dates']
    contracts = chart_periods(data)
    slots=SLOTS+(('w00',) if 'w00' in data['wind']['eceps'] else ())
    comparisons=COMPARISONS+((('t00','w00','#8b5cf6'),) if 'w00' in slots else ())
    for model in NAMES:
        runs = {slot:paired_values(data,model,slot) for slot in slots}
        means = {slot:{name:tenor_mean(data,model,slot,start,end) for name,start,end in contracts}
                 for slot,values in runs.items()}
        visible = [c for c in contracts if any(means[s][c[0]] is not None for s in slots)]
        revisions, levels, tenor_revisions, tenor_levels = (go.Figure() for _ in range(4))
        for current,reference,color in comparisons:
            current_issue = data['issues'][model].get(current)
            reference_issue = data['issues'][model].get(reference)
            if not current_issue or not reference_issue:
                continue
            reference_label=label(data,model,reference)
            dated_reference=reference=='w00' or (reference.startswith('y') and data.get('referenceMode')=='last_friday')
            name = label(data,model,current)+' vs '+(reference_label if dated_reference else reference_label[0].lower()+reference_label[1:])
            valid = [(day,a,b) for day,a,b in zip(dates,runs[current],runs[reference])
                     if a is not None and b is not None]
            hover = ('<b>%{x}</b><br>Revision: <b>%{customdata[0]} GW</b><br>'
                     'Current: %{customdata[1]:.3f} GW; reference: %{customdata[2]:.3f} GW<br>'
                     'Current issue/snapshot: %{customdata[3]}<br>Reference: %{customdata[4]}<br>'
                     '%{customdata[5]}<br>%{customdata[6]}<extra>%{fullData.name}</extra>')
            if valid:
                revisions.add_trace(go.Bar(x=[v[0] for v in valid],y=[v[1]-v[2] for v in valid],
                    name=name,marker_color=color,
                    customdata=[[f'{a-b:+.3f}',a,b,clock(current_issue,True),clock(reference_issue,True),
                                 timing(data,current),timing(data,reference)] for _,a,b in valid],
                    hovertemplate=hover))
            valid_tenors = [(c,means[current][c[0]],means[reference][c[0]]) for c in visible
                            if means[current][c[0]] is not None and means[reference][c[0]] is not None]
            if valid_tenors:
                tenor_revisions.add_trace(go.Bar(x=[c[0] for c,_,_ in valid_tenors],
                    y=[a-b for _,a,b in valid_tenors],
                    name=tenor_label(data,model,current)+' vs '+tenor_label(data,model,reference),marker_color=color,
                    customdata=[[f'{a-b:+.3f}',a,b,clock(current_issue,True),clock(reference_issue,True),
                                 timing(data,current),timing(data,reference),c[1].isoformat(),c[2].isoformat()]
                                for c,a,b in valid_tenors],
                    hovertemplate=hover.replace('<br>Revision:', '<br>Delivery: %{customdata[7]} to %{customdata[8]}<br>Revision:')))
        for slot in slots:
            issue = data['issues'][model].get(slot)
            if not issue:
                continue
            valid = [(day,v) for day,v in zip(dates,runs[slot]) if v is not None]
            hover = ('<b>%{x}</b><br>Mean wind generation: <b>%{y:.3f} GW</b><br>'
                     'Issue/snapshot: %{customdata[0]}<br>%{customdata[1]}'
                     '<extra>%{fullData.name}</extra>')
            if valid:
                levels.add_trace(go.Scatter(x=[d for d,_ in valid],y=[v for _,v in valid],
                    mode='lines+markers',name=label(data,model,slot),
                    line={'color':COLORS[slot],'dash':'dash' if slot.startswith(('y','w')) else 'solid'},
                    marker={'size':5},customdata=[[clock(issue,True),timing(data,slot)] for _ in valid],
                    hovertemplate=hover))
            valid_tenors = [(c,means[slot][c[0]]) for c in visible if means[slot][c[0]] is not None]
            if valid_tenors:
                tenor_levels.add_trace(go.Bar(x=[c[0] for c,_ in valid_tenors],y=[v for _,v in valid_tenors],
                    name=tenor_label(data,model,slot),marker_color=COLORS[slot],
                    customdata=[[clock(issue,True),timing(data,slot),c[1].isoformat(),c[2].isoformat()]
                                for c,_ in valid_tenors],
                    hovertemplate=hover.replace('<br>Mean wind', '<br>Delivery: %{customdata[2]} to %{customdata[3]}<br>Mean wind')))
        add_seasonal_norm(levels,data)
        for fig,key,title,ytitle,by_tenor in [
                (levels,'daily-levels','daily wind generation','Wind generation (GW)',False),
                (revisions,'daily-revisions','daily wind revisions','Wind revision (GW)',False),
                (tenor_levels,'tenor-levels','levels by tenor','Mean wind generation (GW)',True),
                (tenor_revisions,'tenor-revisions','revisions by tenor','Mean wind revision (GW)',True)]:
            fig.update_layout(height=370,margin={'l':58,'r':16,'t':72,'b':60},
                paper_bgcolor='white',plot_bgcolor='#f8fafc',
                font={'family':'Arial, sans-serif','size':10,'color':'#475569'},
                showlegend=True,legend={'orientation':'h','yanchor':'bottom','y':1.02,'x':0,'font':{'size':10}},
                hoverlabel={'bgcolor':'white','font_size':13},hovermode='closest',dragmode='zoom',
                barmode='group',bargap=.25,
                xaxis={'title':None,'type':'category','showgrid':False,
                       'categoryorder':'array','categoryarray':[c[0] for c in visible] if by_tenor else dates},
                yaxis={'title':ytitle,'gridcolor':'#e2e8f0','zeroline':True,'zerolinecolor':'#64748b','tickformat':'.1f'})
            if not by_tenor:
                fig.update_xaxes(type='date',tickmode='array',tickvals=dates,tickangle=0,
                                 range=[(datetime.fromisoformat(dates[0])-timedelta(hours=12)).isoformat(),
                                        (datetime.fromisoformat(dates[-1])+timedelta(hours=12)).isoformat()],
                                 tickfont={'size':9},
                                  ticktext=[daily_tick(d) for d in dates])
            else:
                categories=[c[0] for c in visible]
                for trace in fig.data:
                    # Keep the same tenor slots in level/revision panels. A
                    # missing reference is a blank bar, never a zero revision.
                    missing=[c for c in categories if c not in trace.x]
                    if missing:
                        trace.x=list(trace.x)+missing
                        trace.y=list(trace.y)+[None]*len(missing)
                        trace.customdata=list(trace.customdata)+[None]*len(missing)
                    trace.showlegend=True
                    trace.text=['' if v is None else whole_label(v,key=='tenor-revisions') for v in trace.y]
                    if key=='tenor-revisions':
                        labels=list(trace.text)
                        for i,row in enumerate(trace.customdata):
                            if row is not None and row[2]>0 and trace.y[i] is not None:
                                labels[i]+=f'<br><span style="font-size:9px;color:#94a3b8">({100*(row[1]-row[2])/row[2]:+.1f}%)</span>'
                        trace.text=labels
                    trace.textposition='outside'
                    trace.textfont={'size':12 if key=='tenor-revisions' else 10,'color':'#334155'}
                    if key=='tenor-revisions':trace.constraintext='none'
                    trace.cliponaxis=False
                fig.update_xaxes(tickmode='array',tickvals=categories,ticktext=categories,
                                 range=[-.5,len(categories)-.5],tickangle=0)
                values=[float(v) for trace in fig.data for v in trace.y if v is not None]
                if values:
                    low=min(0,min(values));high=max(0,max(values))
                    padding=max(.4,(high-low)*.5) if key=='tenor-revisions' else max(.12,(high-low)*.14)
                    fig.update_yaxes(range=[low-padding if key=='tenor-revisions' else 0,high+padding])
                    if key=='tenor-revisions':
                        span=max(.1,high-low);count=len(fig.data)
                        placed={}
                        for group,trace in enumerate(fig.data):
                            trace.textposition='none'
                            for category,value,text in zip(trace.x,trace.y,trace.text):
                                if value is None or not text:continue
                                near_zero=-span*.1<value<0
                                negative=value<0 and not near_zero
                                shift=4
                                for old,old_shift,old_negative in placed.get(category,[]):
                                    if negative==old_negative and abs(value-old)<span*.15:
                                        shift=max(shift,old_shift+30)
                                placed.setdefault(category,[]).append((value,shift,negative))
                                fig.add_annotation(x=categories.index(category)+(group-(count-1)/2)*(.75/count),
                                    y=value,xref='x',yref='y',text=text,showarrow=False,font={'size':12,'color':'#334155'},
                                    yanchor='top' if negative else 'bottom',yshift=-shift if negative else shift)
                        if any(negative and shift>4 for rows in placed.values() for _,shift,negative in rows):
                            fig.update_yaxes(range=[low-max(.5,span*1.2),high+max(.4,span*.35)])
            if not fig.data:
                fig.add_annotation(text='No verified paired data available for this view',
                                   x=.5,y=.5,xref='paper',yref='paper',showarrow=False)
            result.append({'id':model+'-'+key,'title':NAMES[model]+' · '+title,'figure':fig.to_plotly_json()})
    for chart in result:
        if chart['id'].endswith('daily-revisions'):
            trim_daily_revisions(chart,dates)
            if data.get('countryBasket'):
                chart['caption']='Regional total revisions in GW; one bar per run comparison. No country breakdown.'
    return result


def country_values(data,model,slot,code):
    raw=data['countryRuns'][code][model].get(slot)
    values=raw['values'] if raw else [None]*len(data['dates'])
    mask=paired_values(data,model,slot)
    return [v if mask[i] is not None else None for i,v in enumerate(values)]


def stack_countries(chart,data):
    """Grouped stacks: one bar per forecast/comparison, colours identify countries."""
    original=go.Figure(chart['figure']);model=chart['id'].split('-')[0]
    tenor='tenor-' in chart['id'];revision=chart['id'].endswith('revisions')
    dates=data['dates'];contracts={c[0]:c for c in chart_periods(data)}
    x=list(original.layout.xaxis.tickvals) if tenor else dates
    groups=[]
    if revision:
        for current,reference,color in COMPARISONS:
            if not data['issues'][model].get(current) or not data['issues'][model].get(reference):continue
            groups.append((current+'-'+reference,current,reference,color))
    else:
        groups=[(s,s,None,COLORS[s]) for s in SLOTS if data['issues'][model].get(s)]
    fig=go.Figure(layout=original.layout);shown=set();group_labels=[];boundaries={}
    for group,current,reference,_ in groups:
        current_total=paired_values(data,model,current)
        reference_total=paired_values(data,model,reference) if reference else None
        valid=[]
        for i,item in enumerate(x):
            if tenor:
                _,start,end=contracts[item]
                a=period_mean(dates,current_total,start,end)
                b=period_mean(dates,reference_total,start,end) if reference else None
            else:
                a=current_total[i];b=reference_total[i] if reference else None
            valid.append(a is not None and (reference is None or b is not None))
        if not any(valid):continue
        current_label=label(data,model,current)
        description=current_label+(' vs '+label(data,model,reference) if reference else '')
        group_labels.append(description)
        opacity=({'y00':.55,'y06':.75}.get(current,1) if not revision else .7 if reference=='y06' else 1)
        for code,name in data['countryBasket'].items():
            a=country_values(data,model,current,code)
            b=country_values(data,model,reference,code) if reference else None
            y=[];custom=[]
            for i,item in enumerate(x):
                if not valid[i]:y.append(None);custom.append(None);continue
                if tenor:
                    _,start,end=contracts[item]
                    av=period_mean(dates,a,start,end);bv=period_mean(dates,b,start,end) if reference else None
                else:
                    av=a[i];bv=b[i] if reference else None
                value=av-bv if reference else av
                y.append(value);custom.append([description,av,bv if reference else 0,name])
                cell=boundaries.setdefault((group,item),{'positive':0.0,'negative':0.0,'net':0.0})
                cell['net']+=value
                cell['positive' if value>=0 else 'negative']+=value
            fig.add_trace(go.Bar(x=x,y=y,name=name,legendgroup='country-'+code,
                showlegend=code not in shown,offsetgroup=group,alignmentgroup='NWE',
                marker={'color':COUNTRY_COLORS[code]},opacity=opacity,customdata=custom,
                hovertemplate=('<b>%{x}</b><br>%{customdata[0]}<br>Country: %{customdata[3]}<br>'
                               +('Country revision: <b>%{y:+.3f} GW</b><br>Current: %{customdata[1]:.3f} GW; reference: %{customdata[2]:.3f} GW'
                                 if revision else 'Country wind: <b>%{y:.3f} GW</b>')+'<extra></extra>')))
            shown.add(code)
    fig.update_layout(barmode='relative',bargap=.25,bargroupgap=0,margin={'l':58,'r':62,'t':96,'b':62})
    if boundaries:
        extreme=max(max(abs(c['positive']),abs(c['negative'])) for c in boundaries.values())
        bound=max(.5,extreme*1.18)
        fig.update_yaxes(range=[-bound,bound] if revision else [0,bound])
    if tenor or revision:
        active_groups=list(dict.fromkeys(g for g,_ in boundaries))
        count=len(active_groups)
        for (group,item),cell in boundaries.items():
            index=active_groups.index(group)
            offset=(index-(count-1)/2)*(.75/count)
            position=x.index(item)+offset if tenor else (datetime.fromisoformat(item)+timedelta(days=offset)).isoformat()
            negative=revision and cell['net']<0
            fig.add_annotation(x=position,y=cell['negative'] if negative else cell['positive'],xref='x',yref='y',
                text=whole_label(cell['net'],revision),showarrow=False,font={'size':10},
                yanchor='top' if negative else 'bottom',yshift=-5 if negative else 5)
    if not revision:
        active_groups=list(dict.fromkeys(g for g,_ in boundaries))
        group_lookup={group:current for group,current,_,_ in groups}
        count=len(active_groups)
        if tenor:
            fig.update_layout(xaxis2={'type':'linear','overlaying':'x','range':[-.5,len(x)-.5],
                                     'visible':False,'showgrid':False,'zeroline':False})
        for index,group in enumerate(active_groups):
            current=group_lookup[group]
            offset=(index-(count-1)/2)*(.75/count)
            points=[x.index(item)+offset for item in x] if tenor else [
                (datetime.fromisoformat(item)+timedelta(days=offset)).isoformat() for item in x]
            totals=[boundaries[(group,item)]['net'] if (group,item) in boundaries else None for item in x]
            fig.add_trace(go.Scatter(x=points,y=totals,xaxis='x2' if tenor else 'x',mode='lines+markers',
                name='Total · '+label(data,model,current),showlegend=True,connectgaps=False,
                line={'color':COLORS[current] if current!='y00' else '#475569',
                      'dash':'dash' if current.startswith('y') else 'solid','width':2.5},
                marker={'size':5},customdata=[[item,label(data,model,current)] for item in x],
                hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]}<br>NWE total wind: <b>%{y:.1f} GW</b><extra></extra>'))
    chart['figure']=fig.to_plotly_json()
    chart['barGroups']=group_labels
    chart['caption']='Bar groups left → right: '+' | '.join(group_labels)+'. Colours identify countries.'
    if not revision:chart['caption']+=' Lines join each forecast’s total stacked wind.'
    if tenor or revision:chart['caption']+=' Labels show regional '+('net revision' if revision else 'total')+' GW.'


def add_percent_changes(chart,data):
    fig=go.Figure(chart['figure']);model=chart['id'].split('-')[0]
    tenor='tenor-' in chart['id'];dates=data['dates']
    contracts={c[0]:c for c in chart_periods(data)}
    x=list(fig.layout.xaxis.tickvals) if tenor else dates
    for current,reference,color in COMPARISONS:
        if not data['issues'][model].get(current) or not data['issues'][model].get(reference):continue
        a=paired_values(data,model,current);b=paired_values(data,model,reference)
        y=[];custom=[]
        for i,item in enumerate(x):
            if tenor:
                _,start,end=contracts[item]
                av=period_mean(dates,a,start,end);bv=period_mean(dates,b,start,end)
            else:av=a[i];bv=b[i]
            valid=av is not None and bv is not None and bv>0
            y.append(100*(av-bv)/bv if valid else None)
            custom.append([av if av is not None else 0,bv if bv is not None else 0])
        if not any(v is not None for v in y):continue
        name=label(data,model,current)+' vs '+label(data,model,reference)+' · %'
        fig.add_trace(go.Scatter(x=x,y=y,yaxis='y2',mode='lines+markers+text' if tenor else 'lines+markers',name=name,
            showlegend=bool(data.get('countryBasket')),legendgroup='pct-'+current+'-'+reference,
            line={'color':color,'dash':'dot','width':2},marker={'size':4},customdata=custom,
            text=[f'{v:+.1f}%' if v is not None else '' for v in y] if tenor else None,
            textposition='top center',textfont={'size':10,'color':'#0f172a'},
            hovertemplate=('<b>%{x}</b><br>Change: <b>%{y:+.1f}%</b><br>Current: %{customdata[0]:.3f} GW<br>'
                           'Reference: %{customdata[1]:.3f} GW<extra>%{fullData.name}</extra>')))
    bars=[t for t in fig.data if t.type=='bar']
    if fig.layout.barmode=='group':
        values=[abs(float(v)) for t in bars for v in t.y if v is not None]
        if values:
            bound=max(.5,max(values)*1.2)
            fig.update_layout(yaxis={'range':[-bound,bound]})
    fig.update_layout(yaxis2={'title':'Change (%)','overlaying':'y','side':'right','showgrid':False,
                             'zeroline':False,'tickformat':'.0f'},margin={'l':58,'r':62,'t':96,'b':62})
    chart['figure']=fig.to_plotly_json()
    chart['caption']=(chart.get('caption','')+' Bars: GW on left. Dotted lines: % change on right; reference = that comparison’s forecast.').strip()


def add_revision_total_lines(chart,data):
    fig=go.Figure(chart['figure']);model=chart['id'].split('-')[0];dates=data['dates']
    groups=[]
    for current,reference,color in COMPARISONS:
        if not data['issues'][model].get(current) or not data['issues'][model].get(reference):continue
        a=paired_values(data,model,current);b=paired_values(data,model,reference)
        changes=[av-bv if av is not None and bv is not None else None for av,bv in zip(a,b)]
        if any(v is not None for v in changes):groups.append((current,reference,color,changes))
    count=len(groups)
    for i,(current,reference,color,changes) in enumerate(groups):
        offset=(i-(count-1)/2)*(.75/count)
        x=[(datetime.fromisoformat(day)+timedelta(days=offset)).isoformat() for day in dates]
        fig.add_trace(go.Scatter(x=x,y=changes,mode='lines+markers+text' if model=='eceps' else 'lines+markers',
            name='Net GW · '+label(data,model,current)+' vs '+label(data,model,reference),
            showlegend=bool(data.get('countryBasket')),connectgaps=False,
            line={'color':color,'width':2.5},marker={'size':5},
            text=[whole_label(v,True) if v is not None else '' for v in changes] if model=='eceps' else None,
            textposition='top center' if i%2==0 else 'bottom center',textfont={'size':9},cliponaxis=False,
            customdata=[[day,label(data,model,current),label(data,model,reference)] for day in dates],
            hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]} vs %{customdata[2]}<br>Net wind revision: <b>%{y:+.1f} GW</b><extra></extra>'))
    fig.update_layout(yaxis2=None)
    chart['figure']=fig.to_plotly_json()
    chart['figure']['layout'].pop('yaxis2',None)
    chart['caption']=(chart.get('caption','')+' Lines track net total revisions in GW (positive plus negative country contributions).').strip()


def uk_model_forecasts(data):
    result=[];dates=data['dates'];contracts=chart_periods(data)
    for tenor in (False,True):
        fig=go.Figure();x=[c[0] for c in contracts if all(period_mean(dates,paired_values(data,m,'t00'),c[1],c[2]) is not None for m in NAMES)] if tenor else dates
        lookup={c[0]:c for c in contracts};descriptions=[]
        for slot in ('t00','t06'):
            if not all(data['issues'][m].get(slot) for m in NAMES):continue
            values={m:paired_values(data,m,slot) for m in NAMES}
            for model in NAMES:
                if tenor:
                    y=[tenor_mean(data,model,slot,lookup[item][1],lookup[item][2]) for item in x]
                else:y=values[model]
                if not any(v is not None for v in y):continue
                name=NAMES[model]+' · '+(tenor_label(data,model,slot) if tenor else label(data,model,slot))
                descriptions.append(name)
                color={'eceps':'#2563eb','magma':'#f97316'}[model]
                custom=[[item,data['issues'][model][slot]] for item in x]
                hover='<b>%{customdata[0]}</b><br>Issue/snapshot: %{customdata[1]}<br>UK wind: <b>%{y:.1f} GW</b><extra>%{fullData.name}</extra>'
                if tenor:
                    fig.add_trace(go.Bar(x=x,y=y,name=name,marker_color=color,
                        opacity=.65 if slot=='t00' and data['issues']['eceps'].get('t06') else 1,
                        text=[whole_label(v) if v is not None else '' for v in y],textposition='outside',cliponaxis=False,
                        customdata=custom,hovertemplate=hover))
                else:
                    fig.add_trace(go.Scatter(x=x,y=y,name=name,mode='lines+markers',connectgaps=False,
                        line={'color':color,'dash':'dot' if slot=='t06' else 'dash' if model=='magma' else 'solid','width':2.5},
                        marker={'size':5},customdata=custom,hovertemplate=hover))
        if not tenor:add_seasonal_norm(fig,data)
        fig.update_layout(height=370,margin={'l':58,'r':18,'t':96,'b':62},paper_bgcolor='white',plot_bgcolor='#f8fafc',
            font={'family':'Arial, sans-serif','size':10,'color':'#475569'},showlegend=True,barmode='group',
            legend={'orientation':'h','yanchor':'bottom','y':1.02,'font':{'size':9}},
            yaxis={'title':'UK wind generation (GW)','gridcolor':'#e2e8f0','tickformat':'.1f','rangemode':'tozero'},
            xaxis={'type':'category' if tenor else 'date','tickmode':'array','tickvals':x,'tickangle':0,'showgrid':False,
                   'ticktext':x if tenor else [daily_tick(d) for d in dates]},
            hoverlabel={'bgcolor':'white','font_size':13},dragmode='zoom')
        fig.update_xaxes(range=[-.5,len(x)-.5] if tenor else [
            (datetime.fromisoformat(dates[0])-timedelta(hours=12)).isoformat(),
            (datetime.fromisoformat(dates[-1])+timedelta(hours=12)).isoformat()])
        if tenor and fig.data:
            maximum=max(float(v) for t in fig.data for v in t.y if v is not None)
            fig.update_yaxes(range=[0,maximum*1.2])
        if not fig.data:fig.add_annotation(x=.5,y=.5,xref='paper',yref='paper',text='No complete paired model forecast available',showarrow=False)
        result.append({'id':'uk-models-'+('tenor-levels' if tenor else 'daily-levels'),
            'title':'UK · EC ENS vs MAGMA '+('tenor' if tenor else 'daily')+' wind forecast',
            'caption':'UK metered + embedded. '+ ' | '.join(descriptions)+
                      '. Models use the same complete delivery coverage; 06Z is a separate short-horizon update when available.',
            'figure':fig.to_plotly_json()})
    current='t06' if all(data['issues'][model].get('t06') for model in NAMES) else 't00'
    reference='t00' if current=='t06' else 'y00'
    paired=[]
    for forecast in result:
        tenor='tenor-' in forecast['id']
        key='tenor-revisions' if tenor else 'daily-revisions'
        fig=go.Figure(layout=forecast['figure']['layout'])
        fig.update_yaxes(title='UK wind revision (GW)',rangemode='normal',range=None,
                         zeroline=True,zerolinecolor='#64748b')
        descriptions=[];pairs={}
        x=[c[0] for c in contracts] if tenor else dates
        for model in NAMES:
            if tenor:
                pairs[model]=[(tenor_mean(data,model,current,start,end),tenor_mean(data,model,reference,start,end))
                              for _,start,end in contracts]
            else:
                pairs[model]=list(zip(paired_values(data,model,current),paired_values(data,model,reference)))
        valid=[all(pairs[model][i][0] is not None and pairs[model][i][1] is not None for model in NAMES)
               for i in range(len(x))]
        if tenor:
            shown=[i for i in range(len(x)) if valid[i]]
            x=[x[i] for i in shown]
            pairs={model:[rows[i] for i in shown] for model,rows in pairs.items()}
            valid=[True]*len(x)
            fig.update_xaxes(tickvals=x,ticktext=x,range=[-.5,len(x)-.5])
        agreement=[]
        for i in range(len(x)):
            if not valid[i]:agreement.append('Comparison unavailable');continue
            a=pairs['eceps'][i][0]-pairs['eceps'][i][1];b=pairs['magma'][i][0]-pairs['magma'][i][1]
            agreement.append('Both higher' if a>1e-9 and b>1e-9 else 'Both lower' if a<-1e-9 and b<-1e-9
                             else 'Opposite revisions' if a*b<0 else 'One/both unchanged')
        for model in NAMES:
            name=NAMES[model]+' · '+(tenor_label(data,model,current) if tenor else label(data,model,current))+' vs '+label(data,model,reference)
            descriptions.append(name)
            y=[a-b if valid[i] else None for i,(a,b) in enumerate(pairs[model])]
            if not any(v is not None for v in y):continue
            color='#2563eb' if model=='eceps' else '#f97316'
            custom=[[a,b,agreement[i]] for i,(a,b) in enumerate(pairs[model])]
            hover='<b>%{x}</b><br>Revision: %{y:+.1f} GW<br>Current: %{customdata[0]:.1f} GW; baseline: %{customdata[1]:.1f} GW<br>%{customdata[2]}<extra>%{fullData.name}</extra>'
            if tenor:
                fig.add_trace(go.Bar(x=x,y=y,name=name,marker_color=color,customdata=custom,hovertemplate=hover,
                    text=[whole_label(v,True)+f'<br><span style="font-size:9px;color:#94a3b8">({100*v/pairs[model][i][1]:+.1f}%)</span>'
                          if v is not None and pairs[model][i][1]>0 else whole_label(v,True) if v is not None else '' for i,v in enumerate(y)],
                    textposition='outside',textfont={'size':12,'color':'#334155'},cliponaxis=False))
            else:
                fig.add_trace(go.Scatter(x=x,y=y,name=name,mode='lines+markers',connectgaps=False,
                    line={'color':color,'width':2.5,'dash':'dash' if model=='magma' else 'solid'},
                    marker={'size':6,'symbol':'square' if model=='magma' else 'circle'},customdata=custom,hovertemplate=hover))
        if not fig.data:fig.add_annotation(x=.5,y=.5,xref='paper',yref='paper',text='No complete common revision available',showarrow=False)
        values=[v for trace in fig.data for v in trace.y if v is not None]
        if values:
            bound=max(.2,max(abs(v) for v in values)*1.8)
            fig.update_yaxes(range=[-bound,bound],zerolinewidth=2)
        fig.update_layout(margin={'l':58,'r':18,'t':80,'b':62},legend={'font':{'size':8}})
        revision={'id':'uk-models-'+key,'title':'UK · EC ENS vs MAGMA · latest '+('tenor' if tenor else 'daily')+' revision direction',
            'caption':'Blue = EC ENS; orange = MAGMA. '+ ' | '.join(descriptions)+
                      '. Same side of zero = same revision direction; opposite sides = disagreement. Historical comparisons remain in the main model charts. Bal-Wk 06Z is 00Z-backed.',
            'figure':fig.to_plotly_json()}
        if not tenor:trim_daily_revisions(revision,dates)
        if values:revision['figure']['layout']['yaxis']['range']=[-bound,bound]
        paired.extend([forecast,revision])
    return paired


def proportional_comparisons(uk,nwe):
    """UK and regional percent changes on common dates/tenors and references."""
    assert uk['dates']==nwe['dates'],'Comparison delivery dates must be aligned'
    result=[];dates=uk['dates']
    for model in NAMES:
        contracts=[c for c in chart_periods(uk) if all(
            period_mean(dates,paired_values(data,model,'t00'),c[1],c[2]) is not None for data in (uk,nwe))]
        for by_tenor in (False,True):
            fig=go.Figure();x=[c[0] for c in contracts] if by_tenor else dates
            descriptions=[]
            for comparison_index,(current,reference,color) in enumerate((COMPARISONS[0],COMPARISONS[2])):
                if not uk['issues'][model].get(current) or not uk['issues'][model].get(reference):continue
                values={}
                for scope,data in [('UK',uk),('NWE',nwe)]:
                    a=paired_values(data,model,current);b=paired_values(data,model,reference)
                    pairs=[]
                    for i,item in enumerate(x):
                        if by_tenor:
                            _,start,end=contracts[i]
                            av=tenor_mean(data,model,current,start,end);bv=tenor_mean(data,model,reference,start,end)
                        else:av=a[i];bv=b[i]
                        pairs.append((av,bv))
                    values[scope]=pairs
                valid=[all(values[s][i][0] is not None and values[s][i][1] is not None and values[s][i][1]>0
                           for s in ('UK','NWE')) for i in range(len(x))]
                if not any(valid):continue
                descriptions.append(label(uk,model,current)+' vs '+label(uk,model,reference))
                current_clock='00Z' if model=='eceps' and current=='t00' else '06Z' if model=='eceps' else clock(uk['issues'][model][current]).split()[0]
                ref_clock=reference[1:]+'Z' if model=='eceps' else clock(uk['issues'][model][reference]).split()[0]
                ref_day=timestamp(uk['issues'][model][reference]).strftime('%a') if reference.startswith('y') else 'today'
                short=current_clock+' vs '+ref_day+' '+ref_clock
                for scope in ('UK','NWE'):
                    y=[100*(a-b)/b if valid[i] else None for i,(a,b) in enumerate(values[scope])]
                    other='NWE' if scope=='UK' else 'UK'
                    other_y=[100*(a-b)/b if valid[i] else None for i,(a,b) in enumerate(values[other])]
                    positions=['top center' if v is None or v>other_y[i] or (v==other_y[i] and scope=='UK')
                               else 'bottom center' for i,v in enumerate(y)]
                    scope_color='#2563eb' if scope=='UK' else '#f97316'
                    common=dict(x=x,y=y,name=scope+' · '+short,
                        customdata=[[a if a is not None else 0,b if b is not None else 0,descriptions[-1]] for a,b in values[scope]],
                        hovertemplate=('<b>%{x}</b><br>%{customdata[2]}<br>'+scope+' wind change: <b>%{y:+.1f}%</b><br>'
                                       'Current: %{customdata[0]:.1f} GW; reference: %{customdata[1]:.1f} GW<extra></extra>'))
                    if by_tenor:
                        fig.add_trace(go.Bar(**common,marker_color=scope_color,opacity=(.55,1)[comparison_index],
                            text=[f'{v:+.1f}%' if v is not None else '' for v in y],
                            textposition='outside',textfont={'size':11,'color':'#94a3b8'},cliponaxis=False,constraintext='none'))
                    else:
                        fig.add_trace(go.Scatter(**common,mode='lines+markers',connectgaps=False,
                        line={'color':scope_color,'dash':('solid','dot')[comparison_index],'width':2.5},
                        marker={'symbol':'circle' if scope=='UK' else 'square','size':5},
                        textfont={'size':8,'color':'#94a3b8'}))
            fig.update_layout(height=370,margin={'l':58,'r':20,'t':100,'b':62},paper_bgcolor='white',plot_bgcolor='#f8fafc',
                font={'family':'Arial, sans-serif','size':12,'color':'#475569'},showlegend=True,barmode='group',
                legend={'orientation':'h','yanchor':'bottom','y':1.02,'font':{'size':11}},
                yaxis={'title':'Wind forecast revision (%)','gridcolor':'#e2e8f0','zeroline':True,'zerolinecolor':'#64748b','tickformat':'.1f'},
                xaxis={'type':'category' if by_tenor else 'date','showgrid':False,'tickmode':'array','tickvals':x,
                       'ticktext':x if by_tenor else [daily_tick(d) for d in x],'tickangle':0},
                hoverlabel={'bgcolor':'white','font_size':13},dragmode='zoom')
            fig.update_xaxes(range=[-.5,len(x)-.5] if by_tenor else [
                (datetime.fromisoformat(dates[0])-timedelta(hours=12)).isoformat(),
                (datetime.fromisoformat(dates[-1])+timedelta(hours=12)).isoformat()])
            if not fig.data:fig.add_annotation(x=.5,y=.5,xref='paper',yref='paper',text='No complete common comparison available',showarrow=False)
            chart={'id':'comparison-'+model+('-tenor-percent' if by_tenor else '-daily-percent'),
                'title':NAMES[model]+' · NWE vs UK '+('tenor' if by_tenor else 'daily')+' % change',
                'caption':'Blue = UK; orange = NWE. '+('Bar shade identifies the run comparison. ' if by_tenor else 'Line style identifies the run comparison. ')+ ' | '.join(descriptions)+
                           '. Only common complete periods; each area uses its own reference total. '+
                           ('NWE includes UK.' if 'GB_met_emb' in nwe.get('countryBasket',{'GB_met_emb':'UK'}) else 'NWE excludes UK.'),
                'figure':fig.to_plotly_json(),'percentOnly':True}
            if not by_tenor:trim_daily_revisions(chart,dates)
            result.append(chart)
    return result
