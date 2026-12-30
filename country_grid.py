"""Compact country cards: inline labels, hidden legends, expandable charts."""
from copy import deepcopy
import json
import shutil
from pathlib import Path

import plotly
import plotly.graph_objects as go

import backend
import charts
import country_view
import combined_chart


def frontend_path():
    """Serve the installed Plotly bundle locally; no CDN or new entitlement."""
    directory=backend.APP_DIR/'country_grid_frontend'
    target=directory/'plotly.min.js'
    source=Path(plotly.__file__).parent/'package_data/plotly.min.js'
    if not target.exists() or target.stat().st_size!=source.stat().st_size:shutil.copyfile(source,target)
    return str(directory)


def cards(items,data,notes=None,revisions=None,levels=None,empty_messages=None):
    result=[]
    for code in country_view.GRID_ORDER:
        if code not in items:continue
        item=combined_chart.build(items[code],revisions[code],code,levels=(levels or {}).get(code)) if revisions is not None and code in revisions else items[code]
        fig=go.Figure(deepcopy(item['figure']))
        charts.calendar_background(fig,data['date'])
        fig.update_layout(showlegend=False,autosize=True,height=None,
            margin={'l':30,'r':5,'t':28,'b':22},font={'size':10},
            legend={'orientation':'h','y':1,'yanchor':'bottom','font':{'size':10},'maxheight':90})
        fig.update_xaxes(tickfont_size=6,title=None)
        fig.update_yaxes(tickfont_size=7,title=None,nticks=3)
        fig.layout.annotations=tuple(a for a in fig.layout.annotations if a.text not in ('Daily','Revisions by tenor','Levels by tenor'))
        for annotation in fig.layout.annotations:annotation.font.size=7
        if revisions is not None and code in revisions:
            revision_top=fig.layout.yaxis2.domain[1]
            fig.add_annotation(name='country-revision-label',text='Δ GW by tenor',x=0,y=revision_top+.015,xref='paper',yref='paper',
                showarrow=False,xanchor='left',yanchor='bottom',font={'size':7,'color':'#64748b'})
            if not any(t.type=='bar' and t.yaxis=='y2' and any(v is not None for v in t.y) for t in fig.data):
                fig.add_annotation(name='country-revision-unavailable',text='No matched reference',x=.5,y=sum(fig.layout.yaxis2.domain)/2,xref='paper',yref='paper',
                    showarrow=False,font={'size':8,'color':'#64748b'})
            for trace in fig.data:
                if trace.type=='bar':trace.textposition='outside';trace.textfont.size=7
        if levels is not None and code in levels:
            fig.add_annotation(name='country-level-label',text='Levels GW',x=0,y=fig.layout.yaxis3.domain[1]+.015,xref='paper',yref='paper',
                showarrow=False,xanchor='left',yanchor='bottom',font={'size':7,'color':'#64748b'})
            fig.update_layout(yaxis2={'nticks':2},yaxis3={'nticks':2},xaxis2={'showticklabels':False})
            for trace in fig.data:
                if trace.type=='bar' and trace.yaxis=='y3' and trace.opacity is not None and trace.opacity<1:trace.textposition='none'
            if not any(t.type=='bar' and t.yaxis=='y3' and any(v is not None for v in t.y) for t in fig.data):
                fig.add_annotation(name='country-level-unavailable',text='Levels unavailable',x=.5,y=sum(fig.layout.yaxis3.domain)/2,xref='paper',yref='paper',
                    showarrow=False,font={'size':8,'color':'#64748b'})
        message=(empty_messages or {}).get(code)
        if message:
            fig.add_annotation(name='country-missing-input',text=message,x=.5,y=sum(fig.layout.yaxis.domain)/2,
                xref='paper',yref='paper',showarrow=False,font={'size':10,'color':'#b45309'},align='center',bgcolor='rgba(255,255,255,.92)')
        result.append({'id':code,'label':country_view.label(code),'flag':country_view.flag_source(code),'metric':data.get('metric','wind'),
                       'figure':json.loads(fig.to_json()),'notes':(notes or {}).get(code,[])})
    return result
