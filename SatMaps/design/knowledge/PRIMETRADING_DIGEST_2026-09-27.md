# PrimeTrading Gitbook Digest — Alex / TradersLab (2026-09-27)

Ingested by Sonnet 5 subagent for SatMaps Lab-queue gap analysis. All numbers below are the source's own; none invented. Source-fidelity: paraphrase, quotes ≤ 15 words, every rule cites its page URL. Three of sixteen pages (the video-only education-session pages) had no numeric rules in their fetched markdown — noted per page below.

---

## 1. Alex's Swing Trading System
https://traderslab.gitbook.io/primetrading/alexs-swing-trading-system.md

- Base risk per trade: **0.25%–0.5%** of total capital; high-conviction setups up to **1%**.
- Initial entry: **10–20%** of the risk budget on the first fill; adds are separate trades with their own stops.
- Two entry methods: (a) weakness into support — buy pullback into **21dma-structure**, no confirmation required; (b) strength confirmation — daily reversal reclaim, 21dma-high reclaim, or tight-range breakout.
- Buyable zone: within **1× ATR** of 21dma-structure; avoid buying more than 1×ATR above it.
- Initial stop-loss: the 21-EMA low band (structural, not a fixed %).
- First trim: sell **1/3** of the position at **2R** (2× initial risk, fixed multiple).
- Runner (remaining 2/3): hold until a **daily close below 21dma-structure**.
- Earnings: if cushion > implied move, hold max **1/3** position (or **1/6** if extended); if cushion < implied move, close unless high conviction. (Implied move sourced from Optionslam — options data, not available on NSE.)
- MCO (McClellan Oscillator): below **−1σ** = oversold/timing window opens; below **−2σ** = deeper cycle-reversal potential.
- MCSI (McClellan Summation Index): curl-up + 21dma reclaim = "test the turn"; **MCSI reclaim of its 10dma** = press with conviction; curl-down from +1σ to +2σ = late-stage weakness, trim strength.
- Portfolio exposure by phase (table, NER = New Exposure Risk %):
  | Phase | Condition | Action |
  |---|---|---|
  | Correction | MCSI up, breadth curling, 21dma reclaimed | start light, **1–2% NER**, pilots |
  | Trend pullback | ST breadth oversold, ST 21dma test | add back if cushion allows |
  | Overbought | breadth extended, MCSI high | stop adding, trim strength |
  | Breakdown | MCSI down, indices below 21/50dma | cut to cash |
- Universe: liquid leaders only, **~30–40 names** in strong cycles; ranked by RS Rank, 1M RS, sector leadership, volume profile, structure distance, ADR.
- Position count: **5–15** liquid names traded simultaneously.
- Execution windows: first hour, mid-day pullback, final 30 minutes; daily charts only, no intraday.
- Win rate: **~40%** average (probability-based, not perfection).

## 2. Mindset: Surviving Shakeouts and Holding for Multi-Week Moves
https://traderslab.gitbook.io/primetrading/mindset-surviving-shakeouts-and-holding-for-multi-week-moves.md

- No numeric thresholds. Core rules: pullbacks/gap-downs/shakeouts are "part of the normal rhythm of an uptrend," not exit signals. "Discomfort is not information. A red P&L is not a signal." Structural solutions offered: position sizing sized to absorb normal volatility, and active trimming into strength to create flexibility for later pullbacks.

## 3. PrimeTrading Academy — The Basics
https://traderslab.gitbook.io/primetrading/primetrading-academy-the-basics.md

- General market-mechanics primer (ownership, order book, order types, trend structure, S/R, risk math). No SatMaps-relevant numeric thresholds beyond the generic **1:3** risk-reward example and the "never add to a losing position" rule. No new Lab-queue material.

## 4. Alex's Scans & Workflow (TradersLab)
https://traderslab.gitbook.io/primetrading/alexs-scans-and-workflow-traderslab.md

Three scan definitions (all thresholds exact from page):
- **Liquid Leaders scan:** Group/Theme RS score **>50**; **$100M/day** liquidity; **≥1M shares** avg daily volume; ADR **3%–15%**; price **>$10**; market cap **>$1B**; excludes China/HK, Biotech, Defensive, Real Estate, Energy, Financials.
- **Liquid Leaders 21dma-structure Pullback scan:** all of the above, plus daily closing range **>10%**; price contraction over the last 5 days; weekly return **<15%**; **0 to 1× ATR** from the 21-EMA; **−0.5 to 4× ATR** from the 50-SMA; advancing 21-EMA; earnings **7+ days** away.
- **Episodic Pivot scan:** top RS composite; **$20M/day** liquidity; **≥1M shares** avg volume; ADR **>3%**; price **>$5**; market cap **>$500M**; daily return **>10%**; daily closing range **>20%**; **20%** from the 52-week high; relative volume **>2.5×**; excludes China/HK, Biotech, O&G; earnings **7+ days** away.
- No TradingView script URLs on this page (confirmed both via WebFetch summary and raw markdown).

## 5. Alex's Trading Psychology Reflections
https://traderslab.gitbook.io/primetrading/alexs-trading-psychology-reflections.md

- Three pillars: Patience, Discipline, Conviction.
- **Open Heat** (total unrealized risk if every position hit its stop simultaneously) target: roughly **15–20%** as a comfortable exposure ceiling.
- **21dma-structure** is the trade-management anchor: above and rising = uptrend intact; below = re-evaluate.
- Decisions made at the close, not intraday.
- Target returns: **50–100%/year** with clean risk management, explicitly preferred over chasing 300–400% YTD.

## 6. Trading Terms / Concepts Glossary
https://traderslab.gitbook.io/primetrading/trading-terms-concepts-glossary.md

- Acronym glossary (10/21c, 72/89c, AVWAP, DMA, EMA, NNH, PEG, RS, U&R, VWAP, WMA, etc.) plus Alex's setup acronyms: **WB** (wedge break), **WBPB** (wedge-break pullback), **BORS/BORL** (breakout-retest short/long), **BO10PB / BO21PB / BO72PB** (breakout + 10/21/72-89 EMA pullback).
- Concept definitions: pivot, reclaim, retest, failed breakout, follow-through, measured move, scale-in/scale-out, Down/Up Trend Line. No new numeric thresholds beyond definitions already captured above.

## 7. Portfolio-Level Risk Management
https://traderslab.gitbook.io/primetrading/education-articles/portfolio-level-risk-management.md

- **NER (New Exposure Risk)**: open layer around **−2%**; push/NE Δ target near **−1%**; act-on-it threshold worsening toward **−3%** (author's own numbers — explicitly says "these are mine, calibrated to my sizing").
- **NE/CE ratio** (new-to-core exposure): comfortable ≤**0.25×**; stress-test window **0.25×–0.5×**; hard ceiling **>0.5×** (no crossing late-cycle).
- **Open Heat** = worst-case loss if all stops fire simultaneously; read against Open Profit to get the structural cushion ("Delta").
- **UER (Unproven Exposure Ratio)**, positions with <5% unrealized P&L: clean ≤**25%**; judgment zone **25–50%**; critical **>50%**.
- **FER (Fragile Exposure Ratio)**: positions within **5%** of their stop.
- Per-trade risk sizing: **0.25%–0.5%** of equity capital per trade (occasional **1%** for very high conviction) — same number as digest §1; at that sizing a −2% NER ceiling ≈ **4–8** unfinanced positions on at once. Formula given: NER ceiling = per-trade risk × max desired unfinanced positions; NE Δ target ≈ half the NER ceiling; act-threshold ≈ 1.5× the ceiling.
- Financing rule: trim **1/3 at 2R**, banking +0.67R realised, graduating the position to Core Exposure (same rule as digest §1's first trim).
- Calibration levers (four): per-trade risk sizing, YTD cushion (drives every threshold — up big on the year = relax; drawdown = compress), market context (extension/breadth/leadership/cycle phase), personal risk appetite.
- Cycle-phase dashboard table (Early / Productive middle / Late / Breakdown) with signature reads (NE/CE, UER, FER direction) and posture per phase — see digest text above; Late phase explicitly: "refuse setups the budget won't support; raise stops aggressively."

## 8. Market Structure and Pivots
https://traderslab.gitbook.io/primetrading/education-articles/market-structure-and-pivots.md

- Uptrend sequence: HH → HL → HH → HL. Downtrend/pullback sequence: LH → LL → LH → LL.
- Structure-shift confirmation: a Higher Low followed by a Higher High confirms trend resumption.
- Pivot = the most recent swing high (the last Lower High) during a pullback — "if we breakout from here, price will likely make a HIGHER HIGH."
- Entry tactics: direct pivot-breakout entry (riskier) vs. **H1 (hourly) confirmation** breakout (higher probability, not available on NSE EOD data).
- Pullback-quality checklist: prior uptrend of at least **20–30%**; LH-LL structure; final swing ideally tight, **under 10%**; ideally a Higher Low before the down-trend-line break.

## 9. Alex's Trading System — Full Walkthrough (education session)
https://traderslab.gitbook.io/primetrading/education-sessions/alexs-trading-system-full-walkthrough.md

- Video-only page; fetched markdown carries no numeric rules beyond what's already in digest §1/§5/§7 (the video is the primary content, not indexed as text).

## 10. Building Trading System (education session)
https://traderslab.gitbook.io/primetrading/education-sessions/building-trading-system.md

- Video-only page; no numeric rules in the fetched markdown.

## 11. Using TLMM to Stay on the Right Side of the Market (education session)
https://traderslab.gitbook.io/primetrading/education-sessions/using-tlmm-to-stay-on-the-right-side-of-the-market.md

- Video-only page; no numeric rules in the fetched markdown. TLMM = TradersLab Market Model, presumably the MCO/MCSI/breadth framework in digest §1, but the page text itself carries no additional definition.

## 12. Alex's TradersLab Daily Routine (education session)
https://traderslab.gitbook.io/primetrading/education-sessions/alexs-traderslab-daily-routine.md

- Video-only page; no numeric daily-routine steps in the fetched markdown. Described purpose only: "scanning for top liquid leaders to timing entries and managing exposure."

## 13. Alex's Trading Journal (tool)
https://traderslab.gitbook.io/primetrading/tools/alexs-trading-journal.md

- Excel/Office-365 template, author-unsupported ("I DON'T OFFER SUPPORT FOR THIS FILE"). Page text does not enumerate journal field names — it is a download hub, not a schema doc. No TradingView script link on this page.
- **Unverified:** exact journal field list (thesis, trigger, size reasoning, exit reasoning, R multiple, process grade, etc. are inferred from digest §7/master-spec row 45, not confirmed from this page's own text).

## 14. 21dma-structure TV script (tool)
https://traderslab.gitbook.io/primetrading/tools/21dma-structure-tv-script.md

- Script: **"ADJUSTABLE MA STRUCTURE"** (`ADJ-MA-STRUCT`), Pine v6, original by BalarezoCapital, modified by PrimeTrading. Page states explicitly: "the creator of this script has made it open-source, so that traders can review and verify its functionality."
- Definition: three moving-average bands — MA High (of daily highs), MA Close, MA Low (of daily lows); daily defaults **21-period**, weekly defaults **10-period** (per the actual script's `weeklyLength=10`/`weeklyType=SMA` inputs — the page text says "weekly settings" generically, the .pine file gives the exact default).
- Colour-state logic: all three MAs rising → center line **gray** (uptrend); all three falling → center line **pink** (downtrend); mixed → center line holds its last colour (neutral).
- Bar-colour option: bullish (close above all 3 MAs) vs. bearish, with a toggle for "high below the lowest MA" vs. "close below all MAs" as the bearish trigger.
- Saved locally: `indicators/16_primetrading/21dma_structure_v7.3.pine.txt`.

## 15. ATR Extensions TV script (tool)
https://traderslab.gitbook.io/primetrading/atr-extensions-tv-script.md

- Script: **"ALEX - ATR Extensions + ADR + Table + Position Sizing"**, Pine v5. No explicit open-source claim on the page (unlike §14), but the .pine text is offered as a direct, unauthenticated download — no invite-only paywall observed on this documentation page.
- Metrics: ATR% of price; ADR% (average daily range); Low-of-Day distance; ATR-normalized distance from **21-period** and **50-period** moving averages (EMA or SMA, configurable).
- Extension-target guidance (author's stated "Best Practices," not a hard rule): primary targets **1.5×–2.0× ATR**; secondary targets **2.5×–3.0× ATR**; avoid chasing beyond **3× ATR**.
- Colour-threshold defaults: **2.0** and **5.0** (ATR-distance units) trigger colour changes; extension-line default multiplier **2.0×**.
- Includes a position-sizing calculator (inputs not itemised in the fetched summary — **Unverified** beyond the visible input list in the .pine source itself).
- Saved locally: `indicators/16_primetrading/atr_extensions_sizing_v7.pine.txt`.

## 16. 21dma-structure Cycle Counter (tool)
https://traderslab.gitbook.io/primetrading/21dma-structure-cycle-counter.md

- Script: **"21DMA Structure Counter (EMA/SMA Option)"**, Pine v6.
- Definition: counts consecutive periods (bars) where price stays above the 21dma-structure (same triple-MA structure as §14); default period **21**, default reset **4 days below structure** (`reset_days` input, default 4, range 1–10 — from the actual .pine source, not stated numerically on the page text).
- Maintains **2,500** historical cycles (~10 years of daily data) for a z-score baseline (mean + standard deviation of past cycle lengths).
- Colour bands by standard deviation of cycle length vs. its own 10-year history: gray (below average), yellow (avg→+1σ), orange (+1σ→+2σ), red (+2σ→+3σ), fuchsia (>+3σ).
- Reset logic: resets when the daily **high** falls below the lowest of the three MAs (configurable to use close instead via `use_high_below`).
- Optional breadth overlay: NDFI (NASDAQ above 50DMA), NDTH (above 200DMA), NDTW (above 20DMA), or VIX, with configurable high/low shading thresholds (default high threshold **70**, from the .pine source).
- Saved locally: `indicators/16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt`.

---

## Risks

- Three education-session pages (9, 10, 11, 12 — four, not three) are video-only; their numeric content (if any) lives in YouTube audio, not fetched. **Unverified** whether TLMM has additional numeric thresholds beyond MCO/MCSI in digest §1.
- The ATR-extensions page's "no explicit open-source claim" is a **weaker** licence signal than the 21dma-structure page's explicit statement — treated as open per Deliverable D's instruction (script provided as an unauthenticated direct-download .txt) but flagged **Assumption: treated as open-source because directly downloadable without login — tell me if wrong.**
- Numeric NER/NE-Δ/UER/FER thresholds in digest §7 are the author's own calibration, explicitly stated as non-portable ("Not yours") — carried into the gap analysis as reference values only, never as a transplantable rule.
- Optionslam-based earnings implied-move rule (digest §1) has no direct NSE equivalent; addressed in gap analysis Deliverable B as NOT-TRANSFERABLE with a stated proxy.
