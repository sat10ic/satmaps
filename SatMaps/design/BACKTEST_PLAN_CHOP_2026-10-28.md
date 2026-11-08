# Backtest plan — last-year chop, edge-detection first

Date: 2026-10-28 · Owner scope (restated today): personal-use NSE swing + intraday (SIP) edge-maximisation engine · Author: Fable 5.1 · Attribution-ID: attr-satmaps-backtest-plan-chop-20261028-001

Companions: `agent_briefs/candidate_setups_study.md` (Phase 1, running), `PRESENCE_ENGINE_SPEC_2026-10-28.md` §4, `UI_FINAL_VISION_AUDIT_2026-10-28.md` §3 (D1–D7), `HANDOFF_EDGE_PROVING_2026-10-26.md` (protocol), `PHASE_D_EDGE_PROVING_LOG.md` (what was already tried).

## 0. What the last year looks like (Certain, from our data)

- Phase D (2024-10-28 → 2026-10-26): 0 PROVEN cells of 14,280; `BREAKOUT_CTRL` −0.14R pooled; momentum-in-STRIKE −0.24R (q 0.02, HARMFUL); best cells were U&R and leader-pullback **with 3-day time exits**, in CHOP/MIXED ER states. EP/dEP family: **never tested** (extractor bug).
- Live ledger: last 12 months −0.07R (n 3,637), STRIKE −0.077R; last 40 snipes −1.00R (brake on).
- Footprint base rates (60 sessions): T-1 delivery/late-lift exceptions lift P(+4% next day) from 5.4% to 15–26%, with fat downside tails.
- Translation: in this tape, buying strength at the top of a range loses; buying flushes and reclaims with fast exits has the only positive cells; the information is in *participation* (delivery, tickets, late lift) and *events*, not in chart shape.

## 1. Protocol (every study, no exceptions)

Window: last 250 sessions (≈ 2025-10-20 → 2026-10-27); discovery = first 170, holdout = last 80 (sealed; 27-Oct hindcasts already looked at the last 2 sessions — disclosed). Universe: liquid ≥ ₹5 Cr MDVT, EQ, no BE/BZ, no circuit-locked entries. Fillable entries only (E1 buy-stop, E2 next open, E3 limit k×ADR); tiered costs; exits X1 time3 / X2 hold5 / X3 thirds / X6 triple barrier + family-specific exits. Control = random entries matched by session and liquidity tier, same exits; **lift** = family − control, date-clustered bootstrap CI95. Conditioning axes: regime (FLUSH/STRIKE/RECOVERY/NORMAL), market ER15 chop state, F&O vs cash, liquidity tier, catalyst window, footprint class. EB shrinkage to the family mean; BH-FDR 10% across families. Labels: NO EDGE SEEN / PROMISING / UNSTABLE / HARMFUL. PROVEN only via the registry machine gate after a live forward ledger (PES §4.4).

## 2. Phases

| Phase | Families | Data | Status |
|---|---|---|---|
| **1 — EOD discovery (running)** | 12 families from the docs: WASHOUT_RSI2, CAPITULATION_BEAR, UR_RECLAIM_21_50, DEP_FLAG_D3_D8, EP_DAY1_EOD (gap vs burst), PRESENCE_T1, PRE_RESULTS_PRESENCE, SHORT_MOMENTUM_BURST_2D, HEAVY_DELIVERY_UP_T1, ER_CHOP_SWITCH, IPO_WINDOW, THEME_LS_BREADTH_IGNITION | bhavcopy 250 sessions | Sonnet, `tools/testlab/study_candidates.py` → `CANDIDATE_SETUPS_STUDY_2026-10-28.md` |
| **2 — Quant.txt ranking layer** | (a) Clenow slope×R² and FIP63 as *ranking* inside each positive family (does smoother-trend selection raise lift?); (b) IVOL20 / MAX20 penalty (does excluding lottery names raise lift?); (c) Varadi asymmetry: washout depth 1.5 vs 2.5 ADR by regime, hold 2 vs 5 days; (d) Bandy limit k ∈ {0.5, 0.75, 1.0, 1.25} ADR fill-rate vs lift; (e) 52-week-high proximity ≥ 0.85 as a filter; (f) triple-barrier labelling (2.5 ADR / 1.0 ADR / 15 d) + SHAP over the 17 wave-4 features to rank which features predict the label — *feature pruning*, not a model to trade | same panel + `features.json` as-of (wave-4 fields exist for every stock-day via `features.stock_features`) | next, after Phase 1 report; one brief, Sonnet |
| **3 — Rotation and shorts** | (a) defensive/ETF rotation: when breadth < 40%, do GOLDBEES/SILVERBEES/pharma/FMCG baskets carry positive 5–20 day drift vs midcaps (Quant.txt §4 playbook 3)? (b) short side for F&O laggards: weak rally into a declining EMA21 with DCR ≤ 0.3 (fact-check §10.2) — long-only tool today; this phase only *measures* whether the short cell exists | index + ETF closes (bhav has ETFs), F&O list | after Phase 2; decision needed from owner on shorts |
| **4 — Intraday (SIP)** | 15-min ORB on EP day 1, 9:30 RVOL ≥ 35% of a normal day, DCR15m ≥ 0.6 above VWAP (playbook §2 M1); 3:20 pm EOD confirm vs next-open fill (how much of the EP move is lost by waiting); afternoon VWAP-reclaim scalps in Presence names; final-hour accumulation ratio (blueprint Frontier 1.4) as a T-1 tell | **Dhan minute bars** (owner re-auth) | blocked until Dhan token; spec written when Phase 1 lands |
| **5 — Live proof** | Presence lane forward ledger (Job C hindcast + `presence` ledger mode); weight re-fit every 20 sessions (D4); registry `can_promote` machine gate | nightly | starts tonight once Job C is wired |

## 3. How results change the engine (not just the report)

- Each PROMISING family → a **lane** with its own fillable plan and ledger, surfaced in Presence as a call (WATCH / BUY-STOP / STAND ASIDE), size 0 until the machine gate passes.
- Each family's exceptions that show lift → added to the Presence stack with the fitted weight (D4); those that show none in 60 live sessions → LAB.
- Regime-asymmetric parameters (Varadi) become per-regime constants in `config/`, re-fitted monthly, with the fit date on screen.
- HARMFUL cells (breakout chasing in chop, momentum in STRIKE) become explicit STAND ASIDE reasons on rows, not silent omissions.

## 4. Owner decisions pending

1. Shorts: measure only, or build a short lane for F&O laggards?
2. Dhan re-auth timing (unblocks Phase 4).
3. Holdout seal: the last 80 sessions are sealed for Phases 2–3; Phase 1 reports the holdout once, then it is burnt for those families.

## 5. Risks

250 sessions is one regime cycle; most families will fail FDR and the survivors will have small n — treat them as lanes to *watch live*, not rules. Correlated families (3, 10; 6, 9) inflate the test count. Intraday edges cannot be inferred from EOD bars; nothing here says anything about scalping until Phase 4 runs.
