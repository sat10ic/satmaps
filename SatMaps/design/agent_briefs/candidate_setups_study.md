CANDIDATE-SETUP DISCOVERY STUDY — last 12 months of NSE bhavcopy (choppy/bear), EOD-only. Deliverable: `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md` + `design/data/candidate_setups/results.json` + the script `tools/testlab/study_candidates.py`. Exploratory, UNPROVEN by construction: it must NOT touch `design/data/feature_registry.json`, `registry.py`, snipes, presence, or any production file. No git. Never read .env. No network.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows). Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe. Pytest: ...\Scripts\pytest.exe (`-p no:cacheprovider --basetemp design/agent_briefs/_pyt_cand`).

## Reuse, don't rebuild (read these first)
- Panel loader + window: `tools/testlab/study_phase_d.py` (how it loads 2 years of bars via bhav_store / w4c_common, builds regime by date with `regime.compute_regime`, tiers liquidity, extracts events, and calls the ledger). Copy its loading pattern; do not import its DEP extractor (it has a known TypeError bug at :300).
- Fillable entries + exits + costs: `web/tools/snipe_ledger.py` `resolve_trade` / `tier_costs` (E1 buy-stop, E2 next open, E3 limit k×ADR, E4 close-reference-only; X1 time3, X2 hold5, X3 thirds, X6 triple barrier). Use E1/E2/E3 only; E4 is not fillable.
- Footprint z-scores for the whole panel: `web/tools/footprint.py` (`zscore`, `footprint_at`) — compute dvz/tz/LS/DCR per stock-day on the panel (vectorise if you can; a per-stock loop over 1,500 stocks × 250 days is acceptable if < 15 min).
- Regime labels: FLUSH/STRIKE/RECOVERY/NORMAL per session (regime.py). Also compute `chopState` from `regime.market_er15` if cheap.
- Results dates: `design/data/feeds/ep_earnings_merged.jsonl` (filing_day, timing); board-meeting intimations via `in_play.board_meetings` for "results in 1–3 sessions".
- IPO listing dates: whatever `web/tools/build_ipo.py` / `archetypes.py` IPO section uses (grep `listing`); if unavailable for history, say so and skip the IPO families.

## Window and honesty rules
- Sessions: last 250 trading sessions ending 2026-10-27 (≈ 2025-10-20 → 2026-10-27). Report regime share (how many FLUSH/STRIKE/RECOVERY/NORMAL sessions) first.
- Universe: liquid (median 20-day turnover ≥ ₹5 Cr), EQ series only, no BE/BZ, circuit-locked days excluded from entry.
- Every family gets: N events, N distinct sessions, fill rate per entry (E1/E2/E3), mean net R, median, P(win), P(≥ +1R), mean R by regime, mean R by half (first/second 125 sessions), CI95 by date-clustered bootstrap (200 resamples). Net of `tier_costs`. One cooldown of 5 sessions per stock per family.
- Base rate control: random entries matched by session and liquidity tier (same N), same exits. Report lift = family mean − control mean. A family with lift CI straddling zero is "NO EDGE SEEN"; never call anything PROVEN.
- Multiple testing: you will test ~12 families × 3 entries × 4 exits. Report BH-FDR q at 10% over the family-level lift tests. Say plainly how many survive.
- Look-ahead: every signal uses bars ≤ t; entry at t+1 or later; exits only on bars > entry. Add one unit test that appending a future bar does not change a signal at t.

## Families to test (mechanical, from the docs the owner supplied; cite the doc per family)
1. **WASHOUT_RSI2** (Connors/Alvarez, Quant.txt §1A): stock above rising SMA50 (or RS63 ≥ 70), RSI(2) < 10 **or** 3 consecutive lower closes, close within 1 ADR of SMA21/EMA21. Entries: E3 limit at close − 0.75×ADR (Bandy), E2 next open. Exits: X1 time3, X4-like "first close > SMA5" (implement as a custom exit if snipe_ledger lacks it; else X2 hold5), X6.
2. **CAPITULATION_BEAR** (Connors bear variant, Quant.txt §1A.2): index below SMA200 or regime FLUSH; stock RSI(2) < 2; E3 limit 3% below prior close; exit X1/X4-like.
3. **UR_RECLAIM_21_50** (critique §12/§14, ytd backtest Model 3): ≥ 2-day pullback touching/undercutting EMA21 or SMA50 with one VDU day (vol ≤ 0.85× 20d median), then a reclaim bar DCR ≥ 0.58 closing back above; room ≥ 1.2R to 20-day high. Entries E1 buy-stop above reclaim high, E2. Exits X3 thirds, X1, X6. (Phase D tested a UR family; this is the exact Model-3 spec — note overlap.)
4. **DEP_FLAG_D3_D8** (EP playbook §3, blueprint Part III): results filing day1 with move ≥ 2 ADR and DCR ≥ 0.7 on ≥ 3× volume; then 2–5 sessions holding above day-1 VWAP (use AVG_PRICE of day 1) with pullback volume ≤ 0.45× V1 and one inside/NR4 day; entry E1 above flag high (dEP-A) or E1 above prior-day high after an undercut-reclaim of VWAP1 (dEP-B). Exits X3, X6, X1. Invalidation: close < L1 → treat as stop.
5. **EP_DAY1_EOD** (playbook §2 Method 2): results day with ret ≥ 2 ADR, DCR ≥ 0.70, vol ≥ 3× 20d, prior-10-day run ≤ 12%, not circuit-locked; entries E1 (next-session buy-stop above day-1 high) and E2 next open. Exits X1, X2, X6. Split: gap EPs (open ≥ 2.5% above prior close) vs burst EPs (open < 2.5%). This is the ONESOURCE/ACUTAAS cell.
6. **PRESENCE_T1** (PES §9.1): exception count ≥ 5 of the 10 flags on day t (compute the flags from the panel: dvz ≥ 2, tz ≥ 1.5, LS ≥ 0.5, DCR ≥ 0.85, volume z ≥ 2, pocket pivot (up-day volume > max down-day volume of prior 10), ret ≥ 1.5 ADR, RS21 ≥ 90th pct, NR7 or inside, coil3 ≤ 1.1 ADR). Entries E1, E2. Exits X1, X2, X6. Split by catalystWindow (results in 1–3 sessions vs none) and by regime. This is the ACUTAAS/HILINFRA cell.
7. **PRE_RESULTS_PRESENCE** (owner thesis): results meeting in next 1–3 sessions AND (dvz ≥ 2 and DCR ≥ 0.7) on day t. Entry E2 next open, hold through results (X2 hold5) vs exit before results (X1-like exit on the session before filing). Report both; this is the D11 question inverted.
8. **SHORT_MOMENTUM_BURST_2D** (owner: "short momentum bursts"): day t ret ≥ 2 ADR on ≥ 2× volume, DCR ≥ 0.8, after ≥ 5 flat sessions (coil3 ≤ 1.5 ADR over the prior 5); entry E2 next open; exits X1 time3 and a custom "exit at next close if day-2 DCR < 0.4" (implement). Split by delivery (dvz ≥ 2 vs < 0).
9. **HEAVY_DELIVERY_UP_T1**: footprint class HEAVY_DELIVERY_UP or ACCUMULATION with ret ≥ 1.5 ADR (HILINFRA shape) → E1/E2, X1/X6.
10. **ER_CHOP_SWITCH** (Kaufman, Quant.txt §3): same as family 3 but only when market ER15 < 0.22 (CHOP) — vs when ER15 ≥ 0.35 (TRENDING) run a 20-day-high breakout control. Report whether the switch helps (chop → MR, trend → breakout).
11. **IPO_WINDOW_D15_75 / D95_150** (critique §12, archetypes IPO): if listing dates exist for 2025–26 IPOs: price above listing-day AVWAP, within the window, day with DCR ≥ 0.7 and volume ≥ 2× → E1 above the day high; exits X3/X6. Else skip and say why.
12. **THEME_LS_BREADTH_IGNITION** (QUANT spec 5.1): ≥ 50% of a sub-industry's liquid members with LS ≥ 0.5 and DCR ≥ 0.7 on day t (N ≥ 5) → buy the member with highest RS63 at E2; exits X1/X2. Use `cluster_radar` / `theme_tells` group membership (static sub-industry map).

Also produce a **"last 10 sessions" descriptive section** (2026-10-13 → 2026-10-27): per family, the names that fired and what happened next (forward 1/3-session return) — this is the owner's "what has been working these two weeks" question; keep it descriptive, N will be tiny.

## Intraday
We have no minute bars (Dhan token expired). State plainly that ORB / 15-min / scalping families are untestable here, and list exactly which Dhan endpoints and fields would make them testable (read `tools/dhan_token.py` and the Dhan docs link in design/missed_signals_2026-10-28/REVIEW.md for the names only; no network).

## Report format (`CANDIDATE_SETUPS_STUDY_2026-10-28.md`, ≤ 2,500 words, tables)
1. Window, regime share, universe size, runtime.
2. One table: family | doc source | N | sessions | best entry | best exit | mean net R | lift vs control | CI95 | by regime (4 numbers) | by half | q | verdict (NO EDGE SEEN / PROMISING / UNSTABLE).
3. The 3 most promising cells with their full numbers, and the 3 clearest "stop doing this" cells.
4. Last-10-sessions descriptive table.
5. What to add to the Presence stack / which lanes to open, as a recommendation only.
6. Risks + what was not tested and why. Markers Certain / Likely / Unverified; no invented numbers; runtime caps: if the full run exceeds 60 min, reduce to 125 sessions and say so.

Final reply ≤ 300 words: the table from section 2 condensed to family | N | lift | CI | verdict, the runtime, and anything skipped.
