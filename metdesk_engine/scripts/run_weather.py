"""Retrieve fresh MetDesk UK wind and render a standalone, offline HTML report."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import getpass
import html
import json
import math
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from plotly.offline import get_plotlyjs
from plotly.utils import PlotlyJSONEncoder
from wind_charts import SLOTS, NAMES, clock, figures, label, model_agreement, paired_values, period_mean, proportional_comparisons, regional_ec_comparison, revision_direction, shade_weekends, tenors, timestamp, uk_model_forecasts, weather_tldr, whole_label
from credentials import load_token

BASE = 'https://api.metdesk.com/get/metdesk/powergen/v2'
SCHEDULE = 'https://confluence.ecmwf.int/display/DAC/Dissemination+schedule'
NWE_COUNTRIES={'IE':'Ireland','FR':'France','DE':'Germany',
               'NL':'Netherlands','BE':'Belgium','DK':'Denmark'}


def sum_country_values(arrays):
    return [sum(values) if all(v is not None for v in values) else None for values in zip(*arrays)]


def reaggregate_nwe(data):
    """Rebuild the six-country ex-UK region from archived country runs."""
    for region in data.get('regions',{}).values():
        countries=region['countryRuns'];dates=data['dates']
        wind={model:{} for model in NAMES}
        for model in NAMES:
            for slot in SLOTS:
                arrays=[]
                for code in NWE_COUNTRIES:
                    run=countries.get(code,{}).get(model,{}).get(slot)
                    arrays.append(run['values'] if run else [None]*len(dates))
                wind[model][slot]=sum_country_values(arrays)
        region.update(wind=wind,countryBasket=dict(NWE_COUNTRIES),
                      countryRuns={code:countries.get(code,{}) for code in NWE_COUNTRIES},
                      windDefinition='NWE excluding UK: six-country total')
    if data.get('climateSource'):
        attach_climate(data,data['climateSource']['countries'],data['climateSource']['retrievedAt'])


def climate_values(payload,dates):
    mapping={}
    for row in payload['data']:
        day=row['dtg'][:10];value=row.get('value')
        if day not in dates:continue
        if day in mapping:raise ValueError('Duplicate daily climatology')
        if not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
            raise ValueError('Invalid climatology generation')
        mapping[day]=value/1000
    return [mapping.get(day) for day in dates]


def attach_climate(data,payloads,checked_at):
    dates=data['dates']
    countries={code:climate_values(payload,dates) for code,payload in payloads.items()}
    metadata={'label':'MetDesk seasonal norm','source':BASE+'/climate','retrievedAt':checked_at,
              'referencePeriod':'Not specified by MetDesk documentation',
              'capacityAdjustment':'Not specified by MetDesk documentation','unit':'GW daily average'}
    data['seasonalNorm']=dict(metadata,values=countries.get('GB_met_emb',[None]*len(dates)))
    for region in data.get('regions',{}).values():
        arrays=[countries.get(code,[None]*len(dates)) for code in region['countryBasket']]
        region['seasonalNorm']=dict(metadata,values=sum_country_values(arrays))
    data['climateSource']={'retrievedAt':checked_at,'countries':payloads}


def collect_climate(data,auth):
    codes=['GB_met_emb']+list(NWE_COUNTRIES) if data.get('regions') else ['GB_met_emb']
    dates=data['dates'];payloads={}
    params={'start_dtg':dates[0]+'T12:00:00Z','end_dtg':dates[-1]+'T12:00:00Z',
            'element':'wind','location_type':'country','interval':'base'}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={code:pool.submit(api,'/climate',dict(params,location=code),auth) for code in codes}
        for code,job in jobs.items():
            try:
                payload=job.result();climate_values(payload,dates);payloads[code]=payload
            except (ValueError,HTTPError,URLError,TimeoutError) as exc:
                data['warnings'].append(code+' seasonal norm unavailable: '+type(exc).__name__)
    attach_climate(data,payloads,datetime.now(timezone.utc).isoformat())


def read_url(url, auth=None):
    headers={'User-Agent':'MetDesk-Weather-Dashboard/1.0'}
    if auth:
        headers['Authorization']=auth
    with urlopen(Request(url,headers=headers),timeout=30) as response:
        return response.read().decode('utf-8')


def api(path, params, auth):
    payload=json.loads(read_url(BASE+path+'?'+urlencode(params),auth))
    if payload.get('request',{}).get('status')!='OK' or not isinstance(payload.get('data'),list):
        raise ValueError('MetDesk returned an invalid '+path+' response')
    if int(payload['request']['data_count'])!=len(payload['data']):
        raise ValueError('MetDesk response count mismatch')
    return payload


def current_schedule():
    """Parse the live direct-ensemble output rows, not HRES/AIFS/derived products."""
    soup=BeautifulSoup(read_url(SCHEDULE),'html.parser')
    heading=next((h for h in soup.find_all(re.compile('^h[1-6]$'))
                  if h.get_text(' ',strip=True)=='IFS Medium-range Ensemble Forecast'),None)
    if heading is None:
        raise ValueError('Official IFS ENS schedule section was not found')
    table=heading.find_next('table')
    if table is None:
        raise ValueError('Official IFS ENS schedule table was not found')
    result={}
    for row in table.find_all('tr'):
        cells=[c.get_text(' ',strip=True) for c in row.find_all(['td','th'],recursive=False)]
        steps=next((i for i,c in enumerate(cells) if re.search(r'150\s+to\s+360\s+by\s+6',c)),None)
        short=next((i for i,c in enumerate(cells) if re.search(r'93\s+to\s+144\s+by\s+3',c)),None)
        if steps is not None and len(cells)>steps+1 and '00' not in result:
            times=re.findall(r'\b\d{2}:\d{2}\b',cells[steps+1])
            if times:
                result['00']=times[-1]
        if short is not None and len(cells)>short+2 and '06' not in result:
            times=re.findall(r'\b\d{2}:\d{2}\b',cells[short+2])
            if times:
                result['06']=times[-1]
    if set(result)!= {'00','06'}:
        raise ValueError('Official direct-ensemble completion times could not be verified')
    return {'source':SCHEDULE,'checkedAt':datetime.now(timezone.utc).isoformat(),'completionUTC':result}


def fetch_run(model, issue, dates, auth, location='GB_met_emb'):
    dtgs=api('/dtgs',{'model':model,'issue':issue,'element':'wind','interval':'base'},auth)
    eligible=[d for d in dtgs['data'] if d[:10] in dates]
    if not eligible:
        return {'issue':issue,'values':[None]*len(dates),'coverage':[], 'responseCreated':dtgs['request']['created']}
    query={'model':model,'issue':issue,'element':'wind','interval':'base',
           'location':location,'location_type':'country',
           'start_dtg':min(eligible),'end_dtg':max(eligible)}
    if model=='eceps':
        query.update(mean=1,members=0,percentiles=0)
    payload=api('/forecasts',query,auth)
    mapping={}
    for row in payload['data']:
        if model=='eceps' and row.get('member')!='mean':
            continue
        if model=='magma' and row.get('member') not in ('',None):
            continue
        key=row['dtg'][:10]
        value=row.get('value')
        if key not in dates:
            continue
        if not isinstance(value,(int,float)) or not math.isfinite(value):
            raise ValueError('Non-numeric wind generation returned')
        if key in mapping:
            raise ValueError('Duplicate daily mean returned for '+model+' '+issue)
        mapping[key]=value/1000
    return {'issue':issue,'values':[mapping.get(d) for d in dates],
            'coverage':sorted(mapping),'responseCreated':payload['request']['created']}


def reference_date(report_date):
    offset={0:3,5:1,6:2}.get(report_date.weekday(),1)
    return report_date-timedelta(days=offset)


def collect(report_date, auth, actual_times=None, include_nwe=True):
    actual_times=actual_times or {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs={model:pool.submit(api,'/issues',{'model':model},auth) for model in NAMES}
        discovery={model:job.result() for model,job in jobs.items()}
    observed=min(timestamp(d['request']['created']) for d in discovery.values())
    reference=reference_date(report_date)
    reference_mode='last_friday' if report_date.weekday() in (0,5,6) else 'previous_calendar_day'
    wanted={slot:(report_date if slot.startswith('t') else reference).isoformat()
            +'T'+slot[1:]+':00:00Z' for slot in SLOTS}
    slots=tuple(wanted)
    dates=[(report_date+timedelta(days=i)).isoformat() for i in range(1,15)]
    warnings=[]
    try:
        schedule=current_schedule()
    except (ValueError,HTTPError,URLError,TimeoutError) as exc:
        schedule=None
        warnings.append('Schedule-based alignment unavailable: '+type(exc).__name__)
    issues={'eceps':{},'magma':{}}
    pairs={}
    for slot,ec_issue in wanted.items():
        issues['eceps'][slot]=ec_issue if ec_issue in discovery['eceps']['data'] else None
        issues['magma'][slot]=None
        if not issues['eceps'][slot]:
            if slot!='t06':
                warnings.append(label({'issues':issues,'referenceMode':reference_mode},'eceps',slot)+' unavailable; no older issue substituted.')
            continue
        if slot in actual_times:
            anchor=timestamp(actual_times[slot])
            if anchor.tzinfo is None or anchor<timestamp(ec_issue):
                raise ValueError('Publication timestamps must be offset-aware and after cycle initialization')
            method='actual'
        elif schedule:
            anchor=timestamp(ec_issue[:10]+'T'+schedule['completionUTC'][slot[1:]]+':00Z')
            method='schedule'
        else:
            continue
        cutoff=min(anchor,observed)
        available=[i for i in discovery['magma']['data'] if timestamp(i)<=cutoff]
        magma_issue=max(available,key=timestamp) if available else None
        if magma_issue is None or timestamp(magma_issue)<anchor-timedelta(hours=1):
            warnings.append('No nearby completed MAGMA archive for '+slot+'; alignment unavailable.')
            continue
        issues['magma'][slot]=magma_issue
        pairs[slot]={'ecIssue':ec_issue,'magmaIssue':magma_issue,'anchor':anchor.isoformat(),
                     'method':method,'gapMinutes':(anchor-timestamp(magma_issue)).total_seconds()/60}
    raw={model:{slot:None for slot in slots} for model in NAMES}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={(model,slot):pool.submit(fetch_run,model,issue,dates,auth)
              for model in NAMES for slot,issue in issues[model].items() if issue}
        for (model,slot),job in jobs.items():
            try:
                raw[model][slot]=job.result()
            except (ValueError,HTTPError,URLError,TimeoutError) as exc:
                warnings.append(model+' '+slot+' forecast unavailable: '+type(exc).__name__)
    wind={model:{slot:raw[model][slot]['values'] if raw[model][slot] else [None]*len(dates)
                 for slot in slots} for model in NAMES}
    result={'date':report_date.isoformat(),'retrievedAt':observed.isoformat(),
            'referenceDate':reference.isoformat(),'referenceMode':reference_mode,
            'windDefinition':'UK metered + embedded','location':'GB_met_emb','unit':'GW daily average',
            'dates':dates,'issues':issues,'wind':wind,'rawRuns':raw,
            'alignment':{'schedule':schedule,'pairs':pairs},'warnings':warnings}
    result['status']='complete' if all(any(v is not None for v in paired_values(result,m,s))
        for m in NAMES for s in ('t00','y00','y06')) else 'partial'
    if include_nwe:
        countries={code:{model:{slot:None for slot in slots} for model in NAMES} for code in NWE_COUNTRIES}
        region_warnings=[]
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs={(code,model,slot):pool.submit(fetch_run,model,issue,dates,auth,code)
                  for code in NWE_COUNTRIES if code!='GB_met_emb'
                  for model in NAMES for slot,issue in issues[model].items() if issue}
            for (code,model,slot),job in jobs.items():
                try:countries[code][model][slot]=job.result()
                except (ValueError,HTTPError,URLError,TimeoutError) as exc:
                    region_warnings.append(code+' '+model+' '+slot+' unavailable: '+type(exc).__name__)
        region_wind={model:{} for model in NAMES}
        for model in NAMES:
            for slot in slots:
                arrays=[countries[code][model][slot]['values'] if countries[code][model][slot]
                        else [None]*len(dates) for code in NWE_COUNTRIES]
                region_wind[model][slot]=sum_country_values(arrays)
        region={k:result[k] for k in ['date','retrievedAt','referenceDate','referenceMode','dates','issues','alignment']}
        region.update({'windDefinition':'NWE excluding UK: six-country total','countryBasket':NWE_COUNTRIES,
                       'unit':'GW daily average','wind':region_wind,'countryRuns':countries,'warnings':region_warnings})
        region['status']='complete' if all(any(v is not None for v in paired_values(region,m,s))
            for m in NAMES for s in ('t00','y00','y06')) else 'partial'
        result['regions']={'nwe':region}
        if region['status']!='complete':
            result['status']='partial'
            result['warnings'].append('NWE ex-UK six-country coverage is incomplete; missing countries are not filled with zero.')
    collect_climate(result,auth)
    from gfs_crosscheck import attach_gfs
    attach_gfs(result,auth)
    from capacity_weights import attach_capacity
    attach_capacity(result)
    from wind_reference import reference_audit
    result['windReferenceAudit']=reference_audit(result)
    from latest_models import collect_latest
    result['latestAuxiliary']=collect_latest(result,auth)
    return result


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f1f5f9;color:#172033;font:15px/1.6 system-ui,Segoe UI,sans-serif}
.hero{background:#10213a;color:white;padding:24px 30px;border-bottom:4px solid #38bdf8}.hero h1{font-size:28px;margin:4px 0}.hero p{margin:4px 0;color:#cbd5e1}
main{max-width:1500px;margin:22px auto;padding:0 18px}.summary,.timing{background:white;border:1px solid #e2e8f0;border-radius:10px;padding:16px 22px;margin-bottom:16px}.summary h2{margin:0;font-size:20px}
.notice{background:#fffbeb;color:#854d0e;padding:12px;border:1px solid #fde68a;border-radius:8px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.card{min-width:0;background:white;border:1px solid #e2e8f0;border-radius:10px;padding:10px}.card header{display:flex;justify-content:space-between;align-items:center;gap:8px}.card h2{font-size:14px;margin:0}button{cursor:pointer;border:1px solid #cbd5e1;border-radius:6px;padding:6px 10px;background:#f8fafc;color:#334155}.footer{font-size:11px;color:#64748b;margin:18px 0}
.model-block{margin-bottom:22px}.model-heading{margin:18px 0 12px;padding:10px 14px;border-left:4px solid #2563eb;background:#eaf2ff;font-size:23px;break-after:avoid}.model-block.magma .model-heading{border-color:#f97316;background:#fff3e7}
.model-block>.grid{display:block}.chart-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-bottom:14px}
.chart-caption{font-size:10px;line-height:1.25;color:#64748b;margin:5px 0}
dialog{width:min(1450px,95vw);max-width:95vw;border:0;border-radius:12px;padding:16px}dialog::backdrop{background:#0f172a99}.dialog-header{display:flex;justify-content:space-between;align-items:center}#expanded-plot{height:70vh;min-height:350px}
@media(max-width:850px){.grid,.chart-pair{grid-template-columns:1fr}main{padding:0 8px}.hero{padding:20px 16px}}
@media print{button,dialog{display:none}.hero{background:white;color:#172033}.hero p{color:#475569}.grid{display:block}.card{break-inside:avoid;margin-bottom:12px}body{background:white}}
"""


def render_legacy(data):
    plots=figures(data)
    brief=weather_tldr(data);brief_rows=[]
    for row in brief['rows']:
        direction=row['direction']
        change=('up ' if direction=='higher' else 'down ')+whole_label(abs(row['change']))+' GW' if direction!='unchanged' else 'unchanged'
        qualifier=' <span class="tldr-qualifier">('+html.escape(row['qualifier'])+')</span>' if row['qualifier'] else ''
        brief_rows.append('<li><span class="tldr-marker tldr-'+direction+'" aria-label="'+direction+'"></span> <b>'+html.escape(row['tenor'])+'</b>, '+html.escape(row['delivery'])+
            ': <b>'+whole_label(row['level'])+' GW</b>, <b class="tldr-change">'+change+'</b>'+qualifier+'.</li>')
    tldr=('<section class="summary tldr" id="weather-tldr"><h2>TL;DR · '+html.escape(brief['heading'])+'</h2><ul>'+
        ''.join(brief_rows or ['<li>Complete UK tenor comparisons unavailable.</li>'])+'</ul>'+
        '<p><b>Rest of NWE:</b> '+html.escape(brief['regional'])+'</p><p><b>MAGMA cross-check:</b> '+html.escape(brief['magma'])+'</p>'+
        ('<p class="tldr-qualifier">'+html.escape(brief['qualification'])+'</p>' if brief['qualification'] else '')+'</section>')
    def overview_items(source,current='t00',reference='y00'):
        rows=[]
        for item in model_agreement(source,current,(reference,)):
            levels=item['levels'];comparison=next(iter(item['comparisons']),None)
            lead=f'<b>{html.escape(item["tenor"])} · EC ENS {levels["eceps"]:.1f} GW</b>'
            if comparison:
                r=comparison['revisions'];ref=html.escape(label(source,'eceps',reference))
                lead+=f', <b>{r["eceps"]:+.1f} GW</b> vs {ref}. '
                same=revision_direction(r['eceps'])==revision_direction(r['magma'])
                lead+=f'MAGMA {levels["magma"]:.1f} GW ({r["magma"]:+.1f} GW); '+('same direction.' if same else 'different revision direction.')
            else:lead+='. Reference comparison unavailable. '+f'MAGMA {levels["magma"]:.1f} GW.'
            rows.append('<li>'+lead+'</li>')
        return rows
    headlines=overview_items(data)
    if not headlines:
        headlines=['<li>No complete paired tenor levels available for today.</li>']
    latest=''
    if data.get('deliveryCycle')=='06':
        updates=overview_items(data,'t06','t00')
        latest=('<section class="summary"><h2>UK · Latest 06Z short-horizon update</h2><ul>'+''.join(updates)+'</ul></section>')
    pairing=[]
    for slot,pair in data['alignment']['pairs'].items():
        qualification='verified availability' if pair['method']=='actual' else 'scheduled completion — approximate'
        pairing.append(f'<li><b>{html.escape(label(data,"eceps",slot))}</b>: {qualification} '
                       f'{clock(pair["anchor"],True)} → MAGMA {clock(pair["magmaIssue"],True)} '
                       f'(<b>{pair["gapMinutes"]:g} min gap</b>).</li>')
    qualification=('Schedule-based pairing is approximate, not verified MetDesk publication time. '
                   'Pre-schedule delivery and processing can change actual arrivals. '
                   if any(p['method']=='schedule' for p in data['alignment']['pairs'].values()) else '')
    coverage=[]
    for slot in data['issues']['eceps']:
        matched=[day for day,a,b in zip(data['dates'],paired_values(data,'eceps',slot),paired_values(data,'magma',slot))
                 if a is not None and b is not None]
        if matched:
            coverage.append(f'{label(data,"eceps",slot)}: {matched[0]}–{matched[-1]} ({len(matched)} days)')
    notices=''.join('<p class="notice">'+html.escape(w)+'</p>' for w in data['warnings'])
    if data['status']=='partial':
        notices=('<p class="notice"><b>Partial report:</b> required current/reference paired forecasts are missing. '
                 'No older date has been substituted.</p>'+notices)
    def card(p):
        caption='<p class="chart-caption">'+html.escape(p['caption'])+'</p>' if p.get('caption') else ''
        return (f'<article class="card"><header><h2>{html.escape(p["title"])}</h2>'
                f'<button data-chart="{p["id"]}">Expand ⤢</button></header>'+caption+
                f'<div id="{p["id"]}"></div></article>')
    def vertical_order(items):
        # Two columns: daily levels above daily revisions, tenor levels above
        # tenor revisions. Preserve four-chart compact landscape pages.
        return [items[i] for i in (0,2,1,3)] if len(items)==4 else items
    blocks={}
    for model in NAMES:
        model_plots=[p for p in plots if p['id'].startswith(model+'-')]
        cards=[card(p) for p in vertical_order(model_plots)]
        pairs=''.join('<div class="chart-pair">'+''.join(cards[i:i+2])+'</div>' for i in range(0,len(cards),2))
        blocks[model]=(f'<section class="model-block {model}" id="model-{model}">'
                      f'<h2 class="model-heading">{NAMES[model]} · wind generation &amp; revisions</h2>'
                      '<div class="grid">'+pairs+'</div></section>')
    uk_forecasts=uk_model_forecasts(data)
    ordered_forecasts=vertical_order(uk_forecasts)
    uk_forecast_section=('<section class="model-block" id="uk-model-forecasts">'
        '<h2 class="model-heading">UK · EC ENS vs MAGMA forecasts and latest revision direction</h2>'
        '<div class="grid">'+''.join('<div class="chart-pair">'+''.join(card(p) for p in ordered_forecasts[i:i+2])+'</div>'
                                    for i in range(0,len(ordered_forecasts),2))+'</div></section>')
    plots.extend(uk_forecasts)
    regional_sections={model:[] for model in NAMES}
    regional_summaries=[]
    regional_overviews=[]
    regional_direction=[]
    for region_id,region in data.get('regions',{}).items():
        regional_plots=figures(region)
        agreement=overview_items(region)
        current='t06' if data.get('deliveryCycle')=='06' else 't00'
        reference='t00' if current=='t06' else 'y00'
        cross=regional_ec_comparison(data,region,current,reference)
        cross_rows=[]
        for item in cross:
            r=item['revisions']
            cross_rows.append('<li><b>'+html.escape(item['tenor'])+f': UK {r["UK"]:+.1f} GW / NWE {r["NWE"]:+.1f} GW.</b> '+
                              html.escape(item['assessment'])+'.</li>')
        regional_direction.append('<section class="summary ec-regional-direction"><h2>EC ENS · UK vs NWE direction</h2>'+
            '<p>'+html.escape(label(data,'eceps',current)+' vs '+label(data,'eceps',reference))+'. NWE excludes UK.</p><ul>'+
            ''.join(cross_rows or ['<li>No matching complete regional comparison.</li>'])+'</ul></section>')
        basket=', '.join(region['countryBasket'].values())
        basket_note=('<p class="basket-note"><b>Country basket:</b> '+html.escape(basket)+
                     '. UK excluded; totals require all six countries.</p>')
        intraday=''
        if data.get('deliveryCycle')=='06':
            updates=overview_items(region,'t06','t00')
            intraday='<h2>NWE · Latest 06Z short-horizon update</h2><ul>'+''.join(updates)+\
                       '</ul>'
        regional_overviews.append('<div class="region-overview"><section class="summary">'
             +intraday+
             '</section><section class="summary"><h2>NWE · EC ENS overview · 00Z baseline</h2><ul>'+
             ''.join(agreement or ['<li>Complete regional tenor comparisons unavailable.</li>'])+'</ul></section>'+basket_note+'</div>')
        for model in NAMES:
            model_plots=[p for p in regional_plots if p['id'].startswith(model+'-')]
            for p in model_plots:
                p['id']=region_id+'-'+p['id']
                p['title']='NWE · '+p['title']
            cards=[card(p) for p in vertical_order(model_plots)]
            pairs=''.join('<div class="chart-pair">'+''.join(cards[i:i+2])+'</div>' for i in range(0,len(cards),2))
            regional_sections[model].append(f'<section class="model-block {model}" id="model-{region_id}-{model}">'
                f'<h2 class="model-heading">NWE excluding UK · {NAMES[model]} wind generation &amp; revisions</h2>'+
                '<div class="grid">'+pairs+'</div></section>')
        plots.extend(regional_plots)
    comparison_sections=[]
    for region in data.get('regions',{}).values():
        comparisons=proportional_comparisons(data,region)
        comparison_order=vertical_order(comparisons)
        comparison_sections.append('<section class="model-block" id="comparison-models">'
            '<h2 class="model-heading">NWE vs UK · EC ENS and MAGMA proportional wind changes</h2>'+
            '<div class="grid">'+''.join('<div class="chart-pair">'+''.join(card(p) for p in comparison_order[i:i+2])+'</div>'
                                        for i in range(0,len(comparison_order),2))+'</div></section>')
        plots.extend(comparisons)
    percentages=[abs(float(v)) for p in plots for t in p['figure']['data'] if t.get('yaxis')=='y2' or p.get('percentOnly')
                 for v in t['y'] if v is not None]
    percent_bound=max(10,math.ceil(max(percentages,default=0)/10)*10)
    for p in plots:
        shade_weekends(p)
        if 'yaxis2' in p['figure']['layout']:
            p['figure']['layout']['yaxis2']['range']=[-percent_bound,percent_bound]
        if p.get('percentOnly'):
            p['figure']['layout']['yaxis']['range']=[-percent_bound,percent_bound]
    timing_box=('<section class="timing"><b>Matched forecast timing</b><ul>'+''.join(pairing)+'</ul><p>'+html.escape(qualification)+
             'Only completed MAGMA hourly archives are used. EC 00Z/06Z denotes the model cycle, not its publication hour.</p>'
             '<p><b>Paired coverage:</b> '+html.escape('; '.join(coverage) or 'Unavailable')+'.</p>'
             '<p>Tomorrow onward; only whole tenors. Missing dates are omitted, never extrapolated. '
             'UK revision axes use GW; tenor labels also show reference-relative %. NWE uses regional totals, without country breakdowns; '
             'UK and NWE tenor revision bars show GW with reference-relative % underneath, without percentage lines or right axes. '
             'Separate NWE-vs-UK panels share the same % scale. '
             'Bal-Wk 06Z means use available paired 06Z values plus the preceding corresponding 00Z run for the uncovered tail: '
             'today 06Z uses today 00Z, Friday 06Z uses Friday 00Z, and MAGMA uses those cycles’ paired snapshots. '
             'These are 00Z-backed blended means, not fully refreshed 06Z forecasts. Other tenors still require full 06Z coverage. '
             'UK model revision comparisons show the latest paired update only: same side of zero means the same revision direction, '
             'opposite sides mean disagreement; the main model charts retain historical comparisons. '
             'Daily revisions use bars without value labels or total lines. Tenor labels show GW and reference-relative %.</p>'+
             ('<p><b>MetDesk seasonal norm:</b> daily wind-generation climatology from PowerGen /climate, '
              'retrieved '+html.escape(clock(data['seasonalNorm']['retrievedAt'],True))+'. '
              'The reference period and capacity adjustment are not specified by MetDesk documentation; this is not labelled a five-year average. '
              'NWE excludes UK and is summed only where all six country normals are present. Forecast retrieval time is unchanged.</p>'
              if data.get('seasonalNorm') else '')+'</section>')
    bundle=get_plotlyjs().replace('</script','<\\/script')
    encoded=json.dumps(plots,cls=PlotlyJSONEncoder,ensure_ascii=False).replace('</','<\\/')
    report=('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>MetDesk Weather | '+data['date']+'</title><style>'+STYLE+
            '.overview-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}'
             '.overview-grid .summary h3{font-size:15px}'
             '.tldr{border-left:4px solid #2563eb;background:#f8fafc;break-inside:avoid}.tldr ul{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 20px;list-style:none;padding:0;margin:9px 0}.tldr p{margin:5px 0}.tldr-marker{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:4px;vertical-align:baseline;background:#94a3b8}.tldr-marker.tldr-lower{background:#dc2626}.tldr-marker.tldr-higher{background:#16a34a}.tldr-qualifier{color:#64748b;font-size:.9em}'
            '.basket-note{border:1px solid #cbd5e1;border-radius:6px;background:#f8fafc;padding:10px 12px;margin:12px 0;font-size:12px;break-inside:avoid}'
            '</style><script>__WEATHER_PLOTLY_BUNDLE__</script></head><body>'
            '<div class="hero"><h1>MetDesk Weather · '+date.fromisoformat(data['date']).strftime('%d %B %Y')+'</h1>'
            '<p>UK metered + embedded wind · daily Base means in GW · EC ENS and MAGMA</p>'
             '<p>Retrieved '+clock(data['retrievedAt'],True)+' · '+data['status']+'</p></div><main>'+tldr+notices+
             '<div class="overview-grid"><div class="region-overview">'+latest+
             '<section class="summary"><h2>UK · EC ENS overview · 00Z full-horizon baseline</h2><ul>'+''.join(headlines)+
             '</ul></section></div>'+''.join(regional_overviews)+'</div>'+''.join(regional_direction)
             +blocks['eceps']+''.join(regional_summaries)+''.join(regional_sections['eceps'])
             +''.join(comparison_sections)+blocks['magma']+''.join(regional_sections['magma'])+uk_forecast_section
             +timing_box+'<p class="footer">MetDesk PowerGen V2 · UK GB_met_emb; NWE six-country basket excluding UK · interval=base. '
            'Interactive charts are embedded for offline use. No trades, CSS, exposure or recommendations.</p></main>'
            '<dialog id="zoom-dialog"><div class="dialog-header"><h2 id="zoom-title"></h2><button id="close-zoom">Close ✕</button></div>'
            '<div id="expanded-plot"></div></dialog><script>const plots='+encoded+';'+"""
const config={responsive:true,displaylogo:false};
window.weatherReady=Promise.all(plots.map(p=>Plotly.newPlot(p.id,p.figure.data,p.figure.layout,config)));
const dialog=document.getElementById('zoom-dialog');
document.querySelectorAll('[data-chart]').forEach(button=>button.addEventListener('click',()=>{
 const source=plots.find(p=>p.id===button.dataset.chart);
 const layout=JSON.parse(JSON.stringify(source.figure.layout));
 layout.height=Math.max(350,Math.round(innerHeight*.7));layout.font.size=13;
 document.getElementById('zoom-title').textContent=source.title;
 dialog.showModal();Plotly.newPlot('expanded-plot',source.figure.data,layout,config);
}));
document.getElementById('close-zoom').addEventListener('click',()=>dialog.close());
dialog.addEventListener('close',()=>Plotly.purge('expanded-plot'));
 </script></body></html>""")
    # Presentation only: do not modify ISO timestamps or the bundled library.
    report=report.replace('00Z-backed','blended')
    report=re.sub(r'(?<![\d:])00[Zz]\b','0z',report)
    return report.replace('__WEATHER_PLOTLY_BUNDLE__',bundle)


def render(data):
    from compact_weather import render as compact_render
    return compact_render(data)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--date',type=date.fromisoformat,default=datetime.now(ZoneInfo('Europe/London')).date())
    parser.add_argument('--output',type=Path)
    parser.add_argument('--preview',type=Path)
    parser.add_argument('--publication-times',type=Path)
    parser.add_argument('--input',type=Path,help='Render a supplied saved snapshot without querying the API')
    parser.add_argument('--ppa-input',type=Path,help='Verified same-date asset/contract SQL snapshot')
    parser.add_argument('--inventory-input',type=Path)
    parser.add_argument('--backtest-input',type=Path)
    parser.add_argument('--token-stdin',action='store_true')
    parser.add_argument('--overwrite',action='store_true')
    parser.add_argument('--uk-only',action='store_true',help='Explicitly omit the approved NWE regional view')
    args=parser.parse_args()
    output=args.output or Path.home()/'Desktop/Claude/Weather'/args.date.isoformat()/'wind_weather.html'
    outputs=[output,output.with_name('weather_data.json')]+([args.preview] if args.preview else [])
    if not args.overwrite and any(p.exists() for p in outputs):
        parser.error('Existing output found; inspect it before using --overwrite')
    if args.input:
        data=json.loads(args.input.read_text(encoding='utf-8'))
        if data['date']!=args.date.isoformat():
            parser.error('The saved snapshot date does not match the requested date')
    else:
        token=sys.stdin.readline().strip() if args.token_stdin else os.environ.get('METDESK_TOKEN','').strip()
        if not token and not args.token_stdin:
            token=load_token()
        if not token:
            token=getpass.getpass('MetDesk API token (not saved): ').strip()
        token=token[4:].strip() if token.lower().startswith('jwt ') else token
        if not token:
            parser.error('A MetDesk token is required')
        actual=json.loads(args.publication_times.read_text(encoding='utf-8')) if args.publication_times else None
        try:
            data=collect(args.date,'jwt '+token,actual,include_nwe=not args.uk_only)
        except (HTTPError,URLError,ValueError,TimeoutError) as exc:
            parser.exit(1,'MetDesk retrieval failed: '+type(exc).__name__+' (no older data substituted).\n')
    if args.ppa_input:
        data['ppaReceipts']=json.loads(args.ppa_input.read_text(encoding='utf-8'))
        from ppa_report import rows
        rows(data)
    if args.inventory_input:
        data['ppaInventory']=json.loads(args.inventory_input.read_text(encoding='utf-8'))
        from ppa_context import inventory
        inventory(data)
    if args.backtest_input:
        data['ppaBacktest']=json.loads(args.backtest_input.read_text(encoding='utf-8'))
        from ppa_context import backtest_summary
        backtest_summary(data)
    page=render(data)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(page,encoding='utf-8')
    output.with_name('weather_data.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
    if args.preview:
        args.preview.parent.mkdir(parents=True,exist_ok=True)
        args.preview.write_text(page,encoding='utf-8')
    chart_count=len(BeautifulSoup(page,'html.parser').select('.card'))
    print(json.dumps({'file':str(output.resolve()),'preview':str(args.preview.resolve()) if args.preview else None,
                      'date':data['date'],'retrievedAt':data['retrievedAt'],'status':data['status'],
                      'charts':chart_count,'issues':data['issues'],
                      'regions':list(data.get('regions',{})),'alignment':data['alignment'],'warnings':data['warnings']}))


if __name__=='__main__':
    main()
