TASK: Build 5 ideas from the J Law "multiple edge" talk, then test whether each one actually adds edge on NSE data. Test conditionally (polymorphic): never trust a pooled average.

Repo: C:\Users\satta\Downloads\koreanguy\SatMaps (Windows).
- Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe
- Pytest: C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe
- Always run pytest with `-p no:cacheprovider --basetemp design/agent_briefs/_pyt_jlaw`

## Hard rules

- Create NEW files only:
  - `web/tools/jlaw_edges.py`
  - `web/tools/test_jlaw_edges.py`
  - `tools/testlab/study_jlaw.py`
  - outputs under `design/data/jlaw_study/`
  - `web/public/data/jlaw_edges.json`
- Do NOT edit any existing file. Read and import only. Another agent may be editing other files.
- No git. Never read .env. No network.
- Never print secrets. Don't run refresh_all.py.
- Sanity-check every count on real data, and say so if a number looks implausible.

## Read first

- `design/EDGE_ENGINE_DESIGN_2026-10-26.md` §16: the polymorphic test protocol.
- `tools/testlab/grid.py`, `prereg.py`, `portfolio_sim.py`: the harness. Use it; don't reinvent shrinkage, FDR or walk-forward.
- `web/tools/archetypes.py`: the UR_PULLBACK and dEP candidates.
- `web/tools/snipes.py`: the LEADER_PULLBACK rule.
- `web/tools/snipe_ledger.py` `resolve_trade`: the ONLY trade-resolution and cost model.
- `web/tools/regime.py`: the Panel loader and regime states.
- `web/tools/adr.py`.
- `web/tools/theme_tells.py`: roles, laggardSpikeVeto, membership.
- `web/tools/features.py`.

## Part A: build `web/tools/jlaw_edges.py`

Write pure functions over the price panel with an as-of index, past data only, so the study can call them at ANY historical date.

1. **`confluence(sym, t)`**: count the independent supports inside a ±0.5 ADR band around the pullback low:
   1. the MA zone (EMA20/SMA20 treated as a band, not a line);
   2. SMA50;
   3. a prior swing high (a pivot high from 20–120 sessions back) that price broke above and now sits on ("old ceiling, now floor");
   4. a rising trendline through the two most recent pivot lows, last 60 sessions;
   5. the weekly 20-MA (item 2).

   Return the count plus the list of which supports are present.
2. **`weekly_support(sym, t)`**: resample to weekly bars (W-FRI, past bars only; a partial current week uses the data so far). Flag when the daily low is within 0.5 ADR of the weekly 20-MA or a weekly pivot level.
3. **`momentum_first(sym, t)`**: within the last 40 sessions before the pullback, there was a burst: a single day ≥ 2.5 ADR up on RVOL ≥ 2.5, OR 3+ consecutive up days totalling ≥ 4 ADR with RVOL ≥ 1.5. Also report whether a results filing (`design/data/ep_earnings_merged.jsonl`) fell within 2 sessions of the burst: catalyst yes/no.
4. **`sympathy(sym, t)`**: the stock moved ≥ 1.5 ADR on a day when a same-theme leader (theme_tells membership; leader = ALPHA_LEADER, or the top RS) had a results/catalyst burst the same or prior session. Return the peer and the catalyst date.
5. **`zero_cost_point(entry, price)`**: the fraction of shares to sell so that the money taken out equals your original stake: at a gain g, sell 1/(1+g) of the position (at +70%, 58.8%). It's a display helper only; there is no edge test.

**Layman fields.** Every output field gets a one-line plain-English label in `defs`:
- confluence → "Support stack: 3 floors meet here (21-day average, old ceiling now floor, weekly average)".
- momentum_first → "Had a real burst first: jumped 9% on 4x normal volume on 12-Oct after results".
- sympathy → "Moving with its leader: KAYNES reported results yesterday".
- weekly → "Weekly chart says support: sitting on its 20-week average".
- zero-cost → "Sell 59 of 100 shares at ₹X and the rest is free: you can't lose money on this trade any more".

Write `web/public/data/jlaw_edges.json` for the latest session, covering the current snipes + archetypes candidates, with the layman text.

## Part B: the dynamic edge study `tools/testlab/study_jlaw.py`

**OWNER RULE: tests run LAST, after the whole build.**
- **Build it, don't run it.** Write the study script and its pre-registration draft. Do NOT run the study on real data, and do NOT compute any real-data outcomes or R results.
- **Allowed checks:**
  - unit tests on synthetic panels;
  - a dry-run mode (`--dry-run`) that only counts historical candidate events per cell. No outcomes, so a cell can't be tuned after seeing results. Run the dry-run once on real data and report the event counts per cell, which shows whether cells reach N ≥ 30.
- **Ignore the instructions below that ask for real-data outcomes, REPORT verdicts or a promote proposal.** Implement them as code paths that run later under `--final`, and leave them unexecuted.

1. **Event set.** Rebuild the historical candidate events with the SAME rules as production:
   - LEADER_PULLBACK, via snipes' qualification logic, replayed per session. Look for an existing replay helper in snipes.py, snipe_ledger.py or the W3 study scripts first.
   - UR_PULLBACK, via the archetypes rules, at the reclaim-bar trigger.
   - Period: 2021-06 to the latest session.
   - Entry at the trigger close. Outcome from `snipe_ledger.resolve_trade` (costs included). Report both the time3 and the hold5 rules.
   - Sanity check: LP replay N must land near the known ~2,017 (2021–26). Report your N and any gap.
2. **Pre-register first** with `tools/testlab/prereg.py`, BEFORE looking at outcomes:
   - the cells, pass bars and holdout;
   - holdout = the last 4 months, untouched until the final pass;
   - BH FDR at 10%;
   - minimum N per cell 30;
   - empirical-Bayes shrinkage to the parent cell;
   - walk-forward with an expanding window;
   - sign stability in both halves.
3. **Conditioning (polymorphic).** For each new edge E in {confluence ≥ 3 vs ≤ 1 (2 = middle), weekly_support, momentum_first, momentum_first & catalyst, sympathy}, compare E-present vs E-absent within cells of:
   - regime state (FLUSH / STRIKE / RECOVERY / NORMAL);
   - archetype (LP / UR);
   - liquidity tier (≥ ₹50 Cr, ₹10–50 Cr, < ₹10 Cr median turnover);
   - F&O vs cash-only (`tools/feeds` or the F&O list snipes uses).

   Use 2-way cells first; use a 3-way cell only when N ≥ 30.
4. **Report.** Per edge × cell:
   - N, raw mean R, shrunk mean R, the delta vs E-absent with a date-clustered bootstrap CI, the q-value, and both-halves signs;
   - the holdout result;
   - a status of PROVEN / PROMISING / UNPROVEN / HARMFUL (HARMFUL = shrunk delta < 0 with q < 0.1).

   Also report the round-trip rate (+0.7R reached, then −1R) for E-present vs E-absent, since this is the chop problem.
5. **Outputs.**
   - `design/data/jlaw_study/results.json`;
   - `design/data/jlaw_study/REPORT.md`, written in **layman English first**: one short paragraph per edge, e.g. "Support stack helped: pullbacks where 3+ floors met lost less often in choppy markets (won 46% vs 38%, +0.21R per trade), proven in both halves and in the last 4 months". Then the technical tables.
   - A PROPOSAL file via `tools/testlab/promote.py` for `feature_registry.json`. Do NOT touch the live registry.
6. **Rules.**
   - No threshold tuning after seeing outcomes. If a pre-registered threshold looks wrong, report it and leave it.
   - Data window: the bhavcopy archive, via the regime Panel loader or the chartforge parquet. Use whatever the existing study scripts use.

## Tests

`web/tools/test_jlaw_edges.py`, synthetic, covering:
- each function's boundaries;
- weekly resampling with no lookahead (partial week);
- the zero-cost math (70% → 0.588);
- the sympathy match;
- a study smoke test on a tiny synthetic panel, checking that prereg refuses changed cells.

## Final reply

At most 400 words:
- files;
- exact pytest counts;
- the LP replay N vs ~2,017;
- per edge, the layman verdict line plus its status;
- anything implausible;
- assumptions.
