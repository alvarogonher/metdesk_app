"""Pure, RAM-only wind+solar arithmetic on matching country/model/issues.

No endpoint calls, snapshot publication, forecast stitching or disk storage.
NWE uses FR/DE/NL/BE/DK for BOTH fuels; wind's standalone Irish series is not
silently added to a region whose solar basket excludes Ireland.
"""
from copy import deepcopy
from datetime import datetime
import backend,country_view,history,ensemble

BASKET=frozenset({'FR','DE','NL','BE','DK'})

def oldest(*values):
    values=[v for v in values if v]
    return min(values,key=lambda v:datetime.fromisoformat(v.replace('Z','+00:00'))) if values else None

def aligned(values,source_dates,dates):
    if len(values)!=len(source_dates):raise ValueError('Component dates/values do not align')
    by_day=dict(zip(source_dates,values))
    return [by_day.get(day) for day in dates]

def add(a,b):
    if len(a)!=len(b):raise ValueError('Component arrays do not align')
    return [x+y if x is not None and y is not None else None for x,y in zip(a,b)]

def total(arrays):
    return [sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)]

def component_scopes(countries,dates):
    empty=[None]*len(dates)
    scopes={code:countries.get(code,{}).get('values',empty) for code in backend.DISPLAY_COUNTRIES}
    return {**scopes,'UK':scopes['GB_met_emb'],'NWE':total([scopes[c] for c in sorted(BASKET)])}

def build(wind,solar):
    if wind.get('metric','wind')!='wind' or solar.get('metric')!='solar':raise ValueError('Separate Wind and Solar inputs are required')
    if wind['date']!=solar['date']:raise ValueError('Wind and Solar report dates must match')
    if any(d.get('unit')!='GW daily average' for d in (wind,solar)):raise ValueError('Wind and Solar must both be daily-average GW')
    dates=list(wind['dates']);empty=[None]*len(dates);records={};components={'wind':{},'solar':{}}
    sources={'wind':wind,'solar':solar};warnings=[]
    keys=set(wind.get('runHistory',{}).get('runs',{}))|set(solar.get('runHistory',{}).get('runs',{}))
    for issue in sorted(keys):
        records[issue]={'ecIssue':issue,'date':issue[:10],'cycle':issue[11:13],
            'pairing':deepcopy(wind.get('runHistory',{}).get('runs',{}).get(issue,{}).get('pairing',{})),'models':{}}
        for fuel in sources:components[fuel][issue]={}
        for model in backend.MODELS:
            runs={fuel:data.get('runHistory',{}).get('runs',{}).get(issue,{}).get('models',{}).get(model,{}) for fuel,data in sources.items()}
            actual=runs['wind'].get('issue')
            matched=bool(actual and actual==runs['solar'].get('issue'))
            country_sets={};countries={}
            for fuel,data in sources.items():
                country_sets[fuel]={}
                for code,run in runs[fuel].get('countryRuns',{}).items():
                    if run.get('issue')!=runs[fuel].get('issue'):continue
                    country_sets[fuel][code]={'values':aligned(run['values'],data['dates'],dates)}
                components[fuel][issue][model]=component_scopes(country_sets[fuel],dates)
            if matched:
                for code in backend.DISPLAY_COUNTRIES:
                    if code not in country_sets['wind'] or code not in country_sets['solar']:continue
                    retrievals={fuel:(runs[fuel]['countryRuns'][code].get('countryRetrievedAt') or runs[fuel]['countryRuns'][code].get('responseCreated') or runs[fuel].get('retrievedAt')) for fuel in sources}
                    countries[code]={'issue':actual,'values':add(country_sets['wind'][code]['values'],country_sets['solar'][code]['values']),
                        'componentRetrievals':retrievals,'countryRetrievedAt':oldest(*retrievals.values())}
            records[issue]['models'][model]={'issue':actual if matched else None,'countryRuns':countries,
                'retrievedAt':oldest(*(r.get('retrievedAt') for r in runs.values())),
                'scopes':component_scopes(countries,dates)}
        ec=records[issue]['models']['eceps']['scopes']['NWE']
        for model,run in records[issue]['models'].items():
            if model!='eceps':run['scopes']['NWE']=[v if anchor is not None else None for v,anchor in zip(run['scopes']['NWE'],ec)]
    data={'metric':'renewables','date':wind['date'],'referenceDate':wind['referenceDate'],
        'referenceMode':wind.get('referenceMode'),'dates':dates,'unit':'GW daily average',
        'retrievedAt':oldest(wind['retrievedAt'],solar['retrievedAt']),
        'sourceRetrievals':{fuel:source['retrievedAt'] for fuel,source in sources.items()},
        'windDefinition':'Derived wind+solar daily-average generation; matching model, exact issue and country',
        'runHistory':{'dates':dates,'issueDates':wind.get('runHistory',{}).get('issueDates',[]),
            'runs':records,'warnings':warnings},'componentRuns':components,
        'issues':{m:{} for m in ('eceps','magma')},'wind':{m:{} for m in ('eceps','magma')},
        'rawRuns':{m:{} for m in ('eceps','magma')},'alignment':deepcopy(wind.get('alignment',{})),
        'countryExtension':{'method':'Derived only from cached Wind and Solar country inputs','warnings':[]}}
    region={'date':data['date'],'dates':dates,'referenceDate':data['referenceDate'],'unit':data['unit'],
        'countryBasket':{c:backend.DISPLAY_COUNTRIES[c] for c in sorted(BASKET)},
        'issues':deepcopy(data['issues']),'wind':deepcopy(data['wind']),'countryRuns':{c:{m:{} for m in ('eceps','magma')} for c in BASKET}}
    for slot in backend.SLOTS:
        issue=(data['date'] if slot.startswith('t') else data['referenceDate'])+'T'+slot[1:]+':00:00Z'
        for model in ('eceps','magma'):
            run=records.get(issue,{}).get('models',{}).get(model,{})
            data['issues'][model][slot]=run.get('issue');region['issues'][model][slot]=run.get('issue')
            data['wind'][model][slot]=run.get('scopes',{}).get('UK',empty)
            region['wind'][model][slot]=run.get('scopes',{}).get('NWE',empty)
            data['rawRuns'][model][slot]=deepcopy(run.get('countryRuns',{}).get('GB_met_emb'))
            for code in BASKET:region['countryRuns'][code][model][slot]=deepcopy(run.get('countryRuns',{}).get(code))
    data['regions']={'nwe':region}
    data['countryClimate']={}
    views={fuel:country_view.enrich(source).get('countryViews',{}) for fuel,source in sources.items()}
    for code in backend.DISPLAY_COUNTRIES:
        norms={fuel:views[fuel].get(code,{}).get('seasonalNorm',{}) for fuel in sources}
        if not all(n.get('values') for n in norms.values()):continue
        data['countryClimate'][code]={'values':add(*(aligned(norms[fuel]['values'],sources[fuel]['dates'],dates) for fuel in sources)),
            'unit':data['unit'],'retrievedAt':oldest(*(n.get('retrievedAt') for n in norms.values())),
            'source':'Sum of separate MetDesk wind and solar norms; not an official combined normal'}
    data['seasonalNorm']=deepcopy(data['countryClimate'].get('GB_met_emb',{}))
    region['seasonalNorm']={'values':total([data['countryClimate'].get(c,{}).get('values',empty) for c in sorted(BASKET)])}
    for model,bundle_key in backend.ENSEMBLE_KEYS.items():
        members={}
        for issue,record in records.items():
            if not record['models'][model]['issue']:continue
            saved={fuel:history.member_run(source,issue,model) for fuel,source in sources.items()}
            if not all(r and r.get('issue')==issue for r in saved.values()):continue
            audits={fuel:ensemble.population_audit(source,issue,model) for fuel,source in sources.items()}
            ids=set(audits['wind']['ids'])&set(audits['solar']['ids']);countries={}
            for code in backend.DISPLAY_COUNTRIES:
                pops={fuel:saved[fuel].get('countryMembers',{}).get(code,{}) for fuel in sources}
                if not all(pops.values()):continue
                available=(ids|{'control'})&set(pops['wind'])&set(pops['solar'])
                countries[code]={member:add(*(aligned(pops[fuel][member],sources[fuel]['dates'],dates) for fuel in sources)) for member in sorted(available)}
            members[issue]={'issue':issue,'retrievedAt':oldest(*(r.get('retrievedAt') for r in saved.values())),
                'countryMembers':countries,'scopes':{'UK':countries.get('GB_met_emb',{}),'NWE':backend.sum_member_countries(countries,dates,BASKET)},
                'componentAudits':audits}
        if members:data[bundle_key]={'model':model,'unit':data['unit'],'runs':{},'historyRuns':members,
            'method':'Sum matched audited Wind/Solar member IDs at identical issue before regional summation and percentiles'}
    return data

def contribution_values(data,plan,model,scope,product):
    """Use exactly the TOTAL comparison's dates/current/reference for each fuel."""
    result={}
    for fuel in ('wind','solar'):
        current=[];reference=[]
        for day in product['days']:
            i=data['dates'].index(day)
            for target,key in ((current,'currentSlots'),(reference,'referenceSlots')):
                issue=plan[key].get(model,[None]*len(data['dates']))[i]
                values=data['componentRuns'][fuel].get(issue,{}).get(model,{}).get(scope,[])
                target.append(values[i] if len(values)==len(data['dates']) else None)
        a=sum(current)/len(current) if current and all(v is not None for v in current) else None
        b=sum(reference)/len(reference) if reference and all(v is not None for v in reference) else None
        result[fuel]={'current':a,'reference':b,'delta':a-b if a is not None and b is not None else None}
    if any(v['delta'] is None for v in result.values()):return None
    return result
