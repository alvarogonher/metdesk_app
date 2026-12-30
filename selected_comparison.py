"""One selected-run plan for every summary, chart, table and export.

Latest SELECTED issue is current, never latest available or stale widget state.
Reference is the newest earlier selected issue with complete same-day UK/NWE
coverage for that model. Explicit 6z-tail exception uses selected same-day 0z
against selected prior-working-day 0z; no missing interior point is filled.
"""
from collections import Counter
from datetime import date,timedelta
import html

import plotly.graph_objects as go

import backend
import charts
import history_charts
import summary_copy
import selection


def build(data, comparison_runs, reference_runs, models, reference_models, scopes=('UK','NWE'),selected_sources=None):
    runs={**reference_runs,**comparison_runs}
    selected={issue:set(models if issue in comparison_runs else [])|set(reference_models if issue in reference_runs else [])
              for issue in runs}
    if selected_sources is not None:selected={issue:set(enabled)&set(backend.MODELS) for issue,enabled in selected_sources.items() if issue in runs}
    selected={issue:enabled for issue,enabled in selected.items() if enabled}
    if not selected:
        return {'anchor':None,'runs':{},'selected':{},'models':[],'earlier':[],'referenceSlots':{},'currentSlots':{},'products':[]}
    anchor=max(selected)
    current_models=[m for m in backend.MODELS if any(m in enabled for enabled in selected.values())]
    anchors={m:max(issue for issue,enabled in selected.items() if m in enabled) for m in current_models}
    earlier=sorted((r for r in selected if r<anchor),reverse=True)
    slots={};current_slots={}
    for model in current_models:
        model_anchor=anchors[model]
        zero=model_anchor[:10]+'T00:00:00Z'
        prior_zero=selection.previous_working_day(model_anchor[:10])+'T00:00:00Z'
        model_earlier=sorted((r for r in selected if r<model_anchor and model in selected[r]),reverse=True)
        slots[model]=[];current_slots[model]=[]
        def covered(issue,i):
            if issue not in selected or model not in selected[issue]:return False
            source=runs[issue]['models'][model]
            return source['issue'] is not None and all(source['scopes'].get(s,[None]*len(data['dates']))[i] is not None for s in scopes)
        covered_indices=[i for i in range(len(data['dates'])) if covered(model_anchor,i)]
        last_current=max(covered_indices) if covered_indices else -1
        for i in range(len(data['dates'])):
            current=model_anchor if covered(model_anchor,i) else None
            if current:
                candidate=next((issue for issue in model_earlier if covered(issue,i)),None)
            elif model_anchor[11:13]=='06' and i>last_current and covered(zero,i):
                current=zero
                candidate=prior_zero if covered(prior_zero,i) else None
            else:candidate=None
            current_slots[model].append(current)
            slots[model].append(candidate)
    plan={'anchor':anchor,'runs':{k:runs[k] for k in selected},'selected':selected,'models':current_models,
           'earlier':earlier,'referenceSlots':slots,'currentSlots':current_slots,'modelAnchors':anchors,'products':[]}
    has_reference=any(any(slots[model]) for model in current_models)
    for name,start,end in backend.engine('wind_reference').relevant_tenors(data):
        days=[day for i,day in enumerate(data['dates']) if start.isoformat()<=day<=end.isoformat()
              and (any(slots[model][i] for model in current_models) if has_reference else any(current_slots[model][i] for model in current_models))]
        if not days or any((date.fromisoformat(right)-date.fromisoformat(left)).days!=1 for left,right in zip(days,days[1:])):
            # Keep the named contract on every tenor axis even without a valid
            # comparison. Empty days deliberately value to None, never zero or
            # a disconnected/shortened product disguised as a complete tenor.
            plan['products'].append({'name':name.split(' (')[0],'days':[],
                'start':start.isoformat(),'end':end.isoformat(),'partial':False,'unavailable':True})
            continue
        partial=days[0]!=start.isoformat() or days[-1]!=end.isoformat()
        plan['products'].append({'name':name.split(' (')[0]+(' covered' if partial else ''),'days':days,
                                 'start':days[0],'end':days[-1],'partial':partial})
    return plan


def values(data, plan, model, scope, product):
    new,old=[],[]
    if model not in plan['models']:return None,None,None
    for day in product['days']:
        i=data['dates'].index(day)
        current=plan['currentSlots'][model][i]
        new.append(plan['runs'][current]['models'][model]['scopes'][scope][i] if current else None)
        ref=plan['referenceSlots'][model][i]
        old.append(plan['runs'][ref]['models'][model]['scopes'][scope][i] if ref else None)
    a=sum(new)/len(new) if new and all(v is not None for v in new) else None
    b=sum(old)/len(old) if old and all(v is not None for v in old) else None
    return a,b,a-b if a is not None and b is not None else None


def reference_mix(data,plan,model,product,human=False,current=False):
    slots=plan['currentSlots' if current else 'referenceSlots'].get(model,[])
    counts=Counter(slots[data['dates'].index(day)] for day in product['days']) if slots else Counter()
    counts.pop(None,None)
    total=sum(counts.values())
    if not counts or total!=len(product['days']):return 'current incomplete' if current else 'reference incomplete'
    parts=[]
    for issue,count in sorted(counts.items(),reverse=True):
        label=history_charts.summary_reference(issue) if human else charts.run_id(issue)
        parts.append(label+(f' ({count}d)' if len(counts)>1 else ''))
    return ' + '.join(parts)


def summary_heading(data,plan,scope='UK'):
    """Label the selected EC issue and actual summary reference sources."""
    issue=plan.get('modelAnchors',{}).get('eceps')
    if not issue:return 'EC ENS summary'
    summary_tenors={'Bal-Wk','WE','Wk+1','WE+1'}
    days={day for product in plan['products'] if product['name'].removesuffix(' covered') in summary_tenors for day in product['days']}
    refs={ref for day,ref,current in zip(data['dates'],plan['referenceSlots']['eceps'],plan['currentSlots']['eceps']) if day in days and ref and current}
    scope_label='NWE ex-UK' if scope=='NWE' else backend.DISPLAY_COUNTRIES.get(scope,scope)
    return summary_copy.update_heading(data.get('metric','wind').title(),scope_label,issue,refs)


def summary_lines(data,scope,plan):
    result=[]
    for title in ('Bal-Wk','WE','Wk+1','WE+1'):
        product=next((p for p in plan['products'] if p['name'].removesuffix(' covered')==title),None)
        if product is None or 'eceps' not in plan['models']:
            result.append({'tenor':title,'available':False,'text':title+' — no matching selected EC ENS coverage.'})
            continue
        current,old,change=values(data,plan,'eceps',scope,product)
        if change is None:
            days=product['days'] or [d for d in data['dates'] if product['start']<=d<=product['end']]
            missing_current=[d for d in days if not plan['currentSlots']['eceps'][data['dates'].index(d)]]
            def covered_label(missing):
                dates=[date.fromisoformat(d) for d in missing]
                if not dates:return 'selected dates'
                if all(b-a==timedelta(days=1) for a,b in zip(dates,dates[1:])):return summary_copy.delivery_dates(dates[0],dates[-1])
                return ', '.join(f'{d.day} {d:%b}' for d in dates)
            if missing_current:
                issue=plan.get('modelAnchors',{}).get('eceps',plan['anchor'])
                if data.get('metric')=='renewables':
                    absent=[]
                    for fuel in ('wind','solar'):
                        vals=data.get('componentRuns',{}).get(fuel,{}).get(issue,{}).get('eceps',{}).get(scope,[])
                        missing=[d for d in missing_current if len(vals)!=len(data['dates']) or vals[data['dates'].index(d)] is None]
                        if missing:absent.append(fuel.title()+' '+covered_label(missing))
                    detail='; '.join(absent) or covered_label(missing_current)
                else:detail=data.get('metric','wind').title()+' '+covered_label(missing_current)
                text=title+' — current EC ENS '+str(int(issue[11:13]))+'z coverage incomplete: '+detail+'.'
            else:text=title+' — selected EC ENS reference incomplete'+(' ('+covered_label(days)+')' if days else '')+'.'
            result.append({'tenor':title,'available':False,'text':text})
            continue
        start,end=date.fromisoformat(product['start']),date.fromisoformat(product['end'])
        delivery=f'{start.day} {start:%b}' if start==end else f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
        marker,marker_html=summary_copy.direction_marker(change)
        movement=backend.engine('compact_weather').delta_text(change)
        ref=reference_mix(data,plan,'eceps',product,human=True)
        tail=''
        current_sources={plan['currentSlots']['eceps'][data['dates'].index(day)] for day in product['days']}
        ec_anchor=plan.get('modelAnchors',{}).get('eceps',plan['anchor'])
        if anchor_is_six(plan) and any(source and source!=ec_anchor for source in current_sources):
            tail+=' — '+('6z + earlier 0z tail' if ec_anchor in current_sources else 'not a 6z update')
        level=f'{current:.1f}'
        text=f"{marker} {product['name']}, {delivery}: {level} GW, {movement} (vs {ref}){tail}"
        markup=f'{marker_html} <strong>{html.escape(product["name"])}</strong>, {delivery}: {level} GW, '+summary_copy.movement_html(change,movement)+f' (vs {html.escape(ref)}){tail}'
        comparison=(tuple(product['days']),tuple(plan['currentSlots']['eceps'][data['dates'].index(day)] for day in product['days']),tuple(plan['referenceSlots']['eceps'][data['dates'].index(day)] for day in product['days']))
        result.append({'tenor':title,'available':True,'text':text,'html':markup,'change':change,'level':current,'comparison':comparison})
    return result


def anchor_is_six(plan,model='eceps'):
    issue=plan.get('modelAnchors',{}).get(model,plan['anchor'])
    return bool(issue and issue[11:13]=='06')


def bars(data,scope,plan):
    products=plan['products'];names=[p['name'] for p in products]
    levels,revisions=go.Figure(),go.Figure()
    missing=[]
    for model in plan['models']:
        triples=[values(data,plan,model,scope,p) for p in products]
        new=[v[0] for v in triples];old=[v[1] for v in triples];delta=[v[2] for v in triples]
        mix=[reference_mix(data,plan,model,p) for p in products]
        now_mix=[reference_mix(data,plan,model,p,current=True) for p in products]
        meta=[[p['start'],p['end'],m,c] for p,m,c in zip(products,mix,now_mix)]
        used_refs={plan['referenceSlots'][model][data['dates'].index(day)] for p in products for day in p['days']}
        used_refs.discard(None)
        reference_label=' / '.join(charts.legend_run_id(r) for r in sorted(used_refs,reverse=True))
        used_currents={plan['currentSlots'][model][data['dates'].index(day)] for p in products for day in p['days']}
        used_currents.discard(None)
        current_label=' / '.join(charts.legend_run_id(r) for r in sorted(used_currents,reverse=True))
        for vals,role,opacity in ((old,reference_label,.3),(new,current_label,1)):
            if not any(v is not None for v in vals):continue
            label=charts.series_name(model,role)
            levels.add_trace(go.Bar(x=names,y=vals,name=label,marker_color=charts.model_color(model,data),opacity=opacity,
                text=[(f'{v:.3f}' if data.get('metric')=='solar' else f'{v:.1f}') if v is not None else '' for v in vals],textposition='outside',textfont_size=11,constraintext='none',cliponaxis=False,customdata=meta,
                hovertemplate='%{x}<br>%{customdata[0]}–%{customdata[1]}<br>Selected issue: '+plan.get('modelAnchors',{}).get(model,plan['anchor'])+'<br>Current sources: %{customdata[3]}<br>Reference: %{customdata[2]}<br>%{y:.2f} GW<extra>%{fullData.name}</extra>'))
        if not any(v is not None for v in delta):
            missing.append(backend.MODELS[model]+' has no complete selected reference for a displayed tenor')
            continue  # No empty trace reserving unused grouped-bar space.
        revisions.add_trace(go.Bar(x=names,y=delta,name=charts.series_name(model,current_label+' − '+reference_label),
            meta={'model':model,'anchor':plan.get('modelAnchors',{}).get(model,plan['anchor'])},
            marker_color=charts.COLORS[model],text=[('0.0' if round(v,1)==0 else f'{v:+.1f}') if v is not None else '' for v in delta],
            textposition='outside',textfont_size=11,constraintext='none',cliponaxis=False,customdata=meta,
            hovertemplate='%{x}<br>%{customdata[0]}–%{customdata[1]}<br>Selected issue: '+plan.get('modelAnchors',{}).get(model,plan['anchor'])+'<br>Current sources: %{customdata[3]}<br>Reference: %{customdata[2]}<br>Δ %{y:+.1f} GW<extra>%{fullData.name}</extra>'))
    result={}
    for kind,fig in (('tenor-levels',levels),('tenor-revisions',revisions)):
        if data.get('metric')=='solar':
            for trace in fig.data:
                if trace.hovertemplate:trace.hovertemplate=trace.hovertemplate.replace(':.2f',':.3f')
        fig.update_layout(height=365,barmode='group',plot_bgcolor='#f8fafc',margin={'l':48,'r':10,'t':85,'b':65},
            font={'size':12},legend={'orientation':'h','font':{'size':11},'maxheight':85},
            yaxis={'title':data.get('metric','wind').title()+' (GW)' if kind=='tenor-levels' else 'Revision (GW)','tickfont':{'size':11},'zeroline':True})
        ticks=[p['name']+' '+p['start'][-2:]+'-'+p['end'][-2:] for p in products]
        fig.update_xaxes(type='category',categoryorder='array',categoryarray=names,tickmode='array',tickvals=names,ticktext=ticks,tickangle=0,tickfont_size=10)
        if names:fig.update_xaxes(range=[-.5,len(names)-.5],autorange=False)
        charts.tenor_weekend_background(fig,products)
        if kind=='tenor-levels':fig.update_layout(height=430,margin={'t':35,'b':150},legend={'x':0,'xanchor':'left','y':-.32,'yanchor':'top'})
        visible=[v for trace in fig.data for v in trace.y if v is not None]
        if visible:
            low,high=min(0,min(visible)),max(0,max(visible))
            padding=max(.001 if data.get('metric')=='solar' else .4,(high-low)*.22)
            fig.update_yaxes(range=[low-padding if low<0 else 0,high+padding])
        result[kind]={'id':'dynamic-'+scope+'-'+kind,'figure':fig.to_plotly_json()}
    return result,missing


def daily_audit(data,plan):
    result=[]
    for model in plan['models']:
        for i,day in enumerate(data['dates']):
            source=plan['referenceSlots'][model][i]
            current=plan['currentSlots'][model][i]
            result.append({'Model':backend.MODELS[model],'Delivery':day,
                           'Comparison':charts.run_id(plan.get('modelAnchors',{}).get(model,plan['anchor'])),'Reference':charts.run_id(source) if source else None,
                           'Current source':charts.run_id(current) if current else None,
                           'Current issue':current,'Reference issue':source,
                           '0z-backed tail':bool(current and current!=plan['anchor'])})
    return result
