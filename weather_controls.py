"""One cached-data-only control surface for wind, solar and temperatures."""
from copy import deepcopy
from datetime import date,timedelta
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import backend,temperature,run_matrix,member_matrix

matrix=components.declare_component('metdesk_shared_weather_runs',path=str(backend.APP_DIR/'matrix_frontend'))
members_matrix=components.declare_component('metdesk_shared_weather_members_v2',path=str(backend.APP_DIR/'member_matrix_frontend'))

def catalog(day,payloads,temp):
    """Union availability only; physical forecast arrays never cross metrics."""
    records={};empty={'issue':None,'countryRuns':{},'scopes':{'UK':[],'NWE':[]}}
    for data in payloads.values():
        for issue,record in data.get('runHistory',{}).get('runs',{}).items():
            target=records.setdefault(issue,{'models':{m:deepcopy(empty) for m in backend.MODELS}})
            for model,run in record['models'].items():
                if not target['models'][model]['issue'] and run.get('issue') and any(v is not None for vals in run.get('scopes',{}).values() for v in vals):target['models'][model]=deepcopy(run)
    for issue,run in (temp or {}).get('runs',{}).items():
        if not any(v is not None for pop in run['countries'].values() for v in pop.get('mean',[])):continue
        target=records.setdefault(issue,{'models':{m:deepcopy(empty) for m in backend.MODELS}})
        if not target['models']['eceps']['issue']:
            target['models']['eceps']={'issue':issue,'countryRuns':{},'scopes':{'UK':[1.],'NWE':[]}}
    result={'date':day.isoformat(),'runHistory':{'runs':records,'issueDates':[(day-timedelta(days=i)).isoformat() for i in range(3,-1,-1)]}}
    for name in backend.ENSEMBLE_KEYS.values():
        for data in payloads.values():
            if data.get(name):result[name]=data[name];break
    return result

def scope_controls():
    a,b=st.columns(2,gap='small')
    with a:left=st.selectbox('Country view',list(backend.DISPLAY_COUNTRIES),format_func=backend.DISPLAY_COUNTRIES.get,key='country_choice')
    with b:right=st.selectbox('Region / country view',['NWE',*backend.DISPLAY_COUNTRIES],format_func=lambda c:'NWE ex-UK' if c=='NWE' else backend.DISPLAY_COUNTRIES[c],key='right_scope_choice')
    return left,right

def render(day,include_scope_selectors=True):
    payloads={};paths={}
    with st.sidebar.expander('Weather controls · Wind / Solar / Temperatures',expanded=True):
        with st.expander('Forecast cache',expanded=False):
            for metric in ('wind','solar'):
                prefix='' if metric=='wind' else 'solar_'
                choices=[p for p in backend.snapshots(metric) if p.name.startswith(metric+'_'+day.isoformat()+'_')]
                pending=st.session_state.pop(prefix+'pending_snapshot',None)
                choice=prefix+'snapshot_choice'
                if pending:st.session_state[choice]=Path(pending)
                if choices and st.session_state.get(choice) not in choices:st.session_state[choice]=choices[0]
                if choices:
                    paths[metric]=st.selectbox('Cached '+metric+' retrieval',choices,format_func=lambda p:p.stem,key=choice)
                    payloads[metric]=backend.load_snapshot(paths[metric])
        with temperature.LOCK:temp=deepcopy(temperature.CACHE.get(day.isoformat()))
        available=catalog(day,payloads,temp)
        state=st.session_state
        reset_wind=state.pop('reset_runs_on_load',False);reset_solar=state.pop('solar_reset_runs_on_load',False)
        has_data=bool(run_matrix.available(available))
        if (state.get('matrix_report_date')!=day.isoformat() or 'selected_model_runs' not in state
                or reset_wind or reset_solar or (has_data and not state.get('weather_catalog_had_data',False))):
            run_matrix.reset(state,available)
        if state.get('late_pair_defaults_version')!=1:
            old=state.get('selected_model_runs',[])
            chosen=run_matrix.prefer_late_pair(available,old)
            if chosen!=old:
                state['selected_model_runs']=chosen;state['matrix_epoch']=state.get('matrix_epoch',0)+1
                state['matrix_event_id']=None
            state['late_pair_defaults_version']=1
        state['weather_catalog_had_data']=has_data
        state.setdefault('matrix_epoch',1)
        st.subheader('Models × forecast runs')
        event=matrix(**run_matrix.descriptor(available,state),key='weather_selection_matrix',default=None)
        if run_matrix.apply_event(state,available,event):st.rerun()
        st.subheader('Advanced × forecast runs')
        caps,removed=member_matrix.sync(state,available)
        event=members_matrix(**member_matrix.descriptor(state,caps),key='weather_selection_members',default=None)
        if member_matrix.apply_event(state,caps,event):st.rerun()
        spread=st.toggle('Percentile bands',key='member_band')
        members=st.toggle('Members',key='member_curves')
        median=st.toggle('P50 median',key='member_median')
        options={'P5–P95':(5,95),'P10–P90':(10,90),'P25–P75':(25,75)}
        ranges=st.multiselect('Shaded member ranges',list(options),key='selected_band_ranges',disabled=not spread)
        if include_scope_selectors:left,right=scope_controls()
        else:left=right=None
        revisions=st.toggle('Tenor revisions',value=True,key='country_show_revisions')
        levels=st.toggle('Tenor levels',value=False,key='country_show_levels')
    return {'cells':list(state.get('selected_model_runs',[])),'member_runs':list(state.get('selected_member_runs',[])),
            'spread':spread,'median':median,'members':members,'bands':[options[r] for r in ranges],
            'left':left,'right':right,'revisions':revisions,'levels':levels},payloads,paths

def generation_selection(data,settings):
    return run_matrix.selected(data,settings['cells'])

def member_lines_enabled(settings,issue,selected_issues):
    """One display switch: all members of all selected Advanced runs."""
    if issue not in selected_issues:return False
    return bool(settings.get('members'))

def temperature_selection(data,settings):
    selected={value.split('|',1)[1] for value in settings['cells'] if value.startswith('eceps|')}
    picks=sorted(selected&set(data['runs']))
    overlays=sorted({value.split('|',1)[1] for value in settings['member_runs'] if value.startswith('eceps|')} & set(picks))
    return picks,overlays
