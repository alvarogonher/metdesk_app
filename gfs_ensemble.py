"""Supplemental GFS ENS means; never relabel them as GFS operational."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone

import backend
import history


def collect(path):
    data=backend.load_snapshot(path)
    service,auth=backend.engine('run_weather'),backend.auth_header()
    available=set(service.api('/issues',{'model':'gfsens'},auth)['data'])
    checked=datetime.now(timezone.utc).isoformat();warnings=[];jobs={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for issue,record in data['runHistory']['runs'].items():
            run=record['models']['gfsens']
            if issue not in available or not record['models']['eceps']['issue']:continue
            run['issue']=issue
            for country in backend.DISPLAY_COUNTRIES:
                if country in run['countryRuns']:continue
                jobs[pool.submit(history.fetch_mean_run,'gfsens',issue,data['dates'],auth,country,**({'element':'solar'} if data.get('metric')=='solar' else {}))]=(issue,country)
        for job in as_completed(jobs):
            issue,country=jobs[job]
            try:
                payload=job.result();payload['countryRetrievedAt']=datetime.now(timezone.utc).isoformat()
                source=data['runHistory']['runs'][issue]['models']['gfsens']
                source['countryRuns'][country]=payload
                source['retrievedAt']=payload['countryRetrievedAt']
            except Exception as exc:warnings.append(issue+' '+country+': '+type(exc).__name__)
    empty=[None]*len(data['dates'])
    for issue,record in data['runHistory']['runs'].items():
        source=record['models']['gfsens'];raw=source['countryRuns']
        values={'UK':raw.get('GB_met_emb',{}).get('values',empty),
                'NWE':service.sum_country_values([raw.get(c,{}).get('values',empty) for c in sorted(backend.generation_countries(data.get('metric','wind')))])}
        source['scopes']={scope:[v if ec is not None else None for v,ec in zip(vals,record['models']['eceps']['scopes'][scope])]
                          for scope,vals in values.items()}
    data['gfsEnsembleExtension']={'retrievedAt':checked,'completedAt':datetime.now(timezone.utc).isoformat(),
        'model':'gfsens','unit':'GW daily average','warnings':warnings,
        'pairing':'Same nominal initialization as selected EC issue; not asserted simultaneous publication. Separate from gfsop.'}
    return backend.save_snapshot(data)
