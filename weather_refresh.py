"""One explicit refresh, three independent memory-only weather pipelines."""
from copy import deepcopy
from contextvars import ContextVar
import startup_refresh
import temperature
import backend
import history
import member_loading
import solar
import request_cache
import refresh_scope
import selection
from metdesk_http import safe_error

if '_DEFER_MEMBERS' not in globals():
    _DEFER_MEMBERS=ContextVar('weather_defer_members',default=False)

def latest_zero_issue(issues,report_date=None):
    """Only the report day's newest 00z issue is eligible as the current 0z."""
    day=str(report_date)[:10] if report_date else None
    return next((issue for issue in sorted(issues,reverse=True)
                 if issue.endswith('T00:00:00Z') and (day is None or issue[:10]==day)),None)

def previous_zero_issue(issues,report_date=None):
    """The previous working day's exact 00z issue, when present in the data."""
    if not report_date:return None
    try:previous=selection.previous_working_day(str(report_date)[:10])
    except ValueError:return None
    issue=previous+'T00:00:00Z'
    return issue if issue in issues else None

def default_member_issues(issues,report_date=None):
    """Current report-day 0z plus previous working-day 0z for member preloading.

    Keep latest_zero_issue strict: without the report day's own 00z there is no
    current-run substitute, so no default member batch starts.
    """
    latest=latest_zero_issue(issues,report_date)
    if not latest:return []
    previous=previous_zero_issue(issues,report_date)
    return [latest]+([previous] if previous and previous!=latest else [])

def prefetch_wind(path,requested=()):
    data=backend.load_snapshot(path);warnings=[];records=data.get('runHistory',{}).get('runs',{})
    title=data.get('metric','wind').title()
    # Loading is independent of Advanced/display choices. Reuse earlier RAM
    # populations for the same report dates before requesting missing data.
    reused=False
    for previous in backend.snapshots(data.get('metric','wind')):
        if str(previous)==str(path) or not previous.name.startswith(data.get('metric','wind')+'_'+data['date']+'_'):continue
        old=backend.load_snapshot(previous)
        if old['dates']!=data['dates']:continue
        for model,bundle_key in backend.ENSEMBLE_KEYS.items():
            for issue,record in records.items():
                if record['models'][model].get('issue')!=issue or history.member_run(data,issue,model):continue
                saved=history.member_run(old,issue,model)
                if not saved:continue
                bundle=data.setdefault(bundle_key,{'model':model,'unit':data['unit'],'runs':{},'historyRuns':{}})
                bundle.setdefault('historyRuns',{})[issue]=deepcopy(saved);reused=True
    if reused:path=backend.save_snapshot(data)
    for model in backend.ENSEMBLE_KEYS:
        if not refresh_scope.includes(model):continue
        issues=[i for i,r in sorted(records.items(),reverse=True) if r['models'][model].get('issue')==i
            and any(v is not None for country in r['models'][model].get('countryRuns',{}).values() for v in country.get('values',[]))]
        candidates=default_member_issues(issues,data.get('date'))
        missing=[issue for issue in candidates if member_loading.needs_members(data,issue,model)]
        if not missing:continue
        if not request_cache.can_request():
            warnings.append('Quota safety pause; remaining '+title+' member runs are not loaded. Already cached means/members retained.');break
        try:
            path=history.collect_members(path,missing,model=model);data=backend.load_snapshot(path)
            remaining=sum(member_loading.needs_members(data,issue,model) for issue in missing)
            if remaining:warnings.append(backend.MODELS[model]+f' has {remaining} incomplete member run(s); missing values remain blank.')
        except Exception as error:warnings.append(title+' '+backend.MODELS[model]+' ensemble unavailable ('+type(error).__name__+'); means retained.')
    return path,warnings

def wind_task(report_date,requested):
    path=startup_refresh.collect(report_date)
    if _DEFER_MEMBERS.get():return path,[]
    return prefetch_wind(path,requested)

def solar_task(report_date,requested):
    path=solar.collect(report_date)
    return (path,[]) if _DEFER_MEMBERS.get() else prefetch_wind(path,requested)

def temperature_task(report_date,requested):
    with temperature.LOCK:previous=deepcopy(temperature.CACHE.get(report_date.isoformat(),{}))
    data=temperature.collect(report_date);warnings=[]
    # Preserve complete same-issue cached members; selecting charts is not a
    # retrieval filter. Only newly missing populations are upgraded below.
    if previous.get('dates')==data.get('dates'):
        for issue,record in data.get('runs',{}).items():
            old=previous.get('runs',{}).get(issue,{})
            if not old.get('hasMembers') or record.get('hasMembers'):continue
            ready=True
            for country,pop in record.get('countries',{}).items():
                saved=old.get('countries',{}).get(country,{})
                ids=[m for m in saved if m.isdigit()]
                if not ids or any(len(saved[m])!=len(data['dates']) or any(value is not None and saved[m][i] is None for i,value in enumerate(pop.get('mean',[]))) for m in ids):ready=False;break
            if ready:data['runs'][issue]=deepcopy(old)
    if _DEFER_MEMBERS.get():return data,warnings
    return prefetch_temperature(data)

def prefetch_temperature(data):
    warnings=[]
    for issue in default_member_issues(data.get('runs',{}),data.get('date')):
        record=data.get('runs',{}).get(issue)
        if not record or record.get('hasMembers'):continue
        if not request_cache.can_request():
            warnings.append('Quota safety pause; remaining Temperature members not loaded. Cached data retained.');break
        try:
            record=temperature.fetch_run(issue,data['dates'],backend.auth_header(),data['locations'],members=True)
            with temperature.LOCK:
                data['runs'][issue]=record
                if temperature.CACHE.get(data['date'],{}).get('retrievedAt')==data['retrievedAt']:
                    temperature.CACHE[data['date']]['runs'][issue]=record
        except Exception as error:warnings.append('Temperature ensemble unavailable for '+issue+': '+temperature.error_message(error)+'. Means retained.')
    return data,warnings

def collect(report_date,wind_members=(),temperature_members=(),solar_members=(),models=None):
    with refresh_scope.selected(models):
        outcome=_collect_scoped(report_date,wind_members,temperature_members,solar_members)
    outcome['scope']='ec_ens' if models is not None else 'all'
    import local_cache
    outcome['cacheWarnings']=local_cache.save_current(outcome)
    return outcome

def _collect_scoped(report_date,wind_members,temperature_members,solar_members):
    result={};loaded={}
    variable=_DEFER_MEMBERS
    token=variable.set(True)
    try:
        # Core forecasts for EVERY feed before large ensemble histories. This
        # avoids starving temperatures/solar behind the wind member bulk load.
        result,loaded=_collect_means(report_date,wind_members,temperature_members,solar_members)
    finally:variable.reset(token)
    _load_member_stages(result,loaded)
    return {'date':report_date.isoformat(),'results':result}

def _collect_means(report_date,wind_members,temperature_members,solar_members):
    result={};loaded={}
    for name,task,requested in (('wind',wind_task,wind_members),('solar',solar_task,solar_members),('temperature',temperature_task,temperature_members)):
        try:
            value,warnings=task(report_date,requested or ())
            loaded[name]=value
            result[name]={'ok':True,'path':str(value),'warnings':warnings} if name in ('wind','solar') else {'ok':True,'warnings':warnings}
        except Exception as error:
            if name=='temperature':detail=temperature.error_message(error)
            elif safe_error(error):detail=name.title()+' refresh failed: '+safe_error(error)
            else:
                status=' HTTP '+str(error.code) if isinstance(getattr(error,'code',None),int) else ''
                detail=name.title()+' refresh failed ('+type(error).__name__+status+')'
            result[name]={'ok':False,'error':detail}
    return result,loaded

def _load_member_stages(result,loaded):
    for name in ('wind','solar','temperature'):
        if name not in loaded:continue
        warnings=result[name].setdefault('warnings',[])
        if not request_cache.can_request():
            warnings.append('Member loading paused by request safety limits. Core forecasts retained; use Load remaining members after reset without repeating the full refresh.')
            continue
        try:
            value,notes=prefetch_temperature(loaded[name]) if name=='temperature' else prefetch_wind(loaded[name])
            if name!='temperature':result[name]['path']=str(value)
            warnings.extend(notes)
        except Exception as error:
            warnings.append('Member loading failed ('+type(error).__name__+'); successfully loaded core forecasts retained.')

def resume_members(report_date,models=None):
    with refresh_scope.selected(models):
        outcome=_resume_members_scoped(report_date)
    outcome['scope']='ec_ens' if models is not None else 'all'
    import local_cache
    outcome['cacheWarnings']=local_cache.save_current(outcome)
    return outcome

def _resume_members_scoped(report_date):
    """Use validated RAM means; no discovery, mean or climate collector calls."""
    result={};loaded={}
    for name in ('wind','solar'):
        paths=[p for p in backend.snapshots(name) if p.name.startswith(name+'_'+report_date.isoformat()+'_')]
        if paths:
            loaded[name]=paths[0];result[name]={'ok':True,'path':str(paths[0]),'warnings':[]}
        else:result[name]={'ok':False,'error':'No cached '+name+' means for this date. A core refresh is required first.'}
    with temperature.LOCK:data=deepcopy(temperature.CACHE.get(report_date.isoformat()))
    if data:loaded['temperature']=data;result['temperature']={'ok':True,'warnings':[]}
    else:result['temperature']={'ok':False,'error':'No cached Temperature means for this date. A core refresh is required first.'}
    _load_member_stages(result,loaded)
    return {'date':report_date.isoformat(),'results':result,'mode':'members_only'}
