"""Matched-model UK/NWE charts and dated calendar product backgrounds."""
from copy import deepcopy
from datetime import date, datetime, timedelta

import numpy as np
import plotly.graph_objects as go

import backend

COLORS = {"eceps": "#2563eb", "magma": "#f97316", "gfsop": "#16a34a", "gfsens":"#9333ea",
          "ecaifs":"#0891b2", "ecaifsens":"#0d9488", "mdaifcno":"#db2777", "mdaifcne":"#a16207"}
WEEKEND_BACKGROUND='#f1f3f5'

def daily_axis(dates,report_date=None):
    """Consistent daily ticks with supplier-data-driven automatic date ranges."""
    days=([date.fromisoformat(report_date)+timedelta(days=i) for i in range(1,15)] if report_date
          else [date.fromisoformat(str(value)[:10]) for value in dates])
    if not days:return {'type':'date','tickangle':0}
    return {'type':'date','tickmode':'array','tickvals':[d.isoformat() for d in days],
            'ticktext':[f'{d.day} {d:%b}<br>{d:%a}' for d in days],
            'tickangle':0,'autorange':True}

def model_color(model,data=None):
    return COLORS[model]


def run_id(issue):
    return issue[:10]+"_"+str(int(issue[11:13]))+"z" if issue else "unavailable"


def series_name(model, label):
    return backend.MODELS[model]+" · "+label


def legend_run_id(issue):
    """Space-saving legend ID; full ISO issue remains in hover/source audit."""
    return issue[8:10]+'_'+str(int(issue[11:13]))+'z' if issue else 'unavailable'


def product_reference_id(data, product):
    if product['reference']!='previous':
        return run_id(data['issues']['eceps'].get(product['reference']))
    selected={slot for day,slot in zip(data['dates'],data['referenceSlots'])
              if product['start'].isoformat()<=day<=product['end'].isoformat() and slot}
    return " + ".join(run_id(data['issues']['eceps'].get(slot)) for slot in ('y06','y00') if slot in selected) or 'unavailable'


def model_view(data, scope, model):
    source = data if scope == "UK" else data["regions"]["nwe"]
    helpers = backend.engine("compact_weather")
    return helpers.primary_view(source) if model == "eceps" else helpers.auxiliary_view(data, source, model, scope)


def periods(data):
    """One EC-selected product/date/cycle plan shared by both regions/models."""
    helpers = backend.engine("compact_weather")
    result = []
    sources = (data, data["regions"]["nwe"])
    for name, start, end in helpers.display_tenors(data):
        current, reference, qualifier = "t00", "previous", "morning 0z comparison"
        if data.get("deliveryCycle") == "06":
            if all(helpers.mean(s, "t06", start, end) is not None and helpers.mean(s, "t00", start, end) is not None for s in sources):
                current, reference, qualifier = "t06", "t00", "6z vs today 0z"
                if name == "Bal-Wk" and any(v is None for day, v in zip(data["dates"], data["wind"]["eceps"]["t06"]) if start.isoformat() <= day <= end.isoformat()):
                    qualifier += "; 0z-backed Bal-Wk tail"
            else:
                qualifier = "earlier 0z comparison, not a 6z update"
        if not any(helpers.mean(s, current, start, end) is not None for s in sources):
            continue
        result.append({"name": name, "start": start, "end": end, "current": current,
                       "reference": reference, "qualifier": qualifier})
    return result


def desk_selection_requirements(payload, anchor):
    data=backend.view_for_cycle(payload,anchor[11:13])
    current_ids,reference_ids=set(),set()
    helpers=backend.engine('compact_weather')
    for product in periods(data):
        current_ids.add(data['issues']['eceps'].get(product['current']))
        if '0z-backed' in product['qualifier']:
            current_ids.add(data['issues']['eceps'].get('t00'))
        if not all(helpers.mean(source,product['reference'],product['start'],product['end']) is not None
                   for source in (data,data['regions']['nwe'])):
            continue
        if product['reference']=='previous':
            for day,slot in zip(data['dates'],data['referenceSlots']):
                if slot and product['start'].isoformat()<=day<=product['end'].isoformat():
                    reference_ids.add(data['issues']['eceps'].get(slot))
        else:
            reference_ids.add(data['issues']['eceps'].get(product['reference']))
    return current_ids-{None},reference_ids-{None}


def member_values(data, scope, slot, member):
    bundle = data.get("ensembleMembers", {})
    run = bundle.get("runs", {}).get(slot, {})
    if run.get("issue") != data["issues"]["eceps"].get(slot):
        return [None] * len(data["dates"])
    values = run.get("scopes", {}).get(scope, {}).get(member, [None] * len(data["dates"]))
    if len(values) != len(data["dates"]):
        return [None] * len(data["dates"])
    source = data if scope == "UK" else data["regions"]["nwe"]
    return [v if ec is not None else None for v, ec in zip(values, source["wind"]["eceps"][slot])]


def member_mean(data, scope, slot, member, product):
    values = member_values(data, scope, slot, member) if slot != "previous" else [
        member_values(data, scope, ref, member)[i] if ref else None
        for i, ref in enumerate(data["referenceSlots"])]
    if slot in ("t06", "y06") and product["name"] == "Bal-Wk":
        old = member_values(data, scope, slot[0] + "00", member)
        covered = [day for day, value in zip(data["dates"], values) if value is not None]
        if covered:
            values = [old[i] if value is None and day > covered[-1] else value
                      for i, (day, value) in enumerate(zip(data["dates"], values))]
    return backend.engine("wind_charts").period_mean(data["dates"], values, product["start"], product["end"])


def available_members(data):
    slot = "t" + data.get("deliveryCycle", "00")
    runs = data.get("ensembleMembers", {}).get("runs", {}).get(slot, {}).get("scopes", {})
    ids = set(runs.get("UK", {})) & set(runs.get("NWE", {}))
    return sorted((m for m in ids if any(v is not None for v in runs["UK"][m]) and any(v is not None for v in runs["NWE"][m])),
                  key=lambda m: (m == "control", int(m) if m.isdigit() else 0))


def ensemble_band(data, scope):
    slot = "t" + data.get("deliveryCycle", "00")
    # Perturbed members only: control is not included in the percentile band.
    ids = [m for m in available_members(data) if m != "control"]
    lower, upper, counts = [], [], []
    for i in range(len(data["dates"])):
        values = [member_values(data, scope, slot, member)[i] for member in ids]
        counts.append(sum(v is not None for v in values))
        if not values or any(v is None for v in values):
            lower.append(None); upper.append(None)
        else:
            lo, hi = np.percentile(values, [10, 90])
            lower.append(float(lo)); upper.append(float(hi))
    return lower, upper, counts


def detail_charts(data, scope, models, members=(), spread=False, show_reference=True, bar_labels=True, reference_models=None):
    helpers = backend.engine("compact_weather")
    products = periods(data)
    names = [p["name"] for p in products]
    levels, revisions, daily = go.Figure(), go.Figure(), go.Figure()
    metadata = [[p["start"].isoformat(), p["end"].isoformat(), p["qualifier"]] for p in products]
    reference_models=models if reference_models is None else reference_models
    for model in (m for m in backend.MODELS if m in set(models)|set(reference_models)):
        source = model_view(data, scope, model)
        new = [helpers.mean(source, p["current"], p["start"], p["end"]) for p in products]
        old = [helpers.mean(source, p["reference"], p["start"], p["end"]) for p in products]
        delta = [a-b if a is not None and b is not None and model in models and model in reference_models else None for a, b in zip(new, old)]
        name, color = backend.MODELS[model], COLORS[model]
        current_ids=[run_id(data['issues']['eceps'].get(p['current']))+(' (0z tail)' if '0z-backed' in p['qualifier'] else '') for p in products]
        reference_ids=[product_reference_id(data,p) for p in products]
        for labels,values,opacity,role,enabled in ((reference_ids,old,.3,' (ref)',show_reference and model in reference_models),
                                                   (current_ids,new,1,'',model in models)):
            if not enabled:continue
            for run_label in dict.fromkeys(labels):
                vals=[v if label==run_label else None for v,label in zip(values,labels)]
                if not any(v is not None for v in vals):continue
                levels.add_trace(go.Bar(x=names,y=vals,name=series_name(model,run_label)+role,marker_color=color,opacity=opacity,
                    customdata=metadata,text=[f'{v:.1f}' if v is not None and bar_labels else '' for v in vals],
                    textposition='outside',cliponaxis=False,hovertemplate='%{x}<br>%{customdata[0]}–%{customdata[1]}<br>%{customdata[2]}<br>%{y:.2f} GW<extra>%{fullData.name}</extra>'))
        if model in models:
            pairs=[a+' − '+b for a,b in zip(current_ids,reference_ids)]
            for pair in dict.fromkeys(pairs):
                vals=[v if label==pair else None for v,label in zip(delta,pairs)]
                if not any(v is not None for v in vals):continue
                revisions.add_trace(go.Bar(x=names,y=vals,name=series_name(model,pair),marker_color=color,customdata=metadata,
                    text=[(f'{v:+.1f}<br>({100*v/b:+.1f}%)' if b else f'{v:+.1f}') if v is not None and bar_labels else '' for v,b in zip(vals,old)],
                    textposition='outside',cliponaxis=False,hovertemplate='%{x}<br>%{customdata[0]}–%{customdata[1]}<br>%{customdata[2]}<br>Δ %{y:+.2f} GW<extra>%{fullData.name}</extra>'))
        if model not in models:continue
        slot = "t" + data.get("deliveryCycle", "00")
        daily.add_trace(go.Scatter(x=data["dates"], y=source["wind"]["eceps"][slot], mode="lines+markers",
            name=name, line={"color": color, "width": 2.5}, marker_size=4, connectgaps=False,
            hovertemplate="%{x}<br>%{y:.2f} GW<extra>%{fullData.name}</extra>"))
    if "eceps" in models:
        if spread:
            lower, upper, counts = ensemble_band(data, scope)
            daily.add_trace(go.Scatter(x=data["dates"], y=lower, mode="lines", line_width=0, showlegend=False,
                                      hoverinfo="skip", connectgaps=False))
            daily.add_trace(go.Scatter(x=data["dates"], y=upper, mode="lines", line_width=0,
                fill="tonexty", fillcolor="rgba(37,99,235,.12)", name="EC members · P10–P90", customdata=counts,
                hovertemplate="%{x}<br>P90 %{y:.2f} GW<br>%{customdata} perturbed members<extra></extra>", connectgaps=False))
        for member in members:
            slot = "t" + data.get("deliveryCycle", "00")
            daily.add_trace(go.Scatter(x=data["dates"], y=member_values(data, scope, slot, member), mode="lines",
                name="EC member " + member, line={"color": "#7c3aed", "width": 1}, opacity=.5, connectgaps=False))
            new = [member_mean(data, scope, p["current"], member, p) for p in products]
            old = [member_mean(data, scope, p["reference"], member, p) for p in products]
            for fig, values in ((levels, new), (revisions, [a-b if a is not None and b is not None else None for a,b in zip(new,old)])):
                fig.add_trace(go.Scatter(x=names, y=values, mode="markers", name="EC member " + member,
                    marker={"color": "#7c3aed", "size": 5}, opacity=.6, customdata=metadata,
                    hovertemplate="%{x}<br>%{customdata[0]}–%{customdata[1]}<br>%{y:.2f} GW<extra>%{fullData.name}</extra>"))
    source = data if scope == "UK" else data["regions"]["nwe"]
    backend.engine("wind_charts").add_seasonal_norm(daily, source)
    result = {}
    for kind, fig, ytitle in (("tenor-levels", levels, "Mean wind (GW)"), ("tenor-revisions", revisions, "Wind revision (GW)"),
                             ("daily-levels", daily, "Wind (GW)")):
        fig.update_layout(height=380, barmode="group", plot_bgcolor="#f8fafc", paper_bgcolor="rgba(0,0,0,0)",
            font={"family": "Arial", "size": 11}, legend={"orientation": "h", "y": 1.08, "bgcolor": "rgba(0,0,0,0)"},
            margin={"l": 50, "r": 15, "t": 90, "b": 60}, yaxis={"title": ytitle, "zeroline": True, "zerolinewidth": 2})
        fig.update_layout(legend={"y":1,"yanchor":"bottom","font":{"size":8},"maxheight":70})
        if kind == "daily-levels":
            fig.update_xaxes(type="date", tickmode="array", tickvals=data["dates"], ticktext=[backend.engine("wind_charts").daily_tick(d) for d in data["dates"]],
                             tickangle=0, tickfont={"size": 8},
                             range=[(datetime.fromisoformat(data["dates"][0])-timedelta(hours=12)).isoformat(),
                                    (datetime.fromisoformat(data["dates"][-1])+timedelta(hours=12)).isoformat()])
        else:
            ticktext = []
            for p in products:
                short = p["name"].split(" (")[0].split(" covered")[0]
                if "covered" in p["name"]:
                    short += "*"
                ticktext.append(f"{short}<br>{p['start'].day}–{p['end'].day} {p['end']:%b}")
            fig.update_xaxes(type="category", categoryorder="array", categoryarray=names,
                             tickmode="array", tickvals=names, ticktext=ticktext, tickangle=0, tickfont={"size": 9})
        result[kind] = {"id": "detail-" + scope.lower() + "-" + kind, "figure": fig.to_plotly_json()}
    return result


def tenor_weekend_background(fig,products):
    """Shade full weekend category buckets, using the daily chart's pale grey."""
    fig.layout.shapes=tuple(s for s in fig.layout.shapes if not str(s.name or '').startswith('tenor-weekend-'))
    fig.update_layout(plot_bgcolor='#ffffff')
    for i,product in enumerate(products):
        if not product['name'].startswith('WE'):continue
        fig.add_shape(name='tenor-weekend-'+str(i),type='rect',xref='x',yref='y domain',
            x0=i-.5,x1=i+.5,y0=0,y1=1,fillcolor=WEEKEND_BACKGROUND,
            opacity=1,line_width=0,layer='below')
    return fig


def calendar_background(fig, report_date, product_labels=True, dark_weekends=True):
    """Calendar only; annotations are product boundaries, not forecast signals."""
    ticks = list(fig.layout.xaxis.tickvals or [])
    if fig.layout.xaxis.type != "date" or not ticks:
        return fig
    days = [date.fromisoformat(str(d)[:10]) for d in ticks]
    first, last = min(days), max(days)
    # Remove the old/light weekend overlays, preserving unrelated shapes.
    fig.layout.shapes = tuple(s for s in fig.layout.shapes if str(s.name or '').startswith('tenor-weekend-') or s.fillcolor not in ("#cbd5e1", "#475569", "#dbeafe", WEEKEND_BACKGROUND))
    fig.update_layout(plot_bgcolor='#ffffff')
    # In a combined Daily + tenor figure, calendar overlays belong only to
    # the Daily subplot, never across the categorical revision panel below.
    daily_yref='y domain' if fig.layout.yaxis.domain and tuple(fig.layout.yaxis.domain)!=(0,1) else 'paper'
    fig.layout.annotations = tuple(a for a in fig.layout.annotations if not str(a.name or "").startswith("calendar-"))
    start = first - timedelta(days=first.weekday())
    current_monday = date.fromisoformat(report_date) - timedelta(days=date.fromisoformat(report_date).weekday())
    while start <= last:
        end = start + timedelta(days=6)
        left, right = max(start, first), min(end, last)
        x0 = datetime.combine(left, datetime.min.time()) - timedelta(hours=12)
        x1 = datetime.combine(right, datetime.min.time()) + timedelta(hours=12)
        offset = (start - current_monday).days // 7
        if product_labels:
            fig.add_shape(type="rect", xref="x", yref="paper", x0=x0.isoformat(), x1=x1.isoformat(),
                          y0=0, y1=1, fillcolor="#dbeafe", opacity=.02 if offset % 2 == 0 else .01, line_width=0, layer="below")
            suffix = "ongoing" if offset == 0 else f"Wk+{offset}" if offset > 0 else "prior"
            weekday_end=min(right,start+timedelta(days=4))
            midpoint=datetime.combine(left,datetime.min.time())+(datetime.combine(weekday_end,datetime.min.time())-datetime.combine(left,datetime.min.time()))/2 if weekday_end>=left else x0+(x1-x0)/2
            if weekday_end>=left:
                fig.add_annotation(name="calendar-week", x=midpoint.isoformat(), y=.97, xref="x", yref="paper",
                    text=f"Wk-{start.isocalendar().week}<br>({suffix})", showarrow=False, opacity=.65,yanchor="top",
                    font={"size": 11, "color": "#64748b"}, xanchor="right" if (right-left).days < 2 else "center")
        saturday, sunday = start + timedelta(days=5), end
        if saturday <= last and sunday >= first:
            we_left, we_right = max(saturday, first), min(sunday, last)
            wx0 = datetime.combine(we_left, datetime.min.time()) - timedelta(hours=12)
            wx1 = datetime.combine(we_right, datetime.min.time()) + timedelta(hours=12)
            if dark_weekends:
                fig.add_shape(type="rect", xref="x", yref="paper", x0=wx0.isoformat(), x1=wx1.isoformat(), y0=0, y1=1,
                              fillcolor=WEEKEND_BACKGROUND, opacity=1, line_width=0, layer="below")
            if product_labels:
                suffix = "" if offset == 0 else f" (WE+{offset})" if offset > 0 else ""
                fig.add_annotation(name="calendar-weekend", x=(wx0+(wx1-wx0)/2).isoformat(), y=.97, xref="x", yref="paper",
                    text=f"WE-{saturday.isocalendar().week}"+suffix.replace(" (","<br>("), showarrow=False, opacity=.65,yanchor="top",
                    font={"size": 10, "color": "#475569"})
        start += timedelta(days=7)
    if daily_yref!='paper':
        for shape in fig.layout.shapes:
            if shape.xref=='x' and shape.yref=='paper':shape.yref=daily_yref
        for annotation in fig.layout.annotations:
            if str(annotation.name or '').startswith('calendar-'):annotation.yref=daily_yref
    return fig
