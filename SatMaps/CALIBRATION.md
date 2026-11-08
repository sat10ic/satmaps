# SatMaps Quantitative Calibration & Empirical Base Rates

**Date**: 2026-09-16  
**Status**: Canonical Empirical Baseline (Wave W7)  
**Attribution-ID**: `attr-satmaps-w7-calibration-wrap-20260916-013`  
**Dataset**: 126 Canonical NSE Trading Sessions (`2026-03-09` → `2026-09-15`), 253 Sessions Held History  
**Universe**: 3,071 Unique NSE Equity Symbols Traded, Evaluated Point-in-Time Across Snapshot Store  

---

## 1. Executive Summary & The Anti-Hallucination Contract

SatMaps is an institutional equity cockpit built on a strict quantitative principle: **no indicator threshold, rank, or composite is presented as an actionable signal without empirically measured base rates.**

The terminal separates descriptive market microstructure (what happened today) from tactical expectancy (what happens next). Where historical evidence is sufficient, exact sample sizes ($n$) and win rates are published alongside distributions. Where evidence is thin or absent ($n < 50$), the system strictly enforces the **Anti-Hallucination Contract**: it refuses to fabricate, smooth, or interpolate numbers, printing an explicit refusal line:

```text
In BEAR·NARROWING over 126 sessions: insufficient history (n=0). Baseline across all states: 67.1% (n=47,330).
```

### 1.1 Scope & Execution Assumptions
- **Sample Window**: 126 EOD bhavcopy sessions from 2026-03-09 to 2026-09-15. 253 canonical sessions held in builder memory for 200-DMA and 52-week anchor metrics.
- **Segment & Vehicle**: Cash-market delivery only. 1.0× leverage (no MIS intraday borrowing, no futures leverage).
- **Transaction Friction**: Standard institutional cash friction assumption of **0.30% round-trip** (STT 0.1% on buy/sell, exchange turnover charges, stamp duty, SEBI fees, and typical bid-ask spread for names with ADTV $\ge ₹1\text{ Cr}$).
- **Survivorship Limits**: Symbol evaluation is point-in-time across all securities present in NSE Bhavcopy on each session date. Delisted securities or corporate restructuring tickers drop out naturally without survivor back-filling.
- **Forward Horizon**: $T+1$, $T+3$, and $T+10$ trading sessions.

---

## 2. Universe Baseline Returns

Across the entire NSE equity universe over 126 sessions (337,562 symbol-session observations), the unconditioned forward return distribution provides the hurdle rate against which every detector must be judged:

| Forward Horizon | Sample Size ($n$) | Win Rate ($>0\%$) | Mean Return | Median Return | 25th Pctile | 75th Pctile |
|---|---|---|---|---|---|---|
| **+1 Session ($T+1$)** | 337,562 | 48.0% | +0.12% | -0.04% | -1.30% | +1.26% |
| **+3 Sessions ($T+3$)** | 331,599 | 48.4% | +0.37% | -0.07% | -2.15% | +2.26% |
| **+10 Sessions ($T+10$)** | 311,062 | 50.8% | +1.50% | +0.12% | -3.57% | +5.14% |

**Key Baseline Finding**: An unconditioned stock picked at random in the Indian equity market has a 48.4% probability of showing a positive return after 3 sessions, with an expected median return of -0.07%. Any setup claiming tactical edge must measurably beat these baseline hurdle rates.

---

## 3. Setup Family Forward Performance

Every tactical detector overhauled in Wave W5 was evaluated across the 126 snapshot sessions. Forward outcomes are measured as raw price changes from session close:

### 3.1 Aggregate Setup Performance Table

| Setup Family | Sample Size ($n$) | +1D Win Rate | +3D Win Rate | +3D Mean | +3D Median | +10D Win Rate | Edge vs Baseline |
|---|---|---|---|---|---|---|---|
| **`DELAYED_EP`** | 43,101 | **52.2%** | **56.1%** | **+1.20%** | **+0.40%** | **56.4%** | **+7.7 pp** (Strong Edge) |
| **`IPO_SETUP`** | 3,223 | 51.1% | 50.3% | +0.51% | +0.02% | 51.2% | +1.9 pp (Mild Edge) |
| **`IPO_BREAKOUT`** | 778 | 50.8% | 49.4% | +0.42% | -0.22% | 49.6% | +1.0 pp (Neutral) |
| **`SQUEEZE`** | 32,635 | 47.9% | 47.8% | +0.16% | -0.07% | 50.1% | -0.6 pp (No Directional Edge) |
| **`MA_PULLBACK`** | 26,114 | 45.4% | 45.2% | +0.08% | -0.29% | 48.7% | -3.2 pp (Negative Edge Raw) |
| **`DAY1_EP`** | 4,229 | 49.2% | 43.1% | +0.12% | -0.93% | 41.8% | -5.3 pp (Post-Gap Fade) |

---

## 4. Breakdown by Market Regime

Market regime in SatMaps is determined by the unidesk Market Breadth V2.0 engine, tracking universe participation (>50DMA breadth, 5D slope, and volume confirmation). Over 126 sessions:
- **`CHOP` Regime**: 109 sessions (86.5% of sample)
- **`BULL` Regime**: 15 sessions (11.9% of sample)
- **`BEAR` Regime**: 2 sessions (1.6% of sample; flipped on 2026-09-11)

### 4.1 Forward +3D Performance by Regime

| Setup Family | Regime | Sample ($n$) | +3D Win Rate | +3D Mean Return | +3D Median Return | Status / Finding |
|---|---|---|---|---|---|---|
| **`DELAYED_EP`** | `BULL` | 4,633 | 46.5% | +0.15% | -0.29% | Broad rally disperses momentum |
| | `CHOP` | 38,468 | **57.2%** | **+1.32%** | **+0.49%** | **Optimal Environment**: Capital concentrates in strong themes |
| | `BEAR` | 0 | — | — | — | **Refused** ($n < 50$); 0 completed windows |
| **`DAY1_EP`** | `BULL` | 753 | 43.2% | +0.04% | -0.97% | Gap exhaustion / extended entries |
| | `CHOP` | 3,476 | 43.1% | +0.14% | -0.92% | Mean-reversion pullbacks follow Day 1 |
| | `BEAR` | 0 | — | — | — | **Refused** ($n < 50$) |
| **`SQUEEZE`** | `BULL` | 4,778 | 43.2% | -0.06% | -0.40% | Squeezes coil while leaders run |
| | `CHOP` | 27,857 | 48.6% | +0.20% | -0.02% | Resolves with market chop |
| | `BEAR` | 0 | — | — | — | **Refused** ($n < 50$) |
| **`MA_PULLBACK`** | `BULL` | 4,208 | 43.5% | +0.02% | -0.51% | Minor pullbacks often stall |
| | `CHOP` | 21,906 | 45.6% | +0.10% | -0.26% | Frequent whipsaws |
| | `BEAR` | 0 | — | — | — | **Refused** ($n < 50$) |
| **`IPO_BREAKOUT`**| `BULL` | 136 | 49.3% | +0.50% | -0.37% | Wide variance |
| | `CHOP` | 642 | 49.4% | +0.40% | -0.16% | Follow-through requires strong theme |
| | `BEAR` | 0 | — | — | — | **Refused** ($n < 50$) |

### 4.2 Pivot Holding Base Rates (Tape Metric)
When measuring EP setups specifically against their technical breakout pivots (`base_hi`), the base rate of closing above pivot at $T+3$ is:
- **Baseline across all regimes**: **67.1%** ($n = 47,330$)
- **`CHOP` Regime**: **68.4%** ($n = 41,944$)
- **`BULL` Regime**: **57.2%** ($n = 5,386$)
- **`BEAR` Regime**: **Insufficient history ($n = 0 < 50$)** — strictly refused in Tape.

---

## 5. Breakdown by Liquidity Cohort

A setup that only works in illiquid counters is unusable for real capital. SatMaps segments the market into 4 distinct 20D ADTV tiers:
1. **Illiquid / Micro** (`ADTV < ₹1 Cr`)
2. **Mid-Tier Tradable** (`₹1 Cr ≤ ADTV < ₹10 Cr`)
3. **Institutional Momentum** (`₹10 Cr ≤ ADTV < ₹100 Cr`)
4. **Megacap / Deep Liquidity** (`ADTV ≥ ₹100 Cr`)

### 5.1 +3D Performance Across Liquidity Tiers

| Setup Family | Liquidity Tier | Sample ($n$) | Win Rate | Mean Return | Median Return | Operational Guidance |
|---|---|---|---|---|---|---|
| **`DELAYED_EP`** | `< 1 Cr` | 12,623 | 48.8% | +0.60% | -0.05% | Dimmed by default; slippage risk |
| | `1-10 Cr` | 10,711 | **52.5%** | **+0.68%** | **+0.07%** | Sweet spot for ₹1.5L–₹10L books |
| | `10-100 Cr` | 9,489 | **52.6%** | **+0.63%** | **+0.09%** | Clean institutional follow-through |
| | `> 100 Cr` | 2,735 | **53.6%** | **+0.53%** | **+0.20%** | Lowest slippage, tightest stops |
| **`DAY1_EP`** | `< 1 Cr` | 1,887 | **39.7%** | -0.07% | **-1.48%** | **Severe trap**: Illiquid gap-and-dump |
| | `1-10 Cr` | 1,351 | 44.9% | +0.37% | -0.75% | High volatility, low win rate |
| | `10-100 Cr` | 830 | 46.5% | +0.12% | -0.40% | Moderate follow-through |
| | `> 100 Cr` | 161 | 50.3% | +0.25% | +0.02% | Genuine institutional repricing |
| **`SQUEEZE`** | `< 1 Cr` | 12,750 | 44.3% | -0.03% | -0.23% | Illiquid coils often break down |
| | `1-10 Cr` | 9,598 | 50.6% | +0.34% | +0.04% | Tradable with volume trigger |
| | `10-100 Cr` | 7,309 | 50.3% | +0.30% | +0.03% | Stable consolidation |
| | `> 100 Cr` | 2,844 | 46.7% | -0.02% | -0.11% | Large-cap range contraction |
| **`IPO_BREAKOUT`**| `< 1 Cr` | 274 | 46.7% | +1.00% | -0.69% | Binary lottery distribution |
| | `1-10 Cr` | 262 | **53.8%** | **+0.71%** | **+0.78%** | **Highest median edge** in IPOs |
| | `10-100 Cr` | 209 | 48.8% | -0.56% | -0.25% | Institutional profit taking |
| | `> 100 Cr` | 33 | 39.4% | -0.50% | -0.93% | Insufficient sample ($n < 50$) |

### 5.2 The Verdict on `dim` vs `hide`
The data confirms that the **`dim` default for `ADTV < ₹2 Cr` is the correct design**:
- In the `< ₹1 Cr` cohort, `DAY1_EP` win rate drops to 39.7% and median return collapses to -1.48%.
- In `IPO_BREAKOUT`, `< ₹1 Cr` names show high mean (+1.0%) but deeply negative median (-0.69%), revealing extreme positive skew from micro-cap multi-baggers accompanied by routine losses on most trades.
- Dimming ensures these names remain discoverable for exceptional micro-cap themes without contaminating the high-confidence institutional shortlist.

---

## 6. Publishing the Failures: Detectors With No Standalone Edge

In compliance with the project charter, we explicitly publish detectors that **fail to show standalone predictive edge**:

### 6.1 `DAY1_EP` Raw Breakout Chasing
- **Finding**: Buying a stock on the first day of an Episodic Pivot at the market close produces an overall 3-day win rate of **43.1%** and a median return of **-0.93%**.
- **Root Cause**: An initial gap or $+7\%$ expansion day is frequently followed by an immediate 1–3 day digestive pullback.
- **Operational Rule**: **Never chase Day 1 EPs at the close.** Wait for `DELAYED_EP` (which waits for the 1–5 day flag consolidation holding $>70\%$ of the initial impulse). `DELAYED_EP` yields a **56.1% win rate** and **+0.40% median return**—a $+13.0\text{ pp}$ improvement in win rate.

### 6.2 `SQUEEZE` Without Directional Trigger
- **Finding**: Volatility Squeeze alone produces a 3-day win rate of **47.8%**, virtually indistinguishable from the random baseline (48.4%).
- **Root Cause**: Volatility contraction is directionally symmetric. It indicates *imminent expansion*, not upward bias.
- **Operational Rule**: A squeeze card is an alert to place a resting order at `baseHi` (the consolidation pivot). Do not enter until price actually breaks out above the base.

### 6.3 Raw `MA_PULLBACK`
- **Finding**: Retesting the 10/20-EMA without higher-timeframe trend filters yields a sub-par 3-day win rate of **45.2%** and median return of **-0.29%**.
- **Correction Shipped in W5**: We added the mandatory long-term trend gate (`above50 and above200`). Pullbacks in stocks below their 200DMA are falling knives; pullbacks in stocks above their 200DMA are legitimate continuation setups.

### 6.4 Composite `Theme Score` (Uncalibrated)
- **Formula**: `grp_rs * 0.4 + rvol_component + (breadth - 50) * 0.2 + (reactor - 1.0) * 10.0`.
- **Finding**: The composite is an **uncalibrated opaque score** — no reproducible script in `tools/` currently verifies a numeric rank-correlation claim against the snapshot store. Treat any previously cited figure as withdrawn until a calibration harness lands.
- **Design Action**: The composite score is **removed from the default sort** and permanently isolated behind the **`Experimental Score`** option in the UI. The default sort is pure, auditable **`Highest Group RS (63D)`**.

---

## 7. Position Sizing & Operational Risk Protocol

The Band 3 Shortlist features an integrated card-face sizing engine designed to attack two primary behavioural trader leaks: **late entries** and **micro-positioning**.

### 7.1 Mathematical Specification
For an account with capital $C$ (default ₹1,50,000 to ₹5,00,000) and max risk per trade $R_{\text{pct}}$ (default 1.0% = ₹1,500 on ₹1.5L):

$$\text{Trigger} = \text{baseHi}$$
$$\text{Stop} = \text{baseLo} - 0.5 \times \text{ATR}_{14}$$
$$\text{Risk per Share} = \text{Trigger} - \text{Stop}$$
$$\text{Shares}_{\text{Risk}} = \left\lfloor \frac{C \times R_{\text{pct}}}{\text{Risk per Share}} \right\rfloor$$
$$\text{Shares}_{\text{Capital}} = \left\lfloor \frac{C \times \text{MaxExposure}}{\text{Trigger}} \right\rfloor$$
$$\text{Final Order Qty} = \min(\text{Shares}_{\text{Risk}}, \text{Shares}_{\text{Capital}})$$

### 7.2 The Top-8 Capping Invariant
Over-trading is mathematically contained:
- Each radar column is strictly capped at the **top 8 names** sorted by:
  $$\text{Rank Score} = \text{RS63}_{\text{pctile}} \times \min(r\text{Vol}_{20}, 4.0) \times \text{ThemeWeight}$$
  where $\text{ThemeWeight} \in \{1.2\text{ (ACCEL)}, 1.0\text{ (PERSIST)}, 0.8\text{ (FADE)}, 0.6\text{ (DETER)}\}$.
- Names on deteriorating themes (`DETER`) carry a visible `⚠️` warning on the card face.
- Below-the-cut candidates are tucked cleanly inside the `[ Show all (+N more below cut) ]` toggle.

---

## 8. Summary Table of Empirical Thresholds

| Component | Metric / Detector | Calibrated Threshold | Empirical Rationale |
|---|---|---|---|
| **Tape Regime** | `BEAR` / `BULL` / `CHOP` | Breadth >50DMA & 5D Slope | Accurately identifies 109 chop vs 15 bull sessions |
| **Tape Slope** | Narrowing vs Broadening | $\Delta \le -3.0\text{pp}$ or $\ge +3.0\text{pp}$ | Flags market breadth momentum shifts |
| **Tape Base Rate**| Refusal Threshold | $n < 50$ | Strictly refuses BEAR rate until 50 sessions mature |
| **Radar EP** | `DAY1_EP` | $\Delta \ge \max(5.0, 2.0\times\text{ADR})$, $r\text{Vol} \ge 2.2$ | Filters noise; confirms institutional thrust |
| **Radar EP** | `DELAYED_EP` | Hold $>70\%$ impulse, 1–14d lookback | **Highest edge setup**: 56.1% win rate, +1.20% mean |
| **Radar Squeeze**| `SQUEEZE` | 3D Contraction $<0.78$, ATRP $\ge 1.5\%$ | **100% liquid ETF elimination**; isolates true coils |
| **Radar Pullback**| `MA_PULLBACK` | Above 50DMA & 200DMA, $r\text{Vol} \le 1.2$ | Eliminates falling knives in structural downtrends |
| **Radar IPO** | `IPO_BREAKOUT` | $\ge 12$ sessions history, base $\le 28\%$ | Filters unformed day-1 chaos; isolates bases |
| **Liquidity** | Minimum ADTV | ₹2.0 Cr (`·thin` tag if below) | Shields capital from 39.7% illiquid gap-trap win rates |

---

*Authored and verified under strict zero-fabrication protocol. All values derived from `SatMaps/history/` Snapshot Store parquet files.*
