"""Interactive ensemble risk tab; rendering performs no MetDesk retrieval."""
from copy import deepcopy
from datetime import date,datetime,timedelta
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
import backend,charts,country_view,temperature
import ensemble_risk as risk

RUN_COLORS={'Current':'#2563eb','Reference':'#f97316'}
TENOR_ORDER=('Bal-Wk','WE','Wk+1','WE+1','Wk+2')

def tenor_products(source):
    by_name={p['label']:p for p in risk.periods(source,'Tenors')}
    return [by_name[name] for name in TENOR_ORDER if name in by_name]

def side_results(current,reference,scopes,thresholds,products):
    """Keep columns independent even when the same scope is selected twice."""
    return [risk.compare(current,reference,scope,products,threshold) for scope,threshold in zip(scopes,thresholds)]

def fan_chart(rows,unit,day,reference_rows=None,current_feed=None,reference_feed=None,scope=None,show_members=False):
    fig=go.Figure();x=[r['start'] for r in rows]
    groups=[('Current',rows,current_feed)]
    if reference_rows is not None and any(r['available'] for r in reference_rows):groups.append(('Reference',reference_rows,reference_feed))
    for role,group,feed in groups:
        issue=feed['issue'] if feed else (group[0]['issue'] if group else None)
        color=RUN_COLORS[role];dash='solid' if role=='Current' else 'dash'
        label=role+' '+charts.legend_run_id(issue)
        if show_members and feed and scope:
            pop=feed['populations'].get(scope,{})
            by_date={d:i for i,d in enumerate(feed['dates'])}
            for member in feed['ids']:
                values=pop.get(member,[])
                y=[values[by_date[d]] if d in by_date and len(values)==len(feed['dates']) and row['available'] else None for d,row in zip(x,group)]
                fig.add_scatter(x=x,y=y,mode='lines',name=label+' · member '+member,
                    legendgroup=role+'-members',showlegend=False,opacity=.2,connectgaps=False,
                    line={'color':color,'width':.8,'dash':dash},
                    meta={'role':role,'issue':issue,'member':member},
                    hovertemplate='%{x}<br>'+role+' member '+member+': %{y:.2f} '+unit+'<br>Issue: '+str(issue)+'<extra></extra>')
        custom=[[issue,r['complete'],r['expected']] for r in group]
        hover='%{x}<br>'+label+' %{y:.2f} '+unit+'<br>Issue: %{customdata[0]}<br>Members: %{customdata[1]}/%{customdata[2]}<extra></extra>'
        fig.add_scatter(x=x,y=[r['p10'] for r in group],mode='lines',line={'width':0},name=label+' P10',legendgroup=role+'-band',showlegend=False,connectgaps=False,customdata=custom,hovertemplate=hover)
        fig.add_scatter(x=x,y=[r['p90'] for r in group],mode='lines',line={'width':0},fill='tonexty',fillcolor='rgba(37,99,235,.13)' if role=='Current' else 'rgba(249,115,22,.13)',name=label+' P10–P90',legendgroup=role+'-band',connectgaps=False,customdata=custom,hovertemplate=hover)
        fig.add_scatter(x=x,y=[r['p50'] for r in group],mode='lines',line={'color':color,'width':3,'dash':dash},name=label+' P50',connectgaps=False,customdata=custom,hovertemplate=hover,meta={'role':role,'issue':issue,'statistic':'p50'})
    fig.add_scatter(x=x,y=[r['normal'] for r in rows],mode='lines',line={'color':'#475569','width':2.5},name='Seasonal norm',connectgaps=False)
    fig.update_xaxes(**charts.daily_axis(x,day.isoformat()))
    fig.update_layout(height=275,margin={'l':36,'r':8,'t':58,'b':42},yaxis_title=unit,
        paper_bgcolor='white',plot_bgcolor='white',legend={'orientation':'h','y':1.03,'yanchor':'bottom','font':{'size':9}},font={'size':10})
    charts.calendar_background(fig,day.isoformat(),product_labels=False)
    return fig

def smooth_distributions(selected,reference_selected,unit):
    """Shared-bandwidth Gaussian display density; empirical odds stay unchanged.

    The bandwidth/grid are common to both runs, including flat/small samples.
    Generation support is nonnegative; normalise displayed curves on that grid.
    This is a visual approximation, never an extra member or a forecast tail.
    """
    rows=[r for r in (selected,reference_selected) if r and r['available']]
    if not rows:return np.array([]),[],None
    pooled=np.asarray([v for row in rows for v in row['values']],dtype=float)
    scale=float(np.std(pooled))
    typical=max(float(np.max(np.abs(pooled))),1.)
    bandwidth=max(1.06*scale*max(len(r['values']) for r in rows)**(-.2),typical*.01,.03)
    lower=float(pooled.min())-4*bandwidth;upper=float(pooled.max())+4*bandwidth
    if unit=='GW':lower=max(0.,lower)
    x=np.linspace(lower,upper,256);curves=[]
    for row in rows:
        z=(x[:,None]-np.asarray(row['values'])[None,:])/bandwidth
        y=np.exp(-.5*z*z).mean(axis=1)/(bandwidth*np.sqrt(2*np.pi))
        area=float(np.sum((y[1:]+y[:-1])*.5*np.diff(x)))
        curves.append(y/area if area else y)
    return x,curves,bandwidth

def distribution_chart(selected,reference_selected,unit):
    """Soft density curves for independent within-run member-period means."""
    fig=go.Figure();x,curves,bandwidth=smooth_distributions(selected,reference_selected,unit)
    if selected['available'] and reference_selected and reference_selected['available']:
        for statistic in ('p5','p95'):
            current_value,reference_value=selected[statistic],reference_selected[statistic]
            if current_value!=reference_value:
                blue=(current_value>reference_value) if statistic=='p95' else (current_value<reference_value)
                fig.add_vrect(x0=min(current_value,reference_value),x1=max(current_value,reference_value),
                    fillcolor='rgba(37,99,235,.16)' if blue else 'rgba(249,115,22,.16)',
                    line_width=0,layer='below',name=statistic.upper()+' shift')
    curve_index=0
    for role,row in (('Current',selected),('Reference',reference_selected)):
        if row is None or not row['available']:continue
        fig.add_scatter(x=x,y=curves[curve_index],mode='lines',fill='tozeroy',
            line={'color':RUN_COLORS[role],'width':3,'shape':'spline','dash':'solid' if role=='Current' else 'dash'},
            fillcolor='rgba(37,99,235,.12)' if role=='Current' else 'rgba(249,115,22,.12)',
            name=role+' '+charts.legend_run_id(row['issue'])+f' (n={row["expected"]})',
            meta={'role':role,'issue':row['issue'],'n':row['expected'],'bandwidth':bandwidth,'display':'Smoothed density'},
            hovertemplate=role+' '+str(row['issue'])+'<br>'+unit+': %{x:.2f}<br>Smoothed density: %{y:.3f}<extra></extra>')
        curve_index+=1
        for statistic,dash in (('p5','dot'),('p50','solid' if role=='Current' else 'dash'),('p95','dot')):
            fig.add_vline(x=row[statistic],line_color=RUN_COLORS[role],line_dash=dash,line_width=2.5 if statistic=='p50' else 1.3)
            fig.add_annotation(x=row[statistic],xref='x',y=1.21 if role=='Current' else 1.07,yref='paper',
                text=statistic.upper()+' '+f'{row[statistic]:.1f}',showarrow=False,
                xanchor='center',yanchor='bottom',yshift=0,
                font={'color':RUN_COLORS[role],'size':10})
    if selected['normal'] is not None:
        fig.add_vline(x=selected['normal'],line_color='#475569',name='Normal',showlegend=True)
    peak=max((float(max(y)) for y in curves),default=1.)
    fig.update_layout(title={'text':selected['label']+(' covered' if selected.get('partial') else '')+' · member-period distributions',
            'x':0,'xanchor':'left','y':.99,'yanchor':'top','font':{'size':13}},
        height=270,xaxis_title=unit,yaxis_title='Density (1/'+unit+')',
        margin={'l':46,'r':14,'t':104,'b':40},font={'size':10},paper_bgcolor='white',plot_bgcolor='white',
        legend={'orientation':'h','x':0,'xanchor':'left','y':1.45,'yanchor':'bottom','font':{'size':10}},
        yaxis={'range':[0,peak*1.05]})
    if not fig.data:
        fig.add_annotation(text='Full-tenor member coverage unavailable for both runs',xref='paper',yref='paper',x=.5,y=.5,showarrow=False,font={'size':12,'color':'#64748b'})
    return fig

def member_period_rows(current,reference,scope,period):
    """Display supplier labels side by side, without a paired-member delta."""
    a,_=risk.distribution(current,scope,period['dates'])
    b,_=risk.distribution(reference,scope,period['dates']) if reference else ({},0)
    ids=sorted(set(current['ids'])|set(reference['ids'] if reference else []),key=lambda m:(int(m),m))
    return [{'Member ID':m,'Current '+charts.run_id(current['issue']):a.get(m),
        **({'Reference '+charts.run_id(reference['issue']):b.get(m)} if reference else {})} for m in ids]

PROBABILITY_VIEWS=('Change vs reference (pp)','Current probabilities (%)','Reference probabilities (%)')

def probability_chart(rows,display='Current probabilities (%)',reference_rows=None):
    if display not in PROBABILITY_VIEWS:raise ValueError('Unknown probability display')
    delta=display==PROBABILITY_VIEWS[0]
    keys=('deltaBelowP5','deltaAboveP95','deltaBelowNormal','deltaAboveNormal') if delta else ('belowP5','aboveP95','belowNormal','aboveNormal')
    labels=('Below reference P5','Above reference P95','Below normal','Above normal')
    source=reference_rows if display==PROBABILITY_VIEWS[2] else rows
    values=[[r.get(k) for r in source] if source is not None else [None]*len(rows) for k in keys]
    text=[[(('0.0' if round(v,1)==0 else f'{v:+.1f}') if delta else f'{v:.0f}%') if v is not None else '' for v in group] for group in values]
    colors=([[0,'#2563eb'],[.5,'#f8fafc'],[1,'#f97316']] if delta else [[0,'#eff6ff'],[.5,'#60a5fa'],[1,'#1e3a8a']])
    custom=[[[r['issue'],r.get('referenceIssue'),r['start'],r['end'],r.get('comparisonStatus','')] for r in rows] for _ in keys]
    hover=('%{x}<br>Δ P(%{y}): %{z:+.1f} pp<br>Current: %{customdata[0]}<br>Reference: %{customdata[1]}<br>Dates: %{customdata[2]}–%{customdata[3]}<extra></extra>' if delta
        else '%{x}<br>%{y}: %{z:.1f}%<extra></extra>')
    fig=go.Figure(go.Heatmap(x=[r['label'] for r in rows],y=labels,z=values,text=text,
        zmin=-100 if delta else 0,zmax=100,zmid=0 if delta else None,colorscale=colors,
        colorbar={'title':'Δ pp' if delta else '%'},customdata=custom,hoverongaps=False,hovertemplate=hover,
        texttemplate='%{text}',textfont={'size':9 if delta else 10},xgap=2,ygap=3))
    fig.update_layout(height=205,margin={'l':105,'r':12,'t':8,'b':48},font={'size':10},paper_bgcolor='white',plot_bgcolor='white')
    fig.update_xaxes(type='category',tickmode='array',tickvals=[r['label'] for r in rows],
        ticktext=[f'{date.fromisoformat(r["start"]).day} {date.fromisoformat(r["start"]):%b}' if r['label']==r['start'] else r['label'] for r in rows])
    return fig

def table_rows(rows,unit):
    return [{'Period':r['label'],'From':r['start'],'To':r['end'],'Members':f'{r["complete"]}/{r["expected"]}',
        **{key+' '+unit:r[field] for key,field in (('P5','p5'),('P50','p50'),('P95','p95'),('Normal','normal'))},
        'Below reference P5 %':r['belowP5'],'Above reference P95 %':r['aboveP95'],
        'Below normal %':r['belowNormal'],'Above normal %':r['aboveNormal'],
        'Reference P5 bound '+unit:r['referenceP5'],'Reference P95 bound '+unit:r['referenceP95'],
        'Reference below P5 %':r['referenceBelowP5'],'Reference above P95 %':r['referenceAboveP95'],
        'Δ below reference P5 pp':r['deltaBelowP5'],'Δ above reference P95 pp':r['deltaAboveP95'],
        'Δ below normal pp':r['deltaBelowNormal'],'Δ above normal pp':r['deltaAboveNormal'],
        'Coverage':r['status'],'Run comparison':r['comparisonStatus']} for r in rows]

def retrieved_label(value):
    if not value:return 'unavailable'
    try:return datetime.fromisoformat(str(value).replace('Z','+00:00')).strftime('%d %b %H:%M UTC')
    except (TypeError,ValueError):return str(value)

def default_runs(day,issues):
    today=day.isoformat()+'T00:00:00Z'
    previous=day-timedelta(days=1)
    while previous.weekday()>=5:previous-=timedelta(days=1)
    prior=previous.isoformat()+'T00:00:00Z'
    return (today if today in issues else None,prior if prior in issues else None)

def run(day,shared,payloads,combined=None):
    st.markdown('### Ensemble Risk & Probability')
    st.caption('Descriptive ensemble member shares — not calibrated event, scarcity or price probabilities. Control excluded; no cross-model pooling or forecast stitching.')
    metrics=[m for m in risk.METRICS if m!='renewables']
    if st.session_state.get('risk_metric') not in metrics:st.session_state['risk_metric']='wind'
    metric_col,model_col,run_col,reference_col=st.columns(4,gap='small')
    with metric_col:
        metric=st.selectbox('Metric',metrics,format_func=risk.METRICS.get,key='risk_metric')
    allowed=('eceps',) if metric=='temperature' else risk.MODELS
    # Display selectors use cached exact runs, not a network request or a
    # dependency on the main chart's currently checked cells.
    if metric=='temperature':
        with temperature.LOCK:source=deepcopy(temperature.CACHE.get(day.isoformat()))
        choices=['eceps|'+i for i in (source or {}).get('runs',{})]
    else:
        source=payloads.get(metric)
        choices=[m+'|'+i for i,r in (source or {}).get('runHistory',{}).get('runs',{}).items()
            for m in allowed if r['models'].get(m,{}).get('issue')==i]
    models=[m for m in allowed if any(v.startswith(m+'|') for v in choices)]
    if not models:
        st.info('No cached ensemble runs for this metric. Use an explicit refresh to load forecasts.');return
    if st.session_state.get('risk_model') not in models:st.session_state['risk_model']=models[0]
    with model_col:model=st.selectbox('Model',models,format_func=backend.MODELS.get,key='risk_model')
    issues=sorted((v.split('|',1)[1] for v in choices if v.startswith(model+'|')),reverse=True)
    defaults=default_runs(day,issues)
    defaults_signature=(2,day.isoformat(),metric,model,defaults)
    reset=st.session_state.get('risk_defaults_signature')!=defaults_signature
    if reset:
        st.session_state['risk_issue']=defaults[0] or ''
        st.session_state['risk_reference']=(defaults[1] or '') if defaults[0] else ''
        st.session_state['risk_defaults_signature']=defaults_signature
    if st.session_state.get('risk_issue') not in issues:st.session_state['risk_issue']=''
    # None is Streamlit's "no widget selection" sentinel; do not use it as an
    # option value, or selecting it can unexpectedly select the first issue.
    current_options=issues+['']
    with run_col:issue=st.selectbox('Run',current_options,format_func=lambda i:charts.legend_run_id(i) if i else 'Today 0z unavailable — select cached run',key='risk_issue')
    earlier=[i for i in issues if issue and i<issue]
    options=earlier+['']
    signature=(2,metric,model,issue,tuple(earlier))
    if st.session_state.get('risk_reference_signature')!=signature:
        st.session_state['risk_reference']=defaults[1] if defaults[1] in earlier else ''
        st.session_state['risk_reference_signature']=signature
    if st.session_state.get('risk_reference') not in options:st.session_state['risk_reference']=''
    with reference_col:reference_issue=st.selectbox('Comparison run',options,format_func=lambda i:charts.legend_run_id(i) if i else 'No comparison',key='risk_reference') or None
    if st.session_state.get('risk_period_defaults_version')!=2:
        st.session_state['risk_period']='Tenors';st.session_state['risk_period_defaults_version']=2
    mode=st.radio('Risk period',('Tenors','Daily'),horizontal=True,key='risk_period')
    unit='°C' if metric=='temperature' else 'GW'
    scopes=(shared['left'],shared['right'])
    if st.session_state.get('risk_member_defaults_version')!=1:
        st.session_state['risk_show_members']=False
        st.session_state['risk_member_defaults_version']=1
    show_members=st.toggle('Show individual members from both runs',value=False,key='risk_show_members')
    if not issue:st.info('Today’s 0z is not cached. Select another exact run explicitly, or refresh EC ENS.');return
    if metric=='temperature':
        feed=lambda i:risk.temperature_feed(source,model,i)
    else:
        feed=lambda i:risk.generation_feed(source,model,i)
    if not source:
        st.info('No '+risk.METRICS[metric]+' inputs cached for this report date. Use the existing shared refresh when ready; this tab does not download forecasts.');return
    current=feed(issue);reference=feed(reference_issue) if reference_issue else None
    if not current['ids']:
        st.info('No audited members cached for this exact model/run. Refresh from MetDesk loads members for the latest and previous working-day 0z runs. No fallback to another run.');
        st.caption(current['audit']['note']);return
    if len(current['ids'])<10:st.caption('Small cached ensemble: '+str(len(current['ids']))+' members. Shares are coarse and spread may be unrepresentative; this is not a calibrated confidence estimate.')
    if reference and not reference['ids']:
        st.info('No audited members cached for the selected comparison run. Current-run results are shown, but probability changes stay blank. Refresh from MetDesk loads members for the latest and previous working-day 0z runs; check any availability/quota warnings if this run remains missing.')
    products=risk.periods(source,mode);daily_products=risk.periods(source,'Daily');tenors=tenor_products(source)
    pairs=[risk.tail_compare(current,reference,scope,products) for scope in scopes]
    distribution_periods=[risk.distribution_products(current,reference,scope,tenors) for scope in scopes]
    tenor_pairs=[risk.tail_compare(current,reference,scope,periods) for scope,periods in zip(scopes,distribution_periods)]
    for index,(column,scope) in enumerate(zip(st.columns(2,gap='small'),scopes)):
        with column:
            st.markdown('#### '+country_view.label(scope))
            rows,ref_rows=pairs[index];tenor_rows,ref_tenors=tenor_pairs[index]
            run_caption='Current '+charts.legend_run_id(issue)+' · '+str(len(current['ids']))+' members · retrieved '+retrieved_label(current['retrievedAt'])
            if reference:run_caption+=' | Reference '+charts.legend_run_id(reference_issue)+' · '+str(len(reference['ids']))+' members · retrieved '+retrieved_label(reference['retrievedAt'])
            st.caption(run_caption)
            daily=risk.compare(current,None,scope,daily_products,0.)
            reference_daily=risk.compare(reference,None,scope,daily_products,0.) if reference else None
            st.markdown('**Daily members & ensemble ranges · current vs reference**')
            st.plotly_chart(fan_chart(daily,unit,day,reference_daily,current,reference,scope,show_members),width='stretch',key='risk-fan-'+str(index))
            period_label='Daily' if mode=='Daily' else 'Tenor'
            st.markdown('**Current-run '+period_label.lower()+' tail probabilities (%)**')
            st.plotly_chart(probability_chart(rows,PROBABILITY_VIEWS[1],ref_rows),width='stretch',key='risk-probabilities-'+str(index))
            st.markdown('**'+period_label+' probability changes · current − reference (pp)**')
            if not any(r['deltaBelowP5'] is not None for r in rows):
                st.caption('No comparable current/reference population for these periods. Changes remain blank; current probabilities remain visible above.')
            st.plotly_chart(probability_chart(rows,PROBABILITY_VIEWS[0],ref_rows),width='stretch',key='risk-probability-changes-'+str(index))
            frame=pd.DataFrame(table_rows(rows,unit))
            if ref_rows is not None:
                frame['Reference members']=[f'{r["complete"]}/{r["expected"]}' for r in ref_rows]
                for label,field in (('P5','p5'),('P50','p50'),('P95','p95')):
                    frame['Reference '+label+' '+unit]=[r[field] for r in ref_rows]
            config={name:st.column_config.NumberColumn(name,format='%.1f') for name in frame.select_dtypes(include='number').columns}
            config['Period']=st.column_config.TextColumn('Period',pinned=True)
            st.dataframe(frame.style.format(precision=1,na_rep=''),hide_index=True,width='stretch',height=min(440,36*(len(frame)+1)),column_config=config)
            st.markdown('**Member-period distributions · all tenors**')
            for position,tenor_row in enumerate(tenor_rows):
                ref_tenor=ref_tenors[position] if ref_tenors is not None else None
                st.caption(tenor_row['label']+(' covered' if tenor_row.get('partial') else '')+' · '+tenor_row['start']+' – '+tenor_row['end'])
                if tenor_row.get('partial'):
                    st.caption(str(len(tenor_row['dates']))+' covered day(s) of '+tenor_row['fullStart']+' – '+tenor_row['fullEnd']+'. Longest complete contiguous native window; no issue stitching. Not a full-week distribution.')
                st.plotly_chart(distribution_chart(tenor_row,ref_tenor,unit),width='stretch',key='risk-distribution-'+str(index)+'-'+tenor_row['label'])
            with st.expander('Member-period values · current vs reference'):
                st.caption('Supplier member IDs are labels within each run, not matched physical scenarios across runs. Values below are shown by label only; no paired-member change is calculated. Each value requires that member to cover every date of this period, even when the full population is incomplete.')
                records=[]
                for period in tenor_rows:
                    records.extend({**r,'Period':period['label'],'From':period['start'],'To':period['end'],'Partial':bool(period.get('partial'))} for r in member_period_rows(current,reference,scope,period))
                member_frame=pd.DataFrame(records)
                member_config={col:st.column_config.NumberColumn(col,format='%.2f') for col in member_frame.columns if col.startswith(('Current ','Reference '))}
                st.dataframe(member_frame,hide_index=True,width='stretch',column_config=member_config)
                member_export=member_frame.assign(Scope=scope,Metric=metric,Model=model,Unit=unit,
                    CurrentIssue=issue,ReferenceIssue=reference_issue,CurrentRetrieved=current['retrievedAt'],ReferenceRetrieved=reference['retrievedAt'] if reference else None,
                    Interpretation='Independent within-run member labels; not paired scenarios')
                st.download_button('Download member comparison CSV',member_export.to_csv(index=False).encode(),file_name=f'ensemble_members_{metric}_{scope}.csv',mime='text/csv',key='risk-member-csv-'+str(index))
    with st.expander('Risk methodology & source audit'):
        st.json({'model':model,'currentIssue':issue,'currentRetrievedAt':current['retrievedAt'],
            'currentNumberedMemberIds':current['ids'],'referenceIssue':reference_issue,
            'referenceRetrievedAt':reference['retrievedAt'] if reference else None,
            'referenceNumberedMemberIds':reference['ids'] if reference else [],
            'tailBounds':'Comparison-run P5 and P95 on identical dates','unit':unit})
        st.write(current['audit']['note'])
        if reference:st.write('Reference: '+reference['audit']['note'])
        st.write(current['normNote'])
        if current.get('sourceRetrievals'):st.json(current['sourceRetrievals'])
        if current.get('componentAudits'):st.json(current['componentAudits'])
        st.caption('Percentiles use NumPy linear interpolation on complete member-period daily means. Tail bounds are reference-run P5/P95, not each run’s own quantiles. Changes require identical dates and audited member-ID sets; member labels are not paired scenario trajectories. Missing data stays blank. Full-contract probabilities require full coverage; covered Wk+2 distributions are dated explicitly.')
