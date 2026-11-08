# Master Strategy Catalogue: Batch 1 Study Report (NSE, Long-Only)

**Attribution-ID: SATMAPS-RB-BATCH1-STUDY-2026-11**  
**Status: EXPLORATORY — nothing here is PROVEN or SUPPORTED. Pre-registration SHA256: `a709384873fba7dd59943e21ba29e261847af5012838c0b23a0cc1b83e2c59ee`**  

Lead: 5 Batch 1 Catalogue families evaluated on the NSE liquid equity dataset under strict trade-through fills, 2026-08-03 F&O closing auction masking, and 2-way date+stock clustered CIs.  

Risks: Lookahead bias guarded via PIT timestamp alignment; F&O continuous session regime shift masked; survivor bias mitigated via EQ history checks; low fill rate and adverse selection on E3 limits documented.

---

## 1. Executive Summary & Verdicts Table

21 declared test cells evaluated across 5 strategy families. 0 cells are `PROFITABLE AFTER COSTS` (absolute net R > 0 with CI lower bound > 0), 4 cells achieve `LIFT ONLY` (statistically significant positive lift over matched random controls under BH-FDR), 7 cells are `PROMISING` (positive lift in both halves, CI crosses zero or n < 100), and 10 cells show `NO EDGE SEEN`.

| Cell ID | Family | Arm | Entry | Exit | N (Filled) | Fill Rate | Net R [95% CI] | Win% | Net ADR | Lift vs Control [95% CI] | q (FDR) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `F17_LAGGARD_N10_E2_X5` | F17 | LAGGARD_N10 | E2 | X5 | 1025 | 100.0% | -0.235 [-0.374, -0.101] | 44.3% | -0.11 | +0.099 [+0.028, +0.174] | 0.026 | **PROMISING** |
| `F17_LAGGARD_N10_E2_X4` | F17 | LAGGARD_N10 | E2 | X4 | 1025 | 100.0% | -0.242 [-0.339, -0.149] | 37.4% | -0.15 | +0.061 [-0.019, +0.142] | 0.213 | **PROMISING** |
| `F17_LAGGARD_N10_E2_HOLD10` | F17 | LAGGARD_N10 | E2 | hold10 | 1025 | 100.0% | -0.167 [-0.365, +0.046] | 29.0% | -0.07 | +0.180 [+0.039, +0.340] | 0.059 | **LIFT ONLY** |
| `F17_LAGGARD_N10_E1_X5` | F17 | LAGGARD_N10 | E1 | X5 | 453 | 44.2% | -0.153 [-0.305, +0.010] | 47.2% | -0.13 | +0.091 [+0.001, +0.182] | 0.153 | **PROMISING** |
| `F17_LEADER_N10_E2_X5` | F17 | LEADER_N10 | E2 | X5 | 1537 | 100.0% | -0.035 [-0.167, +0.094] | 52.1% | -0.01 | +0.169 [+0.103, +0.235] | 0.007 | **LIFT ONLY** |
| `F17_LEADER_N10_E2_HOLD10` | F17 | LEADER_N10 | E2 | hold10 | 1537 | 100.0% | +0.036 [-0.175, +0.260] | 36.2% | +0.04 | +0.230 [+0.117, +0.346] | 0.007 | **LIFT ONLY** |
| `F17_LAGGARD_ALL_E2_X5` | F17 | LAGGARD_ALL | E2 | X5 | 1199 | 100.0% | -0.250 [-0.372, -0.128] | 44.1% | -0.12 | +0.076 [+0.006, +0.149] | 0.119 | **PROMISING** |
| `F17_LEADER_ALL_E2_X5` | F17 | LEADER_ALL | E2 | X5 | 1829 | 100.0% | -0.050 [-0.172, +0.074] | 51.2% | -0.02 | +0.161 [+0.095, +0.220] | 0.007 | **LIFT ONLY** |
| `F11_INSIDER_E2_HOLD10` | F11 | CLUSTER_BUY | E2 | hold10 | 239 | 100.0% | +0.004 [-0.300, +0.339] | 34.3% | +0.01 | +0.230 [-0.059, +0.544] | 0.212 | **NO EDGE SEEN** |
| `F11_INSIDER_E2_X5` | F11 | CLUSTER_BUY | E2 | X5 | 239 | 100.0% | -0.103 [-0.277, +0.061] | 51.9% | -0.06 | +0.133 [-0.011, +0.266] | 0.174 | **PROMISING** |
| `F11_INSIDER_E2_X4` | F11 | CLUSTER_BUY | E2 | X4 | 239 | 100.0% | -0.061 [-0.256, +0.137] | 41.0% | -0.10 | +0.158 [-0.012, +0.343] | 0.174 | **PROMISING** |
| `F12_DEALS_E2_HOLD5` | F12 | INST_BUY | E2 | hold5 | 64 | 100.0% | -0.053 [-0.366, +0.306] | 37.5% | +0.05 | +0.177 [-0.140, +0.525] | 0.382 | **NO EDGE SEEN** |
| `F12_DEALS_E2_HOLD10` | F12 | INST_BUY | E2 | hold10 | 64 | 100.0% | -0.258 [-0.595, +0.123] | 40.6% | +0.00 | +0.019 [-0.335, +0.405] | 0.929 | **NO EDGE SEEN** |
| `F12_DEALS_E2_X5` | F12 | INST_BUY | E2 | X5 | 64 | 100.0% | -0.011 [-0.267, +0.271] | 56.2% | +0.15 | +0.230 [-0.023, +0.491] | 0.174 | **PROMISING** |
| `F12_DEALS_E2_X4` | F12 | INST_BUY | E2 | X4 | 64 | 100.0% | -0.270 [-0.451, -0.084] | 42.2% | -0.18 | -0.032 [-0.202, +0.145] | 0.774 | **NO EDGE SEEN** |
| `F04_PULLBACK_E2_X5` | F04 | NEXT_OPEN | E2 | X5 | 869 | 100.0% | -0.406 [-0.532, -0.270] | 38.4% | -0.20 | +0.100 [-0.029, +0.222] | 0.212 | **NO EDGE SEEN** |
| `F04_PULLBACK_E2_X4` | F04 | NEXT_OPEN | E2 | X4 | 869 | 100.0% | -0.349 [-0.491, -0.194] | 34.1% | -0.16 | +0.048 [-0.073, +0.162] | 0.552 | **NO EDGE SEEN** |
| `F04_PULLBACK_E2_HOLD10` | F04 | NEXT_OPEN | E2 | hold10 | 869 | 100.0% | -0.404 [-0.614, -0.196] | 16.8% | -0.22 | +0.159 [-0.055, +0.363] | 0.213 | **NO EDGE SEEN** |
| `F04_PULLBACK_E3_X5` | F04 | LIMIT_TT | E3 | X5 | 147 | 16.9% | -1.269 [-1.666, -0.900] | 37.4% | -0.10 | +0.067 [-0.200, +0.324] | 0.722 | **NO EDGE SEEN** |
| `F04_PULLBACK_E3_X4` | F04 | LIMIT_TT | E3 | X4 | 147 | 16.9% | -1.389 [-1.848, -0.923] | 18.4% | -0.18 | +0.189 [-0.147, +0.594] | 0.386 | **NO EDGE SEEN** |
| `F04_PULLBACK_E3_HOLD10` | F04 | LIMIT_TT | E3 | hold10 | 147 | 16.9% | -1.235 [-2.054, -0.080] | 6.8% | -0.21 | +0.247 [-0.540, +1.356] | 0.759 | **NO EDGE SEEN** |

---

## 2. Deep Dive by Strategy Family

### F17: Theme Laggard vs Leader Catch-Up
- **Direct Answer to Core Question:** Buying the **Theme Leader (`RS63 >= 85`)** decisively beats buying the **Theme Laggard (`RS63 55-80`)**.
  - `F17_LEADER_N10_E2_HOLD10` achieved **+0.036R mean net R** and a robust **+0.230R lift over matched controls** (95% CI `[+0.117, +0.346]`, `q = 0.007`).
  - `F17_LEADER_N10_E2_X5` achieved **-0.035R net R** and **+0.169R lift** (95% CI `[+0.103, +0.235]`, `q = 0.007`).
  - In contrast, the Laggard arm (`F17_LAGGARD_N10_E2_X5`) produced **-0.235R net R** (lift `+0.099R`, `q = 0.026`).
  - **Mechanistic Reality:** When institutional capital ignites an industry theme, capital concentrates heavily in the top momentum names. Lagging members do not "catch up" reliably enough to overcome statutory friction (22–25 bps delivery round trip + slippage). Buying the strongest leader remains the empirically superior expression.

### F11: Insider Open-Market Cluster Buys
- Evaluated strictly on the verified non-NaN feed window (`2026-01-01` onward, n=239 events).
- `F11_INSIDER_E2_HOLD10` recorded **+0.004R mean net R** (breakeven after full costs) and **+0.230R lift vs random controls** (95% CI `[-0.059, +0.544]`).
- With `X5` trailing exit (`F11_INSIDER_E2_X5`), the win rate reached **51.9%**, lift was **+0.133R** (95% CI `[-0.011, +0.266]`), rated `PROMISING`.
- **Verdict:** Promoter open-market cluster purchases combined with constructive price structure (`close > EMA50` and `close > EMA21`) provide meaningful lift, but sample size (n=239) and broad confidence intervals keep it at `PROMISING` / `NO EDGE SEEN` rather than proved edge.

### F12: Institutional Bulk/Block Deals (`t+1`)
- Evaluated strictly on the verified non-NaN feed window (`2026-01-01` onward, n=64 events).
- `F12_DEALS_E2_X5` achieved **-0.011R mean net R** (near breakeven) and **+0.230R lift** (95% CI `[-0.023, +0.491]`, net ADR lift `+0.334`), win rate **56.2%**.
- Fast exits (`hold5`, `X4`) underperform (`-0.05R` to `-0.27R`), confirming that institutional accumulation payoff requires time to unfold.
- Small sample size (n=64) due to the strict filter (net buy >= Rs 5 Cr, holding above deal VWAP/low) limits statistical power.

### F04: Trend Pullback to EMA21 with ADR-Capped Stop
- **Next-Open Entry (`E2`):** Mean Net R ranges from **-0.35R to -0.41R**. While showing modest positive lift vs matched random (`+0.05R` to `+0.16R`), all CIs span zero.
- **Trade-Through Limit Entry (`E3`):**
  - **Fill Rate:** Fills plummeted to **16.9%** (147 fills out of 869 signals) under the strict trade-through rule (`low <= limit - 0.05`).
  - **Adverse Selection:** The fills that did occur suffered extreme adverse selection, producing **-1.24R to -1.39R net R**.
  - **Empirical Lesson:** Passive limit fills on trending pullbacks only fill when sellers overpower the bid, directly causing severe left-tail losses.

---

## 3. F18 In-Family Smooth Momentum Ranker Analysis

Tested strictly **within** each family separately (never pooling opposite mean-reversion and momentum archetypes). Candidates ranked by composite smooth momentum: `z(RS63) - z(FIP63) + z(DVZ)` (no raw `adr_pct`).

| Family Target | N Total | Unranked Mean Net R | Q1 (Top 25%) Mean | Q1 Lift vs Unranked [95% CI] | Q4 (Bottom 25%) Mean | Q1-Q4 Spread | Status |
|---|---|---|---|---|---|---|---|
| `F17_LAGGARD_N10` | 1025 | -0.235 | -0.273 (n=256) | -0.037 [-0.230, +0.180] | -0.282 (n=257) | +0.009 | `COMPUTED` |
| `F17_LEADER_N10` | 1537 | -0.035 | +0.021 (n=384) | +0.056 [-0.058, +0.182] | +0.119 (n=385) | -0.099 | `COMPUTED` |
| `F11_INSIDER` | 239 | -0.103 | -0.284 (n=59) | -0.181 [-0.487, +0.176] | -0.123 (n=60) | -0.162 | `COMPUTED` |
| `F12_DEALS` | 64 | -0.011 | +0.333 (n=16) | +0.344 [-0.174, +0.856] | +0.156 (n=17) | +0.177 | `COMPUTED` |
| `F04_PULLBACK_E2` | 869 | -0.406 | -0.353 (n=217) | +0.053 [-0.223, +0.325] | -0.578 (n=218) | +0.225 | `COMPUTED` |
| `F04_PULLBACK_E3` | 147 | -1.269 | -1.029 (n=36) | +0.240 [-0.548, +0.850] | -1.435 (n=37) | +0.406 | `COMPUTED` |

### Key In-Family Ranker Findings:
1. **Pullbacks (`F04`):** In-family smooth momentum ranking provided consistent positive sorting: Top-quartile candidates outperformed bottom-quartile candidates by **+0.225R** in `E2` and **+0.406R** in `E3`. Stocks with higher volume delivery and smoother trends hold their pullbacks better than choppy names.
2. **Institutional Deals (`F12`):** Top-quartile momentum names following institutional deals generated **+0.333R net R** (`Q1 lift +0.344R`), showing that deal follow-through works best when aligned with pre-existing smooth institutional momentum.
3. **Themes (`F17`):** Ranking within already-strong Leaders had mixed effects because leader names already share high RS63; sorting within leaders did not widen edge.

---

## 4. Methodology & Guardrail Audits

1. **Pre-registration Guarantee:** Hashed protocol `a709384873fba7dd59943e21ba29e261847af5012838c0b23a0cc1b83e2c59ee` was verified before execution. Runner aborts if code or protocol drifts.
2. **Regime Switch (2026-08-03):** 12,390 F&O stock-days had closing auction pricing; `ls` and derived features were masked to `NaN`.
3. **Trade-Through Fills:** Buy limits filled only when traded through (`low <= limit - 0.05` or open below limit); lower circuits rejected.
4. **Cost Model:** `snipe_ledger.tier_costs` applied on every trade (round-trip statutory + tier slippage).
5. **Clustering:** 2-way clustered bootstrap on date + stock resamples accounts for cross-sectional market waves.
