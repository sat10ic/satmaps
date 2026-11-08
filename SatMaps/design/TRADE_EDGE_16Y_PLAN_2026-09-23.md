> **Status (2026-09-26): ACTIVE ANNEX.** Canonical plan: `SATMAPS_MASTER_SPEC_2026-09-26.md` (see its §9 index).

# SatMaps — trade edge from the 16-year data (exits, stops, sizing, leaders)

Author: Claude Opus 5.5 · Date: 2026-09-23 · Attribution-ID: `attr-satmaps-trade-edge-16y-20260923-004`
**Audience: the coding model (DeepSeek).** Read the whole file first. Part 0 of `DESIGN_UPLIFT_V1_2026-09-23.md` (rules R1–R13) applies here too.
**Builds on:** `SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22.md` (the "review"). Its Gates A–C are **prerequisites**. This file adds the trade-simulation layer the review asked to keep separate from the signal study (review §3.1).

---

## 0. Goal and honesty contract

**Owner's goal:** lose less on losers than is made on winners, and grow a small account (₹1.5L) fast, in a choppy Indian market.

**Mechanism:** expectancy per trade = `win% × avgWinR − loss% × avgLossR`. For example, 40% × 2.5R − 60% × 1.0R = +0.40R. Cut the average loss to 0.8R with breakeven stops and time stops, and it becomes 1.00 − 0.48 = **+0.52R**, with no better stock-picking. This file finds, from 16 years of NSE data, the **stop, exit and sizing rules** that do this per setup family and per regime. It then feeds the validated rules into the tool.

**Honesty contract (binding):**
1. **Rules are declared before any result is seen** (§4.1). No rule is added after looking.
2. **Only the validation period decides** (§6). Discovery results alone never change the tool.
3. **"No edge" is a valid answer.** If no family has positive expectancy in CHOP, the tool says so and shows fewer trades. That is the result, not a failure.
4. **Word discipline** (review §6): say `hit rate` or `expectancy`, never "worked" or "wins" for an in-sample number.
5. **No investment advice.** This tests the owner's own rules; the owner decides the risk profile.

---

## 1. Inputs (verified 2026-09-23)

| File | Rows | Columns used |
|---|---|---|
| `history/panel_16y.parquet` | 6,920,537 symbol-sessions, 2010-06-10 → 2026-09-21 | `date, sym, series, o, h, l, c, prev_close, volume, turnover_inr, deliv_pct, ema10, ema20, ema50, sma50, sma150, sma200, atr20, adr20_pct, dist_hi52w_pct, rvol20, adtv20_inr, rs63_pctile, stage_w, listed_sessions` |
| `history/signals_16y.parquet` | 4,259,722 signals | `date, sym, family, pivot, stop, stop_pct, stop_adr, stop_band, dist_to_pivot_pct, adr20_pct, rs63_pctile, wStage, base_hi, base_lo, base_start, listed_sessions, setup_age` |
| `history/regime_16y.parquet` | 3,952 sessions | `session, regime, substate` (**use the `_fc` full-coverage columns for history**. Review §4.7: the primary columns are null before 2026-03-09. State which one you used in the log) |
| `history/breadth_16y.parquet` | 3,952 sessions | calendar source for the session list |

**Do not use** the stored `fwd*`, `mfe*`, `mae*` or `r*` columns. They step forward by symbol appearances, not market sessions (review §4.3: KAUSHALYA "+9,933% in 1 day"). The simulator walks the real OHLC path itself.

**Split (reuse the frozen protocol, `PROTOCOL_V2_LORENTZIAN_20260920_glm.md` §6):**
- DISCOVERY = 2010-01-01 → 2019-12-31
- VALIDATION = 2020-01-01 → the pinned cutoff from review Gate A

A trade belongs to the period of its **signal date**.

---

## 2. Prerequisites (from the review, must pass first)

| Gate | Needed for this file because |
|---|---|
| **A1** 2025-05-06 → 2025-06-19 hole backfilled or excluded | the simulator walks sessions; a hole fakes 46-day bars |
| **A3** market-calendar join | a missing target session must read "unavailable/suspended", never the next appearance |
| **A4** corporate-action / identity handling (or exclude flagged windows) | a split inside a trade window fakes a stop-out or a +500% winner |
| **C1** episode deduplication | the same base re-signalling daily would count one trade 10 times |
| rights entitlements (`-RE`) excluded | not tradable equity |

If A4 cannot be finished, run with **flagged windows excluded** and report the excluded count per family. Never silently include them.

---

## 3. Executable cohort

A signal enters the simulator only if, **as of the signal date**:
- `series == 'EQ'` (BE/BZ are T2T/illiquid; report their count separately)
- `adtv20_inr ≥ 5e7` (₹5 Cr/day; the same line as the Leaders tag)
- `c ≥ 10`
- `pivot > stop > 0` and `stop_pct ≤ 25`

Report the counts before and after each filter, per family.

---

## 4. The trade simulator (one module: `tools/trade_sim.py`)

### 4.1 Pre-declared policies (freeze BEFORE the first run)
`design/data/trade_sim_policies_v1.json` is an **unfrozen draft**. It holds P1–P6 crossed with the three entry styles E1–E3 (18 combinations). The owner sees that file at Gate T0 before any run. Nothing has been run. Adding a policy after the freeze requires a v2 file, and v2 results are reported as exploratory.

| ID | Name | Rules after the fill |
|---|---|---|
| P1 | fixed | initial stop; exit at the close of session 10 |
| P2 | BE + 10EMA trail | initial stop; once a **close** ≥ entry + 1R, the stop moves to entry from the next session; exit at the next open after a close < `ema10`; max hold 63 sessions |
| P3 | P2 + partial | P2, plus sell ⅓ with a limit at entry + 2R (intrabar, first touch) |
| P4 | time stop | if no close ≥ entry + 0.5R by the close of session 3, exit at that close; otherwise follow P2 |
| P5 | P3 + P4 | both |
| P6 | higher-lows trail | initial stop; once a close ≥ entry + 1R, the stop = the lowest low of the last 3 sessions, raised only (never lowered); max hold 63 |

### 4.2 Entry (each exit policy runs with each of these)
E1 is the original buy-stop. E2 and E3 were added before the file was frozen, because one scored day (2026-09-22 plans vs 2026-09-23) showed the intraday trigger fill had no edge.

| ID | Rule |
|---|---|
| E1 | Signal on session t (EOD). Place a **buy-stop at `pivot`** for sessions t+1 … t+5. Cancel if not triggered. **Gap rule:** if `o ≥ pivot`, fill at `o` when `o ≤ pivot × (1 + 0.5 × adr20_pct/100)`; otherwise **skip, reason `gapped past`**. **Intraday trigger:** if `o < pivot ≤ h`, fill at `pivot × 1.001`. |
| E2 | No morning order. Enter at the **close** of the trigger day only if `close ≥ pivot` and `close ≥ low + 0.7 × (high − low)`. Stop and R are measured from that close. Otherwise no trade that day. |
| E3 | After a close above the pivot, place a limit buy **at the pivot** for the next 3 sessions. Fill if `low ≤ pivot`. Cancel if it does not. |

Shared by all three: `R = fill − stop` (₹ per share). Skip if `R ≤ 0`. **Locked bars:** if `h == l` on the fill session (circuit), there is no fill that day.

### 4.3 Exit mechanics (conservative, same for every policy)
- **Stop check first, every bar, including the fill bar:** if `l ≤ stop`, exit at `min(o, stop)` (a gap down fills at the open). If both the stop and the P3 target fall inside the same bar, **the stop wins**.
- **Locked bar (`h == l`) at the stop:** you cannot exit; exit at the next session's open. Flag `locked_exit`.
- **Missing session** (from the A3 calendar): exit at the next available open. Flag `suspended_exit`. Report these trades separately **and** inside the totals.
- **Costs:** `cost_R = 0.0035 × fill / R`, subtracted once per round trip (the `levels.js` `COST_ROUND_TRIP`).
- **Realised R** = `(exit_value − fill × shares_fraction_weighted) / R − cost_R`. Partial exits are weighted by the fraction sold.

### 4.4 Per-trade record (write to `history/trades_16y.parquet`)
`signal_date, sym, family, regime_at_signal, substate, policy, fill_date, fill, stop, R_rupees, exit_date, exit_reason (stop|be|trail|time|partial+trail|max_hold|locked|suspended), realized_R, mfe_R, mae_R, mae_adr, days_held, days_to_mfe, leader (§7), period (discovery|validation), flags[]`
where `mfe_R = (max h from fill to exit − fill)/R` and `mae_R = (fill − min l from fill to exit)/R`, both ≥ 0, and `mae_adr = mae_R × R / fill × 100 / adr20_pct`.

### 4.5 Hand-checked fixtures (`tools/test_trade_sim.py`, synthetic bars)

| # | Bars | Expected |
|---|---|---|
| F1 BE scratch (P2) | pivot 100, stop 95, adr 3. D1 o 99 h 101 l 98.5 c 100.5 → fill 100.10. D2 h 106 l 100 c 105.8 (≥ 100.10 + 5.10 = 105.20, BE arms). D3 o 105 h 106 l 99.9 | fill 100.10 · R 5.10 · exit 100.10 (stop = entry) · cost_R 0.0035×100.10/5.10 = **0.0687** · realized_R **−0.0687** · exit_reason `be` |
| F2 gapped past | pivot 100, adr 3, D1 o 102 | 102 > 100 × 1.015 = 101.5 → **skipped, `gapped past`** |
| F3 gap-down stop | fill 100.10, stop 95; a later bar o 93 l 92 | exit **93** (open, not 95) · realized_R = (93 − 100.10)/5.10 − 0.0687 = **−1.4608** |
| F4 same-bar stop and target (P3) | fill 100.10, R 5.10, target 110.30; a bar with h 111 and l 94 | **stop first**: exit 95 · realized_R −1.0000 − 0.0687 = **−1.0687** |
| F5 time stop (P4) | fill 100.10, R 5.10; closes on sessions 1–3 all < 102.65 (entry + 0.5R); session-3 close 101.0 | exit 101.0 at session 3 · realized_R = 0.90/5.10 − 0.0687 = **0.1078** |

---

## 5. The five studies

### Study 1 — where do winners NOT go? (stop placement)
Per family × regime, on the **P1** trades with `realized_R > 0`: report the p50 / p80 / p85 / p90 of `mae_adr`.
**Output:** `maeStopAdr = p85 + 0.10`. This is the stop distance, in ADR units, that 85% of winners never touched.
**Why it matters:** if `maeStopAdr` is tighter than the structural stop, the same ₹ risk buys more shares, so each winner earns more R.

### Study 2 — how far do losers run before failing? (breakeven value)
Per family × regime, on the **P1** trades with `realized_R ≤ 0`: the share of losers with `mfe_R ≥ 1.0` (and ≥ 0.5), plus the median `days_to_mfe`.
**Read:** a high share → P2/P4 turn many losers into scratches; a low share → breakeven moves just cut winners short.

### Study 3 — which exit policy, per family × regime
For each family × regime × policy, report:
`n_trades, n_episodes, n_symbols, hit_rate (realized_R > 0), avgWinR, avgLossR, expectancy (mean R), median R, profit_factor, max_consec_losses, pct_scratch (|R| < 0.1), avg_days_held, giveback (median mfe_R − realized_R), gapped_past_count`, plus a **90% block-bootstrap CI of expectancy** (blocks = calendar months, 2,000 resamples, seed 20260923).

### Study 4 — account growth and drawdown (portfolio simulation)
Using the **validation-period** trades of each family's chosen policy (§6), replay the account day by day from ₹1,50,000:
- Candidates each day are ranked by grade, then R:R. Take up to `maxPositions`. Skip a candidate when capital or open-risk limits bind.
- Size with `computeLevels` rules ported 1:1 to Python (one shared test vector file keeps JS and Python identical; R5): risk % by grade, first-entry cap, combined cap, liquidity cap `liqCapPct × adtv20_inr`, cost.
- Profiles compared: **flat 2% / 25% cap** vs **graded 3·2·1% / 35% first-entry, 50% combined, max 4 positions, open-risk cap 12%**, both with and without the drawdown brake (−10% → step down a grade, −15% → standard).
- Two modes: (a) **chronological replay** (the real sequence); (b) **1,000 bootstrap paths** resampling calendar-month blocks.
- Report per profile: CAGR (median, p10), max drawdown (median, p90), longest losing streak, % positive months, longest time underwater.
**Decision rule for the owner:** the fastest-growing profile whose **p90 max drawdown ≤ the owner's limit**. `Assumption:` 25% by default; the owner sets it.

### Study 5 — does the "Leaders" condition add edge?
`leader` at the signal date (panel fields; the 52-week low comes from a rolling 252-session min of `l`):
```
c > sma50  &&  sma50 > sma150 > sma200
&& (c / low252 − 1) × 100 ≥ 70
&& dist_hi52w_pct ≥ −5          // confirm the sign convention in the builder and quote it
&& adtv20_inr ≥ 5e7
```
Compare expectancy, leader vs non-leader, per family × regime × period with the Study 3 metrics. The leader tag earns influence on grade (§8) **only if** the leader expectancy exceeds the non-leader expectancy in **both** periods with the validation CI of the difference above 0.

---

## 6. Verdicts (same vocabulary as the frozen protocol)

Per family × regime:
1. In DISCOVERY, pick the policy with the highest expectancy among those with `n_episodes ≥ 250`.
2. **APPROVED** if its VALIDATION expectancy CI lower bound > 0 with `n_episodes ≥ 250`.
3. **REJECTED** if the validation CI upper bound < 0.
4. Otherwise **INSUFFICIENT**.

Write `design/data/edge_v1.json`:
```json
{ "<family>": { "<regime>": {
    "verdict": "APPROVED|INSUFFICIENT|REJECTED",
    "policy": "P2", "expectancyR": 0.34, "ciLo": 0.08, "ciHi": 0.61, "nEpisodes": 812,
    "hitRate": 41.2, "avgWinR": 2.1, "avgLossR": 0.78, "maeStopAdr": 1.15,
    "loserMfeGe1R": 0.37, "leaderLift": 0.12, "leaderLiftCiLo": 0.03 } } }
```
Every number is from VALIDATION except `policy` (chosen in discovery). `null` plus a reason, never NaN (review §5.2).

---

## 7. Leaders tag (display now, influence only after Study 5)

```
isLeader(row) = above50 === true
             && maAlign === "50>150>200"
             && dist52Lo >= 70
             && dist52Hi >= -5
             && adtvCr >= 5
Null in any input → not a leader, with the reason in the tooltip ("no 52-week data").
UI: "LEADER" tag on the row (counts toward the 2-badge limit, priority after NEW);
    Setups-screen toggle "leaders only"; heatmap lens; Flow lens.
Sort: within a grade, leaders first.
Fixtures (payload 2026-09-22): ENGINERSIN (dist52Hi −0.79, dist52Lo 84.99, maAlign "50>150>200",
      adtvCr 74.03) → true; SYRMA (−3.44, 174.52, "50>150>200", 130.67) → true.
Do NOT change grade or size from this tag until Study 5 is APPROVED.
```
**Where it came from:** the owner's TradingView "Momentum Swing Trading Scanner" (price > EMA21 > EMA50, 52-week high, ≥ 70% above the 52-week low). Three of its rules were deliberately **not** copied:
- market cap > ₹2,000 Cr: it cuts the small caps where the practitioner edge lives, and 1,713 of 2,573 payload rows have no market cap;
- volume > 500K shares: a share count, not a value; replaced by `adtvCr`;
- "new 52-week high today": that is chasing; replaced by within 5% of the high, with the trigger handling the entry.

Measured tonight: 11 names meet a strict version (within 1% of the high), and **all 11 already carry a SatMaps setup**.

---

## 8. Tool hooks (only for APPROVED cells; everything else keeps today's behaviour)

The builder reads `edge_v1.json` and emits `DATA.edge` (same shape). Then:

| Surface | Change |
|---|---|
| **Management line** (card and drawer) | from the family × tonight's-regime policy, in words. E.g. P5 → `Sell ⅓ at +2R (₹X). Stop to breakeven after a close above +1R (₹Y). Exit if not +0.5R by day 3. Trail: exit on a close under the 10 EMA.` Not APPROVED → today's line plus `(rule not validated for this setup in CHOP)` |
| **Stop** (`computeLevels`) | when APPROVED and `maeStopAdr` is tighter than the structural stop: `stop = max(structuralStop, entry × (1 − maeStopAdr × adr20/100))`, flag `mae-stop`, with the tooltip `85% of past winners of this type never dipped below ₹X`. Otherwise the structural stop, unchanged |
| **Grade A** | replaces the `rr ≥ 2` rule: `DATA.edge[family][regime].verdict === 'APPROVED' && expectancyR ≥ 0.30` plus the existing stopBand/entry/hazard conditions. If Study 5 is APPROVED, a leader also gets A at `expectancyR ≥ 0.20`. No `DATA.edge` → today's `rr ≥ 2` rule, labelled `grade by R:R (no history yet)` |
| **CHOP / BEAR filter** | families with `verdict !== 'APPROVED'` in tonight's regime move from READY to NOT TRADEABLE with the reason `no proven edge in CHOP (expectancy −0.05R, n=610)`. They are never hidden without the reason |
| **Edge chip** (uplift A11) | now shows `+0.34R per trade · hit 41% · n=812 (2020–26)` from `DATA.edge`, replacing the old 3-day hit rate. Hover: policy, CI, discovery-vs-validation note |
| **Track record** (uplift G) | the **equity curve** becomes possible: plot the Study 4 chronological replay per profile, labelled `simulated, validation period, costs included` |
| **Settings & Gates** | the profile picker shows the Study 4 table (CAGR p10/median, max DD median/p90) beside each profile, so the owner picks with the numbers in view |

---

## 9. Aggressive profile (shared in chat 2026-09-23; Study 4 decides whether to switch it on)

```js
const RISK_PROFILES = {
  standard:   { riskByGrade:{A:2, B:2, C:2}, maxExpPct:25, maxCombinedExpPct:25,
                maxTotalExpPct:100, maxPositions:6, maxOpenRisk:8,  liqCapPct:1,
                entryShift:0,   stopShift:0 },
  aggressive: { riskByGrade:{A:3, B:2, C:1}, maxExpPct:35, maxCombinedExpPct:50,
                maxTotalExpPct:100, maxPositions:4, maxOpenRisk:12, liqCapPct:2,
                entryShift:0.5, stopShift:1 },
};
```
- **Grades (interim, until §8 replaces the A rule):** A = stopBand normal, `rr ≥ 2`, entryState at/extended, no t2t/locked/event-risk/refuse flags, liquidity cap not binding, regime ≠ BEAR. B = not A, stopBand normal/wide, `rr` null or ≥ 1.5, not `wait` (no target → at most B). C = the rest, unless refused.
- **Drawdown brake:** `STATE.peakCapital` and `STATE.currentCapital`. At −10% from peak, grades step down one level; at −15%, the standard profile until capital recovers to 95% of peak. A header chip shows the brake.
- **Add-on:** `addTrigger = entry + R`, `addStop = entry`, `addShares = min(floor(capital × risk%/100 × 0.5 / R), floor((capital × maxCombinedExpPct/100 − shares × entry)/addTrigger), liquidity cap)`. Max 1 add.

**Fixtures** (capital 150000, regime BULL unless stated):

| Case | Expected |
|---|---|
| REFEX aggressive A (pivot 297.00, stop 278.65, px 293.20, adr 3.11, target 340, ADTV ₹6.2Cr) | rr 2.34 · A · 3% · risk allows 245 · first-entry cap 52,500/297 → **176** · binding exposure · committed ₹52,272 · risk ₹3,229.60 |
| same, BEAR | B · 2% · **163** |
| REFEX standard | **126** · exposure (unchanged) |
| Grade B (pivot 100, stop 94, target 109, adr 3, px 99) | rr 1.50 · B · **500** |
| Grade C (pivot 100, stop 92, target 110) | rr 1.25 · C · **187** |
| No target | at most B · gradeWhy `no target` · 163 |
| Brake (peak 150000, current 132000) | A but 2% · **163** · chip shown |
| Add-on (176 held) | addTrigger 315.35 · addStop 297.00 · half-budget allows 122 · room (75,000 − 52,272)/315.35 → **72** · binding exposure · risk on the add ₹1,321.20 |
| Add-on, standard (126 held) | room (37,500 − 37,422)/315.35 → **0**, so no add-on line |

---

## 10. Order and gates

1. Review Gates A and C (data repair, calendar, identity, dedup), **pass first**
2. `trade_sim_policies_v1.json` committed + SHA logged → **Gate T0** (owner sees the 6 rules before any run)
3. `trade_sim.py` + fixtures F1–F5 pass → **Gate T1**
4. Studies 1–3 on DISCOVERY only → pick policies → **freeze** `edge_choice_v1.json` (SHA logged)
5. Studies 1–3 on VALIDATION → `edge_v1.json` verdicts → **Gate T2 ⛔ owner** (report below)
6. Study 5 (leaders) → verdict appended
7. Study 4 (portfolio) → **Gate T3 ⛔ owner picks the profile and the drawdown limit**
8. Tool hooks (§8) + the leaders tag (§7) + the aggressive profile (§9) → rebuild last → Checkpoint E (below)

**Owner report for T2 and T3** (`design/REPORT_TRADE_EDGE_16Y_<date>.md`): one table per regime, rows = families, columns = verdict · policy · expectancy [CI] · hit rate · avgWin/avgLoss R · maeStopAdr · n. Then a plain-words paragraph: *"In CHOP, only X and Y made money after costs; everything else should be skipped."* Then the Study 4 profile table.

### ✅ Checkpoint E — edge in the tool
| Check | Threshold |
|---|---|
| `test_trade_sim.py` F1–F5 | exact to 1e-4 |
| JS `computeLevels` vs Python port on the shared test vectors | identical |
| every `DATA.edge` value = `edge_v1.json` | exact |
| READY rows in a non-APPROVED family × regime | 0 |
| every management line matches its cell's policy | 100% |
| `mae-stop` rows: stop = the formula in §8 | exact to ₹0.01 |
| policy file SHA logged before the first sim run (timestamp order) | yes |

## Risks
- **Data first.** Until review Gates A and C pass, every number here can be wrong by a lot; the review found 10,894 rows with >5pp corporate-action gaps.
- **Overfitting.** 6 policies × ~10 families × 3 regimes is 180 cells, so some will look good by chance. Only validation-period CIs count, and REJECTED/INSUFFICIENT must show on screen.
- **EOD simulation is optimistic in places.** The same-bar and gap rules are conservative, but real fills, circuits and slippage in thin names can be worse; the ₹5 Cr cohort limits this.
- **The regime label at the signal uses the `_fc` columns**, whose history is reconstructed (review §4.7). A regime-specific verdict inherits that approximation.
- **"Growth despite the market" may be refuted.** If nothing is APPROVED in CHOP, the tool's correct output is few or no trades. That protects the capital that later compounds.
- `Assumption:` a 25% max-drawdown default for the Study 4 decision rule, and the P1–P6 parameter values (1R breakeven, 10 EMA, ⅓ at 2R, day-3 time stop). They are standard practitioner defaults, not tuned. The owner may change them **before** T0, never after.
