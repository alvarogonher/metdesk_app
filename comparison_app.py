from copy import deepcopy
from datetime import date, datetime, timezone
import base64
from pathlib import Path
from zoneinfo import ZoneInfo

SCOPED_REFRESH_UI=True
LOCAL_RESTART_CACHE_UI=True
SEPARATE_FUELS_UI=True
WEATHER_ONLY_OVERVIEW=True
QUANTILE_RISK_UI=10
LAYOUT_POLISH_UI=2

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import backend
import charts
import history
import history_charts
import selected_comparison
import country_view
import ensemble
import gfs_ensemble
import member_loading
import run_matrix
import member_matrix
import combined_chart
import startup_refresh
import weather_refresh
import temperature
from view_state import NamespacedState
import summary_copy
import country_grid
import tenor_view
import model_revisions

selection_matrix=components.declare_component('metdesk_model_run_matrix',path=str(backend.APP_DIR/'matrix_frontend'))
selection_members=components.declare_component('metdesk_model_member_run_matrix_v2',path=str(backend.APP_DIR/'member_matrix_frontend'))
copyable_summary=components.declare_component('metdesk_copyable_summary_v2',path=str(backend.APP_DIR/'summary_frontend'))
compact_countries=components.declare_component('metdesk_country_grid_v21',path=country_grid.frontend_path())
solar_countries=components.declare_component('metdesk_solar_country_grid_v14',path=country_grid.frontend_path())
renewables_countries=components.declare_component('metdesk_renewables_country_grid_v12',path=country_grid.frontend_path())


def load(path, modified):
    return backend.load_snapshot(path)


def run_refresh(action):
    """Serialize manual refreshes with the daily all-model scheduled refresh."""
    import memory_store
    lock=memory_store.get()['refresh_lock']
    if not lock.acquire(blocking=False):
        st.warning('A weather refresh is already running, including the daily scheduled all-model refresh. Try again when it finishes.')
        return None
    try:
        return action()
    finally:
        lock.release()


def plot(item, data, key, height=365, show_legend=True):
    fig=go.Figure(deepcopy(item["figure"]))
    fig.update_layout(height=height,autosize=True,paper_bgcolor="rgba(0,0,0,0)",legend_bgcolor="rgba(0,0,0,0)",showlegend=show_legend)
    charts.calendar_background(fig,data["date"],True,True)
    if not show_legend:fig.update_layout(showlegend=False,margin_t=35)
    st.plotly_chart(fig,width="stretch",key=key,config={"displaylogo":False})


def flag_html(scope, label):
    name='uk' if scope in ('UK','GB_met_emb') else 'eu' if scope=='NWE' else scope.lower()
    image=base64.b64encode((backend.APP_DIR/'assets'/f'{name}.svg').read_bytes()).decode('ascii')
    title=backend.DISPLAY_COUNTRIES.get(scope,'UK' if scope=='UK' else 'NWE ex-UK')
    return f'<img class="flag" title="{title}" alt="{title} flag" src="data:image/svg+xml;base64,{image}"> '+label


def nwe_flags():
    return '<div class="basket-flags">'+''.join(flag_html(code,'') for code in backend.DISPLAY_COUNTRIES if code in backend.COUNTRIES)+'</div>'


def utc_label(value):
    if not value:return 'unavailable'
    return datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def latest_retrieval(payloads,temperature_time=None):
    values=[data.get('retrievedAt') for data in payloads.values()]+[temperature_time]
    return max((v for v in values if v),key=lambda v:datetime.fromisoformat(v.replace('Z','+00:00'))) if any(values) else None


def display_issue(issue, model):
    return utc_label(issue) if model=='magma' else charts.run_id(issue)


def _as_date(value):
    if isinstance(value,datetime):return value.date()
    if isinstance(value,date):return value
    if isinstance(value,str):
        try:return date.fromisoformat(value[:10])
        except ValueError:return None
    return None


def cached_report_dates():
    dates=set()
    for metric in ('wind','solar'):
        for path in backend.snapshots(metric):
            parts=Path(path).name.split('_')
            if len(parts)<3 or parts[0]!=metric:continue
            parsed=_as_date(parts[1])
            if parsed:dates.add(parsed)
    with temperature.LOCK:
        for key in list(temperature.CACHE):
            parsed=_as_date(str(key))
            if parsed:dates.add(parsed)
    return dates


def report_dates(now=None):
    """Return the displayed cache date and the manual refresh target date.

    An internal weather_report_date override (tests / HTML export) pins both.
    Otherwise the newest cached report date is displayed, while an explicit
    manual refresh targets the current Europe/London report date.
    """
    current=now or datetime.now(timezone.utc)
    if current.tzinfo is None:current=current.replace(tzinfo=timezone.utc)
    today=current.astimezone(ZoneInfo('Europe/London')).date()
    override=_as_date(st.session_state.get('weather_report_date'))
    if override is not None:return override,override
    dates=cached_report_dates()
    return (max(dates) if dates else today),today


def run():
    st.set_page_config(page_title="MetDesk | Countries",page_icon="🌬️",layout="wide",initial_sidebar_state="expanded")
    st.markdown('''<style>
    [data-testid="stMainBlockContainer"]{padding:4rem .5rem .75rem!important;max-width:1800px!important}
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:.45rem}
    [data-testid="stSidebar"]{font-size:.86rem}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.3rem}
    [data-testid="stSidebar"] [data-testid="stHeading"]{padding-bottom:.45rem!important;margin-bottom:.2rem!important}
    [data-testid="stSidebar"] h3{font-size:1.08rem!important;font-weight:750;line-height:1.28!important;padding:.5rem 0 .25rem!important;margin:.55rem 0 0!important;border-top:2px solid #93c5fd;color:#1e3a8a}
    [data-testid="stCaptionContainer"]{font-size:.78rem;line-height:1.25}
    [data-testid="stMarkdownContainer"] p{font-size:.88rem;line-height:1.32}
    [data-testid="stMarkdownContainer"] li{font-size:.88rem;line-height:1.32}
    [data-testid="stMainBlockContainer"] h1{font-size:1.45rem!important;padding:.15rem 0!important;margin:0 0 .55rem!important}
    [data-testid="stMainBlockContainer"] h2{font-size:1.22rem!important;padding:.15rem 0!important;margin:0 0 .5rem!important}
    [data-testid="stMainBlockContainer"] h3{font-size:1.08rem!important;padding:.2rem 0!important;margin:0 0 .55rem!important}
    [data-testid="stMainBlockContainer"] h4{font-size:1rem!important;padding:.1rem 0!important;margin:0 0 .4rem!important}
    [data-testid="stTabs"] [data-testid="stTab"]{font-size:.88rem;padding:.3rem .55rem}
    [data-testid="stTabs"] [data-baseweb="tab-list"]{gap:.1rem}
    [data-testid="stExpander"] summary{font-size:.88rem}
    [data-testid="stWidgetLabel"] p{font-size:.84rem}
    [data-testid^="stBaseButton"],.stButton button,[data-testid="stDownloadButton"] button{min-height:1.65rem;padding:.15rem .55rem;font-size:.82rem}
    [data-testid="stDataFrame"]{font-size:.8rem}
    .region{padding:5px 8px;border-radius:6px;font-size:1.05rem;font-weight:700;margin:0 0 6px;display:flex;align-items:center;gap:6px}
    .flag{width:28px;height:19px;object-fit:contain;vertical-align:middle;border:1px solid #cbd5e1}
    .scope-row{display:flex;align-items:center;gap:6px;font-size:.82rem;margin:2px 0 12px}
    .summary-scope-title{display:flex;align-items:center;gap:6px;margin:2px 0 12px;font-size:.82rem;font-weight:700;line-height:1.2}
    .section-title{margin:0 0 12px;font-size:.95rem;font-weight:700;line-height:1.25;color:#172033}
    .uk{border-left:5px solid #2563eb;background:#eff6ff;color:#1e3a8a}
    .nwe{border-left:5px solid #2563eb;background:#eff6ff;color:#1e3a8a}
    .st-key-region_uk_frame{background:#f8fbff;border-color:#93c5fd!important}
    .st-key-region_nwe_frame{background:#f8fbff;border-color:#93c5fd!important}
    .st-key-country_summaries,.st-key-solar_country_summaries,.st-key-renewables_country_summaries,.st-key-temperature_summaries{background:#f8fbff;border-color:#bfdbfe!important}
    .st-key-country_revision_table{gap:.25rem!important;margin-top:-.5rem}
    .compact-summary{margin:0 0 6px;line-height:1.24;font-size:.82rem}
    .summary-line{margin:0;padding:1px 0}
    .basket-flags{display:flex;gap:5px;align-items:center;margin:-3px 0 6px;flex-wrap:wrap;min-height:16px}
    .basket-flags .flag{width:22px;height:15px}
    .country-card{font-size:.86rem}
    </style>''',unsafe_allow_html=True)
    st.markdown('### Weather, runs & revisions')
    with st.sidebar:
        st.markdown('**Weather refresh · wind + solar + temperatures**')
        refresh_date,target_date=report_dates()
        ec_refresh=st.button('Refresh EC ENS only',type='primary',key='refresh_ec_ens',width='stretch')
        all_refresh=st.button('Refresh all models',key='refresh_wind',width='stretch')
        if ec_refresh or all_refresh:
            st.session_state['weather_download_scope']='ec_ens' if ec_refresh else 'all'
            initial_load=not st.session_state.get('weather_catalog_had_data',False) or st.session_state.get('matrix_report_date')!=target_date.isoformat()
            def collect_refresh():
                with st.spinner('Collecting '+('EC ENS only' if ec_refresh else 'all models')+' · core wind, solar and temperatures first, then members…'):
                    return weather_refresh.collect(target_date,
                        wind_members=st.session_state.get('selected_member_runs',[]),
                        temperature_members=[v.split('|',1)[1] for v in st.session_state.get('selected_member_runs',[]) if v.startswith('eceps|')],
                        solar_members=st.session_state.get('selected_member_runs',[]),
                        models=('eceps',) if ec_refresh else None)
            outcome=run_refresh(collect_refresh)
            if outcome is not None:
                st.session_state['weather_refresh_result']=outcome
                if outcome['results']['wind']['ok']:
                    st.session_state['pending_snapshot']=outcome['results']['wind']['path']
                    if initial_load:
                        st.session_state['reset_runs_on_load']=True
                        st.session_state['advanced_reset_pending']=True
                if outcome['results']['temperature']['ok']:st.session_state.pop('temperature_signature',None)
                if outcome['results']['solar']['ok']:
                    st.session_state['solar_pending_snapshot']=outcome['results']['solar']['path']
                    if initial_load:
                        st.session_state['solar_reset_runs_on_load']=True
                st.rerun()
        if st.button('Load remaining members',key='resume_weather_members',width='stretch'):
            import request_cache
            if not request_cache.can_request():
                st.warning('Requests remain paused until '+request_cache.budget_status()['clockHourResetUTC']+'. No download was started.')
            else:
                def resume_refresh():
                    with st.spinner('Loading remaining member populations from cached runs; core forecasts are not refreshed…'):
                        return weather_refresh.resume_members(refresh_date,models=('eceps',) if st.session_state.get('weather_download_scope','ec_ens')=='ec_ens' else None)
                outcome=run_refresh(resume_refresh)
                if outcome is not None:
                    st.session_state['weather_refresh_result']=outcome
                    for metric,prefix in (('wind',''),('solar','solar_')):
                        if outcome['results'][metric]['ok']:st.session_state[prefix+'pending_snapshot']=outcome['results'][metric]['path']
                    st.rerun()
        retrieval_status=st.container()
        outcome=st.session_state.get('weather_refresh_result')
        if outcome and (outcome['date']==target_date.isoformat()
                or (outcome.get('mode')=='members_only' and outcome['date']==refresh_date.isoformat())):
            for warning in outcome.get('cacheWarnings',[]):st.warning(warning)
            for name,result in outcome['results'].items():
                title={'wind':'Wind','solar':'Solar','temperature':'Temperature'}[name]
                if result['ok']:st.caption(title+(' member loading checked for ' if outcome.get('mode')=='members_only' else ' refreshed for ')+outcome['date']+'.')
                else:
                    if name=='temperature':
                        with temperature.LOCK:cached=outcome['date'] in temperature.CACHE
                    else:cached=any(p.name.startswith(name+'_'+outcome['date']+'_') for p in backend.snapshots(metric=name))
                    error_text=result['error']
                    if 'Local MetDesk request budget reached' in error_text:
                        import request_cache
                        status=request_cache.budget_status()
                        if status['pauseReason']=='not_paused':error_text='Previous refresh stopped under request/quota protection; that pause has now expired.'
                        else:error_text=str(request_cache.LocalBudgetExceeded('provider' if status['pauseReason']=='provider_quota' else 'local'))
                    st.error(error_text+'; '+('existing cached forecasts retained.' if cached else 'no validated core forecast has been loaded for this date.'))
                for warning in result.get('warnings',[]):st.warning(warning)
    import weather_controls
    shared,payloads,paths=weather_controls.render(refresh_date,include_scope_selectors=False)
    with retrieval_status:
        st.markdown('**Last retrieved · UTC**')
        with temperature.LOCK:temperature_time=temperature.CACHE.get(refresh_date.isoformat(),{}).get('retrievedAt')
        value=latest_retrieval(payloads,temperature_time)
        st.markdown('**'+(utc_label(value).removesuffix(' UTC') if value else 'Not loaded')+'**')
        shared['left'],shared['right']=weather_controls.scope_controls()
    with st.sidebar.expander('MetDesk API usage / safety',expanded=False):
        import request_cache
        st.caption('Local estimate for this app, across PowerGen and CWG; includes failed attempts. It is not the supplier account-wide meter. No requests are sent by opening this panel.')
        st.json(request_cache.budget_status())
        import metdesk_http
        st.json(metdesk_http.transport_status(backend.engine('run_weather')))
    with st.sidebar.expander('Restart cache',expanded=False):
        import local_cache
        cache_status=local_cache.status()
        st.caption('Persistent forecast checkpoints synced to the configured Databricks workspace cache folder, outside Git. Restoring does not contact MetDesk. Original timestamps and missing values are preserved; restored forecasts may be older than the newest provider run. Use explicit refresh for updates. One app server per cache directory.')
        st.json(cache_status)
        for warning in cache_status.get('warnings',[]):st.warning(warning)
        if cache_status['enabled'] and cache_status.get('restored'):
            st.caption('Restored local data; not a fresh retrieval. Last retrieved timestamps remain the original source times.')
    # Default st.tabs is client-side: remaining views mount once, switching tabs
    # neither reruns Python nor pulls forecasts/members from the supplier.
    overview_tab,wind_tab,solar_tab,temperature_tab,risk_tab=st.tabs(['Overview','Wind','Solar','Temperatures','Ensemble Risk & Probability'])
    with wind_tab:
        st.markdown('<div class="section-title">Wind · country charts</div>',unsafe_allow_html=True)
        wind_rendered=wind_view(refresh_date,shared=shared,payload=payloads.get('wind'),selected=paths.get('wind'))
    with solar_tab:
        st.markdown('<div class="section-title">Solar · country charts</div>',unsafe_allow_html=True)
        solar_rendered=wind_view(refresh_date,metric='solar',shared=shared,payload=payloads.get('solar'),selected=paths.get('solar'))
    with temperature_tab:
        st.markdown('<div class="section-title">Temperature · country charts</div>',unsafe_allow_html=True)
        import temperature_view
        temperature_rendered=temperature_view.run(refresh_date,shared=shared)
    with overview_tab:
        import overview_view
        overview_view.run(refresh_date,shared,{'wind':wind_rendered,'solar':solar_rendered,
            'temperature':temperature_rendered})
    with risk_tab:
        import ensemble_risk_view
        ensemble_risk_view.run(refresh_date,shared,payloads)


def wind_view(refresh_date,metric='wind',shared=None,payload=None,selected=None):
    title=metric.title();prefix=metric+'_' if metric!='wind' else ''
    state=NamespacedState(st.session_state,prefix) if prefix else st.session_state
    key=lambda name:prefix+name
    if payload is None:
        st.info('No '+metric+' forecasts cached on this server. Click Refresh from MetDesk to load current and historical runs. No saved files or S3 are required.');return
    selected_country=shared['left'];right_scope=shared['right']
    if not payload.get("runHistory"):
        st.info("Load history to enable 0z/6z/12z/18z comparisons for this cached retrieval.")
        if st.button("Load 3-day run history",key=key('refresh_history')):
            try:
                with st.spinner("Collecting exact multi-day runs…"):path=history.collect(selected)
                state["pending_snapshot"]=str(path);st.rerun()
            except Exception as exc:st.error(f"History failed ({type(exc).__name__}).")
        return
    payload=country_view.enrich(payload)
    usable=payload['runHistory']['runs']
    import weather_controls
    selected_sources=weather_controls.generation_selection(payload,shared)
    runs={issue:usable[issue] for issue in selected_sources};reference_runs={}
    models=[m for m in backend.MODELS if any(m in enabled for enabled in selected_sources.values())];reference_models=models
    plan=selected_comparison.build(payload,runs,reference_runs,models,reference_models,selected_sources=selected_sources)
    anchor=plan['anchor']
    if not anchor:st.info('No selected model/run is available for '+metric+'. Choose supported exact runs in Weather controls.');return
    ensemble_options={}
    if shared['spread'] or shared['median'] or shared['members']:
        for value in shared['member_runs']:
            em,member_issue=value.split('|',1)
            if em not in backend.ENSEMBLE_KEYS or em not in selected_sources.get(member_issue,set()):continue
            saved=history.member_run(payload,member_issue,em)
            if not saved:
                st.caption(backend.MODELS[em]+' '+charts.run_id(member_issue)+' '+metric+' members are not cached. Members load at refresh for the latest and previous working-day 0z runs; switching views never fetches them.');continue
            audit=ensemble.population_audit(payload,member_issue,em)
            ids=audit['ids']+(['control'] if any('control' in pop for pop in saved.get('countryMembers',{}).values()) else [])
            ensemble_options.setdefault(em,{'runs':{}})['runs'][member_issue]={'members':ids,'spread':shared['spread'],'bands':shared['bands'],'median':shared['median']}
        for options in ensemble_options.values():
            for issue,config in options['runs'].items():
                if not weather_controls.member_lines_enabled(shared,issue,options['runs']):config['members']=[]
    data=backend.view_for_cycle(payload,anchor[11:13] if anchor[11:13] in ("00","06") else "00")
    all_runs=plan['runs']
    if payload['runHistory']['warnings']:
        st.caption('Some archive requests failed. Verified exact-issue data already in memory are retained; missing data stay blank. Request details remain in the cached retrieval.')
    summary_rows={};summary_plans={}
    for scope in country_view.GRID_ORDER:
        summary_plan=selected_comparison.build(payload,runs,reference_runs,models,reference_models,scopes=(scope,),selected_sources=selected_sources)
        summary_plans[scope]=summary_plan
        summary_rows[scope]=selected_comparison.summary_lines(data,scope,summary_plan)
    divergence=summary_copy.divergence_row(summary_rows[selected_country],summary_rows[right_scope],
        country_view.label(selected_country),'NWE' if right_scope=='NWE' else country_view.label(right_scope))
    if divergence:summary_rows[selected_country]=summary_rows[selected_country]+[divergence]
    with st.container():
        with st.container(border=True,key=key('country_summaries')):
            st.markdown('**EC ENS '+(metric+' ' if metric!='wind' else '')+'summaries**')
            for column,region,summary_scope,summary_plan in zip(st.columns(2,gap='small'),('UK','NWE'),
                    (selected_country,right_scope),(summary_plans[selected_country],summary_plans[right_scope])):
                with column:
                    st.markdown('<div class="scope-row">'+flag_html(summary_scope,country_view.label(summary_scope))+'</div>',unsafe_allow_html=True)
                    if 'eceps' not in summary_plan['models']:
                        st.caption('Select an EC ENS forecast run to show its summary.')
                    else:
                        copyable_summary(**summary_copy.descriptor(selected_comparison.summary_heading(data,summary_plan,summary_scope),
                              summary_rows[summary_scope]),key=key('copy-summary-'+region),default=None)
        empty_messages={}
        if metric=='renewables':
            st.caption('Wind + solar · daily-average GW. NWE uses FR/DE/NL/BE/DK for both fuels; UK and Ireland excluded. A missing fuel or required country remains unavailable. Bands sum matching audited member IDs at the same model/issue before percentiles; the norm is the sum of separate supplier normals, not an official combined normal.')
        if metric=='solar':
            st.caption('Solar generation · PowerGen daily-average MW converted to GW, not CWG irradiance or a noon power snapshot. Chart colours match Wind models (EC ENS blue); summary arrows are green higher / red lower, tables retain orange sunnier / blue less sunny markers. NWE is the strict five-country FR/DE/NL/BE/DK sum; Ireland and UK excluded.')
            missing_countries=country_view.missing_nwe_constituents(payload,all_runs,selected_sources)
            regional_available=any(v is not None for issue,enabled in selected_sources.items() for model in enabled for v in all_runs[issue]['models'][model]['scopes'].get('NWE',[]))
            if missing_countries:
                missing_names=', '.join(backend.DISPLAY_COUNTRIES[c] for c in missing_countries)
                st.caption('NWE ex-UK '+('has incomplete selected-run coverage' if regional_available else 'is unavailable')+': solar data missing for '+missing_names+'. All five configured countries are required; missing values are not treated as zero.')
                if not regional_available:empty_messages['NWE']='NWE solar unavailable<br>Missing: '+missing_names+'<br>All five countries required'
        st.markdown('<div class="section-title">Countries · daily charts &amp; optional tenor panels</div>',unsafe_allow_html=True)
        country_show_revisions=shared['revisions'];country_show_levels=shared['levels']
        codes=list(country_view.GRID_ORDER)
        country_items={code:history_charts.daily_chart(data,code,models,runs,anchor,
            reference_models=reference_models,reference_runs=reference_runs,ensemble_options=ensemble_options,selection_map=selected_sources) for code in codes}
        notes={};country_revisions={};country_levels={};scope_plans={}
        for code in codes:
            scope_plan=summary_plans[code]
            scope_plans[code]=scope_plan
            scope_bars,missing_reference=selected_comparison.bars(data,code,scope_plan)
            country_revisions[code]=scope_bars['tenor-revisions']
            country_levels[code]=scope_bars['tenor-levels']
            notes[code]=country_view.missing_selected(data,all_runs,models,code,selection_map=selected_sources)+missing_reference
            for em in ensemble_options:
                for issue in ensemble_options[em]['runs']:
                    saved=history.member_run(payload,issue,em)
                    population=saved.get('scopes',{}).get('NWE',{}) if saved and code=='NWE' else saved.get('countryMembers',{}).get(code,{}) if saved else {}
                    if saved and not population:notes[code].append(backend.MODELS[em]+' '+charts.run_id(issue)+' members unavailable. No other model substituted.')
        country_component={'wind':compact_countries,'solar':solar_countries,'renewables':renewables_countries}[metric]
        rendered_cards=country_grid.cards(country_items,data,notes,revisions=country_revisions,levels=country_levels,empty_messages=empty_messages)
        country_component(cards=rendered_cards,
            show_revisions=country_show_revisions,show_levels=country_show_levels,key=key('compact-countries'),default=None)
        table_products=tenor_view.products(data,scope_plans)
        table=model_revisions.rows(data,scope_plans,table_products,numeric=True)
        frame=pd.DataFrame(table)
        with st.container(key=key('country_revision_table')):
            st.markdown('<div class="section-title">Models &amp; revisions · selected runs · GW</div>',unsafe_allow_html=True)
            if not frame.empty:
                style=model_revisions.styled(frame,[model_revisions.column(product) for product in table_products],metric=metric)
                st.dataframe(style,hide_index=True,width='stretch',height=min(700,35*(len(frame)+1)),
                    column_config={'Flag':st.column_config.ImageColumn('',width=40,pinned=True),
                                   'Country':st.column_config.TextColumn('Country',width=110,pinned=True)})
                st.caption(('Orange sunnier / blue less sunny' if metric=='solar' else 'Green + / red −')+' · zero white · missing neutral · one shared GW scale.')
                export=frame.drop(columns='Flag')
                if metric=='renewables':export=export.assign(**{'NWE definition':'FR/DE/NL/BE/DK; UK and Ireland excluded','Wind source retrieval':payload['sourceRetrievals']['wind'],'Solar source retrieval':payload['sourceRetrievals']['solar']})
                st.download_button('Download selected country/model revisions CSV',export.to_csv(index=False).encode(),
                    file_name=('metdesk_'+metric+'_country_model_revisions.csv' if metric!='wind' else 'metdesk_country_model_revisions.csv'),mime='text/csv',key=key('download-model-revisions'))
        if metric=='renewables':
            import renewables_view
            renewables_view.contributions(data,scope_plans,shared)
        if not payload.get('countryExtension'):
            st.info('Spain/Italy data are not in this older snapshot. Load the country extension or refresh from MetDesk.')
        if metric!='renewables' and st.button('Load / complete country coverage',key=key('refresh_countries')):
            try:
                with st.spinner('Fetching missing country runs and norms, without refreshing existing regional data…'):
                    path=country_view.collect(selected)
                state['pending_snapshot']=str(path);st.rerun()
            except Exception as exc:st.error(f'Country data unavailable ({type(exc).__name__}); no zero/older run substituted.')
        if payload.get('countryExtension',{}).get('warnings'):
            with st.expander('Country source warnings ('+str(len(payload['countryExtension']['warnings']))+')',expanded=False):
                st.text('\n'.join(payload['countryExtension']['warnings']))
        st.caption(('Renewables bands use matching audited Wind/Solar member IDs for the same issue; separate national percentiles are never added. ' if metric=='renewables' else 'Member bands use each country\'s own saved EC ENS / GFS ENS members for the selected issue only. ')+'Spain/Italy never enter NWE. Seasonal norm years remain supplier-unspecified.')
    summaries={}
    for scope in scope_plans:
        scope_plan=summary_plans[scope]
        if 'eceps' in scope_plan['models']:
            summaries[scope]=summary_copy.descriptor(selected_comparison.summary_heading(data,scope_plan,scope),
                summary_rows[scope])
    return {'metric':metric,'cards':rendered_cards,'summaries':summaries}
