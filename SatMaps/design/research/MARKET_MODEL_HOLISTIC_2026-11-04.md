# SatMaps market model: one holistic state vector, not one example at a time (2026-11-04)

Owner, 2026-11-04: "why do [you] start focusing on a specific example and not look at the entire larger picture holistically… I asked you to be aware of multi dimensional factors and incorporate them… not shift focus to whatever example I give."

**Rule from now on:** every new reference, example or study result is filed into a **layer** of this model and changes the state vector or the evidence table. A new example never replaces the frame.

Markers:
- **Certain** = computed from repo data;
- **Reported** = web, secondary;
- **Likely / Assumption** = my reading.

## 1. The causal chain (how money reaches a chart)
```
L0 Global liquidity ─► L1 India macro transmission ─► L2 Institutional flows & positioning
   (US10Y, Fed, DXY,      (INR, crude→CAD, RBI/G-sec,      (FII secondary vs primary, FII index-fut
    Brent, AI-capex pull)   earnings revisions)              long %, DII SIP flow, MF cash, retail OI)
                                                                  │
L7 Execution & risk ◄─ L6 Setup / structure ◄─ L5 Stock sponsorship ◄─ L4 Sector/theme ◄─ L3 Breadth & cap-tier
   (entry timeframe,     (pullback reclaim,      & lifecycle (IPO age,     rotation (where      (large vs mid vs small,
    stop, trim/trail,     washout, dEP, IPO       FPI/MF QoQ, blocks,       the flow lands)       % above 50d, VIX,
    sizing by streak)     base, breakout)         delivery, EP, lock-ins)                          equal-weight index)
                    ▲________________________ own-trade feedback (L7 → back into the state) ______________________|
```
- **Each layer conditions the ones below it.** It never triggers a trade (macro lags price by 2–3 sessions; owner doc).
- **Price leads flow data.** Price-derived layers (L3, L5 delivery and blocks, L6) carry the timely signal. L0–L2 decide *where* and *how big*.

## 2. State vector: stamped on every candidate, every study row, every ledger entry
| Layer | Variables (as-of, no look-ahead) | Today (2026-11-04) | Data in repo | Gap |
|---|---|---|---|---|
| L0 | US10Y level + 20d Δ; Brent 20d Δ; DXY 20d Δ | US10Y 5.08% down from 5.33% (Reported); Fed hold 28 Oct | none | FRED backfill 2010+ |
| L1 | USDINR 20d Δ; India 10Y; RBI stance | INR 94.9 firming from a 96.9 low (Reported); RBI hiked 7 Oct | none | FRED/RBI backfill |
| L2 | FII cash 5/20d; FII primary vs secondary; FII index-fut long % (level, decile, 10d MA); DII 5/20d; MF cash % (small-cap funds); client long % | FII long 11% (bottom of its year), covering since 27 Oct; FII +₹17.7k cr over 3 sessions while DII −₹8.2k cr; MF cash 4–4.6%, small-cap funds 13–16% (Certain / Reported) | participant OI 1 year; FII/DII cash 3 days | participant-OI backfill to ~2012; FII/DII daily to 2010 |
| L3 | equal-weight index vs 50/200d; % above 50d; NH−NL; Nifty50 − Smallcap250 1-month spread; VIX level/Δ; router state | Nifty50 +6.2% / Smallcap250 −3.0% over 1 month = narrow large-cap rally; VIX 15.7 (73rd percentile) and rising (Certain) | index history; router 2023+; breadth (R0 running) | R0 to 2010 |
| L4 | sector RS rank tercile; sector breadth; FPI/MF sector flow | FPI: financials out, IT in (first half of Oct, Reported); new-age consumer-tech gaining FPI+MF (Certain, Q2) | sector map, index history | NSDL fortnightly sector flows |
| L5 | IPO age; Δ(FPI+MF+INS) QoQ; MF/Ins block-buy in last 20d; delivery z; EP/results-day; lock-in proximity | MF/Ins net +₹41k cr in blocks over 120 sessions, buying promoter/PE paper (Certain) | shareholding 4 quarters; deals; delivery; results (partial) | shareholding backfill; IPO unlock calendar |
| L6 | setup family + its own geometry | — | build_setups, teachers, archetypes | — |
| L7 | entry timeframe (EOD / intraday); stop width in ADR; exit plan; size multiplier; **own last-N lane outcomes** | — | lane ledgers (new) | Dhan minute bars (owner re-auth) |

## 3. Evidence so far, each tagged with the state it was measured in
| Finding | N | Measured in | Lift / result | Reading |
|---|---|---|---|---|
| WASHOUT_RSI2 limit entry | 1,085 | 2025–26 chop | +0.164R vs control, both halves | the only robust chop lift so far |
| EP gap 8–12%, next-open entry | 63 | CHOPPY | D20 +3.9%, 59% win | PROMISING-IN-STATE |
| Snipe/pullback selection vs random | — | 2023–26 | +0.06R, CI crosses 0 | selection generic; costs + tight stops bleed |
| Breakout chase | — | chop | −0.14R | fails in chop (matches the owner doc and Luk) |
| **IPO base breakout** (persistent buy-stop, structure stop ≤ 15%, EMA21 trail) | 2,168 | 2016–26 | **+0.20R [0.12, 0.28]** vs seasoned base breakout +0.11R, random twin +0.06R; payoff 2.5; top-5% share 53% | IPO-ness adds about +0.09R over the same setup in seasoned names |
| — IPO, chop sessions | 1,718 | chop | +0.13R [0.04, 0.21] vs seasoned +0.09, twin +0.05 | survives chop, thinner |
| — IPO, non-chop | 450 | expansion | +0.47R [0.29, 0.68] | where it pays |
| — IPO by year | 74–315 / yr | — | 2017 +0.41, 2021 +0.83, 2023 +0.34; 2018 −0.40, 2025 −0.08, 2026 −0.02 | **the edge is conditional on L0–L3**: liquidity-rich years pay; small-cap bear vintages (2018, 2025–26) don't |
| — IPO age 150–250, chop | 446 | chop | +0.02R | the pre-IPO unlock / seasoning zone carries no edge in chop (fits the d160–195 blackout) |

IPO study caveats (Likely, must fix before relying on it):
- the cohort is "first appearance ≥ 2016" in bhav EQ/BE, which includes symbol renames, SME migrations and relistings (2,460 symbols, against an expected ~800 mainboard IPOs). Rebuild from the NSE IPO list / ipo_identity;
- bhav prices are unadjusted;
- 0.3% cost assumed;
- the 2026 dataset reading is pre-sponsorship. Script: session scratchpad `ipo_base_test.py`.

**How the pieces fit (the holistic reading).**
- The setups are not good or bad in themselves; their payoff is a function of the state vector.
- IPO bases pay most when L2 liquidity reaches small and new names. In 2025–26 FPIs bought **select** new-age listings through primary allocations, not IPOs broadly, so the cohort average is ~0 while sponsored names (Lenskart, Meesho, Groww, Shadowfax: FPI and MF both up) are the hypothesis.
- This is why L5 sponsorship is the next conditioning test, not a new standalone study.

## 4. Practitioner layer: Martin Luk (owner reference 2026-11-04), filed by layer
| Layer | Luk practice (source doc, 461 trades logged) | SatMaps implication |
|---|---|---|
| L6 | 65.9% of longs are pullbacks into a rising 9/21 EMA + AVWAP after 3–7 days of proven strength; base breakouts only 2.3%. Reason: shakeouts through LOD after 2024 | same as the chop playbook A1. Breakouts are a regime-dependent minority, not the default |
| L7 entry | intraday 1m/5m entries, median stop 1.28%, so a 20–30% position at 0.3–0.5% risk | **our EOD sims cannot reproduce this edge.** Stop width in ADR and entry timeframe are state-vector variables. Dhan minute bars are the unlock (W9) |
| L7 exit | trim 10–15% at +3–5R to "finance the stop", trail 85% on a daily close below the 9 EMA (fast) / 21 EMA (steady) | add as exit variant X-LUK in R3; the earlier 1/3 at +1.2R cuts the tail |
| L7 sizing | 0.3% normal, 0.15–0.25% in cold streaks, 1–1.5% only on rare A+ trades; open risk ≤ 2.5% even at 300% gross | dynamic size from **own streak**. Compare with the owner's ULTRA_HIGH profile (2%/12%); the profile choice stays the owner's |
| L7→state | regime flip from (1) own consecutive stop-outs and (2) watchlist breadth (90/100 leaders look bad); no macro filter | **self-feedback regime**: a lane's last-N forward outcomes become a state variable. Test: does conditioning on a lane's trailing 10-trade result improve the next trades? |
| L3 | Dec-2025 chop: 74 trades, 12% win, −26.6% month; 46% were "random trades" | chop = trade less. Matches the owner's own leak (over-trading) → a daily trade cap tied to L3 state |
| tail | 10 of 461 trades = +220R of +300R; 305 full −1R stops; 33-loss streak | judge by payoff / top-5% share / CAGR, never median R (already in R2/R3) |
| short side | ~50% of his net R from shorts (weak bounce into declining EMAs; parabolic) | SatMaps is long-only (owner decision). Use as a **stand-aside / exit** signal on longs, not a lane |

**Article images (10, read via the fxtwitter mirror of x.com/Muninn/status/2117629160348668285):**

| Metric | Luk (461 stream campaigns, 2026) | Qullamaggie (905 breakouts and EPs) |
|---|---|---|
| Win rate | 19.3% (89 / 372). Kinfo verified: 20.4%, $4.2M net over 12 months. 2025 USIC: 22.2% over 940 trades | 24.6% |
| Median stop | 1.28% (1m/5m AVWAP) | 2.40% (daily candle low) |
| Avg winner / payoff | +10.4% / 8.0× (avg loss −1.3%) | +26.7% / 9.1× |
| Expectancy (my arithmetic: win × payoff − loss share) | 0.193 × 8.0 − 0.807 ≈ **+0.74R** | 0.246 × 9.1 − 0.754 ≈ **+1.49R** |
| Winner hold | 7–9 days (9 EMA trail) | multi-week (10-day SMA trail) |
| Losers | 0.5 days; 305 of 461 at a full −1R; 45.8% stopped on day 1 | — |
| Tail | 10 trades = +220.6R of +300.1R (73.5%); longest losing streak 33 | — |
| Book | 4–8 core positions at 20–30% each (35% cap), < 2.5% total open risk at 0.3% per trade | — |

Worked trades:
- **IONQ:** a breakout above 49.44 pulled back 7 days. He bought the 21 EMA + AVWAP reclaim at 49.35 (the *same price*) with a 2.0% stop and rode the 9 EMA to 73.65: +29.9% / +25R.
- **MRVL:** pullback reclaim; trimmed 15% at +3–5R; trailed 85% on 9 EMA closes: +57% / +25R.
- **SNDK short:** weak 4-day bounce into the declining 9/21 EMA; covered into a −29.5% flush.
- **GME:** 1-minute opening-range breakout with a 3% stop; half out at +12R, the rest at +54R.
- The cover image is decorative.

**The single biggest gap these images expose (Certain arithmetic):**
- Their payoff ratios are 8–9×. Ours are 2.2–2.5× (IPO base +0.20R at payoff 2.5; seasoned breakout payoff 2.2).
- Win rates are similar (≈ 20–37%). The difference is the **risk denominator** (a 1.3–2.4% stop vs our structure stops up to 15%) plus **holding the winner on a fast-MA close**.
- The same price move gives 3–6× more R. So stop placement and the exit ladder are the leverage, not entry selection alone.
- R3 must add a **tight-stop variant** for every family: stop at the reclaim/trigger bar's low (≈ 1 ADR), with X-LUK exits. It must also report results in % of equity at a fixed 0.3–0.5% risk, alongside R.
- Daily bars over-state the stop-outs of an intraday-entry method, so this is a lower bound until Dhan minute bars exist.

## 4b. Owner architecture source: "Polymorphic Trading Engine Architecture" (docx, 1 Nov), filed by layer
- **Source:** `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md`. Every docx paragraph is present in it (checked 5 Nov: 257/257).
- **Item ledger:** `design/POLYMORPHIC_DOC_ITEM_LEDGER_2026-11-01.md` (256 items, as of 1 Nov).
- **Integration plan:** `design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md`.
- This is the **backbone blueprint**: a polymorphic research-desk state machine that routes each stock to one of four teacher engines by market state and stock character.
- Most components now exist in product code. The research engine (R2/R3) must **reuse and test them**, not rebuild a parallel feature set.

| Layer | Doc component | In code (5 Nov grep) | What R3 tests |
|---|---|---|---|
| L2 | FII/DII protocol: ±₹1,500 cr = noise; > +₹1,500 cr streak + DII convergence = prioritise top-3 rotating sectors; **DII Contrarian Cushion** (FII sell, DII > ₹1,200 cr buy) → half size, U&R in DII favourites; VIX ≥ 18–20 / expiry-week veto | fiidii feed (thin) | as axes only (owner doc: macro out of triggers). The "DII cushion" = H1 absorption |
| L3 | Regime router: Hurst H (τ 2–20) + mean pairwise correlation ρ̄ + VIX 18/25 + Nifty vs 200 SMA/21 EMA. The doc itself says **Hurst is secondary only** (the linear-drift paradox) and to **start with 2 modes** | `market_state.py` (Hurst, correlation), `readings.py` (stock Hurst) | 2-mode router first; then H and ρ̄ terciles as extra state; does ρ̄ → 1 predict breakout failure? |
| L5 | Presence: Deliv_Z ≥ 2 + Ticket_Z ≥ 1.5 + DCR ≥ 0.70 + close > AVG_PRICE; acc/dist day delta; 50-day volume step-up ≥ 1.5; HV1/HVE/HVIPO; **wait for day 2** on delivery spikes | `footprint.py`, `structure.py`, `registry.py` | presence as an L5 axis on every family; day-1 vs day-2 entry |
| L5 | Freshness: Stage-2 base count (bases 1–2 ×1.25, 3 ×0.75, 4+ veto); first MA touch best; RS new high before price; "Beach Ball" (beats Nifty 500 on ≥ 60% of correction days) | `stage.py` (base_count) | base number and touch count as axes; A4 resilience |
| L6 | Four teachers: **Manas** (SVRO, 20/50 EMA VDU pullback, volatility-scaled size) · **Umang** (MBI-EM breadth gate, EP/PEAD, recursions and spurts) · **Sakata/Dalton** (San-po with delivery contraction, flush-and-reclaim, Oops, 3-to-1; Dalton's 94% is from one 1986–87 US T-bond sample, unverified for NSE) · **Chhirag** (mother-child nesting, depth-to-duration, VCP T1 > T2 > T3, 5-class IPO taxonomy, bottom-carving > 40% veto) | `teachers/`, `build_ipo.classify_ipo_base` | per-teacher lanes; **IPO SHALLOW_NARROW already PROMISING in both states** (SEL_VS_RANDOM). This confirms the doc's taxonomy |
| L7 exits | Kalman level/velocity trail with **gap re-initialisation to AVG_PRICE**; per-stock MA respect (R11) first; regime-dependent exits (EXPANDING: hold to +2.5–3R, trail 21 EMA; CHOP: harvest 33–50% at +1–1.5R, breakeven) | `kalman.py`, `archetypes.py` (ma_respect), `polykit/exits.py` | **three-way exit test:** doc chop-harvest vs Luk trim-15%/trail-85% vs owner rule of thirds, by state |
| L7 sizing | Non-ergodic: RC_t = RC_0 + YTD P&L; quarter-Kelly with win-rate haircut ×0.85 and payoff ×0.75; Cold/Hot from the last 5 trades; Type I/II/III fusion only after ≥ 100 live trades; gap buffer 10–20%; theme cap 10% | `tools/lab_overlays.py` (risk capital), survival scaler | portfolio sim: RC_t + Cold/Hot vs flat. The doc's 0.5% flat risk **conflicts with owner ULTRA_HIGH 2%**; the owner's decision stands, and the doc's version is reported as the comparison |
| Method | **Residual alpha:** regress strategy returns on Nifty + momentum factor; α ≤ 0 means the setup adds nothing over passive momentum. **Sample-starvation:** 108 buckets would leave 5–15 trades/yr per cell; ~380 trades are needed to tell 55% from 50%. **Five single-variable ablation sprints** (exits → entry/R-floor → 2-state regime → presence + IPO taxonomy → sizing) | `polykit/factors.py` | residual-α column for every family. State-vector cells are limited to pre-registered 1-way + top 2-way with shrinkage (this guards §6 against the doc's starvation trap) |

The three-way exit disagreement is the doc vs Luk vs the owner's U&R doc. The test decides by state; none of the three is chosen in advance.

## 5. Today's holistic read → what the tool should favour (hypotheses, to be confirmed by R3 + forward paper)
1. **State:**
   - L0/L1 easing at the margin;
   - L2 FII short-covering phase from an extreme, DII supplying into it;
   - L3 narrow large-cap rally with small caps lagging and VIX rising: chop for small/mid.
2. **Favour:**
   - liquid large/upper-mid pullback reclaims (A1, Luk-style 9/21 EMA + AVWAP) in sectors FIIs are re-entering (index heavyweights, financials);
   - washouts in strong names (A2);
   - dEP 8–12% in liquid names (A3);
   - IPO bases **only** with L5 sponsorship (FPI+MF QoQ up or an MF/Ins block buyer), avoiding d150–250 in chop.
3. **De-emphasise:** small-cap base breakouts (no sponsor: small-cap funds raising cash) and breakout chasing generally.
4. **Size:** dynamic by own-lane feedback, within the owner's chosen profile.

## 6. How every study now runs (replaces ad hoc axes)
- Every R3 family row is stamped with the full §2 vector.
- Results are reported:
  - pooled;
  - by each layer's state, with shrinkage;
  - by the top 2-way interactions, with BH-FDR.
- The deliverable per family is **"in which states does this pay, and how much"**, not "edge yes/no".
- New references get filed into §3/§4 by layer; nothing restarts the frame.
