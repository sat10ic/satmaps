## 18. §6.2 Theme drawer small multiples (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `attr-satmaps-signal-wave1-theme-drawer-20260928-001`

### 18.1 Built (PASS)

Owner-approved §5.17 clickable theme analytics drawer + §6.2 small multiples table. Visual only on existing theme/member/RRG fields.

| check | result |
|---|---|
| open path | card `.cardhead .row1` click / Enter; chip click still opens stock drawer |
| wipe / stagger | `.sig-wipe` + `.td-sec` stagger; reduced-motion snaps |
| RS strip 1D–63D | 4 cells from `medianRel1d/5d/20d/63d` |
| member-return dots | dispersion strip; click → stock + `‹ Theme` back |
| participation waffle | theme-scoped from member `above20/50/200`; LOW_SAMPLE → n/a |
| setup-family stack | Breakout / Pullback / EP / IPO / Other from setups/planFamily/ipo |
| leaders/laggards slope | top 5 / bottom 3 by `rs63Pctile`; c63% → window % |
| parent RRG tail | drawn when `DATA.rrg.sectors` matches `theme.sector` |
| seasonality heat-ring | **omitted** — Lab row 83 not present as shadow; footer + TIMING note |
| verify | `tools/sb_verify_theme_drawer.cjs` exit 0 |
| probe theme | Pharmaceuticals (n=128) · Healthcare › Pharmaceuticals |
| fonts | minFont 11 |
| console | [] |
| shots | `views/audit/_map_probe/theme_drawer.png`, `theme_drawer_full.png` |

### 18.2 Artifact

`market_map_preview_signal.html`
- mtime **2026-09-28 08:04:56 IST**
- bytes **29,713,042**
- SHA256 `725914E0284E085B4EBF83095A4A15C476188AA566CC8F04287405C4D251ED13`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`

### 18.3 Remaining §6.2 required visuals (inventory after this slice)

| item | status |
|---|---|
| Theme drawer small multiples (this slice) | **PASS** |
| Theme ranking bump chart (1D/5D/1M/3M) | **SKIPPED** — no multi-window rank series (Slice G) |
| Seasonality month heat-ring (row 83) | **OMITTED** — not in payload as shadow |
| Record outcome beeswarm | **still missing** — next unblocked candidate (`DATA.outcomes` / trackRecord exist; no beeswarm painter yet) |
| Setups mini-candles polish | **partial** — R2b mini-candles already mount; polish vs artboard 08b not done |
| RRG multiples toggle | **still missing** |
| Artboard new/moved arrows; 9px markers; §7.4; GSAP CDN | **owner-gated / hard-disallowed** |

### 18.4 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; theme bump chart (needs rank series); Record beeswarm; Setups mini-candles polish; RRG multiples; `E_market` overlaps.
