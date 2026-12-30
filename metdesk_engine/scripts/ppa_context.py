"""PPA identity/capacity and honest historical revision-reconciliation context."""
from collections import defaultdict
from datetime import date,timedelta,datetime
import html
import math
import statistics

from wind_charts import tenors


def inventory(data):
    raw=data.get('ppaInventory')
    if not raw:return None
    if raw['date']!=data['date']:raise ValueError('Inventory report date mismatch')
    contracts=raw['contracts'];ids=[r['id'] for r in contracts]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate PPA register interval')
    days=sorted({r['day'] for r in data.get('ppaReceipts',{}).get('rows',[])})
    daily=[]
    for day in days:
        active=[r for r in contracts if r['start']<=day<r['end'] and r['tariffFrom']<=day<r['tariffTo']]
        if len(active)!=len({r['mpan'] for r in active}):raise ValueError('Overlapping PPA meter rows')
        expected={r['expectedSites'] for r in data['ppaReceipts']['rows'] if r['day']==day}
        if expected and expected!={len(active)}:raise ValueError('Inventory does not cover the forecast portfolio')
        daily.append({'day':day,'active':active,'grossMW':sum(r['capacityMW'] for r in active),
                      'netMW':sum(r['capacityMW']*r['offtake'] for r in active)})
    if any(not math.isfinite(r['capacityMW']) or r['capacityMW']<0 or not 0<=r['offtake']<=1 for r in contracts):
        raise ValueError('Invalid PPA capacity or allocation')
    first=daily[0] if daily else {'active':contracts,'grossMW':sum(r['capacityMW'] for r in contracts),
                                'netMW':sum(r['capacityMW']*r['offtake'] for r in contracts)}
    return {'contracts':contracts,'rows':len(first['active']),'meters':len({r['mpan'] for r in first['active']}),
            'grossMW':first['grossMW'],'netMW':first['netMW'],'daily':daily,'checkedAt':raw['checkedAt']}


def portfolio_header(data):
    info=inventory(data)
    if not info:return '<p><b>PPA inventory unavailable:</b> no verified matching contract/capacity snapshot.</p>'
    variation=''
    if info['daily'] and len({(len(r['active']),r['netMW']) for r in info['daily']})>1:
        variation=' Capacity varies by delivery date: '+f'{min(r["netMW"] for r in info["daily"]):.3f}–{max(r["netMW"] for r in info["daily"]):.3f} MW share-weighted.'
    return '<p><b>'+str(info['rows'])+' pay-as-produced PPA register entries / '+str(info['meters'])+' metering points · '+f'{info["grossMW"]:.3f} MW registered nameplate · {info["netMW"]:.3f} MW share-weighted capacity (first delivery day).</b>'+variation+'</p><p class="small">Only active wind pay_as_produced contracts enter these deltas. Pay_as_forecast and fixed-volume base-load blocks are excluded. Entries are contract/meter rows, not a deduplicated count of physical wind farms. The complete named capacity list follows. Registered capacity is an inventory measure, not a national-wind-to-PPA scaling factor.</p>'


def percentile(values,q):
    if not values:return None
    ordered=sorted(values);p=(len(ordered)-1)*q;a=int(p);b=min(a+1,len(ordered)-1)
    return ordered[a]+(ordered[b]-ordered[a])*(p-a)


def backtest_summary(data):
    raw=data.get('ppaBacktest')
    if not raw:return None
    if raw['date']!=data['date'] or raw.get('sourceTimezone')!='UTC':raise ValueError('Backtest snapshot date/timezone mismatch')
    pairs=[];seen=set()
    for r in raw['rows']:
        key=(r['forecastDay'],r['deliveryDay'])
        if key in seen:raise ValueError('Duplicate backtest forecast/delivery pair')
        seen.add(key)
        if r['forecastDay']>=data['date']:raise ValueError('Backtest includes the report forecast date')
        if r.get('duplicatePeriods') or r.get('duplicateContracts'):continue
        a,b=r.get('predictedDeltaMW'),r.get('bookDeltaMW')
        if a is None or b is None:continue
        if not all(math.isfinite(x) for x in (a,b)):raise ValueError('Nonfinite backtest delta')
        pairs.append(r)
    if not pairs:return {'pairs':0,'raw':raw,'byTenor':[]}
    by_day=defaultdict(dict)
    for r in pairs:by_day[r['forecastDay']][r['deliveryDay']]=r
    historical=defaultdict(list)
    for forecast_day,delivery in by_day.items():
        for name,start,end in tenors(forecast_day):
            key=name.split(' (')[0]
            if key not in ('Bal-Wk','WE','Wk+1','WE+1'):continue
            dates=[(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
            selected=[delivery.get(d) for d in dates]
            if any(r is None for r in selected):continue
            hours=sum(r['hours'] for r in selected)
            a=sum(r['predictedDeltaMW']*r['hours'] for r in selected)/hours
            b=sum(r['bookDeltaMW']*r['hours'] for r in selected)/hours
            historical[key].append({'forecastDay':forecast_day,'predictedMW':a,'bookMW':b})
    from ppa_report import tenor_rows
    current={r['tenor'].split(' (')[0]:r['changes'].get('t00_vs_reference') for r in tenor_rows(data)[0]}
    rows=[]
    for key in ('Bal-Wk','WE','Wk+1','WE+1'):
        values=historical[key];absolute=[abs(r['bookMW']) for r in values];today=current.get(key)
        rows.append({'tenor':key,'n':len(values),'todayMW':today,
            'medianAbsMW':percentile(absolute,.5),'p90AbsMW':percentile(absolute,.9),
            'todayAbsPercentile':100*sum(v<=abs(today) for v in absolute)/len(absolute) if absolute and today is not None else None,
            'allocationMAEMW':statistics.mean(abs(r['predictedMW']-r['bookMW']) for r in values) if values else None})
    return {'pairs':len(pairs),'forecastDates':len(by_day),'excluded':len(raw['rows'])-len(pairs),
        'start':raw['start'],'end':raw['end'],'maeMW':statistics.mean(abs(r['predictedDeltaMW']-r['bookDeltaMW']) for r in pairs),
        'maxErrorMW':max(abs(r['predictedDeltaMW']-r['bookDeltaMW']) for r in pairs),
        'contractRange':[min(r['contracts'] for r in pairs),max(r['contracts'] for r in pairs)],'byTenor':rows,'raw':raw}


def backtest_html(data):
    result=backtest_summary(data)
    if not result:return '<div class="ppa-backtest"><h3>Historical check</h3><p>No verified historical comparison attached. No accuracy or calibration claim is made.</p></div>'
    if not result['pairs']:return '<p>Historical matching returned no complete pairs; validation unavailable.</p>'
    def fmt(x):return 'Unavailable' if x is None else f'{x:.1f}'
    cells=[]
    for r in result['byTenor']:
        values=[r['tenor'],str(r['n']),fmt(r['todayMW']),fmt(r['medianAbsMW']),fmt(r['p90AbsMW']),
                fmt(r['todayAbsPercentile'])+'%' if r['todayAbsPercentile'] is not None else 'Unavailable']
        cells.append('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in values)+'</tr>')
    header=['Tenor','Historic samples','Current 0z vs 18z/12z Δ MW','Historic median |Δ| MW','Historic P90 |Δ| MW','Current |Δ| percentile']
    residual='<0.001 MW' if result['maxErrorMW']<.001 else f'{result["maxErrorMW"]:.3f} MW'
    unusual=[r['tenor'] for r in result['byTenor'] if r['todayAbsPercentile'] is not None and r['todayAbsPercentile']>=90]
    current_available=any(r['todayMW'] is not None for r in result['byTenor'])
    assessment=('Current 0z PPA tenor deltas are unavailable; no current-versus-history magnitude comparison can be made.' if not current_available else
                'Larger-than-usual absolute revision (at/above historical 90th percentile): '+', '.join(unusual)+'.' if unusual else
                'The available current tenor deltas are below the historical 90th-percentile absolute change in this small sample.')
    return '<div class="ppa-backtest"><h3>Historical revision check · '+html.escape(result['start']+' to '+result['end'])+'</h3><p class="small"><b>'+str(result['pairs'])+' complete forecast-day/delivery-day pairs across '+str(result['forecastDates'])+' morning forecast dates</b>; '+str(result['excluded'])+' incomplete pairs excluded. Reconstructed receipt changes versus stored contracted-book changes: maximum allocation residual <b>'+html.escape(residual)+'</b>.</p><table><thead><tr>'+''.join('<th>'+html.escape(h)+'</th>' for h in header)+'</tr></thead><tbody>'+''.join(cells)+'</tbody></table><p class="small">'+html.escape(assessment)+'</p><p class="small"><b>This is not independent forecast-accuracy backtesting.</b> Both series share upstream asset forecasts: the near-zero residual verifies allocation/conversion mechanics, not weather skill or metered generation. Historical capacity/meter composition varied ('+str(result['contractRange'][0])+'–'+str(result['contractRange'][1])+' register entries); this is not a fixed-cohort calibration. Current register date-effective terms reconstruct past allocations and may not reproduce every past contract amendment. Historical tenor samples overlap, are correlated and number only 14 forecast dates; magnitude percentiles are descriptive, not confidence bands. No automatic calibration factor is applied.</p></div>'


def inventory_html(data):
    info=inventory(data)
    if not info:return ''
    contracts=sorted(info['contracts'],key=lambda r:(-r['capacityMW'],r['site']))
    midpoint=(len(contracts)+1)//2;tables=[]
    for half in (contracts[:midpoint],contracts[midpoint:]):
        rows=[]
        for r in half:
            rows.append('<tr><td>'+html.escape(r['site'])+'</td><td>'+f'{r["capacityMW"]:.3f}'+'</td><td>'+f'{r["offtake"]*100:.0f}%'+'</td></tr>')
        tables.append('<table><thead><tr><th>PPA / metering-point name</th><th>Registered MW</th><th>Offtake</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table>')
    intro='<p><b>'+str(info['rows'])+' register entries / '+str(info['meters'])+' meter points · '+f'{info["grossMW"]:.3f} MW gross / {info["netMW"]:.3f} MW share-weighted.</b> Register retrieved '+html.escape(info['checkedAt'])+' UTC.</p>'
    return '<section class="summary ppa ppa-inventory"><h2>Wind PPA population · names and registered capacity</h2>'+intro+'<div class="inventory-grid">'+''.join(tables)+'</div><p class="small">Date-effective wind pay_as_produced only. “ppa_fixed” is a pricing category, not fixed-volume supply. Meter counts are not deduplicated physical-farm counts.</p></section>'
