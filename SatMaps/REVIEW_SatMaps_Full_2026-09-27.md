# SatMaps — Full System Review

**Reviewer**: OpenCode Autonomous Review  
**Date**: 2026-09-27  
**Scope**: Complete SatMaps repository (`C:\Users\satta\Downloads\koreanguy\SatMaps`)  
**Purpose**: Evaluate the complete financial analytics, setups, breadth, setup plans for EOD market breadth, thematic analysis via NSE bhavcopy, and swing trading support for NSE equity market.  
**Status**: Assessment only — no code changes authorized.

---

## Executive Summary

SatMaps is a **highly sophisticated, well-engineered EOD market analysis tool** for the NSE equity market. It has achieved a level of quantitative rigor that is rare in retail trading tools — it maintains a strict anti-hallucination contract, publishes empirical base rates, refuses to make claims when evidence is thin (n < 50), and enforces a single-builder architecture. The tactical setup detectors (Episodic Pivots, IPO Breakouts, MA Pullbacks, Volatility Squeezes) are genuinely institutional-grade, and the breadth analytics are comprehensive.

**However**, the project exhibits significant architectural tension between its ambitions and its execution state: the builder has grown to ~9,200 lines, the repository carries substantial technical debt from abandoned design directions (V2/RTS/game mechanics, Desk V2), and there are multiple known P0 defects still open. The tool is **operationally excellent but architecturally strained**.

**Verdict**: The core financial analytics and setup detection are **sound and arguably best-in-class for a retail tool**. The breadth and thematic analysis are **strong**. The swing trading support is **well-designed but has critical gaps in execution tracking and position management**. The overall engineering quality is **high but the maintenance burden is growing faster than the value being added**.

---

## 1. Architecture & Engineering Quality

### 1.1 Strengths

| Aspect | Assessment |
|---|---|
| **Single-builder architecture** | Enforced and documented. `build_theme_matrix.py` is the sole map generator. This is a real strength — no divergence. |
| **Offline output** | 100% self-contained HTML, zero runtime servers. The 2026-09-16 charter amendment is honored. |
| **Stateful builder** | Snapshot store in `history/` enables multi-session rank deltas, setup age, true regime flip dates. This is genuinely innovative. |
| **Verification-first culture** | Playwright test suites for every wave (W1–W11), DOM-based verification (not screenshots), independent Python cross-checks. |
| **Anti-hallucination contract** | Strict refusal to publish rates when n < 50. The calibration document is the truth source. |
| **Columnar payload encoding** | W3 reduced payload from 6,063 KB to 1,619 KB (73%). Significant engineering achievement. |
| **Gates system** | `config/gates.json` with bootstrap CIs, policy matrix, admission tally — institutional-grade decision tracking. |

### 1.2 Concerns

| Concern | Severity | Detail |
|---|---|---|
| **Builder monolith** | 🟡 Important | `build_theme_matrix.py` is 9,179 lines. Despite being a single builder, this is too large for a single file. It contains data ingestion, computation, chart generation, HTML template emission, and payload encoding. Extraction of computation modules into `ui/js/` helpers has started but the Python side remains a monolith. |
| **Stale design artifacts** | 🟡 Important | `deepdive/` (4 PDFs), `design/archive/` (25+ reviews), `ml/` (Lorentzian GBM experiments), `tasks/plan.md` (Desk V2 spec) — significant effort invested in directions that were dropped by owner decision. These create confusion about what the project actually is. |
| **Build warnings** | 🟢 Minor | `_bug_build_err.txt` shows 16 content-date collisions in the bhavcopy store (files where filename date ≠ `DATE1` column date). The current fix resolves by content date, but the nightly downloader still doesn't assert the fetched date. |
| **Fragmented tooling** | 🟡 Important | 296+ scripts in `tools/` with inconsistent naming (`_prefix`, `build_`, `test_`, `verify_`, `probe_`, `inspect_`). Many are one-off experiments. No clear taxonomy. |
| **Orphaned code** | 🟢 Minor | `ui/js/levels.js` exists but is not referenced from `shell.html` or `app.js` (confirmed by BUG audit). |

### 1.3 Architecture Verdict

The architecture is **sound at the conceptual level** (single builder, offline output, stateful computation, client-side rendering). The main risk is **maintainability** — as the builder grows, the cost of each change increases. The W15 template extraction (7,798→2,023 lines) was a step in the right direction, but the builder has since grown again. **A dedicated extraction of the computational core into a separate Python module (imported by the builder) would significantly improve maintainability.**

---

## 2. Data Pipeline & Bhavcopy Ingestion

### 2.1 Current State

| Component | Status |
|---|---|
| **Bhavcopy store** | 4,045 files, 2010 → current session. Sizeable historical record. |
| **Content-date validation** | Active but shows 16 known mismatches between filename dates and `DATE1` column dates. |
| **Phantom session fix** | 2026-09-14 (non-trading Monday) served 2026-09-11's file. Fixed by content-date resolution. |
| **Universe taxonomy** | Screener hierarchy + manual join. 2,561 industry-mapped, 347 ETFs, 14 unclassified (for 2026-09-18). |
| **Earnings events** | `earnings_events.parquet` built (14,280 filings → 1,317 events). Backend complete. |
| **Announcements** | 34,827 filings. Chartsmaze ingest active but session expired (owner OTP needed). |

### 2.2 Gaps & Risks

1. **Nightly downloader date assertion**: The root cause of the phantom session and content-date collisions is still not fixed at the ingest layer. A file with a mismatched `DATE1` could silently corrupt a session's analysis. **This is a P0 data integrity issue.**

2. **PREV_CLOSE compounding**: Documented as "right in principle, untested in practice" (BUILD_MAP §9). Corporate action adjustments (splits, bonuses) need validation against known cases.

3. **Bhavcopy SERIES column handling**: T2T series (`BE`, `BZ`, `SM`, `ST`) are now tagged (`is_t2t`), but the builder's `SERIES_KEEP = {"EQ", "BE", "BZ"}` means SME series (`SM`, `ST`) never reach the price universe. This is disclosed but may silently exclude a segment of the market.

4. **Index benchmark staleness**: `data/market/reference/indices.parquet` ends 2026-09-04, so RRG uses a self-computed composite benchmark instead of the real Nifty. This is disclosed in the UI but is a known compromise.

5. **No data freshness monitoring**: There is no automated check that the bhavcopy store is current. The owner must manually verify.

### 2.3 Recommendations

- Add a `DATE1` assertion gate in the nightly downloader (referenced as open thread #1 in BUILD_MAP §9, still open after 12+ days).
- Validate PREV_CLOSE compounding against at least one known split case (e.g., a stock that had a 1:5 bonus).
- Add a data freshness dashboard or simple check: "latest bhavcopy date vs today."
- Consider adding SME series to the universe with appropriate filtering (they represent a real market segment).

---

## 3. Market Breadth Analytics

### 3.1 Coverage

SatMaps implements an extensive breadth analytics suite, documented in `CALIBRATION.md` and derived from the `manas_os/design/knowledge/MARKET_BREADTH_V2_REVERSE.md` spec:

| Metric | Implemented | Status |
|---|---|---|
| Net breadth (advances/declines/flat) | ✅ | Verified via Playwright |
| % above 10/20/50 DMA | ✅ | |
| Stockbee 5/10-day ratios | ✅ | |
| 6-month high/low counts | ✅ | |
| Net NH-NL ratio | ✅ | |
| Fosback HL Logic Index | ✅ | |
| ≥15%-in-5 / ≥25%-in-20 counts | ✅ | |
| Breadth thrust compounding | ✅ | Fixed W1 (was additive, now compounded) |
| 60-session SVG breadth sparkline | ✅ | W6 |
| Regime classification (BULL/CHOP/BEAR) | ✅ | With substates |
| 5-day breadth slope | ✅ | Dynamic flip date derivation |
| 25-session universe volume ratio | ✅ | |
| MBI (Market Breadth Index) 6-column | ✅ | W11 (ratio10/20/50/200, NH-NL, r45) |
| Breadth command flow | ✅ | `breadth_command.js`, `breadth_flow.js` |

### 3.2 Assessment

The breadth analytics are **the strongest aspect of SatMaps**. The regime classification engine (from unidesk Market Breadth V2.0) is well-calibrated: 109 CHOP sessions, 15 BULL, 2 BEAR across 126 sessions. The empirical base rates are published and honest.

**What is genuinely excellent**: The regime substates (NARROWING, DETERIORATION, etc.) and the dynamic flip session derivation (no hardcoded lookback) show deep understanding of market microstructure.

**What is missing**:

1. **Volatility ratio** — documented as "derivable from same files" but not implemented (BUILD_MAP §6, §9).
2. **Upper/lower-half ratio** — same status.
3. **Volume counts** — same status.
4. **McClellan oscillator** — listed in Desk V2 plan (tasks/plan.md) but not in current tool.
5. **Breadth thrust signals** — the compounding fix is in place, but there's no automated breadth thrust detection/alert.

### 3.3 Recommendations

- Implement the three derivable-but-missing breadth metrics (volatility ratio, upper/lower-half ratio, volume counts) — they are explicitly identified as TODOs and are one per-session pass away.
- Add breadth thrust detection as a visual/audible alert.
- Consider adding sector-level breadth (not just universe-level) for the thematic analysis.

---

## 4. Thematic Analysis

### 4.1 Coverage

| Feature | Status |
|---|---|
| Screener hierarchy (4-level) | ✅ sector → industry group → industry → sub-industry |
| Industry matrix (Band 2) | ✅ Multi-grain (59 industries, 14 sectors, 186 sub-industries) |
| Dynamic strength auto-sorting | ✅ RS20*2 + RS63*1 + breadth + bounded rVol |
| Sector leadership ribbon | ✅ Top 8 sectors, click-to-scroll |
| Hot themes ribbon | ✅ Particle flow, top leading sub-industries |
| RRG (Relative Rotation Graph) | ✅ Sector composites, 14-session RS-Ratio/RS-Momentum |
| Thematic rVol | ✅ Per-theme |
| Thematic turnover (₹ Cr) | ✅ Per-theme |
| Group RS excess | ✅ Per-theme |
| Band 4 state tokens | ✅ ACCEL, PERSIST, FADE, DETER, NEUTRAL |
| 5D rank deltas | ✅ From snapshot store |
| Reactor Scale activity | ✅ |
| Strong Start (★ open drive) | ✅ Wealytics ingest |
| Volume Action (churn vs move) | ✅ |
| Institutional Thrust detection | ✅ rvol20 ≥ 2.0 + c ≥ max(4.0, 1.5*ADR20) |
| Swing Z-Score Oscillator | ✅ |
| RMV (Relative Measured Volatility) | ✅ Pine Script indicator |
| Pocket Pivots | ✅ |
| Burst Power | ✅ |

### 4.2 Assessment

The thematic analysis is **comprehensive and well-implemented**. The dynamic strength auto-sorting (W8) fixed a real defect where high-turnover sectors (Financial Services ~₹26k Cr) permanently anchored the top regardless of negative returns. The Band 4 state token system provides a clean visual language for theme lifecycle stages.

**What works well**: The 5D rank deltas from the snapshot store are a genuinely useful feature — they show whether a theme is accelerating or decelerating relative to its own history.

**What is missing**:

1. **Cross-theme correlation** — no analysis of which themes move together (e.g., do Pharma and IT always diverge?).
2. **Theme persistence scoring** — the Band 4 states are good, but there's no quantitative persistence metric (how many consecutive sessions has a theme been ACCEL?).
3. **Theme rotation velocity** — how fast are themes rotating? This would be valuable for swing trading timing.
4. **Seasonal/calendar theme patterns** — no analysis of which themes tend to lead in which months/quarters.
5. **Thematic ETF overlap** — no analysis of whether ETF holdings overlap with leading themes.

### 4.3 Recommendations

- Add theme persistence scoring (consecutive sessions in ACCEL/PERSIST).
- Add theme rotation velocity as a market regime indicator.
- Consider adding a correlation heatmap between sector composites (could be computed from snapshot store and rendered client-side).

---

## 5. Setup Detection & Tactical Radar

### 5.1 Coverage

| Detector | Status | Empirical Edge |
|---|---|---|
| `DELAYED_EP` | ✅ Fully implemented | **56.1% win rate, +1.20% mean, +7.7pp edge** — strongest setup |
| `EP_EVENT` | ✅ Earnings-anchored | Replaces signature-only detection |
| `EP_DELAYED` | ✅ Date-anchored drift | Post-earnings hold >70% range |
| `EP_AHEAD` | ✅ Forward candidates | ESTIMATED mode (no forward intimations yet) |
| `UNVERIFIED` | ✅ Honest flag | Signature hits without calendar row |
| `IPO_BREAKOUT` | ✅ ≥12 sessions, base ≤28% | 49.4% win (neutral overall, 53.8% in ₹1-10 Cr) |
| `MA_PULLBACK` | ✅ Above 50/200 DMA, rVol ≤1.2 | 45.2% raw (negative edge — gate added) |
| `SQUEEZE` | ✅ 3-session ATRP <0.78 | 47.8% raw (no directional edge alone) |
| `DAY1_EP` | ✅ Published as failing | **43.1% win rate, -0.93% median** — explicitly labeled as avoid |

### 5.2 Assessment

The setup detection is **the most quantitatively rigorous component of the entire tool**. The explicit publication of failing detectors (DAY1_EP at 43.1%, SQUEEZE at 47.8%, MA_PULLBACK at 45.2%) is a rare and praiseworthy practice. The calibration document's anti-hallucination contract (refusing to publish BEAR rates when n=0) is a genuine engineering achievement.

**What works exceptionally well**:

- The `DELAYED_EP` detector is genuinely the highest-edge setup (56.1% win rate) and the tool correctly promotes it over raw Day-1 EP chasing.
- The earnings-aware EP detector (`EP_EVENT`, `EP_DELAYED`, `EP_AHEAD`, `UNVERIFIED`) replaces the signature-only approach with calendar-anchored detection — a significant methodological improvement.
- The tradeability hazard gates (T2T, CIRCUIT_2PCT, LOW_LIQUIDITY, ILLIQUID) prevent users from taking positions they cannot actually exit.
- The position sizing engine (baseHi/baseLo/ATR stop, capital/risk constraints) is mathematically correct and client-side.

**What is missing or weak**:

1. **No backtest engine** — Listed as G33 (Large effort). The tool shows base rates but cannot run a proper event-driven backtest with realistic fills, slippage, and selection-funnel reproduction. This is the single biggest gap for swing trading support.
2. **No watchlist persistence across sessions** — `localStorage` watchlist is browser-bound and not synced.
3. **No stop-loss trail management** — The G45–G53 base-lifecycle chain is partially implemented (G48 stages live) but the full lifecycle (forming → breaking → running → played) needs completion.
4. **G44 CATALYSED EP magnitudes suspect** — 91.4% win rate, +204% avg return is flagged as "magnitudes suspect" in SESSION_HANDOFF. The base_end/pivot alignment needs verification.
5. **No multi-timeframe setup detection** — All setups are daily-timeframe. No weekly or intraday setup detection exists.
6. **No risk/reward pre-filter** — Setups are not filtered by potential R-multiple before appearing on the radar. A setup with 1.5R potential and one with 5R potential appear side by side.
7. **Base store column-shift bug** (G45) was corrected but the fix was only applied 2026-09-19. Any analyses before that date used shifted data.

### 5.3 Recommendations

- **Build G33 backtest engine** — This is the highest-value missing feature for swing trading. An event-driven simulation with: entry at trigger, stop at baseLo, target at 2.5R, slippage 0.30%, selection funnel (what the tool actually published vs what it would have traded), over 126 sessions.
- Add R:R ratio pre-filter to the radar so users can focus on setups with adequate reward potential.
- Complete the base-lifecycle chain (G45–G53) to enable "played-out" detection and stage-based filtering.
- Verify G44 magnitudes with a proper base_end/pivot alignment check.
- Add multi-timeframe analysis (weekly RS for trend confirmation).

---

## 6. Swing Trading Support — Detailed Evaluation

### 6.1 What exists

| Feature | Quality | Assessment |
|---|---|---|
| Trade Plan HUD (baseHi/baseLo/2.5R) | ✅ Good | Computed on the fly, honest when no base exists |
| Position sizing calculator | ✅ Good | `shares = min(sharesRisk, sharesCap)`, ₹1.5L default, 1% risk |
| Confidence scoring (G33) | ✅ Good | 8-factor weighted score with regime multiplier |
| Itemised suppression bar | ✅ Good | Shows why candidates were suppressed |
| Top-8 capping invariant | ✅ Good | Prevents over-trading |
| `copy levels` button | ✅ Good | Copies trade plan to clipboard |
| Keyboard navigation (j/k) | ✅ Good | Sequential shortlist navigation |
| `[ ← prev ]` / `[ next → ]` in drawer | ✅ Good | Walk shortlist without closing drawer |
| `·thin` liquidity tag | ✅ Good | Discloses sub-threshold ADTV |
| Hazard badges (T2T, CIRCUIT, ILLIQUID) | ✅ Good | Prevents tradeable-but-dangerous picks |
| "Safe Execution Only" toggle | ✅ Good | Filters dangerous names by default |
| Session-clock IST banners | ✅ Good | Pre-market, 15:00 chase, square-off warnings |
| Regime position-size multiplier | ⚠️ Proposed | 0.5× BEAR / 1.0× CHOP / 1.5× BULL — owner-decision pending |

### 6.2 Gaps for swing trading

1. **No trade logging/execution tracking** — The journal/positions system (Task 9-10) is partially implemented but not fully wired. Open positions store `lastClose: null` and never render speculative P/L — this is correct but incomplete. There is no P/L tracking for closed trades, no win-rate tracking for the user's actual trades, and no performance analytics.

2. **No exit strategy framework** — The tool gives entry, stop, and target. But there's no trail-stop logic, no time-stop logic, no partial-exit logic, and no trailing-to-target logic.

3. **No watchlist cross-session tracking** — The localStorage watchlist doesn't persist across sessions reliably and doesn't track performance.

4. **No risk heat aggregation** — The U2 adaptation (sum risk across checked watchlist, heat map) is spec-only and not implemented.

5. **No post-trade review** — There's no mechanism to review what happened after a trade was taken (did it hit target? stop? how long did it take?).

6. **No screening for swing-specific criteria** — The radar is designed for EOD setups. There's no filter for "swing-friendly" characteristics (e.g., minimum ADTV for entry/exit, no T2T, no circuit-locked names).

### 6.3 Recommendations

- Complete the journal/positions system with full P/L tracking and win-rate analytics.
- Add a trade review dashboard: "Here's what happened to your last 10 trades."
- Implement the risk heat aggregation in S4 Watch.
- Add a "swing-ready" filter toggle: ADTV ≥ ₹2 Cr, not T2T, not circuit-locked, base age ≥ 5 sessions.
- Add exit strategy options: trail stop, time stop, partial exit.

---

## 7. UI/UX & Visualization

### 7.1 Strengths

- **5 views** (Cards, Scatter, RRG, Radar, Matrix) all functional and DOM-verified.
- **Beginner funnel** (S1 Tonight → S2 Map → S3 Stock Story → S4 Watch) is a genuinely good UX decision. The plain-language narratives reduce the jargon barrier significantly.
- **LuxAlgo-style interactive candlestick engine** with TradingView Lightweight Charts v4.2, crosshair, wheel zoom, layer toggles — this is excellent.
- **FLIP animations** for card reordering are smooth and purposeful.
- **Density modes** (sm/md/lg) with localStorage persistence.
- **Mode switcher** (Beginner/Pro) preserves all Pro features while simplifying beginner surfaces.
- **`prefers-reduced-motion`** honored globally.
- **Compliance footer** on every screen — "Analytics tool — not investment advice."
- **`@media print` stylesheet** for S4 one-page morning trade plan.

### 7.2 Concerns

| Concern | Severity | Detail |
|---|---|---|
| **Payload size** | 🟡 Important | `market_map_2026-09-22.html` is 27,153 lines, ~4.2 MB. Despite W3's 73% reduction, subsequent features (W7–W11) have grown it again. The CSS/JS CSS truncation tripwire is active (`APP_CSS < 30 KB or APP_JS < 100 KB`). |
| **Build time** | 🟢 Minor | The builder is slow due to 253-session history loading, candle buffer packing, and parquet writes. |
| **Chart workspace complexity** | 🟡 Important | The interactive HTML5 chart workspace (W10) is feature-rich but adds significant JavaScript complexity. The TradingView Lightweight Charts integration is good but the dual-engine approach (Canvas 2D + TradingView) creates maintenance overhead. |
| **Beginner surfaces not fully realized** | 🟡 Important | `DESIGN_BEGINNER_V3.md` specifies the full funnel, but the actual implementation in `market_map_2026-09-22.html` shows the V1 redesign, not the full V3 funnel. The W9 implementation was a step toward V3 but the complete funnel (especially S1 Tonight with weather card and S4 Watchlist with position sizing) needs verification that it matches the spec. |
| **Color contrast issues** | 🟢 Minor | W15 fixed chip ink (627→0 AA fails), but the `#6b7a8e` → `#7d8da0` adjustment (4.1:1 → 5.3:1) shows that contrast is marginal. |
| **No dark/light mode** | 🟢 Minor | Only dark theme exists. |
| **Tooltip density** | 🟢 Minor | The microstructure grid has 17 metrics — even in Pro mode this is dense. The beginner surfaces reduce this appropriately. |

---

## 8. Code Quality & Maintainability

### 8.1 Python Side

| File | Lines | Assessment |
|---|---|---|
| `build_theme_matrix.py` | ~9,179 | Monolithic. Contains data loading, computation, chart generation, HTML emission, payload encoding. Needs modularization. |
| `live_server.py` | 515 | Well-structured. FastAPI + WebSocket + FYERS integration. Clean separation. |
| `v01_sizing.py` | Small | Pure function, good. |
| `v02_surveillance.py` | Small | Good. |
| `v03_policy.py` | Small | Good. |
| `tools/` | 296+ scripts | Inconsistent quality, many one-offs. |

### 8.2 JavaScript Side

| File | Assessment |
|---|---|
| `ui/js/app.js` | Main application logic. Large, handles all view switching, drawer, interactions. |
| `ui/js/card.js` | Card rendering and interactions. |
| `ui/js/chart_tv.js` | TradingView Lightweight Charts integration. Well-structured. |
| `ui/js/indicators.js` | Client-side quant calculations (AVWAP, RMV, ADRMax, BurstPower, ChopScore, EMA). Modular. |
| `ui/js/today.js` | TODAY landing screen (Desk V2). |
| `ui/js/explore.js` | Navigation router. |
| `ui/js/breadth_command.js` | Breadth charts. |
| `ui/js/levels.js` | **ORPHANED** — not referenced from shell.html or app.js. |
| `ui/js/motion.js` | Physics/motion engine. |
| `ui/js/journal.js` | Journal/positions. |

### 8.3 Specific Issues

1. **Builder lacks type hints for public API** — Despite `from __future__ import annotations`, the builder functions have inconsistent type annotations. A typed interface would help with the extraction of computational modules.

2. **Magic numbers scattered** — `CANDLE_WINDOW_BARS = 120`, `IPO_IDENTITY_REL`, various thresholds are embedded in the builder without a centralized constants module.

3. **The `_` prefixed files** (`_pa_patch_rewrite.py`, `_launch_fixes.py`, `_hb_plan_append_bc.py`, etc.) are clearly debugging/probe scripts that should be cleaned up or moved to `tools/` with proper naming.

4. **No Python package structure** — The builder is a flat script, not a package. There's no `setup.py`, `pyproject.toml`, or `requirements.txt`. Dependencies (numpy, pandas, duckdb) are implicit.

5. **JavaScript has no module system** — All JS is bundled into the HTML. There's no import/export, no bundler, no linter configuration visible.

---

## 9. Security

### 9.1 Assessment

| Area | Status | Notes |
|---|---|---|
| **No secrets in code** | ✅ | FYERS credentials loaded from `.env`, not hardcoded. |
| **No SQL injection** | ✅ | Uses DuckDB parameterization in research scripts. |
| **No XSS** | ✅ | HTML is generated, not user-input-driven. |
| **External data treated as untrusted** | ✅ | Bhavcopy, announcements, and taxonomy files are parsed defensively. |
| **CORS middleware** | ✅ | `live_server.py` has `CORSMiddleware` with `allow_origins=["*"]` — this is permissive but acceptable for a local daemon. |
| **No auth on live server** | ⚠️ | The live server on port 8765 has no authentication. Anyone on the machine can connect. |
| **File system paths** | ⚠️ | Hardcoded Windows paths (`C:/Users/satta/Downloads/...`). Not portable. |

### 9.2 Recommendations

- Add a simple auth token or at least bind the live server to `127.0.0.1` only (it does this, but the CORS is wide open).
- Replace hardcoded paths with configurable paths.
- Add `.env` to `.gitignore` if not already.

---

## 10. Performance

### 10.1 Build Performance

| Metric | Status |
|---|---|
| **Builder execution time** | Not measured in the review. With 253-session history, 4,045 bhavcopy files, and 2,561 symbols × 120 candles, this is likely 2-5 minutes. |
| **Snapshot store writes** | Parquet format is efficient (~200 KB/session). |
| **Payload generation** | W3's columnar encoding reduced HTML size by 73%. But subsequent features have grown it back to ~4.2 MB. |

### 10.2 Runtime Performance

| Metric | Status |
|---|---|
| **HTML file size** | ~4.2 MB (27,153 lines). Browser parsing time is noticeable on first load. |
| **Candle buffer** | 120-session universal candle store for all 2,565 stocks. Decompressed client-side via `DecompressionStream('gzip')`. ~4ms unpack time claimed. |
| **DOM complexity** | 2,900+ chips, 50+ card headers, multiple canvas elements. FLIP animations at 60fps claimed. |
| **WebSocket** | 1 Hz thematic updates, 4 Hz tick bursts. Efficient batching. |
| **CSS truncation tripwire** | `APP_CSS < 30 KB or APP_JS < 100 KB` fails the build. This is a good guardrail. |

### 10.3 Recommendations

- Add build time benchmarking to the builder output.
- Consider lazy-loading the candle store (only decompress for stocks that actually need it).
- The 4.2 MB HTML file could benefit from further compression — the 120-candle window is a significant contributor (C2 builder half note at line 56 explicitly flags this).

---

## 11. Documentation

### 11.1 What exists

| Document | Quality |
|---|---|
| `README.md` | Excellent — clear, comprehensive, lists all components. |
| `BUILD_MAP.md` | Outstanding — honest engineering log with wrong turns and lessons. |
| `CALIBRATION.md` | Excellent — empirical base rates, honest about failures. |
| `DESIGN_BEGINNER_V3.md` | Good — clear design principles, but status says "PROPOSED (plan only)." |
| `DESIGN_EARNINGS_AWARE_EP.md` | Excellent — detailed spec with build status. |
| `DESIGN_V2_ADAPTATIONS.md` | Good — clear adaptations from Unidesk v2. |
| `SESSION_HANDOFF_2026-09-18.md` | Excellent — chronological summary, remaining work, open decisions. |
| `WORK_LOG.md` | Good — execution log with verifiable milestones. |
| `WEBSOCKET_ARCHITECTURE.md` | Good — clear architecture spec. |
| `TASKS.md` | Adequate — task tracking with owner direction. |
| `tasks/plan.md` | Detailed — Desk V2 implementation plan. |
| `design/MODEL_WORK_LOG.jsonl` | 92+ records — append-only ledger. |

### 11.2 Gaps

1. **No `CONTRIBUTING.md`** — No clear guide on how to contribute to the project.
2. **No `requirements.txt` or `pyproject.toml`** — Dependencies are implicit.
3. **Stale `BUILD_MAP.md` table** — The `BUILD_GRAPH.md` board table still shows G1–G26 as TODO while `gates.json` says DONE (confirmed by BUG audit).
4. **`DESIGN_BEGINNER_V3.md` status mismatch** — Says "PROPOSED (plan only)" but W9 implemented much of it. The doc should be updated to reflect implementation status.
5. **No architecture decision records (ADRs)** — Despite `codebase-memory-mcp_manage_adr` being available, no ADRs exist in the project.

---

## 12. Missing Features — Priority Matrix

### Must-Have (Blocking swing trading utility)

| # | Feature | Why | Effort |
|---|---|---|---|
| 1 | **Backtest engine (G33)** | Without it, the tool shows base rates but cannot validate what *would have happened* if you followed its signals. This is the single biggest gap for swing trading. | Large |
| 2 | **Data freshness validation** | The nightly downloader doesn't assert fetched dates. This has caused phantom sessions and content-date collisions. | Small |
| 3 | **Trade logging & P/L tracking** | The journal/positions system is partially built but not complete. Without it, there's no feedback loop for the trader. | Medium |
| 4 | **Risk heat aggregation** | Sum risk across watchlist. Prevent over-exposure. | Small |

### Should-Have (Strongly recommended)

| # | Feature | Why | Effort |
|---|---|---|---|
| 5 | **Three missing breadth metrics** | Volatility ratio, upper/lower-half ratio, volume counts — explicitly identified as derivable but not implemented. | Small |
| 6 | **Base-lifecycle completion (G45–G53)** | Full stage tracking (forming → breaking → running → played) enables "played-out" filtering. | Large |
| 7 | **R:R pre-filter on radar** | Not all setups have adequate reward potential. Filter by minimum R:R. | Small |
| 8 | **Theme persistence scoring** | How long has a theme been ACCEL? This is valuable for swing timing. | Small |
| 9 | **Trade exit strategy framework** | Trail stops, time stops, partial exits. | Medium |
| 10 | **Build time benchmarking** | Understand and optimize the build pipeline. | Small |

### Nice-to-Have

| # | Feature | Why | Effort |
|---|---|---|---|
| 11 | **Cross-theme correlation heatmap** | See which themes move together. | Medium |
| 12 | **Seasonal/calendar theme patterns** | Which themes lead in which months? | Medium |
| 13 | **Multi-timeframe analysis** | Weekly RS for trend confirmation. | Medium |
| 14 | **Modularize the builder** | Extract computation into a separate module. | Large |
| 15 | **Clean up stale artifacts** | Remove or archive abandoned design directions. | Medium |
| 16 | **Dark/light mode toggle** | Some users prefer light. | Small |
| 17 | **ADR/ATR-based position sizing options** | Beyond the current capital/risk model. | Small |
| 18 | **Portfolio-level analytics** | If user logs multiple trades, show portfolio-level metrics. | Large |

---

## 13. Quantitative Summary

### 13.1 Setup Edge Summary (from CALIBRATION.md)

| Setup Family | n | +3D Win Rate | Edge vs Baseline | Verdict |
|---|---|---|---|---|
| `DELAYED_EP` | 43,101 | **56.1%** | **+7.7 pp** | ✅ Strong edge |
| `IPO_SETUP` | 3,223 | 50.3% | +1.9 pp | ⚠️ Mild |
| `IPO_BREAKOUT` | 778 | 49.4% | +1.0 pp | ⚠️ Neutral |
| `SQUEEZE` | 32,635 | 47.8% | -0.6 pp | ❌ No edge alone |
| `MA_PULLBACK` | 26,114 | 45.2% | -3.2 pp | ❌ Negative (gate added) |
| `DAY1_EP` | 4,229 | 43.1% | -5.3 pp | ❌ Avoid at close |
| Universe Baseline | 337,562 | 48.4% | — | Hurdle rate |

### 13.2 Liquidity Cohort Analysis

The liquidity stratification is one of the most valuable features:
- **`DAY1_EP` in `< ₹1 Cr`**: 39.7% win rate, -1.48% median → **Severe trap**
- **`DELAYED_EP` in `₹1-10 Cr`**: 52.5% win rate → **Sweet spot**
- **`IPO_BREAKOUT` in `₹1-10 Cr`**: 53.8% win rate → **Highest median edge**

The `·thin` tag and `dim`/`hide` defaults are empirically validated.

### 13.3 Regime Distribution

- **CHOP**: 109 sessions (86.5%) — the dominant regime
- **BULL**: 15 sessions (11.9%)
- **BEAR**: 2 sessions (1.6%)
- **Anti-hallucination**: BEAR rates refused (n=0 < 50)

This distribution means the tool is **most useful in CHOP**, where DELAYED_EP peaks at 57.2% win rate. The BULL regime actually disperses momentum (DELAYED_EP drops to 46.5%). This is a non-obvious finding that the calibration document correctly highlights.

---

## 14. Final Assessment

### What SatMaps Does Well

1. **Quantitative rigor** — The anti-hallucination contract, empirical base rates, and explicit publication of failing detectors set this apart from virtually all retail trading tools.
2. **EOD market breadth** — Comprehensive, well-calibrated, with honest disclosure of missing metrics.
3. **Thematic analysis** — The 4-level hierarchy, dynamic sorting, Band 4 states, and RRG are genuinely institutional-grade.
4. **Setup detection methodology** — Earnings-anchored EP detection, date-anchored delayed EP, and honest flagging of UNVERIFIED signals show methodological maturity.
5. **Engineering discipline** — Single-builder, offline output, DOM-based verification, append-only ledger.
6. **Position sizing** — Mathematically correct, constraint-aware, client-side.

### What Needs Attention

1. **Builder maintainability** — 9,179 lines is too large. Modularize.
2. **Backtest engine** — The #1 missing feature for swing trading. Without it, the tool is a radar, not a backtester.
3. **Data pipeline integrity** — Fix the nightly downloader date assertion. This is a P0 data integrity issue.
4. **Stale artifacts** — 243 files in the root directory, many are debugging probes or abandoned design artifacts. Clean up.
5. **Feature creep** — W8–W11 added significant features (Wealytics, Z-Score, institutional thrust, interactive charts) but the core swing trading workflow (trade logging, exit strategy, P/L tracking) is still incomplete.
6. **Build stability** — Content-date collisions, phantom sessions, and the Chartsmaze session expiry show that the data pipeline needs more robust monitoring.

### Bottom Line

SatMaps is **the most quantitatively honest retail market analysis tool I've reviewed**. The financial analytics are sound, the setup detection is empirically validated, and the breadth metrics are comprehensive. The swing trading support is **well-designed but incomplete** — the tool excels at identifying setups but lacks the execution tracking, backtesting, and risk aggregation needed to close the loop from signal to trade to review.

The project's main risk is **maintainability**: the builder has grown too large, the repository carries significant abandoned design debt, and the data pipeline has known integrity issues that haven't been fully resolved. The team should prioritize the backtest engine and data pipeline fixes before adding more features.

**Overall rating: 8/10** — Excellent analytics, strong engineering, incomplete swing trading workflow, and growing maintenance burden.

---

*Review generated 2026-09-27. All claims traced to source files in the SatMaps repository. No fabrication.*
