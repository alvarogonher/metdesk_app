# First-version validation — 7 December 2026

## Weather Tightness Cockpit — 15Dec

- Full260tests258passed2skipped.9Cockpit cases cover separate physical units/
  five-countrygeneration norms/temperatureproxy, exact-source alignment, summer
  demand notinvented, complete same-issue uncertainty/control exclusion, no
  unselectedfallback, missingnorms, missingIreland isolation and cached-only UI.
- Browser:5tabs,2weatherdriver summaries,4anomaly charts,3matrices/source tables,
  CSVdownload; noexceptions. ActualcachedUKBalWk17.3GW/-1.7GW and8.0°C/+0.1°C
  produce opposingdrivers, not a pricecall/weightedindex. Regional9comparable
  checks/1unavailable notconfused withagreement. NoextraAPIrequests.
- Prior UIcarryforward validated: all8originalsummarypanels use filledheavy SVG
  greenup/redDown markers +samecolourbold movement. Solar45/Renewables45/Temp40
  level labels blacktransparent/outside with0horizontal/tickoverlap. Expanded
  Tempcurrent+reference8labels anddaily60%preserved. Levels restoredoff.
- Afternoon recurring check verified13:00Europe/London, old12:45paused; morning
  07:30 unchanged; one15minreadinessretry atmost pending through17:00UTC.

## Expanded daily panel60% — 15Dec

-6layout+1black-renderer focused tests passed. Browser evaluated panelDomains in
  every Wind/Solar/Renewables/Temperature component: each of revisions-only,
  levels-only andboth gives dailyfraction0.6; bothoff1.0.
- Actual expanded Temperature with both toggleson has daily[.4,1], revisions
  [.2,.32], levels[0,.12], correct visibility and expandedlegend. Closed and
  restored Levels to originaloff. Compact layout leftunchanged. No API Refresh.

## 15Dec morning: Slack temperatures and delta layout

- Separate temperature alert preparation/delivery added under skill scripts;
  8offline tests passed for exact issues, native6z D+2..D+5, common regional
  references, covered week/no gap bridging, earlier0z qualification and separate
  delivery/hash markers.15Dec00z Temperature sent/marked1797322043.809269;
  existing Wind1797320055.178259 not resent. Active schedules verified07:30/
  12:45Europe/London, old wind-only/PDF/08:00 jobs paused.
- App regression245 run243 passed2 skipped. Latest5layout+1renderer focused
  tests passed after final250–350px/32%viewport sizing and28%delta-panel tweak.
- Browser final sizing: Wind50/50, Solar45/45, Renewables45/45, Temperature40/40
  labels black/transparent/outside bar ends (min5.47px),0tenor overlaps,0compact
  legends and0country-header overlaps. Compact zoom verified legendfalse;
  Temperature expandedlegendtrue, then closed. Card250px at current viewport.
  No API Refresh for chart work.

## Retain unsupported tenor axis slots — 14 December follow-up

-17 selected-comparison tests passed, including unavailable-tail and empty-country
  axis tests. Full regression245 run243 passed2 skipped; no failures.
- Browser: all4tabs show BW/WE/W+1/WE+1/W+2 (covered marker where applicable),
  with WE+1/Wk+2 null deltas and no labels, rather than fabricated zeros. Empty
  Ireland Solar/Renewables cards retain all5category slots. No exceptions or
  API refresh; existing available values unchanged.

## Latest timestamp / taller cards / short tenors — 14 December follow-up

- Browser verifies one bold Last retrieved timestamp2026-12-14 16:30:01UTC
  (latest Solar source), not three source times or a new render timestamp.
- All40country cards use the same240px compact row at the current viewport,
  up from207px. Bounded shared rule is31%viewport,240–340px.
- User explicitly retained automatic date ranges. All four daily axes report
  autorangeTrue. Compact tenor ticks use shared formatter: Wind/Solar/Renewables
  BW/WE/W+1*; Temperature BW*/WE/W+1*/WE+1/W+2. The* correctly differs with
  actual covered periods, not style. Full source labels remain unchanged.
- Black delta labels intact; no browser exceptions or new API refresh. Full
  regression243 run241 passed2 skipped, including5 latest-layout/freshness tests.

## Renewables monitor — 14 December evening

- Full238 tests run236 passed2 skipped; latest9 focused Renewables tests passed
  after final source/norm/export refinements. Coverage: country/region sums,
  five-country common basket, missing-vs-zero, mismatched model archives, wrong
  dates/units, exact shared member-ID sums and anti-correlated-member example,
  source immutability, contribution reconciliation, norms and cached-only UI.
- Browser:4main tabs,10Renewables cards,27 available black one-decimal delta
  labels, no exceptions.60UK/NWE mean points match cached Wind+Solar using same
  basket (maxabs error1.42e-14GW);28 attribution points match total changes
  (maxabs error1.33e-14GW). No new API data collection.
- Last retrieved timestamps now bold in sidebar with original source times;
  Loaded/latest-issue line and quoted beyond6z paragraph absent. Members toggle
  follows Percentile bands, precedingP50; shared controls apply to all4tabs.

## Temperature member/mean visual parity — 14 December follow-up

- New shared chart_style module removes separate temperature presentation
  constants. Browser compared actual Plotly data in all3tabs: current means3.8px
  opacity1; historical2px with identical faded opacity; EC members#93c5fd/.8px/
  .35opacity; control#94a3b8/1.5px/.65opacity. All3 percentile fills and edge
  styles match. Solid6z/dotted0z-overlap styling and black delta labels unchanged.
- No browser exceptions and no data refresh. Full regression229 run227 passed
  2 skipped, including3 new shared-style tests and rendered temperature assertions.

## Latest6z mean-line styling — 14 December follow-up

-8 focused run_lines tests passed: latest6z solid,0z overlap dotted/own tail
  solid, per-country missing6z coverage, zero-valued6z points, interior gaps,
  deselection, historical cycles, newer12z selection, unchanged source arrays,
  original hover and one legend entry per exact mean issue.
- Browser checked UK/NWE in all3tabs. Wind/Solar6z solid15–19Dec and0z dotted
  over its coverage; temperature6z solid16–19Dec,0z dotted only there, solid
  elsewhere. Labels remain black. No app exceptions or new forecast retrieval.
- Full regression226 tests run224 passed2 skipped; no failures.

## All-metric black delta-label correction — 14 December follow-up

- Removed metric-specific renderer guard, so Wind/Solar/Temperatures ALL use
  explicit tenor-delta annotations. Forced annotation/bar/outside text#000000.
- Component versions bumped together: Windv9/Solarv3/Temperaturev5 to avoid
  stale frontend code. No API refresh or server restart.
- Browser checked every available delta against real rendered SVG labels:
  Wind30/30, Solar27/27, Temperature30/30; allrgb(0,0,0), no app exceptions.
- All7 focused shared-control/frontend/regional tests passed.

## Shared weather controls / regional solar / presentation — 14 December

- Full216 tests214 passed2 skipped; latest6 shared-control/weekend/regional tests
  passed, plus15 selected-comparison tests after Friday fallback/hover changes.
- Shared cached run catalog includes solar-only and temperature-only exact runs;
  one Members/band/P50/range/country/tenor control set changes all three grids.
  Unsupported model/runs are filtered, never replaced; control changes do not
  fetch missing members. Temperature remains EC ENS-only.
- Solar cached means, same-ID members and norms use strict FR/DE/NL/BE/DK sum.
  Ireland missing does not block it; missing Denmark still does. Source arrays,
  timestamps and wind's six-country basket remain unchanged.
- Browser: all ten Solar/Temp cards, EC ENS blue delta bars, black one-decimal
  labels. Cached Solar NWE populated. Wk+1covered21–25Dec Wind+0.68944GW and
  Solar NWE-0.46284GW now use14Dec00z vs11Dec00z beyond6z coverage.
- Temperature date axis enables matching weekend backgrounds for19–20/26–27Dec,
  with xref=x/yref=y-domain; no daily shading across tenor subplots. No browser
  exceptions. No full data refresh during this agent's presentation validation.

## API request efficiency — 14 December 2026

-16 focused mocked tests passed: concurrent nine-country timestamp sharing,
  query canonicalisation, byte-identical cached responses, separate fuel/country/
  member/auth keys, discovery/recent expiry, immutable-history reuse, weighted
  cap/hour reset, bounded cache, quota messages in HTTP200/500, exact CWG latest
  routing/fallback, no auth/server fallback and transport hot-upgrade.
- Nine countries ×wind/solar mocked exact generation data:20 cold HTTP calls
  versus36 without timestamp sharing; warm collection made0 additional calls and
  returned identical values and retrieval times. No model/member removal.
- Final full211 tests209 passed2 skipped. Browser shows counter0, expected
  Wind/Solar/Temperatures tabs, ten cached Solar plots and no exceptions. Tab
  switching preserves iframe/Plotly identity and counter0; no cache-clearing
  restart or new live API collection performed.

## Solar tab — 14 December 2026

- Live PowerGen element=solar / interval=base access check passed for all eight
  configured models. Full RAM-only collection returned 15 issue records with 14
  nonempty UK runs per model and zero history warnings. Nine country climate
  feeds returned successfully. The EC latest0z member audit retained 50 usable
  perturbed members (`mean_reconciled_subset`), excluding control.
- Solar and wind cache namespaces are independent; live standalone collection
  published solar snapshots only, with zero wind snapshots. Tests check cross-
  metric reuse rejection, rollback isolation, correct element and zero handling,
  orange/blue revisions, all ten cards and independent widget state.
- Final full suite: 194 tests, 192 passed, 2 skipped. Focused solar suite: 8 passed
  including simultaneous Wind/Solar rendering with independent widget state.
- Browser tab labels/order verified with no app exceptions. Shared Refresh still
  running at last check; populated live Solar grid and iframe identity during
  tab switching remain unverified. Standalone live audit does not populate app RAM.

## Temperature table / short-run tenor coverage — 14 December

- Cached data showed validBal-Wk/WE0z comparisons but metadata pushed columns
  outside the narrow viewport. Repeated model/issue metadata moved into a caption;
  visible table begins pinnedFlag/Country then numerical dated tenors.
- With latest6z selected, incomplete15Dec and uncovered20Dec meant no complete
  named tenor. New plan shows Bal-Wkcovered16–19Dec and separate earlier0z longer
  comparisons when that run is selected. Wk+1covered21–25Dec uses identical means
  and reference dates; later weekend stays unavailable. Raw daily runs unchanged.
- Browser checked cachedUKWE+0.8625°C andWk+1covered+0.23°C as earlier0z, with
  correct current/reference levels and source issues. No live supplier refresh used.
- Full185 tests run183 passed2 skipped. Latest28 temperature tests also passed
  after final leading-day trimming, including no interior-gap bridging or0z splicing.

## Smooth client-side tabs / refresh-time members — 14 December

- Both cached views mount under defaultclient-sideWind/Temperature tabs; no
  segmented-control Python rerun when switching. EmptyWind no longer stopsTemp.
- Default latest0z and additional selected member populations retrieved during
  explicitcommonRefresh. No automaticmember API calls from either rendering path.
- Hidden iframe resizing guarded; visibility width observer resizes existing plots
  instead of purging/remounting. Shared chart sizes, summaries/table/norm preserved.
- BrowserWind→Temperature→Wind: sameiframe nodes andsamePlotly graph objects;
  Temperature10 cards mounted, no exceptions or member-loading indicators.
- Full182 regressions run180 passed2 skipped. Prefetch/no-fetch-render tests added.
- Pre-optimisation sourceZIP retained separately with verifiedsource manifest.

## Member legends and temperature-table formatting — 14 December

- Individual Wind/Temperature member/control legend entries hidden; trace values
  and hover remain. Mean/band/P50/norm legend entries preserved.
- Temperature table: pinned flags/countries,Wind-like row order,model/current issue,
  dated tenors,signed one-decimal°C,shared symmetric red-white-blue scale,neutral
  missing cells. Raw calculation values preserved; CSV revision fields one decimal.
-180 regressions run178 passed2 skipped. New legend,table-style and precision tests.

## Summary headings / temperature styling — 14 December

- Shared metric/region/model/current-and-reference-date headings verified against
  requested exact format. Temperature tenors/movements bold in rich copy; warmer
  red,cooler blue,unchanged grey. Unavailable comparisons have no bullet.
- Full suite175 run173 passed2 skipped. Forecast and alert arithmetic unchanged.

## Temperature climatology — 14 December

- Live CWG/climate tt variantnormal returned14 values each forGB,DE,FR,ES,NL,IT,
  DK,BE_LU,IE and14 complete derivedNWE values. Supplier response11:17:21UTC.
  First UK values5.1/5.0°C; NWE4.2834594305/4.1862411938°C with verified weights.
- Solid slate norm on daily level charts only, source timestamp and documented
 30-year normal label; exact year range not invented. Forecasts still use complete
  four-sampleUTC averages; norm is the single supplier daily value.
- Tests cover one-value-per-day parsing, negative/missing/duplicate/nonfinite
  values, strict regional aggregation, daily-only trace placement and optional
  climate failure not blocking forecasts. Final full suite173 run171 passed2 skipped.

## Current supplier failure / safe diagnostic reload — 14 December

- Final background regression completed:168 run,166 passed,2 skipped, including
  endpoint diagnostics surviving reloaded exception classes.

- Latest browser commonRefresh attempted both datasets; CWG/ issues and wind
  returnedHTTP500 after bounded attempts. Independent CLI CWG/ issues and/locations
  also returned500. The separately scheduled06z CLI collector then failed at
  PowerGen issue discovery withHTTP500. This is an upstream failure, not a
  readiness/no-new-issue result. No fresh-data success is claimed for those calls.
- Improved safe Wind diagnostic formatting acrossStreamlit exception-class reloads,
  retaining endpoint/status without headers, response bodies or query arguments.
- NWE temperature feature can be populated by one commonRefresh when sources
  respond successfully; earlier live combined collector check had both successful.

## NWE temperature and joint-refresh reliability — 14 December

- VerifiedCWG locations containsBE_LU, notBE, and no nativeNWE. Added explicitly
  labelled derived NWEexUK BE/LU proxy with verifiedWorldBank2024 population weights.
- Tests prove weightedaverage (not sum), UK excluded, strict missingconstituent/
  member propagation, member-first combination and untouched Wind Belgium basket.
- UI now has10 temperaturecards andUK/NWE copyable summaries. Samecard sizes asWind.
- Live sharedcollector check succeeded forboth inone call: Wind14 issues and1cached
  retrieval;Temperature13 issues and1cached retrieval, both14Dec. No forecastfiles.
- Shared st.cache_resource memory store protects againstUI module reload losses.
  Regression verifiesRefresh inTemperature thenWind requires no additional fetch.
- SafePowerGen transient retry/diagnostics tested;CWG notdouble-retried;401/403/429
  not retried. Full167 regressions:165 passed2 skipped. Supplier outages remain possible.

## Matched card sizes / copyable temperature summary — 14 December

- Card heights no longer depend on iframe top position, captions or row count.
  Both views share206–300px per-card rule,3columns and5px gaps. Old size cachev8.
- Browser layout QA on the real shared frontend with synthetic9/10-card inputs:
  each154.26px wide×206px tall; grids628vs839px due only to3vs4rows. Test tab closed.
- Temperature summaries mirror wind's two-column copyable section; UK/Germany
  defaults, selectable countries, dated exact references/counts,°C warmer/colder
  wording. No fake complete tenor from partial days; noGW labels or regional sum.
-160 regressions run158 passed2 skipped, including same-country summary UI case.

## Shared refresh — 14 December

- Both views expose one Refresh from MetDesk button and one Report date.
- Wind and temperature concurrent calls receive the identical selected date.
  CWG500 does not discard a successful wind refresh; wind failures do not block
  temperatures. Safe error messages and independent memory-only caches retained.
-157 regressions run:155 passed,2 skipped. New shared-button/partial-success tests.

## CWG upstream500 handling — 14 December

- Reproduced live HTTP500 from bothCWG/ issues and/locations discovery (before
  forecast parsing). Earlier successful temperature entitlement checks remain
  valid; these responses are supplier server errors, not an access-denied result.
- Added one immediate bounded retry for500/502/503/504 and network failures,
  always the identical request.401/400 are not retried. No sleep/poll or fallback.
- Safe errors identifyCWG endpoint/status/attempt count, omit credentials/bodies.
  UI distinguishes retained original cache from an empty selected-date cache.
-12 temperature regressions passed, including transient recovery, persistent500,
  non-retried401/400 and cache retention on discovery failure. Supplier recovery
  is not claimed; no fabricated/re-dated temperature forecasts.

## AI wind and CWG temperature view — 14 December

- Four AI models integrated with distinct colours and exact-run country/tenor
  views. AI ensembles explicitly use mean rows, not their returned control.
- Separate CWG tt view with negative-temperature support, complete four-sample
  UTC daily averages, exact-run matrix and independent member/percentile controls.
  Eight authorised countries; Belgium unavailable, no invented NWE aggregate.
- Full suite150 run148 passed2 skipped, including9 new AI/temperature checks
  covering preference preservation when switching views.
- Live temperature refresh:13 exact issues,8 countries,no request warnings.
  Browser verified9 cards (Belgium marked unavailable),50 perturbed members plus
  control,three percentile bands,Members/revisions on,P50/levels off; no exceptions.
- Live wind refresh displayed all8 model rows. EC AIFS ENS14Dec00z selectable;
  UK chart first two means18.0359/16.09256GW match the independently probed API.
  Selection propagated to tenor charts; restored original EC-only selection.
- Both views remain memory-only; scheduled Slack workflow unchanged.

## Countries-only UI — 11 December

- Comparison tab and its paired plots/source tables removed; single Countries
  tab retains two summaries,10 country charts/zoom and revision table/download.
- Defaults and memory-only cache unchanged. Full regression:141 tests run,
  139 passed,2 old live-fixture checks skipped. Six active Countries UI tests.
- Previous two-tab tests retained as historical tests_legacy fixture, not deleted.

## No-persistent-data app — 11 December

- Forecast storage is process-wide RAM only: no filesystem discovery, reading,
  writing or S3 requirement. Existing archive files are untouched and ignored.
- Six new tests cover no-disk access, independent payload copies, bounded cache,
  expired handles, atomic success/failure and empty startup with manual Refresh.
- UI regression tests now seed a synthetic validated fixture, not private laptop
  snapshots. Full suite156 run:149 passed,7 fixture-dependent skips.
- Forecast/model/member selection semantics and country-grid sizing retained.
- Server restarted with empty cache; no implicit mean/history fetch on reload.
- Live browser test: empty startup showed manual Refresh, then explicit MetDesk
  refresh loaded11Dec primary/history/countries with no Streamlit exceptions.
  Members/bands on, P50/levels off and revisions on; Countries component v5 present.

## Larger expanded view / requested defaults — 10 December

- Expanded sizing98% width/max1280px,82% height/max780px, viewport clearance100px.
- Members and percentile bands default on, P50 off. Checked member issues are
  not changed by the one-time Members migration; later manual choices persist.
- Revisions default on; levels default off, freeing daily-chart space.
- Full regression:150 run,143 passed,7 fixture-dependent skips.
- Browser confirmed Members on with51 exact-issue member/control traces in UK,
  revisions on/levels off and daily domain[.31,1]. Compact grid stays824px.
- At766px browser height, expanded chart measured630px tall (previous maximum
  480px), fully visible from63px to693px. Levels traces hidden. Both laptop and
  current Wi-Fi listener health endpoints returned ok after restart.

## Non-wrapping controls and daily-panel space reclamation — 9 December

- **3 focused UI regressions passed**. Browser verified control row direction
  row/wrap nowrap, both switches at identical y-coordinate, daily domain69%
  with either panel off and100% with both off. Grid remains824px in all modes.
  No browser errors; Wi-Fi health endpoint responding after both servers updated.

- Replaced responsive columns with a native horizontal non-wrapping control
  row, keeping Tenor revisions/Tenor levels next to each other on phones too.
- When one panel is off, daily plot domain grows38% →69%, giving it the full
  removed panel/gap while the remaining bar panel retains19%. With both off,
  daily domain is100%. Outer country boxes/grid height unchanged.
- New country component versionv4 prevents stale iframe layout code on clients.
  Hidden traces/axes/shapes/notes remain hidden; table and selections unchanged.

## Independent country tenor-panel visibility switches — 9 December

- **149 tests run:142 passed,7 skipped**. Browser verified all4 visibility
  combinations, full daily height when both off, correct remaining-axis/tick
  placement, no hidden-panel shading/notes, and retained824px grid size.
  Expanded mode obeys settings and survives changing controls. Both local
  and Wi-Fi servers updated/responding; no browser console errors observed.

- Added Tenor revisions and Tenor levels switches above the country grid,
  both on by default and independent. Daily panel always visible. Applies to
  all10 cards and expanded mode, leaving outside card/grid size unchanged.
- Chart domains reflow for3 panels, daily+revision, daily+level, or daily-only.
  Hidden panels also hide axes, annotations, weekend shapes and legend entries.
  Remaining category labels move to the visible bottom panel as appropriate.
- Bottom table and selected model/run cells are unaffected. No added source
  requests. Component render signature includes visibility options; settings
  are retained across reruns and expanded state survives re-rendering.
- Integration test covers independent switching and unchanged table/forecasts.

## Additional20% compact grid height — 9 December

- Compact height scale increased1.32 →1.584 (20% taller), cachev7.
  All other chart/table/zoom settings unchanged. Frontend-only edit.

## Taller grid and clearer revision/current-level labels — 9 December

- Browser verified687px grid versus624px previously,166px card inner height,
  and rendered10px/600-weight labels: five signed revision and five current
  level values for UK. Reference values remain hidden in compact mode.
  Light label outline verified; no source values changed. Frontend-only edit.

- Compact height scale1.32 vs1.2 (another10% taller), compact cachev6.
- Bar values explicitly displayed via text template, 10px bold with light
  outline, no automatic constraining/clipping. Revision labels signed;
  current/latest levels labelled; pale references hidden in grid as before.
- Expanded-view sizing unchanged. No source requests or value changes.

## Taller compact country grid — 9 December

- Browser verified compact grid624px versus520px previously, country card
  inner height151px and8px bar labels. Expanded view remains460px at the same
  viewport, unchanged from the approved larger zoom size.

- Increased compact grid height20% and compact axis/bar-value font sizes.
  No added whitespace: height is divided across the existing four rows.
  Expanded-view dimensions unchanged. New compact cache version applies the
  height change on existing clients; data/order/table styling unchanged.

## Larger expanded view with screen bounds — 9 December

- Browser verified about549×461px, fully on-screen at y147–609 in a766px
  viewport. Compact-grid restore height remains520px. Frontend-only change.

- Increased expanded chart to94% width/max960px and60% viewport height,
  max480px with viewport-minus100px clearance on shorter screens.
- Larger axis/value fonts and legend, maintained centering and compact-grid
  restoration. Only zoom view styles changed, not the country grid or data.

## Increase zoom while preserving screen fit — 9 December

- Browser verified about467×338px, fully visible at y255–594 in the766px
  viewport; original compact-grid height remains520px for restoration.

- Expanded chart increased to80% width/max760px, height44% viewport clamped
  300–360px. On-screen positioning and compact-grid height cache unchanged.
- Larger axis/value fonts and legend allowance; compact mode unchanged.

## Screen-fitting expansion, unchanged compact grid — 9 December

- **3 focused UI regressions passed**. Browser verified UK/Italy expansions
  about397×246px and completely visible at y255–502 in a766px viewport.
  The compact10-card grid is520px before/after expansion (unchanged); sizing
  now ignores parent scroll offset. Close works and no console errors observed.

- Diagnosed positioning as well as size: the earlier~278px iframe started
  at729px in a766px viewport, leaving most of the expanded plot off-screen.
- Expanded view now68% width/max560px, height32% viewport clamped220–260px,
  with tighter margins and compact legends. After frame sizing, expansion
  scrolls into the visible viewport (below the fixed header when needed).
- Remembers compact height before opening and restores it on Close/Escape,
  preventing viewport-centering scroll from growing the compact grid. Cache
  invalidates on actual viewport resize. New component version forces updated
  frontend to load rather than retaining a stale expansion layout.
- Forecast data, card ordering, summary placement and table spacing unchanged.

## Further reduction of expanded charts — 9 December

- Browser verified expanded UK about420×277px versus previous537×369px,
  retaining all3 panels and legend. Only frontend sizing/styling changed.

- Expanded width now72%/max620px; height36% viewport clamped240–300px,
  down from92%/900px and48%/380px. Smaller padding/legend and text keep all3
  panels present. Compact grid/table/data unchanged.

## Smaller expanded cards and tighter revision-table spacing — 9 December

- **3 focused UI regressions passed**. Browser verified expanded UK about
  537×369px, all3 panels/legend retained and background cards hidden. Close
  restores compact grid. Chart-to-data gap reduced from~126px to46px.
  No browser console errors in checked views.

- Expanded country cards now use a centered92%-width view capped at900px,
  and responsive height48% of viewport clamped280–380px (plus frame border).
  Legend/margins/fonts adjusted to retain all3 panels in the smaller view.
- Underlying cards are hidden during expansion, not removed; Close/Escape
  restores the unchanged compact grid and persistent selections.
- Removed long explanatory caption above the bottom revision table; concise
  guidance follows the table. Scoped compact container gaps/negative top
  margin reduce the former~126px chart-to-data gap without changing values.

## Summaries at top of Countries — 9 December

- Moved the shared two-column summary section above the country chart matrix.
  Copy format, scopes, values and flags unchanged; still absent on Comparison.
- UI test asserts summary components precede the grid component in Countries.

## Shared EC summaries moved to Countries — 9 December

- **148 tests run:141 passed,7 skipped**. Browser verified no summary frames
  on Comparison, two aligned side-by-side summary frames in one Countries
  section below the grid, and Copy summary still reports Copied with formatting.

- Removed both summary text/copy components from Comparison and placed them
  side by side in one shared bordered Countries section below the chart
  matrix and before the revision table. Scope flags/names identify each.
- Existing country/region selectors still choose the two summary scopes,
  default UK/NWE. Actual EC anchor/reference plans, numbers, copy formats,
  coloured dots and wind icon unchanged. No source requests added.
- Chart card/grid dimensions unchanged: no summaries inserted above the
  matrix. Tests verify no Comparison summary components, both on Countries,
  and safe rerendering when the country selector changes.

## Three-panel country cards: daily / revisions / levels — 9 December

- **147 tests run:140 passed,7 skipped**. Browser verified all10 cards have
  daily/date, revision/category and levels/category panels, unchanged603px
  grid and145px inner-card heights. Levels show current/ref as1.0/.3 opacity.
- Compact dates are day numbers; repeated calendar text is hidden (weekend
  shading retained). Expand restores full date/weekday ticks, calendar labels,
  both level value labels, tenor ticks and all legends. Close restores compact
  mode. No browser errors or application exceptions in checked views.

- Added tenor levels below tenor revisions for every country/NWE card.
  Existing card/grid sizing unchanged; internal panels become three rows.
  Comparison tab's existing two-panel figures are unchanged.
- Third panel uses the same selected country/product plans, showing solid
  current and pale reference GW levels. No extra collection/API calls.
- Compact cards share tenor tick labels at the bottom, keep signed revision
  labels and current-level labels; reference-level values remain in hover and
  expanded mode. Expanded mode restores all three axes/labels and legends.
- Weekend shapes are confined to daily/revision/level axes independently.
  Missing revision references remain explicitly unavailable even when current
  levels are present. New tests verify numeric country isolation and panel order.

## Table-only country ordering and Tenors tab removal — 9 December

- **145 tests run:138 passed,7 skipped**. Integration verifies table starts
  NWE/Germany/UK while country cards retain UK/NWE/Germany. Browser verified
  only Comparison/Countries tabs, styled table present and no exceptions.

- Bottom revision table/CSV order now NWE, Germany, UK, France, Spain,
  Netherlands, Italy, Denmark, Belgium, Ireland. Chart-grid ordering unchanged.
- Removed the dedicated Tenors tab. Only Comparison/Countries remain. Country
  daily+tenor cards, Comparison tenor views and the bottom gradient table stay.
- Table products are calculated directly from selected scope plans, preserving
  existing date windows without constructing unused standalone tenor charts.
  Flags, gradient, selected-model filtering and source snapshots are unchanged.

## Country flags and signed revision gradient — 9 December

- **145 tests run:138 passed,7 skipped**. Includes image-column/numeric-data
  UI checks and computed Styler CSS for positive/negative/zero/missing cells.

- Browser visual check confirmed flags beside country names, pinned first
  columns, stronger green for larger positive GW and red for negative GW;
  table/source/CSV controls intact. No browser console errors observed.

- Added a local SVG image column immediately beside Country in the revision
  table, with both columns pinned. Shared country flag assets are reused.
- Revision cells use one symmetric continuous signed-GW scale: white zero,
  stronger green positives (#63be7b), stronger red negatives (#f8696b), neutral
  grey missing values. Raw numeric values drive colours, never rounded text.
- Pandas Styler uses explicit CSS interpolation (no matplotlib dependency).
  Signed labels/dots remain, missing displays Unavailable. CSV excludes flag
  image data and exports raw numeric values. Forecast chart colours unchanged.
- Tests cover flags/numeric rows, gradient endpoints/intensity, zero/missing
  distinction, equal GW = equal colour across tenor columns, and UI styling.

## Revision table below Countries, selected models/runs only — 9 December

- **142 tests run:135 passed,7 skipped**. Browser verified only3 tabs and
  the revision table below the country-grid component, with no exceptions.
  Integration tests verify10/20/10 rows for EC-only/EC+MAGMA/MAGMA-only.

- Moved Models & revisions into Countries immediately below the chart matrix;
  removed its standalone tab. Navigation now Comparison/Countries/Tenors.
- Table and CSV exclude unselected models rather than adding Not selected
  placeholders. Default EC-only selection gives10 rows; selecting another
  model adds that model's10 scope rows. Only selected issue/reference slots
  enter values; missing selected comparisons still show Unavailable.
- Added integration coverage for table relocation and changes from EC-only
  to EC+MAGMA and MAGMA-only. Shared tenor dates and source values unchanged.

## All-country/model revision table and four-tab navigation — 9 December

- **141 tests run:134 passed,7 skipped**. App integration verified40 rows,
  ten countries/aggregate scopes and all four model labels. Browser verified
  four tabs only, new revision table/CSV, and no Streamlit exceptions.

- Models & revisions expands from UK/NWE selected-model rows to all10 scope
  views × four models (40 rows), including latest selected actual issue/archive
  and dated tenor revisions. EC ENS/MAGMA/GFS op/GFS ENS stay separate.
- Values use each country's own selected reference plan and Tenors date
  windows. Unchecked models are explicitly Not selected; selected models with
  incomplete data are Unavailable, never0 or an unselected-run substitution.
- Removed Daily data and Source audit tabs and their UI exports. Local source
  snapshots unchanged; Comparison timing/hover and relevant source details
  remain. Visible navigation now Comparison/Countries/Tenors/Models & revisions.
- Tests cover40-row population, own-country values, unselected/missing/zero
  distinctions, non-EC selection isolation and removal of the two tabs.

## Sorted flag headers within each tenor — 9 December

- **136 tests run:129 passed,7 skipped**. Browser verified50 SVG flag images
  rendered in each combined chart, no country-name ticks, all five tenor
  groups descending in the chosen metric, independent levels/revision order,
  blue EC bars and no Streamlit exceptions.

- Replaced repeated country-name upper ticks with local SVG flag images,
  positioned on the matched upper x-axis. Bar hover/table retain full names.
- Each tenor independently ranks countries high-to-low: signed revision in
  revisions, current level in levels. Missing values last; stable country-order
  ties. EC ENS is the ranking model if selected, otherwise first selected model.
  Other selected model/reference bars align to that same country ordering.
- Reordered bar values, text, source metadata and flag headers together;
  forecast model colours and quantities unchanged. Shared local flag helper
  reuses existing graphic assets rather than relying on Windows flag emoji.
- Tests cover independent ranking per chart, missing-last, fallback model,
  flag/bar/source alignment and retained tenor grouping/model colours.

## Corrected grouping: tenors once, countries within every tenor — 9 December

- **134 tests run:127 passed,7 skipped**. Browser verified bottom labels
  Bal-Wk/WE/Wk+1/WE+1/Wk+2* each once, with all10 countries repeated above each
  tenor and50 aligned values per model/role. Both charts retain GW y-axis,
  blue EC bars and source metadata. No Streamlit exceptions.

- Changed both combined charts from country-major to tenor-major ordering.
  Lower x-axis has one label centered under each tenor group; upper x-axis
  repeats UK/NWE/Germany/.../Ireland inside each group. Each country's revision
  therefore appears once per tenor, not all tenors within a country group.
- Values, common dates, GW y-axis, two-chart order and model colours unchanged.
  Weekend shading now covers its entire tenor group; group separators follow
  tenor boundaries. Both x-axes remain range-matched for zoom/pan.
- Tests verify unique lower tenor labels, repeated upper country order, actual
  country×tenor point alignment and retained missing values/model colours.

## Combined tenor/country axes, model-coloured revisions — 9 December

- **134 tests run:127 passed,7 skipped**. Browser verified exactly2 charts,
  each with50 country×tenor points per model/role, GW y-axis, tenor labels
  below and ten country headers above. Revisions EC blue; levels reference
  blue at .28 alpha/current blue solid. Top axis visibly rendered. Browser
  zoom test confirmed both x-axis ranges match and restore together. No errors.

- Replaced separate per-tenor plots with exactly two full-width vertical-bar
  figures: all-country/tenor revisions first, all-country/tenor levels below.
- GW on y; lower x-axis tenor ticks, matched overlaid upper x-axis country
  group labels. Transparent axis helper renders the top axis; its numeric
  range matches the bottom axis for zoom/pan. Group separators and weekend
  shading retained. Compact `*` denotes a covered/partial tenor.
- Revision colours identify the model, including EC ENS blue for both signs;
  signed labels/zero line indicate direction. Levels retain current/reference
  solid/pale model colours. One combined source/value table and CSV.
- New deterministic tests cover axis orientation/grouping, country/tenor
  point counts, missing values, unchanged source figures and model colour
  preservation across negative/positive moves. No source requests added.

## Signed country revision labels / dedicated Tenors tab — 9 December

- **131 tests run:124 passed,7 skipped**. Updated the existing live8-Dec
  ensemble regression to count its actual reindexed display-window country/
  date pairs rather than hardcoding126; population/residual checks unchanged.
- Browser verified five tenor sections/ten charts, ten country/NWE labels per
  chart, signed values and green/red revision colours. Compact country bars
  show outside GW labels (7px), same603px grid height, no browser errors.

- Signed GW labels are shown on compact Countries revision bars as well as
  expanded charts (7px compact/11px expanded). Same matrix size and data.
- Added Tenors tab after Countries: a current/reference levels chart beside
  direction-coloured revisions for every tenor, including all ten country/
  aggregate views and selected models. Hover/source tables retain exact run
  mixes; CSV available per tenor. No new data collection.
- Each tenor uses one shared explicit date window across all countries/models;
  partial periods labelled covered. Missing country/reference is unavailable,
  never0 or an independently shortened mean. NWE strict basket unchanged and
  labelled non-additive with constituent countries.
- New deterministic tests cover own-country values/signs, partial-week shared
  dates, missing references, selected-model isolation and small negative labels.

## Country cards: daily + tenor revisions, unchanged area — 9 December

- **126 tests run:118 passed,8 skipped**. Browser verified all10 cards have
  daily scatter traces and a separate categorical tenor revision bar panel,
  same603px compact grid/145px inner-card heights. Expanded Germany restores
  both panels, full dated tenor ticks, outside bar labels and revision legend;
  closing restores compact ticks/hidden labels and legends. No console errors.

- Every country and NWE card now contains daily levels above tenor revision
  bars, retaining the existing ten-card order and four-row footprint. The grid
  sizing function is unchanged; only the internal chart panels are compacted.
- Per-scope selected-run plans calculate each country's actual revision data;
  strict NWE aggregation is unchanged. No extra source/API requests. Missing
  reference data show No matched reference, not a zero or UK substitute.
- Date/category axes are separate. Weekend shapes are confined to their own
  panel. Compact view hides bar text and uses short tenor labels; expansion
  restores full dated ticks, bar values and revision legend entries alongside
  the daily legend. Both panels remain together when expanded.
- Added deterministic all-ten-card tests for scope-specific deltas, source
  isolation, missing references, lower-axis placement and weekend shape refs.

## Default EC0z bands / copy-safe coloured dots / wind icon — 9 December

- **124 tests run:116 passed,8 skipped**. Browser verified EC9Dec0z is the
  sole checked Advanced cell, bands on, P50/Members off, all three0z bands
  rendered from the50-member audited subset, and no Streamlit exceptions.
  Both summary HTML/plain formats contain coloured emoji dots and 🌬️ heading.

- Advanced defaults to the latest selected available EC ENS0z with Percentile
  bands on; Members and P50 remain off. Applied once per new session/report
  date/manual source refresh. Manual unchecking is not undone on widget reruns.
- Coloured arrows replaced by intrinsically coloured 🟢/🔴/⚪ emoji in both
  displayed HTML and plain clipboard text; rich clipboard still includes styling.
  Wind heading includes 🌬️ immediately left of Wind update. A plain-text paste
  can retain emoji colour without relying on HTML/CSS text formatting.
- Missing exact-issue member data are still never substituted or fabricated.
  Default band loading uses existing lazy-load/cache/error guards, not a
  forecast mean/history refresh. Unit/UI tests mock external requests offline.

## Paler bands / inline NWE / EC-only defaults — 9 December

- **122 tests run:114 passed,8 skipped**. Browser verified EC-only checked
  cells, UK/NWE adjacent on row1, and Ireland alone on row4; four147px rows
  retain readable compact plots. Server restarted to apply current code.

- EC ENS alone is checked by default (matrix schema6), preserving previous
  working-day6z/0z + latest issue/latest0z rules. Other model rows stay available.
- Bands lightened to alpha .035/.07/.12 for P5–P95/P10–P90/P25–P75, edges .25.
  Quantiles, populations, model colours and P50 are unchanged.
- NWE now appears immediately right of UK as a normal grid card. Order:
  UK/NWE/Germany; France/Spain/Netherlands; Italy/Denmark/Belgium; Ireland.
  Ten cards use four rows; Ireland is the only fourth-row chart. NWE strict
  six-country aggregation, independent overlays and expansion are unchanged.

## Manual refresh only / wider current-date columns — 9 December

- **121 tests run:113 passed,8 skipped**. Browser verified Dec9 header96px
  wide over6z/0z (48px each); unavailable6z disabled,0z selected for EC/MAGMA.
  No12z/18z today without loaded data. Server restarted with manual-only load.

- Removed startup/browser-reload collection. App opens saved data; only the
  explicit refresh button fetches new means/history/countries. Tests assert
  zero collection calls on a new session and widget reruns, and saved-data
  retention after a failed manual refresh. Data caption shows retrieval time.
- Today's6z/0z are always rendered, disabled if unavailable.12z/18z appear when
  available. Current-day columns48px vs older36px widen its date header.
  Checked defaults and manual unticking rules are unchanged. The Advanced
  matrix also retains today's6z/0z placeholders.

## Expansion persistence / visible matrices / recent archive failures — 9 Dec

- Regression: **120 run,112 passed,8 skipped** (dated/exact member fixtures).
  New deterministic tests cover retaining fresh primary UK/NWE country values
  when archive discovery/forecast endpoints return HTTP500, exact-issue cache
  reuse with date reindexing/original timestamps, primary preference and no
  wrong-issue substitution or missing-tail fill.
- Diagnosed actual supplier HTTP500 for9Dec0z `/dtgs` and `/forecasts`; history
  previously hid8/9Dec after those requests failed, despite14 valid current0z
  values in the just-collected primary snapshot. Recovered verified exact-issue
  payloads into a new snapshot, preserving all originals. Dec6/7/8/9 now present;
  no supplier-only unavailable data fabricated. HTTP status is explicit in audit.
- Country expansion mode now survives component remounts via a per-tab session
  key and is cleared only by Close/Escape. Removed unrelated fullscreen-change
  resets; iframe height updates are deduplicated. Browser verified expanded UK
  with interactive legend survives a deliberate iframe reload.
- Restarted local server to load latest Python modules. Browser verified both
  matrices inside a766px viewport (forecast316–505px, Advanced538–676px), with
  Dec9/8/7/6 headers and EC/MAGMA9Dec0z +8Dec6z/0z defaults.
- Main heading now starts at80px, below Streamlit's60px fixed header. Summary
  heading also fully rendered. Snapshot/date settings are collapsed; selectors
  side-by-side; startup-failure status moved out of the sidebar to the loaded
  data caption. Long country source failures are in a collapsed audit block.
- Live-refresh failure remains honestly flagged (HTTP500, saved data not
  verified latest). No scheduled-report or sharing changes.

## Copyable summaries / startup refresh / compact country grid — 9 December

- Latest regression: **117 tests run, 109 passed, 8 skipped**. Skips are dated
  8-Dec or exact saved-member fixtures absent from the newly refreshed9-Dec
  snapshot; independent model/member/percentile fixture tests still execute.
- EC ENS/MAGMA-only defaults (selection version5), retaining prior working-day
  6z/0z + latest issue/latest0z rules. GFS op/ENS are available but unchecked.
- Sidebar Country view and Region/country view appear immediately below the
  refresh button. Initial app session automatically refreshes exact-date live
  means/history/countries once; reruns do not re-fetch. Tests cover success,
  sanitised failure, saved fallback and no retry loops.
- Both summary panels now have a rich clipboard component. HTML and plain
  text share source rows; inline bold and coloured arrows survive rich paste.
  Browser verified Copy summary reports Copied with formatting, preserving
  the dated heading. Plain destinations inherently cannot preserve styling.
- NWE remains above the grid in a collapsed expandable aggregate chart.
  Nine countries form a viewport-sized3×3 grid, inline flags/titles, no default
  legends. Missing-source notices remain in card warning tooltips/source audit.
- Browser verified9 cards and all legends hidden; expanding UK shows a large
  chart and its interactive legend, closing restores hidden legends. Guarded
  identical component renders preserve expansion on Streamlit height updates.
- At a766px viewport, grid top246.8px/bottom749.8px: all3 rows visible without
  scrolling. New local Plotly component uses the installed Plotly bundle, not
  an external CDN. No Streamlit exceptions or browser console errors observed.
- All changes are local to the wind-only app; scheduled PDF workflow unchanged.

## Dated EC summary heading and direction arrows — 8 December

- **110 tests passed**. Both summary panels show EC ENS summary: Wind update
  — selected EC date/run, versus actual reference date/run(s). Mixed reference
  sources are listed explicitly; a missing reference is labelled unavailable. A newer
  non-EC model run cannot incorrectly relabel the EC summary.
- Summary dots replaced with green ↑ / red ↓ / grey → for positive/negative/
  unchanged deltas. Values, signs and reference calculations are unchanged.
- Browser verified both headings at 8Dec6z versus 8Dec0z +7Dec0z, red/green
  arrows in summary lines and no Streamlit exceptions.

## Add latest 0z to defaults — 8 December

- **106 tests passed**. EC ENS/MAGMA/GFS op default to previous working day's
  6z/0z plus each model's latest available issue AND latest available 0z.
  Duplicate cells collapse naturally; missing 0z for one model does not affect
  another model's defaults. GFS ENS and advanced overlays remain off initially.
- Selection version migrates existing sessions once. Manual unticking remains
  respected afterward; no automatic supporting-run selection was restored.

## Corrected defaults: reference 6z/0z + latest — 8 December

- **105 tests passed**. Defaults now select previous working day's 6z and 0z,
  plus the latest available issue independently for EC ENS, MAGMA and GFS op.
  GFS ENS stays unchecked. Latest may be 0z/6z/12z/18z; it never replaces the
  two reference-day selections. Missing reference hours remain unchecked.
- Tests include Monday/Friday fixture, different model latest issues, a latest
  12z, missing reference6z, single/missing model coverage and manual unticking.
  Live sessions apply corrected defaults once; reruns respect subsequent picks.

## Independent 6z and 0z advanced overlays — 8 December

- **103 tests passed**. Removed automatic 0z supporting tails from members,
  bands and P50. Selecting 6z only shows its actual coverage even with a 0z
  mean checked. Selecting 0z only shows its own full horizon. Both Advanced
  cells selected renders both independently, without altering either series.
- Tests cover EC/GFS ensembles across UK/NWE/Germany, both/individual picks,
  missing interior data and forecast deselection. No handover endpoints or
  foreign-run member values are added. Data snapshots remain unchanged.
- Automatic member requests now target Advanced picks only; app test confirms
  6z selection does not fetch 0z members merely because the 0z mean is checked.
- Tenor/summary qualified reference/tail calculations are unchanged; this
  change applies only to advanced member/percentile/P50 line overlays.

## Latest + previous default model runs — 8 December

- **102 tests passed**. Initial/reset defaults select the two newest available
  issue cells independently for EC ENS, MAGMA and GFS op. GFS ENS is unchecked.
  Tests include different per-model availability and single/missing-run cases.
- Browser verified six checked forecast cells: EC ENS/MAGMA/GFS op each at
  8Dec6z and8Dec0z. No GFS ENS cells checked. Active sessions migrate once to
  the requested defaults; subsequent manual unticking remains authoritative.
- Advanced overlay toggles and removal of automatic support-run selection
  are unchanged. Extra tail/reference dates still require manual selection.

## Visible advanced controls / weekend tenors / Countries text — 8 December

- **100 tests passed**. Advanced toggles are always visible, in order
  Percentile bands → P50 median → Members, disabled without an Advanced cell.
  They remain off by default. Band choices are disabled without an eligible
  selection or while bands are off; off controls make no member requests.
- Weekend tenor buckets in revisions and levels use the daily weekend fill
  (#f1f3f5, opacity1) on white. Combined charts preserve the shading on x2/y2
  domain only; daily calendar redraws leave those tenor shapes intact.
- Browser verified toggle order/off/disabled states and both regions' weekend
  revision and levels shading, with no Streamlit exceptions.
- Removed the three requested Countries captions (order/basket introduction,
  supplement retrieval timestamp and interactive-legend/fullscreen guidance).
  Country order, chart sizes, missing-data handling and source audits unchanged.

## Advanced display toggles / pale member curves — 8 December

- **98 tests passed**. Renamed matrix to Advanced × forecast runs. Selecting
  a cell reveals Members, Percentile bands and P50 median toggles, all off by
  default. Each is independent; adding cells preserves display preferences.
- Existing auto-enabled overlay settings migrate to off once. Member data
  loading is deferred while all three controls are off. Members still includes
  all audited members plus available control, with no individual picker.
- Member curves now use pale blue/purple at .35 opacity and .8px width;
  control is lighter too. Main forecast, band and P50 colours are unchanged.
- App tests verify no loading/overlays while off, P50-only, bands and members
  independently, control inclusion, and lighter member trace properties.

## Remove automatic 0z support selection — 8 December

- **96 tests passed**. Removed active forecast-anchor support auto-selection
  and the support-date additions from member selection. Unticking today's 0z
  now leaves exactly the requested forecast cells, including after reruns;
  an older 6z becoming the anchor cannot silently enable D-2 0z.
- A members checkbox still enables its exact matching forecast cell only.
  Existing defaults are unchanged. Supporting 0z tails/references are used
  only if explicitly checked; missing support is not substituted or filled.

## All-members checkbox matrix — 8 December

- **94 tests passed**. Each model/date/run member cell is now one checkbox
  selecting all audited perturbed members and control where supplied, with no
  individual-member picker. Nothing selected by default. Every newly checked
  cell enables P50 and restores all three percentile bands automatically.
- Selection stores the exact model/run intent and expands against its latest
  audit after loading, including new member IDs/control. Forecast deselection
  clears the corresponding member run; other model/runs remain independent.
- Browser checked EC ENS8Dec0z: sidebar confirms all50 perturbed members plus
  control. Control remains excluded from percentile calculations.

## Exact-run members / compact Comparison / ordered Countries — 8 December

- **92 tests passed**. Member picks use exact model/issue/member keys, start
  empty, enable their forecast cell and automatically add P50/three bands.
  Tests cover stale events, unavailable cells, independent issue memberships,
  deselection, activation from an empty forecast matrix and labelled 0z tails.
- Browser checked EC8Dec6z member1 and EC8Dec0z member3 independently: correct
  curves, full 0z bands, actual 6z bands and member1's labelled supporting tail;
  no duplicate supporting-tail bands with explicit full 0z overlays.
- Comparison browser verified four figures: 560px combined Daily/revisions
  and 360px levels in each frame. Date/category axes remain distinct; calendar
  overlays are restricted to the daily subplot. Both panels share fullscreen.
- Countries browser verified ten cards in order: NWE, UK, Germany, France,
  Spain, Netherlands, Italy, Denmark, Belgium, Ireland. Every card retains its
  440px chart; NWE remains strictly IE/FR/DE/NL/BE/DK. No browser errors or
  Streamlit exceptions in the checked views. No scheduled-delivery changes.

## Sunday/Monday member handover display gap — 8 December

- **82 tests passed**. Daily-centre traces now extend each run's own last/first
  valid daily value to the shared half-bucket boundary. Raw source arrays and
  quantitative calculations remain unchanged. Actual missing/interior dates
  are not bridged; source-specific hover metadata is duplicated appropriately.
- Saved data verified 6z members through Sunday13 and 0z members through the
  longer horizon for EC/GFS. Browser confirmed both models' P10–P90 6z traces
  end exactly where their labelled 0z-tail traces begin, with no horizontal gap.
  The visual boundary uses existing daily-centre axis convention; not presented
  as new subdaily model output. Member/control/median traces use the same fix.
- No browser exceptions in the checked view. No forecast/API refresh.

## Hide wholly unavailable run columns — 8 December

- **81 tests** include per-date dynamic cycle lists, hiding a wholly missing
  6z/0z, retaining a cycle with any available model and disabling missing cells,
  plus omission of empty dates. Checked cells/calculation policy unchanged.
- Browser verified Dec8 header spans only **6z/0z** (2 columns), Dec7/6/5 each
  spans all four hours. No Dec8 18z/12z checkboxes rendered. 14 run columns total.

## Combined model/run matrix / own model anchors / member 0z tail — 8 December

- **80 tests passed**, including grouped header/hour order, exact cell filtering,
  disabled/future cells, stale/invalid event rejection, model-specific support
  cells, independent model anchors and missing-data handling.
- Browser verified live matrix: four model rows, Dec8/7/6/5 grouped headers,
  18z/12z/6z/0z subheaders, 12 default checked cells, unavailable cells disabled.
  Clicking ONLY EC8Dec6z changed EC comparisons/lines to 6z while MAGMA/GFS
  stayed at 0z. Clicking GFS ENS6z separately changed just that model.
- Browser verified EC50-member and GFS30-member bands for indices0–4 on 6z,
  indices5–13 from same-day0z with **0z tail, not 6z** labels, all three ranges
  in both segments. Individual curves use the same source masks; unit tests
  reject interior fill and unchecked 0z-tail rendering. Separate legend groups.
- Member settings are immediately below the member switches; auto-load fetches
  each model's main and selected 0z-tail issue as needed. No separate run lists.
- No browser exceptions/console errors. Existing raw snapshots and original
  retrieval times unchanged; matrix frontend receives no credentials/forecasts.

## Auto-load toggles below models / AIFS access probe — 8 December

- **78 tests** cover independent EC/GFS member toggles before run switches,
  automatic missing-member loading, cache reuse, per-model/issue deduplication,
  sanitised failures and off/on retry. No Load members buttons remain.
- Browser verified model switch order followed immediately by EC ENS members
  and GFS ENS members. Enabling EC fetched missing 0z country members in about
  7 seconds without a button, then enabling GFS reused cached members. Both
  overlay types displayed together; no exceptions/console errors.
- MetDesk catalogue lists AIFS deterministic/ensemble; exact `/issues` checks
  for `ecaifs` and `ecaifsens` returned **401**, while `eceps` worked with the
  same credential. AIFS is listed, not currently authorised/usable. No app model
  added or credential details stored. Probe summaries retained in local data.

## GFS ENS fourth-model integration — 8 December

- **73 tests** cover mean-vs-control parsing, GFS ENS/EC member-store and mean
  isolation, separate purple/green colours, old-snapshot empty placeholders,
  model-specific percentile overlays with EC disabled, and global filtering
  across both country/regional views. One older EC0z saved-member regression
  fixture is absent from the newest file and is skipped.
- Live exact-history GFS ENS means loaded for nine countries, no mean-fetch
  warnings. Member queries for **8-Dec0z and 6z** succeeded, no member warnings.
  GFS op remained separate and unchanged; scheduled PDF workflow untouched.
- 6z: 30 varying members + control, 70 zero-filled extra labels excluded by
  explicit mean-consistency check across **45 country/date pairs**, max residual
  **0.001702 GW / 0.0168%**. 0z: **126 pairs**, max **0.003789 GW / 0.0405%**.
  Retained raw source responses and qualified subset labels/warnings.
- Browser verified GFS ENS switch on, purple historical/current lines and
  tenor bars in both frames, independent three percentile bands/P50 labelled
  **GFS ENS · 08_0z … (30-member subset)**. No console errors/exceptions.

## Selected 6z / same-day0z tail with prior-day0z baseline — 8 December

- **68 tests** cover current-source/reference-source arrays, complete longer
  tenor calculations, 6z-covered vs 0z-backed days, no 0z-minus-itself zero
  delta, no missing-interior fills, and support toggles enabled once but
  respecting later deselection. One unrelated saved-member regression skipped
  because that older exact member snapshot is absent in the newest file.
- Browser selected 8-Dec6z and verified supporting 8-Dec0z and 7-Dec0z remain
  visibly on. Wk+1 and WE+1 retain earlier 8-Dec0z vs 7-Dec0z deltas, clearly
  labelled **not a 6z update**, for UK and NWE. Actual short-horizon days compare
  8-Dec6z vs 8-Dec0z. No browser exceptions/console errors.
- Per-product hover customdata includes both current and reference issue mixes;
  daily source audit marks 0z-backed tails explicitly. Raw daily line horizons
  remain unchanged and accurately labelled.

## Individual chart legends / nested quantiles / pale weekends — 8 December

- **64 tests** include three nested P5–P95/P10–P90/P25–P75 bands from the same
  audited population, P50 median, explicit selected-band filtering, white
  working-day and pale #f1f3f5 weekend backgrounds, and all nine local legends.
- Browser verified nine country legends on, shared legend removed, all three
  bands and median present in every country on the saved 8-Dec0z member issue.
  Existing 50-member subset inference/warning retained, no new data fabricated.
- Opened a country chart Fullscreen and verified its legend stayed visible
  (14 legend entries, 888px plot width in the test window), then closed it.
- No browser exceptions/console errors in verified views. No API refresh.

## Shared country legend / zero-filled member-label check — 8 December

- **62 tests passed**, including shared legend deduplication, nine suppressed
  per-chart legends, actual percentile bounds as lines, control labelling,
  multi-country mean consistency and refusal to silently drop a genuine zero
  that belongs in the supplier mean. Full audit surfaced in Source audit.
- Saved 8-Dec0z actual member payload: 100 labels, 51–100 all zero across
  nine countries × 14 dates. Remaining 50 plus control match the separately
  saved country means within explicit 0.05%+rounding tolerance across **126**
  pairs; max difference **0.002677843 GW / 0.0160434%**. Qualified subset inference,
  not exact equality or independently confirmed supplier ensemble-size metadata.
- Browser verified one shared top legend, no chart-specific legends in all
  nine country panels, and explicit P10 lower / P90 upper hover. UK first day
  now has P10 **14.94632** / P90 **18.841034 GW**, not an artificial zero floor.
  Both edges are lines without default markers. No browser exceptions/errors.
- Original raw data/mean timestamps retained. Member-load button renamed and
  explained; cached-member reuse no longer fabricates a fresh retrieval time.

## Independent right-hand region/country selector — 8 December

- **59 tests passed**. Right dropdown defaults NWE and includes all nine
  countries; Italy selection uses IT forecasts, removes the six NWE flags,
  and works with Italy also selected on the left. Returning to NWE restores
  all six basket flags. Chart keys remain unique by frame position.
- Browser verified Italy title/flag and zero NWE basket flag images in country
  mode, then restored NWE/default flags. No console errors.

## Country dropdown above paired frames — 8 December

- 58 tests passed after moving Country view above both frames.
- Browser verified selector is outside either frame. Left/right frame,
  heading and summary top coordinates match; all three plot tops match exactly
  (daily, tenor revisions, tenor levels) in the verified view. No console errors.

## Nine-country selector / 3×3 daily tab — 8 December

- **58 tests passed**: nine-country population, immutable six-country NWE,
  country-specific means/norms/member curves, selected runs/models, missing
  country data not substituted, flag assets, and Streamlit Spain selection.
- Live MetDesk probe returned complete 14-day EC 0z wind for ES and IT. Extra
  model/cycle country runs and norms saved **12:07:31 UTC**, with zero extension
  warnings. Original regional snapshot/issue/retrieval times preserved.
- Browser verified six NWE title flags IE/FR/DE/NL/BE/DK and a nine-option left
  country selector. Selecting Spain changed the summary/charts to Spain's own
  values (first 8-Dec0z forecast 7.77849 GW), NWE title/scope unchanged.
- Countries tab browser-confirmed **nine visible daily charts** in three equal
  rows/columns: UK/IE/FR, DE/NL/BE, DK/ES/IT, each with its country flag.
- No browser exceptions/console errors in verified views. Supplemental country
  retrieval times displayed separately; member missing-coverage explicitly noted.

## Shared global model filter / compact legends — 8 December

- **51 tests passed**, including disabling each model and verifying it is
  absent from every visible chart, consistent short series labels/full-date
  hover, fixed-size unclipped delta labels and sufficient y-axis headroom.
- Browser verified exactly one switch each for EC ENS, MAGMA and GFS op;
  turning MAGMA off removed it from all six charts, then restoring it returned
  the model. Shared run selection was retained.
- Legends verified `MAGMA · 08_0z` and `EC ENS · 08_0z − 07_6z / 07_0z`,
  without EC-after-MAGMA, year/month or `(by day)`. Hover retains full issues
  and explicit product/reference dates. No browser exceptions/console errors.
- User's final sentence about disappearing deltas was truncated; axis padding
  and text clipping improved, but the exact additional selection case needs
  the user's clarification if it persists.

## Shared selected-run toggles / model-colour revisions — 8 December

- **49 tests** include exactly one switch per issue, active current0z and
  prior-day0z/6z, reactivity when disabling a run, latest-selected inference,
  and matching per-model colours across level/revision traces.
- Reference / Comparison controls now select models only; the shared run list
  eliminates duplicate switches that previously looked off in one section
  while the same issue remained active in the other.
- Revisions now model-coloured (EC blue, MAGMA orange, GFS green), overriding
  the preceding green/red-by-sign bar preference. Numerical sign and summary
  dots remain directional. Reference-day fallback arithmetic unchanged.

## Latest-selected / daily-reference fallback correction — 8 December

- **48 tests passed**. Added selected-run-only current issue, daily 6z→0z
  fallback for each model, identical UK/NWE date selection, changing selected
  runs in the UI, absent auxiliaries, no filling current gaps, and single-run
  levels with unavailable revisions.
- Defaults now current0z + prior-working-day6z/0z for all three models. The
  newest selected issue, not newest available/stale selector, controls all
  charts/calculations. Model/run selections apply from either control section.
- Browser verified three nonempty revision traces in BOTH regional charts:
  EC ENS, MAGMA and GFS op. No unused grouped-bar trace when a model truly lacks
  reference data. UK Bal-Wk deltas: EC **+0.546010**, MAGMA **+0.842678**, GFS op
  **+0.895728 GW**, over the verified 4d6z+1d0z reference.
- Browser hover and daily audit show exact prior cycle counts for every tenor;
  Wk+1/WE+1 remain 0z-only, weekend mixes Sat6z/Sun0z. Latest current data beyond
  old coverage remains unavailable for revision, never zero or extrapolated.
- Reference and comparison bars use the same daily-plan dates as summaries,
  revision bars and matrix. No data refresh was performed for this logic edit;
  original snapshot/issue/retrieval timestamps are unchanged.
- No browser exceptions or console errors in the verified active view.

## Short revision ticks / legend spacing — 8 December

- **40 tests passed**. Revision ticks verified as `Bal-Wk 09-13`, without month;
  actual dates remain unchanged in hover/CSV/snapshots.
- Browser verified both **Daily** headings, historical line width 2px versus
  latest 3.8px, 11px legends, and tenor-level legends at y=-0.32 with 150px
  bottom margin and 430px chart height to separate series from x-axis labels.

## Compact five-tenor summaries / new reference defaults — 8 December

- **39 tests passed**. Added previous-working-day 0z+6z defaults, Friday on
  Monday, 6z→same-day0z-only, selected run/model inclusion, five bold summary
  tenors and green/red bar colors using unrounded sign.
- Browser verified compact UK and NWE five-line summaries with bold tenor /
  movement spans. Wk+2 covers **21 Dec only**, explicitly partial (prior 0z
  reference ends there); no full-week mean inferred.
- Active daily series are **7-Dec0z, 7-Dec6z, 8-Dec0z** plus separately labelled
  seasonal norm, exactly matching default toggles. Summary/bar baseline remains
  selected 7-Dec0z; other selected reference curves do not silently blend it.
- Browser verified positive/negative revision marker arrays green/red; legend
  font 10px, x-axis 10px, background products 11/10px. Scope/header reference
  details appear below charts; no browser console errors.

## Regional summary / source-details placement — 8 December

- **36 tests** include summary order/wording, the dated reference, independent
  UK/NWE arithmetic and unchanged selected-pair long-tenor coverage.
- Browser verified aligned summary frames: UK Bal-Wk 12.5 GW up 0.4 vs Mon
  7-Dec0z; NWE 53.0 GW up 3.4 on identical dates/reference. Both include Wk+1
  and WE+1 with correct regional figures.
- Source timing table, alignment/retrieval notes, selected-run count and
  selected-series breakdown appear below charts in Run timing & sources,
  not above the regional summaries. No snapshot/API refresh for this edit.

## Selected-pair / refresh regression correction — 8 December 2026

- **35 tests passed**. Added explicit refresh resets, stale-headline/old-date
  cleanup, current0z/previous0z Wk+1+WE+1 coverage and UI chart-order regression.
- Fresh wind-only MetDesk snapshot: report **2026-12-08**, history saved
  **08:24:03 UTC**, zero history warnings. Default comparison `2026-12-08_0z`
  vs `2026-12-07_0z`; current 6z was not available, no older 6z substituted.
- Browser verified Wk+1 and WE+1 in both the EC summary and both regions'
  tenor-revision category arrays. Only 7-Dec0z and 8-Dec0z appear in active
  series, no unselected 5-Dec run.
- Both framed region backgrounds/borders identical (`rgb(248,251,255)` and
  `rgb(147,197,253)`), ordered daily lines / tenor revisions / tenor levels.
- No optional desk policy in the active app: no hidden reference-cycle
  selection, no horizon stitching for explicit run pairs. Scheduled PDF
  rules/delivery are separate and unchanged by the app fix.
- Scheduled 8-Dec 0z PDF privately delivered, independently marked only after
  confirmed Slack success; no app/PPA mixing.

## Reference / Comparison and framed region update

- **32 tests** cover combined run-ID toggles in independent Reference and
  Comparison sections, model intersection required for same-model revisions,
  actual 0z/6z desk series labels, both latest 0z/6z line widths, and the
  0z-only case when the report-day 6z is missing.
- No issue-date multiselect, standalone weather-cycle/calendar switches,
  bar-values toggle or regional direction-alert prose in the active view.
- Calendar week/weekend labels have the same y-position (0.97), with weekday
  placement/line breaks to separate week and weekend labels.
- UK and EU SVG assets parsed successfully; browser verified all four header/
  region flag images loaded and both keyed framed containers present.
- Browser verified actual desk bar labels `2026-12-07_6z (0z tail)` and
  `2026-12-07_0z`, not generic current/reference, and thick 3.8px report-day
  0z/6z lines versus thin 1.2px historical lines. No browser console errors.
- Shared top retrieval reference preserves distinct desk/history timings;
  individual query times and canonical ISO source identifiers remain in the
  downloadable JSON/audit, not repeated in the top model table.

## Merged Comparison / four-cycle history update

- **25 tests passed**, including live-UI simulations of historical 12z/18z
  selection, merged tab names, stacked model controls, bar-values always on,
  member overlays restricted to selected EC line charts, and next-day MAGMA
  alignment for an 18z initialization.
- Verified live multi-day history: **14 available runs across 4–7 Dec**,
  all four cycle types. Three prior calendar dates plus today's available runs;
  no unpublished current 12z/18z is substituted. Two failed country requests
  were recovered by one targeted retry; remaining history warnings **zero**.
- Direct ENS completion schedule was retrieved from ECMWF: 00z 07:40,
  06z 13:04, 12z 19:40, 18z next-day 01:04 UTC for this retrieval. Used as
  approximate pairing evidence, not asserted MetDesk publication times.
- Top timestamp table distinguishes EC/GFS initializations, paired MAGMA
  archive, and actual snapshot/history query times. Original mean retrieval
  remains separate from history collection/recovery times.
- Active entrypoint is `app.py` → `comparison_app.py`; former `legacy_app.py`
  is not running. Comparison, Models & revisions, Daily data, Source audit.
- Browser loaded the merged Comparison view with no console errors.

## Paired model/member update

- **19 tests passed**, including multi-model/member controls, same-product date
  plans, missing auxiliary coverage, member duplicates/strict six-country sums,
  and idempotent ISO-week/weekend chart backgrounds.
- MetDesk member retrieval **15:21:15 UTC**, original mean snapshot retrieval
  preserved at **14:46:32 UTC**. All four requested exact slots (t00/t06/y00/y06)
  returned **100 perturbed members plus control** for both UK and NWE, with no
  member-fetch warnings. IDs are dynamically discovered, not hardcoded.
- Browser confirmed six detail charts: UK left/NWE right for tenor levels,
  tenor revisions and daily levels. EC/MAGMA/GFS toggles, reference/bar-value
  toggles, optional EC band/individual members, and shared product dates.
- Daily charts confirmed background labels Wk-50 (ongoing), WE-50,
  Wk-51 (Wk+1), WE-51 (WE+1), Wk-52 (Wk+2), plus two darker weekend bands.
- ECMWF weather-skills repository reviewed, not installed: raw ECMWF ensemble
  meteorology is not silently substituted for MetDesk wind-generation members.

- Live MetDesk wind refresh succeeded: original retrieval **14:46:32 UTC**,
  exact EC ENS **2026-12-07 06z** available; no collection warnings.
- Saved separate allowlisted wind-only snapshot in `data/`; original trading
  reports and scheduled Slack delivery state were not modified by the app.
- **12 offline tests passed** using the isolated virtual environment: 10 data/
  reference/credential-safety tests and 2 Streamlit interface/refresh tests.
- Browser verified at **http://127.0.0.1:8501/**: overview, live snapshot date,
  original retrieval time, 5-day 6z coverage, covered Wk+1/earlier-0z labels,
  UK-to-NWE region selection, and seasonal-norm/model lines.
- No browser console errors in the tested views.
- Server bound to **127.0.0.1**, not a public/LAN address. No credentials in
  browser fields, snapshot exports or source. No PPA inputs in app snapshots.

Installed/tested direct dependencies: Streamlit 1.68.0, Plotly 6.9.0,
pandas 3.1.2, BeautifulSoup 4.15.0, tzdata 2026.6; Python 3.13 virtual env.

The app still uses the local existing MetDesk engine. Public/team deployment,
independent seasonal-norm averaging years and PPA integration are not included.
