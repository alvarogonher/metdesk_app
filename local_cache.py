"""Optional JSON/gzip checkpoint in a local directory, optionally synced to a
Databricks workspace folder so it survives app restarts and deployments.

Never credentials, HTTP bodies or pickle. One app server per cache directory.
Git contains code, not this runtime store. Loading a checkpoint never contacts
MetDesk and never changes issue timestamps.
"""
from copy import deepcopy
from datetime import date,datetime,timedelta,timezone
from hashlib import sha256
from pathlib import Path
from threading import RLock
from uuid import uuid4
import gzip,json,math,os,re,time

VERSION=1
MAX_FILE_BYTES=64*1024*1024
MAX_JSON_BYTES=192*1024*1024
RETENTION_HOURS=72
LOCK=RLock()

def default_directory():
    base=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.cache'))
    return base/'MetDeskWeather'/'cache-v1'

def settings():
    root=Path(os.environ.get('METDESK_LOCAL_CACHE_DIR',str(default_directory()))).expanduser().resolve()
    flag=os.environ.get('METDESK_LOCAL_CACHE')
    if flag is None:
        try:flag='1' if json.loads((default_directory()/'settings.json').read_text())['enabled'] is True else '0'
        except (OSError,ValueError,KeyError,TypeError):flag='0'
    enabled=flag.lower() in ('1','true','yes')
    # A cache must never sit in the source checkout, even with a bad override.
    if root.is_relative_to(Path(__file__).resolve().parent):enabled=False
    workspace=os.environ.get('METDESK_WORKSPACE_CACHE_DIR','').strip().rstrip('/')
    return {'enabled':enabled,'directory':str(root),'workspace':workspace,'retentionHours':RETENTION_HOURS}

def _workspace(cfg):
    return (cfg.get('workspace') or '').strip().rstrip('/')

def _pull_workspace(cfg):
    import workspace_store
    root=_workspace(cfg)
    if not root:return
    directory=Path(cfg['directory']);directory.mkdir(parents=True,exist_ok=True)
    errors=0
    for name,size,_ in workspace_store.list_files(root):
        if not workspace_store.owned(name):continue
        if size is not None and size>workspace_store.MAX_BYTES:errors+=1;continue
        try:raw=workspace_store.download(root,name)
        except Exception:errors+=1;continue
        if len(raw)>workspace_store.MAX_BYTES:errors+=1;continue
        _atomic(directory/name,raw)
    if errors:raise OSError('Workspace cache download incomplete')

def _prune_workspace(root,cutoff):
    import workspace_store
    grouped={}
    for name,_,modified in workspace_store.list_files(root):
        if not re.fullmatch(r'(wind|solar|temperature)_\d{4}-\d{2}-\d{2}\.json\.gz',name):continue
        metric=name.split('_',1)[0]
        grouped.setdefault(metric,[]).append((name,modified or 0))
    for items in grouped.values():
        items.sort(key=lambda item:item[1],reverse=True)
        for index,(name,modified) in enumerate(items):
            if modified/1000.0<cutoff or index>=4:
                try:workspace_store.delete(root,name)
                except Exception:pass

def _safe(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if str(key).lower() in {'token','authorization','password','secret','headers','credentials','ciphertext'}:
                raise ValueError('Credential-bearing cache rejected')
            _safe(item)
    elif isinstance(value,list):
        for item in value:_safe(item)
    elif isinstance(value,float) and not math.isfinite(value):raise ValueError('Non-finite cached value')

def _json(value):
    _safe(value)
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode('utf-8')
    if re.search(rb'eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}|xox[baprs]-[A-Za-z0-9-]{20,}',raw):raise ValueError('Credential-like cache content rejected')
    return raw

def _atomic(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()

def validate_temperature(data):
    import temperature
    report=date.fromisoformat(data['date'])
    dates=[(report+timedelta(days=i)).isoformat() for i in range(1,15)]
    if data['dates']!=dates or not isinstance(data['runs'],dict):raise ValueError('Invalid temperature calendar')
    if datetime.fromisoformat(data['retrievedAt'].replace('Z','+00:00')).tzinfo is None:raise ValueError('Missing timezone')
    if not set(data['locations'])<=set(temperature.COUNTRIES):raise ValueError('Unsupported temperature locations')
    any_mean=False
    def values(array):
        if not isinstance(array,list) or len(array)!=14:raise ValueError('Invalid temperature array length')
        if any(v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)) for v in array):raise ValueError('Invalid temperature value')
    for issue,run in data['runs'].items():
        stamp=datetime.fromisoformat(issue.replace('Z','+00:00'))
        if stamp.tzinfo is None or issue!=run['issue'] or issue[11:13] not in ('00','06','12','18') or not (report-timedelta(days=3)<=stamp.date()<=report):raise ValueError('Invalid temperature issue')
        if not isinstance(run['hasMembers'],bool):raise ValueError('Invalid member flag')
        for country,population in run['countries'].items():
            if country not in temperature.COUNTRIES:raise ValueError('Unsupported temperature country')
            for member,array in population.items():
                if member not in ('mean','control') and not member.isdigit():raise ValueError('Invalid member identity')
                values(array)
                if member=='mean' and any(v is not None for v in array):any_mean=True
    for country,row in data.get('temperatureClimate',{}).get('countries',{}).items():
        if country not in temperature.COUNTRIES:raise ValueError('Unsupported climate country')
        values(row['values'])
    if not any_mean:raise ValueError('No valid temperature means')
    return data

def _validate(metric,data):
    _safe(data)
    if metric=='temperature':return validate_temperature(data)
    import backend
    if data.get('metric','wind')!=metric:raise ValueError('Metric mismatch')
    clean=backend.wind_only(data)
    if metric=='solar':clean=backend.solar_region(clean)
    return backend.validate(clean)

def save(metric,data):
    cfg=settings()
    if not cfg['enabled']:return False
    if metric not in ('wind','solar','temperature'):raise ValueError('Unsupported cache metric')
    data=_validate(metric,deepcopy(data));raw=_json(data)
    if len(raw)>MAX_JSON_BYTES:raise ValueError('Forecast checkpoint too large')
    envelope={'version':VERSION,'metric':metric,'savedAt':datetime.now(timezone.utc).isoformat(),
              'sha256':sha256(raw).hexdigest(),'payload':data}
    packed=gzip.compress(_json(envelope),compresslevel=1)
    if len(packed)>MAX_FILE_BYTES:raise ValueError('Compressed checkpoint too large')
    path=Path(cfg['directory'])/(metric+'_'+data['date']+'.json.gz')
    with LOCK:
        _atomic(path,packed)
        root=_workspace(cfg)
        if root:
            import workspace_store
            workspace_store.upload(root,path.name,packed)
    return True

def _read(path):
    if path.stat().st_size>MAX_FILE_BYTES:raise ValueError('Oversized cache file')
    with gzip.open(path,'rb') as f:raw=f.read(MAX_JSON_BYTES+1)
    if len(raw)>MAX_JSON_BYTES:raise ValueError('Oversized cache JSON')
    envelope=json.loads(raw)
    if envelope['version']!=VERSION:raise ValueError('Unsupported checkpoint version')
    data=envelope['payload'];metric=envelope['metric']
    if metric not in ('wind','solar','temperature') or path.name!=metric+'_'+data['date']+'.json.gz':raise ValueError('Checkpoint identity mismatch')
    if sha256(_json(data)).hexdigest()!=envelope['sha256']:raise ValueError('Checkpoint checksum mismatch')
    stamp=datetime.fromisoformat(data['retrievedAt'].replace('Z','+00:00'))
    age=(datetime.now(timezone.utc)-stamp).total_seconds()
    if not 0<=age<=RETENTION_HOURS*3600:raise ValueError('Expired forecast checkpoint')
    return metric,_validate(metric,data)

def save_current(outcome=None):
    """Save only completed published snapshots; failed refreshes keep prior files."""
    cfg=settings()
    if not cfg['enabled']:return []
    import backend,temperature
    warnings=[]
    for metric in ('wind','solar','temperature'):
        if outcome is not None and not outcome['results'].get(metric,{}).get('ok'):continue
        try:
            if metric=='temperature':
                with temperature.LOCK:items=[deepcopy(v) for v in temperature.CACHE.values() if outcome is None or v['date']==outcome['date']]
            else:
                paths=backend.snapshots(metric)
                if outcome is not None:paths=[Path(outcome['results'][metric]['path'])]
                items=[];seen=set()
                for path in paths:
                    data=backend.load_snapshot(path)
                    if data['date'] not in seen:items.append(data);seen.add(data['date'])
            for data in items:save(metric,data)
        except Exception as error:warnings.append(metric.title()+' local checkpoint failed ('+type(error).__name__+'); RAM forecasts retained.')
    try:prune()
    except Exception:warnings.append('Local cache cleanup unavailable; RAM forecasts retained.')
    root=_workspace(cfg)
    if root:
        budget=Path(cfg['directory'])/'request_budget.json'
        if budget.exists():
            try:
                import workspace_store
                workspace_store.upload(root,'request_budget.json',budget.read_bytes())
            except Exception:warnings.append('Request-budget workspace sync failed; RAM forecasts retained.')
    return warnings

def prune():
    cfg=settings()
    if not cfg['enabled']:return
    # Delete only this module's exact dated files, never broad paths/user files.
    cutoff=time.time()-RETENTION_HOURS*3600
    for metric in ('wind','solar','temperature'):
        paths=sorted(Path(cfg['directory']).glob(metric+'_????-??-??.json.gz'),key=lambda p:p.stat().st_mtime,reverse=True)
        for index,path in enumerate(paths):
            try:
                if path.stat().st_mtime<cutoff or index>=4:path.unlink()
            except OSError:pass
    root=_workspace(cfg)
    if root:
        try:_prune_workspace(root,cutoff)
        except Exception:pass

def checkpoint_budget(store):
    cfg=settings()
    if not cfg['enabled']:return
    keys=('hour','weightedHits','requests','cacheHits','failures','blockedUntil','blockEndpoint','blockHttpCode')
    data={key:store[key] for key in keys if key in store}
    with LOCK:_atomic(Path(cfg['directory'])/'request_budget.json',_json({'version':VERSION,'state':data}))

def restore_budget(store):
    cfg=settings()
    if not cfg['enabled']:return
    path=Path(cfg['directory'])/'request_budget.json'
    if not path.exists():return
    if path.stat().st_size>8192:raise ValueError('Oversized request budget')
    envelope=json.loads(path.read_bytes());data=envelope['state']
    if envelope['version']!=VERSION:raise ValueError('Unsupported budget version')
    hour=int(time.time()//3600)
    if data.get('hour')!=hour:return
    for key in ('weightedHits','requests','cacheHits','failures','blockedUntil'):
        if not isinstance(data.get(key),(int,float)) or not math.isfinite(data[key]) or data[key]<0:raise ValueError('Invalid request budget')
    with store['lock']:
        if store['hour']!=hour:store.update(hour=hour,weightedHits=0.,requests=0,cacheHits=0,failures=0)
        for key in ('weightedHits','requests','cacheHits','failures','blockedUntil'):store[key]=max(store[key],data[key])
        endpoint=data.get('blockEndpoint')
        if isinstance(endpoint,str) and endpoint.startswith('/get/metdesk/') and '?' not in endpoint:store['blockEndpoint']=endpoint
        if data.get('blockHttpCode') in (200,403,429):store['blockHttpCode']=data['blockHttpCode']

def bootstrap_once():
    import memory_store,backend,temperature,request_cache
    cfg=settings();store=memory_store.get()
    with store['wind_lock']:
        if not cfg['enabled']:return
        if store.get('local_cache_bootstrapped'):return
        store['local_cache_bootstrapped']=True
    status={'restored':[],'skipped':0,'warnings':[]}
    # Enabling on an already-running server should seed its RAM snapshots.
    # A cold restore must not recompress/rewrite the files it just loaded.
    had_ram=bool(backend.snapshots('wind') or backend.snapshots('solar') or temperature.CACHE)
    root=_workspace(cfg)
    if root:
        try:_pull_workspace(cfg)
        except Exception as error:status['warnings'].append('Workspace cache restore incomplete ('+type(error).__name__+'); using local checkpoints only.')
    try:restore_budget(request_cache.state())
    except Exception:
        # Corrupted same-hour budget must not become permission to download.
        with request_cache.state()['lock']:
            budget=request_cache.state();budget.update(hour=int(time.time()//3600),weightedHits=request_cache.LOCAL_HOURLY_BUDGET)
        status['warnings'].append('Local request-budget checkpoint unreadable; downloads paused until the next clock-hour reset.')
    for metric in ('wind','solar','temperature'):
        try:paths=sorted(Path(cfg['directory']).glob(metric+'_????-??-??.json.gz'))
        except OSError:
            status['warnings'].append(metric.title()+' local cache directory unreadable; no data restored.')
            continue
        for path in paths:
            try:
                kind,data=_read(path)
                if kind=='temperature':
                    with temperature.LOCK:
                        if data['date'] in temperature.CACHE:continue
                        temperature.CACHE[data['date']]=data
                        while len(temperature.CACHE)>3:temperature.CACHE.popitem(last=False)
                else:
                    if any(backend.load_snapshot(p)['date']==data['date'] for p in backend.snapshots(kind)):continue
                    backend.save_snapshot(data)
                status['restored'].append(kind+' '+data['date'])
            except Exception:status['skipped']+=1
    if had_ram:status['warnings'].extend(save_current())
    try:checkpoint_budget(request_cache.state())
    except OSError:status['warnings'].append('Local request-budget checkpoint could not be written.')
    store['local_cache_status']=status
    print('local_cache bootstrap:',{'enabled':cfg['enabled'],'workspace':bool(root),'restored':len(status['restored']),'skipped':status['skipped'],'warnings':status['warnings']},flush=True)

def status():
    import memory_store
    return {**settings(),**memory_store.get().get('local_cache_status',{'restored':[],'skipped':0,'warnings':[]})}
