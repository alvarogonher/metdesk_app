"""App-local bounded retries and safe transport diagnostics; no credentials kept."""
from functools import wraps
from threading import RLock
from urllib.error import HTTPError,URLError
from urllib.parse import urlsplit
import request_cache
import json,random,time

LOCK=RLock()

def transport_status(service):
    chain=[];reader=service.read_url;seen=set()
    while callable(reader) and id(reader) not in seen:
        seen.add(id(reader))
        version=getattr(reader,'_metdesk_app_version',None)
        if not isinstance(version,(int,str)):version=None
        chain.append({'module':getattr(reader,'__module__',None),'name':getattr(reader,'__name__',type(reader).__name__),
            'wrapperVersion':version,'quotaWrapper':getattr(reader,'_metdesk_app_retry',False) is True})
        reader=getattr(reader,'__wrapped__',None)
    return {'transportChain':chain,'quotaWrappers':sum(bool(v['quotaWrapper']) for v in chain)}

class MetDeskRequestError(RuntimeError):
    def __init__(self,url,code,attempts):
        self.endpoint=urlsplit(url).path;self.code=code;self.attempts=attempts
        super().__init__('MetDesk '+self.endpoint+' returned '+('HTTP '+str(code) if isinstance(code,int) else str(code))+f' after {attempts} attempt(s)')

def safe_error(error):
    if getattr(error,'budget_blocked',False):return str(error)
    # Attribute-based so diagnostics survive Streamlit reloading exception
    # classes while an imported collector still holds an older class instance.
    endpoint=getattr(error,'endpoint',None);code=getattr(error,'code',None);attempts=getattr(error,'attempts',None)
    if isinstance(endpoint,str) and endpoint.startswith('/get/metdesk/') and isinstance(attempts,int):
        return 'MetDesk '+urlsplit(endpoint).path+' returned '+('HTTP '+str(code) if isinstance(code,int) else 'network timeout/unavailable')+f' after {attempts} attempt(s)'
    return None

def quota_error(error):
    if error.code==429:return True
    # Inspect only for classification; never log/persist a supplier response body.
    try:
        raw=error.read(16384)
        message=str(json.loads(raw).get('request',{}).get('message','')).lower()
    except (ValueError,TypeError,AttributeError):return False
    return request_cache.quota_message(message)

def retry_pause(attempt):
    # Runtime request retry backoff, not a readiness poll or whole-refresh retry.
    time.sleep(.5*2**(attempt-1)+random.uniform(0,.25))

def install(service):
    """Wrap only this app process's collector transport, not scheduled scripts.

    CWG has its own retry wrapper; skip it here to avoid multiplying attempts.
    Auth remains a per-call argument, never a cached value or diagnostic field.
    """
    with LOCK:
        original=service.read_url
        if getattr(original,'_metdesk_app_version',None)==3:return service
        # Upgrade an already-running server without stacking old/new retry loops
        # or restarting (which would discard its forecast RAM cache).
        while getattr(original,'_metdesk_app_retry',False) is True and hasattr(original,'__wrapped__'):
            original=original.__wrapped__
        @wraps(original)
        def read_url(url,auth=None):
            parsed=urlsplit(url)
            if parsed.hostname!='api.metdesk.com' or parsed.path.startswith('/get/metdesk/cwg/'):
                return request_cache.read(url,auth,original)
            for attempt in (1,2):
                try:return request_cache.read(url,auth,original)
                except HTTPError as e:
                    if quota_error(e):
                        request_cache.pause_for_quota(url,e.code)
                        raise request_cache.LocalBudgetExceeded('provider') from None
                    if attempt==1 and e.code in (500,502,503,504):
                        retry_pause(attempt);continue
                    raise MetDeskRequestError(url,e.code,attempt) from None
                except (URLError,TimeoutError):
                    if attempt==1:retry_pause(attempt);continue
                    raise MetDeskRequestError(url,'network timeout/unavailable',attempt) from None
        read_url._metdesk_app_retry=True
        read_url._metdesk_app_version=3
        service.read_url=read_url
    return service
