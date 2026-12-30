"""Lazy member loading, deduplicated across ordinary Streamlit reruns."""
import backend
import history


def needs_members(data,issue,model):
    saved=history.member_run(data,issue,model)
    if not saved:return True
    source=data.get('runHistory',{}).get('runs',{}).get(issue,{}).get('models',{}).get(model,{})
    if source.get('issue')!=issue:return False
    countries=saved.get('countryMembers',{})
    required=[code for code in backend.DISPLAY_COUNTRIES
              if any(v is not None for v in source.get('countryRuns',{}).get(code,{}).get('values',[]))]
    for code in required:
        pop=countries.get(code,{})
        ids=[m for m in pop if m.isdigit()]
        if not ids:return True
        expected=source['countryRuns'][code]['values']
        if any(len(pop[m])!=len(data['dates']) or any(value is not None and pop[m][i] is None for i,value in enumerate(expected)) for m in ids):return True
    return False


def ensure(path,issue,enabled_models,attempts):
    """Returns a new snapshot path only after a real fetch. Never hides errors.

    attempts is session state keyed by mean-snapshot generation + issue/model,
    not by output filename, so a failed country cannot trigger a rerun loop.
    """
    current=path;data=backend.load_snapshot(path);messages=[]
    generation=data.get('runHistory',{}).get('completedAt',data['retrievedAt'])
    for model in enabled_models:
        if model not in backend.ENSEMBLE_KEYS:continue
        source=data.get('runHistory',{}).get('runs',{}).get(issue,{}).get('models',{}).get(model,{})
        if source.get('issue')!=issue or not any(v is not None for v in source.get('scopes',{}).get('UK',[])):
            messages.append(backend.MODELS[model]+' mean forecast unavailable for this issue; members not substituted.')
            continue
        if not needs_members(data,issue,model):continue
        key=model+'|'+issue+'|'+generation
        if key in attempts:
            messages.append(attempts[key]);continue
        try:
            attempts[key]=backend.MODELS[model]+' member retrieval already attempted for this snapshot; switch its members toggle off/on to retry.'
            current=history.collect_members(current,[issue],model=model)
            data=backend.load_snapshot(current)
            if needs_members(data,issue,model):
                attempts[key]=backend.MODELS[model]+' member coverage remains incomplete; unavailable countries stay blank. Switch off/on to retry.'
                messages.append(attempts[key])
        except Exception as exc:
            attempts[key]=backend.MODELS[model]+' member retrieval failed ('+type(exc).__name__+'); no old issue or other model substituted. Switch off/on to retry.'
            messages.append(attempts[key])
    return current,messages


def clear_reenabled_attempts(attempts,enabled,last_enabled):
    for model in set(enabled)-set(last_enabled):
        for key in list(attempts):
            if key.startswith(model+'|'):del attempts[key]
