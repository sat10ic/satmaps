# Settings tiers — REGULAR · IPO · EP (one registry, three tiers)

Attribution-ID: attr-satmaps-settings-tiers-20260920-166
Date: 2026-09-20 · Author: Hermes · Status: LIVE registry (display settings), none of it a trigger
Companion: `design/DESIGN_EVENT_BOARD_IPO_EP_20260920.md` (the EVENTS board) · `design/SPEC_IPO_EP_FOCUS_20260920.md` (claude, PROPOSED) · `design/INTEGRATE_METRICS_DIRECTIVE_20260920.md`

Rule for every row: **value · source · status · discipline.** Nothing in any tier is a buy/sell trigger; promotions happen only through `tools/experiment_ledger.py` (hash-chained). Missing data renders as a named absence, never a placeholder.

---

## A. REGULAR — desk-wide defaults (apply everywhere)

| Setting | Value | Source | Status |
|---|---|---|---|
| Scan floor | ≥61 sessions for full scanning (v1 universe); frozen desk cohort = 32 | v1 pipeline / desk payload | live (v1), cohort frozen |
| Volatility unit | ADR20 (`adr20` %) | v1 payload / directive §2 | live |
| Chase ceiling | `dist_pivot_pct > 3.0%` → cracked card | `modules/desk_gameplay.js:46` | live (display) |
| Base depth ceiling | `base_depth_pct > 35%` → cracked card | `modules/desk_gameplay.js:43` | live (display) |
| R-multiple display clamp | [−1, +3] | `modules/desk_gameplay.js:121` | display only |
| RMV thresholds | ≤15 tight (Stage II) · ≤10 ultra-tight (Stage I) | `build_theme_matrix.py:1353` (`compute_rmv`) | EXPERIMENTAL (`EXP-BASE-RMV-V1`) |
| ADRMAX constants | N=20 sessions, top 25% of green-session ranges, ≥4 green | `tools/v10_range_eval.py:56-58` | EXPERIMENTAL (`EXP-THRUST-ADRMAX-V1`) |
| ACT gate | ENTRY + EXIT sheets complete, on every surface | `test_p0_feedin.cjs` act.* | live |
| Risk / heat / size constants | ₹150k · heat · %risk | `modules/desk_contracts.js` | **PARKED** (gated off; no hard-code) |
| Type budget | min 8px, pixel type, no color-only cues | size-budget block in `rts_app.css` | live (owner-approved 8–10px) |

## B. IPO-specific settings

| Setting | Value | Source | Status |
|---|---|---|---|
| IPO flag | `is_ipo` = listed within **365 days**; 422 of 2,575 names | `build_theme_matrix.py:1473, :1858`; `listed` from EQUITY_L/SME_EQUITY_L (`:165`) | live (v1 payload) |
| IPO detectors | `IPO_SETUP` / `IPO_BREAKOUT` (§4.4) | `build_theme_matrix.py:1860-1885` | live (v1); surfaced as ticket chip, never a new detector |
| Scan carve-out | names under **21 sessions** are not scanned — shown on the listings strip instead ("not scanned, not ranked") | unidesk NL-1/NL-2 (`new_listings.json` / `NewListingsStrip`) | live (unidesk), port pending |
| Base geometry boundaries | `shallow_max_pct = 20.0` · `BOTTOM_CARVING > 35%` · depth×duration matrix · `freely_traded_sessions` | `unidesk/research/ipo_geometry.py:26-48`; exported `ipo_geometry.json` (versions `ipo-geometry-v1-beea29fa`, `ipo-entries-v1-e8b7be13`) | frozen boundaries; import, never recompute |
| AVWAP anchor | **IPO listing day** (priority 2, only when `is_ipo` and inside pane window) | `ui/js/chart_tv.js:422-433` | live rule (spec §2.4 of the board doc) |
| Young bases | `baseYoung` → levels labelled provisional (13 names in frozen payload) | v1 payload (`baseYoung` col) | display label |
| Golden marker | `ipo && epCatalyst` → **11 live names** (incl. **ALUFLUOR**); stricter `ipo && EP-family setup` → 5 (CMRGREEN, GANESHCP, OMNI, SHUKRAPHAR, VITAL) | verified 2026-09-20 from the frozen payload | display badge only |
| Float / turnover-on-float | cohort file `design/data/float_cohort.json` (31/32 + named absence; 3IINFOLTD no Promoters row); universe = deferred | float scrape (screener.in pages, 2s delay) | snapshot · UNCALIBRATED |

## C. EP-specific settings — tuned 2026-09-20 from the 12-name mini-backtest

Evidence: `tools/ep_avwap_mini_backtest.py` → `design/data/ep_avwap_backtest_20260920.json` · ledger `EXP-EP-PULLBACK-AVWAP-V1` = **INSUFFICIENT** (n=12) · display-only.

| Setting | Value (tuned) | Why (finding) |
|---|---|---|
| **Reacting session** (anchor) | `filing_day` when `timing` is `Before` **or `During`**; next session only when `After` | all 6 pops filed "During" — day 0 is the filing day itself; post-close rolls forward |
| **ED low/high + held/broke** | from the EP feed; `ed_low_broken=False` → **HELD**, else **BROKE** — headline flag on the ticket | 4/4 pops that HELD ED low worked mechanically; 6/6 weak names BROKE; the read, never a gate |
| **Entry reference** | first **AVWAP retest within +10 sessions**, fill at AVWAP | median +3.77R (hold-to-close) on the 4 clean pop entries |
| **Stop** | **EP-day low** (structural) | doctrine; caps the weak side at −1R instead of −40%+ |
| **VOID rule** (new) | retest fill ≤ EP-day low → **entry VOID**, ticket says `VOID — retest under ED low` | STLNETWORK case: pullback under the structural stop = no trade by doctrine |
| **During-market fields** | `gap%`, `gap_status`, `d1_candle` = **unavailable-with-reason**; day-0 and +5s/+10s reaction read from the store | During filings structurally lack gap matching (spec §3.3D) |
| **Coverage guard** | EP day outside store bars → fallback anchor + named coverage note (ONIXSOLAR: 24 sessions) | never pretend; the anchor simply doesn't qualify |
| **Feed staleness** | surface `catalyst feed N days old`; "results due" stays absent (no intimation rows; announcements partition last 2026-09-04) | no fake freshness |
| **Port candidates (deferred, V07-gated)** | unidesk `ep_signature.py` (S_ep: gap 25 / rvol 20 / close 20 / compression 20 / delivery 15, honest coverage, circuit guard) + `episodic_pivot_delayed.py` (REVIEW_REQUIRED-at-birth) | the craft detectors — port logic + guards, uncalibrated until V07 |

**Change log:** 2026-09-20 — During→filing-day anchor, VOID rule, ED HELD/BROKE headline, coverage guard, staleness clause (from the mini-backtest findings); S_ep + delayed-detector listed as port candidates (from `SPEC_IPO_EP_FOCUS_20260920.md`).
