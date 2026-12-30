"""Multi-day aligned model lines, plus explicitly selected run-pair bars."""
from datetime import date, datetime, timedelta
import html
import numpy as np
import plotly.graph_objects as go

import backend
import charts
import history
import ensemble
import run_lines
import chart_style

DASHES = {"00": "solid", "06": "dash", "12": "dot", "18": "dashdot"}


def close_member_handover(main,tail,dates,last_six):
    """Draw adjacent daily-average buckets up to the SAME visual boundary.

    Values stay separate by run. A half-bucket endpoint copies its OWN daily
    value and delivery-day hover metadata; no interpolation between model runs
    and no bridging an absent day/member. Raw daily arrays are not modified.
    """
    if not main or not tail or not 0<=last_six<len(dates)-1:return
    left=datetime.fromisoformat(dates[last_six]);right=datetime.fromisoformat(dates[last_six+1])
    if right-left!=timedelta(days=1):return
    boundary=(left+(right-left)/2).isoformat();insert=last_six+1
    for traces,source_index in ((main,last_six),(tail,last_six+1)):
        for trace in traces:
            if trace.y is None or len(trace.y)!=len(dates) or trace.y[source_index] is None:continue
            x=list(trace.x);y=list(trace.y)
            x.insert(insert,boundary);y.insert(insert,y[source_index])
            trace.x=x;trace.y=y
            if trace.customdata is not None and len(trace.customdata)==len(dates):
                custom=list(trace.customdata);custom.insert(insert,custom[source_index]);trace.customdata=custom


def member_traces(data,scope,model,all_runs,anchor,options):
    saved=history.member_run(data,anchor,model)
    if not saved:return []
    population=saved['scopes'].get(scope,{}) if scope in ('UK','NWE') else saved.get('countryMembers',{}).get(scope,{})
    result=[];name=backend.MODELS[model];short='EC' if model=='eceps' else name
    audit=ensemble.population_audit(data,anchor,model)
    mask=options.get('mask',[True]*len(data['dates']))
    suffix=options.get('source_label','')
    historical=options.get('historical',False)
    spread,median=options.get('spread',False),options.get('median',False)
    if spread or median:
        ids=audit['ids']
        requested=options.get('bands');requested=[(10,90)] if requested is None else requested
        requested=sorted({tuple(pair) for pair in requested if tuple(pair) in {(5,95),(10,90),(25,75)}}) if spread else []
        qs=sorted({q for pair in requested for q in pair}|({50} if median else set()))
        quantiles={q:[] for q in qs}
        for i in range(len(data['dates'])):
            vals=[population.get(m,[None]*len(data['dates']))[i] for m in ids]
            if not mask[i] or not vals or any(v is None for v in vals) or all_runs[anchor]['models'][model]['scopes'].get(scope,[None]*len(data['dates']))[i] is None:
                for values in quantiles.values():values.append(None)
            else:
                for q,v in zip(qs,np.percentile(vals,qs)):quantiles[q].append(float(v))
        subset=f' ({len(ids)}-member subset)' if audit.get('excluded') else ''
        for lo,hi in requested:
            lower,upper=quantiles[lo],quantiles[hi]
            if not any(v is not None for v in lower):continue
            group=f'{model}-{anchor}-member-band-{lo}-{hi}';style=chart_style.band_style(model,lo,hi,historical=historical)
            result.append(go.Scatter(x=data['dates'],y=lower,mode='lines',line=style['line'],
                showlegend=False,legendgroup=group,name=f'{short} P{lo} (lower edge)',hoverinfo='skip',connectgaps=False))
            result.append(go.Scatter(x=data['dates'],y=upper,mode='lines',line=style['line'],
                fill='tonexty',fillcolor=style['fillcolor'],legendgroup=group,customdata=[[v,len(ids),day] for v,day in zip(lower,data['dates'])],
                hovertemplate='Source issue: '+anchor+'<br>Delivery day: %{customdata[2]}<br>'+f'{name} P{lo} (lower): '+'%{customdata[0]:.2f} GW<br>'+f'P{hi} (upper): '+'%{y:.2f} GW<br>%{customdata[1]} perturbed members<extra></extra>',
                name=name+' · '+charts.legend_run_id(anchor)+f' P{lo}–P{hi}'+subset+suffix,connectgaps=False))
        if median and any(v is not None for v in quantiles.get(50,[])):
            result.append(go.Scatter(x=data['dates'],y=quantiles[50],mode='lines',connectgaps=False,
                name=name+' · '+charts.legend_run_id(anchor)+' P50 median'+subset+suffix,
                line=chart_style.median_line('#2563eb',historical=historical),customdata=data['dates'],
                hovertemplate='Source issue: '+anchor+'<br>Delivery day: %{customdata}<br>'+name+' P50 median: %{y:.2f} GW<extra></extra>'))
    for member in options.get('members',[]):
        if member!='control' and member not in audit['ids']:continue
        values=[v if mask[i] else None for i,v in enumerate(population.get(member,[None]*len(data['dates']))) ]
        member_label='control (unperturbed)' if member=='control' else 'member '+member
        if not any(value is not None for value in values):continue
        result.append(go.Scatter(x=data['dates'],y=values,mode='lines',name=name+' · '+charts.legend_run_id(anchor)+' '+member_label+suffix,
            showlegend=False,
            **chart_style.member_style(model,member,historical=historical),connectgaps=False,
            customdata=data['dates'],hovertemplate='Source issue: '+anchor+'<br>Delivery day: %{customdata}<br>'+name+' '+member_label+': %{y:.2f} GW<extra></extra>'))
    return result


def run_label(issue):
    return charts.run_id(issue)


def summary_reference(issue):
    day=date.fromisoformat(issue[:10])
    return f"{day:%a} {day.day} {day:%b} {int(issue[11:13])}z"


def summary_lines(data, scope, anchor, reference):
    products=custom_products(data,anchor,reference)
    lines=[]
    delta_text=backend.engine('compact_weather').delta_text
    for title in ('Bal-Wk','WE','Wk+1','WE+1','Wk+2'):
        product=next((p for p in products if p['name'].removesuffix(' covered')==title),None)
        if product is None:
            lines.append({'tenor':title,'available':False,'text':title+' — no matching delivery dates in the selected run pair.'})
            continue
        current=product_values(data,anchor,'eceps',scope,product)
        old=product_values(data,reference,'eceps',scope,product)
        if current is None or old is None:
            lines.append({'tenor':title,'available':False,'text':title+' — EC ENS comparison unavailable on these dates.'})
            continue
        change=current-old
        marker='🟢' if change>1e-9 else '🔴' if change < -1e-9 else '⚪'
        start,end=date.fromisoformat(product['start']),date.fromisoformat(product['end'])
        delivery=f'{start.day} {start:%b}' if start==end else f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
        qualifier=' — covered days only' if product['partial'] else ''
        movement=delta_text(change).replace('up ','up by ').replace('down ','down by ')
        text=f"{marker} {product['name']}, {delivery}: {current:.1f} GW, {movement} (vs {summary_reference(reference)}){qualifier}"
        markup=(f'{marker} <strong>{html.escape(product["name"])}</strong>, {delivery}: {current:.1f} GW, '
                f'<strong>{html.escape(movement)}</strong> (vs {summary_reference(reference)}){qualifier}')
        lines.append({'tenor':title,'available':True,'text':text,'html':markup,'change':change,'level':current})
    return lines


def summary_marker(change):
    dot,color=('🟢','#16a34a') if change>1e-9 else ('🔴','#dc2626') if change < -1e-9 else ('⚪','#94a3b8')
    return dot,f'<span style="color:{color};font-family:Segoe UI Emoji,Apple Color Emoji,Noto Color Emoji,sans-serif">{dot}</span>'


def compact_summary_html(lines):
    return '<div class="compact-summary">'+''.join(
        '<div class="summary-line">'+(line['html'] if line['available'] else html.escape(line['text']))+'</div>'
        for line in lines)+'</div>'


def revision_colors(values):
    return ['#16a34a' if value is not None and value>1e-9 else '#dc2626' if value is not None and value < -1e-9 else '#94a3b8' for value in values]


def selected_runs(data, cycles, days):
    return {key: record for key, record in history.usable_runs(data).items()
            if record["cycle"] in cycles and record["date"] in days}


def daily_chart(data, scope, models, runs, anchor, members=(), spread=False, reference_models=None, reference_runs=None, bands=None, median=False, ensemble_options=None, selection_map=None):
    fig, shown = go.Figure(), set()
    comparison_runs=runs
    reference_runs=reference_runs or {}
    reference_models=models if reference_models is None else reference_models
    all_runs={**reference_runs,**comparison_runs}
    ordered = sorted(all_runs)
    mean_runs={model:{} for model in backend.MODELS}
    for issue in ordered:
        enabled=set(models if issue in comparison_runs else [])|set(reference_models if issue in reference_runs else [])
        if selection_map is not None:enabled=set(selection_map.get(issue,[]))
        for model in enabled:
            source=all_runs[issue]['models'][model]
            if source['issue']:mean_runs[model][issue]=source['scopes'].get(scope,[None]*len(data['dates']))
    for i, issue in enumerate(ordered):
        record = all_runs[issue]
        selected=set(models if issue in comparison_runs else [])|set(reference_models if issue in reference_runs else [])
        if selection_map is not None:selected=set(selection_map.get(issue,[]))
        for model in (m for m in backend.MODELS if m in selected):
            source = record["models"][model]
            values = source["scopes"].get(scope,[None]*len(data['dates']))
            retrieved=source.get('countryRuns',{}).get(scope,{}).get('countryRetrievedAt',source['retrievedAt'])
            if not any(v is not None for v in values):
                continue
            group = model + issue
            style=chart_style.ranked_mean_style(issue,mean_runs[model])
            for segment in run_lines.mean_segments(issue,mean_runs[model]):
                fig.add_trace(go.Scatter(x=data["dates"], y=segment['values'], mode="lines", connectgaps=False,
                    name=charts.series_name(model,charts.legend_run_id(issue)), legendgroup=group,
                    meta={'issue':issue,'meanLinePart':segment['part']},
                    showlegend=group not in shown, opacity=style['opacity'],
                    line={"color": charts.model_color(model,data), "dash": segment['dash'], "width": style['width']},
                    hovertemplate="%{x}<br>%{y:.2f} GW<br>EC issue: "+run_label(issue)+"<br>"+backend.MODELS[model]+
                        " issue/archive: "+str(source["issue"])+"<br>Retrieved: "+str(retrieved)+"<extra></extra>"))
                shown.add(group)
    anchor_models=set(models if anchor in comparison_runs else [])|set(reference_models if anchor in reference_runs else [])
    options=ensemble_options if ensemble_options is not None else {'eceps':{'members':members,'spread':spread,'bands':bands,'median':median}}
    for model in backend.ENSEMBLE_KEYS:
        if model not in options:continue
        configs=options[model].get('runs')
        if configs is None:configs={options[model].get('issue',anchor):options[model]}
        def is_selected(issue):
            return issue in all_runs and (model in selection_map.get(issue,[]) if selection_map is not None else model in (set(models if issue in comparison_runs else [])|set(reference_models if issue in reference_runs else [])))
        configs={issue:config for issue,config in configs.items() if is_selected(issue)}
        latest_overlay=max(configs,default=None)
        for issue,config in sorted(configs.items()):
            # Each advanced cell renders only its own issued population and
            # actual horizon. A selected mean/reference is not an overlay pick.
            fig.add_traces(member_traces(data,scope,model,all_runs,issue,{**config,'historical':issue<latest_overlay}))
    source = data if scope=="UK" else data["regions"]["nwe"] if scope=='NWE' else {'dates':data['dates'],**data.get('countryViews',{}).get(scope,{})}
    backend.engine("wind_charts").add_seasonal_norm(fig, source)
    if data.get('metric')=='renewables':
        for trace in fig.data:
            if trace.name=='MetDesk seasonal norm':
                trace.name='Wind + Solar seasonal norms (derived)'
                trace.hovertemplate='%{x}<br>Sum of separate supplier Wind/Solar norms: %{y:.1f} GW<br>Not an official combined normal; baseline years/capacity adjustment unspecified<extra></extra>'
    if data.get('metric')=='solar':
        for trace in fig.data:
            if trace.hovertemplate:trace.hovertemplate=trace.hovertemplate.replace(':.2f',':.3f').replace(':.1f',':.3f')
    fig.update_layout(height=470, plot_bgcolor="#f8fafc", margin={"l":48,"r":10,"t":110,"b":65},
        font={'size':12},legend={"orientation":"h","y":1,"yanchor":"bottom","font":{"size":11},"maxheight":100}, yaxis_title=data.get('metric','wind').title()+" (GW)")
    fig.update_yaxes(tickfont_size=11,title_font_size=13)
    fig.update_xaxes(**charts.daily_axis(data['dates'],data['date']),tickfont_size=10)
    return {"id":"history-"+scope+"-daily-levels", "figure":fig.to_plotly_json()}


def custom_products(data, current, reference):
    runs = history.usable_runs(data)
    a, b = runs[current]["models"]["eceps"], runs[reference]["models"]["eceps"]
    result=[]
    for name,start,end in backend.engine("wind_reference").relevant_tenors(data):
        days=[day for i,day in enumerate(data["dates"]) if start.isoformat()<=day<=end.isoformat()
              and all(source["scopes"][scope][i] is not None for source in (a,b) for scope in ("UK","NWE"))]
        if not days: continue
        # Only a contiguous shared block; never bridge an interior missing day.
        if any((date.fromisoformat(right)-date.fromisoformat(left)).days!=1 for left,right in zip(days,days[1:])):
            continue
        full = days[0]==start.isoformat() and days[-1]==end.isoformat()
        result.append({"name":name.split(" (")[0]+(" covered" if not full else ""),"days":days,
                       "start":days[0],"end":days[-1],"partial":not full})
    return result


def product_values(data, issue, model, scope, product):
    run = history.usable_runs(data)[issue]["models"][model]
    if not run["issue"]: return None
    values=[run["scopes"][scope][data["dates"].index(day)] for day in product["days"]]
    return sum(values)/len(values) if all(v is not None for v in values) else None


def custom_bars(data, scope, models, anchor, reference, reference_models=None):
    products=custom_products(data,anchor,reference)
    names=[p["name"] for p in products]
    ticks=[p["name"]+"<br>"+p["start"][5:]+"–"+p["end"][5:] for p in products]
    revision_ticks=[p['name']+' '+p['start'][-2:]+'-'+p['end'][-2:] for p in products]
    levels,revisions=go.Figure(),go.Figure()
    reference_models=models if reference_models is None else reference_models
    for model in (m for m in backend.MODELS if m in set(models)|set(reference_models)):
        new=[product_values(data,anchor,model,scope,p) for p in products]
        old=[product_values(data,reference,model,scope,p) for p in products]
        delta=[a-b if a is not None and b is not None and model in models and model in reference_models else None for a,b in zip(new,old)]
        metadata=[[p["start"],p["end"]] for p in products]
        for values,issue,opacity in ((old,reference,.3),(new,anchor,1)):
            if (issue==reference and model not in reference_models) or (issue==anchor and model not in models):continue
            label=charts.series_name(model,run_label(issue))+(" (ref)" if issue==reference else "")
            levels.add_trace(go.Bar(x=names,y=values,name=label,
                marker_color=charts.COLORS[model],opacity=opacity,text=[f"{v:.1f}" if v is not None else "" for v in values],
                textposition="outside",cliponaxis=False,customdata=metadata,
                hovertemplate="%{x}<br>%{customdata[0]}–%{customdata[1]}<br>%{y:.2f} GW<extra>%{fullData.name}</extra>"))
        if model not in models:continue
        revisions.add_trace(go.Bar(x=names,y=delta,name=charts.series_name(model,run_label(anchor)+" − "+run_label(reference)),marker_color=revision_colors(delta),
            text=[f"{v:+.1f}" if v is not None else "" for v in delta],textposition="outside",cliponaxis=False,customdata=metadata,
            hovertemplate="%{x}<br>%{customdata[0]}–%{customdata[1]}<br>Δ %{y:+.2f} GW<extra>%{fullData.name}</extra>"))
    result={}
    for kind,fig in (("tenor-levels",levels),("tenor-revisions",revisions)):
        fig.update_layout(height=365,barmode="group",plot_bgcolor="#f8fafc",margin={"l":48,"r":10,"t":85,"b":65},
            font={'size':12},legend={"orientation":"h",'font':{'size':11},'maxheight':85},yaxis_title="Wind (GW)" if kind=="tenor-levels" else "Revision (GW)")
        fig.update_yaxes(tickfont_size=11,title_font_size=13)
        fig.update_xaxes(type="category",tickmode="array",tickvals=names,ticktext=revision_ticks if kind=='tenor-revisions' else ticks,tickangle=0,tickfont_size=10)
        if kind=='tenor-levels':
            fig.update_layout(height=430,margin={'t':35,'b':150},legend={'x':0,'xanchor':'left','y':-.32,'yanchor':'top'})
        result[kind]={"id":"custom-"+scope+"-"+kind,"figure":fig.to_plotly_json()}
    return result, products
