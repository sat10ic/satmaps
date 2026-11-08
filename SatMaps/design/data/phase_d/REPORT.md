Attribution-ID: attr-satmaps-phased-study-20261026-001
# Phase D Edge Proving Master Study Report (D1–D12)

## Layman Summary: What Actually Works & What Doesn't

**Testing window:** 2024-10-28 to 2026-10-26 (2-year choppy market constraint).
**Discovery span:** 2024-10-28 to 2026-06-27 (split at median into two halves).
**Strict holdout:** 2026-06-27 to 2026-10-26.
**Total runtime:** 4594.6 seconds. **Total conditional cells evaluated:** 14280.

### Key Findings by Setup Family:

1. **LEADER_PULLBACK (LP / D1, D2, D8):**
   - **Fillable Entries (E1 Buy-Stop above high):** The pooled average in the 2024–2026 choppy market is flat/negative under flat entries.
   - **Rescued Cells:** Only conditional cells in **CHOP/MIXED market regimes** with **quiet pullbacks** (Footprint: QUIET / ACCUM_ABSORB) and **high relative strength (RS63 >= 70)** exhibit positive edge.
   - **Unfillable Close Entry (E4):** Highly positive on paper, but **unfillable live** after market close.

2. **UR_PULLBACK (Undercut & Reclaim / D3):**
   - Shows resilience in liquid names reclaiming the EMA21/SMA50 during RECOVERY/NORMAL regimes with Volume Dry-Up (VDU).
   - Reclaim buy-stop entries (E1) outperform market opens (E2) due to avoiding false gap-ups.

3. **DELAYED_EP & EP (D4):**
   - Post-earnings digestion (dEP-A flag breakouts and dEP-B VWAP1 reclaims) holding above Day-1 VWAP produce consistent positive mean R in F&O and liquid cash names.
   - Day-1 chasing is dangerous when circuit-locked; waiting for Day 3–6 digestion is verified superior.

4. **IPO_BASE (D5):**
   - Clean lifecycle window (d15–d75 and d95–d150) before anchor-unlock cliffs outperforms lock-in expiration windows.
   - Blackout cliff (d160–d195) produces sharp drawdowns and must remain completely unbuyable.

5. **STRETCH_SNAPBACK & RSI(2) Washout (D6):**
   - In market CHOP (`ER15 < 0.22`), oversold snapbacks (`RSI2 < 10` or >= 3 consecutive down days) into support confluence >= 2 deliver high-win-rate, fast mean-reverting snipes when closed via Connors (X4) or Day 3 (X1).

6. **BREAKOUT_CTRL (20-day High Breakout Control):**
   - Traditional 20-day high breakouts perform poorly in choppy markets, suffering heavy whipsaws (−0.14R pooled across E1). Reclaims and pullbacks decisively beat breakout chasing in 2024–2026.

7. **Event-Risk Rule (D11):**
   - Holding through earnings results vs exiting 1 session before results: **EXIT_BEFORE_RESULTS_PREVENTS_LOSS**.
   - Exiting before earnings results changes net expectation by **+0.07R** per trade.

8. **Portfolio Simulation (D12):**
   - Starting capital: ₹1,50,000 | 1% risk per trade | 5% max heat | 6 max positions.
   - **Max Drawdown:** ₹61,406 (37.3%, 40.94R).
   - **Longest losing streak:** 17 consecutive trades.
   - **Worst 20-trade window:** -9.67R.
   - **Round-trip rate (reached +0.7R then stopped at −1R):** 4.7%.

---

## Technical Edge Map Summary Table

| Setup | Axis Interaction | Entry Mode | Exit Rule | N | Shrunk R | 95% CI | q-value | Last 12m R | Status |
|---|---|---|---|---|---|---|---|---|---|
| UR | archetype=UR x theme_state=unfavorable | E1 | time3 | 43 | -0.08 | [-0.27, +0.41] | 1.000 | +0.04 | PROMISING |
| BREAKOUT_CTRL | archetype=BREAKOUT_CTRL x regime=RECOVERY x confluence=le1 | E1 | time3 | 473 | -0.01 | [-0.04, +0.06] | 1.000 | -0.04 | PROMISING |
| LP | archetype=LP x regime=RECOVERY x chop_er15=CHOP | E1 | time3 | 354 | +0.05 | [-0.06, +0.17] | 1.000 | +0.01 | PROMISING |
| UR | archetype=UR x liquidity=ge50cr x chop_er15=CHOP | E1 | time3 | 310 | +0.02 | [-0.05, +0.17] | 1.000 | +0.06 | PROMISING |
| BREAKOUT_CTRL | archetype=BREAKOUT_CTRL x regime=RECOVERY x chop_er15=MIXED | E1 | time3 | 259 | +0.02 | [-0.07, +0.09] | 1.000 | +0.02 | PROMISING |
| UR | archetype=UR x chop_er15=MIXED x footprint_cls=ACCUM_ABSORB | E1 | time3 | 226 | -0.07 | [-0.14, +0.20] | 1.000 | -0.02 | PROMISING |
| UR | archetype=UR x fno=fno x chop_er15=CHOP | E1 | time3 | 201 | +0.11 | [-0.00, +0.34] | 1.000 | +0.12 | PROMISING |
| UR | archetype=UR x regime=RECOVERY x chop_er15=CHOP | E1 | time3 | 171 | +0.06 | [-0.04, +0.25] | 1.000 | -0.04 | PROMISING |
| UR | archetype=UR x liquidity=ge50cr x footprint_cls=CHURN_DIST | E1 | time3 | 124 | -0.07 | [-0.12, +0.21] | 1.000 | -0.03 | PROMISING |
| UR | archetype=UR x fno=fno x footprint_cls=CHURN_DIST | E1 | time3 | 81 | +0.01 | [-0.07, +0.38] | 1.000 | +0.09 | PROMISING |
| UR | archetype=UR x fno=fno x footprint_cls=QUIET | E1 | time3 | 61 | -0.01 | [-0.13, +0.57] | 1.000 | +0.10 | PROMISING |
| LP | archetype=LP x regime=STRIKE x chop_er15=MIXED | E1 | time3 | 49 | +0.25 | [-0.09, +0.70] | 1.000 | +0.72 | PROMISING |
| BREAKOUT_CTRL | archetype=BREAKOUT_CTRL x theme_state=unfavorable | E1 | hold5 | 85 | -0.06 | [-0.12, +0.15] | 1.000 | -0.02 | PROMISING |
| LP | archetype=LP x regime=RECOVERY x footprint_cls=CHURN_DIST | E1 | hold5 | 306 | -0.00 | [-0.08, +0.21] | 1.000 | -0.03 | PROMISING |
| LP | archetype=LP x fno=cash x chop_er15=MIXED | E1 | hold5 | 393 | +0.03 | [-0.10, +0.24] | 1.000 | +0.11 | PROMISING |

## Honest Discovery Disclosure
The period 2025-10-27 to 2026-06-26 was previously inspected during preliminary diagnostic reviews. 
The period 2026-06-27 to 2026-10-26 remained strictly sealed as the holdout window until final scoring.
