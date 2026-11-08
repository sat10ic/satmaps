# HANDOFF: Edge proving (Phase D), polymorphic and dynamic

Written 2026-10-26, late, by the orchestrator (Claude). This document is the complete brief for whoever runs edge proving next: a cloud agent, Codex, a Sonnet session or a human. It is self-contained; read it top to bottom before touching anything.

---

## 0. Goal in one line

Find out, honestly, **which SatMaps setups make money when traded the way the owner can actually trade them, in which market conditions, for which kinds of stocks**. Promote only those to "can say Buy". Everything else stays watch-only.

**Done means:**
- a polymorphic **edge map** exists (cells × shrunk net R × CI × N × status);
- every cell was **pre-registered** before its outcome was seen;
- the feature registry has a **proposal file**, and the owner approves it before it goes live;
- a **layman report** says, for each setup, "works / doesn't / not enough data, and when".

---

## 1. Why this matters now (verified facts, 2026-10-26)

- **No proven edge right now.** The only setup labelled PROVEN (`lp_post_flush`, leader pullback after a market flush) failed review (`design/FABLE_REVIEW_2026-10-26.md`, verified by the orchestrator):
  - its "N 2,017 trades, +0.24R" came from a replay script, and the study files cited as its source don't contain that number;
  - the live ledger for the **last 12 months** is **−0.07R over 3,637 trades**; STRIKE days alone are **−0.077R (N 373)**; the last 40 trades average **−0.57R**;
  - the plan's entry was **today's close**, but the tool runs after 18:00, so that **cannot be filled**. The fillable reclaim variant (a buy-stop) tested at **−0.098R** (`design/data/snipe_stack_2026-10-26_v2.md`).
- **The market** has been choppy/bear since mid-2026: breakouts rarely last 2–3 days.
- **The owner's style:** aggressive, ₹1.5L, swing "snipes" (enter early, exit fast); EP/dEP; theme rotation; IPO bases.
- **The owner's rule:** **tests are polymorphic and dynamic, never static or pooled.** A setup that averages ≈ 0 across everything may be strongly positive in one condition and negative in another. "Pooled ≈ 0" means UNPROVEN, never REJECTED.

---

## 2. What "polymorphic and dynamic" means here (binding)

### 2.1 Polymorphic: conditional cells, not pooled averages
Each setup is evaluated **inside cells** built from these axes (spec: `design/EDGE_ENGINE_DESIGN_2026-10-26.md` §16.1):

| Axis | Levels |
|---|---|
| Regime | FLUSH / STRIKE / RECOVERY / NORMAL; breadth tercile; **market efficiency ratio ER15** (trending ≥ 0.35 / mixed / chop < 0.22) |
| Archetype | LEADER_PULLBACK; UR_PULLBACK; dEP-A; dEP-B; EP day-1; EP_SPRING; IPO base (by lifecycle window); STRETCH_SNAPBACK; breakout (control) |
| Stock character | F&O vs cash; liquidity tier (₹1–3 / 3–10 / 10–50 / 50+ Cr median turnover); ADR tier; circuit band (5/10/20/none); wick-noise tercile; shakeout-prone flag |
| Footprint (signal day and 5-day) | ACCUMULATION / ABSORPTION / QUIET / CHURN / DISTRIBUTION; delivery-value z, ticket-size z and late-strength terciles; SAS10 (if built); F&O OI class |
| Theme | lifecycle state; SILENT_SURGE; FADE_PRONE / TRENDING; basket ignition (if built); exit pressure |
| Catalyst | none / results (with timing) / bulk-block deal by an institution / insider buy / index event |
| Event risk | results 0–1 sessions ahead vs clear |

Use 2-way cells first. Use a 3-way cell only if it has **≥ 30 trades**. A cell that would allow ACT needs **≥ 100 trades**.

### 2.2 Dynamic: the edge must be shown to hold over time, not just on average
1. **Walk-forward:** an expanding window, with cell selection fitted only on data up to t and evaluated on t+1….
2. **Rolling stability:** report each cell's **rolling 12-month net R** and how it changes. A cell that was great in 2021–23 and negative since is **not** PROVEN (this is exactly how `lp_post_flush` failed).
3. **Regime-conditional decay:** report whether the edge weakens as the regime ages (e.g. STRIKE day 1 vs day 2).
4. **Live forward-test:** from now on, the nightly ledger (`web/tools/snipe_ledger.py`) scores every candidate on **fillable** fills. Any PROVEN cell is re-checked monthly against it. If its live last 12 months turns negative, it is auto-demoted.
5. **Holdout:** the most recent 4 months stay sealed until the final pass. **Note:** the orchestrator and earlier studies have *seen* the 2025-10→now ledger, so that period is not truly unseen. Report this honestly. Use 2026-07→now as the strict holdout, and treat everything earlier as discovery.

### 2.3 Guardrails against fooling ourselves
- **Pre-register** every cell, pass bar and threshold before seeing outcomes. Use `tools/testlab/prereg.py`; it refuses to run if the registration is changed or missing. The current prereg is **stale** (140 cells registered, 144 exist): re-register with `--force-prereg` *before* any outcome run.
- **No tuning after seeing results.** If a threshold looks wrong, report it and leave it alone.
- **Empirical-Bayes shrinkage** of cell means toward the parent cell (`tools/testlab/grid.py`).
- **Benjamini–Hochberg FDR at 10%** across every cell tried. Report how many were tried.
- **Date-clustered bootstrap CI.** Trades on the same day are not independent; the brake once counted 40 "trades" from 2 days.
- **Same sign in both halves and in the holdout.** Net of costs. Plus a left-tail check (CVaR).
- **Survivorship:** use the full bhavcopy archive, including names that were delisted or suspended later. Don't build the universe from today's list.
- **Look-ahead:** every feature must be computable as of the signal date. All production modules (`features.py`, `archetypes.py`, `theme_tells.py`, `jlaw_edges.py`) have no-lookahead tests. Reuse them; don't re-derive.

---

## 3. Entries, exits and costs must be REAL (most important correction)

### 3.1 Fillable entries only
The tool runs after the close, so a "buy at today's close" fill is not allowed. Test these entry variants side by side, as separate pre-registered cells:

| ID | Entry | Fill rule |
|---|---|---|
| E1 | Next-session buy-stop above signal-day high | Filled only if the next high ≥ trigger; price = max(trigger, next open) |
| E2 | Next-session open | Next open |
| E3 | Next-session limit buy at close − k×ADR (k = 0.5, 0.75, 1.0; Bandy) | Filled only if the next low ≤ limit; price = min(limit, next open) |
| E4 | Live-mode 15:00–15:30 entry ≈ the signal day's CLOSE_PRICE (NSE close = last-30-min VWAP) | Valid **only** for a future live intraday mode. Report it separately and label it "requires live mode". |

### 3.2 Exits: test as variants, using `snipe_ledger.resolve_trade` logic (one implementation)
- X1: time stop on day 3 if below +0.5R, otherwise exit at the day-5 close (current production)
- X2: hold 5 days
- X3: rule of thirds (+1R, then stretch ≥ 2 ADR above EMA21, then trail EMA10), with breakeven after T1
- X4: first close above the 5-day SMA, or RSI(2) > 70 (Connors)
- X5: 50% at +1R, then trail the prior-day low (max 10 sessions)
- X6: triple barrier (+1.8 ADR / −1.0 ADR / 5 days; López de Prado), as an extra outcome *label*
- X7: theme-driven: FAST (+1R, time stop on day 3) when the theme is ROLLING_OVER or FADE_PRONE, LET_RUN when TRENDING

Stops: stop first within a bar; a missing low or close never improves the outcome (already fixed in the ledger).

### 3.3 Costs: liquidity-tiered, not flat
The current flat 0.10% buy + 0.15% sell understates smallcap costs. Before any run, add tiers by median turnover, for example: ≥ ₹50 Cr: as now; ₹10–50 Cr: +0.10% per side slippage; < ₹10 Cr: +0.25% per side. These are PROVISIONAL. Charge every tranche exit separately.

---

## 4. Test menu (pre-register all of it; P1 first)

The source list is `design/EDGE_ENGINE_DESIGN_2026-10-26.md` §10, T01–T44, with pass bars at §10's top. Add these:

| ID | Hypothesis | Source |
|---|---|---|
| D1 | LEADER_PULLBACK under E1/E2/E3 × X1–X7, conditioned per §2.1. **Does any cell survive with a fillable entry?** | Fable review; T31 |
| D2 | T31 itself: the footprint filter (delivery z / ticket z / late strength) rescues the post-flush LP edge in 2025–26 | §10 |
| D3 | UR_PULLBACK (Model 3) vs breakout control, same cells | YTD backtest doc |
| D4 | dEP-A / dEP-B / EP day-1 / EP_SPRING by catalyst quality and F&O vs cash. Now possible because results history was backfilled to 2021 | EP playbook doc |
| D5 | IPO base by lifecycle window (clean d15–75 / d95–150 vs anchor-unlock watch vs d160–195) | macro doc |
| D6 | STRETCH_SNAPBACK and RSI(2) washout at support stack ≥ 3, in chop (ER15 < 0.22) | Quant.txt, QUANT_EDGE spec |
| D7 | J Law items: support stack ≥ 3, weekly support, burst-first, sympathy (sparse: report N honestly) | `tools/testlab/study_jlaw.py` (built, prereg stale) |
| D8 | New features as rank/conditioning: rsFp/RS state, DDR20, pullback VDU, SAS10, slope×R², FIP, MAX20/IVOL, 52-week-high proximity | features.py / rs_quality.py / QUANT_EDGE spec |
| D9 | Theme tells: follow-through rate (pooled IC t 2.96, but period-B IC ≈ 0), SILENT_SURGE, basket ignition, exit pressure → member trade R | theme_tells.py |
| D10 | Rank tiers (supply wall, results ahead, distribution, no reclaim, theme rolling) improve the top-5 picks vs the old ER60-first rank | snipes.rank_key |
| D11 | Event-risk rule: holding through results vs exiting before them, for open positions (the APOLLO case) | copilot.py |
| D12 | Portfolio level: the owner's caps (1% risk, 5% heat, 6 positions, 3 entries a day), using `tools/testlab/portfolio_sim.py`. Report drawdown, worst 20-trade window, longest losing streak, and the round-trip rate (reached +0.7R, then −1R). | owner profile |

---

## 5. What already exists (reuse; don't rebuild)

**Data:**
- bhavcopy archive at `C:\Users\satta\Downloads\koreanguy\data\bhavcopy\` (3,910 files, 768 MB, 2010→2026-10-26; the 2022-08-08 gap is fixed);
- compact parquet store at `koreanguy\chartforge\data\daily\` (192 MB);
- feeds in `SatMaps\design\data\feeds\` (results 2021→, deals, announcements, insider, F&O OI).

**Panel loader:** `web/tools/regime.py`. Helpers: `bhav_store.rows()` (it has avg = exact day VWAP, trades, delivery qty, last), `adr.py` (the canonical ADR).

**Production rules, as pure functions with no lookahead:** `snipes.py` (LP), `archetypes.py` (U&R, dEP, EP, spring, snapback, IPO), `features.py`, `footprint.py`, `rs_quality.py`, `theme_tells.py`, `jlaw_edges.py`, `event_guard.py`. **Replay must call these**, so production and research share one implementation. The LP replay already reproduces the live ledger exactly: 539 of 539 (session, symbol) pairs over 2026-09-20→10-16.

**Harness (`tools/testlab/`):**
- `portfolio_sim.py`, `grid.py` (cells, shrinkage, BH, walk-forward, holdout, bootstrap), `prereg.py`, `promote.py` (writes a PROPOSAL only);
- `study_jlaw.py`: a worked example of event replay, a dry-run that counts events per cell, prereg, and a `--final` gate. Event counts 2021–26: LP 16,661 fresh, UR 8,122.
- `stress_basket.json`: the 31 named NSE stress names in 5 behaviour buckets.

**Trade resolution and costs:** `web/tools/snipe_ledger.resolve_trade` (the only implementation).

**Registry:** `design/data/feature_registry.json` + `web/tools/registry.py`.

---

## 6. Pre-flight before running ANYTHING (state is dirty)

Work was **paused mid-wave** at about 23:50 on 2026-10-26. These files may be half-edited:
- `web/tools/features.py`, `footprint.py`, `regime.py`, `theme_tells.py`;
- `web/tools/top_movers_audit.py` (new, may be partial);
- possibly `registry.py`, `snipes.py`, `snipe_ledger.py`, `risk_limits.py`, `refresh_all.py`, `build_monitor.py`. Wave 5 stopped early, likely at the reading stage.

**Steps:**
1. `git status` / `git diff` against commit **`4b86611ee`** (the last checkpoint).
2. Every Python file must compile (`python -m py_compile`).
3. The full suite must pass: `pytest web/tools tools/feeds/test_feeds.py tools/testlab tools/test_dhan_token.py tools/test_fetch_bhavcopy_format.py`. The baseline was about 887 passed.
4. **Finish wave 5 first.** It is a prerequisite, not optional. Brief: `design/agent_briefs/wave5_integrity_task.md`. Without it the studies would score unfillable entries and trust a typed PROVEN label:
   - evidence gate on machine fields;
   - fillable entry in the plan;
   - fillable scoring mode in the ledger;
   - size vetoes;
   - loss-lock fix;
   - one breadth series;
   - pipeline order;
   - clustered N.
5. Re-register: `study_jlaw.py --preregister --force-prereg`, plus a new prereg covering all of §4.

---

## 7. Order of work

1. Pre-flight (§6), including wave 5.
2. Add liquidity-tiered costs and the E1–E3 fill modes to the ledger and the harness (§3). Unit tests only.
3. Write the master pre-registration for §4: cells, pass bars, holdout boundary, number of tests. Commit it **before** any outcome is computed.
4. Run a **dry-run** to count events per cell, then drop or merge cells below N. Re-register if that changes anything; it is still pre-outcome.
5. Time a **one-year pilot** (e.g. 2023) to estimate runtime and RAM.
6. Run the full discovery: walk-forward + grid + shrinkage + FDR. Write all intermediate results to `design/data/phase_d/`.
7. Unseal the holdout (2026-07→now) once, at the end.
8. Write the outputs (§8). Run `promote.py`, which writes a **proposal**. The owner approves before the live registry changes.
9. Hand back: a layman summary plus the edge map.

---

## 8. Outputs

- `design/data/phase_d/edge_map.json`: one row per cell, with N, raw and shrunk mean R, CI (clustered), q-value, both-half signs, holdout R, rolling 12-month R, CVaR, round-trip rate, and status (PROVEN / PROMISING / UNPROVEN / HARMFUL).
- `design/data/phase_d/REPORT.md`, **layman first**, one paragraph per setup. For example: "Leader pullbacks: worked only for F&O names on STRIKE day 1 with a quiet pullback (+0.21R, 412 trades, held in both halves and the last 4 months). Everywhere else no edge. Use only there." Technical tables follow.
- `design/data/phase_d/registry_proposal.json` (from `promote.py`), **not** applied.
- An experiment ledger entry per run (`tools/experiment_ledger.py`), with the total count of tests tried.

**Machine gate for PROVEN** (to be enforced in `registry.can_act` by wave 5): N ≥ 100 in the cell; clustered CI lower bound > 0 net of tiered costs; same sign in both halves and in the holdout; rolling last-12-month ≥ 0; BH q ≤ 0.10; fillable entry (E1, E2 or E3).

---

## 9. Can an LLM do this without using the owner's CPU?

**Short answer: yes, but not by "thinking". The compute has to run on some machine, which can be a remote one the LLM drives.** An LLM can't backtest 1 GB of price data in its head. It writes and runs code, and that code needs a CPU. Options that keep the work off the owner's PC:

| Option | Who runs the code | What's needed | Cost | Fit |
|---|---|---|---|---|
| **A. GitHub Actions workflow** (recommended for the heavy runs) | GitHub's runner (Linux, ~4 cores, 16 GB RAM on standard runners; 6 h per job) | Push the branch (owner approval). Upload the compact data (the 192 MB parquet store, or bhavcopy zipped) as a **release asset or Git LFS**. Add a `workflow_dispatch` job: install deps, download data, run the study, upload `phase_d/` as an artifact. | Private repos get a free monthly minutes allowance (check the GitHub plan); then pay per minute | Good: repeatable, logs kept, the LLM (Claude Code here) writes the workflow and reads the results |
| **B. Claude Code cloud session** | Anthropic-hosted VM, started from this desktop app ("run in the cloud") | The branch pushed to GitHub. The data must be reachable from the VM (same release asset / LFS; or the VM downloads the bhavcopy from NSE archives, which is slow and may be rate-limited) | Uses the owner's Claude plan | Good for the *agent* work; heavy runs are better on A |
| **C. Codex cloud task** | OpenAI-hosted VM | Same: repo plus data access | Codex quota | Same as B |
| **D. Rented VPS / cloud VM** (8 vCPU / 32 GB, by the hour) | A VM the owner rents | Copy the repo and data (never `.env`); run the scripts | About US$0.30–0.60 an hour | Fastest for repeated heavy runs |
| **E. Owner's PC overnight** | Local | Close the agents and dev server first | Free | Fine too: data is small (~1 GB RAM for the panel) |

**Recommendation:** A, GitHub Actions, for the replays and grid, with Claude Code orchestrating: writing the workflow, triggering it, reading the artifacts, verifying. Nothing secret is needed, since the data is public NSE data and **`.env` must never be uploaded**. The owner must approve two outward actions:
1. pushing the branch;
2. uploading the data asset.

**Estimated compute:** the J Law dry-run took minutes. The full grid is estimated at **1–3 hours** if computed vectorised over the panel. Do the 1-year pilot (§7.5) first for a real number.

---

## 10. Hard rules for whoever runs this

- Never change production rules or the live registry from inside Phase D. Write proposals only.
- Never tune after seeing outcomes. Never run outcome code before pre-registration is committed.
- One implementation per metric: import production functions; never re-derive them.
- Never read or upload `.env`. Never push without the owner's explicit OK.
- Sanity-check every count and say plainly when a number looks implausible.
- Use exact evidence markers: Certain / Likely / Assumption / Unverified.
- Report negative results as clearly as positive ones. "No setup survives with a fillable entry" is a valid, valuable outcome.
