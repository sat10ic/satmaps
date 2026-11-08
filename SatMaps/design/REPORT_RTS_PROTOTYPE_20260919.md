# SatMaps RTS game layer — prototype completion report

Attribution-ID: attr-satmaps-rts-prototype-report-20260919-062
Attribution-ID: attr-satmaps-rts-prototype-20260919-064
Attribution-ID: attr-satmaps-rts-prototype-20260919-066
Revision note: -062 is the first revision of this report, -066 the second-pass revision. This
one file is the completion report for three ledger records (-064, -066 and the -062 file id),
because the report was rewritten in place rather than versioned; all three ids are carried so
every round trip resolves. Giving the record and the file different ids was my error.
Node: V00A (game visual system and measurable RTS prototype)
Spec: `design/SPEC_RTS_GAME_2026-09-19.md`
Art direction: `design/VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`
Session: 2026-09-18 (frozen) · regime BEAR / DETERIORATION
Status: BUILT and VERIFIED · owner sign-off NOT recorded

---

## 1. What was built

A self-contained, offline, five-screen RTS game layer over the frozen 2026-09-18
session. No server, no network, no database.

| Screen | Route | What it is |
|---|---|---|
| Command / Stack | `data-screen="stack"` | Six-pillar ladder, tonight's roster, WATCH / ACT / SKIP with W/A/S hotkeys. Home. |
| Campaign map | `data-screen="map"` | Theme territories as extruded isometric platforms (height and hatch = terrain strength). Two levels: industry and the real sub-industry taxonomy. Two lenses: isometric and flat plate. Filter trail, linked candidate list, compare dock. |
| Dossier | `data-screen="dossier"` | Unit card (sparkline portrait, six pillar pips, mono pivot/stop/target, verdict) plus a Lightweight Charts price pane over real closes, and supporting + contrary + invalidation + unknowns on one surface. |
| Quadrant | `data-screen="quadrant"` | Coil × Activity 2×2 war-room table. Composites labelled FIXTURE. |
| Dispatch | `data-screen="dispatch"` | Scout's letter, plain mode, copy-paste order block, exportable passed/rejected/journal. |

**Interaction grammar** (spec §4): hover = scouting with a deliberate ~100 ms weighted
tooltip; click = select theme or pin unit; double-click = dossier, or drill into a
territory's sub-industries; right-click = radial command dial; pointer drag = command
(unit → watchlist, unit → unit compare); turn dial with play/pause and direct session
jump; blind replay; keyboard parity (W/A/S, 1–5, `[`/`]`, Esc).

**Animation contract** (art-direction document: *"make animation reveal relationships,
preserve context and explain change"*):

- The replay **tweens the layout**. Territory rectangles and platform heights interpolate
  between observed turns, so the continent genuinely reorders with continuity. Measured:
  6 of 8 territories move and 6 change height between turn 1 and turn 13.
- Observation **encodings snap**. Node radius (turnover) and node colour (RS percentile)
  jump to the target turn and are never rendered mid-way between two observations.
- Structural changes (lens, level, drill) rebuild behind a short fade rather than
  pretending to interpolate.
- Reduced motion snaps everything and preserves every analytical task.

## 2. Files

```
design/prototype/rts_game.html      shell, five screens, command bar, overlays
design/prototype/rts_tokens.css     token layer (source of truth for contrast + size budget)
design/prototype/rts_app.css        presentation for all five screens
design/prototype/rts_atlas.js       campaign map: lenses, levels, layout tween
design/prototype/rts_game.js        state, routing, render, interaction grammar
design/prototype/rts_data.js        GENERATED payload (window.RTS)
ui/vendor/d3-hierarchy.min.js       PINNED third-party runtime (v3.1.2, ISC)
ui/vendor/d3-hierarchy.LICENSE      its licence
ui/vendor/lightweight-charts.standalone.production.js   PINNED, pre-existing in this repo
tools/build_rts_data.py             data builder
tools/verify_rts_game.cjs           83-check behaviour + a11y + perf harness
tools/verify_rts_states.cjs         eight-fixture recognition harness
design/V00A_RTS_FIXTURES.json       the eight named fixtures
design/V00A_RTS_BENCHMARK.json      frozen budgets (declared before implementation)
design/V00A_RTS_BENCHMARK_RESULTS.json   measured values
design/V00A_RTS_STATES_RESULTS.json      fixture recognition results
design/V00A_RTS_LIBRARY_EVALUATION.md    reference-library decisions and measurements
design/V00A_RTS_OWNER_DECISION.md   owner gate
```

## 3. Reference libraries

`V00A_RTS_LIBRARY_EVALUATION.md` carries the full table. In short, from
`VISUAL_AND_BIAS_DIRECTION_2026-09-19.md`:

- **D3 — adopted (`d3-hierarchy` only).** The atlas treemap is `d3.treemapSquarify`. The
  hand-rolled squarify from the first pass was deleted, so there is one implementation.
- **Lightweight Charts — adopted.** Already pinned in this repository, so it is reused for
  the Dossier price pane rather than replaced.
- **Motion — evaluated, not adopted.** Only the React binding is present and the
  framework-free package is unavailable offline. Native CSS transitions plus one
  `requestAnimationFrame` tween hold vsync with zero dropped frames.
- **Perspective — pattern borrowed, runtime not adopted.** Linked selection implemented
  directly.
- **deck.gl — deferred, as instructed.** 32 units do not justify a GPU renderer.
- **G2, ECharts — not adopted.** Covered by the two libraries above.

The document's own constraint governs all of this: *"Pin/vendor any adopted runtime and
package assets to preserve the existing self-contained offline artifact."* Every runtime
is a pinned file on disk. No CDN path exists, and the harness asserts zero external
network requests on every run.

## 4. Data provenance — nothing is invented

The builder tags every emitted value; the legend ships in the payload
(`window.RTS.provenance_legend`).

- **real** — copied unchanged from the frozen session (32 candidates, 8 industries,
  13 sub-industries, 13 sessions) or from `history/regime.parquet`.
- **derived** — computed by `build_rts_data.py` from real inputs, formula declared:
  distance-to-pivot, stop distance, base depth, territory medians, terrain tier, roster rule.
- **fixture** — COIL / ACCUM / THRUST composites. V08–V11 are not implemented, so these are
  declared proxies over real inputs and every surface that draws them says `FIXTURE`.
- **unavailable** — pillar 6 (risk). No approved policy is wired (build-graph V91), so
  sizing is **withheld**, not guessed.

Nulls render an em-dash with a reason; insufficient history renders
"— (insufficient history)". Never zeroed, filled or smoothed.

## 5. Verification — measured, not asserted

`node SatMaps/tools/verify_rts_game.cjs` → **83 checks, 0 failed, overall_pass: true**.
`node SatMaps/tools/verify_rts_states.cjs` → **8/8 fixtures on all five screens**, 0 errors.

| Measure | Value | Budget |
|---|---|---|
| first paint | 145 ms | ≤ 1500 ms |
| authored payload | 295 KB | ≤ 350 KB |
| pinned vendored runtime | 174 KB | ≤ 200 KB |
| hover scouting delay | 185 ms incl. harness overhead | 80–400 ms |
| input latency p95 | 50 ms | ≤ 200 ms |
| tween frame time p50 / p95 | 16.5 / 18.1 ms | ≤ 17.5 / ≤ 33 ms |
| tween frames over 33 ms | 0 | 0 |
| external network requests | 0 | 0 |
| page / console errors | 0 | 0 |
| contrast pairs | 21 measured, 0 failures | ≥ 4.5:1 |
| min rendered text | 12 px | ≥ 12 px |
| text below 13 px | 27.6% | ≤ 35% |
| text at 16 px or larger | 72.4% | ≥ 20% |

Behavioural checks cover: five routes; six pillar rows with non-colour provenance tags;
drag-unit-onto-unit compare with shared theme exposure; the turn dial changing real
per-session values; blind replay hiding the future; W/A/S hotkeys; reduced-motion
equivalence; play/pause and direct session jump; theme selection linking map + list +
inspector; the filter trail; 32 candidate rows with a sub-industry column and sortable
headers; industry → sub-industry drill-down and its reversible breadcrumb; isometric
platforms extruded with the highest platform on the strongest territory; terrain tier
agreeing with the displayed median; no label overflow; no label collisions; hidden
overlays actually hidden; support/contrary/invalidation co-located; no reward or urgency
mechanics; and a real price pane drawn by the pinned chart runtime.

## 6. Defects found and fixed during the build

Recorded because each was found by a check rather than by inspection:

1. **Stale tween overwrote a finished render.** A `requestAnimationFrame` tween still in
   flight when a structural render happened kept writing geometry, silently replacing the
   new layout with the previous target. This made the replay reorder appear not to work.
   Fixed by cancelling any in-flight tween at the top of `render`.
2. **A pure re-ranking counted as a structural change.** The structural key included the
   territory order, so a turn change forced a rebuild instead of a tween — the reorder was
   correct but not *continuous*. Fixed by keying on the identity set, sorted.
3. **Layout order depended on library internals.** The ranking was being carried by D3's
   leaf order. Now D3 owns the geometry and the ranking owns the position, so a ranking
   change always moves rectangles.
4. **Hidden overlays were never hidden.** `display: grid` on the radial menu beat the
   user-agent `[hidden]` rule, so the command dial floated over the Dossier. Caught by a
   screenshot and now guarded by `ui.hidden_overlays_are_hidden`.
5. **The frame-time budget was unmeasurable.** Predeclared at `p50 ≤ 16 ms` — 62.5 fps on a
   60 Hz panel. Restated, with the original retained and the no-dropped-frames criterion
   made explicit.
6. **The type-size histogram measured hidden screens.** `getComputedStyle` does not report
   a hidden ancestor. Fixed to test layout boxes; the size budget then required real
   typography changes rather than a threshold tweak.
7. **HTML5 drag does not work on SVG elements**, so the drag grammar was reimplemented on
   pointer events as a single implementation.
8. **SVG labels showed hatch and contour lines through the glyphs.** Fixed by a label layer
   painted last plus a region-coloured halo, and guarded by collision and overflow checks.

## 7. Honest limitations

1. **Owner sign-off is not recorded.** `V00A_RTS_OWNER_DECISION.md` is the gate.
2. **No human timing run.** The 60 s new-trader and 15 s pro targets are NOT measured.
3. **Composites are fixtures.** COIL / ACCUM / THRUST are proxies, not calibrated evidence.
4. **The cohort is survivorship-shaped by construction** (top-4 by RS63 within each of 8
   industries, selected at the final session). It exercises interaction; it does not
   evidence opportunity.
5. **13 of the 127 owned turns** carry per-candidate observations. The turn dial scrubs
   those 13; `regime.parquet` supplies 129 turns of regime for the campaign timeline.
6. **D3 brushing and zoom are not implemented.** Linked selection is; brushing and zoom are
   not, and the art-direction document lists them under D3's remit.
7. **Only 4 of 8 industries have more than one sub-industry**, so the drill-down is
   informative for Finance, Capital Markets, Consumer Durables and IT-Software and trivial
   elsewhere. That is a property of the frozen cohort, not of the control.
8. **Area is a degenerate encoding on this cohort.** Every industry holds exactly 4 names,
   so every territory has the same area and "area ∝ cohort weight" conveys nothing here.
   It will separate on a point-in-time universe with uneven membership (V00D/V05 work).
   Terrain height and hatch remain informative because RS63 excess does vary.
8. **Fraunces and JetBrains Mono are declared with system fallbacks, not vendored**, because
   the artifact must stay offline. Vendoring woff2 files is V04 packaging work.
9. **The isometric lens is an owner-requested addition** beyond the literal text of spec §5,
   which specifies an engraved plate. Both lenses ship.

## 8. Verification commands

```bash
cd C:/Users/satta/Downloads/koreanguy/SatMaps
python tools/build_rts_data.py
node tools/verify_rts_game.cjs
node tools/verify_rts_states.cjs
```

Open `design/prototype/rts_game.html` directly in a browser.
