"""Previous single-report layout, retained as a local reference; not the entrypoint."""
from copy import deepcopy
from datetime import date, datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import backend
import charts as wind_charts

st.set_page_config(page_title="MetDesk | Wind desk", page_icon="🌬️", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
[data-testid="stMainBlockContainer"]{padding:1.6rem 1.4rem 2rem!important;max-width:1600px!important}
.desk-label{color:#64748b;font-size:.8rem;letter-spacing:.12em;font-weight:700}
.desk-heading{font-size:2.1rem;font-weight:750;color:#10213a;margin:.15rem 0}
.wind-line{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:13px 16px;margin:8px 0}
</style>""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def read_snapshot(path, modified_ns):
    return backend.load_snapshot(path)


def chart(item, key, height=365):
    fig = go.Figure(deepcopy(item["figure"]))
    fig.update_layout(height=height, autosize=True, paper_bgcolor="rgba(0,0,0,0)",
                      legend_bgcolor="rgba(0,0,0,0)", margin_t=80,
                      legend_y=1.13, legend_yanchor="bottom", legend_font_size=9)
    wind_charts.calendar_background(fig, data["date"],
        product_labels=st.session_state.get("product_labels", True),
        dark_weekends=st.session_state.get("dark_weekends", True))
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False})


def direction_value(value):
    if value is None:
        return "—"
    marker = "🟢" if value > 1e-9 else "🔴" if value < -1e-9 else "⚪"
    return f"{marker} {value:+.1f}"


def snapshot_label(path):
    parts = path.stem.split("_")
    try:
        saved = datetime.strptime(parts[-1], "%Y%m%dT%H%M%S%fZ")
        return f"{parts[1]} · saved {saved:%H:%M:%S} UTC"
    except (ValueError, IndexError):
        return path.name


def matrix(data):
    records = backend.engine("compact_weather").model_matrix(data)
    rows = []
    for region in ("UK", "NWE"):
        for model in ("EC ENS", "MAGMA", "GFS op"):
            row = {"Region / model": f"{region} · {model}"}
            for record in records:
                heading = f"{record['tenor']} | {record['start'][5:]}–{record['end'][5:]}"
                row[heading] = direction_value(record["scopes"][region]["revisions"][model])
            rows.append(row)
    st.dataframe(pd.DataFrame(rows).set_index("Region / model"), width="stretch")
    st.caption("Signed Δ GW. Green = higher, red = lower, grey = unchanged, — = unavailable. "
               "Wk+1 covered uses only the flagged dates for every model and both regions.")
    with st.expander("Reference mix by tenor"):
        st.dataframe(pd.DataFrame([{"Tenor": r["tenor"], "Covered start": r["start"],
            "Covered end": r["end"], "Reference": r["reference"]} for r in records]),
            hide_index=True, width="stretch")


st.markdown('<div class="desk-label">METDESK · LOCAL WIND DESK</div>'
            '<div class="desk-heading">Wind, runs & revisions</div>', unsafe_allow_html=True)
st.caption("UK metered + embedded · NWE excluding UK: Ireland, France, Germany, Netherlands, Belgium, Denmark")

with st.sidebar:
    st.header("Weather inputs")
    st.caption("Local-only. No PPA data, trades or automatic Slack delivery.")
    paths = backend.snapshots()
    pending_snapshot = st.session_state.pop("pending_snapshot", None)
    if pending_snapshot:
        st.session_state["snapshot_choice"] = Path(pending_snapshot)
    if paths:
        selected = st.selectbox("Saved wind snapshot", paths, format_func=snapshot_label,
                                key="snapshot_choice")
    else:
        selected = None
        st.info("No saved snapshot yet. Refresh to collect wind data.")
    cycle = st.radio("EC report cycle", ("00", "06"), index=1,
                     format_func=lambda x: "0z · morning" if x == "00" else "6z · intraday", horizontal=True, key="cycle_choice")
    refresh_date = st.date_input("Report date for live refresh",
        value=datetime.now(ZoneInfo("Europe/London")).date(), max_value=datetime.now(ZoneInfo("Europe/London")).date())
    if st.button("Refresh from MetDesk", type="primary", width="stretch", key="refresh_wind"):
        try:
            with st.spinner("Collecting exact EC runs, paired MAGMA, GFS op and seasonal norm…"):
                refreshed = backend.collect_live(refresh_date)
            st.session_state["pending_snapshot"] = str(refreshed)
            st.rerun()
        except Exception as exc:
            # Never show exception strings/tracebacks that might contain credentials.
            st.error(f"Refresh failed ({type(exc).__name__}). Check the server credential, "
                     "API access and engine configuration. The existing snapshot was not replaced.")
    st.caption("Refresh is explicit: selecting tabs/cycles does not make API requests. "
               "Snapshots stay on this laptop; no forecast is silently substituted.")
    st.divider()
    st.toggle("Darker weekends", value=True, key="dark_weekends")
    st.toggle("Product background labels", value=True, key="product_labels")

if selected is None:
    st.info("Choose a report date and refresh from MetDesk to start.")
    st.stop()

try:
    payload = read_snapshot(str(selected), selected.stat().st_mtime_ns)
    data = backend.view_for_cycle(payload, cycle)
except Exception as exc:
    st.error(f"The selected snapshot failed validation ({type(exc).__name__}). Choose another snapshot.")
    st.stop()

retrieved = datetime.fromisoformat(data["retrievedAt"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London"))
st.caption(f"SAVED SNAPSHOT · report {data['date']} · original retrieval {retrieved:%d %b %Y %H:%M %Z} · "
           f"reference day {data['referenceDate']} · this is not a live quote")
if date.fromisoformat(data["date"]) != datetime.now(ZoneInfo("Europe/London")).date():
    st.warning("This is a historical report date. Refresh explicitly for today's data.")
if not backend.cycle_available(data, cycle):
    st.warning(f"The exact {int(cycle)}z cycle is unavailable in this snapshot. "
               "No older cycle has been substituted. Select 0z or refresh when ready.")
    st.stop()

scope_sources = {"UK": data, "NWE ex-UK": data["regions"]["nwe"]}
columns = st.columns(3)
for column, (scope, source) in zip(columns, scope_sources.items()):
    days = [d for d, v in zip(data["dates"], source["wind"]["eceps"]["t" + cycle]) if v is not None]
    column.metric(f"{scope} · {int(cycle)}z coverage", f"{len(days)} / {len(data['dates'])} days")
    column.caption(f"{days[0]} → {days[-1]}" if days else "No complete daily values")
columns[2].metric("National reference", date.fromisoformat(data["referenceDate"]).strftime("%a %d %b"))
columns[2].caption("Prior 6z by day, backed by prior 0z; Friday on weekends/Mondays")

tabs = st.tabs(["Overview", "EC ENS detail", "Models & revisions", "Daily data", "Source audit"])
with tabs[0]:
    st.subheader(f"EC ENS · {'6z vs today 0z' if cycle == '06' else '0z vs actionable reference'}")
    rows = backend.opening_rows(data)
    helpers = backend.engine("compact_weather")
    if not rows:
        st.info("No matched tenor is covered. Check the daily coverage table.")
    for row in rows:
        marker = "🟢" if row["direction"] == "higher" else "🔴" if row["direction"] == "lower" else "⚪"
        reference = row.get("referenceLabel") or helpers.reference_label(data, row)
        st.markdown(f"{marker} **{row['tenor']} · {row['delivery']}** — {row['level']:.1f} GW, "
                    f"**{helpers.delta_text(row['change'])}** ({reference})")
        if row["qualifier"]:
            st.caption(row["qualifier"])
    discrepancies = [r for r in rows if r["regionalDiscrepancy"]]
    if discrepancies:
        for row in discrepancies:
            direction = "higher" if row["nweChange"] > 0 else "lower" if row["nweChange"] < 0 else "unchanged"
            st.warning(f"EC ENS regional divergence · {row['tenor']}, {row['delivery']}: "
                       f"UK {row['direction']}; NWE ex-UK {direction}. Same delivery dates/reference; "
                       f"{row['qualifier'] or 'report-cycle comparison'}.")
    else:
        st.caption("No UK-versus-NWE direction divergence on available matched tenor comparisons. Missing is not agreement.")
    st.divider()
    st.subheader("Latest model levels · asynchronous views")
    st.caption("EC is the saved report cycle; MAGMA/GFS are separately retrieved latest available views, "
               "not publication-matched revision comparisons.")
    charts = backend.engine("latest_models").figures(data)
    for column, item in zip(st.columns(2), charts):
        with column:
            st.markdown(f"**{item['title']}**")
            chart(item, "overview-" + item["id"], height=390)
    st.info("Solid slate line: MetDesk seasonal norm. Supplier averaging years and capacity adjustment "
            "are unspecified—not verified as a 5-, 10- or 30-year norm. Missing norms are not estimated.")

with tabs[1]:
    st.subheader("UK & NWE ex-UK · matching model views")
    controls = st.columns(5)
    models = []
    for column, model in zip(controls[:3], ("eceps", "magma", "gfsop")):
        if column.toggle(backend.MODELS[model], value=model == "eceps", key="model_" + model):
            models.append(model)
    show_reference = controls[3].toggle("Reference levels", value=True, key="show_reference")
    show_values = controls[4].toggle("Bar values", value=True, key="show_bar_values")
    st.caption("Colours identify models; pale bars are references. Both regions/models use the same "
               "covered delivery dates and EC-selected cycles. A missing auxiliary is not independently "
               "switched to a different run. MAGMA is an approximately paired archive; GFS op is same nominal initialization.")
    show_members = st.toggle("EC ENS ensemble members", value=False, key="show_members", disabled="eceps" not in models)
    members, spread = [], False
    if show_members and "eceps" in models:
        available = wind_charts.available_members(data)
        if st.button("Load / refresh MetDesk EC members", key="refresh_members"):
            try:
                with st.spinner("Fetching actual EC member forecasts for UK and all six NWE countries…"):
                    member_path = backend.collect_members(selected)
                st.session_state["pending_snapshot"] = str(member_path)
                st.rerun()
            except Exception as exc:
                st.error(f"Member retrieval failed ({type(exc).__name__}); no synthetic members substituted.")
        if available:
            member_controls = st.columns((1, 2))
            spread = member_controls[0].toggle("P10–P90 member band", value=True, key="member_band")
            members = member_controls[1].multiselect("Individual EC curves / tenor points (up to 10)", available,
                default=[], max_selections=10, format_func=lambda m: "Control" if m == "control" else "Member " + m,
                key="selected_members")
            st.caption(f"{len([m for m in available if m != 'control'])} perturbed members"
                f"{' + control' if 'control' in available else ''} available. Member retrieval "
                f"{data.get('ensembleMembers', {}).get('retrievedAt', 'unknown')}. "
                "Band is empirical P10–P90 of complete perturbed members, not a calibrated confidence interval. "
                "NWE sums the identical member ID across all six countries; missing countries are not zero.")
        else:
            st.info("No EC members saved for this cycle yet. Use Load / refresh above. "
                    "MAGMA and GFS operational are deterministic in this app; no synthetic ensemble is generated.")
    if not models:
        st.info("Enable at least one model above to display charts.")
    else:
        paired = {scope: wind_charts.detail_charts(data, scope, models, members, spread,
            show_reference=show_reference, bar_labels=show_values) for scope in ("UK", "NWE")}
        for name, title in (("tenor-levels", "Levels by tenor"), ("tenor-revisions", "Revisions by tenor"),
                            ("daily-levels", "Daily wind levels · actual run horizons")):
            for column, scope in zip(st.columns(2), ("UK", "NWE")):
                with column:
                    st.markdown(f"**{'UK' if scope == 'UK' else 'NWE ex-UK'} · {title}**")
                    chart(paired[scope][name], f"paired-{scope}-{name}", height=405 if name == "daily-levels" else 365)
        with st.expander("Product dates and comparison cycles used above"):
            st.dataframe(pd.DataFrame([{"Product": p["name"], "Start": p["start"], "End": p["end"],
                "Current": p["current"], "Reference": p["reference"], "Qualification": p["qualifier"]}
                for p in wind_charts.periods(data)]), hide_index=True, width="stretch")
        st.caption("Daily run lines stay on their actual horizons. Bal-Wk alone can use the approved preceding "
                   "0z tail in tenor calculations; covered Wk+1 bars compare the same flagged dates, not a complete week. "
                   "An asterisk on a tenor axis marks a covered partial product. Product labels are calendar boundaries, "
                   "not separate forecasts. MAGMA/GFS op have no ensemble members here.")

with tabs[2]:
    st.subheader("Morning 0z revisions · models by tenor")
    st.caption("This table always compares morning 0z with the actionable reference, even in the 6z view. "
               "The genuine 6z-vs-0z update is in the EC detail/daily data tabs.")
    matrix(data)
    st.subheader("UK / NWE physical revision comparison")
    regional = helpers.region_figures(data, helpers.summary(data))
    physical = [p for p in regional if "-impact" in p["id"]]
    for column, item in zip(st.columns(2), physical):
        with column:
            chart(item, "regional-" + item["id"])
    st.caption("Compare absolute GW separately from percentage changes. NWE is the six-country ex-UK sum.")

with tabs[3]:
    frame = pd.DataFrame(backend.daily_rows(data))
    st.dataframe(frame, hide_index=True, width="stretch")
    st.caption("All delivery days, including weekends. Blank cells are unavailable, never zero. "
               "6z daily values are never filled using an older cycle.")
    st.download_button("Download wind daily CSV", frame.to_csv(index=False).encode("utf-8"),
                       file_name=f"metdesk_wind_{data['date']}_{cycle}z.csv", mime="text/csv")

with tabs[4]:
    st.subheader("Snapshot provenance & coverage")
    st.write(f"**Report date:** {data['date']} · **Reference date:** {data['referenceDate']}")
    st.write(f"**Original EC retrieval:** {data['retrievedAt']} (not an asserted publication time)")
    st.dataframe(pd.DataFrame(backend.coverage_rows(data)), hide_index=True, width="stretch")
    with st.expander("Model pairing and latest-view timestamps"):
        st.json({"alignment": data.get("alignment"),
                 "latestAuxiliary": {k: v for k, v in data.get("latestAuxiliary", {}).items() if k != "models"},
                 "latestIssues": {k: v.get("issue") for k, v in data.get("latestAuxiliary", {}).get("models", {}).items()},
                 "gfsRetrievedAt": data.get("crossChecks", {}).get("gfsop", {}).get("retrievedAt"),
                 "seasonalNorm": {k: v for k, v in data.get("seasonalNorm", {}).items() if k != "values"}})
    warnings = list(dict.fromkeys(data.get("warnings", []) + data["regions"]["nwe"].get("warnings", [])))
    for warning in warnings:
        st.warning(warning)
    st.download_button("Download wind-only snapshot JSON", json.dumps(backend.wind_only(data), indent=2),
        file_name=f"metdesk_wind_{data['date']}.json", mime="application/json")
    st.caption("The app never sends messages, uploads files or accesses the PPA/exposure book. "
               "Local snapshots contain weather and provenance only—not credentials.")
