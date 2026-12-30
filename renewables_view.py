"""Fuel attribution panels using the combined-total comparison sources."""
import math
from datetime import date
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import backend,charts,country_view,renewables,selected_comparison

def number(value):
    return '' if value is None else '0.0' if round(value,1)==0 else f'{value:+.1f}'

def attribution_rows(data,plans,scopes,daily=False):
    rows=[]
    for scope in dict.fromkeys(scopes):
        plan=plans[scope]
        products=([{'name':day,'days':[day],'start':day,'end':day,'partial':False} for day in data['dates']] if daily else plan['products'])
        for model in plan['models']:
            for product in products:
                level,reference,delta=selected_comparison.values(data,plan,model,scope,product)
                parts=renewables.contribution_values(data,plan,model,scope,product) if delta is not None else None
                if parts and not math.isclose(sum(p['delta'] for p in parts.values()),delta,abs_tol=1e-8):
                    raise ValueError('Wind/Solar contributions do not reconcile to combined revision')
                row={'Country':country_view.label('GB_met_emb' if scope=='UK' else scope),'Scope':scope,'Model':backend.MODELS[model],
                    'Model code':model,'Period':product['name'],'Start':product['start'],'End':product['end'],
                    'Region definition':'FR/DE/NL/BE/DK; UK and Ireland excluded' if scope=='NWE' else country_view.label('GB_met_emb' if scope=='UK' else scope),
                    'Wind Δ GW':parts['wind']['delta'] if parts else None,
                    'Solar Δ GW':parts['solar']['delta'] if parts else None,'Total Δ GW':delta,
                    'Total GW':level,'Reference GW':reference,
                    'Current sources':selected_comparison.reference_mix(data,plan,model,product,current=True),
                    'Reference sources':selected_comparison.reference_mix(data,plan,model,product)}
                rows.append(row)
    return rows

def attribution_chart(rows,daily=False):
    fig=go.Figure();names=[r['Period'] for r in rows]
    meta=[[r['Start'],r['End'],r['Current sources'],r['Reference sources']] for r in rows]
    for fuel,color in (('Wind','#2563eb'),('Solar','#f97316')):
        fig.add_bar(x=names,y=[r[fuel+' Δ GW'] for r in rows],name=fuel,marker_color=color,customdata=meta,
            hovertemplate='%{x}<br>'+fuel+' Δ %{y:+.1f} GW<br>%{customdata[0]}–%{customdata[1]}<br>Current: %{customdata[2]}<br>Reference: %{customdata[3]}<extra></extra>')
    totals=[r['Total Δ GW'] for r in rows]
    fig.add_scatter(x=names,y=totals,name='Combined revision',mode='markers+text',marker={'color':'#000000','size':7,'symbol':'diamond'},
        text=[number(v) for v in totals],textposition=['bottom center' if v is not None and v<0 else 'top center' for v in totals],
        textfont={'color':'#000000','size':11},cliponaxis=False,customdata=meta,
        hovertemplate='%{x}<br>Combined Δ %{y:+.1f} GW<br>Current: %{customdata[2]}<br>Reference: %{customdata[3]}<extra></extra>')
    bounds=[0.]
    for row in rows:
        if row['Wind Δ GW'] is None or row['Solar Δ GW'] is None:continue
        vals=[row['Wind Δ GW'],row['Solar Δ GW']]
        bounds.extend((sum(max(0,v) for v in vals),sum(min(0,v) for v in vals)))
    lo,hi=min(bounds),max(bounds);pad=max(.05,(hi-lo)*.25)
    fig.update_layout(height=320,barmode='relative',paper_bgcolor='white',plot_bgcolor='white',
        margin={'l':45,'r':10,'t':38,'b':70},font={'size':11},legend={'orientation':'h','y':1.02,'yanchor':'bottom'},
        yaxis={'title':'Revision (GW)','range':[lo-pad,hi+pad],'zeroline':True,'zerolinecolor':'#64748b'})
    fig.update_xaxes(type='date' if daily else 'category',tickmode='array',tickvals=names,
        ticktext=[date.fromisoformat(x).strftime('%d %b<br>%a') for x in names] if daily else [r['Period']+'<br>'+r['Start'][8:]+'–'+r['End'][8:] for r in rows])
    if daily and rows:charts.calendar_background(fig,rows[0]['Start'],product_labels=False)
    return fig

def contributions(data,plans,shared):
    st.markdown('**Wind / Solar contribution to renewables revisions**')
    st.caption('Blue: Wind · orange: Solar · black diamond: combined change. Both fuel contributions use the total’s exact delivery dates and current/reference runs. Opposite revisions offset; missing inputs are not zero.')
    scopes=[shared['left'],shared['right']]
    for daily in (False,True):
        container=st.expander('By delivery day',expanded=False) if daily else st.container()
        with container:
            rows=attribution_rows(data,plans,scopes,daily)
            models=[m for m in backend.MODELS if any(r['Model code']==m for r in rows)]
            for model in models:
                st.markdown('**'+backend.MODELS[model]+'**')
                for index,(column,scope) in enumerate(zip(st.columns(2,gap='small'),scopes)):
                    with column:
                        st.markdown('**'+country_view.label(scope)+'**')
                        subset=[r for r in rows if r['Model code']==model and r['Scope']==scope]
                        if not any(r['Total Δ GW'] is not None for r in subset):
                            st.caption('No complete matching Wind + Solar comparison for this selection.');continue
                        st.plotly_chart(attribution_chart(subset,daily),width='stretch',key=f'renewables-attribution-{daily}-{model}-{index}',config={'displaylogo':False})
            frame=pd.DataFrame(rows)
            if not frame.empty:
                with st.expander('Attribution values & exact sources',expanded=False):
                    visible=frame.drop(columns=['Scope','Model code'])
                    st.dataframe(visible,hide_index=True,width='stretch',column_config={c:st.column_config.NumberColumn(format='%.1f') for c in ('Wind Δ GW','Solar Δ GW','Total Δ GW','Total GW','Reference GW')})
                    st.download_button('Download renewables fuel attribution CSV',visible.to_csv(index=False).encode(),
                        file_name='metdesk_renewables_'+('daily' if daily else 'tenor')+'_attribution.csv',mime='text/csv',key='renewables-attribution-csv-'+str(daily))
