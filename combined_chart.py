"""One expandable figure: Daily, tenor revisions and optional tenor levels."""
from copy import deepcopy

import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build(daily,revisions,scope,levels=None):
    panels=[daily,revisions]+([levels] if levels is not None else [])
    fig=make_subplots(rows=len(panels),cols=1,shared_xaxes=False,
        row_heights=[.5,.25,.25] if levels is not None else [.67,.33],
        vertical_spacing=.12 if levels is not None else .22,
        subplot_titles=('Daily','Revisions by tenor','Levels by tenor') if levels is not None else ('Daily','Revisions by tenor'))
    for row,item in enumerate(panels,1):
        source=go.Figure(deepcopy(item['figure']))
        for trace in source.data:
            if row>=2:
                trace.showlegend=False
                if isinstance(trace.meta,dict):trace.legendgroup=trace.meta.get('model','')+trace.meta.get('anchor','')
            fig.add_trace(trace,row=row,col=1)
        for axis,method in ((source.layout.xaxis,fig.update_xaxes),(source.layout.yaxis,fig.update_yaxes)):
            settings={k:v for k,v in axis.to_plotly_json().items() if k not in ('domain','anchor','matches')}
            method(**settings,row=row,col=1)
        for shape in source.layout.shapes:
            settings=shape.to_plotly_json()
            settings.update(xref='x' if row==1 else 'x'+str(row),yref='y domain' if row==1 else 'y'+str(row)+' domain')
            fig.add_shape(**settings)
    fig.update_layout(height=560,autosize=True,barmode='group',plot_bgcolor='#ffffff',paper_bgcolor='rgba(0,0,0,0)',
        font={'size':12},margin={'l':48,'r':10,'t':110,'b':55},
        legend={'orientation':'h','y':1.12,'yanchor':'bottom','font':{'size':10},'maxheight':85,'bgcolor':'rgba(0,0,0,0)'})
    for annotation in fig.layout.annotations:
        annotation.font.size=12
        annotation.x=0;annotation.xanchor='left'
    fig.update_yaxes(title_font_size=11,tickfont_size=10)
    fig.update_xaxes(tickfont_size=9)
    return {'id':'combined-'+scope+'-daily-revisions','figure':fig.to_plotly_json()}
