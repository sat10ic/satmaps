# Architecting SatMaps as a Polymorphic, Multi-Regime Quantitative and Neuro-Symbolic Research Desk for Asymmetric Alpha in Indian Equities

## 1. The Pathology of Deterministic Rule Clusters in Volatile Regimes

Traditional retail and semi-systematic trading systems rely on deterministic boolean rule clusters—rigid AND-gate checklists such as requiring price to sit above a 50-day Simple Moving Average (SMA), a 20-day Relative Volume (RVOL) above 1.5x, and a daily breakout above a static horizontal pivot. While these deterministic filters appear robust in in-sample bull-market backtests, they suffer from a fatal structural pathology when deployed live in non-stationary, choppy, or bear market regimes on the National Stock Exchange of India (NSE).

As established in quantitative practitioner literature, backtested pattern edges are not permanent physical laws; they are temporary statistical agreements contingent on regime stationarity and the behavior of the marginal counterparty. Every classical chart pattern implicitly assumes a patient, uninformed, or liquidity-providing counterparty on the other side of the trade. When the macro environment transitions into a high-volatility chop or liquidity flush, pairwise stock correlations spike toward 1.0, exit liquidity evaporates, and the marginal market participant becomes a constrained or forced seller driven by margin liquidations, mutual fund redemption pressures, or mechanical rebalancing. Under forced-flow conditions, static support levels and standard Volatility Contraction Pattern (VCP) pivot breakouts fail up to 80% of the time. Furthermore, published anomalies suffer an empirical out-of-sample edge decay of approximately 26% and a post-publication compression of 58% as algorithmic participants crowd the exact same deterministic triggers.

When an operator attempts to fix a failing deterministic screener by adding more static rules, the system falls into a dual-error trap. Tightening boolean thresholds to filter out false breakouts induces severe Type II errors that starve a small account of capital velocity and miss the initial explosive leg of new leaders, whereas loosening thresholds to capture volatile price swings induces catastrophic Type I errors that compound consecutive 1R stop-outs and adverse selection into an absorbing ruin barrier. In the current Indian equity environment—characterized by rapid sectoral rotation, violent intraday wicks, circuit-limit gaps, and high-frequency algorithmic liquidity sweeps around obvious moving averages—a static rule cluster cannot generate the asymmetric reward-to-risk (5R to 30R) required to compound a small capital base.

To transcend the limitations of static lab backtests, SatMaps (build_setups.py, archetypes.py, build_leaders.py, regime.py, and v01_sizing.py) must be re-engineered from a deterministic scanner into a Polymorphic Research-Desk State Machine. In software engineering and quantitative systems design, polymorphism allows a single unified interface to execute fundamentally different behavioral logic depending on the state of the environment and the intrinsic character of the asset. Rather than forcing every stock through a single rigid checklist, a polymorphic engine continuously ingests macro regime sensors, sectoral capital velocity, multi-week institutional delivery footprints, and stock lifecycle stage to dynamically instantiate the optimal "Teacher Engine" (Manas, Umang, Sakata/Dalton, or Chhirag), replace fixed lookbacks with state-space Kalman filters, and adjust stop-loss and profit-taking geometry in real time.

## 2. Deconstructing the Four Teachers into Polymorphic Engine Modules

The progression from Manas Arora to Umang (StocksGeeks), Sakata/Homma (augmented by Dalton's auction theory), and finally Chhirag Kedia represents an evolutionary ladder from deterministic capital protection to multi-dimensional behavioral price-volume synthesis. In a polymorphic architecture, these four methodologies are not competing philosophies; they are modular classes that inherit from a shared base risk protocol and activate selectively based on market state and stock character.

Engine Module & Complexity Tier

Core Analytical Focus

Primary Setup Archetypes

Stop-Loss & Risk Geometry

Optimal Regime & Horizon

SatMaps Integration Mapping

Tier 1: Manas Arora Engine (Easiest / Most Mechanical)

EOD settled price/volume, strict 1% risk math, 15-min open & 15-min EOD routine, GTT automation

SVRO (Settled Volume & Range Breakout), 20/50 EMA Pullbacks with VDU, Trend Continuation

Size = (0.01 * Capital) / (Entry - Stop); dynamic size cut if daily swing expands from 3-4% to 8-10%

Persistent Uptrends (Hurst > 0.55); Swing to Positional (1:20 to 1:30 asymmetric R:R)

Base wrapper for v01_sizing.py, MA_PULLBACK, and automated EOD GTT order generation

Tier 2: Umang (StocksGeeks) Engine (Intermediate / Breadth & Catalyst)

MBI-EM (Market Breadth Indicator Exposure Model), PEAD catalyst velocity, fractal early entries

Episodic Pivots (EP / PEAD), Recursions & Spurts (early fractal entries), Multi-TF IPO & Upper-Circuit plays

Triple-layered capital protection; larger size in big movers; quantified selling into strength

Transitional & Catalyst-Driven Regimes; 3 to 15 day velocity bursts

Upgrades regime.py breadth gating, EP_EVENT, EP_DELAYED, and archetypes.py stretch trims

Tier 3: Sakata / Homma & Dalton Engine (Advanced / Micro-Auction Structure)

Multi-bar candlestick psychology (Sakata Goho), TPO/Volume profile, Initial Balance (IB), Excess tails

Rising Three Methods (with NSE Delivery confirmation), 3-to-1 Profile Days, One-Timeframing, Open-Drive / Test-Drive

Stop below Day-1 Marubozu or Value Area Low (VAL); early exit on 2 closes below entry candle low

All Regimes (Trend continuation via San-po / 3-to-1; Range fade via Auction Failure)

Enhances footprint.py, barfi_15m.py, and snipes.py with auction acceptance and rest-bar delivery logic

Tier 4: Chhirag Kedia Engine (Apex / Behavioral & Fractal Context)

Bar-by-bar behavioral TA, Mother-Child pattern nesting, base freshness/stage, Depth-to-Duration proportionality

5-Class IPO Base Taxonomy (J-Curve, Flag, Shallow-Narrow, Deep-Wide, Bottom Carving), Cheat Entries, WIB in 4-8W Base

Narrow stops under internal Cheat pivots or shakeout lows; time-stops on dead bases

Choppy/Bear (via Cheat, U&R, & fresh IPOs) and Bull (early Stage-2 VCP/C&H)

Transforms build_ipo.py, build_leaders.py, and build_setups.py into a multi-timeframe context evaluator

### Tier 1: The Manas Arora Engine (Mechanical Survival and the SVRO Baseline)

The Manas Arora framework is the most straightforward to codify because it intentionally strips away discretionary ambiguity to solve the core operational constraint of a part-time operator: executing profitably alongside a demanding 9-to-5 career with only 15 minutes of screen time at the 09:15 IST market open and 15 minutes after the 15:30 IST close. The mathematical spine of this module is absolute downside determinism. Before scanning a single chart, the engine locks maximum risk per trade at 0.5% to 1.0% of current capital (for instance, ₹5,000 maximum loss on a ₹5,00,000 account) and computes exact share quantity via \text{Shares} = \lfloor \text{Risk Amount} / (\text{Entry Price} - \text{Stop Loss Price}) \rfloor. Empirical student data from the Fast & Fortunate (FAF) playbook demonstrates why this non-negotiable floor must govern SatMaps: with a 40% win rate and a 1:2 reward-to-risk ratio, a trader risking 1% per trade can withstand 45+ trades before hitting a critical drawdown, whereas risking 2% cuts survival to 18 trades, and risking 5% causes account ruin in just 6 trades.

On the setup side, the Manas module deploys three clean EOD-settled structures: Trend Continuation (breaking out of brief consolidations on above-average volume), Moving Average Pullbacks (retracing to the 20-day or 50-day EMA as selling volume dries up), and the signature SVRO (Settled Volume and Range/Resistance Optimization) setup, which triggers strictly on EOD settled price and volume data rather than noisy midday spikes. Crucially, while the Manas module enforces rigid mechanical stops via immediate post-entry Good-Till-Triggered (GTT) orders, it incorporates a vital polymorphic risk rule through Dynamic Volatility Scaling. If a stock that normally exhibits a 3-4% Average Daily Range (ADR) suddenly begins printing 8-10% daily swings, the engine automatically compresses position size and accounts for overnight gap risk prior to earnings or macro events. Within SatMaps, the Manas module serves as the Base Execution Class—managing GTT stop automation and hunting 1:20 to 1:30 R:R outliers when the broader market sits in a confirmed markup phase.

### Tier 2: The Umang (StocksGeeks) Engine (MBI-EM Gating, PEAD, and Fractal Recursions)

Moving up in complexity, the Umang (StocksGeeks) framework introduces two critical dimensions required to survive choppy Indian markets: quantified macro breadth gating and fractal early-entry mechanics. Standard breakout systems bleed capital because they fire signals indiscriminately when index breadth is deteriorating. Umang resolves this through the MBI-EM (Market Breadth Indicator - Exposure Model), which maps internal market participation across market structures to dictate when the environment rewards aggressive risk-taking versus when it mandates cash or contrarian reversal plays. Furthermore, Umang emphasizes Strategy-Constraint Compatibility: retail algorithmic and systematic operators fail when they copy high-frequency institutional models that require tick-level cleaning and low-latency execution; instead, small independent accounts possess a structural advantage in lower-frequency, multi-day swing horizons where wider spreads and EOD signals can be absorbed without implementation decay.

To generate high R:R without getting whipsawed on late breakout pivots, the Umang module replaces standard horizontal breakout chasing with three specialized mechanisms integrated into its execution flow. First, the engine targets Episodic Pivots (EP / PEAD), exploiting Post-Earnings Announcement Drift on stocks that gap up on transformative earnings or fundamental news, where institutional repricing forces multi-week continuation independent of broader index chop. Second, instead of waiting for the macro base high to clear—where retail stops are widest and institutional profit-taking begins—the engine executes Early Entries via Recursions and Spurts, identifying recursions (fractal micro-pullbacks and inside-bar volatility contractions nested inside an emerging impulse wave) and spurts (sudden velocity expansions off key moving average confluences) to enter with a fraction of the traditional stop distance. Third, when a stock exhibits high-conviction spurt characteristics (including multi-timeframe IPO structures and upper-circuit momentum candidates), the module enforces Triple-Layered Capital Protection and Selling into Strength, scaling up size in big movers while protecting capital across three tiers: an initial structural stop, rapid partial profit-taking into extension via quantified ADR multiples above the 5/10/21 EMA, and trailing the core position on closing moving average violations.

### Tier 3: The Sakata / Homma & Dalton Engine (Auction Microstructure and Multi-Bar Psychology)

The third tier synthesizes Munehisa Homma's 18th-century Sakata Goho (Five Methods of Sakata) with James Dalton's Market Profile auction theory and Indian NSE delivery-volume microstructure. Retail traders fail with candlestick patterns because they treat 1-bar or 2-bar shapes as standalone deterministic predictors without establishing structural context or volume-delivery validation. In a professional research-desk engine, Sakata methods are decoded as multi-session institutional inventory transfer cycles.

In the classic San-po (Rising Three Methods) with NSE Delivery Footprint, an established primary uptrend prints a Day 1 wide-range bullish Marubozu (opening near the low and closing with a Daily Closing Range \text{DCR} \ge 0.80) backed by surging total volume (\ge 1.5 \times \text{SMA}_{20}) and elevated NSE Demat Delivery (50-70%+). Days 2, 3, and 4 subsequently print small-bodied counter-trend or inside candles that stay strictly within Day 1's range. The polymorphic engine's decisive check occurs during this pause: both total volume and delivery volume must contract sharply during Days 2-4, proving that institutions are holding their demat inventory while only weak intraday hands book profits, before Day 5 triggers the continuation entry as price clears the rest cluster on a renewed spike in volume and delivery.

For bottoming and gap structures—San-sen (Three Rivers / Undercut Bottoms) and San-ku (Three Gaps)—rather than buying obvious support where institutional stop-clusters accumulate after 3-5 tests, the Sakata module waits for a Flush-and-Reclaim (Wright W6.20) or Oops Reversal (Trader's Handbook R40): price gaps or flushes below a multi-tested support level to sweep retail stops, prints a single-print buying tail (Dalton Row 6), and snaps back above the broken level on expanding volume. This integrates seamlessly with Dalton's 3-to-1 Auction Continuation and One-Timeframing. Using 30-minute Time-at-Price ([TAP30], periods A through M across the 375-minute NSE session from 09:15 to 15:30 IST), the engine evaluates the Initial Balance (IB) (periods A+B, 09:15-10:15 IST). When a stock exhibits an Initiative Buying Tail (2+ TPOs at the low), a positive Rotation Factor, and one-sided Range Extension above the IB, it forms a 3-to-1 Day, which historically trades above or within the prior Value Area in the first 90 minutes of the next session 94% of the time in Dalton's benchmark studies. On daily bars, the engine tracks One-Timeframing (L_t \ge L_{t-1} consecutively), holding the trend ruthlessly until the first bar undercuts the prior day's low.

### Tier 4: The Chhirag Kedia Engine (Behavioral TA, Mother-Child Fractals, and IPO Taxonomy)

Chhirag Kedia's framework represents the most sophisticated layer because it replaces rigid geometric rules with Behavioral Technical Analysis: diagnosing the psychological state of market participants (greed, trapped supply, urgency, and exhaustion) through the interplay of Context, Setup, and Entry. Every algorithmic action in the Chhirag engine is governed by a four-part utility function: Earn Money (capturing trend asymmetry), Save Capital (exiting at or before structural invalidation), Save Profit (trailing stops or selling into strength), and Save Time (deploying time-stops to avoid sitting through dead, over-extended consolidations).

To translate Chhirag's discretionary mastery into a polymorphic engine, SatMaps must implement Hierarchical Mother-Child Pattern Nesting alongside Depth-to-Duration Proportionality. A short-duration pattern cannot be evaluated in isolation; a Within-Inside-Bar (WIB) is merely a temporary pause that causes brief continuation, fails to settle overhead supply, and is insufficient cause for a positional trade. However, when a WIB forms at the exact right-side pivot location inside a 4-to-8 Week consolidation (or Darvas Box / Power Play), which itself is nested inside a multi-month Mother Pattern (such as an early-stage VCP or Cup & Handle), the WIB provides an asymmetric early entry with a micro-stop, allowing the engine to score setups as a hierarchical tree: \text{Score} = f(\text{Mother Stage}, \text{Intermediate Base}, \text{Child Trigger}). Simultaneously, the engine dynamically evaluates base depth against consolidation time. If a stock corrects more than 10% from its peak, a single bounce is untradeable because sharp falls trap buyers at higher levels who will dump supply on the first rally. For any base with Depth > 10%, the engine mandates systematic volatility reduction (successive contractions T_1 > T_2 > T_3 where each pullback is shallower than the prior). If base depth exceeds 40%, overhead supply is so severe that the stock is disqualified from standard breakout setups and reclassified into Bottom Carving, requiring months or years of base-building (exemplified by AWHCL forming a 52% deep, 2-year bottom-carving structure before breaking out). Conversely, if a stock spends too much time drifting sideways without systematic volatility tightening, it is flagged as "overdoing the base" and rejected via time-filter. Across all valid bases, the non-negotiable trigger condition is drastic volume dry-up (VDU) to negligible levels on downswings and red candles paired with extreme tightness in daily price spread.

Finally, the Chhirag module overhauls IPO trading via a 5-Class Polymorphic IPO Base Engine. Unlike seasoned equities burdened by years of institutional overhead supply, recent IPOs possess a structural edge driven by a fundamental value-price gap (quantifiable via IPO subscription multiples and issue pricing at the top of the band), low floating supply, and under-ownership by domestic and foreign institutions. Rather than applying a single rigid rule (such as SatMaps' current static IPO_BREAKOUT rule requiring base depth \le 28\%) or naively buying the listing-week high, the Chhirag module classifies listings into five behavioral regimes based on depth-to-duration proportionality. IPO Flags and J-Curve Formations capture high-velocity setups forming shortly after listing where strong demand absorbs initial profit-taking, capable of generating +230% post-breakout advances in 8 weeks (+340% total within 9 weeks of listing). Shallow and Narrow Bases form in 7 to 21 days with a controlled depth of 10-20%, exemplified by JYOTICNC forming a 15% deep base over just 8 days before a +200% breakout advance. Shallow and Wide Bases extend 3 to 8+ weeks with <20-25% depth, allowing moving averages to catch up and institutional sponsorship to accumulate quietly. Deep and Wide Bases (Cup & Handle / Market-Adjusted VCP) occur when broader market volatility forces a 20-35% correction over 2 to 9 months, requiring a distinct volatility-contraction handle or Cheat area before entry—such as QUADFUTURE forming a 29% deep base over 12 days during market turbulence and printing a tight supply-absorption pocket before breaking out. Lastly, IPO Bottom Carving isolates deep corrections (>40%) that require multi-quarter structural repair before any capital is risked.

## 3. Detecting Multi-Week Institutional Presence and Base Freshness on NSE

The single highest-leverage alpha source in Indian equities is the structural transparency of the NSE clearing corporation, which publishes daily Demat Delivery Volume (DELIV_QTY and DELIV_PER), Total Trades (NO_OF_TRADES), and Volume-Weighted Average Price (AVG_PRICE) in the EOD Bhavcopy, supplemented by real-time 30-minute session volume matrices and provisional/final FII and DII cash flow ledgers. Because institutions account for approximately 90% of market volume and cannot accumulate a ₹50 crore to ₹500 crore position in an Indian mid-cap or small-cap stock in a single print without locking the stock in a 5%, 10%, or 20% upper circuit, their footprint is inevitably smeared across days and weeks.

However, retail screeners consistently misread NSE delivery data due to four fatal errors: treating absolute delivery percentage as a signal (defensive FMCG and pharmaceutical stocks like HUL structurally print 70-80% delivery every day without directional edge), chasing the discovery spike day itself at 14:30 IST (buying directly from the informed operators who initiated the move), ignoring high-delivery red days (which represent institutional distribution rather than accumulation), and trading delivery spikes in a sideways Nifty regime where follow-through evaporates. To turn SatMaps into an institutional forensics desk, the presence engine (footprint.py, build_leaders.[span_33](start_span)[span_33](end_span)py, in_play.py) must synthesize five multi-day quantitative footprints.

### Relative Delivery Z-Score and Ticket-Size Expansion

Instead of screening for raw \text{DELIV\_PER} \ge 50\%, SatMaps must normalize delivery against the stock's own rolling 20-day and 50-day history while simultaneously measuring average trade size:

\text{Deliv\_Z}_t = \frac{\text{DELIV\_QTY}_t - \mu_{\text{Deliv}, 20}}{\sigma_{\text{Deliv}, 20}}, \quad \text{Ticket\_Size}_t = \frac{\text{TOTTRDQTY}_t}{\text{NO\_OF\_TRADES}_t}, \quad \text{Ticket\_Z}_t = \frac{\text{Ticket\_Size}_t - \mu_{\text{Ticket}, 20}}{\sigma_{\text{Ticket}, 20}}

Authentic institutional absorption occurs when \text{Deliv\_Z}_t \ge 2.0, \text{DELIV\_PER}_t \ge 50\%, \text{Ticket\_Z}_t \ge 1.5 (confirming large block tickets rather than retail herding), and the bar closes with a Daily Closing Range \text{DCR}_t = \frac{C_t - L_t}{H_t - L_t} \ge 0.70 and C_t > \text{AVG\_PRICE}_t (closing above the session's true VWAP). In small-cap names (Market Cap < ₹10,000 Cr, daily turnover \ge ₹5 Cr), any delivery spike must be automatically cross-referenced against the NSE Bulk and Block Deal archive to verify whether the print reflects genuine fund entry or a single pre-arranged promoter or operator swap.

### Intraday Session Volume Factor: The Staircase and The Lunch Anomaly

Institutional execution algorithms (TWAP/VWAP) leave a distinct signature across the 13 thirty-minute periods of the NSE trading day (Periods O/A from 09:15-09:45 IST through Period M from 15:15-15:30 IST). By computing the Session Volume Factor—defined as today's volume in thirty-minute period k divided by the 7-day rolling average volume of that exact same thirty-minute period k (\text{VF}_k = V_{t,k} / \bar{V}_{7,k})—the natural diurnal U-shape of market volume is stripped away. Rather than chasing a single 4.0x news spike that quickly mean-reverts, the engine scans for The Staircase, where institutional orders being worked quietly print consecutive thirty-minute sessions of elevated volume factor (for example, \text{VF}_{\text{A..F}} = [1.05, 1.30, 1.70, 1.85, 2.10, 1.45]) accompanied by >70% EOD delivery. Even higher predictive value resides in The Lunch Anomaly during Periods G, H, and I (12:15-13:45 IST). Because retail traders are largely inactive during the midday lull, a stock printing \text{VF}_k \ge 1.5\text{--}3.0 across periods G, H, and I with price holding tightly above daily VWAP provides the cleanest intraday tell of an institutional desk accumulating supply without moving the offer. Finally, The Closing Ramp across Periods J, K, L, and M (13:45-15:30 IST) captures institutional positioning into the close; because NSE official closing prices are determined by the last-30-minute VWAP (15:00-15:30 IST) and passive funds execute near the bell, a late-session lift with high DCR signals multi-day continuation.

### Multi-Week Accumulation vs. Distribution Asymmetry and Volume Step-Up

Over a 4-to-12 week base, the engine must quantify the Net Accumulation Delta across the 58 NSE industry groups. An Accumulation Day is logged when \text{Vol}_t > \text{SMA}_{30}(\text{Vol}), \text{DELIV\_PER}_t \ge 50\%, and price closes up with \text{DCR}_t > 0.50; a Distribution Day is logged when \text{Vol}_t > \text{SMA}_{30}(\text{Vol}) and either price falls >2% on elevated delivery (institutional liquidation) or rises on <30% delivery (speculative retail churn). Furthermore, SatMaps should implement TraderLion's Average-Volume Step-Up (R14: \text{SMA}_{50}(\text{Vol})_t / \text{SMA}_{50}(\text{Vol})_{t-60} \ge 1.5) alongside HV1 / HVE / HVIPO flags (volume exceeding the 250-session max, all-time max, or post-IPO-week max). When an HV1 + high-delivery ignition bar is followed by a 10-to-20 session consolidation where red-day volume contracts below 0.75 \times \text{SMA}_{20}(\text{Vol}) (VDU) and 10-day ATR compresses below 0.60-0.70x 50-day ATR, institutional lock-up of float is mathematically confirmed.

### Macro FII/DII Cash-Flow Convergence and Divergence Protocols

At the macro desk level, retail traders routinely get trapped by reading FII index futures Open Interest—which primarily reflects hedging against cash portfolios—or by reacting to provisional 12:30 PM estimates. SatMaps must ingest final 19:00 IST FII/DII Cash Market figures and apply a strict FII Net Cash Filter that treats daily cash flows between -₹1,500 Cr and +₹1,500 Cr as noise. When FII Net Cash exceeds +₹1,500 Cr (or streaks >3 consecutive sessions above +₹2,000 Cr) with DII convergence, the engine prioritizes Nifty 500 constituents in the top 3 rotating sectors that printed >60% delivery the prior session, entering only after the 09:20 IST 5-minute or 09:30 IST 15-minute candle closes above the prior day's high with first-15-minute volume exceeding 150% of its 15-minute average. Conversely, under The DII Contrarian Cushion—when FIIs sell aggressively in cash but DIIs (backed by structural domestic SIP inflows of ~₹32,490 Cr/month) buy >₹1,200 Cr net cash—retail shorts are systematically squeezed within 2-3 sessions. In this divergence state, the engine halves base position size (0.5x) to account for higher variance and hunts Undercut & Rally setups in domestic institutional favorites. Additionally, a hard VIX and Expiry Veto disables raw FII/DII flow-chasing whenever India VIX exceeds 18-20 or during F&O expiry rollover week, as institutional cash flow data lags actual repositioning by 24 hours in high-volatility environments.

### Quantifying Stock Freshness, Stage, and Time-in-Base

A polymorphic engine must never pay the same multiple or take the same breakout risk on a late-stage, crowded stock as on a fresh leader. SatMaps quantifies Freshness and Stage by combining Weinstein / Minervini Stage-2 Alignment—requiring a weekly close above a rising 30-week SMA, daily 50 EMA > 200 EMA, and price within 15% of the 52-week high preceded by a Stage-1 horizontal base—with automated Base Counting since Stage-2 Ignition. First- and second-stage bases receive a 1.25x conviction weight, third-stage bases are capped at 0.75x, and fourth-stage or later bases are vetoed for breakout entries and restricted to climax-top reversals or mean-reversion.

Freshness is further refined via Touch-Count Decay on Moving Averages: as codified in The Trader's Handbook (R42), the first pullback touch of the 50-day SMA (or 10-week SMA) after a fresh base breakout is the highest-probability institutional reload zone, whereas second and third touches carry progressively higher failure odds as the trend ages. Similarly, in Dalton and Wright's frameworks, a horizontal support level tested 3-5 times is not strong support, but rather a crowded stop-cluster waiting to be flushed. Finally, Relative Strength (RS) New High Before Price (rsBefore) and Drawdown Resilience isolate true institutional freshness during index corrections (>10% drawdown). A "Beach Ball Under Water" (Pryzby Row 6; Trader's Handbook R26-R28) is flagged when a stock beats the Nifty 500 on 60%+ of correction days, holds above its 21-day EMA while the index undercuts its 21-EMA, and prints a new high on its Mansfield or Ratio RS line before price clears its base pivot.

## 4. Quantitative State Estimation: Kalman Filters, Hurst Regimes, and Non-Ergodic Risk

To eliminate the rigidity of fixed-period moving averages and static rule thresholds, SatMaps must embed three rigorous quantitative methods directly into its signal and sizing core.

### State-Space Kalman Filtering for Zero-Lag Trend Velocity and Dynamic Support

Standard moving averages (10 EMA, 21 EMA, 50 SMA) weight all historical observations within an arbitrary window equally, creating a severe trade-off between lag (missing the turn) and whipsaw (getting shaken out in chop). A 2D Local Linear Trend Kalman Filter replaces static moving averages by modeling price as a noisy observation z_t of two hidden state variables: the true underlying price level L_t and the instantaneous trend velocity (slope) T_t:

\begin{bmatrix} L_t \\ T_t \end{bmatrix} = \begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix} \begin{bmatrix} L_{t-1} \\ T_{t-1} \end{bmatrix} + \begin{bmatrix} w_{L,t} \\ w_{T,t} \end{bmatrix}, \quad z_t = \begin{bmatrix} 1 & 0 \end{bmatrix} \begin{bmatrix} L_t \\ T_t \end{bmatrix} + v_t

where \mathbf{w}_t \sim \mathcal{N}(\mathbf{0}, \mathbf{Q}_t) represents process noise (with level variance Q_L and slope variance Q_T) and v_t \sim \mathcal{N}(0, R_t) represents measurement noise.

This state-space formulation mathematically outperforms a traditional moving average in SatMaps because at each daily or 15-minute bar, the Kalman filter evaluates the innovation (prediction residual) e_t = z_t - \hat{L}_{t|t-1}. A price bar that conforms to the existing trend updates the state cheaply; a bar that surprises the model triggers a rapid update scaled by the Kalman Gain \mathbf{K}_t = \mathbf{P}_{t|t-1}\mathbf{H}^T (\mathbf{H}\mathbf{P}_{t|t-1}\mathbf{H}^T + R_t)^{-1}. By incorporating the Myers-Tapley / Stengel Noise-Adaptive Covariance Matching method over a sliding 10-day window (N=10), Q_t and R_t self-adjust to real-time volatility without manual parameter curve-fitting, operating within the robust "trend-following plateau" of low Q_L and very low Q_T during persistent trends while adapting when volatility spikes.

In SatMaps, the 2D Kalman Filter provides four polymorphic primitives that replace static moving average rules. First, the Velocity Filter (T_t > +T_{\text{thresh}}) eliminates whipsaws around flat moving averages by requiring positive, statistically significant trend velocity before arming Manas or Umang continuation setups. Second, the Non-Chasing Entry Gate (Residual Z-Score) computes Z_{\text{res}, t} = (z_t - L_t) / \sqrt{P_{L,t}} and only triggers pullback or recursion entries when velocity T_t > 0 and Z_{\text{res}, t} \in [-0.5, +0.5]—mathematically ensuring the operator buys near true value L_t rather than chasing an extended candle. Third, Posterior Uncertainty Sizing (P_t) uses the filter's own state estimation variance P_t to scale position size inversely with \sqrt{P_t}. Fourth, a Regime-Adaptive Trailing Stop replaces static 10/21 EMA close trails with L_t - k\sqrt{P_{L,t}}, which automatically tightens when trend velocity flattens (T_t \to 0) and widens slightly to absorb noise during high-velocity expansion.

### The Generalized Hurst Exponent (H) and Correlation Sensor as Master Regime Router

While Kalman filters optimize stock-level trajectory, a Kalman filter still outputs a slope in directionless, range-bound markets, which can generate whipsaws if not gated by a macro memory sensor. As specified in Ryan Wright's framework (W7.10, W7.11, W7.25, W7.26), the master switch separating trend/breakout habitats from mean-reversion/chop habitats is the Generalized Hurst Exponent (H) paired with Mean Pairwise Universe Correlation (\bar{\rho}). Using log-prices p_t = \ln(C_t) over lag intervals \tau \in [2, 20] trading days (the empirically optimal short-memory window that avoids long-lag sample distortion), the variance of lagged differences scales as:

\text{Var}(\tau) = \langle |p_{t+\tau} - p_t|^2 \rangle \propto \tau^{2H} \implies \ln\left(\text{Var}(\tau)\right) = 2H \ln(\tau) + c

Regressing \ln(\text{Var}(\tau)) onto \ln(\tau) via Ordinary Least Squares yields H = \text{slope} / 2.

Macro Regime State & Quantitative Sensors

Active Teacher Modules & Permitted Setups

Polymorphic Exit & Stop Geometry

Sizing Multiplier Matrix (Cold / Neutral / Hot)

Persistent / Trending State (Hurst > 0.55, Correlation < 0.40, India VIX < 18, Nifty > 200 SMA & 21 EMA)

Manas SVRO, Pryzby 5R Base & HTF, Umang Spurts & PEAD, Chhirag Shallow-Narrow IPOs, Sakata San-po / Dalton 3-to-1

Hold original stop until +2.5 to +3.0R extension; trail 21 EMA (2-close rule) or Kalman level; trim 10-20% at >20% above 5-EMA

Cold: Type II/III at 0.5x (No Type I) Neutral: I: 0.75x, II: 1.0x, III: 1.5x Hot: I: 1.0x, II: 1.5x, III: 2.0x (Cap 2.0x)

Random Walk / Transitional Squeeze (Hurst 0.45-0.55, Correlation 0.40-0.65, India VIX 18-24)

Umang EP / PEAD (Gap >= 5%, RVOL >= 3x), Neidich Launch Pad (5-MA convergence), Chhirag WIB in 4-8W Mother VCP (ADR10/ADR50 <= 0.60, Deliv_Z >= 2.0)

Trim 1/3 at +2R or 2.0x ADR stretch above 21 EMA; move stop to breakeven after T1 trim; trail 10 EMA close

Throttle Cut (0.5x-0.75x) applied to Neutral/Hot tiers; reject all unconfirmed Type I technical breakouts

Anti-Persistent / Choppy or Bear State (Hurst < 0.45 or Correlation near 1.0, India VIX >= 25, Nifty < 200 SMA)

Standard Breakouts Hard-Gated OFF (W7.11). Active: Flush-and-Reclaim (W6.20), Oops Reversal (R40), Undercut & Rally, Chhirag Deep-Base Cheat, Post-FLUSH 20-EMA Reclaim

Offensive profit harvesting: sell 50% at +5% or +1R to +1.5R, move stop immediately to breakeven; exit early on 2 consecutive 15-min closes below entry low

Defensive / Pilot Mode (0.25x-0.50x) or Cash; Type II/III fusion setups only; 50% size cut on overnight holds

When the sensors indicate a Persistent / Trending State (H > 0.55, \bar{\rho} < 0.40, India VIX < 18), past movements are statistically likely to continue, so the Polymorphic Router sets the Exposure Throttle to full or expanded size (EXPANDING), activating Manas SVRO, Pryzby High Tight Flags and 5R Base Breakouts, Umang Spurts, and Chhirag Shallow-Narrow IPO breakouts. In a Random Walk / Transitional Squeeze State (H \in [0.45, 0.55]), breakouts are selectively permitted only when preceded by extreme volatility compression (\text{ADR}_{10} / \text{ADR}_{50} \le 0.60, converging 10/21/50/65/200 Launch-Pad MAs, and \text{Deliv\_Z} \ge 2.0) or N-factor Earnings Episodic Pivots. Conversely, when the sensors detect an Anti-Persistent / Choppy or Bear State (H < 0.45 or \bar{\rho} \to 1.0), standard pivot breakouts are hard-gated OFF (Wright W7.11). In this hostile regime, the router switches SatMaps into CHOPPY / DEFENSIVE polymorphism: entries shift exclusively to Undercut & Rally (U&R), Flush-and-Reclaim (buying after stops below obvious 50/200 SMAs or prior lows are swept and reclaimed on a volume spike), Larry Williams Oops Reversals, Chhirag Deep-Base Cheat Entries (buying near support inside the base before the overhead resistance pivot), and Post-FLUSH Index Reclaims (Pryzby Row 4: waiting for the index to overtake its 20-EMA, 10-EMA crossing 20-EMA, and holding the 20-EMA retest). Simultaneously, exits switch from wide 21-EMA trails to Offensive Profit Harvesting, selling 33-50% at +1R to +2R or +5% (Trader's Handbook R70) and trimming aggressively whenever price stretches 2.0 \times \text{ADR} above the 21-EMA or 20% above the 5-EMA (Pryzby Row 45).

### Why Standard Sharpe Fails Small Accounts—and the Non-Ergodic Sizing Replacement

For a small account seeking asymmetric compounding in India, maximizing the standard Sharpe ratio is a mathematical trap. Standard Sharpe (\text{Excess Return} / \sigma) assumes normally distributed, serially independent returns and penalizes upside volatility equally with downside volatility. A breakout or PEAD strategy that loses small (-1R) on 60-65% of trades and captures +5R to +30R right-tail outliers will exhibit high return variance \sigma, depressing its textbook Sharpe ratio, whereas a negative-skew strategy (such as selling volatility or taking tiny scalps with wide stops) prints a seductive Sharpe of 2.0-3.0 right up until a fat-tailed 6\sigma\text{--}25\sigma regime shock wipes out the account.

SatMaps must therefore partition performance metrics into three distinct functional roles. Rather than using Sharpe to reject positively skewed setups, the engine uses the Rolling 60-Day Sortino and Sharpe Ratio as an Earned-Leverage and Smoothness Gate (Wright W3.36, W3.37, W6.29) computed on the operator's realized equity curve, permitting risk-stepping (moving from 0.5% to 1.0-1.5% risk per trade) only when the realized equity curve demonstrates low downside turbulence. Second, because capital is a scarce constraint in a small account, when two setups offer similar net expectancy, the engine ranks candidates by Return per Capital-Day (Velocity Metric, Wright W3.53) via \text{Velocity} = \frac{\text{Expected Net } R}{\text{Expected Holding Days}} to maximize turnover and compounding frequency. Third, the engine governs position sizing through Non-Ergodic Geometric Growth (G) and Discounted Fractional Kelly on Adjusted Risk Capital. Trading is non-ergodic—the ensemble average across 1,000 traders does not equal the single time-path lived by one account, which faces an absorbing ruin barrier. Because compounded growth is governed by volatility drag:

G \approx R_{\text{arith}} - \frac{\sigma^2}{2} \quad \left(\text{and under leverage } L: \; G(L) \approx L \cdot R_{\text{arith}} - \frac{L^2 \sigma^2}{2}\right)

a +50% gain followed by a -50% loss yields -25%, and an equal-odds +50% / -40% game has a negative log growth rate of -0.053 per flip, losing ~65.1% of capital over 20 flips (1.5^{10} \times 0.6^{10} = 0.349) despite a +5% arithmetic expected value.

To guarantee path survival while pressing asymmetric edges, SatMaps (v01_sizing.py and risk_limits.py) must implement Wright's Adjusted Risk Capital (\text{RC}_t) and Tiered State Machine. Under the Backtest Haircut and Quarter-Kelly Cap (W5.01, W5.02, W8.30), the engine discounts historical setup win rate p by 10-15% and payoff ratio b = W/L by 20-30% (p_{\text{adj}} = 0.85p, \; b_{\text{adj}} = 0.75b), computes the R-multiple Kelly fraction f^* = p_{\text{adj}} - \frac{1 - p_{\text{adj}}}{b_{\text{adj}}}, and caps live allocation at Quarter- to Half-Kelly (0.25 f^* to 0.50 f^*), which retains 75% of maximum geometric growth while slashing variance by 75%. This fraction is applied to an Adjusted Risk Capital Base (W5.06, W5.07, W5.15), where starting Risk Capital \text{RC}_0 is defined as the maximum tolerated annual drawdown (for example, 20% of account equity) and updated daily as \text{RC}_t = \text{RC}_0 + \text{YTD Realized P\&L}. This creates a mathematical call-option payoff on the year: risk automatically compresses in drawdown and expands using house money when YTD P&L is positive.

Daily sizing is further modulated by the Performance State and Setup Fusion Multiplier (W7.68-W7.71), which classifies the operator's state from the equity curve and last 5 trades into Cold (drawdown >3% from peak or 3+ losses in last 5 trades), Hot (within 1% of peak and 3+ wins in last 5), or Neutral, and crosses it with Setup Fusion Grade—Type I (technicals only), Type II (technicals + catalyst/narrative), or Type III (full 5-lens fusion: technicals + catalyst + fundamentals + institutional delivery + sector/regime alignment)—while capping correlated theme risk at 10% of \text{RC}_t. Finally, NSE Gap-Through and Friction Accounting (W1.07, W3.43, W5.20) adds a 10-20% volatility buffer to stop distance when computing share size (\text{Qty} = \lfloor \frac{\text{Risk Budget}}{\text{Stop Distance} + \text{Buffer}} \rfloor) to protect against overnight gaps or lower-circuit freezes, while deducting explicit Indian friction (STT, exchange turnover charges, SEBI fees, stamp duty, GST, and brokerage) plus implicit slippage from every setup's expected R.

## 5. Neuro-Symbolic LLM and Vision-Language Model Integration for the 9-to-5 Operator

A critical operational bottleneck noted in Ryan Wright's ledger (W8.25) is that part-time attention in discretionary trading typically produces losses over a meaningful sample because the operator reacts late to intraday noise, leaves stale orders open, or chases midday breakouts during work meetings. However, as Manas Arora's 9-to-5 protocol and Umang's low-frequency constraint analysis prove, combining EOD deep preparation with first-15-minute (09:15-09:30 IST) execution and automated GTT/API guardrails completely neutralizes this disadvantage. Modern Large Language Models (LLMs) and Vision-Language Models (VLMs) serve as the force-multiplier that transforms SatMaps into an autonomous 24/7 research desk.

### Why Naive VLM Chart Reading Fails—and How to Fix It

Recent 2026 empirical benchmarks auditing frontier Vision-Language Models on candlestick chart recognition (such as Martingale Doppelgänger-Eval and Antonov's 2026 audit) demonstrate a crucial vulnerability: when a VLM is fed a raw, unannotated candlestick chart and prompted to "find setups and predict direction," it suffers from pareidolia, confirmation bias, and spatial scaling errors—hallucinating VCPs in random walks just as human retail traders do. Conversely, pure Python quantitative code excels at exact arithmetic (computing Kalman slopes, Hurst exponents, and Delivery Z-scores) but struggles with holistic visual gestalt: judging whether a 6-month mother base looks "clean and orderly" versus "loose, erratic, and gap-prone" (Trader's Handbook R16; Chhirag's spread-tightness and character check).

The solution for SatMaps (building directly upon existing modules like advisor_gemini.py, build_clean_visual_previews.py, in_play.py, snipes.py, and notify.py) is a Neuro-Symbolic Dual-Pass Pipeline where deterministic and stochastic Python code handles mathematical filtering and bounding-box annotation, and the VLM/LLM acts as a Visual Character Auditor, Catalyst Synthesizer, and Red-Team Risk Officer.

Operational Window (IST)

Operator Availability

Quantitative Python Engine Task (web/tools/)

LLM / VLM Neuro-Symbolic Agent Task (advisor_gemini.py)

Execution & Risk Output

Phase 1: EOD Deep Research (18:00 - 21:30 IST)

Post-work review (15-30 mins)

Ingests NSE Bhavcopy, DELIV_QTY, FII/DII cash, computes Hurst, correlation, Kalman states, filters 2,000+ stocks to top 15-20 candidates, and renders standardized multi-pane chart cards (build_clean_visual_previews.py).

VLM Visual Audit: Grades multi-pane charts on Chhirag Mother-Child nesting, right-side VDU cleanliness, and "clean trender vs. choppy gapper" character. LLM Catalyst & Pre-Mortem: Parses NSE filings/earningspulse.ai for N-factor guidance/EPS (>= 25%) and writes Wright's Counterparty & Pre-Mortem audit.

Outputs ranked trade_plan_YYYY-MM-DD (Focus 1-3 names) with exact trigger, structural stop, Stop_ADR <= 1.5, 5R target check, and share count.

Phase 2: Pre-Open & Opening Drive (09:00 - 09:30 IST)

Active 15-min window before day job

Monitors 09:00-09:08 IST pre-open equilibrium ([VAP] hidden tails), runs barfi_15m.py at 09:30 IST to check 15-min ORB, gap-hold vs. gap-fill odds, and first-15-min Volume Run-Rate (>= 150%).

Real-Time Alert Synthesis: Evaluates overnight global/GIFT Nifty drift and morning corporate announcements; verifies all 4 pre-entry journal fields are populated before 09:15 IST (Wright W2.12).

Fires 09:30 IST confirmation via notify.py; places automated Dhan API buy-stop / limit snipes.py and immediate GTT hard stop-loss orders.

Phase 3: Intraday Headless Watch (09:30 - 15:15 IST)

Operator at day job (Zero screen time)

Computes 30-min Session Volume Factor (Periods A-L) to detect "The Staircase" and "The Lunch Anomaly" (12:15-13:45 IST); monitors intraday stops, -2R daily lock, and 12:00 IST off-watchlist entry ban.

Anomaly Triage: Filters out off-plan market noise (Wright W4.40). Only dispatches a concise mobile summary if a pre-planned watchlist stock triggers a Lunch Anomaly accumulation staircase or approaches an extension trim target.

Headless GTT execution; automatic size halving after 3 consecutive losses; blocks any unscheduled midday impulse orders.

Phase 4: Closing Auction & Hygiene (15:15 - 15:35 IST)

2-min mobile check or fully automated

Evaluates Period M (15:15-15:30 IST) closing VWAP lift, checks daily close against trailing 10/21 EMA or Kalman level (Pryzby Row 41), and cancels all unfilled intraday resting orders at 15:30 IST (Wright W5.26 / W8.26).

Post-Close Execution Audit: Compares actual broker fills against model decision prices to log implicit slippage, early/late exit deviations, and process compliance score (1-10).

Cleans order book (open_intraday_orders = 0); updates Adjusted_RC and performance state (Hot/Neutral/Cold) for the evening run.

### Engineering the Multi-Modal Prompt and Visual Card Specification

To make the VLM (advisor_gemini.py) genuinely additive during the EOD build, build_clean_visual_previews.py must feed the model a standardized 3-tier composite image alongside a structured JSON payload of exact metrics. The top pane renders the Weekly Context (Mother Pattern) across a 2-year weekly candlestick chart with the 30-week SMA, 10-week SMA, and Mansfield RS line plotted, allowing the VLM to visually verify Chhirag's Mother Pattern, Stage-2 freshness, and overhead trapped supply zones. The middle pane renders the Daily Setup (Child Pattern) across a 120-session daily candlestick chart with the 10 SMA, 21 EMA, 50 SMA, 200 SMA, the 2D Kalman Level L_t (with \pm 1\sqrt{P_t} uncertainty bands), and algorithmically drawn bounding boxes highlighting the base high, base low, depth percentage, duration in days, and Cheat pivot level. The bottom pane renders the Institutional Footprint via dual stacked histograms showing Total Volume with its 20-day SMA (colored green for \text{DCR} \ge 0.50 and red for \text{DCR} < 0.50) and NSE Delivery Z-Score bars highlighting \text{Deliv\_Z} \ge 2.0 spikes alongside VDU < 0.75x dry-up pockets.

The VLM is then instructed via a strict schema prompt to act as a hostile quantitative committee, implementing Wright's 3-Gate Arbitration—Optimist, Pessimist, and Accountant—from W3.59, plus Pre-Mortem analysis from W2.14 and W6.17. In the Visual Character Check, the VLM rejects any chart exhibiting "choppy trader" pathology, such as frequent gap-downs below prior lows, wide loose spreads in the right side of the base, or V-bottom bounces from >25% depth that lack a multi-day right-side volatility contraction handle. Simultaneously, under the Counterparty and Mechanism Gate (Wright W1.10, W3.12, W4.02), the LLM must explicitly articulate who the constrained counterparty is—for instance, identifying a post-earnings PEAD mispricing with 3.8x HV1 volume and 68% delivery where short-term traders are under-positioned, or a flush below a 50-DMA tested 4 times that sweeps retail stop clusters before reclaiming on a 2.2x Delivery Z-score. If no structural mechanism or constrained counterparty can be named, the setup is automatically downgraded to Type I or vetoed.

## 6. Actionable Engineering Roadmap for the SatMaps Codebase

To immediately bridge the gap between SatMaps' current implementation and this polymorphic research-desk architecture—specifically resolving the empirical code conflicts and high-priority gaps identified in the rule ledgers—the engineering roadmap is structured across four sequential codebase upgrades.

SatMaps Target Module

Current Codebase State / Conflict

Polymorphic Upgrade Specification

Primary Benchmark & Rule Source

regime.py & build_monitor.py

Uses breadth > SMA50 as context only ("never a gate"); labels FLUSH, STRIKE, RECOVERY, NORMAL by day count without reclaim trigger.

Add 20-lag Hurst (H), 20-day pairwise correlation (\bar{\rho}), India VIX 20 gate, Index SMA200 master gate, 21-EMA cycle switch (2-close OFF rule), and 4-step Post-FLUSH 20-EMA reclaim trigger.

Wright W4.30, W7.10, W7.26; Pryzby Rows 1, 4; Trader's Handbook R80-R83

build_setups.py & build_ipo.py

Maintains 18 flat setup types (violating 1-3 specialization); IPO_BREAKOUT uses static <= 28% first-base depth.

Refactor 18 setups into 4 Teacher Classes; expand build_ipo.py to Chhirag's 5-class depth-to-duration taxonomy + initial-high breakout; add Oops Reversal (R40), Launch Pad (R31), and Flush-and-Reclaim (W6.20).

Chhirag IPO Study; Pryzby Rows 63-66; Trader's Handbook R31, R35, R40; Wright W6.20

footprint.py & barfi_15m.py

Computes HDU_DCR and 15-min bars, but lacks 250-day HV1 max, 50-day volume step-up, and 30-min session profile logic.

Add HV1/HVE/HVIPO (Vol > 250-day max), Volume Step-Up (SMA50_t / SMA50_t-60), 30-min Session Volume Factor Staircase & Lunch Anomaly (Periods G-I), and Dalton 3-to-1 / IB extensions.

Dalton Rows 1-4, 25; Trader's Handbook R14, R23-R24; NSE Session Scanner

archetypes.py & build_clean_visual_previews.py

Direct Conflict: archetypes.py:328 moves stop to breakeven at +1R after T1; previews.py:930 uses a 2.5R focus reward floor.

Make breakeven stop regime-polymorphic (+1R in CHOPPY, delay until +2.5 to +3.0R extension in EXPANDING); add Per-Stock MA Respect selector (R11) & 2D Kalman trail; test 5.0R vs 2.5R floor with <= 1.5% pivot distance.

Pryzby Rows 38, 42, 44, 45; Trader's Handbook R11, R47, R54, R73; Kalman 2D Model

v01_sizing.py & risk_limits.py

Uses static CURRENT_RISK_PCT = 0.005 and basic open_risk_pct without YTD adjusted risk capital or performance state multipliers.

Implement RC_t = RC_0 + YTD_PnL, Cold/Neutral/Hot * Type I/II/III multiplier matrix, 10-20% gap/volatility stop buffer, 5% total heat cap, 10% correlated theme cap, and N >= 380 sample gate.

Wright W3.31, W4.49, W5.06-W5.20, W7.43-W7.71; Pryzby Rows 52-53

### Phase 1: Upgrading regime.py and build_monitor.py into a Polymorphic Router

The first priority is upgrading the existing FLUSH, STRIKE, RECOVERY, and NORMAL day-count states in regime.py with three continuous daily quantitative sensors computed across the Nifty 500 and Nifty Midsmallcap 400 universe: the 20-lag Generalized Hurst Exponent (H), the 20-day Mean Pairwise Universe Correlation (\bar{\rho}), and the India VIX percentile and 20-level gate (Wright W4.30, W7.10, W7.26). While regime.py currently treats breadth above the 50-day SMA as context only ("never a gate"), the research desk must test and deploy the Index SMA200 Master Gate alongside the Index 21-EMA Cycle Switch, which turns ON when Nifty closes above its 21-EMA and switches OFF on two consecutive closes below the 21-EMA with the second close below the prior day's low (Trader's Handbook R80-R81). To capture explosive market turns after bear flushes without catching falling knives, regime.py should incorporate Pryzby's 4-step Post-FLUSH Reclaim Trigger—requiring an Index close above the 20-EMA within 10 sessions of a FLUSH day, confirmed by the 10-EMA crossing above the 20-EMA and a successful 20-EMA retest hold—paired with the Day 4-6 Cycle Stress Test (R83) in build_monitor.py to automate progressive exposure scaling at the birth of a new cycle.

### Phase 2: Refactoring build_setups.py, build_ipo.py, and footprint.py for Polymorphism

In its current state, build_setups.py maintains 18 flat setup types, creating maintenance sprawl and directly conflicting with the core specialization rule in The Trader's Handbook (R35: master 1 to 3 setups). These 18 setups should be refactored into the four regime-routed Teacher Classes (Manas, Umang, Sakata/Dalton, and Chhirag). Within footprint.py, institutional presence detection must be expanded by adding TraderLion's Average-Volume Step-Up (\text{SMA}_{50}(\text{Vol})_t / \text{SMA}_{50}(\text{Vol})_{t-60}), HV1 / HVE / HVIPO 250-day maximum volume detectors (R23-R24), the 20-Day Net Accumulation/Distribution Day Delta, and the 30-minute Session Volume Factor Staircase and Lunch Anomaly detectors across periods G, H, and I. Simultaneously, build_ipo.py must replace its static \le 28\% first-base depth cutoff in IPO_BREAKOUT with Chhirag's 5-class depth-to-duration matrix—supporting 7-21 day Shallow-Narrow bases at 10-20% depth, IPO Flags, and volatility-adjusted Deep Bases up to 30-35% when accompanied by a right-side VDU Cheat pocket, alongside Pryzby's Initial-High Breakout and prospectus subscription demand scoring. Finally, to ensure the engine generates alpha during choppy or bear phases, Phase 2 introduces Flush-and-Reclaim (Wright W6.20), Larry Williams Oops Reversal (R40: gap below prior low followed by an intraday/EOD reclaim of the prior low), Andre Neidich's Launch Pad (R31: tight convergence of the 10 SMA, 21 EMA, 50 SMA, 65 EMA, and 200 SMA with group count confirmation), and Dalton's 3-to-1 Day continuation.

### Phase 3: Resolving Exit Conflicts in archetypes.py and Embedding Kalman Trails

A critical empirical conflict uncovered in the codebase audit is that archetypes.py:328 moves the stop-loss to breakeven immediately after taking 1/3 profit at +1R, which directly contradicts Shake Pryzby's rule (Row 44: do not move the stop to breakeven until the stock has genuinely extended, as early moves guarantee shakeouts) and The Trader's Handbook (R54: wait until 2-3R profit in strong markets, moving faster only in weak or choppy tape). SatMaps must resolve this conflict by making the breakeven trigger polymorphic: in CHOPPY regimes (H < 0.45), the engine moves the stop to breakeven immediately after a +1R or +5% partial trim; in EXPANDING regimes (H > 0.55), the engine holds the original structural stop until +2.5R to +3.0R extension is achieved. Furthermore, instead of hardcoding EMA10 or EMA21 trails across all stocks, archetypes.py should implement Per-Stock MA Respect Selection (R11)—measuring the historical percentage of pullbacks over the prior 250 sessions that closed back above the 10 EMA, 21 EMA, 50 SMA, or 2D Kalman level L_t, and dynamically assigning the trailing stop to the specific curve the stock respects (using the two-consecutive-close rule below EMA21 from R55). On the offensive sell side, adding Pryzby's 20% Extension Rule above the 5-EMA (Row 45) and the 20-25% Base-Extension Trim (R73) will systematically lock in windfall gains before parabolic reversals. In parallel, the lab must run an immediate head-to-head backtest comparing the current build_clean_visual_previews.py:930 focus requirement of 2.5R against Pryzby's strict 5.0R minimum reward floor across EP, HTF, UR, and IPO setups, conditioned on entry fills occurring within 1.5% of the pivot (flagging entries >1.5-3.0% above pivot as late chases per R47).

### Phase 4: Hardening v01_sizing.py and risk_limits.py with Non-Ergodic Guardrails

The final phase hardens the risk and execution layer so that a small Indian account can compound asymmetrically without risking an absorbing barrier breach. In v01_sizing.py, the static CURRENT_RISK_PCT = 0.005 parameter must be upgraded to compute dynamic rupee risk from Adjusted Risk Capital (\text{RC}_t = \text{RC}_0 + \text{YTD\_PnL}), modulated daily by the Cold / Neutral / Hot performance state machine and Setup Fusion Tier (Type I, II, III). In risk_limits.py, the engine must enforce Pryzby's hard 5% total open portfolio heat cap (open_risk_pct <= 0.05, Row 53) alongside Wright's 10% maximum combined stop-risk cap across correlated theme or sector groups (W5.18, W7.49). To account for NSE microstructure hazards, the sizing calculator must append a 10-20% stop-distance buffer on volatile small-caps (W7.43), enforce a 20% maximum position size cap in Stage-2 trends (R64), and trigger an automatic pre-earnings trim (25-50% reduction) when an NSE board meeting intimation for quarterly results falls within 2 sessions (R78, W8.28). Finally, the research desk must install Wright's Minimum Sample Gate (N \ge 380 backtest trades for \pm 5\% binomial confidence via n = z^2 p(1-p)/e^2, and N \ge 100 live journaled trades before unlocking conviction-based sizing above 1R) alongside an automated Friday post-15:30 IST Rule Confusion-Matrix Audit (W4.60-W4.61) that tracks the shadow forward returns of blocked signals against executed trades—ensuring that SatMaps continuously adapts its polymorphic weights based on empirical net expectancy after Indian market friction.

## 7. Exhaustive Rule & Codebase Nuance Inventory Across the Core Ledgers (655+ Rules)

To ensure zero loss of fidelity across the 655 individual rule specifications contained in the four core markdown ledgers (420 rules in Wright, 122 in Trader's Handbook, 66 in Pryzby, and 47 in Dalton), this section catalogs the granular trading setups, parameter vetoes, and exact SatMaps .py codebase hooks that sit beneath the high-level architecture.

### 7.1 traders_handbook.md (122 Rules, R01–R121): Codebase Mappings & Tactical Nuances

#### Specific SatMaps Codebase Mappings

vendor/usic_setups.py (hvc_reclaim): Currently hardcodes vol_mult=2.5, whereas R23–R24 defines three distinct extreme-volume edges that must be added: HVE (Highest Volume Ever), HVIPO (Highest Volume since IPO week), and HV1 (Highest Volume in 250 sessions, paired with \text{DCR} > 40\%, positive daily return, and a rupee turnover floor).

build_leaders.py: Implements vcp (swing highs at line 74, vcp.pivot), rsBefore (line 143: RS line at new high while price is below its high), rsChg20, adrDefinition, and TT8 (Minervini 8-check Trend Template). However, R89's 3-Month RS Rating Leaderboard is marked NEW (only rsChg20 currently exists).

build_setups.py & archetypes.py: Implements features.pullback_vdu, SQUEEZE (\text{rvol} \le 1.25, ranges < 80%), FLAT_BASE_CHEAT, BASE_ON_BASE, MA_PULLBACK, MA_RECLAIM, UNDERCUT_RALLY, D2_CONTINUATION, AVWAP_PP (swing-low anchored VWAP), EP_EVENT (line 709 alert text: buy only above 15-min opening-range high), ACCT.size(risk_per_share) (line 694), FCAP focus cap (line 531), DCR veto at 0.35 / EOD confirm at 0.70, UR_PULLBACK (2+ sessions touching EMA21/SMA50 with VDU), and CHOPPY_T2 at 2.0 ADR above EMA21 or the stock's own stretch percentile in rs_quality.json.

advisor_gemini.py, test_ege_w0_profiles.py, edge_stats.py, and _probe_outcomes.py: advisor_gemini.py prompts for stopAdr <= 1.5; test_ege_w0_profiles.py (line 121) tests a 0.5 RECOVERY brake; _probe_outcomes.py probes post-exit outcomes.

#### Granular Trading Rules & Setups

R02 (Trader Stage 1–4 Classifier from Equity Curve Shape): Diagnoses operator stage directly from own fills via equity-curve slope, drawdown depth, and count of higher lows on the equity curve (NEW).

R09 (3-Bar Swing High/Low Pivot Definition): A swing high/low is a turning point not overtaken for at least 3 bars (H_t > \max(H_{t+1}..H_{t+3})), confirmed only after close t+3.

R12 (Multi-Timeframe Pivot Confluence): Weekly or monthly pivot sitting within \pm 1\text{ ADR} of the daily breakout pivot (NEW).

R16 (Clean Trenders vs. Choppy Traders Metric): Quantifies "choppy character" via the count of gap-downs (\text{Open}_t < \text{Low}_{t-1}) over the prior 120 sessions (NEW).

R17 & R21 (Lifecycle Trade Team Opportunity Zones — Boboch, Daill, Donnelly, Krull):

IPO Boom Zone: Short window, high volatility before lock-up expiry; secondary offerings mark maturity.

Growth Transition Zone: ~6-12 months post-IPO ("institutional due diligence phase"), first profits, often setting up near the 200 SMA (conflicts with build_ipo.py buckets of 1, 2-3, and 4-8 months).

New Momentum Zone: First new Stage-2 base after a decline (close > rising SMA50).

R21a (Richard Moglen's Deepvue Template): 21 EMA (fastest), 50 SMA, 200 SMA (slowest), volume moving average, and Relative Measured Volatility (RMV) to flag tight contractions.

R25 (Biotech Trial Veto): Explicitly avoid biotech gap-ups on clinical trial news; require game-changing fundamental catalysts.

R32 (First 1–2 Gappers Rule): Only take the first 1-2 gap-ups of a move; later gaps in an extended run are sold into (NEW).

R34 & R48 (Pre-Breach Pivot Approach & Dual Alerts): Because breakout failures are more common now, enter as the stock approaches the pivot (\text{pivot} - X\%) rather than after breach, setting alerts both at the pivot and slightly below it to confirm volume on the approach.

R38 (Ross Haber's Consolidation Pivot Breakout): Buying resistance shelves and swing highs up the right side of a base before the top-of-base breakout, with a stop at the nearest higher low or key MA (<5%, ideally <3%).

R44 & R45 (Intraday Base on Gap Day 1 & HVC Pivot on Day 2): Buying the breakout of an intraday base on Gap Day 1, or buying continuation through the Day-1 High-Volume Close (HVC) on Day 2 with stop <3%.

R50 (The "Rule of Three" Stop Cap): \text{Tight Stop \%} = \frac{\text{Average 6-Month Winner Gain \%}}{3} (e.g., a 10% swing average gain caps stops at \le 3.3\%; a 30% position gain caps stops at \le 10\%) (NEW).

R51 (Dual Close + Intraday Stop System): Setting both a close-based stop and a wider catastrophic intraday stop in advance (e.g., 4% on daily close, 7% intraday).

R53 (Post-Stop-Out Re-Arm Rule): Do not abandon a stock after being stopped out if the setup remains valid and no distribution bar occurred; a shakeout often improves the setup (NEW).

R57 (Stage-3 Trail Switch): When a move accelerates, switch the trailing stop to a shorter MA or 2-day low; if it breaks down with failed breakouts, switch to the low of the week or 21 EMA (NEW).

R60, R63, R65–R68 (Granular Portfolio & Tranche Sizing):

Starting size by market state: 5%, 10%, 15% of account for weak, normal, and strong markets (R63).

Stage-1 traders cap positions at 10%; Stage-2 traders scale up to 20% max (8-10 names when fully invested, R65).

Tranche Scaling (R66): Scale in 20% -> 10% -> 20% as the stock triggers successive pivots.

Pilot Trades (R67): Tiny test positions in choppy tape (e.g., 3 pilot trades totaling 1.1% total open risk).

Lowering Risk Priority (R60): Cut lowest-grade names (graded A-D by last month's action) first, then sell half of extended winners.

R71 & R77 (Dynamic Winner-Average Selling): Sell 1/3 at +5%, 1/3 at the rolling average gain of your last 20 closed trades, and 1/3 on MA weakness (R71); if the 20-30 trade rolling average winner is rising, hold longer; if falling, shorten holds (R77).

R75 (The 6-Point Key Reversal Cluster for Selling into Strength): Trim when \ge K of 6 conditions fire: (1) Extended at high, (2) Gap-up filled and reversed, (3) Closes below trendline of highs, (4) Highest volume since breakout, (5) Widest range since breakout, (6) Closes below prior low in the low of the range (NEW).

R76 (True Leaders vs. Secondary "Performance Enhancers"): Let true group leaders run on long trails; sell secondary sympathy plays faster into strength.

R85 & R86 (Watchlist Decoupling & Market Gauges): Decoupling = watchlist/gauge stocks making higher lows while the index makes new lows; tracking the count of institutional bellwethers holding above their MAs and round numbers.

R87–R95 (TIGERS & Named Screens): TIGERS filter (Theme, Innovation, Growth, Edges, Relative Strength, Setup), Screen-Passer Count Z-score as a breadth indicator (R91: e.g., ~200 passers in normal weeks vs. ~77 in weak weeks), Ross Haber's "Up on Volume" scan (R93), Gap-Up Screen (\ge 5\% gap + \ge 25\% volume run rate, R94), and Power DCR (\text{DCR} \ge 0.80 on index down days, R95).

R99–R107, R113–R120 (Post-Analysis, Model Books, & Climax Rule):

Review Top 5 winners and Bottom 10 losers per period (R99) and look 2-3 weeks past every exit (R102) to see if the pivot re-cleared (separating shakeout from failure).

Scratch Band in Batting Average (R103): Exclude scratches between -1% and +1% when computing win rate.

Equity Contribution Metric (R104): \text{Position \%} \times \text{Return \%}.

Earnings Gap-Down Study (R113): Tracking DCR, % off low, undercut in next 3 days, volume vs average, below 50 SMA, and 1/3/6-month forward returns.

Climax-Top Rule (R120): A stock up \ge 400\% in 24 weeks printing a wide-range top bar on huge volume must be sold on the day (NEW).

### 7.2 pinpoint_trading_pryzby.md (66 Rules + Addenda): Codebase Mappings & Classical/Trap Setups

#### Specific SatMaps Codebase Mappings

build_leaders.py: Uses rsNh, rsChg20, liqCr = 3.0, lolRs = 90, lolTopGroups = 20 (whereas Pryzby Row 8 requires top 10% industry group rank and Row 10 focuses on the top 5-10 groups), THEMES dict, and the four watchlists (lol, rsnh, ready, mb).

in_play.py, top_movers_audit.py, theme_tells.py, focus_rank.py, & ipo_windows: in_play.py uses a ₹1 Cr 20-day median turnover floor; in_play.py and top_movers_audit.py reference EPS and sales terms; theme_tells.py defines a theme as 3+ names breaking out in the same group within 10 sessions (Row 11); focus_rank.py handles confluence grading; ipo_windows sits alongside IPO_BREAKOUT.

#### Granular Trading Rules & Setups

Row 3 (Index 20-EMA Overtake Signal): Sit in cash while the index stays below its 20-EMA for a prolonged period (N=5, 10, 20 sessions); buy state triggers when the index overtakes its 20-EMA (often ~10% off lows) (NEW).

Row 18 (Downside Earnings Flag — Short Setup): Mirror image of the long earnings flag (~7% of Pryzby's trades): gap down on results, 3+ pivots in a rising bearish channel, short on a close below the latest pivot low (applicable to NSE intraday MIS or F&O) (NEW).

Rows 20, 22, 23, 24, 25, 26 (Six Classical & Trap Patterns Missing from build_setups.py):

Row 20 (Cup and Handle): Short, shallow handle (\le 1/3 of cup depth) on volume below cup volume (NEW).

Row 22 (Bullish Falling Wedge / Pennant): Two fitted lines to lower highs and steeper lower lows over 2+ weeks, VDU, breakout close on \ge 1.5\times volume (NEW).

Row 23 (Bullish Descending Channel in Uptrend): Parallel fitted falling lines on low volume, breakout above upper channel line (NEW).

Row 24 (Inverse Head & Shoulders): Left shoulder, deeper head, higher right shoulder, neckline break (NEW).

Row 25 (Failed Breakdown / Bear Trap): Rounded top or H&S breaks below neckline, then closes back above it within N=3 sessions (NEW).

Row 26 (Support & Resistance Flip): Prior swing high acts as support on a retest within a 1 ATR band and closes back above (NEW).

Row 27 (3-Day Range Run Precondition on MA_PULLBACK): A 3-day run of \ge N\text{ ADR} from support to resistance proves buyers are in control; stalk and buy the first light-volume pullback to the 10-EMA (NEW precondition).

Row 28 (5-EMA Bounce Veto): Pullback reactions off the 10-EMA or 20-EMA are best; a 5-EMA bounce usually fails.

Row 29 (Inside-Day Entry vs. D2_CONTINUATION): Buy a break above an inside day's high at 10/20-EMA support with a stop below the inside day's low (tighter than D2_CONTINUATION which uses day-1 high as entry and day-2 low as stop).

Rows 30 & 31 (Intraday 5-Min EMA Reclaim & "One Tick Above Morning High"): After testing EMA support intraday, place a stop-buy one tick (₹0.05 on NSE) above the morning high; if not triggered, no trade (NEW).

Rows 33 & 50 (Two-Leg "Front-Run + Breakout" Scaling): Leg 1 front-runs the base breakout by buying above the prior-day high at 20-EMA support inside a major base with a stop under support (Row 33); Leg 2 adds second size on the actual base/flag high breakout, moving stops on both legs only after extension (Row 50) (NEW).

Row 34 ("Missed New High" First Pullback): Keep stocks making new 52-week highs on the rsnh list and buy their first pullback to the 10-EMA above the pullback high (NEW).

Row 41 (2% Unmonitored Hard-Stop Buffer): Exits trigger on a daily close below the trail EMA; if not watching ticks during your day job, set a hard broker stop 2% below the 10-EMA (0.98 \times \text{EMA}_{10}) so intraday noise does not stop you out (NEW).

Row 47 (The 15-Minute Opening Shakeout Rule): If a stock opens below its trailing EMA at 09:15 IST, hold for 15 minutes (09:15-09:30 IST) with no stop, then set a new stop under the first 15-minute pivot low (lowest print in window) and exit if it fails (NEW).

Row 48 (Weekly Trail): Trail long-term holds on a weekly close below the 10-week MA, or the 5-week EMA for the strongest momentum names (NEW).

Row 59 (Time-Frame Continuity Score 0–3): Weekly base + Daily flag + Intraday (75-min or 62.5-min) flag all pointing at entry simultaneously (NEW).

Row 66 (IPO Fast-Trim Rule): IPOs are trading vehicles, not long-term holds—trim into strength at good R-multiples faster than leaders.

First-Hour Volume Pacing (Ch.17 p.163–165) & Book Arithmetic Correction (Sec. 2): First hour should be 25-50% of prior day's volume; also notes that Pryzby's own book has a math error on HOOD p.169 (3R on 48.35 entry / 45.49 stop is $56.93, not $59.83 which is 4R).

### 7.3 mind_over_markets_dalton.md (47 Rules): Market Profile Nuances & Auction Transitions

Specific SatMaps Codebase Mappings: jlaw_edges.py and the support stack overlap with Excess zones (Row 9), while snipes.py and snipe_ledger.py overlap with pre-placing limit orders at ideal Value Area locations and trade-location pinning (Rows 40-41).

Row 7 (Poor High / Poor Low Revisit Rate): Day extremes lacking a 2+ TPO single-print tail indicate the market is "too long/short" and tend to be revisited within 1-5 sessions ([EOD] testable).

Row 13 (Neutral-Extreme Day — 92% Continuation Stat): Extension on both sides of the Initial Balance followed by a close in the top/bottom 10% of the range leads the next session to trade within or above the prior Value Area in the first 90 minutes 92% of the time.

Row 14 (Double-Distribution Trend Day Invalidation): Very small IB followed by range extension to a second distribution separated by single prints; re-entry into the single-print waist invalidates the second distribution.

Rows 17–21 (The 5 Opening Types & Hold Rates):

Open-Drive (Row 17): Drives one way from 09:15 without returning through the A-period range; opening extreme holds all day.

Open-Test-Drive (Row 18): Tests beyond a known reference (PDH/PDL), fails, and drives back through the open; second-most reliable extreme.

Open-Rejection-Reverse (Row 19): Initial extreme holds less than 50% of the time.

Open-Auction in Range (Row 20) vs. Out of Range (Row 21): In-range sets up Non-trend/Normal days (trade VA edges only); out-of-range accepted = market out of balance with unlimited extension potential.

Rows 22–24 (True Gap Definition & Gap-Fill Decay Law): A gap is an open outside the prior day's High or Low (not prior close); the bigger the gap (% of ATR), the smaller the odds it fills that day, trapping longer-timeframe traders into trading the gap direction; rejected gaps usually fill within the first 60 minutes.

Row 26 (2I-1R Day Continuation — 71% Stat): Responsive tail + bullish TPO count + upside range extension yields a 71% next-morning continuation (46% close higher, 18% close lower)—lower reliability than the 94% 3-to-1 day.

Row 27 (Value-Area Rule & Coin-Flip Warning): Open outside VA, re-enter, and print two consecutive 30-min TPOs inside leads price to auction completely through the VA; however, without narrow VA width and trend alignment filters, Dalton states it is "little better than a flip of a coin".

Row 28 (Late-Session Spike Rules): A breakout from VA in the last 1-2 periods (final 30-60 mins) is treated like a new day: next-day open inside the spike = balance; open beyond the spike with acceptance = continuation.

Row 30 (Auction Failure Fade): Probe beyond a known reference (PDH/PDL, weekly H/L, bracket edge) with no follow-through over the next 1-2 periods triggers a reversal toward the opposite side.

Row 32 (Double-Print Timeframe Transition): Two consecutive 30-min periods printing at a price level already traded in a one-timeframe run confirms a control transition.

Row 36 (Short-Covering "P-Shape" vs. Real Buying Test): After an N-day rally, weak follow-through above the rally high with a top-heavy "P-shape" profile signals short covering (counteraction), not genuine accumulation.

Row 37 (Long-Term Anchored Profile): Stacking daily VAs from a swing point; overlapping VAs = balance; the first non-overlapping VA signals trend start.

Row 40 (The "Green Pin" Trade-Location Journal): Pinning every entry on the day profile: most pins in the fattest middle third of VA = zero edge; pins at extremes = chasing laggards.

Row 43 (8-Case News Reaction Table): Major Auction Direction * News Sentiment -> Resulting Day Direction, plus a strict rule to hold no short-term position into a scheduled announcement.

Rows 45 & 46 ("Halfback" Midpoint & Visual Destination Trades): Using \frac{H+L}{2} ("Halfback") at 10:00, 12:00, and 14:00 IST as the day-timeframe anchor, and targeting visible references (PDH/PDL, 3-day H/L, gap edge, opposite bracket edge).

### 7.4 art_business_professional_trading_wright.md (420 Rules, W1–W8): Counterparty Gates, Forced-Flow Calendars & Self-Correcting Throttles

W1.05 (Exclusion List First): Build and run the pre-screen exclusion list (what to avoid) before running any buy screener.

W2.23 & W3.18 (Instant-Fill Adverse Selection Abort): If a resting limit buy order fills quickly as price moves against it, you suffered adverse selection from an informed counterparty—exit immediately for a tiny loss rather than waiting for the stop.

W2.28 (Yearly VWAP + 3\sigma Veto): Entry veto when close > \text{Yearly VWAP} + 3\sigma (constructed from daily AVG_PRICE), where price-insensitive buyers blow through resistance.

W3.08 (Bayesian Sluggish Follow-Through Cut): Hold thesis as a live probability (e.g., 60%); if expected follow-through fails to appear within N bars after fill, drop probability (e.g., to 45%) and cut exposure immediately rather than waiting for the stop.

W4.05 (Low-Attention Small-Cap Event Edge): Informational edge is zero in mega-caps and largest in low-liquidity, low-attention names (split event returns by turnover and NO_OF_TRADES buckets).

W4.10–W4.16 (Structural Forced-Flow Calendar): Index-inclusion front-running (buy after announcement close t, exit on effective-date close, W4.10), month-end mandate rebalancing in the final session (W4.11), adapting tax-loss selling to India's April-March tax year (W4.13), and out-of-the-money Call OI concentration near spot forcing dealer delta-hedging rallies (outside NSE F&O ban periods, W4.15).

W4.23 (10-Minute Block-Deal Dislocation Entry): Stay in cash through a forced institutional block flow, buy the dislocated price via limit order, and exit after a ~10-minute window.

W4.25 (Noon Watchlist Cutoff): No new entries after 12:00 IST unless the stock was on the morning pre-09:15 IST watchlist.

W4.31, W4.33, W4.34 (Outlier Big-Win & Intraday High-Water-Mark Rules):

W4.31: After a large win, pre-commit to halving next trade size, moving next stop to breakeven, and stopping at noon.

W4.33 (50% Day Profit Floor): Once day P&L is up, flatten if cumulative P&L drops to 50% of the day's high-water mark (e.g., up ₹10,000 -> floor at +₹5,000).

W4.34: When day P&L exceeds +2\sigma above average daily win, cap max size lower.

W4.38 & W7.77 (11:00 AM Time-of-Day Cut): Square most active risk by 11:00 IST because afternoon trades degrade into noise.

W4.43 (30–60 Second Execution Window): Void any intraday order not filled within 30-60 seconds of signal trigger.

W4.46 (Round-Number P&L Trap): Never add size to reach a round-number P&L target.

W5.14–W5.16 vs. W7.42 (Two Distinct Type I / II / III Sizing Formulas in Wright):

Ch. 9 Formula (W5.14–W5.16): Type I = 1% of \text{RC}_t; Type II (Narrative Shift) = \min(0.03 \times \text{RC}_0 + 0.10 \times \text{YTD\_PnL}, \; 0.05 \times \text{RC}_t); Type III (Rare Dislocation, 0-2/yr) = 5-8% of \text{RC}_t only when \text{YTD\_PnL} > 0.

Ch. 15 Formula (W7.42 & W7.70): Base unit = 1% of free capital, scaled by the Cold/Neutral/Hot * Type I/II/III table (capped at 2.0x base).

W5.21 (50% Overnight Hold Cut & No Weekend Holds): Cut position size by 50% for positions held past 15:30 IST to account for overnight gap risk.

W5.22 & W5.23 (Hard -2R Daily Lock and -6R Weekly Hibernate): Block all new entries for the day at -2R (realized + open); hibernate all trading for the rest of the week at -6R until a weekend review is completed.

W5.29–W5.30, W5.33, W6.01, W8.42 (6-Field Pre-Trade Bundled Risk Audit & Beta Hedging): Audit every trade across 6 bundled risks (Thesis, Market, Sector, Liquidity, Gap, Correlation), tagging each Yes/No/Neutral; any No (unpaid risk) must be hedged (e.g., shorting beta-weighted Nifty/sector futures against a cash stock long, W5.33/W6.01), sized down, or skipped.

W5.32 (Free-Float Cap): Cap position shares relative to non-promoter Free Float as well as 20-day ADV.

W6.12 & W6.13 (Event Confirmation & Bad-News Absorption): Wait for an intermarket confirmation series (e.g., yields/sector) before buying an announcement spike (W6.12); buy when a stock prints a news-negative day but closes above its open in the upper part of the daily range—proving sellers are exhausted (W6.13).

W6.22 (Book Math Error Correction on Coin-Flip Game): Corrects Wright's own p.207 math error: 10 up (+50%) and 10 down (-40%) flips from $100,000 leaves 1.5^{10} \times 0.6^{10} = \$34,900 (-65.1%, per-flip log growth -0.053), not the book's stated $13,000.

W7.37 (Single-Loop vs. Double-Loop Learning): Operator rule-breaks are Single-Loop behavioral errors (fix discipline, keep strategy unchanged); only re-engineer or retire a strategy (Double-Loop) after a 3-month plan-followed losing streak.

W7.60, W7.63, W7.80, W8.03 (Monthly/Weekly Self-Correcting Throttles & Career Halt):

W7.60 (Risk Creep): If monthly average risk% per trade exceeds target by >20%, cut base unit 25% next month.

W7.63 (Friction Cap): If monthly friction exceeds 20% of gross profit, trade less or use limit orders.

W7.80 (Recovery Rule): Cut base unit 25% until logging 3 consecutive winning days.

W8.03 (20% Stake Halt): Halt live trading and return to simulation if funded stake loses 20% on a closed-trade basis.

### 7.5 Second-Pass Forensic Additions: 22 Chhirag, NSE Microstructure, and Quantitative Audit Rules

To guarantee that every single nuance across the entire research corpus is embedded in the master specification, the following 22 rules and microstructural adjustments are formally integrated:

Chhirag's Historical NSE Small-Cap Bear Market Benchmarks: Macro situational awareness on the NSE Small-Cap Index is calibrated against three historical peak-to-trough bear market drawdowns: 2008–09 (-78% in 60 weeks / ~15 months), 2010–13 (-46% in 146 weeks / ~27 months), and 2015–16 (-31% in 43 weeks / ~9 months).

Chhirag's Bear-Grip Volume Ratio (~0.45) & Green-Open Bull Trap Rule: In a bear grip, market volume hovers around 0.45x without hitting capitulation extremes, and whenever the market stretches short-term, it prints a strong opening or green day only to be sold off into the close—a specific bull-trap signature that tightens the bear grip.

NSE Market-Hours Earnings Timestamp Trap (Pryzby Row 15–16): Unlike US equities (which report strictly pre-market or after-hours), many NSE companies release quarterly results during live market hours (09:15–15:30 IST). If SatMaps (EP_EVENT) only screens for next-day opening gaps (\ge 5\%), it will miss or misclassify stocks whose Day-0 reaction occurred intraday. The parser must check the NSE corporate filing timestamp before applying next-day gap rules.

Indian Forward Guidance Scarcity (Pryzby Row 13): Pryzby weights raised forward guidance above current-quarter EPS beats, but very few Indian firms provide numeric guidance. Guidance must be coded as an optional bonus weight on NSE rather than a hard AND-gate.

FII Cash Streak-Length Decay Law: Tracking the daily ₹1,500 Cr FII cash figure is incomplete without streak length: a +₹1,200 Cr FII cash buy after a 10-day sell streak carries 3x the alpha value of a +₹2,500 Cr buy on Day 5 of an existing buy streak (when retail chases and the move is exhausted).

Cap-Sensitive Turnover Gates & Liquidity-Capped Share Sizing: Rather than a flat liqCr = 3.0 or 1.0 across the whole market, NSE institutional scanners scale turnover gates by market-cap tier: Smallcaps (< ₹10,000 Cr mcap) \ge ₹5 Cr daily turnover; Midcaps (₹10,000–1,00,000 Cr) \ge ₹15 Cr; Largecaps \ge ₹30 Cr. Furthermore, share size must be capped by exit liquidity: \text{Shares} = \min\left(\frac{\text{Account Risk Limit}}{\text{Entry} - \text{Stop}}, \; \frac{0.05 \times \text{Daily Traded Volume}}{\text{Estimated Days to Exit}}\right) alongside an RSI Momentum Corridor of 55–70 and a Quiet-Base Breakout rule (\ge 20-session horizontal box within a 10–12% band on declining volume, breaking out on a \ge 3\% green bar with \text{Vol} \ge 3.5 \times \text{SMA}_{20}).

Corporate Action Back-Adjustment for One-Timeframing & Gaps (Dalton Rows 8 & 22): Stock splits, bonuses, and rights issues on NSE create artificial price drops in unadjusted Bhavcopies that will falsely break daily One-Timeframing (L_t < L_{t-1}) or trigger fake gap alerts unless prices are dynamically back-adjusted on ex-dates.

Autocorrelation Shrinks Effective Sample Size (Wright W3.34): Because breakout wins and chop losses cluster serially, the effective sample size N_{\text{eff}} is smaller than the raw trade count N=380. SatMaps must compute N_{\text{eff}} adjusted for lag autocorrelation of the win/loss sequence before trusting backtest confidence intervals.

Augmented Dickey-Fuller (ADF) Companion to Hurst: To resolve the Hurst linear-drift paradox (where a steady uptrend with small uniform noise yields H \approx 0.0), time-series econometrics pairs Hurst with the ADF Unit-Root Test (\Delta Y_t = \alpha + \beta t + \gamma Y_{t-1} + \sum_{i=1}^p \delta_i \Delta Y_{t-i} + \epsilon_t) to separate deterministic trend drift (\beta t) from mean-reversion.

Internal Conflict on the Two-Close 21-EMA Exit (Trader's Handbook Sec. 6): The Trader's Handbook contains an internal rule tension: Chapter 7's sell rule (R55) exits after any two consecutive closes below the 21 EMA, whereas Chapter 8's cycle OFF rule (R81) requires two closes below the 21 EMA with the second close below the prior day's low. Both variants must be tested head-to-head.

Circularity Warning on the "Rule of Three" Stop Cap (R50): Setting max stop percentage at \frac{\text{Avg 6-Month Winner Gain}}{3} is mathematically circular (the stop cap depends on the system's own historical gains) and must only be computed on out-of-sample cohorts.

Unresolved Conflict in Wright Top 10 Item #5 (W5.24 vs. W4.36): After 3 consecutive losses, Wright's book presents two conflicting guardrails: Chapter 9 (W5.24) cuts next trade size to 50%, while Chapter 8 (W4.36) enforces a 60-minute pause at full size. For EOD swing trading, W5.24 (50% size cut) is the applicable rule.

Pyramiding Conflict (Wright W6.16 vs. W7.72 & Pryzby Row 50): Wright W6.16 warns that adding to winners raises average cost so a minor pullback turns the entire trade into a loss, conflicting with W7.72 and Pryzby Row 50. When scaling in (Pryzby Row 50), Leg 1 must be bought at support inside the base so Leg 2 on the breakout preserves a favorable blended cost basis.

Missing Averaging-Down Code Guard (Pryzby Row 49 & Wright W2.19, W7.15): Pryzby's ledger flags as Unverified whether SatMaps' order module blocks adding to an open position below initial entry price, and Wright W7.15 explicitly rejects averaging down into mean-reversion losers. A hard code block on adds below initial entry is mandatory.

Never Fade Parabolic or Liquidation Cascades (Wright W7.14): A mandatory hard veto on washout RSI2 limit-buy when a stock is in a structural liquidation cascade (such as promoter pledge forced selling or governance shocks).

Net-vs-Gross Setup Ranking & Aggressive Limit Bias (Wright W3.44, W3.45, W4.21): Rank all setups by net expectancy after friction (0.30R gross minus 0.05R friction beats 0.50R gross minus 0.40R friction, W3.45); when alpha is imminent, bias limit orders toward the ask to secure participation, using passive limits only for weak/slow mean-reversion edges (W3.44, W4.21).

Opportunity Cost, Hourly Wage & 25% Hurdle Audit (Wright W3.48, W3.49, W8.55): Subtract passive Nifty index returns from annual P&L and divide the residual rupee alpha by hours logged; a strategy must clear 25% risk-adjusted return above the hurdle to justify a 9-to-5 professional's time (below 15% is retired).

Leverage as a Path Bet (Wright W5.34): Using intraday MIS leverage turns a directional return bet into a path bet where normal intraday noise triggers broker auto-liquidation (W6.23) before the thesis plays out.

Non-Trading & Multi-Account Correlation Aggregation (Wright W5.37, W5.43): Aggregate open exposure across all family/broker accounts (W5.43) and count correlated exposure to your day-job sector and personal holdings (W5.37) toward the 10% theme risk cap.

Second-Order Consequence-Chain Test (Wright W6.14, W6.15): Before trading a macro or sector catalyst, trace the thesis one step past its first-order effect and reject if the second-order feedback loop is bearish.

VIX Term Structure Backwardation & 4-Factor Macro Stress Test (Wright W7.28, W7.64): Flag market stress when spot VIX exceeds VIX futures (backwardation, W7.28), and run a monthly portfolio sensitivity check against 4 shocks: USDINR +1%, 10Y yields +25bp, VIX to 30, and Brent Crude -10% (W7.64).

SatMaps Repository Governance (design/MODEL_WORK_LOG.jsonl): Every parameter test, rule ablation, and code change must be logged in design/MODEL_WORK_LOG.jsonl as required by the repository's CLAUDE.md engineering standard.

## 8. Engineering Self-Audit, Statistical Traps, NSE Microstructure Hazards & Master Execution Plan

An engineering-grade audit of Sections 1 through 7 highlights three areas where institutional ambition must be tempered to fit a solo 9-to-5 operator's constraints, resolves internal architectural tensions between the theoretical blueprint and live deployment, and establishes a strict Single-Variable Ablation Sequence.

### 8.1 Scope Audit & Resolution of Internal Architectural Contradictions

To ensure a developer reading this specification top-to-bottom has an unambiguous Single Source of Truth, the following three architectural overrides govern Phase 1 implementation:

Override 1 — Deferring Intraday Streaming & Market Profile Infrastructure Creep (Sections 3 & 5 vs. Section 8): While Sections 3 and 5 detail the full institutional research-desk vision—including 13-period 30-minute Session Volume Factor matrices (VF_A..M, "The Staircase," and "The Lunch Anomaly" from 12:15-13:45 IST), Dalton's 30-minute Time-at-Price ([TAP30]) and Volume-at-Price ([VAP]) Value Areas, and 09:00-09:08 IST pre-open call-auction "hidden tail" parsers—building those intraday pipelines first directly violates Umang Garg's #1 Strategy Selection Constraint. As Umang notes, most retail algorithmic projects fail not because the math is wrong, but because intraday and tick-level data introduce severe storage, cleaning, survivorship, and execution-complexity overhead that a solo part-time operator cannot maintain. Currently, SatMaps (archetypes.py line 25) explicitly defers intraday filters, and NSE EOD Bhavcopies do not contain [VAP] tick volume or pre-open indicative equilibrium feeds. Rule of Truth: Defer Dalton's intraday Market Profile and midday Lunch Anomaly scanners to Phase 2+, keeping the immediate build strictly focused on EOD Bhavcopy + a single 09:30 IST 15-minute bar check (barfi_15m.py), which aligns with Manas Arora's "first 15 minutes of market open + 15 minutes EOD" rule.

Override 2 — Preventing Combinatorial Explosion ("Sample Starvation") in the Polymorphic Router (Sections 4 & 6 vs. Section 8): Routing trades simultaneously across 3 Macro Hurst/Correlation Regimes, 4 Teacher Classes, 3 Performance States (Cold/Neutral/Hot), and 3 Fusion Tiers (Type I/II/III) creates 108 distinct conditional buckets. According to Ryan Wright's Sample-Size Gate (W3.31, W3.33), distinguishing a 55% win-rate edge from a 50% coin flip at 95% confidence (\pm 5\% margin) requires n = \frac{1.96^2 \cdot p(1-p)}{0.05^2} \approx 380\text{ trades}. Furthermore, Wright (W5.17, W8.07) strictly forbids conviction-based sizing (Type I/II/III multipliers) until you have at least 100 live trades proving that your conviction rating actually correlates with realized R—citing the physician calibration study (W2.36) where human confidence stayed high (6.4/10 vs 7.2/10) even as actual accuracy collapsed nearly 10x (from 55.3% on easy cases to 5.8% on hard cases). Splitting SatMaps into 108 buckets immediately would starve each cell to 5-15 trades per year, causing dynamic resizing on pure statistical noise. Rule of Truth: Enforce a flat 0.5% to 1.0% risk per trade across all setups until N \ge 100 live trades are logged, and collapse the initial router into just two macro modes (EXPANDING vs. CHOPPY/DEFENSIVE).

Override 3 — Restricting Live VLM/LLM Calls to the EOD Research Window & Qualifying Dalton's Visual Benchmarks: Running advisor_gemini.py across four live daily phases—including a 09:00-09:30 IST pre-open synthesis—introduces unacceptable API latency, JSON parsing risk, and hallucination exposure right when the operator is preparing for work. As Wright notes in W4.04 and W4.44, machines react to public headlines before retail sees them, and once a setup is approved the night before, morning execution must be a zero-hesitation if/then mechanical trigger without new analysis. Rule of Truth: Restrict LLMs and VLMs 100% to the EOD Research Window (18:00-21:30 IST) to audit charts and filings, while running the 09:15-09:30 IST window on purely deterministic Python + Dhan API/GTT execution. Additionally, note that Dalton's 94% (3-to-1 day) and 92% (Neutral-Extreme) continuation figures displayed in http://googleusercontent.com/visual_element_1 derive from a single US Treasury Bond futures sample (Jun 1986–Aug 1987) and must be out-of-sample validated on NSE equities before live deployment.

### 8.2 Mathematical & Statistical Fragilities in the Proposed Quant Methods

The Kalman Filter "Gap & Whipsaw" Trap on NSE: While a 2D Local Linear Trend Kalman Filter reduces lag compared to moving averages, quantitative literature explicitly warns of two severe Kalman failure modes:

Abrupt Regime Jumps (Gaps): Abrupt gap moves and volatility spikes take many bars to wash out of the state estimate. On the NSE, where Episodic Pivots (EP_EVENT) gap up 5% to 20% on earnings, the Kalman state level L_t will severely lag the gap for days, causing the residual Z-score (Z_{\text{res}, t}) to falsely reject a valid EP as "overextended".

Chop Slope Flipping: In choppy markets with no real trend, the filter still outputs a slope that flips frequently, generating whipsaw, and remains sensitive to initial state guesses and Q/R covariance estimation.

Resolution: Never apply a standard Kalman filter across an earnings gap or IPO listing without re-initializing the state vector L_t to the gap-day VWAP (AVG_PRICE). Moreover, before coding a 2D Kalman filter, implement Trader's Handbook R11 (Per-Stock MA Respect)—a simple 10-line function that checks which standard moving average (10 EMA, 21 EMA, or 50 SMA) achieved the highest pullback-hold rate over the last 250 sessions.

The Generalized Hurst Exponent (H) Linear-Drift Paradox: Empirical testing of Hurst estimators on financial time series (robotwealth.com) demonstrates that different implementations diverge on real market data, and a steadily rising price series with small uniform noise (P_t = P_{t-1} + 1 + uniform(0,1)) can mathematically produce a Hurst exponent near 0.0 because the local variance around the linear drift is anti-persistent. Using a raw Hurst calculation as a standalone binary master gate could accidentally shut off all breakout engines in the middle of a steady, low-volatility bull grind. Resolution: Never use H as a standalone hard gate; pair it with the ADF Unit-Root Test and use Pryzby's Index SMA200 + TraderLion's Index 21-EMA (2-close OFF rule) and Umang's MBI (Market Breadth) as the primary deterministic regime gates, using Hurst strictly as a secondary confirmation sensor.

### 8.3 Critical NSE Microstructure & Surveillance Realities

Microstructure / Quantitative Element

Primary Source Reference

Mandatory Engineering Rule for SatMaps on NSE

1. NSE Surveillance & Circuit Freeze Traps (T2T, ASM, SL-M Failure)

Wright W1.13, W5.20, W5.27, W8.27; Pryzby; Trader's Handbook R52

Indian small-caps frequently enter BE/T2T (Trade-to-Trade) or ASM stages where circuit bands shrink to 2-5%. If an overnight gap locks a stock at lower circuit, a Dhan GTT stop order cannot fill at all because bid liquidity is zero. Sizing must cap exposure in 5%-band stocks and verify series (EQ only) before every order (W8.27).

2. Residual Alpha vs. Raw Momentum Factor (build_leaders.py Audit)

Wright W5.40, W6.04, W6.05; Jagadeesh & Titman VCP Critique

Buying top 12-month winners is basic Momentum Factor beta, not pattern alpha (and momentum crashes -40% in regime turns, W6.04). Run a Daily OLS Regression of strategy returns against Nifty 50 + Momentum Factor (R = \alpha + \beta_m R_m + \beta_{\text{mom}} F_{\text{mom}} + \epsilon). If intercept \alpha \le 0, complex VCP rules are adding zero value over passive momentum.

3. NSE Time-Grid Alignment (75-Min / 62.5-Min Bars)

Pryzby Row 58

Pryzby uses 65-minute bars to divide the 390-minute US session into 6 equal bars. Because the NSE session is 375 minutes (09:15-15:30 IST), standard 60-minute charts leave a distorted 15-minute stub candle at the close. Resample NSE intraday data into 75-minute bars (5 equal bars/day) or 62.5-minute bars (6 equal bars/day).

4. Wait-for-Day-2 on Delivery Spikes & Early 15-Min Abort

NSE Delivery Guide

Buying the delivery spike day itself is the #1 retail leak. Wait for Day 2 to open and close above Day 1's high on a 15-minute candle, and exit early before the stop if price prints two consecutive 15-minute closes below the entry candle low on dead volume.

5. Round-Number Stop Shading

Pryzby Row 37; Wright W6.19; NSE FII/DII Guide

SatMaps currently places stops at fixed percentages (0.15% under flag low, 0.2% under undercut). Because institutional algorithms sweep retail stops clustered at whole, half, and quarter rupee numbers (e.g., ₹500, ₹250), v01_sizing.py must automatically shade stops ₹0.15-₹0.50 below nearby round numbers.

6. Friday Inside-Week Setup for Weekend Prep

Pryzby Row 35

An inside week (Weekly High < Prior Weekly High, Weekly Low > Prior Weekly Low) closing on a low-volume Friday (<0.7x 5-day average volume) frequently breaks out Monday morning when weekend screens attract crowd flow—ideal for Sunday EOD prep.

7. Survivorship Bias & Trial-Count Logging (FDR)

Wright W1.29, W1.30, W5.03, W8.53

Backtesting polymorphic rules only on current NSE survivors (excluding delisted/suspended names) and running parameter sweeps without logging trial count N for False Discovery Rate (FDR) shrinkage overstates edge. Include delisted symbols and log every trial in the experiment ledger.

8. Broker Token & Operational Lockout Hygiene

Trader's Handbook R111; Wright W5.26, W8.26

A headless system fails if Dhan Token Status.cmd expires mid-day or if stale GTT orders remain active overnight (which Wright W5.26 cites as a direct cause of accidental overnight losses). Enforce an automated 08:55 IST token heartbeat and a 15:35 IST stale-GTT sweep.

### 8.4 Data & Extraction Audit Notes

In accordance with Ryan Wright's Hindsight and Data-Quality Audit (W2.22), three source-level boundaries must be logged:

Binary/Compressed Teacher Manuals (others-md.zip): While the four book ledgers (art_business_professional_trading_wright.md, pinpoint_trading_pryzby.md, mind_over_markets_dalton.md, and traders_handbook.md) were ingested as uncompressed plaintext, the six archived manuals (complete_price_behaviour_momentum_trading_guidebook (2).md, definitive_complete_chhirag_trading_manual.md, definitive_complete_manas_arora_trading_manual.md, definitive_sakatas_homma_prakash_trading_manual.md, definitive_umang_stocksgeeks_trading_manual.md, and ipo_base_chhirag_traderlion_addendum_technical_spec.md) were uploaded inside others-md.zip where the ingestion parser captured the raw deflate binary stream (PK...) rather than unpacking the UTF-8 text. Their rules were therefore reconstructed from published playbooks, TraderLion/Scribd studies, and codebase cross-references; if those six .md files are uploaded individually outside a .zip container, an additional line-by-line extraction pass can be appended.

Dalton's Missing Swing-Trading Pages: In the Mind Over Markets PDF extraction, printed pages 121-171 and 191-216 contained no text layer. Because those pages house Dalton's multi-day bracket and long-term swing rules, no long-term swing conclusions should be drawn solely from the Dalton ledger without out-of-sample testing on NSE EOD data.

Unverified Codebase States: Status tags referencing SatMaps modules (build_setups.py, archetypes.py, regime.py, v01_sizing.py) derive from grep hits and docstrings documented in the ledgers rather than live code execution. Any parameter marked Unverified must be inspected directly in the repository before live deployment.

### 8.5 Master Execution Plan: Single-Variable Ablation Sprints vs. 3-Weekend MVP

To honor Wright W4.67 ("fix the single costliest flaw first; do not solve all at once"), Wright W7.80 ("one concrete change per week"), and Trader's Handbook R112 ("scope each study cleanly with testable hypotheses"), changing 8 Python files simultaneously without isolated testing would confound P&L attribution. Therefore, execute the MVP upgrades as Five Isolated, Single-Variable Ablation Sprints, logging every run in design/MODEL_WORK_LOG.jsonl:

Sprint 1 (Exits & Breakeven Isolation — archetypes.py Only):

Hold all current entries, setups, and regime gates constant.

Test delaying the breakeven stop move from +1R (archetypes.py:328) to +2.5R in EXPANDING regimes while keeping +1R breakeven in CHOPPY regimes (Pryzby Row 44; Trader's Handbook R54).

Test the two-close EMA21 exit comparing Chapter 7's pure two-close rule (R55) against Chapter 8's second-close-below-prior-low rule (R81), add Pryzby's 20% extension trim above the 5-EMA (Row 45) and 20-25% base-extension trim (R73), and activate Per-Stock MA Respect selection (R11).

Sprint 2 (Entry Proximity & R-Floor Isolation — build_clean_visual_previews.py Only):

Lock in the winning exit configuration from Sprint 1.

Run a head-to-head backtest comparing the current 2.5R focus floor (previews.py:930) against Pryzby's 5.0R minimum reward floor (Row 38), combined with a strict \le 1.5\% distance-from-pivot filter (flagging >1.5\text{--}3.0\% as late chases per R47) across EP, HTF, UR, and IPO setups.

Sprint 3 (Deterministic 2-State Regime Gate Isolation — regime.py Only):

Lock in Sprints 1–2. Bypass the 108-bucket matrix and noisy Hurst switches initially.

Gate the market into two clean states (EXPANDING vs. CHOPPY/DEFENSIVE) using Nifty 500 vs. 200 SMA (Pryzby Row 1) + 21 EMA (two-close OFF rule, R80-R81) and Pryzby's 4-step Post-FLUSH 20-EMA Reclaim (Row 4).

When EXPANDING: activate Manas SVRO + Umang EP/PEAD + Chhirag Shallow IPOs + Pryzby 5R Base Breakouts.

When CHOPPY/DEFENSIVE: hard-gate standard breakouts OFF (Wright W7.11); run only Undercut & Rally, Flush-and-Reclaim (W6.20), Oops Reversals (R40), Chhirag Deep-Base Cheat entries, and Delayed EPs.

Sprint 4 (EOD Institutional Presence & IPO Depth Taxonomy — footprint.py & build_ipo.py):

Using pure NSE EOD Bhavcopy fields (DELIV_QTY, NO_OF_TRADES, AVG_PRICE), layer in Relative Delivery Z-Score (\ge 2.0) + Ticket-Size Z-Score (\ge 1.5) + Close > AVG_PRICE (VWAP), HV1 / HVE / HVIPO (R23), 50-Day Volume Step-Up (R14), Chhirag's Red-vs-Green VDU, and the Day-2 15-minute confirmation rule (never buying the delivery spike day itself, and aborting on two 15-minute closes below the entry candle low on dead volume).

In build_ipo.py, replace the static \le 28\% depth rule in IPO_BREAKOUT with Chhirag's proportional buckets: Shallow-Narrow (7-21 days, 10-20% depth), IPO Flags/J-Curves, Market-Adjusted VCPs (20-35% depth, permitted only when a tight right-side VDU Cheat pocket forms), and hard-veto any base >40% depth into Bottom Carving, while adding Pryzby's IPO Initial-High Breakout (Row 63) and Fast-Trim Rule (Row 66).

Sprint 5 (Non-Ergodic Survival Guardrails & EOD VLM Auditing — v01_sizing.py, risk_limits.py, advisor_gemini.py):

Lock baseline risk per trade at 0.5% of Adjusted Risk Capital (\text{RC}_t = \text{RC}_0 + \text{YTD\_PnL}), stepping down to 0.25% after 3 consecutive losses (Wright W5.24; Pryzby Row 52) and keeping conviction sizing locked at 1R until N \ge 100 live trades are logged (W5.17).

Enforce the 5% total portfolio heat cap (Pryzby Row 53), 10% correlated theme cap (Wright W5.18), Cap-Sensitive Turnover & Liquidity-Capped Share Sizing (\le 5\% of daily volume / exit days), Round-Number Stop Shading (Pryzby Row 37), a 15% stop-distance gap buffer for small-caps (W7.43), a hard block on averaging down (Pryzby Row 49), an EQ-series / circuit-band validator (W8.27), an automated 15:30 IST stale-order sweep (W5.26/W8.26), and restrict advisor_gemini.py VLM/LLM calls strictly to the 18:00-21:30 IST EOD research window.

#### Works cited

1. GitHub - TechyShahid/PersonalFinance: TradeLab — Institutional, https://github.com/TechyShahid/PersonalFinance 2. What is Delivery Volume NSE India Guide - BottomStreet, https://bottomstreet.com/learn/delivery-percentage-stocks-nse/ 3. How to Read FII DII Data for Intraday Trading NSE — Complete Guide, https://bottomstreet.com/learn/how-to-read-fo-data-nse/ 4. Stock Market Course in India | Learn Trading with Manas Arora, https://www.manasarora.com/ 5. Finding Algorithmic Trading Strategies That Fit You | by Umang Garg, https://medium.com/@tbugop/finding-algorithmic-trading-strategies-that-fit-you-a0ed1a983d81 6. Chhirag Kedia - Thread Reader App, https://threadreaderapp.com/user/swing_ka_sultan 7. How to Use the Live Volume Scanner - BreakingTrade, https://breakingtrade.com/volume-scanner-guide 8. Hurst Exponent in Python: A Beginner's Guide - Robot Wealth, https://robotwealth.com/demystifying-the-hurst-exponent-part-1/ 9. Unit root test and Hurst exponent — Time series analysis with Python, https://filippomb.github.io/python-time-series-handbook/notebooks/06/unit-root-hurst.html