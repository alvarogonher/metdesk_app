"""Explicit, dated installed-capacity weights, distinct from forecast generation."""
from datetime import date
import json
import math
from pathlib import Path

COUNTRIES=('IE','FR','DE','NL','BE','DK')


def attach_capacity(data):
    if 'capacityReference' not in data:
        path=Path(__file__).parent.parent/'references/wind-capacity-2026H1.json'
        ref=json.loads(path.read_text(encoding='utf-8'))
        if date.fromisoformat(ref['publishedAt'])>date.fromisoformat(data['date']):return
        data['capacityReference']=ref
    totals(data)


def totals(data):
    ref=data.get('capacityReference')
    if not ref:return None
    if ref.get('unit')!='MW':raise ValueError('Capacity reference must use MW')
    if date.fromisoformat(ref['publishedAt'])>date.fromisoformat(data['date']):
        raise ValueError('Capacity reference was not published by the report date')
    values=ref['countries']
    if set(values)!={'UK',*COUNTRIES}:raise ValueError('Capacity basket must match UK and the six ex-UK NWE countries')
    if any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in values.values()):
        raise ValueError('Invalid installed wind capacity')
    uk=values['UK'];nwe=sum(values[c] for c in COUNTRIES)
    return {'UK':uk,'NWE':nwe,'total':uk+nwe,'ukWeight':uk/(uk+nwe),'nweWeight':nwe/(uk+nwe)}


def weighted_revision(data,uk_delta,nwe_delta,uk_reference,nwe_reference):
    cap=totals(data)
    if not cap or uk_reference<=0 or nwe_reference<=0:return None
    # Contributions to a capacity-weighted mean of the two relative revisions.
    # Not the relative change in combined generation or a capacity-factor change.
    u=100*uk_delta/uk_reference*cap['ukWeight']
    n=100*nwe_delta/nwe_reference*cap['nweWeight']
    leader='Equal' if math.isclose(abs(u),abs(n),abs_tol=1e-12) else 'UK' if abs(u)>abs(n) else 'NWE'
    return {'ukCapacityWeightedPP':u,'nweCapacityWeightedPP':n,
            'capacityWeightedMeanPercent':u+n,'capacityWeightedLeader':leader}
