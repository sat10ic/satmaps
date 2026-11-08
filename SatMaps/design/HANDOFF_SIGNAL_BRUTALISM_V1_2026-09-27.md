# Coding handoff — bring Signal Brutalism to SatMaps V1

Status: execution brief for a future coding-tool run. Writing this brief does **not** resume the paused coding wave or approve a replacement of the canonical HTML.

Attribution-ID: attr-satmaps-signal-brutalism-handoff-20260927-001

## Copy this instruction to the coding tool

> Work only on the existing SatMaps V1 offline market-map tool in `C:\Users\satta\Downloads\koreanguy\SatMaps`. Build a working **Signal Brutalism** visual prototype from the current dirty source tree; do not create a V2/game or a replacement app. Preserve Cards and Flow data, renderer, structure, sorting/filtering, and click/drill behavior; visual treatment only. Preserve useful Breadth instruments. No trade calculation, ranking, gate, level, risk, readiness, payload, or data-source change. Build to `market_map_preview_signal.html`, not the canonical `market_map_<session>.html`. Work in the small verified slices below; stop at each owner review gate. Do not describe a source edit as a working screen until it has been built, cold-loaded, audited, and inspected in screenshots.

## 1. Read and reconcile before editing

Read these in this order:

1. This handoff, then `../STANDING_INSTRUCTIONS.md` and the repository `AGENTS.md`/user-provided AGENTS instructions.
2. `design/VISUAL_UPGRADE_PLAN_2026-09-27.md` §1 (binding truth/offline/performance/verification rules), §11 (Cards/Flow preservation), §12 (owner's brutalist request). Its earlier glass/dark/Swiss styling in §§2–10 is **not** the aesthetic target.
3. `design/VISUAL_DIRECTION_REVIEW_2026-09-27_SOL.md` → “New candidate — Signal Brutalism” and its V2-reconciliation table. Retain its rejection of a turnover-share Sankey, price-level waterfall, uncalibrated quality radar, unvalidated confidence band, and Flow box-plot addition.
4. `design/DESIGN_DIRECTION_V2_2026-09-27.md` for the prior Paper/Night proposal and the coding-hold history, **not** for a Swiss/Paper mandate. The owner has since asked to explore a vivid brutalist alternative.
5. `design/PARTIAL_HANDOFF_V1_20260927.md`. The Luna §10 shell/hero changes exist but were never built or browser-tested. Reuse only what survives a real smoke test; do not assume that source scaffold works.
6. `ui/desk_manifest.json`, `README.md` §7, and the specific source/tests named in each task below. Use CodeGraph/codebase-memory first for code discovery; fall back to targeted file reads when the graph is insufficient.

If this handoff is merely being read, do not edit the product. An explicit owner dispatch to implement it authorizes a **preview prototype**, not canonical overwrite or owner-wave closure.

## 2. What “done” means

The result is a coherent new visual identity across Today, Cards, Map, Flow, Breadth, Setups/new listings, Record, drawer, RRG, Matrix, Themes, Health, and Settings. The protected Cards/Flow content and behavior are demonstrably unchanged. Every view renders real current payload data in the offline single-file preview, with readable desktop/mobile layouts and clear absent/stale states. Numbers snap, motion responds to a real navigation/filter/selection event, reduced-motion is complete, and no status suggests a live feed. The canonical session HTML stays untouched until a separately quoted owner approval.

This is **not** complete when CSS compiles, a screenshot is attractive, or one hero view looks good. Each wave below has a browser receipt and a human-review checkpoint.

## 3. Visual and motion contract

### Thesis

An **editorial market-floor terminal**: emphatic rules, large data typography, vivid information planes, and crisp mechanical transitions. Deliberate and exact, not cartoonish “ugly-cute” neubrutalism. The first viewport should look unmistakably different from both the current dark dashboard and the proposed Swiss/Paper spec.

### Starter palette — candidate values, not approved tokens

Use a bone/ink base for the first preview: canvas `#F2EFE5`, ink/rules `#141414`, raised paper `#FFFDF6`. Candidate pigments: cobalt `#2952FF`, acid yellow `#E2F43A`, hot coral `#FF5C63`, lime `#A8EB4E`, violet `#A66BFF`. Candidate *text* status colours on bone: up `#106D43`, down `#BA2449`, warning `#955300`. Use bone text on cobalt and ink text on the other bright pigments, then measure actual text/background pairs in the browser. These are art-direction starting points; reject any swatch that fails the contrast/meaning tests.

Implement **primitive → semantic → component tokens**. Example: raw cobalt → selection/info meaning → selected-tab/card-border use. Separate saturated category/brand fills from up/down/warning/regime colours. Never use coral as decorative “down,” lime as decorative “up,” or colour alone to identify a stock state. Labels, signs, shape, and legends remain. Keep dense table bodies calmer than the Map/Today hero so vibrant colour aids scanning rather than drowning it. One locally embedded sans and one mono are enough; the builder already embeds Public Sans and IBM Plex Mono.

Use 2–3px structural rules and occasional hard-offset shadows; do **not** box every number or add thick borders to every table cell. No glass blur, generic gradient wash, decorative 3D, or runtime icon/font CDN. Existing locally inlined icons may be restyled; an icon-library swap is not a prerequisite.

### Three signature motions

1. **Navigation:** a clear, short panel-wipe/slide that reveals the chosen screen while its real text/data is already available; keyboard focus lands in the new screen. Never block navigation on the animation.
2. **Window re-rank:** reuse the existing `renderWithFlip()` path for Cards. New values and labels are final on the first frame; only positions move. Cancel/finish a previous transition before a rapid second window change.
3. **Map drill/selection:** a selected tile gets a one-shot strong outline/expansion into its existing inspector or drill context. No new inferred data link or fake money flow.

Hover, focus and drawer transitions may share this sharp mechanical grammar. No ambient blinking, infinite regime glow, loading shimmer after content exists, animated numerals, or flashing trade urgency. This is an EOD file. Pause offscreen motion; `prefers-reduced-motion: reduce` must snap all nonessential transitions. Use transform/opacity for moving geometry; colour can switch immediately. Keep the visual code delta within §1's per-wave budget and profile the dense ~2,900-mark surfaces before shipping motion there.

## 4. Starting state and safety procedure

The repository is already dirty. `ui/html/shell.html`, `ui/js/explore.js`, `ui/js/app.js`, `ui/css/hero.css`, `ui/css/app.css`, and `build_theme_matrix.py` contain concurrent or pre-existing work. In particular, `hero.css` is already inlined by the builder and contains an infinite `atlas-regime` animation that conflicts with this brief. Do not reset, delete, or attribute the whole diff to this assignment. Do not touch `*.bak*` files. Do not replace `market_map_2026-09-25.html` in the exploratory waves.

From `C:\Users\satta\Downloads\koreanguy`:

```powershell
git status --short -- SatMaps
git diff -- SatMaps/ui/html/shell.html SatMaps/ui/js/explore.js SatMaps/ui/js/app.js SatMaps/ui/css/app.css SatMaps/build_theme_matrix.py
Get-FileHash -LiteralPath 'SatMaps/market_map_2026-09-25.html' -Algorithm SHA256
```

Write down the original artifact hash and the source-file status in the wave report. The 2026-09-25 artifact is the currently inspected baseline, **not** proof of what the unbuilt Luna source will render. If the build's latest session has advanced, record that and compare only like-for-like session/payload facts.

Do not run multiple builders or browser audits in parallel on the same artifact/output folder. Use `apply_patch` for source/doc edits. Make one focused edit, run its failing check, then continue.

## 5. Ordered implementation tasks

Each task is a small vertical slice. Capture the indicated evidence before moving on. “No change” below means no altered calculation or user-visible fact, not merely a source diff that looks small.

### Task 0 — establish the honest baseline and rescue the partial scaffold

**Touch:** no product source until the inspection is complete; create only a new wave evidence directory/report.

1. Cold-open the existing `market_map_2026-09-25.html` at 1600×1000 and 390×844; capture Today, Cards, Flow, Breadth, Map, Setups, Record, and drawer. Record any pre-existing console error, blank view, overlap, tiny label and missing-data state. Mark captures **baseline**, not Signal.
2. Trace the current route: `shell.html` hosts `#today-hero-layout`, `#cards-map-slot`, `#today-rail`, `#map` and the existing Cards controls; `explore.js` moves the live `#map` into the hero and routes screens; `app.js` renders the card DOM and owns `renderWithFlip()`. Confirm this in current source before touching it.
3. Check the existing partial scaffold for duplicate IDs, lost control handlers, offscreen `#today`, incorrect initial route, and `STATE.view` mismatches. Do not rip it out just because its styling is not brutalist.
4. Decide which exact source lines from the partial work to keep. Record that decision in the wave report. This is a source review, **not** a claim the feature works.

**Pass:** baseline screenshots and a preservation inventory exist; protected Card and Flow fields/interactions are enumerated. **Stop** if the source conflicts with the owner boundary or if a build would overwrite an unrelated change.

### Task 1 — create the Signal token and type foundation

**Likely files:** `ui/css/app.css`, `ui/css/hero.css`, `ui/js/viz.js` only if a theme/ramp cache change is necessary.

1. Add a Signal preview theme scope (for example `[data-theme="signal"]`) using the starter primitives plus semantic state/category tokens. Keep component aliases for Cards, Flow, Breadth, controls, drawer and tables. Remove or override competing old visual tokens only after mapping every live use; no giant blind CSS rewrite.
2. Restyle base canvas, typography, rules, focus ring, buttons, form controls, legends, and clear empty/stale states. Preserve the existing embedded-font build path; do not fetch fonts.
3. If adding a theme toggle, note that `viz.js` currently caches `--div-*` and `--seq-*` ramp reads in `rampCache`. Provide an explicit invalidation/redraw on theme change; otherwise Canvas can keep old colours after CSS switches. If the first preview is Signal-only, leave the toggle out rather than shipping a broken one.
4. Build a tiny swatch/typography diagnostic on a temporary preview view or test page, check real browser contrast and zoom, then remove the diagnostic from the shipped UI.

**Pass:** one coherent token hierarchy, no remote requests, no unreadable key labels or focus states, and no Canvas/CSS palette mismatch. **Do not** call the aesthetic accepted yet.

### Task 2 — make Today an unmistakable Signal composition

**Likely files:** `ui/html/shell.html`, `ui/js/explore.js`, `ui/css/hero.css` (and only the minimum `app.js` binding correction if the cold load proves it necessary).

1. Reuse the partial header/hero hosts; turn the top into a bold product masthead, session stamp, numbered/blocked navigation, and explicit `OFFLINE · EOD` status. Move no market number to a new meaning or window.
2. Keep the existing Cards renderer mounted in the Today hero. Make its visual plane dominant. Use the existing Today manifest elements in a contrasting inspector rail, not a second dashboard full of invented tiles. At 1600×1000, the required Today information fits the first view; at 390×844, controls and evidence remain reachable without horizontal page scroll.
3. Keep the existing period/sort/search controls and their event handlers. Do not add a sort mode or silently change filtering. The Cards surface must still open the same stock drawer.
4. Remove the partial scaffold's looping `atlas-regime` breath and any other false-live pulse; replace it with a static, vivid regime stamp. Wire the navigation transition only after route/cold-load checks are green.

**Pass:** fresh-tab Today actually paints Cards and inspector; one visible primary screen; 2 different windows visibly re-rank the **same** card set with correct final values; desktop and mobile captures have no duplicate controls, clipping, or blank hero. Run the Today manifest audit; a relocated element is not a missing element.

**Checkpoint A — owner visual choice:** show a first-viewport screenshot beside the baseline, plus a short interaction recording. Ask whether this is the right *visual character* before applying the same treatment to every other screen. Do not treat silence as approval.

### Task 3 — protect and restyle Cards and Flow

**Likely files:** `ui/css/hero.css`, relevant scoped rules in `ui/css/app.css`, and the Flow paint-style function in `ui/js/breadth_flow.js` only when CSS cannot style Canvas marks.

1. Cards: keep header → HUD → chip grid → sequence strip, ticker fields, rank/sort, and click path. Replace rounded/glass treatment with bold rule, rank stamp and saturated but legible state strip. Scale type and spacing without hiding long tickers or the full-value path.
2. Flow: leave the beeswarm algorithm, lenses, columns, data and interaction model intact. Restyle its canvas ground, particles, axes, legend, selected halo and tooltip. **Do not** add the V2 box-plot footer or cross-view hover bus under a visual-only brief.
3. Compare Card DOM facts/counts and Flow payload/point counts to the baseline for the same session. For every missing or changed fact, fix or explicitly show the source difference; do not call a screenshot “parity.”

**Pass:** Card/Flow facts and operability match baseline; no new Card sort/filter, no Flow encoding or algorithm change; the new look is obvious at desktop/mobile; reduced-motion Cards re-rank instantly.

### Task 4 — make Map and Breadth the advanced visual anchors

**Likely files:** `ui/js/heatmap.js`, `ui/js/breadth_command.js`, scoped CSS in `ui/css/app.css`, shared `ui/js/viz.js` only for reusable drawing grammar.

1. Map: retain its real treemap/sector hierarchy and current drill semantics. Give it a near-full-canvas colour field with large legible sector labels, a visible return/size legend, and an inspector that does not permanently crush the map. Keep exact field provenance and missing-state labels.
2. Breadth: preserve the existing instrument set and order at first. Apply the control-wall frame, saturated regime marks and readable axes/legends. Fix measured tiny labels/overlaps; do not draw extra waffle/calendar widgets just because they are in the V2 chart list.
3. Profile hover/drill at the largest real dataset and device-scale factor 2. If animation causes long frames or selection errors, reduce the moving area before adding a new renderer. WebGL is not required for this wave.

**Pass:** Map tile hit targets/legends match the data, Breadth labels are readable with zero important overlap, selection is keyboard/touch reachable, and Canvas charts repaint correctly after theme or viewport changes.

### Task 5 — redesign the decision screens without changing decisions

**Slice 5a, Setups/new listings:** locate the existing renderer (likely `ui/js/app.js`, `ui/js/card.js` and scoped CSS). Give watch/focus names a clear first scan path and phase/trigger/invalidation/freshness labels. Keep readiness gates, ranks, setup names and the fresh-IPO/SME distinction unchanged. A bright panel may not turn “forming,” withheld or unavailable into “Ready.” Verify at least one of each state against its source text.

**Slice 5b, drawer:** locate the chart/drawer renderer; treat `ui/js/levels.js` as **read-only** for this design wave. Lead with the existing chart and a fixed decision ticket. If useful, draw stop/entry/target on one linear price ruler from existing values; flag passed/below-entry/invalid target explicitly. Never recompute R:R or invent a target to make the graphic balanced.

**Slice 5c, Record:** lead with observed outcomes, admitted sample/coverage and honest missing-data state; retain the audit rows. No fabricated equity curve or confidence band. Verify displayed sums/labels against the existing payload.

**Pass per slice:** source facts unchanged, risk/readiness copy still visible, keyboard/touch paths work, no stale target made attractive by styling. Build and capture after each slice; do not merge all three into one untestable rewrite.

### Task 6 — complete the secondary screens and coherent motion

**Views:** RRG, Matrix, Themes, Health, Settings. Reuse the same rules/type/tokens/legend language, but adapt composition to each view's actual job. RRG keeps labelled quadrants and accurate trails; Matrix and Themes retain sorting/filtering; Health keeps explicit freshness warnings; Settings remains a clear form. No view may become a generic grid of equally loud cards.

Add or tune the three signature motions only after every screen is readable without motion. Test rapid repeated clicks, navigation during an animation, switching views while a drawer is open, zoom, Escape, keyboard-only use, touch, and `prefers-reduced-motion`. Cancel stale animations so they never leave a transformed or hidden element. No independent blinking indicator is required to make the tool feel alive.

**Pass:** all screens have the same visual language; their unique data grammar is still legible; navigation never gets stuck; no offscreen perpetual animation or misleading live status.

## 6. Build and verification recipe after **each** visual slice

Run from `C:\Users\satta\Downloads\koreanguy\SatMaps`. The builder's `--out` accepts a named preview file; the default writes the canonical `market_map_<session>.html`, so **always provide `--out`** during prototype work. The builder can also write history snapshots unless `--no-history` is used. Try `--no-history` for the preview, then compare its payload/session to the baseline; if that changes the facts needed for a fair visual check, document the difference and use a controlled history-aware build rather than pretending the datasets match.

```powershell
py -3.12 build_theme_matrix.py --out market_map_preview_signal.html --no-history
node tools/desk_audit.cjs views/audit/visual_signal_waveN/desk market_map_preview_signal.html
node tools/visual_audit.cjs market_map_preview_signal.html signal_waveN_desktop --viewport 1600x1000 --out views/audit/visual_signal_waveN/desktop
node tools/visual_audit.cjs market_map_preview_signal.html signal_waveN_mobile --viewport 390x844 --out views/audit/visual_signal_waveN/mobile
```

Replace `waveN` with a real wave ID and keep audits/viewport captures in separate subfolders so their `report.json` files cannot overwrite each other. Do not overwrite prior evidence. Run Node browser tools **in the foreground**. `desk_audit.cjs` and `visual_audit.cjs` accept the preview artifact as shown. `tools/paint_probe.cjs`, `tools/explore_probe.cjs`, `tools/mode_parity_probe.cjs`, `tools/journal_probe.cjs`, and `tools/desk_v2_gate.py` currently hard-code `market_map_2026-09-25.html`; a pass from those scripts does **not** certify the preview. Either parameterize them with a validated optional artifact/output path while preserving their default and assertions, or explicitly mark them “not run on preview.” Never weaken an assertion merely to make the new layout pass.

Also run `node --check` for every touched JS file, the relevant existing tests, a fresh-tab 8-second cold load, and screenshot inspection at 1600×1000 and 390×844. For protected surfaces, compare DOM facts and interaction outcomes to the baseline, not pixels. For each new graphic, name the exact existing payload field and demonstrate its empty/stale state. Inspect page/console errors and remote network requests; the output must work offline as one file. A 0 exit status without a painted-content receipt is insufficient.

For every wave report include: source files actually changed (separate from pre-existing dirt), preview artifact path/session/hash, before/after images, motion or short screen recording, test commands with exit codes, any selector changes to audits, byte delta, card/Flow parity result, contrast/keyboard/reduced-motion result, and open defects. Mark it **READY FOR OWNER** only when all wave checks pass; the owner, not the coding tool, closes it. If a task needs a changed market calculation or new vendor, stop that task and request a separate decision while continuing safe visual work elsewhere.

## 7. Final release boundary

After the owner chooses this direction and closes its waves, rebuild the canonical session artifact through `build_theme_matrix.py` using the normal project workflow. Run the full canonical paint/explore/mode-parity/journal probes, `tools/desk_v2_gate.py`, relevant unit suites and the full visual audit on that exact hash. Do not silently replace the canonical file earlier. Update `TASKS.md`; append a canonical `id`/`completed_at` record to `design/MODEL_WORK_LOG.jsonl` with a real completion report containing the same `Attribution-ID:` line. State what remains unverified, especially trading effectiveness and any optional WebGL idea.

## 8. Stop and ask, rather than guessing

- The current Card or Flow behavior cannot be preserved within a proposed redesign.
- A new visual needs data not present in the payload, or requires changing levels/R:R, scoring, ranking, readiness, risk or sizing.
- The preview and baseline use different sessions/coverage and parity cannot be established.
- A test failure is real but fixing it would change product semantics, or the old test's expectation cannot be translated without weakening it.
- Offline, contrast, reduced-motion, or dense-surface performance remains red after a focused repair attempt.

When one slice is blocked, document the exact evidence and continue another independent in-scope visual slice; do not call the blocked slice complete. No implementation wave is owner-approved merely because this handoff exists.
