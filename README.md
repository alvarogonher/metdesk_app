# MetDesk wind desk — model/run matrix

## Standalone HTML snapshot

`export_html.py` generates a self-contained offline copy from validated local
restart checkpoints, using the existing app chart/summary/table renderers.
It captures Wind, Solar, Temperatures, Overview and cached Risk views for all
three metrics. It does not duplicate a live Python server or retrieve data.

```powershell
.venv/Scripts/python.exe weather_app/export_html.py --date 2026-12-16 --output reports/weather_app_html_20261216/weather_app_snapshot.html
```

Dates are explicit; adapt the example. Requires valid same-date checkpoints
for all three feeds, current dependencies including Streamlit testing, and the
existing MetDesk engine modules (no credentials/API access during export).
Runs in an isolated Python process; no running-server RAM/cache changes.
Output overwrite is refused. Plotly is embedded once, hidden charts render
lazily, and the HTML blocks external connections. Open the file directly in
a browser. Country-card filters, risk-metric switching, zoom/pan/hover and
legend toggles work offline. Run pairs and calculated tables/summaries remain
fixed to exported selections; updates require the Python app/new export.
Provider forecasts are embedded: share only with licensed authorised users.

## Current views — 16 December

UK Temperature summary tenor rows append the signed arrow+kth/d exposure proxy
without changing their original°C levels/deltas, dates, reference mix, bold
format or covered/earlier-run qualifiers. Uses that row's unrounded UKmean
temperature delta×1000/actualcovered days—not Risk's P50delta. Blue upward
exposure arrow / red downward arrow, no Exposure/longer/shorter words in rows.
The copyable rich/plain summaries and Overview reuse identical enriched rows.
No estimate for missing comparison data or uncalibrated non-UK country views.

The exposure-change cards and Work-in-progress placeholders were removed from
Risk at the user's request. Risk is weather-only again; the UK Temperature
summary and future Slack alerts retain their signed kth/d suffixes.

Risk defaults to **report-day 0z vs previous working-day 0z**, using cached
exact runs independently of the main chart checkboxes; missing defaults are
shown as unavailable, not silently replaced by 6z/18z. Manual choices persist
through ordinary reruns. Tenors is the default period. No numeric threshold,
detail-tenor dropdown or single-tenor summary-stat cards remain.

Member-period distributions use **smooth lines with translucent area fills**,
in compact 380px charts, with current/reference P5/P50/P95 markers. Normal is
in the shared run legend, not a percentile annotation. Separate title/legend
rows leave space above two percentile-label rows entirely outside the plot
and vertical marker lines (reference just below current). Labels read
P5/P50/P95 without a run-name prefix; colour identifies the run. P5/P95 are
dotted and P50 heavier (blue current, orange reference). Separate P5 and P95
shift bands span each corresponding pair: **P5 higher → light orange, lower →
light blue; P95 higher → light blue, lower → light orange**, absent for
equal/unavailable pairs. Display curves
use a shared Gaussian bandwidth/grid and unit-area density (not bar-height
member percentages); empirical probabilities/percentiles remain unsmoothed.
Negative support is allowed for temperature, not generation. Tail probability
heatmaps/tables measure strict **below reference-run P5 / above reference-run
P95** for both runs on the same full-contract dates; percentage-point changes
retain the audited same-population checks. They do not compare each run with
its own quantiles (~5% by construction). Missing reference bounds stay blank.
Covered-date Wk+2 distributions retain their explicit date/window labels.
Member-value exports now include all displayed tenors, not a selected detail.

Five tabs: **Wind / Solar / Temperatures / Overview / Ensemble Risk & Probability**.
Overview contains only the six weather cards (two each for Temperature, Wind,
Solar). BMRS chart, load/update button and timestamp were removed; no active
app view imports or calls BMRS. Last retrieved refers only to MetDesk feeds.
The combined Renewables tab was removed to reduce per-rerun work: no combined
Wind+Solar forecast/member construction or combined country charts are built.
Overview reuses separate Temperature, Wind and Solar summaries/cards. Risk
offers those three metrics only. Archived Renewables calculation helpers/tests
remain for compatibility, but are not executed in the active app path.
This changes rendering work, not the Wind/Solar API download scope. Use the
primary EC-only refresh for the smaller download scope. Remaining tabs still
mount upfront for client-side switching; rendering is not yet lazy-loaded.

Advanced overlays are strictly independent per issue: selecting 6z shows only
its real members, bands and P50 over actual 6z coverage; selecting 0z shows only
0z. Select both to display both populations independently. No automatic 0z
member tail, shared-boundary extension, cross-run interpolation or gap filling.

Start from `C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Open **http://127.0.0.1:8501**. The laptop/server must remain running.
First-time setup:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r weather_app/requirements.txt
```

## Combined selection matrix

### Download scope and optional restart cache

Use **Refresh EC ENS only** for EC Wind/Solar/Temperature means and members,
or **Refresh all models** for the full listed model set. Both retain the
report date plus three previous issue dates, and preload ensemble members for
the report-day 0z and previous working-day 0z runs without selecting them in
Advanced. The sidebar has no Report date selector: the newest cached report
date is shown automatically (Europe/London today when empty), while manual
refresh targets the current Europe/London report date. **Load remaining
members** follows your last download scope. Display selections never initiate
API downloads.

Forecasts normally live in RAM. Optional local checkpoints restore forecasts
and members after server restarts, without API calls. Enable explicitly:

```powershell
$env:METDESK_LOCAL_CACHE = '1'
# Optional: an absolute directory OUTSIDE the source checkout.
$env:METDESK_LOCAL_CACHE_DIR = 'D:\MetDeskRuntime\cache'
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Default location: `%LOCALAPPDATA%/MetDeskWeather/cache-v1` on Windows, or
`~/.cache/MetDeskWeather/cache-v1` otherwise. A machine-local `settings.json`
in that default directory containing `{"enabled":true}` also opts in.
`METDESK_LOCAL_CACHE=0` overrides that file and disables all disk-cache reads
and writes. The sidebar **Local restart cache** shows status and skipped files.

Only validated, completed Wind/Solar/Temperature snapshots and member arrays
are stored (versioned JSON/gzip with SHA-256 integrity checks, never pickle).
Original issue/retrieval times, coverage and missing values survive. Files
older than 72 hours by original retrieval time are not restored; up to four
recently saved report dates per feed are retained. Refresh
explicitly for the newest provider runs. Bad/incompatible files are skipped,
not treated as forecasts. Forecast save failures leave RAM data available and
are reported. Local files are not encrypted: use a company-approved restricted
directory and comply with the provider's data access/licensing policy.

Request attempts and provider holds are checkpointed before network I/O so an
ordinary restart cannot reset the same-clock-hour safety cap. Unreadable budget
state fails closed until the next hour; storage write failure blocks new API
requests while persistence is enabled. One app server per cache directory;
this is not a distributed/account-wide budget coordinator. Other users/processes
sharing a MetDesk account still consume its allowance.

Never commit forecast caches or credentials to Git. Deploy with credentials
in environment variables/company secrets and keep cache storage outside the
checkout. No S3 is needed. A central host can use a persistent disk/volume;
ephemeral hosting loses checkpoints on replacement unless a volume is provided.
The app now bundles the required MetDesk engine scripts under
`metdesk_engine/` (override with `METDESK_ENGINE_DIR` if desired) and reads
`METDESK_TOKEN` from the environment or Streamlit secrets; see `DEPLOY.md` for
the Databricks Apps deployment from GitHub `alvarogonher/metdesk_app` (token in a
Databricks secret scope).

The sidebar has a single **models × forecast runs** checkbox table:

Snapshot/date controls are collapsed by default; country/region selectors sit
side-by-side below Refresh. Compact matrix rows keep both forecast and Advanced
tables visible without first scrolling through snapshot controls or long help.

- Rows: EC ENS (blue), MAGMA (orange), GFS op (green), GFS ENS (purple).
- Grouped date headers: Dec 8, Dec 7, etc., newest first.
- Second header level: **18z, 12z, 6z, 0z** for each date.
- Today's **6z and0z columns are always visible**, with disabled cells when
  unavailable. Today's cycle columns are48px wide (older dates36px), giving the
  current date header more room. Today's12z/18z appear only when data are loaded.
  Older cycles with no usable data for any model are hidden entirely.
  A partially available cycle stays visible, with only missing model cells
  disabled. Date headers resize to the remaining cycles; a date with no data
  is omitted. New runs appear after a refresh supplies their forecasts.
- Tick the exact model/run intersections to show. Unavailable/unloaded cells
  are disabled. Scroll the table horizontally for older dates or widen sidebar.
- Defaults: **previous working day's 6z and 0z, plus the latest available run
  and latest available 0z**
  for **EC ENS only**. MAGMA, GFS op and GFS ENS start unchecked but remain
  available for manual selection.
  Reference day is Mon–Fri working-day based (Friday on weekends/Mondays,
  no inferred holiday calendar). Missing reference cells are omitted, not
  replaced with other hours; duplicate latest/reference cells count only once.
  Defaults apply on initial load/date change/refresh, not on manual unticking.
- Each model uses **its own newest selected run**. Thus EC ENS 6z can be
  compared alongside GFS ENS 0z without enabling GFS ENS 6z. Current/reference
  calculations, daily curves, tenor bars, model table, country grid and exports
  all respect the checked intersections, not a Cartesian product of rows/runs.
- For each model/delivery day, reference is the newest earlier selected issue
  with complete data for the displayed scope. The NWE comparison requires all
  six countries. Missing current data is never substituted from another model.

The matrix is a local, dependency-free Streamlit checkbox component with a
validated event reducer. Only model IDs, issue IDs, availability and checkbox
states are passed to it—no credentials or forecast payloads. Stale/invalid
events and unsupported cells are rejected. No API requests on ordinary clicks
unless enabled member controls require members for a newly chosen issue.

## Selected 6z and longer horizon

If a model's newest checked run is **6z**, its tenor/summary tail uses the
**checked same-day0z against checked prior-calendar-day0z**. Covered 6z dates
compare with the newest earlier checked reference (normally same-day0z).
Support 0z cells must be checked manually. Changing or unchecking a forecast
cell never automatically enables other runs, even when an older 6z becomes
the newest selected issue. A members checkbox enables only its exact matching
forecast cell, not supporting dates. Never fill missing interior 6z points.
Products partly/entirely on the old 0z tail are explicitly labelled, with both
current/reference source mixes in hover and the daily source audit.

Daily model-level curves remain separate actual, unspliced issued runs.
**Members, percentile bands and P50 use only their own Advanced selections**:
6z ends at its actual horizon without a 0z tail, even if the 0z mean is checked
in the forecast matrix. Select 0z in Advanced separately to display its full
horizon; selecting both makes both distributions available, without changing
either population's values. All Selected Members displays both member-line sets.
This changes advanced overlays only, not the qualified tenor/summary policy.

## Member controls and data quality

**Mean-run recency:** line emphasis follows the chronological order of selected
available runs for each model/country, not hardcoded cycle names. With0z/6z/12z
selected,12z is thick/solid,6z thick/dotted,0z thinner/dotted. Add18z and18z becomes
thick/solid,12z thick/dotted,6z/0z thinner/dotted. The same rule works across date
boundaries and does not let a newer issue of another model change this model's
style. The newest two selected available runs use3.8px; older ones2px and reduced
opacity. All plotted values and native missing points/horizons are unchanged.
The established special0z solid tail outside a latest short6z's coverage remains
only for that0z/6z case; selecting a later12z/18z removes that special case.
Wind/Solar/Renewables/Temperature share this rule and Overview reuses the figures.

When18z and same-day12z are available, automatic current-day selection uses
18z+12z without redundant0z/6z. Checking18z selects12z and clears that day's
0z/6z; explicitly re-checking an older run afterwards is respected. Historical
reference dates are not removed. If12z is missing,0z is not silently discarded.

For a selected12z current run, paired daily references use the most recent
earlier selected complete issue: today's6z where it covers the date, then today's
0z. This never fills absent CURRENT12z values. Unavailable summary text now
distinguishes current coverage from a missing reference and names missing fuel
dates for Renewables. A Wind Wk+1 covered21–22Dec is not a full-week forecast.
Recent partially published runs are revalidated on explicit Refresh after the
120-second cache lifetime. Native /dtgs coverage is checked before re-fetching
country arrays; complete/archived data are reused and failed updates retain the
verified old values. This prevents a partial12z Solar snapshot being pinned
forever after later forecast dates become available.

The **Advanced × forecast runs** matrix sits beneath the forecast matrix,
with EC ENS/GFS ENS rows and grouped date/run columns. **Current EC ENS0z and
previous working-day EC ENS0z are selected by default**, when those exact runs
are available and enabled in the forecast matrix. Saturday/Sunday/Monday use
Friday as the previous working day. No missing default issue is substituted.

Toggles are ordered **Percentile bands / Members / P50 median**, with Members
off by default. One Members toggle shows all audited member/control lines for
every run selected in Advanced; off hides individual member lines. The former
Recent/All split has been removed. Bands and P50 remain independent. Most recent
selected member overlays are blue, older selected runs orange; means retain
model colours. Individual perturbed member opacity is now .25 (lighter);
bands/P50 unchanged.

Checking more Advanced cells does not override display preferences. Defaults
apply once on a new session/date or explicit refresh, not on ordinary widget
reruns. The existing Members toggle keeps the member_curves key; existing
sessions migrate once to the off default, and later explicit manual switches
are preserved.
Each visible run uses all audited members, including its separately styled
control; there is no individual-member picker. Checking an Advanced cell
visibly checks only its corresponding forecast cell. Missing members are
loaded only by the explicit shared **Refresh from MetDesk** button, never by
toggling a display option or selecting a tab. That refresh now loads **every
available app-listed model run and ensemble population**, not just selected
Advanced cells. Display selection is independent of retrieval. Listed models
remain the eight existing mean models; member matrices/collection now support
EC ENS, GFS ENS, EC AIFS ENS and MDai-FCN ENS. Deterministic models have no
member population. Temperature remains the existing EC ENS CWG product.

Loading covers the app's report-date plus three-prior-date run matrix, not an
unbounded provider archive. Pipelines run Wind → Solar → Temperature, with
shared serial HTTP transport, request caching and the 3,000 weighted-hit local
safety cap under the 4,000 account allowance. Same-date cached populations are
reused. Quota stops retain successful data and report unfinished runs; do not
mistake partial success for every member being available. Same-date refreshes
preserve display selections instead of enabling all the newly loaded runs.
Unchecking the forecast cell clears its member selections. Display settings
sit directly beneath the matrix, with P5–P95 / P10–P90 / P25–P75 band choices.
Bands use the full independently audited perturbed population, excluding control.
Band fills are pale: P5–P95 alpha .035, P10–P90 .07, P25–P75 .12; edges .25.
An uncached issue is re-expanded to its own complete audited population after
explicit loading; previously known member IDs do not limit the loaded curves.
Each selected advanced run retains its own full actual horizon and source label.

Enabling a display toggle automatically loads missing members for the exact
Advanced issue cells only, never an unpicked supporting 0z. Saved data is reused; no extra
Load members button. Failures are sanitised and attempted once per model,
issue and mean-snapshot generation to avoid rerun loops. Off/on retries;
changing issue triggers that issue's member load without refreshing means.

Control is the unperturbed member, not the mean/percentile. Bands are empirical
member ranges, not calibrated confidence intervals. NWE sums the SAME member
ID across IE/FR/DE/NL/BE/DK before computing percentiles. MAGMA and GFS op have
no synthetic members; GFS ENS is a separate model. Bands and curves are line-
chart-only, never member bar points. P10 lower/P90 upper hover is explicit.

The saved supplier payload exposes up to 100 member labels, including zero-filled
extras. The app excludes whole-series, cross-country all-zero candidates only
after remaining members+control reconcile to the independently saved same-issue
supplier mean across multiple countries/dates (0.05% + 0.00002 GW tolerance).
On checked 8-Dec runs this supports **50-member EC** / **30-member GFS subsets**.
This is disclosed as an inference, **not supplier-confirmed member-count metadata**.
Raw data is retained. Failed validation hides the band; genuine zeros are not
removed merely for their value. Separate retrieval times and audits are retained.

## Country/region layout

Comparison: both selectors are in the sidebar directly below **Refresh from
MetDesk**. The paired matching blue frames retain their country headings.
Left defaults UK and
offers UK/IE/FR/DE/NL/BE/DK/ES/IT. Right defaults **NWE ex-UK** with all six flags,
or any individual country (basket flags then hidden). Both can show the same
country. EC ENS summaries are on **Countries**, in one shared bordered section
at the top of Countries, above the chart matrix and revision table. They sit side by side,
with scope flags/names and separate copy buttons, retaining the two sidebar
scope choices (UK/NWE by default). Comparison now shows its charts without
summary text. Summary heading: **EC ENS summary: 🌬️ Wind update — {date} {run}, versus
{reference date} {run}:**, using EC's selected anchor and actual reference
sources (multiple sources are listed when necessary). Direction markers are
green 🟢 / red 🔴 / neutral ⚪ emoji dots. Their inherent emoji colours survive
plain-text copying better than CSS-coloured arrows. Comparison charts are **Daily + tenor revisions** in
one 560px figure → **tenor levels** in a 360px figure. Fullscreen on the combined
figure shows both daily and revision panels, with separate date/tenor axes.
Weekend tenor columns (WE/WE+1 etc.) in both revisions and levels share the
daily chart's pale-grey background, restricted to their own subplot.

Each summary has **Copy summary**, writing both `text/html` (bold, coloured
emoji dots and line structure) and newline-separated `text/plain` to the clipboard.
Rich-text destinations preserve styling; plain-text destinations retain words,
emoji dots and line breaks but cannot display custom text colours/bold. Direct selection/copy
inside the summary remains available if clipboard access is blocked.

Countries: **UK/NWE/Germany**, **France/Spain/Netherlands**,
**Italy/Denmark/Belgium**, then **Ireland on a fourth row**. NWE is an ordinary
chart beside UK, not a collapsed dropdown. Flags/titles sit inside charts; legends are
hidden in compact cards. Expand (⛶) restores an interactive legend and a large
chart; close/Escape restores the grid. Axis zoom also reveals the legend.
Expanded cards use98% width (max1280px) and about82% viewport height (max780px,
bounded to keep header/screen clearance), with
reduced internal margins and a compact scrollable legend instead of filling
the available page. Expanding scrolls the chart into the visible viewport so
the top summary block cannot leave it partly off-screen. Closing restores the
grid's exact pre-expansion height; viewport resizing remains responsive.
Underlying cards are hidden while a card is expanded.
Each card combines **daily levels → tenor revisions → tenor levels**, with
independent date/category axes, without increasing the grid's overall area. Compact bars
show small signed GW labels (full precision/references in hover); expansion
enlarges labels and restores dated tenor ticks and all three panels' legends. Revision calculations use
that country's own complete selected comparison dates, not the UK/NWE plan.
Tenor levels show current (solid) and reference (pale) mean GW bars from the
same country/product plans as revisions. Compact view shares the bottom tenor
labels across the two bar panels and hides pale-reference value labels; hover
and expansion retain all values. Revision GW labels stay visible.
Compact daily ticks show day numbers and omit repeated calendar text labels
to avoid overlap; expansion restores full dates/weekdays and calendar labels.
Weekend shading matches all three panels. Missing matched references show a note,
never a zero bar or another country's data. Advanced members/bands/P50 remain
on the daily panel only.
Above the grid, **Tenor revisions** and **Tenor levels** switches independently
show/hide those panels across all country cards: revisions on and levels off by default. Daily
lines remain visible. Controls stay side by side even on narrow screens.
The daily panel takes the freed internal space; any still-visible tenor panel
keeps its height. With both off, the line chart fills the whole plot area;
outer grid/card sizes and the bottom data table do not change. The same choice
applies in expanded view; hidden panels' axes/shading/labels/legend entries are
also hidden. Visibility changes never refresh forecasts or alter selections.

The dedicated **Tenors tab is removed**. Tenor views remain inside Comparison,
the country cards and the revision table beneath them. NWE overlaps its six
constituents: do not sum aggregate and country rows. No saved data were deleted.
Grid height adapts to the actual remaining desktop viewport (minimum390px).
Compact grid height is increased58.4% over the original sizing (20% taller than
the previous sizing). Revision and current-level bar labels are explicit,
10px bold with a light outline; reference-level labels stay hidden in compact
mode and available in hover/expansion. Expanded-view sizing is independent.
The first three rows use the compact viewport-sized layout; Ireland is below
them on row four. Small/mobile windows may need scrolling. Shared forecast/advanced
selections apply to NWE and every country, without changing source coverage.
The country-order introduction, supplement-retrieval paragraph and legend/
fullscreen help paragraph are omitted; source data/audits remain available.
Spain/Italy NEVER
enter the strict six-country NWE aggregate. Missing countries are not zero.
Scopes/timing tables, selected series and daily reference audits are below frames.

Legends have short `08_0z` IDs; full issues/dates remain in hover/audits/JSON.
Levels/revisions use model colours, signed revision labels, always-visible
bar values and short `Bal-Wk 09-13` ticks. Latest report-date0z/6z lines are
thicker. Weekends pale grey on white; ISO product labels share one level.
Solid seasonal norm is supplier-provided, with averaging years/capacity
adjustment unspecified—not verified as a 5-, 10- or 30-year normal.

## Sources / local security

Visible tabs: **Comparison, Countries**. Models & revisions is now a
table below the Countries chart matrix/shared summaries, not a separate tab. Former
Daily data and Source audit tabs remain removed (saved data are not deleted).

Models & revisions has **nine countries + NWE × selected models only**,
with signed tenor Δ GW/direction dots and the latest selected issue/archive.
Flag thumbnails are directly beside country names; both columns stay pinned
when scrolling horizontally. Revision cells use a red–white–green gradient
centred on zero, with one symmetric raw-GW scale across the whole table.
Larger positives are greener, larger negatives redder; zero is white and
unavailable cells neutral grey. Source values stay numeric for sorting;
signed display formatting and CSV precision do not determine the colours.
The CSV contains raw values/country names, not image data URLs or styling.
The table follows the matrix tightly; the gradient explanation is below the
table rather than consuming space above it.
The table/CSV country order is **NWE, Germany, UK, France, Spain, Netherlands,
Italy, Denmark, Belgium, Ireland**. This does not reorder the country charts.
It uses each country's own selected comparison plan and a shared dated window
per tenor across table rows. Unchecked models/runs are excluded entirely, never silently
enabled or read from unchecked runs. Missing selected comparisons are
**Unavailable**, distinct from unchanged0.0. A combined revision CSV is available.
Run timing, relevant hover/details, country warnings and local saved snapshots
retain provenance without the two removed tabs.

Loading or reloading the app opens saved data immediately: **no automatic
MetDesk refresh**. Click **Refresh from MetDesk** to fetch new means/history/
countries. Explicit advanced-overlay loading remains unchanged when enabled.
A failed manual refresh is sanitised and retains saved data. The loaded-data
caption states the snapshot's original retrieval time rather than implying it
was refreshed merely by opening the page.

Archive collection first retains verified country payloads from the fresh main
snapshot and exact-issue saved history. These keep their original issue/date/
retrieval metadata; date arrays are reindexed, never extrapolated. A supplier
HTTP500 must not erase already-verified current0z or prior-day6z/0z. Newest
missing issues are requested before older ones; failures include status codes
in saved snapshot warnings. Missing uncached runs/countries remain unavailable. A compact
loaded-date/latest-known-EC status also flags an unsuccessful startup refresh.

Refresh saves a new wind-only snapshot with four cycles over three prior dates
plus report date, all four means and nine countries. MAGMA archive is paired
approximately to refreshed direct ENS completion schedule (18z pairs next day),
never latest-live in a revision comparison. GFS op/ENS are nominal-cycle matched,
not asserted simultaneous publication. Comparison coverage is paired to EC.
Initialization/retrieval times are not called publication times.

No PPA/Databricks/trades/recommendations/Slack/Drive writes in this app. Existing
PDF schedules are separate/unchanged. Server binds **127.0.0.1** only. Windows
DPAPI or server environment METDESK_TOKEN; never browser/source secrets. Uses
local engine `~/.claude/skills/metdesk-weather/scripts` (METDESK_ENGINE_DIR override).
No public/team deployment or authentication configured.

AIFS appears in the catalogue (`ecaifs`, `ecaifsens`) but `/issues` returned
401 for both with this connection, while EC ENS worked. Not exposed as a
usable model until supplier access is enabled. ECMWF weather-skills was
reviewed, not installed or used to manufacture MetDesk generation members.

## Tests

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests
```

Prior design docs/UI tests are archived outside active test discovery.
`app.py` runs `comparison_app.py`; `run_matrix.py` / `matrix_frontend/` handle
the matrix, `selected_comparison.py` calculation plans, `history_charts.py` the
country/regional curves and member segments. Data snapshots remain separate.
# Memory-only forecast cache — 11 December 2026

## Ensemble Risk & Probability — 15 December

**Shared ensemble colours across the weather charts:** the most recent selected
member run for each model is blue (members, percentile bands and P50); earlier
selected member runs are orange. This includes earlier cycles from the same
day. The colour anchor is the Advanced member-run selection, NOT a newer mean-
only forecast selection. Wind, Solar, Renewables and Temperature share these
styles; Overview copies the same figures. Existing mean-run line colours,
opacity/width rules, source values, percentile math, missing gaps and retrieval
times are unchanged. Unperturbed current control traces retain their neutral
grey styling; historical control traces use orange. No members are fetched or
selected automatically by this presentation change.

New sixth tab; Overview and the original weather tabs are preserved. Compare
the two countries/regions chosen in the shared sidebar. Choose Wind, Solar,
Renewables or Temperature, then a genuinely selected ensemble model/current
issue/earlier reference, separate left/right GW/°C thresholds, and Daily or
Tenors. A detail-tenor selector controls only summary cards/member tables;
all five tenor distributions remain visible. Generation supports EC ENS and
GFS ENS; Temperature supports EC ENS.
Run choices come from the shared forecast matrix; a missing cached member run
is shown as unavailable, never substituted with an older run.

- Daily P10–P90 envelope, P50 line, seasonal norm and editable threshold.
- Two heatmaps shown together: current absolute probabilities (%) followed by
  current−reference changes (pp), for daily or whole-tenor threshold/norm events.
- Complete/expected numbered member counts, P10/P50/P90/spread and marginal
  probability changes (percentage points) on identical dates and ID sets.
- Five vertically stacked member-mean histograms per scope, ordered Bal-Wk,
  WE, Wk+1, WE+1, Wk+2; audit/method notes and CSV per scope. Wk+2 may show a
  labelled covered-date distribution; other incomplete full tenors retain an
  explicit unavailable slot rather than being dropped.

Current and reference ensembles are now overlaid explicitly: blue/solid current
versus orange/dashed reference daily member lines, independent P10–P90 bands
and P50 lines, plus overlaid selected-period histograms using common bins and
separate per-run percentage normalization. The individual-member toggle controls
the thin lines only. Run labels, exact issue hover data and member counts identify
each population. Incomplete reference intervals remain gaps; a wholly absent
reference population is explicitly reported and no reference curve is fabricated.
The stats/CSV include reference percentiles, spread and member counts. Expand
the member-period values table for separate run values by supplier label; no
member-to-member change or assumed trajectory pairing is calculated.

The probability panels show **Current-run probabilities (%)** and then
**Change vs reference (pp)** simultaneously in Daily and Tenors modes; no
display selector is needed. Changes are current event share minus reference
event share. All four events
(below/above the threshold and below/above normal) use a shared symmetric
−100..+100pp diverging scale: blue decreases, orange increases, zero neutral.
Those colours describe probability movement, not an economic risk/trade signal.
Unavailable comparisons remain blank, never zero; current probabilities can
still be inspected above even when reference members are unavailable.
For example, an event moving from30% to50% is +20pp, not a20% relative change.

Each threshold applies only to its own column's probability calculations,
fan/histogram threshold lines, cards and CSV metadata. The two columns remain
independent even if both selectors choose the same country. Changes to one
threshold do not alter the other side or the underlying ensemble values.

This is **uncalibrated ensemble member frequency**, not a price/scarcity model
or forecast-skill score. Control/mean excluded. All audited cached numbered
members must cover every date of a period; incomplete populations/tenors remain
blank. Percentiles use NumPy linear interpolation AFTER each member's equal-
daily-weight period mean, not averages of daily percentiles. Contract-probability
tenors are not stitched or shortened to a partial contract. Threshold equality is separate;
below+above need not sum to100%. Different normal values suppress normal-share
changes; model/population mismatch suppresses all probability changes. Across-
run IDs are not treated as paired physical scenarios.

**Wk+2 distribution exception:** full-week coverage is not required for its
histogram or detail cards/member table. These use the longest contiguous window
of dates with complete audited-member coverage, preferring dates shared by both
runs. If only one run covers any dates it can be shown alone; the other is never
averaged over a different window. The chart is labelled **Wk+2 covered**, with
actual dates, covered-day count and full-contract dates alongside it. No member
is dropped to create that window and no issue is spliced. Detail CSV exports
include actual covered dates and a partial flag. Full-Wk+2 probability heatmaps
and contract stats remain unchanged and require complete delivery dates.

NWE uses the existing six-country Wind, five-country Solar/Renewables and
population-weighted Temperature definitions. Renewables pairs audited same-
issue Wind/Solar member IDs before adding/aggregating/percentiles. Supplier
normal reference periods remain explicitly qualified. Data stay in the shared
RAM cache; the risk tab never calls supplier APIs, loads credentials, writes
forecast snapshots or changes Slack delivery. The existing explicit Refresh
button loads all listed member runs; Advanced/risk selectors only affect display.

## Overview comparison selectors — 15 December update

Weather summaries now follow the approved concise Slack format in every tab,
including Overview: title and current cycle bold, short tenor names bold, dates
plain, levels to one decimal, signed temperature changes and bold green/red
movements. The four summary tenors are Bal-Wk, WE, Wk+1 and WE+1; the full chart
and table tenor sets are unchanged. Covered tenor names/dates remain accurate,
without a repeated coverage sentence. Separate older 0z comparisons carry only
“not a 6z update”; genuine mixed-run tails remain explicitly identified.
The left summary adds a plain divergence-only note for the selected right
region, only when dates and current/reference sources match exactly. Summaries
and formatted clipboard copies use the same content. No forecast refresh or
automatic Slack send is triggered by rendering; values follow app selections,
not an imported/hardcoded scheduled Slack snapshot.

Overview replaces the former Cockpit. The shared **Country view** selector sets
the left column and **Region / country view** sets the right column, for both
Temperature/Renewables summaries and the Temperature, Wind and Solar charts.
It copies existing country-card figures; changing selectors makes no API calls.
Unavailable countries retain empty cards rather than falling back to UK/NWE.
Duplicate country selections are supported. BMRS and its load/update controls
appear beneath the left column only when **Country view** is UK; selecting a
different first country hides BMRS, even if UK is selected on the right.

## Former Weather Tightness Cockpit — historical design (superseded)

A **Cockpit** overview tab is appended after the existing four tabs. It uses
the SAME selected cached EC ENS runs, countries and Advanced ensemble issue;
no new MetDesk queries, forecast files, price inputs or weighted tightness index.
It shows separate renewable-supply and winter-heating-context revisions, normal
departures, Wind/Solar attribution, selected-run daily anomaly charts, regional
divergences and same-issue P10/P50/P90 tenor distributions.

Supply is the cached Wind+Solar same-five-country construction. Temperature NWE
remains its distinct population proxy; degrees and GW are never combined into a
number. A qualitative revision-alignment label is shown only when dates AND
current/reference issues match exactly. Otherwise signals explicitly remain
separate. Heating context applies only to Oct–Mar delivery dates; no summer
cooling or calibrated demand/price model is assumed.

Uncertainty uses complete tenor means for every included member of the one
explicitly selected Advanced EC issue, excluding control, with no fallback to
an unselected issue. Below-normal percentages are empirical ensemble shares,
NOT calibrated scarcity probabilities. Missing normals/members/comparisons stay
unavailable. The source/audit table and CSV retain actual periods/issues.

Scheduled afternoon alerts now start checking at **13:00 Europe/London**, with
15-minute readiness retries until17:00UTC; morning remains07:30. This is separate
from manual dashboard refresh. Old12:45 jobs are paused.

## Unified summary arrows and level labels — 15 December

All four app summaries now use the same sign colours: green higher, red lower,
grey unchanged. Icons are filled SVG block arrows (10/24-width shaft), not thin
font glyphs or coloured circles; the bold movement phrase has the matching colour.
Plain-text copying retains Unicode direction arrows. Summary container styling
is also shared. Chart model colours and directional table colour rules are NOT
changed by this summary-only request.

Tenor level panels use the same explicit black/transparent/outside value-label
renderer for Wind/Solar/Renewables/Temperatures, including Temperature references
which previously had no text. Compact shows current levels only; expanded shows
current and reference levels. Labels use one decimal, preserve full-precision
values, reserve pixel padding and remeasure after hidden-tab resize. Shared
daily-panel60%expanded layout and expanded-only legends remain unchanged.

## Expanded daily-panel emphasis — 15 December follow-up

When a country chart is expanded and either tenor toggle is on, its daily mean/
member chart occupies60%of plotting height. A single tenor panel uses the lower
30%, with10%spacing; with both panels enabled, smaller revision/level panels
share the lower area with label gaps. With both off, daily occupies100%.
Compact grid sizing/layout, data, colours, legend rules and label padding stay
unchanged. The shared frontend applies the rule to every country in all4tabs.

## 15 December: readable delta panels and separate temperature Slack alerts

Country cards are now32%viewport, bounded250–350px, with extra plot-header space.
Names remain top-left (left8px/top6px); text wraps within the existing label region
without colliding with the expand button. All delta labels are black, transparent
and outside the bar ends with a6px gap. Delta axes reserve actual pixel space for
both positive/negative labels, recalculated after resize/hidden-tab activation;
the revision panel is28%of plot height to avoid tenor-label interference.
Actual rendered text bounds are checked after layout to maintain an outside gap
even when Plotly cached a zero-height hidden-tab label box. Country-name anchors
remain unchanged. Legends are expanded-only: compact zoom/resize cannot reveal
them, and a collapsed-card CSS rule enforces that presentation.

The separate scheduled workflow now sends TWO private Slack DMs per00z/06z:
Wind and Temperature, at07:30/12:45Europe/London. Independent per-metric delivered
markers prevent duplicates. App source retrieval remains manual; scheduled alert
archives/collectors are separate and do not refresh this app. No PDF/Drive/PPA.

## Keep unavailable tenors on the axis — 14 December follow-up

All named tenors starting inside the presentation window remain on the country
revision/level axes, including WE+1 and Wk+2 even when no valid comparison exists.
Only real available deltas receive bars and black labels. Unsupported comparisons
are null/blank, not zero; interior gaps are not averaged. Category-axis bounds
retain these slots even for an entirely unavailable country. Daily date axes
still auto-scale. Temperature already retained all tenor slots.

## Latest timestamp / taller cards / compact tenors — 14 December follow-up

The sidebar now shows ONE bold Last retrieved timestamp: the latest actual
retrievedAt across the selected Wind/Solar caches and loaded temperature feed.
It is not the render time or a new derived-Renewables retrieval time.

Country cards use31%viewport height, bounded240–340px (previously27%,206–300px),
uniformly across all four tabs. Expanded sizing remains unchanged.

The user explicitly prefers **automatic date ranges**, not pinned ranges. Daily
axes retain autorange while sharing date tick formatting. Compact tenor axes use
one shared abbreviation function: BW, WE, W+1, WE+1, W+2; covered periods retain
the* marker. Temperature ISO-week and earlier0z qualifiers no longer crowd compact
ticks; full coverage/source details remain in expanded labels/hover and summaries.

## Renewables Supply & Revision Monitor — 14 December

Tabs now run **Wind / Solar / Renewables / Temperatures**. Renewables uses the
same shared controls, ten country/region cards, expandable daily/member charts,
tenor levels/revisions, copyable summaries and model revision table/CSV. It is
derived entirely in RAM from the selected cached Wind/Solar snapshots: **no extra
MetDesk calls**, forecast files or independent refresh process.

Totals require matching model, exact source issue/archive, country and delivery
date. A missing fuel is unavailable, not zero. Combined NWE is strictly
**FR/DE/NL/BE/DK for BOTH fuels**, excluding Ireland and UK. It must not be
constructed by adding standalone Wind NWE (six countries) to Solar NWE (five).

Bands/P50 are calculated after adding matching **audited member IDs** from the
same Wind/Solar model issue, then summing matching regional members. Separate
percentiles are never added, and control is excluded from percentile population.
Only IDs accepted by both source audits are eligible. Missing members/countries
remain unavailable. A combined seasonal normal is explicitly labelled as the
derived sum of separate supplier normals, not an official combined normal.

Summaries include Wind/Solar revision contributions. Additional attribution
panels show relative Wind/Solar revision bars and a black total marker by tenor
and delivery day, plus exact-source tables/CSVs. Fuel contributions use the SAME
current/reference issue for each delivery day as the combined-total plan and
must reconcile to it. Earlier0z/Friday fallback, covered periods, run styling,
black one-decimal labels and weekend backgrounds match existing tabs.

Shared controls now order **Percentile bands / Members / P50 median**. Last
retrieved timestamps are bold in the sidebar for the three source feeds; the
long Loaded/latest-issue line and beyond6z explanatory paragraph were removed
from chart bodies at the user's request. Exact source qualifiers remain in
summary rows, hover and attribution exports; freshness is never invented for
the derived Renewables view.

## Identical weather chart styling — 14 December follow-up

`chart_style.py` is now the shared source for Wind/Solar/Temperature mean widths
and opacity, member/control colour/width/opacity, percentile band boundaries and
fills, and P50 line style. Current-day0z/6z means use3.8px, historical means2px.
EC members use#93c5fd/.8px/.35opacity; control#94a3b8/1.5px/.65opacity. Temperature
previously used lower member opacity and thinner means. No data/calculations or
solid6z/dotted0z-overlap styling changed. Seasonal norm width is2.5px throughout.

## Latest selected6z line emphasis — 14 December

Daily mean lines now use the same presentation in Wind/Solar/Temperatures:
the latest selected6z is **solid** over its actual available days. Its separately
selected same-day0z is **dotted** where6z has data and **solid** elsewhere. Older
dates/cycles retain their prior styles; deselecting6z restores an entirely solid
0z. Each country/model uses its own actual6z coverage, including genuine gaps.

Only plotting segments change: all segment points come from the SAME issued
run, sharing an existing0z endpoint at a style boundary to keep its own curve
continuous. No run stitching, new forecast samples, missing-point replacement,
additional API requests or changes to tenor calculations/member data. Each run
keeps one legend entry and its own issue/retrieval hover metadata.

## Current shared controls / solar region / chart presentation — 14 December

This section supersedes earlier independent-control, solar-three-decimal-delta,
six-country-solar and solar-orange-chart descriptions below.

- One **Weather controls · Wind / Solar / Temperatures** sidebar applies exact
  model/run selections, ensemble issue selection, Members, bands, selected band
  ranges, P50, summary countries and tenor revision/level switches to all tabs.
  The run matrix uses the union of cached feed availability. Each view filters
  that shared selection to its supported exact runs; temperatures remain EC ENS
  only. Missing runs are not substituted. Controls and tabs never fetch forecasts;
  the one Refresh button loads shared selected member issues for every feed.
- Solar **NWE ex-UK excludes Ireland**, per explicit user request: strict
  FR/DE/NL/BE/DK sum. UK and Ireland are excluded; Spain/Italy stay country-only.
  Wind retains IE/FR/DE/NL/BE/DK and temperatures retain their population basket.
  Cached solar country means, same-ID members and norms are reaggregated on read
  without an API refresh, source-array edits or timestamp changes. Missing any
  of the five remaining countries still makes that regional point unavailable.
- Charts use the Wind model palette, including EC ENS blue in all three tabs.
  Delta labels are black, signed one-decimal values; calculations keep full
  precision and rounded zero is0.0. Solar/temperature labels use explicit
  data-coordinate annotations to remain visible in compact and expanded cards.
  Directional summary/table colours remain separate from model chart colours;
  all country table deltas use green positive / red negative (no solar orange
  or blue, no temperature red-positive / blue-negative).
- Temperature daily charts explicitly use a date axis, enabling the same pale
  weekend background as Wind/Solar. Shading is confined to the daily subplot.
- Beyond selected6z coverage, Wind/Solar use selected same-day0z versus selected
  prior-working-day0z (Friday on Mondays), with explicit earlier0z qualification.
  Interior gaps are not filled; raw forecast/member lines stay unstitched.

## Lower API usage — 14 December 2026

All three app pipelines share a bounded **RAM-only HTTP response cache** (128MiB,
2,500 entries) and one network I/O lock. Identical concurrent timestamp/discovery
requests are coalesced; query parameter order does not cause duplicate downloads.
Only successful, nonempty, counted responses are reusable. Model, exact issue,
country, element, date range, member flags and credential identity remain separate.
Cached response bytes and original retrieval timestamps are preserved unchanged.

Reuse windows: issue discovery60s; recent exact runs/timestamps2min; exact runs
older than24h up to3days; climate1hour; locations/models24hours. Recent forecasts
are checked again after the short expiry, so an incomplete arrival is not pinned
permanently. Cache eviction/restart may require re-downloading. No disk/S3 is used.

Recent **CWG temperatures use `/latest` with the exact selected issue**, costing
0.25 quota hits and avoiding the separate `/dtgs` call. Native sample parsing,
complete-day requirements, member selection and countries are unchanged. Older
issues use `/dtgs` + `/forecasts`; a400/404 from latest may fall back to the SAME
issue only. Auth, server and quota errors do not trigger this fallback.

**Wind/solar stay on PowerGen `interval=base`**. The supplier's `/latest` supports
hires only, not daily Base. No unvalidated resampling is introduced just to save
quota. Their forecasts, dimensions, climate and member requests still benefit
from shared caching. All models and countries remain available.

The account allowance is4,000 weighted hits per clock hour. This server stops
new network requests at a conservative local3,000, reserving headroom for other
processes, and shows its locally counted usage in the sidebar. This is NOT a
supplier-wide remaining-quota counter: earlier uninstrumented calls and other
apps/alerts are unknown. Cache hits remain available at the local cap. A supplier
quota message (including in HTTP500 or200 responses) or429 pauses app network
calls until the next clock hour. Other transient failures get one exact-request
retry with bounded exponential/jitter backoff. No readiness polling is added.

Transport wrappers hot-upgrade on the next collection without restarting or
clearing cached forecasts. Scheduled scripts remain unchanged: they run in a
different process and are not counted by this app's in-memory budget.

## Solar tab — 14 December 2026

Client-side tabs now appear as **Wind / Solar / Temperatures**. Solar reuses the
generation dashboard structure: country grid and expanded charts, exact-run
model/member selectors, copyable UK/region summaries, tenor levels/revisions,
seasonal norm and shaded revision table/CSV. Positive solar revisions are green;
negative revisions red, matching the other country tables. Solar values are shown to three decimal GW precision so
small winter changes remain visible; calculations retain full precision.

Solar uses `https://api.metdesk.com/get/metdesk/powergen/v2/forecasts` with
`element=solar`, `interval=base` (daily-average MW, converted to GW), **not CWG
irradiance**. UK is `GB_met_emb`; NWE is strictly IE/FR/DE/NL/BE/DK, excluding UK.
Matching member IDs are summed before regional uncertainty calculations. The
existing member audit excludes control and validates suspect zero-only members.
Climate uses the same PowerGen element; baseline years/capacity adjustment remain
unspecified. Eight model endpoints were access-checked; run/tenor completeness is
still verified independently rather than inferred from that access check.

One explicit Refresh collects all three feeds independently. Solar has its own
RAM-only snapshot cache, controls and saved expansion state; wind snapshots can
never backfill solar. No forecast files, S3, deployment or new scheduled solar
alerts are introduced. Latest selected member retrieval happens at Refresh;
switching tabs does not fetch or rerun Python. Existing wind comparison coverage
and explicitly qualified earlier-run rules are reused unchanged.

## Temperature tenor coverage / visible revision columns — 14 December

The table now shows country flags/names followed immediately by numerical tenors.
Repeated model/current-issue metadata is shown once in a caption, not before the
numbers; the full metadata remains in the CSV. This avoids hiding all values off
the right side on laptop-sized windows.

Temperature tenor planning is shared across summaries, charts and the table:
- Full products use complete matching current/reference days.
- **Bal-Wk covered** uses one contiguous actual common block; leading incomplete
  delivery days may be excluded and the actual dates are labelled.
- **Wk+1 covered** uses a contiguous Monday-start prefix only, with identical
  dates for current/reference levels and deltas. Missing weekends are not filled.
- A selected06/18z run with a genuinely shorter clean horizon can show separate,
  explicitly labelled **earlier0z** longer-tenor comparisons, only when that
  same-day0z is also selected. Earlier0z references exclude the newer06z run.
- Daily run/member lines are untouched and unstitched. No other absent product
  is silently shortened or valued as zero. Interior missing points are not filled.

## Smooth client-side weather tabs — 14 December

Wind and Temperature now use **client-side tabs**, not a segmented control that
reruns Python on every view switch. Both cached views are rendered once; switching
between them does not fetch data, rebuild members or show a loading spinner.
The sidebar has grouped controls for each view and one commonRefresh button.

CommonRefresh now retrieves default latest0z members alongside means/history and
norms, plus any additional selected member issues. Member retrieval failures are
reported without discarding valid means. Uncached member selections show a
Refresh instruction rather than fetching during rendering. Explicit supplementary
load buttons still fetch only when clicked. Hidden country frames resize when
their tab becomes visible, without purging their charts or losing expansion.

A source-only version before this optimisation was saved in
`reports/app_versions/metdesk_20261214T124738Z/metdesk_app_source.zip`, including
the collector engine and public capacity reference; credentials/forecasts excluded.

## Cleaner legends / wind-style temperature table — 14 December

Individual ensemble members and control remain drawn and hoverable, but no longer
appear in either Wind or Temperature legends, including expanded country charts.
Mean-run lines, bands, P50 and seasonal norm keep their legend entries.

The temperature revision table now mirrors Wind: pinned flag/country columns,
NWE/Germany/UK-first order, model and selected initialization, dated tenor columns,
signed one-decimal changes and one symmetric raw°C colour scale. Green=higher/warmer,
red=lower/cooler, white=zero, missing=neutral/Unavailable. Calculation precision is
unchanged. Temperature summary/bar/table changes display one decimal; CSV revision
values are exported to one decimal too. Rounded zero never displays as negative0.0.

## Summary headings and temperature emphasis — 14 December

Both views now share the heading structure:
`🌬️ Wind update · UK · EC ENS (14 Dec 0z, versus 11 Dec 6z + 11 Dec 0z)`.
Temperature uses `🌡️ Temperature update` with the same region/model/date syntax.
All dates/references come from actual selected sources, not fixed example dates.

Temperature summary tenors and movements are bold in the displayed/rich-copy
formats. Green🟢=higher/warmer, red🔴=lower/cooler, grey⚪=unchanged. Rows without a complete
current/reference comparison have no bullet. Unavailable tenors can remain bold
without implying numerical availability. Forecast calculations are unchanged.

## Temperature seasonal norm — 14 December

Temperature daily charts now include a solid slate **MetDesk seasonal norm ·
30-year** line from **CWG v2 /climate, elementtt, variantnormal**. Live access
verified:14 daily values for all9 country feeds, plus the same-weight NWE index.
The supplier documentation defines normal as30 years but does not state the
exact years. This metadata is specific to CWG temperature, not the wind norm.

The climatology endpoint supplies one noon-labelled daily value; it is not
parsed as four forecast samples. Negative normals are valid, duplicate/nonfinite
values rejected and missing values stay unavailable. NWE uses the same fixed
population weights/all-constituent requirement as forecasts. Norm retrieval has
its own timestamp; it is never a forecast mean, ensemble band or revision baseline.
Only daily level charts show it. CommonRefresh fetches the norm with forecasts;
a failed optional/climate request does not fail a valid temperature refresh.

The regional display label is now simply **NWE ex-UK**, as requested. The
Belgium & Luxembourg country label and methodology still identify its coverage.

## NWE temperatures and shared-cache reliability — 14 December

Temperature now includes **NWE ex-UK · BE/LU proxy** beside UK, in the same10-card
order as Wind, with a default UK/NWE copyable summary pair. This is a derived
population-weighted average of IE/FR/DE/NL/DK and supplier **Belgium/Luxembourg**,
not the exact wind basket or an official MetDesk regional index. The former blank
Belgium temperature card now shows the actual labelled Belgium/Luxembourg feed.

`temperature_weights.py` holds verified World Bank2024 SP.POP.TOTL counts
(API last updated2026-11-11). BE/LU weight is the sum of those two populations.
Every region/member/day requires all six CWG series; missing data are not
renormalised. Same-ID members are combined first, then bands/P50 are calculated.
Method/source and percentages are visible in a collapsed methodology section.
Country CWG spatial weighting may not match the national-population footprint.
Wind/NWE calculations and scheduled alerts remain unchanged, with Belgium only.

Both forecast caches now use one `st.cache_resource` RAM store, shared across
views and UI-module reloads. No disk/S3 is used; restarting the server clears it.
One common Refresh updates both pipelines; selecting Temperature then Wind does
not require another refresh. Wind display is filtered to the common Report date.
PowerGen requests now retry transient500/502/503/504 once, with safe endpoint
diagnostics if still failing. CWG retries are separate and not multiplied.
Authentication/permission/rate-limit errors are not retried. Persistent supplier
failure can still prevent a dataset loading; the other dataset remains usable.

## Matching country cards and temperature summaries — 14 December

Wind and Temperature use the same per-card height rule (27% of viewport, bounded
206–300px), three columns and5px gaps. Total grid heights differ with row count,
but individual cards are identical; text above the grid no longer changes sizing.
Expanded sizing/centering and restoration are shared too. Cache versionv8 resets
old sizes; Wind componentv7 and Temperaturev2 load the revised frontend.
Overview passes `chart_scale=1.25`, enlarging only its two-column cards by 25%
while the source grids keep the shared 27%/206–300px rule.

Temperature now has a bordered two-column copyable EC ENS summary section above
the grid, default UK/Germany, with sidebar Summary country/Compare country choices.
Bal-Wk/WE/Wk+1/WE+1 show complete-tenor°C levels and warmer/colder revisions from
exact plotted selections, actual dated references and day counts. Incomplete
products are explicitly unavailable. NWE temperature remains pending agreement
on the BE/LU proxy and regional weights; no unapproved regional series is invented.

## Shared refresh — 14 December

One sidebar **Refresh from MetDesk** button now retrieves **both wind and
temperatures**, whichever view is open, using one shared **Report date**.
The two pipelines run concurrently and publish their own successful cache
updates independently. A CWG failure does not discard successful wind data;
a wind failure does not prevent a temperature update. Separate result messages
name each failure and whether an existing cache is retained. Changing views
does not refresh. Data remain in RAM only; scheduled Slack alerts are unchanged.

## AI wind models and CWG temperatures — 14 December

- Top **Weather view** selector switches between Wind and Temperature. No
  Comparison tab is restored. Both views keep data in RAM only; their report
  forecast/member selections are independent; Report date and Refresh are shared.
- Wind adds **EC AIFS, EC AIFS ENS, MDai-FCN op and MDai-FCN ENS** to the exact-run
  matrix and all country charts/tenor tables. Ensemble means explicitly request
  the mean and discard control rows; deterministic AI calls omit ensemble flags.
  AI rows start unchecked, preserving EC-only defaults. Advanced audited member
  overlays still support EC ENS/GFS ENS only, not the new AI ensembles.
- Temperature uses **CWG v2 / tt**, EC ENS only (AI CWG requests returned401).
  Country grid uses °C, exact-run matrix, independent ensemble issue selection,
  Members/bands/P50, larger country expansion, tenor revisions/optional levels
  and a revision table/CSV. Negative temperatures are valid.
- Each daily temperature is the arithmetic average of complete native UTC
  00/06/12/18 samples, not a supplier daily integral. Missing samples invalidate
  that day. Whole-tenor averages/revisions require every delivery day. No run
  stitching, missing-day fill or partial-tenor-as-full-tenor arithmetic.
- NWE temperature is deliberately omitted: country-weighted temperatures cannot
  be summed, or equally averaged into a valid regional value. No regional weights
  are supplied. Belgium is not listed by this account's CWG locations discovery;
  its card remains explicitly unavailable, not zero or another country's data.
- Temperature bands use complete returned perturbed members only and exclude
  control. No wind GW conversion, national-wind quality heuristic or implied
  seasonal-temperature norm is applied. Green=higher/warmer, red=lower/colder, not PnL.
- Existing scheduled EC wind-only Slack alerts are unchanged.

The UI now has **Countries only**. The former Comparison tab and its paired
charts/source tables are removed. Copyable EC summaries, country grid/expansion,
panel switches, model/member selectors and revision table/download remain.

The active app no longer reads or writes saved forecast files. It needs **no
Desktop archive, `weather_app/data` directory, database, S3 bucket or preloaded
snapshot**. Old storage instructions below are historical and superseded.

- Open the app and click **Refresh from MetDesk**. The newest cached report
  date is shown automatically; use the collapsed **Forecast cache** section to
  switch between cached snapshots.
- Refresh retrieves primary wind, exact historical runs and country data from
  MetDesk. A completed refresh is published to a process-wide memory cache.
- Mean/history refresh stays explicit: opening/reloading does not call MetDesk.
  Selected ensemble overlays can still fetch their exact issue on demand.
- Forecast/member generations are cached in RAM only, shared across users of
  the same server process. The cache retains at most30 published generations.
  Returned data are independent copies; users' selectors remain session-local.
- Refresh is transactional: intermediate data are not shown to other users.
  Failure retains the previous in-memory retrieval without changing timestamps.
- Restarting/redeploying clears the cache. Click Refresh again; archive failures
  with no cached exact issue are unavailable, never old-data substitution.
- The existing saved files are left untouched but are not discovered or loaded.

Deployment still needs server-side MetDesk credentials, the collector engine
and outbound API access. The collector engine is bundled under `metdesk_engine/`
and `METDESK_TOKEN` is read from the environment or Streamlit secrets; laptop
DPAPI is a local fallback, not a cloud requirement. See `DEPLOY.md`. The
scheduled Slack alert workflow is separate and its delivery-state archive is
unchanged.
