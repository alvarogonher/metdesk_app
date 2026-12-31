"""Independent °C country dashboard, never a sum of national temperatures."""
from datetime import date,datetime,timezone
from copy import deepcopy
from zoneinfo import ZoneInfo
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components
import backend,charts,country_grid,country_view,run_matrix,selection,temperature as source,summary_copy
import temperature_table
import run_lines
import chart_style

grid=components.declare_component('metdesk_temperature_grid_v16',path=country_grid.frontend_path())
copyable_summary=components.declare_component('metdesk_temperature_summary_v2',path=str(backend.APP_DIR/'summary_frontend'))

def run(day,shared=None):
    import weather_controls
    if shared is None:shared,_,_=weather_controls.render(day)
    with source.LOCK:data=deepcopy(source.CACHE.get(day.isoformat()))
    if not data:st.info('Click Refresh from MetDesk to load wind and temperatures. No saved data or S3 is required.');return
    picks,overlays=weather_controls.temperature_selection(data,shared)
    bands=shared['spread'];median=shared['median'];members=shared['members']
    temperature_code=lambda code:{'GB_met_emb':'GB','BE':'BE_LU'}.get(code,code)
    left=temperature_code(shared['left']);right=temperature_code(shared['right'])
    if not picks:st.info('Select a temperature run.');return
    if (bands or median or members) and overlays:
        for issue in overlays:
            if issue not in picks or data['runs'][issue]['hasMembers']:continue
            st.caption('Temperature members for '+charts.run_id(issue)+' are not cached. Members load at refresh for the latest and previous working-day 0z runs; switching views never fetches them.')
    data=source.with_region(data)
    scope_summaries={country:source.summary(data,picks,country) for country in source.SCOPES}
    divergence=summary_copy.divergence_row(scope_summaries[left]['rows'],scope_summaries[right]['rows'],
        source.SCOPES[left],'NWE' if right=='NWE' else source.SCOPES[right],temperature=True)
    if divergence:scope_summaries[left]['rows']=scope_summaries[left]['rows']+[divergence]
    with st.container(border=True,key='temperature_summaries'):
        st.markdown('**EC ENS temperature summaries**')
        for index,(column,country) in enumerate(zip(st.columns(2,gap='small'),(left,right))):
            with column:
                code='GB_met_emb' if country=='GB' else 'BE' if country=='BE_LU' else country
                st.markdown('<div class="scope-row"><img class="flag" alt="'+source.SCOPES[country]+' flag" src="'+country_view.flag_source(code)+'"> '+source.SCOPES[country]+'</div>',unsafe_allow_html=True)
                summary=scope_summaries[country]
                copyable_summary(**summary_copy.descriptor(summary['heading'],summary['rows']),key='copy-temperature-'+str(index),default=None)
    st.caption('CWG temperatures · °C. Daily values average four complete UTC samples (00/06/12/18), not a supplier daily integral. NWE ex-UK includes Belgium and Luxembourg; all constituents are required.')
    climate=data.get('temperatureClimate',{})
    if climate:
        st.caption('Solid slate line: MetDesk CWG seasonal norm, normal variant (30-year climatology; exact years unspecified). Supplier daily normal; retrieved '+climate['retrievedAt']+'. NWE uses the same population weights as the forecast. This is separate from ensemble uncertainty bands.')
    else:st.caption('Temperature seasonal norm is not loaded. Refresh from MetDesk retrieves it alongside both forecast views; supplier failures do not replace it with a forecast mean.')
    with st.expander('NWE temperature methodology'):
        st.caption(data['regionalTemperature']['method'])
        st.dataframe(pd.DataFrame([{'Constituent':source.COUNTRIES[c],'Population weight %':100*w} for c,w in data['regionalTemperature']['weights'].items()]),hide_index=True)
    revisions=shared['revisions'];levels=shared['levels']
    products=source.comparison_products(data,picks)
    tenors=[(p['name']+(' · earlier 0z' if p['earlier_baseline'] else ''),p['start'],p['end']) for p in products];cards=[];table=[]
    for country,label in source.SCOPES.items():
        code='GB_met_emb' if country=='GB' else 'BE' if country=='BE_LU' else country
        fig=make_subplots(rows=3,cols=1,row_heights=[.38,.19,.19],vertical_spacing=.12)
        means={issue:data['runs'][issue]['countries'].get(country,{}).get('mean',[None]*len(data['dates'])) for issue in picks}
        for position,issue in enumerate(sorted(picks)):
            record=data['runs'][issue];pop=record['countries'].get(country,{})
            values=pop.get('mean',[None]*len(data['dates']))
            mean_style=chart_style.ranked_mean_style(issue,means)
            for index,segment in enumerate(run_lines.mean_segments(issue,means)):
                fig.add_scatter(x=data['dates'],y=segment['values'],name='EC ENS · '+charts.legend_run_id(issue),legendgroup='temperature-mean-'+issue,showlegend=index==0,meta={'issue':issue,'meanLinePart':segment['part']},mode='lines',connectgaps=False,line={'color':'#2563eb','dash':segment['dash'],'width':mean_style['width']},opacity=mean_style['opacity'],hovertemplate='%{x}<br>%{y:.2f} °C<br>Issue: '+issue+'<br>Retrieved: '+record['retrievedAt']+'<extra></extra>',row=1,col=1)
            if issue not in overlays:continue
            historical=issue<max(overlays)
            ids=sorted((m for m in pop if m.isdigit()),key=int)
            complete=np.array([all(pop[m][i] is not None for m in ids) for i in range(len(data['dates']))]) if ids else np.zeros(len(data['dates']),dtype=bool)
            if ids:
                values=np.array([[np.nan if v is None else v for v in pop[m]] for m in ids])
                def percentile(q):return [float(np.percentile(values[:,i],q)) if complete[i] else None for i in range(len(data['dates']))]
                if bands:
                    for lo,hi in shared['bands']:
                        style=chart_style.band_style('eceps',lo,hi,historical=historical)
                        fig.add_scatter(x=data['dates'],y=percentile(lo),mode='lines',line=style['line'],showlegend=False,hoverinfo='skip',row=1,col=1)
                        fig.add_scatter(x=data['dates'],y=percentile(hi),mode='lines',line=style['line'],fill='tonexty',fillcolor=style['fillcolor'],name=charts.legend_run_id(issue)+f' P{lo}–P{hi}',hovertemplate='%{x}<br>%{y:.2f} °C<extra></extra>',row=1,col=1)
                if median:fig.add_scatter(x=data['dates'],y=percentile(50),name=charts.legend_run_id(issue)+' P50',line=chart_style.median_line('#2563eb',historical=historical),row=1,col=1)
            if weather_controls.member_lines_enabled(shared,issue,overlays):
                for member in [*ids,*(['control'] if 'control' in pop else [])]:
                    member_label='control' if member=='control' else 'member '+member
                    fig.add_scatter(x=data['dates'],y=pop[member],name=charts.legend_run_id(issue)+' '+member_label,mode='lines',showlegend=False,**chart_style.member_style('eceps',member,historical=historical),connectgaps=False,
                        hovertemplate='%{x}<br>'+member_label+': %{y:.2f} °C<br>Issue: '+issue+'<extra></extra>',row=1,col=1)
        norm=climate.get('countries',{}).get(country,{}).get('values',[])
        if any(v is not None for v in norm):
            fig.add_scatter(x=data['dates'],y=norm,name='MetDesk seasonal norm · 30-year',legendgroup='temperature-climate',mode='lines',line={'color':'#475569','width':2.5},connectgaps=False,
                hovertemplate='%{x}<br>Seasonal norm: %{y:.2f} °C<br>30-year normal; exact years unspecified<br>Retrieved: '+climate['retrievedAt']+'<extra></extra>',row=1,col=1)
        names=[];deltas=[];current=[];reference_levels=[]
        row={'Flag':country_view.flag_source(code),'Country':label,'Model':'EC ENS','Latest selected issue':max(picks)}
        reference_labels=[];source_labels=[]
        for product,(name,a,z) in zip(products,tenors):
            names.append(name);level,delta,product_refs=source.product_values(data,picks,country,product)
            deltas.append(delta);current.append(level);row[temperature_table.column(name,a,z)]=delta
            reference_levels.append(level-delta if level is not None and delta is not None else None)
            reference_labels.append(', '.join(sorted({ref for d,ref in zip(data['dates'],product_refs) if a.isoformat()<=d<=z.isoformat() and ref})))
            source_labels.append(product['issue'])
        fig.add_bar(x=names,y=deltas,name='Δ °C · per-tenor sources (hover)',marker_color='#2563eb',text=[temperature_table.number(v) if v is not None else '' for v in deltas],texttemplate='%{text}',textposition='outside',textfont_size=11,constraintext='none',cliponaxis=False,customdata=list(zip(source_labels,reference_labels)),hovertemplate='%{x}<br>%{y:+.1f} °C<br>Current issue: %{customdata[0]}<br>References: %{customdata[1]}<extra></extra>',row=2,col=1)
        finite=[v for v in deltas if v is not None]
        if finite:
            low=min(0.,*finite);high=max(0.,*finite);padding=max(.1,(high-low)*.45)
            fig.update_yaxes(range=[low-padding,high+padding],autorange=False,zeroline=True,row=2,col=1)
        fig.add_bar(x=names,y=current,name='Current °C',marker_color='#2563eb',text=[f'{v:.1f}' if v is not None else '' for v in current],textposition='outside',row=3,col=1)
        fig.add_bar(x=names,y=reference_levels,name='Selected reference °C',marker_color='#2563eb',opacity=.3,row=3,col=1)
        tenor_ticks=[name+'<br>'+f'{a.day}–{z.day} {z:%b}' for name,a,z in tenors]
        for panel in (2,3):fig.update_xaxes(tickmode='array',tickvals=names,ticktext=tenor_ticks,row=panel,col=1)
        fig.update_xaxes(**charts.daily_axis(data['dates'],data['date']),row=1,col=1)
        fig.update_layout(showlegend=False,margin={'l':30,'r':5,'t':28,'b':24},legend={'orientation':'h','y':1,'yanchor':'bottom'},font={'size':10},paper_bgcolor='white',plot_bgcolor='#f8fafc')
        charts.calendar_background(fig,data['date']);table.append(row)
        available=any(v is not None for issue in picks for v in data['runs'][issue]['countries'].get(country,{}).get('mean',[]))
        notes=[] if available else ['Complete selected country data unavailable.' if country!='NWE' else 'NWE requires every constituent, including BE/LU. Refresh both views to load the regional inputs.']
        cards.append({'id':code,'label':label,'unit':'°C','metric':'temperature','flag':country_view.flag_source(code),'figure':json.loads(fig.to_json()),'notes':notes})
    grid(cards=cards,show_revisions=revisions,show_levels=levels,key='temperature_countries',default=None)
    st.markdown('<div class="section-title">Models &amp; temperature revisions · selected runs · °C</div>',unsafe_allow_html=True)
    frame=pd.DataFrame(table)
    order={label:i for i,label in enumerate(temperature_table.TABLE_ORDER)}
    frame=frame.sort_values('Country',key=lambda values:values.map(order)).reset_index(drop=True)
    columns=[temperature_table.column(name,a,z) for name,a,z in tenors]
    # EC ENS and initialization are identical across rows: show them once rather
    # than consuming the viewport before any numerical tenor column is visible.
    st.caption('EC ENS · selected issue '+charts.run_id(max(picks))+' · scroll horizontally for further tenors.')
    visible=frame.drop(columns=['Model','Latest selected issue'])
    config={'Flag':st.column_config.ImageColumn('',width=40,pinned=True),'Country':st.column_config.TextColumn('Country',width=110,pinned=True)}
    config.update({col:st.column_config.Column(width=145) for col in columns})
    st.dataframe(temperature_table.styled(visible,columns),hide_index=True,width='stretch',height=min(700,35*(len(frame)+1)),column_config=config)
    if any(p['partial'] for p in products):st.caption('Covered products use only the explicitly labelled common delivery dates, equally for current levels and revisions. They are not full-tenor comparisons; no missing day or weekend is filled.')
    if any(p['earlier_baseline'] for p in products):st.caption('Longer tenors labelled earlier 0z use that separately selected 0z forecast and its own earlier references—not a 6z update. Daily run lines remain unstitched. Covered Bal-Wk is only the actual labelled delivery dates.')
    st.caption('Table: green higher / red lower · zero white · missing neutral · one shared °C scale. Charts use the shared Wind palette (EC ENS blue) and black delta labels. Changes shown to one decimal; calculations retain full precision.')
    export=frame.drop(columns='Flag').copy();export[columns]=export[columns].round(1)
    export[columns]=export[columns].mask(export[columns].eq(0),0.)
    st.download_button('Download temperature revisions CSV',export.to_csv(index=False,float_format='%.1f').encode(),file_name='metdesk_temperature_revisions.csv',mime='text/csv',key='temperature_download')
    st.caption('Newest selected initialization: '+max(picks)+' · cached retrieval '+data['retrievedAt']+'. Raw runs are never stitched; revision bars use the most recent earlier selected complete day, not the seasonal norm. Summary arrows: green higher / red lower; table colours: green higher / red lower. Neither is a PnL signal.')
    if data['warnings']:st.caption(str(len(data['warnings']))+' temperature input request(s) unavailable; missing values remain blank.')
    summaries={}
    for code in source.SCOPES:
        scope='GB_met_emb' if code=='GB' else 'BE' if code=='BE_LU' else code
        summary=scope_summaries[code]
        summaries[scope]=summary_copy.descriptor(summary['heading'],summary['rows'])
    return {'metric':'temperature','cards':cards,'summaries':summaries}
