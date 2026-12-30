# Superseded pre-matrix design notes — active instructions are in README.md

## Independent auto-loading member toggles / AIFS availability

Directly below the four model switches are **EC ENS members** and **GFS ENS
members**. Each independently enables that model's line-only curves and bands.
Enabling a toggle loads any missing members for the newest selected issue
automatically, across countries with saved mean coverage; there are **no
separate Load members buttons**. Existing data are reused without API requests.
Changing the newest selected issue while enabled automatically loads that
issue's members. Mean forecasts and selected run/model switches are preserved.

Failed/incomplete loads report status, never substitute another issue/model,
and are attempted once per model/issue/mean-snapshot generation to avoid rerun
loops. Switch the relevant member toggle off/on to retry, or refresh inputs.
Routine tabs/chart interactions do not refetch cached members. Disabling a
model disables its member overlay as well. Curves and percentile display
settings remain separate below the run controls.

AIFS availability checked 8-Dec 2026: MetDesk `/models` lists `ecaifs` (EC AIFS)
and `ecaifsens` (EC AIFS ens), but `/issues` returned **401 Unauthorized** for
both while `eceps` succeeded with the same credential. They are **not currently
usable with this connection**; supplier entitlement/access needs confirmation.
No AIFS toggle or synthetic generation data has been added.

## Fourth model: GFS ENS

**GFS ENS** (`gfsens`, purple) is separate from **GFS op** (`gfsop`, green).
It participates in the same model/run toggles, selected country/NWE views,
3×3 country grid, tenor levels/revisions, model table and source exports.
Exact matching initialization issues are fetched over the saved historical
window. GFS ensemble mean rows are explicitly filtered (`member=mean`), never
confused with the control. Display comparisons retain the paired EC coverage
and actual shared dates; no GFS op data fill a missing GFS ensemble issue.

There are separate EC ENS and GFS ENS member toggles and display controls.
Their individual members, control, P5–P95/P10–P90/P25–P75
bands and P50 medians are calculated independently and rendered only when
that model is selected. GFS ENS overlays also work with EC ENS switched off.
No member points or bands on tenor bars; those use the supplier ensemble mean.

The saved 8-Dec GFS member response exposes labels 1–100 but 31–100 are
zero-filled on the covered horizon. The audited **30-member subset plus
control** is mean-consistent (6z: 45 country/day checks, 0z: 126 checks) using
the existing explicit tolerance. Band names and data-quality warnings disclose
that this is an inference, not independently confirmed supplier member-count
metadata. Trailing unavailable dates are not treated as zeros. Every model's
audit is compared against its OWN separately saved supplier mean.

Fresh refreshes include all four model means; older snapshots receive only
empty GFS ENS placeholders until **Load GFS ENS history** is used. New model
loading supplements the original snapshot without re-dating the original
EC/MAGMA/GFS-op queries. GFS ensemble member snapshots and metadata are stored
separately under `gfsEnsembleMembers`, not overwriting `ensembleMembers`.
MAGMA and GFS operational remain deterministic. Scheduled PDFs are unchanged.

## Explicit selected-6z tail rule — 8 December

When the newest selected run is **6z**, summaries/tenor levels/revisions retain
the longer horizon using the **selected same-day 0z** only after the actual
6z tail. Its comparison is then **same-day 0z minus previous CALENDAR-day 0z**,
not 0z minus itself. Actual 6z-covered days keep the newest earlier selected
reference (normally the same-day 0z). Never fill a missing interior 6z point.

When a different 6z becomes newest selected, its same-day0z/prior-day0z support
toggles are enabled visibly once if those exact issues are loaded. Subsequent
unticking is honoured: no hidden support data is used. Missing required issues
are explicitly flagged, not replaced with a different date. Model/country/NWE
coverage and selected-model rules still apply.

Products entirely on the 0z tail are labelled **earlier 0z vs yesterday 0z;
not a 6z update**. A partly updated product states its 6z+0z mix. Hover and
daily audit now show BOTH current-source and reference-source cycles. Daily
line charts stay separate actual unspliced 6z/0z runs; longer data is not
misrepresented as new 6z output. No change to source snapshots or raw values.

## Individual country legends / nested member ranges / light weekends

Each of the nine country charts again has its own **interactive legend**, also
visible when using its toolbar's Fullscreen button. The common top legend is
removed. Legends retain per-chart show/hide interactions; sidebar selections
still apply to every chart. Country cards are slightly taller for legend space.

Under Ensemble members, select **P5–P95**, **P10–P90**, **P25–P75** shaded ranges
and an optional **P50 median** line. Bands are nested from light outer to darker
inner, computed from the exact same audited member subset (including its
existing zero-filled-label warning), not additional supplier percentile
products or calibrated confidence intervals. Control remains separate and is
not included in percentile calculations. Missing country/member dates remain
unavailable; all bounds use lines without auto point markers.

Working-day backgrounds are white; weekends use a very pale **#f1f3f5** fill.
Product labels remain on the same level with only minimal alternating week tint.

## EC member clarification

Model/run/member toggles on the left change the series in every chart.
Percentile bands use shaded swatches, not dots.

**Control** is the unperturbed EC member, not the ensemble mean or a percentile.
Numbered members perturb the initial state/model; control is excluded from the
percentile calculation. **P10 is the lower edge, P90 the upper edge** of the
pointwise empirical member range. This is not a calibrated 80% outcome guarantee.
Both edges explicitly use lines (no auto-generated point markers) and hover
shows both bounds and the member count.

The 8-Dec0z saved payload has labels 1–100, but 51–100 are exactly zero across
all 14 dates and nine countries. Including them forced P10 to zero. The app
does not blindly discard real zero forecasts: it identifies whole-array,
cross-country all-zero candidate labels, then requires remaining members plus
control to be consistent with independently saved same-issue country means.
The explicit tolerance is **0.05% + 0.00002 GW** (separate source query times and
rounding); at least two countries and dates are required. On the recorded
126 country/date pairs the max residual is **0.002678 GW / 0.0161%**.

The visible band therefore says **50-member subset**, with an explicit data-
quality warning: the all-zero labels are excluded as a mean-consistent inference,
**not supplier-confirmed member-count metadata**. Raw snapshots stay unchanged.
If the check fails, the band is hidden rather than showing a misleading range.
A genuinely zero member is not removed merely for its value. Full audit is in
Source audit. Supplier confirmation is still needed for those extra labels.

The former **Load members for selected EC run** button is removed. Member
toggles now perform its load/cache work automatically, without choosing a
different weather run, refreshing mean forecasts or manufacturing members
for MAGMA/GFS op. Cache reuse preserves original source retrieval timestamps.

## Country explorer / 3×3 daily matrix

The **Country view** selector sits above both Comparison frames, not inside
the left frame. Headings, summaries and all three corresponding charts align
vertically; the left frame reserves the same flag-strip height as the NWE basket.

A matching **Region / country view** dropdown sits above the right frame,
defaulting to **NWE ex-UK** with all six basket flags. It can independently
show any of the nine countries; selecting a country hides the basket flags
and uses only that country's summary, norm, members and all three charts.
Returning to NWE restores the six flags and strict six-country aggregate.
Both selectors can show the same country without duplicate chart keys.

- Left Comparison frame has a **Country view** dropdown: UK, Ireland, France,
  Germany, Netherlands, Belgium, Denmark, Spain and Italy. Its flag, daily
  chart, EC summary and tenor charts all use that country's own wind data.
- Right NWE frame remains the strict **IE/FR/DE/NL/BE/DK ex-UK** total, with
  all six flags displayed. Spain/Italy are never added to this aggregate.
- **Countries** tab contains nine daily charts in a 3×3 matrix: UK/IE/FR,
  DE/NL/BE, DK/ES/IT. All use the same selected models and run toggles, including
  country-specific EC member curves/band when actually saved. Missing members
  are not replaced with the regional ensemble.
- Existing country raw runs are reused. The country extension fetches missing
  ES/IT model runs and their own seasonal norms, preserves original regional
  issue/retrieval timestamps and saves supplemental country query times.
  Future refreshes include all nine. **Load / complete country coverage** is
  available for older snapshots; no API refresh occurs merely by switching tabs.
- Country-only overlays stay on their actual EC-covered horizons. Norm period
  remains supplier-unspecified. NWE country sums, weights and membership are
  unchanged. Full window dates/member IDs and missing coverage remain auditable.
- For a wider 3×3 view, collapse the sidebar or open the app in a wide browser;
  each individual Plotly chart also supports fullscreen.

Latest model-filter/legend refinement: one shared **Selected models** list
now controls every chart, run, summary and data table. Unticking a model removes
all of its current/reference traces; there are no separate reference/comparison
model switches keeping hidden traces active. The shared run list is unchanged.
Short legends use **MAGMA · 08_0z**, **EC ENS · 08_0z − 07_6z / 07_0z**, etc.:
no extra EC after MAGMA, no year/month or `(by day)` in series names. Full ISO
issues, dates and exact daily fallback mixes remain in hover/audit/source JSON.
Bar delta text has fixed 11px sizing/no auto-constraining, is unclipped, and
has explicit axis headroom. Missing genuine data still has no invented label.

Latest control/colour refinement: **one shared Selected runs toggle list**,
so each active revision source is visibly on exactly once. Models likewise
use one shared list; dates/cycles no longer have
duplicate switches that could keep a supposedly disabled run active elsewhere.
All four models and current0z/prior-working-day6z/0z start selected. Changes
immediately recalculate every chart. **Revision bars now use model colours**,
matching levels: EC ENS blue, MAGMA orange, GFS op green. Signed values/zero
line show revision direction; green/red summary dots remain directional.

Start from `C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Open **http://127.0.0.1:8501**. Laptop/server must stay running.
First-time setup:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r weather_app/requirements.txt
```

## Selection and reference rules — latest 8 December clarification

- Defaults: **current report-date 0z**, plus previous working day's **6z and
  0z**, with **EC ENS, MAGMA, GFS op and GFS ENS enabled**.
  Working days mean Mon–Fri; holidays are not inferred. A refresh resets the
  run defaults; user model choices survive subsequent refreshes.
- Single model and run toggle lists determine the selected model/run pairs.
  All calculations take the **newest selected run**, even if it is in the
  Reference section or older than the newest available issue.
- For **each model/delivery day**, choose the **newest earlier selected run**
  with complete UK and strict six-country NWE data. Step back to the next
  selected issue if coverage is missing. Both regions use that identical model
  reference date/cycle; individual models can have different fallback coverage,
  which is disclosed in the exact daily-reference audit. No EC values substitute
  missing auxiliary data. No unselected run is used.
- With 8-Dec0z + 7-Dec6z + 7-Dec0z selected, references are **7-Dec6z for
  9–12 Dec, then 7-Dec0z for 13–21 Dec** in the verified snapshot. Bal-Wk is
  4 days 6z + 1 day 0z; weekend is 1 day each. Wk+1 and WE+1 use 0z only.
  The current 22-Dec value has no older selected reference, never a zero delta.
- Tenor reference means use the chosen whole daily values over exactly the
  flagged dates. This is a **mixed reference**, never claimed as one issued run.
  Do not fill missing CURRENT forecasts except the explicit, labelled selected-6z
  tail rule above. Partial products are explicitly dated;
  gaps are not averaged into a complete tenor.
- Levels, revisions, regional summaries, model matrix, daily audit and CSV
  exports follow the same selected plan. Per-model reference mix is in hover
  and **Daily reference selection · exact cycles by model** below charts.
- No separate/stale headline or fixed single-reference selector. Deselection
  recalculates the entire page. A genuinely absent model revision is explained
  and its empty trace omitted instead of reserving unused bar space.

## Layout

Comparison merges summaries and charts. Matching blue framed sections show
UK left / NWE ex-UK right, actual SVG flags, five compact EC ENS summary lines
(Bal-Wk, WE, Wk+1, WE+1, Wk+2), then **Daily → revisions by tenor → levels by tenor**.
Tenor labels and up/down movements are bold; covered dates remain explicit.

Revision and level bars share model colours, with pale reference levels.
Values always on; revision axis labels use
`Bal-Wk 09-13`, full dates in hover. Levels legend is below the axis with extra
space. Legends are 11px; earlier daily lines 2px, latest report-day 0z/6z 3.8px.

Daily line charts show **only selected model/run pairs** on actual unspliced
horizons, plus separately labelled solid seasonal norm. Permanent darker
weekends / aligned ISO product labels follow the selected report calendar.
Norm years/capacity adjustment are supplier-unspecified, **not verified as
5-, 10- or 30-year**. Timing tables, selected series and scope descriptions
are below the frames under **Run timing & sources**.

## Sources / members

**Refresh from MetDesk** saves a new wind-only snapshot, fetching four cycles
over three prior calendar dates plus the report date. Missing/unpublished runs
are not replaced. MAGMA is paired approximately using the freshly retrieved
direct ENS dissemination completion schedule (18z pairs next day), not the
latest-live view. GFS op is nominal-initialization matched, not proven common
publication timing. Original forecast/history/member retrieval times remain
separate; initialization/query times are not called publication times.

Actual MetDesk EC perturbed members and control are supported. Enable line-only
members for the newest selected EC run; load that issue explicitly if not saved.
No synthetic MAGMA/GFS-op ensembles. EC ENS and GFS ENS bands use complete perturbed
members; NWE sums the identical member across IE/FR/DE/NL/BE/DK first, never
missing-as-zero. This is not a calibrated confidence interval. No members on bars.

## Security / scope

Wind-only app: no PPA, Databricks, trades, recommendations, Slack writes or
Drive uploads. Local snapshots in `weather_app/data/` are allowlisted/validated
before use. Credentials remain server-side (Windows DPAPI, or METDESK_TOKEN
environment variable), never in browser fields/source/exports. Existing PDF
delivery schedules and report files are not changed by the app.

Uses local weather engine `~/.claude/skills/metdesk-weather/scripts` (override
METDESK_ENGINE_DIR); hosted deployment/authentication is not configured. Local
server binds 127.0.0.1 only. ECMWF weather-skills was reviewed, not installed or
used to manufacture generation members. Historical README/legacy app files
are retained but **not active**. `app.py` runs `comparison_app.py`, calculations
live in `selected_comparison.py`.

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests
```
