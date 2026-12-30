# Superseded layout notes — see README.md for the active dynamic-reference rules

Latest chart readability: revision ticks use `Bal-Wk 09-13` (full ISO dates
remain in hover/source data). Daily chart heading is **Daily**. Historical
lines are 2px vs 3.8px for latest report-day 0z/6z. Legends are 11px. Tenor
levels use an explicitly lowered legend with extra bottom margin, so the
x-axis labels and series legend have separate space.

## Latest summary/default/style refinement — 8 December

- Both regional summaries have five compact lines: **Bal-Wk, WE, Wk+1,
  WE+1, Wk+2**. Tenor names and **up/down by X.X GW** are bold. Partial
  Wk+2 is identified with its actual covered dates, never an invented full week.
- Successful refresh/new-day defaults: latest report-day 0z selects previous
  working day's **0z and 6z** as reference line runs, with 0z the default
  summary/bar reference for long-tenor coverage. Latest 6z selects only its
  preceding same-day 0z. Working day means Monday–Friday, no holiday calendar.
- Line chart model/run pairs are only the active toggles; the seasonal norm
  is a separately labelled non-run reference. Bars/summary use the explicit
  single selected run pair, no blending with the other reference line.
- Positive tenor revision bars green, negative red, unchanged grey; levels
  retain model colours. Legend, axis and background product fonts enlarged.
- Scope descriptions and selected comparison/reference IDs are at the bottom
  alongside Run timing & sources. Flagged regional frames remain at the top.

## Regional summary format

Each region frame starts with its own EC ENS summary, followed by daily lines,
tenor revisions and tenor levels. Format: `🟢 Bal-Wk, 9–13 Dec: 12.5 GW, up 0.4 GW
(vs Mon 7 Dec 0z)`. Numbers, delivery dates and the named reference are computed
from the selected pair, never copied from an example using a different cycle.
UK and NWE use their own actual generation/deltas. Missing/partial coverage
remains explicit. Run timing tables, alignment/retrieval notes and selected
series breakdown are under **Run timing & sources** below both chart frames.

## Latest correction — 8 December

All active charts, summaries and tables now use the **explicitly selected run
pair only**. The previous optional Desk-reference policy has been removed from
the app UI: it could shorten a long-tenor comparison by applying 6z despite a
0z reference being intended. The scheduled PDF workflow remains separate.

Every successful **Refresh from MetDesk** resets comparison/reference run
selections and headline to the new snapshot using the latest default rules
above. Unrelated dates are not selected automatically. User model choices are retained. Line overlays
contain only the toggled runs from the two sections, with no hidden sources.

The summary explicitly includes Bal-Wk, WE, Wk+1 and WE+1 where the selected
pair covers them; a short-horizon run does not cause a different unselected
run to be substituted. Both regions use the same blue framed style. Chart
order within each frame is **daily lines → tenor revisions → tenor levels**.
The redundant Runs-used heading is removed; selected comparison/reference IDs
are shown dynamically. On 8-Dec morning, verified current selection is
`2026-12-08_0z` vs `2026-12-07_0z`, covering full Wk+1 and WE+1.

Local, wind-only Streamlit app. Start from
`C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Open **http://127.0.0.1:8501**. The laptop/server must stay running.
First-time dependency setup, if needed:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r weather_app/requirements.txt
```

## Comparison layout

### Latest controls / visual refinements

- Separate **Reference** and **Comparison** sections, each with model toggles
  and combined issue-date/cycle toggles, e.g. `2026-12-07_6z` / `_0z`.
  No issue-date multiselect, standalone cycle toggles or calendar switches.
- Reference selections control reference curves/bars; Comparison selections
  control comparison curves/bars. Same-model forecast revisions require a
  model enabled in both sections; different models can be compared in levels
  without mislabelling a cross-model level difference as a forecast revision.
- Active reference mode is always an explicitly selected earlier run.
- The latest report-day 0z and available 6z are both thick/opaque, not just
  the selected headline. Earlier runs are thin. Actual run IDs appear in
  series labels; 0z-tail/blended desk references remain explicitly flagged.
- Permanent darker weekends and product labels share one vertical level;
  weekday labels are positioned over weekdays to separate them from WE labels.
- Tighter main padding; actual SVG UK/EU flags in separate scope rows and
  framed UK/NWE chart sections. Regional direction-alert prose is removed.
- Retrieval metadata is a single top reference for the desk snapshot and
  historical query range. Individual precise query times remain in Source audit.

- **Comparison** merges the previous Overview and EC ENS detail tabs.
  Bullet qualifications are inline, not separate interlines.
- Stacked controls on the left: model/run IDs in Reference and Comparison,
  headline run, tenor reference and line-only members.
- 🇬🇧 UK blue section / 🇪🇺 NWE gold section, each with tenor levels,
  tenor revisions and multi-day daily runs. NWE is **IE/FR/DE/NL/BE/DK**, not
  the whole EU; UK uses GB_met_emb once, never GB plus GB_met_emb.
- Bar values are always on. Members apply to **line charts only**, for the
  selected headline EC run when EC ENS is enabled. MAGMA and GFS operational
  are deterministic; no synthetic members are created.
- Dark weekends and ISO-week/product background labels are always enabled.
- Solid MetDesk seasonal norm remains supplier-period unspecified: not
  verified as a 5-, 10- or 30-year norm.

## Runs and alignment

**Refresh from MetDesk** fetches the mean snapshot and four cycles over the
three prior calendar dates plus the selected report date. The initial history
contains **14 available runs across 4–7 December 2026**. Current unpublished
or uncovered 12z/18z runs are not silently replaced with older issues.

MAGMA uses the completed archive at/before the verified direct ENS completion
schedule for each exact EC run, within one hour. 18z pairs to the next-day archive.
The official schedule is refreshed, not hardcoded. Pairing is approximate;
neither API query time nor initialization is asserted to be publication time.
GFS operational uses the identical nominal initialization, not proven common
publication timing. No asynchronous latest/live MAGMA is used for comparison.

The top table flags headline model issue/archive times and snapshot/query times;
the nearby expander lists timing for every selected historical line. Original
mean snapshot and history retrieval times are separate and retained.

**Tenor reference:**

- Choose an **explicit earlier run** to compare any available cycle/date.
  These bars and summaries use the same contiguous complete common delivery
  dates across UK/NWE and models. Partial dates are flagged, not full tenors;
  there is no horizon stitching for an explicit custom pair.
- Multi-day line charts always use actual, unspliced EC/model horizons.
  Model colour, cycle dash style, increasing opacity for newer runs; hover
  shows exact issue/archive/retrieval. Missing countries are never zero.

## Members, data and security

MetDesk provides 100 numbered EC perturbed members plus control/mean in the
verified runs. Actual IDs/counts are discovered. **Load headline EC members**
queries only the selected issue. The empirical P10–P90 band requires complete
perturbed-member coverage; it is not calibrated probability. The same member
ID is summed across all six NWE countries before calculating percentiles.

Snapshots are separately saved in `weather_app/data/` and allowlisted/validated.
No credentials, PPA book, Databricks, recommendations, Slack writes or Drive
uploads are included. Existing report files/delivery schedules are untouched.
Credentials stay server-side using Windows DPAPI or `METDESK_TOKEN` supplied
as an environment variable. Never put tokens in source or browser fields.

Uses the existing engine at `~/.claude/skills/metdesk-weather/scripts`;
override with `METDESK_ENGINE_DIR`. `legacy_app.py` and `README_previous.md`
retain the prior layout for reference; `app.py` runs `comparison_app.py`.
ECMWF weather-skills was reviewed, not installed or used to manufacture
MetDesk-generation members. Public/team hosting is not configured; local
server binds to 127.0.0.1.

## Tests

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests -v
```
