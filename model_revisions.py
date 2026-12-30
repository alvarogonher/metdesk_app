"""Country revision rows for selected models/runs only."""
from datetime import date
import math

import backend
import country_view
import history_charts
import selected_comparison
import tenor_view

TABLE_ORDER=('NWE','DE','GB_met_emb','FR','ES','NL','IT','DK','BE','IE')


def column(product):
    start,end=date.fromisoformat(product['start']),date.fromisoformat(product['end'])
    dates=f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
    return product['name']+' · '+dates


def rows(data,plans,products,numeric=False):
    result=[]
    for country in TABLE_ORDER:
        if country not in plans:continue
        plan=plans[country]
        for model,name in backend.MODELS.items():
            if model not in plan['models']:continue
            issue=plan.get('modelAnchors',{}).get(model)
            actual=plan['runs'][issue]['models'][model]['issue'] if issue else None
            row={'Flag':country_view.flag_source(country),'Country':country_view.label(country),'Model':name,
                 'Latest selected issue / archive':actual or 'Unavailable'}
            for product in products:
                delta=selected_comparison.values(data,plan,model,country,product)[2]
                value=delta if numeric else 'Unavailable' if delta is None else history_charts.summary_marker(delta)[0]+' '+tenor_view.label(delta,True)
                row[column(product)]=value
            result.append(row)
    return result


def gradient(value,limit,metric='wind'):
    """One symmetric signed-GW scale, with a neutral zero and missing cells."""
    if value is None or not math.isfinite(float(value)):
        return 'background-color: #f1f3f5; color: #64748b'
    value=float(value)
    endpoint=((249,158,66) if value>=0 else (99,160,230)) if metric=='solar' else ((99,190,123) if value>=0 else (248,105,107))
    intensity=min(abs(value)/limit,1.) if limit>0 else 0.
    rgb=tuple(round(255+(channel-255)*intensity) for channel in endpoint)
    return 'background-color: #'+''.join(f'{channel:02x}' for channel in rgb)+'; color: #172033'


def format_revision(value):
    if value is None or not math.isfinite(float(value)):return 'Unavailable'
    return history_charts.summary_marker(float(value))[0]+' '+tenor_view.label(float(value),True)


def styled(frame,columns,metric='wind'):
    values=[float(v) for name in columns for v in frame[name] if v is not None and math.isfinite(float(v))]
    limit=max((abs(value) for value in values),default=0.)
    def solar_format(v):
        if v is None or not math.isfinite(float(v)):return 'Unavailable'
        marker='🟠' if v>1e-9 else '🔵' if v<-1e-9 else '⚪'
        rounded=round(float(v),1)
        return marker+' '+('0.0' if rounded==0 else f'{rounded:+.1f}')
    formatter=solar_format if metric=='solar' else format_revision
    styler=frame.style.format({name:formatter for name in columns},na_rep='Unavailable')
    if columns:
        styler=styler.apply(lambda cells:cells.map(lambda value:gradient(value,limit,metric)),axis=None,subset=columns)
    return styler
