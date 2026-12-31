"""Selected-country two-column view of the existing country cards/summaries.

Weather figures reuse exactly the source tabs; no BMRS chart or collector.
"""
from copy import deepcopy
from datetime import timedelta
import html
import json
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
import backend,charts,country_grid,country_view

grid=components.declare_component('metdesk_weather_overview_grid_v3',path=country_grid.frontend_path())
copyable=components.declare_component('metdesk_weather_overview_summary_v2',path=str(backend.APP_DIR/'summary_frontend'))
SCOPES=('GB_met_emb','NWE')
WEATHER=(('temperature','Temperature','°C'),('wind','Wind','GW'),('solar','Solar','GW'))
# Overview has fewer, wider cards than the country grids; scale their shared
# row height up a little without changing the source tabs' compact layout.
CHART_SCALE=1.25

def empty_card(day,metric,title,unit,scope):
    dates=[(day+timedelta(days=i)).isoformat() for i in range(1,15)]
    fig=go.Figure()
    fig.update_layout(xaxis=charts.daily_axis(dates,day.isoformat()),yaxis={'domain':[0,1]},
        margin={'l':30,'r':5,'t':42,'b':22},showlegend=False,paper_bgcolor='white',plot_bgcolor='white')
    fig.add_annotation(text='No selected '+title+' data',x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font={'size':11,'color':'#64748b'})
    charts.calendar_background(fig,day.isoformat())
    return {'id':scope,'label':country_view.label(scope),'metric':metric,'unit':unit,
        'flag':country_view.flag_source(scope),'figure':json.loads(fig.to_json()),'notes':['Load cached inputs and select a supported exact run.']}

def scope_title(scope):
    label=country_view.label(scope)
    return ('<div class="summary-scope-title"><img class="flag" alt="'+html.escape(label)+' flag" src="'
        +country_view.flag_source(scope)+'"> '+html.escape(label)+'</div>')

def cards(day,views,scopes=SCOPES):
    result=[]
    for metric,title,unit in WEATHER:
        by_scope={c['id']:c for c in (views.get(metric) or {}).get('cards',[])}
        for index,scope in enumerate(scopes):
            item=deepcopy(by_scope[scope]) if scope in by_scope else empty_card(day,metric,title,unit,scope)
            item.update(id=metric+'-'+scope+('-right' if index and scope==scopes[0] else ''),label=country_view.label(scope)+' · '+title,
                unit=unit,scope=scope,weather=metric)
            result.append(item)
    return result

def run(day,shared,views):
    scopes=(shared['left'],shared['right'])
    st.markdown('### Weather overview')
    grid(cards=cards(day,views,scopes),columns=2,chart_scale=CHART_SCALE,show_revisions=shared['revisions'],show_levels=shared['levels'],key='weather-overview-cards',default=None)
    for metric,title in (('temperature','Temperature summaries'),('wind','Wind summaries'),('solar','Solar summaries')):
        with st.container(border=True,key='overview-'+metric+'-summaries'):
            st.markdown('**'+title+'**')
            for index,(column,scope) in enumerate(zip(st.columns(2,gap='small'),scopes)):
                with column:
                    st.markdown(scope_title(scope),unsafe_allow_html=True)
                    descriptor=(views.get(metric) or {}).get('summaries',{}).get(scope)
                    if descriptor:copyable(**descriptor,key='overview-summary-'+metric+'-'+str(index)+'-'+scope,default=None)
                    else:st.caption('No selected EC ENS summary available.')
    st.caption('Weather charts reuse cached MetDesk data. NWE definitions are unchanged: Wind six-country, Solar five-country, temperature population-weighted.')
