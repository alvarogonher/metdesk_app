"""Daily all-model refresh in the running app server.

A daemon thread checks once per local calendar day at the configured time
(default 07:00 Europe/London) and runs the same all-model pipeline as the
sidebar Refresh all models button. Completed snapshots are published to the
shared server cache for every user and mirrored to the configured Databricks
workspace cache folder by local_cache.save_current. The last attempt date is
stored in schedule_state.json in the cache directory/folder so restarts do not
repeat the same day's run.
"""
from datetime import datetime,timezone
from pathlib import Path
from threading import Thread
from zoneinfo import ZoneInfo
import json,os,time

VERSION=1
DEFAULT_TIME='07:00'
DEFAULT_TZ='Europe/London'
DEFAULT_CATCHUP_MINUTES=120
CHECK_SECONDS=20
STATE_NAME='schedule_state.json'
FIELDS=('lastAttemptDate','lastAttemptAt','lastStatus','lastFinishedAt','lastReportDate',
        'lastSuccessDate','lastSuccessAt','lastErrorType','lastResults')

def config():
    enabled=os.environ.get('METDESK_SCHEDULE_ENABLED','0').strip().lower() in ('1','true','yes')
    raw=os.environ.get('METDESK_SCHEDULE_TIME',DEFAULT_TIME).strip() or DEFAULT_TIME
    hour,minute=7,0
    try:
        parts=raw.split(':')
        if len(parts)!=2:raise ValueError('bad time')
        hour,minute=int(parts[0]),int(parts[1])
        if not (0<=hour<24 and 0<=minute<60):raise ValueError('bad time')
    except (TypeError,ValueError):
        hour,minute=7,0
    tz=os.environ.get('METDESK_SCHEDULE_TZ',DEFAULT_TZ).strip() or DEFAULT_TZ
    try:ZoneInfo(tz)
    except Exception:tz=DEFAULT_TZ
    try:catchup=max(0,int(os.environ.get('METDESK_SCHEDULE_CATCHUP_MINUTES',str(DEFAULT_CATCHUP_MINUTES))))
    except (TypeError,ValueError):catchup=DEFAULT_CATCHUP_MINUTES
    return {'enabled':enabled,'time':f'{hour:02d}:{minute:02d}','hour':hour,'minute':minute,
            'timezone':tz,'catchupMinutes':catchup}

def due_date(now_utc,cfg=None):
    cfg=cfg or config()
    if not cfg['enabled']:return None
    local=now_utc.astimezone(ZoneInfo(cfg['timezone']))
    scheduled=local.replace(hour=cfg['hour'],minute=cfg['minute'],second=0,microsecond=0)
    if local<scheduled:return None
    if (local-scheduled).total_seconds()>cfg['catchupMinutes']*60:return None
    return local.date().isoformat()

def _paths():
    import local_cache
    cfg=local_cache.settings()
    return Path(cfg['directory']),(cfg.get('workspace') or '').strip().rstrip('/')

def load_state():
    try:
        path=_paths()[0]/STATE_NAME
        if path.stat().st_size>65536:return {}
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('version')!=VERSION:return {}
        state={key:data[key] for key in FIELDS if key in data}
        if 'lastResults' in state and not isinstance(state['lastResults'],dict):state.pop('lastResults')
        return state
    except (OSError,ValueError,TypeError):return {}

def save_state(state):
    payload={'version':VERSION,**{key:state[key] for key in FIELDS if key in state}}
    raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode('utf-8')
    directory,workspace=_paths()
    directory.mkdir(parents=True,exist_ok=True)
    import local_cache
    local_cache._atomic(directory/STATE_NAME,raw)
    if workspace:
        try:
            import workspace_store
            workspace_store.upload(workspace,STATE_NAME,raw)
        except Exception as error:
            print('scheduled refresh: state sync failed ('+type(error).__name__+')',flush=True)

def _collect(report_date):
    import weather_refresh
    return weather_refresh.collect(report_date,models=None)

def tick(now_utc=None,runner=None):
    cfg=config()
    if not cfg['enabled']:return None
    now_utc=now_utc or datetime.now(timezone.utc)
    day=due_date(now_utc,cfg)
    if not day:return None
    state=load_state()
    if state.get('lastAttemptDate')==day:return None
    import memory_store
    lock=memory_store.get()['refresh_lock']
    if not lock.acquire(blocking=False):return 'busy'
    try:
        state=load_state()
        if state.get('lastAttemptDate')==day:return None
        report_day=now_utc.astimezone(ZoneInfo('Europe/London')).date()
        state.update(lastAttemptDate=day,lastAttemptAt=now_utc.isoformat(),
                     lastStatus='running',lastReportDate=report_day.isoformat())
        save_state(state)
        try:
            outcome=(runner or _collect)(report_day)
            results=outcome.get('results',{}) if isinstance(outcome,dict) else {}
            summary={name:{'ok':bool(result.get('ok')),
                           'warnings':len(result.get('warnings',[]) or [])}
                     for name,result in results.items() if isinstance(result,dict)}
            ok_count=sum(1 for result in summary.values() if result['ok'])
            status='ok' if summary and ok_count==len(summary) else 'partial' if ok_count else 'failed'
            finished=datetime.now(timezone.utc).isoformat()
            state.update(lastStatus=status,lastFinishedAt=finished,lastResults=summary)
            state.pop('lastErrorType',None)
            if ok_count:state.update(lastSuccessAt=finished,lastSuccessDate=day)
        except Exception as error:
            state.update(lastStatus='failed',lastFinishedAt=datetime.now(timezone.utc).isoformat(),
                         lastErrorType=type(error).__name__)
        finally:
            save_state(state)
        return state.get('lastStatus')
    finally:
        lock.release()

def _loop():
    while True:
        try:
            result=tick()
            if result not in (None,'busy'):print('scheduled refresh finished:',result,flush=True)
        except Exception as error:print('scheduled refresh check failed ('+type(error).__name__+')',flush=True)
        time.sleep(CHECK_SECONDS)

def ensure_started():
    cfg=config()
    if not cfg['enabled']:return False
    import memory_store
    store=memory_store.get()
    with store['wind_lock']:
        existing=store.get('scheduled_refresh_thread')
        if existing is not None and existing.is_alive():return False
        thread=Thread(target=_loop,name='metdesk-scheduled-refresh',daemon=True)
        store['scheduled_refresh_thread']=thread
        thread.start()
        print('scheduled refresh started:',{'time':cfg['time'],'timezone':cfg['timezone'],
              'catchupMinutes':cfg['catchupMinutes']},flush=True)
    return True

def status():
    cfg=config();state=load_state()
    return {'enabled':cfg['enabled'],'time':cfg['time'],'timezone':cfg['timezone'],
            'catchupMinutes':cfg['catchupMinutes'],
            **{key:state.get(key) for key in ('lastAttemptAt','lastStatus','lastFinishedAt',
                                              'lastSuccessAt','lastReportDate')}}
