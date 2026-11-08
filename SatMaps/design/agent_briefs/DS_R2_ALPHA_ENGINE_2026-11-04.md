# DeepSeek brief R2: alpha research engine — as-of feature panel 2010–2026 + tail-aware trade & portfolio simulator

Repo `C:/Users/satta/Downloads/koreanguy/SatMaps`. Python `C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe`; pytest `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r2`. RAM is limited (~16 GB free at best): use per-year chunking / float32 / parquet caches under `design/data/alpha_cache/` (git-ignored: add `/SatMaps/design/data/alpha_cache/` to the repo-root `.gitignore`).
Read first: `design/research/ALPHA_RESEARCH_PLAN_2026-11-04.md` (R2 + standards), `web/tools/bhav_store.py` (bars 2010-06 → 2026-11, includes delisted names), `web/tools/snipe_ledger.py` (`tier_costs`), chartforge daily parquet `C:/Users/satta/Downloads/koreanguy/chartforge/data/daily/daily-<year>.parquet` (read via a small reader inside the repo package; check columns/adjustment), `web/tools/features.py` (existing definitions to reuse, e.g. ADR, RS), `tools/testlab/diagnostics/mechanics_test.py` (fill/stop conventions to stay consistent with).

## Package `tools/research/alpha/`
1. **`panel.py` — as-of feature panel**, one row per (symbol, session), computed only from bars ≤ session:
   - liquidity: 20-session median turnover (₹ Cr), tier (use `tier_costs` tiers), price;
   - ADR20 %, ADR contraction = ADR10/ADR50;
   - returns 1/3/6/12-month; RS percentile rank vs the liquid universe for each; RS line vs Nifty 500 (where index exists) and RS-line new 52-week high flag;
   - **linearity**: R² of log(close) on time over 50 and 100 sessions, Kaufman efficiency ratio (20, 50), % of last 50 sessions closing above 10-EMA and 21-EMA, max drawdown inside the last 50 sessions;
   - **tightness**: weekly close range % over last 3 weeks, daily close range % over last 5/10 sessions, NR7, inside-day count in last 5, distance from 20/50-session high in ADR units, base depth % and duration (sessions since the highest high in the last 65 sessions);
   - trend template (Minervini-style: close > 50 > 150 > 200 SMA, 200 rising 1 month, ≥ 25–30% above 52w low, within 25% of 52w high) as booleans + count;
   - volume: volume / 50-day average, volume dry-up (5-day avg / 50-day avg), up/down volume ratio 50;
   - **EP flags**: gap % (open vs prior close), day volume multiple, close position in range; results-day flag if `design/data/feeds/results_*` provides a filing on that date (mark coverage);
   - **IPO**: listing date (first session in store), age in sessions, listing-day high/low/close, base depth since listing high;
   - delivery % and delivery z-score (bhavcopy DELIV_PER) where available.

   No-look-ahead test: features at t unchanged when bars after t are removed (5 random symbol-sessions incl. one delisted name).
2. **`sim.py` — trade simulator:** given entries (symbol, signal session, entry rule, stop rule, exit rule), simulate on daily bars:
   - **entry:** next-session open, buy-stop at trigger (fill at max(open, trigger) if high ≥ trigger), or close-of-signal only when flagged "next-day order not needed" (default off). Upper-circuit-locked days are unfillable (high == low == open with a limit-up move ≥ band); lower-circuit days can't exit (exit at the next tradable open).
   - **stops:** structure low, k × ADR, or %; stop-first on ambiguous bars; gap-through stops fill at the open.
   - **exits:**
     - trailing close below 10/21/50 EMA;
     - % trail from the high;
     - partial at +nR with the rest trailing;
     - max holding period;
     - breakeven move after +nR.
   - **costs:** `tier_costs` per tier, both sides.
   - **output per trade:** R multiple, % return, days held, MAE/MFE (R), exit reason.

   Tests: 5 hand-computed fixtures (gap-through stop, partial + trail, circuit-locked entry refused, EMA trail exit, breakeven).
3. **`portfolio.py` — portfolio simulator:** daily, chronological, no look-ahead.
   - **inputs:** the candidate list per session with a ranking score, plus:
     - starting capital (default ₹1.5 lakh);
     - risk per trade %, max open positions, total heat cap %;
     - max per-sector exposure;
     - pyramiding (add 1–2 units at +1R/+2R with the stop raised, optional);
     - regime exposure scaling (a function of the regime label → risk multiplier and max positions);
     - a 5% ADV cap on size.
   - **outputs:**
     - equity curve;
     - CAGR, max drawdown, MAR, Sharpe/Sortino (daily);
     - win rate, payoff ratio, expectancy R;
     - share of total P&L from the top 5% of trades;
     - longest losing streak;
     - exposure %;
     - per-year and per-regime tables.

   Tests: deterministic tie-breaks; heat-cap enforcement; pyramiding arithmetic.
4. **`controls.py` — matched random baseline:** for any candidate list, draw same-session, same-liquidity-tier, same-ADR-band random stocks (seeded) and run them through the SAME sim + portfolio, so every strategy number is reported next to its random twin.
5. **`grid.py` — experiment runner:** declarative config (filters, entry, stop, exit, portfolio), walk-forward support (threshold fit on years < Y, evaluate on Y), every run appended to a trial log `design/data/alpha_cache/trials.jsonl` (config hash, period, metrics) for FDR later.

## Smoke run (prove it end to end, not a study yet)
Strategy "Leaders breakout" with simple illustrative parameters:
- **filter:** liquid tier ≥ ₹5 Cr median turnover; RS 6m ≥ 90th pct; trend template ≥ 7 of 8; R²(50) ≥ 0.7; ADR contraction ≤ 0.75; within 1.5 ADR of the 20-session high;
- **entry:** buy-stop above the 20-session high;
- **stop:** low of the last 5 sessions, capped at 2 ADR;
- **exit:** partial 1/3 at +3R, the rest on a close below the 21-EMA;
- **portfolio:** 1% risk, 8 positions, 8% heat.

Run 2011–2026 vs its random twin. Report per-year CAGR / max DD / top-5%-share for both. Label it a SMOKE TEST, not a finding.

## Rules
New package only (`tools/research/alpha/**`), the cache dir, the .gitignore line, tests, and `design/research/ALPHA_ENGINE_SMOKE_2026-11-04.md`. Never change product code. No git; never read `.env`; don't write `web/public/data`; don't run the nightly; never stop processes on ports 8181/4173/5197/5198. If the panel build is long, run it fully in chunks (don't silently sample). Append ONE MODEL_WORK_LOG line `attr-satmaps-ds-r2-alpha-engine-20261104-001`. Final message: panel size (symbols × sessions, years), test results, smoke-run table, runtime, any data issues (adjustment for splits/bonuses! check chartforge vs bhavcopy for corporate actions and say which you used and why).
