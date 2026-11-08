# Author "Page 2: EOD Graded Funnel & Teacher Screener" → beginner version

Source: owner-pasted author wireframe, 2026-11-08. Verdict: the structure is right for us (graded scores instead of cliff gates, verdict words instead of REJECTED, a per-row "why" inspector, the A/B rescue cohort). The surface is a quant console: L0–L7 vectors, `DVWAP120`, `PROMISING-IN-STATE (+0.68 ADR @ D20, n=183)`, `Shock_Mcap`, `TLR 2d <ATR10`. Below, every cell is kept and re-expressed. No new screen: the row ledger lands on **SETUPS** (the entry step, "which setups are ready") and the candidate presence chips on **COMMAND** (the unusual step); the Markov header joins the shared state card.

Data status (Certain): most of this page is **parked research**. FUNNEL_GRADED and PRESENCE_DVWAP120 (P3 brief) are not built; REG30 order drift has its archive and extractor but no study; the Markov hold probabilities exist only in the regime study, not as a nightly feed. The screens therefore render the layout now with today's data (presence rows, setups, teacher lanes) and plain "not computed yet" sentences where a column has no feed. No invented numbers.

## 1. Header and decision strip

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `SATMAPS RESEARCH DESK v2.6 [PAGE 2 …] [ASOF …]` | nav as is; `6 Nov · close` | — | — |
| `DECISION STRIP (Context, Not a Trigger): Choppy-Recovery tape; Large-cap led (+6.0% spread), Small-caps selective.` | state card hero: **"Market is recovering but choppy. Big companies are leading (+6 points); be selective with small ones."** | the strip string | have (market_state, cap spread) |
| `Markov Persistence: State=CHOPPY_RECOVERY \| P(Holds 5d/10d/20d) = 74%/52%/28% (Median Run: 11d)` | one line under the hero: **"This mood usually lasts about 11 days: 3 in 4 odds it holds a week, 1 in 4 that it holds a month."** + a small 3-dot decay strip (week · fortnight · month, dot fill = probability) | the three probabilities, the state id, N of past runs | parked (regime study only) → "how long this mood usually lasts: not computed nightly yet" |

## 2. Funnel pipeline and A/B tracker → "HOW THE LIST WAS MADE" (SETUPS, one row under the hero)

| author | beginner version | visual | hover keeps | data |
|---|---|---|---|---|
| Raw NSE Universe 2,867 → Hard Fillability Booleans (EQ series, non-circuit, cap-tier ADV ≥ 5/15/30 Cr) 1,140 | **"2,867 stocks on NSE → 1,140 you could actually buy and sell (normal series, not frozen at a price limit, enough daily trading)"** | a three-step funnel bar (2,867 → 1,140 → 15) with the counts on the bars | the three rules with thresholds per size tier | have for the counts (setups funnel); tier thresholds exist |
| MODE: FUNNEL_GRADED (Active A/B); Legacy Boolean Survivors 9; Graded Top-15 Finalists 15 (6 Rescued) | **"Old rules would have kept 9 names; the new scoring keeps 15, of which 6 the old rules would have missed."** | funnel's last step split into two colours (old-rules 9 · rescued 6) | A/B mode name, paper-trade cohort link | parked (FUNNEL_GRADED) → today: show "old rules: 9 names" only, with "graded scoring: not live yet" |

## 3. Teacher lanes and verdicts → "WHICH SETUP TYPES WORK IN THIS MARKET" (SETUPS, the panel that already exists, re-voiced)

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `[CHHIRAG IPO 5-CLASS (4)] SHALLOW_NARROW: PROMISING-IN-STATE (+0.68 ADR @ D20, n=183)` | row: **New listings resting in a tight base · 4 tonight · Working so far** (pill) | "In choppy markets these moved +0.68 of a normal day more than random picks over a month, in 183 cases. Not live-tested." + raw string | have (evidence_cells) |
| `[UMANG EP & AOI (4)] EP GAP 8-12% (CHOPPY): PROMISING-IN-STATE (+3.9% @ D20, 59%W, n=63)` | **Jumped 8–12% on results · 4 tonight · Working so far** | "+3.9% median after a month; 59 of 100 ended up; 63 cases" | have |
| `[SAKATA / HOMMA STAGE-2 (3)] STAGE-2 PIVOT (EXPANDING): PROMISING-IN-STATE (+0.55 ADR @ D20, n=561)` | **Breakout from a long base (needs an expanding market) · 3 tonight · Working so far** | numbers + "only counts when the market is expanding" | have |
| `[MANAS PULLBACK / SS (2)] Multi-State: UNPROVEN` | **Strong stock pulled back to its average · 2 tonight · Not enough proof yet** | which states tested | have |
| `[REG 30 ORDER DRIFT (2)] Ex-Nifty 500 PDF Stream … [STAGE-1 TEST LANE]` | **Won a big order (smaller companies) · 2 tonight · Being tested** | "Order wins filed under Reg 30 by companies outside the Nifty 500; stage-1 test lane" | parked (study not run) → row shows "Being tested · list not live yet" |
| "No Hard 'REJECTED' Gates — Forward Paper Judge" | one sentence under the panel: **"Nothing here is ever rejected for good; paper trades going forward decide."** | — | — |

## 4. The top-15 ledger → "READY TONIGHT" rows (SETUPS desk cards + COMMAND rows)

Each author column becomes a cell a beginner reads in one glance; the technical lives in hover. One row = one card at desk width, or one table row at list width.

| author column | beginner cell | visual | hover keeps | data |
|---|---|---|---|---|
| SYMBOL (Series) `JYOTICNC (EQ-Mid)` | **JYOTICNC** · mid-size | name + size word | series code, cap tier rule | have |
| SCORE 0–100 `91.4` | **"Strong candidate"** (≥ 85) / "Good" / "Watch" | one short bar 0–100 with the number at its end | formula weights (25/25/30/20) | parked (graded score) → today: the existing gate count ("passes 4 of 4") renders instead |
| TEACHER & SUBTYPE `CHHIRAG_IPO SHALLOW_NARROW` | **"New listing resting in a shallow, tight base"** (the lane's plain name) | lane icon/label | teacher id, subtype id | have (archetype labels) |
| LANE VERDICT `PROMISING-IN-STATE` | **Working so far** pill | pill | evidence sentence + raw string | have |
| DVWAP120 CHIP `STEALTH_ACCUM (+1.2% vs Cost, DelivZ +2.45)` | **"Big buyers paid about ₹… on average over 6 months; price is 1.2% above that, and far more shares than usual changed hands (quiet accumulation)"** | a tiny ruler: cost line with today's dot above/below it, plus a "shares changed hands" tick | chip id, DVWAP120 value, delivery z | parked (PRESENCE_DVWAP120) → today: the presence exception bar (10 signs) renders; DVWAP line "not computed yet" |
| BASE (25%) `0.92 · UpBase · RS: 93` | **Base: strong** (bar) · "rising base, stronger than 93 of 100 stocks" | sub-score bar 1 of 4 | base type id, RS value | partial (RS have; base score parked) |
| NATURE (25%) `0.88 · Lin/Th · 0 Cuts` | **Mover: clean** (bar) · "moves in straight lines, never broke its base" | sub-score bar 2 of 4 | linearity %, thrust bars, pivot cuts | partial (R3D axes computed in research; no feed) |
| READY (30%) `0.94 · 15%×11d · LowTC` | **Ready: yes** (bar) · "15% deep, 11 days of rest, no rush" | sub-score bar 3 of 4 | depth, duration, time-compression flag | partial |
| A/B COHORT `BOTH / RESCUED [A/B] (Failed legacy <=28% cliff)` | chip **"old rules agree"** or **"old rules would have missed this"** with the one-line reason ("base 29% deep, old limit was 28%") | chip | cohort id, failed rule | parked |
| REG30 cell `(Rs 244Cr / 18m) · Shock 24%S` | **"Won a ₹244 cr order over 18 months, about a quarter of a year's sales"** | small chip under the name | market-cap shock, sales shock formula | parked |

## 5. Row inspector → the card's "Why" drawer (unchanged data, plain headings)

| author | beginner heading + sentence | hover keeps |
|---|---|---|
| `L0-L7 STAMP: L0:Neutral \| L1:VIX_Quiet \| L2:DII_Absorb \| L3:Choppy_Rec \| L4:CapGoods_Lead \| L5:FPI_QoQ_Up \| L6:Cheat` | **The backdrop:** "World: neutral · Nerves: calm · Domestic funds buying · Market: choppy-recovering · Capital goods leading · Foreign holdings rising · Pattern: cheat entry" — one sentence, seven short phrases | the L0–L7 ids |
| BASE STRENGTH (0.85): Up-Base above prior weekly box; RS 91 (20d slope +8.4); right-side VDU 0.54× | **Base: strong (0.85).** "Resting above its last weekly range; stronger than 91 of 100 stocks and gaining; trading dried to half its normal on the right side (sellers gone)." | the raw clause |
| STOCK NATURE (0.84): Linearity 81% closes > 20EMA; 4 thrust bars; 0 pivot cuts; 1 gap-down | **Mover: clean (0.84).** "Closed above its 20-day line 81% of the time; four big up days in its history; never broke a base; one gap down." | raw |
| READINESS (0.89): 29.0% depth (failed legacy ≤28% by 1%), right-side Mid-Cheat, 5d Range/ATR10 = 0.62, low time-compression risk | **Ready (0.89).** "29% deep (the old rule stopped at 28%), but it built a tight entry pocket on the right side; the last 5 days are calm (0.62 of a normal range); not rushed." | raw |
| PRESENCE & RR (0.88): Close +3.8% above DVWAP120 (₹412.50); Pivot ₹428.00 (0.9%); Target 5R = ₹518.00 | **Big buyers and the trade (0.88).** "Price is 3.8% above what big buyers paid on average (₹412.50). Buy point ₹428 (0.9% away). If it works, 5× the risk is ₹518." | raw |

## 6. Where it lands

- **Shared state card**: adds the "how long this mood usually lasts" line (parked → sentence) and the large-vs-small lead phrase.
- **SETUPS** (entry): hero sentence + funnel bar (§2) + "which setup types work in this market" re-voiced (§3) + the ready rows as cards with four sub-score bars, verdict pill, big-buyers ruler, A/B chip, order-win chip (§4) + each card's "Why" drawer (§5). The existing SETUPS sections 2–9 keep their data in drawers below.
- **COMMAND** (unusual): rows get the same cell vocabulary (big-buyers ruler replaces the raw tier word where DVWAP exists; the 10-sign exception bar stays).
- **Executors**: these rows go into the SETUPS and COMMAND briefs; columns whose feed is parked render the plain "not computed yet" sentence and nothing else.

## 7. Author claims kept out of body text

1. "Statistically …" phrasing and any number without an n on hover.
2. Score weights (25/25/30/20) and thresholds (≥ 85 = strong, 28% cliff): hover + `feature_registry.json` as UNTESTED before they ship.
3. "REJECTED" never appears; rescued names are "old rules would have missed this", not "rescued".
