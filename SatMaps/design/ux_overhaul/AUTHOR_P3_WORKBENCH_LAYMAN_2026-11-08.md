# Author "Page 3: Single-Stock Workbench" → beginner version

Source: owner-pasted author wireframe, 2026-11-08. Verdict: this is the right screen to get right first among the drawers: it is the one opened with money about to move. Adopt the five parts (chart card, catalyst context, entry ladder, exit comparator, sizing + pre-trade checklist). Replace the surface: no `L0-L7 VECTOR` line, no `GARCH(1,1)`, `Deliv_Z`, `OLS Residual Alpha`, `W2.14` ids in body text. It lands on the existing **stock card** (StockOverlay / EdgeStockDrawer, opened from any row on TONIGHT, COMMAND, SETUPS, TODAY, MAP) as a full-height drawer, not a new tab.

Reading order (fixed; a beginner reads top to bottom and stops when they have enough):
1. **Verdict sentence** (24 px): what this stock is, what to do, by when.
2. **The chart** with four labelled lines in words.
3. **The four numbers** (big type, these stay numbers): buy at · wrong below · how many shares · first sell point.
4. **How to sell** (four exit styles, in markets like this one).
5. **Before 9:15: five questions** (the ex-ante gate).
6. **Why** drawers: backdrop, catalyst, base geometry, footprint, raw stats.

Data status (Certain unless marked): charts exist (Chartforge bridge, daily; weekly derived); entry/stop/size from the current DR plan exist for names with a plan; IPO clocks partial (`build_ipo`); DVWAP120, graded sub-scores, R3 exit comparator per stock, Markov hold odds, GARCH buffer, Reg 30 chip: parked research (render "not computed yet" sentences, never placeholders). Dhan order staging: owner decision + re-auth; the button renders as **"Copy the order plan"** until then.

## 1. Header strip

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `[PAGE 3: SINGLE-STOCK WORKBENCH — QUADFUTR (EQ)] [PLAN LOCK: PRE-09:15 IST]` | **QUADFUTR** · small company · "Plan locks at 9:15 tomorrow" (countdown word: "tonight" / "before open") | series, cap tier | have |
| `L0-L7 VECTOR: L0:US10Y_Ease \| L1:VIX_15.4 \| …` | one line, 14 px: **"Backdrop: rates easing · nerves calm · domestic funds buying · market choppy-recovering · capital goods leading · foreign holdings rising · pattern: cheat entry"** | L0–L7 ids and values | partial (L0–L5 have; L6/L7 parked) |
| `STATE PERSISTENCE (Markov) … \| PCA PC1 Share: 31.4%` | the shared state-card sentence (see Page 1/2 translations): "This mood usually lasts ~11 days… Stocks are moving on their own." | probabilities, PC1 share | parked → sentence "not computed nightly yet" |

## 2. The chart card (three panes → one chart, three labelled layers)

| author | beginner version | hover keeps | data |
|---|---|---|---|
| PANE 1 weekly: prior weekly base, current up-base, 30W SMA rising, RS line NEW HIGH, "Area of Interest: UP_BASE (Low Overhead Supply)" | **Weekly view** (toggle Weekly / Daily, default Daily with a weekly thumbnail): base boxes drawn and labelled **"earlier rest"** and **"current rest (rising)"**; the long average line labelled **"long-term trend: rising"**; a badge **"strength made a new high before price did"**; caption **"Few trapped sellers above"** | 30-week SMA, RS line, rsBefore flag, UP_BASE id | have (chartforge daily; weekly derived; RS have) |
| PANE 2 daily: Left-Side High Breakout ₹462, Mid-Cheat ₹428, 21 EMA respected 84% in 250d, DVWAP120 ₹412.50, structural stop ₹409.65 | **Daily view** with four horizontal lines, each labelled in words at the right edge: **"old high ₹462 (wide entry)"**, **"buy point ₹428 (tight entry, active)"**, **"its respected average ₹414 (held 84% of days)"**, **"what big buyers paid ₹412.50"**, and a shaded floor **"wrong below ₹409.65"** | EMA period, respect %, DVWAP120 definition, stop construction (cheat low − buffer) | entry/stop have (plan); DVWAP120 parked → line omitted with hover note "big-buyer cost: not computed yet" |
| PANE 3: HV1 volume, right-side red VDU 0.54×, Deliv_Z +2.35 (69%), Ticket_Z +1.85, GARCH vol 1.38%, dry-up 0.61 | **Under the chart, one strip**: volume bars with the quiet right side shaded and a label **"trading dried up: half its normal"**; two chips **"69% of shares actually changed hands (far above usual)"** and **"block-sized trades: above usual"**; one word **"calm"** for jumpiness | HV1 label, VDU ratio, delivery z, ticket z, GARCH σ, dry-up ratio | volume/delivery have (bhavcopy); GARCH parked |

## 3. Catalyst and IPO context → "WHY NOW" card (right of the chart)

| author | beginner version | hover keeps | data |
|---|---|---|---|
| Clocks: Listing 58d / Traded 41d / Base 24d; Low→RHS 18 sessions; Time-compression LOW | **three small clocks** labelled **"listed 58 days ago · traded freely 41 · resting 24"** + sentence **"Took 18 days to climb back from its low: not a V-shape, that is good"** | clock definitions, circuit-lock exclusion, time-compression rule | partial (build_ipo clocks; recovery sessions parked) |
| Taxonomy: DEEP_WIDE (29.0% × 5 weeks) | **"Rest shape: deep and wide (29% deep, 5 weeks)"** with a tiny depth×duration dot on a 2-axis box | class id, thresholds | have (IPO axes) |
| Demand: Sub 42× / OFS 18% / Crowding NORMAL | **"IPO was 42× oversubscribed · 18% was existing holders selling · not crowded"** | fields | partial (subscription feed) |
| Reg 30 Catalyst ₹185 Cr (16m); Shock_Mcap 14.2%; Shock_Sales_Ann 21.8% | **"Won a ₹185 cr order over 16 months: about 14% of the company's value, about 22% of a year's sales"** | formulas, filing link | parked (REG30 study) → omitted unless a filing row exists |

## 4. Entry hierarchy → "THE FOUR NUMBERS" (big type; these stay numbers)

```
BUY AT  ₹428.00  (tight entry, needs a strong open)      WRONG BELOW  ₹409.65  (−4.3%)
HOW MANY  584 shares  (₹2.5 L, 1.2% of the account at risk)   FIRST SELL POINT  ₹518  (5× the risk)
Do not chase above ₹434.40.
```

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `[ ] Left-Side High Breakout ₹462 (Wide)` / `[x] Mid-Cheat + Strong Start ₹428 (Active)` | radio **"tight entry ₹428 (active) · wide entry ₹462"**; "Strong Start" → **"only if it opens strong"** | ladder ids (Low/Mid cheat, RHS tight, LSH breakout), Strong Start rule | have (plan trigger) |
| Prior Close ₹424.20 / Prior High ₹427.80 / Max Chase ₹434.40 (R47) | **"Closed ₹424.20 · yesterday's high ₹427.80 · do not chase above ₹434.40"** | R47 cap rule | have |
| 5d Range/ATR10 0.62 (Optimal Inverted-U); Pre-Pivot EMA20 slope −0.4% (No Wedge) | one line **"Last 5 days calm (0.62 of a normal range) · no rising wedge"** | the two values and the inverted-U band | partial (R3D axes research) → "not computed nightly yet" |

## 5. Exit comparator → "HOW TO SELL, IN MARKETS LIKE THIS ONE"

Four rows, two bars each, one pill. The table columns (N/Neff, EXP R, PAYOFF, TOP-5% SHARE, RESID α) stay in hover.

| author row | beginner row | hover keeps | data |
|---|---|---|---|
| `CHOP_HARVEST_1R_BE: 142(98), +0.18R, 2.35×, 38%, +12 bps, WEAK-IN-STATE (Chokes R)` | **"Take a third early, move stop to cost"** · bar "kept ₹0.18 per ₹1 risked" · bar "big winners 38% of the gains" · pill **Not enough proof yet** · note "cuts winners short in choppy markets" | the rule text, n 142 (98 effective), payoff 2.35×, residual α | parked (R3c comparator per stock) |
| `MANAS_DUAL_TRAIL_20_10_5: +0.54R, 5.80×, 64%, PROMISING-IN-STATE` (selected) | **"Ride it along the 20-day line, sell part on a vertical run"** (recommended, selected) · bars 0.54 / 64% · pill **Working so far** | rule text | parked |
| `SAKATA_CHHIRAG_DERISK_4R: +0.49R, 5.45×, 61%` | **"Cut half on a weak first day; bank a quarter at 4× the risk"** · bars · pill Working so far | rule text | parked |
| `PRYZBY_LUK_R81_TRAIL: +0.44R, 5.10×, 58%` | **"Wait to protect cost until 2.5× the risk; trail the respected average"** · bars · pill Working so far | rule text | parked |
| caption | **"Measured on 142 past trades in choppy markets; nothing here is proven live yet."** | N, state | — |

Until the comparator feed exists, this block renders the current plan's exit rule in one sentence (from `exit_policy.primary`) and the line "comparison of selling styles: not computed yet".

## 6. Sizing and the pre-trade gate → "HOW MANY, AND FIVE QUESTIONS BEFORE 9:15"

| author | beginner version | hover keeps | data |
|---|---|---|---|
| `OWNER ULTRA_HIGH (2.0% Risk \| 12% Heat \| Max 8 Pos) Qty 973 → capped 25% = 584; Actual risk 1.20%; Open heat 6.4%/12%` | **"Your profile (aggressive): 584 shares. Rule would allow 973, capped at a quarter of the account per stock. This trade risks 1.2% (₹12,000). Open risk after it: 6.4% of a 12% limit."** + a heat bar 0–12% with the new position stacked in | profile numbers, the 25% notional cap, heat math | partial (profiles in risk.json; cap rule) |
| `STANDARD_1PCT 486 sh / SHADOW_0_5PCT 243 sh` | two grey rows **"normal profile: 486 · cautious: 243"** (shadow, not selectable) | — | have |
| GARCH buffer 1.12× ₹20.55/sh; shaded stop ₹409.65; 5% ADV cap 18,500 sh | **"Stop given 12% extra room for today's jumpiness · liquidity allows up to 18,500 shares"** | buffer rule | partial |
| 1. Objective Mode [HYBRID] | **Q1. What kind of trade is this?** (quick 3-day move / a long hold / start quick, hold if it works) | Chhirag manual terms | have (journal fields to add) |
| 2. Thesis & Setup | **Q2. In one line, why this stock, why now?** | — | have |
| 3. Constrained counterparty (W1.10/W4.02) | **Q3. Who is forced to buy from or sell to you?** (e.g. "funds must rebuy after the order win") | Wright ids | not built |
| 4. Pre-mortem failure mode (W2.14/W6.17) | **Q4. If this fails, what will it have looked like?** | ids | not built |
| 5. Bundled risk audit (W5.29): earnings in 2d? series EQ? correlated theme ≤ 10%? | **Q5. Three checks** auto-filled: results in the next 2 days? · normal series? · already have 10%+ in this theme? | ids | have (results feed, series, theme exposure) |
| `[STATUS: ALL 5 EX-ANTE FIELDS VERIFIED AT 08:42]` `[STAGE DHAN LIMIT SNIPE + GTT STOP ORDER FOR 09:15]` | **"5 of 5 answered at 08:42"** → button **"Copy the order plan"** (entry, stop, qty, GTT text). A **"Send to Dhan"** button exists only after the owner approves auto-staging and Dhan is re-authorised; it is never auto-pressed. | — | owner decision |

## 7. Where it lands

- **Stock card** (StockOverlay / EdgeStockDrawer): parts 1–6 in that order, one scroll, each part a labelled band; parts 5–6 collapse when no plan exists (watch-only names show parts 1–3 + "no buy plan tonight").
- **Chart**: Chartforge daily bars through the existing bridge; weekly thumbnail derived; labels drawn by the card, not by Chartforge.
- **Executors**: the stock-card brief (after SETUPS) carries this file; parked columns render sentences, never placeholders; the "Send to Dhan" control is not built in this wave.

## 8. Kept out of body text

Rule ids (R47, R81, W2.14), model names (GARCH(1,1), OLS), z-scores, Neff, residual alpha, and every threshold: hover and registry only.
