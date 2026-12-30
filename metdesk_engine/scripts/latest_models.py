"""Latest auxiliary views, explicitly separate from publication-paired revisions."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from urllib.error import HTTPError,URLError
from zoneinfo import ZoneInfo


def collect_latest(data,auth):
    from run_weather import api,fetch_run,NWE_COUNTRIES,sum_country_values
    result={'retrievedAt':datetime.now(timezone.utc).isoformat(),'models':{},'warnings':[],
            'method':'Latest available GFS operational issue and completed MAGMA hourly archive. Not synchronised to the older EC report snapshot; not used for revision-disagreement scoring.'}
    now=datetime.now(timezone.utc)
    report_end=datetime.fromisoformat(data['date']+'T23:59:59.999999').replace(tzinfo=ZoneInfo('Europe/London')).astimezone(timezone.utc)
    now=min(now,report_end)
    result['cutoff']=now.isoformat()
    for model in ('magma','gfsop'):
        try:
            discovery=api('/issues',{'model':model},auth)
            cutoff=now.replace(minute=0,second=0,microsecond=0) if model=='magma' else now
            available=[i for i in discovery['data'] if datetime.fromisoformat(i.replace('Z','+00:00'))<=cutoff]
            issue=max(available) if available else None
            if not issue:raise ValueError('No completed issue')
            codes=['GB_met_emb',*NWE_COUNTRIES] if data.get('regions') else ['GB_met_emb']
            countries={}
            with ThreadPoolExecutor(max_workers=4) as pool:
                jobs={c:pool.submit(fetch_run,model,issue,data['dates'],auth,c) for c in codes}
                for code,job in jobs.items():
                    try:countries[code]=job.result()
                    except (ValueError,HTTPError,URLError,TimeoutError) as exc:
                        result['warnings'].append(model+' '+code+': '+type(exc).__name__)
            empty=[None]*len(data['dates'])
            scopes={'UK':countries.get('GB_met_emb',{}).get('values',empty)}
            if data.get('regions'):
                scopes['NWE']=sum_country_values([countries.get(c,{}).get('values',empty) for c in NWE_COUNTRIES])
            result['models'][model]={'issue':issue,'scopes':scopes,'countryRuns':countries,
                                    'discoveryCreated':discovery['request']['created']}
        except (ValueError,HTTPError,URLError,TimeoutError) as exc:
            result['warnings'].append(model+': '+type(exc).__name__)
    return result


def figures(data):
    import plotly.graph_objects as go
    from wind_charts import daily_tick,clock,add_seasonal_norm
    latest=data.get('latestAuxiliary',{})
    result=[]
    scopes={'UK':data,**({'NWE':next(iter(data['regions'].values()))} if data.get('regions') else {})}
    for scope,source in scopes.items():
        fig=go.Figure();slot='t06' if data.get('deliveryCycle')=='06' else 't00'
        ec_issue=data['issues']['eceps'].get(slot)
        if ec_issue:
            fig.add_trace(go.Scatter(x=data['dates'],y=source['wind']['eceps'][slot],mode='lines',
                name='EC ENS '+str(int(slot[1:]))+'z',line={'color':'#2563eb','width':2.5},connectgaps=False,
                hovertemplate='%{x}<br>EC report snapshot: %{y:.2f} GW<extra>%{fullData.name}</extra>'))
        for model,name,color in [('magma','MAGMA','#f97316'),('gfsop','GFS op','#16a34a')]:
            run=latest.get('models',{}).get(model)
            if not run:continue
            legend=name+' '+(clock(run['issue']).split(' ')[0] if model=='magma' else str(int(run['issue'][11:13]))+'z')
            fig.add_trace(go.Scatter(x=data['dates'],y=run.get('scopes',{}).get(scope,[None]*len(data['dates'])),
                mode='lines',name=legend,line={'color':color,'width':2},connectgaps=False,
                hovertemplate='%{x}<br>Latest available model view: %{y:.2f} GW<br>Issue: '+run['issue']+'<extra>%{fullData.name}</extra>'))
        add_seasonal_norm(fig,source)
        fig.update_layout(height=270,margin={'l':43,'r':10,'t':38,'b':42},font={'family':'Arial','size':9},
            legend={'orientation':'h','y':1.02,'font':{'size':8},'bgcolor':'rgba(0,0,0,0)'},plot_bgcolor='#f8fafc',
            xaxis={'type':'date','tickmode':'array','tickvals':data['dates'],
                   'range':[(datetime.fromisoformat(data['dates'][0])-timedelta(hours=12)).isoformat(),
                            (datetime.fromisoformat(data['dates'][-1])+timedelta(hours=12)).isoformat()],
                   'ticktext':[daily_tick(day) for day in data['dates']],'tickfont':{'size':7}},
            yaxis={'title':'Wind (GW)','rangemode':'tozero','tickfont':{'size':8}})
        result.append({'id':'latest-'+scope.lower()+'-daily-models',
            'title':scope+' · latest model levels','figure':fig.to_plotly_json()})
    return result
