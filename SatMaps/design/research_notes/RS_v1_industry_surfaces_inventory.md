# RS_v1_industry_surfaces_inventory — every industry / themes / heat surface in the V1 (legacy) SatMaps desk

Read-only code inventory, 2026-09-21. Sources: `design/build/desk.html` (the built single-file desk) and the
prototype sources it inlines (`design/prototype/**`), plus `tools/` builders and `design/build/manifest.json`.
No recommendations here — pairing doc for the orchestrator's visual pass.

Artifact facts (this session):
- `design/build/desk.html` — 1,663,297 bytes, sha256 `1143eefe8fa9857d4264af0c683e32622731c79e3b2d68f47216c46c0c1c4e69`
  (equals `manifest.json.output_sha256`; the same bytes are also at `design/build/desk_2026-09-21.html`).
- Sources: `rts_game.js` 3,655 lines; `rts_atlas.js` 676; `rts_game.html` 380; `rts_app.css` 1,676;
  `modules/desk_p0.js` 674; `modules/desk_chrome.js` 451; `modules/desk_analytics.js` 619;
  `modules/desk_events.js` 659; `modules/desk_gameplay.js` 1,760; `rts_data.js` 5 (payload on line 5);
  `rts_metrics.js` 4; `rts_events.js` 3; `rts_histories.js` 3; `rts_intraday.js` 8; `rts_tokens.css` 245.
- `desk.html` grep-confirmed to ship the markers below (counts: `th-leader` 10, `th-matrix` 2, `data-matrix-row` 1,
  `theme-strip` 5, `data-theme-search` 2, `data-leaders` 1, `rank-board` 4, `map-wrap` 9, `lens-switch` 6,
  `weather-layer` 5, `c-sym|sub-industry` column header 1, `th-chip` 0).

---

## 1. SURFACES (S01–S23)

### S01 — Themes screen shell (`#screen-map`)
- Nav tab: `rts_game.html:84` → `<button … data-screen="map" …>Themes</button>`; route key `2`
  (`rts_game.js:179` `ROUTES = ['stack','map','dossier','quadrant','guru','intraday','events','dispatch']`,
  digit handler `rts_game.js:3418`); panel `rts_game.html:187-262`,
  `data-dominant-task="theme geography context"`.
- Layout: two columns `.map-grid` (`rts_app.css:349`), left `THEMES <span class="hint">sectors</span>` block,
  right `CARD` inspector (`rts_game.html:222-225`), then a Compare dock (`:228-235`, CSS-hidden, see S12/S16)
  and the Candidate list (`:237-261`, CSS-hidden).
- Header lens switch (`rts_game.html:191-194`): verbatim buttons `isometric` / `plate`, titles
  "Isometric toy-table: extruded platforms on an affine-projected plane" / "The flat engraved plate";
  `aria-pressed` synced in `rts_game.js:2223-2225` and `:3147-3152`.
- Body order inside the left column: `#crumbs` (`:197`), `.trailbar` filter trail (`:198-202`, hidden by CSS),
  `#theme-heat` (`:203-204`, `aria-label="Sub-industry strength heatmap"`), `.map-wrap` + `#atlas`
  (`:205-209`, `aria-label` "Theme territories. Each territory is an industry; its area is cohort weight and
  its hatch density is relative strength. Each node is a stock."), legend (`:210-218`).
- Legend verbatim: `RS63 percentile` (5 swatches `.sw.ramp1…ramp5`), `area ∝ cohort weight`,
  `hatch density ∝ strength`, `ineligible`, `no observation`, `unscouted / fog`, plus `#map-note`.
- Shipped state 2026-09-21: atlas VISIBLE (`rts_app.css:1391-1395`; `.map-wrap.atlas-keep` rule kept as no-op,
  1×1 sr-only class no longer applied), legend restored `#screen-map .legend { display: flex }` (`:1399`),
  `.trailbar { display: none }` (`:1398`), `#screen-map .dock, #screen-map .candidate-list { display: none }`
  (`:1400`).

### S02 — The searched, grouped RS matrix (P0 "theme-heat")
Implementation: `modules/desk_p0.js:53-337`, called by `rts_game.js:2153-2157 renderThemeHeat()` (delegates to
`DeskP0.drawThemes()`, early-returns unless the map screen is visible — `desk_p0.js:143`).
- Tools row (52px): search input `data-theme-search`, `type="search"`, `aria-label="Search themes and constituents"`,
  `placeholder="search theme / symbol"` (`:180-192`) — re-focuses itself and restores the caret after every
  re-render (`:186-191`).
- Sort select `data-theme-sort`, `aria-label="Sort matrix rows by a real field"`, options verbatim
  `RS63 pp`, `name`, `constituents`, `turnover Cr` (`:194-204`); default `state.themeSort = 'rs'`, dir `-1`.
- Count line `data-matrix-count` (`:206-209`): `"N rows · M cells · G groups · filter \"q\""` or `"· all themes"`.
- Matching (`matches()`, `:78-84`): lowercased substring against sub-industry name, parent id, parent name and
  every member symbol; groups with zero surviving rows are dropped (`:155-157`).
- Values rendered: `rsText()` = `+NN` / `-NN` / `—` (`:86-89`), `rsLong()` = 1 decimal (`:125-128`).

### S03 — Named leader chips (6–8, never padded)
`desk_p0.js:149-153` (leaves sorted by `median_rs63_pp` desc, `.slice(0, 8)`), rendered `:212-229`.
- Buttons `.th-leader` with `data-leader` (name), `data-rs`, `data-tone`, `data-selected`; label
  `"<name trimmed to 13 chars + …> <+/-RS>"`; title `${name} · median RS63 ${rs} pp · ${n} constituents ·
  strongest of ${leaves.length} sub-industries tonight` (`:222-224`).
- Empty state (`:228`): `"no ranked sub-industry tonight — nothing is ranked on a missing value"`.
- `data-leaders` attribute carries the rendered count (harness reads `6..8`).

### S04 — Grouped matrix: sticky group labels, one 14px cell per constituent
`desk_p0.js:231-287`; CSS `rts_app.css:1431-1439` (`.th-matrix` box, `.th-grp` sticky top, `.th-grp-label` /
`.th-row-label` sticky left 180px, `.th-rs` `flex: 0 0 44px`, `.th-cells` gap 2px).
- `role="table"`, `aria-label="Sector grouped RS matrix: rows are sub-industries, one cell per constituent"`
  (`:234-235`).
- Group row: name + `+/-RS` (`:240`), plus `"N sub-industries"` (`:243`); row group is the industry territory.
- Sub-industry row (`:245-280`): `data-matrix-row=<sub id>`, `data-name`, `data-row-group`, `data-rs`,
  `data-selected`, `role="row"`, `tabindex="0"`, aria-label
  `"<name> in <parent>, median RS63 <rs> pp, <n> constituents. Click to select."`, sticky label + RS cell
  (`.th-rs[data-tone="5"]` paints the value in `--action`).
- Constituent cell `.th-cell` 14×14 px (`rts_app.css:1402-1409`), `data-cell=<symbol>`, `data-tone` = RS tone of
  `u.rs63_pctile` (tone 0 = no observation, fill `--ink-deep`), title = `"SYM · RS63 percentile X · industry"`
  (`:265-273`). Cells are unlabeled; cells carry no click handler of their own (a click bubbles to the row =
  select theme; CSS still gives them `cursor: pointer`, `rts_app.css:1403`).
- A sub-industry with an empty member list prints `"— no constituent in the frozen cohort"` (`:274`).
- Zero matches (`:283-286`): `"No theme matches \"q\". Nothing is substituted: the matrix shows only names that
  exist in the payload."`
- Sorting is *within* groups only (`:161-171`); the group order stays the payload order (territories pre-sorted
  by `median_rs63_pp` desc in the builder), so the sort select never reorders industries.

### S05 — Selection band, SHOW CONSTITUENTS, theme readout strip
`desk_p0.js:289-318`; CSS `.th-band/.th-sel/.th-show` `rts_app.css:1440-1443`.
- Selection text (`:293-295`): `"<name> · RS63 <rs> pp · <parent> · <n> constituents"` or, when nothing selected,
  `"no theme selected — click a row or a leader"`; `data-selection="true"`.
- Toggle button (`:299-311`) verbatim `HIDE CONSTITUENTS` / `SHOW CONSTITUENTS`, `aria-pressed`, title
  "Constituents are listed in the right rail, in rank order, with their RS63 percentile. They are never listed
  unasked."; hint text flips between `"constituents listed in the right rail →"` and
  `"<n> constituents held back until you ask (SHOW CONSTITUENTS)"`. Selecting a new theme resets
  `state.showConstituents = false` (`:135`).
- Readout strip `themeStrip()` (`:95-123`, `data-theme-strip`), four spans `.ts[data-ts=…]` with labels verbatim
  `names`, `med ADR`, `med rVol`, `ADRMAX exceed`: ADR in `%`, rVol with `×`, ADRMAX as `"k of n"`; the exceed
  tooltip cites `EXP-THRUST-ADRMAX-V1, EXPERIMENTAL`. Medians are computed in-place over the member units that
  exist in the frozen cohort (`med()`, `:98-103`); a missing value renders `—`.

### S06 — Five-swatch legend
`desk_p0.js:320-336`; CSS `.th-sw[data-tone]` `rts_app.css:1444-1450`. Bands declared in code
(`RS_BANDS`, `:25-31`, tone 5→1): `80+ pp`, `40–79 pp`, `10–39 pp`, `0–9 pp`, `below 0 pp`; title
`"RS63 <band> vs the frozen cohort"`. Trailing note (`:332-334`, `data-legend-note`):
`"unlabeled cells · one cell per constituent · <cells> of 32 cohort names in view · no invented breadth or rank"`.
Tone mapping `rsTone()` (`:33-38`): null/NaN → tone `'0'`.

### S07 — Theme rail inside the inspector (summary → constituents → CARD)
`rts_game.js:2162-2201 themeRail()`, mounted first by `renderInspector()` `:1369-1376`.
- Head: `"<name> · RS63 <rs> pp"`; kv rows verbatim `sector`, `median RS63 pp`, `constituents`,
  `turnover Cr`, `with setup` (`"k of n"`) (`:2169-2175`).
- With SHOW CONSTITUENTS on: heading `Constituents (n)` and a list of `li[data-constituent]` rows
  (symbol + `"<pctile> pctile"`), each click pins that symbol (`:2176-2195`).
- Held back: `"<n> constituents held back: press SHOW CONSTITUENTS on the Themes band to list them here.
  Nothing is listed unasked."` (`:2196-2199`).

### S08 — Territory inspector block (CARD rail)
`rts_game.js:1382-1414`. For the hovered/selected territory: `h3` name, sub line
`"<member_count> settlements · terrain <richness>/4 · scouting|selected"`, then kv `median RS63`,
`median RS63 pctile`, `turnover Cr`, `with setup`; a `why` line
`"height and hatch = terrain tier R/4, from the declared tiers in the payload. Richness tracks evidence, not
signal strength."`; if `sub_territories.length > 1` a drill button verbatim
`"open N sub-industries →"` (`data-drill`, `:1395-1400`); `Members (n)` list of `li[data-unit]` with
`"<pctile> pctile"`. At-rest state on Themes with a pinned name but no territory: `Scout a theme` /
`no territory or theme selected` / `"Click a territory on the map, or a leader chip in the matrix, to scope this
rail to it."` / `"pinned candidate: SYM — from tonight's hand. Press Enter for its dossier, or click its node."`,
tier disclosures forced closed (`:1428-1439`). Nothing pinned: `"Hover a territory to scout it, then a unit.
Click pins. Double-click opens the dossier. Right-click opens the command dial."` (`:1452`).

### S09 — The atlas (isometric / plate campaign map)
`rts_atlas.js` (whole file), rendered by `rts_game.js:2203-2237 renderMap()` into `#atlas`
(`window.RTSAtlas.render`, `rts_atlas.js:498-549`).
- Header contract (`rts_atlas.js:1-26`): territory AREA = cohort weight, HEIGHT + hatch density = strength;
  lens `'iso'` is an affine-projected toy table, `'plate'` the flat engraved plate; two levels, `industry` and
  the real sub-industry taxonomy one below.
- Layout = pinned vendored d3-hierarchy v3 `d3.treemapSquarify` (`:72-95`, `:204-237`); the ranking (not the
  library) owns position (`:216-235`); deterministic.
- Territory art per territory (`:285-310`): polygon top + two walls + rect + hatch polygon/group + contour +
  plateau edge + label + sub-label. Hatch density steps by richness (`:108-121`; `richness <= 1` = no hatch).
- Nodes (`:313-329`): `.node[data-unit]`, `data-evidence`, `data-terr`, `tabindex=0`, `role=button`,
  `aria-label` = `nodeLabel()` (`:261-269`, e.g. `"SYM, <industry>. RS63 percentile X, turnover Y crore."`).
- Node encodings (`:437-465`): radius from turnover `3.5 + 5.5*sqrt(adtv/60)` clamped to `[--node-min-r, 13]`
  (`rts_tokens.css:153-163`), fill = `rampVar(rs63_pctile)` → `--ramp-5 >90`, `-4 >65`, `-3 >40`, `-2 >15`,
  `-1`, else `--absent` (`:598-605`); fog ellipse drawn for evidence `fogged`/`thin` only (`:455-465`).
- Ramp tokens `rts_tokens.css:62-85`: `--ramp-1 #d8e4ea`, `--ramp-2 #a9c8d6`, `--ramp-3 #74a9c0`,
  `--ramp-4 #3d89a6`, `--ramp-5 #c98a00` (+ `--ramp-4-ink`, `--ramp-5-ink` for text pairs), hatch alphas
  `--hatch-1..4`.
- Labels (`:124-165`, `:381-492`): own text fits/ellipsis via `fitLabel`; per-territory sub-label
  `"+13.8pp · terrain 4/4"` or `"unknown · terrain N/4"`; settlement labels are culled — titles reserve their
  real advance (canvas `measureText`, cached per font) first, then names are offered largest-node-first and a
  colliding name is hidden (`:474-492`). `document.fonts.ready` drops the measure cache and re-runs the label
  pass (`:662-671`).
- Honest state rings (`rts_game.js:2216-2222` writes `data-honest` on `.node[data-unit]`;
  CSS `rts_app.css:1161-1164`): `young`/`locked`/`stale`/`null` → dashed rings in
  `--experimental`/`--hazard`/`--text-muted`/`--absent`.
- `#map-note` (`rts_game.js:2226-2231`): `"height & hatch = terrain strength · ranked at <session> · fog =
  unscouted / withheld · <n> settlements in <m> territories"` (`plate` lens drops the height clause).
- Animation contract (`rts_atlas.js:14-26`, `:552-589`): structural change = rebuild behind a short fade
  (`.map-wrap` underlays `rts_app.css:1072-1086` are positioned under the svg for tween perf); a pure
  re-ranking tweens rects + platform depths (`--motion-medium`, default 420ms) while radius/colour snap;
  identity-set `structKey` (`:239-247`, lens|level|drill|territory ids|`symbol@territory`) prevents an
  unnecessary rebuild on re-rank; `ctx.animate === false` or a zero motion token snaps (`:540-546`).
- `RTSAtlas.update()` (`:638-643`) only sets `data-dim`/`data-focus`/`data-pin`/`data-spark`/`data-compare`
  classes (`:609-636`); published API incl. `nodeXY()` for the drag ghost (`:673-675`).

### S10 — Map pointer + keyboard grammar
`rts_game.js:3232-3303` (pointer) and `:3461-3489` (keyboard).
- Hover territory = scouting preview only (`state.hoverTerr`, `:3244-3249`; restores `state.focusTerr` on
  mouseout `:3255-3261`); hover a node schedules the scout card after `--hover-delay` (`:2785-2789`).
- Click territory = `toggleTerritory()` (`:3264-3271` → `:2277-2284`): sets `data-focus`, dims the rest
  (`.terr-g[data-dim]`, CSS `:481`), re-renders trail/list/inspector, announces `"selected <id>"` /
  `"cleared theme selection"`.
- Double-click territory = `openTerritory()` (`:3285-3290` → `:2286-2293`): drills when the territory has >1
  sub-territories, else announces `"no sub-industry breakdown below this territory"`.
- Click a node/row/table row pins that unit (`:3273-3281`), double-click opens the Name (dossier) screen
  (`:3291-3295`), right-click opens the command dial (`:3298-3303`).
- Keyboard: Enter on `.terr-g` = select, Shift+Enter = drill (`:3476-3483`); Enter on a node/row pins,
  Shift+Enter opens the dossier (`:3484-3489`); digits 1-8 select routes (`:3418-3420`); W/A/S commands, `[`/`]`
  turn stepping, E/G/I route keys (`:3398-3421`).

### S11 — Crumbs and drill-down
`rts_game.js:2239-2262 renderCrumbs()`, `drillTo()` `:2264-2273`. Root crumb verbatim
`all themes` (`data-crumb="root"`, `aria-current` when level=`industry`); drilled state shows
`› <territory name>` and `← back to all themes`; at root the hint is
`"double-click a territory to open its sub-industries"`. `drillTo` flips `state.level` between `industry` and
`sub`, clears `focusTerr`, stops playback, re-renders and announces
`"drilled into sub-industries of <name>"` / `"back to all themes"`. Level/drill are also hash params
(`?drill=`, `rts_game.js:2872+`).

### S12 — Filter trail (rendered but CSS-hidden)
`rts_game.js:2297-2324 renderTrail()`; markup `rts_game.html:198-202` (`.trailbar`, `#trail`, `#trail-count`);
`rts_app.css:411-423` styles it, `:1398` hides the whole bar ("The trailbar stays hidden (declutter)",
amendment `attr-satmaps-themes-fix-20260921-195`). Steps rendered: `universe` `"32 stored"`,
`themes` `"8 industries"` (or `theme` `"<name> → N sub-industries"` when drilled), `scouted`
`"<territory> · <members>"` when a territory is focused, `shown` `"<n> names"`; `#trail-count` =
`"cohort N of 32 · omitted M"`.

### S13 — Candidate list table with a `sub-industry` column (rendered but CSS-hidden)
Markup `rts_game.html:237-261` (inside `#screen-map`), renderer `rts_game.js:2327-2397`, CSS `:427-437`,
hidden by `rts_app.css:1400`. Header sort buttons verbatim: `symbol`, `sub-industry`, `verdict`, `RS63 pp`,
`RS63 pctile`, `rVol`, `turnover Cr`, `to pivot %`, `evidence`, and a static `family` column; heading hint
`"the precise list behind the map · click a row to pin, double-click for the dossier"`; `#list-count` =
`"N rows · sorted by <key> ↓"`. Rows: `td.c-sym`, `td.c-sub` (em dash + `NULL_REASON` title when missing),
verdict, five numeric cells (with per-field null reasons), `data-evidence`, family cell with
`EXP-FAMILY-RULE-V1` tooltip; `aria-label="SYM, <sub_industry>, <verdict>"`; `data-member="true"` when the row
belongs to the focused territory (`:2356`). Sort state `state.sortKey` default `rs63_pctile`, `sortDir -1`
(`rts_game.js:89-90`); nulls always sort last (`:2343-2347`).

### S14 — TAPE theme-rank board on Tonight (the industry heat strip outside the Themes screen)
Markup `rts_game.html:131-141`: `#desk-board` `aria-label="Tape, breadth, theme ranks from tonight's payload"`,
heading `TAPE`, `<ol class="rank-board" id="rank-board">`. Renderer `modules/desk_chrome.js:162-226`
(`renderDeskBoard()`, called from `renderChrome()` `:98`).
- Rows: `D.territories` sorted by `median_rs63_pp` desc, `slice(0, 8)` — i.e. every industry in the frozen
  cohort (8 of 332).
- Each `li.rank-row` (`data-rank`, `data-richness`): zero-padded rank `01`…`08`, name truncated past 18 chars
  to 16 + `…`, a 4-cell richness bar (`i.rb-cell[data-on=true|false]`, CSS `rts_app.css:1385-1390`, filled in
  `--evidence`), and the median RS63 in pp with an explicit `+` sign (`—` when null).
- Tooltip `rankTitle()` (`desk_chrome.js:152-160`): `"med ADR <x>% · med rVol <y>× · <k> of <m> member units
  in the frozen cohort · medians only, no verdict"` — deliberately no visible new numbers.

### S15 — FILE pillar ladder, pillar 2 = "Theme"
`rts_game.js:827-866` renders six `.pillar-row`s from `pillarAggregate()`
(`modules/desk_analytics.js:28-68`); pillar 2 (`desk_analytics.js:42-46`) verbatim label `Theme`, value
`"<lead> of <8> leading"`, note `"leading: <top-2 territory names>"`, `provenance: 'derived'`,
`coverage = lead.length`, `universe = territories.length`, `whyNotComparable: 'counted per territory, not per
candidate'`; `lead` = territories with `median_rs63_pp > 0` (`:32-33`). Pillar 2 is excluded from the
weakest-pillar rule (`WEAKEST_ELIGIBLE = [3,4,5]`, `:72-97`) with that reason printed in the weakest-pillar
sentence. Ladder footnote (`rts_game.js:864-866`): `"Environment is read from history/regime.parquet. Base,
theme, activity and trigger are computed from the frozen snapshot store. Risk is UNAVAILABLE…"`.

### S16 — Compare dock: shared-theme exposure line
`rts_game.js:2400-2435 renderDock()`. Empty slots verbatim `pin A — drag one unit onto another` / `pin B`;
filled slots show symbol + `uc-ind` industry and five kv rows (`RS63 pctile`, `RS63 pp`, `turnover Cr`,
`base depth %`, `rVol20`, `evidence`). Shared line (`:2427-2433`):
`"Shared theme exposure: both sit in <industry> — one correlated bet, not two"` or
`"<A> vs <B> — no shared territory"`, plus `"· same-date cursor: turn N (date)"`. The drag that fills it lives
on the stage (`:3388-3391`, sets `state.compare` then `setScreen('map')`). NOTE: the dock markup exists only on
Themes and `rts_app.css:1400` hides it, so since the 2026-09-21 themes-fix the compare UI is state-only (no
visible dock on any route).

### S17 — Industry columns/facts in the stock views
- Roster ticket (`Tonight` HAND): `rts_game.js:1104` appends `small` = `u.industry` under the symbol.
- Unit card / dossier head: `:1657` `span.uc-ind` = `u.industry`; inspector pinned line `:1441`
  `insp-sub` = `u.industry`.
- Dossier evidence support line `:1796-1797`: `"RS63 percentile <p> within <industry> (rank <r> of <N>)"`.
- Dispatch per-name T2 grid `:1955-1961`: fact key `industry_rank`, label verbatim `industry rank`, value
  `"<rank_within_industry> of <industry_universe_size>"`, null reason `"no rank in the source store"`.
- T2 field set `:188-195` (labels `RS20 pp`, `RS63 pp`, `RS20 pctile`, `RS63 pctile`, …, `to pivot %`) contains
  **no** industry/sub-industry column — the T2 grid is numeric only.
- Compare/dock head `:2413` `span.uc-ind` = `u.industry`.

### S18 — Events board EP ticket "theme" chip
`modules/desk_events.js:346-350`. Chip `span.ev-chip.et-theme[data-et="theme"]`; text
`"theme <theme_state|theme>"` or the fallback
`"theme — (no confirmed theme state at the export session)"`. Source `:265` =
`RTS_EVENTS.cohortLabels.by_symbol[sym]`. Store facts: `rts_events.js` `cohortLabels.theme_session =
'2026-09-08'`, `themes_count = 20`, `theme_session_basis` = `"theme memberships are knowable from 2026-09-05
(available_at, §87); newest nightly report session is 2026-09-08 — theme state as_of is the LATER of the two,
never backdated onto an earlier report session"`. Measured in this session: **0 of 32** `by_symbol` records
carry `theme_state` (keys are `cohort`, `degraded`, `depth_class`, `depth_pct`, `ep_input`, `notes`), so every
EP ticket in the shipped store renders the em-dash fallback. Adjacent chip on the same ticket: `cohort`
(`by.cohort || 'outside IPO-EP domain'`) `:336-344`.

### S19 — Intraday lane: declared "sector leading" gate only
`rts_intraday.js` fixture store: Spot Burst arms carry `"sector_leading": true` with the note
"host spec §3: high-ADR fast mover + sector leading (THRUST + ADR>=3% gates)" — declared, not computed; the
store's `named_absences` entry `NA-SECTOR-LEADING` states it verbatim: `"declared in the fixture arm, not
computed here: the EOD payload that carries sector leadership is not part of this lane"`. The lane itself has
no industry/theme surface (`modules/desk_intraday.js` has zero industry/theme references).

### S20 — Dispatch letter: theme focus + industry rank sentences
Builder `tools/build_rts_data.py:492-539` (`dispatch_sentences`): headline
`"Tonight: <REGIME> tape, <substate>. Focus: <top-2 territories by median_rs63_pp>|unknown. Watch: … Plan:
sizing withheld — no approved risk policy."`; per-name line `"<SYM> sits +x.xx% from its pivot at Rs<hi>;
activity <r>× normal; industry rank <r> of <N>."`. Rendered on the Journal screen
(`rts_game.js:1867-1983`, incl. `TELEX · <headline>` on the TAPE board via `desk_chrome.js:229-232`).

### S21 — Weather chrome (regime weather, not sector weather)
`modules/desk_chrome.js:24-29`: `data-weather` on `<body>` and `#weather`, text
`"overcast BEAR" | "clear BULL" | "haze CHOP"`, CSS glyph `rts_app.css:89` (`--ramp-5` when clear). `#weather-layer`
inside `.map-wrap` (`rts_game.html:208`) is `aria-hidden="true"` and receives no JS writes — an empty decorative
slot.

### S22 — Dead / unreachable industry surface: the 6-stage "Screening Funnel"
`modules/desk_gameplay.js:218-280 renderFunnel()` writes to `#funnel-stages`, which does **not exist** in
`rts_game.html` (grep: 0 hits) — the function is exported (`:1751`) but never called. Its content is a
hard-coded funnel whose stage 3 is `"Theme & Industry Leadership"`, count `240`, drop `62.5`,
filter `"Leading sectors with median RS63 > 0 (8 industries scouted)"`, status
`"Top themes: Industrial Mfg, Pharma & Biotech"` (stage 1 count `3077`, stage 6 count `3` etc.). It ships in the
built `desk.html` (e.g. `desk.html:4099`) but renders nothing. Treat any screenshot claim about a "funnel" as a
misread; treat the numbers as literals, not payload.

### S23 — Adjacent legacy artifact (NOT in the built desk)
Repo-root `build_theme_matrix.py` — the standalone NSE market map ("Cards View (Hierarchical grid with Thematic
HUD headers and auto-sorting top themes)", "Leadership Scatter (4-quadrant strategic momentum: RS vs
Acceleration, ADTV sized)", "Sector & Thematic RRG (Relative Rotation Graph with fading tails and quadrant
table)", "live theme leader ribbon", `build_theme_matrix.py:1-12`), output `market_map_<session>.html`
(`:3154`; on disk: `market_map_2026-09-16.html` 3.9 MB, `market_map_2026-09-18.html` 7.0 MB). Its theme
aggregation (`compute_theme_group`, kernel `:2421-2479`) computes per-industry / sub-industry / sector
`groupRs`, `themeRvol`, `breadth_pct`, state `LEADING | EMERGING | FADING | NEUTRAL | LOW_SAMPLE`, plus
`rankDelta5d` / `themePersist` (G20). The desk uses exactly one thing from this file:
`tools/build_rts_metrics.py:43` imports `load_canonical_data, compute_rmv` (`EXP-BASE-RMV-V1`) for the RMV block
in `rts_metrics.js`. No desk screen reads `market_map_*.html`.

---

## 2. THE V1 THEME/INDUSTRY DATA MODEL

### 2.1 Payload stores (frozen; desk reads, never recomputes)
- `window.RTS` — `design/prototype/rts_data.js:5` (single line), built by `tools/build_rts_data.py`.
  - `universe`: `basis "top-4 by rs63_pp within 8 of 332 industries, frozen at 2026-09-18 EOD"`,
    `industries_covered 8`, `industries_excluded 324`, `symbols_in_cohort 32`, `symbols_excluded 3045`
    (+ survivorship disclosure).
  - `territories[]` — 8 industry records, keys: `id`, `name`, `members[]`, `member_count`,
    `median_rs63_pp`, `median_rs63_pctile`, `median_rs20_pp`, `turnover_cr`, `with_setup`, `richness`,
    `sub_territories[]`, `level:"industry"`, `provenance{}`, `formula{richness}`. Example:
    `industrial-manufacturing` members `[KABRAEXTRU,SETL,MACPOWER,CYIENTDLM]`, `median_rs63_pp 138.44`,
    `richness 4`; `finance` has 3 sub-territories incl. `finance--non-banking-financial-company-(nbfc)`.
  - `territories[].sub_territories[]` keys: `id`, `name`, `parent`, `members[]`, `member_count`,
    `median_rs63_pp`, `richness`, `provenance{median_rs63_pp:"derived", members:"real", richness:"derived"}`.
    No `median_rs63_pctile`, no `turnover_cr`, no `with_setup` at this level (the matrix falls back to the
    parent's value for those, `desk_p0.js:61-72`).
  - `units[]` — 32 records. Theme-relevant keys: `industry` (string), `sub_industry` (string), `territory`
    (territory id), `industry_rank {industry, rank_within_industry, industry_universe_size}`,
    `rank_in_industry` (mirror of `rank_within_industry`), `rs63_pp`, `rs63_pctile`, `rs20_pp`,
    `rs20_pctile`, `replay[]` (per-session `{session, px, rs63_pp, rs20_pp, rvol20, adtv_cr, above50, setups}`),
    `evidence`, `fogged`, `nullFields`.
  - `richness_tiers: [[110,4],[80,3],[65,2]]` (declared in the payload so the browser holds no second copy:
    `rts_game.js:597-607 tierFor()`). `provenance_legend` (`real|derived|calibrated|fixture|unavailable`),
    `null_semantics` (`render "—"`, spoken "unknown", never smoothed/filled/zeroed), `proxy_formulas` keys
    `accum/base_depth_pct/coil/richness/thrust`, `composite_registry`, `cohort_trail`, `dispatch`, `regime`.
- `window.RTS_METRICS` — `rts_metrics.js:4` (`symbols` = 32; per-symbol `adrmax`/`adrmaxPct`/`rangeVsAdrMax`/
  `thrustRange`/`chop`/`vscr`/`tiRatio`/`pullbackPct`/`rmvByDate`/`rmvMarkers`/`extensionLens` fields…). Only
  theme-facing consumer: `thrustRange` counts in the theme strip (`desk_p0.js:104-105,118`).
- `window.RTS_EVENTS` — `rts_events.js:3`; theme-facing: `cohortLabels.{theme_session, theme_session_basis,
  themes_count, by_symbol{}}` (S18).
- `window.RTS_HISTORIES` — `rts_histories.js:3` (32 symbols × 20 sessions of RMV/activity/streak);
  **no** industry/theme dimension.
- `window.RTS_INTRADAY` — `rts_intraday.js:8`; `sector_leading` as a declared arm only (S19).

### 2.2 Where each field is produced
- RS63 excess (`rs63_pp`) and its percentile (`rs63_pctile`) are **carried** from the session snapshot store,
  not computed in the desk: `design/archive/v00a_astra_light_2026-09-19/tools/rebuild_v00a_session.py:52-59`
  (`CARRY` list incl. `industry`, `sub_industry`, `rs63_pp`, `rs63_pctile`) reads
  `history/snapshots/<session>.parquet` (`:72`, `:91`).
- `industry_rank`: `rebuild_v00a_session.py:112-121` — group the final session by `industry`, rank by
  `rs63_pp` desc → `{industry, rank_within_industry, industry_universe_size}` (cohort member `SANSERA`:
  `1 of 110` in Auto Components, i.e. the denominator is the REAL industry universe, not the 32-name cohort).
- Territory records: `tools/build_rts_data.py:273-336 build_territory()` — `median_rs63_pp` = middle of the
  sorted member `rs63_pp` list (all members; `r2` 2dp), `median_rs63_pctile` = middle of member percentiles,
  `median_rs20_pp`, `turnover_cr` = sum of member `adtv_cr`, `with_setup` = count of members with non-empty
  `setups`, `richness = richness_of(median_rs63_pp)` using `RICHNESS_TIERS` (`:65`, `richness_of` `:242-250`,
  None → 0); sub-territory ids are built by lowercasing, `&`→`and`, spaces→`-`
  (`:301-304`); sub-territories sorted by `median_rs63_pp` desc (`:311`). Assigned in `main()`:
  `by_industry` grouping `:597-601`, territories sorted by median desc `:601-602`, `u["territory"]` and
  `u["rank_in_industry"]` `:605-615`, `richness_tiers` `:689`. `dispatch` (S20) `:687`.
  Provenance labels per field: `median_rs63_pp/median_rs63_pctile/turnover_cr/richness` = `derived`,
  `members` = `real`, `sub_territories` = `"real taxonomy, derived statistics"`; the comment at `:291-295`
  records that sub-industries are the real taxonomy from the frozen session's `sub_industry` string.
  Deliberate choice recorded at `:283-288`: tiering on the percentile saturates (every one of the 8 frozen
  territories ≈99th pctile), so richness tiers on pp excess instead.
- Territory ranking **at a turn** (not in the payload): `rts_game.js:615-652 territoriesAtTurn()` — per turn,
  `medianRs63At(u, turn)` reads `u.replay[turn].rs63_pp` for past turns and `u.rs63_pp` at the final turn
  (`:615-621`), territory median over present members, rounded 2dp, `richness = tierFor(pp)`, then sorted
  strongest-first *because squarify packs in input order* (`:642-650`).
- Per-name RS percentile rank inside an industry is also used by the family rule
  (`build_rts_data.py:78 FAMILY_PROVEN_MIN_PCTILE = 90.0`, `:143-144`).

### 2.3 "Leaders" and heat semantics
- Matrix leaders = strongest sub-industry *leaves* (sub-territories, plus level-fallback rows when a territory
  has no sub-territories, `desk_p0.js:57-76`), filtered to non-null RS, sorted desc, first 8 (`:149-153`).
  No padding, no fill-in; zero-match prints the reason sentence (S03).
- TAPE rank board leaders = the 8 industry territories by `median_rs63_pp` (S14).
- Pillar-2 "leading" = territories with `median_rs63_pp > 0` (S15).
- Heat colour = one 5-band RS63 ramp applied to three different quantities: matrix cells (`u.rs63_pctile`,
  tone via `rsTone`), matrix RS text (tone of `median_rs63_pp`), atlas node fill (`rampVar(rs63_pctile)`),
  atlas hatch = richness tier (`1..4`), TAPE richness bar (`1..4` cells). `null` = tone `0` / `--absent` /
  empty bar — never zero.

---

## 3. NOTABLE MECHANICS (good or bad)

Well-built / reusable patterns:
1. **One implementation per computation.** The P0 module owns the matrix (`rts_game.js:2150-2157` comment:
   "one implementation, and the atlas is no longer the visible theme surface"); `rsTone` is re-exported and
   used by `rts_game.js:2146-2148`; `tierFor` reads the payload's `richness_tiers` instead of a second formula;
   the atlas's territory/node accessible names are exported (`rts_atlas.js:673-675`) so the component
   exhibition reuses the same strings.
2. **Honest empty and null states everywhere.** Leaders empty (`desk_p0.js:228`), zero search matches
   (`:283-286`), empty member list (`:274`), null RS in text and tone, atlas `unknown — no observation this
   turn` in `territoryLabel` (`rts_atlas.js:254-258`), theme strip `—` with denominator stated (`desk_p0.js:113`),
   candidate-list cells carry `NULL_REASON` titles (`rts_game.js:2371`). Nothing is zero-filled.
3. **Density guard.** "no hundreds of chips" (audit §P0): the matrix ships 0 `.th-chip` elements (harness
   `tools/test_p0_feedin.cjs:63,88` counts them and asserts 0); constituents are held back until asked (S05/S07);
   TAPE medians live only in tooltips (`desk_chrome.js:142-144,208`).
4. **Keyboard/pointer parity** for the territory grammar: click = Enter, double-click = Shift+Enter, hover =
   preview (S10), all funnelled through `toggleTerritory`/`openTerritory` so the two paths cannot drift
   (`rts_game.js:2275-2276`).
5. **Motion carries state, not decoration**: layout tweens, encodings snap, structural rebuild only on an
   identity-set change, reduced-motion/`--motion-medium: 0` snaps (`rts_atlas.js:14-26,239-247,552-589`).
6. **Label collision handling measured against the real font** (canvas `measureText`, cache invalidated on
   `fonts.ready`) — the file documents the earlier half-reservation bug and the three real overlaps it caused
   (`rts_atlas.js:138-152`).
7. **Persistence of selection/search/sort** across re-render and screen change (`state.selTheme`,
   `themeQuery`, `themeSort`, `showConstituents`; `rts_game.js:110-118`; asserted by
   `tools/test_p0_feedin.cjs` themes.2/3/4).
8. **Search caret preservation** after a full re-render (`desk_p0.js:186-191`).
9. **`data-*` contract for tests**: `data-matrix`, `data-matrix-row`, `data-leader`, `data-rs`, `data-tone`,
   `data-leaders`, `data-matrix-count`, `data-theme-search/sort`, `data-show-constituents`, `data-theme-strip`,
   `data-ts`, `data-cell`, `data-rank`, `data-richness`, `data-drill`, `data-crumb`, `data-terr`, `data-honest`
   — the frozen suites pin these (`tools/test_p0_feedin.cjs`, `tools/verify_rts_game.cjs`).

Sharp edges found while reading (states, not opinions):
10. **CSS-hidden surfaces that still render**: on Themes, the Compare dock and Candidate list are built every
    render (`rts_game.js:2234-2235`) but hidden by `rts_app.css:1400`; the filter trail likewise (`:1398`).
    The drag-to-compare gesture still calls `setScreen('map')` (`:3388-3391`) and writes `state.compare`, but
    no dock is visible on any route afterwards. Screenshot claims about a "candidate list" or "filter trail" on
    Themes will not reproduce; DOM counts will find them.
11. **Matrix cells look clickable** (`cursor: pointer`, `rts_app.css:1403`) but only the row is interactive —
    a cell click selects the row's theme (bubbling), and the cell's own content is tooltip-only.
12. **Sub-industry rows have no `median_rs63_pctile`/`turnover`/`with_setup`** in the payload; the matrix and
    rail silently fall back to the parent's values (`desk_p0.js:61-72`, `rts_game.js:2171-2174`), so a
    sub-industry row can display a number that is the industry's.
13. **EP "theme" chip is empty in the shipped store** — 0 of 32 `by_symbol` records carry `theme_state`, so the
    visible text is the fallback `"theme — (no confirmed theme state at the export session)"` (S18).
14. **Dead funnel with hard-coded industry numbers** ships inside `desk.html` but renders nowhere (S22).
15. **Atlas zoom/lens state is hash-driven** (`?lens=`, `?drill=`, `?unit=`, `?turn=`, `?density=`, `?fixture=`,
    `rts_game.js:2872,2910,2925`) and lens buttons carry `aria-pressed` — but lens/level/drill changes rebuild
    the whole svg (`structKey`), so the only continuity is the fade (`rts_atlas.js:525-537`).
16. **Two different "RS tone" vocabularies**: matrix/heats use the 5 bands in `desk_p0.js:25-31` (`80+/40-79/
    10-39/0-9/below 0` pp), the atlas uses percentile thresholds `90/65/40/15` (`rts_atlas.js:598-605`) — same
    5 ramp tokens, different break definitions, and the legend on the Themes screen labels only the
    percentile version (`rts_game.html:211`).
17. **Search matches the parent (industry) name for every row**, so typing an industry name keeps that
    industry's rows and drops everything else — the group header alone never keeps a non-matching row
    (`desk_p0.js:78-84,155-157`).

---

## 4. CROSS-REFERENCE — V2 DESK EQUIVALENTS (`design/desk_v2/`)

| V1 surface | V2 equivalent (grep-level) |
|---|---|
| S02–S06 theme matrix (search/leaders/groups/cells/legend) | `design/desk_v2/views/heat_hero.js` — `#dv2-heat` `section.dv2-heat`, `data-dv2-heat-level="all|industry|sub-industry"`, title `"Industry heat — end of day"`, industry groups alphabetical with declared sub-industry tiles, one selected lens per tile (`heat_hero.js:188-196` + header `:3-46`); model `design/desk_v2/modules/heat_model.js:818-841` (`heroModel`, `groupVM`). |
| S01 lens switch (isometric/plate) | V2 "seven-lens control" over one flat tile surface: ids `strength, change, breadth, participation, tightness, catalysts, coverage` (`modules/heat_model.js:84-104`; declared registry `adapters/domain_adapter.js:45-64`, labels `Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage`). No 3D lens in v2. |
| S11 drill (industry → sub-industry) | `heat_hero.js:12` — click/tap SELECTS a tile, Enter DRILLS (industry → sub-industry → names); `LEVELS = ["all","industry","sub-industry"]` (`:71`). |
| S09 atlas node/territory encodings | V2 tiles: colour = one selected lens via the fixed `colourScale` metadata; neutral tile states and coverage `null` (never 0) documented in `heat_hero.js:24-28`. |
| S14 TAPE theme-rank board | No v2 equivalent seen (no rank board / TAPE strip in `design/desk_v2/**`). |
| S15 Theme pillar | No v2 equivalent seen. |
| S16 shared-theme compare line | No v2 equivalent seen (v2 has an overlay/pin-compare tray — `views/overlay.js` — but no shared-theme sentence). |
| Quadrant screen (V1: `rts_game.js:1848-1865` → `modules/desk_gameplay.js:1563-1740`, cell = coil×activity) | `design/desk_v2/views/quadrant.js` — `#dv2-quad`, title `"Quadrant - raw tightness against activity"`, axes blocks + plot + point layer (`quadrant.js:126-161`); model `modules/quadrant_model.js`; tests `tests/test_quadrant_semantics.cjs`. |
| Screens/routes | v2 nav in `views/shell.js:79-87` (`{ id: "research", label: "Research", hint: "Quadrant · events · library" }`), not a 1:1 route map to v1's 8 tabs. |

V2 build artifacts for reference: `design/desk_v2/desk_v2.html` 1,046,673 bytes, sha256
`fe7c2005a6e1ec8b5a0d6d43e163c1b8bd506c92836f6d693f372e16c5b3cd39` (v2 stores/views are NOT this document's
scope — one line each above only).

---

## 5. QUICK FILE MAP

- Themes screen markup: `design/prototype/rts_game.html:187-262`
- Theme matrix (P0): `design/prototype/modules/desk_p0.js:53-337` (wired at `rts_game.js:3525-3533`)
- Themed rail / inspector / map render: `design/prototype/rts_game.js:1369-1463`, `:2150-2397`, `:3232-3303`
- Atlas: `design/prototype/rts_atlas.js`
- TAPE theme ranks: `design/prototype/modules/desk_chrome.js:142-226`
- Theme pillar: `design/prototype/modules/desk_analytics.js:28-97` + `rts_game.js:827-866`
- EP theme chip: `design/prototype/modules/desk_events.js:346-350`
- Payload/builders: `design/prototype/rts_data.js:5`; `tools/build_rts_data.py:65,242-336,492-539,597-615,689`;
  `design/archive/v00a_astra_light_2026-09-19/tools/rebuild_v00a_session.py:52-59,112-121`
- Theme heat CSS: `design/prototype/rts_app.css:1385-1450`; ramp/hatch tokens `rts_tokens.css:62-85,153-163`
- Frozen tests that pin the theme surface: `tools/test_p0_feedin.cjs:40-162` (themes.1–themes.5),
  `tools/verify_rts_game.cjs` (atlas visibility, tier slots)
