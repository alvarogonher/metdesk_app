"""CWG temperature data, kept separate from wind GW and regional sums."""
from collections import defaultdict
from collections import Counter
import html
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import date,datetime,timedelta,timezone
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
import json,math
import backend
import temperature_weights
import memory_store
import summary_copy
import metdesk_http,request_cache

BASE='https://api.metdesk.com/get/metdesk/cwg/v2'
COUNTRIES={'GB':'UK','DE':'Germany','FR':'France','ES':'Spain','NL':'Netherlands','IT':'Italy','DK':'Denmark','BE_LU':'Belgium & Luxembourg','IE':'Ireland'}
SCOPES={'GB':'UK','NWE':temperature_weights.LABEL,**{k:v for k,v in COUNTRIES.items() if k!='GB'}}
CACHE=memory_store.get()['temperature'];LOCK=memory_store.get()['temperature_lock']

class CWGRequestError(RuntimeError):
    """Safe user-facing diagnostics: never include headers or supplier bodies."""
    def __init__(self,endpoint,code,attempts):
        self.endpoint=endpoint;self.code=code;self.attempts=attempts
        super().__init__('MetDesk CWG '+endpoint+' returned '+('HTTP '+str(code) if isinstance(code,int) else str(code))+f' after {attempts} attempt(s)')

def error_message(error):
    if getattr(error,'budget_blocked',False):return str(error)
    return str(error) if isinstance(error,CWGRequestError) else 'Temperature request failed ('+str(getattr(error,'code',type(error).__name__))+')'

def api(path,params,auth):
    # One bounded, backed-off retry of the SAME transient request, never a full
    # refresh retry or a retry after the supplier identifies quota exhaustion.
    for attempt in (1,2):
        try:
            result=json.loads(backend.engine('run_weather').read_url(BASE+path+'?'+urlencode(params),auth))
            break
        except HTTPError as e:
            if metdesk_http.quota_error(e):
                request_cache.pause_for_quota(BASE+path,e.code)
                raise request_cache.LocalBudgetExceeded('provider') from None
            if attempt==1 and e.code in (500,502,503,504):
                metdesk_http.retry_pause(attempt);continue
            raise CWGRequestError(path,e.code,attempt) from None
        except (URLError,TimeoutError):
            if attempt==1:metdesk_http.retry_pause(attempt);continue
            raise CWGRequestError(path,'network timeout/unavailable',attempt) from None
    if result.get('request',{}).get('status')!='OK' or not isinstance(result.get('data'),list):raise ValueError('Invalid CWG response')
    if int(result['request']['data_count'])!=len(result['data']):raise ValueError('CWG response count mismatch')
    return result

def daily_values(rows,dates):
    """Four native six-hourly UTC samples; incomplete days stay unavailable."""
    values=defaultdict(dict)
    for r in rows:
        stamp=datetime.fromisoformat(r['dtg'].replace('Z','+00:00')).astimezone(timezone.utc)
        day=stamp.date().isoformat();member=str(r.get('member') or 'control');country=r['location'];v=r.get('value')
        if day not in dates:continue
        if country not in COUNTRIES:raise ValueError('Unknown CWG country')
        if not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError('Invalid temperature')
        if stamp.minute or stamp.second or stamp.hour not in (0,6,12,18):raise ValueError('Unexpected CWG sampling interval')
        key=(country,member,day)
        if stamp.hour in values[key]:raise ValueError('Duplicate CWG sample')
        values[key][stamp.hour]=v
    result={}
    for country,member,day in values:
        target=result.setdefault(country,{}).setdefault(member,{})
        points=values[(country,member,day)]
        target[day]=sum(points.values())/4 if set(points)=={0,6,12,18} else None
    return {c:{m:[vals.get(d) for d in dates] for m,vals in pop.items()} for c,pop in result.items()}

def fetch_run(issue,dates,auth,locations,members=False):
    # CWG latest has the same native-sample schema, accepts the exact issue and
    # multiple locations, and costs0.25 hits. Keep older runs on forecasts.
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(issue.replace('Z','+00:00'))).total_seconds()
    if 0<=age<24*3600:
        try:
            payload=api('/latest',{'model':'eceps','issue':issue,'element':'tt',
                'location':','.join(locations),'mean':1,'members':int(members),'percentiles':0},auth)
        except CWGRequestError as error:
            if error.code not in (400,404):raise
            # A recent exact issue may have fallen out of the pre-generated set.
            # Only a missing/unsupported latest request may use the SAME issue.
        else:
            return {'issue':issue,'countries':daily_values(payload['data'],dates),
                    'retrievedAt':payload['request']['created'],'hasMembers':members}
    dtgs=api('/dtgs',{'model':'eceps','issue':issue},auth)['data']
    times=sorted(t for t in dtgs if t[:10] in dates)
    if not times:return {'issue':issue,'countries':{},'retrievedAt':datetime.now(timezone.utc).isoformat(),'hasMembers':False}
    payload=api('/forecasts',{'model':'eceps','issue':issue,'element':'tt','location':','.join(locations),
        'start_dtg':times[0],'end_dtg':times[-1],'mean':1,'members':int(members),'percentiles':0},auth)
    return {'issue':issue,'countries':daily_values(payload['data'],dates),'retrievedAt':payload['request']['created'],'hasMembers':members}

def fetch_climate(dates,auth,locations):
    payload=api('/climate',{'element':'tt','location':','.join(locations),'variant':'normal',
        'start_dtg':dates[0]+'T12:00:00Z','end_dtg':dates[-1]+'T12:00:00Z'},auth)
    # CWG climate is one supplier daily value, not four forecast samples.
    mapped={c:{} for c in locations}
    for row in payload['data']:
        code=row['location'];day=row['dtg'][:10];value=row.get('value')
        if code not in mapped:raise ValueError('Unexpected climate country')
        if day not in dates:continue
        if day in mapped[code]:raise ValueError('Duplicate climate country/date')
        if not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError('Invalid climate temperature')
        mapped[code][day]=value
    if not any(values for values in mapped.values()):raise ValueError('No seasonal temperature norm returned')
    return {'variant':'normal','referencePeriod':'30-year climatology (supplier documentation); exact years unspecified',
        'retrievedAt':payload['request']['created'],'source':BASE+'/climate','unit':'°C',
        'countries':{c:{'values':[values.get(d) for d in dates]} for c,values in mapped.items()}}

def collect(day):
    auth=backend.auth_header();available=api('/issues',{'model':'eceps'},auth)['data']
    locations=api('/locations',{},auth)['data'];allowed={r['location'] for r in locations}
    requested=[c for c in COUNTRIES if c in allowed]
    if not requested:raise ValueError('No supported CWG countries authorised')
    dates=[(day+timedelta(days=i)).isoformat() for i in range(1,15)]
    # Include the previous working day even on Mondays (Friday baseline).
    first=day-timedelta(days=3)
    issues=sorted(i for i in available if first.isoformat()<=i[:10]<=day.isoformat() and i[11:13] in ('00','06','12','18') and datetime.fromisoformat(i.replace('Z','+00:00'))<=datetime.now(timezone.utc))
    runs={};warnings=[]
    day_zero=day.isoformat()+'T00:00:00Z'
    default_members=day_zero if day_zero in issues else None
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(fetch_run,i,dates,auth,requested,members=i==default_members):i for i in issues}
        for job in as_completed(jobs):
            try:runs[jobs[job]]=job.result()
            except Exception as e:warnings.append(jobs[job]+': '+str(getattr(e,'code',type(e).__name__)))
    if not any(any(v is not None for v in p.get('mean',[])) for r in runs.values() for p in r['countries'].values()):raise ValueError('No complete CWG temperature days available')
    result={'date':day.isoformat(),'dates':dates,'runs':runs,'locations':requested,'warnings':warnings,'retrievedAt':datetime.now(timezone.utc).isoformat()}
    try:result['temperatureClimate']=fetch_climate(dates,auth,requested)
    except Exception as error:warnings.append('Seasonal norm unavailable: '+error_message(error))
    with LOCK:
        CACHE[day.isoformat()]=result
        while len(CACHE)>3:CACHE.popitem(last=False)
    return result

def tenor_mean(values,dates,start,end):
    wanted=[(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
    mapped=dict(zip(dates,values));v=[mapped.get(d) for d in wanted]
    return sum(v)/len(v) if v and all(x is not None for x in v) else None

def revision_values(data,selected,country,current_issue=None):
    dates=data['dates'];out=[None]*len(dates);sources=[None]*len(dates)
    anchor=current_issue or (max(selected) if selected else None)
    for i in range(len(dates)):
        if not selected:continue
        current=data['runs'][anchor]['countries'].get(country,{}).get('mean',[None]*len(dates))[i]
        if current is None:continue
        for issue in sorted((s for s in selected if s<anchor),reverse=True):
            old=data['runs'][issue]['countries'].get(country,{}).get('mean',[None]*len(dates))[i]
            if old is not None:out[i]=current-old;sources[i]=issue;break
    return out,sources

def comparison_products(data,selected):
    """Shared, explicitly dated coverage/sources across summaries/charts/table.

    No extrapolation: Wk+1 coverage startsMonday; coveredBal-Wk can exclude
    leading incomplete days and then uses one contiguous complete block.
    Longer products beyond a short06/18z horizon may
    show a separately selected earlier0z baseline, never a stitched forecast.
    """
    selected=[i for i in selected if i in data['runs']]
    countries=['GB',*COUNTRIES]
    scope=next((c for c in countries if selected and any(v is not None for v in data['runs'][max(selected)]['countries'].get(c,{}).get('mean',[]))),'GB')
    anchor=max(selected) if selected else None
    anchor_values=data['runs'][anchor]['countries'].get(scope,{}).get('mean',[None]*len(data['dates'])) if anchor else []
    last_current=max((i for i,v in enumerate(anchor_values) if v is not None),default=-1)
    first_current=min((i for i,v in enumerate(anchor_values) if v is not None),default=0)
    clean_horizon=last_current>=0 and all(v is not None for v in anchor_values[first_current:last_current+1])
    products=[]
    for name,start,end in backend.engine('wind_reference').relevant_tenors(data):
        full_start,full_end=start,end;partial=False;issue=anchor;earlier=False
        zero=anchor[:10]+'T00:00:00Z' if anchor else None
        # A separate earlier full0z comparison, NOT a stitched6z tail. Only use
        # it beyond a genuinely shorter selected06/18z horizon, never fill holes.
        if anchor and anchor[11:13] in ('06','18') and name!='Bal-Wk' and zero in selected and zero!=anchor and clean_horizon and end.isoformat()>data['dates'][last_current]:
            issue=zero;earlier=True
        changes,_=revision_values(data,selected,scope,current_issue=issue);by_day=dict(zip(data['dates'],changes))
        if (name=='Bal-Wk' or name.startswith('Wk+1 ')) and tenor_mean(changes,data['dates'],start,end) is None:
            if name=='Bal-Wk':
                while start<=end and by_day.get(start.isoformat()) is None:start+=timedelta(days=1)
            last=None;day=start
            while day<=end and by_day.get(day.isoformat()) is not None:
                last=day;day+=timedelta(days=1)
            if last is not None and (last<end or start!=full_start):
                end=last;name+=' covered';partial=True
            elif last is None:start=full_start
        products.append({'name':name,'start':start,'end':end,'full_start':full_start,'full_end':full_end,'partial':partial,'issue':issue,'earlier_baseline':earlier,'anchor':anchor})
    return products

def product_values(data,selected,country,product):
    issue=product['issue'];empty=[None]*len(data['dates'])
    mean=data['runs'][issue]['countries'].get(country,{}).get('mean',empty) if issue else empty
    changes,refs=revision_values(data,selected,country,current_issue=issue)
    level=tenor_mean(mean,data['dates'],product['start'],product['end'])
    delta=tenor_mean(changes,data['dates'],product['start'],product['end'])
    return level,delta,refs

def with_region(data):
    """Strict same-member weighted country mean; never renormalise missing data."""
    from copy import deepcopy
    result=deepcopy(data);weights=temperature_weights.WEIGHTS
    for run in result['runs'].values():
        countries=run['countries']
        ids=set().union(*(set(countries.get(c,{})) for c in weights))
        region={}
        for member in ids:
            arrays=[countries.get(c,{}).get(member,[None]*len(data['dates'])) for c in weights]
            if any(len(a)!=len(data['dates']) for a in arrays):raise ValueError('Regional temperature length mismatch')
            region[member]=[sum(weights[c]*v for c,v in zip(weights,values)) if all(v is not None for v in values) else None for values in zip(*arrays)]
        countries['NWE']=region
    climate=result.get('temperatureClimate',{}).get('countries')
    if climate is not None:
        arrays=[climate.get(c,{}).get('values',[None]*len(data['dates'])) for c in weights]
        if any(len(a)!=len(data['dates']) for a in arrays):raise ValueError('Regional climate length mismatch')
        climate['NWE']={'values':[sum(weights[c]*v for c,v in zip(weights,values)) if all(v is not None for v in values) else None for values in zip(*arrays)]}
    result['regionalTemperature']={'label':temperature_weights.LABEL,'weights':weights,'source':temperature_weights.SOURCE,'url':temperature_weights.URL,'method':temperature_weights.NOTE}
    return result

SUMMARY_EXPOSURE_VERSION=2

def summary(data,selected,country):
    """Copyable complete-tenor commentary from exactly the plotted selections."""
    selected=[s for s in selected if s in data['runs']]
    label=SCOPES[country]
    if not selected:return {'heading':'🌡️ Temperature update · '+label,'rows':[{'available':False,'text':'Select an EC ENS temperature run.','html':''}]}
    current=max(selected);dates=data['dates']
    rows=[];heading_refs=set()
    for product in comparison_products(data,selected):
        name,start,end=product['name'],product['start'],product['end']
        if not (name.startswith('Bal-Wk') or name.startswith('WE ') or name.startswith('Wk+1 ') or name.startswith('WE+1 ')):continue
        level,delta,refs=product_values(data,selected,country,product)
        exposure_kth_day=None
        period=summary_copy.delivery_dates(start,end)
        name=name.split(' (')[0].removesuffix(' covered')+(' covered' if product['partial'] else '')
        prefix=name+', '+period
        rich_prefix='<strong>'+html.escape(name)+'</strong>, '+html.escape(period)
        if level is None:
            text=prefix+': unavailable — incomplete current-run coverage.'
            rich=rich_prefix+': unavailable — incomplete current-run coverage.'
        else:
            text=prefix+f': {level:.1f}°C'
            rich=rich_prefix+f': {level:.1f}°C'
            if delta is None:
                text+='; matched full-tenor revision unavailable.'
                rich+='; matched full-tenor revision unavailable.'
            else:
                move='0.0' if round(delta,1)==0 else f'{delta:+.1f}'
                direction='warmer' if delta>1e-9 else 'cooler' if delta<-1e-9 else 'unchanged'
                marker,marker_html=summary_copy.direction_marker(delta)
                movement=f'{move}°C {direction}'
                text=marker+' '+text+', '+movement
                rich=marker_html+' '+rich+', '+summary_copy.movement_html(delta,movement)
                counts=Counter(r for day,r in zip(dates,refs) if start.isoformat()<=day<=end.isoformat() and r)
                heading_refs.update(counts)
                reference=' (vs '+' + '.join(summary_copy.reference_label(i,current)+(f' ({count}d)' if len(counts)>1 else '') for i,count in sorted(counts.items(),reverse=True))+')'
                text+=reference;rich+=html.escape(reference)
                if product['earlier_baseline']:
                    source_issue=product['issue'];anchor=product['anchor']
                    note=' — not a '+str(int(anchor[11:13]))+'z update'
                    text+=note;rich+=note
                if country=='GB':
                    days=(end-start).days+1
                    exposure_kth_day=delta*1000/days
                    number=f'{exposure_kth_day:+.1f}' if abs(delta)>1e-9 else '0.0'
                    color='#2563eb' if delta>1e-9 else '#dc2626' if delta<-1e-9 else '#94a3b8'
                    arrow,arrow_html=summary_copy.direction_marker(delta,color=color)
                    text+=' · '+arrow+' '+number+' kth/d'
                    rich+=' · '+arrow_html+' <strong style="color:'+color+'">'+number+' kth/d</strong>'
        comparison=(tuple(day for day in dates if start.isoformat()<=day<=end.isoformat()),product['issue'],tuple(ref for day,ref in zip(dates,refs) if start.isoformat()<=day<=end.isoformat()))
        rows.append({'tenor':name.removesuffix(' covered'),'available':level is not None and delta is not None,'text':text,'html':rich,'change':delta,'level':level,'comparison':comparison,'exposureKthPerDay':exposure_kth_day})
    heading=summary_copy.update_heading('Temperature',label,current,heading_refs)
    return {'heading':heading,'rows':rows}
