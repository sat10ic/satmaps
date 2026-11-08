# Gemini design items: implementation ledger (2026-11-01)

Attribution-ID: attr-satmaps-gemini-ledger-20261101-001
Scope: every proposed item in four design docs, checked by grep and direct reads of code and study reports. No code was run, no tests were executed, no git, no network. Paths are relative to `SatMaps/`.

## Method and status rules

Status is assigned by this precedence (first match wins):
1. **REJECTED**: a file in `design/` explicitly rejects the item as proposed (cited).
2. **TESTED**: a study report or study code measured the item's central quantity with a number (cited). Unwired production gates are noted in the evidence column.
3. **BUILT**: code computes the item and it is wired into the nightly run or a study (definition and consumer cited).
4. **PARTIAL**: some components exist. The evidence column names what is missing.
5. **MISSING**: grep found no code. Evidence lists the search terms and their zero hits.

Node mapping: the 13 requested node ids. `EGE_W7` (`BUILD_GRAPH_V2.md:97`) and `EGE_W1` exist in `BUILD_GRAPH_V2.md` but are not in the requested list. `EGE_W7` is used where it fits. Three nodes are proposed as NEW (section 4).

Grouping rule: a sub-bullet that is a distinct proposal gets its own row. Part 7 of the QUANT spec restates Parts 1–6 and is not counted again. The EGE §C list has 7 items named in the request plus the LTF 15m trigger from the same MTF block, so 8 rows.

Verification scope: the TESTED claims are read from the report files and study code. They were not re-run.

---

## 1. design/QUANT_EDGE_UPGRADE_SPEC.md (QS)

| item id | item | status | evidence (file:line) | node |
|---|---|---|---|---|
| QS-1.1 | rsFp / FRESH_EARNED state; reject SPENT/BORROWED | PARTIAL | state rules `web/tools/rs_quality.py:19-22`, `rs_fp()` :66, `classify()` :135-144; display only `web/tools/snipes.py:587-594`; no reject found | EGE_W5 |
| QS-1.2 | ddr20Excess / ddr20Dcr as chop gate and rank key | TESTED | IC `design/data/factor_ic_2026-10-26_v2.md:29` (DDR20 A 5d IC −0.0004, NW t −0.02); v1 `design/data/factor_ic_2026-10-26.md:26` (+0.0093, NW 0.50; B −0.0301). Gate unwired: `web/tools/features.py:129,563` only | EGE_W5 |
| QS-1.3 | supportConfluence ≥3 floor; pullbackVdu demotion | PARTIAL | confluence `web/tools/jlaw_edges.py:215`, boost `web/tools/archetypes.py:1238`; VDU gate note `web/tools/archetypes.py:818`; VDU IC `design/data/factor_ic_2026-10-26_v2.md:19` (+0.0151, NW 2.05); demotion not wired | EGE_W5 |
| QS-1.4 | medianBurstDays dynamic time-stop | PARTIAL | computed and emitted `web/tools/features.py:570,607`; no time-stop consumer (`web/tools/snipes.py:578` reads exitMode only) | EGE_W5 |
| QS-2.1 | Four bhavcopy fields dvz / svz / tz / LS | BUILT | class thresholds `web/tools/footprint.py:38-57`; `footprint_at` `web/tools/footprint.py:161`. LS wording not yet corrected: `web/src/lib/attention.ts:52` | — |
| QS-2.2 | SAS10 (four institutional footprint gates) | BUILT | `web/tools/footprint.py:333-334` sas10_gates; `web/tools/features.py:502` sas10_metric, :559, :581 emitted. Study uses a lite proxy without the VDU gate: `tools/testlab/study_payoff_model.py:148` | — |
| QS-2.3a | Dhan 15m morning-vs-afternoon split (RS_id) | MISSING | code says not built: `web/tools/rs_quality.py:24,200`; no other RS_id hit | EGE_W9 |
| QS-2.3b | F&O futures-basis arbitrage discount on dvz | BUILT | `web/tools/footprint.py:23-24,57` (ARB_DVZ_SCALE 0.5); `web/tools/footprint.py:161,164` arbDiscounted | — |
| QS-2.3c | Institutional float tightening (ΔInst QoQ, floatVelocity) | PARTIAL | floatVelocity `web/tools/features.py:317-331,574`; holdings feed `tools/feeds/shareholding.py:2`, `tools/feeds/feed_registry.py:46`; ΔInst QoQ not computed | EGE_W3 |
| QS-3.1 | Market ER15 as a regime switch | REJECTED | `design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:71` ("REJECT as switch (Phase 1)"); §J `:157`; `design/EGE_DOC_RECONCILIATION_2026-10-31.md:102`. ER15 remains an axis: `web/tools/regime.py:52-53,218` | EGE_W5 (axis only) |
| QS-3.2A | CHOP_RUBBER_BAND (Model A) full filter set and confluence-floor limit | PARTIAL | simplified WASHOUT_RSI2 tested `tools/testlab/study_candidates.py:908`; results `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md:23,69`. Model A filters and confluence limit absent | EGE_W5A |
| QS-3.2B | DELAYED_EP v2 (day-1 shock, days 2–5 hold above AVG_PRICE, inside/NR trigger) | PARTIAL | dEP archetype `web/tools/archetypes.py:659` (DEP_BURST); EP feed starved per `design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:12`; AVG_PRICE hold rule not found | EGE_W5 |
| QS-3.2C | DEFENSIVE_ROTATION lane (ETFs, defensive clusters) | MISSING | grep hits are symbol lists only: `tools/build_signals_16y.py:180,189,204`; ETF list `web/tools/test_w3_snipes.py:180`; no lane | EGE_W5 |
| QS-4.1 | Anti-operator gates (MDVT, trades, BE/BZ, circuits, wickNoise) and ret_adr rank | BUILT | `web/tools/top_movers_audit.py:47-48` (₹10 Cr floor 1000 lacs; 2,000 trades), `:336` check_anti_operator_gates, `:402-405` rejects; `:52` MIN_RET_ADR 1.75; `:348` ret ≥ 4% | — |
| QS-4.2 | Automatic catalyst join (7 categories incl. THEME_WAVE, UNANNOUNCED) | BUILT | `web/tools/top_movers_audit.py:471-480`; THEME/UNANNOUNCED constants `:53-56`; feeds `:509,525,542,560` | — |
| QS-4.3 | T-1 hindcast buckets | BUILT | buckets `web/tools/top_movers_audit.py:93`; DELAYED_EP routing `:654-671`; `:779-784`; tests `web/tools/test_top_movers_audit.py:234-322`; nightly step `web/tools/refresh_all.py:95` | — |
| QS-5.1a | themeLsBreadth (afternoon basket-lift breadth) | PARTIAL | description text only `web/tools/theme_tells.py:183`; registry 'Tests pending' `web/tools/registry.py:199`; study-only feature rank 12 in `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:102`; Phase-1 n 25 per reconciliation | EGE_W3 |
| QS-5.1b | leaderFiredPeersCoiled handshake | PARTIAL | constants `web/tools/theme_tells.py:131,134` have no references; text `:188-191`; leader IC is negative `design/data/factor_ic_2026-10-26_v2.md:45` (−0.0198, NW −3.50) | RB_BATCH1_STUDY |
| QS-5.1c | followThroughRate ≥0.45 breakout gate | TESTED | IC `design/data/factor_ic_2026-10-26_v2.md:12` (+0.0249, NW t 2.96); v1 `:17` (+0.0229, NW 2.87). Gate reads only `web/tools/snipes.py:569` | EGE_W5 |
| QS-5.2a | Burst exits, pullback/U&R (50% at +1.0–1.2R; stretch; RSI2 > 85; LS fade) | PARTIAL | X5 half_1r_trail `web/tools/snipe_ledger.py:214,408-409`; X4 connors exit `:213,309-323`; RSI2 > 85 and LS fade exits not found | EGE_W5 |
| QS-5.2b | Burst exits, EP/dEP (1/3 at +1.5R; prior-day-low trail) | PARTIAL | X5 with prior-day-low trail `web/tools/snipe_ledger.py:214`; 1/3 at +1.5R not found | EGE_W5 |
| QS-5.2c | Burst exits, IPO (50% at +1.2R; exit on >2 ADR above 10EMA or wick >45%) | PARTIAL | IPO lifecycle windows `web/tools/archetypes.py:156,1006-1036`; the burst exit rule was not located | EGE_W5 |
| QS-6.1 | Clenow Slope × R² (63d) | BUILT | `web/tools/features.py:335-361` clenow_trend, `:551`, `:576` emitted; hand tests `web/tools/test_features.py:455-474`; no IC yet | — |
| QS-6.2 | FIP63 / smoothUpShare / top-3 concentration | PARTIAL | `web/tools/features.py:363-397`, `:552`, `:577-578`; model input rank 10, descriptive only (`design/POLYMORPHIC_AI_STUDY_2026-10-31.md:100`; `tools/testlab/study_polymorphic_ai.py:116`); gate 0.58 / 0.45 not built | EGE_W5 |
| QS-6.3 | MAX20 lottery penalty and IVOL20 gate | PARTIAL | `web/tools/features.py:400-430` max20_ivol, `:553`, `:578`; no penalty gate found; not measured | EGE_W5 |
| QS-6.4 | Connors RSI2 washout gate; Bandy stretch | TESTED | rsi2 `web/tools/features.py:433-481,554,579`; tested variant WASHOUT_RSI2 (RSI2 < 10, 0.75 ADR limit) `tools/testlab/study_candidates.py:908`; results `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md:23,69`. Spec Bandy is 0.80 ADR (`web/tools/features.py:79`), so the tested limit differs | EGE_W5A |
| QS-6.5 | Triple-barrier labelling in factor_ic / study_jlaw | PARTIAL | X6 exit `web/tools/snipe_ledger.py:215,327-328`, measured as E2_X6 in `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:55-59`; no hit_upper_first / mfe_3d_adr outputs in factor_ic or study_jlaw | EGE_W5 |
| QS-6.6a | NSE 5× ladder: W 20EMA / D 50EMA / 75m / 15m | MISSING | `tools/testlab/pa_dials/rulebook.py:17` ("Not built"); `web/tools/tf_read.py:4,90` (4H/1H/15m NOT VISIBLE); `web/tools/barfi_15m.py:121` uses 1H, not 75m | EGE_W9 |
| QS-6.6b | EMA50 determination zone (slope ≥ 0.08 ADR; ≤1 cross in 20) | PARTIAL | `tools/testlab/study_polymorphic_ai.py:545-551` uses slope ≥ 0.05 and ≤ 2 crosses (spec: 0.08 and 1); candidate filter `:602`; no standalone number | EGE_W3 |
| QS-6.6c | EMA50 overhead ceiling take-profit; >3.5 ADR extension veto | MISSING | grep for X_EMA50 / overhead_ceiling / ema50_overhead: 0 hits; X1–X7 set `web/tools/snipe_ledger.py:213-216` has no EMA50 target | EGE_W5A |
| QS-6.6d | 3-step EMA50 break-and-retest (ema50_break_retest_at) | MISSING | 0 detector hits; `tools/testlab/test_pa_dials.py:840` asserts the name is deliberately absent | EGE_W3 |
| QS-6.6e | 15m EMA50 body-close LTF entry trigger | MISSING | `web/tools/barfi_15m.py:45` fetches 15m bars; `:114` label only; no trigger | EGE_W9 |
| QS-6.7a | T1b NAV_FIX_POST_RMS_SWEEP (LAST vs CLOSE vs AVG) | PARTIAL | LAST_PRICE ingested `web/tools/bhav_store.py:15,53`; last_sweep_adr `tools/testlab/study_polymorphic_ai.py:507-521`, model input rank 13 (`design/POLYMORPHIC_AI_STUDY_2026-10-31.md:103`); NAV-lift joint rule not tested | RB_PRESENCE_V2 |
| QS-6.7b | T5 SSF basis and cash-delivery squeeze (T5a / T5b) | MISSING | grep SHORT_COVER / SHORT_BUILD / T5: 0 hits in code; no OI-Δ or basis join | EGE_W2 |
| QS-6.7c | T3 KYLE_INVERSE (dvz ≥1.5, tz ≥1.2, range ≤0.45 ADR) | PARTIAL | proxy kyle_inverse = max(0,dvz)/max(0.25,range) `tools/testlab/study_polymorphic_ai.py:500-501`, auction-masked `:501`; spec thresholds absent; not tested alone | RB_PRESENCE_V2 |
| QS-6.8a | First-touch-only support; ≥3-touch depleted veto | PARTIAL | first-touch `tools/testlab/pa_dials/behaviour.py:94`; touch count 1 `tools/testlab/pa_dials/setups.py:208`; ≥3 DEPLETED veto: 0 hits; pa_dials not run | EGE_W3 |
| QS-6.8b | Win-rate vs payoff skew; X5 multi-tranche trail | TESTED | X5 `web/tools/snipe_ledger.py:214,408`; E2_X5 win 46.6%, mean −0.1335R (`design/POLYMORPHIC_AI_STUDY_2026-10-31.md:39-46`). Tails and profit factor not reported | EGE_W5 |
| QS-6.8c | Hard intrabar stop; close-confirmed entry | BUILT | "filled AT the stop" `web/tools/snipe_ledger.py:8`; `resolve_trade` `:189`; consumer `tools/testlab/study_candidates.py:8` | — |
| QS-6.8d | Execution floor: daily setup plus ≥15m trigger | PARTIAL | 15m fetch only `web/tools/barfi_15m.py:45`; no trigger; EGE_W9 TODO `design/BUILD_GRAPH_V2.md:99` | EGE_W9 |
| QS-6.8e | Bimodal session windows (09:30–10:30, 14:30–15:25) | MISSING | grep of 09:30 / 14:30 / 10:30 in web/tools and tools: only timestamps in feed code; no window filter | EGE_W9 |
| QS-6.9a | breakout_confirmed_at (skip Bar 0; confirm in 1–3 sessions) | PARTIAL | pa_dials `tools/testlab/pa_dials/setups.py:30,248-253`; rulebook `tools/testlab/pa_dials/rulebook.py:58-64`; not run: `design/BUILD_GRAPH_V2.md:14` IN_PROGRESS, `:18` TODO | RB_DIALS_B |
| QS-6.9b | Fixed 4.5% stop vs ADR-scaled stop (head-to-head) | PARTIAL | pct4.5 dial `tools/testlab/pa_dials/rulebook.py:67`; ADR-dial measured `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:32-33`; fixed-4.5% head-to-head not run | RB_DIALS_B |
| QS-6.9c | 3–4 day no-progress time stop; partial and EMA trail | PARTIAL | np3 dial `tools/testlab/pa_dials/rulebook.py:75`; partial dial `:77`; the nearest measured rule (time3_0.5R, n 1,614) is a different rule: `design/data/factor_ic_2026-10-26.md:92-94` | RB_DIALS_B |
| QS-6.9d | pocket_on breadth axis | PARTIAL | `tools/testlab/pa_dials/engine.py:282`; dial `tools/testlab/pa_dials/rulebook.py:89`; not run | RB_DIALS_B |
| QS-6.9e | recent_bo_failure_rate universe brake | PARTIAL | `tools/testlab/pa_dials/engine.py:312`; dial `tools/testlab/pa_dials/rulebook.py:91`; not run | RB_DIALS_B |

---

## 2. design/EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md (RD)

| item id | item | status | evidence (file:line) | node |
|---|---|---|---|---|
| RD-1a | Two separate success tests: discovery and trading | PARTIAL | recall/precision `web/tools/top_movers_audit.py:975-983,1110-1111`; fillable R `web/tools/snipe_ledger.py:189`; no combined two-test report | RB_PRESENCE_V2 |
| RD-1b | Judge whole payoff distribution (tails, profit factor) | MISSING | grep p05 / p95 / profit_factor / tail: 0 hits in code | EGE_W5 |
| RD-1c | Hybrid desk: tool-using investigator plus one allocator | PARTIAL | one allocator `web/tools/risk_profile.py:16` size(); investigator: 0 hits for investigator / DISCOVERY_REASONER / dossier / countercase | EGE_W7 |
| RD-2a | Presence: group correlated measures; keep pause memory; queue beyond tiers | PARTIAL | presence exists `web/tools/presence.py:17`; no correlated grouping found | RB_PRESENCE_V2 |
| RD-2b | EP / dEP / IPO separated by stage; repair history first | PARTIAL | `web/tools/archetypes.py:659`; results-feed gap `design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:12` | EGE_W5 |
| RD-2c | Theme breadth, leader-to-peer transmission, concentration, change | PARTIAL | breadth IC `design/data/factor_ic_2026-10-26.md:14` (+0.0242, NW 2.29); leader IC negative `design/data/factor_ic_2026-10-26_v2.md:45`; concentration absent | RB_BATCH1_STUDY |
| RD-2d | Cards show research status separate from entry status | MISSING | grep maturity / EXPERIMENTAL / SUPPORTED in web/src: 0 hits | RB_UI_FOUNDATION |
| RD-2e | Advisor drops READY/WATCH-only coverage | MISSING | `web/tools/advisor_analysis.py:41` `_stock_eligible` still gates inclusion at `:151` | RB_ROUTER_REPL |
| RD-2f | Testlab: version-aware outcomes, intraday fills, budgets | PARTIAL | key `(session, symbol, lane)` `web/tools/snipe_ledger.py:120`; sleeve `web/tools/risk_profile.py:14,108-117`; no intraday fill model | RB_LANES |
| RD-3a | FII/DII market-level flows, labelled as market-level | MISSING | no fiidii module in `tools/feeds/` | EGE_W2 |
| RD-3b | FPI sector flows (NSDL, fortnightly) | MISSING | no fpi_nsdl module in `tools/feeds/` | EGE_W2 |
| RD-3c | Named bulk/block deals as disclosed buyers | BUILT | `tools/feeds/deals.py`; `web/tools/in_play.py:450` deal_catalysts; `tools/feeds/feed_registry.py:33` | — |
| RD-3d | MF holdings from AMC/AMFI disclosures | MISSING | no amfi / AMC module in `tools/feeds/` | EGE_W2 |
| RD-3e | Ownership engine: ISIN map, aliases, scheme/AMC dedupe, adjusted quantities | MISSING | ISIN / alias strings only in `tools/feeds/announcements.py`, `feedlib.py`, `feed_registry.py`; no scheme dedupe found | EGE_W2 |
| RD-3f | Shareholding patterns with as-of and submission dates | BUILT | `tools/feeds/shareholding.py:2,23`; `tools/feeds/feed_registry.py:46` | — |
| RD-3g | PIT / SAST / pledge kept separate from discretionary buying | PARTIAL | `tools/feeds/insider.py`, `tools/feeds/sast.py:2` (UNTESTED), `tools/feeds/pledge.py:18`; `web/tools/in_play.py:11-12` labels PROMOTER_BUY an open-market purchase; ESOP / gift exclusion not found | EGE_W2 |
| RD-3h | HNI participation: no tape; named disclosures only | MISSING | no HNI source; nothing built (boundary respected) | EGE_W2 |
| RD-3i | Participant OI as category aggregate only | PARTIAL | stock F&O OI `tools/feeds/fo_oi.py`, `web/tools/in_play.py:378`; participant-category OI absent | EGE_W2 |
| RD-3j | SEBI masked trade-wise FPI data (research only) | MISSING | no module in `tools/feeds/` | EGE_W2 |
| RD-3k | Disclosed vs inferred label on every flow element | MISSING | grep disclosed / inferred in web/src: no flow labels found | RB_UI_FOUNDATION |
| RD-4a | Sequence state: impulse, pause, contraction, reclaim or failure | MISSING | lifecycle `web/tools/archetypes.py:338,746` is per setup, not per-stock participation | RB_PRESENCE_V2 |
| RD-4b | Six separate dimensions stored and shown per row | MISSING | presence flags only, e.g. `web/tools/presence.py:150` coil; no six-dimension fields | RB_PRESENCE_V2 |
| RD-4c | Price response per unit of participation | MISSING | no such field in the feature output keys `web/tools/features.py:565-585` | RB_PRESENCE_V2 |
| RD-4d | Correlated-family cap on pocket / volume / delivery tags | MISSING | grep family / corr for caps in web/tools and web/src: 0 hits. Reconciliation cites `attention.ts` for this; not found | RB_PRESENCE_V2 |
| RD-4e | ADR floor as hypothesis; smoothness not a blanket gate | PARTIAL | ADRMAX_FLOOR imported `web/tools/build_setups.py:13`; whether it is a hard floor was not verified | EGE_W5 |
| RD-4f | Time-of-day normalized intraday volume | MISSING | no intraday data in web/tools; `web/tools/tf_read.py:4` NOT VISIBLE | EGE_W9 |
| RD-4g | Retrieval streams and sampled random control stream | PARTIAL | streams `web/tools/presence.py`, `web/tools/top_movers_audit.py`; random control: 0 hits for control stream / sampled | RB_PRESENCE_V2 |
| RD-4h | Correct VWAP wording (LS = price location, not buying) | MISSING | "bought into the close" still at `web/src/lib/attention.ts:52`. Reconciliation says "wording corrected"; code disagrees | RB_UI_FOUNDATION |
| RD-5a | Earnings reaction / delayed EP (first family) | PARTIAL | `web/tools/archetypes.py:659`; EP feed gap `design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:12` | EGE_W5 |
| RD-5b | Early ignition, 1–2 session continuation | MISSING | only theme-level basket text `web/tools/theme_tells.py:186`; no stock-level lane | EGE_W5 |
| RD-5c | Pullback and reaccumulation (flag, pennant, VCP, MA pullback) | PARTIAL | LP / UR pullbacks in `web/tools/snipes.py` and `web/tools/archetypes.py`; flag / pennant / VCP absent (`design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:13`) | EGE_W3 |
| RD-5d | Theme and economic-link transmission | PARTIAL | theme tells `web/tools/theme_tells.py:183-191`; economic links: 0 hits | RB_BATCH1_STUDY |
| RD-5e | Ownership change plus fresh trigger | MISSING | no AMC adapter; quarterly shareholding only `tools/feeds/shareholding.py:2` | EGE_W2 |
| RD-5f | Mechanical supply / demand events (index, offering, unlock) | PARTIAL | IPO lock-in calendar `web/tools/archetypes.py:156,1066` only; index-events feed absent | EGE_W2 |
| RD-5g | Washout kept; compare limit vs reclaim entries on fills | PARTIAL | limit vs buy-stop tested `tools/testlab/study_candidates.py:908-911`; reclaim policy not run; production E3 still touch-fill `web/tools/snipe_ledger.py:206-212` | EGE_W5A |
| RD-5h | Derivatives-assisted long (OI, basis, borrow) | PARTIAL | `tools/feeds/fo_oi.py`; basis discount `web/tools/footprint.py:23`; SLB feed absent | EGE_W2 |
| RD-5i | Pre-results event speculation as a separate hypothesis | TESTED | PRE_RESULTS_PRESENCE hold-through lift +0.063 [−0.071, +0.199] `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md:63`; pre-results −2.62% n 92 quoted in `design/EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md:44` | EGE_W5 |
| RD-5j | Earnings content extraction (margin, segments, guidance) | PARTIAL | revenue and EPS yoy only `web/tools/in_play.py:153`, `web/tools/top_movers_audit.py:486-502`; no content parser | EGE_W2 |
| RD-5k | Pivots recorded when knowable | MISSING | 0 hits for knowable / confirmed pivot in code (only news text `web/tools/top_movers_audit.py:656`) | EGE_W3 |
| RD-5l | SMC as testable events (sweep, BOS/CHoCH, OB, FVG, absorption) | PARTIAL | `tools/testlab/pa_dials/rulebook.py:28,33` (choch, fvg); sweeps `tools/testlab/pa_dials/behaviour.py:267`; not run | RB_DIALS_B |
| RD-5m | Synthetic volume profile labelled as estimate | MISSING | 0 hits for volume_profile / POC / value_area; no volprofile module | EGE_W3 |
| RD-6a | Residual strength versus market and sector | PARTIAL | study-only `tools/testlab/study_polymorphic_ai.py:473,511` (residual_alpha_63d); not in production | EGE_W5 |
| RD-6b | Economic-link propagation | MISSING | 0 hits for supplier / customer / economic link | NEW: EGE_F_LINKS |
| RD-6c | Disclosure-change analysis (filing vs prior filing) | MISSING | no module; 0 hits for investigator / filing diff | NEW: EGE_D_INVESTIGATOR |
| RD-6d | Flow pressure: continuation vs reversal as two hypotheses | MISSING | no flow module (`design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:58` specifies flow.py; not present) | EGE_W5 |
| RD-6e | Session decomposition (overnight / open / midday / close) | MISSING | "overnight" appears only in comments (`web/tools/build_edge.py:146`); no overnight chooser | EGE_W9 |
| RD-6f | Price-impact and change-point models | PARTIAL | kyle_inverse proxy `tools/testlab/study_polymorphic_ai.py:500-501`; no change-point code | EGE_W3 |
| RD-6g | Conditional payoff: three outcomes and calibration | PARTIAL | `tools/testlab/study_payoff_model.py` and `design/PAYOFF_MODEL_STUDY_2026-10-31.md` exist; three-outcome split and calibration display not verified | EGE_W5 |
| RD-6h | Index events from official announcement and effective dates | MISSING | no index_events feed in `tools/feeds/` | EGE_W2 |
| RD-7 | DISCOVERY_REASONER investigator | MISSING | 0 hits for investigator / DISCOVERY_REASONER / dossier / countercase in web/tools, tools, web/src | NEW: EGE_D_INVESTIGATOR |
| RD-8a | Decision record per candidate (design/data/decisions/*.jsonl) | MISSING | `design/data/decisions` does not exist | NEW: EGE_A_DECISION |
| RD-8b | Three questions: interesting / actionable / suitable | MISSING | 0 hits (only `web/tools/build_ep.py:197` "actionable" flag, unrelated) | NEW: EGE_A_DECISION |
| RD-8c | Lifecycle states plus maturity vocabulary | PARTIAL | maturity tiers `web/tools/risk_profile.py:34-43`; archetype statuses `web/tools/archetypes.py:56-57` (different vocabulary); DISCOVERED / FORMING / ARMED not found | NEW: EGE_A_DECISION |
| RD-8d | Pending or failed never shown as "no opportunities" | MISSING | 0 hits for "no opportunit" in web/src; `design/BUILD_GRAPH_V2.md:32` RB_OPS TODO | RB_OPS |
| RD-9a | Risk appetite separate from evidence strength | BUILT | maturity vs profile `web/tools/risk_profile.py:10-14`; `:117-128` | — |
| RD-9b | Mandate experiment budgets, gap scenario, cluster-aware allocation | PARTIAL | budgets `web/tools/risk_profile.py:63-80`; gapLossRs reported not capped `:17,192`; cluster-aware: 0 hits | EGE_W7 |
| RD-9c | One allocator; missing money inputs stay missing | PARTIAL | one formula `web/tools/risk_profile.py:16`, `web/tools/build_setups.py:694-695`; default account capital used `web/tools/build_setups.py:697` | EGE_W7 |
| RD-9d | Profiles change eligibility and allocation only (no exit rows) | BUILT | profile fields `web/tools/risk_profile.py:70-80` contain no exit parameters | — |
| RD-9e | Kelly off until full payoff distribution | BUILT | `kelly_cap` null `web/tools/risk_profile.py:18,68,73,78`; size() ignores it | — |
| RD-9f | One exposure per stock across strategy views | MISSING | 0 hits for cluster / exposure caps in risk code | EGE_W7 |
| RD-10a | Bitemporal fields on every raw record | PARTIAL | fields and replay gate `tools/feeds/feedlib.py:109-113`; legacy feeds not verified | EGE_W2 |
| RD-10b | Dhan 5-year intraday in 90-day chunks, entitlement verified | PARTIAL | one 15m chunk `web/tools/barfi_15m.py:45`; no multi-year backfill; EGE_W9 TODO `design/BUILD_GRAPH_V2.md:99` | EGE_W9 |
| RD-10c | Dhan depth streaming (later) | MISSING | 0 hits for depth / market_depth | EGE_W9 |
| RD-10d | Event-panel intraday sampling with matched controls | PARTIAL | daily matched controls `tools/testlab/study_candidates.py`; intraday panels absent | EGE_W9 |
| RD-10e | Reuse Chartforge adapter; no second credential store | PARTIAL | `web/tools/barfi_15m.py:10` imports dhan_history; module location and Chartforge provenance not verified | EGE_W9 |
| RD-11a | Exploration labelled; holdout burnt; forward-paper holdout | PARTIAL | label `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:6` (EXPLORATORY); sealed window only as design text `tools/testlab/pa_dials/engine.py:62`; forward ledger `web/tools/snipe_ledger.py:120` | RB_LANES |
| RD-11b | Baselines and absolute net R | TESTED | net R with CI `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:39-46`; simple ranker `:63-71`; matched random lift `:41-46` | EGE_W5 |
| RD-11c | Sequential splits, purging, clustering | TESTED | PURGE_GAP `tools/testlab/study_polymorphic_ai.py:86,1124`; two-way clustered CI `:33,170`. Event clustering not done | EGE_W5 |
| RD-11d | Fill realism: no touch fill; same-bar rule; costs | PARTIAL | trade-through measured `tools/testlab/study_presence_pullback.py:502-698`; tier costs `web/tools/snipe_ledger.py:131`; production E3 still touch-fill `web/tools/snipe_ledger.py:206-212` | EGE_W5A |
| RD-11e | Metric set: recall, precision, lead time, tails, drawdown, calibration | PARTIAL | precision / recall `web/tools/top_movers_audit.py:975-983`; lead time, tails, drawdown, calibration absent | RB_PRESENCE_V2 |
| RD-11f | Forward paper observations count as forward evidence | PARTIAL | nightly candidate ledger `web/tools/snipe_ledger.py:120`; no lane-level SUPPORTED gate | RB_LANES |
| RD-11g | Deterministic vs AI-assisted under the same coverage | MISSING | no comparison code; `web/tools/advisor_analysis.py` is AI-only | NEW: EGE_D_INVESTIGATOR |
| RD-11h | Explicit experiment sleeve | BUILT | `web/tools/risk_profile.py:14,108-117`; `web/tools/build_setups.py:695` | — |
| RD-11i | Pooled cells; ≤2 interactions; thresholds pre-registered | PARTIAL | prereg gate `tools/testlab/study_polymorphic_ai.py:222-231` (POLY only); ≤2-interaction limit not enforced | RB_LANES |
| RD-11j | Retire failed hypotheses; no exit search; regression cases | PARTIAL | rule text `design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md:121`; no enforcement code found | RB_LANES |
| RD-12A | Canonical research-to-UI path with dispositions | MISSING | no decision record (RD-8a); 0 hits for dispositions in code | NEW: EGE_A_DECISION |
| RD-12B | Parallel sources and history | PARTIAL | feeds exist `tools/feeds/feed_registry.py:46-50`; results backfill IN_PROGRESS `design/BUILD_GRAPH_V2.md:91` | EGE_W2 |
| RD-12C | Three strategy experiments (earnings, ignition, pullback) | PARTIAL | earnings partial; WASHOUT tested `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md:23`; ignition and pullback absent | EGE_W5 |
| RD-12D | Investigator and live research views | MISSING | see RD-7 | NEW: EGE_D_INVESTIGATOR |
| RD-12E | Mandate-aware portfolio simulation | PARTIAL | profiles `web/tools/risk_profile.py:63-80`; EGE_W7 TODO `design/BUILD_GRAPH_V2.md:97` | EGE_W7 |
| RD-12F | Expansion: ownership-conditioned entries, economic links, ML | MISSING | none found (see RD-3e, RD-6b) | NEW: EGE_F_LINKS |

---

## 3. design/POLYMORPHIC_AI_STUDY_2026-10-31.md (POLY)

Items are the study's methodological corrections and reported analyses. Each was measured in the study file, which is itself the evidence.

| item id | item | status | evidence (file:line) | node |
|---|---|---|---|---|
| POLY-1 | Stop-width dial: wide vs tight stop in R and ADR units | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:32-33` (E2_X5 −0.0848R [−0.1243, −0.0472]; ADR −0.0383 [−0.1050, +0.0272]) | RB_DIALS_B |
| POLY-2 | F&O closing-auction NaN masking of LS-derived features | TESTED | mask `tools/testlab/study_polymorphic_ai.py:456-521`; sensitivity `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:75-84`. Production not masked: `web/tools/footprint.py:164` is a placeholder (auctionClose=False) | RB_AUCTION_FIX |
| POLY-3 | Walk-forward train-only quantiles; PURGE_GAP 10 | TESTED | `tools/testlab/study_polymorphic_ai.py:23-25,86,939-941,1124`; table `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:39-46` | EGE_W5 |
| POLY-4 | Fixed-mode E2_X5 chosen in advance | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:37-46` | EGE_W5 |
| POLY-5 | Walk-forward exit routing vs fixed; All-4 action router | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:49-59` (All-4 +0.1002R [+0.0394, +0.1593]) | RB_ROUTER_REPL |
| POLY-6 | Two-way clustered CIs; both halves; ADR units | TESTED | `tools/testlab/study_polymorphic_ai.py:33,170`; `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:39-46` | EGE_W5 |
| POLY-7 | Matched random controls and simple 3-factor baseline ranker | TESTED | lift `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:41-46`; baseline rs63 / dvz / ddr20 `:63-71` | EGE_W5 |
| POLY-8 | Exclude-auction sensitivity run | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:75-84` | RB_AUCTION_FIX |
| POLY-9 | Descriptive feature importance (top 15) | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:87-105` | EGE_W5 |
| POLY-10 | AI ranker vs simple ranker on E2_X5 | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:63-71` (AI − simple +0.0819R at Q85; +0.1018R at Q90) | EGE_W5 |
| POLY-11 | Stop-distance distribution in ADR units | TESTED | `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:22-26` | RB_DIALS_B |
| POLY-12 | Pre-registration gate and verdict wording (no "PROVEN") | BUILT | prereg refusal `tools/testlab/study_polymorphic_ai.py:8-9,222-231`; header `design/POLYMORPHIC_AI_STUDY_2026-10-31.md:6` | — |

---

## 4. design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md §C (EGE, Gemini additions only)

| item id | item | status | evidence (file:line) | node |
|---|---|---|---|---|
| EGE-C1 | EMA50 determination zone and chop pause | PARTIAL | `tools/testlab/study_polymorphic_ai.py:545-551` (slope ≥ 0.05, ≤ 2 crosses; spec 0.08 and 1); `:602` candidate filter; no standalone number | EGE_W3 |
| EGE-C2 | ema50_break_retest_at (3-step break and retest) | MISSING | no detector; `tools/testlab/test_pa_dials.py:840` asserts the name is absent | EGE_W3 |
| EGE-C3 | ema50_overhead_ceiling (take-profit and extension veto) | MISSING | 0 hits for overhead_ceiling / X_EMA50 | EGE_W5A |
| EGE-C4 | MTF ladder W / D / 75m / 15m | MISSING | `web/tools/tf_read.py:4,90`; `web/tools/barfi_15m.py:121` (1H, no 75m); `tools/testlab/pa_dials/rulebook.py:17` "Not built" | EGE_W9 |
| EGE-C5 | LTF 15m EMA50 body-close entry trigger (ltf15m_ema50_body_reclaim) | MISSING | `web/tools/barfi_15m.py:45,114`: fetch and label only | EGE_W9 |
| EGE-C6 | T1b NAV_FIX_POST_RMS_SWEEP | PARTIAL | LAST_PRICE `web/tools/bhav_store.py:15,53`; `tools/testlab/study_polymorphic_ai.py:507-521`; NAV-lift joint rule not tested | RB_PRESENCE_V2 |
| EGE-C7 | T3 KYLE_INVERSE | PARTIAL | proxy `tools/testlab/study_polymorphic_ai.py:500-501`; spec thresholds absent | RB_PRESENCE_V2 |
| EGE-C8 | breakout_confirmed_at (BO100 confirmation) | PARTIAL | `tools/testlab/pa_dials/setups.py:30,248-253`; `tools/testlab/pa_dials/rulebook.py:58-64`; not run: `design/BUILD_GRAPH_V2.md:14,18` | RB_DIALS_B |

---

## 5. Counts per file

| file | items in | BUILT | PARTIAL | MISSING | TESTED | REJECTED |
|---|---:|---:|---:|---:|---:|---:|
| QUANT_EDGE_UPGRADE_SPEC.md | 45 | 8 | 24 | 8 | 4 | 1 |
| EDGE_ENGINE_RESEARCH_DESIGN_2026-10-31.md | 81 | 6 | 37 | 35 | 3 | 0 |
| POLYMORPHIC_AI_STUDY_2026-10-31.md | 12 | 1 | 0 | 0 | 11 | 0 |
| EDGE_GENERATION_ENGINE_PLAN §C | 8 | 0 | 4 | 4 | 0 | 0 |
| **Total** | **146** | **15** | **65** | **47** | **18** | **1** |

Each row sums to its items-in count (QS 8+24+8+4+1=45; RD 6+37+35+3=81; POLY 1+11=12; EGE 4+4=8).

## 6. Most important MISSING items

1. RD-7 / RD-12D: DISCOVERY_REASONER investigator. No code.
2. RD-8a / RD-12A: decision record, with dispositions for every candidate. No code, no decisions directory.
3. RD-3d: AMC / AMFI monthly holdings feed and the ownership engine (RD-3e). No module.
4. EGE-C2 / QS-6.6d: ema50_break_retest_at. No detector.
5. QS-6.7b: T5 SSF basis / short-cover squeeze. No code.

Also zero code for QS-6.6c / EGE-C3 (EMA50 overhead ceiling exit) and RD-1b (payoff tails).

## 7. Discrepancies with EGE_DOC_RECONCILIATION_2026-10-31.md

- **Dispositions and archive**: reconciliation §3 row 4 ("archive dispositions exist") not found by grep. Rated MISSING (RD-4g, RD-12A).
- **Correlated-family cap in attention.ts**: reconciliation row 4 ("IN") not found. Rated MISSING (RD-4d).
- **LS wording**: reconciliation row 2.1 says "wording corrected". `web/src/lib/attention.ts:52` still says "bought into the close". Rated MISSING (RD-4h).
- **Coiled handshake**: reconciliation row 5.1(2) says "partly built". The constants at `web/tools/theme_tells.py:131,134` are never referenced. Rated PARTIAL (QS-5.1b).
- **DELAYED_EP v2**: reconciliation row 3.2B says "IN". The AVG_PRICE hold rule was not located. Rated PARTIAL (QS-3.2B).
- **+0.164R WASHOUT**: EGE plan §Context reads it as a return. In the study it is lift versus control (mean +0.018R, CI [−0.123, +0.179], control −0.147; `design/CANDIDATE_SETUPS_STUDY_2026-10-28.md:23,69`). Absolute mean crosses zero.
- **EMA50 determination**: the study (`tools/testlab/study_polymorphic_ai.py:550`) uses slope ≥ 0.05 and ≤ 2 crosses. The spec says 0.08 and ≤ 1.
- **Auction masking**: EGE §L requires production masking in `footprint.py` / `presence.py`. Only the study masks. `web/tools/footprint.py:164` is a placeholder.

## 8. NEW node proposals

- **EGE_A_DECISION**: decision record (`design/data/decisions/<session>.jsonl`) with lifecycle and maturity states, the three questions, and a disposition for every candidate, consumed by COMMAND, drawer, EP, IPO and theme cards. Covers RD-8a, RD-8b, RD-8c, RD-12A.
- **EGE_D_INVESTIGATOR**: DISCOVERY_REASONER, a tool-using investigator with universe search, dossiers, countercase, filing diff and a deterministic-vs-AI comparison under the same coverage. Covers RD-6c, RD-7, RD-11g, RD-12D.
- **EGE_F_LINKS**: dated supplier / customer link dataset and economic-link propagation test (Stage F). Covers RD-6b and the link part of RD-12F.

Risks: Gemini items were checked by grep and read, not by running tests. Several TESTED rows rest on study reports that were not re-run. Name-based grep can miss renamed code, so a MISSING row means "no code under the searched terms", not proof of absence. The reconciliation and EGE plan contain several claims the code does not support (section 7).

## Orchestrator verification (2026-11-01)
- Spot-check 1, RD-2a "no correlated grouping found": half right. The correlated-family cap exists in the UI (`web/src/lib/attention.ts:17-21`, FLAG_FAMILY dvz/volumeZ/retAdr counted max 2) but NOT in the backend rank (`web/tools/presence.py`). RB_PRESENCE_V2 must move the cap into the rank.
- Spot-check 2, EGE-C2 `ema50_break_retest_at` MISSING: confirmed. It exists only as a feature name in `tools/testlab/study_polymorphic_ai.py:95` and is not a production detector → EGE_W3.
- Routing of the top MISSING items: AMC/MF holdings + ownership engine → EGE_W2 / EGE_F; T5 short-cover → EGE_W3; decision record → EGE_A (in progress); investigator → EGE_D (existing node, so no NEW node needed).
- The reconciliation-doc claims the code does not support (archive dispositions, LS wording, DELAYED_EP v2 "IN") are reopened under RB_PRESENCE_V2 / EGE_W5.
