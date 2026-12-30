"""Synthetic, portable UI fixture; no private saved forecasts required."""
from copy import deepcopy
from datetime import date,timedelta
import backend
from test_backend import fixture

def cached_fixture():
    data=fixture();runs={}
    for slot in backend.SLOTS:
        issue=data['issues']['eceps'][slot];models={}
        for model in backend.MODELS:
            actual=data['issues'].get(model,{}).get(slot,issue)
            uk=deepcopy(data['wind']['eceps'][slot]);nwe=deepcopy(data['regions']['nwe']['wind']['eceps'][slot])
            countries={code:{'issue':actual,'values':deepcopy(uk if code=='GB_met_emb' else [10. if v is not None else None for v in uk])} for code in backend.DISPLAY_COUNTRIES}
            models[model]={'issue':actual,'countryRuns':countries,'retrievedAt':data['retrievedAt'],'scopes':{'UK':uk,'NWE':nwe}}
        runs[issue]={'ecIssue':issue,'date':issue[:10],'cycle':issue[11:13],'pairing':{'magmaArchiveUTC':models['magma']['issue']},'models':models}
    day=date.fromisoformat(data['date'])
    data['runHistory']={'dates':data['dates'],'issueDates':[(day-timedelta(days=i)).isoformat() for i in range(3,-1,-1)],'runs':runs,'completedAt':data['retrievedAt'],'warnings':[]}
    return data
