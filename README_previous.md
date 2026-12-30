# Previous prototype documentation — retained for reference

Wind-only first version: UK metered + embedded and strict IE/FR/DE/NL/BE/DK
ex-UK NWE; EC ENS, paired MAGMA and GFS op; exact-cycle daily/tenor revisions,
covered Wk+1 dates, regional divergence, seasonal norm, and timestamp audit.
No PPA, Databricks, trades, recommendations, Slack writes or Drive uploads.

## Paired model detail

**EC ENS detail** now displays UK in the left column and NWE ex-UK in the right:
tenor levels, tenor revisions, then daily level lines. Toggle EC ENS, MAGMA
and GFS op independently. Reference levels and bar labels can also be toggled.
The sidebar starts collapsed to give the paired charts more width; use the
top-left arrow to open snapshot/date/refresh and calendar controls.
The product/cycle plan is shared across models/regions, with earlier 0z and
covered partial products explicitly identified in the hover/date table.

Sidebar calendar toggles darken weekends and place background labels such as
`Wk-50 (ongoing)`, `WE-50`, `Wk-51 (Wk+1)` and `WE-51 (WE+1)` on all daily
line charts. Labels follow ISO weeks and the selected report date, not fixed dates.

## Real EC ensemble members

MetDesk was verified on 7 Dec 2026 to provide **100 perturbed members plus
control and mean**, not just the mean. Enable **EC ENS ensemble members** for
the saved members, optional empirical P10–P90 daily band and up to 10 individual
member curves/tenor points. **Load / refresh MetDesk EC members** is an explicit
server-side supplemental request for exact current/reference issues; it saves a
new snapshot and preserves the original mean-forecast retrieval timestamp.
All countries use identical member IDs; missing NWE country data are never zero.
Members/counts are discovered from responses, not hardcoded. A band requires
complete data for the available perturbed population; it is not calibrated
probability or an independent forecast-skill measure. No fabricated members
are added to the deterministic MAGMA or GFS operational forecasts.

Reviewed `ecmwf/ecmwf-weather-skills`: useful for raw IFS/ERA5/Polytope/earthkit,
but not a replacement for MetDesk national-generation modelling. It is not
installed or used to manufacture matching national wind-generation members.

## Start

From `C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r weather_app/requirements.txt
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Open **http://127.0.0.1:8501**. Leave the terminal/laptop running. Ctrl+C stops
the server. `start.ps1` works from any directory. Server binds to localhost,
not the LAN or public internet; anonymous team hosting is not configured.

## Data and credentials

- Starts from a separately saved **wind-only** snapshot of the existing report.
  The report date and original retrieval time are prominent; it is not called live.
- **Refresh from MetDesk** is explicit, server-side, and fetches exact runs for
  the selected London report date. Tabs/cycle changes do not refresh the API.
  Each refresh creates a timestamped file in `weather_app/data/`, without
  overwriting existing reports or altering the scheduled weather workflow.
- Uses existing Windows-DPAPI credential under the current Windows user.
  Alternatively supply `METDESK_TOKEN` as a process environment variable; never
  put it in a source file, browser field or committed config.
- Uses the existing weather engine at
  `~/.claude/skills/metdesk-weather/scripts`; override with `METDESK_ENGINE_DIR`.
  Engine files are not copied or modified by the app. A future hosted version
  needs a packaged engine, approved secrets store, authentication and licensing review.
- Snapshots are allowlisted/validated before display; PPA data is excluded.
  No credentials are cached/exported. Downloadable CSV/JSON contain wind only.

## Comparison rules

- Morning: prior actionable day 6z wherever complete, then prior 0z.
  Saturday/Sunday/Monday use Friday, not the prior weekend day.
- Intraday: actual 6z vs today 0z. Daily data are not spliced. Bal-Wk alone
  preserves the existing approved 0z-backed tail and is flagged explicitly.
- Wk+1 covered compares identical, labelled partial dates; not a full week.
- Model matrix is **morning 0z**, including in the afternoon view. Latest-model
  lines are explicitly asynchronous and not a matched revision comparison.
- Solid MetDesk seasonal norm: averaging years/capacity adjustment unspecified;
  **not verified as 5-, 10- or 30-year**. Missing countries/data stay unavailable.

## Tests

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests -v
```

Tests are offline: adapter validation, reference arithmetic, removal of PPA
inputs/secret fields, and Streamlit smoke testing with the saved snapshot.
