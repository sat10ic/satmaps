# SatMaps UI/UX Upgrade Path — Element by Element

**Date:** 2026-09-27 · **Scope:** biggest perceived upgrade per element, card by card, section by section.
**Method:** read `ui/html/shell.html` (1047 lines), `ui/css/app.css` tokens, `ui/js/{app,card,today,chart_tv,heatmap,breadth_flow,breadth_command,motion,explore}.js` headers/specs.
**Ordering:** by perceived visual impact per unit effort, not by code order.

## Standing constraints (binding on every proposal)

- Offline single file, ~8 MB budget. Anything vendored must be inlined and weighed.
- Honesty rule: positions may animate, values snap — no interpolated numbers, no count-ups that imply precision.
- Reduced-motion path for every animation. Schema v2, manifest-gated TODAY, DOM-probe verification.

## Global language (applies to all elements below)

1. **Atmosphere:** per-regime ambient wash (BULL green / CHOP gold / BEAR red at 6–8% opacity) behind tape + pulse strip. One gradient, whole product feels alive. Cost: ~20 lines CSS.
2. **Depth:** 4-level elevation (rest / hover / focus / modal) + 1px top highlight on glass header. Replaces flat `#0d131a` boxes.
3. **Type:** add ONE display face (Fraunces — proven in V00A prototype) for S1/TODAY headlines only; numerals stay JetBrains Mono tabular. Biggest text win for least bytes (system fallback if offline fonts blocked — note: Google Fonts preconnect was prototype-only; ship with local fallback stack).
4. **Motion:** keep spring core; add staggered entrances (`waveDelay` already exists — reuse), shared-element morph map→drawer via View Transitions API, cursor-glow on radar/heatmap (transform-only).
5. **Micro-graphics:** every % gets a bar, every series gets a spark, every table gets a heat underline. Data-ink density is the cheapest wow in the product.
6. **Cross-highlight bus:** hovering any symbol/theme in ANY view lights it in every visible view. Single biggest "pro terminal" feel, pure JS, no payload change.

---

## 1. TODAY landing (`#today` · T0–T4, P0–P8, M0–M6, R1) — HIGHEST IMPACT

**Now (Certain):** manifest-gated single screen; T0 market line, T1 one-line health, T2 fixed sentence, P-rows with 40×16 sparkline + plan sentence + alerts, M positions, R1 scorecard. Text-dense, correct, flat.
**Upgrade:**
- T0 → hero strip: regime word in Fraunces 34px with ambient glow color, session + health score as mono chips beside it, not above/below.
- T1 → health bar: 6 MBI columns as 6 segmented blocks (green/white/red fill by column state) instead of one sentence; sentence stays as caption.
- P0–P8 rows → bento cards: left sparkline grows to 120×36 canvas with trigger/stop dashes drawn on it (reuse card mini-chart painter); right side keeps sentence; add R:R chip (`2.4R`) and distance-to-trigger chip (`+0.4%`) — both already computable from `computeLevels`.
- M rows → position cards with P/L bar (signed, honest closed-only) + next-action line emphasized.
- R1 → equity-curve sparkline (tiny canvas, from track record) + win-rate donut (SVG stroke-dasharray, no vendor).
**Verify:** `paint_probe.cjs` + manifest check unchanged (same `data-el` ids).

## 2. Radar stock card (9 rows) — HIGHEST CARD IMPACT, row by row

Spec order per `card.js` §3.1 (Certain):
1. **Header (rank · symbol · price · chg · LTBE · ≤2 badges):** add rank medal (top-3 get gold/silver/bronze ring), chg gets 40px inline bar behind the number. Badges stay capped at 2.
2. **Context (industry · theme rank+arrow · pattern):** theme arrow becomes 24px spark-triangle (▲ green / ▼ red sized by |Δ|); pattern name gets icon dot by family color.
3. **Catalyst:** catalyst status becomes pill with left-border accent (green RESULTS / cyan DRIFT / amber UNVERIFIED / purple EST); delivery flag inline.
4. **Chart (40 candles, 100%×64px, trigger/stop dashes):** add volume bars at 25% height bottom (already have data), base-box hatch fill, hover crosshair vertical line (canvas, cheap). This one change makes every card feel like a terminal.
5. **Geometry (stop→pivot bar + marker, distPct/distAdr, stop ADR + band word):** bar becomes gradient (red→transparent→cyan) with glowing pivot tick; price marker pulses once on mount (600ms, then steady).
6. **Consequence (money at stake):** large mono ₹ figure + thin risk bar (risk ÷ capital). Only place money shows — make it feel like money.
7. **Why-size:** keep text, add binding chip (`risk`/`cap`) with distinct fill.
8. **Meters (stop room · cleanliness · liquidity · Q @n/8):** 4 segmented mini-bars instead of text bands; Q-score as `▰▰▰▱▱ 5/8`.
9. **Actions (Watch · Act · Skip · expand):** primary Act button gets accent fill + magnetic hover (already in motion layer — wire it here); expand gets ⌄ icon + hover preview ring.
- Card frame: 1px gradient border (family color at 30% top → transparent), hover lift 2px + shadow-2, tilt already exists — reduce to 2° so it reads premium not gimmicky.

## 3. Drawer (8 sections) — section by section

Order per shell (Certain: header → chart → WHY → PLAN → ALERTS → Drop-if → Actions → Details):
1. **Header:** symbol in Fraunces 22px, price + chg as hero numerals with inline 60px day-spark; family/RS/sub line gains theme-state pill.
2. **Chart (120 bars TV chart + BM HUD + scenario readout):** add volume-profile bars on right gutter (compute from candles client-side, 20 bins), AVWAP already there — add ±1σ AVWAP band (translucent); scenario readout becomes floating glass chip over chart, not a row below.
3. **WHY (≤3 bullets):** bullets get left icon rail (⚡/📰/📐) + bold lead clause; looks designed, same words.
4. **PLAN (Entry/Stop/Size/Exit):** 4-line grid becomes 2×2 bento with mono values + copy-on-click per line (not just Copy alerts).
5. **ALERTS (3 + Copy):** alert lines become toggle rows (bell on/off persisted to localStorage) — visual only, honesty-safe.
6. **Drop-if:** red-tinted single line with ⛔ icon; unchanged words.
7. **Actions (Log/Watch/Skip):** segmented control instead of 3 buttons; Log gets accent.
8. **Details (20 rows, collapsed):** group into 4 subheads (Quality / Liquidity / Theme / Structure) with 5 rows each; Q-score row gets bar; stop-room row gets bands. Same 20 facts, scannable.
- Drawer motion: slide uses `heavy` spring already — add backdrop blur + chart crossfade via View Transitions.

## 4. Chart workspace dialog — pane by pane

**Now:** header (ticker/px/chg/sub/cat), 8 layer pills, Copy/Watch/Close, HUD (date/OHLC/vol/EMA/quant), TV canvas, hint, right plan pane (levels, calc, catalyst).
**Upgrade:**
- Header → trading-desk header: ticker Fraunces 20px, px hero mono with day-range slider underneath (low—●—high, position = current px). Instant orientation.
- Pills → grouped segmented control (Overlays / Plan / Data) instead of 8 loose pills; active = filled + check.
- HUD → glass overlay strip ON the chart (top-left), not a row above it; quant readout right-aligned.
- Canvas → add session-volume clock (radial, today's volume vs 20D avg) as corner overlay; add R-ladder rail already specced — render as glowing stepped line, not plain dashes.
- Plan pane → sticky order-ticket look: Entry/Stop/Target as large mono rows with drag handles on chart linked (spec exists — finish it); calc result shows shares + ₹ risk + R:R in one ticket block.
- Open/close: `<dialog>` scale+fade on `heavy` spring; Esc already works.

## 5. Breadth Command — instrument by instrument

**Now (Certain):** heartbeat 180px + 6% regime bands + 50% ref; 180° net gauge + 20 ticks; A/D river 60 sess; 4×40px ridgelines; NH-NL diverging + net line; thrust lamps (90th pct, 600ms bloom); Stockbee dial; XP dial + bands + hover inputs; McClellan (rana/ema19/39, ±100 guides); regime clock 60-seg ring; 2×3 grid; drag-scrub + pin.
**Upgrade (all canvas-2D, no vendor):**
- Heartbeat → area + line + last-value glow dot + regime bands at 10% (from 6%); add 50% dashed + ±2σ dotted envelope.
- Net gauge → 240° sweep, tick labels at −100/0/+100, needle with motion-blur trail (2 frames).
- A/D river → gradient fill (green up / red down, alpha by magnitude) + center-line glow.
- Ridgelines → horizon charts (mirrored, 3 bands) — 3× density in same 40px.
- NH-NL → bars with rounded caps + net as glowing stepped line.
- Thrust lamps → lamp + 20-session mini-bar history under each (shows WHY it lit).
- XP dial → band arcs colored (fear/greed zones) + hover tooltip already there — add p10/p20 band readout.
- McClellan → zero-line glow + ±100 zones shaded; crossover dots where ema19 crosses ema39.
- Regime clock → ring segments with hover = that session's breadth%; center word + state sentence already — add flip-date marker tick.
- Grid → heartbeat full-width stays; second row becomes XP · Clock · McClellan (already B5) — add drag-to-reorder? No: keep fixed, add fullscreen-per-instrument (click expands to modal canvas).

## 6. Map view — sector → card → chip

**Now:** sectorhead (rank pill, RS, breadth, turnover, TV copy), grouphead, indhead, 380px cards, cardhead HUD, 70×30 chips (ticker/value/badges), seq boxes, legend, session scrubber.
**Upgrade:**
- Sectorhead → sticky glass bar with rank medal + RS hero numeral + breadth bar + turnover mono + TV copy icon-button. Sticky already proposed — make it glass.
- Cardhead → mood word in Fraunces italic + breadth bar + RS chip; HUD row-2 collapses into hover popover (quiet-cards already hides — go further: hover reveals).
- Chips → ticker 11px/800 + value bar underlay (fill ∝ |return|/span) + badge dot (not corner badge) — badges-off default already; dot keeps signal without noise.
- Seq boxes → 7px heat squares with gap for missing sessions (already) — add hover = that session's return tooltip.
- Scrubber → full-width transport bar under map with playhead + regime ticks; drives map + breadth + radar together (globalize existing per-view scrub).

## 7. Heatmap (Finviz treemap canvas)

**Now (Certain):** D3 squarify ratio 1, 7-stop palette per-window spans, null hatch, size labels, hover 1.06 + outline + DOM tooltip with all-window bar strip, 40px grid hit-test, sector zoom + breadcrumb + Esc, 300ms wave.
**Upgrade:**
- Tiles → inner glow on top-decile RS tiles, 1px top-light on all tiles (drawn, not DOM).
- Hover → fisheye: tile 1.12 + neighbors pushed 4px (same helper as flow) + tooltip gains spark strip (already has bar strip — add ADTV + setup icons row).
- Zoom → breadcrumb becomes pill trail with spring; zoomed sector gets backdrop dim (other sectors 0.18 alpha — same as V00A atlas language).
- Window change → keep wave, add direction: gains sweep left→right, losses right→left (reads as flow).

## 8. Flow beeswarm

**Now (Certain):** 14 sector columns by median, 2–98pct clamp with edge markers, r 2–6px sqrt, dodge, null tray, violin 8%, hover 1.6 + glow + neighbor push, DOM mini-card, footers (breadth/median/Δ), brush band, lenses wave, shortlist ring, Play 1.2s + 12-trail.
**Upgrade:**
- Particles → additive-blend core + halo for setup names (radar names glow, rest dim to 15% already on shortlist toggle — make it default lens).
- Trails → Play trail already 12 positions — color by window direction (green trail rising, red falling).
- Hover → Voronoi nearest-pick (no hunting in dense columns) + crosshair to axes.
- Footers → add spark of column median last 8 windows (tiny canvas per footer, precomputed).
- Lenses → add "NEW tonight" pulse ring (2s, then steady) + stage lens already — add confluence lens (2+ setups glow).

## 9. RRG

**Now:** canvas + legend + note + multiples toggle + table (ratio/momentum/heading).
**Upgrade:**
- Quadrant → shaded glow fields (Leading green 8% / Lagging red 8% / other 3%) + quadrant labels IN the field, not in legend.
- Tails → additive comet with head glow + heading arrow at head; selected sector tailopaque, rest 0.35.
- Table → add spark-trail cell (10-dot mini trail per sector) + heading arrow glyph.
- Multiples → small-multiple panels get shared crosshair (hover one = dot lights in all).

## 10. Matrix table

**Now:** toolbar (grains, sort, count, CSV), columns (dir/rank/state/Δ/1D/5D/20D/63D/breadth/rVol/ADTV/setup/coverage/concentration).
**Upgrade:** sticky header with sort glow; state tokens get family-color dot + word; rank-Δ gets ▲▼ sized by |Δ|; 1D/5D/20D/63D cells get heat underline (intensity ∝ value/span); breadth cell gets mini bar; setup badge becomes glow pill linking to radar; row hover lifts + cross-highlights map card. CSV export gains PNG snapshot of filtered table (canvas draw, G32-adjacent).

## 11. Track record

**Now:** headline, fresh, tier chips, daylist, dayhead, agg, table (p0, r1–r63, mfe/mae, flags), honesty note.
**Upgrade (biggest trust-surface win):**
- Headline → hero stats: win-rate donut + median-R mono + n, with regime-split mini bars (BULL/CHOP/BEAR).
- Daylist → calendar rail (dots colored by day P/L, size by n) + list; click = day loads.
- Table → r-cells get heat fill (green/red alpha by value), mfe/mae get range-bar cell (low—●—high per row), flags get icon dots.
- Agg → equity-curve canvas (cumulative R over days) + drawdown bars underneath. Single most persuasive graphic in the product; data already in payload.

## 12. Tape + pulse + ribbons + filterbars + stepper + S-screens

- **Tape blocks:** every `.tape-v` gets inline bar or dot (breadth→bar, slope→arrow sized by |Δ|, vol ratio→gauge tick). Numbers stay snapped.
- **Pulse strip (36px):** add regime dot pulse (once, not loop) + session date mono + SCRUB affordance (click = jump to breadth scrub).
- **Sector ribbon / rank strips / themeribbon:** pills get RS-sorted gradient border (top-3 glow), hover lifts; flowcanvas particles get additive blending + pause offscreen.
- **Pro filterbar + beginner filterbar:** search input gets ⌘K hint + recent-symbols dropdown; universe select becomes segmented pills; min-ADTV becomes slider with live count (`1,036 dimmed` already computed — show it on the slider).
- **Stepper:** steps get progress connector line + completed check; S-screens get scroll-reveal (IntersectionObserver, transform-only).
- **S1/S3/S4:** S1 weather card gets ambient glow + big Fraunces mood word; S3 story gets plan-on-chart thumbnail (reuse mini painter); S4 checklist rows get the P-row bento treatment (§1).

## 13. New listings + Focus Zone + analogs + banners + footer

- **NL strip lanes:** lane tabs (IPO/SME/RL) become segmented control; row mini-charts already paint — add floor/ceiling lamp dots.
- **Focus Zone:** zone header gets rank-medal list (1–8) + deterioration ⚠️ pulse-once; cards reuse §2 card — no second card design ever.
- **Analogs strip:** 3 analogs become 3 mini equity sparklines (+2.1% / +6.8% / −1.2%) instead of text.
- **Session-clock / surveillance / degraded / frozen banners:** single banner stack component (icon + one line + hover detail), color by severity; clock banner gets live IST countdown to 15:30 (text, 1/min tick — not animated value).
- **Footer:** keep compliance line; add build-session + data-date mono chips (provenance at a glance).

## 14. Settings modal (3 tabs)

**Now (Certain):** Gates tab (master switch + impact bar + 5 gate cards + lifecycle criterion), Services tab (Chartsmaze / FYERS with hardcoded App ID + username + auth sync / exchange links), Diagnostics tab (CSB vs Abbott case study). Serviceable, looks like a form.
**Upgrade:**
- Impact bar → live donut (clean vs disarmed) + animated count on open (one-shot, snapped end value).
- Gate cards → severity color edge + pass/fail spark after apply; lifecycle criterion gets stage-flow diagram (Forming→Running→Played as 3 chips with arrow).
- Services → mask App ID/user (show `MKT9K···` + `S···R`, reveal on click) — hardcoded PII in shell is a privacy smell (Certain: shell.html:977).
- Diagnostics → case-study becomes side-by-side candle thumbnails (CSB fail vs Abbott pass) with gate annotations. Most educational surface in the product — make it visual.

## 15. Global interaction + WebGL decision

- **Ctrl+K palette:** symbols/themes/setups/regime jumps + recent + `?` help. Biggest navigation win, ~150 lines, no payload change.
- **Compare mode:** pin ≤4 names → overlaid candles + RS sparklines in workspace. Reuses TV engine.
- **Scenario cursor:** finish drag-entry/drag-stop on drawer + workspace with live ₹ readout (spec exists — highest trading-value interaction).
- **PNG export:** stock-story card → `canvas.toDataURL` download (G32). Shareable output = perceived completeness.
- **WebGL verdict:** pilot ONE surface (Flow glow-field OR Sector Landscape bars: height = RS, color = breadth, glow = rVol) in raw WebGL2 (~15KB inline, no three.js). Gate behind `--gpu` build flag + budget check; skip if artifact >8MB. Do NOT convert heatmap/cards first — DOM+canvas already wins there. (Assumption: 15KB estimate from comparable raw-WebGL scatter pilots; verify by building.)

## 16. Phased roadmap (perceived impact / effort)

- **P0 polish (days):** global language (§G1–6) + card rows (§2) + drawer (§3) + tape micro-bars (§12). No payload change, no vendor, all probe-verifiable.
- **P1 canvas wow (1 wave/view):** workspace ticket (§4) + breadth horizons/equity (§5, §11) + heatmap/flow/RRG glow (§7–9) + palette + cross-highlight (§15).
- **P2 WebGL pilot:** one surface behind `--gpu`, budget-gated, reduced-motion static fallback.
- **P3 interactions:** compare mode + scenario cursor + PNG export + global scrub.

*All claims trace to files named above. Rendering-behavior claims are Certain (read); effort/cost claims are Likely: (estimates); shader-size is Assumption: (verify by building).*
