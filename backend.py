"""Wind-only adapter for the user's existing, tested MetDesk collector.

No PPA/Databricks/Slack/Drive access. Credentials stay on the server; explicit
refresh retrieves forecasts into a shared memory cache, never forecast files.
"""
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import importlib
import math
import os
from pathlib import Path
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4
from collections import OrderedDict
import memory_store

APP_DIR = Path(__file__).resolve().parent
# Immutable payload generations live only in this server process. These Path
# handles identify cache entries; they are never opened as filesystem paths.
_store = memory_store.get()
_snapshots = _store['wind']
_published = _store['published']
_cache_lock = _store['wind_lock']
_refresh_lock = _store['refresh_lock']
_solar_snapshots = _store.setdefault('solar',OrderedDict())
_solar_published = _store.setdefault('solar_published',[])
_transaction = ContextVar('metdesk_cache_transaction', default=None)
CACHE_LIMIT = 30
COUNTRIES = {"IE", "FR", "DE", "NL", "BE", "DK"}
SOLAR_COUNTRIES = COUNTRIES-{'IE'}
DISPLAY_COUNTRIES = {"GB_met_emb":"UK", "IE":"Ireland", "FR":"France", "DE":"Germany",
                     "NL":"Netherlands", "BE":"Belgium", "DK":"Denmark", "ES":"Spain", "IT":"Italy"}
SLOTS = ("y00", "y06", "t00", "t06")
MODELS = {"eceps": "EC ENS", "magma": "MAGMA", "gfsop": "GFS op", "gfsens":"GFS ENS",
          "ecaifs":"EC AIFS", "ecaifsens":"EC AIFS ENS", "mdaifcno":"MDai-FCN op", "mdaifcne":"MDai-FCN ENS"}
ENSEMBLE_KEYS={'eceps':'ensembleMembers','gfsens':'gfsEnsembleMembers',
               'ecaifsens':'ecAifsEnsembleMembers','mdaifcne':'mdaiEnsembleMembers'}
ROOT_KEYS = {
    'metric',
    "date", "retrievedAt", "referenceDate", "referenceMode", "windDefinition",
    "location", "unit", "dates", "issues", "wind", "rawRuns", "alignment",
    "warnings", "status", "regions", "seasonalNorm", "climateSource",
    "crossChecks", "capacityReference", "windReferenceAudit", "latestAuxiliary",
    "deliveryCycle", "appSnapshotSavedAt",
    "ensembleMembers",
    "runHistory",
    "countryClimate", "countryExtension",
    "gfsEnsembleMembers", "gfsEnsembleExtension",'ecAifsEnsembleMembers','mdaiEnsembleMembers',
}
REGION_KEYS = ROOT_KEYS | {"countryBasket", "countryRuns"}


def engine_directory():
    override = os.environ.get("METDESK_ENGINE_DIR", "").strip()
    candidates = ([Path(override).expanduser()] if override else []) + [
        APP_DIR / "metdesk_engine" / "scripts",
        Path.home() / ".claude/skills/metdesk-weather/scripts",
    ]
    for candidate in candidates:
        directory = candidate.resolve()
        if (directory / "run_weather.py").is_file():
            return directory
    raise RuntimeError("MetDesk engine not found. Set METDESK_ENGINE_DIR or restore metdesk_engine/scripts.")


def engine(name):
    directory = engine_directory()
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
    module=importlib.import_module(name)
    if name=='run_weather':
        import metdesk_http
        metdesk_http.install(module)
    return module


def wind_only(payload):
    """Allowlist the wind report; never store/show attached PPA inputs."""
    data = deepcopy({k: v for k, v in payload.items() if k in ROOT_KEYS})
    data["regions"] = {
        k: {key: val for key, val in region.items() if key in REGION_KEYS}
        for k, region in data.get("regions", {}).items()
    }
    for record in data.get('runHistory',{}).get('runs',{}).values():
        for model in MODELS:
            record['models'].setdefault(model,{'issue':None,'countryRuns':{},'retrievedAt':None,
                'scopes':{'UK':[None]*len(data['dates']),'NWE':[None]*len(data['dates'])}})
    def check_secrets(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key.lower() in {"token", "authorization", "password", "secret", "headers"}:
                    raise ValueError("Credential-bearing snapshot rejected")
                check_secrets(item)
        elif isinstance(value, list):
            for item in value:
                check_secrets(item)
    check_secrets(data)
    return data


def validate(data):
    if data.get('metric','wind') not in ('wind','solar'):raise ValueError('Unsupported generation metric')
    report_date = date.fromisoformat(data["date"])
    retrieved = datetime.fromisoformat(data["retrievedAt"].replace("Z", "+00:00"))
    if retrieved.tzinfo is None:
        raise ValueError("Retrieval time must have an explicit timezone")
    dates = data["dates"]
    if not dates or dates != sorted(set(dates)):
        raise ValueError("Delivery dates must be unique and ordered")
    for day in dates:
        if date.fromisoformat(day) <= report_date:
            raise ValueError("Delivery dates must follow the report date")
    if data.get("unit") != "GW daily average":
        raise ValueError("Snapshot must use GW daily averages")
    if set(data.get("regions", {})) != {"nwe"}:
        raise ValueError("A verified ex-UK NWE region is required")
    nwe = data["regions"]["nwe"]
    basket=generation_countries(data.get('metric','wind'))
    if set(nwe.get("countryBasket", {})) != basket:
        raise ValueError('NWE must match the configured '+data.get('metric','wind')+' country basket')
    for source in (data, nwe):
        if source["dates"] != dates:
            raise ValueError("Regional dates do not align")
        for model in ("eceps", "magma"):
            for slot in SLOTS:
                values = source["wind"][model][slot]
                if len(values) != len(dates):
                    raise ValueError("Forecast lengths do not match delivery dates")
                if any(v is not None and (not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0) for v in values):
                    raise ValueError("Invalid wind generation")
                issue = source["issues"][model].get(slot)
                if model == "eceps" and issue:
                    expected_day = data["date"] if slot.startswith("t") else data["referenceDate"]
                    expected = expected_day + "T" + slot[1:] + ":00:00Z"
                    if issue != expected:
                        raise ValueError("EC cycle does not match the exact report/reference day")
        norm = source.get("seasonalNorm", {}).get("values", [])
        if norm and len(norm) != len(dates):
            raise ValueError("Seasonal norm dates do not align")
        if any(v is not None and (not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0) for v in norm):
            raise ValueError("Invalid seasonal norm")
    # Check archived country population, not merely the region's label.
    countries = nwe.get("countryRuns", {})
    for model in ("eceps", "magma"):
        for slot in SLOTS:
            arrays = []
            for country in sorted(basket):
                run = countries.get(country, {}).get(model, {}).get(slot)
                arrays.append(run["values"] if run else [None] * len(dates))
            if any(len(a) != len(dates) for a in arrays):
                raise ValueError("Country dates do not align")
            for i, actual in enumerate(nwe["wind"][model][slot]):
                values = [a[i] for a in arrays]
                if any(v is not None and (not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0) for v in values):
                    raise ValueError("Invalid country forecast")
                if any(v is None for v in values):
                    if actual is not None:
                        raise ValueError("Incomplete country coverage was summed")
                elif actual is None or not math.isclose(actual, sum(values), abs_tol=1e-8):
                    raise ValueError("NWE sum does not match configured country forecasts")
    members = data.get("ensembleMembers")
    if members:
        if members.get("model") != "eceps" or members.get("unit") != "GW daily average":
            raise ValueError("Unsupported member source/unit")
        for slot, run in members.get("runs", {}).items():
            if slot not in SLOTS or run["issue"] != data["issues"]["eceps"].get(slot):
                raise ValueError("Member issue does not match the snapshot")
            for member_scope in run.get("scopes", {}).values():
                for values in member_scope.values():
                    if len(values) != len(dates) or any(v is not None and (not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0) for v in values):
                        raise ValueError("Invalid ensemble array")
            expected = sum_member_countries(run.get("countryMembers", {}), dates,basket)
            actual = run.get("scopes", {}).get("NWE", {})
            if set(expected) != set(actual):
                raise ValueError("Member population does not match country data")
            for member, values in expected.items():
                for left, right in zip(values, actual[member]):
                    if (left is None) != (right is None) or (left is not None and not math.isclose(left, right, abs_tol=1e-8)):
                        raise ValueError("Member NWE sum does not match configured country data")
    history = data.get("runHistory")
    if history:
        if history["dates"] != dates:
            raise ValueError("History delivery dates do not match snapshot")
        expected_days=[(report_date-timedelta(days=i)).isoformat() for i in range(3,-1,-1)]
        if history["issueDates"] != expected_days:
            raise ValueError("History must include three prior issue dates and report date")
        for key, record in history["runs"].items():
            if record["ecIssue"] != key or record["date"]+"T"+record["cycle"]+":00:00Z" != key:
                raise ValueError("History run identity mismatch")
            for model, run in record["models"].items():
                if model not in MODELS:
                    raise ValueError("Unknown history model")
                if model in ("eceps", "gfsop", "gfsens") and run["issue"] not in (None,key):
                    raise ValueError("History initialization mismatch")
                if model == "magma" and run["issue"] and run["issue"] != record["pairing"].get("magmaArchiveUTC"):
                    raise ValueError("MAGMA archive is not paired to EC")
                for values in run["scopes"].values():
                    if len(values)!=len(dates) or any(v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v) or v<0) for v in values):
                        raise ValueError("Invalid historical wind array")
                countries=run["countryRuns"]
                for code,country_run in countries.items():
                    vals=country_run.get('values',[])
                    if len(vals)!=len(dates) or any(v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v) or v<0) for v in vals):
                        raise ValueError('Invalid historical country array')
                    if country_run.get('issue')!=run['issue']:
                        raise ValueError('Historical country issue mismatch')
                for i in range(len(dates)):
                    vals=[countries.get(c,{}).get("values",[None]*len(dates))[i] for c in sorted(basket)]
                    expected=sum(vals) if all(v is not None for v in vals) else None
                    if model!="eceps" and record["models"]["eceps"]["scopes"]["NWE"][i] is None:
                        expected=None
                    actual=run["scopes"]["NWE"][i]
                    if (expected is None)!=(actual is None) or (expected is not None and not math.isclose(expected,actual,abs_tol=1e-8)):
                        raise ValueError("Historical NWE country sum mismatch")
    for member_model,bundle_key in ENSEMBLE_KEYS.items():
        if member_model=='eceps':continue
        gfs_members=data.get(bundle_key)
        if not gfs_members:continue
        if gfs_members.get('model')!=member_model or gfs_members.get('unit')!='GW daily average':
            raise ValueError('Invalid GFS ensemble member metadata')
        for issue,run in gfs_members.get('historyRuns',{}).items():
            if run['issue']!=issue or issue not in data.get('runHistory',{}).get('runs',{}):
                raise ValueError('GFS ensemble member issue mismatch')
            for country,pop in run.get('countryMembers',{}).items():
                if country not in DISPLAY_COUNTRIES:raise ValueError('Unexpected GFS ensemble country')
                for values in pop.values():
                    if len(values)!=len(dates) or any(v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v) or v<0) for v in values):
                        raise ValueError('Invalid GFS ensemble member values')
            expected=sum_member_countries(run.get('countryMembers',{}),dates,basket)
            if expected!=run.get('scopes',{}).get('NWE',{}):raise ValueError('Invalid GFS ensemble NWE member sum')
    for code,source in data.get('countryClimate',{}).items():
        if code not in DISPLAY_COUNTRIES or source.get('unit')!='GW daily average':
            raise ValueError('Invalid country norm metadata')
        vals=source.get('values',[])
        if len(vals)!=len(dates) or any(v is not None and (not isinstance(v,(int,float)) or not math.isfinite(v) or v<0) for v in vals):
            raise ValueError('Invalid country norm array')
    return data


def load_snapshot(path):
    with _cache_lock:
        cache,_=generation_store('solar' if Path(path).name.startswith('solar_') else 'wind')
        data = cache.get(str(path))
        if data is None:
            raise ValueError('Forecast cache expired or server restarted; refresh from MetDesk')
        return solar_region(deepcopy(data)) if data.get('metric')=='solar' else deepcopy(data)


def save_snapshot(payload):
    data = wind_only(payload)
    if data.get('metric')=='solar':data=solar_region(data)
    data = validate(data)
    data["appSnapshotSavedAt"] = datetime.now(timezone.utc).isoformat()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    metric=data.get('metric','wind')
    path = Path(f"{metric}_{data['date']}_{stamp}_{uuid4().hex}.memory")
    with _cache_lock:
        cache,_=generation_store(metric)
        cache[str(path)] = deepcopy(data)
        pending = _transaction.get()
        if pending is not None:
            pending.append(path)
        else:
            _publish(path)
    return path


def generation_store(metric='wind'):
    if metric not in ('wind','solar'):raise ValueError('Unknown generation cache')
    return (_solar_snapshots,_solar_published) if metric=='solar' else (_snapshots,_published)

def snapshots(metric='wind'):
    with _cache_lock:
        _,published=generation_store(metric)
        return list(reversed(published))


def _publish(path):
    cache,published=generation_store('solar' if Path(path).name.startswith('solar_') else 'wind')
    published.append(path)
    while len(published)>CACHE_LIMIT:
        cache.pop(str(published.pop(0)),None)


@contextmanager
def refresh_transaction():
    """Publish only the completed refresh; failed collections keep the old cache."""
    with _refresh_lock:
        pending=[];token=_transaction.set(pending)
        try:
            yield
            with _cache_lock:
                if pending:
                    for path in pending[:-1]:generation_store('solar' if Path(path).name.startswith('solar_') else 'wind')[0].pop(str(path),None)
                    _publish(pending[-1])
        except BaseException:
            with _cache_lock:
                for path in pending:generation_store('solar' if Path(path).name.startswith('solar_') else 'wind')[0].pop(str(path),None)
            raise
        finally:
            _transaction.reset(token)


def collect_live(report_date):
    payload = engine("run_weather").collect(report_date, auth_header())
    return save_snapshot(payload)


def configured_token():
    """Read the MetDesk token from env first, then Streamlit secrets.

    Windows DPAPI (laptop) remains a local fallback in auth_header(). Never
    log, cache or display the returned value.
    """
    token = os.environ.get("METDESK_TOKEN", "").strip()
    if token:
        return token
    try:
        import streamlit as st
        token = str(st.secrets.get("METDESK_TOKEN", "") or "").strip()
    except Exception:
        token = ""
    return token


def auth_header():
    token = configured_token()
    if not token:
        token = engine("credentials").load_token()
    if not token:
        raise RuntimeError("MetDesk credential is unavailable on this server")
    token = token[4:].strip() if token.lower().startswith("jwt ") else token
    # Never cache or serialize token/auth. Only allowlisted wind data is saved.
    return "jwt " + token


def parse_members(payload, dates):
    """Keep supplier member IDs; ignore mean, reject duplicate/invalid values."""
    members = {}
    for row in payload["data"]:
        member, day = str(row.get("member", "")), row["dtg"][:10]
        if day not in dates or member == "mean":
            continue
        if member != "control" and not member.isdigit():
            continue
        value = row.get("value")
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError("Invalid ensemble generation")
        mapping = members.setdefault(member, {})
        if day in mapping:
            raise ValueError("Duplicate member/delivery date")
        mapping[day] = value / 1000
    return {m: [values.get(day) for day in dates] for m, values in members.items()}


def generation_countries(metric='wind'):
    return SOLAR_COUNTRIES if metric in ('solar','renewables') else COUNTRIES

def solar_region(data):
    """Reaggregate cached solar constituents under the authorised five-country basket.

    Country arrays, timestamps and source runs are untouched. This also upgrades
    old six-country RAM snapshots without an API refresh or invented Irish zeros.
    """
    basket=SOLAR_COUNTRIES;dates=data['dates'];empty=[None]*len(dates)
    def total(arrays):return [sum(v) if all(x is not None for x in v) else None for v in zip(*arrays)]
    region=data['regions']['nwe'];region['countryBasket']={c:DISPLAY_COUNTRIES[c] for c in sorted(basket)}
    region['windDefinition']='Solar NWE ex-UK: FR/DE/NL/BE/DK; Ireland and UK excluded'
    for model in ('eceps','magma'):
        for slot in SLOTS:
            region['wind'][model][slot]=total([region.get('countryRuns',{}).get(c,{}).get(model,{}).get(slot,{}).get('values',empty) if region.get('countryRuns',{}).get(c,{}).get(model,{}).get(slot) else empty for c in sorted(basket)])
    for record in data.get('runHistory',{}).get('runs',{}).values():
        for run in record['models'].values():run['scopes']['NWE']=total([run.get('countryRuns',{}).get(c,{}).get('values',empty) for c in sorted(basket)])
        ec=record['models']['eceps']['scopes']['NWE']
        for model,run in record['models'].items():
            if model!='eceps':run['scopes']['NWE']=[v if anchor is not None else None for v,anchor in zip(run['scopes']['NWE'],ec)]
    for key in ENSEMBLE_KEYS.values():
        bundle=data.get(key,{})
        if bundle:bundle['method']='Supplier member IDs; same-member FR/DE/NL/BE/DK solar sum; Ireland and UK excluded'
        for run in [*bundle.get('runs',{}).values(),*bundle.get('historyRuns',{}).values()]:
            run.setdefault('scopes',{})['NWE']=sum_member_countries(run.get('countryMembers',{}),dates,basket)
    if data.get('countryClimate'):
        region['seasonalNorm']={'values':total([data['countryClimate'].get(c,{}).get('values',empty) for c in sorted(basket)]),
            'referencePeriod':'Supplier unspecified','source':'PowerGen /climate element=solar; strict FR/DE/NL/BE/DK sum; Ireland excluded'}
    return data

def sum_member_countries(countries, dates,basket=None):
    """Sum matching member IDs across every required country; never missing-as-zero."""
    basket=COUNTRIES if basket is None else basket
    ids = set().union(*(set(countries.get(c, {})) for c in basket))
    result = {}
    for member in ids:
        arrays = [countries.get(c, {}).get(member, [None] * len(dates)) for c in sorted(basket)]
        result[member] = [sum(values) if all(v is not None for v in values) else None for values in zip(*arrays)]
    return result


def collect_members(path):
    """Explicit supplemental fetch; preserves the original mean snapshot time."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    data = load_snapshot(path)
    api = engine("run_weather").api
    auth = auth_header()
    dates = data["dates"]
    result = {"model": "eceps", "retrievedAt": datetime.now(timezone.utc).isoformat(),
              "unit": "GW daily average", "runs": {}, "warnings": [],
              "method": "Supplier member IDs, same-member six-country ex-UK sum; no synthetic members"}
    def fetch(slot, country):
        issue = data["issues"]["eceps"][slot]
        eligible = [day for day, value in zip(dates, data["wind"]["eceps"][slot]) if value is not None]
        if not eligible:
            return {}
        payload = api("/forecasts", {"model": "eceps", "issue": issue,
            "element": "wind", "interval": "base", "location": country, "location_type": "country",
            "start_dtg": eligible[0] + "T12:00:00Z", "end_dtg": eligible[-1] + "T12:00:00Z",
            "mean": 1, "members": 1, "percentiles": 0}, auth)
        return parse_members(payload, dates)
    raw = {slot: {} for slot in SLOTS if data["issues"]["eceps"].get(slot)}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(fetch, slot, country): (slot, country)
                for slot in raw for country in ["GB_met_emb", *sorted(COUNTRIES)]}
        for job in as_completed(jobs):
            slot, country = jobs[job]
            try:
                raw[slot][country] = job.result()
            except Exception as exc:
                result["warnings"].append(f"{slot} {country}: {type(exc).__name__}")
    for slot, countries in raw.items():
        result["runs"][slot] = {"issue": data["issues"]["eceps"][slot],
            "scopes": {"UK": countries.get("GB_met_emb", {}),
                       "NWE": sum_member_countries(countries, dates)},
            "countryMembers": countries}
    data["ensembleMembers"] = result
    return save_snapshot(data)


def view_for_cycle(payload, cycle):
    data = deepcopy(payload)
    data["deliveryCycle"] = cycle
    return engine("wind_reference").with_reference(data)


def cycle_available(data, cycle):
    slot = "t" + cycle
    return bool(data["issues"]["eceps"].get(slot)) and any(
        v is not None for v in data["wind"]["eceps"][slot]
    )


def opening_rows(data):
    brief = engine("compact_weather").summary(data)
    rows = brief["rows"] + brief["coveredRows"]
    nwe = data["regions"]["nwe"]
    mean = engine("compact_weather").mean
    direction = engine("wind_charts").revision_direction
    for row in rows:
        current = mean(nwe, row["current"], row["start"], row["end"])
        reference = mean(nwe, row["reference"], row["start"], row["end"])
        row["nweChange"] = current - reference if current is not None and reference is not None else None
        row["regionalDiscrepancy"] = row["nweChange"] is not None and direction(row["change"]) != direction(row["nweChange"])
    return rows


def daily_rows(data):
    rows = []
    for scope, source in (("UK", data), ("NWE ex-UK", data["regions"]["nwe"])):
        for i, day in enumerate(data["dates"]):
            slot = data["referenceSlots"][i]
            old = source["wind"]["eceps"].get(slot, [None] * len(data["dates"]))[i] if slot else None
            zero, six = source["wind"]["eceps"]["t00"][i], source["wind"]["eceps"]["t06"][i]
            rows.append({"Region": scope, "Delivery": day,
                "Weekday": date.fromisoformat(day).strftime("%a"),
                "EC 0z GW": zero, "EC 6z GW": six,
                "Morning reference": data["referenceDate"] + " " + slot[1:] + "z" if slot else None,
                "Reference GW": old,
                "0z Δ GW": zero - old if zero is not None and old is not None else None,
                "6z vs 0z Δ GW": six - zero if six is not None and zero is not None else None,
                "Seasonal norm GW": source.get("seasonalNorm", {}).get("values", [None] * len(data["dates"]))[i],
            })
    return rows


def coverage_rows(data):
    result = []
    for scope, source in (("UK", data), ("NWE ex-UK", data["regions"]["nwe"])):
        for model in ("eceps", "magma"):
            for slot in SLOTS:
                dates = [day for day, val in zip(data["dates"], source["wind"][model][slot]) if val is not None]
                result.append({"Region": scope, "Model": MODELS[model], "Slot": slot,
                    "Issue / archive (UTC)": source["issues"][model].get(slot),
                    "Complete dates": len(dates), "First date": dates[0] if dates else None,
                    "Last date": dates[-1] if dates else None})
    return result
