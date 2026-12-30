"""All-member ensemble overlays selected by exact model and forecast issue."""
import backend
import ensemble
import history
import run_matrix
import selection

ENSEMBLES=tuple(backend.ENSEMBLE_KEYS)


def key(model,issue):return model+'|'+issue
def cell(model,issue,member):return key(model,issue)+'|'+member


def catalog(data,plan=None,known_ids=None):
    result={};permitted_runs=run_matrix.available(data)
    for model in ENSEMBLES:
        known=set((known_ids or {}).get(model,[]))
        bundle=data.get(backend.ENSEMBLE_KEYS[model],{})
        saved_issues={r['issue'] for r in [*bundle.get('runs',{}).values(),*bundle.get('historyRuns',{}).values()]}
        audits={issue:ensemble.population_audit(data,issue,model) for issue in saved_issues}
        for audit in audits.values():known.update(audit['ids'])
        for issue in sorted(data['runHistory']['runs']):
            if run_matrix.cell(model,issue) not in permitted_runs:continue
            saved=history.member_run(data,issue,model)
            if saved:
                audit=audits[issue];raw=set(saved.get('scopes',{}).get('UK',{}))&set(saved.get('scopes',{}).get('NWE',{}))
                ids=[m for m in audit['ids'] if m in raw]+(['control'] if 'control' in raw else [])
                result[key(model,issue)]={'model':model,'issue':issue,'ids':ids,'provisional':False,'audit':audit}
            else:
                result[key(model,issue)]={'model':model,'issue':issue,'ids':sorted(known or {'1'},key=int)+['control'],'provisional':True}
    return result


DEFAULTS_VERSION=3
DISPLAY_DEFAULTS_VERSION=4


def sync(state,data,plan=None):
    previous=state.get('member_matrix_signature')
    date_changed=bool(previous and previous[0]!=data['date'])
    requested_reset=state.pop('advanced_reset_pending',False)
    prior_defaults_version=state.get('advanced_defaults_version')
    reset_defaults=(prior_defaults_version not in (2,3) or date_changed or requested_reset)
    if state.get('member_toggle_version')!=1:
        state['member_curves']=bool(state.get('member_curves') or state.get('all_member_curves'))
        state.pop('all_member_curves',None);state['member_toggle_version']=1
    for toggle in ('member_curves','member_band','member_median'):state.setdefault(toggle,False)
    state.setdefault('selected_band_ranges',['P5–P95','P10–P90','P25–P75'])
    signature=(data['date'],tuple(data['runHistory'].get('issueDates',[])))
    if state.get('member_matrix_version')!=3:
        state['selected_member_runs']=sorted({'|'.join(value.split('|')[:2]) for value in state.get('selected_model_members',[]) if value.count('|')==2})
        state['member_matrix_version']=3
        state['member_matrix_signature']=None
    if state.get('member_matrix_signature') and state['member_matrix_signature'][0]!=data['date']:
        state['selected_member_runs']=[]
    if state.get('member_matrix_signature')!=signature:
        state['member_matrix_epoch']=state.get('member_matrix_epoch',0)+1
        state['member_matrix_event_id']=None;state['member_matrix_signature']=signature
    state.setdefault('member_matrix_epoch',1)
    caps=catalog(data,known_ids=state.get('member_known_ids',{}))
    known=state.setdefault('member_known_ids',{})
    for cap in caps.values():
        if not cap['provisional'] and cap.get('audit',{}).get('ids'):known[cap['model']]=cap['audit']['ids']
    active_runs=set(state.get('selected_model_runs',[]))
    if reset_defaults:
        # Only the current report day's EC 0z is a member default; the previous
        # working day's members are preloaded at refresh but never selected
        # unless the user picks them explicitly.
        issues=(data['date']+'T00:00:00Z',)
        state['selected_member_runs']=sorted(key('eceps',issue) for issue in issues if key('eceps',issue) in caps and key('eceps',issue) in active_runs)
        if prior_defaults_version!=1 or requested_reset or date_changed:
            state['member_band']=True;state['member_median']=False
        state['member_curves']=False
        state['advanced_defaults_version']=DEFAULTS_VERSION
        state['advanced_display_version']=DISPLAY_DEFAULTS_VERSION
    else:
        if prior_defaults_version==2:
            # One-time migration from the old two-zero default: drop the
            # previous working day without touching unrelated manual picks.
            prior_issue=selection.previous_working_day(data['date'])+'T00:00:00Z'
            today_issue=data['date']+'T00:00:00Z'
            prior_key=key('eceps',prior_issue);today_key=key('eceps',today_issue)
            chosen=set(state.get('selected_member_runs',[]))
            if prior_issue!=today_issue and prior_key in chosen and (today_key in chosen or chosen=={prior_key}):
                chosen.discard(prior_key);state['selected_member_runs']=sorted(chosen)
            state['advanced_defaults_version']=DEFAULTS_VERSION
        if state.get('advanced_display_version')!=DISPLAY_DEFAULTS_VERSION:
            # Apply the Members-off default once without changing checked
            # issues, percentile settings or a later explicit manual switch-on.
            state['member_curves']=False
            state['advanced_display_version']=DISPLAY_DEFAULTS_VERSION
    permitted=set(caps)&active_runs
    old=set(state.get('selected_member_runs',[]));removed=old-permitted
    state['selected_member_runs']=sorted(old&permitted)
    expand(state,caps)
    return caps,removed


def expand(state,caps):
    """Resolve ALL against the latest exact-issue audit, including newly loaded IDs."""
    state['selected_model_members']=sorted(cell(cap['model'],cap['issue'],member)
        for run in state.get('selected_member_runs',[]) if run in caps
        for cap in [caps[run]] for member in cap['ids'])


def apply_event(state,caps,event):
    if not isinstance(event,dict) or event.get('epoch')!=state.get('member_matrix_epoch'):return False
    event_id=event.get('eventId');values=event.get('selected')
    if not isinstance(event_id,str) or not event_id or event_id==state.get('member_matrix_event_id'):return False
    if not isinstance(values,list) or any(not isinstance(value,str) for value in values):return False
    before=set(state.get('selected_member_runs',[]));after=set(values)&set(caps)
    state['selected_member_runs']=sorted(after);state['member_matrix_event_id']=event_id
    expand(state,caps)
    added=after-before
    if added:
        state['member_retry_models']=sorted({value.split('|',1)[0] for value in added})
        # A member pick visibly enables its corresponding forecast cell. This
        # happens ONLY on an explicit picker change, never after deselection.
        forecasts=set(state.get('selected_model_runs',[]))
        for value in added:
            model,issue=value.split('|',1);forecasts.add(run_matrix.cell(model,issue))
        state['selected_model_runs']=sorted(forecasts)
    return True


def selected(state):
    result={model:{} for model in ENSEMBLES}
    for run in state.get('selected_member_runs',[]):
        model,issue=run.split('|',1)
        if model in result:result[model][issue]=[]
    for value in state.get('selected_model_members',[]):
        parts=value.split('|',2)
        if len(parts)!=3 or parts[0] not in result:continue
        model,issue,member=parts;result[model].setdefault(issue,[]).append(member)
    return result


def descriptor(state,caps):
    issues={cap['issue'] for cap in caps.values()}
    days=run_matrix.day_columns(issues,state['member_matrix_signature'][0])
    return {'models':[{'id':m,'label':backend.MODELS[m]} for m in ENSEMBLES],
            'days':days,'cells':caps,'selected':state.get('selected_member_runs',[]),'epoch':state['member_matrix_epoch']}
