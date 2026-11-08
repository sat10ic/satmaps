# EGE reconciliation — item ledger for three 31-Oct documents

Date: 2026-10-31 · Author: Opus 5.5 (orchestrator) · Attribution-ID: attr-satmaps-ege-doc-reconciliation-20261031-001
Read in full, line by line:
- **EGE** = `EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md` (mine; edited 19:52 by Gemini 4 Argon — §C classic/SMC/micro-burst lines; diffed against my original)
- **QS** = `QUANT_EDGE_UPGRADE_SPEC.md` (26-Oct spec + 31-Oct §6.6–6.7 by Gemini 4 Argon, `attr-satmaps-mtf-ema50-microstructure-spec-20261031-001`)
- **RD** = `EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md` (`attr-satmaps-edge-research-design-20261031-001`)

Verdicts: **ADOPT** (adds something real) · **ADOPT-MOD** (right idea, changed) · **IN** (already in EGE or built) · **AXIS** (test as a conditioning axis/ranker, not a gate or lane) · **DEFER** (later stage, reason given) · **REJECT** (reason given). Target = EGE wave after the v2 re-order (§4 below).

---

## 1. Claims I verified against data (before using them)

| Claim | Source | Check | Result |
|---|---|---|---|
| July–Oct presence study: pre-results presence −2.62% (n 92), general presence top-20 −0.79% (n 1,538), post-results presence −1.07% (n 857), next-open → day-5 close, 0.30 pp friction | RD §2 | `presence_validation_2026-10-28/SUMMARY.json` | **Certain.** Extra facts from the same file: liquid universe −0.97% (n 110,635), volume-top-20 −1.48%; presence reached +5% within 5 sessions 42.8% vs universe 27.9%. Presence beats plain volume by +0.69 pp and the universe by +0.18 pp, but loses in absolute terms: the move exists, the naive exit does not capture it. |
| Single-candle U&R failed: −0.059R to −0.167R, ~37% win | QS §6.6 | `data/candidate_setups/results.json` | **Certain.** Means −0.0585 to −0.167, p_win 0.354–0.395 across 6 cells. |
| Theme follow-through IC "+0.0258, t +2.96" | QS §5.1(3) | `data/factor_ic_2026-10-26_v2.md` line 12 | **Certain with a misquote:** theme_FT IC = +0.0249, t 4.91, Newey-West t 2.96. Same file: **theme_leader IC −0.0198 (NW t −3.50), sub_theme_leader −0.0231 (NW t −4.68)** — theme leaders underperform; nobody has used that yet. |
| `LAST_PRICE` exists in bhavcopy | QS §6.7(1) | header of `sec_bhavdata_full_27102026.csv` | **Certain** (`…, LAST_PRICE, CLOSE_PRICE, AVG_PRICE, …`). |
| `basketIgnition` is output by theme_tells | QS Part 7 step 2 | `theme_tells.py:144,183,186` + 28-Oct metric audit | **Not live.** Defined and documented; the 28-Oct audit found no code computing it. Phase 1 computed its own version (n 25, underpowered). |
| Our E3 limit fill is realistic | Phase 1 WASHOUT | `snipe_ledger.py:208` | **Optimistic.** E3 fills when `next_low <= entry` (touch), entered at `min(entry, open)`. RD §11.5 is right: touching a limit is not a fill. **WASHOUT — our only PROMISING lane — must be re-run with a trade-through rule before anything else is built on it.** |
| Dhan offers ~5 years intraday, ≤90 days per request | RD §10 | Dhan docs (external) | **Likely** (doc claim; entitlement, coverage and survivorship unverified until re-auth). |
| AMC portfolio disclosure within 10 days | RD §3 | SEBI 2026 scheme doc (external) | **Likely**; use observed publish timestamps regardless. |

---

## 2. RD — item ledger

| § | Item | Verdict | Why / how | Wave |
|---|---|---|---|---|
| 1 | Two separate success tests: **Discovery** (surfaced early, useful evidence, manageable alert rate) and **Trading** (stated entry/exit earns after friction) | **ADOPT** | EGE mixes them. Every lane report and the COMMAND hindcast line get both: discovery recall/precision/lead time and fillable net R. | all |
| 1 | High win rate not required; judge the whole payoff distribution | **ADOPT** | Report tails (p05, p95, profit factor), not only mean R. | W5 |
| 1 | Hybrid research desk; investigator across layers; one decision record | **ADOPT-MOD** | Decision record now (Stage A). Investigator stays after ≥20 live sessions (DISCOVERY_REASONER) — RD §7 itself says prospective frozen decisions are the main evidence for LLM value. | A / D |
| 2 | Preserve table (features, presence, EP/dEP/IPO, themes, cards, advisor, testlab) | **IN** | Same intent as EGE "keep existing features". | — |
| 2 | Advisor admits only READY/WATCH rows (`advisor_analysis.py`) | **ADOPT** | Was not in EGE. The advisor input becomes the full discovery pool + dispositions. | D |
| 2 | July–Oct presence baseline stays in the comparison set | **ADOPT** | Verified above. Every new presence/ignition variant is compared to it. | W5 |
| 3 | Evidence table: FII/DII market-level only; FPI sector slow; deals partial and two-sided; MF holdings ≠ trade dates; shareholding slow; PIT/SAST ≠ discretionary buying (ESOP, gifts, pledge releases); no HNI tape; delivery ≠ named buying; participant OI is category aggregate | **ADOPT** | Becomes binding wording: every flow element is labelled **disclosed** or **inferred**; no "smart money bought" text anywhere. EGE §B said much of this but used names like "fund footprint" and "promoter conviction" that overclaim → rename to "disclosed fund adds", "promoter open-market buys". | W1–W3, UI |
| 3 | SEBI trade-wise FPI data, 6-month lag, masked | **ADOPT (research data)** | New source; research-only, never a live signal. | F |
| 3 | Ownership engine: ISIN + dated symbol map, investor aliases, scheme vs AMC dedupe, plan/share-class dedupe, corporate-action-adjusted quantities (not value), active vs index funds, fund-inflow explanation | **ADOPT** | EGE said "parse ~45 AMC files" — not enough. These rules go into the W2 AMC/shareholding brief. | W2 |
| 3 | Two evidence sections per stock: disclosed ownership/deals vs inferred participation; never backdate slow ownership into a historical trade | **ADOPT** | Stock card + replay rule (`published_at` gate — W1 amendment already sent). | W1, UI |
| 4 | Detect **sequences**: what changed, what happened next, what has not happened yet; accumulation vs distribution can share the same volume reading | **ADOPT** | Genuine gap: presence scores a single day plus a 5-day persist count. Add a per-stock event timeline (impulse → pause → contraction → reclaim / failure) as state, not a score. | W3 |
| 4 | Six separate dimensions (participation anomaly, price response, supply/structure, catalyst, tradability, evidence maturity) instead of one opaque score | **ADOPT-MOD** | Keep the presence rank for attention, but store and show the six dimension values per row. **Price response per unit of participation** (progress per dvz, adverse excursion, reclaim speed, failed pushes) is new and is the direct answer to "same volume, opposite meaning". | W3 |
| 4 | Pocket pivots / highest-volume / delivery anomalies are related, not independent | **IN** | DPC 7 and the correlated-family cap in `attention.ts`. | — |
| 4 | ADR 5–6% floor is a hypothesis; smoothness gates can suppress early transitions | **IN** | ADRMAX gate already label-only in EGE; ER as axis. | — |
| 4 | Intraday: time-of-day-normalised cumulative volume (level + acceleration) | **ADOPT** | W9 core feature. | W9 |
| 4 | "Close above daily VWAP does not establish final-hour buying" | **ADOPT-MOD** | On NSE `CLOSE_PRICE` *is* the 15:00–15:30 VWAP (Certain), so LS measures where the last half-hour traded relative to the day — price location, not who bought. Correct the wording in QS §2.1 ("proves buyers pushed…") and in the UI chip ("bought into the close" → "closed the day higher than it traded on average"). | UI, docs |
| 4 | Retrieval streams incl. peers of active leaders, calendar changes, resilience; every candidate gets a disposition; **sampled control stream** | **ADOPT** | Presence + windowRows + archive dispositions exist. New: a small random control sample reviewed nightly (blind-spot measurement) and a peers-of-leaders stream (note the negative theme_leader IC: test laggards, not leaders). | W3, A |
| 5 | Priority families: First = earnings reaction/dEP, early ignition (1–2 session), pullback/reaccumulation; Next = theme/economic-link transmission, ownership + fresh trigger; Research = mechanical supply/demand events; Retain = washout; Later = derivatives-assisted | **ADOPT-MOD** | Re-orders EGE lanes (§3 below). Washout stays first because it is the only family with measured lift — but only after the trade-through re-run. DEMAND_ZONE (SMC) drops from lane to axis. | W5 |
| 5 | Pre-results trading = separate event-speculation hypothesis, can't borrow post-results evidence; overnight gap-loss scenarios | **ADOPT** | Current evidence for it is negative (−2.62%, n 92). Presence keeps results-in-window as an attention boost, never as an entry reason; ULTRA's experiment sleeve may hold it, with gap scenario shown. | W5, W7 |
| 5 | Earnings content extraction (revenue, operating profit, margins, segments, cash conversion, exceptional items, dilution, guidance, order materiality) vs prior disclosure; "historical surprise proxy" not "consensus beat" | **ADOPT** | Genuine gap: EGE's earnings lane used only a price-reaction proxy. Add an XBRL/financial-results parser (NSE filings — endpoint to verify) feeding an earnings-quality axis. | W2 / W5 |
| 5 | Pivots must be recorded when knowable, not at their original bar | **ADOPT** | Critical for `structure.py`: a k=5 swing pivot is known only 5 bars later. Added to the no-look-ahead test as an explicit fixture. | W3 |
| 5 | SMC as testable events; sweep shares a canonical event with U&R; BOS/CHoCH tested for increment; OB makes no claim about who traded; FVG: test continuation, retracement and failure separately ("fill rate alone is not a trade"); absorption = proxy | **ADOPT** | Agrees with EGE (sweep alias) and corrects it (FVG fill-rate stat is not a hypothesis). SMC detectors move to Stage F (expansion), not a prerequisite. | F |
| 5 | Synthetic volume profile ≠ observed POC/value area | **ADOPT** | EGE `volume_profile` from daily turnover is a labelled **approximation** ("estimated profile") or is built from Dhan minute bars later. | F |
| 6 | Residual strength | **IN** | EGE ranker. | W5 |
| 6 | Economic-link propagation (supplier/customer/input links) | **ADOPT (research)** | Not in EGE. Needs a dated links dataset (annual-report extraction); expensive → Stage F research lane. | F |
| 6 | Disclosure-change analysis (filing vs prior filing; new facts vs tone) | **ADOPT** | LLM job inside the investigator; pairs with earnings extraction. | D |
| 6 | Flow pressure: continuation vs reversal are **opposite** hypotheses, never one bullish score | **ADOPT** | Splits EGE `fund_footprint` into two pre-registered hypotheses (persistent demand vs temporary displacement). | W5 |
| 6 | Session decomposition (overnight / open / midday / close by information arrival time) | **IN + extend** | EGE overnight-premium entry chooser; extend to 4 sessions with Dhan. | W9 |
| 6 | Price-impact / change-point models | **AXIS** | Same family as QS T3 KYLE_INVERSE; change-point detection on participation series is new → W3 sequence state. | W3 |
| 6 | Conditional payoff models: target-before-invalidation, timeout, net payoff as three outcomes; calibration and sample support shown | **ADOPT** | Sharpens EGE W8 (meta-labelling): three-outcome model, calibration plot, no invented probabilities. | W8 |
| 6 | "Under-used in India" cannot be quantified | **ADOPT** | My plan's framing ("not used much here") was an assumption; drop it. | docs |
| 7 | Investigator can search the universe, recruit outside READY/WATCH, use tools; numbers come from tools; six questions per decision; thesis → persistence → contrary → trigger/expiry → portfolio fit; save first thesis and revisions; no silent threshold rewrites; LLM outcome-memory leakage | **ADOPT (Stage D)** | Becomes the DISCOVERY_REASONER brief. | D |
| 8 | One decision record (fields listed) shared by dashboard, cards, alerts | **ADOPT — Stage A** | Biggest structural add. `design/data/decisions/<session>.jsonl` + schema; COMMAND, drawer, EP, IPO, theme cards read it. | A |
| 8 | Three independent questions: Interesting? Actionable? Suitable? | **ADOPT** | Replaces my single "call" field with three columns in the record; UI shows them as attention / call / fit. | A, UI |
| 8 | Lifecycle states DISCOVERED / FORMING / ARMED / TRIGGERED / INVALIDATED / EXPIRED + maturity EXPERIMENTAL / HISTORICALLY_STUDIED / FORWARD_OBSERVED / SUPPORTED / CONTRADICTED | **ADOPT** | Registry statuses map: UNTESTED→EXPERIMENTAL, PROMISING→HISTORICALLY_STUDIED, live-ledger accumulating→FORWARD_OBSERVED, machine gate passed→SUPPORTED, failed/decayed→CONTRADICTED. UX face words map onto lifecycle (Watch = DISCOVERED/FORMING/ARMED, Ready = TRIGGERED-able with SUPPORTED, Avoid = INVALIDATED). | A, UI |
| 8 | Pending/failed/stale never render as "no opportunities"; alert on material state changes only | **IN + ADOPT** | UX calm states; notify rule added. | UI |
| 9 | Risk appetite ≠ evidence strength; leverage/looser stops don't create expectancy | **ADOPT** | Wording in §F. | W0 |
| 9 | Mandate needs experiment budgets, event-gap and correlation scenarios, cluster-aware allocation, overnight exposure limits; one allocator; missing money-math stays missing; combine multiple strategy views of one stock into one exposure | **ADOPT** | Experiment sleeve + gap scenario sent to W0 today; cluster/correlation and one-exposure-per-stock go to W7. | W0, W7 |
| 9 | Contradiction: EGE said "profiles change size only" yet changed lanes, liquidity, entries and exits | **ADOPT — fixed** | New contract: **mandates change eligibility and allocation; strategy versions own entry/exit.** Exit rows removed from profiles (W0 amendment sent). | W0 |
| 9 | No fractional Kelly from a CI bound as first allocator; fixed declared risk budgets + scenario tests; explicit experiment budget | **ADOPT** | Kelly disabled (null) in W0; may return later from a full payoff distribution. The PILOT rule is replaced by the experiment sleeve. | W0 |
| 10 | Every raw record: measurement time, period end, publication time, first-seen time, revision time, source, content hash; as-of feature store; dated universe, corporate actions, symbol changes | **ADOPT** | Sent to W1 today for all new feeds; existing feeds get the same fields in W2 (back-compat reader). | W1, W2 |
| 10 | Dhan 5-year intraday, 90-day chunks, verify entitlement/survivorship; depth streaming later; reuse Chartforge adapter/cache, no second credential store | **ADOPT** | W9 brief constraints. Chartforge adapters already referenced by `barfi_15m.py`, `build_edge.py`, `build_ep.py`, `build_ipo.py`, `build_monitor.py`. | W9 |
| 10 | Event-panel intraday sampling with matched controls; disclose rule; never backfill only famous winners | **ADOPT** | W9 collection plan. | W9 |
| 11 | Exploration allowed but labelled; a re-examined holdout is no longer a holdout | **ADOPT** | Phase 1 reported over the full window; the last 80 sessions are therefore **not sealed** for those 12 families. New holdout = forward paper from today. | W5 |
| 11 | Baselines: volume-only, simple breakout, existing presence, matched controls on same dates; **absolute net returns required** | **ADOPT** | Lift over a losing control is insufficient (already learned) — SUPPORTED requires absolute net R CI-low > 0. | W5, gate |
| 11 | Sequential splits, purge overlapping labels, cluster uncertainty by time/event/stock, normalisers fit on train only | **ADOPT** | Phase 1 CIs clustered by date only (its own risk note). W5 adds stock and event clustering + purging. | W5 |
| 11 | Fill realism: no fill on touch; same-bar stop+target ambiguity resolved conservatively; spread, taxes, impact, latency, gaps, circuits, partial fills | **ADOPT — urgent** | See §1: E3 touch-fill. Re-run WASHOUT with trade-through (low ≤ limit − 1 tick and low ≤ limit − 0.05 ADR variants) and conservative same-bar rule. | W5a (first) |
| 11 | Report recall, precision at a fixed attention budget, lead time, false alerts, fill rate, net expectancy, tails, drawdown, concentration, capacity, calibration; MFE is not an exit | **ADOPT** | Hindcast gets precision@budget and lead time. | W5, A |
| 11 | **Forward paper observations count as forward evidence**; effective sample size over a universal per-cell n | **ADOPT** | Resolves EGE ambiguity: "live ledger" = frozen pre-session decisions with simulated fills. Gate becomes lane-level with partial pooling across cells (n ≥ 300 per lane×cell was unreachable — it made experimentation impossible). | gate |
| 11 | Deterministic vs AI-assisted under the same coverage | **IN** | DISCOVERY_REASONER acceptance. | D |
| 11 | Pool sparse cells; few defensible interactions; thresholds set before validation | **ADOPT** | EGE cell keys (regime × ER × F&O × liq × footprint) too many → max 2 interactions per lane, pre-registered. | W5 |
| 11 | 26→27 Oct are coverage regressions, not training targets; retire failed hypotheses with a mechanism; no exit search to rescue | **ADOPT** | Rule added to the proof protocol. | gate |
| 12 | Stage A canonical research-to-UI path first; B sources + history in parallel; C three strategy experiments; D investigator; E mandate sim; F expansion | **ADOPT-MOD** | Re-orders EGE waves (§4). | — |
| 12 | Amendments: decision/UI path + intraday collection forward; detector catalogue not first; synthetic VAP labelled; blanket vetoes → strategy-specific hypotheses unless execution restriction; separate passive/hedged/discretionary flows; resolve size-only and paper-vs-funded; keep experimental risk possible | **ADOPT** | Vetoes: pledge-rising, lock-in d30/90, QIP floor were unmeasured → become axes. STRIKE (WASHOUT) and CHOP (breakouts) stay as **measured cell outcomes**, labelled with their numbers, not as rules. Circuit-locked / ASM stage ≥2 / no liquidity stay hard (execution restrictions). | all |

---

## 3. QS — item ledger (26-Oct parts + 31-Oct §6.6–6.7)

| § | Item | Status today | Verdict | Wave |
|---|---|---|---|---|
| 1.1 | rsFp / FRESH_EARNED; hard-reject SPENT/BORROWED; rsFp ≥ 0.45 for LP/UR | rs_quality computed, display-only (28-Oct audit) | **AXIS** — never a hard gate while untested; test as ranker/axis on WASHOUT and pullback lanes | W5 |
| 1.2 | ddr20Excess / ddr20Dcr as chop gate + rank key | display-only | **AXIS** (on 26-Oct fixtures ACUTAAS had −0.25: it would have been demoted — test, don't assume) | W5 |
| 1.3 | supportConfluence ≥ 3 + VDU demotion | confluence consumed in snipes; VDU in build_setups | **IN + AXIS** on WASHOUT (QS Model A's confluence-floor limit price) | W5 |
| 1.4 | medianBurstDays dynamic time-stop | not built | **ADOPT** as a pre-registered exit version (strategy version, per RD §9) | W5 |
| 2.1 | Four bhavcopy fields; LS "proves buyers pushed…" | built | **IN**, wording **corrected** (RD §4) | docs/UI |
| 2.2 | SAS10 (4 gates) | built, display-only; 7 names ≥2 gates on 26-Oct, none among movers | **AXIS** | W5 |
| 2.3 | Dhan 15m morning-vs-afternoon split (RS_id) | not built | **ADOPT** (W9 feature, with time-of-day normalisation from RD) | W9 |
| 2.3 | F&O arbitrage dvz discount | built (`arbDiscounted`) | **IN** | — |
| 2.3 | Institutional float tightening ΔInst QoQ + floatVelocity | not built | **ADOPT-MOD** — disclosed-ownership axis (W1 shareholding), labelled slow | W3 |
| 3.1 | Market ER15 regime switch | built, display-only; Phase 1: switch **not supported** | **REJECT as switch, AXIS** | — |
| 3.2A | CHOP_RUBBER_BAND: WASHOUT + RS63 ≥80, rsFp ≥0.5, close ≥0.85×52w high, ddr20 >0.35%, rising SMA50, stretch −0.8…−1.5 ADR below EMA21 into confluence ≥3, non-distribution, VDU ≤0.75; limit = max(confluence floor, close − 0.75 ADR) or reclaim stop | Phase 1 tested a simpler WASHOUT | **ADOPT as WASHOUT v2 variants** — each filter is an axis; the confluence-floor limit price is a new entry version. All after the trade-through re-run. | W5a |
| 3.2B | DELAYED_EP v2 (day-1 shock dvz ≥1.8, DCR ≥0.65; days 2–5 above day-1 AVG_PRICE; inside/NR, vol ≤55% of day-1) | matches EGE dEP_FLAG | **IN** (merge into EARNINGS_REACTION lane) | W5 |
| 3.2C | DEFENSIVE_ROTATION (GOLDBEES, SILVERBEES, MON100, LIQUIDBEES; pharma/FMCG/IT clusters when breadth < 25%) | not in EGE | **ADOPT (research lane)** — bhavcopy carries ETFs; long-only; measure first | W5 |
| 4 | Top movers audit, anti-operator gates, catalyst join, T-1 hindcast | built (Job C) | **IN** — REVIEW noted its ₹10 Cr / 2,000-trade filters drop small names; add an unfiltered recall view | A |
| 5.1(1) | themeLsBreadth / basketIgnition | declared, not computed live; Phase 1 n 25 | **AXIS** (compute live; underpowered) | W3 |
| 5.1(2) | Leader fired, peers coiled → sympathy peers | partly built (coiledSympathyPeers) | **ADOPT-MOD** — measured theme_leader IC is negative (NW t −3.5): test the **laggard** side explicitly | W5 |
| 5.1(3) | Theme follow-through ≥ 0.45 gate for breakouts | theme_FT IC +0.0249 (NW t 2.96) — the only positive measured factor | **ADOPT as AXIS on TIGHT_BASE / breakout lanes** (pre-registered), not a hard gate | W5 |
| 5.2 | Burst playbooks: 50% at +1.0–1.2R + zero-cost stop; exit on stretch ≥1.8 ADR above 10EMA, RSI2 > 85 above SMA5, LS < −0.15 fade; IPO exit on > 2 ADR above 10EMA or upper wick > 45% | not built | **ADOPT** as 3 pre-registered exit versions (not all combinations) | W5 |
| 6.1–6.4 | Clenow, FIP, MAX20/IVOL (Ansari lottery penalty), RSI2, Bandy limit | built, display-only | **AXIS / ranker** (MAX/IVOL penalty is new to EGE) | W5 |
| 6.5 | Triple barrier + MFE | X6 exists | **IN** (MFE reported, never treated as exit) | — |
| 6.6(1) | NSE 5× ladder W / D / 75m / 15m (375-min session = 5 × 75) | — | **ADOPT** as the W9 bar set; 75m bars aggregated from 15m (Dhan interval list to verify) | W9 |
| 6.6(2) | EMA50 determination zone (slope ≥ 0.08 ADR/day over 10 sessions; ≤1 cross in 20) | — | **AXIS** for trend-continuation lanes | W5 |
| 6.6(3) | EMA50 overhead ceiling as WASHOUT take-profit when below a flat/falling EMA50; >3.5 ADR extension vetoes E1 breakouts | — | **ADOPT** — cheap exit version X_EMA50 on WASHOUT; extension as AXIS on breakout lanes | W5a |
| 6.6(4) | 3-step break-and-retest of daily EMA50 (body break with dvz ≥1 → slope bends → retest from above in 2–8 sessions with VDU, DCR ≥0.6) | — | **ADOPT as a family** — it is RD's first-priority "pullback/reaccumulation" with a defined sequence; replaces single-candle U&R as the hypothesis, U&R kept as its control | W5 |
| 6.6(5) | 15m EMA50 body-close LTF entry vs E1/E3 | — | **ADOPT** (W9 entry version) | W9 |
| 6.7(1) | T1b NAV_FIX_POST_RMS_SWEEP using LAST_PRICE > CLOSE_PRICE > AVG_PRICE | LAST_PRICE available (Certain) | **ADOPT (cheap EOD test)** — mechanism story (MIS square-off, NAV window) is unverified; LAST_PRICE is a single print, so require a minimum last-trade filter or treat as noisy | W5 |
| 6.7(2) | T5 SSF basis + cash delivery squeeze: OI Δz **≥ +1.5**, compressed basis, cash dvz ≥1 | — | **CONFLICT** with the EGE §C line Gemini wrote the same day (OI Δz **≤ −1.5**). Split into **T5a SHORT_BUILD_INTO_DELIVERY** (OI ↑, basis compressing, cash dvz ↑ — pre-squeeze) and **T5b SHORT_COVER** (OI ↓ with price ↑ — squeeze under way). Long-only: measure only. | W5 |
| 6.7(3) | T3 KYLE_INVERSE (dvz ≥1.5, tz ≥1.2 inside a ≤0.45 ADR range at rising MA/AVWAP) | similar to EGE T3 COIL_TICKETS | **IN (merged)** — keep one definition; "Kyle's λ" is an analogy, not a measured impact coefficient | W3 |
| Part 7 step 5 | Factors passing BH-FDR and positive OOS graduate UNTESTED → **PROVEN** | — | **REJECT that rule** — a study reaches HISTORICALLY_STUDIED; SUPPORTED needs the forward paper ledger + machine gate (memory: PROVEN needs fillable, machine-checked forward evidence) | gate |
| Part 7 step 3 | Wire rsFp, ddr20, confluence, sas10, rsi2, Clenow into snipes ranking | partly | **AXIS first**, wire only what W5 supports | W5 |

---

## 4. What changes in the EGE plan (v2)

1. **New Stage A before new detectors** (RD §12): decision record schema + lifecycle/maturity states + three questions + dispositions + archive, consumed by COMMAND / drawer / EP / IPO / theme cards. Built on existing signals. Absorbs the UX spec's U1–U3.
2. **W5a urgent re-run:** WASHOUT with trade-through fills, conservative same-bar rule, stock/event-clustered CIs, absolute net R — plus QS Model A filters as axes and the EMA50 take-profit exit. Nothing is built on WASHOUT until this lands.
3. **Lanes re-prioritised:** WASHOUT (after W5a) · EARNINGS_REACTION (EP day-1 + dEP + PEAD, with earnings-content axis) · IGNITION_1_2D (EOD proxy now, intraday with Dhan) · PULLBACK_REACCUM (EMA50 break-and-retest family; flags/pennants/VCP/MA pullback as structure variants; single-candle U&R as control) · PRESENCE stays attention-only. Research lanes: IPO_WINDOW, DEFENSIVE_ROTATION, flow-pressure continuation vs reversal, pre-results event speculation (experiment sleeve only), economic links (Stage F). DEMAND_ZONE and SMC → Stage F axes.
4. **Mandates:** eligibility + allocation only; experiment sleeve replaces PILOT; Kelly off; gap-scenario loss reported; cluster/one-exposure-per-stock in W7. (W0 amended today.)
5. **Proof:** forward paper = forward evidence; lane-level gate with partial pooling; ≤2 pre-registered interactions per lane; absolute net R CI-low > 0 for SUPPORTED; named baselines (volume-only, breakout, presence, July–Oct study); old holdout declared burnt.
6. **Data:** bitemporal fields on every feed row (W1 amended today); ownership engine rules in W2; earnings-content parser added; SEBI masked FPI trade data as research-only.
7. **Wording:** disclosed vs inferred everywhere; LS and "fund footprint" language corrected; no "under-used in India" claims.
8. **Order:** W0 → **A (decision record + UI path)** ∥ W1/W2 (sources) ∥ W9 collection (Dhan) → **W5a** → W3 (sequence state, six dimensions, pivot-knowability) → W5 (three first families + axes) → W7 (mandate sim) → D (investigator) → F (SMC, economic links, ownership-conditioned entries, ML).

## 5. Rejected or held, with reasons

| Item | Reason |
|---|---|
| ER15 / seasonality as regime switches | Phase 1: switch not supported; axis only |
| Any untested metric as a hard gate (QS 1.1, 1.2, 5.1(3) as written) | Binding rule since 26-Oct; becomes an axis until W5 supports it |
| "Study passes FDR → PROVEN" (QS Part 7 step 5) | Contradicts the machine gate; studies reach HISTORICALLY_STUDIED |
| Blanket vetoes for pledge rise, lock-in days, QIP floor | Unmeasured; axes instead (RD §12). Execution restrictions (circuit-locked, ASM ≥2, no liquidity) stay hard |
| Synthetic volume profile presented as observed | Must be labelled an estimate or rebuilt from minute data |
| Kelly from CI-low; PILOT ≥100-trade rule | Replaced by fixed budgets + experiment sleeve |
| "Strategies under-used in India" framing | No evidence either way |
