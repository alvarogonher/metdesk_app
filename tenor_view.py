"""Tenor-first country levels and revisions on identical, explicitly dated windows."""
from datetime import date

import plotly.graph_objects as go

import backend
import charts
import country_view
import selected_comparison as comparison


def products(data,plans):
    result=[]
    for name,start,end in backend.engine('wind_reference').relevant_tenors(data):
        indices=[i for i,day in enumerate(data['dates']) if start.isoformat()<=day<=end.isoformat()]
        matched=[i for i in indices if any(plan['currentSlots'][m][i] and plan['referenceSlots'][m][i]
            for plan in plans.values() for m in plan['models'])]
        levels=[i for i in indices if any(plan['currentSlots'][m][i] for plan in plans.values() for m in plan['models'])]
        selected=matched or levels
        if not selected:continue
        days=[data['dates'][i] for i in selected]
        if any((date.fromisoformat(b)-date.fromisoformat(a)).days!=1 for a,b in zip(days,days[1:])):
            # Preserve a real interior gap: never average disconnected dates.
            days=[data['dates'][i] for i in indices]
        partial=days[0]!=start.isoformat() or days[-1]!=end.isoformat()
        result.append({'name':name.split(' (')[0]+(' covered' if partial else ''),'days':days,
                       'start':days[0],'end':days[-1],'partial':partial})
    return result


def direction(value):
    return 'Unavailable' if value is None else 'Higher' if value>1e-9 else 'Lower' if value < -1e-9 else 'Unchanged'


def label(value,signed=False):
    if value is None:return ''
    if signed and 1e-9<abs(value)<.05:return '+<0.1' if value>0 else '−<0.1'
    if abs(value)<1e-9:return '0.0'
    return f'{value:+.1f}' if signed else f'{value:.1f}'


def build(data,plans):
    codes=[code for code in country_view.GRID_ORDER if code in plans]
    names=[country_view.label(code) for code in codes]
    models=[m for m in backend.MODELS if any(m in plan['models'] for plan in plans.values())]
    result=[]
    for index,product in enumerate(products(data,plans)):
        levels,revisions=go.Figure(),go.Figure();rows=[]
        for model in models:
            records=[]
            for code in codes:
                plan=plans[code]
                current,reference,delta=comparison.values(data,plan,model,code,product)
                now=comparison.reference_mix(data,plan,model,product,current=True)
                ref=comparison.reference_mix(data,plan,model,product)
                record={'Country':country_view.label(code),'Model':backend.MODELS[model],
                    'Level (GW)':current,'Reference (GW)':reference,'Revision (GW)':delta,
                    'Direction':direction(delta),'Delivery start':product['start'],'Delivery end':product['end'],
                    'Current sources':now,'Reference sources':ref}
                rows.append(record);records.append(record)
            custom=[[r['Delivery start'],r['Delivery end'],r['Current sources'],r['Reference sources'],r['Direction']] for r in records]
            for column,role,opacity in (('Reference (GW)','reference',.28),('Level (GW)','current',1)):
                values=[r[column] for r in records]
                if not any(v is not None for v in values):continue
                levels.add_trace(go.Bar(y=names,x=values,orientation='h',name=backend.MODELS[model]+' · '+role,
                    marker_color=charts.COLORS[model],opacity=opacity,offsetgroup=model+'-'+role,
                    text=[label(v) for v in values],textposition='outside',textfont_size=10,cliponaxis=False,
                    customdata=custom,hovertemplate='%{y}<br>%{customdata[0]}–%{customdata[1]}<br>'+role+
                    ': %{x:.2f} GW<br>Current: %{customdata[2]}<br>Reference: %{customdata[3]}<extra>%{fullData.name}</extra>'))
            changes=[r['Revision (GW)'] for r in records]
            if any(v is not None for v in changes):
                revisions.add_trace(go.Bar(y=names,x=changes,orientation='h',name=backend.MODELS[model],offsetgroup=model,
                    marker_color=charts.COLORS[model],text=[label(v,True) for v in changes],
                    textposition='outside',textfont_size=11,cliponaxis=False,customdata=custom,
                    hovertemplate='%{y}<br>%{customdata[0]}–%{customdata[1]}<br>Δ %{x:+.2f} GW · %{customdata[4]}'
                    '<br>Current: %{customdata[2]}<br>Reference: %{customdata[3]}<extra>%{fullData.name}</extra>'))
        figures={}
        for kind,fig,title in (('levels',levels,'Wind level (GW)'),('revisions',revisions,'Wind revision (GW)')):
            fig.update_layout(height=390,barmode='group',plot_bgcolor=charts.WEEKEND_BACKGROUND if product['name'].startswith('WE') else '#ffffff',
                paper_bgcolor='rgba(0,0,0,0)',font={'size':11},margin={'l':100,'r':38,'t':65,'b':42},showlegend=True,
                legend={'orientation':'h','y':1.02,'yanchor':'bottom','font':{'size':10},'maxheight':55},
                xaxis={'title':title,'zeroline':True,'zerolinewidth':1.5},
                yaxis={'type':'category','categoryorder':'array','categoryarray':names,'autorange':'reversed','tickfont':{'size':10}})
            values=[v for t in fig.data for v in t.x if v is not None]
            if values:
                low,high=min(0,min(values)),max(0,max(values));pad=max(.25,(high-low)*.2)
                fig.update_xaxes(range=[low-pad if low<0 else 0,high+pad])
            else:
                fig.add_annotation(text='No matched reference' if kind=='revisions' else 'Levels unavailable',
                    x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font={'color':'#64748b'})
            figures[kind]={'id':f'country-tenor-{index}-{kind}','figure':fig.to_plotly_json()}
        result.append({'product':product,'rows':rows,**figures})
    return result


def _matrix_layout(sections):
    """Tenor-major vertical bars: each tenor once, countries repeated within it."""
    names=[country_view.label(code) for code in country_view.GRID_ORDER]
    names=[name for name in names if any(row['Country']==name for section in sections for row in section['rows'])]
    models=[model for model in backend.MODELS if any(row['Model']==backend.MODELS[model] for section in sections for row in section['rows'])]
    count=len(sections);stride=len(names)+1
    positions=[tenor_index*stride+country_index for tenor_index in range(count) for country_index in range(len(names))]
    ticks=[section['product']['name'].replace(' covered','*') for section in sections]
    centers=[i*stride+(len(names)-1)/2 for i in range(count)]
    country_ticks=[name for section in sections for name in names]
    span=[-.65,positions[-1]+.65] if positions else [-.5,.5]
    lookup={(row['Country'],row['Model'],i):row for i,section in enumerate(sections) for row in section['rows']}
    rows=[dict(row,Tenor=section['product']['name'],Coverage='Covered dates only' if section['product']['partial'] else 'Full tenor')
          for section in sections for row in section['rows']]
    levels,revisions=go.Figure(),go.Figure()
    for model in models:
        records=[lookup[(country,backend.MODELS[model],i)] for i in range(count) for country in names]
        custom=[[r['Country'],sections[i//len(names)]['product']['name'],r['Delivery start'],r['Delivery end'],r['Current sources'],r['Reference sources'],r['Direction']]
                for i,r in enumerate(records)]
        delta=[r['Revision (GW)'] for r in records]
        if any(value is not None for value in delta):
            revisions.add_trace(go.Bar(x=positions,y=delta,name=backend.MODELS[model],offsetgroup=model,
                marker_color=charts.COLORS[model],text=[label(v,True) for v in delta],textposition='outside',
                textangle=-90,textfont_size=9,constraintext='none',cliponaxis=False,customdata=custom,
                hovertemplate='%{customdata[0]} · %{customdata[1]}<br>%{customdata[2]}–%{customdata[3]}'
                '<br>Δ %{y:+.2f} GW · %{customdata[6]}<br>Current: %{customdata[4]}<br>Reference: %{customdata[5]}<extra>%{fullData.name}</extra>'))
        for column,role,opacity in (('Reference (GW)','reference',.28),('Level (GW)','current',1)):
            values=[r[column] for r in records]
            if not any(value is not None for value in values):continue
            levels.add_trace(go.Bar(x=positions,y=values,name=backend.MODELS[model]+' · '+role,
                offsetgroup=model+'-'+role,marker_color=charts.COLORS[model],opacity=opacity,
                text=[label(v) if role=='current' else '' for v in values],textposition='outside',
                textangle=-90,textfont_size=9,constraintext='none',cliponaxis=False,customdata=custom,
                hovertemplate='%{customdata[0]} · %{customdata[1]}<br>%{customdata[2]}–%{customdata[3]}<br>'+role+
                ': %{y:.2f} GW<br>Current: %{customdata[4]}<br>Reference: %{customdata[5]}<extra>%{fullData.name}</extra>'))
    result={'rows':rows,'products':[section['product'] for section in sections]}
    for kind,fig,title in (('revisions',revisions,'Wind revision (GW)'),('levels',levels,'Wind level (GW)')):
        values=[value for trace in fig.data for value in trace.y if value is not None]
        # A transparent helper binds the top axis so Plotly renders it and
        # matches its range to the lower tenor axis when panning/zooming.
        fig.add_trace(go.Scatter(x=positions,y=[0]*len(positions),xaxis='x2',mode='markers',marker={'size':.1,'opacity':0},
            showlegend=False,hoverinfo='skip',name='Countries within each tenor',meta={'role':'country-axis'}))
        fig.update_layout(height=490,barmode='group',bargap=.18,plot_bgcolor='#ffffff',paper_bgcolor='rgba(0,0,0,0)',
            font={'size':11},margin={'l':55,'r':15,'t':110,'b':100},showlegend=True,
            legend={'orientation':'h','x':0,'y':-.22,'yanchor':'top','font':{'size':10},'maxheight':45},
            xaxis={'type':'linear','range':span,'tickmode':'array','tickvals':centers,'ticktext':ticks,
                   'tickangle':0,'tickfont':{'size':11},'showgrid':False,'zeroline':False,'title':'Tenor'},
            xaxis2={'type':'linear','overlaying':'x','side':'top','anchor':'y','matches':'x','range':span,
                    'tickmode':'array','tickvals':positions,'ticktext':country_ticks,'tickfont':{'size':8},'tickangle':-90,
                    'showgrid':False,'zeroline':False,'title':{'text':'Country','standoff':8}},
            yaxis={'title':title,'zeroline':True,'zerolinewidth':1.5})
        for tenor_index,section in enumerate(sections):
            start=tenor_index*stride
            if tenor_index:
                fig.add_shape(type='line',xref='x',yref='y domain',x0=start-1,x1=start-1,y0=0,y1=1,
                    line={'color':'#cbd5e1','width':1},layer='below')
            if section['product']['name'].startswith('WE'):
                fig.add_shape(type='rect',xref='x',yref='y domain',x0=start-.5,x1=start+len(names)-.5,y0=0,y1=1,
                    fillcolor=charts.WEEKEND_BACKGROUND,opacity=1,line_width=0,layer='below')
        if values:
            low,high=min(0,min(values)),max(0,max(values));pad=max(.4,(high-low)*.27)
            fig.update_yaxes(range=[low-pad if low<0 else 0,high+pad])
        else:
            fig.add_annotation(text='No matched reference' if kind=='revisions' else 'Levels unavailable',
                x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font={'color':'#64748b'})
        result[kind]={'id':'all-country-tenor-'+kind,'figure':fig.to_plotly_json()}
    return result


def matrix(sections):
    """Flags and independent high-to-low country ordering within each tenor."""
    result=_matrix_layout(sections)
    names=[country_view.label(code) for code in country_view.GRID_ORDER]
    names=[name for name in names if any(row['Country']==name for section in sections for row in section['rows'])]
    present={row['Model'] for section in sections for row in section['rows']}
    ranking='EC ENS' if 'EC ENS' in present else next((name for name in backend.MODELS.values() if name in present),None)
    flags={country_view.label(code):country_view.flag_source(code) for code in country_view.GRID_ORDER}
    lookup={(i,row['Country'],row['Model']):row for i,section in enumerate(sections) for row in section['rows']}
    result['rankingModel']=ranking
    for kind,column in (('revisions','Revision (GW)'),('levels','Level (GW)')):
        permutation=[];ordered=[];orders=[]
        for i,section in enumerate(sections):
            def sort_key(country):
                value=lookup[(i,country,ranking)][column]
                return (value is None,-value if value is not None else 0,names.index(country))
            countries=sorted(names,key=sort_key)
            orders.append({'tenor':section['product']['name'],'countries':countries})
            for country in countries:
                permutation.append(i*len(names)+names.index(country));ordered.append((i,country))
        item=result[kind];fig=go.Figure(item['figure'])
        for trace in fig.data:
            if trace.type!='bar':continue
            trace.y=[trace.y[i] for i in permutation]
            trace.text=[trace.text[i] for i in permutation]
            trace.customdata=[trace.customdata[i] for i in permutation]
        positions=list(fig.layout.xaxis2.tickvals)
        fig.update_xaxes(ticktext=['']*len(positions),tickangle=0,ticklen=0,
                         title={'text':'Countries · flags','standoff':26},selector={'overlaying':'x'})
        fig.update_layout(margin_t=75)
        for position,(i,country) in zip(positions,ordered):
            fig.add_layout_image(name=country+' · '+sections[i]['product']['name'],source=flags[country],
                xref='x2',yref='paper',x=position,y=1.025,sizex=.85,sizey=.065,
                xanchor='center',yanchor='bottom',sizing='contain',layer='above')
        item['figure']=fig.to_plotly_json();item['countryOrder']=orders
    return result
