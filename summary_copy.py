"""The displayed summary and both clipboard formats share identical source rows."""
import html
import re
from datetime import date

def direction_color(change):
    return '#16a34a' if change>1e-9 else '#dc2626' if change<-1e-9 else '#94a3b8'

def direction_marker(change,color=None):
    """Filled block arrows with a10/24-width shaft, identical across metrics."""
    glyph,name=('⬆','up-arrow') if change>1e-9 else ('⬇','down-arrow') if change<-1e-9 else ('↔','unchanged')
    color=color or direction_color(change)
    path='M12 1L0 13H7V23H17V13H24Z' if change>1e-9 or change<-1e-9 else 'M1 12L7 6V9H17V6L23 12L17 18V15H7V18Z'
    transform=' transform="rotate(180 12 12)"' if change<-1e-9 else ''
    markup=(f'<span class="summary-direction" role="img" aria-label="{name}" title="{name}" '
            f'style="display:inline-block;width:19px;vertical-align:-3px;line-height:1;color:{color}">'
            f'<svg class="summary-arrow-icon" width="17" height="19" viewBox="0 0 24 24" '
            f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><title>{glyph}</title>'
            f'<path fill="{color}" d="{path}"{transform}/></svg></span>')
    return glyph,markup

def movement_html(change,text):
    return '<strong style="color:'+direction_color(change)+'">'+html.escape(text)+'</strong>'

def update_heading(metric,scope,issue,references=()):
    icon={'Wind':'🌬️','Solar':'☀️','Renewables':'🌤️','Temperature':'🌡️'}[metric]
    if not issue:return f'{metric} update {icon} — {scope}, EC ENS run unavailable'
    day=date.fromisoformat(issue[:10]);cycle=str(int(issue[11:13]))+'z'
    refs=sorted({r for r in references if r},reverse=True)
    reference=' + '.join(reference_label(ref,issue) for ref in refs) or 'reference unavailable'
    if cycle=='6z' and issue[:10]+'T00:00:00Z' in refs:reference='today 0z'
    return f'{metric} update {icon} — {day.day} {day:%b}, EC ENS {scope} {cycle} versus {reference}:'

def reference_label(issue,current=None):
    if current and issue[:10]==current[:10]:return 'today '+str(int(issue[11:13]))+'z'
    day=date.fromisoformat(issue[:10])
    return f'{day:%a} {day.day} {day:%b} {int(issue[11:13])}z'

def delivery_dates(start,end):
    if start==end:return f'{start.day} {start:%b}'
    return f'{start.day}–{end.day} {end:%b}' if start.month==end.month else f'{start.day} {start:%b}–{end.day} {end:%b}'

def divergence_row(left,right,left_label='UK',right_label='NWE',temperature=False):
    """Only compare available rows with exactly matching dates and issue sources."""
    by_tenor={row.get('tenor'):row for row in right if row.get('available')}
    def direction(value):
        return ('warmer' if temperature else 'higher') if value>1e-9 else ('cooler' if temperature else 'lower') if value<-1e-9 else 'unchanged'
    parts=[]
    for row in left:
        other=by_tenor.get(row.get('tenor'))
        if not row.get('available') or not other or row.get('comparison')!=other.get('comparison'):continue
        a,b=direction(row['change']),direction(other['change'])
        if a!=b:parts.append(row['tenor']+': '+left_label+' '+a+'; '+right_label+' '+b)
    if not parts:return None
    title='Rest of NWE' if right_label=='NWE' else right_label
    text=title+' — divergence only: '+'; '.join(parts)+'.'
    return {'available':True,'text':text,'html':'<div style="margin-top:7px">'+html.escape(text)+'</div>'}


def descriptor(heading,rows):
    plain=heading+'\n\n'+'\n'.join(row['text'] for row in rows)
    rich='<div style="font:12px Arial,sans-serif;line-height:1.3;color:#172033">'
    heading_html=html.escape(heading)
    match=re.match(r'^(Wind|Solar|Renewables|Temperature) update',heading)
    if match:
        title=match.group();heading_html='<strong>'+title+'</strong>'+html.escape(heading[len(title):])
        heading_html=re.sub(r'(EC ENS .*? )(\d+z)( versus)',r'\1<strong>\2</strong>\3',heading_html,count=1)
    else:heading_html='<strong>'+heading_html+'</strong>'
    rich+='<p style="margin:0 0 5px">'+heading_html+'</p>'
    rich+=''.join('<div style="margin:0;padding:1px 0">'+(row.get('html') or html.escape(row['text']))+'</div>' for row in rows)
    return {'html':rich+'</div>','text':plain}
