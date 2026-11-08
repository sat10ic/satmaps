# SatMaps master rebuild plan

Date: 2026-10-31 · Author: Opus 5.5 (orchestrator) · Status: consolidated plan for owner approval · Attribution-ID: attr-satmaps-master-rebuild-plan-20261031-001
Supersedes as the **single controlling plan** (the detailed specs below stay as references, not separate queues): `EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md` (v2 + §K + §L), `PRESENCE_ENGINE_SPEC_2026-10-28.md`, `UI_FINAL_VISION_AUDIT_2026-10-28.md`, `UX_ARCHITECTURE_ADHD_2026-10-31.md`, `BACKTEST_PLAN_CHOP_2026-10-28.md`, `HANDOFF_EDGE_PROVING_2026-10-26.md`, `EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md`, `DISCOVERY_PRIORITY_CONTRACT.md`, `daily_reasoning_2026-10-28/DECISION_ENGINE.md`, `EGE_DOC_RECONCILIATION_2026-10-31.md`.

---

## 0. What SatMaps is for (owner's words, consolidated)

A **personal NSE swing + intraday (SIP) edge engine** that behaves like the 3-in-10 winning trader, not the 7-in-10 losing one:
1. **See it first** — spot smart-money presence and micro-signals across the whole market before the move (the 27-Oct ACUTAAS / HILINFRA / ONESOURCE misses must never repeat).
2. **Know what to do** — turn presence into a conditional plan (entry, stop, exit, size) using setups that are *proven on NSE*, from traditional price action, SMC, modern 2024–26 practitioners (J Law, Martin Luk, Jeff Sun, TraderLion speakers) and quant research.
3. **Adapt** — a polymorphic, market-aware engine: the same signal means different things in different regimes, themes, catalysts and liquidity.
4. **Take asymmetric risk on purpose** — mandates BALANCED / HIGH / ULTRA_HIGH, long-only, with an explicit experiment budget.
5. **Be usable by anyone, ADHD-friendly** — a 10-minute evening routine, plain words, one lit thing per screen, nothing hidden.
6. **Prove itself honestly** — every claim backed by fillable, after-cost, out-of-sample evidence; failures shown, not buried.

## 1. Binding rules (from the owner, this session and memory)

| # | Rule |
|---|---|
| R1 | Discovery first: attention is presence/catalyst-led over the whole universe; no top-N before the calendar join; every candidate gets a disposition. |
| R2 | Attention ≠ readiness ≠ capacity ≠ portfolio fit — separate fields everywhere. |
| R3 | Only fillable entries (next open, buy-stop, limit with trade-through). No close-of-signal-day fills in EOD mode. |
| R4 | "Proven" only by machine gate on forward paper evidence: absolute net R CI-low > 0 after costs, not just lift over random. Studies reach HISTORICALLY_STUDIED at most. |
| R5 | Pre-register before any outcome; fingerprint (sha256); never move a threshold after a result; locked holdouts opened once. |
| R6 | Polymorphic, not pooled: condition on regime × theme × catalyst × footprint × liquidity, with partial pooling — never hundreds of tiny untestable cells. |
| R7 | Modern practitioners lead; classics are brief checks. Don't conclude "no edge" from a narrow test set. |
| R8 | Disclosed (deals, holdings, filings) vs inferred (delivery, tickets, close location) — never "smart money bought" as fact. |
| R9 | UI: brutalist newsprint + Electric Blue; blue = ready-to-buy only; nothing hidden by collapsing tabs; plain words first, codes in hover; method-first workflow. |
| R10 | Long-only (owner: not interested in shorts). |
| R11 | Never read `.env`; never bypass bot checks; polite NSE client; owner does all logins (Dhan). |
| R12 | Sonnet codes, Haiku grunt, Opus reviews, orchestrator verifies (tests + screenshots + data checks). No git commit without owner OK. Every task logs to `design/MODEL_WORK_LOG.jsonl`. |

## 2. Where we stand (evidence, Certain unless marked)

| Area | State |
|---|---|
| Presence (footprint-first discovery) | Built: `presence.py`, nightly hindcast, archive, COMMAND panel (wave 1). Replay 26→27 Oct: 13.8% of list moved ≥ 1.75 ADR vs 3.2% market. First live day: 0/29. Jul–Oct study: presence as an **entry** −0.79% (n 1,538); reached +5% within 5 days 42.8% vs 27.9% market → **real attention signal, not yet a trade**. |
| Setup studies (1 year, fillable, controls) | 12 families: only WASHOUT_RSI2 robust lift (+0.16R), absolute ≈ breakeven. Pullback-on-presence: all 24 cells negative; RECOVERY regime ≈ 0 to +0.05R. Single-candle U&R −0.06…−0.17R. Breakouts in chop −0.14R; momentum in STRIKE −0.24R. Random entries lose −0.1…−0.26R this year. |
| Factor evidence | Theme follow-through IC +0.025 (NW t 2.96); theme leader IC −0.020 (NW t −3.5) → laggards over leaders. |
| India research | Bulk-deal buys peak at disclosure; IPO anchor unlock at d30 −3.5% (when >10% anchors sell); index inclusion reverses in ~9 days; delivery % never tested in Indian literature (our data is the first test). |
| Data integrity | **F&O closing auction since ~5-Aug-2026**: CLOSE = LAST in 94–97% of F&O rows → late-session-lift (LS) invalid for F&O names after the switch. Results feed missing Dec-25→Jun-26 (W1 fixing). E3 touch-fill was optimistic (minor in practice: +0.003R). |
| Risk/mandates (W0) | Done: `risk_profile.py`, BALANCED/HIGH/ULTRA_HIGH, experiment sleeve, Kelly off, gap scenario, lane-keyed ledger, registry can never widen ACT. 1,132 tests pass. |
| UI | COMMAND wave 1 done (Presence panel, WATCH calls, blue only on ACT, one breadth number). Other screens still dense (SETUPS 4,000 px; jargon; duplicate clocks). |
| Research library | 5 catalogues + 6 book digests (~93k words) in `design/research/`; master catalogue + test queue being synthesised. |
| Running now | Master catalogue (Opus) · conditional payoff-model study · price-action dials engine Phase A · W1 official feeds. |

## 3. Target architecture

```
DATA ──────────► SIGNALS ─────────► DISCOVERY ─────────► STRATEGIES ─────────► PROOF ─────────► ALLOCATION ─────► DECISION RECORD ──► UI / ALERTS
official NSE     footprint,          Presence (6 dims,     versioned lanes:      prereg, fills,    mandates,          one record per        TONIGHT routine,
bhavcopy,        structure (dials),  sequences), results   entry/stop/exit       baselines,        experiment         stock/theme/day:      COMMAND, drawer,
flows, filings,  flows, regime,      calendar join,        per family; dials     forward paper     sleeve, gap &      interesting /         LAB; plain words;
Dhan minutes     theme, catalysts    dispositions          engine; model         ledger, maturity  cluster risk       actionable / fit       blue = ACT only
(bitemporal)                         + random control      ranks inside lanes    ladder, decay                        + countercase
                                                                                                                         ▲
                                              RESEARCH DESK (later): investigator reads filings, peers, charts; frozen decisions vs deterministic baseline
```

## 4. Workstreams

### WS1 — Data (truthful, point-in-time)
| Item | Status / next |
|---|---|
| Results backfill Dec-25→Jun-26; short-selling leg; shareholding; pledge; SAST (bitemporal rows: `published_at`, `first_seen_at`, hash) | **DONE (`EGE_W1`: 4,218 earnings events; shareholding/pledge/SAST live)** |
| **F&O auction-close fix**: LS → None for F&O after switch; `auctionClose` flag; z-score history same-definition only; Presence plain-text update | **DONE (`RB_AUCTION_FIX`: `auction.py`, `presence.py`, `features.py`)** |
| W2: AMC portfolios (ownership-engine rules: ISIN, aliases, scheme vs AMC, corporate-action-adjusted qty, active vs index), NSDL FPI daily + sector, participant OI, FII/DII cash (context only), SLB, F&O ban/MWPL, IPO subscription + anchor names, index events, earnings-content parser (XBRL) **+ Fable §2.1 safety feeds (daily NSE price-band feed, corporate-action ex-date feed, nightly `fno_symbols.json` refresh, surveillance `<5d` staleness & `ASM-1` 0.5x cap)** | **IN_PROGRESS (`EGE_W2`)** |
| W9 Dhan: minute-bar collection (90-day chunks, survivorship audit, event panels + matched controls, reuse Chartforge adapter), 5× ladder W/D/75m/15m, time-of-day-normalised volume | **blocked on owner's Dhan re-auth** |

### WS2 — Discovery (see it first)
- Presence v2 (`RB_PRESENCE_V2`): six separate dimensions per row (participation anomaly, price response per participation, supply/structure, catalyst, tradability, evidence maturity); sequence state (impulse → pause → contraction → reclaim / failure); pivot-knowability; correlated flags counted once; peers-of-leaders and laggard stream (negative leader IC); small random control stream; results-in-window as attention boost, never an entry reason.
- **Closes `PRESENCE_ENGINE_SPEC` §5.2, §5.4, §9.2b & DPC 3/5/6:** (a) day-1 results bursts (`gap < 2.5%, move >= 2 ADR`) route to `EP` (`TRIGGER_READY`) instead of `DEP_BURST`; (b) lower `archetypes.py:64` visibility floor from `₹20 Cr` to `₹1 Cr` so `₹1–20 Cr` movers (`BBL`, `LTTS`) are discovered and labelled `SMALL / THIN_LIQ` instead of hidden; (c) rebuild 2-year on-disk footprint JSON strips (`web/public/data/footprint/*.json`) with post-Aug-2026 auction handling.
- Nightly hindcast extended: discovery recall, precision at the shown budget, lead time, false alerts.

### WS3 — Strategy research → tests (know what to do)
| Step | What | Status |
|---|---|---|
| 3.1 Master catalogue + queue | `research/MASTER_STRATEGY_CATALOGUE_2026-11.md` + `strategy_queue.json`: 1,172 items → 23 EOD + 12 intraday families, 16 exits, 26 axes; Batch 1 = F17 theme laggard, F03 flip zone, F05 CHoCH, F11 insider buys, F12 deals, F18 momentum rank (feature), F01 washout (=W5a), F04 trend pullback; conflicts G1–G23 | **DONE 31-Oct, verified** |
| 3.2 Price-action dials engine (source method, adapted) | Phase A rulebook + engine + sanity checks + behaviour tests + smoke (**DONE**, reviewed in `PA_DIALS_PHASE_A_REVIEW_2026-11.md`) → **Phase B Gate 0 fixes (`B1` funnel driver, `B2` purge 68 ETFs from stock pool, `M1` weekly twin ATR, `M2` twin `IndexError`, `M4` BO100 ADR twin, `M5` `ma_reclaim` above pivot, `m2` lower-circuit stop carry)** → Phase B 6-stage funnel (40k + common + as-traded versions; ≥30 trades → profitable → Sharpe ≥ 0.5 → beats matched twins (p < 0.05) → holds on universe half B; both eras) → Phase C locked year Nov-25→Oct-26 (rehearse, unlock once) → Phase D LAB page with provenance | **Phase B in progress (`RB_DIALS_B`)** |
| 3.3 Named systems inside the funnel | J Law M.E.T.S. confluence, Qullamägi flag, Minervini pivot, SMC sweep system, zone system (`z97PnFIPoFg` `zone_touch_count == 1` vs `>= 3`), Martin Luk / Jeff Sun rules where codable, **BO100_CONFIRM** (`5zPGO-10yF0`: skip the breakout bar, enter after a hammer / engulfing / gap-up / MA-bounce / MA-reclaim confirmation in 1–3 sessions, ≥30% prior move, clean candle, 4.5% stop, 1/3 at day 3–5 + breakeven, 3–4-day no-progress exit; ADR-stop twin) | in Phase A/B |
| 3.3b Pocket axes (same source) | `pocket_on` = Nifty AND midcap index above MAs · index trend-line break · universe recent-breakout-failure rate (also a WS5 brake) · sector breakout cluster count — axes, never gates until tested | with Batch 1 |
| 3.4 Event/flow families (study harness) | earnings reaction (`EGE_W5` on 4,218 backfilled events: EP day-1, dEP, PEAD with content axis **+ Fable §6 #8 2-way pre-results holding rule "APOLLO case"**), ignition 1–2D (EOD proxy), pullback/reaccumulation (EMA50 break-retest), IPO window (anchor-unlock aware), defensive rotation, flow pressure (continuation vs reversal) | Batch 1+ from the queue |
| 3.5 WASHOUT re-run (W5a) | trade-through fills, same-bar rule, stock+date clustering, Model-A filters as axes, EMA50 take-profit exit | **DONE (`WASHOUT_W5A_STUDY_2026-11.md`): 0/234 cells profitable after costs (`tt|X4` `-0.075R [-0.178,+0.044]`); P1 relative lift (`+0.168R`) failed to replicate in 2023–25 `PRE` (`+0.024R [-0.036,+0.085]`)** |
| 3.6 Conditional payoff model & polymorphic router replication | gradient-boosted P(target / stop / timeout) over all features + regime + theme breadth + catalysts + footprint persistence; purged walk-forward; top-K vs baselines; calibration; ranker only | **DONE (`PAYOFF_MODEL_STUDY_2026-10-31.md` & `ROUTER_BREADTH_REPLICATION_2026-11.md`): universe-wide ranker top-5 net R = `-0.023R [-0.113,+0.067]`; router skill over blind action mix = `+0.0028R [-0.011,+0.017]` (`ABSTENTION ONLY` — passive `E3_X4` limit order explains the `+0.101R` lift over `E2_X5`); LightGBM breadth #1 importance = split-count artifact (date-permuted log-loss delta `0.000`). Next: use as ranker inside Batch 1 lanes, not universe-wide** |
| 3.7 Exit versions | partials into strength; EMA 9/10/20 trails; breakeven-at-+1R vs wait-for-extension (code conflict `archetypes.py:328`); time stops; stretch exits; flat-EMA50 take-profit | inside each family's prereg |
| 3.8 Intraday (Dhan) | ORB on stocks in play, gap-go vs fade, VWAP/AVWAP reclaim, Market Profile day types/value area, opening-type classifier, first/last-hour momentum (NSE 2026 session changes; bimodal `09:30–10:30` & `14:30–15:25 IST` windows) | after W9 |
| 3.9 Mandatory study-design fixes (`EDGE_GENERATION_ENGINE_PLAN` §M) | Six code-verified fixes enforced across `RB_BATCH1_STUDY`, `RB_DIALS_B`, `EGE_W5`, and `EGE_F`: **(1) Non-NaN coverage windows** (`feed_registry.json` windows + 4,218-event `EGE_W1` earnings dataset; never train on 0%-coverage folds); **(2) Coiled theme laggards (`RS63` 55–80) in `theme_n >= 10` themes** (never buy `argmax(rs63)` `#1 leader`, which has `t_nw = -4.68` mean-reversion IC in `factor_ic_2026-10-26_v2.md`); **(3) `1.25–1.8 ADR` structural stops + EMA/structure trails** (avoiding the 65% `<1.0 ADR` stop guillotine and `X5` Day-2 prior-low choke); **(4) `10–20` session swing horizons** (matching 10d factor IC peak vs 3–5d `STT` drag); **(5) Per-family rankers** (never pool opposite mean-reversion & breakout families into linear Ridge); **(6) Candidate-pool conditioning without `adr_pct` volatility chasing** (report both R-units and ADR-units) | **Mandatory in RB2/RB3** |

### WS4 — Proof (be honest)
Prereg + hash before outcomes · fill realism (trade-through, gap, same-bar stop-first — **including updating production `snipe_ledger.py:206-212` from touch-fill to trade-through fill in `RB_LANES` and wiring Fable §1.5 copilot time-stop/circuit/registry fixes**) · baselines: matched random, volume-only, breakout, presence, Jul–Oct study · absolute net R + payoff tails · purged splits, date+stock clustering, cumulative FDR, partial pooling · forward paper ledger = frozen pre-session decisions, key `(session, symbol, lane)` + version + cell + mandate · maturity ladder EXPERIMENTAL → HISTORICALLY_STUDIED → FORWARD_OBSERVED → SUPPORTED / CONTRADICTED · weight fit every 20 sessions · auto-decay · retire, don't rescue.

### WS5 — Allocation (asymmetric risk, on purpose)
Done in W0: mandates change eligibility and allocation only; experiment sleeve BAL 0.5% / HIGH 2% / ULTRA 4% heat at 0.25× risk; ULTRA = 2% risk / 12% heat / 8 positions; Kelly off; gap-scenario loss reported. **Next (`EGE_W7`):** one allocator; correlated-cluster caps (same theme / results date); one exposure per stock across lanes; overnight event-gap limits; **Fable §1.2/§1.4 account-cash binding check (`binding = 'cash'` when tight stops exhaust cash before R-heat)**; process rules from the books (daily loss cap, post-loss pause, exposure throttle after losses) wired into `risk_limits`/guardrails; portfolio simulation per mandate with drawdown, gap loss and lock hits.

### WS6 — Decision record + UI (usable by anyone)
| Step | What |
|---|---|
| A. Decision record | `design/data/decisions/<session>.jsonl` (**DONE in `EGE_A`**): security/theme, strategy version, first-detected, attention rank, lifecycle state (DISCOVERED / FORMING / ARMED / TRIGGERED / INVALIDATED / EXPIRED), maturity, Interesting / Actionable / Suitable, evidence refs (disclosed vs inferred), countercase, trigger, invalidation, exit policy, horizon, expiry, capacity, missing inputs. Every surface reads it; failed/stale runs never show as "no opportunities". |
| U1–U3 (`RB_UI_FOUNDATION`, **DONE**) | glossary + plain-word vocabulary (codes in hover; banned-code test) · **TONIGHT** 4-step routine (Weather → Unusual → My list ≤ 5 → Holdings → Done) + all 12 tabs preserved after `RB_UI_REVERT_MERGE` · 6-element row anatomy |
| F0–F2 (`RB_UI_WORKFLOW`) | **`SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md`** (replaces destructive kill lists; `N1–N24` removals gated on explicit owner OK): `X1–X7` shared functions (one regime word, one breadth print, one date, `?` captions, zero non-ACT blue) + `K1–K7` plain-word chip kit + per-screen fine-tunes across all 12 tabs & Stock Card drawer |
| F3–F8 (`RB_UI_SCREENS` & `RB_UI_LAB_EVIDENCE`) | wire `K3–K7` engine outputs (`structure.json` overlays/tells, DPC 6 burst/pause words, study verdicts, lane ledgers, Presence v2 6-segment bar, RADAR RRG) + LAB maturity ladder & provenance-verified studies table |
| Alerts | only on material state/evidence changes |

### WS7 — Research desk (later)
Investigator (DISCOVERY_REASONER): universe search, dossiers, filing diffs, peers, Chartforge charts, countercase, recruit outside READY/WATCH; frozen pre-session decisions compared with the deterministic ranking under the same coverage. Starts after ≥ 20 live hindcast sessions and the decision record.

### WS8 — Operations & reliability
Nightly `refresh_all` order (`RB_OPS`: `fno_symbols` → `surveillance` (`<5d` age check) → features → `auction` flags → 2y `footprint_build` → `structure` → archetypes → theme_tells → event_guard → presence → readings → build_setups → `lanes` → `decisions` → top-movers audit → ledger → final) · **2027 `nse_holidays.json` calendar update + fail-safe `stamps.is_trading_day` (Fable §2.1)** · freshness/stale states · full suite green each wave · `MODEL_WORK_LOG.jsonl` per task · TASKS.md and build graph kept current.

## 5. Roadmap (gates in bold)

| Stage | Contents | Gate to pass |
|---|---|---|
| **Now (running)** | master catalogue · conditional model study · dials Phase A · W1 feeds | each reviewed by Opus + verified by orchestrator |
| **Stage 1 — truth & foundation** | F&O auction-close fix · W1 lands · decision record (A) · U1–U3 on COMMAND · WASHOUT re-run (W5a) | suite green; replay fixtures; screenshots vs wireframe |
| **Stage 2 — first serious evidence** | dials Phase B funnel · Batch 1 event/flow families · model study read-out → features into lanes · W2 feeds in parallel | **prereg hashes exist before every run**; funnel tables + family verdicts |
| **Stage 3 — final tests & lanes** | dials Phase C locked year (owner go) · surviving families become versioned lanes with forward paper ledgers · Presence v2 (six dims, sequences) · W7 allocator sim | **locked year opened once**; lanes ≥ HISTORICALLY_STUDIED |
| **Stage 4 — intraday** | Dhan collection → intraday queue (ORB, gap, VWAP, Market Profile) through the same funnel | **owner Dhan re-auth** |
| **Stage 5 — daily use** | TONIGHT routine live with lanes; U4–U8; screens wave 2–3; LAB results pages with provenance | owner's 10-minute routine timed; first-time-user test |
| **Stage 6 — research desk & expansion** | investigator; SMC axes; economic links; ownership-conditioned entries; ML three-outcome ranking in lanes | ≥ 20 live sessions; beats the simpler version on forward evidence |
| **Continuous** | nightly hindcast; weight fit every 20 sessions; decay demotion; promotion to SUPPORTED only by the machine gate | — |

## 6. Decisions needed from the owner

1. Approve this master plan as the single controlling plan.
2. Re-authorise Dhan (unblocks Stage 4).
3. Your UX spec revisions (what to change).
4. Go/no-go for the dials Phase C locked-year test when Phase B is done.
5. Experiment-sleeve sizes (provisional BAL 0.5 / HIGH 2 / ULTRA 4% heat) and which mandate to run day to day.
6. A checkpoint git commit of the current working tree.

## 7. Risks

- One year of data in one regime: most families may fail; survivors start as lanes on paper, not money.
- Practitioner thresholds are US-derived; India costs (~0.24% per delivery round trip) kill thin edges.
- Several feeds may not be scriptable (pledge, SLB, IPO subscription); some research sources were paywalled or blocked.
- Too many parallel tests inflate false discoveries → prereg + cumulative FDR + locked year are non-negotiable.
- UI change fatigue: owner muscle memory — codes stay in hover; screens change in waves.

## 9. v2 — build loop (2026-11-01, owner: "build loop, no human stoppages, decide yourself")

**New evidence since v1 (Certain, files verified):**
- Payoff model (`PAYOFF_MODEL_STUDY_2026-10-31.md`): top-5 net −0.023R [−0.113, +0.067]; beats random by ~0.1R; fails without auction rows; boosted ≈ logit.
- Gemini's corrected polymorphic study (`POLYMORPHIC_AI_STUDY_2026-10-31.md`, prereg `b675c7f8…`) independently agrees: top tiers' net R CIs all include 0. Its stop table backs our stop design (median 1.5 ADR; 5.6% > 3 ADR).
- **Taken seriously, replicated & settled (`ROUTER_BREADTH_REPLICATION_2026-11.md`, `RB_ROUTER_REPL` DONE):**
  - **All-4 action router (`ABSTENTION ONLY`):** `ROUTED_ALL4` beats fixed `E2_X5` by `+0.1007R [+0.0383, +0.1603]`, but per-event routing skill over a blind action mix is **`+0.0028R [−0.011, +0.017]` (indistinguishable from 0)**; simply placing a passive `E3_X4` (`−0.75 ADR`) limit order on every signal earns `+0.117R` over `E2_X5` (`−0.016R/signal`, `−0.071R/filled trade`).
  - **Breadth importance (`ARTIFACT OF IMPORTANCE METHOD`):** A synthetic random `AR(1)` series ranks **#1 of 95 features** by LightGBM split count (`865` vs `658` splits for `breadth50`, rank 1 of 95); date-block permutation OOS log-loss delta of breadth is **`0.0000`**.
- **WASHOUT W5a (`WASHOUT_W5A_STUDY_2026-11.md`, `EGE_W5A` DONE):** 0/234 cells profitable after costs (`tt|X4` `−0.075R [−0.178, +0.044]`); P1 relative lift (`+0.168R`) failed to replicate in the 2023–25 `PRE` window (`+0.024R [−0.036, +0.085]`, 0/234 cells).

**Decisions taken by the orchestrator (owner delegated):**
1. This plan controls; build graph nodes `RB_*` + remaining `EGE_*` are the queue.
2. Day-to-day mandate = **ULTRA_HIGH** (owner numbers 2/12/8); sleeves stay BAL 0.5 / HIGH 2 / ULTRA 4% at 0.25× risk; PILOT label only.
3. Dials Phase C is unlocked by the orchestrator after Phase B + rehearsal pass (logged).
4. Local checkpoint commit per completed wave; **never push**.
5. Intraday (EGE_W9) waits only on the Dhan token (owner runs `Dhan Login.cmd`); everything else proceeds.
6. Heavy studies run one at a time (shared RAM).

**Routing:**
- Haiku: ledgers, fixtures, CSS, plumbing, registration, nightly wiring.
- Sonnet: engines, studies, UI components.
- Opus: reviews at each gate and the UX spec draft.
- Orchestrator: verification, screenshot vision checks, UI fine-tuning, final audits.

**Build graph (status in `BUILD_GRAPH_V2.md`):**

| Wave | Nodes | Gate |
|---|---|---|
| RB1 | RB_GEMINI_LEDGER · RB_AUCTION_FIX · RB_DIALS_A · EGE_W1 · RB_UX_SPEC_V2 · EGE_A · EGE_W5A | suite green; Opus review of dials A; spec has wireframes + manifests |
| RB2 | RB_ROUTER_REPL (DONE) · RB_BATCH1_STUDY (DONE) · RB_DIALS_B (+ Phase A B1/B2/M1–M5 fix gate) · EGE_W3 (DONE: + Gemini §C, BO100 detectors, QES Part 6 factors) · EGE_W2 (+ Fable §2.1 price-band/ex-date/fno_symbols/surveillance feeds) · RB_UI_FOUNDATION (DONE) | prereg before every run; vision check vs wireframes |
| RB3 | RB_DIALS_C · RB_LANES (+ Fable §1.1 trade-through ledger & §1.5 copilot/guardrail fixes) · RB_PRESENCE_V2 (DONE: + §5.2/§5.4 2y strip rebuild/§9.2b DPC 3) · EGE_W5 (+ Fable §6 #8 APOLLO rule) · RB_UI_WORKFLOW (`SCREEN_EDGE_FINETUNE_PLAN` F0–F2, DONE) · EGE_W7 (cluster/cash-binding/gap caps; no Kelly) | locked year opened once; lanes write frozen decisions |
| RB4 | RB_UI_SCREENS (`SCREEN_EDGE_FINETUNE_PLAN` F3–F8) · RB_UI_LAB_EVIDENCE · RB_OPS (+ Fable §2.1 2027 holiday fix) · EGE_W9 (token) | every tab screenshot; provenance second reader |
| RB5 | RB_FINAL_AUDIT | engine · AI · tool · usability/UX all PASS |

**Done when:** RB_FINAL_AUDIT passes with evidence files, and every other node is DONE or parked with a stated external reason.

**Locked-year status (audit M4):** the 2025-11-01..2026-10-27 window is spent (13 logged reads, `design/data/LOCKED_YEAR_LOG.jsonl`), so the clean out-of-sample test is forward paper from 2026-10-28.

## 8. Document map

| Need | Read |
|---|---|
| Engine layers, data sources, lanes, mandates, proof rules | `EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md` (v2, §K, §L, §M), `FABLE_REVIEW_2026-10-26.md` (§1–§2, §6) |
| Presence details | `PRESENCE_ENGINE_SPEC_2026-10-28.md` (+§5.2, §5.4, §9, §10) |
| UI grammar and fine-tune plan | `SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md` (controls F0–F8 & N1–N24), `UI_FINAL_VISION_AUDIT_2026-10-28.md`, `UX_ARCHITECTURE_ADHD_2026-10-31.md`, `UX_SPEC_V2_2026-11-01.md` |
| Price-action test method | `agent_briefs/price_action_dials_engine.md` + `_v2_addendum.md`, `PA_DIALS_PHASE_A_REVIEW_2026-11.md` |
| Research library and queue | `research/catalogue_*.md`, `research/books/*.md` (incl. `breakouts_100_trades_transcript.md`, grade C, conflicts G1–G4), `research/MASTER_STRATEGY_CATALOGUE_2026-11.md`, `research/strategy_queue.json` |
| Evidence so far | `CANDIDATE_SETUPS_STUDY_2026-10-28.md`, `PRESENCE_PULLBACK_STUDY_2026-10-31.md`, `WASHOUT_W5A_STUDY_2026-11.md`, `PAYOFF_MODEL_STUDY_2026-10-31.md`, `POLYMORPHIC_AI_STUDY_2026-10-31.md`, `ROUTER_BREADTH_REPLICATION_2026-11.md`, `GEMINI_IMPLEMENTATION_LEDGER_2026-11-01.md`, `PHASE_D_EDGE_PROVING_LOG.md`, `data/factor_ic_2026-10-26_v2.md` |
| Reconciliations | `EGE_DOC_RECONCILIATION_2026-10-31.md`, `DISCOVERY_PRIORITY_CONTRACT.md` |
| Build board | `BUILD_GRAPH_V2.md` (`RB_*` + `EGE_*` nodes; Attribution-ID: `attr-satmaps-buildgraph-amalgamation-patch-20261101-001`, `attr-satmaps-backtest-audit-rules-20261101-002`) |
