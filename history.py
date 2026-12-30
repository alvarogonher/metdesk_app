"""Exact multi-day EC cycles and approximately dissemination-paired MAGMA."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
import re
import math
from copy import deepcopy

from bs4 import BeautifulSoup

import backend
import refresh_scope

CYCLES = ("00", "06", "12", "18")


def fetch_mean_run(model,issue,dates,auth,country='GB_met_emb',element='wind'):
    service=backend.engine('run_weather')
    if element=='wind' and model not in ('gfsens','ecaifsens','mdaifcne'):return service.fetch_run(model,issue,dates,auth,country)
    payload=service.api('/dtgs',{'model':model,'issue':issue,'element':element,'interval':'base'},auth)
    eligible=[day for day in payload['data'] if day[:10] in dates]
    if not eligible:return {'issue':issue,'values':[None]*len(dates),'coverage':[],'responseCreated':payload['request']['created']}
    params={'model':model,'issue':issue,'element':element,'interval':'base',
        'location':country,'location_type':'country','start_dtg':min(eligible),'end_dtg':max(eligible)}
    ensemble=model in ('eceps','gfsens','ecaifsens','mdaifcne')
    if ensemble:params.update(mean=1,members=0,percentiles=0)
    raw=service.api('/forecasts',params,auth)
    means={}
    for row in raw['data']:
        if (row.get('member')!='mean' if ensemble else row.get('member') not in ('',None)) or row['dtg'][:10] not in dates:continue
        day=row['dtg'][:10];value=row.get('value')
        if day in means:raise ValueError('Duplicate GFS ensemble mean date')
        if not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:raise ValueError('Invalid GFS ensemble mean')
        means[day]=value/1000
    return {'issue':issue,'values':[means.get(day) for day in dates],'coverage':sorted(means),'responseCreated':raw['request']['created']}


def schedule_all_cycles():
    source = backend.engine("run_weather")
    soup = BeautifulSoup(source.read_url(source.SCHEDULE), "html.parser")
    heading = next(h for h in soup.find_all(re.compile("^h[1-6]$"))
                   if h.get_text(" ", strip=True) == "IFS Medium-range Ensemble Forecast")
    rows = [[c.get_text(" ", strip=True) for c in row.find_all(["td", "th"], recursive=False)]
            for row in heading.find_next("table").find_all("tr")]
    header = rows[0]
    result = {}
    # Rows with omitted Stream/Type cells index times relative to Steps.
    for row in rows[1:]:
        for steps, cycles in (("150 to 360 by 6", ("00", "12")), ("93 to 144 by 3", ("06", "18"))):
            if steps not in row:
                continue
            i = row.index(steps)
            for cycle in cycles:
                if cycle in result:
                    continue
                offset = header.index(cycle + "z") - header.index("Steps (hours)")
                times = re.findall(r"\b\d{2}:\d{2}\b", row[i + offset])
                if times:
                    result[cycle] = times[-1]
    if set(result) != set(CYCLES):
        raise ValueError("All-cycle direct ENS schedule unavailable")
    return {"source": source.SCHEDULE, "retrievedAt": datetime.now(timezone.utc).isoformat(), "completionUTC": result}


def pair_magma(issue, archives, schedule, retrieved):
    if not schedule:
        return None, {"method": "unavailable", "reason": "No verified dissemination schedule"}
    cycle = issue[11:13]
    anchor = datetime.fromisoformat(issue[:10] + "T" + schedule[cycle] + ":00+00:00")
    initialization = datetime.fromisoformat(issue.replace("Z", "+00:00"))
    if anchor < initialization:
        anchor += timedelta(days=1)  # 18z completion/paired archive is next day.
    cutoff = min(anchor, retrieved.replace(minute=0, second=0, microsecond=0))
    completed = [x for x in archives if datetime.fromisoformat(x.replace("Z", "+00:00")) <= cutoff]
    archive = max(completed) if completed else None
    if not archive or (anchor-datetime.fromisoformat(archive.replace("Z", "+00:00"))).total_seconds() > 3600:
        return None, {"method": "unavailable", "scheduledCompletionUTC": anchor.isoformat(),
                      "reason": "No nearby completed archive; latest live view is not substituted"}
    return archive, {"method": "approximate direct-ENS dissemination schedule pairing",
                     "scheduledCompletionUTC": anchor.isoformat(), "magmaArchiveUTC": archive}


def source_error(exc):
    code=getattr(exc,'code',None)
    return 'HTTP '+str(code) if isinstance(code,int) else type(exc).__name__


def cached_country_runs(data,cache_paths=None):
    """Keep exact-issue country payloads, with original dates/timestamps.

    A failed archive endpoint must not erase a verified primary/latest snapshot.
    Cached issues are never re-dated or substituted for a different issue.
    """
    result={}
    def remember(model,run,country,source_dates,retrieved):
        if not run or not run.get('issue') or len(run.get('values',[]))!=len(source_dates):return
        values=dict(zip(source_dates,run['values']))
        aligned=[values.get(day) for day in data['dates']]
        if not any(v is not None for v in aligned):return
        key=(model,run['issue'],country)
        if key in result:return
        saved=deepcopy(run);saved['values']=aligned
        saved['coverage']=[day for day,v in zip(data['dates'],aligned) if v is not None]
        saved.setdefault('countryRetrievedAt',retrieved)
        result[key]=saved
    # Primary collection has just fetched these exact issues successfully.
    for model,runs in data.get('rawRuns',{}).items():
        for run in runs.values():remember(model,run,'GB_met_emb',data['dates'],data['retrievedAt'])
    for country,models in data.get('regions',{}).get('nwe',{}).get('countryRuns',{}).items():
        for model,runs in models.items():
            for run in runs.values():remember(model,run,country,data['dates'],data['retrievedAt'])
    for model,bundle in data.get('crossChecks',{}).items():
        for country,runs in bundle.get('countryRuns',{}).items():
            for run in runs.values():remember(model,run,country,data['dates'],bundle.get('retrievedAt',data['retrievedAt']))
    sources=[data]
    metric=data.get('metric','wind')
    for path in (backend.snapshots(metric=metric)[:30] if cache_paths is None else cache_paths):
        try:sources.append(backend.load_snapshot(path))
        except (ValueError,KeyError,OSError):continue
    for source in sources:
        if source.get('metric','wind')!=metric:continue
        for record in source.get('runHistory',{}).get('runs',{}).values():
            for model,run in record['models'].items():
                for country,payload in run.get('countryRuns',{}).items():
                    if payload.get('issue')==run['issue']:
                        remember(model,payload,country,source['dates'],run.get('retrievedAt') or source['retrievedAt'])
    return result

def stale_partial_run(data,run,observed):
    """Recent model issues may still be publishing; do not pin partial arrays."""
    if not run or all(v is not None for v in run.get('values',[])) and len(run.get('values',[]))==len(data['dates']):return False
    issue=datetime.fromisoformat(run['issue'].replace('Z','+00:00'))
    if not 0<=(observed-issue).total_seconds()<24*3600:return False
    stamp=run.get('countryRetrievedAt') or run.get('responseCreated')
    if not stamp:return True
    stamp=datetime.fromisoformat(stamp.replace('Z','+00:00'))
    if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
    return (observed-stamp).total_seconds()>120

def missing_native_dates(run,dates,native_dates):
    available=dict(zip(dates,run.get('values',[])))
    return any(available.get(day) is None for day in native_dates)


def collect(path):
    """Three prior calendar dates plus the selected report date, no older fallback."""
    data = backend.load_snapshot(path)
    service, auth = backend.engine("run_weather"), backend.auth_header()
    observed = datetime.now(timezone.utc)
    discoveries, warnings = {}, []
    for model in backend.MODELS:
        if not refresh_scope.includes(model):
            discoveries[model]=[]
            continue
        try:
            discoveries[model] = service.api("/issues", {"model": model}, auth)["data"]
        except Exception as exc:
            discoveries[model] = []
            warnings.append(model + " issue discovery: " + source_error(exc))
    try:
        schedule = schedule_all_cycles() if refresh_scope.includes('magma') else None
    except Exception as exc:
        schedule = None
        warnings.append("MAGMA alignment unavailable: " + type(exc).__name__)
    report_date = date.fromisoformat(data["date"])
    issue_dates = [(report_date-timedelta(days=i)).isoformat() for i in range(3, -1, -1)]
    cached=cached_country_runs(data)
    cached_records={}
    if not refresh_scope.includes('magma'):
        for old_path in backend.snapshots(data.get('metric','wind')):
            old=backend.load_snapshot(old_path)
            if old['dates']==data['dates']:
                for issue,record in old.get('runHistory',{}).get('runs',{}).items():cached_records.setdefault(issue,record)
    for model in backend.MODELS:
        discoveries[model]=sorted(set(discoveries[model])|{issue for m,issue,country in cached if m==model})
    runs, jobs = {}, {}
    codes = list(backend.DISPLAY_COUNTRIES)
    for day in issue_dates:
        for cycle in CYCLES:
            ec_issue = day + "T" + cycle + ":00:00Z"
            if datetime.fromisoformat(ec_issue.replace("Z", "+00:00")) > observed:
                continue
            magma_issue, pairing = pair_magma(ec_issue, discoveries["magma"], schedule["completionUTC"] if schedule else None, observed)
            if not refresh_scope.includes('magma') and ec_issue in cached_records:
                old=cached_records[ec_issue]
                magma_issue=old['models'].get('magma',{}).get('issue')
                pairing=deepcopy(old.get('pairing',pairing))
            model_issues = {"eceps": ec_issue if ec_issue in discoveries["eceps"] else None,
                            "magma": magma_issue if ec_issue in discoveries["eceps"] else None,
                            "gfsop": ec_issue if ec_issue in discoveries["gfsop"] else None,
                             "gfsens":ec_issue if ec_issue in discoveries['gfsens'] else None}
            model_issues.update({model:ec_issue if ec_issue in discoveries[model] else None
                                 for model in backend.MODELS if model not in model_issues})
            runs[ec_issue] = {"ecIssue": ec_issue, "date": day, "cycle": cycle,
                "pairing": pairing, "models": {m: {"issue": issue, "countryRuns": {},
                    "retrievedAt": None} for m, issue in model_issues.items()}}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for ec_issue, record in sorted(runs.items(),reverse=True):
            for model, model_run in record["models"].items():
                if model_run["issue"]:
                    native_dates=None
                    candidates=[cached.get((model,model_run['issue'],code)) for code in codes]
                    if refresh_scope.includes(model) and model!='magma' and any(stale_partial_run(data,saved,observed) for saved in candidates):
                        try:
                            native=service.api('/dtgs',{'model':model,'issue':model_run['issue'],'element':data.get('metric','wind'),'interval':'base'},auth)['data']
                            native_dates={d[:10] for d in native if d[:10] in data['dates']}
                        except Exception as error:warnings.append(ec_issue+' '+model+' coverage check: '+source_error(error))
                    for code in codes:
                        saved=cached.get((model,model_run['issue'],code))
                        if saved:
                            model_run['countryRuns'][code]=saved
                            model_run['retrievedAt']=max(model_run['retrievedAt'] or '',saved.get('countryRetrievedAt') or saved.get('responseCreated') or data['retrievedAt'])
                            if not (native_dates and stale_partial_run(data,saved,observed) and missing_native_dates(saved,data['dates'],native_dates)):continue
                        if refresh_scope.includes(model):jobs[pool.submit(fetch_mean_run, model, model_run["issue"], data["dates"], auth, code,**({'element':'solar'} if data.get('metric')=='solar' else {}))] = (ec_issue, model, code)
        for job in as_completed(jobs):
            issue, model, code = jobs[job]
            try:
                fresh=job.result();previous=runs[issue]['models'][model]['countryRuns'].get(code)
                stamp=datetime.now(timezone.utc).isoformat()
                if previous:
                    fresh['values']=[new if new is not None else old for new,old in zip(fresh['values'],previous['values'])]
                    fresh['previousRetrievalAt']=previous.get('countryRetrievedAt')
                fresh['coverage']=[d for d,v in zip(data['dates'],fresh['values']) if v is not None]
                fresh['countryRetrievedAt']=stamp
                runs[issue]["models"][model]["countryRuns"][code] = fresh
                runs[issue]["models"][model]["retrievedAt"] = stamp
            except Exception as exc:
                warnings.append(issue + " " + model + " " + code + ": " + source_error(exc))
    for record in runs.values():
        for model, run in record["models"].items():
            empty = [None] * len(data["dates"])
            country = run["countryRuns"]
            run["scopes"] = {"UK": country.get("GB_met_emb", {}).get("values", empty),
                "NWE": service.sum_country_values([country.get(c, {}).get("values", empty) for c in sorted(backend.generation_countries(data.get('metric','wind')))])}
        # MAGMA/GFS comparisons remain on EC-covered dates, not independent tails.
        for model in (m for m in backend.MODELS if m!='eceps'):
            for scope in ("UK", "NWE"):
                record["models"][model]["scopes"][scope] = [v if ec is not None else None for v, ec in zip(
                    record["models"][model]["scopes"][scope], record["models"]["eceps"]["scopes"][scope])]
    data["runHistory"] = {"retrievedAt": observed.isoformat(), "completedAt": datetime.now(timezone.utc).isoformat(),
        "issueDates": issue_dates, "dates": data["dates"], "schedule": schedule, "runs": runs, "warnings": warnings,
        "method": "Exact 0z/6z/12z/18z issues; three prior dates plus report date; matched MAGMA, not latest-live"}
    return backend.save_snapshot(data)


def usable_runs(data):
    return {key: record for key, record in data.get("runHistory", {}).get("runs", {}).items()
            if record["models"]["eceps"]["issue"] and any(v is not None for v in record["models"]["eceps"]["scopes"]["UK"])}


def retry_failed_countries(path):
    """One explicit retry of failed country requests, not a readiness poll."""
    data=backend.load_snapshot(path)
    service,auth=backend.engine("run_weather"),backend.auth_header()
    warnings=[]
    for warning in data['runHistory']['warnings']:
        parts=warning.split()
        if len(parts)<4 or parts[1] not in backend.MODELS:
            warnings.append(warning);continue
        issue,model,country=parts[0],parts[1],parts[2].rstrip(':')
        record=data['runHistory']['runs'].get(issue)
        if not record or country not in ['GB_met_emb',*backend.COUNTRIES]:
            warnings.append(warning);continue
        source=record['models'][model]
        try:
            source['countryRuns'][country]=fetch_mean_run(model,source['issue'],data['dates'],auth,country,**({'element':'solar'} if data.get('metric')=='solar' else {}))
            source['retrievedAt']=datetime.now(timezone.utc).isoformat()
        except Exception:
            warnings.append(warning)
    for record in data['runHistory']['runs'].values():
        for model,source in record['models'].items():
            empty=[None]*len(data['dates']);countries=source['countryRuns']
            source['scopes']={'UK':countries.get('GB_met_emb',{}).get('values',empty),
                'NWE':service.sum_country_values([countries.get(c,{}).get('values',empty) for c in sorted(backend.generation_countries(data.get('metric','wind')))])}
        for model in (m for m in backend.MODELS if m!='eceps'):
            for scope in ('UK','NWE'):
                record['models'][model]['scopes'][scope]=[v if ec is not None else None for v,ec in zip(
                    record['models'][model]['scopes'][scope],record['models']['eceps']['scopes'][scope])]
    data['runHistory']['warnings']=warnings
    return backend.save_snapshot(data)


def member_run(data, issue, model='eceps'):
    bundle = data.get(backend.ENSEMBLE_KEYS.get(model,''), {})
    for run in [*bundle.get("runs", {}).values(), *bundle.get("historyRuns", {}).values()]:
        if run.get("issue") == issue:
            return run
    return None


def collect_members(path, issues, model='eceps'):
    if model not in backend.ENSEMBLE_KEYS:raise ValueError('No ensemble members for this deterministic model')
    data = backend.load_snapshot(path)
    service, auth = backend.engine("run_weather"), backend.auth_header()
    records = data.get('runHistory',{}).get('runs',{})
    raw, warnings, reused = {}, [], {}
    import member_loading,request_cache
    for issue in issues:
        if issue not in records:
            continue
        required={code for code in backend.DISPLAY_COUNTRIES if any(v is not None
            for v in records[issue]['models'][model].get('countryRuns',{}).get(code,{}).get('values',[]))}
        existing = member_run(data, issue, model)
        if existing and required and not member_loading.needs_members(data,issue,model):
            raw[issue] = existing["countryMembers"]
            reused[issue]=existing
            continue
        if not request_cache.can_request():
            warnings.append('Quota safety pause; remaining exact-issue member requests were not sent.')
            break
        countries = dict(existing.get('countryMembers',{})) if existing else {}
        source=records[issue]['models'][model]
        eligible = [day for i,day in enumerate(data['dates']) if any(run.get('values',[None]*len(data['dates']))[i] is not None for run in source.get('countryRuns',{}).values())]
        if not eligible:
            continue
        with ThreadPoolExecutor(max_workers=4) as pool:
            def fetch(code):
                payload = service.api("/forecasts", {"model": model, "issue": issue,
                    "element": data.get('metric','wind'), "interval": "base", "location": code, "location_type": "country",
                    "start_dtg": eligible[0]+"T12:00:00Z", "end_dtg": eligible[-1]+"T12:00:00Z",
                    "mean": 1, "members": 1, "percentiles": 0}, auth)
                return backend.parse_members(payload, data["dates"])
            def complete(code):
                pop=countries.get(code,{})
                ids=[m for m in pop if m.isdigit()]
                expected=source['countryRuns'].get(code,{}).get('values',[])
                return bool(ids) and all(len(pop[m])==len(data['dates']) and all(value is None or pop[m][i] is not None for i,value in enumerate(expected)) for m in ids)
            jobs = {pool.submit(fetch, c): c for c in required if not complete(c)}
            for job in as_completed(jobs):
                try:
                    countries[jobs[job]] = job.result()
                except Exception as exc:
                    warnings.append(issue + " " + jobs[job] + ": " + type(exc).__name__)
        raw[issue] = countries
    bundle = data.setdefault(backend.ENSEMBLE_KEYS[model], {"model": model, "unit": "GW daily average", "runs": {}})
    destination = bundle.setdefault("historyRuns", {})
    for issue, countries in raw.items():
        if issue in reused:
            destination[issue]=reused[issue]
            continue
        destination[issue] = {"issue": issue, "countryMembers": countries,
            "retrievedAt": datetime.now(timezone.utc).isoformat(), "scopes": {
                "UK": countries.get("GB_met_emb", {}), "NWE": backend.sum_member_countries(countries, data["dates"],backend.generation_countries(data.get('metric','wind')))}}
    bundle.setdefault("warnings", []).extend(warnings)
    return backend.save_snapshot(data)
