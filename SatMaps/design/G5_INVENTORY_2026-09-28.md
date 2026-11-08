# G5 inventory / pass-check prep — 2026-09-28

**Attribution-ID:** `attr-satmaps-g5-inventory-20260928-001`  
**Artifact:** `market_map_preview_signal.html`  
**SHA256:** `1D7200C713A2415AA1A2E41B4B2C3C31F4B35F81D25254F87AA1E73B70AD77D0`  
**Bytes:** 29,737,731 · **mtime:** 2026-09-28 08:35:08 IST  
**Probe:** `tools/sb_g5_inventory.cjs` (cold-load) · **report:** `views/audit/_map_probe/g5_inventory/report.json`  
**Handoff link:** [HANDOFF §20](HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md#20-g5-inventory-pass-check-prep-2026-09-28-satcodes--grok-bot)

Scope: consolidated spec §6.2 G5 pass-check (a)(b)(c). **Not started:** §7.4, GSAP CDN, new/moved arrows, invent theme ranks/seasonality, Night Edition contrast §6.2(d).

---

## Counts

| DONE | MISSING | SKIPPED | Flow/Map/Breadth/RRG survival |
|---:|---:|---:|---|
| 17 | 0 | 1 | all DONE |

Console errors: **[]**

---

## (a) Inventory checklist — Existing advanced visuals (must survive)

| Surface | Status | Shot | Evidence (DOM) |
|---|---|---|---|
| Flow | **DONE** | `survive_flow.png` | canvas painted 1572×700; Play ✓; lens ✓; shortlist ✓ |
| Map (heatmap) | **DONE** | `survive_map.png` | canvas painted 1573×820 |
| Breadth | **DONE** | `survive_breadth.png` | 4 canvases / 3 painted; instrumentHits 8/10 (heartbeat, ridge, NHNL, thrust, Stockbee, XP, McClellan, regime). Text-probe missed gauge+river (canvas-drawn labels); renderer `breadth_command.js` still mounts them — not treated as a drop vs wave0 baseline |
| RRG | **DONE** | `survive_rrg.png` | painted; multiples toggle; **12/12** panels |
| Theme cards | **DONE** | `exist_theme_cards.png` | 187 cards / 1305 chips / 1305 chip-days strips |
| Stock drawer | **DONE** | `exist_stock_drawer.png` | open NURECA; chart canvas ✓; multi-clock ✓ |
| Masthead stat row | **DONE** | `exist_masthead_50dma.png` | `>50DMA` present; 60 thick cols (slice B) |

## (a) Inventory checklist — Required new visuals

| Analytic | Status | Shot | Evidence |
|---|---|---|---|
| MBI six health columns | **DONE** | `new_mbi_bullets_t3.png` | 6 bullets / 6 fills / T3 20 cells |
| Participation waffle | **DONE** | `new_participation_waffles.png` | 3 waffles / 3 grids / won 120 |
| Regime timeline | **DONE** | `new_regime_timeline.png` | T3 20 cells + session scrubber |
| Moves worth inspection | **DONE** | `new_moves_discovery.png` | 5 move rows; **new/moved arrows not started** (owner-gated) |
| Theme ranking bump | **SKIPPED** | — | no 1D/5D/1M/3M rank series; do not invent |
| Theme drawer (§5.17) | **DONE** | `new_theme_drawer.png` | Pharmaceuticals; rs4 / waffles3 / dots144 / stack+slope+rrg; seasonality **OMITTED** (Lab row 83) |
| Stock drawer momentum | **DONE** | `new_drawer_multi_clock.png` | `#d-multi-clock` present |
| Setups / New listings | **DONE** | `new_setups_mini_candles.png` | 437 rows / 437 sparks / 437 family glyphs |
| Record beeswarm | **DONE** | `new_record_beeswarm.png` | 500 dots / 131 cal days / 4 family panels; no equity curve |
| Health (feeds) | **DONE** | `new_feed_freshness.png` | 4 freshness rows / 4 bars |
| Chip 5-session persist (chip redesign) | **DONE** | `new_chip_persist_strip.png` | 1305 `.chip-days` strips |

---

## (b) Flow / Map / Breadth / RRG survival (side-by-side)

Current cold-load shots vs pre-wave baseline (`views/audit/signal_wave0_baseline/1600x1000/`):

| Surface | Current | Baseline copy in g5_inventory/ | Dropped advanced elements? |
|---|---|---|---|
| Flow | `survive_flow.png` | `baseline_flow.png` | **No** — violin beeswarm canvas + Play/lens/shortlist still present |
| Map | `survive_map.png` | `baseline_map.png` | **No** — treemap canvas paints |
| Breadth | `survive_breadth.png` | `baseline_breadth.png` | **No** — multi-instrument host paints; 8+ instrument signals |
| RRG | `survive_rrg.png` | `baseline_rrg.png` | **No** — tails + multiples 12/12 |

Verdict: **no dropped advanced elements** vs pre-wave expectations (violin beeswarm, treemap, breadth instruments, RRG tails).

---

## (c) Motion recording

| | |
|---|---|
| Status | **CAPTURED** (Playwright `recordVideo`, not a polished product demo) |
| Path | `views/audit/_map_probe/g5_inventory/g5_motions_approx10s.webm` (~4.1 MB) |
| Contents | cold-load walk + Flow Play toggle + RRG/Breadth route + Record day FLIP |

### Motions present in build (list)

1. Flow Play + comet trails  
2. Flow lens selector  
3. Flow brush (return axis)  
4. Map sector zoom + breadcrumb + Esc  
5. Map window-change colour wave  
6. Breadth drag-scrub + pin date  
7. RRG sector tails  
8. RRG multiples toggle  
9. Record day-click FLIP (no GSAP CDN)  
10. Theme drawer wipe + section stagger  
11. Participation waffle staggered fill  
12. MBI bullet stepped L→R fill  
13. Setups row hover expand mini-candle 40→72px  
14. Chip 5-day strip fill after candle store ready  

---

## Checkpoint A readiness

**Ready to request from owner:** **YES** (for inventory prep / rendered-preview review).

Still disclosed (not blockers to *requesting*, but blockers to *claiming* G5 closed):

1. Night Edition contrast §6.2(d) **not run** this pass  
2. Owner Checkpoint A **quotation** still required before canonical rebuild  
3. Theme bump **SKIPPED** (data gap); seasonality **OMITTED** (payload)  
4. §7.4 / GSAP CDN / new-moved arrows **not started** (owner-gated / hard-disallowed)

---

## Files touched this pass

- `tools/sb_g5_inventory.cjs` (new)  
- `views/audit/_map_probe/g5_inventory/*` (shots + webm + report + baseline copies)  
- `design/G5_INVENTORY_2026-09-28.md` (this file)  
- `design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md` §20  
- `TASKS.md`  
- `design/MODEL_WORK_LOG.jsonl`
