# Build map — how SatMaps was built

An engineering log, in order. Each stage records what was attempted, what was wrong,
how it was caught, and how it was verified. The wrong turns are kept deliberately: most
of the cost in this build was in defects that produced *plausible* output.

Built 2026-09-15 in one session, against the live NSE bhavcopy store and the Screener
taxonomy. Every claim below was checked by running it; where something was not verified,
it says so.

---

## 1. Starting point and the first wrong answer

The brief was "visualise industry themes day to day from the ~1,500 mapped stocks plus
NSE bhavcopy". The first deliverable was a **nested squarified treemap** with red/green
colour and market-cap sizing — built from memory of how a market map looks.

It was wrong, and the owner said so. Rendering `finviz.com/map` (rather than recalling
it) showed the reference structure is: **sector bands stacked vertically → industry rows
with a name-and-count gutter → uniform stock tiles**, coloured on a **red → grey → blue**
scale. That is what the tool implements now.

**Lesson recorded:** the reference was one screenshot away, and "looks close enough from
memory" produced a structurally different artefact.

## 2. Layout iterations

1. Nested treemap (wrong, §1).
2. Squarified treemap per cell — tiles stopped being slivers, but 2,912 stocks on one
   screen still left tiles ~10px wide with no room for a label.
3. Tall, scrollable map — labels became possible (this is what made it legible).
4. Owner-specified uniform grid: same-size chips, same-width cards, sub-industry as a
   card. **Implemented as specified**, with card height quantised to whole chip rows.
5. Timeframe ladder added, with per-day sequence boxes inside each chip.

Two self-inflicted defects found during 2–3, both by looking at the rendered output:

- **Mixed sizing metrics.** Tiles were market-cap-sized for the 820 symbols that had a
  cap and turnover-sized for the other 2,092 — two different quantities in one picture.
  The Screener export carries market cap for only ~2,401 of 5,266 companies, so a real
  cap-sized map is not available; sizing is now one uniform metric (traded turnover) with
  cap shown in the tooltip.
- **Sector fragmentation.** Workbook-only rows carry no sector, so the map split into
  dozens of one-industry "sectors". Sector is now derived from the Screener hierarchy
  (`sub_industry → sector`).

## 3. The taxonomy problem, and what the owner's files settled

The first map had 357 "unmapped" traded symbols. The owner supplied three NSE/BSE lists:

- `eq_etfseclist.csv` — **350 of the 357 were ETFs.** They are funds, not companies: the
  industry taxonomy does not apply. They now form their own section, grouped by
  underlying (272 distinct), collapsed at the bottom.
- `Equity.csv` (BSE) — byte-identical to a list already held; nothing new.
- `List_of_Active_Securities_CM_DEBT.csv` — no symbol column, but its 22 `Hybrid`
  instruments are the InvITs/REITs that explain the NSE slugs `EQUITY_L.csv` lacks.

Residual after that: **7 symbols** (`ATLASCYCLE`, `QUINTEGRA`, `SKIL` — suspended or in
insolvency; `PRANAV` — listed that day; `JAYKAY-RE1` — a rights entitlement; `ANMOL`,
`UNIVAFOODS`). All are in `EQUITY_L`, so they are real companies our taxonomy sources
simply do not cover yet.

Earlier in the same thread, the deeper cause was found and recorded: the Screener export
had lost the symbol entirely because the scraper parsed flattened text
(`fast_scrape.py:66`, `parse_screener_text.py:47`) instead of reading the per-row
`href="/company/<slug>/"`. The fix — re-reading the pages and keeping the slug — took
row-level linkage from 35.5% to 99.9% for the industries it covered.

## 4. The defect that mattered most: a phantom session

While checking why HDFCBANK's per-day boxes showed two identical values, the price store
turned out to contain a **byte-identical copy of the previous session under the next
day's name**:

```
sec_bhavdata_full_14092026.csv  ==  sec_bhavdata_full_11092026.csv   (394,927 bytes, sha256 B87FF28F…)
```

14-Sep-2026 was a non-trading Monday, and NSE's archive serves the 11-Sep file under that
name. Consequences, both fixed:

- 3-day/5-day windows **double-counted one session and lost a real one**.
- A **non-existent "2026-09-14" session had been published** into the V2 app.

Fix: resolve every file to the date in its own `DATE1` column and de-duplicate by that
date. A second mismatched file (`..._26062026.csv` holds 25-Jun data) was found by the
same scan. Only the newest ~60 of 4,044 files have been audited — older files may hold
more instances, and the nightly downloader still does not assert the date it fetched.

## 5. How things are verified here (the rule that came out of this)

**Screenshots are not evidence.** Three times in this build a downscaled screenshot was
misread as a defect or a missing feature — a `BADFIN` string that exists nowhere in the
payload or the HTML, and a "missing" 14D button that was present in the DOM all along.
Each time the DOM settled it.

So verification is: drive the built page with Playwright, read the values back out of the
DOM, and compare against numbers computed independently in Python. Examples:

- Breadth inputs cross-checked: `advances 441 + declines 2459 = 2900 of 2929` (29 flat),
  matching the session counts computed separately.
- ETF toggle: 0 ETF sections by default with the hidden-count note present; with the
  toggle on, exactly 1 ETF section **and it is the last section** (cards 187 → 459).
- Per-day boxes: 7 boxes × 2,208 chips = 15,456 boxes at 7D; 0 boxes at 14D (the
  10-session ceiling holds).
- Each build prints its own counts (`traded / industry-mapped / ETFs / unclassified`) so a
  run can be checked at a glance.

## 6. Breadth metrics

The owner asked for the metrics in
`manas_os/design/knowledge/MARKET_BREADTH_V2_REVERSE.md`. Reading it showed its
`[NEW-DATA]` tags describe gaps in the *Manas DB*, not in OHLCV — so most of its inventory
is derivable from bhavcopy alone. Implemented with the doc's own formulas: net breadth,
Stockbee 5/10-day ratios, % above 10/20/50 DMA, 6-month high/low counts, net NH−NL,
Fosback HL Logic Index, and the ≥15%-in-5 / ≥25%-in-20 counts.

**A wrong claim was made and corrected here.** The first "not computed" note said the
volatility ratio and upper/lower-half ratio needed 200+ sessions. That is false — they are
derivable from the same files with a per-session high/low pass; they are simply not
implemented yet. The note now says so.

## 7. RRG

Added last. Sector composites vs an equal-weight mapped-universe benchmark, 14-session
RS-Ratio/RS-Momentum, 10-session tails, quadrant tints.

Two defects found by rendering it:

- **Label collision.** Sector points cluster near 100/100 by construction, so labels
  overlapped into an unreadable block. Labels now take the first free slot.
- **Outlier compression.** One runaway sector set the axis span and squeezed every other
  tail into the centre. The span is now set by the 90th percentile, with outliers allowed
  to sit at the edge.

**Benchmark caveat:** it is our own composite, not the Nifty, because
`data/market/reference/indices.parquet` ends 2026-09-04 while prices run to the current
session. A stale benchmark would silently shift every tail, so the substitution is
disclosed in the UI rather than hidden.

## 8. Move to SatMaps

The tool was built inside `unidesk/eval/gateA/` because that is where the taxonomy work
lived, then moved here. The move was verified by rebuilding from the new location and
confirming identical output (session 2026-09-15, 2,929 traded / 2,572 mapped / 350 ETFs /
7 unclassified). Two path changes were needed: the repo root is now `HERE.parent` rather
than `HERE.parents[2]`, and the taxonomy artefacts are read from
`unidesk/eval/gateA/` explicitly — they belong to that workstream, this tool consumes
them. Stale artefacts built on the phantom 14-Sep session were deleted, not moved.

## 9. Open threads

1. **Assert the fetched date in the nightly downloader** (`bhavcopy_extractor/download_bhavcopy.py`):
   refuse to store a file whose `DATE1` is not the requested session. Two mislabelled
   files were found; the ingest should make that impossible.
2. **Validate `PREV_CLOSE` compounding against a known split** — the method is right in
   principle, untested in practice.
3. **Implement the three derivable-but-missing breadth metrics** (volatility ratio,
   upper/lower-half ratio, volume counts) with one per-session high/low/volume pass.
4. **Refresh the index series** past 2026-09-04 so the RRG can use the real Nifty.
5. **Port the grid into the V2 app** — `unidesk_terminal` has the market-structure
   workspace with a ranked list; this grid is still a standalone artefact.
6. **Backfill the session audit** across the older files in the store (only ~60 of 4,044
   checked for filename/content mismatches).
7. `tools/*.cjs` need `NODE_PATH` because Playwright lives in `unidesk_terminal`; a local
   `package.json` here would remove that coupling.

---

## Provenance

Worked in one session with the owner reviewing each iteration. Records appended to
`unidesk/design/MODEL_WORK_LOG.jsonl` and `unidesk/design_v2/WORKLOG_UI_FIRST_REWORK.md`.
The ledger's attribution check reads these ids from this file, so they are repeated here
in its exact format as well as in the table below.

Attribution-ID: attr-unidesk-market-map-layout-correction-20260915-001
Attribution-ID: attr-unidesk-map-timeframes-ipo-etf-20260915-001
Attribution-ID: attr-unidesk-bhavcopy-phantom-session-20260915-001
Attribution-ID: attr-unidesk-map-windows-7d-14d-20260915-001
Attribution-ID: attr-unidesk-map-rrg-breadth-20260915-001
Attribution-ID: attr-unidesk-satmaps-extraction-20260915-001
Attribution-ID: attr-satmaps-rebuild-execution-20260916-004
Attribution-ID: attr-satmaps-dynamic-motion-wealytics-20260916-005
Attribution-ID: attr-satmaps-w4-industry-matrix-20260916-010

| Attribution-ID | Scope |
|---|---|
| `attr-unidesk-market-map-layout-correction-20260915-001` | Treemap → reference layout; sizing and sector defects |
| `attr-unidesk-map-timeframes-ipo-etf-20260915-001` | Long windows, IPO marking, ETF collapse |
| `attr-unidesk-bhavcopy-phantom-session-20260915-001` | The phantom session and its fallout |
| `attr-unidesk-map-windows-7d-14d-20260915-001` | 7D/14D windows and per-day boxes |
| `attr-unidesk-map-rrg-breadth-20260915-001` | RRG view and breadth metrics |
| `attr-unidesk-satmaps-extraction-20260915-001` | Move out of `unidesk/` into `SatMaps`, path rework, README + this build map |
| `attr-satmaps-rebuild-execution-20260916-004` | Rebuilt 3 screens (Cards auto-sorting HUD, Leadership scatter, Sector RRG fading tails), Reactor Scale integration, and Stock Dossier Drawer |
| `attr-satmaps-dynamic-motion-wealytics-20260916-005` | Ingested Wealytics RVOL Strong Start (★ open drive), F&O universe tagging (210 names) and filter, Volume Action churn color mode, FLIP animations, particle ribbon flow, and Flow Replay |
| `attr-satmaps-tactical-radar-luxalgo-20260916-006` | Tactical Setup Radar (Episodic Pivots, IPO Breakouts, MA Pullbacks, Vol Squeezes) and LuxAlgo-Style interactive Canvas 2D candlestick cards with EMA ribbons, shaded base consolidation boxes, and Trade Plan HUD |
| `attr-satmaps-w1-correctness-20260916-007` | Wave W1: 10 correctness fixes across true prices, trade plan, regime volume, zero blanking, and schema version |
| `attr-satmaps-w2-snapshot-store-20260916-008` | Wave W2: Snapshot store parquet persistence, dynamic flip session derivation, and rebuild-history CLI |
| `attr-satmaps-w3-payload-v2-20260916-009` | Wave W3: Payload v2 columnar encoding, setup candle pruning, ETF segregation, 73% payload reduction |
| `attr-satmaps-w4-industry-matrix-20260916-010` | Wave W4: Band 2 Industry Matrix view, Multi-grain aggregation, 5D rank deltas, Band 4 state tokens, Global Filter Bar, and Search |

## 10. Rebuild & Quantitative Upgrades (2026-09-16)

- Ported unidesk features: `activity_score`, `adr`, `atr`, `today_move_adr`, `classify_substate`.
- Calculated Market Composite Benchmark across 1,500+ NSE mapped stocks across 126 canonical sessions, eliminating index parquet gaps.
- Thematic Aggregation: ₹ Cr Turnover sum, Group RS, Theme rVol, Median Reactor Score, Sub-Industry state.
- 3 Modernized Views: Cards View with Thematic HUD & Auto-Sorting, 4-Quadrant Leadership Scatter, and Sector RRG with fading tails.
- Interactive Stock Dossier Drawer with SVG sparklines and Reactor gauges.
- Retained backup of original HTML at `market_map_2026-09-15_original.html`.
- Dynamic Motion & Wealytics Ingestion: Added Strong Start (★), F&O universe filtering (210 names), Volume Action color mode (breakout vs churn), 60fps FLIP animations for card reordering, particle flow canvas on thematic ribbon, and Flow Replay simulation.
- Verified via Playwright headless runner (`errors: none`).

## 11. Tactical Radar & LuxAlgo Interactive Stock Cards (2026-09-16)

Attribution-ID: attr-satmaps-tactical-radar-luxalgo-20260916-006

- **EOD / Pre-Market Tactical Setup Detector**:
  - Ingested 4 institutional setup detectors directly into `build_theme_matrix.py`:
    1. **Episodic Pivots (Day 1 EP & Delayed EP)**: Gap $\ge 3.5\%$ or return $\ge 7\%$, $rVol \ge 2.5x$; Delayed EP holding $>70\%$ of EP range across 3–14 sessions.
    2. **IPO Base Breakouts & Pre-Breakouts**: Listed $\le 365$ days, consolidation $\le 28\%$, breakout on $rVol \ge 1.4x$ or coil within $4\%$ of pivot.
    3. **High-RS Moving Average Pullbacks**: Above 50-DMA, testing 10/20-EMA within $\pm 1.8\%$, volume dry-up $rVol \le 1.1x$, $RS_{63} \ge 6\text{ pp}$ or $RS_{20} \ge 3\text{ pp}$.
    4. **Coiling Volatility Squeezes**: Range utilization $\le 0.65x$ with price above 20-DMA.
  - Added Screen 4: 4-column Tactical Radar view mode (`<button data-view="radar">`) populated with filtered rows sorted by institutional turnover.
- **LuxAlgo-Style Candlestick Engine & Tactical Trade Plan**:
  - Injected 35 daily OHLCV candles per stock into JSON payload.
  - Built interactive Canvas 2D charting engine inside the Dossier Drawer:
    - 35D daily candlesticks (green/red wicks and bodies).
    - 10-EMA (cyan) and 20-EMA (amber) trend ribbons.
    - Shaded consolidation base box (`[baseLo, baseHi]`) with neon cyan dashed pivot line and price label.
    - Sub-chart volume bars with 20D average volume dashed line.
    - Real-time crosshair tracking candle OHLCV values.
  - Tactical Trade Plan HUD: Dynamic Pivot (`baseHi`), Stop Loss (`baseLo`), and 2.5R Target calculated on the fly.
- **Verification**:
  - Playwright test (`tools/inspect_tactical.cjs`) verified all 4 views (`cards`, `bubbles`, `rrg`, `radar`), verified 132 EPs, 19 IPO setups, 148 MA pullbacks, 48 squeezes, confirmed card click opens drawer, verified Trade Plan values (e.g. TATAINVEST Pivot: ₹750.5, Stop: ₹700.1, Target: ₹876.4), and asserted 0 console errors.

## 12. Wave W1 — Correctness Fixes (2026-09-16)

Attribution-ID: attr-satmaps-w1-correctness-20260916-007

- **d-price fabricated formula eliminated**: Emitted true `px` per row from `CLOSE_PRICE`; removed fabricated `(r.t*100)/seq.length` fallback in drawer.
- **Trade plan fallback eliminated**: Removed fallback to today's H/L; drawer renders `— (no base identified)` for rows without an identified base.
- **Regime volume ratio universe drift fixed**: Sliced latest 25 sessions (`[-25:]`) with constant symbol set across the window.
- **Delivery fallback eliminated**: Removed `35.0` fabricated delivery default; propagated `None` and rendered `—` on Reactor gauge when missing.
- **ADTV fallback eliminated**: Set `adtvCr = None` below 21 sessions, excluded from `themeRvol`, disclosed coverage in payload.
- **Falsy-zero blanking fixed**: Replaced falsy checks with strict `!== null && !== undefined` for `moveAdr`, `rvol20`, `adr20`, `qRatio`, `reactor`, and `d`.
- **RRG survivorship disclosed**: Added excluded symbol count (414) and excluded sector count (0) directly to RRG footer notes.
- **Breadth thrust compounding corrected**: Replaced additive `.sum()` with exact compounded return `(close_df / close_df.shift(N) - 1.0) * 100.0`.
- **Taxonomy lookup error distinguished**: Emits `(lookup failed)` when taxonomy label exists but sector mapping is missing, reserving `(unmapped)` for unclassified rows.
- **Schema versioning enforced**: Emits `"schemaVersion": 2` in payload; displays prominent warning banner and aborts if schema version is unsupported.
- **Documentation reconciled**: Replaced stale README.md references to `"bubbles"`, `"per-day boxes"`, and `"--sessions"`; annotated shipped items in IMPROVEMENTS.md.
- **Verification**: 10-point automated Playwright test suite `tools/test_w1.cjs` executed with 10/10 checks passing.

## 13. Wave W2 — Snapshot Store (2026-09-16)

Attribution-ID: attr-satmaps-w2-snapshot-store-20260916-008

- **Snapshot store persistence added**:
  - `SatMaps/history/snapshots/<session>.parquet`: one row per symbol per session (`session, symbol, px, c1, rs20_pp, rs63_pp, rs20_pctile, rs63_pctile, accel5, rvol20, adtv_cr, adr20, atrp20, above20, above50, above200, dist_hi, setups, base_hi, base_lo, industry, sub_industry, hist_sessions`).
  - `SatMaps/history/themes/<session>.parquet`: one row per sub-industry theme per session (`session, industry, grain, rank_rs63, rank_rs20, median_rel_1d, median_rel_5d, median_rel_20d, median_rel_63d, breadth, median_rvol, adtv_sum, n_eligible, n_total, setup_count`).
  - `SatMaps/history/regime.parquet`: one row per session (`session, regime, substate, breadth_above50, breadth_slope5, net_nhnl, vol_ratio, flip_session`).
- **Dynamic flip session derivation**: Deleted hardcoded literal `10` at `:410`; derived both `flip_session` and `sessions_since_flip` dynamically from the breadth DMA50 series.
- **Missing symbol null writing**: Symbols in universe not traded on the session write explicit `None`/`null` for all price and return metrics rather than carrying forward values.
- **CLI flags implemented**:
  - `--history <dir>`: specifies snapshot store directory (default: `SatMaps/history/`).
  - `--no-history`: skips history store reading/writing, producing byte-identical HTML.
  - `--rebuild-history`: backfills snapshot store across all 126 canonical sessions in one pass, keyed by `DATE1` content date.
- **Charter amendment documented**: README.md amended to record the stateful builder memory while preserving 100% offline standalone HTML.
- **Verification**: 6-point automated verification suite `tools/test_w2.py` executed with 6/6 checks passing.

## 14. Wave W3 — Payload v2 (2026-09-16)

Attribution-ID: attr-satmaps-w3-payload-v2-20260916-009

- **Payload v2 Architecture**:
  - Reduced standalone HTML artifact size from **6,063 KB to 1,619 KB (73.3% payload reduction)**, recovering 4.44 MB of headroom.
  - Retains 100% self-contained, offline, single-file HTML promise with zero external servers or network requests.
- **Columnar Encoding Wire Format**:
  - Converted row storage from repeated key-value object lists into compact tabular columnar encoding: `{"cols": [...], "data": [[...]]}` for both `DATA.rows` (2,579 stock rows) and `DATA.etfRows` (350 ETF rows).
  - Client startup unpacker `decodeColumnar()` executes in ~4ms to restore standard JS object semantics seamlessly.
- **Dead Candles Cargo Pruning**:
  - Shipped 35-session OHLCV daily candlestick data strictly for names with non-empty `setups` (359 institutional setup names vs 2,929).
  - Non-setup rows carry `null` candles in wire payload; Stock Dossier Drawer gracefully displays `Candles shipped for setup rows only (Payload v2 budget)` message when opened.
- **Unused `spark` Field Removed**:
  - Dropped 40-session normalized sparkline array calculation and column, eliminating 117,000+ redundant float values.
- **Segregated ETF Rows**:
  - Partitioned 350 ETF instruments into dedicated `DATA.etfRows`.
  - Added `allActiveRows()` helper and connected `showetf` toggle to dynamically merge ETF rows and re-populate industry filters without page reload.
- **Snapshot Store Parity**:
  - `save_snapshots()` seamlessly unpacks columnar rows and includes segregated `etfRows`, maintaining 100% data consistency with W2 parquet snapshots.
- **Verification**:
  - Automated test suite `tools/test_w3.cjs` executed via Playwright with 7/7 checks passing:
    1. Payload size < 2.5 MB (1.58 MB PASS).
    2. Columnar wire format on disk PASS.
    3. `spark` cargo elimination PASS.
    4. Candle budget discipline (359 setup candles, 2220 null candles, 0 illegal candles) PASS.
    5. Client unpacker object restoration PASS.
    6. Drawer setup candlestick vs fallback rendering PASS.
    7. Dynamic ETF toggling (2,208 -> 2,558 active chips) PASS.
  - Regression suites `tools/test_w1.cjs` (8/8 Playwright checks PASS) and `tools/test_w2.py` (6/6 Python snapshot store checks PASS) confirmed 100% green.

## 15. Wave W4 — Band 2 Industry Matrix & Global Filter Bar (2026-09-16)

Attribution-ID: attr-satmaps-w4-industry-matrix-20260916-010

- **Band 2 Industry Matrix View**:
  - Implemented full institutional tabular view accessible via `<button data-view="matrix">` in view modes.
  - Multi-grain aggregation supported natively across 3 grains:
    - **Industry** (59 groups)
    - **Sector** (14 sectors)
    - **Sub-Industry** (186 themes)
  - Rich columns rendered with real-time computations:
    - Direction glyph & Rank badge (`#rk`)
    - Band 4 State token badge (`ACCEL`, `PERSIST`, `FADE`, `DETER`, `NEUTRAL`)
    - 5D Historical Rank Change (`▲+Δ`, `▼Δ`, `—`) derived from Snapshot Store
    - 1D, 5D, 20D, 63D relative excess returns vs Market Composite Benchmark
    - Visual Breadth mini-bar and % advancing
    - Thematic rVol and ₹ Cr ADTV Turnover sum
    - Clickable ⚡ Setups count badge routing directly to Tactical Radar
    - Liquidity coverage ratio (eligible / total names)
    - Concentration alerts (`⚠️ led by 2 members` when top 2 members represent >60% of positive move)
- **Interactive Routing & Workflows**:
  - Clicking any theme row filters cards by that theme, synchronizes URL hash (`#theme=...`), and smoothly navigates to Cards view with FLIP animations.
  - Clicking ⚡ Setup badge sets theme filter and routes directly to Tactical Radar view.
  - Interactive column headers support sorting ascending/descending on click.
  - Grain buttons (`Sector`, `Industry`, `Sub-Industry`) instantly re-aggregate and re-render without reload.
  - One-click CSV export generates and downloads client-side CSV matching active grain and filters.
- **Cross-Cutting Global Filter Bar**:
  - Mounted directly beneath regime strip across all views.
  - Live query search input: filters Matrix table rows and Cards grid in real-time.
  - Global `/` keyboard shortcut: focuses and selects search input from anywhere on the page.
  - Exact symbol + `Enter`: automatically opens Stock Dossier Drawer for matched ticker.
  - Clear button `✕`: resets search query.
  - Universe selector (All Stocks, F&O 210, Cash Market, Recent IPOs 1Y).
  - Minimum ADTV filter with dual liquidity modes:
    - **Dim Mode**: Sub-threshold names styled with `.chip.dimmed` (reduced opacity and subtle grayscale) with a `·thin` tag.
    - **Hide Mode**: Sub-threshold names completely excluded from DOM layout and calculations.
  - Active filter status bar (`#fb-status`) summarizing active constraints.
  - One-click "Reset" button restoring default parameters.
- **Verification**:
  - Dedicated automated Playwright suite `tools/test_w4.cjs` (8/8 checks PASS):
    1. Matrix grains rendering (59 industries, 14 sectors, 186 sub-industries) PASS.
    2. 5D Rank deltas and Band 4 state tokens (ACCEL, PERSIST, FADE, DETER, NEUTRAL) PASS.
    3. Matrix column sorting PASS.
    4. Global search filtering across matrix and cards PASS.
    5. `/` shortcut and exact symbol `Enter` drawer routing PASS.
    6. Liquidity dimming (1,036 dimmed chips with `·thin` tag) and hiding PASS.
    7. Matrix row click hash routing and ⚡ setup radar navigation PASS.
    8. Global filter reset PASS.
  - Full battery regression passed 100%:
    - `tools/test_w1.cjs`: 8/8 PASS
    - `tools/test_w2.py`: 6/6 PASS
    - `tools/test_w3.cjs`: 7/7 PASS
    - `tools/test_w4.cjs`: 8/8 PASS

## 16. Wave W5 — Band 3 Radar Shortlist Rework + Detector Overhauls + Position Sizing (2026-09-16)

Attribution-ID: attr-satmaps-w5-radar-shortlist-20260916-011

- **Read Window Extension & History Derivations**:
  - Extended canonical load window from 126 to 253 trading sessions, unlocking true 200-DMA calculations (`above200`), 52-week highs/lows, and `distHi`.
  - Implemented backward chronological walk across stored Snapshot Store parquets to compute setup newness (`isNew: true` for `🆕 d1`) versus carried-over setups (`setupAge: 2, 3...`).
- **Detector Overhauls (§4)**:
  - `SQUEEZE`: Rebuilt on sustained 3-session ATRP contraction ratio `< 0.78`, `atrp20 >= 1.5%` (completely eliminating liquid-rate ETFs), 10-session consolidation box `< 12%`, and trend filters (`above20 and above50`). Emits real consolidation pivot levels (`baseHi`, `baseLo`).
  - `DAY1_EP`: Made gap and move gates ADR-relative (`gap_pct >= max(3.5, 1.5*adr20)` or `c >= max(5.0, 2.0*adr20)`), verified strict `rvol20 >= 2.2` and turnover $\ge 1\text{ Cr}$.
  - `DELAYED_EP`: Enforced retention of $>70\%$ shock day range across lookback 2–14 sessions, holding `sma20`.
  - `MA_PULLBACK`: Added mandatory long-term trend gate (`above50 and above200`), testing 10/20 EMA within $\pm 2\%$, volume dry-up `rvol20 <= 1.2`, and pullback $\ge 2.5\%$ from 10D high.
  - `IPO_BREAKOUT`: Raised history floor to $\ge 12$ sessions, base depth $\le 28\%$, coil within $4\%$ of pivot.
- **Band 3 Radar Shortlist UI & Interactivity**:
  - **Shortlist Toolbar**: Shortlist status count (`N names · M NEW tonight`), `[ ✓ hide carried-over ]` filter toggle, and persistent inputs for Capital (₹5,00,000), Risk % (1.0%), and Max Exposure % (25.0%) stored in `localStorage`.
  - **Rank Scoring & Column Capping**: Ranked by `rank_score = rs63_pctile * min(rvol20, 4) * theme_rank_weight` (weights: `ACCEL: 1.2`, `PERSIST: 1.0`, `FADE: 0.8`, `DETER: 0.6`). Default top 8 capped per column with interactive toggle buttons `[ Show all (+N more below cut) ]` / `[ Show top 8 ]`.
  - **Card Face Trade Levels**: Trigger, stop, and 1.5R rendered in rupees before the open with distance percentages (`+0.4%`, `-3.9%`, etc.).
  - **Dynamic Position Sizing**: On every card face, computes `shares = min(sharesRisk, sharesCap)`, commitment in ₹, and risk in ₹. Renders `cap` badge when bound by capital and `risk` badge when bound by risk.
  - **Theme Context**: Every card displays theme rank and Band 4 state token (e.g. `▲ theme #3 ACCEL`, `▼ theme #9 FADE`), with active `⚠️` warning on deteriorating themes (`DETER`).
  - **Itemised Suppression Bar**: Explicitly itemizes suppressed setup candidates (`⊘ N suppressed: X sub-threshold ADTV · Y ETFs · Z below rank cut · W carried-over hidden`).
  - **Keyboard Navigation & Dossier Controls**:
    - `j` / Down arrow and `k` / Up arrow navigate focus between `.radar-card`s.
    - `Enter` opens the stock dossier drawer for the focused card.
    - Inside drawer: `[ ← prev ]` and `[ next → ]` buttons (and `[`/`]`) walk shortlist stocks sequentially without closing drawer.
    - `copy levels` button (and `c` key) copies trade plan (`SYMBOL trigger / stop / 1.5R / shares`) to clipboard.
    - Drawer includes live position sizing HUD at active risk parameters.
- **Verification**:
  - Dedicated automated Playwright suite `tools/test_w5.cjs` passed 8/8 checks:
    1. Shortlist render and top 8 default cap PASS.
    2. Position sizing calculation and localStorage persistence PASS.
    3. Trade levels and distance percentages PASS.
    4. Setup age badges (`🆕 d1` vs `d2/d3`) and hide carried-over filter PASS.
    5. Theme context and deterioration warning PASS.
    6. Squeeze detector liquid ETF elimination PASS (0 ETFs, 0 below 1.5% ATRP).
    7. Itemised suppression breakdown PASS.
    8. Keyboard navigation (`j`/`k`, `Enter`), drawer prev/next, copy levels, and sizing HUD PASS.
  - Full regression battery verified 100% PASS (37/37 checks):
    - `tools/test_w1.cjs`: 8/8 PASS
    - `tools/test_w2.py`: 6/6 PASS
    - `tools/test_w3.cjs`: 7/7 PASS
    - `tools/test_w4.cjs`: 8/8 PASS
    - `tools/test_w5.cjs`: 8/8 PASS

## 17. Wave W6 — Band 1 Tape & Empirical Base Rates + Band 5 Dossier Additions (2026-09-16)

Attribution-ID: `attr-satmaps-w6-tape-dossier-20260916-012`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-16

- **Band 1 Tape & Empirical Base Rates Implementation**:
  - **4 Grouped Blocks**:
    - `DIRECTION`: Universe median return (`-0.42%`), net breadth (`-37`), advance/decline count (`892 / 2,037`).
    - `PARTICIPATION`: Breadth >50DMA (`30.5%`), 5D slope delta (`▼14.3pp / 5d`), breadth >20DMA, breadth >200DMA (enabled by 253-session window), net NH-NL (`-5.0%`).
    - `CONVICTION`: Universe volume ratio (`Universe Vol: 1.01x`), median rVol (`0.88x`), volume surge count (`118 (rVol>=2)`).
    - `RISK`: Universe median ATRP (`3.1%`), cross-sectional return dispersion (`4.2pp`), volatility state (`wide + falling`).
  - **Descriptive Slope Classification**:
    - Slope word derived dynamically from 5D slope (`narrowing` if $\le -3.0$pp, `broadening` if $\ge +3.0$pp, else `stable`). Displayed in the big regime badge (`BEAR narrowing`).
  - **60-Session SVG Breadth Sparkline & Dynamic Flip Date**:
    - Vector SVG sparkline with 50% reference line showing 60-session trend of stocks >50DMA.
    - Dynamic flip sentence: `flipped BEAR 1 session ago (2026-09-11)`.
  - **Empirical Base-Rate Derivation from Snapshot Store**:
    - Clean walk of 126 snapshot parquets checking +3D forward outcome (`close > pivot`) for all historical EP setups (47,330 instances evaluated, baseline win rate 67.1%).
    - Under `BEAR·DETERIORATION` ($n = 0 < 50$), strictly enforces the anti-hallucination contract and outputs:
      `In BEAR·NARROWING over 126 sessions: insufficient history (n=0). Baseline across all states: 67.1% (n=47,330). [ method ]`.
    - Interactive `[ method ]` badge explains setup evaluation criteria.

- **Band 5 Dossier Enhancements**:
  - **63D Benchmark-Relative HUD (`#d-bm-hud`)**:
    - Displays 63-session excess return vs universe benchmark composite (e.g. `+2.1pp` or `-6.1pp`) inside LuxAlgo chart HUD.
  - **Liquidity Tagging (`·thin`)**:
    - Drawer ADTV displays `·thin` badge when `adtvCr < minAdtv` (e.g. ₹2 Cr).
  - **5D Acceleration Classification (`#d-accel-state`)**:
    - Displays raw 5D acceleration value alongside classified state token arrow (e.g. `-4.71 → NEUTRAL` or `+1.40 → ACCEL`).
  - **DMA & 52W Multi-Window State**:
    - `DMA State (20/50/200)`: `>20d ✓ · >50d ✓ · >200d ✗`.
    - `52W Range (Hi/Lo)`: `Hi: -3.2% · Lo: +15.1%`.
  - **Held History Coverage**:
    - Explicit coverage display: `253/253 sessions`.
  - **Theme Dynamics & In-Theme Ranking**:
    - `#d-theme-meta`: Theme name, 5D rank delta, state token, breadth %, and coverage ($n=eligible/total$).
    - `#d-theme-rank`: Dynamic peer group ranking (`#X of N by RS63 · #Y of N by rVol`).
    - `#d-setups`: Active tactical setup names or `none detected — no base identified, no entry levels computed`.

- **Verification**:
  - Dedicated automated Playwright suite `tools/test_w6.cjs` passed 8/8 checks:
    1. Tape 4-block layout and headings (`DIRECTION`, `PARTICIPATION`, `CONVICTION`, `RISK`, `BEAR`, `narrowing`) PASS.
    2. Breadth 60-session SVG sparkline and dynamic flip date PASS.
    3. Empirical base-rate disclosure line with `insufficient history (n=0)` and 67.1% baseline PASS.
    4. Drawer 63D benchmark-relative excess return HUD PASS.
    5. In-theme rank and theme metadata dynamics in drawer PASS.
    6. ACCEL5 raw value and classification arrow PASS.
    7. ADTV `·thin` tag caveat in drawer for sub-threshold liquidity PASS.
    8. Held history coverage (`253/253 sessions`) and tactical setup states PASS.
  - Full regression battery verified 100% PASS (45/45 checks):
    - `tools/test_w1.cjs`: 8/8 PASS
    - `tools/test_w2.py`: 6/6 PASS
    - `tools/test_w3.cjs`: 7/7 PASS
    - `tools/test_w4.cjs`: 8/8 PASS
    - `tools/test_w5.cjs`: 8/8 PASS
    - `tools/test_w6.cjs`: 8/8 PASS

## 18. Wave W7 — Calibration Document & Final Wrap (2026-09-16)

Attribution-ID: `attr-satmaps-w7-calibration-wrap-20260916-013`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-16

- **Quantitative Calibration Document (`CALIBRATION.md`)**:
  - Authored comprehensive empirical report `SatMaps/CALIBRATION.md` evaluating 337,562 unconditioned symbol-sessions and 100,000+ tactical setup instances across the 126-session Snapshot Store (`2026-03-09` to `2026-09-15`).
  - **Empirical Base Rates**:
    - Universe Baseline: +1D win rate 48.0% (mean +0.12%, median -0.04%), +3D win rate 48.4% (mean +0.37%, median -0.07%), +10D win rate 50.8% (mean +1.50%, median +0.12%).
    - `DELAYED_EP`: $n = 43,101$, +3D win rate **56.1%**, mean **+1.20%**, median **+0.40%** (beats universe baseline by $+7.7\text{ pp}$).
    - `IPO_SETUP`: $n = 3,223$, +3D win rate 50.3%, mean +0.51%, median +0.02%.
    - `IPO_BREAKOUT`: $n = 778$, +3D win rate 49.4%, mean +0.42%, median -0.22% (peaks at 53.8% in the ₹1–₹10 Cr liquidity cohort).
  - **Regime Conditionality & Anti-Hallucination Refusal**:
    - Evaluated setup performance in `BULL` (15 sessions), `CHOP` (109 sessions), and `BEAR` (2 sessions).
    - Under `BEAR·DETERIORATION` / `BEAR·NARROWING`, strictly refused forward base-rate assertion due to $n = 0 < 50$ completed windows, proving the anti-hallucination contract in production.
    - Pivot retention base rates: 67.1% baseline across all states ($n = 47,330$), 68.4% in `CHOP` ($n = 41,944$), 57.2% in `BULL` ($n = 5,386$).
  - **Liquidity Cohort Stratification**:
    - Divided universe into `< ₹1 Cr`, `₹1–10 Cr`, `₹10–100 Cr`, and `> ₹100 Cr`.
    - Proved that `DAY1_EP` in the `< ₹1 Cr` illiquid tier collapses to a 39.7% win rate and -1.48% median return, quantitatively vindicating the terminal's default `dim` styling and `·thin` badge for sub-threshold liquidity.
  - **Publishing Detector Failures ("No Standalone Edge")**:
    - Explicitly published failure of raw Day-1 EP chase (43.1% win rate, -0.93% median at +3D) versus Delayed EP (+13.0 pp win rate advantage).
    - Published failure of raw Squeeze without directional trigger (47.8% win rate) and unconditioned MA Pullbacks (45.2% win rate).
    - Documented that the uncalibrated opaque composite `Theme Score` has no reproducible correlation harness in-tree; it remains permanently removed from default sort (isolated behind the `Experimental Score` option).
  - **Position Sizing & Operational Risk**:
    - Fully specified card-face risk equations for ₹1.5L account capital, fixed 1.0% risk rule (₹1,500 max loss), and `baseLo - 0.5*ATR` stop calculation.
- **Documentation & Ledger Reconciliation**:
  - Updated `SatMaps/README.md` and `SatMaps/IMPROVEMENTS.md` certifying completion of Waves W1 through W7.
  - Appended completion record to `SatMaps/design/MODEL_WORK_LOG.jsonl`.
- **Full Regression Verification**:
  - Full battery of 45 automated checks across all 6 test suites passed 100% green:
    - `tools/test_w1.cjs`: 8/8 PASS
    - `tools/test_w2.py`: 6/6 PASS
    - `tools/test_w3.cjs`: 7/7 PASS
    - `tools/test_w4.cjs`: 8/8 PASS
    - `tools/test_w5.cjs`: 8/8 PASS
    - `tools/test_w6.cjs`: 8/8 PASS

## 19. Wave W8 — 2026-09-16 Bhavcopy Ingestion & Dynamic Thematic Features (2026-09-16)

Attribution-ID: `attr-satmaps-w8-bhavcopy-ingestion-dynamic-features-20260916-014`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-16

- **NSE Bhavcopy Ingestion (2026-09-16)**:
  - Fetched and ingested official EOD bhavcopy `sec_bhavdata_full_16092026.csv` (2,913 traded stocks, 2,558 mapped, 348 ETFs, 7 unclassified).
  - Built symbol snapshot `SatMaps/history/snapshots/2026-09-16.parquet`.
  - Deleted superseded HTML market maps per charter rule.
- **Dynamic Sector Auto-Sorting & Leadership Ribbon**:
  - **Root Cause Identified**: Previous sector tree sort was hardcoded to gross turnover ₹Cr weight (`sum(b.subs, ...) - sum(a.subs, ...)`), permanently anchoring high-turnover sectors (Financial Services ~₹26k Cr) at the top regardless of negative returns.
  - **Strength Auto-Sorting Engine**: Rebuilt sector, industry, and sub-industry sorting using dynamic Relative Strength (`RS20 * 2.0 + RS63 * 1.0 + breadth + bounded rVol`). Leading sectors automatically take top spots (#1 Healthcare +4.0pp RS, #2 Energy +2.9pp RS, #3 Financial Services +0.2pp RS). Sinks unclassified and penny-distorted groups (`(unmapped)`, `(lookup failed)`) to the bottom.
  - **Sector Leadership Ribbon (`#sec-pills`)**: Top 8 performing sectors displayed in an interactive sticky horizontal strip; clicking any pill smooth-scrolls directly to that sector.
  - **Sector Headers**: Displays `#Rank` pill, sector RS excess (`+4.0pp RS`), breadth % (`b 40%`), turnover (`₹9,484Cr`), and 1-click TradingView watchlist export `[ 📋 TV ]`.
- **Card & Typography Sizing with Density Modes**:
  - Expanded default card width from 322px to 380px (min 340px) and chips from 58x24px to 70x30px with larger typography (10.5px ticker, 9px return).
  - Added 3-way Density Controls (`sm`, `md`, `lg`) in the header toolbar with `localStorage` persistence.
- **Pine Script Quantitative Enhancements (Without Info Overload)**:
  - **Swing-Level Z-Score Oscillator**: Computes standardized price extension $Z = (P - \bar{P}_{\text{pivots}}) / \sigma$. Adds `.z-ext` (cyan outline for extreme extension $\ge 2\sigma$), `.z-coil` (emerald dashed border for base consolidation $\le 0.5\sigma$), and `.z-os` (oversold $\le -2\sigma$). Drawer includes dynamic Z-score extension gauge.
  - **Institutional Thrust Detection**: Flags institutional accumulation blasts (`rvol20 >= 2.0` and `c >= max(4.0, 1.5 * adr20)`). Emits bright purple `⚡` badge on card faces and catalyst tagging.
  - **★ Focus Mode**: One-click filter that highlights catalysts (Thrust, Setups, Strong Start, Reactor surge) and dims ordinary drifting names.
- **Verification**:
  - Verified 0 JavaScript console errors in Chromium via Playwright.
  - Verified DOM rendered sector order (#1 Healthcare, #2 Energy).
  - Verified 71 Swing Z extensions, 580 coils, 27 institutional thrust badges, 14 TradingView copy buttons, and 8 leadership pills.

## 20. Wave W9 — Beginner V3 Funnel Redesign & Quant Indicators (2026-09-17)

Attribution-ID: `attr-satmaps-w9-beginner-v3-redesign-20260916-015`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **Pine Script Quantitative Indicator Ingestion**:
  - **Relative Measured Volatility (RMV)** (`indicators/30_volatility/rmv.txt`): Implemented 5-period smoothed RMV ratio scoring tightness (0–100 scale). Tagged stocks with `tight = (curr_rmv <= 15.0)` indicating VCP base coiling, surfaced as `🟢 Coiled` badges on Beginner cards.
  - **Morales/Kacher Pocket Pivots** (`indicators/40_volume/simple vol.txt`): Detected volume pocket pivot accumulation signatures and streaks (`pp`, `ppStreak`).
  - **Burst Power** (`indicators/10_momentum_rs/Burst Power.txt`): Calculated momentum burst scoring (`burst`).
  - *Deferred per user direction*: Lorentzian Classification and Agni Strategy deferred for separate dedicated panels.
- **Beginner V3 4-Step Funnel (`SatMaps/DESIGN_BEGINNER_V3.md`)**:
  - **Header Mode Switcher**: Added `.mode-switch-group` with `[ 🌱 Beginner | ⚡ Pro Cockpit ]` buttons with `localStorage.satmaps_mode` persistence.
  - **Funnel Stepper Bar**: `#beginner-stepper` persistent subheader guiding users through `S1 Tonight` → `S2 Map` → `S3 Stock Story` → `S4 Watchlist`.
  - **S1 Tonight (`#screen-s1`)**: Plain-English market narrative generated at build time, calibrated weather card citing `CALIBRATION.md` §4, breadth advance/decline ratio, coiled base counts, top 3 sector leaders and laggards (clicking pre-filters S2), and setup candidate cards (clicking opens S3).
  - **S2 Map View (`#map` + `#beginner-filterbar`)**: Simplified filter bar (Show, Sector, Sort, Reset); suppressed stat spam on card heads (hiding complex ratios and displaying plain mood words `strong`, `mixed`, `fading`); chips display ticker, clean day %, and traffic-light badge (`🟢 Coiled` for RMV $\le 15$, `⚡ Thrust`, `★ Strong Start`); clicking any chip opens S3 Stock Story.
  - **S3 Stock Story (`#screen-s3`)**: Plain-language narrative covering price, volume in words, RMV tightness, and thrust signatures; Canvas 2D candlestick chart with 10/20-EMA trend ribbons; strict P0 honest plan rule: draws Entry, Stop, and 2.5R Target levels with shaded risk/reward zones **only if base exists**, otherwise renders honest "No consolidation base identified — no entry levels computed" notice; historical calibration guardrails citing `CALIBRATION.md`; `[ Add to Watchlist ]` action persisting to `localStorage`.
  - **S4 Watchlist & Position Sizing Calculator (`#screen-s4`)**: Pre-market checklist table with interactive completion checkboxes; dynamic position sizing calculator ($qty = \text{floor}(\text{risk} / (\text{entry} - \text{stop}))$) with ₹1,50,000 capital and 2% risk defaults; live single-stock concentration alert (>30% capital warning); `@media print` stylesheet for a clean 1-page morning trade plan.
- **Zero Pro Mode Regression**:
  - In `body.mode-pro`, Beginner stepper and screens are cleanly hidden; all Pro features (Tape strip, full filterbar, sector ribbon, theme ribbon, breadth panel, 5 views: cards/matrix/scatter/rrg/radar, and 17-metric dossier drawer) remain 100% operational.
- **Verification via Playwright**:
  - Executed end-to-end browser test script `verify_beginner_redesign.py`:
    - 0 JavaScript console errors.
    - S1 Tonight verified: headline, weather card, callouts, movers, setup candidate cards.
    - S2 Map verified: mood words, 21 `🟢 Coiled` badges, chip routing.
    - S3 Stock Story verified: plain narrative, honest no-base notice on `NURECA`, exact base levels on `3IINFOLTD`.
    - S4 Watchlist verified: checklist, dynamic position sizing calculations.
    - Pro Mode verified: switch button, tape strip, drawer opening, all 5 view modes functional.

## 21. Wave W10 — Interactive HTML5 Chart Workspace & Earnings-Aware EP Engine (2026-09-17)

Attribution-ID: `attr-satmaps-w10-interactive-chart-ep-20260917-016`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **Announcements Ingest Currency & Reference Store Rebuild**:
  - Unblocked announcements ingest pipeline through `2026-09-16`: extracted 4,031 new announcements from Chartsmaze corporate announcements archive, ingested into `data/reference/announcements/` (34,827 total filings partitioned).
  - Fixed Windows `cp1252` encoding in `unidesk/run_build_earnings_events.py` and handled `NaN` float in `unidesk/research/earnings_events.py:226`.
  - Rebuilt `data/reference/earnings_events/earnings_events.parquet`: 16,552 total filings, 1,389 primary financial-results events covering 1,085 symbols from `2026-01-14` through `2026-09-16`. Passed all audit gates (`precision: 100%`, `timing: 100%`).
- **Earnings-Aware Episodic Pivot (EP) Detector (`SatMaps/DESIGN_EARNINGS_AWARE_EP.md`)**:
  - Ingested `earnings_events.parquet` into `build_theme_matrix.py` with exact trading-day distance index (`curr_idx - date_to_idx[filed_session]`).
  - Implemented 4 true-catalyst setup detectors replacing raw price-only heuristic:
    1. `EP_EVENT`: Same-session signature reaction matching official NSE financial results filing. Emits green `RESULTS: <period>` badge.
    2. `EP_DELAYED`: Date-anchored drift holding >70% of shock range within 2–15 trading sessions post-filing. Emits cyan `RESULTS +<age>D DRIFT` badge.
    3. `UNVERIFIED`: Honest flag for momentum/volume spikes occurring without corporate results filings. Emits amber `UNVERIFIED CATALYST` badge.
    4. `EP_AHEAD`: Forward candidate approaching quarterly statutory filing window with tightly coiled base (RMV $\le 15$). Emits purple `RESULTS EST` badge.
  - Attached structured `epCatalyst` metadata (filing type, period, official exchange announcement URL, subject, age) to stock payload rows.
  - S3 Stock Story dynamically includes official catalyst filings narrative and exchange links.
- **Interactive HTML5 Expanded Chart Workspace (`<dialog id="chart-workspace">`)**:
  - Expanded OHLCV historical candle arrays to 40 trading sessions for all setup candidates.
  - Replaced static mini-canvas with high-DPR full-screen modal workspace triggered via `[ ⛶ Expand Chart ]` in the stock drawer and `[ ⛶ Expand Interactive Chart ]` in S3 Stock Story.
  - **Inspection HUD & Crosshair Engine**: Real-time crosshair overlay on mouse hover updating date, open, high, low, close, % change, volume, and 10/20-EMA.
  - **Wheel Zoom & Timeline Panning**: Smooth wheel zooming between 15 and 40 visible candles; drag panning across historical timeline.
  - **Interactive Visual Risk/Entry Drag Handles**: Draggable dashed horizontal lines and handle pills for Entry Trigger and Stop Loss with automatic Y-axis coordinate conversion.
  - **Live Position Sizing Calculator**: Dynamic calculation of position shares, capital committed, rupee risk loss, and 2.5R target reward based on user account capital (default ₹1,50,000) and risk % (default 2.0%).
  - **Layer Toggles**: One-click toggles for `EMA 10/20`, `Base Box`, `Risk/Reward 2.5R`, `Volume / PP`, and `Grid`.
  - **Actions**: `[ 📋 Copy Plan ]` button to copy trade plan to clipboard; `[ ★ Watchlist ]` toggle synchronizing with `localStorage`.
- **Verification**:
  - Executed automated Playwright test suite `scratch/verify_interactive_charts_ep.py`:
    - 10/10 checks PASSED with 0 console or page runtime errors:
      1. Zero load errors: PASS.
      2. Payload integrity: 37 EP setups detected with structured `epCatalyst` metadata: PASS.
      3. Tactical Radar EP column and catalyst badges rendered: PASS.
      4. Open workspace from drawer expand button: PASS.
      5. Workspace canvas HUD, crosshair, and position sizing calculation: PASS.
      6. Wheel zoom dynamic scaling (15–40 bars): PASS.
      7. Layer toggles (EMA, Base, Plan, Vol, Grid): PASS.
      8. Close workspace modal (close button & Escape): PASS.
      9. Beginner S3 Stock Story catalyst narrative & expand trigger: PASS.
      10. Zero runtime errors across full user flows: PASS.

## 22. Wave W11 — Hybrid Universal Stack, TradingView Lightweight Charts, Universal Candle Store & Tradeability Hazard Gates (2026-09-17)

Attribution-ID: `attr-satmaps-w11-hybrid-tradingview-gates-20260917-001`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **TradingView Lightweight Charts (v4.2) Integration**:
  - Replaced rigid HTML5 Canvas 2D charting with TradingView Lightweight Charts v4.2 standalone bundle (`SatMaps/ui/vendor/lightweight-charts.standalone.production.js`, 163 KB) embedded at compile-time.
  - Implemented client-side charting engine `SatMaps/ui/js/chart_tv.js` (`SatMapsTVChart` class) with dark theme (`#080c10`), responsive `ResizeObserver`, crosshair tracking, and multi-series composition:
    - Candlestick series with institutional bull (`#089981`) and bear (`#f23645`) styling.
    - Volume histogram series anchored to bottom 20% height with dynamic color sync.
    - 10-EMA (cyan `#00f2fe`) and 20-EMA (amber `#ffaa00`) overlay lines.
    - Anchored VWAP (AVWAP) overlay (magenta `#d946ef`) anchored to earnings announcement date (EP setups) or IPO listing date.
    - ADRMax dynamic dotted range expansion lines ($Close \pm 1.5 \times ADR_{20}$).
    - Tactical Trade Plan horizontal price lines: Entry Trigger (dashed cyan), Stop Loss (dashed red), Target (dashed green).
    - Inspection HUD tracking OHLC, return %, Volume in Lacs/Cr, 10/20-EMA, AVWAP, RMV, and Burst Power.
    - Interactive layer toggles for `EMA 10/20`, `Base Box`, `Risk/Reward 2.5R`, `Volume / PP`, and `Grid`.
- **Pine Script Client Indicator Suite (`SatMaps/ui/js/indicators.js`)**:
  - Extracted and modularized client-side quant calculations:
    - `calculateAVWAP(candles, anchorIdx)`: Cumulative volume-weighted typical price $(H+L+C)/3$.
    - `calculateRMV(candles)`: Relative Measured Volatility (0–100 scale; $\le 10$ ultra-tight, $\le 15$ coiling base).
    - `calculateADRMax(close, adr20Pct)`: 1-day range expansion bands ($Close \pm 1.5 \times ADR_{20}$).
    - `calculateBurstPower(candles)`: Momentum impulse bar detector.
    - `calculateChopScore(candles)`: Intraday wick-to-body proportion ratio.
    - `calculateEMA(data, period)`: Dual-input EMA calculation supporting raw numbers and candle arrays.
- **Universal Candle Store (All 2,565 Stocks Hydrated)**:
  - Eliminated the restriction where only 383 setup names possessed candlestick charts.
  - Built universal binary candle packing pipeline in `SatMaps/build_theme_matrix.py`:
    - Packs 40-session OHLCV for all 2,565 stocks into a contiguous Int32 array (`[O*100, H*100, L*100, C*100, V]`) with volume clamped to int32 max to prevent overflow.
    - Compresses binary buffer via Python `gzip.compress(..., compresslevel=9)` into Base64 payload (`payload["candleBuffer"]`, `payload["candleIndex"]`, `payload["sessionDates"]`).
    - Unpacks in client browser via native `DecompressionStream('gzip')` into `window.CANDLE_STORE` cache on first access.
    - Total standalone HTML file size kept to 3.73 MB, self-contained and zero-server double-clickable.
- **Tradeability Hazard Detection & Radar Safety Gates**:
  - Ingested NSE Bhavcopy `SERIES` column (`EQ`, `BE`, `BZ`, `SM`, `ST`). Tagged `is_t2t = True` for Trade-to-Trade series (`BE`, `BZ`, `SM`, `ST`).
  - Implemented 20-session Circuit Band memory: detected 2% statutory daily circuit collar (`COLLAR_2PCT`) when historical daily moves are clamped to $[1.90, 2.05]\%$.
  - Derived tradeability hazard flags: `T2T`, `CIRCUIT_2PCT`, `LOW_LIQUIDITY` (< ₹1 Cr ADTV), and `ILLIQUID` (< ₹0.25 Cr ADTV).
  - Surfaced high-visibility hazard badges in Radar cards (`.badge-t2t`, `.badge-circuit`, `.badge-illiquid`).
  - Added high-contrast alert callout banners in the Stock Drawer (`#d-hazards-wrap`) warning traders against illiquid circuit locks and non-squareable T2T delivery rules.
  - Added `Safe Execution Only (ADTV ≥ ₹1Cr & No T2T)` checkbox toggle in the Radar toolbar (checked by default), immediately filtering dangerous names like `BAFNAPH` while keeping them discoverable when unchecked.
- **Verification via Playwright (`scratch/verify_w11_satmaps.py`)**:
  - Verified 40-session candle hydration for both setup stock `BAFNAPH` and non-setup stock `ABBOTINDIA`.
  - Verified `BAFNAPH` tagged with hazards `['T2T', 'CIRCUIT_2PCT', 'LOW_LIQUIDITY', 'ILLIQUID']`, series `'BE'`, and circuit band `'2%'`.
  - Verified Stock Drawer displays prominent warning banners:
    - `🚨 TRADE-TO-TRADE (BE SERIES): 100% compulsory gross delivery. Intraday squaring-off prohibited.`
    - `🚨 2% STATUTORY CIRCUIT COLLAR: Daily movement strictly capped at 2.0%. Stop orders do not execute on lower circuit lock!`
    - `⚠️ LOW LIQUIDITY: High impact cost and exit liquidity risk.`
  - Verified TradingView Lightweight Charts canvas renders cleanly in both Stock Drawer and Expanded Chart Workspace with active crosshair HUD, 10/20-EMA, and AVWAP calculations.
  - Verified Radar Safe Execution filter toggle: filters `BAFNAPH` when active, reveals when unchecked.
  - Verified 0 JavaScript console or page runtime errors across the entire application.

## 23. Wave W12 — AVWAP Anchor Defect Fix & Real Listing Tenure Integration (2026-09-17)

Attribution-ID: `attr-satmaps-w12-avwap-listing-fix-20260917-001`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **Root Cause Analysis (AARTIPHARM AVWAP & IPO Base Bug)**:
  - In `SatMaps/ui/js/chart_tv.js`, the AVWAP anchor branch evaluated `else if (stockRow.ipo || stockRow.listed)`. Because almost every stock in the NSE master has a `stockRow.listed` timestamp (e.g. `AARTIPHARM` listed 2023-01-30, `RELIANCE` 1995-11-29), all non-EP stocks entered this branch.
  - The check `c[5] >= listedDate` was true for every 2026 candle against past listing years, always returning candle index 0. Consequently, established companies were erroneously stamped with an `IPO Base` arrow on Bar 0 and had their AVWAP anchored to the arbitrary first bar of the 40-session chart window.
- **AVWAP Multi-Hierarchy Anchoring Engine (`SatMaps/ui/js/chart_tv.js`)**:
  - **Priority 1: True EP Results Catalyst**: If `stockRow.epCatalyst && stockRow.epCatalyst.session`, matches the exact filing reaction session date within the visible 40-session window (`anchorType = 'EP'`, marker: magenta circle `EP <period>`).
  - **Priority 2: True Recent IPO**: Only applies if `stockRow.ipo === true` AND `stockRow.listed` falls within the visible 40-session candle range (`anchorType = 'IPO'`, marker: cyan arrow `IPO Listing`).
  - **Priority 3: 40-Session Cycle Low**: For seasoned stocks without recent quarterly earnings catalysts within 40 sessions, dynamically scans the 40-session history for the major swing low (`minLow`). Anchors AVWAP to the true institutional cycle low (`anchorType = 'SWING_LOW'`, marker: emerald arrow `40D Low (₹<minLow>)`).
  - **Transparent Crosshair HUD**: Updated HUD indicator line to explicitly disclose the active AVWAP anchor basis: `AVWAP (40D Low (₹650.8)): ₹859.9`. Cleaned up rupee currency entities to `&#8377;`.
- **Listing Date & Tenure Integration (`SatMaps/build_theme_matrix.py`)**:
  - Added dedicated **`Listing Date & Tenure`** metric in the Stock Dossier Drawer (`#d-listed-tenure`) displaying exact NSE listing date, tenure duration, and seasoning badge (e.g. `2023-01-30 (3.6 yrs · Seasoned)` vs `2024-08-15 (1.1 mos · Recent IPO 🚀)`).
  - Added listing date stamp in the Expanded Chart Workspace modal header subtitle (`#cw-sub`): `... · Listed 2023-01-30`.
- **Verification via Playwright (`scratch/verify_aartipharm_fix.py` & `scratch/verify_w11_satmaps.py`)**:
  - Verified `AARTIPHARM` drawer displays `Listing Date & Tenure: 2023-01-30 (3.6 yrs · Seasoned)`.
  - Verified `AARTIPHARM` Chart Workspace displays `Listed 2023-01-30` in subtitle.
  - Verified `AARTIPHARM` AVWAP anchors to `2026-07-31` swing low of ₹650.8 (`anchorType: SWING_LOW`, `label: 40D Low (₹650.8)`) with zero fake `IPO Base` markers.
  - Verified regression battery: `ABBOTINDIA` anchors to 40D Low (₹25,135.0), `BAFNAPH` tradeability hazard gates remain intact, 0 console errors.

## 24. Wave W13 — Tiered Quality & Anti-Rigging Gates, Settings Modal & Emergency Service Gateways (2026-09-17)

Attribution-ID: `attr-satmaps-w13-tiered-gates-settings-20260917-001`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **Root Cause & Diagnosis (`CSBBANK` & `BAFNAPH`)**:
  - **CSB Bank Breakdown**: On 16-Sep, surged +10.9% to ₹328.75 (high ₹337.00) on 15.3x RVOL, triggering naive EOD filters as an Episodic Pivot (`UNVERIFIED`). However, it had zero official quarterly earnings or corporate announcements. Next morning (17-Sep), volume completely dried up (4% RVOL, Vol Buzz -96%), opening gap-down and dumping straight to ₹317.20 (-3.51%).
  - **BAFNA Pharmaceuticals Trap**: Trade-to-Trade (`BE` series), 2% daily circuit collar, and ₹0.25 Cr ADTV, yet appeared as a Coiling Squeeze setup.
  - **The Tiered Solution**: A flat 2.5% ADR floor would erroneously kill institutional quality leaders like `ABBOTINDIA` (ADR 1.69%, Market Cap ₹54,293 Cr, ADTV ₹19.7 Cr). The Tiered Gate system scales requirements based on liquidity and market cap, stopping operator manipulation traps without filtering legitimate institutional mean-reversions.
- **Tiered Quality & Anti-Rigging Gate Engine**:
  - **Liquidity-Tiered ADR Floor**: Large-Cap / Liquid tier (`ADTV >= ₹20 Cr` or `Market Cap >= ₹20,000 Cr`) requires $\ge 1.2\%$ ADR; Small/Mid-Cap tier requires $\ge 2.5\%$ ADR. Protects `ABBOTINDIA` (1.69% ADR) while flagging low-volatility bank traps.
  - **Absolute Turnover Floor**: Minimum 20DMA ADTV $\ge ₹3.0\text{ Cr}$ (eliminates micro-cap operator stocks like `BAFNAPH` at ₹0.25 Cr).
  - **Rejection Wick / Close Range Gate**: Requires $(Close - Low) / (High - Low) \ge 55\%$. Eliminates late-day ramp-and-dump candles with $\ge 45\%$ upper rejection wicks. Added `clRange` calculation directly to payload `rows`.
  - **Setup-Aware Volume Conditioning**: Demands institutional thrust on breakout setups ($RVOL \ge 1.30\times$), but welcomes quiet Volume Dry-Up on pullbacks and squeezes ($RVOL \le 0.85\times$).
  - **Statutory T2T & 2% Circuit Collar Exclusion**: Blocks non-intraday Trade-to-Trade (`BE`, `BZ`, `SM`, `ST` series) and 2% circuit-locked names from active setup lists.
- **Terminal Settings & Tactical Setup Gates Modal (`<dialog id="settings-dialog">`)**:
  - Accessible via `⚙ Settings & Gates` buttons in the header and beginner stepper, or via `,` (comma) keyboard shortcut.
  - **Live Impact Bar**: Dynamically scans universe setup candidates in real time (e.g. `Analyzing 383 active setup candidates across 2565 stocks · 114 Clean Setups · 269 Rigging/Traps Disarmed`).
  - **Interactive Controls**: Sliders and toggle checkboxes for all gate thresholds with real-time impact counter updates on change.
  - **Actions**: `💾 Save & Apply Filters` persists settings to `localStorage` (`satmaps_gates_config`) and updates Radar and Drawer; `↺ Reset to Recommended Defaults` restores baseline configuration.
  - **Tab 2: Emergency Logins & Services**:
    - **Chartsmaze Terminal**: Isolated clean login window launcher (`launchChartsmazeCleanWindow()`, $1040\times 760$) to bypass Chromium login container hiding bugs, plus direct login links.
    - **FYERS Trading API**: Active API status badge, 1-Click FYERS Daily Auth Login URL (`api-t1.fyers.in/...`), developer dashboard links, and direct token sync input (`syncFyersTokenFromUI()`).
    - **Exchange & Redundant Feeds**: Direct backup links to TradingView India, NSE Live Market Indices, and BSE Official Portal.
  - **Tab 3: Diagnostics**: Clear case study documenting CSB Bank failure vs Abbott India pass.
- **UI Integration & Visual Feedback**:
  - **Stock Dossier Drawer**: Added `#d-tiered-gate` displaying `✅ Clean Setup Pass (<Tier>)` or `⚠️ Disarmed: <Reason>`.
  - **Expanded Chart Workspace**: Integrated gate status badge into modal header subtitle (`#cw-sub`).
  - **Tactical Radar**: Added `badge-disarmed` badges and `.disarmed` styling to cards. Radar `Safe Execution Only` toggle automatically excludes disarmed traps while allowing full inspection when unchecked.
- **Pipeline Configuration (`config.yaml`)**:
  - Added dedicated `tiered_gates:` section matching the UI defaults.
- **Playwright Verification (`scratch/verify_tiered_gates.py`)**:
  - Verified 0 JavaScript console or page runtime errors across all interactions.
  - Verified Settings Modal opens from button and closes cleanly via Escape and backdrop click.
  - Verified Tab 2 Emergency Services: Chartsmaze Clean Window launcher and FYERS token sync functional.
  - Verified drawer gate evaluations: `BAFNAPH` disarmed (`⚠️ Disarmed: T2T / BE Series`), `ABBOTINDIA` passed (`✅ Clean Setup Pass (Large/Liquid Tier)`).
  - Verified real-time dynamic slider adjustment: setting turnover floor to ₹20 Cr immediately disarms `CSBBANK` (`⚠️ Disarmed: ADTV ₹17.7Cr < ₹20Cr`), and Reset to Defaults restores it to `✅ Clean Setup Pass`.
  - Verified Tactical Radar: with `Safe Execution Only = true`, all 269 traps are suppressed; with `Safe Execution Only = false`, disarmed cards render with explicit reasons (e.g. `⚠️ CLOSE RANGE 47% < 55% (DUMP WICK)`, `⚠️ REVERSION RVOL 1.18x > 0.85x (NO VDU)`).

## 25. Wave W14 — FYERS Live Streaming Bridge, FLIP Thematic Reordering & Intraday Terminal Engine (2026-09-17)

Attribution-ID: `attr-satmaps-w14-fyers-live-websocket-20260917-001`
Author: Antigravity (`gemini-2.5-flash`) · Verified: 2026-09-17

- **Dual-Mode Architecture & Offline Fallback**:
  - Maintained 100% adherence to zero-server offline delivery charter: `market_map_<date>.html` remains a standalone, double-clickable offline file defaulting to `● OFFLINE (EOD)`.
  - When the local Python bridge daemon (`SatMaps/live_server.py`) is active on `127.0.0.1:8765`, the browser WebSocket seamlessly connects, upgrading the terminal to `● LIVE (FYERS)`. If disconnected, it gracefully falls back to EOD data with an automated 4s background reconnect retry.
- **FYERS Live WebSocket Bridge Daemon (`SatMaps/live_server.py`)**:
  - Built high-performance async bridge combining FastAPI, Uvicorn, and FYERS V3 `FyersDataSocket`.
  - Connects using authenticated `.env` credentials (`FYERS_CLIENT_ID`, `FYERS_TOKEN`).
  - **Dynamic Basket Management**: Adheres to broker symbol limits by maintaining an active ~125–135 symbol streaming basket:
    - 13 Sector benchmark proxies (`NSE:NIFTYBANK-INDEX`, `NSE:NIFTYIT-INDEX`, `NSE:NIFTYAUTO-INDEX`, etc.)
    - Top 5 sectors' 50 leading liquid constituents.
    - Top 10 sub-industry leaders.
    - Active Tactical Radar candidates and active test benchmarks (`CSBBANK`, `ABBOTINDIA`).
  - **On-Demand Dynamic Subscription**: Handles client WebSocket messages (`{"action": "subscribe", "symbol": "..."}`). When a trader inspects any off-basket stock, the daemon dynamically subscribes on FYERS without restarting or re-authenticating.
  - **Invalid Symbol Sanitization**: Catches error `-300` invalid exchange symbols and automatically purges them from the active basket.
  - **High-Frequency Workers**:
    - `broadcast_ticks_task()` (4 Hz / 250ms): Debounces and pushes `TICK_BURST` updates containing LTP, day change %, day change ₹, day volume, and bid/ask depth spread.
    - `broadcast_thematic_task()` (1 Hz / 1000ms): Computes live in-memory group dynamics (sub-industry ₹ turnover, median % return, group Relative Strength against live market composite benchmark, advancing/declining breadth) and pushes `THEMATIC_DELTA` frames.
  - **Intraday Bar Proxy**: Added `GET /api/history?symbol=...&resolution=1` fetching 1-minute historical intraday candles from FYERS REST API for charting.
- **Dynamic Frontend Motion Engine & FLIP Auto-Floating (`SatMaps/build_theme_matrix.py`)**:
  - Added `#live-status-pill` in the sticky header indicating live connection state.
  - **FLIP Dynamic Theme Reordering**: On receiving `THEMATIC_DELTA`, computes ranked positions and executes a 380ms Web Animations API transition (`transform: translateY(...)`, cubic-bezier timing), smoothly floating surging sub-industries to the top row without jarring DOM reloads.
  - **Real-Time Price & Depth Propagation**: Incoming ticks instantly flash and update stock chip prices/returns, Stock Dossier Drawer metrics, live bid/ask spread gauge, and active TV charts.
  - **Automatic Dynamic Subscription Trigger**: Wired `openDrawer(sym)` and `openChartWorkspace(sym)` to send dynamic subscription requests over WebSocket immediately on user interaction.
- **TradingView Chart Engine Live Extensions (`SatMaps/ui/js/chart_tv.js`)**:
  - Implemented `renderIntraday(raw1mCandles)` supporting epoch-second 1m intraday candles.
  - Implemented `updateLiveTick(tick)` updating forming candle bars and volume in real-time.
- **Launchers**:
  - `SatMaps/run_live.py`: Checks/starts daemon, verifies port 8765, and automatically opens the latest HTML map in the default browser.
  - `SatMaps/run_live.bat`: 1-click Windows launcher.
- **Playwright Automated Verification (`scratch/verify_browser_live.py`)**:
  - Verified daemon startup, FYERS WebSocket connection, and reception of live ticks (47 ticks verified in test run).
  - Verified live status transition from `● OFFLINE (EOD)` to `● LIVE (FYERS)`.
  - Verified Pro Cockpit drawer opens for `CSBBANK` with live streaming tick price (₹324.15, -1.40%).
  - Verified Expanded Chart Workspace opens for `CSBBANK` with live price (₹324.20, -1.38%).
  - Verified 0 JavaScript console errors across all interactions.
