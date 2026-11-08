# SatMaps Quantitative Edge & 2–3 Day Burst Upgrade Specification

Attribution-ID: attr-satmaps-quant-edge-upgrade-spec-20261026-001
Attribution-ID: attr-satmaps-mtf-ema50-microstructure-spec-20261031-001
Attribution-ID: attr-satmaps-100k-pa-laws-spec-20261031-002
Date: `2026-10-26`
Companion to: [`LIVE_AUDIT_BACKLOG_2026-10-26.md`](./LIVE_AUDIT_BACKLOG_2026-10-26.md) (`attr-satmaps-combined-reviews-20261026-003`)
Target modules: `web/tools/footprint.py`, `web/tools/features.py`, `web/tools/rs_quality.py`, `web/tools/jlaw_edges.py`, `web/tools/theme_tells.py`, `web/tools/in_play.py`, `web/tools/regime.py`, `web/tools/snipes.py`, `web/tools/archetypes.py`, `web/tools/factor_ic.py`, `web/tools/study_jlaw.py`

---

## Executive Summary (`Certain`)

SatMaps already computes **~45 institutional, microstructure, and behavioral datapoints** across `footprint.py`, `features.py`, `rs_quality.py`, `jlaw_edges.py`, `theme_tells.py`, and `in_play.py` — **but `snipes.py` and `archetypes.py` currently use only ~5 of them to select and rank setups.**

This specification defines a **7-Part Quantitative Upgrade** that:
1. **Activates the unused high-signal datapoints already on disk** (`rsFp`, `ddr20Excess`, `supportConfluence`, `medianBurstDays`, `followThroughRate`).
2. **Upgrades single-day Bhavcopy footprint into a 10-day Silent Accumulation Score (`SAS10`)** and specifies the exact intraday (Dhan 15m) and F&O basis extensions.
3. **Implements a Kaufman Efficiency Ratio (`Market_ER15`) Regime Switch** paired with **Connors `RSI(2)` / Varadi Asymmetric Stretch / Bandy Limit-Order Absorption** and **Delayed PEAD (`dEP`)** to generate long-only alpha in choppy and bear markets.
4. **Adds a Clean Daily Top Movers + Catalyst Attribution + $T-1$ Hindcast Engine** (filtering out operator/circular-traded junk via Raju & Krishnan MDVT + trade-count sanity).
5. **Replaces lagging 10-day theme tags with Next-Day Green Ignition Signatures** (`Theme_LS_Breadth`, `Leader-First Handshake`) and **2–3 Day Burst Entry/Exit Rules** across `LP/U&R`, `EP/dEP`, and `IPO` bases.
6. **Integrates 5 Proven Quantitative Factors from Academic & Practitioner Literature** (**Clenow $\text{Slope} \times R^2$**, **Gray & Vogel Frog-in-the-Pan `FIP`**, **Ansari `IVOL` & `MAX20` Lottery Penalty**, **Connors `RSI(2)`**, and **López de Prado Triple-Barrier Evaluation**).

---

## Part 1 — Immediate Edge Upgrades Using Existing Datapoints on Disk (`Zero New Feeds`)

### 1.1 Replace Raw `RS63` With Institutional-Footprint RS (`rsFp` & `FRESH_EARNED`)
- **Current gap (`Certain`):** [`snipes.py:44`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/snipes.py#L44) gates on raw `RS63 >= 70`. Raw 63-day return percentile cannot distinguish between steady institutional accumulation (`FRESH_EARNED`) and a 1-day retail/news spike (`BORROWED`) or topping distribution (`SPENT`).
- **Existing datapoint (`rs_quality.py:66-149`):**
  - `rsFp`: Share of 63-session excess return earned specifically on `ACCUMULATION` and `ABSORPTION` days:
    $$\text{RS}_{\text{fp}} = \frac{\sum_{t \in \text{ACC} \cup \text{ABS}} (r_{i,t} - r_{m,t})}{\sum_{t=1}^{63} (r_{i,t} - r_{m,t})}$$
  - `rsCons`: Share of the last 13 five-session blocks that beat the market median (`k / 13`).
  - `state`: `FRESH_EARNED` (`RS63 >= 70`, `stretch_pct < 80`, `rsFp >= 0.50`, `pullback >= 1.0 ADR`) vs `BORROWED` (`rsFp < 0.30`, `betaUp >= 1.3`) vs `SPENT` (`stretch_pct >= 80` + recent `DISTRIBUTION`).
- **Actionable Wiring (`snipes.py` & `archetypes.py`):**
  - Hard-reject `state == 'SPENT'` and `state == 'BORROWED'` from top snipe slots.
  - Require `rsFp >= 0.45` (or `rsCons >= 8/13`) for `LEADER_PULLBACK` and `UR_PULLBACK`.

### 1.2 Promote Down-Day Resilience (`ddr20Excess` & `ddr20Dcr`) to a Primary Chop Gate
- **Current gap (`Certain`):** [`features.py:115-128`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/features.py#L115-L128) computes `ddr20Excess` (mean stock excess return on the last 20 sessions where market median return $< -0.5\%$) and `ddr20Dcr` (mean Daily Closing Range on those red market days), but it is only displayed inside Layer 2 (`StockCharacter.tsx`).
- **Why it matters:** This is the exact quantitative measure of **"Relative Strength Coiled Spring Divergence"** — stocks where institutions absorb supply on red index days.
- **Actionable Wiring:**
  - In `snipes.py` and `archetypes.py` (`UR_PULLBACK`, `TIGHT_PIVOT`), require `ddr20Excess > +0.25%` and `ddr20Dcr >= 0.48` whenever market regime is `FLUSH`, `RECOVERY`, or `CHOP`.
  - Include `-ddr20Excess` in `rank_key` so stocks that hold up best on red market days surface at `#1–#4`.

### 1.3 Enforce Multi-Floor Support Confluence (`supportConfluence >= 3`) + Red-Day Volume Dry-Up (`vduOk`)
- **Current gap (`Certain`):** [`jlaw_edges.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/jlaw_edges.py) computes `supportConfluence` (`0..6` overlapping floors: `EMA21`, `SMA50`, `20-week MA`, `weekly pivot low`, `AVWAP_base_low`, `prior breakout top`), and [`features.py:192`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/features.py#L192) computes `pullbackVdu` (median red-day volume during pullback / 50d median volume $\le 0.65$). Neither is used to filter or rank `snipes.py` or `archetypes.py`.
- **Empirical backing (`dryrun.json`):** Requiring `confluence >= 3` narrows `44,985` raw setups (2021–2026) down to the top **11.7%** (`5,248` events) where multiple institutional timeframe anchors intersect.
- **Actionable Wiring:**
  - Join `jlaw_edges.json` and `features.json` into `snipes.py` and `archetypes.py`.
  - Demote pullbacks with `supportConfluence < 2` or `pullbackVdu > 1.0` (heavy red-day selling volume, like `SKYGOLD` at `2.09x`).

### 1.4 Dynamic Per-Stock Time-Stop & Profit Horizon via `medianBurstDays`
- **Current gap (`Certain`):** `snipes.py` applies a static `3-session` time-stop and uniform exit plan to every stock, ignoring [`features.py:230-265`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/features.py#L230-L265) (`medianBurstDays`) and [`theme_tells.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/theme_tells.py) (`exitMode`).
- **Actionable Wiring:**
  - Set each setup's target hold window to `min(medianBurstDays, 3)` when `theme_tells.exitMode == 'FAST'` (or in `CHOP`), and `medianBurstDays` (`5–10d`) when `theme_tells.exitMode == 'LET_RUN'` and `Market_ER15 >= 0.35`.

---

## Part 2 — Spotting Institutional Footprints & Multi-Day Silent Accumulation (`SAS10`)

### 2.1 Why NSE EOD Bhavcopy Is Uniquely Powerful (4 Microstructure Fields)
Unlike standard US/global OHLCV feeds, NSE EOD Bhavcopy provides **4 microstructure fields** that [`footprint.py:85-157`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/footprint.py#L85-L157) already normalizes over a 60-session rolling window:
1. **Demat Delivery Value Z-Score (`dvz`):** $\text{zscore}_{60}\big(\ln(\text{DELIV\_QTY} \times \text{AVG\_PRICE})\big)$ — measures capital committed to multi-day demat settlement.
2. **Speculative Intraday Value Z-Score (`svz`):** $\text{zscore}_{60}\big(\ln((\text{TTL\_TRD\_QNTY} - \text{DELIV\_QTY}) \times \text{AVG\_PRICE})\big)$ — measures day-trader/intraday churn.
3. **Average Ticket Size Z-Score (`tz`):** $\text{zscore}_{60}\big(\ln(\text{TURNOVER} / \text{NO\_OF\_TRADES})\big)$ — measures average Rupee order size per trade execution.
4. **Late-Session VWAP Lift (`LS`):** Because NSE `CLOSE_PRICE` is the **15:00–15:30 VWAP** while `AVG_PRICE` is the **09:15–15:30 full-day VWAP**:
   $$\text{LS}_t = \frac{(\text{CLOSE\_PRICE}_t - \text{AVG\_PRICE}_t) / \text{AVG\_PRICE}_t \times 100}{\text{ADR}_{20,t}}$$
   Positive `LS` proves that buyers pushed the final 30-minute institutional execution window above the day's average fill price.

### 2.2 New Metric: 10-Session Silent Accumulation Score (`SAS10` in `footprint.py` / `features.py`)
Single-day `ACCUMULATION` bars are visible to everyone because price jumps. **True silent accumulation** happens over **5 to 15 sessions inside a compressed range** while institutions execute passive TWAP/iceberg bids without lifting price (`|ret_adr| <= 0.6`).

Define **`SAS10`** (`0..100` score or `0..4` gate count over sessions $t-9 \dots t$):
1. **Gate 1 — Large Tickets in a Tight Coil (`Ticket Divergence`):**
   $$\text{mean}_{10}(\text{tz}) \ge +0.50 \quad \text{AND} \quad \frac{\max_{10}(H) - \min_{10}(L)}{C_t \times \text{ADR}_{20}} \le 2.2$$
   *(Average rupee value per trade is significantly above its 60d norm while the 10-day price box is tight.)*
2. **Gate 2 — Demat Delivery Dominating Speculative Churn (`Delivery Spread`):**
   $$\text{mean}_{10}(\text{dvz} - \text{svz}) \ge +0.60 \quad \text{AND} \quad \text{count}_{10}(\text{class} == \text{DISTRIBUTION}) == 0$$
3. **Gate 3 — Persistent Afternoon VWAP Accumulation (`Closing Lift`):**
   $$\text{count}_{10}(\text{LS} > +0.05) \ge 6 \quad \text{AND} \quad \text{mean}_{10}(\text{DCR}) \ge 0.55$$
   *(In at least 6 of the last 10 sessions, the 15:00–15:30 VWAP finished above the full-day VWAP.)*
4. **Gate 4 — Up/Down Volume Asymmetry (`Pocket Pivots & Dry-Up`):**
   $$\text{pocketPivot20} \ge 2 \quad \text{AND} \quad \text{pullbackVdu} \le 0.65$$

### 2.3 High-Value Extensions Above EOD Bhavcopy (Dhan API + NSE Free Feeds)
| Data Source | Specific Feed / Endpoint | New Feature & Why It Improves Institutional Detection |
|---|---|---|
| **1. Dhan API Intraday (`15m` candles)** | Dhan Historical Intraday API (`15m` OHLCV for liquid universe $\ge \text{₹10 Cr}$) | **Morning Retail vs. Afternoon Institutional Split (`RS_id`):** Compare cumulative return & volume in `09:15–09:45` (retail gap/panic window) vs `14:00–15:30` (MF/PMS/FPI desk execution window). Stocks sold in the first 30m on light volume and bought steadily from `14:00–15:30` on heavy volume have the highest 3-day breakout expectation. |
| **2. NSE F&O Bhavcopy (`fo_oi.jsonl`)** | Already partially ingested in `in_play.py:58` (`fo_oi.jsonl`) | **F&O Cash-Futures Arb Discount (`footprint.py:17` fix):** In F&O stocks, cash-futures arbitrageurs inflate `DELIV_QTY` during expiry week (`T-3..T0`). Compute **Futures Basis** $= (\text{Fut}_1 - \text{Spot})/\text{Spot}$; when $\Delta\text{OI} > 0$ and Basis $> +0.6\%$ during expiry week, discount `dvz` by $0.5\times$ so arb rolls aren't mislabeled as long-only `ACCUMULATION`. |
| **3. NSE Shareholding + SAST/PIT (`float_cohort.json`)** | Quarterly Shareholding Pattern + daily PIT (`insider.jsonl`) | **Institutional Float Tightening (`ΔInst_QoQ`):** Track QoQ change in `(Promoter + FII + DII / MF)%` vs Retail (`< ₹2L`). When institutional ownership rises $\ge +1.5\%$ QoQ and `floatVelocity` compresses, overhead supply is structurally locked. |

---

## Part 3 — Choppy & Bear Market Playbook (Kaufman `ER` + Connors/Varadi/Bandy + PEAD)

### 3.1 Automatic Chop Detection: Perry Kaufman’s 15-Day Efficiency Ratio (`Market_ER15`)
In a bull market, short-term return autocorrelation is positive ($\rho_1 > 0$, breakouts follow through). In a choppy/bear market, short-term autocorrelation turns negative ($\rho_1 < 0$, 75%+ of breakouts fail while 3–5 day liquidity flushes snap back).

Add **`market_er15`** and **`stock_er15`** to [`regime.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/regime.py) and [`features.py`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/features.py):
$$ER_{15,t} = \frac{\vert P_t - P_{t-15} \vert}{\sum_{k=0}^{14} \vert P_{t-k} - P_{t-k-1} \vert} \in [0, 1]$$
- **`Market_ER15 >= 0.35` (`TRENDING`):** Enable breakout models (`TIGHT_PIVOT`, `HTF_POWER`) + standard `LEADER_PULLBACK`; allow runner exits (`trail 21EMA`).
- **`Market_ER15 < 0.22` (`CHOP / MEAN-REVERSION REGIME`):**
  1. **Suppress breakout entries (`TIGHT_PIVOT` = Watch-Only).**
  2. **Switch `COMMAND` exclusively to the 3 Chop-Resistant Setups below.**
  3. **Switch all exits to 2–4 Day Burst / Mean-Reversion Harvesting (`50%` off at `+1.0R..+1.2R`, remainder off on first close above `5SMA` with `RSI(2) > 80`).**

### 3.2 The 3 Chop-Resistant Setup Models

#### Model A — Connors / Varadi Asymmetric Rubber-Band Pullback (`CHOP_RUBBER_BAND`)
- **Structural Filter (Must be an Institutional Leader that Resists Market Drops):**
  - `RS63 >= 80`, `rsFp >= 0.50` (`FRESH_EARNED`), `close >= 0.85 * high252` (Raju & Krishnan 52W-high anchor), **`ddr20Excess > +0.35%`** (`features.py:115`), `Close > rising SMA50`.
- **Asymmetric Washout Condition (Varadi / Connors):**
  - `3+` lower closes OR **2-Period Wilder RSI (`rsi2`) $< 10$** (`< 5` in `FLUSH` regime).
  - Price stretched **$-0.8 \text{ to } -1.5 \times \text{ADR}_{20}$ below `EMA21`** directly into a **`supportConfluence >= 3` zone** (`SMA50`, `20-week MA`, `AVWAP_event`, or `AVWAP_base_low`).
  - Pullback red-day volume is non-distributive (`footprint.latest != 'DISTRIBUTION'`, `pullbackVdu <= 0.75`).
- **Dual Entry Mechanics (Bandy Limit Absorption vs. Reclaim Confirmation):**
  - **1. Bandy Limit-Order Absorption Price:** $\text{Limit}_{t+1} = \max\big(\text{Confluence Floor}, \; \text{Close}_t - 0.75 \times \text{ADR}_{20}\big)$ — captures the morning 09:15–10:00 retail stop-sweep into institutional bids.
  - **2. Reclaim Stop-Entry Price:** Break above today's high (after an intraday undercut & reclaim bar with `DCR >= 0.60`).

#### Model B — Idiosyncratic PEAD / Delayed Episodic Pivot (`DELAYED_EP` v2)
- **Why it beats chop:** Quarterly earnings + order-win shocks force domestic MF/PMS re-rating over 5–15 sessions regardless of Nifty chop.
- **Chop-Safe Entry Rule (Never Buy Day-1 Open in Chop):**
  1. **Day 1 (Catalyst Shock):** `RESULTS_AFTER` or `ORDER_WIN` (`in_play.py`) + gap or range expansion $\ge +1.8\text{ ADR}$ + institutional delivery shock (`dvz >= +1.8`, `DCR >= 0.65`).
  2. **Days 2–5 (Digestion Above Gap VWAP):** Every post-gap close holds **above Day-1’s `AVG_PRICE` (exact full-day VWAP)** — proving zero trapped Day-1 institutional buyers.
  3. **Trigger Bar:** Stock prints an **Inside Day (`insideDay == True`) or narrow range (`coil3Adr <= 0.95`)** with volume contracting to $\le 55\%$ of Day-1 volume. Enter on break of the Inside-Day high; stop at Day-1 `AVG_PRICE` (or Inside-Day low).

#### Model C — Defensive & Non-Correlated Rotational Swings (`DEFENSIVE_ROTATION`)
- Ensure NSE liquid non-correlated ETFs (`GOLDBEES`, `SILVERBEES`, `MON100`, `LIQUIDBEES`) and defensive clusters (`Pharma`, `Healthcare/Hospitals`, `FMCG`, `IT`) are ranked in `snipes.py` without penalty when equity breadth $< 25\%$.

---

## Part 4 — Daily Top Movers Scanner, Catalyst Attribution & $T-1$ Hindcast Engine

Add a new tool `web/tools/top_movers_audit.py` $\rightarrow$ `web/public/data/top_movers_audit.json` to inspect every day's real winners, strip out operator junk, attach the catalyst, and audit whether SatMaps caught them on $T-1$.

### 4.1 Three Hard Anti-Operator / Liquidity Gates (Raju & Krishnan 2022 Microstructure Filter)
1. **Rupee MDVT Floor:** `20d median turnover >= ₹10 Cr` (`TURNOVER_LACS >= 1000`).
2. **Trade-Count & Ticket-Count Sanity (Kills Circular / Operator Trading):**
   - `20d median NO_OF_TRADES >= 2,000 trades/day` (eliminates illiquid operator corners where ₹10 Cr trades across 120 matched tickets).
   - Exclude `BE`/`BZ` trade-to-trade series and stocks with $\ge 3$ circuit-locked sessions (`High == Low`) in the last 60 days.
   - Require `wickNoise < 0.78` (`features.py:130`).
3. **Volatility-Adjusted Move Ranking (`ret_adr`):**
   - Filter for `ret_pct >= +4.0%` **AND** `ret_adr = ret_pct / ADR20 >= +1.75 ADR`. Rank by `ret_adr` so clean institutional expansions rank above noisy high-beta bounces.

### 4.2 Automatic Catalyst Join (`in_play.py` Feeds + `cluster_radar.json`)
For each qualifying top mover on session $T$, join `in_play.py` feeds over $[T-2, T]$:
- `EARNINGS_SURPRISE`: Filed results in $[T-2, T]$ (`revenue_yoy`, `eps_yoy`, `quality`).
- `ORDER_OR_CAPEX`: Material announcement in `announcements.jsonl`.
- `INSTITUTIONAL_DEAL`: MF / FPI / Insurance bulk or block buy in `deals.jsonl`.
- `INSIDER_PROMOTER_BUY`: Open-market purchase $\ge \text{₹25L}$ in `insider.jsonl`.
- `FNO_LONG_SQUEEZE`: `fo_oi.jsonl` OI z-score $\ge +1.5$ with price up.
- `THEME_WAVE`: $\ge 3$ liquid peers in the same `cluster_radar` group gained $\ge +1.5\text{ ADR}$ today.
- `UNANNOUNCED_INST_ACCUMULATION`: No public filing, but today printed `dvz >= +2.0` and `tz >= +1.2` (pure institutional tape buying).

### 4.3 Automated $T-1$ Hindcast ("Could Our Datapoints Have Caught It Yesterday?")
Evaluate each top mover’s exact feature vector at **session $T-1$ close** and classify into 5 actionable diagnostic buckets:
1. **`CAUGHT_ON_T_MINUS_1`:** Present in yesterday's `snipes.json`, `archetypes.json`, or `in_play.json`.
2. **`OVERNIGHT_NEWS_SHOCK`:** `RESULTS_AFTER` or `ORDER_WIN` filed after $T-1$ close $\rightarrow$ impossible to predict from $T-1$ chart; automatically route to **`DELAYED_EP` stalk list for $T+2 \dots T+5$**.
3. **`MISSED_SILENT_ACCUM_COIL`:** On $T-1$, stock had `SAS10 >= 3` + `coil3Adr <= 1.0` (`NR4/NR7` or `insideDay`), but was excluded from `snipes.py` because `RS63 < 70` (e.g., `RS63` between `50` and `69`) $\rightarrow$ **Action:** feed into a dedicated `SILENT_COIL_BREAKOUT` bucket.
4. **`MISSED_DEEP_RUBBER_BAND`:** On $T-1$, stock had `rsi2 < 10` and `supportConfluence >= 3` at `SMA50`/`200SMA`, bouncing $+6\%$ today $\rightarrow$ **Action:** captured by Model A (`CHOP_RUBBER_BAND`).
5. **`MISSED_NEAR_THRESHOLD`:** Missed a single `snipes.py` / `archetypes.py` gate by $< 5\%$ (logs which gate was too tight).

---

## Part 5 — Next-Day Green Indicators (Themes, Stocks, EP, IPO) & Riding the 2–3 Day Burst

### 5.1 Replacing Generic Theme Tags (`SILENT_SURGE` / `LOSING_STEAM`) With Next-Day Ignition Tells
- **Why current `SILENT_SURGE` doesn't guarantee tomorrow is green:** [`theme_tells.py:34`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/web/tools/theme_tells.py#L34) measures accumulation over a **10-day window**. That identifies *background preparation*, not *imminent Day-1 ignition*.
- **Add 3 Next-Day Theme Ignition Indicators to `theme_tells.py`:**
  1. **Afternoon Basket Execution Thrust (`themeLsBreadth`):**
     $$\text{themeLsBreadth}_t = \text{share of liquid theme members with } (\text{DCR}_t \ge 0.65 \;\land\; \text{LS}_t \ge +0.15\text{ ADR} \;\land\; \text{dvz}_t \ge +0.5)$$
     *Why it predicts a green tomorrow:* When an institutional desk initiates a sector allocation, its execution algorithms buy across 4–8 liquid peers between `14:00–15:30`, lifting all their 30-minute closing VWAPs (`LS`) and closing ranges (`DCR`) simultaneously. Institutional basket orders typically execute over **2 to 4 consecutive sessions**. When `themeLsBreadth >= 0.50`, flag **`▶ BASKET IGNITION TODAY (1–3d follow-through window)`**.
  2. **Leader-to-Laggard Coiled Handshake (`leaderFiredPeersCoiled`):**
     - The `#1` liquid leader in the theme (`RS63 >= 80`) breaks out today (`ret_adr >= +1.5`, `dvz >= +1.5`, `DCR >= 0.70`), **AND** at least 2 liquid `#2/#3` peers in the same theme have `rsFp >= 0.45`, `coil3Adr <= 1.2`, and sit within `1.0 ADR` of their 10-day high.
     - Surface those coiled `#2/#3` peers directly on `COMMAND` / `RADAR` as **`Next-Day Theme Sympathy Snipes`**.
  3. **Proven Theme Follow-Through Gate (`followThroughRate >= 0.50`):**
     - Validated in `factor_ic_2026-10-26_v2.md` with pooled IC $+0.0258$ ($t = +2.96$). Require `followThroughRate >= 0.45` before taking any breakout in that theme.

### 5.2 Most Telling "Tomorrow Will Be Green" Indicators & 2–3 Day Burst Playbook by Setup Type

| Setup Family | Day-0 Evening "Tomorrow Green" Ignition Checklist | Day 1 Entry $\rightarrow$ Day 2–3 Burst Ride $\rightarrow$ Early Exit Rule |
|---|---|---|
| **1. Pullback / U&R (`LP` / `UR_PULLBACK`)** | **1.** `rsFp >= 0.50` (`FRESH_EARNED`) + `ddr20Excess > +0.3%`<br>**2.** Pullback into `supportConfluence >= 3` with `pullbackVdu <= 0.65`<br>**3.** **Day-0 Ignition Bar:** Either (a) **Undercut & Reclaim** (low $< \text{low}_{t-1}$, closes with `DCR >= 0.70` and `LS > +0.10`), OR (b) **Inside + Narrowest Range (`insideDay` or `NR7`)** with `rsi2 < 15` | **Entry (Day 1):** Break of Day-0 high (or Bandy limit at Day-0 `AVG_PRICE` VWAP). Stop = Day-0 low (`1.0R`).<br>**Day 2 (Scale Into Burst):** Sell **`50%` at `+1.0R` to `+1.2R`** and move stop to `zeroCost` (`jlaw_edges.py`).<br>**Day 3–4 (Early Exit Into Strength):** Sell remaining `50%` into strength as soon as (a) price stretches $\ge +1.8\text{ ADR}$ above `10EMA`, (b) `rsi2 > 85` on first close above `5SMA`, or (c) `LS < -0.15` (afternoon fade). |
| **2. Episodic Pivot (`EP` / `DELAYED_EP`)** | **1.** Day-1 catalyst bar had `dvz >= +2.0`, `tz >= +1.0`, `DCR >= 0.65`<br>**2.** **Zero Trapped Buyers:** Every bar since Day 1 has closed **above Day-1’s `AVG_PRICE` (exact full-day VWAP)**<br>**3.** **Day 2–5 Ignition Bar:** Prints `insideDay == True` or `NR4 == True` with volume $\le 50\%$ of Day-1 volume and `LS >= 0` | **Entry:** Stop-limit `0.15%` above the Inside-Day / NR4 high. Stop = max(Inside-Day low, Day-1 `AVG_PRICE` $- 0.2\text{ ADR}$).<br>**Ride & Early Exit:** Sell `1/3` at `+1.5R` (Day 2–3); trail remaining `2/3` by **prior session’s low** during the 3-day burst so you lock in gains before the post-burst mean reversion. |
| **3. IPO Base (`IPO`)** | **1.** Lifecycle in **Clean Window (`d15–25`, `d40–75`, `d95–150`)** (no impending 30d/90d/180d anchor unlock)<br>**2.** **Close $>$ `AVWAP_listing`** AND **Close $>$ `AVWAP_high`** (or within `0.5 ADR` below)<br>**3.** **`coil3Adr <= 1.0` (`NR7` / `insideDay`)** within `3%` of pivot + `SAS10 >= 3` (`dvz > svz`, positive `LS`) | **Entry:** Break of the 3-day tight coil high.<br>**Ride & Early Exit:** IPO bursts are sharp but short (`medianBurstDays ~ 3–5d`). Sell `50%` at `+1.2R`, and exit remainder on Day 3–4 into the first bar that stretches $> +2.0\text{ ADR}$ above `10EMA` or prints an upper wick $> 45\%$ of range. |

---

## Part 6 — New Quantitative Factors From Research Literature (`features.py` & `factor_ic.py`)

Implement the following **5 quantitative factors** in `web/tools/features.py` and register them in `web/tools/registry.py` (`status = 'UNTESTED'` until verified by `factor_ic.py` / `study_jlaw.py`):

### 6.1 Andreas Clenow’s Volatility-Adjusted Exponential Regression ($\text{Slope}_{63} \times R^2$)
- **Problem solved:** Raw `RS63` and unsegmented `er60` get tricked by a single $+15\%$ gap day followed by 50 days of noisy chop.
- **Formula (`clenow_trend(H, i, n=63)`):**
  Run ordinary least squares (OLS) linear regression on $\ln(\text{Adjusted Close}_t)$ over $t \in [i-n+1, i]$:
  $$y_k = \ln(A_{i-n+1+k}), \quad k = 0 \dots n-1$$
  $$\text{Slope}_{\text{daily}} = \frac{\text{Cov}(k, y)}{\text{Var}(k)}, \quad R^2 = \frac{\text{Cov}(k, y)^2}{\text{Var}(k)\text{Var}(y)}$$
  $$\text{ClenowScore}_{63} = \left(\text{Slope}_{\text{daily}} \times 252 \times 100\right) \times R^2$$
- **Interpretation:** Rewards stocks compounding smoothly with high $R^2$ (`>= 0.80`) and penalizes jagged, low-$R^2$ trends.

### 6.2 Wesley Gray & Jack Vogel’s "Frog-in-the-Pan" Continuous Information Score (`FIP63`)
- **Problem solved:** Distinguishes quiet, continuous daily institutional accumulation ("Frog in the Pan") from lumpy retail news spikes.
- **Formula (`fip(H, i, n=63)`):**
  $$\text{FIP}_{63} = \text{sign}(\text{Ret}_{63}) \times \left(\frac{\text{count}(r_t < 0) - \text{count}(r_t > 0)}{n}\right)$$
  For an uptrend ($\text{Ret}_{63} > 0$), a **more negative `FIP`** (or equivalently, high **`smoothUpShare`** $= \frac{\text{count}(r_t > 0)}{n} \ge 0.58$ with **top-3-day return concentration** $\frac{\sum \text{top 3 up days}}{\text{Ret}_{63}} \le 0.45$) proves the gain came from many small institutional up-days rather than 1–2 lottery spikes.

### 6.3 Prof. Valeed Ahmad Ansari’s `MAX20` (Lottery Spike Filter) & `IVOL` (Idiosyncratic Volatility)
- **Problem solved:** Indian NSE empirical studies (Ansari et al.) show that stocks with extreme single-day lottery returns (`MAX20`) and high residual volatility (`IVOL`) without an earnings catalyst suffer severe negative alpha over the next 5–20 sessions due to retail overpaying.
- **Formula (`max20_ivol(H, i, mkt, n=20)`):**
  - $\text{MAX}_{20} = \max_{t \in [i-19, i]} (r_{i,t})$
  - $\text{IVOL}_{20} = \text{std}_{t \in [i-19, i]}\big(r_{i,t} - (\hat{\alpha} + \hat{\beta} r_{m,t})\big)$
- **Gate:** For non-EP setups (`LP`, `UR_PULLBACK`, `TIGHT_PIVOT`), penalize candidates in the top decile of `IVOL20` or with `MAX20 > 3.5 * ADR20` when `rsFp < 0.40`.

### 6.4 Larry Connors’ 2-Period Wilder RSI (`rsi2`) & Bandy ATR Stretch (`stretchEma10Adr`)
- **Formula (`connors_rsi2(H, i)`):**
  - 2-period Wilder smoothed RSI of adjusted closes (`0..100`).
  - `consecDownDays`: count of consecutive closes below prior close (`0..10`).
  - `bandyLimitPrice`: $\text{Close}_i - 0.80 \times \text{ADR}_{20,\text{₹}}$.
- **Gate:** Powers `CHOP_RUBBER_BAND` entries (`rsi2 < 10` or `consecDownDays >= 3` at `supportConfluence >= 3`) and early burst exits (`rsi2 > 85` above `5SMA`).

### 6.5 López de Prado’s Triple-Barrier Labeling in `factor_ic.py` & `study_jlaw.py`
- **Problem solved:** Evaluating swing factors with fixed 5-day or 10-day close-to-close return IC understates true swing edge because a 2–3 day burst often hits $+1.5\text{R}$ on Day 3 and mean-reverts by Day 10!
- **Triple-Barrier Definition (`triple_barrier_outcome(H, i, entry, stop_r_adr=1.0, target_r_adr=1.8, max_days=5)`):**
  - **Upper Barrier (Profit Take):** $\text{Entry} \times (1 + 1.8 \times \text{ADR}_{20}\%)$
  - **Lower Barrier (Stop Loss):** $\text{Entry} \times (1 - 1.0 \times \text{ADR}_{20}\%)$
  - **Vertical Barrier (Time Stop):** Session $i + 5$ close.
  - **Outputs:** `hit_upper_first` (`+1`), `hit_lower_first` (`-1`), `time_stop_r` (continuous R at Day 5), and `mfe_3d_adr` (Maximum Favorable Excursion over Days `1..3` in ADR units).

### 6.6 Multi-Timeframe 50-EMA Determination, Break-and-Retest & `15m` LTF Trigger (`UNTESTED` — Pre-Registered for Backtest)
- **Problem solved:** In the 250-session Phase 1 study (`CANDIDATE_SETUPS_STUDY_2026-10-28.md`), single-candle `UR_RECLAIM_21_50` failed (`-0.059R` to `-0.167R`, `37%` win rate) because single-bar slices through a flat `50 EMA` in a choppy market are usually 1-day short-cover fakeouts. Simultaneously, blind `E3` limits suffer adverse selection while `E1` next-day-high buy-stops enter too late in 1.5–2 day bursts.
- **Five Testable Hypotheses (Adapted to NSE's `375-Minute` `09:15–15:30 IST` Session):**
  1. **NSE `5x` Multi-Timeframe Alignment (`mtf_ema_aligned`):** Replace 24h FX/Crypto `4H` (which prints uneven `240m + 135m` bars on NSE) with **`Weekly 20 EMA` (5 days) + `Daily 50 EMA` (5 x `75m`) + `75m 50 EMA` (5 x `15m`) + `15m 50 EMA` (`50 x 15m` = exact 2-session intraday trend)**. Require price and slope agreement across `Weekly 20 EMA` and `Daily 50 EMA` before taking trend pullbacks.
  2. **50-EMA Slope & "Determination Zone" Chop Pause (`ema50_determination_zone`):**
     $$\text{EMA50\_Slope\_ADR} = \frac{\text{EMA}_{50,t} - \text{EMA}_{50,t-10}}{10 \cdot \text{ADR}_{20}} \ge +0.08, \qquad \text{Crosses}_{20\text{d}}(\text{Close}, \text{EMA}_{50}) \le 1$$
     When `|EMA50_Slope_ADR| < 0.05` or price crosses `EMA50` `>= 2` times in 20 sessions, classify as **Flat-EMA Chop Zone** (`STAND ASIDE` for trend continuation).
  3. **Dynamic S/R Overhead Ceiling & Overextension Rule (`ema50_overhead_ceiling`):**
     - For counter-trend `WASHOUT_RSI2` bounce trades initiated *below* the `Daily 50 EMA`, set the **untapped `Daily 50 EMA` as a hard take-profit target ceiling (`X_EMA50`)** rather than holding through overhead supply.
     - Veto fresh `E1` breakout entries when `Close - EMA50_Daily > 3.5 * ADR20` (overextended; wait for mean-reversion pullback).
  4. **3-Step Break-and-Retest Trend Shift (`ema50_break_retest_at` — vs. Naive Single-Bar Reclaim):**
     - **Step 1 (Full-Body Break):** Candle body (`Open` & `Close` or `>= 75%` of body) closes above `Daily 50 EMA` with `dvz >= +1.0` (do *not* enter on Bar 1).
     - **Step 2 (Slope Bend):** `EMA50[t] >= EMA50[t-3]` (the 50 EMA stops falling and bends flat/upward).
     - **Step 3 (Opposite-Side Retest):** Within `2–8` sessions of the break, price pulls back to test `Daily 50 EMA` from **above** (`Low <= EMA50 + 0.40 ADR`, `Close > EMA50`, `pullbackVdu <= 0.65`, `DCR >= 0.60`).
  5. **Lower-Timeframe Entry Trigger (`E_LTF15M` — Dhan `15m/5m` Wave `W9` Backtest):**
     - Once price taps a Daily HTF support zone (`Daily 50 EMA`, `Orderblock`, or `AVWAP`), drop to `15m` (or `5m`) and trigger entry on the **first full candle body close across the LTF `50 EMA`** (`DCR >= 0.65`, time-of-day `RVOL >= 1.5`). Backtest directly against `E1` (Daily High buy-stop) and `E3` (passive limit) on net R and ADR-unit lift.

### 6.7 NSE-Specific Cross-Domain Microstructure Hypotheses (`UNTESTED` — Pre-Registered for Backtest)
1. **NSE `15:00–15:30` NAV-Fixing Window & Post-RMS Sweep (`T1b NAV_FIX_POST_RMS_SWEEP` — Cash-Only / Pre-Auction Rows):**
   - Ingest `LAST_PRICE` alongside `CLOSE_PRICE` (`15:00–15:30` VWAP on non-auction rows) and `AVG_PRICE` (`09:15–15:30` VWAP) from `sec_bhavdata_full_*.csv`:
     $$\text{NAV\_Window\_Lift} = \frac{\text{CLOSE\_PRICE} - \text{AVG\_PRICE}}{\text{ADR}_{20}} \ge +0.35, \qquad \text{Post\_RMS\_Sweep} = \frac{\text{LAST\_PRICE} - \text{CLOSE\_PRICE}}{\text{ADR}_{20}} \ge +0.15$$
   - **F&O Closing-Auction Break (`2026-08-03`, `Certain`):** From `2026-08-03` onward, F&O stocks close via a closing auction where `CLOSE_PRICE == LAST_PRICE` in ~99% of rows. Therefore, `NAV_Window_Lift` (`LS`), `Post_RMS_Sweep`, and close-derived `KYLE_INVERSE` **must be set to `NaN` for F&O stocks on or after `2026-08-03`** (and flagged with `auction_close = 1`), never pooled across the structural break.
   - Tests whether unfinished institutional buying after the `15:10–15:20` retail MIS auto-square-off predicts a 1–2 day burst (`T+1` / `T+2`) on non-auction rows.
2. **SSF Basis + Cash Delivery Divergence Squeeze (`T5 SHORT_COVER`):**
   - 5-day Futures OI buildup (`OI Δz >= +1.5`) with compressed/backwardated futures basis (`<= +0.15%`) while Cash `dvz >= +1.0` and `tz >= +1.0`, triggered when Cash reclaims 5-day Futures VWAP (excluding `MWPL >= 80%`).
3. **Kyle's $\lambda$ Inverse / High-Delivery Micro-Bar Absorption (`T3 KYLE_INVERSE`):**
   - `dvz >= +1.5` and `tz >= +1.2` compressed inside a daily range `<= 0.45 ADR` (`NR7` / Inside Cluster) at rising `21EMA / 50EMA / AVWAP` (set to `NaN` or split on `auction_close` rows if close-dependent).

### 6.8 Five Price-Action Hypotheses from 100,000-Strategy Sweep (`z97PnFIPoFg` — Adapted for NSE Backtest, `UNTESTED`)
1. **The "First-Touch Only" Support/Demand Hypothesis (`touch_count == 1` vs. Depleted `>= 3` Touches):**
   - *External finding (`z97PnFIPoFg`, US NQ futures — `UNTESTED` on NSE cash):* Conventional retail lore claims a support level touched 3–4 times is "stronger." The cited 100k-strategy study reported the opposite for **pullback/bounce trades**: **Touch #1 (`First Unmitigated Return` to an Orderblock, FVG, `50 EMA` post-break, or prior base high) outperformed random baseline**, whereas levels touched `>= 3` times showed depleted resting limit-order liquidity and higher breakdown rates.
   - *Dual NSE Rule to Backtest in `structure.py` & `jlaw_edges.py`:*
     - **For Pullback / Demand Bounces (`LP`, `OB`, `FVG`, `EMA50_BREAK_RETEST`):** Require `zone_touch_count == 1` (fresh/untapped since creation). Demote or veto pullbacks into support zones with `zone_touch_count >= 3` (`DEPLETED_SUPPORT`).
     - **For Breakout / Supply Absorption (`VCP`, `Flag`, `Horizontal Resistance`):** Flip the polarity—overhead resistance tested `>= 3` times with higher lows (`ascending triangle / VCP`) tests whether overhead sell orders are depleted.
2. **Win Rate ($\approx 27\%$ Correlation with Net Profit) vs. Asymmetric Payoff Skew:**
   - High-win-rate (`75%+`) tight-target scalps often carry negative skew; test `42%–55%` win rates paired with **multi-tranche trailing exits (`X5 half_1r_trail`)** designed to capture `+2.5R` to `+5.0R` right-tail bursts.
3. **Hard Intrabar Stop (`SL-M`) vs. "Wait-for-Candle-Close" Stop:**
   - Entry triggers require **candle-body close confirmation** (e.g., `DCR >= 0.65` or `15m` body close above `15m 50 EMA`), **while stop-losses execute as hard intrabar price stops**, never waiting for EOD/candle close.
4. **Execution Timeframe Friction Floor (`Daily Setup + >= 15m Trigger`):**
   - Sub-5-minute execution loses ~40% of gross profit to slippage/spread/STT in the cited study. All SatMaps execution anchors on Daily/Weekly structure and drops no lower than `15m` (`Wave W9`) for entry timing.
5. **Strict Session Liquidity Window Filtering (`NSE Bimodal Institutional Windows`):**
   - In `Wave W9` (Dhan intraday), restrict `E_LTF15M` and `ORB` triggers strictly to NSE's two institutional liquidity windows—**Morning Discovery (`09:30–10:30 IST`)** and **Closing NAV-Fixing (`14:30–15:25 IST`)**—blocking entries during the `10:30–14:15 IST` midday retail chop dead-zone.

### 6.9 Five Breakout-Confirmation & Regime-Pocket Hypotheses from 100-Breakout NSE Audit (Grade `C`, `UNTESTED`; video ID `5zPGO-10yF0` `Unverified` — not present in the transcript file)
*(Corrected 2026-10-31 by the orchestrator: 7 defects fixed — see the "Corrections" note at the end of this section. Thresholds marked **lab default** are ours, not the trader's; the as-taught version uses only what the transcript says.)*
*(Attribution-ID: `attr-satmaps-bo100-confirm-spec-20261031-005` — Cross-referenced with [`breakouts_100_trades_transcript.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/research/books/breakouts_100_trades_transcript.md) and [`MASTER_STRATEGY_CATALOGUE_2026-11.md` (`F23 BREAKOUT_CONFIRMED`)](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/research/MASTER_STRATEGY_CATALOGUE_2026-11.md#L87))*

1. **Skip the Breakout Bar — Wait `1–3` Sessions for a Confirmation Bar (`F23 BREAKOUT_CONFIRMED` / `BO100_CONFIRM`, Rules `A1–A9`, `A12`):**
   - *Empirical alignment with SatMaps Phase 1 (our numbers `Certain`; the practitioner side is grade `C`, self-reported with hindsight bias, so the alignment itself is `Likely`, not `Certain`):* The NSE practitioner found that buying Day 1 of a breakout (`A1`) or leaving resting GTT buy-stops at the breakout pivot (`A12`) repeatedly wicked in and reversed next day—matching our own NSE results where raw `BREAKOUT_CTRL` (`-0.14R` in chop) and `PRESENCE_T1` `E1` buy-stop (`-0.073R`) lost money after costs.
   - *Codable Rule (`breakout_confirmed_at`, `UNTESTED`):*
     - **Setup Precondition (`Bar 0`):** Base/VCP breakout on volume (transcript: "breakout with volume", no number; **lab default** `volZ >= 1.5`, dial {1.0, 1.5, 2.0}) after a prior impulse (`>= 30%` in `<= 63` sessions as taught; lab twin `>= 3.0 ADR`), with a clean breakout body (`DCR >= 0.70`, no large upper supply wick `A8`). **Do not enter on `Bar 0`.**
     - **Confirmation Trigger (`Bar +1` to `Bar +3`):** Enter (`E2` next open or `E1` above confirmation bar high) only after the first valid confirmation bar within `1–3` sessions:
       1. `hammer_after_bo` (`A2`): Bottoming tail / hammer holding above the breakout level (transcript gives no geometry; **lab default** `lower_wick >= 2 * body`, `DCR >= 0.65`).
       2. `engulf_after_nr` (`A3`): Bullish engulfing bar following `>= 1` narrow-range (`NR4/NR7`) pause day.
       3. `gap_up_hold` (`A4`): Post-breakout continuation gap-up that holds (`Open > Bar0_High`, `Low > prior Close`, `DCR >= 0.65`; skip if stop width exceeds cap).
       4. `ma_bounce_post_bo` (`A5`): First pullback and bounce off rising `10/20/50 EMA` (`touch_count == 1`).
       5. `ma_reclaim_post_shakeout` (`A6`): after a breakout that fails (closes back below the pivot or the MA within 1–3 sessions), the first close back above that MA inside the same 1–3 session window. **Own detector `ma_reclaim_after_failed_bo_at`** — NOT `ema50_break_retest_at`, which is a different structure (break above EMA50, retest 2–8 sessions later from above).
2. **Stop-Width Floor: Fixed `4.5%` vs. `ADR`-Scaled Stop (`B1`, Conflict `G3`/`G22`):**
   - The practitioner reported that tight `1.8%–2.5%` stops were repeatedly clipped, whereas `4.0%–4.5%` stops survived — but his tight-stop losses were **intraday** trades (01:04:02), so stop width and trade type are confounded.
   - Our own paired stop-width dial ([`POLYMORPHIC_AI_STUDY_2026-10-31.md`](file:///c:/Users/satta/Downloads/koreanguy/SatMaps/design/POLYMORPHIC_AI_STUDY_2026-10-31.md#L25-L34)) does **not** settle it: tightening from `1.50 ADR` to `[0.65, 1.25] ADR` cost `E2_X5` `-0.0848R` `[-0.1243, -0.0472]` in R units, but only `-0.0383 ADR` `[-0.1050, +0.0272]` in ADR units (CI crosses zero). Most of the R-unit gap is mechanical: fixed costs are a bigger share of a smaller R. Treat stop width as open.
   - Because a fixed `4.5%` stop is `< 1 ADR` on high-beta smallcaps and `> 2 ADR` on low-volatility large caps, pre-register both the named version (`4.5%` hard stop) and the ADR-normalised twin (`confirmation_low - 0.1 ADR`, capped at `1.5 ADR`) head-to-head in the Phase B funnel (`Conflict G22`).
3. **3–4 Session "No-Progress" Time Stop & Multi-Tranche Trail (`B3–B5`, Exit Versions `X04`/`X05`):**
   - **3–4 Day No-Progress Time Stop (`B4`):** as taught — "not moving in your favour" by day 3–4 → exit; the transcript gives no number. **Lab default** "no progress" = no close above the confirmation-bar high by day 3 (dial: day {3, 4}; alt definition close back inside the base). Our coil study does not support it yet: `time3_0.5R` −0.187R vs `hold5` −0.194R vs `scale1R_BE_d8` −0.178R (`data/factor_ic_2026-10-26.md:93`, n 1,614), all negative with overlapping CIs.
   - **Partial + EMA Trail (`B3`, `B5`):** Scale `1/3` to `1/2` after `3–5` sessions (as taught; time-based only — no R trigger in the transcript) and trail the remainder on a `10/20 EMA` close trail (`X03`), testing `stop-to-breakeven` vs `wait-for-extension` under `Conflict G1/G23`.
4. **Dual-Index "Favourable Pocket" Axis (`C1–C2`, `pocket_on`):**
   - Transcript: indices (Nifty **and** midcap) "above the moving averages", no MA named. **Pre-registered default (one definition everywhere):** `pocket_on = Nifty50 close > SMA50 AND NiftyMidcap150 close > SMA50` (as-of t). Dials: (a) `> EMA21` (= catalogue C02 cycle switch), (b) `> EMA21 & EMA50 rising`, (c) `> rising SMA200` (= C01). Test alongside `theme_breakouts_count` (`A13`, matching our `theme_FT` IC `+0.0249`, `NW t = 2.96`). Test as a conditioning axis across all breakout/pullback lanes (`Batch 1–3`), never as an untested hard gate.
5. **Universe Breakout-Failure Rate Brake (`C3`, Axis `C26` & `WS5` Guardrail):**
   - Transcript: "stop trading when consecutive breakouts fail", no number. Compute rolling **`recent_bo_failure_rate`** (**lab default** window 10 sessions, dial {5, 10, 20}) (share of universe 20-day breakouts that closed back below their breakout pivot within 3 sessions) as an as-of regime feature (`C26`) and wire consecutive breakout losses into the `WS5` exposure throttle / `0.25x` experiment-sleeve tracking mode (`C5`, `D3`).

*Not in this section but in the catalogue (F23 / BO ledger): 12–14% target (`B2` → X11), pyramiding on re-confirmation (`A16` → P05), distance from 52-week high (`A15` → C09), cap tier + EPS/sales growth (`A14` → C16, deferred until the results backfill).*

*Corrections 2026-10-31 (orchestrator): (1) video ID marked Unverified; (2) stop-width "consistent with" claim replaced — ADR-unit CI crosses zero; (3) `time3_0.5R` "outperforming" claim replaced with the actual numbers; (4) alignment downgraded from Certain; (5) invented thresholds (+0.5R, +1.2–2.0R, volZ 1.5, hammer geometry, 10-session window) marked lab defaults or removed; (6) one `pocket_on` default; (7) MA-reclaim given its own detector.*

---

## Part 7 — Ordered Implementation & Verification Plan

| Step | Target Files | Deliverable | Pass/Fail Verification Check |
|---|---|---|---|
| **Step 1: Core Quant Features (`features.py`, `footprint.py`, `regime.py`)** | `web/tools/features.py`, `web/tools/footprint.py`, `web/tools/regime.py` | Add `clenowSlopeR2`, `fip63`, `max20Adr`, `ivol20`, `rsi2`, `consecDown`, `sas10` (10d Silent Accumulation Score), and `marketEr15` (Kaufman 15d Market Efficiency Ratio). | `python web/tools/features.py --no-write` & `regime.py` run cleanly with zero lookahead; spot-check 5 tickers by second route. |
| **Step 2: Theme Next-Day Ignition (`theme_tells.py`)** | `web/tools/theme_tells.py` | Add `themeLsBreadth` (afternoon VWAP basket lift) and `leaderFiredPeersCoiled` (Leader-First sympathy handshake). | `theme_tells.json` outputs `basketIgnition` and `coiledSympathyPeers` per theme. |
| **Step 3: Setup Selection, Chop-Mode & Burst Exits (`snipes.py`, `archetypes.py`, `event_guard.py`)** | `web/tools/snipes.py`, `web/tools/archetypes.py`, `web/tools/event_guard.py` | Wire `rsFp`, `ddr20Excess`, `supportConfluence`, `sas10`, `rsi2`, `clenowSlopeR2`, and `theme_tells`; demote `SKYGOLD` (`DISTRIBUTION` + `RESULTS_AHEAD` + `WAIT_RECLAIM`); fix `CYIENT dEP` catalyst badge; add 2–3d burst exit targets (`+1.2R` scale + `zeroCost` + `medianBurstDays`). | On `2026-10-26`, top 4 `COMMAND` snipes are all `RECLAIMED` setups with `CLEAR` event windows, `rsFp >= 0.45`, and non-distribution footprints; `CYIENT dEP` shows `✓ Post-results catalyst`. |
| **Step 4: Daily Top Movers & $T-1$ Hindcast Engine (`top_movers_audit.py`)** | `web/tools/top_movers_audit.py` | Build clean daily top movers ($\ge \text{₹10 Cr}$ MDVT, $\ge 2,000$ trades, $\ge +1.75\text{ ADR}$) with auto-catalyst attribution and $T-1$ hindcast buckets. | Outputs `web/public/data/top_movers_audit.json` with 0 operator/BE-series stocks and 100% deterministic $T-1$ bucket classification. |
| **Step 5: Triple-Barrier Empirical Validation (`factor_ic.py`, `study_jlaw.py`)** | `web/tools/factor_ic.py`, `web/tools/study_jlaw.py` | Evaluate all new factors (`clenowSlopeR2`, `fip63`, `sas10`, `ddr20Excess`, `rsi2`, `themeLsBreadth`) using Triple-Barrier (`+1.8 ADR` / `-1.0 ADR` / `5d`) and 3-day MFE across `2021–2024` (discovery) and `2025–2026` (OOS). | Generates updated `factor_ic` & `study_jlaw` ledger; only factors passing BH-FDR $\le 10\%$ and positive OOS expectancy graduate from `UNTESTED` to `SUPPORTED`. |
| **Step 6: 50-EMA MTF Determination, Break-and-Retest & NSE Microstructure Backtest (`structure.py`, `study_candidates.py`)** | `web/tools/structure.py`, `web/tools/footprint.py`, `tools/testlab/study_candidates.py` | Implement & backtest `ema50_determination_zone`, `ema50_break_retest_at` (vs single-bar `UR_RECLAIM`), `ema50_overhead_ceiling` target on `WASHOUT_RSI2`, `T1b NAV_FIX_POST_RMS_SWEEP` (`LAST_PRICE > CLOSE_PRICE > AVG_PRICE`), `T3 KYLE_INVERSE`, `T5 SHORT_COVER`, and `15m 50-EMA` LTF body-close entry (`W9`). | Pre-registered run in `study_candidates.py` across 250–500 choppy sessions reporting matched-control R-lift, ADR-unit lift, half-split stability, and BH-FDR $q$-values. |
