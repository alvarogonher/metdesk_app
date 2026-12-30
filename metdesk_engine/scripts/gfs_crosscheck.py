"""Supplementary GFS operational forecasts; never replace the primary EC run."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError


def attach_gfs(data, auth):
    from run_weather import api, fetch_run, NWE_COUNTRIES, sum_country_values
    checked = datetime.now(timezone.utc).isoformat()
    supplemental = {'model':'gfsop','name':'GFS op','retrievedAt':checked,
                    'pairing':'Same nominal initialization cycles as EC ENS; publication alignment not verified',
                    'issues':{},'scopes':{},'warnings':[]}
    data.setdefault('crossChecks',{})['gfsop'] = supplemental
    try:
        models = api('/models', {'location':'GB_met_emb','location_type':'country'}, auth)
        if not any(m.get('model')=='gfsop' for m in models['data']):
            raise ValueError('GFS operational is not entitled')
        discovery = api('/issues', {'model':'gfsop'}, auth)
        supplemental['issues'] = {s:i if i in discovery['data'] else None
                                  for s,i in data['issues']['eceps'].items()}
        codes = ['GB_met_emb'] + (list(NWE_COUNTRIES) if data.get('regions') else [])
        country_runs = {c:{} for c in codes}
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {(c,s):pool.submit(fetch_run,'gfsop',i,data['dates'],auth,c)
                    for c in codes for s,i in supplemental['issues'].items() if i}
            for (c,s),job in jobs.items():
                try:
                    country_runs[c][s] = job.result()
                except (ValueError,HTTPError,URLError,TimeoutError) as exc:
                    supplemental['warnings'].append(c+' '+s+': '+type(exc).__name__)
        empty = [None]*len(data['dates'])
        supplemental['countryRuns'] = country_runs
        supplemental['scopes']['UK'] = {s:country_runs['GB_met_emb'].get(s,{}).get('values',empty)
                                         for s in data['issues']['eceps']}
        if data.get('regions'):
            supplemental['scopes']['NWE'] = {s:sum_country_values([
                country_runs[c].get(s,{}).get('values',empty) for c in NWE_COUNTRIES])
                for s in data['issues']['eceps']}
    except (ValueError,HTTPError,URLError,TimeoutError) as exc:
        supplemental['warnings'].append('GFS op unavailable: '+type(exc).__name__)
    return supplemental
