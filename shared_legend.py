"""One common (informational) legend for the nine selected-country charts."""
import html


def legend_html(items):
    entries={}
    for item in items:
        for trace in item['figure']['data']:
            name=trace.get('name')
            if not name or trace.get('showlegend') is False:continue
            entries.setdefault(name,trace)
    fragments=[]
    for name,trace in entries.items():
        line=trace.get('line',{})
        color=html.escape(str(line.get('color','#64748b')),quote=True)
        opacity=float(trace.get('opacity',1))
        width=float(line.get('width',2))
        dash={'dash':'7 4','dot':'2 3','dashdot':'7 3 2 3'}.get(line.get('dash'),'')
        if trace.get('fill')=='tonexty':
            fill=html.escape(str(trace.get('fillcolor','rgba(37,99,235,.12)')),quote=True)
            swatch=f'<svg width="34" height="14" viewBox="0 0 34 14" aria-hidden="true"><rect x="1" y="2" width="32" height="10" fill="{fill}" stroke="{color}"/></svg>'
        else:
            swatch=f'<svg width="34" height="14" viewBox="0 0 34 14" aria-hidden="true"><line x1="1" x2="33" y1="7" y2="7" stroke="{color}" stroke-width="{max(1,width)}" stroke-dasharray="{dash}" opacity="{opacity}"/></svg>'
        fragments.append('<span class="common-legend-item">'+swatch+'<span>'+html.escape(name)+'</span></span>')
    return '<div class="common-country-legend">'+''.join(fragments)+'</div>'
