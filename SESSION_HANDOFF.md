# MetDesk app — saved handoff

## Save requested; switch to ST Power report — 15Dec evening

- User asked to save app for tomorrow. Creating new versioned source+engine ZIP
  and SHA256/file-hash manifest under reports/app_versions, not overwriting14Dec.
  APP_CHECKPOINT.md newest section authoritative. Exclude credentials/ciphertext,
  rawforecast/data, runtime caches, logs, venv. Forecasts stay RAM-only.
- Latest post-fix refresh COMPLETED19:26:40UTC,all3feeds success,no errors.
  Browser verified selected15Dec12+6+0 Solar/Renewables Wk+1nowvalid. UK Solar
 0.5GWup<0.1;UKRenewables15.8GWup1.2;NWERenewables42.1GWup3.4, vs today0z.
  Headings correctly12z versus today6z+today0z. No additional refresh needed.
- User additionally asked weekly ST Power trade report for tomorrow's team
  meeting. Loaded weekly-pnl-review skill/workflow. User CONFIRMED1–14Dec2026
  (last14completedcalendar days), two weeks separated. New report folder required;
  do not overwrite frozenNov/earlierDec reports. Read-only Databricks only.
  Report generation not started yet; first finish source backup integrity check.

## 18z/12z display pair + real Solar Wk+1 diagnosis — latest15Dec19:17

- User says18z+12z means no current-day0z OR6z needed. run_matrix.prefer_late_pair
  now chooses18+12 for defaults and when18 is newly checked, removing same-day
  0/6 only. Older historical references untouched. Manual re-check of old runs
  afterwards respected. One-time late_pair_defaults_version migration applies
  this to existing selections. Without available12, keep long0z. Advanced member
  selections remain independent (no automatic member population additions).
- Reproduced user12/6/0 case in browser by selecting currentEC12+6 alongside
  existing0 and historical refs, no API calls. Confirmed mean styles12solid3.8,
  6dot3.8,0dot2. Cached Wind12 reaches22Dec; Wk+1only21–22covered. Solar12cached
  retrieved18:30:03 stopped19Dec, no Wk+1currentvalues, so Renewables blocked.
  Previous generic reference-incomplete label was wrongly blaming reference.
-4small sequential live checks19:17:38 (dtgs+UKmean per fuel) confirm BOTH supplier
  Wind/Solar12 NOW cover16–29Dec including fullWk+1. Rootcause: cached_country_runs
  reused any existing country payload forever even if run was still publishing.
- Added stale_partial_run: partially populated issues younger24h revalidate
  after120s on explicitRefresh. Probe native /dtgs once per model/issue before
  re-fetching missing country dates; genuinely short horizons stay reused.
  Fresh updates retain same-issue old values on gaps/errors; original retrieval
  recorded aspreviousRetrievalAt. No artificial splice between forecast issues.
- Summary unavailable text now distinguishes CURRENT source coverage vs reference;
  Renewables lists missingWind/Solar dates. Reference selection already implements
  12vs same-day6then0 when those are selected; dedicated test verifies actual
  refs and that missing current12 is NOT filled from0.
-37focused selection/cache/reference tests passed. Full323-test regression now
  passed321/2skipped, no failures.
- Post-fix explicit shared Refresh WAS started ONCE after prior bulk completed,
  to revalidate partial12z means and upgrade member coverage to new native days.
  Browser last observed Collecting=true at about19:25; oldsuccess captions may
  still be visible below the spinner. Do NOT click again or claim newWk+1Solar
  is displayed before completion. CurrentpreviewEC15Dec12+6+0 selected alongside
  Mon14Dec6/0 historicalrefs; Advanced selections unchanged. On completion,
  verifySolar12full21–27,Wk+1summary andRenewables matching12vs6/0, exactretrievals.

## Selected mean-line recency + bulk pull completion — latest15Dec

- User selected EC0z/6z/12z and requested12zthicksolid,6zthickdot,0zthindot;
  then explicitly extended rule to18zlatest. Implemented run_lines.selected_order
  + chart_style.ranked_mean_style perMODEL/COUNTRY from actual selected available
  arrays: latestsolid3.8, immediatelypreviousdot3.8, olderdot2/loweropacity.
  Styles no longer hardcode current-day00/06 as latest. Works acrossdates; newer
  other-model issue cannot change EC ordering. Wind/Solar/Renewables and Temp
  share it, Overview copies exact cards. Native values/gaps untouched. Existing
  shortlatest6z/selected0z own-source solidtail kept only for thatspecialcase;
  12/18anchors use the new recency rule without reviving an old solid0z line.
-20focused runline/style/temp-UI tests passed, including12→18rollforward,
  olderdate latest, separateGFS ordering and matchingSource issue/value arrays.
- Live bulk pull has COMPLETED: browser noCollecting flag, all3success captions,
  latestretrieval15Dec19:02:28UTC,no errors/warnings displayed. Advancedmatrix
  shows15listed+15cached for EACH of EC/GFS/EC AIFS/MDai-FCN ENS (60cached pairs).
  Qualityflags: EC0unverified;GFS9;ECAIFS1;MDai3. Raw payload present does NOT
  imply independently verified ensemble population; unverified bands stayhidden.
- Full313-test run during bulk work had310passed/2skipped/1stale TempUI member-
  colour expectation after restoringall-selected Members. Fixed expectedcolour
  by actual overlayrecency and targetedrerun passed. Latest20tests also passed
  after line-width update. No extra MetDesk refresh for style changes.

## All listed runs/members + one Members toggle — latest15Dec

- Latest user OVERRIDES Recent/All split: restored one Members switch using
  member_curves; every Advanced-selected run's full audited member population
  is displayed. Old split preferences migrate by OR once, then old key removed.
  Bands/P50 remain independent; latest member run per model blue, older orange.
- User also asked members lighter: numeric-member opacity.25 instead of.35,
  widths/control styles/bands/medians unchanged.
- Refresh now independent of display selections. It fetches all available
  listed issues in existing4-day matrix for all8meanmodels, plus4ensembles:
  EC ENS/GFS ENS/EC AIFS ENS/MDai-FCN ENS; deterministic rows have no members.
  Temperature remains existing EC ENS feed, now upgrading all available issues
  to members regardless of Advanced selection. Does NOT silently add EC46 or
  all15provider-discovery models; EC46 placement remains unchosen/pending.
- New backend.ENSEMBLE_KEYS mapping preserves EC/GFS old keys; adds independent
  ecAifsEnsembleMembers/mdaiEnsembleMembers. Validation, solar regionalization,
  cache allowlist, catalogs, member transport/audit/rendering, Renewables pairing
  and Risk model choices use this mapping. Never alias AI members to GFS.
- Batch each generation model's issue requests, newest first; reuse same-report
  RAM populations; retry incomplete country/date coverage, not just missing
  dicts. Native member horizon uses raw country means, not EC-masked region
  curves. Temperature reuses complete exact-issue member records when possible.
- Weather pipelines now sequential Wind→Solar→Temperature; HTTP remainsserial,
  cached, quota-aware. can_request stops new member batches at local3k or account
  quota pause, retaining partial successes. Same-date refresh no longer resets
  display selections; initial/new-date defaults still work.
-40bulk/matrix/loading/cache offline tests passed. Full regression running.
- Live app verified one Members toggle, no exceptions, then explicitly clicked
  Refresh from MetDesk ONCE to fulfil user pull request. Real collection is
  in progress in Streamlit; do not click again/run another bulk collector.
  Do not claim all loaded before observing completion and remaining warnings.

## Recent vs All Selected Members + two default0z picks — latest15Dec

- Renamed shared Members toggle to Recent Members (existing member_curves key),
  added All Selected Members (all_member_curves key). Recent renders only newest
  selected member run per model; All renders every Advanced selected population.
  Both on = All without duplication; both off no member/control traces. Bands
  and P50 independently render selected distributions unchanged. Applies Wind,
  Solar, Renewables, Temperature; Overview copies those figures. Risk analytics
  still use full audited populations, independent of display toggles.
- member_matrix defaults version2: exact current EC ENS0z AND previous working-
  day EC ENS0z selected when permitted/forecast-enabled. Fri on Sat/Sun/Mon.
  Recent ON, All OFF. No substitution for missing runs, no implicit downloads.
  Migration once/default date-refresh resets; ordinary reruns honour manual
  selections/toggles. Checking additional Advanced cells does not force display.
-2member-display tests passed across all4weather+Overview in recent/all/both/off
  states with bands/P50 unchanged/no fetches;14matrix tests passed including
  Friday defaults and migration/preservation. One-time defaults migration also
  preserves existing band/P50 preferences; fresh/date/explicit-refresh defaults
  retain the established band-on/P50-off behaviour.
- Browser verified checkedAdvancedEC15Dec0z+14Dec0z, RecentON, AllOFF. No extra
  retrieval. Full307-test regression passed305/2skipped. Latest defaults-
  migration band/P50 preservation additionally covered by14matrix tests passed.

## Wk+2 covered-date distribution — latest15Dec

- User explicitly relaxed full-tenor requirement for Wk+2 DISTRIBUTION. New
  ensemble_risk.distribution_products creates a histogram/detail-only Wk+2
  covered window. Keeps every audited numbered member; chooses longest
  contiguous native-date block, preferring current/reference shared dates.
  If only one run has covered dates, show it alone over that same window, never
  compare different dates or fill missing data. No valid date => unavailable.
- Wk+2 chart/title/cards explicitly labelled covered with actual dates/count
  and full-contract dates alongside it. Detail member CSV has actual dates and
  partial flag. Other distribution tenors unchanged. Full-contract probability
  heatmaps and stats still use ORIGINAL full Wk+2 product and may remain blank;
  no partial odds passed off as full-tenor risk. Distribution arrays pure/no IO.
-31focused risk tests passed (full-vs-covered stats, common-date matching,
  no-reference case, no other tenor relaxation, no disconnected-window joining,
  no missing-member denominator change, UI Wk+2 hist now populated/labelled).

## Risk tab: all tenor distributions, two thresholds, both heatmaps — 15Dec

- Latest request implemented in ensemble_risk_view: each selected scope shows
  five stacked histograms in fixed Bal-Wk/WE/Wk+1/WE+1/Wk+2 order, each overlaying
  current blue/reference orange with independent percentage normalization.
  Missing whole-tenor populations retain a chart with an unavailable annotation.
- Separate Left/Right threshold inputs per metric. Left retains original key
  risk_threshold_<metric>; new right risk_threshold_right_<metric>. Side-indexed
  calculations, not a scope-keyed dict, preserve independence even when both
  selectors choose the SAME scope. Right input only affects right calculations,
  threshold guide lines/cards/export metadata; member values are unchanged.
- Both current absolute (%) and current−reference (pp) heatmaps now always
  appear, in that order. Risk period Daily/Tenors applies to BOTH heatmaps and
  stats. Removed obsolete Probability display selector. Missing comparisons
  stay blank with current probabilities still visible above.
- Detail tenor selector now controls only cards/individual member table; all
  histograms show regardless. Source audit stores both scopes/thresholds.
-27focused risk tests passed including all5orderedcharts,bothheatmaps,
  right-only updates and duplicate-scope math. Browser verified2inputs,
  10orderedhistograms,2current+2deltapanels,noexceptions. No retrieval.
  Full299-test regression:296passed/2skipped plus1outdated whole-trace equality
  assertion in test_member_tail (previous member run now intentionally orange
  when a newer member run is selected). Updated to compare all data/hover/
  coverage/geometry unchanged while explicitly asserting blue→orange fills;
  all7member-tail tests passed on rerun. No outstanding test failures.

## EC46 discovery only — 15Dec (not integrated)

- User asked whether EC46 can also be pulled. Verified PowerGen /models exposes
  ec46 and actual15Dec00z UK Wind/Solar forecast means can be retrieved through
 29Jan2027. PowerGen46native daily labels15Dec..29Jan; Solar had45actualmeans
 16Dec..29Jan, do NOT fill first day. CWG spec2.3.0 explicitly supports ec46;
  actualUKtt15Dec00z has181six-hour native labels16Dec00..30Jan00, complete
  daily coverage16Dec..29Jan. All requests small/sequential/no credentials
  printed/no bulk members collected. No app/cache/schedule integration made.
- Asked user whether separate full-horizon EC46 tab or first14day overlay;
  user pivoted to Risk-tab UI above instead of choosing. Remains pending.

## BMRS load time beside button — 15Dec evening

- Overview now displays Last loaded (full date/time to seconds, UTC) next to
  Load/Update BMRS, using the existing latest successful BMRS retrieval time.
  Not loaded placeholder before initial success. Failures do not re-date the
  cached series; separate publication/retrieval times remain in chart hover.
  Label and button both stay hidden when first selected scope is not UK.
-7 Overview tests passed, including UTC conversion/empty state and shared-
  selector hide/show behaviour. No new retrieval triggered by adding label.

## Slightly darker member lines — 15Dec evening

- Shared numeric member colours darkened one shade: latest blue#60a5fa,
  previous orange#fb923c across Wind/Solar/Renewables/Temperature and copied
  Overview cards. Opacity.35, widths, control styles, bands and P50 unchanged.
 7shared-style/integration tests passed; app rerun without retrieval.

## Latest selected-member distribution colours — 15Dec

- User explicitly clarified MOST RECENT SELECTED MEMBER RUN stays BLUE;
  previous selected member runs ORANGE across Wind/Temperature/Renewables
  (Solar included by same shared renderer; Overview inherits exact figures).
  Earlier same-day cycles count as previous. Anchor is per-model Advanced
  member-run selection, NOT the newest selected mean forecast. Merely checking
  a newer mean must not recolour the existing selected member distribution.
- chart_style.py now supports historical member/band/median styles, preserving
  widths/opacity/dash; history_charts determines latest selected overlay among
  configs; temperature_view among overlays. Current ensemble overlays blue for
  EC/GFS (mean GFS colour stays purple); historical orange; current control grey,
  old control orange. No forecast values/coverage/norms/deltas changed, no fetch.
- Shared controls explain both Advanced member runs must be selected to compare
  distributions. Only existing cached data are rendered; no automatic picks.
- Full296-test run passed294/2skipped during initial style work. After latest
  member-selection anchor clarification and blue GFS overlay update,36 focused
  style/GFS/history/run-line/audit tests passed34/2skipped, including an AppTest
  confirming single older Advanced pick stays BLUE even with newer mean selected,
  and that Temperature/Overview figures remain identical.

## Ensemble Risk & Probability — 15Dec

- Latest user correction: probability heatmap now DEFAULTS to change in event
  probability (current−reference, percentage points) for BOTH daily and tenors.
  Probability display selector offers delta/default, current absolute% and
  reference absolute%. Four events include separately computed above-normal
  changes (not assumed negative below-normal because equality can change).
  Symmetric−100..+100pp, zero neutral, blue decreases/orange increases, signed
  values and exact issue/date hover. No comparable reference/population =>
  blanks and explanation, never fallback to current values or fake0pp.
  New deltaAboveNormal column exported.25focused risk tests passed, including
  defaultUI/known ±50pp/fixedscale/missingreference/populationmismatch/absviews.

- Latest correction after user noted only current-run charts: fan now explicitly
  overlays blue solid current vs orange dashed reference members/P50 and two
  independent P10–P90 bands, with exact issue/member hover and toggle for thin
  member lines. Both run distributions overlaid with common histogram bins and
  separate percentage normalization. Missing reference population is not drawn;
  incomplete native reference dates remain gaps rather than a 0z fill.
  Per-period stats/CSV now include reference n/P10/P50/P90/spread; expandable
  individual member-period value table/CSV shows each run's supplier labels,
  not assumed paired trajectories or member-by-member deltas. Current/reference
  values may be inspected independently even if probability deltas are masked.
  Latest22 focused risk tests passed. Full289 run had286passed/2skipped and one
  stale toggle-order expectation: new risk-tab toggle precedes sidebar widgets
  in AppTest's flattened tree. Scoped assertion to app.sidebar.toggle; targeted
  rerun passed. Combined regression coverage287passed/2skipped, no open failures.

- User approved new sixth tab after Overview. ensemble_risk.py is pure cached-
  member math; ensemble_risk_view.py renders two shared-selector country/region
  columns. No forecast downloads, credential loading, disk snapshots, SQL,
  Slack sends or schedule changes. Existing tabs retain order/index.
- Metric Wind/Solar/Renewables/Temperature; EC ENS/GFS ENS generation, EC-only
  temperatures. Current/reference options are selected forecast-matrix issues;
  default latest selected + newest earlier selected, never silently fall back
  to another issue just because its members happen to be cached. Missing exact
  members show guidance to Advanced + existing explicit shared Refresh.
- Editable per-metric GW/°C threshold, Daily/whole Tenors, distribution-period
  selector. P50/range/share cards, daily P10–P90 fan/P50/normal/threshold, four-
  event heatmap, stats/coverage/probability-change table, empirical histogram,
  per-scope CSV with exact issues/retrievals/threshold and methods/source audit.
- All audited cached numbered IDs required complete over every period date;
  no control/mean, no dropped incomplete members, no zero fill, no forecast
  stitching/partial-tenor fallback. Member-period means FIRST, NumPy linear
  percentiles SECOND. Equal-day means explicitly not hourly delivery products.
- P(<threshold),P(>threshold), equality separate, strict norm events. Delta pp
  only for identical dates+member-ID sets+metric/model and earlier issue; norm
  deltas also need identical normal values. Marginal share changes are NOT
  paired member trajectories across cycles. All probabilities uncalibrated.
- Same NWE baskets as existing tabs. Renewables' expected numbered population
  comes from intersecting BOTH component audits, not only surviving sum rows;
  prevents missing paired data silently shrinking its denominator. Component
  audit details preserved. Weather/normal metadata caveats visible.
- Full285-test suite passed (283passed/2skipped). Latest18 focused risk tests
  also passed after paired-population, UI cards and source-audit additions.
  Browser shows live cached Wind EC15Dec0z50-member UK/NWE distributions; no
  reference members for selected14Dec6z, so changes appropriately unavailable.
  Browser Tenors mode verified with complete50-member Bal-Wk/WE/Wk+1/WE+1 and
  genuinely missing Wk+2 kept blank; heatmap text explicitly blank for missing
  cells (no stray percent sign). Existing shared country/run/display preserved.

## Latest app/Slack alignment — 15Dec afternoon

- Overview REPLACES Cockpit (old implementation/tests deleted by request).
  Six copied country cards: Temperature/Wind/Solar, two columns selected by
  shared Country view(left) and Region / country view(right). Summaries stack
  Temperature above Renewables and follow those same scopes. No fixed UK/NWE
  comparison tagline. Duplicate scopes supported without duplicate IDs/keys.
- BMRS latest native daily D+2..D+14 OCNMFD surplus / OCNMFD2 margin in GW from
  public Elexon API, separately explicit-loaded/updated in RAM, independent
  sequential requests and failure retention; timestamps retained per line.
  Chart AND controls hidden unless first selector is GB_met_emb. Informational
  coverage text is caption/hover, NOT a warning triangle.
- All active app summaries now match latest concise Slack presentation: bold
  title/current cycle/tenor names/movements, plain dates and divergence heading,
  four named tenors, one decimal GW/°C, signed °C, no retrieval footer or repeated
  coverage sentence, short not-a-6z-update note. Mixed-run tails still labelled.
  Calculations and selections unchanged. Per-row source signatures gate any
  left/right divergence; missing/differently sourced is never agreement.
- Future scheduled alerts are CHANNEL ONLY #uk_traders C06NU7W0DKJ at07:30/13:00
  London: active aut_279dac4c90012TDmjHi5Lg8a38 / aut_279dac4d5001KFcY8uB1fSoDE4.
  All prior DM jobs paused. Each prepare/mark script now supports --channel,
  independent per-metric target markers. Skill/references have newest overrides.
  Manual formatted DM previews were explicitly requested separately, latest
  Wind1797341447.671979 / Temperature1797341452.146279. No new sends implied.
- Overview6 tests and BMRS6 tests passed before summary alignment; new concise
  summary4 tests pass. Full267-test run:262passed/2skipped/3outdated expectations
  (Solar title order, short temperature dates, BMRS separate native horizon).
  Updated only those expectations; targeted rerun of all3 passed. Combined
  coverage265passed/2skipped, no outstanding failures. Focused35 also passed.


## Active Weather Tightness Cockpit build +13:00 schedule — 15Dec midday

- User requested Weather Tightness Cockpit. New tightness.py pure cached-data
  core and tightness_view.py overview appended as Cockpit after original4tabs.
  Existing order/index preserved. Combinedrenewables nowderivedONCE perrender,
  reused byRenewables+Cockpit; no extraAPI.
- EC-only weather-driver overview with sharedselectedrun/country/ensemble issue.
  Separate supply/heating proxy changes, supplier normdepartures, daily anomaly
  traces peractualissue, tenor driver table, regional divergence checks, risk
  quantiles and member-share-below-norm table, sourceaudit andCSV.
- No weighted index/price/loadforecast. Heating onlyOct–Mar. Cross-metric and
  cross-region alignment requires exact date+current/referenceissue signatures;
  otherwise partial/separate windows. Norms never replaced byforecastmean;
  uncertainty allrequestedmemberscomplete at single explicitlyselectedissue,
  control excluded/no unselected fallback. NWE regionalmethods staydistinct.
-9Cockpit tests passed (including missingIreland not blankingNWE). Full260run
  258passed2skipped. Existingall-tabs expectations updated5tabs; existing
  country-grid tests still4grids. Missinginputs/ECselection showinfo, noautofetch.
- User changed06z initialcheck12:45→13:00Europe/London with15minretries to17UTC.
  Oldaut_278baf8f0001AIPpJXLL4bRM7T paused, replacementACTIVE
  aut_279a89022001VhH3gHWZTU8mYI at0 13 * * *. Morning07:30jobunchangedactive.
  Skill/reference newestsections updated; no immediate alerts sent for timechange.
- Prior UI tasks carriedforward: thickfilled summaryarrows greenhigher/redlower,
  level labels addedallmetrics. Adaptive compact level font fits long values;
  latest components Windv20Solarv13Renewablesv11Tempv15. BrowserlevelQA done:
  Solar45, Renewables45, Temp40 currentlabels allblack/transparent/outside and
  no horizontal/tick collisions. ExpandedTemp8current+reference labels verified
  withdailyfraction0.6. SharedLevels restored to originaloff.
- Browser Cockpit ready:5tabs,2scope summaries,4selected-run anomaly charts,
  3tables plusCSV, no exceptions. CachedUKBalWk supply17.3GW/-1.7GW vsnorm+2.9GW;
  temperature8.0°C/+0.1°C vsnorm+3.0°C; opposingrevisiondrivers. NWE56.6GW/-4.3,
  temp7.6°C/+0.1.9directlycomparable regionalchecks,1unavailable—notagreement.
  Cockpit calculations/cache render made NO new MetDesk queries.

## Unified summary colours / thick arrows / tenor LEVEL labels — 15Dec midday

- User requested app summaries consistent across Wind/Solar/Renewables/Temp:
  red lower, green higher, much thicker arrow icons. Added shared summary_copy
  direction_marker/direction_color/movement_html. Filled SVG arrows20x22 with
  10/24 shaft, green#16a34a up/red#dc2626 down; neutralgrey horizontal. Same
  colour on bold delta movement phrase. Copy plain text keepsUnicode arrows.
- Solar no longerorange/blue in summaries, Temp no longerred-warm/blue-cool in
  summaries. Charts/tables untouched; existing table-specific colours retained.
  Legacyhistory_charts.summary_marker unchanged because tables still use circles.
  All4summarycontainer backgrounds nowmatch. Slacktemplates unaffected here.
- User also requested LEVEL labels inTemp/Solar/Renewables likeWind. Shared JS
  tenorLevelLabels adds black/transparent/outside one-decimal annotations on y3,
  compactcurrentonly, expandedcurrent+reference, same data-coordinate placement
  and actual SVG text clearance correction as deltas. Native bar text suppressed
  to avoid duplicates. Values/uncertainty calculations unchanged.
- Components Windv19 Solarv12 Renewablesv10 Temperaturev14. Expanded line60%
  rule remains, compactlegends hidden. Full251 tests249 passed2 skipped.
- Browser checked all8summary panels: correctup/down SVG fills and arrows,
  matching sign colours across allmetrics,10cards each, no exceptions. Levels
  enabled temporarily (originaloff) for rendered-label validation; restoreoff.
- Temp current4labels and expandedcurrent+reference8labels verified; daily60%
  preserved. Solar45/45level labels black/transparent/outside with0tick/label
  collisions. Renewables current validation pending.

## Expanded daily chart always60% — latest15Dec request

- User requested expanded/zoomed country daily chart always60%of chart area when
  tenor revisions and/or levels enabled, especially both. New shared frontend
  panelDomains(expanded,revisions,levels): expanded daily[.4,1] in all3enabled
  modes; both-tenor revision[.20,.32],levels[0,.12] with gaps. Single tenor[0,.30].
  Both off daily[0,1]. Existing compact domains unchanged.
- All countries/metrics share helper; versions Windv18 Solarv11 Renewablesv9
  Temperaturev13.6layout+1renderer focused tests passed. Browser verified all4
  components'3enabled combinations have dailyfraction0.6, bothoff1.0; actual
  expanded Temp with bothon confirmed domainsdaily[.4,1],revision[.2,.32],
  levels[0,.12], legendtrue. Closed and restored Levels tooff (originalstate).
  Compact modes unchanged, no app exceptions or API Refresh.

## 15Dec alert-format approval and one-off channel posts

- User requested this morning's Wind/Temperature alerts in a Slack channel only,
  NOT future destination change. Initial#uk-trading-chats/C086N168LLX send failed
  channel_not_found (no message).#uk-traders hyphen lookup empty; exact supplied
  ID C06NU7W0DKJ verified as PRIVATE#uk_traders (underscore), accountismember.
- Both morning alerts then posted separately there, with add_app_to_channelfalse
  and no permissions changes: Wind1797330538.760209, Temp1797330580.807109.
  Independent channel_delivery_C06NU7W0DKJ.json records one-off state. Scheduled
  destinations remain private DMD0CMGMC1H0D. Do not change based on channel test.
- User requested Temperature Wind-style arrows and bold tenors/deltas; updated
  format preview then explicitly sent byDM at1797332455.871549, same08:04:24Z
  source data, no forecast refresh. This is a format-preview DM, not a new cycle.
- Then requested both titles bold. Updated future preparation templates to
  `*Wind update*` and`*Temperature update*`; Temperature retains up-green/down-red
  custom arrows and bold tenor/dates + signed delta/warmer-cooler phrase.
- All8 Temperature +6 Wind offline alert tests passed. No extra Slack messages
  sent for title-only change; existing delivered markers/messages not rewritten.

## Latest sizing follow-up — 15Dec morning

- User asked to shorten charts after prior enlargement. Current shared compact
  height32%viewport bounded250–350px, delta panel28%vs prior32%; names stay in
  their current top-left positions. Header42px stillreserved, expandedunchanged.
- All delta labels transparent/black/outside with actual rendered-text clearance
  correction. Compact legends suppressed even after zoom/resize; expandedonly.
- Latest components Windv17 Solarv10 Renewablesv8 Tempv12, compactsizekeyv12.
- Full245-run suite243 passed2 skipped before final sizing tweak; latest5layout,
  1renderer and8temperature-workflow targeted tests allpassed. Browser final
  sizing verified: Wind50/Solar45/Renewables45/Temperature40 labels all black/
  transparent, >=5.47px outside bars,0tenor collisions,0title overlaps and0compact
  legends. Wind compact zoomkeepslegendfalse; Temperature expandedlegendtrue,
  then closed. No chart API refresh or source data changes.

## 15Dec morning: separate Slack temperatures + delta layout refinements

- User expanded scheduled workflow to TWO SEPARATE Wind/Temperature DMs at each
  existing07:30/12:45Europe/London cycle. New scripts/prepare_temperature_alert.py
  under metdesk-weather skill; independent temperature_delivery.json/temperature
  data/alert/hash sidecars, preserving Wind delivery.json.8 offline workflow tests
  in reports/test_temperature_alert.py passed, including idempotence/06z coverage.
- Scheduler has no edit-prompt action, so oldwind-onlyIDs aut_265601ede... and
  aut_265601ee... paused; replacements active at identicaltimes:
  00z aut_278baf8e50012ZWS7BC1jlA6KX,06z aut_278baf8f0001AIPpJXLL4bRM7T.
  Former PDF/retired08:00 remain paused. New skill/ref top sections override older
  wind-only scope; do not combine messages or globally stop on Wind delivered.
-15Dec00z Wind delivered Slack1797320055.178259. Temperature then delivered in
  separate same private DM at1797322043.809269, hash-marked. Wind NOT resent.
- Latest GUI requests: avoid delta numbers interfering with tenor ticks, keep
  labels OUTSIDE each bar with visible gap, make all label backgrounds transparent,
  taller cards; country names must stay at current positions (left8/top6 unchanged).
- Shared frontend now pixel-reserves delta scale for positive/negative labels,
  uses32% plot-height revision panel, yshift+/-6px, recalculates padding on resize.
  Cards35%viewport bounded270–380px; top margin42px reserves title space. Country
  text wraps within original top-left region, avoiding expand button. All metrics'
  labels#000000/transparent. Components now Windv16 Solarv9 Renewablesv7 Tempv11.
- App regression245 run243 passed2 skipped. Browser was disconnected/stale after
  overnight (oldbundles,noRerun banner); reloaded browser page without server
  restart or API Refresh. Existing15Dec caches restored, currentnewbundle ready.
  Wind DOM check50labels all outside bar ends,0tenor collisions, card270px.
- Hidden-tab annotation boxes can have zero cached height, making negative text
  straddle its anchor despite yanchorTop. Final renderer remeasures actual SVG
  text bounds and corrects yshift; visible-frame ResizeObserver redraws labels.
  Latest Wind check50labels: min7.3px outside,0tenor overlaps,0visible compact
  legends. Legend handler nownever turns on legends for compact zoom/resize;
  collapsed-only CSS rule is a second safeguard. More per-tab checks pending.

## User-requested source freeze for tomorrow — 14 December evening

- User asked to save this exact app for use tomorrow. Current app checkpoint
  refreshed to14Dec (older9Dec information explicitly archived, not authoritative).
- Creating a NEW versioned source/engine ZIP under reports/app_versions with
  checksum manifest, feature list and latest245-run/243-pass/2-skip validation.
  No credentials, encrypted token files, private forecasts, logs or virtualenv.
- App remains memory-only for forecasts by explicit prior requirement. Existing
  live cache is not cleared or restarted; if server stops, Refresh tomorrow.

## Keep ALL tenor labels, unavailable bars blank — latest14Dec request

- User clarified they want WE+1/Wk+2 etc retained on x-axis even without delta.
  selected_comparison.build now inserts explicitly unavailable placeholder
  products for missing/noncontiguous comparison windows instead of dropping the
  contract. Empty comparison days value toNone, never zero or a partial average.
- Category axes pin bucket bounds to every product slot, including fully empty
  country charts. Short tick labels remain BW/WE/W+1/WE+1/W+2. Daily date-axis
  autorange unaffected. Temperature already retained all products.
-17 selected-comparison tests passed including new empty-tail/empty-country
  tests. Full regression245 run243 passed2 skipped. Browser verifies all4tabs retain5tenors:
  BW/WE/W+1*/WE+1/W+2; last2 delta values remainnull, textblank. Solar/Renewables
  empty Ireland cards still show all5slots without bars. No browser exceptions,
  API refresh or data changes.

## Single freshness timestamp / taller cards / short tenors — latest14Dec request

- User asked for ONE latest retrieval timestamp (Solar16:30:01UTC in current
  cache), not per-feed times. comparison_app.latest_retrieval compares timestamp
  instants across selected Wind/Solar +Temp; sidebar now shows a single boldvalue.
- All cards taller: compactRowHeight31%viewport bounded240–340px vs27%/206–300.
  Compact remembered size keyv10 invalidates old sizes. Expandedheight unchanged.
- User then CORRECTED axis preference: retain auto-expanding DATE ranges, only
  shorten tenor labels consistently like Wind/Solar. Do NOT pin/synchronise date
  ranges. Shared charts.daily_axis uses autorangeTrue and consistent date ticks.
- Frontend compactTenorTick shared by revision/level axes removes temperature
  '(WkNN)/(WENN)' and earlier0z suffix only in compact ticks: BW*,WE,W+1*,WE+1,
  W+2. Expanded/source labels retain full information. Data/coverage unchanged.
- Versions bumped to load new sizing/formatter: Windv11 Solarv4 Renewablesv2
  Temperaturev6. Five latest-layout tests added; all-view tick consistency
  assertions added. Full regression243 run241 passed2 skipped. Browser verifies all40 cards use
  240px at current viewport, autorangeTrue, shortened matching tenor names and
  black labels. Sidebar shows ONLY16:30:01UTC latest retrieval; no API refresh.

## Renewables monitor + latest sidebar changes — 14 December evening

- User requested the first dashboard idea, Renewables Supply & Revision Monitor,
  in the same format as Wind/Solar. Added tab afterSolar/beforeTemperatures and
  reused `wind_view(metric='renewables')` with independent component/widget keys.
- `renewables.py` is pure cached-data derivation: exact model/source archive,
  country and date matches only; missing fuel/date remainsNone, zeros stayvalid.
  NWE uses FR/DE/NL/BE/DK for BOTH components, NEVER Wind's standalone six-country
  NWE plus Solar's five-country NWE. All country source arrays/timestamps untouched.
- Combined mean country arrays and same-ID members are strictly summed. Audit
  both source populations first, intersect accepted IDs, combine matching IDs,
  sum regional IDs, then compute bands/P50. No sum-of-percentile shortcut.
- `renewables_view.py` adds Wind/Solar contribution charts and tables/CSV by
  tenor and delivery day; exact combined-plan sources/dates reused for each fuel,
  and totals reconciled. Charts identify Windblue/Solarorange/combinedblack.
  Summary rows include fuel contributions; main country charts use common model
  colours/style, latest6z emphasis, black delta labels, weekend shading.
- Source normals summed country-first, labelled derived, not official combined
  normal. Total CSV includes five-country NWE definition and both retrieval times.
- Shared controls Members toggle moved below Percentile bands, aboveP50. User
  requested removing the beyond6z paragraph and moving Loaded metadata left:
  chart Loaded/latest-issue line removed, bold Last retrieved·UTC sidebar now
  shows Wind/Solar/Temperatures original source times. No added stale prose.
- Full238 tests236 passed2 skipped. Latest9 focused Renewables tests passed after
  norm/source export refinements. Browser shows4tabs,10Renewables cards, no errors,
  requested removed paragraph absent, bold sidebar source timestamps16:29:07/
  16:30:01/16:29:38UTC. Checked60UK/NWE combined daily means across3issues against
  Wind+Solar same-basket values; maxerror1.42e-14GW. No new MetDesk API calls.
- Browser checked28 daily/tenor fuel attribution points against combined change,
  maxerror1.33e-14GW; all27 available Renewables delta labels black. Derived norm
  labelled Wind+Solar, source timestamps unchanged. All UI adjustments verified
  by focused AppTest: shared toggle order, removed paragraph, sidebar retrievals.

## Sidebar prose removal — 14 December follow-up

- User requested removing the local API usage counter, API efficiency expander
  and its cache/endpoint explanation, unavailable-run disclaimer and daily mean
  line-style explanation from the UI. Removed only those captions; shared-control
  scope/EC ENS note remains. Request cache, local budget, endpoint routing and
  chart styling continue unchanged. No API refresh or restart.

## Wind delta-label backgrounds — 14 December follow-up

- User requested clearing the white background behind Wind delta values only.
  Shared frontend now uses transparent annotation backgrounds for metric=wind,
  retaining black text; Solar/Temperature backgrounds unchanged. Wind gridv10
  forces updated frontend load. Targeted renderer regression test passed.
- No data refresh, API calls or forecast changes.

## Temperature styling parity — 14 December follow-up

- User correctly observed paler temperature members and thinner run means.
  Temp member colour#93c5fd matched Wind, but opacity.2 vs.35 and width1 vs.8;
  control colour/opacity/width also differed; means3/1.5 vs3.8/2 (0z thin too).
- Added `chart_style.py` shared by history_charts and temperature_view for means,
  members, controls, percentile edges/fills and P50. Wind/Solar keep original
  styling; Temperature now matches exactly, including range-specific band opacity
  and seasonal norm2.5px. Latest0z and6z both thick, historical opacity uses same
  selection-order rule. Actual source arrays/values/units/line-part masks unchanged.
- Added3 shared-style tests and temperature chart assertions against actual
  shared member/control/mean styles. Full regression229 run227 passed2 skipped. Browser confirms
  identical Wind/Solar/Temp mean widths/opacity, member/control colour/width/
  opacity, and all3 band fills/edges. Labels remain#000000 and latest6z solid.
  No app exceptions or new data Refresh; only cached-data rerender.

## Latest6z solid / overlapped0z dotted — 14 December follow-up

- User requested latest6z solid, same-day0z dotted only where6z covers and solid
  beyond that horizon. Implemented shared `run_lines.mean_segments` used by
  history_charts (Wind/Solar) and temperature_view daily means.
- Selection/model/country-specific masks, no API or underlying forecast changes.
  Dotted/solid0z segments share existing adjacent0z endpoints only; six values
  remain entirely separate. Older days unaffected, newer selected12z/18z keep
  their existing cycle styles. Deselect6z restores whole0z solid.
- One legend entry per exact mean issue; segment meta carries issue/meanLinePart,
  and original source issue/retrieval hover is preserved. Bar labels stay black.
-8 focused run-line tests passed; full regression226 run224 passed2 skipped. Browser verified
  Wind/Solar latest14Dec06z solid15–19Dec;0z dotted15–19 and solid own tail. Temp
  latest06z solid16–19Dec,0z dotted16–19 with solid15Dec/longer tail. Each0z has
  one legend entry. All checked delta annotations remain black; no exceptions,
  API Refresh or server restart.

## Explicit black delta labels for ALL metrics — 14 December follow-up

- User reported Wind missing labels and Temperature coloured labels. Fixed the
  shared frontend: removed solar/temperature-only guard from tenorDeltaLabels;
  now Wind also uses explicit data-coordinate annotations rather than relying
  on Plotly outside bar text. Annotation, bar text and outside text colours are
  all forced to#000000; one-decimal text and full-precision values retained.
- Bumped ALL chart components to force updated frontend reload: Wind gridv9,
  Solar gridv3, Temperature gridv5. No server restart, forecast refresh or API call.
- Added test guarding one all-metric black renderer. All7 focused shared-control
  tests passed. Browser confirms labels match every available delta:30 Wind,
  27 Solar,30 Temperature. All87 real SVG labels fillrgb(0,0,0); no exceptions.

## Active latest user changes — 14 December, after16:30

- User requested visible Solar/Temperature tenor delta labels, shared Wind
  controls for every tab, Solar NWE excluding Ireland, one-decimal delta display,
  black labels and Wind chart palette (EC ENS blue) for all three metrics.
  Later requested Friday0z fallback beyond6z and temperature weekend shading.
- New `weather_controls.py` renders one cached-only union run/member matrix;
  summary countries, member/band/P50/range settings and tenor panels are shared.
  `comparison_app` generation views and `temperature_view` filter those exact
  selections to their own available runs. Temperature EC-only; no substitution.
  Refresh sends the SAME selected ensemble issue keys to wind/solar/temperature.
- Solar `backend.SOLAR_COUNTRIES` is FR/DE/NL/BE/DK. `solar_region` reconstructs
  old cached six-country means/members/norms on read/save using five-country raw
  inputs, no fetch/re-dating/source overwrite. Wind and temperature unchanged.
- Original blank Solar NWE cause was Ireland: one targeted14Dec00z IE solar
  Base request returned HTTP200/empty. User explicitly authorised excludingIE
  afterwards. Browser now confirms cached Solar NWE14Dec00z and06z levels and
  deltas populated with five-country sum; no full refresh by this agent.
- Frontend explicit tenor-delta-value annotations avoid Plotly dropping outside
  labels in short/hidden-tab charts. Solar gridv2, temperature gridv4; black
  one-decimal labels, model-blue bars. Directional tables/summaries unchanged.
- Selected comparison tail had hardcoded yesterday0z (Sunday on Mondays).
  Fixed to selection.previous_working_day, requiring selected Friday0z and
  same-day0z; no interior-gap bridging. Longer-tenor summary/hover/caption qualify
  earlier0z, not6z. Temperature already had a separate per-product source planner.
- Temp calendar shading previously skipped because xaxis.type was unset;
  explicitly date now enables shared calendar_background with daily-only yref.
- Full216 tests214 passed2 skipped. Latest6 shared-control/regional/weekend tests
  passed after shading addition;15 selected-comparison tests passed after final
  Friday fallback/one-decimal hover changes. Initial fixture/regex mismatches fixed.
- Browser checked one Weather controls section, blue Solar/Temp delta bars,
  black one-decimal annotations, populated Solar NWE, no exceptions. Wind longer
  Wk+1covered21–25Dec +0.68944GW uses14Dec00z vs11Dec00z; Solar NWE same period
  -0.46284GW. Temperature19–20/26–27Dec weekend rectangles confirmed x/y-domain
  only, samefillasWind/Solar. No full refresh initiated by this agent; local
  usage counter stayed423.75 hits/111 reused while rerendering cached views.

## API efficiency implementation — 14 December, after16:14 checks

- User explicitly requested less API use for the same data. Added
  `request_cache.py`: shared RAM resource, canonical query keys, one-way principal
  digest (no credentials), bounded128MiB/2500 entries, single-flight requests and
  global app network concurrency1. Exact cached strings retain supplier times.
- TTLs: issues60s; recent run/dtgs/latest120s; exact issues older24h3days; climate
  1h; location/model discovery24h. Invalid/empty/error payloads are not cached.
- `metdesk_http.install` wraps underlying transport with the shared cache and
  hot-upgrades older wrappers without stacking retries/restarting the server.
  CWG uses the same cache but retains exactly one separate bounded retry layer.
- Recent CWG `fetch_run` uses explicit-issue `/latest` (same native schema), no
  `/dtgs`. Only400/404 may fall back to SAME-issue forecasts. All other failures
  propagate, no hidden old-cycle substitution. PowerGen remains exact Base:
  latest hires-to-daily equivalence has NOT been verified, so no resampling.
- Added3,000 local weighted hits/clock-hour safety cap; latest0.25, other calls1.
  Sidebar labels this as local instrumentation only, excluding earlier traffic
  and other applications/alerts. Supplier429 or a parsed quota message pauses
  network until next hour; cache hits continue. One transient retry with jitter.
- Mocked nine-country/two-element test preserves identical means and times:
  20 cold network calls versus36 without shared dtgs, zero additional warm calls.
  This is a focused test, NOT a measured full live refresh saving percentage.
- Final full suite211 run209 passed2 skipped. All16 focused efficiency tests
  passed, including wrapper upgrades and unchanged cold/warm forecast data.
- Browser rerun (NOT Refresh) showed new local counter at0, all three tab labels,
  live cached Solar grid with10 plots and no app exceptions. No new live API
  requests were made while implementing/testing these changes.
- Wind→Solar→Temperatures→Wind retained the same iframe/Plotly objects; local
  network counter stayed0. Cached app data remained intact without restart.
- Existing scheduled scripts/alerts untouched. No forecast files or deployment.

## MetDesk quota / supplier API guidance — 14 December 2026

- Account-specific allowance confirmed by user: **4,000 weighted hits per clock
  hour**, resetting on the hour (not a rolling window). Supplier PDF's typical
  2,000 figure is NOT this account's allowance. Reset timezone not yet confirmed.
- Supplier strongly recommends `/latest` for current data: pre-generated files,
  **0.25 quota hits per request**. `/forecasts` remains for historical exact runs
  or ranges unavailable through latest. Never relabel latest as an older cycle;
  verify actual returned issue and member/location capabilities before switching.
- Usage screenshot: 23,178 daily hits; daily totals alone do not prove an hourly
  breach. Direct PowerGen wind/solar and CWG tests returned HTTP500; quota versus
  broader supplier failure remains unconfirmed. Stop live diagnostic collections
  until request-volume controls are addressed; no additional API calls were made
  while reviewing the supplier PDF.
- Local review found per-country `/dtgs` duplication and broad all-model history
  loading. Plan: latest for supported current payloads, exact historical reuse,
  shared discovery/timestamps, bounded account-aware concurrency, weighted quota
  accounting with other applications/alerts, safe response-message classification
  and bounded backoff. Preserve RAM-only operation; do not introduce disk forecasts.
- Latest endpoint request/response schema is not specified in the best-practice
  PDF. Endpoint routing and retry/concurrency changes are NOT implemented yet.

### Bounded `/latest` test — 14 December, 16:04 UTC

**Follow-up supersedes availability failure below:** At 16:13:00UTC the user
explicitly requested one test for each feed after the hourly reset. Three
sequential `/latest` requests using the collector's normal User-Agent all
returned HTTP200 with valid counted nonempty data: UK wind578 rows (289 mean),
solar550 (275 mean), temperature42 (21 mean), each pinned to14Dec06z. No retries,
full refresh, cache writes or production routing changes. Nominal latest weight
0.75 total; actual account charging/reset status not independently observable.
Earlier403 used a different User-Agent; cannot attribute recovery solely to reset.
PowerGen hires-to-Base equivalence still unvalidated; only UK/latest checked,
not all countries/historical `/forecasts`/discovery endpoints.

At16:14:18–19UTC user authorised testing discovery/history too: five sequential
requests, no retries, all HTTP200/valid nonempty envelopes. PowerGen and CWG
`/issues` each119 issues, including11Dec00z and latest14Dec06z. Exact historical
11Dec00z `/forecasts` returned15Dec UK wind/solar Base (one mean daily value
each) and CWG tt (four mean native UTC samples). These previously failing
discovery/historical requests now work. No full refresh, app routing changes,
forecast files or cache mutation performed. `/dtgs` and `/locations` not retested.

- Read authenticated documentation YAML from the existing browser docs session:
  `/doc/powergen-v2.yaml` and `/doc/cwg-v2.yaml` (no forecast requests for this).
- PowerGen `/latest`: only hires resolution; NO base/peak/offpeak/model interval
  or forecast time-range filtering. Optional explicit issue, retained 24h only.
  Supports mean/median/members/percentiles. Units MW. Must validate complete-day
  integration and timestamp convention before replacing existing daily Base feed.
- CWG `/latest`: explicit issue required, model eceps supported, optional comma-
  separated locations and ensemble flags; same forecast row schema; no date-range
  filtering, recent issues only. Existing four-sample temperature logic is the
  candidate parser, but no successful live payload was obtained in this test.
- One sequential raw urllib request (no retry wrapper) to PowerGen `/latest`,
  eceps, exact 2026-12-14T06:00:00Z, wind, GB_met_emb/country, mean1/members0/
  percentiles0 returned HTTP403 at 2026-12-14T16:04:30.524613+00:00. Stopped on
  failure; solar/CWG not attempted. Nominal latest weight 0.25 (actual failed-
  request charging unverified). Request used stored Authorization and Accept,
  default urllib user-agent rather than the collector's custom user-agent.
- No returned issue/values verified; 403 cause (permissions/gateway/etc.) and
  relation to earlier HTTP500 remain unconfirmed. No quota message identified
  in the parsed API request.message field; this does not exclude quota issues.
- No app routing/cache changes, full refresh, retries, disk forecast writes,
  restarts or Slack/email messages. Need successful correctly identified payload
  and daily Base equivalence validation before production routing change.

## Solar tab implementation — 14 December 2026

- User requested solar with the same structure/logic, orange sunnier and blue
  less sunny, ordered Wind / Solar / Temperatures. Implemented generation adapter
  `solar.py`; `wind_view(..., metric='solar')` shares chart/tenor logic without
  duplicating the wind pipeline. Legacy payload key `wind` is internal only;
  every solar payload carries `metric=solar` and uses an isolated RAM store.
- Solar API is PowerGen v2 element=solar interval=base; all eight models passed
  direct access checks. Individual EC ENS member labels are supplied; full
  population audit must determine usable members rather than assuming 50/100.
- `view_state.py` namespaces solar widgets; separate component/storage keys keep
  card expansion independent. Shared Refresh now has three independent jobs.
- Solar delta summaries/bars/table use orange positive, blue negative; three
  decimal GW display preserves small winter moves. Solar country/member lines
  use orange EC mean/bands; Wind styling stays unchanged.
- Final full regression: 194 run, 192 passed, 2 skipped. Focused solar tests:
  8 passed, including simultaneous Wind/Solar rendering and separate controls.
- Read-only live full collection audit was launched separately (RAM only), and
  shared Refresh started in the browser to populate the app's own process cache.
- Standalone live audit completed: 14 nonempty UK runs per model, no history
  warnings, nine climate countries and 50 audited perturbed EC latest0z members.
  Browser shared Refresh still running at final check; no browser exceptions,
  but populated live Solar grid/tab-switch identity not yet browser-verified.
- Scheduled Slack remains wind-only; no deployment or forecast files added.

## Temperature tenor gaps / compact table — 14 December

- User observed no temperature tenors after6z became latest selected: the feed
  had incomplete15Dec and only16–19Dec complete, so no whole named tenor fit.
- New shared comparison_products/product_values plan: actual contiguous Bal-Wk
  covered dates, Monday-prefix Wk+1 covered, and separately selected earlier0z
  comparisons beyond short06/18z horizons. No daily/member line stitching.
- Chart/summary/table identify actual dates/current issues/references consistently.
  Missing later weekend remains unavailable. Full arithmetic precision retained.
- Bottom table metadata condensed into one caption; numbers immediately follow
  pinned flag/country columns. CSV retains model/issue metadata.
- Browser earlier cachedUK0z supportedWE+0.8625°C andWk+1covered21–25Dec+0.23°C;
  latest6z actualcovered block is16–19Dec. No new supplier fetch needed for this fix.
- Full regression185 run183 passed2 skipped. Latest28 focused temperature tests
  passed after the leading-incomplete-day refinement, covering6z/0z separation,
  missing interior days and identical covered-date denominators.

## Saved version and smooth switching — 14 December

- Frozen pre-optimisation sourceZIP saved at
  reports/app_versions/metdesk_20261214T124738Z/metdesk_app_source.zip,106 files,
  SHA2566b1255c68a77940738930f772220ee32ed11ed7aa0098238f6b3bb3c22e01d1b.
  Contains app/engine/publiccapacityref, no credentials or privateforecastdata.
- Replaced server-rerunning view selector with client-sideWind/Temperature tabs.
  Wind is now a local rendering function; empty/failingWind does not stopTemp.
- Default latest0z and selected extra member populations load during explicit
  sharedRefresh only. Both views render without automatic member API requests.
- Frontend skips hidden-frame resize and observes width changes on tab visibility,
  preserving charts; Wind componentv8 /Temperaturev3.
- Final regression182 run180 passed2 skipped. BrowserWind→Temperature→Wind kept
  identical iframe andPlotly objects, no exceptions/member loading. Scheduled14Dec06z Slack alert was confirmed
  sent and marked delivered at12:50:40UTC, ts1797252607.290079; no PDF/Drive.

## Legend and temperature table formatting — 14 December

- Wind/history_charts and Temperature individual member/control traces now have
  showlegend=False; still drawn and source-labelled on hover. Bands/P50/norm/means
  remain in expanded legends. No frontend trace-visibility/data changes.
- temperature_table.py adds signed one-decimal formatting, symmetric red-white-blue
  raw°C gradient, missing neutral cells, dated tenor headers and Wind-like row order.
- Bottom Temperature table adds pinned flags/countries, model/current issue; CSV
  excludes flags and rounds revision columns to one decimal. Summary/bar change
  labels also one decimal. Financial/forecast calculations are not rounded.
- Full regression180 run178 passed2 skipped; legend/style/precision tests passed.

## Summary presentation — 14 December

- Shared summary_copy.update_heading creates metric/region/ECENS/current-date and
  actual-reference-date titles in the requested parenthesised format.
- Wind header now receives summary_scope (UK/NWE/country), not generic UK-only title.
- Temperature rich summaries bold tenors/movements, red warmer/blue cooler bullets,
  grey unchanged; no bullet for incomplete current or reference comparisons.
- Rich clipboard preserves bold unavailable tenor headings while keeping their
  numerical availability false. No forecast arithmetic or Slack changes.
- Final regression175 run173 passed2 skipped, including exact title formats,
  bold temperature tenors/movements, red/blue signs and bullet-free unavailable rows.

## Temperature seasonal norm / shorter NWE label — 14 December

- NWEdisplay label nowNWE ex-UK; BE/LUproxy suffix removed at user request.
- CWG/climate tt variantnormal verified200 for14 dates×9 country feeds; weighted
  NWE14 complete dates too. Normal documented30 years; exact years unspecified.
- Temperature.collect optionally attaches temperatureClimate with separate source
  timestamp. One noon-labelled daily norm is not treated as incomplete6-hour data.
- All daily country/NWE charts show solid slate norm; no norm in revision panels.
  Strict weightedNWE normal, missing inputs left blank; noforecast substitutions.
- Final full regression173 run171 passed2 skipped. Scheduled Slack unchanged.

## Latest NWE temperature / joint-refresh fixes — 14 December

- Temperature adds population-weighted **NWE ex-UK · BE/LU proxy**, not an official
  MetDesk index. Includes actualBE_LU supplier feed; country card labelledBelgium &
  Luxembourg. Weights verifiedWorldBank2024 SP.POP.TOTL, dated in temperature_weights.py.
- Strict all-constituent same-member aggregation beforePxx/P50; no missing-data
  renormalisation.10 cards in Wind order; UK/NWE summaries by default. Wind
  six-country basket and Slack workflow are unchanged.
- Removed user-specified AI-temperature/uncertainty caption.
- memory_store.py provides one st.cache_resource RAM store for Wind andTemperature,
  surviving UI module reloads but not server restart. No forecastfiles/S3.
- Wind view now follows common Report date. Shared refresh UI handoff regression
  verifies refresh fromTemperature populatesWind without a second fetch.
- metdesk_http.py installs app-process-only same-request transient retries and
  safeendpoint/status diagnostics; excludesCWG (own retries), auth and rate limits.
- Live combined collector check succeeded14Dec: Wind14 issues,Temperature13 issues,
  each cached. Full regression167 run165 passed2 skipped.

## Matched card sizes and temperature summaries — 14 December

- Shared frontend row height now viewport*.27 bounded206–300px; total height
  rows*cardheight+(rows-1)*5. Independent of content above / differing9vs10 cards.
- Browser QA with synthetic9/10-card grids verified identical154.26px width and
  206px card height; total grids628/839px. Shared expanded size/restoration retained.
- Temperature adds UK/Germany-default two-column copyable summaries with selectable
  countries, exact-run°C levels/warmer-colder changes, full-tenor coverage and dated
  reference counts. Same-country selections work without duplicate component keys.
- Full suite160 run158 passed2 skipped. Summary/units/coverage/layout tests added.
- NWE temperature still awaits user agreement on BE/LU proxy / weighting.

## One shared wind/temperature refresh — 14 December

- One sidebar Report date and Refresh from MetDesk button, visible in both views.
- weather_refresh.collect runs wind and CWG pipelines concurrently, independent
  success/error handling. Successful cache is retained even if the other fails.
- Temperature no longer has a separate date/refresh button; run(report_date)
  receives shared date. Wind cache chooser remains in the collapsed cache section.
- Full suite157 run155 passed2 skipped;4 combined-refresh tests plus previous
  CWG retry/validation checks. No change to scheduled Slack jobs.

## AI wind / separate CWG temperature view — 14 December

- Four AI models added to backend.MODELS/charts.COLORS/history discovery/fetching:
  ecaifs,ecaifsens,mdaifcno,mdaifcne. AI ensemble requests filter mean, never control.
- New temperature.py and temperature_view.py use CWG v2 elementtt, eight currently
  entitled countries; Belgium unavailable. No NWE temperature sum/average invented.
- Temperature daily values require four native six-hourUTC samples. Negative
  values valid. Separate memory cache/run matrix/ensemble run controls, bands,
  Members/P50, tenors/tableCSV and shared expanded country frontend (unit-aware).
- Country frontend wind component bumpedv6. Scheduled Slack alerts untouched.
- Live temperature primary/history collection succeeded for13 exactEC issues,
  eight countries, no request warnings. Full suite150 run148 passed2 skipped.

## Countries-only UI — 11 December

- Removed Comparison tab and its paired charts/source tables. Single Countries
  tab retains summaries, country grid/zoom, model/member controls, panel switches
  and selected-model revision table/download. Memory-only storage unchanged.
- Former two-tab UI tests preserved in tests_legacy/test_app_before_countries_only.py;
  active UI regressions cover the new single-view contract with synthetic data.

## Memory-only app storage — 11 December

- Active backend no longer discovers/reads/writes forecast JSON on disk.
  save_snapshot/load_snapshot/snapshots now use immutable in-memory generations
  identified by non-file Path handles; process-wide cache bounded to30 entries.
- Explicit refresh is transactional and publishes only completed country/history
  data; a failed refresh retains the earlier cache. Member additions stay in RAM.
- Empty startup still offers report date/Refresh; no saved files/S3 required.
  Server restart loses cache. Existing data files retained but ignored.
- UI no longer calls .stat() on forecast handles or caches disk reads via
  st.cache_data. Default selections, charts, expansion and panel switches unchanged.
- Added portable synthetic UI fixture and six no-disk/cache regressions.
- Scheduled Slack alerts and their state/archive have not been modified.

## Latest defaults and larger zoom — 10 December

- Members now on by default alongside bands; P50 stays off. Display preference
  migration v3 enables Members once without changing checked issues or bands;
  subsequent manual switch-off is preserved.
- Tenor revisions defaults on; Tenor levels defaults off but remains available.
- Expanded country chart now98% width/max1280px and82% viewport/max780px,
  retaining100px viewport clearance, centering and compact-size restoration.
  Compact grid sizing and hidden-panel daily-space reclamation are unchanged.
- Country component v5 forces fresh frontend code on reload.
- Full suite:150 tests run,143 passed,7 fixture-dependent skips.
- Laptop Wi-Fi address changed; current phone listener is
  http://10.100.17.253:8502 (same-network access), not192.168.0.60.

## Latest panel-toggle layout refinement — 9 December

- Country toggles in one horizontal non-wrapping row (side by side on phone).
- One panel hidden: daily plot grows38%→69%, remaining tenor panel stays19%.
  Both hidden: daily100%. Grid/box sizes, data/table/selections unchanged.
- Country component now`metdesk_country_grid_v4` to force fresh client layout.

**Current authoritative checkpoint: [APP_CHECKPOINT.md](APP_CHECKPOINT.md),
saved9 December2026.** It consolidates the latest app/UI, phone access,
defaults and validation. Older entries below are chronological history.

## Latest country-panel controls — 9 December

- Two global switches above grid: Tenor revisions and Tenor levels, both on
  initially. Daily always shown; remaining panels reflow when others hidden.
- Controls apply to all country cards, including expanded mode, hiding the
  corresponding data/axes/shapes/labels/legend. Grid size and bottom table
  unchanged; forecast selections/source data not refreshed or modified.

## Latest grid height — 9 December

- Compact matrix20% taller again: scale1.584 vs1.32, cachev7. Data labels,
  zoom dimensions, chart order and table unchanged.

## Latest grid/labels update — 9 December

- Compact matrix another10% taller (scale1.32 vs previous1.2), cachev6.
- Explicit 10px bold data labels on revision and latest/current tenor-level
  bars, light outline for contrast. Pale reference-level labels hidden in
  grid, visible on expansion/hover. Zoom dimensions unchanged.

## Latest larger grid cards — 9 December

- Compact matrix20% taller, making every country card taller; slightly larger
  compact axis/value labels. Expansion size/centering unchanged. Compact-size
  cache bumped tov5 so the new height applies to existing browser sessions.

## Latest larger zoom view — 9 December

- Expanded chart enlarged to94% width/max960px and60% viewport height,
  max480px with small-screen/header clearance. Axis/value fonts/legend larger.
  Auto-centering and unchanged compact-grid restoration retained. Phone view
  uses more of available width. No grid/data changes.

## Latest zoom size adjustment — 9 December

- Expanded view increased to80% width/max760px and44% viewport height,
  clamped300–360px. On-screen centring and exact compact-grid restoration
  retained; fonts/legend slightly enlarged. No data/layout changes to grid.

## Latest expanded-chart fit fix — 9 December

- Main issue included placement: expanded iframe was partly below viewport.
  Expansion now scrolls/centres itself into visible screen after sizing.
- Size68% width/max560px; height32% viewport clamped220–260px. Smaller
  padding/legend retained. Compact grid size cached before expansion and
  restored on close, independent of scrolling. Data/grid order unchanged.
- Country component name versioned `metdesk_country_grid_v3` to refresh old
  clients. Expansion/session state still persists; no forecast refresh added.

## Smaller expansion size — 9 December

- Expanded charts reduced again: centered72% width/max620px, height36% of
  viewport clamped240–300px. Reduced padding/fonts/legend height accordingly.
  Compact cards, table spacing and data remain unchanged.

## Latest sizing/spacing change — 9 December

- Expanded cards centered,92% width/max900px; height48% viewport clamped
  280–380px. Smaller margins/legend; all3 panels retained. Underlying grid
  hidden until Close/Escape, not deleted. Compact card sizing unchanged.
- Bottom revision table now tightly follows charts; long caption moved below
  data and table container gaps reduced. Data/order/flags/gradient unchanged.

## Latest placement correction — 9 December

- Shared side-by-side EC ENS summaries are at the **top of Countries**, above
  the chart matrix. Copy buttons/flags/values unchanged. Not on Comparison.

## Latest summary placement — 9 December

- Both EC ENS summaries moved from Comparison into one shared Countries
  section below the chart matrix, before the revision table. Side by side,
  with flags/scope names and copy buttons. Grid sizes unchanged.
- Same sidebar scope choices (default UK/NWE), numbers, anchors/references,
  rich/plain clipboard formats, coloured dots and wind icon. No data refresh.

## Latest country-card change — 9 December

- Each card now3 panels in the same footprint: Daily → tenor revisions →
  tenor levels. Solid current/pale reference GW levels use the same selected
  product/country plans. No extra source requests or restored tabs.
- Compact panels share bottom tenor labels; expand shows full labels/values
  and legends for all3 panels. Revision data labels remain visible.
- Bottom table order/flags/gradient and chart-grid order remain unchanged.

## Newest request — 9 December

- Bottom table/CSV: NWE → Germany → UK → France → Spain → Netherlands →
  Italy → Denmark → Belgium → Ireland. Chart order remains unchanged.
- Tenors tab removed. Only Comparison and Countries tabs remain; country
  cards and bottom revision table still include their tenor information.
- Table flags/gradient/source dates/selected-model filtering are unchanged.

## Latest revision-table styling — 9 December

- Flag image column next to Country; both pinned for horizontal scrolling.
- Numeric revision cells have a shared symmetric red–white–green gradient:
  negative red, zero white, positive green; unavailable neutral grey.
- Raw values determine colour/sort; signed display labels retained. CSV drops
  flag blobs and exports raw numbers. Forecast/model chart colours unchanged.

## Newest table placement/filter — 9 December

- Models & revisions moved directly below Countries matrix; no separate tab.
  Only3 tabs remain: Comparison, Countries, Tenors.
- Only selected models/runs appear. EC-only defaults yield10 rows, no other
  model placeholders. Selected missing comparisons remain Unavailable.
- Table/CSV update with the shared forecast matrix, using own-country plans
  and the same dated products as Tenors. No source refresh changes.

## Latest navigation/table update — 9 December

- Four tabs only: Comparison, Countries, Tenors, Models & revisions. Daily
  data and Source audit tabs removed; saved data files are not deleted.
- Models & revisions now40 rows: all9 countries +NWE, all4 model rows for
  each. Tenor signed GW deltas use own-country selected references and shared
  dates. Unchecked model rows explicitly Not selected; missing Unavailable.
- New `model_revisions.py`, combined country/model revision CSV. No source
  collection or forecast selection changes; EC-only defaults unchanged.

## Latest flag/ranking request — 9 December

- Tenors upper axis now uses flag graphics, not repeated country names; hover
  retains full country names. Countries independently sort descending within
  each tenor: signed revision above, current level below. Missing last.
- EC ENS controls ranking when selected; otherwise first selected model.
  Other model/reference bars share ordering. Flags and metadata move with bars.
- Quantities, source date windows, blue EC/model colours and two-chart order
  unchanged. `country_view.flag_source` shares localSVG assets across views.

## Grouping clarification — 9 December

- Tenors charts are now **tenor-major**: each tenor shown once along bottom,
  all countries repeated within each tenor along top. Revisons first/levels
  below, GW y-axis and forecast-model colours unchanged. This supersedes older
  country-major grouping notes below. No data/source changes.

## Latest Tenors redesign — 9 December

- Tenors now has2 stacked full-width charts: revisions then levels. All
  countries/tenors combined. GW y-axis; bottomtenor x-axis and topcountry
  group x-axis, ranges matched for zoom. Source dates/data unchanged.
- Revision bars use model colours (EC blue etc.) regardless of sign. Levels
  use solid current/pale reference. Signed labels retained. Combined table/CSV.

## Latest requested view — 9 December

- Compact country cards now show signed GW revision labels (small), enlarged
  on expansion. Same card/grid dimensions, no extra data requests.
- Added Tenors tab: paired country level (current/reference) + signed revision
  charts per tenor, green/red revision direction, shared exact delivery dates,
  covered-period labels, expandable source/value tables and per-tenor CSVs.
- New pure module `tenor_view.py`; ten country/NWE scope plans are reused.
  Missing values remain unavailable. NWE overlaps its component countries.

## Latest chart addition — 9 December

- All ten Countries cards now combine daily levels (top) + tenor revision
  bars (bottom), with no increase to the whole grid's footprint. Country plans
  use their own selected model/reference coverage; NWE remains strictly six.
- Expand shows both panels together, full dated tenor labels/bar values and
  legends. Compact mode hides bar text, shortens tenor ticks, uses small fonts.
- No source refresh/API calls added. Missing references are unavailable, not0.

## Newest summary / advanced-default change — 9 December

- Latest selected available EC ENS0z starts checked in Advanced, Percentile
  bands on; P50/Members off. Manual unchecking respected. No automatic mean/
  history refresh; only exact-issue member data may autoload for default bands.
- Summary uses intrinsically coloured 🟢/🔴/⚪ emoji dots in HTML/plain copy
  instead of CSS-only arrow colours. Heading: EC ENS summary: 🌬️ Wind update…

## Newest layout/default update — 9 December

- EC ENS-only defaults (schema6). MAGMA/GFS op/GFS ENS stay available unchecked.
- Paler percentile fills: .035/.07/.12; no population/quantile changes.
- Country grid: UK/NWE/Germany; France/Spain/Netherlands;
  Italy/Denmark/Belgium; Ireland. NWE no longer in an expander.
- Ireland intentionally occupies row4 below the first three compact rows.

## Newest correction — 9 December

- **No automatic MetDesk refresh** on startup/browser reload. Open saved data;
  use Refresh from MetDesk explicitly. This supersedes auto-refresh notes below.
- Current-day6z/0z columns always visible (disabled when unavailable), wider
  forecast cells48px vs36px on older dates. Current-day12z/18z only if loaded.
  Selection defaults are unchanged (EC ENS/MAGMA only).

## Follow-up fixes — 9 December

- Local server restarted to load current Python code. Header below fixed
  Streamlit bar; both matrices compact/visible. Snapshot/date controls are
  collapsed; country/region selectors side-by-side below Refresh.
- Country expansion persists across remounts via per-tab sessionStorage;
  only Close/Escape clears it. Legend remains visible while expanded.
- Actual MetDesk recent archive endpoints returning HTTP500. History now
  retains verified primary/latest and cached exact-issue country payloads
  with original timestamps and reindexed dates, no wrong-issue substitution.
  Corrected9-Dec snapshot restores available Dec6/7/8/9 rows. Missing uncached
  data remain unavailable; failed live refresh is clearly flagged.
- Latest regression120 run/112 passed/8 dated-member-fixture skips.

## Latest additions — 9 December 2026 (supersede matching notes below)

- Defaults now EC ENS and MAGMA only; GFS op/ENS unchecked (schema version5).
- New app/browser sessions automatically refresh MetDesk once for today's UK
  date. No repeated refresh on controls/reruns. Errors retain the previous
  saved selection with an explicit stale-data warning; manual refresh remains.
- Country and region selectors moved directly below Refresh in the sidebar.
- Summary is a local component with **Copy summary** (HTML + plain clipboard
  formats). Rich text preserves bold/coloured arrows where the target supports
  it; plain text keeps arrows/line breaks. Browser copy success verified.
- Countries: NWE first in a collapsed regional expander; nine countries in
  compact viewport-sized3×3 with flags/titles inside charts and legends hidden.
  Expand restores a large chart with interactive legend; close/Escape restores
  grid. Browser verified all9 cards visible at766px viewport height.
- Latest regression:117 run,109 passed,8 skipped (old dated/exact live-member
  fixtures missing from the fresh9-Dec snapshot). No scheduled-report changes.
- New modules/components: `startup_refresh.py`, `summary_copy.py`,
  `summary_frontend/`, `country_grid.py`, `country_grid_frontend/` (local Plotly
  bundle copied from installed package on import if missing).

Saved: 8 December 2026. All implementation changes are saved locally, not just
in the running Streamlit session. Latest full regression: **110 tests passed**.

## Resume after signing in

From `C:/Users/AlvaroGonzalez/Documents/Default Project`:

```powershell
powershell -ExecutionPolicy Bypass -File weather_app/start.ps1
```

Open http://127.0.0.1:8501. Signing out may stop the local server. Temporary
browser/session selections are not persisted; the saved defaults below apply
to a fresh session. Forecast snapshots remain in `weather_app/data/`.

## Latest agreed behaviour

- Forecast matrix defaults: EC ENS, MAGMA and GFS op each select previous
  working day's 6z/0z, latest available run and latest available 0z. Duplicates
  count once. GFS ENS starts unchecked. Friday reference on weekend/Monday;
  no inferred holiday calendar. Selection schema version4.
- Manual unticking is respected. No automatic 6z support-date additions.
- Advanced × forecast runs matrix: exact ensemble model/date/run cells,
  initially empty. Checking a cell also checks ONLY its matching forecast cell.
- Always-visible controls: Percentile bands → P50 median → Members. Initially
  off, disabled without an Advanced selection, independently controlled.
- Members means ALL audited perturbed members plus available control, never
  an individual picker. Pale blue EC/purple GFS member lines. Control is not
  included in percentile calculations. P5–P95/P10–P90/P25–P75 are retained.
- Advanced 6z and 0z are strictly independent: 6z only shows real6z coverage;
  0z only shows0z; both selected shows both. No automatic0z member/band/P50
  tail, handover endpoints or loading of unpicked0z members. This does not
  change existing qualified tenor/summary reference and tail calculations.
- Comparison: two matching region/country frames, each with a560px combined
  Daily + tenor revisions figure (shared fullscreen, separate date/category
  axes), followed by a360px levels chart. Weekend tenor buckets have the same
  pale-grey #f1f3f5 background as daily weekends, limited to their own subplot.
- Countries: NWE, UK, Germany, France, Spain, Netherlands, Italy, Denmark,
  Belgium, Ireland, in a three-column grid with440px charts. Three requested
  introductory/retrieval/fullscreen text blocks were removed. NWE remains
  strictly IE/FR/DE/NL/BE/DK; missing data are never zero.
- Both EC summary headings: `EC ENS summary: Wind update — {date} {run},
  versus {reference date} {run}:`. Actual mixed reference runs are listed.
  Summary direction markers: green↑ / red↓ / grey→, replacing dots.
- No changes to private scheduled PDF delivery, trades, PPA or credentials.

## Main implementation files

- `comparison_app.py`: active Streamlit page via `app.py`.
- `run_matrix.py`, `matrix_frontend/index.html`: forecast selections/defaults.
- `member_matrix.py`, `member_matrix_frontend/index.html`: Advanced cells.
- `member_loading.py`, `ensemble.py`: lazy retrieval and population audits.
- `history_charts.py`: independent selected-issue member/band/P50 traces.
- `selected_comparison.py`: summary heading/arrows, comparisons, tenor bars.
- `combined_chart.py`, `charts.py`: combined plots and weekend shading.
- `country_view.py`: card order and country support.
- `README.md`, `VALIDATION.md`: usage and chronological validation history;
  newest sections supersede older behaviour descriptions.

## Validate

```powershell
.venv/Scripts/python.exe -m unittest discover -s weather_app/tests
```

Latest result:110 tests passed. Browser verified dated summary headings and
coloured arrows with no Streamlit exceptions. Prior browser checks verified
independent6z/0z bands, forecast defaults, disabled advanced toggles, weekend
tenor shading and country order. No commits/pushes were made (workspace is
not a Git repository).
