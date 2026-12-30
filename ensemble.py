"""Validate member labels against the saved supplier mean before percentiles."""
import math

import history


def population_audit(data,issue,model='eceps'):
    run=history.member_run(data,issue,model)
    if not run:return {'ids':[],'excluded':[],'status':'unavailable','note':'No member snapshot saved for this issue.'}
    countries=run.get('countryMembers',{})
    populations=[p for p in countries.values() if p]
    if not populations:populations=[p for p in run.get('scopes',{}).values() if p]
    ids=sorted(set().union(*(set(p) for p in populations)) if populations else set(),key=lambda m:(not m.isdigit(),int(m) if m.isdigit() else 0))
    ids=[m for m in ids if m.isdigit()]
    suspect=[member for member in ids if populations and all(member in pop
        and any(value is not None for value in pop[member])
        and all(value==0 for value in pop[member] if value is not None) for pop in populations)]
    if not suspect:
        return {'ids':ids,'excluded':[],'status':'saved_population','note':f'{len(ids)} numbered members as saved; control excluded from percentiles.'}
    keep=[m for m in ids if m not in suspect]
    means=data.get('runHistory',{}).get('runs',{}).get(issue,{}).get('models',{}).get(model,{}).get('countryRuns',{})
    errors=[];tolerances=[];relative=[];valid_countries=set();valid_dates=set()
    for country,pop in countries.items():
        target=means.get(country,{}).get('values',[])
        for i,mean in enumerate(target):
            if mean is None:continue
            vals=[pop.get(member,[])[i] if i<len(pop.get(member,[])) else None for member in [*keep,'control']]
            if vals and all(value is None for value in vals):continue
            if not vals or any(v is None or not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals):
                return {'ids':[],'excluded':[],'suspect':suspect,'status':'unverified',
                    'note':'All-zero member labels found but remaining population cannot be reconciled completely; P10–P90 hidden.'}
            error=abs(sum(vals)/len(vals)-mean)
            errors.append(error)
            # Saved means and member payloads have separate retrieval times.
            # Use an EXPLICIT tight consistency threshold, not an exact-equality
            # or supplier-membership claim: 0.05% plus 0.00002 GW rounding.
            tolerances.append(.00002+abs(mean)*.0005)
            relative.append(100*error/abs(mean) if mean else 0.)
            valid_countries.add(country);valid_dates.add(i)
    maximum=max(errors,default=float('inf'))
    # Do NOT remove a zero member simply for being zero. Require multi-country,
    # multi-date reconciliation to the independently stored exact-issue mean.
    if keep and len(valid_countries)>=2 and len(valid_dates)>=2 and all(e<=t for e,t in zip(errors,tolerances)):
        return {'ids':keep,'excluded':suspect,'status':'mean_reconciled_subset',
                'checkedPairs':len(errors),'maxMeanResidualGW':maximum,'maxMeanResidualPct':max(relative),'tolerancePct':.05,
                'note':f'{len(keep)}-member subset used; {len(suspect)} all-zero labels excluded. Subset + control is consistent with the separately saved supplier mean across {len(errors)} country/date pairs (max difference {maximum:.6f} GW / {max(relative):.4f}%; tolerance 0.05% plus rounding). This is a data-quality inference, not independently confirmed supplier member-count metadata. Raw data retained.'}
    return {'ids':[],'excluded':[],'suspect':suspect,'status':'unverified',
            'maxMeanResidualGW':maximum if math.isfinite(maximum) else None,
            'note':'All-zero member labels cannot be validated against the supplier mean; P10–P90 hidden rather than showing a misleading zero band.'}
