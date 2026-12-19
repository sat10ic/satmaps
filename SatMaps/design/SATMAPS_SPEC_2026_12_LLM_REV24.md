# SATMAPS — Unified NSE Asymmetric Trading System: LLM-Ready Technical Specification (Rev 2.4)

- **Document ID:** `SATMAPS-SPEC-2026.12-LLM`
- **Target Consumer:** Autonomous coding agents, quantitative research LLMs, and systems engineers implementing or refactoring `sat10ic/satmaps`.
- **Market Scope:** National Stock Exchange of India (NSE) Cash Equities (`EQ` series; F&O-enabled and non-F&O cash stocks).
- **Revision Summary (Rev 2.2 → Rev 2.4):**
  1. **Added §8 — UX/UI Simplification & Decision-Surface Architecture** *(amended per owner's 2026-11-01 standing rule: keep all 12 hash-routed screens reachable underneath; layer `TODAY / CANDIDATES / POSITIONS` as the `DESK` overlay + `Simple / Quant` toggle via `humanize.ts` instead of deleting tabs).*
  2. **Added §9 — SatMaps Live-Audit Reconciliation & Change Suggestions:** Ticket-size delivery friction (`0.625%–1.025%`), demoting standalone MTO delivery to confirmation/veto, adding **`Edge Hunt F`** Core Monthly Sleeve + `entry_slippage_atr` logging, and mapping Top 8 pickups directly onto **`SatMaps-IF Score (0–100)`** / `funnel_graded.py` (with **weight ceding**, replacing neutral `0.5` fills).
  3. **Added §10 — SatMaps Codebase Reality Check, FII/Institutional Gaps & Live Screenshot Upgrades (Dec 19, 2026):** Documents exact unwired feeds on disk (`fpi_investment.jsonl`, `participant_oi.jsonl` stock futures + `NPAH`, `fii_stats` `MIDCPNIFTY vs NIFTY`, `deals.py` gaps, `client_map.json` AIF/PMS `UNKNOWN`, `sast.jsonl`/`deals_short.jsonl`/`shareholding.jsonl`), plus 6 upgrades from the Dec 14–16 Market Monitor / India Market / `DATAPATTNS` / `BBOX` / `T3A` / Ashwin Raghavan screenshots (`U2/D2`+`W8/D8` Futures breadth, `ΔMr20` 5d velocity streak, `% > 10-DMA` + `% 10>20`/`% 20>40` DMA, rolling 20–60d `EPV↑+MB↑` + `Float %` + dedup, watchlist export buckets, and `1Y+` log-scale default).
  4. **Fixed §2.3 Fencepost Off-by-One:** Tightened `FTR_10` and `FTR_3` resolved-cohort windows from 11 sessions to strictly 10 sessions (`[T-14, T-5]` and `[T-12, T-3]`).
- **Regulatory & Compliance Invariants:**
  1. **SEBI PIT Compliance:** 100% public exchange data, licensed aggregators, and market microstructure. Zero Unpublished Price Sensitive Information (UPSI).
  2. **SEBI Retail Algo Framework (Effective April 1, 2026):** Broker API execution requires a whitelisted static IP and OAuth/2FA. Self-built personal strategies remain exempt from formal exchange algo registration strictly below $10$ orders-per-second (OPS). Default rollout mode is **human-in-the-loop** (alerts + pre-calculated size/stops) until forward-ledger parity is verified.
  3. **Aug 2026 NSE Closing Auction Session (CAS) Clock Split:** Continuous trading ends at **15:15 IST** for F&O cash stocks (15:15–15:35 closing auction) and **15:30 IST** for non-F&O cash stocks. All intraday bar builders, VWAP, and `ToD_RVOL` engines must branch on `is_fno`.
  4. **IP / License Hygiene:** Algorithms inspired by `AGPL-3.0` reference repositories (`WyckoffTradingAgent`, `rockstar-radar`) **must be implemented clean-room from mathematical first principles**—never copy-pasted.

---

## 1. System Philosophy & NSE Structural Physics

An LLM modifying or extending SatMaps must internalize why standard US momentum playbooks (Qullamaggie, Stockbee, Minervini) fail when ported naively to NSE:

1. **Episodic, Fat-Tailed Distribution:** NSE cash-equity momentum is non-stationary. Roughly $70\%$ to $80\%$ of trading sessions exhibit narrow breadth or chop where unfiltered breakouts have negative net expectancy after friction.
2. **Circuit Bands & Surveillance Cages:** Non-F&O stocks are constrained by daily circuit limits ($5\%$, $10\%$, $20\%$). When a stock locks at Upper Circuit ($\text{High} = \text{Low}$), NSE MTO delivery percentage artificially prints $100\%$, and live fills are impossible. Trade-to-Trade (`BE`/`T2T`) and ASM Stage 2+ stocks block BTST (Buy Today, Sell Tomorrow) and carry short-delivery auction risk.
3. **Asymmetric Statutory Friction (`cost_r`):**
   - **Equity Delivery:** $0.10\%$ STT on both buy and sell ($0.20\%$ STT alone), plus exchange transaction charges, SEBI turnover fees, stamp duty, $18\%$ GST, DP charges, and mid-cap/small-cap bid-ask slippage $\implies$ **$\approx 0.40\%\text{–}0.50\%$** on large/liquid institutional tickets, rising to **$0.625\%\text{–}1.025\%$** on smaller retail tickets (₹15,000 midcap/smallcap including `₹15.05–₹15.34` CDSL DP fee and 15–35 bps/side slippage; see §9.1).
   - **Intraday Cash:** $0.025\%$ STT on the sell side only $\implies \approx 0.12\%\text{–}0.15\%$ round-trip.
   - **Rule:** Never allow a tight-stop delivery trade where statutory + slippage friction exceeds $0.15R$.
4. **Pre-Announcement Leakage:** On 5–30 day swing horizons, corporate order wins and earnings surprises frequently leak $10\text{–}15$ sessions prior to BSE/NSE PDF upload. Naive Day-1 news chasing buys institutional distribution.
5. **Architectural Mandate ("One Spine, Two Books, Hard Cut"):**
   - **Microstructure** decides *whether* and *how* to trade today.
   - **Cluster Divergence** decides *where* to look.
   - **Inverted Pre-News** validates *why* capital is present (and vetoes traps).
   - **Technical Analysis** is demoted strictly to *entry timing and downside capping*.
   - **Four Shared Institutional Spines** feed **Two Strictly Isolated Active Books** (`SWING_BOOK` and `SIP_3D_BOOK`)—plus an optional **Core Monthly Sleeve (`Edge Hunt F`)**—with separate ledgers, separate risk budgets, and zero cross-contamination.

---

## 2. Shared Institutional Spines (Core Infrastructure)

### 2.1 Spine 1: Data Integrity, Accounting & Causality (`data_spine`)

Resolves historical data-integrity blockers in `TASKS.md` (derived from `nse-alpha-lab` [Apache-2.0], `MITS`, `tuned-in-markets`, `vibe-astock`, and `ivrwealth-ui`):

- **Dated Security Identity Lineage (`entity_map`):**
  - Primary key is `(isin, effective_from, effective_to)` mapping `old_symbol` $\to$ `new_symbol`, `cin`, `parent_legal_name`, `subsidiaries[]` (Form AOC-1), and `is_fno`.
  - Sourced strictly from official `nse-symbolchange.csv` and NSE corporate-actions API.
  - **Fail-Closed Refusal Codes:** Halt ingestion and flag `DATA_GAP` on symbol reuse, unmapped branching/merging, or undocumented demerger exchange ratios.
- **Point-in-Time (PIT) Universe & Corporate Actions:**
  - Reconstruct historical PIT constituents for Nifty 500, Nifty MidSmallcap 400, Nifty Midcap 150, and Nifty Smallcap 250 (no survivorship bias; no splicing delisted tickers).
  - Apply verified splits, bonuses, NSE $2\%$-rule special dividends, and demerger ratios.
  - **Window-Scoped Unadjusted Split Guard:** Flag any bar inside the trailing 60-session active window where $\text{Open}_t / \text{Close}_{t-1} \le 0.65$ or $\ge 1.55$ without a logged corporate action. Reset EMA/DMA/ATR calculations per clean segment so delayed split adjustments never corrupt volatility sizing.
- **Exact Indian Cost-to-Net-R Gate (`cost_r`):**
  Compute exact paise-rounded `Decimal` statutory costs plus liquidity-tiered slippage ($\text{RT\_Cost}$):
  $$\text{cost\_r} = \frac{\text{RT\_Cost} \times \text{EntryPrice}}{\text{EntryPrice} - \text{StopPrice}}$$
  - **Hard Gate:** Reject any delivery setup where $\text{cost\_r} > 0.15R$ (configurable ceiling $0.20R$).
- **Circuit-Band Fill & Settlement Realism:**
  - Exclude any signal where $\text{High}_{T_0} = \text{Low}_{T_0}$ (locked circuit) or where $T+1$ Open is locked at Upper Circuit.
  - If an alert fires after a stock is already UC-locked intraday, realistic fill shifts to $T+1$ Open (prevents phantom return inflation).
  - Hard-exclude `BE`/`T2T` series and `ASM Stage 2+` from `SIP_3D_BOOK`.
- **Causality CI Test (`prefix-invariance`):**
  - Every indicator, feature, and regime classifier must pass an automated CI test proving that truncating the panel at date $T$ produces bit-identical outputs for date $T$ as running on the full panel through $T+N$.

### 2.2 Spine 2: Intelligence, Deal Hygiene & Taxonomy (`intel_spine`)

Feeds both `SWING_BOOK` EP validation and `SIP_3D_BOOK` `09:08–09:25 IST` Trap-Veto (derived from `liquidity-radar`, `bananapatterns`, `HNI-Trend`, `market-intelligence-terminal`, `nse-alpha-rl`, and `stock-screener`):

- **Bulk + Block Deal Hygiene (`tools/feeds/deals.py`):**
  1. **Cross-File Deduplication:** Deduplicate NSE bulk and block double-reporting on key `(trade_date, isin, round(value_cr, 2))`.
  2. **Prop / HFT Round-Trip Netting:** Net intraday churn by entity. Flag and discard prop/HFT noise where:
     $$\frac{|\text{BuyVal} - \text{SellVal}|}{\text{BuyVal} + \text{SellVal}} < 0.50$$
  3. **Wash / Off-Market Filter:** Remove same-category inter-se transfers and deals priced $> 25\%$ away from market close (ESOP/block anomalies).
  4. **90-Day Salami-Slice Aggregator:** Sum directional client accumulation/distribution over rolling 90 days where $\max(\text{single\_trade}) \le 0.70 \times \text{total\_90d}$.
  5. **PIT Empirical-Bayes Named-Client Track Record:** Score recurring HNI/AIF/PMS entities strictly on their point-in-time historical forward excess returns (with `15:15 IST` broadcast cutoff).
  6. **SEBI SAST Reg 29:** Ingest official substantial acquisition disclosures.
- **Filings & Zero-GPU Sentiment (`tools/feeds/announcements.py`):**
  - Ingest official NSE RSS $\to$ XBRL (`Integrated_Filing_Financials.xml`, parsed via `defusedxml`, prioritizing consolidated over standalone).
  - Strip `ROUTINE` exchange boilerplate (trading window closure, AGM notices, postal ballots).
  - Score India-specific filing text using a **129 KB pure-NumPy `Laya` Hash-Ridge sentiment surrogate** with causal exponential decay across $2\text{h}$, $6\text{h}$, and $24\text{h}$ horizons.
- **Granular India Thematic Taxonomy:**
  - Integrate the 4,927-row ISIN-keyed `data/india-deep.csv` taxonomy to replace blunt Screener industry labels.
- **Inverted Pre-News Protocol:**
  - Never scrape 2,000 stocks blindly. Run filing/news forensics **exclusively on the 2–4 active Layer-2 clusters** and the 5–10 daily SIP candidates.
  - **Pre-Run Leakage Disqualifier:** Compute excess return vs. sector peers over $[T-15, T-1]$. If excess return $> +12\%$ to $+15\%$ prior to an announcement, **ban Day-1 EP buying**; wait $3\text{–}5$ sessions for Catalyst AVWAP defense.
  - **Sympathy Peer Pre-Positioning:** When Peer A prints a verified earnings/order blowout, scan un-reported Peers B & C in the same `india-deep.csv` sub-theme for tight 10/20 EMA coils + rising Delivery RVOL/ATS.

### 2.3 Spine 3: Live Microstructure & Circuit-Emotion Engine (`market_state.py`)

Replaces slow moving-average regime filters with rolling $5\text{–}20$ session execution-feedback sensors:

- **Dual-Lens Breadth & Velocity:**
  - **Index-Masking Divergence Flag:** Triggered when $\text{Nifty} > \text{50-DMA}$ by $\ge +3.0\%$ while $\text{Net 1M H/L} < -50$. Hard-caps gross equity exposure at $\le 25\%\text{–}30\%$.
  - **Breadth Velocity (1st Derivative):** A 3-session drop of $> 100$ in $\text{Net 1M H/L}$ triggers an immediate breakout lockout.
  - **Cash Atlas vs. Futures (`FC SA`):** Track Cash `U4-v` (up $\ge 4\%$ on volume), `D4-v` (down $\ge 4\%$), `Dw20` (down $\ge 20\%$ weekly; `Dw20 == 0` indicates thrust stall/rotation rather than panic), `Q25 / Dq25` (quarterly $\pm 25\%$ movers), and Futures `Mr20` ($\% > \text{20 EMA}$).
  - **Cap-Curve Institutional Risk Appetite:** Track NSE `fii_stats` net futures flow spread (`MIDCPNIFTY` minus `NIFTY`).
- **Circuit-Band Emotion & Live Tape Audit:**
  - **Strictly Causal Rolling Breakout Follow-Through (`FTR_10` / `FTR_3` / `breakout_success_rate(W=20)` / `MBFT`):**
    At session $T$, `FTR_10` evaluates **only the 10 most recent fully resolved breakout cohorts** $T_0 \in [T-14,\, T-5]$ (where both $\text{Close}_{T_0+3}$ and $\text{Close}_{T_0+5}$ are strictly $\le T$):
    $$\text{FTR}_{10}(T) = \frac{\sum_{T_0 = T-14}^{T-5} \mathbb{I}(\text{Close}_{T_0+3} > \text{Close}_{T_0} \land \text{Close}_{T_0+5} > \text{Close}_{T_0})}{\text{Total Liquid Breakouts across } T_0 \in [T-14,\, T-5]}$$
    Right-censored cohorts $T-4 \dots T-1$ are **explicitly excluded from both numerator and denominator** so `FTR_10` passes the §2.1 `prefix-invariance` CI test with zero future leakage. An optional fast companion `FTR_3` evaluates $\text{Close}_{T_0+3} > \text{Close}_{T_0}$ over the 10 resolved cohorts $T_0 \in [T-12,\, T-3]$ (excluding $T-2 \dots T-1$).
  - **Breakout Rejection Rate (`rej`):** Percentage of stocks up $\ge +4\%$ intraday that fail to hold gains into the close.
  - **Circuit Microstructure:** Intraday Upper-Circuit Seal Rate ($\text{seal\_rate\_pct} = \text{Locked UC} / (\text{Locked UC} + \text{Broken UC})$), T+1 `brokenRepairRate`, and high-board `aKillCount` (straight-down reversals of prior-day leaders).
- **Exhaustive Priority-Waterfall 3-State Playbook Router & Two-Tier JSON Contract:**
  - Evaluated via a **strict top-down priority waterfall** (eliminating undefined dead-zones from non-exhaustive conjunctive gates):
    1. **First evaluate `BROAD_LIQUIDATION` (`stormy`):** `D4-v > 50` $\lor$ `Dw20 >= 5` $\lor$ (`Cash & Fut Mr20 < 40%`) $\lor$ `FTR_10 < 35%`.
    2. **Else evaluate `THRUST_EXPANSION` (`sunny`):** `U4-v >= 55` $\land$ `Net 1M H/L > 0` $\land$ `Fut Mr20 > 60%` $\land$ `FTR_10 >= 55%`.
    3. **Else default exhaustively to `NARROW_ROTATION` (`bumpy`):** Zero dead-zones. Use `U4-v` $\in [25, 45]$, `Dw20 <= 2`, rising `Q25`, `Net 1M H/L < -50`, and `FTR_10` $\in [35\%, 54\%]$ as **continuous sub-grade sizing modifiers** rather than conjunctive `AND` gates that leave intermediate readings unrouted.
  - **Two-Tier JSON Contract (`market_state.py`):** Preserves SatMaps's existing two-tier output schema (`router` large-cap state + `small_mid_state` / `effective_state` where both execution books trade) so `web/public/data/market_state.json` and `decision_strip.json` remain 100% backward-compatible with the v2 UI.

| Priority & `effective_state` | Strict Priority-Waterfall Rule | Legal Playbooks | Banned Playbooks | Max Gross |
| :--- | :--- | :--- | :--- | :---: |
| **1. `BROAD_LIQUIDATION`** (`stormy`) | `D4-v > 50` $\lor$ `Dw20 >= 5` $\lor$ (`Cash & Fut Mr20 < 40%`) $\lor$ `FTR_10 < 35%` | Cash only + Counterfactual Shadow Book | All new long entries | $0\%$ |
| **2. `THRUST_EXPANSION`** (`sunny`) | **Else if:** `U4-v >= 55` $\land$ `Net 1M H/L > 0` $\land$ `Fut Mr20 > 60%` $\land$ `FTR_10 >= 55%` | Book 1 (A–E), Book 2 (All 3 windows) | None | $100\%$ |
| **3. `NARROW_ROTATION`** (`bumpy`) | **Else (exhaustive default):** Modulated continuously by `U4-v` $\in [25, 45]$, `Dw20 <= 2`, rising `Q25`, `Net 1M H/L < -50`, `FTR_10` $\in [35\%, 54\%]$ | Book 1 (A, B, C in active clusters only), Book 2 (`SIP_3D_BOOK`) | Playbook E (ATH chases), unfiltered Day-1 MB | $25\%\text{–}30\%$ |

- **Cluster Admission & Crowding Gate:**
  - In `NARROW_ROTATION`, admit an industry/theme only if $\ge 15\%$ of constituents hit 3M/6M highs **AND** $\ge 3$ constituents appear in the 90d $\ge 30\%$ leader list.
  - Track top-sector `avg_streak`, strictly causal **500D relative sector crowding percentile**, and apply a `CONSENSUS_CLIMAX` penalty when crowding exceeds the 95th percentile.

### 2.4 Spine 4: Risk Engine & Hostile Validation LAB (`risk_limits.py`, `LAB`)

- **Progressive Exposure State Machine:**
  - `NORMAL` ($0.50\%\text{–}0.75\%$ risk/trade) $\xrightarrow{\text{Narrow / Heat}}$ `CAUTION` ($0.25\%$ risk/trade, gross $\le 25\%\text{–}30\%$) $\xrightarrow{\text{3 Consec Stops / ADWIN}}$ `BRAKE` ($0\%$ new live entries; **Counterfactual Shadow Book** logs all blocked signals) $\xrightarrow{\text{Breadth Turn}}$ `RECOVERY` ($0.25\%$ probe risk + $+5$ score hurdle) $\xrightarrow{\text{1–2 Probe Wins or } \ge +1.5R}$ `NORMAL`.
- **Portfolio Risk Guardrails:**
  - **Correlated Cluster Heat Cap:** Sum open R-risk across pairwise $\text{corr}_{30\text{d}} > 0.70$ clusters regardless of sector label; blend average correlation toward $1.0$ during India VIX / benchmark 20d realized vol spikes.
  - **Empirical Results Gap Cushion (`positions_copilot.json`):** Compute per-ticker 8-quarter historical results-day gap (`avg_abs_gap`). Flag `cushion_vs_avg = unrealized_pnl_pct / avg_abs_gap`; trim before results if `< 1.0`.
  - **Trailing Stop Hygiene:** Use **EOD-Close HWM Chandelier** (2-day grace, avoids intraday wick stop-hunts) + asymmetric 2-tier trailing stop ("Strict Entry, Loose Hold").
  - **Missing-Data Weight Ceding:** Never fill missing features with a fake neutral score (`50`). Re-normalize active factor weights to sum to $1.0$.
- **Hostile Validation Suite (Pass/Fail Gates):**
  1. **Friction Gate:** $\text{cost\_r} \le 0.15R$.
  2. **Signal-Day-Clustered Independence (`t_days`):** $t_{\text{days}} \ge 2.0$, cell $n \ge 20$, `unique_signal_days >= 15`, Benjamini-Hochberg FDR $q \le 0.10$.
  3. **1:1 Momentum-Matched Pairwise Swap:** Match every trade against a random liquid stock with identical 20D momentum on the exact same signal day; require positive net spread (proves setup alpha beyond momentum beta).
  4. **Tail-Fragility & Exit Audit:** Require `net_without_best3 > 0`, Purged Walk-Forward ($20\text{–}30\text{d}$ embargo), and post-exit `after_pct` attribution (measures if stops choke right-tail runners).
  5. **Live 30-Day 3-Archetype Shadow Ledger:** Executes every Layer-2 candidate at $T+1$ Open ($-0.50\%$ cost) across Pivot Breakout, 10/20 EMA/AVWAP Pullback, and Un-leaked EP to audit live rolling expectancy.

---

## 3. Book 1: Multi-Week Asymmetric Swing (`SWING_BOOK` / `lane_ledger.py`)

### 3.1 Delivery-Weighted CYQ (Overhead Supply & Absorption Engine)
Computes rolling shareholder cost distribution across $B$ discrete price bins $\{p_1, \dots, p_B\}$ using a triangular kernel over daily $[\text{Low}_t, \text{High}_t]$ weighted by **delivery turnover rate**:
$$\tau_t = \text{clip}\left(\frac{\text{DELIV\_QTY}_t}{\text{FreeFloatShares}},\, 0,\, 1\right)$$
$$C_t(p) = (1 - \tau_t) \cdot C_{t-1}(p) + \tau_t \cdot K_{\text{tri}}(p;\, \text{Low}_t, \text{High}_t, \text{VWAP}_t)$$
- **Discrete Kernel Mass Conservation:** $K_{\text{tri}}(p;\, \text{Low}_t, \text{High}_t, \text{VWAP}_t)$ (using NSE bhavcopy `AVG_PRICE` as $\text{VWAP}_t$) is explicitly normalized across discrete bins on every bar so $\sum_{b=1}^B K_{\text{tri}}(p_b) = 1.0$. On locked-circuit bars ($\text{High}_t = \text{Low}_t$), $K_{\text{tri}}$ deposits $1.0$ into the single bin containing $\text{Close}_t$, guaranteeing the exact probability-mass conservation invariant $\sum_p C_t(p) \equiv 1.0$.
- **PIT `FreeFloatShares` & `DATA_GAP` Fallback:** `FreeFloatShares` is sourced strictly point-in-time from NSE quarterly shareholding (`corporate-share-holdings-master` non-promoter shares $\times$ cumulative split/bonus factor). When historical PIT shareholding is absent for a bar, flag a `DATA_GAP` fallback (60d self-normalized delivery turnover) rather than leaking static current Screener promoter percentages into historical lookbacks.
- **`benefit_part` (Winner Ratio):** $\sum_{p \le \text{Close}_t} C_t(p)$. Values $> 0.80$ confirm cleared overhead supply—allowing non-ATH first-leg runners without gambling on trapped charts.
- **`conc_70` / `conc_90`:** Width of the price band containing $70\%$ / $90\%$ of total chips divided by median cost. Tight `conc_70` confirms coiled institutional ownership.

### 3.2 NSE Bhavcopy + MTO Footprints *(Confirmation / Veto Only — See §9.2)*
- **Stealth Absorption:** $\text{DELIV\_QTY} \ge 2.5 \times \text{median}_{20}(\text{DELIV\_QTY})$, $\text{DELIV\_PER} \ge 55\%$, $\text{Range} \le 1.2 \times \text{ATR}_{14}$.
- **Average Trade Size (ATS) Expansion:** $\text{ATS}_t = \text{Turnover}_t / \text{No\_of\_Trades}_t \ge 1.5 \times \text{median}_{20}(\text{ATS})$ across $\ge 3$ sessions.
- **Red-Day Absorption:** On broad selloffs ($\text{Net 1M H/L} < -100$), $\text{CR}_t = (\text{Close}_t - \text{Low}_t)/(\text{High}_t - \text{Low}_t) \ge 0.70$ with $\text{DELIV\_PER} \ge 55\%$.
- **Disqualifiers:** $\text{DELIV\_PER} < 30\%$ (churn), $\text{CR}_t < 0.30$ on high delivery (distribution wick), or $\text{High}_t = \text{Low}_t$ (circuit distortion).

### 3.3 Five Deterministic Execution Playbooks
1. **Playbook A — Failed Selling + Distance Pivot (`NARROW_ROTATION` / `THRUST_EXPANSION`):**
   - Structure: $\text{EMA}_{20} > \text{EMA}_{50}$ and $\text{Close} \ge \text{EMA}_{50}$.
   - Day $T_0$: Sharp red bar ($\text{Close} < \text{Open}$, $\text{Range} \ge 1.2 \times \text{ATR}_{14}$, $\text{CR} \le 30\%$).
   - Day $T+1$: Holds $\text{Low}_{T+1} \ge \text{Low}_{T_0} - 0.15 \times \text{ATR}_{14}$ and contracts ($\text{Range}_{T+1} \le 0.85 \times \text{ATR}_{14}$).
   - **Distance Entry Rule:** Let $D = \text{High}_{T_0} - \text{High}_{T+1}$. If $D > 0.5 \times \text{ATR}_{14}$, entry pivot $= \text{High}_{T+1}$ (Inner); else entry pivot $= \text{High}_{T_0}$ (Outer). Hard stop $= \min(\text{Low}_{T_0}, \text{Low}_{T+1})$.
2. **Playbook B — Stage-2 Negative Earnings Absorption / "Anti-EP" (`NARROW_ROTATION`):**
   - Stage-2 uptrend prints earnings-day drop $\le -3\%$, then holds $\text{Low}_{\text{earn}}$ across $3\text{–}5$ tight sessions. Enter mini-base break; stop $= \text{Low}_{\text{earn}}$; add/confirm above $\text{High}_{\text{earn}}$.
3. **Playbook C — First-Leg MA Slope Flip / `MAANALU` (`NARROW_ROTATION` / Base):**
   - $\text{EMA}_{20}$ slope transitions negative ($T-10$) $\to$ flat ($T-5$) $\to$ positive ($T_0$). Thrust 2 crosses EMAs ($\text{CR} \ge 70\%$) with $\text{Vol}_{\text{Thrust2}} < 0.75 \times \text{Vol}_{\text{Thrust1}}$ (low effort). Enter tight pullback onto upsloping EMA cluster.
4. **Playbook D — High-Volume Counter-Move $\to$ Dry Coil / `BLISSGVS` (Multi-Week):**
   - High-volume weekly/daily absorption bars establish a higher-low demand zone $\to$ multi-week dry-volume contraction hugging rising MAs $\to$ enter expansion out of coil.
5. **Playbook E — Stage-2 Blue-Sky Breakout (`THRUST_EXPANSION` ONLY):**
   - Stage 2 on Daily/Weekly/Monthly, `benefit_part > 0.85`, $\text{RVOL} \ge 2.0\text{x}$ (uncapped above $3.0\text{x}$ so institutional volume surges are never falsely rejected; penalize extreme $> 5.0\text{x}$ climax volume *only* if accompanied by a $\text{CR} < 0.50$ squat). Move `RSI` and `ADX` from hard boolean gates (formerly $\text{RSI} > 70$, $\text{ADX} > 30$, which contradict Day-1 breakouts emerging from low-ADX tight coils) into **graded $0\text{–}100$ sub-scores**. **Strictly banned** when `U4-v < 45` or `FTR_10 < 50%`.

### 3.4 Pine Script v6 (`MB Bullish` / `MB Bearish`) — Mandatory Bug Fixes
When porting `MB` discovery logic to Python/DuckDB or Pine v6, enforce all 6 audit fixes:
1. Wire all declared Bearish inputs into active predicates (no dead inputs).
2. **Doji-Safe Range Expansion:** If $\text{body}_{t-k} = 0$ and $\text{body}_t > 0$, set $\text{RE} = 999\%$ (never `na`).
3. **Bounded Prior Quietness:** Require $|\text{Chg}_{t-1}| \le 2.5\%$, $|\text{Chg}_{t-2}| \le 2.5\%$, AND $\text{Range}_{t-1, t-2} \le 1.25 \times \text{ATR}_{14}$.
4. **Gap-Adjusted Net Return:** Require net 1D close-to-close $|\text{Chg}_{1\text{D}}| \ge 1.0\%$ in the signal direction.
5. **RVOL Normalization:** Require $\text{VP\_RVOL} = \text{VP}_t / \text{SMA}_{20}(\text{VP}_{t-1}) \ge 1.2\text{x}$ alongside absolute turnover floors.
6. **Per-Stock Personality HUD:** Compute causal per-ticker `MBFT%` and `DMBFT%`; filter out chronic squatter personalities ($\text{MBFT} < 25\%$).

---

## 4. Book 2: 2–3 Day "Stocks in Play" Hybrid (`SIP_3D_BOOK` / `snipe_ledger.py` + `live_server.py`)

### 4.1 Deterministic Pipeline & "Earn Your Overnight Hold"
- **Universe Gate:** $\text{ADR}_{14} \ge 4.0\%$, 20d median turnover $\ge ₹20\text{ Cr}$, non-`T2T`, non-`ASM Stage 2+`.
- **Stage 1 — EOD Loaded Liquidity Shelf (`18:00 IST`, Deterministic):** Filters Bhavcopy + MTO to $20\text{–}40$ names with 1–3d institutional footprints ($\text{Turnover} \ge 2.0\text{x}$, $\text{DELIV\_PER} \ge 50\%$, rising `ATS`, `NO_FT` absorption, or `EPV`/`ANTS` leadership).
- **Stage 2 — Pre-Open Imbalance + Bounded AI Trap-Veto (`09:08–09:25 IST`):**
  - Runs after NSE's `09:07–09:08` random order-entry cutoff and `09:08–09:12` final equilibrium IEOP matching, leaving a comfortable buffer before `09:30 IST` Stage-3 entries.
  - Deterministic settled-IEOP filter isolates $5\text{–}10$ live SIPs ($\text{Gap} \in [0.5\%, 4.5\%]$ and $\text{Gap} < 1.0 \times \text{ATR}_{14}$).
  - **Strict Firewall:** The LLM receives *only* unstructured text (overnight BSE/NSE PDFs, cleaned Spine-2 deals, news) for those $5\text{–}10$ tickers. It **never** sees OHLCV arrays and **never** emits order commands.
  - **Mandatory JSON Output Contract (verified by deterministic post-LLM numeric checker):**
    ```json
    {
      "symbol": "PROTEAN",
      "verdict": "FRESH_CATALYST | DAY2_SPILLOVER | TRAP_VETO",
      "trap_reason": "NONE | INDEX_REBALANCE | PROMOTER_DUMP | ASM_SHIFT | PRERUN_LEAKAGE",
      "catalyst_summary": "Max 20 words factual summary",
      "confidence_tier": "HIGH | MEDIUM | LOW"
    }
    ```
- **Stage 3 — Intraday Entry Engine (`09:30–15:07 IST`, Deterministic 1m/Tick):**
  - **Hard Microstructure Gates:** Exact minute-matched $\text{ToD\_RVOL} \ge 2.0\text{x}$ (vs. 20d median for that exact minute) AND live bid-ask spread $\le 0.15\%$.
  - **Window 1 — Morning ORB Retest (`09:30–10:45`):** Break of 15m ORH, pullback hold at ORH/VWAP on light 1m volume, break of micro-high.
  - **Window 2 — Opening Flush $\to$ VWAP Reclaim (`09:30–11:00`):** 1-min `washout` vs. `distribution` classifier (`tail_volume_share >= 0.55`); enter VWAP + OR midpoint reclaim on expanding volume.
  - **Window 3 — Late-Day Compression/Breakout (`14:15–15:07`):** Tight afternoon hold above VWAP expanding to highs ($\text{CR} \ge 70\%$).
- **Stage 4 — "Earn Your Overnight Hold" (`15:08–15:10 IST`) & `T+1`–`T+3` Harvest:**
  - **1× Unlevered Cash Sizing:** `SIP_3D_BOOK` sizes all positions strictly on **1× unlevered cash** (never 5× MIS leverage) so MIS $\to$ CNC delivery conversion at `15:08–15:10 IST` never fails margin checks.
  - Enter intraday with $2\%\text{–}3\%$ hard stop ($\le 1.0 \times \text{ATR}_{14}$).
  - At **`15:08–15:10 IST`** (ahead of the F&O `15:15:00` CAS cutoff and broker RMS auto-square-off), execute an **exhaustive decision rule (zero undefined middle band)**:
    - **Windows 1 & 2 (`09:30–11:00` entries):** **Convert to delivery** ($0.20\%$ STT) iff $(\text{OpenPnL} \ge +0.75R \land \text{CR} \ge 70\% \land \text{Price} > \text{VWAP})$; **ELSE scratch intraday** ($0.025\%$ STT).
    - **Window 3 (`14:15–15:07` late-day entries):** Apply a window-calibrated conversion rule — **Convert to delivery** ($0.20\%$ STT) iff $(\text{OpenPnL} \ge +0.25R \land \text{CR} \ge 75\% \land \text{Price} > \text{VWAP} \land \text{cost\_r} \le 0.15R)$ (or enter directly as `CNC` when $\text{cost\_r} \le 0.15R$); **ELSE scratch intraday** ($0.025\%$ STT) — so freshly triggered `14:45–15:07` compressions are not artificially forced to clear $+0.75R$ in $3\text{–}5$ minutes.
  - **$T+1$ Morning (`09:20–10:30`):** Trim $50\%$ at $+2R$ ($\approx +5\%\text{–}7\%$); move stop on remaining $50\%$ to Breakeven / Day-0 VWAP. If $T+1$ closes below Day-0 midpoint/VWAP, exit $100\%$ by `15:15`.
  - **$T+2$ to $T+3$:** Trail remaining $50\%$ by prior-day low or `60m 10 EMA`; **hard time-stop at Day 3 close**.

---

## 5. Architecture Boundaries, Top 8 Pickups & The Hard Cut

### 5.1 Top 8 Audit Pickups Promoted to Production (From 72 Audited Repos)
1. **Delivery-Weighted CYQ** (`myhhub/stock`, `vibe-astock`, `alphasift`) $\to$ `funnel_graded.py`, Stock Card right-rail.
2. **Circuit-Break Emotion (`rej`, `seal_rate`, `brokenRepairRate`, `aKillCount`)** (`mymarketdashboard`, `alphasift`, `quantdash-ai-stock`) $\to$ `market_state.py`.
3. **PIT Lineage/Universe + `cost_r` + Aug 2026 CAS** (`nse-alpha-lab`, `tuned-in-markets`, `ivrwealth-ui`) $\to$ Bhavcopy ETL, `live_server.py`, `LAB`.
4. **1:1 Momentum-Matched Pairwise Swap + `t_days` + `after_pct`** (`WyckoffTradingAgent` [clean-room math], `EdgeSwing`, `vibe-astock`) $\to$ `LAB`, `evidence_cells.json`.
5. **1m `washout` vs `distribution` + Dual-Mode `ToD_RVOL` + Parking Apron** (`WyckoffTradingAgent`, `rockstar-radar` [clean-room math], `myhhub/stock`) $\to$ `live_server.py`, `snipe_ledger.py`.
6. **4,927-Row `india-deep.csv` + Sector `avg_streak` / 500D Crowding** (`stock-screener`, `WyckoffTradingAgent`, `KHunter`) $\to$ Theme layer, `market_state.py`.
7. **Bulk+Block Dedup + Empirical-Bayes Client + XBRL / 129KB `Laya`** (`liquidity-radar`, `bananapatterns`, `HNI-Trend`, `nse-alpha-rl`) $\to$ `tools/feeds/deals.py`, `announcements.py`.
8. **EOD-Close HWM Chandelier + Strict-Entry/Loose-Hold + Results Cushion** (`swing-trading-agent`, `KHunter`, `SURGE-WSI`) $\to$ `positions_copilot.json`, `risk_limits.py`.

### 5.2 The Hard Cut (Explicitly Excluded From Production)
- **Defer to Offline LAB Only:** `RL-MLDM/alphagen` (`MaskablePPO`), `QuantGPT` Rust/PyO3 alpha miner, `GRPO` RL, `LambdaMART` + CEM evolution, `Sakoe-Chiba DTW`. Concentrated books lack sample size for heavy RL. Optional CPU `Kronos-mini` allowed strictly in shadow mode ($\ge 100$ trades, $\ge 55\%$ gate).
- **Drop Overlapping Pattern Zoo:** Do not implement simultaneous `Wyckoff` + `SMC` + `Chan/Zhongshu` + `TD9` + `RSRS` + `Blue Dot` + `2Lynch` labels; collinearity shatters $n \ge 20$ cell counts.
- **Drop High-Maintenance Auxiliary Scrapers:** Full Black-Scholes Dealer GEX, 25d skew, SEBI DRHP scraper, full concall BM25, 11-factor macro push.

---

## 6. Empirical Grounding: Live Tape & External "SMF" Feed Forensics

### 6.1 Live NSE Tape Case Audit (07–15 Dec 2026)
- **Index Lie:** Nifty $+6.3\% > \text{50-DMA}$ ($-1.8\%$ vs 1Y high) vs. $48\% > \text{50-DMA}$, Net 1M H/L $-111$ ($77/188$), Net 6M H/L $-21$ ($48/69$).
- **3-Session Cliff:** 08 Dec (`125/52`) $\to$ 11 Dec (`54/184`); `U4-v` fell $-69.2\%$ ($91 \to 28 \to 34$); `Dw20 = 0`; Futures `Mr20` dipped $67.4\% \to 50.9\% \to 54.1\%$; `Q25` rose $+30.0\%$ ($70 \to 91$).
- **Dispersion:** Only 4 clusters held leadership: Pharma/Med-Div ($22/87$ leaders, $10$ at 6M highs), Export Textiles ($37.5\%$ at highs), Auto/Ancillaries ($8$ at 6M highs), Capital Markets ($20\%\text{–}28.6\%$). Dead: Software ($1/46$), NBFC ($1/23$).

### 6.2 Forensic Audit of External "Smart Money Footprint" Feed (15–18 Dec 2026)
- **Timestamp Proof:** All 4 alerts posted between `14:48` and `15:07 IST`—hours before NSE publishes EOD Bhavcopy delivery or bulk/block deals (`17:30–18:30 IST`). Mechanism is a late-session intraday Momentum Burst (`RVOL + CR >= 70%`) scan ($12/13$ up $> +1.5\%$, median $+3.88\%$; $10/13$ `CR >= 70%`, median $84.6\%$).
- **Completed Cohort ($n = 8$, 15–17 Dec $\to$ 18 Dec Close, $-0.45\%$ delivery cost, `HLEGLAS` shifted to 16 Dec Open `485.00` due to 10:22 AM UC lock):**
  - **Win Rate:** $75.0\%$ ($6/8$). **Mean Gross:** $+2.03\%$. **Mean Net:** $+1.58\%$ (Median $+1.23\%$). **Excess Net Alpha vs Nifty 50:** $+1.66\%$.
  - **`net_without_best` (Excl. `HLEGLAS` $+8.51\%$ net):** **$+0.59\%$ net** across remaining 7 calls.
  - **Statistical Gate:** **FAIL** ($n = 8 < 20$; `unique_signal_days = 3 < 15`).
- **5 Concrete Engineering Rules Exported Into SatMaps:**
  1. **Validated Book 2 Window 3 (`14:45–15:07 IST`):** Late-session `RVOL + CR >= 70%` bypasses morning whipsaws (`KIRLPNU` $+3.15\%$ net after 12:45 PM ramp; `ASTRAMICRO` 14:05 pop).
  2. **Mandatory Cluster + `RS >= 75` Gate:** Eliminates $100\%$ of observed losers (`TARC` RS 67, $-2.47\%$ net; `JYOTHYLAB` RS 27, $-1.96\%$ net) while retaining Pharma/Textile leaders (`ARVIND`, `RUBICON`, `GRANULES`).
  3. **Mandatory Spine 2 Prop/HFT Netting + Delivery Gate:** Blocks `DATAPATTNS`-style false positives ($8.6\text{x}$ vol, $+8.70\%$ Day-0, but only $15.7\%$ delivery + Graviton HFT ₹205.5 Cr buy / ₹203.0 Cr sell round-trip; stalled at $+0.46\%$ net).
  4. **Mandatory Circuit-Lock Realism (`HLEGLAS` Rule):** Shift entry to $T+1$ Open whenever a stock locks at UC before alert time (prevents $+2.3\text{pp}$ phantom return inflation).
  5. **Day-2 Loaded Liquidity + Anti-EP Beats Late Alerts (`PROTEAN` Rule):** Logging 17 Dec's $8.7\text{x}$ volume washout ($-1.32\%$) on the EOD shelf catches 18 Dec morning VWAP/ORB reclaim *before* the $+9.62\%$ vertical bar alerted at 15:07.

---

## 7. 4-Milestone Execution Roadmap (`TASKS.md` Drop-In)

- **Execution Venue & Payload Contract:** Milestones 1–4 execute on the **local canonical `koreanguy/SatMaps` workspace** (where the $\approx 20\text{ GB}$ bhavcopy / DuckDB / feeds / Dhan live stack resides) and emit strictly **additive, backward-compatible fields** into `web/public/data/*.json` (never wiping or breaking existing v2 React 19 `DESK` + 12 drill-down screen payloads synced via `sat10ic/satmaps`).

1. **Milestone 1 — Truth First (Spines 1 & 4):** Port `nse-alpha-lab` dated ISIN lineage, verified corp actions, PIT universe, 60d split guard, `cost_r`, circuit/LC fills, 1:1 pairwise swap, `t_days`, and `prefix-invariance` CI into `LAB`. Re-run existing SatMaps lanes to measure true net-R survival.
2. **Milestone 2 — Microstructure & Deal Hygiene (Spines 2 & 3):** Wire bulk+block dedup/prop-netting, SAST Reg 29, RSS $\to$ XBRL, 129 KB `Laya`, `india-deep.csv`, `rej`, `breakout_success_rate(W=20)`, UC seal/repair, and `MIDCPNIFTY` FII flow into `market_state.py` and `tools/feeds/`.
3. **Milestone 3 — Book 2 Deterministic Core (`SIP_3D_BOOK`):** Implement `disp`, dual-mode `ToD_RVOL`, CAS `15:15`/`15:30` cutoff, 1-min washout classifier, and run the **60–90d 3-Arm Ablation Test** (Arm A: Pure Intraday `0.15%` cost vs. Arm B: Blind 3D delivery cost vs. Arm C: Earn-Your-Hold Hybrid) split by F&O vs. Non-F&O inside `live_server.py` and `snipe_ledger.py` *before* writing any LLM code.
4. **Milestone 4 — Bounded AI + CYQ + Probe Brake + UX Shell:** Deploy Delivery-Weighted CYQ right-rail on Stock Card, `09:08–09:25 IST` Pre-Open AI Trap-Veto (strict JSON + deterministic numeric verifier), the `NORMAL` $\to$ `CAUTION` $\to$ `BRAKE` $\to$ `RECOVERY` state machine with Counterfactual Shadow Book logging, and the §8 `Simple / Quant` (`humanize.ts`) + §10 chart/watchlist polish (keeping all 12 hash routes intact).

---

## 8. UX/UI Simplification & Decision-Surface Architecture

> **Core UX Rule: Hide the plumbing, keep the constraint.**
> Do not expose internal engine plumbing (`CYQ`, `t_days`, `FTR_10`, `Laya`, `cost_r`) on the primary human decision surface. Lead with **plain-English permissions, exact rupee risk, and pass/fail rule checks**—while keeping every raw metric, provenance tag, and deep table one click underneath via a **`Simple / Quant`** toggle (`humanize.ts`).
>
> **Owner Standing-Rule Amendment (2026-11-01):** Do **NOT** delete or merge the 12 existing hash-routed screens (`web/src/lib/routes.ts`). Implement the 3-view flow below as the default **`DESK` overlay** (`TODAY` / `CANDIDATES` / `POSITIONS` sections + `AUDIT & LAB` footer drawer) while keeping every existing screen (`#tonight`, `#market`, `#command`, `#today`, `#map`, `#radar`, `#flow`, `#ep`, `#ipo`, `#setups`, `#holdings`, `#lab`) reachable underneath.

### 8.1 Default Overlay Layout: 3 Daily Sections + 1 Hidden Drawer

| Section (Links to Underlying Routes) | Single Question Answered | Default Visible Surface | Inside Click / Expand Drawer |
| :--- | :--- | :--- | :--- |
| **`TODAY`** *(links `#tonight`, `#market`, `#today`, `#map`)* | *Can I take risk right now, how much, and in which sectors?* | 1-line market verdict, max exposure cap (`0%`, `25–30%`, `100%`), current risk-per-trade in ₹, 12px breadth timeline ribbon, **`ΔMr20` 5d velocity pill strip**, top 2–4 active themes. | Cash/Futures `Mr20`, **`U2/D2`+`W8/D8`**, `U4-v`/`D4-v`, `Dw20`, **`% > 10-DMA` / `% 10>20` / `% 20>40`**, `FTR_10`, `MIDCPNIFTY` FII flow, `NPAH`, `seal_rate`, `brokenRepairRate`, 500d crowding. |
| **`CANDIDATES`** *(links `#setups`, `#ep`, `#ipo`, `#command`, `#radar`)* | *Which 3–5 stocks earned attention, and what got blocked?* | **Ready / Watch** list (3–5 ranked cards with `2–3 Day` vs `Multi-Week` badge + **`Float %`**) + collapsed **Blocked / Refused** tray (`Plan \| Refusal`) with 1-line reasons. | `EP` 9-criterion matrix (`?`/`TBD`/`Hard-Trap`), `Near misses`, `MBFT%` history, `DATA_GAP` flags, cleaned Bulk/Block ledger, XBRL/`Laya` text, watchlist copy-for-TradingView exports. |
| **`POSITIONS`** *(links `#holdings` + Order Ticket)* | *What am I holding, what is my stop/risk, and do I hold past 3:10 PM?* | Open positions with exact ₹ PnL, distance to stop, **15:08 IST Hold/Exit strip** on Book 2 trades, upcoming results-gap warnings, correlated heat bar. | EOD-close Chandelier trail math, `EXPOSED/ALIGNED/WIDE` stop audit, 8-quarter gap stats, `after_pct` exit history. |
| **`AUDIT & LAB`** *(links `#lab`, `#record`, `#compare`)* | *Is the system making money after fees, or fooling itself?* | Quiet footer link (shows an amber dot only on `BRAKE`, `DATA_GAP`, or low sample size). | `evidence_cells.json`, `t_days`, 1:1 pairwise swap, `net_without_best3`, Counterfactual Shadow Book, `prefix-invariance` checks. |

### 8.2 Plain-English Metric Translation Spec (`humanize.ts`)

| Engine Term (Rev 2.4) | Default `Simple` Label | Inline `Quant` / Hover Detail |
| :--- | :--- | :--- |
| `THRUST_EXPANSION` / `NARROW_ROTATION` / `BROAD_LIQUIDATION` | **Full Offense (100% cap)** / **Selective Only (25–30% cap)** / **Cash Only (0% cap)** | `sunny` / `bumpy` / `stormy` waterfall state |
| `FTR_10 < 35%` | **Breakouts are failing (only 3 in 10 held up after 5 days)** | `FTR_10` on resolved `[T-14, T-5]` cohorts |
| Index-Masking Divergence | **Nifty looks green, but most stocks are falling** | Nifty `>= +3% > 50-DMA` vs `Net 1M H/L < -50` |
| `ΔMr20` streak (`2/3d < -2 pts`) | **Breadth cracking fast (dropped >2 pts on 2 of last 3 days)** | 5-session `ΔMr20` pill strip |
| `CYQ benefit_part = 0.88` | **88% of shareholders are in profit (light selling ahead)** | Delivery-weighted CYQ; tight base = `conc_70` |
| `cost_r = 0.30R (> 0.15R)` | **Blocked: Fees eat 30% of your planned risk** | Ticket-size delivery RT cost ÷ stop width |
| Pre-Run Leakage `> +12%` | **Already ran before the news (high dump risk)** | `[T-15, T-1]` excess return vs peers |
| Prop/HFT Round-Trip `< 0.50` | **Ignored: Same firm bought & sold (intraday churn)** | e.g., `DATAPATTNS` — Graviton `₹205.5 Cr / ₹203 Cr` |
| `DELIV_PER = 15.7%` | **Low real buying (84% intraday trading)** | NSE MTO delivery % |
| `High == Low` (UC Lock) | **Cannot buy today (locked at upper circuit)** | e.g., `HLEGLAS` — realistic fill moves to `T+1` Open |
| `ToD_RVOL = 3.2x` | **3.2× usual volume for this exact minute** | Matched to 20d minute-level median |
| `NO_FT` (Inner vs Outer) | **Selloff failed — early entry / full-recovery entry** | Distance `> 0.5 × ATR` picks inner high |
| `cushion_vs_avg = 0.57` | **Earnings risk: +4% profit is smaller than usual ±7% swing** | Unrealized PnL ÷ 8-quarter avg results gap |
| `MBFT = 24%` | **History on this stock: 3 of 4 bursts fizzled** | Causal `T+3` follow-through rate |
| `DATA_GAP` / `UNKNOWN` | **Missing history — trade blocked until checked** | Never replaced with a neutral `50` score |

### 8.3 Stock Card Layout Contract (3 Layers of Depth)
1. **Header & Verdict (Layer 1):** Status pill (`READY` / `WATCH` / `BLOCKED`), ticker, Book badge (`2–3 DAY` vs `MULTI-WEEK`), sector tag, **`Float %`** chip, 1–2 sentence plain-English thesis, and inline provenance chip (`Fact` / `Derived` / `Estimate` / `AI · Verified`).
2. **Exact Rupee Math & Checklist (Layer 2):** Trigger, Stop (`EXPOSED`/`ALIGNED`/`WIDE`), Quantity (1× cash), Capital % of account, `+2R` Target, **Max Loss ₹** + **1.5× gap loss ₹**, **Fee Drag ₹ (% of risk)** for delivery vs intraday exit, and a `PASS / FAIL / WARN / INFO` rule checklist showing **`actual vs need`** (explicit `?` for unverified data, never faked neutral).
3. **Collapsed Detail Rail (Layer 3):** `▸ Details: Delivery Cost Map (CYQ) · Deals Ledger · XBRL · MBFT% · Chart (1Y+ default log scale)`.
4. **Collapsed `Blocked / Refused` Tray:** Placed directly below `Ready / Watch` so beginners learn *why* traps (`DATAPATTNS`, `TARC`) were rejected.

### 8.4 IST Clock-Driven Interface Modes
- **`08:45–09:25 IST` (Prep Mode):** Show only `TODAY` permission banner, 5–10 pre-open `CANDIDATES` with Trap-Veto verdicts, and open-position earnings/gap warnings. Hide EOD scanners.
- **`09:30–15:05 IST` (Session Mode):** Show active `READY` triggers, live stop distances, `15:08` countdown badges on open Book 2 trades, and spread/circuit badge (`Tradable` / `Spread Wide` / `UC Locked`). Hide macro prose and `AUDIT & LAB`.
- **`15:08–15:10 IST` (Decision Gate Mode):** Overlay one binary strip on open Book 2 positions: **`KEEP OVERNIGHT`** vs. **`EXIT INTRADAY — SAVE 0.20% STT`** ahead of the `15:15` F&O CAS cutoff.
- **`18:00+` / Weekends (Review Mode):** Unlock next-day Loaded Liquidity candidates, `SWING_BOOK` playbooks, and the `AUDIT & LAB` drawer.

### 8.5 Five Non-Negotiable Anti-Dumbing Rules
1. **No blended `"AI Confidence %"` scores** — keep `Fact`, `Derived`, `Estimate`, and `?` separate.
2. **Keep the `Blocked / Refused` tray visible (collapsed)** to reinforce rule discipline.
3. **Keep rupee risk, 1.5× gap loss, and fee drag next to the trigger** — never bury in settings.
4. **Show honest sample-size badges** (`"Unproven (n = 8)"`) whenever `n < 20` or `unique_signal_days < 15`.
5. **Hard `BRAKE` lockouts** — after 3 consecutive stops, turn `TODAY` neutral/vermilion (`PAUSED — Paper Tracking Only`) and display the live Shadow Book.

---

## 9. SatMaps Live-Audit Reconciliation & Change Suggestions

### 9.1 Reconcile Delivery Round-Trip Friction (`cost_r`)
- Retail ticket sizes run **`0.625%`** (₹15,000 midcap, zero-brokerage + `₹15.05–₹15.34` CDSL DP fee + 15 bps/side slippage), **`0.939%`** (`₹20`/order broker), and **`1.025%`** (smallcap, 35 bps/side slippage).
- Parameterize `cost_r` in `Spine 1` by **actual account ticket size (`₹`), broker fee schedule, CDSL DP fee, and ADV-tiered slippage**, never a flat constant.

### 9.2 Demote Standalone Delivery From Trigger to Confirmation/Veto
- SatMaps's ~7Y delivery / 16Y NSE audit measured only **`+0.11%` to `+0.30%`** pre-cost over 20 sessions (`-0.23%` on heavy-delivery 3M highs) and random base rates on single-day `5×` vol/deliv spikes.
- Demote NSE MTO delivery strictly to a **confirmation/veto layer** (paired with `CLV`, free-float normalization, CYQ, and named-hands/Reg. 30 disclosures), never a standalone entry trigger.

### 9.3 Add `Edge Hunt F` as Core Monthly Sleeve & Log Live Slippage
- Evaluate a **3-Sleeve Capital Split**: **Core Monthly (`Edge Hunt F`, monthly Top-15 12-to-1M momentum, Top-30 exit, no stop, ~3 RT/yr; `+28.9%` CAGR 2011–2026)** + **Active `SWING_BOOK`** + **`SIP_3D_BOOK`**.
- Track `entry_slippage_atr` explicitly in `lane_ledger.py` and `snipe_ledger.py`; stress-test `SIP_3D_BOOK` against `0.56 ATR` entry slippage before scaling live size.

### 9.4 Map Top 8 Pickups Directly Onto Existing `SatMaps-IF Score (0–100)` / `funnel_graded.py`
Do **not** build a duplicate scorer. Merge directly into `SatMaps-IF` + replace `funnel_graded.py:14`'s neutral `0.5` fill with **weight ceding**:
- **Layer 0 Hard Vetoes:** `ADTV < ₹20 Cr`, `BE/ST`, `ESM I/II`, `LT-ASM III/IV`, `GSM`, `≥20%` circuit days in 6m, promoter pledge `>20%`, **`MTF / free-float ≥ 5.0%`**, IPO anchor lock-in **`T-5..T+3`**, plus **`cost_r > 0.15R`** and **`Pre-Run Leakage > +12%`**.
- **25% Slow Leadership:** Add `4,927-row india-deep.csv` taxonomy + `avg_streak` / 500D crowding.
- **15% Macro/NSDL Flow:** Add `MIDCPNIFTY vs NIFTY` FII spread + `fpi_investment.jsonl` (labelled NSDL lagged) + `participant_oi` `NPAH` + `market_state.py` 3-state waterfall.
- **25% Microstructure:** Add Delivery-Weighted CYQ (`benefit_part`, `conc_70`), circuit-break emotion (`rej`, `seal_rate`, `brokenRepairRate`, `aKillCount`), `ToD_RVOL`, `ΔMr20`, `% 10>20`/`% 20>40`, and 1m `washout` classifier.
- **35% Named-Hands / Reg. 30:** Add bulk+block dedup, prop/HFT round-trip netting, 90d salami-slice aggregation, `sast.jsonl` + `deals_short.jsonl` wiring, Empirical-Bayes named-client track record, and RSS → XBRL + 129 KB `Laya` decay.

---

## 10. SatMaps Codebase Reality Check, FII/Institutional Gaps & Live Screenshot Upgrades (Dec 19, 2026)

### 10.1 Verified Codebase Gaps Driving the FII Buying Blind Spot
Inspected directly in `sat10ic/satmaps` snapshot (`tools/feeds/`, `web/tools/`, `design/data/feeds/`):

| File / Feed | Current State on Disk | Gap to Close |
| :--- | :--- | :--- |
| `fiidii_cash.jsonl` (3.2 KB, **10 lines**) | Only accrues forward from `2026-10-30` (`fiidiiTradeReact` ignores date param). | Keep accruing daily; do **not** splice blindly with NSDL reporting-date data. |
| `fpi_investment.jsonl` (**2.86 MB**, since 2010) | **Completely unwired** in `web/tools/` (`flow.py:57` still reports `"NSDL feed is absent"`). | Wire into `market_state.py` / `flow.py` with explicit `source_kind: NSDL_FPI_EQUITY_STOCK_EXCHANGE` (`reporting_date` lagged provenance). |
| `participant_oi.jsonl` (**13.84 MB**) | `decision_strip.py:160-186` only reads `future_index_long / (long + short)`. | Add **`future_stock` net positioning**, **FII `NPAH` hedge-adjusted exposure** (`mymarketdashboard:scripts/update_oi.py`), **`fao_participant_vol`**, and **`fii_stats` per-index (`MIDCPNIFTY` vs `NIFTY` vs `BANKNIFTY`)**. |
| `tools/feeds/deals.py` (**11.77 MB**) + `client_map.json` | `round_trip` checks only exact `(date, symbol, client, kind)`; `client_map.json:2` leaves **AIFs / PMS / family offices as `UNKNOWN`**. | Add cross-file `BULK`+`BLOCK` dedup (`(date, isin, round(val, 2))`), ratio prop-netting (`\|B-S\|/(B+S) < 0.50` — `bananapatterns:holders.py`), `±25%` off-market/ESOP price filter (`HNI-Trend:impact_analyzer.py`), 90d salami-slice (`liquidity-radar:sales_tracker.py`), and expand `client_map.json` AIF/PMS/FO rules. |
| `sast.jsonl` (**5.37 MB**), `deals_short.jsonl` (**13.07 MB**), `shareholding.jsonl` (**5.22 MB**) | `presence.py` & `in_play.py` ignore `sast.jsonl`/`deals_short.jsonl` (only `flow.py` via `structure.py` reads them); `funnel_graded.py:451` only uses `d_fpi_pp` as a text word (`L5`). | Expose `sast`/`deals_short` chips in `presence.py`/`in_play.py`; feed `shareholding.jsonl` PIT non-promoter shares into **Delivery-CYQ `FreeFloatShares`** and **`Float %`** display; add `T-3` expiry-blackout + basis nudge on `fo_oi.jsonl` (`siddham-jain/alpha:scoring/fno_strength.py`). |
| `Arnav8452/nse-retail-edge-research` (F&O crowding) | Not computed. | Test weekly **put-heavy vs. call-heavy stock-option volume ratio** on F&O names in `LAB` (`+0.46%/wk`, `t=3.08` OOS in source report). |

### 10.2 Six Concrete Upgrades From Dec 14–16 Live Market Screenshots
1. **Futures-Calibrated Breadth (`Market Monitor CASH · ATLAS` vs `FUTURES · FC SA`, Dec 7–14):** Add **`U2/D2`** (±2% daily) and **`W8/D8`** (±8% weekly) alongside Cash `U4-v`/`D4-v` + `W20`/`Dw20` in `market_state.py`. Comparing Cash vs Futures `Mr20` + `MIDCPNIFTY` FII flow shows instantly whether FII buying lifts broad cash or stays trapped in index/F&O weights.
2. **`ΔMr20` Velocity Strip (`T3A - Cash Equity`, Dec 16 EOD):** `MR20 44.55 (-4.64 pts)` · `Down >2 pts streak: 2/3d` · 5-day delta pills `[-4.6, -2.7, +0.4, -2.6, -5.6]` caught the crack from `54.33` (14 Dec) before level thresholds fired. Add a 5-session `ΔMr20` pill strip + `>2 pts` streak counter beside `StateRibbon` on `DESK` / `TODAY`.
3. **Structural MA-Alignment Breadth (Ashwin Raghavan Oct 2024 India table):** `market_state.py:29` currently tracks only `% > 20/50/200`. Add **`% > 10-DMA`**, **`% 10-DMA > 20-DMA`**, and **`% 20-DMA > 40-DMA`** to filter single-day bounce noise and spot `BROAD_LIQUIDATION` washouts (`Down 4%` spike + `% > 10-DMA < 10%`).
4. **Fix Cumulative Buying-Pressure Trap (`DATAPATTNS` & `BBOX`):** Both screenshots revealed raw 5-year cumulative counts (`DATAPATTNS: 5y · EPV↑ 9 + MB↑ 108 = 117`; `BBOX: Float 27.57% · EPV↑ 4 + MB↑ 105 = 109`, **fired twice identically**). Replace with **rolling 20–60d `EPV↑ + MB↑` density**, show **`Float %`** from `shareholding.jsonl`, enforce alert deduplication, and gate by **Delivery-CYQ + prop-netted `deals.py`**.
5. **Pre-Filtered Watchlist Export Buckets (`India Market` hub):** Expose clean, 1-click **Copy-for-TradingView** buckets for `EPV IN`, `DEPV` (Delayed EP), `ANTS` (persistent accumulation: `ANTSDEPV` / `ANTS FNO`), `IN LL` (Loaded Liquidity), and `Fund Ownership` (from `shareholding.jsonl`).
6. **Log-Scale Default on `1Y+` Charts (Face2Face #301):** Zero log-scale hits exist in `web/src/views/`. Default `1Y+` / multi-year Stock Card charts to **log scale** (with linear/log toggle) so compounders display proportional stair-step bases instead of looking like vertical "missed" spikes.
