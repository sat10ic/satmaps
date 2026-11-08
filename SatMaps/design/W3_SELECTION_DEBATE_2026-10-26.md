# W3 Selection Redesign — Research, Debate, Decisions

**Date:** 2026-10-26 · **Status:** decisions are provisional and become final when `design/data/factor_ic_2026-10-26.*` (12-month IC study, running) lands · **Parent:** `BUILD_GRAPH_POLYMORPHIC_OVERHAUL_2026-10-26.md` §9

**Aim (owner's words):** generate edge and alpha in the current choppy/bear market; swing snipes: find stocks showing signs of going up, enter early, exit quickly; take the risk the method needs. Every decision below is judged against that aim.

---

## 0. New evidence that reframes the debate

Forward check of the 10-16 plans against the actual 10-19…10-23 bars (`scratchpad/fwd_check.py`):

| Window 10-16 → | Median liquid stock | % of stocks up |
|---|---|---|
| 10-19 | −1.36% | 18% |
| 10-21 | −3.57% | 12% |
| 10-22 | −4.73% | 12% |
| 10-23 | **−7.05%** | **7%** |

That week was a broad flush. Of the 79 readyRaw plans, 42 triggered and 33 of those 42 were stopped. Of 96 anticipation entries in coiling names, 90 were stopped. The thirds ladder barely helped (−0.85R vs −0.88R) because almost nothing reached +1R.

**What this proves and what it doesn't.**
- It does **not** prove the gates are good. G2 rejected 63 of 79 for base geometry (flat bases score low on efficiency), not because it foresaw the flush. A gate that is right by accident carries no information.
- It **does** prove that removing the gates on their own would have put about 65 longs into a −7% week. Unblocking without a timing layer is not acceptable.
- So the problem was never *which stocks*; it was *when*. Stock gates answer the stock question badly, and nothing answers the timing question. The fix is both: honest stock-character gates, plus a regime layer that changes the **trigger type** during a flush (§6) without emptying the list.

One week is one data point. The 12-month study tests every claim below.

---

## 1. G2 — path efficiency ≥ 0.314 (kills 63 of 79)

**What it measures.** Rolling 60-close Kaufman ER = |net| ÷ Σ|Δclose|. A 6-week flat base pushes the net change toward zero, so ER falls toward zero *because* the stock is basing. A 21EMA pullback or an undercut-and-rally adds counter-moves to the path, which lowers ER further. The gate penalises the exact geometry the snipe method buys.

**Steelman for keeping it.**
- Linear stocks follow through better (Bonde's linearity idea).
- It screens out chaotic, operator-driven names.
- Last week it "saved" 63 trades.

**Rebuttal.**
- The linearity idea is about the **impulse leg** (how the stock moves when it moves), not the base.
- Chaotic names are better caught by bar-level noise (wick noise, bar overlap inside the base) than by net-over-path across 60 days.
- The 63 "saves" were the market, not the gate (§0).

**Logic.** G2 mixes two questions:
- (a) **Character:** does this stock trend cleanly when it trends? Measure ER on the prior impulse leg.
- (b) **State:** is it basing or pulling back right now? Low ER is expected and fine here.

**Decision.**
- Remove G2 as a hard gate.
- Character pillar = `impulse_ER` (provisional floor 0.28) for trend archetypes. It does not apply to EP, IPO or STRETCH_SNAPBACK.
- Wick noise becomes a routing rule: noisy names get pullback-only entries and never breakout buy-stops.
- Rolling ER60 is kept on the card for display only.
- `impulseEfficiency` is already emitted in `setups.json` (uncommitted 10-21 work); reuse it.

**Test:** study §3, G2 pass vs fail and impulse_ER split, on the reclaim proxy.

---

## 2. Pullback/reclaim family wiped (65 of 79 readyRaw)

**Why.** The quality gates are breakout gates.
- A reclaim bar widens the close spread, so it fails G3 tight closes.
- A stop under an undercut low is wider in ADR terms, so it fails E4.
- The pullback depresses ER, so it fails G2.

The setups that suit a choppy market fail a filter built for a bull-market VCP.

**Decision.** `PULLBACK_RECLAIM` gets its own gate set:

| Slot | Rule (provisional) |
|---|---|
| Character | impulse_ER ≥ 0.28; 50SMA rising or flat |
| Location | close within ±1 ADR of 21EMA/50SMA, **or** undercut of the 10–20d swing low |
| Exhaustion | pullback VDU ≤ 0.75 **or** volume decaying across pullback days |
| Trigger | reclaim bar: close > prior-day high, DCR ≥ 0.60 |
| Payoff | room ≥ 1.0R to first supply (VOSR-aware `firstSupplyR`); stop under the undercut/pullback low, ≤ 2.0 ADR |
| Rank | DDR₂₀, RS acceleration, β⁺/β⁻ asymmetry, theme state |

G3 tight closes moves to the VCP/anticipation archetypes only.

---

## 3. "Almost" bucket can never become READY (100 names)

**Root cause.** E1 requires `light == 'READY'`. Tightening and Forming statuses carry light WATCH by construction (`build_setups.py:279`; `focus_rank.py:6,159`). The early-entry idea is impossible in code.

**Debate.**
- *For anticipation:* it fits the aim exactly, entering before the crowd. The stop under the coil low is tight. The R to first supply is 2–3× that of a buy-stop above the pivot (the docs' dual-mode ruler: +2.57R vs +0.53R).
- *Against:* there is no confirmation. Last week 90 of 96 anticipation entries were stopped.

**Logic.** Anticipation bets that the coil resolves up. In a flush, coils resolve down. So the failure was timing again, plus no resilience filter. A stock that is coiling *while the market bleeds* (high DDR₂₀, low β⁻) is a different bet from a stock coiling in a calm tape.

**Decision.** New execution state **`ANTICIPATE`**, a separate plan beside the breakout plan:
- Coil: coil5 in its tightest decile vs its own 50 sessions; close 0 to −0.5 ADR below the pivot.
- Stop at the coil low, ≤ 1.2 ADR. Room ≥ 1.5R to first supply.
- Resilience required: DDR₂₀ ≥ 0 **or** β⁻ ≤ 0.8.
- Regime must not be `FLUSH` (§6).
- Entry at the close; sized like every snipe (fixed rupee risk).

**Test:** study §4 (anticipation vs breakout, three exit regimes, round-trip rate).

---

## 4. One stop cap (1.5 ADR) rejects 514 names

**Logic.** A stop cap is a proxy for risk per trade, but rupee risk is already fixed by position size. A wider stop simply means a smaller position. A cap only earns its place for two reasons:
- (a) **Liquidity:** a size limit already handles this (10% ADTV, `v01_sizing.py`).
- (b) **Payoff geometry:** a wide stop gives few R to the first obstacle. That is the `room` rule (§5), not a fixed ADR cap.

The aggressive-account rule applies: let size absorb wide stops and refuse only in extremes.

**Decision.** Replace E4 with per-archetype caps (provisional) plus the room rule:

| Archetype | Stop anchor | Cap |
|---|---|---|
| VCP_BREAKOUT / ANTICIPATE | coil low | 1.2 ADR |
| PULLBACK_RECLAIM | pullback/undercut low | 2.0 ADR |
| STRETCH_SNAPBACK | flush low | 2.5 ADR |
| DELAYED_EP | flag low | 1.8 ADR |
| EP_DAY1 / EP_SPRING | day-1 low / VWAP | 2.2 ADR |
| IPO_BASE | base low | 2.5 ADR (young listings swing wider) |

Hard refusal stays only for a stop > 25% or a position below 1 share or the cost floor.

**Test:** study §3 stop-distance bins (R at 5 sessions, +1R hit-rate).

---

## 5. `room` never gated

**Evidence.** In the docs' backtest, 6 of 7 breakouts died at first supply after reaching +0.53R to +1.05R. On 10-16, 63MOONS had `room = 0.06R` and was still a readyRaw plan.

**Decision.** `room` enters Layer A as the single hard payoff rule:
- room ≥ 1.0R for every archetype.
- room ≥ 1.5R for breakouts in DEFENSIVE.
- `openSky` (no supply overhead) passes.

It uses the `firstSupplyR` already computed in the `room` dict (VOSR-aware), which also feeds the first exit tranche.

---

## 6. The flush — timing, which no current gate answers

**Logic.** Choppy markets alternate 3–6 day spurts with 2–4 day flushes. Entries placed into a flush get stopped regardless of stock quality, which is what happened last week. Entries placed at flush exhaustion catch the next spurt; that is where snipes pay.

**Decision.** Add a regime state **`FLUSH`**, detected by any of:
- IDX 3d return in its bottom decile;
- % of stocks up ≤ 15% for 2 sessions;
- breadth > 50DMA falling ≥ 10 points in 5 days.

| In FLUSH | Rule |
|---|---|
| List | stays fully populated; plans shown as **STALK** |
| New breakout or anticipation entries | none |
| Allowed triggers | only reclaims after exhaustion: STRETCH_SNAPBACK and UNDERCUT_RALLY, ranked by resilience (DDR₂₀, β⁻) |
| Exhaustion signal | market washout (first IDX up-day with ≥ 60% of stocks up), or the stock's own shakeout signature (volume decaying across the flush, NR or long-lower-wick bar) |
| Open trades | time stop and failed-follow-through exit active |

This is the regime setting the **trigger type**, never permission. It fits the owner rule (no blanket block) and the aim (snipe the rebound).

**Current state:** 10-23 is 4 sessions into a −7% flush. The first live snipe list should therefore be a **post-flush reclaim list**.

**Test:** study §5 (which features predict the 5-day rebound after bottom-decile flushes).

---

## 7. Better analytics: RS, ADR, themes

Adoption rule: a feature enters **ranking** only if its period-A 5d IC has t > 2 (after allowing for overlapping windows), with the same sign in the bull control period or a stated regime-specific reason. Otherwise it stays **display-only**. Negative IC in chop means it is dropped from ranking.

### 7.1 RS — replace "static high RS" with RS *state*

| Analytic | Why | Replaces |
|---|---|---|
| RS5 / RS21 / RS63 percentiles + acceleration (RS5 − RS63) + `term_up` flag | catches a stock waking up now, not one that already ran | RS63 ≥ 80 hard gate (becomes a label) |
| **RS state quadrant** per stock: LEADING-ACCEL, LEADING-FADING, EMERGING, LAGGING (x = RS21, y = acceleration), with a 10d comet tail | stock-level RRG; one glance shows direction | static percentile number |
| RSNHBP (RS line at a 20d high, price not yet) | the earliest institutional tell | hidden tooltip |
| DDR₂₀ + DCR on red index days | resilience in a flush, the key chop signal | macro FII/DII valve (rejected) |
| β⁺ / β⁻ asymmetry (60d) | separates real leaders from high-beta bounce artefacts | raw excess return |
| RS percentile within liquidity tier | stops microcaps from distorting the ranks | universe-wide percentile |

### 7.2 ADR — a volatility *profile*, not a gate

| Analytic | Use |
|---|---|
| Canonical ADR20 (split-guarded; null, never a default) | every ADR-unit rule |
| Velocity tier: FAST ≥ 4%, MID 2.5–4%, SLOW < 2.5% | expected hold, size, which archetypes fit |
| ADRMAX ÷ ADR20 (burstiness) | expansion capacity relative to the stock's own range |
| ADR20 percentile vs its own 250d | compression = stored energy (coil quality) |
| coil3 / coil5 in ADR units | anticipation trigger |
| Stretch from 21EMA in ADR + own-history percentile | sell zone for tranche 2; snapback zone at the low end |
| Burst anatomy (median run length and size) | time stop N; target realism |

### 7.3 Themes — leadership *quality*, not member median

| Analytic | Use |
|---|---|
| Money-weighted theme return (`tw`, `lead`; bug F2) | true flow, not a microcap-skewed median |
| Breadth thrust: Δ% above EMA20 over 5d, shown as k/n when n < 10 | early rotation; small-N honesty |
| Co-coil %: members coiling together | pre-breakout sector tell |
| Theme follow-through: share of the last 5 breakouts that held 3 sessions → `CONFIRMING` / `FADE_PRONE` | sets the exit mode of member stocks |
| RRG heading (0–90°) × co-coil ≥ 40% → `PRE_ROTATION` | the earliest sector signal |
| Leader / challenger / sympathy-laggard per theme | laggard-spike veto; relay sort |
| Relay stage counts (broke out & holding → coiling below pivot → pullback → broken) | tomorrow's snipe list = stage 2 |
| Sibling/parent leader layer | prevents the AEGISLOG-style blind spot |

Every analytic gets a visual (owner rule): stock RS quadrant with tail, theme RRG with a co-coil ring, relay ladder, burst/stretch band on the price chart.

---

## 8. What is now decided vs pending

| Decision | Confidence now | Settled by |
|---|---|---|
| G2 out as gate; impulse_ER + wick routing in | High (math) | study §3 confirms or tunes the floor |
| Reclaim-family gate set | High (geometry) | study §3 |
| ANTICIPATE state, gated by resilience and not-FLUSH | Medium | study §4 |
| Per-archetype stop caps + room ≥ 1.0R | High (logic) | study §3 bins tune the caps |
| FLUSH regime → trigger-type switch | Medium-high (this week's evidence + logic) | study §5 |
| RS / ADR / theme analytics into ranking | Pending | study §1–2 ICs |

**Risks.** The forward check is one flush week. The IC study's t-stats are inflated by overlapping 5-day windows; it must report the correction. Bhavcopy is unadjusted, so the split guard matters. Survivorship: delisted names are missing from the universe, which biases results upward.


---

## 9. EVIDENCE VERDICTS — 12-month factor study (2026-10-26)

Source: `design/data/factor_ic_2026-10-26.{json,md}`. Period A = 2025-10-01 → 2026-10-16 (current chop/bear, 257 days). Period B = 2023-04 → 2024-03 (bull control). Independent check by a different route: non-overlapping 5d windows, n = 51 (`scratchpad/ic_check.py`). It confirms the signs: RS_accel −0.049 (t −3.28), RS63 +0.029 (t 1.27), ER60 +0.036 (t 1.75), RS5 −0.029, ADR20 −0.015. Overall effect sizes are small. Naive t-stats overstate by about 1.8×.

### 9.1 What the data says, against what §1–7 assumed

| Claim in §1–7 (and the docs) | Evidence | Verdict |
|---|---|---|
| "Static high RS is rear-view; use RS acceleration / RS term structure / RSNHBP" | Static RS63 is the **best** RS measure (+.030). RS_accel **negative** (−.028 study; −.049 independent, t −3.28). term_up −.013, RS5 negative, RSNHBP ≈ 0 | **Reversed.** In this regime, short-horizon strength mean-reverts. Chasing "waking up now" loses. |
| Best RS use | p(RS63) − p(RS5), i.e. **strong 63d leader, weak last 5d** = −RS_accel: IC +.049, t 3.28 on independent windows | **The strongest single signal found.** The snipe is a *leader on a pullback*, not a stock accelerating. Stack test running (§9.3). |
| DDR₂₀ / β asymmetry as resilience ranking | ≈ 0 in A; not significant in flush either | **Dropped from ranking** (display only). FLUSH ranking switches to theme breadth + impulse_ER. |
| G2 / ER60 kills reclaim setups | ER60 has the **highest** unconditional IC (+.038). As a **gate** on pullbacks it passes only 3.4%, with no paired separation (5d t −0.24) | **Confirmed out as a gate; in as a ranking feature.** |
| impulse_ER replaces G2 | The only gate with edge: +0.68% 10d excess, NW t 2.98 | **Confirmed** as the character gate, floor 0.28. |
| ADRMAX ≥ 6 gate | ADRMAX unconditional IC **−.040**; ADR20 −.020; no significant separation in the pullback proxy | **Gate dropped.** High volatility is not edge in chop. ADR stays as a sizing and hold-time profile. |
| Stop cap per archetype | R5 ≈ 0 in every stop/ADR bin; width trades stop-out rate for +1R-first rate | **Confirmed:** the stop cap is not an edge lever. Keep loose per-archetype caps plus room ≥ 1R. Fixed rupee risk does the rest. |
| tight_close_run ≥ 3 | No significant separation; slightly worse R | **Out as a gate** (display only). |
| ANTICIPATE (buy inside the coil) | Coils, period A: X (buy at close) −0.19R/trade; Y (breakout buy-stop) −0.13R; both negative before costs. Y skips failures. | **Demoted.** Default trigger = confirmation (reclaim or breakout buy-stop). Anticipation only if the conditioned stack shows positive R (§9.3). |
| Thirds ladder | Raises win rate (46% vs 33%) but not mean R | Kept for the psychology (fewer round-trips), **not** counted as edge. A ½ at +1R + trail variant is under test. |
| Time stop | Small improvement on Y (−0.106 vs −0.131) | **Kept.** |
| Theme breadth | The only robust theme signal: A +.024 (NW 2.29), B +.016 (t 3.2); works in n ≥ 10 themes (+.031), ≈ 0 in n < 10 | **Adopted for ranking**, big themes only. Small themes show k/n, no signal. |
| Theme leader (top-2 RS21) | **Negative** in both periods (A −.018, B −.025): extended leaders revert | **Reversed:** don't buy the theme's hottest name; buy strong names that pulled back. |
| Co-coil | ≈ 0 (−.003) | **Demoted** to display (it was "promoted" in §9.5; reversed). |
| Theme follow-through → FADE_PRONE | +.023 in A (NW 2.87), ≈ 0 in B | Regime-specific; kept **only** as the exit-mode switch in chop, not for ranking. |
| Breadth regime | ER60 / RS63 IC ≈ 0 in the bottom breadth tercile, +.04 to +.06 in the mid and high terciles | **The regime matters a lot.** In low breadth, momentum features carry no edge. Sizing or stalk policy depends on the §9.3 tercile test. |
| FLUSH → buy the rebound | After bottom-decile 3d flushes the IDX averaged −0.37% over the next 5d (≈ 14 episodes) | **No blind rebound edge.** Within a flush, theme breadth (+.054) and impulse_ER (+.051) predict who holds up; RS_accel stays negative (−.053). |

### 9.2 Revised snipe definition (provisional, pending §9.3)

**LEADER_PULLBACK.** RS63 percentile high and RS5 percentile low (a leader dipping), price above a rising 50SMA, impulse_ER ≥ 0.28, pullback volume drying, theme breadth above median in a theme of ≥ 10 names, ranked by ER60 and RS63, **entered on confirmation** (reclaim of the prior high, or breakout), time stop, and room ≥ 1R. This is still enter early (on the dip, before the leader resumes) and exit fast; it buys *weakness inside strength*, not acceleration.

### 9.3 Pending (running)

Conditioned-stack test (`design/data/snipe_stack_2026-10-26.*`):
- LEADER_PULLBACK alone, plus each filter added one at a time;
- 3 triggers × 4 exits, **with costs**;
- the stack by breadth tercile;
- snapback restricted to leaders;
- performance on flush days.

**The design commits only to what shows positive net R with N ≥ 100.**


### 9.4 Stack test result (2026-10-26, `design/data/snipe_stack_2026-10-26.*`) — the honest null

- **164 trade cells with N ≥ 100, net of costs. None has a CI95 lower bound above 0.** About 4 would be expected by chance.
- The generic pullback proxy came out at −0.36R net. That is mostly cost: low-ADR names pay about 0.38R in costs.
- LEADER_PULLBACK (LP) on its own: −0.08R [−.21, +.04].
- The full 4-filter stack: −0.19R [−.38, −.02], negative with confidence.
- **Most stable positive cell:** LP + ADR20 ≥ 4%, buy at close, time stop. N 679, +0.085R [−.04, +.22], positive in both halves. Treat it as a hypothesis, not edge.
- The new exit (½ at +1R, then trail the prior-day low) is the least-bad exit on every trigger.
- Breadth regime: forward excess rises with breadth, but trade R does not separate (CIs about ±0.3R). Weak lean toward **size down, not skip**.
- Snapback in leaders: a fill rate of 34%, every exit negative, the leader filter is worth +0.05 to +0.15R. On flush days, no cell has a positive CI.
- **Why positive IC but negative R:** the signal is *relative*. LP beats the median by +0.7%/5d, but long-only R is *absolute*. In a falling year, owning the relative winners still loses.

**Consequences for the design:**
- (1) No mechanical daily-bar long setup has proven absolute edge in this regime. The tool must not present one as if it does.
- (2) Polymorphism now means knowing **when** absolute R turns positive (regime cells, test running: `regime_cells_2026-10-26.*`) and **which catalyst setups** escape market beta (EP/dEP study running: `ep_dep_study_2026-10-26.*`).
- (3) Owner decision (see build graph §6): the measured edge is relative, so an index hedge would convert it. However, the long-only/unleveraged lock and a ₹1.5L account make a hedge impractical. One Nifty futures lot is about ₹16L notional, and puts cost carry. Hedged R is being quantified so the owner can decide with numbers.
