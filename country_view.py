"""Nine individual country views; the NWE aggregate remains six-country ex-UK."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import base64

import backend
import history
import refresh_scope

GRID_ORDER=('GB_met_emb','NWE','DE','FR','ES','NL','IT','DK','BE','IE')


def label(scope):return 'NWE ex-UK' if scope=='NWE' else backend.DISPLAY_COUNTRIES[scope]


def flag_source(scope):
    code='uk' if scope in ('UK','GB_met_emb') else 'eu' if scope=='NWE' else scope.lower()
    image=base64.b64encode((backend.APP_DIR/'assets'/f'{code}.svg').read_bytes()).decode('ascii')
    return 'data:image/svg+xml;base64,'+image


def collect(path):
    """Fetch only missing country means/norms; preserve original regional times."""
    data=backend.load_snapshot(path)
    service,auth=backend.engine('run_weather'),backend.auth_header()
    requested=datetime.now(timezone.utc).isoformat();warnings=[];jobs={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for issue,record in data['runHistory']['runs'].items():
            for model,run in record['models'].items():
                if not refresh_scope.includes(model):continue
                if not run['issue']:continue
                for code in backend.DISPLAY_COUNTRIES:
                    if code in run['countryRuns']:continue
                    jobs[pool.submit(history.fetch_mean_run,model,run['issue'],data['dates'],auth,code,**({'element':'solar'} if data.get('metric')=='solar' else {}))]=(issue,model,code)
        for job in as_completed(jobs):
            issue,model,code=jobs[job]
            try:
                run=job.result()
                run['countryRetrievedAt']=datetime.now(timezone.utc).isoformat()
                data['runHistory']['runs'][issue]['models'][model]['countryRuns'][code]=run
            except Exception as exc:warnings.append(issue+' '+model+' '+code+': '+history.source_error(exc))
    climate=data.setdefault('countryClimate',{})
    saved_countries=data.get('climateSource',{}).get('countries',{})
    for code in backend.DISPLAY_COUNTRIES:
        if code in climate or code in saved_countries:continue
        try:
            payload=service.api('/climate',{'start_dtg':data['dates'][0]+'T12:00:00Z',
                'end_dtg':data['dates'][-1]+'T12:00:00Z','element':data.get('metric','wind'),'location':code,
                'location_type':'country','interval':'base'},auth)
            climate[code]={'values':service.climate_values(payload,data['dates']),
                'retrievedAt':datetime.now(timezone.utc).isoformat(),'unit':'GW daily average',
                'source':service.BASE+'/climate','referencePeriod':'Supplier unspecified','capacityAdjustment':'Supplier unspecified'}
        except Exception as exc:warnings.append(code+' seasonal norm: '+type(exc).__name__)
    data['countryExtension']={'retrievedAt':requested,'completedAt':datetime.now(timezone.utc).isoformat(),
        'countries':list(backend.DISPLAY_COUNTRIES),'warnings':warnings,
        'scope':'Country-only extension. Spain and Italy are NOT added to NWE.'}
    return backend.save_snapshot(data)


def enrich(payload):
    """Add ephemeral scope arrays by country without changing raw/NWE data."""
    data=dict(payload);data['runHistory']=dict(payload['runHistory']);data['runHistory']['runs']={}
    dates=data['dates'];empty=[None]*len(dates)
    for issue,record in payload['runHistory']['runs'].items():
        copy=dict(record);copy['models']={}
        for model,run in record['models'].items():
            view=dict(run);view['scopes']=dict(run['scopes'])
            for code in backend.DISPLAY_COUNTRIES:
                raw=run['countryRuns'].get(code,{})
                values=raw.get('values',empty) if raw.get('issue')==run['issue'] else empty
                if model!='eceps':
                    ec=record['models']['eceps']['countryRuns'].get(code,{}).get('values',empty)
                    values=[v if e is not None else None for v,e in zip(values,ec)]
                view['scopes'][code]=values
            copy['models'][model]=view
        data['runHistory']['runs'][issue]=copy
    norms={}
    for code in backend.DISPLAY_COUNTRIES:
        if code in data.get('countryClimate',{}):
            norms[code]=data['countryClimate'][code]
        elif code in data.get('climateSource',{}).get('countries',{}):
            norms[code]={'values':backend.engine('run_weather').climate_values(data['climateSource']['countries'][code],dates),
                'retrievedAt':data['climateSource']['retrievedAt'],'referencePeriod':'Supplier unspecified'}
    data['countryViews']={code:{'seasonalNorm':norms.get(code,{})} for code in backend.DISPLAY_COUNTRIES}
    return data


def missing_selected(data,runs,models,code,selection_map=None):
    return [backend.MODELS[model]+' '+issue[:10]+'_'+str(int(issue[11:13]))+'z'
            for issue,record in runs.items() for model in models
            if selection_map is None or model in selection_map.get(issue,[])
            if not any(v is not None for v in record['models'][model]['scopes'].get(code,[]))]

def missing_nwe_constituents(data,runs,selection_map):
    """Explain absent inputs under each metric's explicitly configured basket."""
    missing=set()
    for issue,models in selection_map.items():
        record=runs.get(issue,{})
        for model in models:
            countries=record.get('models',{}).get(model,{}).get('countryRuns',{})
            for country in backend.generation_countries(data.get('metric','wind')):
                if not any(v is not None for v in countries.get(country,{}).get('values',[])):
                    missing.add(country)
    return sorted(missing)
