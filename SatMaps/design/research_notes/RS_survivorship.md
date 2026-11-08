# RS_survivorship — arXiv:2603.19380 vs SatMaps (survivorship bias, NIFTY Smallcap 250)

Hermes subagent, 2026-09-21, read-only study. Paper body read in full (PDF text, 25 pp, 67,571 chars). Every tool claim carries path + literal string. `design/desk_v2/*` was being edited by other agents during this read — shell.js copy is marked *in-flux*.

## 1. Paper mechanism (§3.2.4, Stage 2)

- Data: 2,459 NSE bhavcopy files 2016-09-01→2025-09-30, 2,284 trading days, 3,851,244 records → 3,846,234 clean EQ rows (99.87% retention), 3,154 unique securities (Samco public bhavcopy archive, §3.1.1).
- Reconstruction: for each of **39 quarter-end dates**: `MktCapProxy(i,t) = Close_Price(i,t) × TotalTradedQty(i,t)`; rank EQ descending; **exclude ranks 1–150, select 151–400**; record; repeat. Result: 1,437 ever-constituent stocks, 9,750 (date,symbol) pairs.
- Proxy justification (§5.5.2): official NIFTY uses free-float mcap but "shares outstanding and free - float factors, is not available through bhavcopy source" — traded value is a declared departure.
- Portfolios (§3.4): survivor = 252 current names EW daily-rebalanced; complete = all 1,437 ever-members EW `1/N_t`, daily rebalance on entry/exit, "N_t varies from 252 to approximately 600+".
- Decomposition (Stage 8): 1,185 removed → delisted (no trade 365+ days) / graduated (still trading, above median mcap proxy) / demoted (still trading, below). Bootstrap n=1,000: survivor 26.17% "exceeds 97.8% of resamples (p < 0.001)".
- Scope quote (Panel note §4): "These returns are not portfolio returns of a real investable strategy. They are annual returns of the index constituents, equal-weighted, with no transaction costs, no slippage, full daily rebalancing, and no liquidity constraints."

## 2. Bias numbers (Table 4 §4.2; Table 3 §4.1.2; §4.5)

| Metric | Survivor-only | Complete | Absolute | Relative |
|---|---|---|---|---|
| Annualized return | 26.17% | 21.23% | +4.94pp | +23.3% |
| Sharpe | 1.160 | 1.063 | +0.097 | +9.1% |
| Max drawdown | −42.3% | −48.7% | +6.4pp | +13.1% |
| Volatility (ann.) | 22.6% | 20.0% | +2.6pp | +13.0% |
| Cumulative 9y | 754% | 470% | +284pp | +60.4% |

Removals: 1,437 ever → 252 current (17.5%); 1,185 removed (82.5%) = delisted 232 (**16.1%** of universe; 19.6% of removed; avg −7.7%), graduated 476 (**33.1%**; +18.5% est.), demoted 477 (**33.2%**; +5.2% est.); all-removed avg +8.7% vs survivors +26.2%. Claim: "All three categories create bias. Not just dead stocks."

## 3. Accuracy + the paper's own limitations (§3.3, §5.5)

- Validation: 252/252 current constituents = **100%** (NSE fact sheet Sept 2025, the only externally verifiable list); 10-name manual spot check 10/10; 3 consistency checks (all 252 trade within 90 days; 0 exit-before-entry; removed exit avg 1,144 days vs 0). Historical **85–90% is an estimate**: "I cannot directly validate accuracy for each historical period because NSE does not publish historical lists" (§5.5.1), benchmarked to Brown 1995 (80%) / Elton 1996 (82%).
- **5.5.2** proxy is "a necessary methodological departure", validated only for the current period; the 85–90% absorbs "unobservable free - float changes, corporate actions, or index committee discretion".
- **5.5.3** exact NSE rebalancing dates unknown; quarter-ends approximate; "likely biases my estimate downward … making my findings conservative".
- **5.5.4** mergers/spin-offs/symbol changes unadjusted, "relying on symbol - level tracking"; ISIN linking is future work.
- **5.5.5** graduated-vs-demoted "uses proxy - based estimation (above vs. below median market - cap among still - trading removed stocks). Definitive classification would require tracking stocks subsequent index memberships … which is unavailable."
- Robustness (§5.4): semi-annual 4.82pp; alternate cutoffs 4.5–5.3pp; EW clipped 4.83pp but **VW clipped = −2.01pp** (sign reversal: "graduation bias"); subperiods 2016-19 +6.68 / 2020 −0.36 / 2021-23 +4.47 / 2024-25 +4.82; year-by-year 1 of 10 negative → bias is real but not universal.

## 4. Tool audit (path + string)

**(a) Disclosure copy — present, hand-waved, zero numbers.** `design/prototype/rts_data.js` `source_disclosure` (identical to `universe.disclosure`):
> "THIS IS NOT A POINT-IN-TIME UNIVERSE. Rank was taken at the final session, so the cohort is selected on an outcome-adjacent quantity and is survivorship-shaped by construction. It exists to exercise the V00A interaction prototype, not to evidence opportunity. Point-in-time membership, delistings, halts and omitted-symbol denominators are V00D/V05 work and are not implemented here."

Emitted at `tools/build_rts_data.py:673` `"source_disclosure": d["universe"]["disclosure"]`; same file `:798–800` declares `"delistings": {"availability": "not_in_source", "owner": "V00D/V05"}` and `"symbol_changes": {… "note": "delistings and symbol renames are not derivable from the single-session snapshot"}`. Consumer sites (*in-flux*): `design/desk_v2/views/shell.js:105,126–128` (coach term `universe`), `:154–155` (`PLAIN_NOT_PIT = "not a point-in-time backtest universe"`), `:773–778` (strip render), `:498–499` ("Declared universe basis: …"). Grep -ri 'survivor|delist|point-in-time' across `design/*.md`, `tools/*.py`, `design/prototype`, `design/desk_v2/views` returns rationale/limitation prose only — no measured magnitude anywhere. Fold-in target = the existing sentence.

**(b) Practice PIT machinery — PIT *dating* guarantee, explicitly not survivor-free membership.** `tools/build_practice_pit_bundle.py` (991 lines) emits 13 per-session bundles; `design/data/practice_bundle_manifest.json`: `bundle_count 13`, `excluded_sessions_count 116` (of 129), `candidates_with_reveal 384` / `without 32`, `excluded_candidates []`, `per_session_availability {'2026-09-01': 'available', …}`. The 116 exclusions carry verbatim:
> "… the frozen cohort is the top-4-by-rs63_pp-in-8-industries set selected as of 2026-09-18 (rts_data.source_disclosure: 'THIS IS NOT A POINT-IN-TIME UNIVERSE'), so a bundle over an earlier session would practice on a survivorship-selected cohort. Deferred to the V00D/V05 per-session frozen inputs…"

Bundle note: "Declared point-in-time practice bundle … missing data is an absence with a reason, never 0-filled." `tools/verify_practice_pit_bundle.py:15–38` states the guarantee actually proven: visible bars/events/histories dated `<= asof` and verbatim-equal to the named store; deal rows need `available_at <= asof`; reveal uses only post-asof snapshot rows; `EXIT CODE: 0 = every check PASSed (0 leaks)`. ⇒ no forward leakage in a 13-session window; membership is still the frozen final-session cohort. Bias disclosed, not fixed.

**(c) Data availability.** `history/snapshots`: 129 parquet, 2026-03-09→2026-09-18, 23 cols = session, symbol, px, c1, rs20_pp, rs63_pp, rs20_pctile, rs63_pctile, accel5, rvol20, adtv_cr, adr20, atrp20, above20, above50, above200, dist_hi, setups, base_hi, base_lo, industry, sub_industry, hist_sessions. **No mcap, no shares/float, no uclose/turnover** — size must come from `adtv_cr` (derived) or bhavcopy. Universe is **entry-only** (2,993 → 3,077; 89 in, 0 out), so the store cannot show churn. `C:\Users\satta\Downloads\koreanguy\data\bhavcopy`: 4,048 files, **4,022 distinct dates, 2010-06-10 → 2026-09-18, missing_months = []**; families `sec_bhavdata_full_DDMMYYYY` (3,818) + `cmDDMMMYYYYbhav` (230, 2025-03→2026-03). Columns: SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN/HIGH/LOW/LAST/CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER — **no ISIN** (paper's §5.5.4 refinement unavailable). All 129/129 snapshot sessions have a bhavcopy file. Ingestion already proven: `tools/base_calibration_study.py:16–19` (`REPO=parents[2]`, `BHAV = REPO/"data"/"bhavcopy"`), `:40–44` DuckDB over `sorted(BHAV.glob("*.csv"))`; outputs `SatMaps/base_calibration_results.json`, `design/data/family_rule_study.json` exist.

## 5. Probes run

1. Snapshot churn: 129 sessions, sizes 2,993–3,077; early-20 union 2,993 vs late-20 3,082 → **departed 0**, newcomers 89.
2. bhavcopy integrity: 4,048 files → 4,022 dates, 2010-06-10→2026-09-18, `missing_months = []`.
3. Snapshots↔bhavcopy join: **129/129** sessions covered, 0 missing.
4. 2026 window (142 files, 2026-03-02→2026-09-18) series mix: EQ 350,649 rows; SM 49,842; BE 29,334; ST 14,451; GS 7,150; GB 6,106 ⇒ `SERIES='EQ'` filter mandatory (paper filters identically). EQ symbols in window: 2,914.
5. **207 EQ symbols stop printing an EQ bar before 2026-09-01: 179 still trade under another series (mostly `BE`, trade-for-trade), 28 have no bar at all after their last EQ date. 28/28 of those 28 are STILL in the 2026-09-18 snapshot store** (AKZOINDIA last EQ 2026-04-14; several AXIS* ETFs last 2026-07-02).
6. Cohort-specific: **VIJIFIN last EQ bar 2026-03-18, trading as series `BE` by 2026-09-18, is in the frozen 32-name cohort** (`rts_data.js` families.proven) and in the store on both dates — index-relevant segment migration inside the desk's own 6-month window, unrecorded by any tool.
7. 2026-03-09 join: bhavcopy EQ 2,432 symbols, store 2,993, **all 2,432 present in both**; the 561 store-only names are non-EQ instruments (`3IINFO-RE`, `BANKETFADD`, ETFs/REITs/rights).
8. Size-source check: `design/data/float_cohort.json` coverage `{requested 32, parsed 31, unavailable 1}`, `float_label = "proxy = non-promoter share (100 - promoter_pct); NOT a free-float-vendor figure"` — 31-name scrape, not a universe-wide shares store.

## 6. Verdict

**(a) Citation fold-in — real, cheap, single-site.** Edit the existing copies, no new surface: `rts_data.js` `source_disclosure`/`universe.disclosure`, the `universe` coach entry + `PLAIN_NOT_PIT` strip line in `design/desk_v2/views/shell.js:128,155,773–778` (the "THIS IS NOT A POINT-IN-TIME UNIVERSE" substring is asserted at `design/desk_v2/tests/test_v2_structure.cjs:579` — keep it). Attributed clause: "External measurement (arXiv:2603.19380; NIFTY Smallcap 250, 2016-2025, bhavcopy reconstruction): survivor-only equal-weight backtests overstated annual return by 4.94pp (23.3%) and Sharpe by 0.097 (9.1%); 82.5% of members were removed over nine years (16.1% delisted / 33.1% graduated / 33.2% demoted)." Must stay labelled external and universe-specific: our cohort is top-4-by-rs63_pp in 8 of 332 industries, not the Smallcap 250. Effort: 1 copy edit + 1 test-string update.

**(b) R2/V00D feasibility — HIGH, ~80–85% of the paper's pipeline.** On disk: daily price+quantity+turnover per symbol 2010-06-10→2026-09-18 with no missing months (the paper's exact proxy is computable); 129/129 session join; a working DuckDB reader over all 4,048 files. Missing: **no ISIN** (symbol-level tracking only — the paper's own accepted limitation); **no NSE constituent list ever**, so the 252/252 validation is not reproducible here — internal consistency checks are all we inherit; **no shares outstanding / vendor free-float** (float_cohort = 31 names), so ranking must use the traded-value proxy and inherit the 85-90% accuracy as an assumption; no graduated/demoted ground truth (5.5.5 applies to us identically). We are better on two axes: 16 years vs 9, and a per-session store enabling session-level reconciliation instead of quarterly. Effort: 1 spike + 1 builder slice, no new data acquisition — (1) per-session universe by traded-value ranking with declared cutoffs, (2) reconcile against the 2,993→3,077 store universe and explain every name, seeding fixtures from the 207 EQ departures + 28 no-bar names, (3) survivor-free-vs-store comparison gated INSUFFICIENT-DATA until a validation exists.

**(c) Honest call — PARTIAL.** Benefit-real for (a): concrete, attributable numbers replacing hand-waving in copy that already exists, measured on exactly our data family. Benefit-real-but-unvalidatable-here for (b): the mechanism is reproducible, the *accuracy claim* is not (no constituent list to check against). Rhetorical-only if the 4.94pp/23.3% ever renders near cohort copy without the "external study, different universe" label, or if R2 is sold as a validated reconstruction. Do not let this paper be used to call the frozen cohort point-in-time.
