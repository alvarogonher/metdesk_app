"""Archived model-wide member picker. Active picker is member_matrix.py."""
import backend
import ensemble
import history

ENSEMBLES=('eceps','gfsens')


def cell(model,member):return model+'|'+member


def catalog(data,plan,known_ids=None):
    result={}
    for model in ENSEMBLES:
        issue=plan.get('modelAnchors',{}).get(model)
        if not issue:
            result[model]={'issue':None,'ids':[],'provisional':False};continue
        saved=history.member_run(data,issue,model)
        if saved:
            audit=ensemble.population_audit(data,issue,model)
            raw=set(saved.get('scopes',{}).get('UK',{}))&set(saved.get('scopes',{}).get('NWE',{}))
            ids=[member for member in audit['ids'] if member in raw]+(['control'] if 'control' in raw else [])
            result[model]={'issue':issue,'ids':ids,'provisional':False,'audit':audit}
        else:
            # Capabilities only, not a forecast substitute. A checked cell loads
            # the CURRENT exact issue and is revalidated against its own payload.
            known=set((known_ids or {}).get(model,[]))
            bundle=data.get('ensembleMembers' if model=='eceps' else 'gfsEnsembleMembers',{})
            issues={run['issue'] for run in [*bundle.get('runs',{}).values(),*bundle.get('historyRuns',{}).values()]}
            for other in issues:known.update(ensemble.population_audit(data,other,model)['ids'])
            if not known:known.add('1')
            ids=sorted(known,key=int)+['control']
            result[model]={'issue':issue,'ids':ids,'provisional':True}
    return result


def sync(state,data,plan):
    signature=tuple((model,plan.get('modelAnchors',{}).get(model)) for model in ENSEMBLES)
    if state.get('member_matrix_version')!=1:
        state['selected_model_members']=[]
        state['member_matrix_version']=1
    if state.get('member_matrix_signature')!=signature:
        state['member_matrix_epoch']=state.get('member_matrix_epoch',0)+1
        state['member_matrix_event_id']=None
        state['member_matrix_signature']=signature
    state.setdefault('member_matrix_epoch',1)
    caps=catalog(data,plan,state.get('member_known_ids',{}))
    known=state.setdefault('member_known_ids',{})
    for model,cap in caps.items():
        if not cap['provisional'] and cap.get('audit',{}).get('ids'):known[model]=cap['audit']['ids']
    permitted={cell(model,member) for model,cap in caps.items() for member in cap['ids']}
    old=set(state.get('selected_model_members',[]))
    invalid=old-permitted
    state['selected_model_members']=sorted(old&permitted)
    return caps,invalid


def apply_event(state,caps,event):
    if not isinstance(event,dict) or event.get('epoch')!=state.get('member_matrix_epoch'):return False
    event_id=event.get('eventId')
    if not isinstance(event_id,str) or not event_id or event_id==state.get('member_matrix_event_id'):return False
    cells=event.get('selected')
    if not isinstance(cells,list) or any(not isinstance(value,str) for value in cells):return False
    permitted={cell(model,member) for model,cap in caps.items() for member in cap['ids']}
    before=set(state.get('selected_model_members',[]));after=set(cells)&permitted
    state['selected_model_members']=sorted(after)
    state['member_matrix_event_id']=event_id
    added=after-before
    if added:
        state['member_band']=True;state['member_median']=True
        if not state.get('selected_band_ranges'):state['selected_band_ranges']=['P5–P95','P10–P90','P25–P75']
        state['member_retry_models']=sorted({value.split('|',1)[0] for value in added})
    return True


def selected(state):
    return {model:[value.split('|',1)[1] for value in state.get('selected_model_members',[]) if value.startswith(model+'|')]
            for model in ENSEMBLES}


def descriptor(state,caps):
    numbers=sorted({member for cap in caps.values() for member in cap['ids'] if member.isdigit()},key=int)
    return {'models':[{'id':m,'label':backend.MODELS[m],'issue':caps[m]['issue'],'provisional':caps[m]['provisional']} for m in ENSEMBLES],
            'members':['control',*numbers],
            'available':sorted(cell(m,member) for m,cap in caps.items() for member in cap['ids']),
            'selected':state.get('selected_model_members',[]),'epoch':state['member_matrix_epoch']}
