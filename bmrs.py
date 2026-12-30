"""Public Elexon daily surplus/margin, explicitly loaded into RAM only.

Latest endpoints publish native daily D+2..D+14 forecasts in MW. These are NOT
daily-average MetDesk generation series, and not a reconstructed historical run.
"""
from copy import deepcopy
from datetime import date,datetime,timedelta,timezone
from threading import RLock
from urllib.request import Request,urlopen
import json,math
import plotly.graph_objects as go
import charts,country_view,memory_store

BASE='https://data.elexon.co.uk/bmrs/api/v1'
SOURCES={'surplus':{'dataset':'OCNMFD','path':'/forecast/surplus/daily','label':'Surplus','color':'#2563eb'},
         'margin':{'dataset':'OCNMFD2','path':'/forecast/margin/daily','label':'Margin','color':'#f97316'}}

def state():
    store=memory_store.get()
    with store['wind_lock']:
        return store.setdefault('bmrs_daily',{'lock':RLock(),'series':{},'errors':{}})

def snapshot():
    store=state()
    with store['lock']:return deepcopy({'series':store['series'],'errors':store['errors']})

def retrieved_at():
    times=[v['retrievedAt'] for v in snapshot()['series'].values()]
    return max(times,key=lambda s:datetime.fromisoformat(s.replace('Z','+00:00'))) if times else None

def parse(payload,metric):
    spec=SOURCES[metric]
    if spec['dataset'] not in payload.get('metadata',{}).get('datasets',[]):raise ValueError('Unexpected Elexon dataset')
    if not isinstance(payload.get('data'),list) or not payload['data']:raise ValueError('No BMRS daily forecast data returned')
    rows={}
    for row in payload['data']:
        day=date.fromisoformat(row['forecastDate']).isoformat();published=row['publishTime']
        stamp=datetime.fromisoformat(published.replace('Z','+00:00'))
        if stamp.tzinfo is None:raise ValueError('BMRS publication time has no timezone')
        value=row.get(metric)
        if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value)):raise ValueError('Invalid BMRS daily forecast value')
        old=rows.get(day)
        if old:
            previous=datetime.fromisoformat(old['publishTime'].replace('Z','+00:00'))
            if stamp==previous and old['mw']!=value:raise ValueError('Conflicting same-publication BMRS daily values')
            if stamp<=previous:continue
        rows[day]={'forecastDate':day,'publishTime':published,'mw':value}
    return {'dataset':spec['dataset'],'endpoint':BASE+spec['path'],'rows':rows}

def fetch(metric):
    url=BASE+SOURCES[metric]['path']+'?format=json'
    with urlopen(Request(url,headers={'Accept':'application/json','User-Agent':'Weather-Overview/1.0'}),timeout=25) as response:
        payload=json.load(response)
    result=parse(payload,metric);result['retrievedAt']=datetime.now(timezone.utc).isoformat()
    return result

def refresh():
    """Two sequential public requests. Independent failure retains successful cache."""
    store=state();errors={}
    with store['lock']:
        for metric in SOURCES:
            try:store['series'][metric]=fetch(metric)
            except Exception as error:
                code=getattr(error,'code',None)
                errors[metric]=('HTTP '+str(code)) if code else type(error).__name__
        store['errors']=errors
    return snapshot()

def make_card(day,data=None):
    data=snapshot() if data is None else data;series=data['series']
    dates=sorted({d for value in series.values() for d in value['rows']})
    fig=go.Figure()
    for metric,spec in SOURCES.items():
        source=series.get(metric)
        if not source:continue
        rows=[source['rows'].get(d) for d in dates]
        fig.add_scatter(x=dates,y=[r['mw']/1000 if r and r['mw'] is not None else None for r in rows],
            name=spec['label']+' · '+spec['dataset'],mode='lines',connectgaps=False,
            line={'color':spec['color'],'width':3.8},
            customdata=[[r['publishTime'] if r else None,source['retrievedAt']] for r in rows],
            hovertemplate='%{x}<br>'+spec['label']+': %{y:.1f} GW<br>Published: %{customdata[0]}<br>Retrieved: %{customdata[1]}<br>Dataset: '+spec['dataset']+'<extra></extra>')
    axis_dates=dates or [(day+timedelta(days=i)).isoformat() for i in range(2,15)]
    fig.update_xaxes(**charts.daily_axis(axis_dates))
    fig.update_layout(showlegend=False,margin={'l':30,'r':5,'t':42,'b':22},height=None,
        paper_bgcolor='white',plot_bgcolor='white',font={'size':10},yaxis={'title':'GW','zeroline':True})
    if not series:fig.add_annotation(text='Load BMRS below',x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font={'size':11,'color':'#64748b'})
    charts.calendar_background(fig,day.isoformat(),product_labels=False)
    return {'id':'bmrs-GB_met_emb','scope':'GB_met_emb','weather':'bmrs','metric':'bmrs','unit':'GW',
        'label':'GB · BMRS Surplus / Margin','flag':country_view.flag_source('GB_met_emb'),
        'notes':[],
        'figure':json.loads(fig.to_json())}
