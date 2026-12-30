"""A daily prior-6z reference, explicitly backed by prior-0z where unavailable."""
from datetime import timedelta

from wind_charts import period_mean,tenors


def with_reference(data):
    # Use one primary-EC date selection in both regions, so UK/NWE and models
    # cannot inadvertently compare different updates for the same delivery day.
    scopes=[data,*data.get('regions',{}).values()]
    selected=[]
    for i,day in enumerate(data['dates']):
        def available(slot):
            return all(s['issues']['eceps'].get(slot) and s['wind']['eceps'].get(slot,[None]*len(data['dates']))[i] is not None for s in scopes)
        selected.append('y06' if available('y06') else 'y00' if available('y00') else None)
    result=dict(data,referenceSlots=selected)
    result['regions']={k:dict(v,referenceSlots=selected) for k,v in data.get('regions',{}).items()}
    return result


def prior_values(source):
    slots=source.get('referenceSlots')
    if slots is None:slots=with_reference(source)['referenceSlots']
    return [source['wind']['eceps'].get(slot,[None]*len(slots))[i]
            if slot and source['issues']['eceps'].get(slot) else None for i,slot in enumerate(slots)]


def description(source,start=None,end=None):
    slots=source.get('referenceSlots') or with_reference(source)['referenceSlots']
    chosen=[s for day,s in zip(source['dates'],slots) if (start is None or day>=start.isoformat()) and (end is None or day<=end.isoformat())]
    six=chosen.count('y06');zero=chosen.count('y00')
    parts=[]
    if six:parts.append(f'prior 6z ({six}d)')
    if zero:parts.append(f'prior 0z ({zero}d)')
    return ' + '.join(parts) or 'reference unavailable'


def relevant_tenors(source):
    return [t for t in tenors(source['date']) if t[1].isoformat()<=source['dates'][-1]]


def reference_audit(data):
    source=with_reference(data)
    return {'policy':'Prior reference-day 6z where both regions have complete daily EC data; otherwise prior reference-day 0z. Auxiliary models use those exact same daily slots.',
            'referenceDate':source.get('referenceDate'),
            'days':[{'delivery':day,'slot':slot,'ecIssue':source['issues']['eceps'].get(slot) if slot else None}
                    for day,slot in zip(source['dates'],source['referenceSlots'])]}
