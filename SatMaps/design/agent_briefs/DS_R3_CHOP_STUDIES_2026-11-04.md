# DeepSeek brief R3: chop-edge studies, universe-wide, every chop episode 2011–2026 (analysis only)

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r3`.
Read first, in full: `design/research/ALPHA_RESEARCH_PLAN_2026-11-04.md` (PRIORITY section), `design/research/PRACTITIONER_RULE_SPECS_2026-11-04.md` **Part A (A0–A8 are the exact rules and test ranges)**, `design/research/REGIME_HISTORY_2010_2026.md` + `design/data/market_state_history_asof.jsonl` + `design/data/breadth_regime_history.jsonl` (R0), the engine `tools/research/alpha/` (panel, sim, portfolio, controls, grid — R2) and `design/research/ALPHA_ENGINE_SMOKE_2026-11-04.md`.

## Define chop
A session is CHOP if the as-of router is CHOPPY **or** the breadth regime is CONTRACTING/NEUTRAL with the equal-weight index below its 50-day average. Report both definitions separately; list the chop episodes (start/end dates) — expect 2011, 2015–16, 2018–19, 2022, 2025–26.

## Families (Part A of the specs; one row per variant; ≤ 40 variants total — choose grid points from the A8 ranges, pre-registered in the trial log BEFORE running)
A1 U&R / MA pullback reclaim (21 vs 50; VDU, DCR, room-to-supply ranges; exits: rule of thirds vs single +1.2R target vs 10-EMA trail) · A2 washout stretch (−1.5/−2.0/−2.5 ADR below 21-EMA, RSI2 < 10; limit entry; exits: close > 5-SMA / stretch target) · A3 dEP days 3–8 (liquid ≥ ₹20 Cr; flag above day-1 low/VWAP; circuit-locked day 1 and > 15% pre-run excluded) · A4 down-day resilience + RSNHBP, entered on a pullback reclaim · A5 IPO windows d15–75 / d95–150 (sessions since listing; blackout d160–195) · A7 baseline pivot breakout (20-day high).

## Measurement
- Per trade (sim): R distribution, win %, payoff, expectancy, MFE/MAE, holding days, exit reason — net tier costs; circuit-locked days unfillable.
- Per family: **matched random twin** (same date, tier, ADR band, same mechanics) — report lift = family − twin.
- **Portfolio** (portfolio.py), chop sessions only (cash outside chop, measured), ₹1.5L: (a) 1% risk / 8 positions / 8% heat, (b) owner ULTRA_HIGH 2% / 8 / 12%: CAGR, max DD, MAR, payoff, top-5%-trade share, time in cash, longest losing streak.
- **Per chop episode** (walk-forward: pick each family's grid point on earlier episodes only, evaluate on the next; report the out-of-episode numbers as the headline, in-sample beside them).
- BH-FDR across all variants × episodes; N_eff by clustering trades per date.
- Verdict words only: PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. Never REJECTED.

## R2 review notes (Fable, 2026-11-05): must handle
- Panel `adr20Pct` was about 4% below a raw-bhav mean(H/L−1) on RELIANCE 2024-06-14 (2.113 vs 2.192). State which ADR definition you use, reconcile it once with `web/tools/adr.py` on 5 symbols, and keep one definition for stops and bands.
- `listingDate` equals the store start (2010-06-10) for names already listed then. Those are NOT IPOs. Build the IPO cohort from `design/data/ipo_identity.parquet` / the NSE IPO list, plus first appearances after 2010-06-10 that are not symbol renames or SME migrations. Report the cohort size against the expected ~800 mainboard IPOs.
- Corporate-action adjustment is heuristic (40,361 flagged events). Exclude trades whose window contains a flagged event within 2 sessions of entry or exit, and report how many were excluded.
- The smoke breakout drew down 46% at 1% risk. Report drawdown per episode for every family.

## Holistic state vector (controls everything below)
Read `design/research/MARKET_MODEL_HOLISTIC_2026-11-04.md` first.
- Stamp every trade row with its §2 state vector (L0–L7).
- The headline per family is "in which states it pays and how much".
- Also add:
  - **exit variant X-LUK**: trim 15% at +4R, stop to breakeven, trail the rest on a daily close below the 9 EMA (fast) / 21 EMA;
  - **self-feedback state**: the family's own trailing 10-trade result at entry.
- **Tight-stop variant for every family**:
  - stop = the low of the trigger/reclaim bar (≈ 1 ADR), with X-LUK exits;
  - report the payoff ratio and % of equity at a fixed 0.3–0.5% risk next to R;
  - benchmark: Luk payoff 8.0×, Qullamaggie 9.1×, against ours 2.2–2.5× so far.
- Rebuild the IPO cohort from the NSE IPO list / ipo_identity, not "first appearance in bhav" (renames and SME migrations contaminate it), and condition IPO bases on L5 sponsorship.

## Owner architecture doc (Polymorphic Trading Engine Architecture, §4b of the market model): reuse and test
Use the existing product features in the panel; do not re-derive them differently:
- `web/tools/kalman.py`;
- `footprint.py` (Deliv_Z, Ticket_Z, HV1/HVIPO, volume step-up);
- `stage.py` (base_count);
- `market_state.py` (Hurst, mean pairwise correlation);
- `archetypes.py` (MA respect);
- `tools/testlab/polykit/factors.py` (momentum factor).

Add:
- **(a) exits, three-way by state:** doc chop-harvest (33–50% at +1–1.5R, BE) vs X-LUK vs the owner's rule of thirds, plus a Kalman trail with gap re-init;
- **(b) regime:** 2-mode router first, then Hurst/ρ̄ terciles as extra state only;
- **(c) presence/freshness axes:** Deliv_Z ≥ 2 & Ticket_Z ≥ 1.5 & close > AVG_PRICE; day-1 vs day-2 entry; base number 1–2 / 3 / 4+; first vs later MA touch;
- **(d) residual-α column per family:** OLS on the Nifty 500 + momentum factor;
- **(e) portfolio sizing variants:** flat vs RC_t (RC_0 + YTD P&L) vs Cold/Hot last-5;
- **(f) per-teacher rows:** Manas / Umang / Sakata-Dalton / Chhirag;
- **(g) IPO by the Chhirag 5-class taxonomy.**

Starvation guard: cells = pre-registered 1-way + top 2-way only, with min N 30 and shrinkage.

## Conditioning axes (owner 2026-11-04: "you do very one-dimensional backtests") — mandatory
Every family result is ALSO reported conditioned on these axes (as-of values at the signal session; pre-registered terciles/states; min N 30 per cell else INSUFFICIENT-N; empirical-Bayes shrinkage toward the family's pooled mean; BH-FDR over all cells). Axes are **conditioning cells, never triggers or gates** (owner doc: macro lags price 2–3 sessions).
- **Macro:** India VIX level tercile + 5-day change sign; FII cash 5/20-day net sign (and FII+DII combined); USDINR 20-day trend; US 10Y 20-day change; Brent 20-day change. Check history depth first — repo feeds are thin (india_vix 2023-11+, fiidii_cash ~6 rows). Backfill to 2010 from **free public sources only** into `design/data/macro_history/` (FRED CSV: DGS10, DCOILBRENTEU, DEXINUS; NSE India VIX historical archive via polite `tools/feeds/nse_http.py`; NSDL/NSE FII-DII history if reachable). Anything unreachable → record the gap and report that axis as NOT-COVERED for those years; never impute.
- **Breadth:** breadth state (R0), % above 50-day tercile, new highs − lows sign.
- **Sector/theme:** the stock's sector RS rank tercile vs the universe (as-of); sector breadth.
- **Stock character:** liquidity tier, ADR tier, F&O vs cash-only, circuit band.
- **Event:** within 10 sessions after results (where covered), index-event window.
- **Day type:** signal session index day red > 0.5% vs not (DDR context).
- **Flow/positioning (see `design/research/FLOW_MACRO_THESIS_2026-11-04.md` H1–H7):**
  - absorption state (FII 20d cash < 0 and DII 20d > 0);
  - FII index-futures long % (bottom-decile flag + 10-day MA direction): backfill NSE `fao_participant_oi` archives first (merge-safe, polite nse_http; method reference github.com/prathmeshgupta/nse-participant-open-interest);
  - MF/Ins vs FPI net block/bulk deals in the stock, last 20 sessions;
  - dual-sponsor QoQ (where shareholding exists).
  - Add family **A9 block-absorption floor** (2 variants): MF/Ins buyer of a promoter/PE block → entry on a reclaim of the block price after a ≥ 2-session pullback; stop 1 ADR below the block price; exits as A1.
  - Also report the Nifty 50 − Smallcap 250 forward 10/20-day spread conditioned on the FII long-% state.
Report the top 2-way interactions (family × macro axis × breadth) by shrunk lift with CI, and which axes change the sign of lift (those are the "state routes"). A pooled ≈0 that is strongly positive in a pre-registered cell is UNPROVEN (pooled) / PROMISING-IN-STATE (cell), never dropped.

## R3b feature ablation (chop sessions only)
For every panel feature: out-of-episode rank IC (Spearman) with 5- and 10-session forward returns in ADR units, and incremental value in a simple model (regularised logistic / gradient boosting with purged walk-forward CV by episode) predicting "+1.2R before −1R" for A1/A2 candidates. Compare the doc's 4-pillar model (distance to 21/50 MA, pullback VDU, reclaim DCR, liquidity tier) vs the full feature set vs a 1-feature baseline. Report which features carry signal in chop and which are noise.

## Outputs
`tools/research/alpha/studies_chop.py` (+ tests for the chop-session definition, A1 signal on a hand fixture, A5 blackout), `design/research/CHOP_EDGE_STUDIES_2026-11-04.md` — top section: a plain-English ranked "chop edge book" (family, variant, where it works, out-of-episode expectancy and lift with CI, portfolio CAGR/DD per episode, what forward paper must confirm); then tables; then the ablation; then caveats. JSON in `design/data/diagnostics/`. Append PROMISING-IN-STATE triples to `design/data/pe_forward_candidates.json`.

## Rules
Analysis only — no product code changes. No git; never read `.env`; don't write `web/public/data`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. Run everything fully (shard by episode/year; RAM: only ~3.5 GB is free on this machine — load the panel one year at a time with only the needed columns, float32, and keep peak memory under 3 GB; never load all years at once). Sanity-check counts per episode on real data. Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-r3-chop-studies-20261104-001`. Final message: the chop edge book top 5, per-episode out-of-sample headline, ablation headline, tests, caveats.
