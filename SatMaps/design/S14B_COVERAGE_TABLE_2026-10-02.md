# S-14b coverage table — §6.2 effects × E01–E12 references (FINAL)

**Attribution-ID:** `attr-satmaps-s14b-coverage-final-20261002-001`
**Status: FINAL — recorded with S-14b** (2026-10-02). Supersedes the DRAFT `attr-satmaps-s14b-coverage-draft-20261002-001` in the same path. Every §6.2 effect and every E01–E12 reference has a verdict with on-disk evidence. Every MISSING item is either queued to a graph node (S-14f for the three ports) or routed to its owning node (E03 bump → S-15, per root DEC-038/039/040).
**Method:** static source/DOM greps + cold-load probes on immutable artifacts (no rebuild this run — the sole product writer, the visual-track Codex session, held the pen throughout: `ui/js/app.js` last written 02:17:53, `ui/css/app.css` 02:18:04, build `rrg_select_pc` written 02:24).
**Probe log (this run, all foreground):**
- `node tools/_s13_morphcheck.cjs market_map_preview_visual_v1_rrg_select_pc_20261002.html` → `views/audit/spec_s14b/morphcheck_rrg_select.json` (E09 re-sample)
- `node tools/_s14b_dom_audit.cjs market_map_preview_visual_v1_rrg_select_pc_20261002.html views/audit/spec_s14b/dom_audit.json` (E10/E11/E12 marker audit; new tool)

**Artifacts cited (pinned, immutable):**

| Short | File | sha256 (prefix) | Bytes |
|---|---|---|---|
| flow_key | `market_map_preview_visual_v1_flow_mobile_key_20261001.html` | `76579b3b` | 30,877,484 |
| rrg_fix3 | `market_map_preview_visual_v1_rrg_play_pc_fix3_20261002.html` | `72c86222` | 30,883,174 |
| rrg_select | `market_map_preview_visual_v1_rrg_select_pc_20261002.html` | `93668047` | 30,885,213 |

---

## 1 · §6.2 effects-layer bullets (owner list, 2026-09-28)

| # | §6.2 effect | Verdict | Evidence |
|---|---|---|---|
| 1 | force-directed beeswarm re-sorting on window change (d3-force) | **LIVE** | S-14 suite run8 28/28 (`report.json`): force live during window change (4–5 samples), travels (mid ≠ settled, delta 71), settles at rest; vendored d3-force inlined (`ui/vendor/d3-force.min.js`) |
| 2 | violin / area shape morphing | **LIVE** | Column density violin drawn per frame (`breadth_flow.js` §5.2 `drawDensity`, 8% opacity, redrawn through the animated re-layout); mid-flight still `flow_midflight_canvas.png` shows live violin + particles |
| 3 | treemap zoom interpolation + window-change colour wave | **LIVE** | S-14 run8: wave recolours progressively mid-flight then completes; zoom interpolates (delta 252); breadcrumb names sector, zoom-out restores |
| 4 | Play mode with comet trails (Flow, RRG) | **LIVE** | Flow: `TRAIL_LEN = 12`, `TRAIL_ALPHA 0.40` (`breadth_flow.js:138`); G5 inv "Flow Play + comet trails". RRG: `rrg_fix3` packet `ok:true` 4/4 cases — tailCount 10, milestones 3/6, completed/reduced/route-away statuses, 0 console/page/remote errors (`views/audit/visual_v1_rrg_play_pc_fix3_20261002/report.json`); `playRrgTail()` with hidden/offscreen stop (`app.js:3061`) |
| 5 | line draw-in with a leading dot | **LIVE** | S-14 run8: heartbeat ink 564→5068 over ~1.9 s left→right (far end lags interior); leading dot `HB_DOT_MS 400` fade-in (`breadth_command.js:111`); reduced-motion: complete at first sample |
| 6 | staggered fills (waffles, bullets, calendar) | **LIVE** | G5 inv motions 11/12 ("waffle staggered fill", "bullet stepped L→R fill"); artifact CSS: `mbi-bullet-step` `steps(8,end)` + `--mbi-step * 70ms` delay (rrg_fix3:6164), `waffle-cell-in` + `--w-delay` (rrg_fix3:6255/6533), T3 `--t3-delay` (rrg_fix3:6213). Re-sample is CSS/DOM-level this run (frame-sampled re-run not done — limitation §4) |
| 7 | GSAP-Flip card re-rank + chip→drawer shared-element morph | **LIVE** | S-13 recorded (morphcheck frames=7 / instant 0); **fresh re-sample on rrg_select**: normal kind=`card-drawer` frames=10, mid-flight overlay ×4 samples, 0 errs; reduced kind=`card-drawer` instant frames=0, 0 errs (`views/audit/spec_s14b/morphcheck_rrg_select.json`); Flip re-rank = `renderWithFlip()` inline, no CDN |
| 8 | newsprint ticker-tape masthead | **MISSING** | `dom_audit.json`: `.ticker-wrap/.ticker-track/.ticker-item/.ticker-static/.marquee*` all 0; 0 looping header animations; masthead carries static `#band-tape` + pulse strip + static ranked strips (A5 intent, kept). Gallery E10 is the reference. → **port queued: S-14f** (DEC-049) |
| 9 | halftone print texture on area fills | **PARTIAL** | Heartbeat area fill = dot-screen (S-14 run8 halftone scan 0.47–0.49 vs 0.003 flat; `viz.js` `halftoneDots/Fill/Canvas` live in rrg_select, `vzHalftoneKeys` non-empty). **Map shading option absent** — no halftone/shading control anywhere (`dom_audit.ctlHits: []`); `heatmap.js` has no halftone call. → **port queued: S-14f** |
| 10 | cross-highlight focus+context bus | **MISSING** | `dom_audit.json`: `window.xhRegister`/`xhSet` undefined, 0 elements with `xh-*` classes (draft grep + fresh DOM check agree). Gallery E12 is the reference. → **port queued: S-14f** (bump-chart cross-highlight stays with S-15) |

Rules still binding and current: numbers snap ✓ (no count-up found; S-14 suite), reduced-motion instant ✓ (S-13/S-14 suites; E09 fresh reduced frames=0; RRG packet reduced status), offscreen/hidden pause — Flow `visibilitychange`/IntersectionObserver paths exist (`breadth_flow.js`), RRG hidden/offscreen handled with named limitation (offscreen event unit-only), 60 fps numeric remains code-verified only (carried from S-14 record).

## 2 · E01–E12 reference rows

| Ref | Effect | Verdict | Evidence / disposition |
|---|---|---|---|
| E01 | Flow beeswarm | **LIVE** | S-14 run8 (force/travel/settle); G5 inv (violin, Play/lens/shortlist, brush) |
| E02 | Treemap | **LIVE** | S-14 run8 (wave, zoom 252, breadcrumb); G5 inv |
| E03 | Bump chart + Flip cards | **PARTIAL** | Flip LIVE (S-13 + fresh E09 row); **bump chart not on the artifact** — no 1D/5D/1M/3M rank series; SKIPPED in G5 inv; routed to **S-15** (root DEC-038/039/040: dated-history slice, no invented ranks) |
| E04 | Breadth heartbeat | **LIVE** | S-14 run8 (draw-in 564→5068, leading dot, dot-screen) |
| E05 | MBI bullets + calendar | **LIVE** | G5 inv (6 bullets / 6 fills / T3 20 cells); CSS stepped fill row §6.2-6; `today.js` "fill steps left→right on load" |
| E06 | Participation waffles | **LIVE** | G5 inv (3 waffles / 3 grids / won 120); CSS `waffle-cell-in` + `--w-delay`; `breadth_command.js` is-active cells |
| E07 | RRG comet tails | **LIVE** | Flow: Trail=12 (source) + G5 inv. RRG: `rrg_fix3` packet ok 4/4 (see §6.2-4); limitation: offscreen cancellation unit-fixture only (named in packet) |
| E08 | Momentum multi-clock | **LIVE** | G5 inv (`#d-multi-clock` present) |
| E09 | Chip → drawer morph | **LIVE** | S-13 recorded + **fresh re-sample on rrg_select** (kind card-drawer, frames 10; reduced instant 0; 0 errs). Stock chips (`openCardChip`) + Flow particles (`pageCircleRect`) hand off; theme drawer spec'd wipe+stagger (§5.17) by design |
| E10 | Ticker tape | **MISSING** | `dom_audit.json` zeros (markers + loops); static strips kept (A5). → **S-14f** |
| E11 | Halftone | **PARTIAL** | Heartbeat LIVE (S-14); Map option MISSING (`ctlHits: []`; helpers exist). → **S-14f** |
| E12 | Cross-highlight bus | **MISSING** | `dom_audit.json` (undefined bus, 0 classes). → **S-14f** |

## 3 · Disposition of the MISSING items

| Item | Disposition | Where |
|---|---|---|
| E10 masthead ticker tape | Port queued with design constraints (non-click-through ribbon; pause on hover/offscreen/hidden; static list under reduced motion; must not recreate the A5 "moving click target"; ranked strips stay static) | **S-14f**, DEC-049 |
| E12 cross-highlight bus | Port queued (small inline `xhRegister/xhSet`; hover focus dims other surfaces; total-dim only, no data change) | **S-14f**, DEC-049 |
| E11 Map halftone option | Port queued (reuse `viz.js` halftone helpers; needs a perf-safe application for treemap scale) | **S-14f**, DEC-049 |
| E03 bump chart | Already routed to S-15 (root DEC-038/039/040) | S-15 |
| Port precondition | Sole-writer lane free: no build running AND no `ui/` source write within the preceding 20 min; otherwise defer with a fresh DEC note, never collide. Verified busy this run (source 02:17–02:18, build written 02:24) | S-14f acceptance |

"No CDN" ✓: `rrg_select` and `rrg_fix3` cold loads → remoteRequests: [] both (`dom_audit.json`, fix3 `report.json`); artifact contains no cdn/jsdelivr/unpkg strings.

## 4 · Limitations (named, not hidden)

- E05/E06 stagger re-sample this run is source + artifact-CSS evidence, not a frame-sampled browser re-run; the G5 inventory probe (09-28) is the frame-level prior art.
- E07 offscreen-cancellation event covered by unit fixture only (visual track's own named limitation, kept verbatim).
- Verdicts beyond the three pinned shas will age as the sole writer rebuilds; re-verdict per build when a row's artifact is superseded.
- E11-Map port needs a perf judgment (treemap ≈2,500 tiles vs the heartbeat's single band) — left to S-14f execution with a measured decision, not guessed here.
