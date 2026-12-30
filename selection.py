"""Selection defaults/reset rules, independent of Streamlit widgets."""
import history
from datetime import date,timedelta


def previous_working_day(day):
    day=date.fromisoformat(day)-timedelta(days=1)
    while day.weekday()>=5:day-=timedelta(days=1)
    return day.isoformat()


def default_reference_runs(payload,anchor):
    available=history.usable_runs(payload)
    if not anchor:return set()
    if anchor[11:13]=='06':
        wanted={anchor[:10]+'T00:00:00Z'}
    elif anchor[11:13]=='00':
        previous=previous_working_day(anchor[:10])
        wanted={previous+'T00:00:00Z',previous+'T06:00:00Z'}
    else:
        wanted=set()
    return wanted & set(available)


def default_runs(payload):
    runs=history.usable_runs(payload)
    if not runs:return None,None
    today=[r for r in runs if r[:10]==payload['date'] and r[11:13] in ('00','06')]
    current_zero=payload['date']+'T00:00:00Z'
    anchor=current_zero if current_zero in runs else max(today) if today else max(runs)
    references=default_reference_runs(payload,anchor)
    # 0z reference preserves its long horizon; prior 6z is also selected for lines.
    reference=next((r for r in sorted(references) if r[11:13]=='00'),None)
    if reference is None and references:reference=max(references)
    return anchor,reference


def reset_run_state(state,payload):
    """Clear stale dates/headlines without touching user's model choices."""
    for key in list(state):
        if key.startswith(('cmp_run_','ref_run_','selected_run_','reference_')) or key in ('headline_run','selected_members','tenor_reference'):
            del state[key]
    anchor,reference=default_runs(payload)
    references=default_reference_runs(payload,anchor)
    for issue in history.usable_runs(payload):
        state['selected_run_'+issue]=issue==anchor or issue in references
    if anchor:state['headline_run']=anchor
    state['active_selection_date']=payload['date']
    return anchor,reference


def activate_six_support(state,payload):
    """On a new selected 6z anchor, visibly enable exact 0z support issues once.

    If a user subsequently disables a support issue, honour that choice instead
    of silently re-enabling it on every rerun. No unselected source is consumed.
    """
    runs=history.usable_runs(payload)
    active=[issue for issue in runs if state.get('selected_run_'+issue,False)]
    latest=max(active) if active else None
    if latest and latest[11:13]=='06' and state.get('support_anchor')!=latest:
        for issue in six_support_ids(latest):
            if issue in runs:state['selected_run_'+issue]=True
    state['support_anchor']=latest


def six_support_ids(issue):
    if not issue or issue[11:13]!='06':return ()
    return (issue[:10]+'T00:00:00Z',
            (date.fromisoformat(issue[:10])-timedelta(days=1)).isoformat()+'T00:00:00Z')
