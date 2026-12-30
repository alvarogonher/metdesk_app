"""Wind-style country revision table, with temperature-specific colours/units."""
import math
TABLE_ORDER=('NWE ex-UK','Germany','UK','France','Spain','Netherlands','Italy','Denmark','Belgium & Luxembourg','Ireland')

def column(name,start,end):
    days=f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'
    return name+' · '+days+' · Δ °C'

def number(value):
    if value is None or not math.isfinite(float(value)):return 'Unavailable'
    rounded=round(float(value),1)
    return '0.0' if rounded==0 else f'{rounded:+.1f}'

def formatted(value):
    text=number(value)
    if text=='Unavailable':return text
    marker='🔴' if value>1e-9 else '🔵' if value<-1e-9 else '⚪'
    return marker+' '+text

def gradient(value,limit):
    if value is None or not math.isfinite(float(value)):return 'background-color: #f1f3f5; color: #64748b'
    endpoint=(248,105,107) if value>=0 else (99,160,230)
    intensity=min(abs(value)/limit,1.) if limit else 0.
    rgb=tuple(round(255+(c-255)*intensity) for c in endpoint)
    return 'background-color: #'+''.join(f'{c:02x}' for c in rgb)+'; color: #172033'

def styled(frame,columns):
    values=[float(v) for col in columns for v in frame[col] if v is not None and math.isfinite(float(v))]
    limit=max((abs(v) for v in values),default=0.)
    style=frame.style.format({col:formatted for col in columns},na_rep='Unavailable')
    if columns:style=style.apply(lambda cells:cells.map(lambda v:gradient(v,limit)),axis=None,subset=columns)
    return style
