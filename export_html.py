"""Standalone five-tab snapshot from validated local checkpoints, no API access.

Uses the real app renderers in an isolated Streamlit test session so all
calculations/styles stay aligned. No server restart or running RAM mutation.
"""
from collections import OrderedDict
from contextlib import ExitStack
from datetime import date,datetime,timezone
from html import escape
from pathlib import Path
from unittest.mock import patch
import argparse,json,os
import plotly.offline

def capture(day=None):
    import backend,temperature,local_cache,request_cache
    from streamlit.testing.v1 import AppTest
    root=Path(local_cache.settings()['directory'])
    payloads={}
    for metric in ('wind','solar','temperature'):
        candidates=sorted(root.glob(metric+'_????-??-??.json.gz'),reverse=True)
        for path in candidates:
            if day and path.name!=metric+'_'+day+'.json.gz':continue
            try:kind,data=local_cache._read(path)
            except Exception:continue
            payloads.setdefault(data['date'],{})[kind]=data
    available=[d for d,feeds in payloads.items() if set(feeds)=={'wind','solar','temperature'}]
    if not available:raise RuntimeError('No valid same-date local checkpoints for all three feeds. Refresh/save in the Python app first.')
    day=max(available);feeds=payloads[day];result={'date':day,'exportedAt':datetime.now(timezone.utc).isoformat(),
        'retrievedAt':{m:p['retrievedAt'] for m,p in feeds.items()},'tabs':[],'risk':{}}
    def blocked(*a,**k):raise AssertionError('HTML export forbids network/credential access')
    with ExitStack() as stack:
        for key in ('_snapshots','_solar_snapshots'):stack.enter_context(patch.object(backend,key,OrderedDict()))
        for key in ('_published','_solar_published'):stack.enter_context(patch.object(backend,key,[]))
        stack.enter_context(patch.object(temperature,'CACHE',OrderedDict({day:feeds['temperature']})))
        stack.enter_context(patch.object(local_cache,'bootstrap_once'))
        stack.enter_context(patch.object(local_cache,'settings',return_value={'enabled':False,'directory':str(root),'retentionHours':72}))
        stack.enter_context(patch.object(backend,'auth_header',side_effect=blocked))
        stack.enter_context(patch.object(request_cache,'read',side_effect=blocked))
        stack.enter_context(patch('urllib.request.urlopen',side_effect=blocked))
        backend.save_snapshot(feeds['wind']);backend.save_snapshot(feeds['solar'])
        app=AppTest.from_file(str(backend.APP_DIR/'app.py'),default_timeout=240)
        app.session_state['weather_report_date']=date.fromisoformat(day)
        app.run()
        def pack(tab):
            summaries=[];cards=[]
            for component in tab.get('component_instance'):
                args=json.loads(component.proto.json_args)
                if 'cards' in args:cards.extend(args['cards'])
                elif 'text' in args:summaries.append(args['text'])
            return {'title':tab.label,'summaries':summaries,'cards':cards,
                'plots':[json.loads(p.proto.spec) for p in tab.get('plotly_chart')],
                'tables':[frame.value.drop(columns=['Flag'],errors='ignore').to_html(index=False,escape=True,na_rep='—',float_format=lambda v:f'{v:.2f}') for frame in tab.dataframe],
                'captions':[c.value for c in tab.caption],'info':[i.value for i in tab.info]}
        def validate():
            if app.exception:raise RuntimeError('Snapshot rendering failed: '+str([e.message for e in app.exception]))
        validate()
        result['tabs']=[pack(t) for t in app.tabs[:4]]
        result['selectedRuns']=list(app.session_state['selected_model_runs'])
        for metric in ('wind','solar','temperature'):
            if app.selectbox(key='risk_metric').value!=metric:app.selectbox(key='risk_metric').set_value(metric).run()
            validate();data=pack(app.tabs[-1])
            data['currentIssue']=app.session_state['risk_issue']
            data['referenceIssue']=app.session_state['risk_reference'] or None
            data['period']=app.session_state['risk_period']
            result['risk'][metric]=data
    return result

def render(snapshot):
    # Escape script delimiters even inside cached labels or tables. Forecast
    # arrays are public to recipients of this file; never include credentials.
    import local_cache
    local_cache._safe(snapshot)
    encoded=json.dumps(snapshot,ensure_ascii=False,allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return TEMPLATE.replace('__PLOTLY__',plotly.offline.get_plotlyjs()).replace('__DATA__',encoded)

TEMPLATE=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; worker-src blob:;">
<title>MetDesk Weather · offline snapshot</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:#17233a;font:14px system-ui,Segoe UI,sans-serif}header{background:#10233f;color:white;padding:22px 4vw}h1{margin:0 0 7px;font-size:26px}header p{margin:5px 0;color:#d4dfef}.badge{display:inline-block;background:#314762;border-radius:20px;padding:4px 10px;font-size:12px}.toolbar{background:white;position:sticky;top:0;z-index:10;border-bottom:1px solid #dbe3ee;padding:12px 4vw;display:flex;gap:12px;flex-wrap:wrap;align-items:center}label{font-weight:600}select,button{font:inherit;border:1px solid #c7d2e2;border-radius:7px;padding:7px 10px;background:white;color:#17233a}button{cursor:pointer}button.active{background:#2563eb;color:white;border-color:#2563eb}main{max-width:1700px;margin:auto;padding:18px 3vw}.notice{background:#fff8df;border:1px solid #ecd99c;border-radius:9px;padding:12px;margin-bottom:16px;line-height:1.55}.tabs{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:18px}.panel{display:none}.panel.active{display:block}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.card{background:white;border:1px solid #dce4ef;border-radius:10px;padding:12px;min-width:0}.card h3{margin:1px 5px 9px;font-size:16px}.plot{min-height:290px;width:100%}.summary{white-space:pre-wrap;line-height:1.65;margin:0;font:inherit}.table{overflow:auto;background:white;border-radius:8px;margin:12px 0;max-height:430px}table{border-collapse:collapse;min-width:100%;font-size:12px}th,td{text-align:right;border-bottom:1px solid #e3e9f1;padding:8px;white-space:nowrap}th{position:sticky;top:0;background:#eaf0f8}details{margin-top:16px}summary{cursor:pointer;font-weight:600;padding:10px}.muted{color:#637087;font-size:12px;line-height:1.6}.riskhead{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:15px 0}.riskcol{min-width:0}.riskplot{margin-bottom:13px}.source{padding:10px;border-left:3px solid #2563eb;background:#eef4fd;margin:12px 0}.empty{padding:30px;color:#637087}.runlist{font-size:12px;line-height:1.7}@media(max-width:850px){.grid{grid-template-columns:1fr}.toolbar{position:static}main{padding:12px}.tabs button{flex:1}h1{font-size:22px}}
</style><script>__PLOTLY__</script></head><body><header><span class="badge">OFFLINE · SAVED FORECASTS</span><h1>Weather, runs &amp; revisions</h1><p id="date"></p><p id="sources"></p></header>
<div class="toolbar"><label>Left country <select id="left"></select></label><label>Right region / country <select id="right"></select></label><span class="muted">Charts: zoom, hover, pan and click legend entries to hide/show series.</span></div>
<main><div class="notice"><strong>Standalone snapshot—not a live app.</strong> Uses saved forecast data and fixed exported run selections. No API connection, refresh or new-data downloads. Country filters and Risk metric switch work offline; changing run pairs or recalculating other settings requires a new export from the Python app. Missing coverage remains unavailable. This file contains provider forecast data: share only with authorised colleagues under your MetDesk licence.</div>
<nav class="tabs" id="tabs"></nav><div id="panels"></div><details><summary>Snapshot sources &amp; limitations</summary><div id="audit"></div></details></main>
<script id="snapshot" type="application/json">__DATA__</script><script>
'use strict';const DATA=JSON.parse(document.getElementById('snapshot').textContent);let uid=0;const riskMetrics=['wind','solar','temperature'];
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting&&entry.target._spec){const n=entry.target,s=n._spec;delete n._spec;const layout={...s.layout,autosize:true};delete layout.width;Plotly.newPlot(n,s.data,layout,{responsive:true,displaylogo:false,scrollZoom:false});observer.unobserve(n);}}},{rootMargin:'160px'});
function plot(spec,height){const n=el('div','plot');n.id='plot-'+uid++;n._spec=JSON.parse(JSON.stringify(spec));if(height)n._spec.layout.height=height;n.style.minHeight=(height||spec.layout?.height||320)+'px';observer.observe(n);return n;}
function showPanel(index){document.querySelectorAll('.panel').forEach((n,i)=>n.classList.toggle('active',i===index));document.querySelectorAll('#tabs button').forEach((n,i)=>n.classList.toggle('active',i===index));setTimeout(()=>{document.querySelectorAll('.panel.active .js-plotly-plot').forEach(n=>Plotly.Plots.resize(n));},0);}
function addTab(title){const index=document.querySelectorAll('.panel').length,b=el('button','',title),p=el('section','panel');b.addEventListener('click',()=>showPanel(index));document.getElementById('tabs').append(b);document.getElementById('panels').append(p);return p;}
function summaries(parent,items){if(!items.length)return;const box=el('details');box.open=true;box.append(el('summary','','Market summaries · exported UK / NWE selection'));const g=el('div','grid');items.forEach(text=>{const c=el('div','card');c.append(el('pre','summary',text));g.append(c)});box.append(g);parent.append(box);}
function tables(parent,items){if(!items.length)return;const d=el('details');d.append(el('summary','','Data tables · exported selection'));for(const html of items){const n=el('div','table');n.innerHTML=html;d.append(n)}parent.append(d);}
function weather(panel,tab,index){summaries(panel,tab.summaries);panel.append(el('p','muted','Country cards are filtered using the controls above. Tables and summaries retain the exported selections. Forecast-run selection is fixed in this snapshot.'));const grid=el('div','grid');panel.append(grid);const update=()=>{grid.replaceChildren();const left=document.getElementById('left').value,right=document.getElementById('right').value;let cards;if(index===3){cards=tab.cards.filter(c=>[left,right].includes(c.scope||c.id));}else{cards=tab.cards.filter(c=>[left,right].includes(c.id));}for(const c of cards){const box=el('article','card');box.append(el('h3','',c.label));const spec=JSON.parse(JSON.stringify(c.figure));spec.layout.height=index===3?330:430;spec.layout.showlegend=true;spec.layout.legend={orientation:'h',y:1.05,yanchor:'bottom',font:{size:10}};spec.layout.margin={...spec.layout.margin,t:85,b:45};box.append(plot(spec));if(c.notes?.length)box.append(el('p','muted',c.notes.join(' · ')));grid.append(box);}if(!cards.length)grid.append(el('div','card empty','This country is not included in the exported Overview. Wind/Solar/Temperature tabs contain their individual cached countries.'));};document.getElementById('left').addEventListener('change',update);document.getElementById('right').addEventListener('change',update);update();tables(panel,tab.tables);for(const info of tab.info)panel.append(el('p','muted',info));}
function riskPanel(panel){const head=el('div','riskhead'),select=el('select');riskMetrics.forEach(m=>{const o=el('option','',m==='temperature'?'Temperature':m[0].toUpperCase()+m.slice(1));o.value=m;select.append(o)});head.append(el('label','','Risk metric'),select);panel.append(head);const body=el('div');panel.append(body);function update(){body.replaceChildren();const data=DATA.risk[select.value];body.append(el('div','source','Current '+(data.currentIssue||'unavailable')+' vs reference '+(data.referenceIssue||'unavailable')+' · '+data.period+' · fixed UK / NWE views'));body.append(el('p','muted','Smooth curves show density, not percentage height. Both percentile label rows are above the plot. P5 higher → orange/lower → blue; P95 higher → blue/lower → orange. Percentiles and tail probabilities use actual cached members, not smoothed curves.'));if(!data.plots.length){data.info.forEach(t=>body.append(el('div','notice',t)));return;}const grid=el('div','grid');for(let side=0;side<2;side++){const col=el('div','riskcol');col.append(el('h2','',side===0?'UK':'NWE ex-UK'));const charts=data.plots.slice(side*8,(side+1)*8);charts.forEach((s,i)=>{const card=el('article','card riskplot');if(i<3)card.append(el('h3','',['Daily members & ranges','Current tail probabilities (%)','Probability changes (pp)'][i]));card.append(plot(s));col.append(card)});grid.append(col);}body.append(grid);tables(body,data.tables);const audit=el('details');audit.append(el('summary','','Coverage & source notes'));data.captions.filter(t=>t.includes('covered')||t.includes('retrieved')).forEach(t=>audit.append(el('p','muted',t)));body.append(audit);}select.addEventListener('change',update);update();}
const labels={GB_met_emb:'UK',NWE:'NWE ex-UK',IE:'Ireland',FR:'France',DE:'Germany',NL:'Netherlands',BE:'Belgium',DK:'Denmark',ES:'Spain',IT:'Italy'};for(const id of ['left','right'])for(const [value,name]of Object.entries(labels)){const o=el('option','',name);o.value=value;document.getElementById(id).append(o)}document.getElementById('left').value='GB_met_emb';document.getElementById('right').value='NWE';
document.getElementById('date').textContent='Report date '+DATA.date+' · exported '+DATA.exportedAt;document.getElementById('sources').textContent=Object.entries(DATA.retrievedAt).map(([m,t])=>m+' retrieved '+t).join(' · ');
DATA.tabs.forEach((t,i)=>weather(addTab(t.title),t,i));riskPanel(addTab('Ensemble Risk & Probability'));showPanel(0);const audit=document.getElementById('audit');audit.append(el('p','muted','No credentials are embedded. Plotly is bundled locally; this HTML makes no external network requests. Plot rendering is lazy so hidden tabs do not render all charts upfront. Cached data is not proof of the complete supplier ensemble. No missing values were zero-filled.'));audit.append(el('pre','runlist',JSON.stringify({date:DATA.date,exportedAt:DATA.exportedAt,retrievedAt:DATA.retrievedAt,selectedRuns:DATA.selectedRuns},null,2)));
</script></body></html>'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date');parser.add_argument('--output',required=True)
    args=parser.parse_args();snapshot=capture(args.date);out=Path(args.output).resolve()
    if out.exists():raise FileExistsError('Refusing to overwrite an existing HTML export')
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(render(snapshot),encoding='utf-8')
    print(json.dumps({'output':str(out),'date':snapshot['date'],'bytes':out.stat().st_size,'tabs':len(snapshot['tabs'])+1,
        'riskMetrics':list(snapshot['risk']),'apiCalls':0,'retrievedAt':snapshot['retrievedAt']}))

if __name__=='__main__':main()
