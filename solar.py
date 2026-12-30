"""PowerGen solar-generation adapter; shares generation maths, never wind data.

The legacy generation schema uses a field named `wind` for base arrays. Every
solar payload is explicitly metric=solar and isolated in the solar RAM cache.
Only element=solar supplier values populate its run history and climatology.
"""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import backend,history,country_view

def seed(day,metric='solar'):
    service=backend.engine('run_weather');reference=service.reference_date(day)
    dates=[(day+timedelta(days=i)).isoformat() for i in range(1,15)]
    empty={model:{slot:[None]*14 for slot in backend.SLOTS} for model in ('eceps','magma')}
    data={'metric':metric,'date':day.isoformat(),'referenceDate':reference.isoformat(),
          'referenceMode':'last_friday' if day.weekday() in (0,5,6) else 'previous_calendar_day',
          'retrievedAt':datetime.now(timezone.utc).isoformat(),'dates':dates,'unit':'GW daily average',
           'windDefinition':metric.title()+' generation: PowerGen element='+metric+', interval=base daily average MW converted to GW',
          'issues':{m:{s:None for s in backend.SLOTS} for m in empty},'wind':deepcopy(empty),
          'rawRuns':{},'alignment':{'pairs':{}},'warnings':[]}
    data['regions']={'nwe':{'metric':metric,'date':data['date'],'referenceDate':data['referenceDate'],
          'dates':dates,'issues':deepcopy(data['issues']),'wind':deepcopy(empty),
           'countryBasket':{c:backend.DISPLAY_COUNTRIES[c] for c in sorted(backend.generation_countries(metric))},'countryRuns':{}}}
    return data

def collect(day):
    with backend.refresh_transaction():
        path=backend.save_snapshot(seed(day))
        path=country_view.collect(history.collect(path))
        data=backend.load_snapshot(path)
        if not any(r['models']['eceps']['issue'] and any(v is not None for v in r['models']['eceps']['scopes']['UK']) for r in data['runHistory']['runs'].values()):
            raise RuntimeError('No verified EC ENS solar-generation forecasts available')
        climate=data.get('countryClimate',{});empty=[None]*len(data['dates'])
        data['seasonalNorm']=deepcopy(climate.get('GB_met_emb',{}))
        data['regions']['nwe']['seasonalNorm']={'values':backend.engine('run_weather').sum_country_values([climate.get(c,{}).get('values',empty) for c in sorted(backend.SOLAR_COUNTRIES)]),
            'referencePeriod':'Supplier unspecified','source':'PowerGen /climate element=solar; strict FR/DE/NL/BE/DK sum; Ireland excluded'}
        return backend.save_snapshot(data)
