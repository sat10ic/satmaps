# Polymorphic architecture doc: item ledger (2026-11-01)

Source: `design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md` (read in full, sections 1-8 including 7.1-7.5).
Attribution-ID: attr-satmaps-polydoc-ledger-20261101-001
Status: ledger only. No code changed. Nothing here is PROVEN or SUPPORTED.

## Owner rulings applied

1. **No item is dropped by a test.** The owner ruled: "I don't trust your studies... very loose one dimensional studies not accounting for market dynamics and inefficiencies." So `TESTED-FAILED` is not used. Every earlier study verdict (NO EDGE SEEN, NOT CONFIRMED, UNDERPOWERED, all setups lost) is recorded as `UNPROVEN-1D`: the test was one-dimensional and was not routed by regime, stage, footprint or catalyst. Each such row names the state the item is meant to fire in.
2. **Every doc setup and rule stays IN and maps to a build-graph node.** `REJECT` is not used. Items the catalogue rejected (short side, US-only, macro) are carried as `UNPROVEN-1D` axes or measure-only items, with the reason quoted.
3. **Conflicts with owner decisions stay flagged**, each with a proposed merge (section "Conflicts").
4. `CONFLICTS-WITH-PLAN-DECISION` is a second conflict label for decisions in the EGE plan (Kelly off) that the owner did not list.

## Disposition legend

| Code | Meaning |
|---|---|
| BUILT | In code and running, per the cited file |
| PARTIAL | Some of the item exists; the named remainder is missing |
| MISSING | No code and no measured test |
| UNPROVEN-1D | Measured or cited, but only one-dimensional; not routed by regime/stage/footprint/catalyst. Keep in, state the intended firing state |
| CONFLICTS-WITH-OWNER-DECISION | Conflicts with ULTRA_HIGH 2%/12%/8, long-only, PILOT 4% at 0.25x, or LLM routing. Merge proposed in Conflicts |
| CONFLICTS-WITH-PLAN-DECISION | Conflicts with an EGE/rebuild plan decision, not an owner decision |
| DEFER | Blocked on missing data or infrastructure, named |

Node column: an existing `build_graph_v2.json` id, or `NEW: <name>`.

## Evidence key (short)

- WASHOUT = `WASHOUT_W5A_STUDY_2026-11.md` section 7. Verdict: LIFT ONLY on window ALL, PRE NO EDGE SEEN; no cell PROFITABLE AFTER COSTS.
- PAYOFF = `PAYOFF_MODEL_STUDY_2026-10-31.md`. Verdict: NO CONDITIONAL EDGE SEEN; top-K5 -0.023R.
- ROUTER = `ROUTER_BREADTH_REPLICATION_2026-11.md`. Router verdict ABSTENTION ONLY (+0.003R skill); breadth ARTIFACT OF IMPORTANCE METHOD.
- BATCH1 = `BATCH1_CATALOGUE_STUDY_2026-11.md` (v2). F04 pullback best cell E3_HOLD15 +0.177R CI [-0.257,+0.634] n=768 PROMISING. F11 insider best E2_X6 +0.053R n=217 PROMISING. F12 deals best E2_X5 +0.113R n=63 PROMISING. F17 laggard N10 E2_X5 -0.150R CI [-0.246,-0.051] PROMISING. No cell PROFITABLE AFTER COSTS. Ranks by net R.
- BATCH2 = `BATCH2_STUDY_2026-11.md`. Discovery trade cells 153/153 NO EDGE SEEN. F16 best +0.063R n=71. F10 best +0.109R n=111. F22 chooser LIFT ONLY on prereg rule, strict NO EDGE SEEN. Locked year 210/210 NO EDGE SEEN (exploratory).
- BATCH3 = `BATCH3_STUDY_2026-11.md`. F14 best E2_EMA21 +0.093R CI [-0.110,+0.315] LIFT ONLY (q_lift 0.0105). F07 best -0.057R NO EDGE SEEN. F14 locked-year primary: NOT CONFIRMED (net -0.143R). F15 DEFERRED (missing data).
- CATALYST = `CATALYST_W5_STUDY_2026-11.md`. Discovery window only. dEP ARM3 6 cells: locked-year NOT CONFIRMED (pooled -0.022R CI [-0.276,+0.232]). APOLLO UNDERPOWERED (no board-meeting intimations before 2025-12).
- PA_DIALS = `PA_DIALS_STUDY_2026-11.md`. Phase C: 1 of 41 candidates held on A, within chance (P>=0.05). Setup-as-a-whole: all 10 setups negative total R on A and B (e.g. sweep_reclaim -61.5R, trend_line -79.9R over 953 versions). Named BO100_CONFIRM -0.161R A (n=37).
- DETECT = `DETECTOR_FIRE_RATES_2026-11-01.md`. Fire rates over 120 sessions; v2 recal targets 0.1-0.5%.
- Codebase checks (this ledger, Certain unless marked): `web/tools/risk_profile.py` profiles (lines 51-78), kelly_cap null (line 18, 94); `web/tools/readings.py:21` hurst(win=120) stock-level only; `web/tools/copilot.py:86,338,421` announcement and board-meeting detection; `web/tools/auction.py:1-11` auction cutover 2026-08-03; `web/tools/advisor_gemini.py:3-5,11,24` Gemini API key from web/.env, text-only JSON; `web/tools/advisor_pi.py:11`, `chart_review.py:10`, `advisor_analysis.py:21` use the `pi` CLI with model xai/grok-4.7 (provider Unverified). Grep hits for kalman, sakata, launch pad, round number, sortino, VIX, fiidii, fusion, cold/hot, heartbeat, 15:35 sweep, stage-2, beach ball, amihud: zero in web/tools. `v01_sizing.py` is not in the web/tools listing (doc name unverified). Not opened: `build_ipo.py` depth rule, `regime.py` breadth gate, `footprint.py` HV flags, `vendor/usic_setups.py`. Those rows are marked Unverified where used.

---

## 1. Pathology and framing (doc section 1)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 1.1 | Static AND-gate rule clusters fail in non-stationary regimes | UNPROVEN-1D | PA_DIALS Phase C: all 10 setups negative; WASHOUT and BATCH3 one-dimensional | RB_LANES | all (framing) |
| 1.2 | Forced-flow counterparties make static pivots fail up to 80% | UNPROVEN-1D | Doc claim only; no own forced-flow cell; F15 DEFERRED | NEW: CHOP-FORCED-FLOW | CHOPPY and forced-seller days |
| 1.3 | Published edge decays 26% out of sample, 58% after publication | PARTIAL | Prereg and FDR logic exist (V07 DONE); decay monitor not built | V07 | proof gate |
| 1.4 | Dual-error trap: tight rules starve, loose rules ruin | PARTIAL | BATCH1 verdict ladder; DIALS_C funnel | RB_DIALS_C | entry and sizing |
| 1.5 | Polymorphic state machine replaces one deterministic scanner | PARTIAL | RB_LANES DONE (lanes.py); ROUTER: router skill +0.003R only | RB_LANES | all |
| 1.6 | Route by regime x archetype x footprint x catalyst, not pooled cells | UNPROVEN-1D | ROUTER section 3.2: no per-event routing skill on one axis | RB_ROUTER_REPL | all |

## 2. Teacher engines (doc section 2)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 2.1 | Manas: risk 0.5-1% of capital; shares = floor(risk/(entry-stop)) | BUILT | risk_profile.py:63-78 profiles and size formula; 2% ULTRA differs (C1) | EGE_W7 | all sizing |
| 2.2 | Manas FAF ruin arithmetic (45/18/6 trades to ruin at 1/2/5%) | UNPROVEN-1D | Illustrative student data; not a rule | EGE_W7 | ruin-check fixture |
| 2.3 | Manas trend continuation after brief consolidation on volume | UNPROVEN-1D | F04/F06 measured: BATCH1 F04, PA_DIALS breakout 202 versions negative A | RB_DIALS_C | EXPANDING |
| 2.4 | Manas MA pullback to 20/50 EMA as selling volume dries | UNPROVEN-1D | BATCH1 F04 E3_HOLD15 +0.177R CI [-0.257,+0.634] n=768; pullback-on-presence 24 cells negative (PRESENCE_PULLBACK) | RB_BATCH1_STUDY | EXPANDING pullbacks; RECOVERY |
| 2.5 | Manas SVRO: settled-price/volume breakout setup | DEFER | Teacher manuals not extracted (doc 8.4); no catalogue row | NEW: MANUAL-EXTRACT | EXPANDING |
| 2.6 | Manas dynamic size cut when ADR jumps from 3-4% to 8-10% | MISSING | No ADR-regime sizing in risk_profile.py (Unverified by grep) | NEW: ADR-REGIME-SIZE | all sizing |
| 2.7 | Manas immediate post-entry GTT stop automation | PARTIAL | snipes.py; GTT path needs Dhan token | RB_OPS | all |
| 2.8 | Manas hunts 1:20-1:30 R:R outliers in confirmed markup | UNPROVEN-1D | PAYOFF top-5 net -0.023R; right tail not isolated | RB_DIALS_B | EXPANDING |
| 2.9 | Umang MBI-EM breadth exposure model gates risk | MISSING | No MBI code (grep 0 for mbi as word); breadth tested only as an axis | NEW: MBI-EM-GATE | regime gate, all |
| 2.10 | Umang: multi-day EOD swing horizon fits small accounts | BUILT | EOD architecture; trade-through fills EGE_W5A | EGE_W5A | all |
| 2.11 | Umang PEAD/EP catalyst velocity bursts, 3-15 days | UNPROVEN-1D | CATALYST dEP NOT CONFIRMED (locked); APOLLO UNDERPOWERED | EGE_W5 | Transitional and catalyst |
| 2.12 | Umang recursions and spurts: early fractal entries at fraction of stop | MISSING | No recursion or spurt detector | NEW: EARLY-FRACTAL-ENTRY | EXPANDING |
| 2.13 | Umang triple-layer protection; sell into strength at ADR multiples over 5/10/21 EMA | PARTIAL | archetypes.py CHOPPY T2 2 ADR above EMA21 (archetypes.py ~330); expansion trims missing | RB_DIALS_B | EXPANDING and CHOPPY |
| 2.14 | Umang IPO and upper-circuit momentum candidates | UNPROVEN-1D | BATCH3 F07 4% burst n=4455 -0.057R NO EDGE SEEN (1-D) | RB_LANES | EXPANDING |
| 2.15 | Sakata Goho multi-bar candle psychology | DEFER | Sakata manual not extracted (doc 8.4) | NEW: MANUAL-EXTRACT | all |
| 2.16 | San-po (Rising Three): Day-1 marubozu with DCR >= 0.80 and volume >= 1.5x SMA20 | MISSING | No San-po detector | NEW: SAN-PO-DELIVERY | EXPANDING, after impulse |
| 2.17 | San-po: Days 2-4 inside, volume and delivery both contract; Day-5 entry | MISSING | As 2.16; delivery-contraction gate absent | NEW: SAN-PO-DELIVERY | EXPANDING |
| 2.18 | San-sen and San-ku bottoming via undercut or gap | MISSING | No detector; undercut family measured only | NEW: SAN-SEN-GAP | CHOPPY |
| 2.19 | Flush-and-reclaim: single-print tail, snap back above broken level | UNPROVEN-1D | PA_DIALS sweep_reclaim 1121 versions negative (-61.5R A); F02 family | RB_DIALS_C | CHOPPY |
| 2.20 | Oops reversal (gap below prior low, reclaim) | UNPROVEN-1D | F02 family; PA_DIALS negative | RB_DIALS_C | CHOPPY |
| 2.21 | Dalton 3-to-1 day from TAP30 and IB (94% next-session figure) | DEFER | Needs 30-min TPO from minute bars (Dhan); 94% is one US bond sample (doc 8.1) | EGE_W9 | intraday |
| 2.22 | Initiative buying tail, rotation factor, IB extension | DEFER | TPO minute data | EGE_W9 | intraday |
| 2.23 | Daily one-timeframing break as trend-hold exit | MISSING | Catalogue X06 queued, no evidence | RB_DIALS_B | EXPANDING hold |
| 2.24 | Chhirag behavioral context-setup-entry diagnosis | MISSING | Not encoded; VLM audit is the only candidate | NEW: VLM-EOD-AUDIT | all |
| 2.25 | Chhirag four-part utility: earn, save capital, save profit, save time | PARTIAL | Stop and trail exist; time stop only in coil test (X05, IC) | RB_DIALS_B | all |
| 2.26 | Hierarchical mother-child score f(mother stage, base, child trigger) | MISSING | No nested score; structure.py has classic detectors only | NEW: MOTHER-CHILD-SCORE | EXPANDING and BASE |
| 2.27 | Within-inside bar (WIB) at right-side pivot inside 4-8 week base | MISSING | No WIB detector | NEW: MOTHER-CHILD-SCORE | BASE, transitional |
| 2.28 | Base depth >10%: successive contractions T1>T2>T3 required | PARTIAL | structure.py flags, pennant_at, VDU (EGE_W3 DONE); contraction count absent | EGE_W3 | BASE |
| 2.29 | Base depth >40%: reclassify to bottom carving, veto breakout | MISSING | Not built | NEW: IPO-5CLASS | BASE (all) |
| 2.30 | Overdoing the base: time filter when no contraction | MISSING | Not built | NEW: MOTHER-CHILD-SCORE | BASE |
| 2.31 | Negligible volume on red days and extreme spread tightness as trigger | PARTIAL | pullback_vdu feature (C21 IC +); spread-tightness absent | EGE_W3 | BASE, pullback |
| 2.32 | IPO five-class taxonomy (flags/J-curve, shallow-narrow, shallow-wide, deep-wide, bottom carving) | MISSING | Not built | NEW: IPO-5CLASS | IPO post-listing |
| 2.33 | Replace static <=28% IPO depth rule in IPO_BREAKOUT | MISSING | Doc 6 says static 28%; build_ipo.py not opened (Unverified) | NEW: IPO-5CLASS | IPO_BREAKOUT |
| 2.34 | IPO examples used as taxonomy fixtures (JYOTICNC, QUADFUTURE, AWHCL) | UNPROVEN-1D | Anecdotes; no test | NEW: IPO-5CLASS | fixture only |
| 2.35 | IPO subscription multiple and pricing at top of band as value gap | DEFER | IPO subscription feed (EGE_W2 ipo_subs) | EGE_W2 | IPO |
| 2.36 | Pryzby row 63 IPO initial-high breakout; row 66 fast trim | UNPROVEN-1D | BATCH2 F10 AV best +0.109R n=111 NO EDGE SEEN (1-D); X12 queued | NEW: IPO-5CLASS | IPO listing windows |
| 2.37 | IPO lifecycle zones (boom, growth transition 6-12 months, new momentum) | UNPROVEN-1D | BATCH2 F10 1-D; R17/R21 not separately tested | NEW: IPO-5CLASS | IPO age buckets |

## 3. Institutional presence and freshness (doc section 3)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 3.1 | Bhavcopy delivery, trades, AVG_PRICE used as footprint | BUILT | bhav_store, footprint.py; RB_PRESENCE_V2 DONE | RB_PRESENCE_V2 | presence |
| 3.2 | Four retail misreads: absolute delivery %, chasing spike day, high-delivery red days, sideways regime | PARTIAL | Presence v2 auction-aware; Day-2 confirmation partly via E1 | RB_PRESENCE_V2 | presence |
| 3.3 | Deliv_Z >= 2.0, Ticket_Z >= 1.5, DCR >= 0.70, close above AVG_PRICE | UNPROVEN-1D | dvz/tz features (21 and 18 files); T3 coil tickets fire 0.0226% v1, 0.1375% v2 (DETECT); BATCH3 F14 LIFT ONLY, locked NOT CONFIRMED | EGE_W3 | BASE accumulation, neutral and up regimes |
| 3.4 | Small-cap delivery spikes cross-checked against bulk and block deal archive | PARTIAL | deals.py feed (EGE_W1); swap-detection test absent | EGE_W1 | small caps |
| 3.5 | 30-minute session volume factor VF_k against 7-day same-period | DEFER | No minute bars (Dhan token) | EGE_W9 | intraday |
| 3.6 | Staircase: consecutive elevated 30-minute periods with >70% delivery | DEFER | Minute bars | EGE_W9 | intraday |
| 3.7 | Lunch anomaly: VF 1.5-3.0 across periods G-I above VWAP | DEFER | Minute bars | EGE_W9 | midday |
| 3.8 | Closing ramp: late-session lift via last-30-min VWAP | PARTIAL | RB_AUCTION_FIX DONE: invalid for F&O from 2026-08-03 (auction.py). Kept for cash names and pre-cutover history only | RB_AUCTION_FIX | close |
| 3.9 | Accumulation and distribution day ledger (volume > SMA30, delivery >= 50%, DCR > 0.5) | UNPROVEN-1D | BATCH3 F14 1-D; locked NOT CONFIRMED | RB_PRESENCE_V2 | BASE |
| 3.10 | Net accumulation delta across 58 NSE industry groups | MISSING | No group-level delta; cluster_radar.py weights 0 | NEW: THEME-ACCUM-DELTA | THEME rotation |
| 3.11 | Average-volume step-up: SMA50(t)/SMA50(t-60) >= 1.5 | MISSING | Not in footprint (doc 6, Unverified by grep) | EGE_W3 | BASE |
| 3.12 | HV1 / HVE / HVIPO highest-volume flags | PARTIAL | Usic hvc_reclaim vol_mult 2.5 (doc 7.1 mapping, Unverified); HV1/HVE/HVIPO absent | EGE_W3 | ignition bar |
| 3.13 | VDU over 10-20 sessions plus ATR compression = lock-up | PARTIAL | VDU feature exists; ATR compression absent | EGE_W3 | BASE |
| 3.14 | FII net cash filter (noise between -1,500 and +1,500 Cr; streak > 3 sessions > +2,000 Cr) | DEFER | FII/DII cash feed not ingested (grep 0); EGE_W2 fiidii planned | EGE_W2 | macro |
| 3.15 | FII streak-length decay law | DEFER | Same feed | EGE_W2 | macro |
| 3.16 | DII contrarian cushion: halve size when FII sells and DII buys >1,200 Cr | DEFER | Same feed; sizing half lives in EGE_W7 | EGE_W2 | macro |
| 3.17 | FII/DII divergence: top-3 sectors >60% delivery, entry after 09:20/09:30 candle | DEFER | FII/DII feed and intraday bars | EGE_W2 | macro, intraday |
| 3.18 | India VIX veto above 18-20; expiry-rollover veto | DEFER | VIX not ingested (catalogue C06); expiry-week axis MISSING | NEW: VIX-FEED | stress regime |
| 3.19 | Stage-2 alignment weights (1.25x/0.75x/veto) | PARTIAL | TT8 trend template in build_leaders (catalogue C19 built); stage weighting absent | RB_LANES | BASE |
| 3.20 | Base counting since stage-2 ignition | MISSING | Not built | NEW: BASE-COUNT | BASE |
| 3.21 | Touch-count decay on MA (R42): first touch after breakout is best reload | UNPROVEN-1D | BATCH1 F04 1-D; no touch-number split reported | RB_BATCH1_STUDY | EXPANDING pullbacks |
| 3.22 | Horizontal support tested 3-5 times is a stop cluster | MISSING | Not built | NEW: SUPPORT-TOUCH-COUNT | CHOPPY support |
| 3.23 | RS new high before price; drawdown resilience in corrections >10% | PARTIAL | rsBefore present (build_leaders line 143 per doc, Unverified); resilience absent | RB_LANES | CORRECTION |
| 3.24 | Beach ball underwater: beats N500 on 60%+ of correction days, holds 21 EMA | UNPROVEN-1D | BATCH2 F16 best +0.063R n=71 NO EDGE SEEN (1-D); divergence leaders -0.438R vs -0.368R control | RB_LANES | CORRECTION (index >10% down) |

## 4. State estimation, regime router, sizing (doc section 4)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 4.1 | 2D local-linear-trend Kalman filter for level and slope | MISSING | kalman grep 0 in web/tools | NEW: KALMAN-TREND | EXPANDING; all trails |
| 4.2 | Velocity filter: arm continuation only when slope > threshold | MISSING | Part of 4.1 | NEW: KALMAN-TREND | EXPANDING |
| 4.3 | Non-chasing residual Z gate in [-0.5, +0.5] | MISSING | Part of 4.1 | NEW: KALMAN-TREND | pullback entries |
| 4.4 | Posterior-uncertainty sizing scaled by 1/sqrt(P) | MISSING | Part of 4.1 | NEW: KALMAN-TREND | sizing |
| 4.5 | Regime-adaptive trail L_t - k*sqrt(P) | MISSING | Part of 4.1; X03 EMA trails have no own evidence | NEW: KALMAN-TREND | EXPANDING trail |
| 4.6 | Noise-adaptive covariance (Myers-Tapley, N=10) | MISSING | Part of 4.1 | NEW: KALMAN-TREND | all |
| 4.7 | Re-initialise Kalman at earnings or IPO gap to gap-day AVWAP | MISSING | Part of 4.1; doc 8.2 | NEW: KALMAN-TREND | gap events |
| 4.8 | Generalized Hurst H over lags 2-20, index and stock | PARTIAL | readings.py:21 hurst(win=120) stock-level only; index 20-lag H absent | NEW: HURST-REGIME-SENSOR | regime |
| 4.9 | Mean pairwise universe correlation (20-day) | MISSING | Not built | NEW: HURST-REGIME-SENSOR | regime |
| 4.10 | Persistent state gate: H>0.55, rho<0.40, VIX<18, Nifty above 200 SMA and 21 EMA | UNPROVEN-1D | ROUTER: router +0.003R skill; C05 ER switch 1-D; VIX absent | RB_ROUTER_REPL | EXPANDING |
| 4.11 | Transitional state: H 0.45-0.55, rho 0.40-0.65; breakouts only after ADR10/50 <= 0.60 and Deliv_Z >= 2 | UNPROVEN-1D | BATCH3 F07 -0.057R NO EDGE SEEN (1-D); squeeze rule not tested | RB_ROUTER_REPL | TRANSITIONAL |
| 4.12 | Choppy state: standard pivot breakouts hard-gated OFF (W7.11) | UNPROVEN-1D | BREAKOUT_CTRL -0.14R in chop (catalogue G6); PA_DIALS breakouts 202 versions negative | RB_DIALS_C | CHOPPY |
| 4.13 | Choppy active set: U&R, flush-reclaim, Oops, Chhirag deep-base cheat, post-flush reclaim | UNPROVEN-1D | U&R single-candle -0.06 to -0.17R (PRESENCE_PULLBACK); sweep family negative (PA_DIALS) | RB_DIALS_C | CHOPPY |
| 4.14 | Post-FLUSH 20-EMA reclaim (Pryzby row 4) and 4-step trigger | MISSING | regime.py FLUSH/STRIKE/RECOVERY/NORMAL day counts only (doc 6) | NEW: REGIME-2STATE | FLUSH to recovery |
| 4.15 | Cold/Neutral/Hot x Type I/II/III sizing matrix (0.5x to 2.0x) | CONFLICTS-WITH-OWNER-DECISION | Mechanism MISSING (grep cold/hot 0); up-sizing conflicts with ULTRA 2% (C7) | NEW: PERF-STATE | all sizing |
| 4.16 | Offensive harvesting: sell 50% at +5% or +1R-1.5R; BE; exit on 2 15-min closes below entry low | PARTIAL | archetypes T1 1/3 at +1R then BE; 50% and 15-min parts absent | RB_DIALS_B | CHOPPY |
| 4.17 | Expanding exits: hold original stop to +2.5-3R; trail 21 EMA; trim 10-20% above 5 EMA | MISSING | archetypes moves stop at +1R (doc 6); catalogue G1 conflict; test queued | RB_DIALS_B | EXPANDING |
| 4.18 | Defensive/Pilot mode 0.25-0.50x or cash; Type II/III only; 50% overnight cut | CONFLICTS-WITH-OWNER-DECISION | PILOT sleeve 4% heat at 0.25x (owner); pilot 1.1% in doc R67 (C3) | NEW: PERF-STATE | CHOPPY |
| 4.19 | Rolling 60-day Sortino/Sharpe as earned-leverage gate for risk stepping 0.5% to 1.5% | MISSING | sortino grep 0 | NEW: EARNED-LEVERAGE | all |
| 4.20 | Velocity ranking: expected net R / expected holding days | MISSING | Not built | NEW: VELOCITY-RANK | ranker inside lanes |
| 4.21 | Geometric growth G = R - sigma^2/2 as diagnostic | MISSING | Not built | EGE_W7 | report only |
| 4.22 | Fractional Kelly 0.25-0.50 f* on haircut p and b | CONFLICTS-WITH-PLAN-DECISION | Kelly off: risk_profile.py:18, kelly_cap null (line 94); EGE section F; catalogue G14 | EGE_W7 | sizing (off) |
| 4.23 | Adjusted risk capital RC_t = RC_0 + YTD P&L | MISSING | Not in risk_profile.py | NEW: RC-T | all sizing |
| 4.24 | Wright Type I/II/III sizing (Type III 5-8% of RC when YTD > 0) | CONFLICTS-WITH-OWNER-DECISION | Type III exceeds ULTRA 2% per-trade (C6) | NEW: FUSION-TIER | conviction sizing (locked until N>=100) |
| 4.25 | Fusion tiers: I technicals, II plus catalyst, III five-lens | MISSING | fusion grep 0 | NEW: FUSION-TIER | sizing |
| 4.26 | Friction deduction (STT, stamp, GST, brokerage) and slippage in expected R | BUILT | snipe_ledger.tier_costs; cost 22-24 bps (catalogue section 0) | EGE_W5A | all |
| 4.27 | 10-20% stop-distance buffer for gap risk in quantity formula | PARTIAL | gap_scenario_pct reported, not capped (risk_profile.py:68-78); buffer absent | EGE_W7 | small caps |
| 4.28 | Correlated theme risk cap at 10% of RC_t | PARTIAL | Cluster caps EGE_W7 DONE; cap level vs ULTRA 12% heat Unverified | EGE_W7 | theme clusters |

## 5. LLM and VLM pipeline, operator routine (doc section 5)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 5.1 | Frontier VLMs hallucinate patterns on raw charts (pareidolia) | UNPROVEN-1D | External literature; no repo VLM test | NEW: VLM-EOD-AUDIT | EOD |
| 5.2 | Neuro-symbolic dual pass: Python annotates, VLM audits | PARTIAL | advisor_gemini.py text JSON; chart_review.py via pi CLI; no chart-image pass | NEW: VLM-EOD-AUDIT | EOD 18:00-21:30 |
| 5.3 | EOD window: ingest bhavcopy, compute features, top 15-20 candidates | PARTIAL | refresh_all.py EOD pipeline (18:00 gate) | RB_OPS | EOD |
| 5.4 | Three-pane composite card: weekly 2y, daily 120 with Kalman band, footprint histograms | PARTIAL | build_clean_visual_previews.py exists; weekly and Kalman panes absent | RB_UI_LAB_EVIDENCE | EOD |
| 5.5 | VLM grades mother-child nesting, right-side VDU, clean trender vs choppy gapper | MISSING | Not built | NEW: VLM-EOD-AUDIT | EOD |
| 5.6 | LLM catalyst and pre-mortem from filings; N-factor; EPS >= 25% | PARTIAL | Announcements feed; EPS parser absent (C16 none; W2 parser) | EGE_W2 | EOD |
| 5.7 | Wright 3-gate arbitration: optimist, pessimist, accountant | MISSING | Not built | NEW: VLM-EOD-AUDIT | EOD |
| 5.8 | Hostile committee schema prompt | MISSING | Not built | NEW: VLM-EOD-AUDIT | EOD |
| 5.9 | Counterparty and mechanism gate: name counterparty or downgrade to Type I | PARTIAL | EGE_A decision record; counterparty field Unverified | EGE_A | EOD |
| 5.10 | Focus 1-3 plan: trigger, structural stop, Stop_ADR <= 1.5, 5R check, share count | PARTIAL | focus_rank.py; advisor prompt stopAdr <= 1.5 (doc 7.1); 5R check conflicts with 2.5R floor (6.7) | RB_UI_WORKFLOW | EOD |
| 5.11 | Pre-open 09:00-09:08 equilibrium and hidden tails | DEFER | No historical pre-open feed (IM Q5) | EGE_W9 | pre-open |
| 5.12 | 09:30 barfi 15-min ORB; gap hold vs fill; first-15-min RVOL >= 150% | PARTIAL | barfi_15m.py exists; forward pre-open not ingested | EGE_W9 | opening |
| 5.13 | Overnight GIFT Nifty drift and morning announcements | DEFER | GIFT Nifty feed absent | EGE_W2 | pre-open |
| 5.14 | Verify four journal fields before 09:15 | PARTIAL | EGE_A decision record | EGE_A | pre-open |
| 5.15 | 09:30 confirmation via notify.py; Dhan buy-stop and GTT orders | PARTIAL | notify.py, snipes.py; Dhan token dependency (owner login) | EGE_W9 | opening |
| 5.16 | Headless intraday watch: staircase, lunch anomaly, -2R daily lock, noon ban | PARTIAL | -2R lock exists in risk_limits.py (catalogue P03); staircase DEFER; noon ban absent | RB_OPS | intraday |
| 5.17 | Anomaly triage: dispatch only pre-planned watchlist triggers | PARTIAL | notify.py policy (config/notify.json) | RB_OPS | intraday |
| 5.18 | Halve size after 3 consecutive losses | MISSING | Conflicts W4.36 vs W5.24 vs PZ P51 (catalogue G13) | NEW: LOSS-STREAK-THROTTLE | all |
| 5.19 | Block unscheduled midday impulse orders | MISSING | Intraday not built | EGE_W9 | midday |
| 5.20 | Close phase: Period M VWAP lift; close vs 10/21 EMA; cancel unfilled at 15:30 | PARTIAL | Stale-order sweep absent (grep 15:30/15:35 nil in web/tools) | RB_OPS | close |
| 5.21 | Post-close fills vs model prices: slippage and process score 1-10 | MISSING | Not built | EGE_A | post-close |
| 5.22 | Update Adjusted_RC and Hot/Neutral/Cold state at close | MISSING | No perf-state | NEW: PERF-STATE | post-close |
| 5.23 | Dhan token heartbeat 08:55 IST and stale-GTT sweep 15:35 IST | MISSING | heartbeat grep 0 | RB_OPS | ops |

## 6. Roadmap, sprints, current-code mappings (doc sections 6 and 8.5)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 6.1 | regime.py: add H, rho, VIX gate, SMA200 master gate, 21-EMA switch, post-FLUSH reclaim | PARTIAL | regime.py FLUSH/STRIKE/RECOVERY/NORMAL (doc 6); SMA200 and 21-EMA gates only as C01/C02 axes | NEW: REGIME-2STATE | regime |
| 6.2 | Breadth as context only ("never a gate") | UNPROVEN-1D | ROUTER: no tercile axis effect (+0.066R, CI [-0.513,+0.350]); importance artifact | RB_ROUTER_REPL | all |
| 6.3 | Refactor 18 flat setups into 4 teacher classes (R35: 1-3 setups) | PARTIAL | RB_DIALS_A/B DONE (10 setups); 18-setup refactor not done | RB_DIALS_B | all |
| 6.4 | Breakeven polymorphic: +1R in CHOPPY, +2.5-3R in EXPANDING | MISSING | archetypes.py ~328 moves stop at +1R; test queued (catalogue X04, G1) | RB_DIALS_B | CHOPPY vs EXPANDING |
| 6.5 | Per-stock MA respect selector (R11) | MISSING | Not built | RB_DIALS_B | all |
| 6.6 | 5.0R vs 2.5R reward floor, pivot distance <= 1.5% | MISSING | previews focus text "at least 2.5x reward" (build_clean_visual_previews.py ~930); test queued (G12) | RB_DIALS_B | EXPANDING |
| 6.7 | v01_sizing.py: dynamic rupee risk from RC_t, Cold/Neutral/Hot, fusion | MISSING | v01_sizing.py absent from web/tools listing (Unverified name); sizing in risk_profile.py | EGE_W7 | all |
| 6.8 | risk_limits.py: 5% total open-heat cap | CONFLICTS-WITH-OWNER-DECISION | ULTRA heat 12% (risk_profile.py:76); legacy AGGRESSIVE 5% (C1) | EGE_W7 | all |
| 6.9 | 20% maximum position size in Stage-2 trends (R64) | MISSING | Not built | EGE_W7 | Stage-2 |
| 6.10 | Pre-earnings trim 25-50% when board meeting within 2 sessions (R78, W8.28) | PARTIAL | Board-meeting detection copilot.py:338,421; trim absent | NEW: PRE-EARN-TRIM | pre-results |
| 6.11 | N>=380 backtest sample gate; N>=100 live trades before conviction sizing | PARTIAL | registry.py:93-97 byCell gate; N thresholds not implemented (grep 380 nil) | V07 | promotion |
| 6.12 | Friday post-15:30 rule-confusion audit: shadow returns of blocked signals | MISSING | Shadow only as selectionV1 (build_setups.py:826-828) | NEW: BLOCKED-SIGNAL-AUDIT | weekly |
| 6.13 | Overnight hold: halve size for positions held past 15:30 (W5.21) | MISSING | X14 overnight x0.5 in harness only | NEW: OVERNIGHT-HALF | overnight holds |

## 7. Doc section 7 (rule inventory): new nuances and codebase mappings only

Count reconciliation is in the summary section. The catalogue section H already dispositions every row cited in 7.1-7.4 (TH 122, PZ 66 plus 4 addenda, DA 47, WR 420). Those rows are not re-listed here.

### 7.1-7.4 codebase mappings (doc-stated)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 7.M1 | vendor/usic_setups.py hvc_reclaim vol_mult = 2.5 | PARTIAL | Doc mapping; file not opened (Unverified) | EGE_W3 | ignition |
| 7.M2 | build_leaders vcp pivot (line 74), rsBefore (line 143); R89 3-month RS leaderboard NEW | PARTIAL | rsBefore present (grep); R89 leaderboard absent | RB_LANES | all |
| 7.M3 | Legacy setups: pullback_vdu, SQUEEZE, FLAT_BASE_CHEAT, BASE_ON_BASE, MA_PULLBACK, MA_RECLAIM, UNDERCUT_RALLY, D2_CONTINUATION, AVWAP_PP, EP_EVENT, FCAP, DCR veto 0.35 / EOD 0.70, UR_PULLBACK, CHOPPY_T2 | PARTIAL | Legacy set; each family measured in BATCH1/PA_DIALS 1-D | RB_DIALS_A | per family |
| 7.M4 | advisor_gemini stopAdr <= 1.5; test_ege_w0 RECOVERY brake 0.5 | PARTIAL | advisor_gemini.py prompt; RB profiles | RB_UI_WORKFLOW | EOD |
| 7.M5 | EP_EVENT alert: buy only above 15-min opening-range high (line 709) | UNPROVEN-1D | Doc mapping; intraday range not in EOD data | EGE_W9 | opening |
| 7.M6 | in_play.py Rs 1 Cr 20-day turnover floor vs doc tiers (small Rs 5 Cr, mid Rs 15 Cr, large Rs 30 Cr) | UNPROVEN-1D | Conflict between floors; tiers tested only as axis (catalogue C13) | RB_LANES | all |
| 7.M7 | theme_tells.py: 3+ names breaking out in the same group within 10 sessions | PARTIAL | theme_tells.py and test_theme_tells.py exist | RB_LANES | THEME |
| 7.M8 | focus_rank.py confluence grading; ipo_windows beside IPO_BREAKOUT | PARTIAL | focus_rank.py exists; ipo_windows not in web/tools listing | NEW: IPO-5CLASS | all |
| 7.M9 | jlaw_edges / snipes: value-area overlap and limit pinning | UNPROVEN-1D | Estimated volume profile only (EGE section K) | EGE_W3 | VA edges |

### New nuances in 7.1-7.4

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 7.N1 | R02 trader stage classifier from own equity curve | MISSING | Not built | NEW: TRADER-STAGE | operator state |
| 7.N2 | R09 3-bar swing pivot confirmed only after t+3 | PARTIAL | build_setups.swing_highs (edge plan section A); 3-bar confirm rule Unverified | EGE_W3 | structure |
| 7.N3 | R12 weekly or monthly pivot within 1 ADR of daily pivot | PARTIAL | tf_read.py exists; confluence test absent | NEW: TF-CONTINUITY-SCORE | BASE |
| 7.N4 | R16 choppy character: gap-down count over 120 sessions | MISSING | Not built (catalogue C22 has no evidence) | RB_LANES | all |
| 7.N5 | R21a Deepvue MA set (10/21/50/200, RMV) | PARTIAL | MA structure covered by C19; RMV absent; catalogue REJECT (chart layout) is carried as an axis | RB_LANES | all |
| 7.N6 | R32 first 1-2 gappers only | MISSING | Not built | NEW: GAP-COUNT-FILTER | EXPANDING |
| 7.N7 | R34/R48 approach entry at pivot minus X% with dual alerts | PARTIAL | snipes buy-stop exists; approach variant not tested | RB_DIALS_B | BASE |
| 7.N8 | R44/R45 intraday base on gap day 1; HVC pivot day 2 | MISSING | Not built | EGE_W5 | gap day |
| 7.N9 | R50 rule-of-three stop cap | MISSING | Circular; must be out-of-sample only (doc 7.5) | NEW: RULE-OF-THREE-OOS | stop design |
| 7.N10 | R51 dual close and intraday stop | MISSING | X13 queued | RB_DIALS_B | all |
| 7.N11 | R53 post-stop re-arm when setup stays valid | MISSING | Not built | NEW: POST-STOP-REARM | after stop-out |
| 7.N12 | R57 stage-3 trail switch to 2-day low or 21 EMA | MISSING | X07 queued | RB_DIALS_B | EXPANDING |
| 7.N13 | R60/R63/R65-R68 tranche sizes (5/10/15% by market state; stage caps 10/20%; 20-10-20 tranches) | PARTIAL | ULTRA caps 8 positions; tranches not built | EGE_W7 | sizing |
| 7.N14 | R71/R77 dynamic winner-average selling | MISSING | X01 partial exits 1-D | RB_DIALS_B | EXPANDING |
| 7.N15 | R75 six-point key reversal cluster | MISSING | X09 queued | RB_DIALS_B | EXPANDING top |
| 7.N16 | R76 leaders run; performance enhancers sold faster | UNPROVEN-1D | BATCH1 F17 laggard-minus-leader +0.04R CI [-0.24,+0.30] (1-D) | RB_BATCH1_STUDY | THEME |
| 7.N17 | R85/R86 decoupling watchlists and bellwether count | MISSING | Not built | RB_ROUTER_REPL | CORRECTION |
| 7.N18 | R87-R95 TIGERS, screen-passer z, up-on-volume, gap-up 5%/25% RVOL, power DCR | PARTIAL | EP gap-up screen (EP) exists; power DCR and TIGERS absent | EGE_W5 | EXPANDING |
| 7.N19 | R99-R107 review: top 5 winners, bottom 10 losers, scratch band, equity contribution | PARTIAL | Journal EGE_A; equity-contribution metric absent | EGE_A | review |
| 7.N20 | R113 earnings gap-down study | MISSING | Not built | EGE_W5 | post-results |
| 7.N21 | R120 climax-top: up >=400% in 24 weeks, wide top bar on huge volume, sell same day | MISSING | X09 queued | RB_DIALS_B | climax |
| 7.N22 | Pryzby row 3: index 20-EMA overtake signal; cash while below | MISSING | Regime axis C02 only | NEW: REGIME-2STATE | FLUSH |
| 7.N23 | Pryzby row 18: downside earnings flag, short setup | CONFLICTS-WITH-OWNER-DECISION | Short side vs long-only (C2) | EGE_W5 | n/a (short) |
| 7.N24 | Pryzby rows 20 and 23: cup-and-handle detector and pennant | PARTIAL | cup_handle_at and pennant_at built (EGE_W3); v2 fire rate 0.1081% (DETECT); outcome untested | EGE_W3 | BASE |
| 7.N25 | Pryzby rows 22, 24: falling wedge; inverse head and shoulders | MISSING | Not built | NEW: CLASSIC-PATTERN-EXT | BASE / reversal |
| 7.N26 | Pryzby row 25: failed breakdown, close back above neckline in 3 sessions | UNPROVEN-1D | F02 sweep family negative (PA_DIALS) | RB_DIALS_C | CHOPPY |
| 7.N27 | Pryzby row 26: S/R flip within 1 ATR | UNPROVEN-1D | F03 flip_zone: named_mets_flip_confluence n=920 -0.314R 1-D (PA_DIALS) | RB_DIALS_C | BASE |
| 7.N28 | Pryzby row 27: 3-day run of N ADR as MA-pullback precondition | MISSING | Not built | NEW: MA-PULLBACK-PRECOND | EXPANDING |
| 7.N29 | Pryzby row 28: 5-EMA bounce veto | MISSING | Not built | RB_DIALS_B | pullback |
| 7.N30 | Pryzby row 29: inside-day entry at 10/20 EMA | MISSING | Not built | RB_DIALS_B | pullback |
| 7.N31 | Pryzby rows 30, 31: 5-min EMA reclaim; one tick above morning high | DEFER | Intraday | EGE_W9 | intraday |
| 7.N32 | Pryzby rows 33, 50: two-leg front-run and breakout scaling | MISSING | Not built; internal conflict with W6.16 (doc 7.5) | RB_DIALS_B | BASE |
| 7.N33 | Pryzby row 34: first pullback to 10 EMA after new high | MISSING | Not built | RB_DIALS_B | EXPANDING |
| 7.N34 | Pryzby row 41: 2% hard stop 0.98 x EMA10 when unmonitored | MISSING | X03 2% buffer queued | RB_DIALS_B | EXPANDING trail |
| 7.N35 | Pryzby row 47: 15-min opening shakeout rule | DEFER | Intraday bars | EGE_W9 | opening |
| 7.N36 | Pryzby row 48: weekly trail on 10-week MA or 5-week EMA | MISSING | X03 queued | RB_DIALS_B | EXPANDING |
| 7.N37 | Pryzby row 59: time-frame continuity score 0-3 | PARTIAL | tf_read.py exists; score absent | NEW: TF-CONTINUITY-SCORE | BASE |
| 7.N38 | First-hour volume 25-50% of prior day | DEFER | Intraday | EGE_W9 | opening |
| 7.N39 | Pryzby HOOD arithmetic note (book error) | UNPROVEN-1D | Documentation note; no rule | RB_FINAL_AUDIT | none |
| 7.N40 | Dalton row 7: poor high/low revisit within 1-5 sessions | MISSING | EOD testable; not built | NEW: POOR-EXTREME-REVISIT | EOD extremes |
| 7.N41 | Dalton row 13: neutral-extreme day 92% continuation | DEFER | Needs IB; figure from one US bond sample (doc 8.1) | EGE_W9 | intraday |
| 7.N42 | Dalton row 14: double-distribution invalidation | DEFER | TPO | EGE_W9 | intraday |
| 7.N43 | Dalton rows 17-21: five opening types and hold rates | DEFER | Opening bars (I05) | EGE_W9 | opening |
| 7.N44 | Dalton rows 22-24: true-gap definition (outside prior high or low) and gap-fill decay | PARTIAL | gap_go_eod detector (fire 0.0872%); definition Unverified | EGE_W3 | gap day |
| 7.N45 | Dalton row 26: 2I-1R continuation 71% | DEFER | TPO | EGE_W9 | intraday |
| 7.N46 | Dalton row 27: value-area coin-flip warning | DEFER | TPO | EGE_W9 | intraday |
| 7.N47 | Dalton row 28: late-session spike rules | DEFER | Intraday | EGE_W9 | close |
| 7.N48 | Dalton row 30: auction failure fade | DEFER | Intraday (I08) | EGE_W9 | opening |
| 7.N49 | Dalton row 32: double-print timeframe transition | DEFER | TPO | EGE_W9 | intraday |
| 7.N50 | Dalton row 36: P-shape short covering vs real buying | UNPROVEN-1D | F21 measure-only, long-only use; locked NO EDGE SEEN | NEW: SHORT-COVER-MEASURE | measure only |
| 7.N51 | Dalton row 37: long-term anchored profile, first non-overlapping VA | MISSING | EOD estimated profile (EGE section K) | NEW: ANCHORED-VA | BASE to trend |
| 7.N52 | Dalton row 40: green-pin journal | MISSING | Not built | EGE_A | journal |
| 7.N53 | Dalton row 43: 8-case news table; no position into scheduled announcement | PARTIAL | event_guard.py exists; 8-case table absent | EGE_W5 | catalyst |
| 7.N54 | Dalton rows 45-46: halfback midpoint anchor; visual destination targets | MISSING | Not built | RB_DIALS_B | target |
| 7.N55 | Wright W1.05: exclusion list before buy screener | PARTIAL | surveillance_gate.py; V02 DONE | V02 | pre-screen |
| 7.N56 | Wright W2.23/W3.18: instant-fill adverse-selection abort | MISSING | Not built | EGE_W5A | fill |
| 7.N57 | Wright W2.28: yearly VWAP + 3 sigma veto | MISSING | Extension family C12 has no own evidence | RB_DIALS_B | extension |
| 7.N58 | Wright W3.08: Bayesian sluggish follow-through cut | UNPROVEN-1D | X05 time stop 3-day best of three in coil test only (IC) | RB_DIALS_B | post-fill |
| 7.N59 | Wright W4.05: low-attention small-cap event edge split by turnover and trade count | UNPROVEN-1D | Tier splits in PRESENCE_PULLBACK; 1-D | RB_LANES | catalyst |
| 7.N60 | Wright W4.10-W4.16: index inclusion, month-end, dealer gamma flow | DEFER | Index-event feed (EGE_W2); F15 DEFERRED | EGE_W2 | calendar |
| 7.N61 | Wright W4.23: 10-min block-deal dislocation entry | DEFER | Intraday (I11) | EGE_W9 | intraday |
| 7.N62 | Wright W4.25: noon watchlist cutoff | DEFER | Intraday | EGE_W9 | midday |
| 7.N63 | Wright W4.31/W4.33/W4.34: post-win halving; day high-water floor | DEFER | Intraday P&L | EGE_W9 | intraday |
| 7.N64 | Wright W4.38/W7.77: 11:00 time-of-day cut | DEFER | Intraday | EGE_W9 | intraday |
| 7.N65 | Wright W4.43: 30-60 s execution window | DEFER | Intraday | EGE_W9 | intraday |
| 7.N66 | Wright W4.46: round-number P&L trap | MISSING | Not built | NEW: ROUND-PNL-GUARD | sizing |
| 7.N67 | Wright W5.14-W5.16 vs W7.42: two conflicting Type sizing formulas | CONFLICTS-WITH-OWNER-DECISION | Settled by ULTRA ceiling (C6) | NEW: FUSION-TIER | sizing |
| 7.N68 | Wright W5.32: free-float cap | MISSING | Capacity rows (P12) not built | EGE_W7 | sizing |
| 7.N69 | Wright W6.12/W6.13: event confirmation; bad-news absorption | MISSING | EOD-computable; not built | EGE_W3 | catalyst |
| 7.N70 | Wright W6.22: coin-flip math correction (book error) | UNPROVEN-1D | Documentation note | RB_FINAL_AUDIT | none |
| 7.N71 | Wright W7.37: single-loop vs double-loop review | MISSING | Process rule | EGE_A | review |
| 7.N72 | Wright W7.60/W7.63/W7.80/W8.03: risk-creep cut 25%, friction cap 20%, recovery rule, 20% stake halt | MISSING | Not built | NEW: THROTTLE-STACK | monthly and drawdown |

### Section 7.5 (22 items, numbered as in the doc)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 7.5-01 | Chhirag NSE small-cap bear benchmarks: -78%/60w, -46%/146w, -31%/43w | UNPROVEN-1D | External figures; no small-cap regime monitor | NEW: SMALLCAP-BEAR-MONITOR | macro |
| 7.5-02 | Bear-grip volume ratio ~0.45; green-open bull trap | MISSING | Not built; data in bhav | NEW: SMALLCAP-BEAR-MONITOR | CHOPPY and bear |
| 7.5-03 | Market-hours earnings timestamp trap (Pryzby 15-16) | PARTIAL | copilot.py:86 announcement_ts priority; next-day gap rule | EGE_W5 | results day |
| 7.5-04 | Forward guidance as optional bonus weight | UNPROVEN-1D | C16 no evidence; earnings parser W2 | EGE_W2 | catalyst |
| 7.5-05 | FII cash streak-length decay | DEFER | FII feed absent (3.15) | EGE_W2 | macro |
| 7.5-06 | Cap-tier turnover gates; exit-liquidity share cap; RSI 55-70 corridor; quiet-base breakout (20-session box, 10-12%, +3% bar, volume >= 3.5x SMA20) | PARTIAL | in_play Rs 1 Cr floor; capacity rows absent; quiet-base and RSI corridor MISSING | EGE_W7 | BASE |
| 7.5-07 | Corporate-action back-adjustment for one-timeframing and gaps | MISSING | Bhavcopy unadjusted | NEW: CORP-ACTION-ADJ | all bars |
| 7.5-08 | Autocorrelation shrinks effective sample size N_eff | MISSING | Not built | NEW: N-EFF-GATE | proof gate |
| 7.5-09 | ADF unit-root companion to Hurst | MISSING | adf grep: no router use | NEW: HURST-REGIME-SENSOR | regime |
| 7.5-10 | Two-close EMA21 exit: R55 vs R81 conflict | UNPROVEN-1D | Both variants untested head to head (catalogue C02, X03) | RB_DIALS_B | EXPANDING trail |
| 7.5-11 | Rule-of-three circularity: compute only out-of-sample | MISSING | Not built | NEW: RULE-OF-THREE-OOS | stop design |
| 7.5-12 | W5.24 (cut to 50%) vs W4.36 (60-min pause) after 3 losses | UNPROVEN-1D | Catalogue G13; no test | NEW: LOSS-STREAK-THROTTLE | all |
| 7.5-13 | Pyramiding conflict: W6.16 vs W7.72 and PZ row 50 | MISSING | Not built | RB_DIALS_B | BASE to breakout |
| 7.5-14 | Hard block on adding below initial entry (PZ 49, W7.15) | MISSING | Unverified in code | NEW: NO-AVG-DOWN-GUARD | all adds |
| 7.5-15 | Never fade liquidation cascades (W7.14: veto RSI2 bid under pledge forced selling) | MISSING | Pledge feed EGE_W2 | NEW: CASCADE-VETO | pledge events |
| 7.5-16 | Net-vs-gross ranking; aggressive limit bias when alpha imminent | PARTIAL | Trade-through fills EGE_W5A DONE; ranking by net not built | EGE_W5A | fill |
| 7.5-17 | Opportunity cost and 25% hurdle; retire below 15% | MISSING | Not built | NEW: HURDLE-AUDIT | portfolio |
| 7.5-18 | Leverage as a path bet (MIS auto-liquidation) | PARTIAL | Cash delivery only; MIS not modelled (Dhan MIS 15:10 per IM Z) | RB_OPS | all |
| 7.5-19 | Aggregate exposure across accounts | MISSING | Single account; need Unverified | NEW: MULTI-ACCT-AGG | portfolio |
| 7.5-20 | Second-order consequence chain before macro trade | UNPROVEN-1D | Catalogue REJECT (macro reflexivity, untestable): carried as a checklist item | NEW: SECOND-ORDER-CHECK | catalyst |
| 7.5-21 | VIX backwardation and 4-factor macro stress test | DEFER | VIX futures and macro factors not ingested | NEW: VIX-FEED | stress |
| 7.5-22 | Governance: log every test in MODEL_WORK_LOG.jsonl | BUILT | Log in use (design/MODEL_WORK_LOG.jsonl) | RB_FINAL_AUDIT | all |

## 8. Self-audit, statistical traps, microstructure, data, execution (doc section 8)

| ID | Item | Disposition | Evidence | Node | State it fires in |
|---|---|---|---|---|---|
| 8.1 | Override 1: defer intraday Market Profile and lunch scanners to Phase 2+ | PARTIAL | Catalogue E queue; EGE_W9 TODO (token) | EGE_W9 | intraday |
| 8.2 | Override 2: flat 0.5-1% risk until N>=100 live trades; collapse to two modes | CONFLICTS-WITH-OWNER-DECISION | ULTRA 2% (C1); EXPANDING vs CHOPPY mode split not built | RB_LANES | all |
| 8.3 | Override 3: LLM/VLM only in 18:00-21:30 IST; Dalton 94% must be out-of-sample on NSE | CONFLICTS-WITH-OWNER-DECISION | EOD timing fits; provider routing conflicts (C4) | RB_OPS | EOD |
| 8.4 | Kalman gap and whipsaw trap; re-initialise at gap | MISSING | Part of 4.1 and 4.7 | NEW: KALMAN-TREND | gap events |
| 8.5 | Hurst linear-drift paradox; pair with ADF; Hurst as secondary sensor | MISSING | Part of 7.5-09 | NEW: HURST-REGIME-SENSOR | regime |
| 8.6 | T2T, ASM, circuit-band traps; cap 5%-band names; EQ-series check | PARTIAL | V02 DONE (ASM >= 2 hard); 5% band cap absent | V02 | all |
| 8.7 | Residual alpha OLS vs Nifty and momentum; alpha <= 0 means VCP adds nothing | MISSING | Residual momentum KEEP as ranker (EGE section D) not built | NEW: RESIDUAL-ALPHA-TEST | all |
| 8.8 | NSE 75-min and 62.5-min bar grids | DEFER | Intraday | EGE_W9 | intraday |
| 8.9 | Wait for Day 2 15-min close above Day-1 high; abort on 2 closes below entry candle low | PARTIAL | E1 entries exist; 15-min abort DEFER | EGE_W5A | Day 2 |
| 8.10 | Round-number stop shading (Rs 0.15-0.50 below Rs 250/500 levels) | MISSING | round grep 0; catalogue X13 queued | NEW: ROUND-SHADE | stops |
| 8.11 | Friday inside-week setup on volume below 0.7x 5-day average | MISSING | Not built | NEW: FRI-INSIDE-WEEK | weekend prep |
| 8.12 | Survivorship bias (delisted names) and trial-count logging for FDR | PARTIAL | V07 and prereg log trials; delisted symbols not ingested (catalogue section F) | V07 | proof |
| 8.13 | Dhan token heartbeat 08:55 and 15:35 stale-GTT sweep | MISSING | See 5.23 | RB_OPS | ops |
| 8.14 | Six archived teacher manuals (others-md.zip) not extracted | DEFER | Doc 8.4; Manas, Umang, Sakata, Chhirag rules reconstructed | NEW: MANUAL-EXTRACT | all teachers |
| 8.15 | Dalton PDF pages 121-171 and 191-216 have no text layer | DEFER | Doc 8.4; multi-day bracket rules missing | NEW: MANUAL-EXTRACT | swing |
| 8.16 | Codebase states referenced from grep and docstrings, not live execution | PARTIAL | This ledger marks Unverified where not opened | RB_FINAL_AUDIT | all |
| 8.17 | Sprint 1: isolate breakeven timing, two-close rule, extension trims, MA respect | MISSING | Test not run; catalogue X04, G1 | RB_DIALS_B | exits |
| 8.18 | Sprint 2: 2.5R vs 5R floor isolation | MISSING | Test not run (see 6.6) | RB_DIALS_B | entries |
| 8.19 | Sprint 3: two-state regime gate (EXPANDING vs CHOPPY/DEFENSIVE) | MISSING | See 6.1 | NEW: REGIME-2STATE | regime |
| 8.20 | Sprint 4: EOD presence and IPO depth taxonomy | PARTIAL | RB_PRESENCE_V2 DONE; IPO taxonomy MISSING | RB_PRESENCE_V2 | presence and IPO |
| 8.21 | Sprint 5: survival guardrails (0.5% baseline, 5% heat, 10% theme, 15% gap buffer, 15:30 sweep, EQ validator, EOD-only LLM) | CONFLICTS-WITH-OWNER-DECISION | Baseline and 5% heat conflict with ULTRA (C1); sub-items mapped above | EGE_W7 | all |
| 8.22 | Wright W4.67: fix costliest flaw first; one concrete change per week | PARTIAL | Sequencing in rebuild plan section 9 | RB_FINAL_AUDIT | process |

---

## Count summary (script-counted from the tables above)

Total ledger rows: **256** (ids unique, every row has one disposition from the legend).

| Disposition | Rows | Share |
|---|---:|---:|
| MISSING | 100 | 39% |
| PARTIAL | 64 | 25% |
| UNPROVEN-1D | 40 | 16% |
| DEFER | 37 | 14% |
| CONFLICTS-WITH-OWNER-DECISION | 9 | 4% |
| BUILT | 5 | 2% |
| CONFLICTS-WITH-PLAN-DECISION | 1 | <1% |
| REJECT | 0 | (by owner ruling; catalogue rejections carried as UNPROVEN-1D) |
| TESTED-FAILED | 0 | (replaced by UNPROVEN-1D per owner ruling) |

By section: 1 = 6 rows; 2 = 37; 3 = 24; 4 = 28; 5 = 23; 6 = 13; 7 = 103 (7.M 9 mappings, 7.N 72 new nuances, 7.5 22 items); 8 = 22.

Doc section 7.1-7.4 reconciliation: cited 655 rules; dispositioned in catalogue section H 655 (plus 4 unnumbered PZ addenda = 659 rows); new in this ledger 81 rows (9 codebase mappings, 72 nuances).

Reconciliation for doc section 7.1-7.4: the doc cites 655 rules (TH 122, PZ 66 plus addenda, DA 47, WR 420). The catalogue section H dispositions all of them (TH 122, PZ 70 incl. 4 addenda, DA 47, WR 420 = 659 rows, script-checked). This ledger does not re-list them. It adds the codebase mappings and new nuances above (rows 7.M1-7.M9 and 7.N1-7.N72). Doc section 7.5 is 22 items, all listed.

## Conflicts with owner decisions and merge proposals

| ID | Conflict | Doc items | Proposed merge |
|---|---|---|---|
| C1 | ULTRA_HIGH is 2% per trade, 12% heat, 8 positions. Doc: 0.5-1% flat per trade and 5% heat cap (8.2, 8.21, 6.8, 2.1) | 6.8, 8.2, 8.21, 2.1 | Keep ULTRA 2%/12%/8 as the ceiling. Layer the survival rules inside it: 1% per trade until 100 live closed trades (ramp to 2%). Heat 12% total, of which the first 5% is core lanes (doc cap); 5-12% only in EXPANDING lanes. Doc's 0.5% stays the BALANCED value. |
| C2 | Long-only. Doc has short setups and hedges: Pryzby row 18 short earnings flag; W5.33 index-short hedge; W6.01 short hedge leg (7.N23) | 7.N23, Wright hedge rows | Keep as signals with no short orders. Use them as no-new-long vetoes, exit-into-weakness triggers, and cash-raise (heat reduction) instead of hedges. Short-cover measure stays measure-only (7.N50). |
| C3 | PILOT experiment sleeve: 4% heat at 0.25x (owner). Doc: Defensive/Pilot 0.25-0.50x or cash (4.18); R67 pilot total open risk 1.1% | 4.18, R67 | Keep the 4% sleeve. Use the doc's 1.1% as the first-tranche cap inside the sleeve. Use 0.25-0.50x as the CHOPPY sizing mode for the sleeve only. |
| C4 | LLM routing. Doc puts VLM/LLM in the EOD window (5.2, 8.3). Repo: advisor_gemini.py uses a Gemini API key from web/.env (metered API, billing account Unverified). advisor_pi / advisor_analysis / chart_review use the `pi` CLI with xai/grok-4.7 (provider Unverified). Owner rule: never OpenRouter credits for agent work; CLIs only after owner login | 5.2, 5.6, 8.3 | EOD-only, owner-logged-in CLI only (GLM preferred, then Grok, then Gemini CLI). Confirm which billing account GEMINI_API_KEY and the pi model use. OpenRouter stays out. Until confirmed, VLM audit runs as advisor output only with no sizing effect. |
| C5 | Long-only plus hedges: index-short hedge (W5.33) and beta hedging (W6.01) | Wright rows | Same as C2. |
| C6 | Type III sizing 5-8% of RC_t; Wright Type I/II/III formulas (7.N67, 4.24) exceed ULTRA 2% per trade | 4.24, 7.N67 | Cap every Type tier at the ULTRA ceiling (2% per trade). Use the tiers only to choose among the ceiling sizes. Conviction sizing stays locked at 1R until 100 live trades (doc 6.11). |
| C7 | Cold/Neutral/Hot multipliers up to 2.0x (4.15) push effective risk to 4% against the 2% ULTRA ceiling | 4.15, 5.22 | Multipliers only down-size below 2%. Up-sizing needs an owner decision to raise the ceiling. |

Plan-level conflict (not owner): CONFLICTS-WITH-PLAN-DECISION for 4.22 (fractional Kelly 0.25-0.5 f*). Kelly stays off (risk_profile.py:18, kelly_cap null, EGE section F, catalogue G14). Proposed merge: compute a geometric-growth diagnostic (4.21) only, no sizing use.

## NEW node proposals, grouped

**Regime and state**
- NEW: REGIME-2STATE: two-state gate (EXPANDING vs CHOPPY/DEFENSIVE) on Nifty 500 vs 200 SMA and 21-EMA two-close rule; Post-FLUSH 20-EMA reclaim (4.14, 6.1, 7.N22, 8.19). Test first, per doc sprint 3.
- NEW: HURST-REGIME-SENSOR: index H (20 lags), mean pairwise correlation, ADF companion; secondary sensor only (4.8, 4.9, 7.5-09, 8.5).
- NEW: MBI-EM-GATE (2.9). NEW: CHOP-FORCED-FLOW (1.2). NEW: VIX-FEED: VIX ingest, gate, futures backwardation (3.18, 7.5-21). NEW: PERF-STATE: Cold/Neutral/Hot state and post-close update (4.15, 4.18, 5.22). NEW: FUSION-TIER: Type I/II/III classifier (4.24, 4.25, 7.N67). NEW: TRADER-STAGE (7.N1). NEW: SMALLCAP-BEAR-MONITOR (7.5-01, 7.5-02).

**Sizing and risk**
- NEW: RC-T (4.23). NEW: EARNED-LEVERAGE (4.19). NEW: VELOCITY-RANK (4.20). NEW: ADR-REGIME-SIZE (2.6). NEW: THROTTLE-STACK (7.N72). NEW: LOSS-STREAK-THROTTLE (5.18, 7.5-12). NEW: HURDLE-AUDIT (7.5-17). NEW: OVERNIGHT-HALF (6.13). NEW: PRE-EARN-TRIM (6.10). NEW: NO-AVG-DOWN-GUARD (7.5-14). NEW: CASCADE-VETO (7.5-15). NEW: ROUND-PNL-GUARD (7.N66). NEW: BLOCKED-SIGNAL-AUDIT (6.12). NEW: N-EFF-GATE (7.5-08; also the N>=380 and N>=100 gates in 6.11). NEW: MULTI-ACCT-AGG (7.5-19).

**Structures and entries**
- NEW: KALMAN-TREND (4.1-4.7, 8.4). Single module; sub-items tested together.
- NEW: EARLY-FRACTAL-ENTRY (2.12). NEW: SAN-PO-DELIVERY (2.16, 2.17). NEW: SAN-SEN-GAP (2.18). NEW: MOTHER-CHILD-SCORE (2.26, 2.27, 2.30). NEW: BASE-COUNT (3.20). NEW: SUPPORT-TOUCH-COUNT (3.22). NEW: IPO-5CLASS (2.29, 2.32-2.34, 2.36, 2.37, 7.M8). NEW: QUIET-BASE-BO (7.5-06). NEW: CLASSIC-PATTERN-EXT (7.N25). NEW: MA-PULLBACK-PRECOND (7.N28). NEW: POOR-EXTREME-REVISIT (7.N40). NEW: ANCHORED-VA (7.N51). NEW: TF-CONTINUITY-SCORE (7.N37). NEW: FRI-INSIDE-WEEK (8.11). NEW: ROUND-SHADE (8.10). NEW: THEME-ACCUM-DELTA (3.10). NEW: GAP-COUNT-FILTER (7.N6). NEW: POST-STOP-REARM (7.N11). NEW: RULE-OF-THREE-OOS (7.N9, 7.5-11). NEW: SHORT-COVER-MEASURE (7.N50). NEW: SECOND-ORDER-CHECK (7.5-20). NEW: CORP-ACTION-ADJ (7.5-07). NEW: RESIDUAL-ALPHA-TEST (8.7).

**Exits**
- Mostly RB_DIALS_B (2.25, 4.16, 4.17, 6.4, 6.5, 6.6, 7.N7, 7.N10, 7.N12, 7.N14, 7.N15, 7.N21, 7.N29, 7.N30, 7.N33, 7.N34, 7.N36, 7.N54, 7.5-10, 7.5-13, 8.17, 8.18). No new node needed.

**Ops, data, VLM**
- RB_OPS (existing TODO): add 08:55 heartbeat, 15:35 stale-GTT sweep, intraday -2R and noon-ban checks, EOD cadence (5.3, 5.16, 5.20, 5.23, 7.5-18, 8.13).
- NEW: VLM-EOD-AUDIT: chart-image dual pass, 3-gate arbitration, hostile prompt (2.24, 5.1, 5.2, 5.5, 5.7, 5.8). Owner-CLI route only (C4).
- NEW: MANUAL-EXTRACT: extract the six archived teacher manuals and Dalton pages 121-171, 191-216 (2.5, 2.15, 8.14, 8.15).
- NEW: DELISTED-UNIVERSE: include delisted and suspended names in backtests (8.12).
- EGE_W2 (IN_PROGRESS) carries FII/DII cash, index events, pledge, IPO subscription, earnings content, GIFT (3.14-3.17, 2.35, 5.6, 5.13, 7.N60, 7.5-04/05).
- EGE_W9 (TODO, token-gated) carries all intraday items (2.21, 2.22, 3.5-3.7, 5.11, 5.12, 5.15, 5.19, 7.N31, 7.N35, 7.N38, 7.N41-49, 7.N61-65, 8.8).

## Top 10 MISSING items by likely edge impact

Assumption: ranking by expected edge impact, not measured. Tell me if wrong.

1. 4.14 / 6.1 REGIME-2STATE with Post-FLUSH reclaim: decides which lanes run; the only regime gate on the doc's list with a clean two-state test.
2. 2.26-2.27 MOTHER-CHILD-SCORE and WIB early entry: targets the early-entry problem behind the Type II losses the lanes show.
3. 6.4 / 4.17 polymorphic breakeven and expansion exits (hold to +2.5-3R, trim 10-20% above 5-EMA): exit geometry is the largest open question (catalogue G1).
4. 6.6 2.5R vs 5R reward floor with 1.5% pivot distance: a single test that fixes the focus-plan threshold.
5. 4.1-4.7 KALMAN-TREND trails and velocity gate: replaces the static EMA trails; sub-items need one test.
6. 2.16-2.17 SAN-PO-DELIVERY (Rising Three with delivery contraction): a fully EOD-computable continuation family with delivery as the discriminator.
7. 2.29 / 2.32-2.33 IPO-5CLASS: replaces the static <=28% IPO depth rule; IPO lifecycle is the largest unexplored bucket (BATCH2 F10 was 1-D only).
8. 7.5-06 QUIET-BASE-BO (20-session box, volume >= 3.5x SMA20): a concrete breakout variant with its own volume signature.
9. 8.10 ROUND-SHADE stops (Rs 0.15-0.50 below round levels): cheap, direct stop-hunt protection, testable on existing stops.
10. 6.10 PRE-EARN-TRIM (25-50% trim when results within 2 sessions): event-risk control; board-meeting detection already exists (copilot.py:338).

## Risks

- Dispositions are judgments on doc text. Doc claims about code (v01_sizing.py, build_ipo.py 28%, regime.py breadth gate, footprint.py HV flags, usic_setups) were not opened; they are marked Unverified where used.
- Mapping of 655 cited book rules rests on the catalogue section H (script-checked there), not re-verified here.
- The owner ruling changes the study labels only. Study numbers are as reported; none were re-run.
- LLM provider billing (C4) is unconfirmed. Do not treat the advisor path as owner-approved until checked.
- BATCH1 F18 verdict rows were not extracted in this read; F18 is not cited in any row here.
