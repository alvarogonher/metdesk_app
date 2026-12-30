"""Shared, bounded RAM-only MetDesk transport cache and local request budget.

No credentials/headers or forecast files are stored. A one-way principal digest
isolates responses after credential rotation. All app pipelines share one I/O
lock, so identical in-flight requests coalesce and network concurrency is one.
"""
from collections import OrderedDict
from datetime import datetime,timezone
from hashlib import sha256
from threading import RLock
from urllib.parse import urlsplit,parse_qsl
import json,time,math
import memory_store

MAX_BYTES=128*1024*1024
MAX_ENTRIES=2500
LOCAL_HOURLY_BUDGET=3000.0  # Leave headroom within the user's 4,000 account limit.

class LocalBudgetExceeded(RuntimeError):
    budget_blocked=True
    def __init__(self,source='local'):
        self.block_source=source
        if source=='provider':
            message='MetDesk reported a quota/rate limit; further requests are paused until the next clock-hour reset. This is a provider hold, not proof the app reached its local budget.'
        else:message='Local MetDesk request safety budget reached; try after the next clock-hour reset. The local estimate counts attempted requests, including failures.'
        super().__init__(message)

class BudgetCheckpointError(RuntimeError):
    budget_blocked=True
    def __init__(self):
        super().__init__('Local request-budget checkpoint could not be saved; no further API request was sent. Check local cache storage permissions or disable optional persistence.')

def _checkpoint(store):
    import local_cache
    try:local_cache.checkpoint_budget(store)
    except Exception:raise BudgetCheckpointError() from None

def new_state():
    return {'lock':RLock(),'entries':OrderedDict(),'bytes':0,'hour':None,
            'weightedHits':0.,'requests':0,'cacheHits':0,'failures':0,'blockedUntil':0.}

def state():
    store=memory_store.get()
    with store['wind_lock']:
        if 'http_requests' not in store:store['http_requests']=new_state()
        return store['http_requests']

def ttl(path,params,now):
    endpoint=path.rsplit('/',1)[-1]
    if endpoint in ('models','locations'):return 24*3600
    if endpoint=='issues':return 60
    if endpoint=='climate':return 3600
    if endpoint not in ('forecasts','dtgs','latest'):return 0
    issue=params.get('issue')
    if not issue:return 0  # Never pin live MAGMA/implicit latest indefinitely.
    try:age=now-datetime.fromisoformat(issue.replace('Z','+00:00')).timestamp()
    except (ValueError,TypeError):return 0
    return 3*24*3600 if age>=24*3600 and endpoint!='latest' else 120

def valid_response(text):
    try:
        payload=json.loads(text);rows=payload['data'];request=payload['request']
        if not (request['status']=='OK' and isinstance(rows,list) and bool(rows)
                and int(request['data_count'])==len(rows)):return False
        return all(not isinstance(row,dict) or 'value' not in row or
                   (isinstance(row['value'],(int,float)) and not isinstance(row['value'],bool)
                    and math.isfinite(row['value'])) for row in rows)
    except (ValueError,TypeError,KeyError):return False

def quota_message(message):
    message=str(message).lower()
    return ('quota' in message or 'rate limit' in message or 'too many requests' in message
            or ('limit' in message and any(term in message for term in ('hour','hits','requests'))))

def read(url,auth,send):
    parsed=urlsplit(url)
    if parsed.hostname!='api.metdesk.com' or not parsed.path.startswith('/get/metdesk/'):
        return send(url,auth)
    params=dict(parse_qsl(parsed.query));now=time.time()
    lifetime=ttl(parsed.path,params,now)
    key=(parsed.path,tuple(sorted(parse_qsl(parsed.query))),sha256((auth or '').encode()).digest())
    store=state()
    with store['lock']:
        now=time.time()
        for old_key,(expires,text,size) in list(store['entries'].items()):
            if expires<=now:
                del store['entries'][old_key];store['bytes']-=size
        # Epoch clock-hour buckets: no rolling-window sleeps or background polls.
        hour=int(now//3600)
        if store['hour']!=hour:
            store.update(hour=hour,weightedHits=0.,requests=0,cacheHits=0,failures=0)
        cached=store['entries'].get(key)
        if cached:
            store['entries'].move_to_end(key);store['cacheHits']+=1
            return cached[1]
        if now<store['blockedUntil']:raise LocalBudgetExceeded('provider')
        cost=.25 if parsed.path.endswith('/latest') else 1.
        if store['weightedHits']+cost>LOCAL_HOURLY_BUDGET:raise LocalBudgetExceeded()
        store['weightedHits']+=cost;store['requests']+=1
        _checkpoint(store)  # Reserve BEFORE network I/O; restart cannot erase it.
        try:text=send(url,auth)
        except Exception:
            store['failures']+=1
            raise
        try:
            request=json.loads(text).get('request',{})
            if request.get('status')!='OK' and quota_message(request.get('message','')):
                store['blockedUntil']=(int(time.time()//3600)+1)*3600
                store['blockEndpoint']=parsed.path;store['blockHttpCode']=200
                _checkpoint(store)
                raise LocalBudgetExceeded('provider')
        except (ValueError,TypeError,AttributeError):pass
        if lifetime and valid_response(text):
            size=len(text.encode('utf-8'))
            if size<=MAX_BYTES:
                while store['entries'] and (len(store['entries'])>=MAX_ENTRIES or store['bytes']+size>MAX_BYTES):
                    _,(_,_,removed)=store['entries'].popitem(last=False);store['bytes']-=removed
                store['entries'][key]=(time.time()+lifetime,text,size);store['bytes']+=size
        return text

def pause_for_quota(endpoint=None,http_code=None):
    store=state()
    with store['lock']:
        store['blockedUntil']=(int(time.time()//3600)+1)*3600
        if endpoint:store['blockEndpoint']=urlsplit(endpoint).path
        if http_code is not None:store['blockHttpCode']=http_code
        _checkpoint(store)

def usage():
    store=state()
    with store['lock']:
        current=store['hour']==int(time.time()//3600)
        return {key:store[key] if current else 0 for key in ('weightedHits','requests','cacheHits','failures')}

def can_request(cost=1.):
    store=state();now=time.time()
    with store['lock']:
        used=store['weightedHits'] if store['hour']==int(now//3600) else 0.
        return now>=store['blockedUntil'] and used+cost<=LOCAL_HOURLY_BUDGET

def budget_status():
    """Safe live-process diagnostics; never reset counters or expose cache keys/auth."""
    store=state();now=time.time()
    with store['lock']:
        current=store['hour']==int(now//3600)
        stats={key:store[key] if current else 0 for key in ('weightedHits','requests','cacheHits','failures')}
        provider_hold=now<store['blockedUntil']
        local_hold=stats['weightedHits']+1>LOCAL_HOURLY_BUDGET
        return {**stats,'localSafetyLimit':LOCAL_HOURLY_BUDGET,
            'scope':'This app process, PowerGen + CWG, attempts including failures; not the MetDesk account meter.',
            'pauseReason':'provider_quota' if provider_hold else 'local_safety_budget' if local_hold else 'not_paused',
            'clockHourResetUTC':datetime.fromtimestamp((int(now//3600)+1)*3600,timezone.utc).isoformat(),
            'providerHoldUntilUTC':datetime.fromtimestamp(store['blockedUntil'],timezone.utc).isoformat() if provider_hold else None,
            'providerEndpoint':store.get('blockEndpoint') if provider_hold else None,
            'providerHTTPCode':store.get('blockHttpCode') if provider_hold else None}
