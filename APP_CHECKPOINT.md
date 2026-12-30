# MetDesk app — current saved checkpoint

## 17 December — server timeout / refresh reload fix

Original16DecStreamlit backgroundcommand hit86400second harness limit and
terminated; not a new MetDesk/download failure. Source/localdiskcache unaffected.
No automatic serverrestart or refresh performed in response.
Historical21:47log exposed reload-while-refreshing ContextVar identity error.
Fixed refresh_scope._MODELS and weather_refresh._DEFER_MEMBERS to preserve
identity across module reloads and reset through locallybound variable. This
also retains EC-only scope during reload, rather than reverting to allmodels.
43 focusedloading/scope/transport/summary/alerttests passed,including module-
reloadinsideactiveECscope and active stagedmemberflag. Latestsourcebackup
under reports/app_versions includes this fix and17DecSlackfooterremoval.

## 17 December — Slack Temperature footer removed

User requested omission of the Exposure proxy methodology footnote from future
Temperaturealerts. prepare_temperature_alert.message now ends after tenorrows/
NWEdivergences; arrow+signedkth/d suffixes/calculations remain unchanged. No
resend/edit of already-delivered17Dec00z. Morning17Decchannelconfirmed:
Wind1797492756.135879;Temperature1797492786.018499;independentlymarked.

## Saved for tomorrow — 16 December late evening

User requested saving current state for reload tomorrow. Source is on disk;
versioned source+engine+alert-reference ZIP created by
`reports/save_weather_app_source.py`, with independent file hashes/ZIP integrity
and saved_version.json in `reports/app_versions/metdesk_<UTC>/`.
Current UI:five tabs,no Renewables/BMRS,no Riskexposurecards. UKTemperature
summary/Slackalerts retain concise arrow+signedkth/d volume suffixes; Risk retains
compactdensity/P5P95colours/labels/default0zworking-daypair. No Gitcommit/push.
Latest focused regression39passed; no new full-suite run for final changes.
Optional local restart cache validated today:Wind22:13:06UTC /Solar22:13:30.943477 /
Temperature22:14:12.121936, all report16Dec, no APIcalls during save/check.
Cache stays outside source ZIP at%LOCALAPPDATA%/MetDeskWeather/cache-v1;
credentials and rawforecastcache files not exported. No serverrestart/download.
Tomorrow choose17Dec andexplicitly RefreshECENSonly fornewdaydata. Restored
16Decforecasts remain dated16Dec and must not be presented as17Decforecasts.

## Latest scope correction — remove exposure from Risk only

User requested undo of the exposure addition to EnsembleRisk&Probability.
Removed all per-chart exposurecards/WIPplaceholders, calculation helpers and
exposure auditmetadata from that tab. Retained all weatherdistributions,
P5/P95shading, compactlayout, selectors and tailprobabilities. UKTemperature
summary signedkth/d suffix and futureSlackalertformat remain unchanged.
Updatedregressions assert no exposurecards in Wind/TemperatureRiskviews.
Hotadapterupgrade preserves RAM/cache/counters; no downloads or Slackposts.
Supersedes all earlier descriptions of Riskexposurecards below.

## UKTemperature summary exposure suffix — 16 December

User requested same concise delta addition in Temperature summaries, original
formatunchanged. temperature.summary now appends arrow+bold signedkth/d toUK
tenor rows using the row's sameunrounded mean°Cdelta×1000/covereddaycount.
Temperature level/delta, date, reference mix, earlier0z and coveredqualifiers
unchanged; no Exposure/longer/shorter words in tenorlines. Exposure arrowblue
up/red down; temperature arrow remainsgreen/red. Added optionaldirection-marker
colour parameter, backward compatible. Copyabletext/HTML andOverview reuse
those rows. No volumes on missingrefs or nonUKviews. Hotupgrade preservesCACHE/
LOCK handles; no downloads/restart/Slacksend.3 focused summary+alerttests passed.

## Latest Slack row wording — 16 December

User removed `Exposure` and `longer/shorter` from Temperature alert tenor rows.
Volume suffix now arrow +bold signedkth/d only. Calculations/footnote/channel
scope unchanged. No automatic resend of the earlier manually requested DM.

## Latest Slack emoji choice — 16 December

FutureTemperature:warmer :up-green:; exposurelonger :up-arrow:; cooler and
exposureshorter both :down-red: (interpreted user's down-read as down-red).
Overrides genericUnicodearrows below. Signedkth/d unchanged. No Slackpost sent.

## Latest Slack exposure symbols — 16 December

User requested arrows rather than circles. FutureTemperature exposurephrases
use↑longer/↓shorter/↔unchanged, signedkth/d unchanged. Existingtemperature
arrows and appblue/redcard colours unchanged. No Slacksend/resend authorised.

## Latest exposure units — 16 December

User corrected exposure output to kth/d, not million therms. Updated app and
future SlackTemperature rows: original1m therms/°C totalpertenor /1000 /actual
coveredcalendar days. Longerblue/shorterred unchanged. App usesUKP50delta;
Slack uses that alertrow's UKmean delta with identical sources and dates.
Do not conflate these baselines or reinterpret as1m therms/day/°C. WIP on Wind/
Solar/regional sensitivities unchanged. Previewonly,no Slacksend/APIrequest.
38 non-UI risk+alerttests passed including signed per-day conversion. Saved
16Dec00z alertpreview:Bal-Wk+48.4,WE+125.0,Wk+1−25.0,WE+1−93.8kth/d.
Archived delivered snapshots/text/markers were not overwritten or resent.

## Temperature Slack exposure-delta format — 16 December

User requested future Temperature alert rows include estimated exposure deltas,
and preview here only. Updated authoritative prepare_temperature_alert.message:
same unrounded UK mean°C delta ×1m therms/°C once per tenor, warmerlongerblue
circle / coolershorterredcircle, bold signed mtherms phrase. Retains all actual
sources/dates, covered and earlier0z qualifiers; short assumption/non-additive
footnote. This is mean-vs-mean per alert row, not appP50-vs-P50. New reference
sections document it; markers/readiness/channel-only rules unchanged. Regression
test passed. Preview generated from saved16Dec00z snapshot with zeroAPIcalls/
Slack sends and verified archived delivered text hash unchanged. No6z preview
substitution or resend. Morning mean-based exposures:+.19,+.25,−.18,−.19mtherms.

## Latest exposure sign/highlight correction — 16 December

User confirmed warmer means longer, colder means shorter. Exposure proxy now
signed: (currentUKtenorP50−referenceP50)×1m therms/°C, once per tenor.
LONGER/positiveblue; SHORTER/negativered; unchangedneutral. Cards directly below
each distribution have23px bold signed value, tinted fill and5px accent border.
Wind/Solar/regionalWIP remainsneutral. This supersedes magnitude-only/sign-
unconfirmed text below. Scenario proxy, not measured inventory; no API refresh.
Full Risk-specific suite passed:38 tests,no failures,including UI and signed
exposure colours/highlights. No live provider download or server restart.

## 16 December — tenor temperature exposure-change proxy

- User supplied1million therms per1°C sensitivity. Every Risk distribution
  now has identical bordered Exposure-change estimate block underneath.
  UK Temperature: abs(currentP50−referenceP50)×1m therms, once per tenor,
  not per day. Shows warmer/cooler and magnitude; actual book sign not assumed.
  No position query. Requires complete comparable same-date/member populations.
- Wind/Solar Work in progress; no sensitivity invented. Non-UK Temperature
  Work in progress because a separate regional/country book sensitivity was
  not supplied. CoveredWk+2 proxy clearly labels covered window, not full week.
  Do not sum overlappingtenors. User may later specify signedbook sensitivity.
- Cached16Dec0z vs15Dec0z temperatures verified without API: UKP50 shifts
  Bal-Wk+0.125°C (~0.13m therms),WE+0.25625 (~0.26m),Wk+1−0.1375 (~0.14m),
  WE+1+0.19375 (~0.19m),Wk+2covered28–29Dec−0.6375 (~0.64m).
  Temperature source retrieved16Dec13:26:29.940364UTC, not fresh data.
- No all-model refresh needed: current app Temperature is ECENS-only and
  default0z pair is cached. No forecast collection/serverrestart triggered.
-Full risk-specific suite passed:38 tests,no failures,including10per-chart
  estimateblocks,UK temperature magnitude and no-download selection changes.

## 16 December — standalone HTML export

- User requested HTML version. `export_html.py` captures real app output in
  isolated AppTest process from validated local restart checkpoints. Network/
  auth calls blocked; local bootstrap/cache writes mocked. Running app untouched.
- Output `reports/weather_app_html_20261216/weather_app_snapshot.html`,10,776,959
  bytes, self-contained Plotly, five tabs, three cached Risk metric views.
  Client-side country-card filters and zoom/hover/legend toggles work offline.
  Hidden charts render lazily. Snapshot run pairs/tables/summaries are fixed;
  live refresh/recalculation needs Python/new export. Share only with licensed
  authorised colleagues; no credentials included or remote publishing done.
- Sources16Dec Wind13:25:50.197914 / Solar13:26:04.433383 /
  Temperature13:26:29.940364UTC; not a new provider retrieval. Zero API calls.
- Two export tests passed (self-contained/CSP/script escaping/credential-key
  rejection). Browser verified all five tabs, Wind/Solar/Temperature Risk switch,
 16 Risk plots, default16Dec0z vs15Dec0z, no console errors and no token patterns.

## Latest compact distribution layout — 16 December

- User requested shorter charts and labels outside line height. Chart380px
  (was520), top margin140px. Current labels ypaper1.12 / Reference1.02, both
  bottom-anchored with no pixel downshift; all labels above plot/vertical lines.
  Title/legend still separate, Normal in legend, P5/P95 colours unchanged.
-35 non-UI risk tests passed. Synthetic640px browser QA: title y11–30,
  legend y68–82, current labels108–123, reference127–142, plot begins148:
  labels fully outside and no title/legend/label overlap. No provider calls.
- Overrides older520px/22px-inside-plot notes below.

## Latest label spacing — 16 December

- Distribution Normal marker now has an entry in the shared Current/Reference
  legend, no inline Normal annotation beside P markers. Title is anchored at
  top, legend on separate lower row; enlarged top margin155px/chart520px.
- All percentile labels sit at top: Current first row, Reference22px below,
  both centred over their exact marker x. Added15% density headroom. Original
  percentile values, line colours and independently opposite P5/P95 band logic
  unchanged. No download/server restart.
-35 non-UI risk tests passed. Browser QA with nearly identical percentiles
  at640px width confirmed separated title(y14)/legend(y81)/label rows(y140/162).
  QA artifact is synthetic, not a provider forecast. No full-suite rerun for
  this layout-only update.

## Latest colour correction — 16 December

User clarified: keep P95 band logic, invert P5 only. P5 current higher means
light orange, current lower means light blue. P95 current higher means light
blue, lower means light orange. Equal/unavailable pairs have no band. Current
line remains blue and reference line orange. Supersedes same-rule text below.

## 16 December — soft distributions and P5/P95 shift shading

- User confirmed currentP5 vs referenceP5 (not P95 vs P5), then asked for the
  same rule for P95. Both independent matched-percentile bands now use light
  blue for current higher, light orange for lower; equal/missing pair no band.
- Member-period bars replaced with smooth shared-bandwidth Gaussian density
  lines, light fill to zero, blue current solid / orange reference dashed.
  Charts440px high (was310), larger fonts/labels13px. Marker labels P5/P50/P95
  without Current/Reference prefix; run colour and legend preserve identity.
- Density display integrates to one on a common256-point grid for both runs;
  y-axis correctly says Density, not Members%. Shared bandwidth handles small/
  constant samples without singular errors; generation support is >=0 and
  temperature can be negative. Smooth tails are visual only: actual member
  means/percentiles/tail probabilities unchanged, with brief display caveat.
- 34 non-UI risk tests passed, including density normalization/nonnegative
  support, same grid, six percentile markers, and opposing P5/P95 band colours.
  Full risk-specific suite (including UI) completed:35 tests passed,no failures.
- No live forecast download or server restart; cache/state retained.

## 16 December — simplified quantile Risk UI (newest risk authority)

- User requested report-day0z vs previous-working-day0z defaults and Tenors
  by default. Risk choices now use cached exact runs independently of chart
  cells (never downloads); unavailable default is explicit, not another cycle.
  Weekend/Monday reference uses Friday; no inferred holiday adjustment.
- Removed Detail tenor dropdown, both threshold inputs/lines, Bal-Wk P50 /
  P10-P90 / below-threshold summary cards and user-specified verbose captions.
  Member tables/CSV include all displayed tenors, preserving covered dates.
- Distribution histograms use shared bins with side-by-side grouped bars;
  six P5/P50/P95 markers for available current/reference populations, colour
  per run, P5/P95 dotted and P50 thick. No stacked/overlaid bars or threshold.
- Tail probability absolute/delta heatmaps and tables replace arbitrary
  thresholds with below reference-runP5 / above reference-runP95, common bounds
  computed on identical full-tenor dates. Own-run quantile rates would be
  mechanically~5%; do not present them as distribution-shift evidence. Missing
  reference bounds stay blank; delta still requires same audited member set,
  earlier reference and same metric/model. Normal shares remain separate.
- P5/P95 added to statistics, retaining old math helpers for compatibility.
  No missing-member filling or change to full-tenor probability requirements.
  Covered Wk+2 distribution uses matched labelled dates as before.
- 32 non-UI risk tests passed. UI test caught Streamlit treating a None option
  as no widget selection and selecting the first issue. Replaced missing/no-
  comparison option values with explicit empty-string sentinel; tail bounds
  stay unavailable after manual No comparison selection. Full risk-specific
  suite completed: 33 tests passed, no failures, including UI default pairs,
  Tenors, removed thresholds/details/cards and no-download selection changes.
  View-only live upgrade preserves all RAM forecasts and local quota state.

## 16 December — BMRS removed (newest view authority)

- User requested a lighter app: removed BMRS Overview card, manual load/update
  button, retrieval timestamp and footer text. Overview now has six weather
  cards only, plus separate Temperature/Wind/Solar summaries for selected sides.
- Active comparison/Overview modules no longer import or call BMRS; shared
  Last retrieved uses weather feeds only. Archived BMRS module/tests retained
  but not executed by active app. No provider requests or server restart.
- View adapter upgrade preserves RAM/cache/counters. Updated tests assert
  six UK-left Overview cards, no BMRS controls and no BMRS helper calls.
  Overview regression completed: 7 tests passed, no failures.

## 16 December — Renewables tab removed for rendering performance

- User requested removal of the combined Renewables tab. Active UI now has
  Wind / Solar / Temperatures / Overview / Ensemble Risk & Probability.
- Removed `renewables.build` from every app rerun (including matched-member
  pairing), combined wind_view/cards/tables and combined summary rendering.
  Overview reuses separate Temperature/Wind/Solar summaries and existing cards.
  Risk metric list excludes Renewables, migrating a stale selection to Wind.
  Shared controls no longer name Renewables. Legacy pure helpers are retained
  for compatibility, not deleted or called by the active app.
- Live upgrade reloads view adapters only, leaving RAM caches and request
  counters intact. No app-server restart or provider download requested.
- Wind/Solar collection scope and local restart cache are unchanged. Remaining
  tabs still mount upfront; do not claim lazy rendering or measured speedup.
- Updated UI regression expectations and added guard: app must render with
  `renewables.build` raising if called. Focused UI regression completed:
  32 tests passed, no failures. This is the focused suite, not a fresh full run.

## 16 December — optional local restart cache (newest authority)

- User approved optional local persistence for future team/GitHub use without
  S3. `local_cache.py` stores validated per-feed/date JSON/gzip checkpoints
  outside the checkout, with schema version, SHA-256 integrity, bounded reads,
  atomic replacements, 72-hour original-retrieval expiry and four recent
  saved report dates per feed. No pickle, credentials or raw HTTP cache bodies.
- Enabled on this machine via external `settings.json` under
  `%LOCALAPPDATA%/MetDeskWeather/cache-v1`. Other machines opt in using
  `METDESK_LOCAL_CACHE=1`; `=0` overrides local configuration. Optional directory
  override must be outside the source checkout. Data is local and not encrypted;
  use approved access-controlled storage. One app server per cache directory.
- App bootstrap restores once into existing server-owned RAM stores, without
  API calls, re-dating runs, filling gaps, or clearing counters. Newly enabling
  on a live server seeds already-cached snapshots; cold restores avoid rewrites.
  Successful explicit refresh/member-resume checkpoints completed feeds.
  Failed refreshes leave previous files and RAM data; cache warnings are shown.
- Same-clock-hour local attempted-request budget/provider holds are persisted
  before network I/O. Corrupted budget fails closed until next hour; storage
  write failures block new API sends. Not an account-wide/distributed meter.
- Sidebar `Local restart cache` shows enabled path, restored dates, skipped
  files and warnings; original Last retrieved timestamps remain visible.
  `.gitignore` excludes runtime caches and secrets; README documents setup.
- Live current16Dec snapshots saved successfully (~3.4MB total). Fresh isolated
  Python process, auth/engine blocked and checkpoint writes mocked, restored
  Wind14 runs / Solar14 / Temperature13 with zero API calls or skipped files.
  Original retrieval times:09:02:56 /09:03:10.173168 /09:03:43.223728UTC.
  Running server was not stopped or restarted; no live refresh was triggered.
- 49 focused tests passed (11 local-cache cases plus38 scope/transport/loading).
  Full suite including local-cache work completed:345run,343passed,2skipped,
  no failures. Tests used persistence disabled globally, with local-cache cases
  isolated in temporary directories, leaving the live user cache untouched.
- This section supersedes older RAM-only/no-restart-recovery descriptions below.

## 16 December — EC-only and all-model refresh buttons

- Primary `Refresh EC ENS only` downloads EC ENS means and members for Wind,
  Solar and EC Temperature across the existing report-date + three-prior-date
  scope. Secondary `Refresh all models` retains the full app-listed scope.
- Download scope uses a ContextVar separate from chart selections. EC-only
  skips other-model issue discovery, MAGMA schedule and legacy wind collector
  (which also downloads MAGMA), and other-model member batches. Previously
  cached exact-issue other-model country arrays and MAGMA pairing are retained.
- `Load remaining members` follows the last refresh scope; EC-only by default.
  No automatic provider download, disk forecast persistence or server restart
  was added. RAM-only rule still holds; restart recovery needs user approval
  for a local persistent forecast cache.
- App entry point supports a one-time scoped-adapter upgrade, deliberately
  leaving backend/temperature/memory_store owners and counters intact.
- Live new browser tab confirmed both buttons, no exception and the preserved
  last retrieval timestamp 16Dec09:03:43UTC. No live refresh button was clicked.
- 38 focused tests passed, including scope isolation and cached-other-model
  preservation. First full regression ran 334 tests: one error from the old
  test fixture loaded before its repair, two skipped, no other failures/errors.
  A fresh full regression has been started against the repaired fixture;
  await its completion before claiming full-suite success.

## 16 December morning — request-budget diagnosis and staged loading

- Live process confirmed 3,000 weighted attempts at the local safety cap, no
  provider hold, and one transport wrapper. Counters/cache were not reset.
  The supplier screenshot's 1,342 PowerGen hits is not reconciled with the
  app's combined PowerGen/CWG attempt counter; do not claim a supplier limit.
- Request errors distinguish local safety exhaustion from provider holds.
  Sidebar `MetDesk API usage / safety` displays safe RAM-only diagnostics;
  opening it makes no provider requests. Transport wrapper version is now 3.
- Explicit refresh stages all three core feeds before member batches. Scope
  remains all app-listed runs; display selection does not narrow retrieval.
  `Load remaining members` resumes against RAM core snapshots without running
  discovery/core/climate collectors. No automatic refresh was added.
- 32 targeted mocked tests passed (request cache, HTTP transport, staged
  refresh and bulk members). Full regression completed: 328 tests run,
  326 passed, 2 skipped, no failures. Browser showed no Streamlit exception.
- At the last browser check after 09:00 UTC, the natural hour reset had
  cleared the hold: 231.25 weighted hits / 235 attempts, zero failures,
  pauseReason not_paused. No extra full download was initiated by diagnosis.
- Morning 16Dec00z Wind and Temperature were posted separately to #uk_traders
  and independently marked delivered. Never resend to demonstrate a fix.

## Authoritative saved state — 15 December 2026 evening

This section supersedes all historical checkpoints below. Source backup and
checksum manifest are saved under `reports/app_versions/metdesk_<UTC>/`.

- Six tabs: Wind / Solar / Renewables / Temperatures / Overview / Ensemble Risk
  & Probability. Cockpit removed. Overview uses shared left/right selectors;
  Temperature/Renewables summaries and Temperature/Wind/Solar copied cards.
- BMRS surplus/margin below UK-left only, independent RAM load/update button
  with Last loaded UTC beside it. No misleading informational warning triangle.
- One Members switch shows all members of all Advanced-selected runs. Bands and
  P50 independent. Current/prior-working-day EC0z remain default member picks
  where permitted. Latest selected member run per model blue, older orange;
  lighter numeric lines (.25 opacity). Mean runs ranked by recency: latest
  thick/solid, previous thick/dotted, older thinner/dotted; rolls through18z.
  Automatic18z+12z selection omits redundant same-day0/6, manual re-check allowed.
- Explicit refresh loads all app-listed runs and ensemble members, independently
  of display selection: eight mean models, four generation ensembles (EC/GFS/
  EC AIFS/MDai-FCN), existing EC temperature feed. Three prior dates + report date.
  Sequential pipelines, serial HTTP, bounded cache and local3000 weighted cap
  below account4000. Keep raw quality flags; unverified is not fabricated data.
- Risk tab: independent side thresholds; current% and delta-pp heatmaps both
  visible; five stacked histogram comparisons Bal-Wk..Wk+2 per side. Wk+2 can
  use labelled matched covered dates, never claim a full-week distribution.
- Slack-style app summaries.12z compares with today6z then0z on valid dates.
  Fixed stale partial recent-run caching; explicit refresh rechecks native
  coverage before fetching newly published dates and retains old data on error.
  Missing-current vs missing-reference diagnostics now distinguish the cause.
- VERIFIED latest live refresh completed15Dec19:26:40UTC, allthree feeds success.
  Solar/Renewables Wk+1 is now present for selected12/6/0. UK Renewables15.8GW,
  +1.2GW vs today0z; Solar0.5GW, up<0.1GW. Historical numbers, not tomorrow's data.
- Latest full regression:323run,321passed,2skipped,no failures. Source is on disk;
  no Git repository/commit/push/deployment. EC46 access verified but app placement
  remains undecided, so EC46 is not silently added to the14-day controls.

### Resume tomorrow

Open http://127.0.0.1:8501/ if running, otherwise from the project directory:
`powershell -ExecutionPolicy Bypass -File weather_app/start.ps1`.
Forecasts/member/API/BMRS caches are RAM-only. A stopped/restarted server loses
those caches but NOT app source; choose tomorrow's date and explicitly Refresh.
Credentials are not in the backup; existing local DPAPI/env credential loading
remains required. Do not start redundant full collectors or bypass quota limits.

Future scheduled Wind/Temperature alerts are channel-only #uk_traders at07:30
and13:00London. The app does not send them. See newest skill instructions.

## Working-copy updates — 15 December 2026

The14December versioned ZIP remains the saved freeze; subsequent requested
changes are on disk in the working app. These points override older details:
- TabsnowWind/Solar/Renewables/Temperatures/Cockpit. Cockpit is cached EC ENS
  weather-driver overview with normal departures, separate supply/heating
  context, exact-source alignment, regionaldivergences and ensembleuncertainty;
  no weightedscore/priceforecast or additionalAPI. Full260run258pass2skip.
- Allappsummaryarrowsfilledheavy greenhigher/redlower; matching colouredbold
  movements. Allmetrictenorlevel labels blacktransparent/outside, currentonly
  compact,current+reference expanded. Expanded dailychart60%withtenors enabled.
- AfternoonSlackcheck13:00Europe/London (not12:45),15minreadinessretries to17UTC;
  morning07:30unchanged. Activeafternoonaut_279a89022001VhH3gHWZTU8mYI.
- Two separate Wind/Temperature Slack alerts per cycle, at07:30/12:45London;
  independent per-metric delivery markers, no PDF/Drive/PPA, old jobs paused.
  See latest metdesk-weather scheduled-delivery.md/temperature-alerts.md.
- Cards32%viewport bounded250–350px; country names retain their top-left anchors.
- All delta labels transparent/black/outside bars, with pixel-measured clearance
  from column ends and tenor ticks. Legends ONLY in expanded charts, not compact
  zoom/resize. Latest components Windv17/Solarv10/Renewablesv8/Temperaturev12.
- App regression245 run243 passed2 skipped; separate temperature alert workflow
  8offline tests passed. Current live validation is recorded in SESSION_HANDOFF.

Saved: **14 December 2026**. Current app source is in `weather_app/`; versioned
source/engine ZIPs and checksum manifests are in `reports/app_versions/`.
Latest full regression: **245 run, 243 passed, 2 skipped, no failures**.
No Git commit, push or deployment: this workspace is not a Git repository.

## Resume tomorrow

- Open **http://127.0.0.1:8501/** if the existing server is still running.
- Otherwise start locally from the project directory with
  `powershell -ExecutionPolicy Bypass -File weather_app/start.ps1`.
- Forecasts are **RAM-only**, not saved forecast files. A restart clears them;
  use the one **Refresh from MetDesk** button for tomorrow's report date.
- Saved app code, chart styling and all features are unaffected by closing the
  browser or restarting. No additional credentials are included in source ZIPs.
- Account allowance4,000 weighted hits per clock hour. App has a shared bounded
  RAM request cache, serial network I/O and local3,000 safety budget. `/latest`
  is used for eligible exact CWG issues; Wind/Solar retain exact daily Base.
  Do not launch redundant full refresh/audit processes or change this silently.

## Current UI and calculation rules

- Tabs: **Wind / Solar / Renewables / Temperatures**, client-side switching.
- One shared Weather controls sidebar: forecast model/run matrix and Advanced
  exact ensemble issue selection. Settings order **Percentile bands / Members /
  P50 median**. Controls, selected band ranges, summary countries and tenor panel
  visibility apply to all tabs. Defaults: EC ENS, members/bands on, P50 off;
  tenor revisions on, levels off. Unsupported exact selections stay unavailable.
- One bold **Last retrieved·UTC** value: latest original source retrieval across
  loaded feeds, never render time. No per-feed timestamps or API-efficiency prose.
- Country cards use31%viewport, bounded240–340px. Uniform across all4tabs, same
  expanded styling. Daily date axes AUTO-SCALE (explicit user preference).
- Compact tenor ticks BW/WE/W+1/WE+1/W+2, * for genuinely covered periods. ALL
  tenor slots remain on axes even when no delta exists; absent values remain
  null/blank, never0. No interior-gap averaging or invented missing forecasts.
- Delta labels visible, BLACK, one decimal. Wind label backgrounds transparent.
  Shared chart palette/mean/member/control/band styling for every metric.
- Latest selected6z solid over actual data; same-day0z dotted over that coverage
  and solid elsewhere. Separate issued runs remain separate, not stitched.
- Longer tenors beyond6z use selected same-day0z vs selected prior-working-day0z
  (Friday on Mondays), with actual sources in summaries/hover. Raw arrays unchanged.
- Wind NWE: IE/FR/DE/NL/BE/DK. Solar NWE: FR/DE/NL/BE/DK, Ireland excluded.
  Temperature NWE: existing verified population-weighted CWG constituent basket.
- Renewables is derived in RAM with NO extra API calls: Wind+Solar at matching
  model, exact issue/archive, country and day. NWE uses the SAME five countries
  for both fuels. Matching audited member IDs are added before percentiles;
  control excluded. Fuel contributions use total's exact dates/source selections
  and reconcile before rounding. Derived normal explicitly labelled as sum of
  separate supplier normals, not an official combined normal.
- App makes no trades, PPA/Databricks requests, Slack/email/Drive deliveries or
  forecast file writes. Separate scheduled Slack alerts remain WIND-ONLY.

## Archived checkpoint below — 9 December, NOT current behaviour

The following is retained solely as historical implementation/startup context.
It is superseded by the14December state above, README and current SESSION_HANDOFF.

## Start / access

From `C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Laptop: **http://127.0.0.1:8501**.

For the separately authorised same-Wi-Fi phone listener, from `weather_app/`:

```powershell
../.venv/Scripts/python.exe -m streamlit run app.py --server.address 192.168.0.60 --server.port 8502 --server.headless true --browser.gatherUsageStats false
```

Phone: **http://192.168.0.60:8502**, same Wi-Fi. Laptop must remain awake/online.
The address may change when Wi-Fi/DHCP changes; check its current Wi-Fi IPv4
before restarting that listener. LAN instance binds the Wi-Fi address only;
local instance stays loopback-only. No router/public sharing/firewall changes
were made. Background servers are not an installed Windows startup service.
Logging out/rebooting may stop them; saved app files are unaffected.

## Current UI

- Exactly **Comparison** and **Countries** tabs. Daily data, Source audit,
  standalone Tenors and standalone Models & revisions tabs removed from UI.
- Manual refresh only: app startup/browser reload uses saved data. **Refresh
  from MetDesk** explicitly collects means/history/countries. Exact-issue
  member loading may run for enabled/default Advanced bands if not cached.
- Sidebar: collapsed snapshot/date settings, refresh button, side-by-side
  country/region selectors, model/run matrix, Advanced matrix and settings.
- Forecast defaults: **EC ENS only**; previous working day's6z/0z + latest
  available run + latest0z. Duplicates collapse. MAGMA/GFS op/GFS ENS available
  unchecked. Matrix schema6. No automatic support-date checks after unticking.
- Current-date6z/0z columns always visible, disabled when unavailable. Current
  date cells48px vs36px on older dates.12z/18z appear only when loaded.
- Advanced defaults: latest selected available **EC ENS0z**, percentile bands
  **on**, P50/Members **off**. Manual changes respected. Settings order bands,
  P50, Members. Selections tied to exact model/date/run. Members means ALL
  audited members + control, no individual picker. Control excluded from bands.
- Advanced6z and0z overlays independent: only actual selected issue/horizon,
  no automatic0z member/band/P50 tail. Tenor/summary qualified reference/tail
  arithmetic remains separate and source-labelled.
- Colours EC blue/MAGMA orange/GFS op green/GFS ENS purple. Pale member lines;
  band fill alpha .035/.07/.12. Norm solid slate, supplier years unspecified.

## Comparison and summaries

- Comparison has matching region frames, Daily+tenor-revisions combined
  figure and separate compact tenor levels. Weekend shading on date/tenor axes.
- EC summaries are **at the top of Countries**, side by side in one shared
  bordered section, reflecting the two sidebar scopes (default UK/NWE).
- Heading includes selected EC date/run and actual reference mix:
  `EC ENS summary: 🌬️ Wind update — …, versus …:`.
- Intrinsically coloured 🟢/🔴/⚪ dots in HTML/plain clipboard. Copy summary
  button provides rich HTML and readable plain text; no summary on Comparison.

## Countries matrix

- Grid order: **UK / NWE / Germany**, **France / Spain / Netherlands**,
  **Italy / Denmark / Belgium**, **Ireland** on row4. Flags/titles inside cards.
- Each card: **Daily → tenor revisions → tenor levels**. Levels are solid
  current/pale reference. Revision and current-level value labels explicit,
  bold10px with a light outline; reference labels only hover/expanded.
- Compact height scale **1.584** (latest increase20% over prior1.32), compact
  size cachev7. Browser checked824px grid/201px inner cards at912×766 viewport.
- Above grid: **Tenor revisions** and **Tenor levels** switches, both on
  initially, independent and global across cards. Daily always visible.
  Remaining panels reflow; hidden axes/shapes/labels/legend disappear too.
  Bottom table/data/model selections unchanged by visibility controls.
- Zoom view94% width/max960px; height60% viewport/max480px, bounded to shorter
  screens. Auto-centres fully on-screen. Cached compact size restored on close.
  Last browser check about549×461px fully visible. Expansion survives rerenders;
  Close/Escape clears it. Country component name `metdesk_country_grid_v3`.

## Bottom revision table

- Inside Countries below matrix, **selected models/runs only**. Default EC
  gives10 rows; each extra selected model adds10. Missing is Unavailable, not0.
- Table/CSV order: **NWE, Germany, UK, France, Spain, Netherlands, Italy,
  Denmark, Belgium, Ireland**. Does not reorder charts.
- Flags directly beside names, both pinned. Symmetric red–white–green gradient
  based on raw GW across table; positive greener, negative redder, zero white,
  missing neutral grey. Source numeric values sortable; signed display labels.
- CSV contains raw numbers/names, excluding flag image URLs. Tight~46px gap
  from matrix to data; short guidance below table, not a long caption above.

## Data/security/validation

- UK/NWE/country data saved in `data/`; missing never zero. NWE strictly
  IE/FR/DE/NL/BE/DK (no UK/Spain/Italy). Tenor comparisons retain dated coverage.
- Recent MetDesk archive HTTP500 failures must not erase verified primary or
  cached exact-issue country payloads. `history.py` reuses exact issues with
  date reindexing/original timestamps; no wrong-issue substitution or filling.
- Credentials stay server-side DPAPI/env. No PPA/Databricks/trades/exposure/
  Slack/Drive actions in this app. Scheduled PDF workflow remains separate.
- Both9-Dec00z and06z scheduled reports were privately delivered/marked; their
  evidence is under `reports/weather_20261209/`. Do not duplicate delivery.
- Latest full test run **149 tests,142 passed,7 dated/saved-fixture skips**;
  browser checked all4 panel-toggle combinations, expanded mode, unchanged
  grid824px, zero console errors, both loopback/LAN health endpoints responding.

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests
```

## Main implementation files

`app.py` → `comparison_app.py`; `run_matrix.py` / `matrix_frontend/`;
`member_matrix.py` / `member_matrix_frontend/`; `member_loading.py`, `ensemble.py`;
`country_grid.py` / `country_grid_frontend/`; `combined_chart.py`, `charts.py`,
`history_charts.py`, `selected_comparison.py`; `model_revisions.py`,
`country_view.py`, `history.py`, `backend.py`, `summary_copy.py` /
`summary_frontend/`. `tenor_view.py` retains shared period/format helpers and
tested chart builders, though its standalone tab is no longer shown.
