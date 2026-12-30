"""Pure cached-member risk analytics. No transport, persistence or run stitching.

Percentiles are taken AFTER each numbered member's full-period mean. Shares
are descriptive ensemble frequencies, not calibrated event/price probabilities.
All audited cached members must cover every date of a period; no changing
denominators or silently discarded incomplete members. Control is excluded.
"""
from datetime import date,timedelta
import math
import numpy as np
import backend,country_view,ensemble,history,temperature

METRICS={'wind':'Wind','solar':'Solar','renewables':'Renewables','temperature':'Temperature'}
MODELS=tuple(backend.ENSEMBLE_KEYS)

def finite(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)

def numbered(populations):
    return sorted({m for pop in populations for m in pop if isinstance(m,str) and m.isdigit()},key=lambda m:(int(m),m))

def aligned(values,length):
    return list(values) if len(values)==length else [None]*length

def sum_population(countries,basket,ids,length):
    """Strict same-member country sum; missing arrays/countries stay missing."""
    result={}
    for member in ids:
        arrays=[aligned(countries.get(c,{}).get(member,[]),length) for c in sorted(basket)]
        result[member]=[sum(v) if all(finite(x) and x>=0 for x in v) else None for v in zip(*arrays)]
    return result

def generation_feed(data,model,issue):
    if model not in MODELS:raise ValueError('A genuine ensemble model is required')
    data=country_view.enrich(data);metric=data.get('metric','wind');dates=list(data['dates'])
    run=history.member_run(data,issue,model)
    audit=ensemble.population_audit(data,issue,model)
    components=(run or {}).get('componentAudits',{})
    if metric=='renewables' and set(components)=={'wind','solar'}:
        # Preserve the expected paired population even if a member is absent
        # from every derived country. Re-auditing only the surviving sums would
        # otherwise silently shrink the denominator when component data lack it.
        ids=sorted(set(components['wind']['ids'])&set(components['solar']['ids']),key=lambda m:(int(m),m))
        audit={'ids':ids,'status':'paired_component_population' if ids else 'unavailable',
            'note':f'{len(ids)} matched numbered IDs from the independent Wind/Solar member audits; missing paired values stay unavailable.'}
    ids=list(audit['ids']);countries=(run or {}).get('countryMembers',{})
    pops={code:{m:aligned(values,len(dates)) for m,values in countries.get(code,{}).items() if m in ids} for code in backend.DISPLAY_COUNTRIES}
    basket=backend.generation_countries(metric)
    pops['NWE']=sum_population(countries,basket,ids,len(dates))
    norms={code:aligned(data.get('countryViews',{}).get(code,{}).get('seasonalNorm',{}).get('values',[]),len(dates)) for code in backend.DISPLAY_COUNTRIES}
    arrays=[norms[c] for c in sorted(basket)]
    norms['NWE']=[sum(v) if all(finite(x) and x>=0 for x in v) else None for v in zip(*arrays)]
    region=data.get('regions',{}).get('nwe',{})
    if not any(finite(v) for v in norms['NWE']) and set(region.get('countryBasket',{}))==set(basket):
        norms['NWE']=aligned(region.get('seasonalNorm',{}).get('values',[]),len(dates))
    if not any(finite(v) for v in norms.get('GB_met_emb',[])):
        norms['GB_met_emb']=aligned(data.get('seasonalNorm',{}).get('values',[]),len(dates))
    return {'metric':metric,'unit':'GW','model':model,'issue':issue,'dates':dates,'ids':ids,
        'populations':pops,'norms':norms,'retrievedAt':(run or {}).get('retrievedAt'),
        'audit':audit,'sourceRetrievals':data.get('sourceRetrievals',{}),
        'componentAudits':(run or {}).get('componentAudits',{}),
        'normNote':'Sum of separate supplier wind and solar norms; not an official combined normal. Reference periods/capacity adjustment supplier-unspecified.' if metric=='renewables' else 'MetDesk seasonal norm; reference period and capacity adjustment supplier-unspecified.'}

def temperature_feed(data,model,issue):
    if model!='eceps':raise ValueError('Temperature supports EC ENS only')
    data=temperature.with_region(data);run=data.get('runs',{}).get(issue,{})
    countries=run.get('countries',{});ids=numbered(countries.values());length=len(data['dates'])
    mapping={'GB':'GB_met_emb','BE_LU':'BE'}
    pops={mapping.get(c,c):{m:aligned(values,length) for m,values in pop.items() if m in ids} for c,pop in countries.items()}
    norms={mapping.get(c,c):aligned(norm.get('values',[]),length) for c,norm in data.get('temperatureClimate',{}).get('countries',{}).items()}
    return {'metric':'temperature','unit':'°C','model':model,'issue':issue,'dates':list(data['dates']),
        'ids':ids,'populations':pops,'norms':norms,'retrievedAt':run.get('retrievedAt'),
        'audit':{'ids':ids,'status':'saved_population' if ids else 'unavailable','note':f'{len(ids)} numbered cached CWG members; control and mean excluded. Native daily values require four UTC samples.'},
        'normNote':'CWG 30-year normal variant; exact years unspecified. NWE is the existing population-weighted proxy including BE/LU.'}

def periods(data,mode):
    dates=data['dates']
    if mode=='Daily':return [{'label':d,'start':d,'end':d,'dates':[d]} for d in dates]
    if mode!='Tenors':raise ValueError('Unknown period mode')
    result=[]
    for name,start,end in backend.engine('wind_reference').relevant_tenors(data):
        days=[(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
        result.append({'label':name.split(' (')[0],'start':start.isoformat(),'end':end.isoformat(),'dates':days})
    return result

def distribution(feed,scope,days):
    """All expected IDs, complete native dates, equal daily weights, no fill."""
    ids=feed['ids'];indices={d:i for i,d in enumerate(feed['dates'])}
    if not days or len(set(days))!=len(days) or any(d not in indices for d in days):return {},0
    pop=feed['populations'].get(scope,{})
    valid={}
    for member in ids:
        values=pop.get(member,[])
        if len(values)!=len(feed['dates']):continue
        sample=[values[indices[d]] for d in days]
        if not all(finite(v) and (feed['metric']=='temperature' or v>=0) for v in sample):continue
        valid[member]=sum(sample)/len(sample)
    return valid,len(valid)

def distribution_products(current,reference,scope,products):
    """Authorised Wk+2-only covered window for histograms, not contract odds.

    Retain every audited member and use the longest contiguous native-date
    block. Prefer current/reference common dates; if only one run covers any
    dates, show it alone. Never splice issues or compare different windows.
    Full-tenor probability products remain unchanged outside this function.
    """
    result=[]
    for product in products:
        item=dict(product)
        if product['label']!='Wk+2':
            result.append(item);continue
        def complete_days(feed):
            if not feed or not feed['ids']:return set()
            return {d for d in product['dates'] if distribution(feed,scope,[d])[1]==len(feed['ids'])}
        a,b=complete_days(current),complete_days(reference)
        candidates=sorted((a&b) or a or b)
        if not candidates:
            result.append(item);continue
        blocks=[]
        for day in candidates:
            if not blocks or date.fromisoformat(day)-date.fromisoformat(blocks[-1][-1])!=timedelta(days=1):blocks.append([])
            blocks[-1].append(day)
        days=max(blocks,key=len)
        if days!=product['dates']:
            item.update(dates=days,start=days[0],end=days[-1],partial=True,
                fullStart=product['start'],fullEnd=product['end'])
        result.append(item)
    return result

def normal(feed,scope,days):
    indices={d:i for i,d in enumerate(feed['dates'])};values=feed['norms'].get(scope,[])
    if not days or len(values)!=len(feed['dates']) or any(d not in indices for d in days):return None
    sample=[values[indices[d]] for d in days]
    return sum(sample)/len(sample) if all(finite(v) and (feed['metric']=='temperature' or v>=0) for v in sample) else None

def statistics(feed,scope,period,threshold):
    if not finite(threshold):raise ValueError('Threshold must be finite')
    values,complete=distribution(feed,scope,period['dates']);expected=len(feed['ids'])
    result={**period,'issue':feed['issue'],'expected':expected,'complete':complete,'available':bool(expected and complete==expected),
        'status':'No audited cached members' if not expected else 'Incomplete dates / member population' if complete!=expected else 'Complete audited cached population',
        'p5':None,'p10':None,'p50':None,'p90':None,'p95':None,'spread':None,'below':None,'above':None,'equal':None,
        'normal':normal(feed,scope,period['dates']),'belowNormal':None,'aboveNormal':None,
        'values':[],'threshold':threshold}
    if not result['available']:return result
    sample=list(values.values());p5,p10,p50,p90,p95=np.percentile(sample,[5,10,50,90,95])
    result.update(p5=float(p5),p10=float(p10),p50=float(p50),p90=float(p90),p95=float(p95),spread=float(p90-p10),values=sample)
    result['below']=100*sum(v<threshold for v in sample)/expected
    result['above']=100*sum(v>threshold for v in sample)/expected
    result['equal']=100*sum(v==threshold for v in sample)/expected
    if result['normal'] is not None:
        result['belowNormal']=100*sum(v<result['normal'] for v in sample)/expected
        result['aboveNormal']=100*sum(v>result['normal'] for v in sample)/expected
    return result

def compare(current,reference,scope,products,threshold):
    """Marginal probability changes on identical periods and member ID sets.

    Never interprets member IDs across cycles as paired scenario trajectories.
    A mismatched cached population suppresses changes rather than shifting its
    denominator silently. Different normals suppress only norm-based changes.
    """
    rows=[]
    for product in products:
        row=statistics(current,scope,product,threshold)
        row.update(referenceIssue=reference['issue'] if reference else None,referenceBelow=None,
            deltaBelow=None,deltaAbove=None,deltaBelowNormal=None,deltaAboveNormal=None,comparisonStatus='No earlier selected reference')
        if reference:
            ref=statistics(reference,scope,product,threshold)
            same=(current['metric'],current['model'])==(reference['metric'],reference['model']) and set(current['ids'])==set(reference['ids'])
            if not row['available'] or not ref['available']:row['comparisonStatus']='Current or reference period incomplete'
            elif not same:row['comparisonStatus']='Member population or model differs'
            elif reference['issue']>=current['issue']:row['comparisonStatus']='Reference must precede current issue'
            else:
                row.update(referenceBelow=ref['below'],deltaBelow=row['below']-ref['below'],deltaAbove=row['above']-ref['above'],comparisonStatus='Same dates and numbered population')
                if row['normal'] is not None and row['normal']==ref['normal']:
                    row['deltaBelowNormal']=row['belowNormal']-ref['belowNormal']
                    row['deltaAboveNormal']=row['aboveNormal']-ref['aboveNormal']
        rows.append(row)
    return rows

def tail_compare(current,reference,scope,products):
    """Both runs measured against reference-run P5/P95 on identical dates.

    Own-run quantile exceedance is ~5% by construction, so cannot describe a
    distribution shift. Missing reference bounds remain unavailable.
    """
    rows=compare(current,reference,scope,products,0.)
    refs=compare(reference,None,scope,products,0.) if reference else None
    for index,row in enumerate(rows):
        row.update(belowP5=None,aboveP95=None,referenceP5=None,referenceP95=None,
            referenceBelowP5=None,referenceAboveP95=None,deltaBelowP5=None,deltaAboveP95=None)
        ref=refs[index] if refs else None
        if ref:
            ref.update(belowP5=None,aboveP95=None)
        if not ref or not ref['available']:continue
        if reference['issue']>=current['issue'] or (reference['metric'],reference['model'])!=(current['metric'],current['model']):continue
        row.update(referenceP5=ref['p5'],referenceP95=ref['p95'])
        ref['belowP5']=100*sum(v<ref['p5'] for v in ref['values'])/ref['expected']
        ref['aboveP95']=100*sum(v>ref['p95'] for v in ref['values'])/ref['expected']
        row.update(referenceBelowP5=ref['belowP5'],referenceAboveP95=ref['aboveP95'])
        if not row['available']:continue
        row['belowP5']=100*sum(v<ref['p5'] for v in row['values'])/row['expected']
        row['aboveP95']=100*sum(v>ref['p95'] for v in row['values'])/row['expected']
        if row['comparisonStatus']=='Same dates and numbered population':
            row['deltaBelowP5']=row['belowP5']-ref['belowP5']
            row['deltaAboveP95']=row['aboveP95']-ref['aboveP95']
    return rows,refs
