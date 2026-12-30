"""Validated model × issue selection shared with the local checkbox component."""
from datetime import date

import backend
import selection

CYCLES=('18','12','06','00')
DEFAULT_MODELS=('eceps',)
VERSION=6


def cell(model,issue):return model+'|'+issue


def available(data):
    result=set()
    for issue,record in data.get('runHistory',{}).get('runs',{}).items():
        for model in backend.MODELS:
            source=record['models'][model]
            if source['issue'] and any(v is not None for vals in source['scopes'].values() for v in vals):result.add(cell(model,issue))
    return result

def prefer_late_pair(data,cells,added=None):
    """An available 18z uses same-day 12z, not redundant same-day 0z/6z.

    On an explicit matrix event, apply only when 18z was newly checked. A later
    manual re-selection of an older run is respected.
    """
    permitted=available(data);chosen=set(cells)&permitted
    for model in backend.MODELS:
        runs=sorted(value for value in chosen if value.startswith(model+'|'))
        if not runs:continue
        latest=runs[-1]
        if not latest.endswith('T18:00:00Z') or (added is not None and latest not in added):continue
        issue=latest.split('|',1)[1];twelve=cell(model,issue[:10]+'T12:00:00Z')
        if twelve not in permitted:continue
        chosen.add(twelve)
        chosen.difference_update(cell(model,issue[:10]+'T'+hour+':00:00Z') for hour in ('00','06'))
    return sorted(chosen)


def reset(state,data):
    permitted=available(data)
    reference_day=selection.previous_working_day(data['date'])
    chosen=set()
    for model in DEFAULT_MODELS:
        model_runs=sorted(value for value in permitted if value.startswith(model+'|'))
        if model_runs:chosen.add(model_runs[-1])
        zero_runs=[value for value in model_runs if value.endswith('T00:00:00Z')]
        if zero_runs:chosen.add(zero_runs[-1])
        chosen.update(cell(model,reference_day+'T'+hour+':00:00Z') for hour in ('06','00')
                      if cell(model,reference_day+'T'+hour+':00:00Z') in permitted)
    state['selected_model_runs']=prefer_late_pair(data,chosen)
    state['matrix_epoch']=state.get('matrix_epoch',0)+1
    state['matrix_event_id']=None
    state['matrix_report_date']=data['date']


def apply_event(state,data,event):
    if not isinstance(event,dict) or event.get('epoch')!=state.get('matrix_epoch'):return False
    event_id=event.get('eventId')
    if not isinstance(event_id,str) or not event_id or event_id==state.get('matrix_event_id'):return False
    cells=event.get('selected')
    if not isinstance(cells,list) or any(not isinstance(value,str) for value in cells):return False
    permitted=available(data)
    new=set(cells)&permitted
    state['selected_model_runs']=prefer_late_pair(data,new,added=new-set(state.get('selected_model_runs',[])))
    state['matrix_event_id']=event_id
    return True


def selected(data,cells):
    permitted=available(data);result={}
    for value in set(cells)&permitted:
        model,issue=value.split('|',1)
        result.setdefault(issue,set()).add(model)
    return result


def day_columns(issues,report_date):
    days=[]
    for day in sorted({issue[:10] for issue in issues}|{report_date},reverse=True):
        cycles=[hour for hour in CYCLES if day+'T'+hour+':00:00Z' in issues or day==report_date and hour in ('06','00')]
        if cycles:days.append({'id':day,'label':date.fromisoformat(day).strftime('%b ')+str(date.fromisoformat(day).day),'cycles':cycles,'width':48 if day==report_date else 36})
    return days


def descriptor(data,state):
    permitted=available(data)
    issues={value.split('|',1)[1] for value in permitted}
    days=day_columns(issues,data['date'])
    return {'models':[{'id':m,'label':label} for m,label in backend.MODELS.items()],
        'days':days,
        'cycles':list(CYCLES),'available':sorted(permitted),
        'selected':sorted(set(state.get('selected_model_runs',[]))&permitted),'epoch':state['matrix_epoch']}
