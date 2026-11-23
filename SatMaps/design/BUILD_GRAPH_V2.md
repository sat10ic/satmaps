# SatMaps vNext build graph

Canonical source: `design/build_graph_v2.json`. This file is generated with `python design/build_graph.py --sync`.

<!-- BOARD:START -->
| ID | Phase | Title | Deps | Status |
|---|---|---|---|---|
| V00A | P-1 | Validate the professional desk visual system and measurable baseline | V00E, V00F | DONE |
| V00F | P-1 | Freeze professional desk experience and risk-matched whitebox baseline | V00E | DONE |
| AR_R0_REGIME_2010 | AR | Regime history 2010-2026: index backfill (merge-safe), as-of router extended back, equal-weight breadth regime lens | — | DONE |
| CLOUD_BACKTEST_REPO | OPS | Cloud backtest repo: R3/R3c studies run off-laptop (private repo + chunked workers) | AR_R3_CHOP_STUDIES | SUPERSEDED |
| CLOUD_NATIVE_DAILY_PAYLOADS | DATA | Cloud-native daily payloads from the NSE daily file alone (market, movers, groups, buyers, listings, data_dates) beside the nightly files, never replacing them | — | DONE |
| DAILY_DATA_STUDIES_REPORT | AR | One report of every study on the daily data, 12 to 22 Nov 2026 (owner request) | EDGE_HUNT_P, EDGE_HUNT_Q | DONE |
| DAILY_PATTERNS | AR | Daily patterns: accumulation, liquidity building, trend forming and surges noticed every evening, each with a measured confidence | EDGE_HUNT_LONG | DONE |
| EDGE_F_EXECUTION_AUDIT | AR | Slow monthly rule: registered audit of sales booked at a stale price | EDGE_HUNT_LONG | DONE |
| EDGE_HUNT_A | AR | Edge hunt A: is the leader portfolio a repeatable way to make money (ten starts, 15 variants, random controls, big winners, gate, leaks, unseen stretch) | STUDY_ASYM_MAP | DONE |
| EDGE_HUNT_C | AR | Edge hunt C: a high-win-rate rule (dip x trend filter x exit, 18 cells) and the leader rule on stocks trading Rs 0.5-5 crore a day | EDGE_HUNT_A | DONE |
| EDGE_HUNT_D | AR | Edge hunt D: bonus / split price loader, core-hold exits, no-chase entries, reason reader v0 | EDGE_HUNT_A, EDGE_HUNT_C | DONE |
| EDGE_HUNT_F | AR | Slow momentum portfolio (edge hunt F) and its robustness sweep (F2): the strongest 15 liquid stocks, changed monthly, 2011-2026 | EDGE_HUNT_LONG | DONE |
| EDGE_HUNT_F3 | AR | Edge hunt F3: the slow strength rule after Indian tax, itemised small-account costs and symbol continuity | EDGE_F_EXECUTION_AUDIT | DONE |
| EDGE_HUNT_H | AR | Can the momentum rule's 55% fall be softened? (edge hunt H): seven fixed softeners against plain dilution with cash, 2011-2026 | EDGE_HUNT_F | DONE |
| EDGE_HUNT_J | AR | Edge hunt J: results filings, named institutional and promoter buying, and the accumulation footprint, from the first achievable open | DAILY_PATTERNS | DONE |
| EDGE_HUNT_LONG | AR | The long-history test: every candidate on 11 unseen 15-month windows, 2011-2025; new listings (edge hunt E) | EDGE_HUNT_D | DONE |
| EDGE_HUNT_O | AR | Edge hunt O: a model free to combine liquidity, gaps, footprints, strength, group and market situation, scored on unseen years; with the situation map | EDGE_HUNT_N | DONE |
| EDGE_HUNT_P | AR | Edge hunt P: O2's market-state lead and the combination model on an older decade (2011-2020) | EDGE_HUNT_O | DONE |
| EDGE_HUNT_Q | AR | Edge hunt Q: the tells before a short burst (2 to 5 sessions) | EDGE_HUNT_O | DONE |
| EDGE_HUNT_R | AR | Edge hunt R: the TradingView ML composite indicator and the X-post checklists on NSE daily data | EDGE_HUNT_O | DONE |
| FINDINGS_ON_SCREENS | UX | Study findings printed on the clean screens (62 findings: evidence lines on the screens, full text on LAB) | STUDY_ASYM_MAP, STUDY_EXPLOSION_SIGNS, STUDY_COMBINED_FACTORS | DONE |
| INTRADAY_GATE | AR | Intraday execution gate on the evening shortlist (owner's spec, adapted): offline Phase 1 built; live Phase 2 local | EDGE_HUNT_R | IN_PROGRESS |
| LAB_WHO_WHY_CARD | AR | LAB card for edge hunt J, and one calibration sentence on the patterns card | EDGE_HUNT_J | TODO |
| LAYMAN_DESIGN_V3 | UX | Layman design v3: the gallery and steps screens built to design/LAYMAN_DESIGN_V3_2026-11-16.md | V3_DATA_PAYLOADS, NAV_FIVE_PAGES | IN_PROGRESS |
| NAV_FIVE_PAGES | UX | Five-page navigation (spec section 14) holding the thirteen screens, nothing removed | FINDINGS_ON_SCREENS | IN_PROGRESS |
| PAPER_ACCOUNTS | TR | Paper accounts: four Rs 1,50,000 forward accounts (three leader accounts, leaders on a dip) with tonight's orders on the screens; results-gap lane registered | EDGE_HUNT_A, EDGE_HUNT_C, FWD_PAPER_LANES | DONE |
| PAPER_MOMENTUM | AR | Ninth paper account MOMENTUM_15: edge hunt F's rule run forward, with its own card on the accounts screens | EDGE_HUNT_F, PAPER_ACCOUNTS | DONE |
| PAYLOAD_FRESHNESS_CLOUD | DATA | Rebuild in the cloud the 8 Nov local payloads that need only the daily price files (class B: member_history, rs_quality, kalman, footprint/, features, cluster_radar, alerts), with parity checks | PER_CARD_DATA_DATES | DONE |
| PER_CARD_DATA_DATES | UX | Per-card data dates: every card prints the date of the file it reads; stale inputs named, amber when behind the masthead date | — | DONE |
| PE_STATE | PE-A | Market-state vector + 2-state router (EXPANDING/CHOPPY), phases, breadth thrust, rotation, VIX, FII/DII streaks, expiry/results flags, correlation, Hurst+ADF secondary | — | DONE |
| PLAN_ROOM_AND_MAX_FILL | AR | Plan step: nearest earlier high above the buy price, room to it in units of risk, and the highest fill that still leaves twice the risk; a gap past it is logged as no fill | UI_STEP_CANDLES | TODO |
| POLY_READ_ENGINE | AR | Polymorphic read: market state, one playbook per stock, audited evidence and plan levels, built every cloud evening | STUDY_ASYM_MAP, STUDY_COMBINED_FACTORS | DONE |
| POLY_READ_SCREEN | UX | Tonight's read screen: headline, market block, the board (playbooks x states), what to do tonight | POLY_READ_ENGINE, NAV_FIVE_PAGES | IN_PROGRESS |
| RANGES_RESPECT_NEIGHBOURS | AR | Re-read the earlier studies' positive findings with ranges that respect neighbouring evenings (block bootstrap) | EDGE_HUNT_O | TODO |
| RB_GEMINI_LEDGER | RB1 | [Haiku] Implementation-status ledger for every item in QUANT_EDGE_UPGRADE_SPEC, EDGE_ENGINE_RESEARCH_DESIGN, POLYMORPHIC_AI_STUDY and EGE §C Gemini additions: BUILT / PARTIAL / MISSING / TESTED-result, each mapped to a node | — | DONE |
| RECENT_IPO_EARNINGS_CHECK | AR | Recent IPO bases and earnings plays: what happened, case by case (owner question 22 Nov 2026) | EDGE_HUNT_O | DONE |
| SPECIAL_SESSION_HANDLING | DATA | Special sessions (Muhurat, Saturday/DR sessions): prices count, volume normals skip them, screens say so | — | IN_PROGRESS |
| STUDY_ASYM_MAP | AR | Asymmetry map: every setup in units of its own risk (R), measured zero line, base rates, data-driven fund screen, portfolio stress; three leader forward lanes (13 Nov) | — | DONE |
| STUDY_COMBINED_FACTORS | AR | Combined-factor study: stage, history of big moves, presence, ADR, base, right side, contraction; 43 pools tiered; combo_pool nightly | — | DONE |
| STUDY_EXPLOSION_SIGNS | AR | Upper-circuit precursor study: what explosive days showed the evening before; explosion_watch nightly | — | DONE |
| STUDY_FOLLOWUP_A1_A3 | AR | Follow-up tests A1-A3 (pre-registered, exploratory) and the who-is-buying forward lanes (PI, PS_FII); local 2010 runner written | STUDY_COMBINED_FACTORS | DONE |
| STUDY_RIDE_THE_WAVE | AR | Ride the wave: 96 management recipes x 6 volatile pools (pre-registered, exploratory) and its six forward lanes with the finality guard | STUDY_COMBINED_FACTORS | DONE |
| TIER_CORRECTION_MOTION_20 | AR | Dated tier correction: MOTION_20 (in motion, up 20%+ in 5 sessions) EDGE -> LEAD after the first-entry check; no setup is called "made money" | FIRST_ENTRY_CHECK_STUDIES_1_2, STUDY_ASYM_MAP | DONE |
| UI_STEP_CANDLES | AR | Step screens: one stock is drawn as daily candles with volume and the 10-, 20- and 50-day averages, never a closing line (owner, 20 Nov) | LAYMAN_DESIGN_V3 | DONE |
| UX_OVERHAUL_2026_11 | UX | UI/UX overhaul for a beginner trader: every datapoint kept, re-visualized; verdict words on screens, evidence on hover/LAB | — | SUPERSEDED |
| UX_P0_DATA_TRUTH | UX | UX-P0 data truth: lane rows without entry/stop (EP 74/141, WASHOUT 9/19 unresolvable), lanes freeze despite later nightly failures, 'need EXPANDING while EXPANDING' bug, IPO 'Expired' (H4), LAB failure source | — | DONE |
| V00B | P-1 | Freeze professional working-surface routes, disclosure tiers and state model | V00A | DONE |
| V3_DATA_PAYLOADS | DATA | Data behind the v3 design's pictures: outcome_shapes.json (dot pile, path fan) and group_history.json (rank race, dot rows, rotation quarters, market map, peer row) | POLY_READ_ENGINE, FIRST_ENTRY_CHECK_STUDIES_1_2, CLOUD_NATIVE_DAILY_PAYLOADS, LOAD_PANEL_CHAIN_FIX | DONE |
| WHO_ENGINE_CALIBRATED | AR | Who is buying: named events (bulk and block deals, insider and promoter filings, quarterly holdings, FII/DII and FPI flows) as the truth, the daily-file footprints graded against them, every reading shown with its measured hit rate | DAILY_PATTERNS | IN_PROGRESS |
| WHO_FPI_TRADEWISE | AR | Foreign investors' trade-by-trade record by stock (SEBI, six-month lag) as the truth to grade the daily-file footprints against, 2010 onward | WHO_ENGINE_CALIBRATED | TODO |
| WHO_PROMOTER_LANE | AR | Forward paper lane: promoter market purchase filed, bought at the first open after the filing, held 20 sessions, against the average liquid stock | EDGE_HUNT_J | TODO |
| AR_R2_ALPHA_ENGINE | AR | Alpha engine tools/research/alpha: as-of panel (RS, linearity, tightness, VDU, EP, IPO), tail-aware trade sim, portfolio sim, random twins, walk-forward grid | — | DONE |
| BUYERS_SCREEN_BASE_RATE | AR | Buyer screen: say how common each sign is, lead with stocks carrying several | — | TODO |
| CARD_UP_DOWN_BASE_LABEL | AR | UP_BASE / DOWN_BASE label on the stock card weekly pane, emitted by AR_R3D and shown in the UI | AR_R3D_GAP_AXES | IN_PROGRESS |
| COMBO_FORWARD_LANE | AR | Forward paper lane: the combination model's 20 a night against the slow-strength 20, frozen before the first evening | EDGE_HUNT_O | IN_PROGRESS |
| DATA_NEEDS_FROM_DOCS | AR | Data the supplied documents' ideas need and this copy lacks: results numbers, intraday bars, surveillance lists and price bands, promoter pledges, margin funding by stock, daily FII and DII flows | — | TODO |
| EDGE_F_SYMBOL_CONTINUITY | AR | Follow a stock into its new symbol across the 2010-2026 store; re-run the slow rule, its random portfolios and the benchmark on it; liquidity floor that scales with the years; factor benchmark as a control | EDGE_F_EXECUTION_AUDIT | TODO |
| EDGE_HUNT_B | AR | Edge hunt B: the market's reaction to out-of-hours results, described and traded (drift map, 12 fixed cells, controls, holdout) | STUDY_ASYM_MAP | DONE |
| EDGE_HUNT_G | AR | Tightening ranges with drying volume (edge hunt G), seasoned stocks and new listings, 2011-2025 | EDGE_HUNT_LONG | DONE |
| EDGE_HUNT_K | AR | Edge hunt K: stretch at entry and the overnight gap on leader signals | EDGE_HUNT_J | DONE |
| EDGE_HUNT_L | AR | Edge hunt L: absorption days and distribution days (heavy delivery, close against the day's average traded price) | EDGE_HUNT_K | DONE |
| EDGE_HUNT_N | AR | Edge hunt N: ratio charts (stock over market, group over market) | EDGE_HUNT_K | DONE |
| EXIT_DANGER_RULES | AR | Exit and danger rules that need only daily bars, as one paired test on the same entries | EDGE_HUNT_LONG | DONE |
| EXIT_SQUAT_RULE | PE-B | Squat rule: CHOPPY/FLUSH Day-1 DCR at or below 0.25 with close below entry flags cut 50% on HOLDINGS, from daily bars | PE_EXITS, PE_TEACHERS | TODO |
| FIRST_ENTRY_CHECK_STUDIES_1_2 | AR | Check study 1 (asymmetry map) and study 2 (explosion signs) for newly-liquid entries | NEWLY_LIQUID_CORRECTIONS | DONE |
| FWD_PAPER_LANES | TR | Forward paper: 14 frozen lanes in four ledgers (paper_ledger 3, asym 3, who 2, wave 6) scored by the cloud evening run and read only by their written rules | STUDY_ASYM_MAP, STUDY_FOLLOWUP_A1_A3, STUDY_RIDE_THE_WAVE | IN_PROGRESS |
| FWD_PAPER_PROOF_PAGE | UX | PROOF > Forward paper page: every lane's counts (waiting / open / closed), read rule and read status | FWD_PAPER_LANES, NAV_FIVE_PAGES | DONE |
| LAB_FRIDAY_RULE_TRIAL | RB4 | Friday rule trial: weekly shadow log of skipped signals (blocked wins, blocked losses, saved disasters, re-cleared %) and the 15-20 day probe | RB_UI_LAB_EVIDENCE, RB_LANES | TODO |
| LAB_LONG_HISTORY | AR | LAB shows the 18 Nov long-history tests: six findings, four cards | EDGE_HUNT_LONG, EDGE_HUNT_F, EDGE_HUNT_G, EDGE_HUNT_H | DONE |
| LAB_OPERATOR_2X2 | RB4 | Operator 2x2: process followed or broken by win or loss, from the trade journal, feeding the next-trade size rule | RB_UI_LAB_EVIDENCE, EGE_A | TODO |
| LEARNING_TUTOR | AR | SatMaps tutor: the Socratic tutoring method with a ten-subskill curriculum tied to the evidence, real past cases to drill on, progress saved in the repo | DAILY_PATTERNS, EDGE_HUNT_LONG | DONE |
| LOAD_PANEL_CHAIN_FIX | DATA | Correct the adjustment-chain defect of the shared loader for every screen-feeding builder (chain restarts at the raw close after a missing session), without moving the frozen ledgers | POLY_READ_ENGINE | DONE |
| LOCAL_LLM_RUNTIME | POST-CORE | Local LLM runtime installed and a regex-vs-LLM run on the 2025-12+ announcement slice (owner item) | PE_LOCAL_HARNESS, REG30_ARCHIVE_EXTRACTOR | TODO |
| MARKET_STATE_BY_OWN_MOVE | AR | The evening's market read: add the market line's own 20-session move beside breadth, and test on the long store whether it shifts runner odds | EDGE_HUNT_O | DONE |
| MEMORY_RULE_FILES_MISSING | OPS | Owner memory rule files (.claude/memory/) missing from the cloud snapshot | — | TODO |
| NEWLY_LIQUID_CORRECTIONS | AR | Newly-liquid corrections across the asymmetric-edge studies and the forward-paper cohort read | — | DONE |
| PAPER_MOMENTUM_SOFT | AR | Two softer versions of MOMENTUM_15 tracked forward (fall brake, steady 70/30) and shown on its card | EDGE_HUNT_H, PAPER_MOMENTUM | DONE |
| PE_FOOTPRINT | PE-A | HV1/HVE/HVIPO, volume step-up, acc/dist delta, red-green VDU, Deliv_Z+Ticket_Z+close>VWAP (auction-aware), day-2 confirm, stage/freshness/base count, touch decay, beach ball | — | DONE |
| PRETRADE_EXANTE_CHECKLIST | P2 | Ex-ante checklist: five pre-09:15 fields (objective, thesis, counterparty, pre-mortem, auto risk checks) stored per plan | EGE_A | TODO |
| RB_AUCTION_FIX | RB1 | [Sonnet] F&O closing-auction break (from 2026-08-03): LS / late-lift / LAST-vs-CLOSE / kyle features -> None for F&O rows after the switch, auction_close flag, separate post-switch definition; footprint.py, presence.py, features.py | — | DONE |
| REG30_EXTRACT_PAYLOAD | AR | Reg 30 extraction JSON (order_value_cr, execution_months, is_binding_and_new, conditional_terms_found) published to web/public/data with a row count | REG30_ARCHIVE_EXTRACTOR, REG30_DRIFT_STUDY | TODO |
| RESULTS_FEED_AFTER_8NOV | AR | Results filings after 8 November (alternate source: BSE announcements listing) | — | BLOCKED |
| RESULTS_GROWTH_DOCS | FEED | Results PDFs: YoY / QoQ sales, operating profit (EBITDA) and PAT growth from NSE filings (owner decision 1, 14 Nov) | — | BLOCKED |
| RISK_DAY_LOCK_GUARD | PE-A | Day-lock guard: minus 2R day lock and 12:00 off-list lock as payload fields with a HOLDINGS sentence | PE_SURVIVAL | TODO |
| RS_GROUP_STRENGTH | AR | Stock strength x group strength study | — | DONE |
| SETUP_FPP_CPP | PE-B | First pocket pivot vs continuation pivot classifier with the 5-session upward-wedge veto, tested on fixtures | PE_TEACHERS | TODO |
| SETUP_RS_VELOCITY | PE-B | RS velocity: rs_change_20d word (rising / fading) on each setup row, with the field present in the payload | PE_TEACHERS, PRESENCE_ENGINE | IN_PROGRESS |
| SETUP_TLR | PE-C | Tandem low range (TLR) detector: two bars below ATR10 and 5-day tightness below 5% emitted as a lane with a verdict word | PE_TEACHER_COVERAGE, PE_TEACHERS | TODO |
| SIZING_PROFILE_NAMES | P2 | Sizing profile names: BAL/HIGH/ULTRA aliased to ULTRA_HIGH / STANDARD_1PCT / SHADOW_0_5PCT, 25% notional cap in the sizing math, three-column sizing drawer | EGE_W0, EGE_W7 | DONE |
| SLOW_RULE_RANGE_ON_SCREENS | AR | Quote the slow rule as +20.9% to +28.9% a year on every screen that shows it: paper-accounts card, LAB long card, findings headline | EDGE_F_EXECUTION_AUDIT | TODO |
| STAT_BH_FDR_Q | AR | Benjamini-Hochberg q-values on each study cell with the 0.10 threshold, payload field and LAB pill | AR_R2_ALPHA_ENGINE | IN_PROGRESS |
| STAT_NEFF_INSUFFICIENT_N | AR | Effective sample size N_eff = N(1-rho)/(1+rho) with INSUFFICIENT-N below 30 stamped on every lane and study cell; N of at least 380 gate | AR_R2_ALPHA_ENGINE, RB_LANES | IN_PROGRESS |
| STAT_STREAK_REVERSAL | AR | Streak-reversal study: prior sell/buy streak cohorts, forward 5/10/20 day outcomes, HAC or month-clustered N_eff, matched on router state | AR_FLOW_BACKFILL, EGE_W2 | TODO |
| STOCK_STATE_VECTOR_L0_L7 | AR | Per-stock L0-L7 state vector stamped on every SETUPS and COMMAND row, with a rendered backdrop sentence | PE_STATE | IN_PROGRESS |
| STOP_TRUST_BAND | PE-A | Stop-trust band: stop-reliability word computed from data each night, with its rule ID in hover, replacing the not-computed placeholder | PE_EXITS, PE_KALMAN | IN_PROGRESS |
| TOOL_SIGNALS | AR | Tool signals (Mswing, MBI-EM, Reactor): study, daily payload and screens | — | DONE |
| UX_P0_DECISION_STRIP | UX | TONIGHT decision strip: holistic state sentence (router + breadth + large-vs-small spread + FII futures long trend) and one row per lane with tonight count, evidence word and action word (PILOT/WATCH/STAND ASIDE; blue only for PROVEN ACT) | UX_P0_DATA_TRUTH | DONE |
| V00C | P-1 | Freeze professional desk component and interaction grammar | V00A | DONE |
| AR_FLOW_BACKFILL | AR | Flow/macro history backfill: NSE participant OI to ~2012, FII/DII daily to 2010, FRED US10Y/USDINR/Brent, IPO cohort from the NSE IPO list (not first appearance in bhav) | AR_R0_REGIME_2010 | PARKED |
| GROUP_RATIO_LONG | AR | A stock at a ratio high inside a group at its own ratio high: one test on the 2011-2026 store with a group map as it stood | EDGE_HUNT_N | TODO |
| LOAD_PANEL_INPLACE_AFTER_READS | DATA | After the forward-paper lanes are read: fix the chain in stalk_core.load_panel itself and regenerate the study files on the corrected loader | FWD_PAPER_LANES, LOAD_PANEL_CHAIN_FIX | TODO |
| LOCAL_2010_RERUN | AR | Re-run studies 1-3 and the follow-up tests on the store from 2010 on the local machine (owner decision 3) | STUDY_ASYM_MAP, STUDY_EXPLOSION_SIGNS, STUDY_COMBINED_FACTORS, STUDY_FOLLOWUP_A1_A3, LOAD_PANEL_CHAIN_FIX | TODO |
| PE_SURVIVAL | PE-A | Survival layer inside ULTRA_HIGH: RC_t, 3-loss halving, 5% ADV cap, cap-tier turnover, gap buffer, round-number shading, no averaging down, EQ/circuit validator, pre-earnings trim, 10% theme cap, conviction lock until 100 live trades | — | DONE |
| RB_DIALS_A | RB1 | [Sonnet] Price-action dials engine Phase A: rulebook + engine + sanity checks + behaviour tests + smoke (incl. BO100_CONFIRM named version) | — | DONE |
| SETUP_CONTRACTION_SEQUENCE | AR | Contraction inside a base (inside days, higher lows) as the alert, entry on the break, exit on a close back inside: one registered paired test from the first achievable entry | DAILY_PATTERNS | TODO |
| SIZING_OVERLAYS | AR | Sizing overlays as account tests: smaller pilot positions, halve after three failures in a row, add only after a gain | EDGE_HUNT_LONG | TODO |
| UI_CANDLES_EVERYWHERE | AR | Candles with volume and averages on the remaining one-stock charts: classic stock workbench, LAB cards, holdings; weekly view; relative-strength line under the chart | UI_STEP_CANDLES | TODO |
| UX_P0_IPO_LANE | UX | IPO lane live: lane ledger for IPO windows / Chhirag classes; class + evidence word on each IPO row | UX_P0_DATA_TRUTH | DONE |
| V00D | P0 | Version source, security and screen data contracts | V00B | DONE |
| AR_R3_CHOP_STUDIES | AR | Chop-edge studies across every chop episode 2011-2026: families A1-A9 + teacher rows, full L0-L7 state vector, tight-stop / X-LUK / doc chop-harvest exits, residual alpha, RC_t sizing, walk-forward by episode, BH-FDR | AR_R0_REGIME_2010, AR_R2_ALPHA_ENGINE | PARKED |
| PE_COMPANION | PE-A | companion_<session>.json bundle + journal import for the Grok tablet app | — | DONE |
| RB_ROUTER_REPL | RB2 | [Sonnet] Take Gemini seriously: replicate the polymorphic study's All-4 action router (+0.10R [+0.039,+0.159] vs fixed E2_X5) and settle the breadth conflict (Gemini: breadth features top importance; payoff model: breadth <= 0) on one harness, prereg first | RB_AUCTION_FIX | DONE |
| UX_P1_FLOW_PANEL | UX | MARKET flow panel (context, not a trigger): FII index-futures long % line with bottom decile shaded, FII vs DII 20-day bars, Nifty50-Smallcap250 spread, MF/Ins block-buy strip; sponsorship chips on stock rows (FPI/MF QoQ, block buyer, Deliv-Z); MF cash-to-AUM shown category-split (large-cap vs small-cap schemes) next to the Nifty50-Smallcap250 spread, never one aggregate band | AR_FLOW_BACKFILL | IN_PROGRESS |
| V00E | P-1 | Freeze the professional desk, honest-state and playtest contract | — | DONE |
| AR_R3B_ABLATION | AR | Feature ablation in chop: out-of-episode rank IC + purged-CV model; 4-pillar vs full feature set vs 1-feature baseline | AR_R3_CHOP_STUDIES | TODO |
| AR_R3C_TEACHER_EXITS_AXES | AR | R3c: teacher exit arms (Manas 20-MA close + emergency swing-low stop; Sakata x=1/(m+1) de-risk; Chhirag 25% at +4R) vs X-LUK/thirds/chop-harvest; graded axes (Umang stock-nature quartet, UP/DOWN base, MBI ratios, warning day; Chhirag FPP vs continuation PP + upward-wedge penalty; Sakata TLR, Landry pct; IPO time-compression and crowding context); two-tranche IPO shakeout entry; exit variants implemented inside sim.py ExitPlan per the exact table in the author-code review (CHOP_HARVEST_1R_BE, PRYZBY_LUK_R55/R81, MANAS_DUAL_TRAIL_20_10_5, SAKATA_CHHIRAG_DERISK_4R); no second simulator | AR_R3_CHOP_STUDIES | PARKED |
| PE_KALMAN | PE-A | 2D local-linear-trend Kalman with noise matching; velocity gate, residual-Z gate, uncertainty, trail; gap/listing re-init | — | DONE |
| RB_DIALS_B | RB2 | [Sonnet] Dials Phase B funnel (after fixing Phase A review blockers B1/B2 & majors M1-M5/m2): 40k spread + common + as-traded versions; matched twins; universe A/B; two eras; includes catalogue F03 flip zone, F05 CHoCH, F23 BO100_CONFIRM | RB_DIALS_A | DONE |
| RESEARCH_LABEL_FIXES | AR | Research hygiene from the outside review: doubler study downside measured like its upside; no exit credited on the bar of a resting-limit fill | — | TODO |
| UX_P2_POLISH | UX | Layout/jargon/overload pass: MARKET hero clip, LAB ID overprint, TODAY INFLOW collision, TONIGHT/COMMAND dead space, plain words with hover jargon, grouped TODAY sorts, MARKET setup grid grouped, RADAR headline/badge agreement | UX_P0_DATA_TRUTH | SUPERSEDED |
| AR_R4_EDGE_BOOK | AR | Edge book to lane definitions for forward paper (state-routed setups with mechanics and sizing) | AR_R3_CHOP_STUDIES, AR_R3B_ABLATION | SUPERSEDED |
| PE_TEACHERS | PE-B | Four teacher engines + polymorphic dispatcher; new setups (SVRO, San-po, flush-reclaim, Oops, Launch Pad, quiet-base, mother-child/WIB, deep-base cheat, inside-week, EP intraday-results rule); 18 setups mapped, none deleted | PE_STATE, PE_FOOTPRINT | DONE |
| PRACTICE_DRILLS_SCREEN | AR | Practice screen: a past case drawn to its signal day, the learner's call, then the reveal beside the pattern's long-run numbers | LEARNING_TUTOR, LAYMAN_DESIGN_V3 | TODO |
| RB_BATCH1_STUDY | RB2 | [Sonnet] Catalogue Batch 1 study families: F17 theme laggard vs leader, F11 insider buys, F12 deal events (buyer class, t+1), F04 trend pullback (ADR-capped stop), F18 momentum rank as ranker; payoff model as in-family ranker | EGE_W1, RB_AUCTION_FIX | DONE |
| PE_IPO | PE-B | Chhirag 5-class IPO taxonomy + initial-high breakout + fast trim | PE_FOOTPRINT | DONE |
| PE_REVIEW_FIXES | PE-C | Fix the 7 verified findings of design/agent_briefs/CODEX_PE_ENGINE_REVIEW_report.md (RC exhausted, theme cap open book, dispatcher as-of artifacts, gates->grades, provisional labels, SK-089, missing liquidity) | PE_TEACHERS, PE_SURVIVAL | DONE |
| PRESENCE_DVWAP120 | AR | Presence tell: 120-day delivery VWAP cost basis (sum DELIV_QTY*AVG_PRICE / sum DELIV_QTY); flag when price is -5%..+3% of it with ATR10/ATR50 <= 0.70, DELIV_PER >= 65% and ticket size expanding (doc v2 sec 9.3). Registered UNTESTED; axis in R3 | — | IN_PROGRESS |
| RB_DIALS_C | RB3 | [Sonnet] Dials Phase C locked year Nov-25..Oct-26: hash check, rehearsal on shifted discovery month, one logged unlock | RB_DIALS_B | DONE |
| PE_EXITS | PE-B | Polymorphic breakeven, per-stock MA respect, two-close variants, extension trims, Kalman trail, 2.5R vs 5R floor + pivot distance | PE_STATE, PE_KALMAN | DONE |
| RB_LANES | RB3 | [Sonnet] lanes.py + copilot/ledger parity: surviving or best-evidence families become versioned lanes (EXPERIMENTAL / HISTORICALLY_STUDIED) with frozen pre-session decisions, trade-through E3 ledger fills, event-aware copilot rules, and closed registry bypasses | EGE_A, RB_BATCH1_STUDY, RB_DIALS_B, EGE_W5A | DONE |
| REGIME_TRANSITION_TABLE | AR | Observable Markov transition matrix T_ij over router+phase states (and Cold/Neutral/Hot operator states) from market_state_history_asof.jsonl, rolling and per episode; each lane gets a base rate that its state holds for the trade horizon (doc v2 sec 11.2) | AR_R0_REGIME_2010 | IN_PROGRESS |
| UI_MOBILE_NAV | UI-QC | P1: repair overlapping narrow masthead navigation | IMPECCABLE_AUDIT_20261103 | PARKED |
| PCA_ABSORPTION | AR | PCA absorption ratio lambda1/sum(lambda) of the 20-day correlation matrix already built in market_state._correlation (200 liquid names); replaces mean pairwise corr as the systemic-flush sensor; PC2-5 loadings as theme rotation hint (doc v2 sec 11.2) | — | DONE |
| PE_TESTKIT | PE-B | Dynamics-aware polymorphic test harness + single-variable sprint runner + forward-paper scoring | PE_STATE, PE_TEACHERS | BLOCKED |
| RB_PRESENCE_V2 | RB3 | [Sonnet] Presence v2: auction-aware footprint + 2y strip rebuild, six dimensions, multi-day sequences, Gemini micro tells (T1b NAV_FIX_POST_RMS_SWEEP, T3 KYLE_INVERSE with auction handling), DPC 3/5/6 fixes, weight-fit hook | RB_AUCTION_FIX, EGE_W3 | DONE |
| UI_GROUP_KEYBOARD | UI-QC | P1: make group member sorting and stock opening keyboard accessible | IMPECCABLE_AUDIT_20261103 | IN_PROGRESS |
| UI_IPO_CONTRAST | UI-QC | P1: fix IPO highlighted-row dry-volume text contrast | IMPECCABLE_AUDIT_20261103 | IN_PROGRESS |
| UI_MOBILE_MARKET_HERO | UI-QC | P1: reflow fixed-width MARKET hero without clipping market context | IMPECCABLE_AUDIT_20261103 | PARKED |
| GARCH_VOL_AXIS | AR | GARCH(1,1) conditional sigma per stock as a volatility-compression axis for VCP/Chhirag bases and a stop-buffer scaler (doc v2 sec 11.2); tested only as an axis | AR_R2_ALPHA_ENGINE | IN_PROGRESS |
| IMPECCABLE_AUDIT_20261103 | UI-QC | Terra Impeccable technical audit with parent screenshot and contrast verification | — | DONE |
| PE_VLM | PE-C | EOD neuro-symbolic chart audit: 3-pane cards, schema, 3-gate arbitration, counterparty gate | PE_TEACHERS | TODO |
| RB_UX_SPEC_V2 | RB1 | [Fable+Opus] UX spec v2: brutalist newsprint + Electric Blue kept, more interactive and attractive (motion, hover depth, hero visual per analytic), TONIGHT routine, kill list + wireframes + element manifest per screen | — | DONE |
| V01 | P0 | Make sizing fail closed on liquidity, lots, cash and settlement | — | DONE |
| AR_R3D_GAP_AXES | AR | Close NOT-COVERED teacher axes (weekly UP/DOWN base, base duration ratio, failed pivot cuts, warning_day_satmaps6), Sakata 1R/2R/3R ladder arms, IPO_EP tag, as-of GARCH(1,1) QML + stop-buffer variant | AR_R3C_TEACHER_EXITS_AXES | DONE |
| FUNNEL_GRADED | AR | De-rigidify the setups funnel: every hard gate emits a graded distance (z/percentile vs own normal); ranking by weighted sum; boolean gates kept only for fillability (liquidity, circuit, series). Behind a flag; A/B vs boolean funnel in forward paper | AR_R3_CHOP_STUDIES | IN_PROGRESS |
| PE_UI | PE-C | Surface router/phase, teacher:setup, intended state, mechanism, stage, IPO class, survival numbers in existing screens (no removals) | PE_STATE, PE_TEACHERS, PE_IPO | SUPERSEDED |
| PIT_NIFTY500_MEMBERSHIP | FEED | Point-in-time Nifty 500 membership feed (NSE Indices reconstitution releases back to 2018) + turnover-rank coverage proxy; REG30 prerequisite | — | PARKED |
| RB_UI_FOUNDATION | RB2 | [Sonnet UI + Haiku CSS] U1-U3: glossary + plain words (codes in hover, banned-code test), TONIGHT 4-step routine + EXPLORE grouping, 6-element row anatomy, interactive brutalist tokens | RB_UX_SPEC_V2, EGE_A | DONE |
| V02 | P0 | Wire effective-dated surveillance eligibility | — | DONE |
| P3_GRADED_FUNNEL_PRESENCE | UX | Product: graded funnel shadow A/B beside the boolean funnel (registry-driven UNTESTED kernels), avg_price in the daily store, DVWAP120 presence chip, strip context lines (P(holds), PC1 share), MBI/Landry/TLR context on MARKET | FUNNEL_GRADED, PRESENCE_DVWAP120, REGIME_TRANSITION_TABLE, PCA_ABSORPTION | PARKED |
| PE_SPRINTS | PE-C | Run sprints S1-S5 with tools/testlab/polykit (r5_run.main then r5_report.load_and_write); write design/research/PE_SPRINTS_S1_S5_2026-11-01.md and design/data/pe_forward_candidates.json | PE_TESTKIT, PE_REVIEW_FIXES | SUPERSEDED |
| RB_UI_WORKFLOW | RB3 | [Sonnet UI + Haiku CSS] Screen fine-tune waves F0-F2 (SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md): X1-X7 shared functions, K1-K7 plain-word chip kit, per-screen fine-tunes across TONIGHT, COMMAND, SETUPS, HOLDINGS, Stock Card (drawer), Focus mode + AA | RB_UI_FOUNDATION | DONE |
| REG30_ARCHIVE_EXTRACTOR | AR | Announcements archive backfill 2019-04 -> 2025-11 (metadata + PDF URL), regex/LLM extractor harness with strict JSON schema, dry run on the 2025-12+ slice (41,686 rows, 1,025 order-like) | PIT_NIFTY500_MEMBERSHIP | DONE |
| REG30_DRIFT_STUDY | AR | Regulation 30 order/contract disclosure-drift event study, ex-Nifty 500 (author spec AR_REG30_ORDER_DRIFT merged): PDF text for announcements (archive 2025-12+ now; FY2019+ needs an archive backfill), extractor JSON (event_class, is_binding_and_new, has_conditional_red_flags, order_value_cr, tax_inclusive_flag, execution_months, counterparty_tier, is_repeat_disclosure), dual shock = order/mcap and annualised order/T12M sales (execution_months floor 6), Day-0 by broadcast_ts (<15:30 -> t, entry t+1; else t+1, entry t+2), fillability booleans (high != low, close < upper circuit, tier turnover, size <= 5% of volume; t_fill in [t0+1, t0+5]), four arms: matched random / regex baseline / LLM pure drift / teacher-structure overlay (Chhirag 7 EP situations, Umang hidden EP), horizons +5/+10/+20/+30, BH-FDR, residual alpha vs Smallcap 250 + 6M momentum | AR_R3_CHOP_STUDIES | PARKED |
| UI_OHLC_KEYBOARD | UI-QC | P2: provide or verify an accessible equivalent for per-session OHLC chart inspection | IMPECCABLE_AUDIT_20261103 | TODO |
| UI_PE_DISCLOSURES | UI-QC | P2: expose teacher, exit and sizing explanations beyond title-only hover | IMPECCABLE_AUDIT_20261103 | IN_PROGRESS |
| UI_STARTUP_PROFILE | UI-QC | P2: measure startup and evaluate route splitting against the eager single bundle | IMPECCABLE_AUDIT_20261103 | TODO |
| V03 | P0 | Centralize current authorized risk policy and adverse-gap disclosure | — | DONE |
| PE_WRAPPERS_ASOF | PE-C | Make the 17 TagWrap + 6 ArchWrap teacher setups testable as-of (route a: re-run builder per session; b: daily archive forward-only; c: not testable now) | PE_TEACHERS | IN_PROGRESS |
| RB_UI_SCREENS | RB4 | [Sonnet UI + Haiku] Screen fine-tune waves F3-F8 (SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md): wire K3-K7 engine outputs across TODAY, RADAR, MAP, MARKET, EP, IPO, FLOW, LAB, COMMAND, TONIGHT, HOLDINGS, and drawer overlays (all 12 tabs kept) | RB_UI_WORKFLOW | SUPERSEDED |
| TR_CALL_AUDIT | TR | Track Record: reconcile saved-call provenance, fill rules and success-metric denominators | V06, V07 | IN_PROGRESS |
| V04 | P0 | Implement the approved professional desk shell with deterministic offline templates | V00B, V00C | DONE |
| OPERATOR_STATE_MARKOV | AR | Operator COLD/NEUTRAL/HOT state series from equity + last-5 trades (Wright W7.69) and its transition matrix; context only | POLY_READ_ENGINE | PARKED |
| PE_TEACHER_COVERAGE | PE-C | Raise teacher rule coverage (design/research/teachers/RULE_IMPLEMENTATION_MAP.md, generated by web/tools/teachers/rule_map.py) by implementing NOT_YET rules as grade checks in web/tools/teachers/grade.py | PE_REVIEW_FIXES | IN_PROGRESS |
| RB_UI_LAB_EVIDENCE | RB4 | [Sonnet] LAB evidence pages with provenance: studies, dials funnel, lane ledgers, FDR table; every number traced to a saved file by a second reader | RB_UI_FOUNDATION, RB_LANES | TODO |
| TR_REVIEW | TR | Restore integrated desktop Track Record review of recent calls and outcomes | TR_CALL_AUDIT, RB_UI_FOUNDATION | IN_PROGRESS |
| EP_HORIZON_LADDER | PE-C | EP/dEP outcome study by horizon D1/D3/D5/D10/D20 (+D60 as drift) from FILLABLE entries (day-2 open; buy-stop above day-1 high), MFE before a day-1-low break, share reaching +2 ADR before the stop, split by router state x gap bucket x shape; EP card shows the ladder instead of one 20-day dot | PE_STATE | DONE |
| RB_OPS | RB4 | [Haiku + Sonnet] Nightly pipeline & ops safety: dependency order (fno_symbols, surveillance, auction flags, 2y footprint strips, structure, lanes, decisions, ledgers), 2027 nse_holidays.json fix, freshness/stale states | RB_LANES | TODO |
| TR_WEAKNESS_DIAGNOSTICS | TR | Diagnose data, selection, entry, fill, follow-through and exit weaknesses from saved calls | TR_CALL_AUDIT, V07 | IN_PROGRESS |
| IPO_OUTCOME_STUDY | PE-C | IPO-base outcome study, same design as EP_HORIZON_LADDER: per Chhirag class x listing-age bucket x router state; fillable entries at base breakout / initial-high breakout; horizons D3/D5/D10/D20/D40; MFE; share reaching +2 ADR before the base low; IPO screen card "what usually happens after this base" | PE_IPO, PE_STATE | DONE |
| RB_FINAL_AUDIT | RB5 | [Opus + Fable] Final audits: engine (data truth, no look-ahead, fills), AI (calibration, leakage, honesty), tool (nightly run end-to-end), usability + UX (screenshots every tab, first-time-user walk, ADHD load) | RB_OPS, RB_UI_LAB_EVIDENCE, RB_PRESENCE_V2, RB_DIALS_C, RB_ROUTER_REPL, IMPECCABLE_RECHECK, TR_CALL_AUDIT, TR_REVIEW, TR_WEAKNESS_DIAGNOSTICS, TR_PATCH_VALIDATION | TODO |
| TR_PATCH_VALIDATION | TR | Validate proposed weakness repairs against frozen baseline and later-session or forward-paper evidence | TR_WEAKNESS_DIAGNOSTICS, V07 | IN_PROGRESS |
| YOUNG_IPO_BLINDSPOTS | PE-C | Make SatMaps see IPOs in their first 20 sessions: post-listing volume baseline, no-SMA20 near-pivot path, IPO_INITIAL lane for early-breakout classes, capacity from since-listing turnover, young-listings footprint strip + sector map | PE_IPO, PE_STATE | TODO |
| IMPECCABLE_RECHECK | UI-QC | Delta audit and parent screenshot acceptance after UI repairs and study integration | TR_REVIEW, TR_WEAKNESS_DIAGNOSTICS, UI_IPO_CONTRAST, UI_GROUP_KEYBOARD, UI_OHLC_KEYBOARD, UI_PE_DISCLOSURES, UI_STARTUP_PROFILE, EP_HORIZON_LADDER, IPO_OUTCOME_STUDY | TODO |
| PE_FORWARD_PAPER | PE-C | Freeze PROMISING-IN-STATE triples from design/data/pe_forward_candidates.json as forward-paper lanes, score nightly, show on LAB | — | SUPERSEDED |
| V05 | P1 | Prove historical replay and availability-time joins | V00D | DONE |
| PRESENTATION_ADAPTER | POST-CORE | Desk v2: independent presentation store + audited adapters + deterministic v2 builder | — | DONE |
| V06 | P1 | Build hypothetical execution and outcome simulator fixtures | V05 | DONE |
| V07 | P1 | Create frozen experiment ledger and promotion state machine | V05, V06 | DONE |
| V2_INTERFACES | POST-CORE | Freeze Desk v2 interfaces: store API, view-model shape, file-ownership map | PRESENTATION_ADAPTER | DONE |
| EOD_SHELL_SOURCE_STRIP | POST-CORE | Desk v2: shell + source strip + one-line regime context + next-action prompt | V2_INTERFACES | DONE |
| HEAT_FLAT_HERO | POST-CORE | Desk v2: flat heat hero (tiles, lenses, fixed colourScale metadata, coverage) | V2_INTERFACES | DONE |
| CANDIDATE_WORKSPACE | POST-CORE | Desk v2: candidate workspace - chart, evidence rail, coach, W/A/S, inspector | V2_INTERFACES | DONE |
| EOD_THEME_HERO | POST-CORE | Desk v2: one complete EOD session - Themes heat hero -> constituent -> candidate workspace -> W/A/S | EOD_SHELL_SOURCE_STRIP, HEAT_FLAT_HERO, CANDIDATE_WORKSPACE | DONE |
| SELECTION_FABRIC | POST-CORE | Desk v2: shared selection fabric (symbol/theme/compare) with hidden-selection disclosure | EOD_THEME_HERO | DONE |
| ANALYTICS_REDUCERS | POST-CORE | Desk v2: descriptive analytics reducers (pure) per SPEC table + proposed detectors config | SELECTION_FABRIC | DONE |
| QUADRANT_SEMANTICS | POST-CORE | Desk v2: raw tightness/activity quadrant (x reversed raw RMV, y continuous rvol20, unplaced list) | SELECTION_FABRIC | DONE |
| THEME_HEAT_SEMANTICS | POST-CORE | Desk v2: theme heat semantics - descriptive reducers, fixed scale, proposed detectors (display-only) | SELECTION_FABRIC, ANALYTICS_REDUCERS | SUPERSEDED |
| V08 | P2 | Specify and evaluate COIL evidence | V00D, V07 | DONE |
| MONITOR_VIEW | POST-CORE | Desk v2: Live Monitor (observe predeclared plans only) | SELECTION_FABRIC | SUPERSEDED |
| V09 | P2 | Specify and evaluate activity and distribution evidence | V00D, V07 | DONE |
| REVIEW_JOURNAL_LIBRARY | POST-CORE | Desk v2: Weekend Review + Journal + Library (search-first, cited) | SELECTION_FABRIC | SUPERSEDED |
| V10 | P2 | Specify and evaluate thrust and base structure | V00D, V07 | DONE |
| PRACTICE_PIT_BUNDLE | POST-CORE | Practice: declared PIT bundle from frozen stores + no-leak verifier | — | DONE |
| V11 | P2 | Run frozen H1-H7 evaluation with conditional H6 | V08, V09, V10 | DONE |
| PRACTICE_VIEW | POST-CORE | Desk v2: Practice session (blind PIT -> W/A/S -> labelled reveal + process rubric) | SELECTION_FABRIC, PRACTICE_PIT_BUNDLE | SUPERSEDED |
| PRACTICE_PIT | POST-CORE | Desk v2: Practice apprenticeship on a declared PIT bundle + Career process exercises (no lockouts) | PRACTICE_VIEW | SUPERSEDED |
| HUMAN_USABILITY | POST-CORE | Desk v2: human usability protocol (V00E matched-session) - artifact/human status recorded separately | PRACTICE_PIT | SUPERSEDED |
| V12 | P3 | Build EOD Desk with honest cohort and no-trade states | V00B, V00C, V00D, V00E | DONE |
| V13 | P3 | Build candidate rows: eligibility and evidence without personal-money claims | V12, V00E | DONE |
| V14 | P3 | Build theme and regime context with an accessible Quadrant | V00A, V00B, V00C, V11, V12, V00E | DONE |
| V15 | P3 | Build Plan Dossier, simulated lifecycle, journal and Replay / AAR | V04, V11, V00E | SUPERSEDED |
| V16 | P3 | Build Replay / AAR, blind runs and pre-outcome decision controls | V05, V12, V14, V15, V00E | DONE |
| V17 | P4 | Render provenance-correct chart events and historical bases | V05, V15 | DONE |
| V18 | P4 | Render accessible RMV and activity histories | V08, V09, V15 | DONE |
| V19 | P4 | Pass accessibility, interaction performance and timed-correctness gates | V12, V13, V14, V15, V16, V17, V18, V20, V25, V26 | DONE |
| V20 | P4 | Unify professional modes, disclosure and production approval rendering | V13, V14, V15, V25 | DONE |
| V24 | POST-CORE | Optionally prototype the off-by-default career progression overlay | V23 | PARKED |
| V25 | P4 | Build declared-plan Live Monitor with offline fixture and unavailable states | V00D, V15, V00E | SUPERSEDED |
| V26 | P4 | Verify the release-blocking core honest-state matrix | V00E, V15, V20, V25 | DONE |
| V21 | P5 | Run earnings dual-tag observation before any flip | V05, V07 | DONE |
| V23 | P5 | Prove professional-core release closure, migration, offline parity and rollback | V00D, V04, V05, V06, V07, V12, V13, V14, V15, V16, V17, V18, V19, V20, V25, V00E, V26 | DONE |
| V22 | P5 | Cut over only after the professional-core release gate | V23 | DONE |
| V27 | POST-CORE | Expand post-core honest-state scenarios beyond the release matrix | V23, V26 | DONE |
| V28 | POST-CORE | Add the GURU FILE cited-tips layer (vault concepts + ingested transcripts; display-only) | V22 | DONE |
| V29 | POST-CORE | Build the intraday trigger lane: Strong Start / Busted / Spot Burst rule engine (offline fixtures first) | V22 | SUPERSEDED |
| V30 | POST-CORE | Add the extension-risk lens (AVWAP/EMA21 stretch in ADRs; display + exit-side first, rank only after promotion) | V22 | DONE |
| V31 | POST-CORE | NUANCE + SIGNAL LAYER: the vault tips compile into deterministic signals that refine selection and management | V28, V30 | SUPERSEDED |
| PE_LOCAL_HARNESS | POST-CORE | Local neuro-symbolic harness (doc v2 sec 10): read-only tools over regime/candidates/risk for a local OpenAI-compatible model; EOD exploratory 18:00-21:30 only; veto/downgrade only. DEFERRED until a lane is PROMISING live. First unpark use = Reg 30 PDF extraction (REG30_DRIFT_STUDY), not chart audit | POLY_READ_ENGINE | PARKED |
| V90 | PARKED | Owner activation: nightly vision-chain fresh reads | — | PARKED |
| V91 | PARKED | Owner policy: new cash/leverage, regime multiplier or risk defaults | — | PARKED |
| V92 | TERMINAL | Legacy Band-1 multiplier proposal | — | SUPERSEDED |
| V93 | PARKED | Upstream intimation route for EP_AHEAD | — | PARKED |
| V94 | PARKED | Owner-approved deeper filings history backfill | — | PARKED |
| V95 | PARKED | Live Fyers and premarket/intraday scope | — | PARKED |
| V96 | PARKED | Owner policy: game-mechanics constants and data sources | — | PARKED |
| PRESENCE_ENGINE | P1 | Presence lane: footprint-first T-1 signature rank of the whole universe (presence.py, presence.json, 26-Oct replay fixtures) | — | DONE |
| PRESENCE_HINDCAST | P1 | Nightly hindcast + archive of ranked Presence rows and exclusions; PRESENCE_HIT/MISS/FALSE; INTRADAY vs OVERNIGHT filing split; refresh_all wiring | PRESENCE_ENGINE | DONE |
| PRESENCE_UI_W1 | P1 | COMMAND revamp wave 1: Presence panel, attention grammar (blue = ACT only), kills, one breadth number | PRESENCE_ENGINE, PRESENCE_HINDCAST | DONE |
| PRESENCE_WEIGHT_FIT | P2 | Dynamic signal contract D4-D5: fit Presence weights/thresholds from the live hindcast every 20 sessions; auto-demote decaying cells | PRESENCE_HINDCAST | TODO |
| CHOP_BACKTEST_PHASE1 | P1 | Candidate-setup discovery study, 12 families from the owner docs, last 250 sessions, fillable entries, control-matched lift | — | DONE |
| DISCOVERY_REASONER | P3 | Discovery-and-comparison reasoning layer over the Presence pool (DECISION_ENGINE.md section 2-4): dossiers, recruit outside READY/WATCH, countercase, published decision contract | PRESENCE_WEIGHT_FIT, CHOP_BACKTEST_PHASE1, EGE_A, EGE_W7 | TODO |
| EGE_W0 | P2 | Profiles (BAL/HIGH/ULTRA) + lane-keyed ledger + registry byCell; delete hardcoded risk copies | — | DONE |
| EGE_W1 | P2 | Official flow feeds wave 1: results backfill Dec-25..Jun-26, short-selling leg, shareholding, pledge, SAST | — | DONE |
| EGE_W2 | P2 | Flow & microstructure feeds wave 2: AMC portfolios, NSDL FPI, participant OI, FII/DII, SLB, F&O ban/MWPL, IPO subscription, index events + daily NSE price-band feed + corporate-action ex-date feed + fno_symbols.json nightly refresh + surveillance age/ASM-1 check | EGE_W1 | IN_PROGRESS |
| EGE_W3 | P2 | structure.py classics + micro-burst tells T1-T5 + flow.py scores, all UNTESTED + Gemini §C (EMA50 determination zone, break-retest, MTF ladder) + BO100 detectors (hammer/engulf/gap/MA bounce/ma_reclaim_after_failed_bo) + QES Part 6 factors | EGE_A, EGE_W1 | DONE |
| EGE_W4 | P2 | SMC detectors (CHoCH, OB, FVG, sweep alias) + volprofile.py | EGE_W3 | SUPERSEDED |
| EGE_W5 | P2 | Phase 2 catalyst study: EP/dEP/PEAD re-run on 4,218 backfilled earnings events, DPC 6 (§5.2 day-1 burst -> EP) fix, and Fable §6 #8 event-aware position rule ('APOLLO case') | EGE_W3, EGE_W5A | DONE |
| EGE_W6 | P2 | lanes.py + shadow ledgers + COMMAND/drawer/LAB UI | EGE_W0, EGE_W5 | SUPERSEDED |
| EGE_W7 | P2 | portfolio_sim + allocator risk controls: BAL/HIGH/ULTRA profiles, correlated-cluster caps, one-exposure-per-stock across lanes, overnight event-gap limits, and account-cash binding constraint (no Kelly from CI-low) | RB_LANES | DONE |
| EGE_W8 | P2 | ML meta-labelling, ranker only | EGE_W7 | SUPERSEDED |
| EGE_W9 | P2 | Dhan intraday: minute backfill, ORB, VWAP reclaim, final-hour accumulation; + intraday teacher rules: Chhirag 2-at-2 (<= 2% range at 14:00), Manas Strong Start / Busted (first 15 min), Reg 30 t+1 open fills | EGE_W1 | TODO |
| EGE_A | P2 | Decision record + lifecycle/maturity states + Interesting/Actionable/Suitable + dispositions; all surfaces read it; UX U1-U3 | EGE_W0 | DONE |
| EGE_W5A | P2 | WASHOUT re-run with trade-through fills, same-bar stop rule, date+stock clustering, absolute net R, QS Model A axes, X_EMA50 exit | EGE_W0 | DONE |
| EGE_D | P2 | Investigator (DISCOVERY_REASONER): dossiers, filings diff, peers, charts, countercase, recruit outside READY/WATCH | EGE_A, EGE_W7 | SUPERSEDED |
| EGE_F | P2 | Expansion: SMC axes (labelled estimates), economic links, ownership-conditioned entries, SEBI masked FPI data, ML three-outcome models | DISCOVERY_REASONER | TODO |
| MASTER_REBUILD_PLAN | P2 | Master rebuild plan: single controlling plan consolidating EGE v2, Presence, UI/UX, research and proof (2026-10-31) | — | DONE |
<!-- BOARD:END -->

## Acceptance

### V00A — Validate the professional desk visual system and measurable baseline

- V00A conforms to V00E and the V00F baseline contract before it can claim approval. Its single canonical store drives pure renderers for the five linked screens.
- WATCH / ACT / SKIP on W / A / S are the sole visible commands. SKIP requires a reason; ACT stores planType DIRECT or CONDITIONAL, and Stance is contextual. Legacy records migrate without visible alternative commands.
- A keyboard-complete simulated historical session follows BRIEF, DECIDE, REVEAL and REVIEW, every-card Watch / Act / Skip or skip-remaining/no-trade, fixture-labelled reveal, journal inspection and clean restart.
- Next-session reveal names fixture, MODELED, ACTUAL or UNAVAILABLE evidence. Daily OHLC alone is never labelled an actual fill.
- Supply and heat render UNAVAILABLE with a reason and no cap/default. Hypothetical normalized-R decisions are training records, never personal-account assets, broker orders or claimed fills.
- Live Monitor displays only predeclared plan monitoring; an unapproved source produces an explicit UNAVAILABLE state and never an invented intraday signal or order action.
- DOM carries controls, cards, journals and accessible text; SVG carries optional contextual links, comparisons and turn dial; Canvas is decorative only. Reduced motion preserves every analytical state and interaction without urgency, casino effects or perpetual motion.
- The benchmark uses warmed-up repeated input/frame samples with percentile budgets and retains maximum frame time as a diagnostic only.

### V00F — Freeze professional desk experience and risk-matched whitebox baseline

- The EOD Desk baseline makes its sole primary action, WATCH / ACT / SKIP, recognizable within three seconds for the target working-professional user; this is measured before other working surfaces multiply.
- Style, screen, component and asset contracts describe a calm institutional desk. The risk-matched whitebox loop exposes inputs, data state, rules, counterevidence, invalidation and provenance before any outcome reveal.
- The baseline follows the documented source-to-QA pipeline: Source analysis, Concept, World/system design, risk-matched whitebox loop, Art direction, Production and QA. It uses the feature matrix, graph and historical-session corpus as its source bible.
- The PolyForm Noncommercial game-design-skills-bundle contributes audit concepts only; no code, text or assets are copied. The MIT repositories inform contracts and workflow only.

### AR_R0_REGIME_2010 — Regime history 2010-2026: index backfill (merge-safe), as-of router extended back, equal-weight breadth regime lens

- router+breadth coverage per year 2011-2026; known episodes read right; no-look-ahead + merge-only tests green; existing rows (incl. 2026-11-04 persisted) unchanged

### CLOUD_BACKTEST_REPO — Cloud backtest repo: R3/R3c studies run off-laptop (private repo + chunked workers)

- Cloud run of the 2022 golden year reproduces the laptop table (A1d -0.351R n 10,508; A5a -0.192R n 98; A5c -0.251R n 115) before any other year is trusted; chunked per symbol-year; invariants + LLM trade audit; no secrets in the repo; owner approved the data copy.

### CLOUD_NATIVE_DAILY_PAYLOADS — Cloud-native daily payloads from the NSE daily file alone (market, movers, groups, buyers, listings, data_dates) beside the nightly files, never replacing them

- cloud_market / cloud_movers / cloud_groups / cloud_buyers / cloud_listings / data_dates.json written for the latest session using daily files up to that session only; definitions imported from the audited cores, never re-typed
- Tests (web/tools/test_build_cloud_daily.py) green; independent audit before any screen reads them
- A cloud_sync.py step added by the owner of that file; the screens that read them say so with the file's own date

### DAILY_DATA_STUDIES_REPORT — One report of every study on the daily data, 12 to 22 Nov 2026 (owner request)

- Every study from 12 Nov has a block with question, data, scoring, result, limits, corrections and files; counts in the short answer equal the master table.

### DAILY_PATTERNS — Daily patterns: accumulation, liquidity building, trend forming and surges noticed every evening, each with a measured confidence

- registration committed before any run; one definition for study and nightly list; grades by the pre-set rule; the nightly list in the evening chain and on Tonight's read with every number checked against its files; the evening report carries it

### EDGE_F_EXECUTION_AUDIT — Slow monthly rule: registered audit of sales booked at a stale price

- registration committed before the run; copy check to the rupee; count, parity run and same-terms random controls reported; after-the-run checks labelled

### EDGE_HUNT_A — Edge hunt A: is the leader portfolio a repeatable way to make money (ten starts, 15 variants, random controls, big winners, gate, leaks, unseen stretch)

- registered before the run; audited accounts reproduced exactly; independent audit recorded

### EDGE_HUNT_C — Edge hunt C: a high-win-rate rule (dip x trend filter x exit, 18 cells) and the leader rule on stocks trading Rs 0.5-5 crore a day

- registered before the run; account engine reproduces edge hunt A's audited account exactly (test)

### EDGE_HUNT_D — Edge hunt D: bonus / split price loader, core-hold exits, no-chase entries, reason reader v0

- registered before the run; engine reproduces edge hunt A's account on the baseline (test); paper ledgers untouched

### EDGE_HUNT_F — Slow momentum portfolio (edge hunt F) and its robustness sweep (F2): the strongest 15 liquid stocks, changed monthly, 2011-2026

- registrations committed before the runs; five pre-set conditions read as written; stitching, extreme-move removal and a second-route calculation checked; one-change versions and both halves of the history read against a pre-set margin

### EDGE_HUNT_F3 — Edge hunt F3: the slow strength rule after Indian tax, itemised small-account costs and symbol continuity

- Registered bars read; F reproduced with all changes off; tax ledger tested and hand-checked.

### EDGE_HUNT_H — Can the momentum rule's 55% fall be softened? (edge hunt H): seven fixed softeners against plain dilution with cash, 2011-2026

- registration committed before the run; four pre-set tests read as written; the overlay at 100% reproduces the rule; a second-route calculation and nearby settings reported

### EDGE_HUNT_J — Edge hunt J: results filings, named institutional and promoter buying, and the accumulation footprint, from the first achievable open

- registered before the run; frozen pattern definitions; design and holdout periods; plain control (the average liquid stock at the same open); the one pass recomputed by a second route

### EDGE_HUNT_LONG — The long-history test: every candidate on 11 unseen 15-month windows, 2011-2025; new listings (edge hunt E)

- registrations committed before any old price was loaded; harness reproduces edge hunt D on the seen window; pre-set reading rules applied as written

### EDGE_HUNT_O — Edge hunt O: a model free to combine liquidity, gaps, footprints, strength, group and market situation, scored on unseen years; with the situation map

- registered scoring; trained on earlier years only; compared with plain strength and with any stock; the model's own situations reported in plain words; standing method: new ideas enter as measures and are read by situation, never as a lone averaged pass/fail

### EDGE_HUNT_P — Edge hunt P: O2's market-state lead and the combination model on an older decade (2011-2020)

- Both registered readings reported with what could and could not be scored.

### EDGE_HUNT_Q — Edge hunt Q: the tells before a short burst (2 to 5 sessions)

- Both registered readings reported for the four outcomes; tells labelled leads.

### EDGE_HUNT_R — Edge hunt R: the TradingView ML composite indicator and the X-post checklists on NSE daily data

- Both parts run as registered; readings reported word for word; second-route checks listed.

### FINDINGS_ON_SCREENS — Study findings printed on the clean screens (62 findings: evidence lines on the screens, full text on LAB)

- web/tools/build_findings.py -> web/public/data/findings.json (cloud_sync step 12); evidence lines carry the finding's numbers, verdict and window exactly (e.g. verify_ep_clean / verify_ipo_clean study-finding checks, re-run 15 Nov: PASS); independent audit (TASKS.md:43-50 @287046b)

### INTRADAY_GATE — Intraday execution gate on the evening shortlist (owner's spec, adapted): offline Phase 1 built; live Phase 2 local

- Phase 1: engine, replay adapter, shortlist, three-arm ledger and tests (done). Phase 2: live Dhan adapter on the owner's machine, registration md5 frozen before live Day 1. Phase 3: read at 100 closed non-overlapping trades over 60+ days.

### LAB_WHO_WHY_CARD — LAB card for edge hunt J, and one calibration sentence on the patterns card

- every number read from edge_hunt_j.json through findings.json; each test shown with its evidence word; the patterns card says the footprint showed more often before a named institutional deal and, in the same sentence, that following those deals did not beat the average stock; verifiers updated with changes stated

### LAYMAN_DESIGN_V3 — Layman design v3: the gallery and steps screens built to design/LAYMAN_DESIGN_V3_2026-11-16.md

- the design's own "Done means" paragraph (design/LAYMAN_DESIGN_V3_2026-11-16.md)

### NAV_FIVE_PAGES — Five-page navigation (spec section 14) holding the thirteen screens, nothing removed

- Five top-level pages; every one of the 13 screens reachable inside them; no datapoint lost (inventory diff; absorbs UX_OVERHAUL_2026_11's datapoint-inventory rule)
- Deep links and the back button work; old hashes still resolve
- One timed owner-task walk recorded (absorbs HUMAN_USABILITY)
- Open owner calls carried from TASKS.md:302 @287046b: retire the classic look and its switch; whether the local RADAR v2 replaces this RADAR; the one-screen / 180-word rules for the clean look

### PAPER_ACCOUNTS — Paper accounts: four Rs 1,50,000 forward accounts (three leader accounts, leaders on a dip) with tonight's orders on the screens; results-gap lane registered

- registered before the first forward row, fingerprinted; ledger loop equals the study engine on every run; final rows never change (grow-the-store test)
- tonight's orders, account value against holding every stock, and trade results drawn on Tonight's read and PROOF > Forward paper; every number equals the files (verify_accounts_clean)
- scored every evening by web/tools/cloud_sync.py

### PAPER_MOMENTUM — Ninth paper account MOMENTUM_15: edge hunt F's rule run forward, with its own card on the accounts screens

- registration committed before any forward row; the script's run equals an independent month-by-month replay; store growth changes no past row; the card's numbers equal the file (tools/ux_overhaul/verify_accounts_clean.cjs)

### PAYLOAD_FRESHNESS_CLOUD — Rebuild in the cloud the 8 Nov local payloads that need only the daily price files (class B: member_history, rs_quality, kalman, footprint/, features, cluster_radar, alerts), with parity checks

- web/tools/cloud_build.py runs the unedited nightly builders into a scratch folder only (refuses web/public/data)
- 8 Nov parity documented leaf by leaf before any file is promoted; promotion only after an independent audit
- Promoted files appear on screens only with their own data date beside them (PER_CARD_DATA_DATES)
- One cloud_sync.py step (cloud_build_fresh.py) added by the owner of that file (step 13 per the 15 Nov audit entry)

### PER_CARD_DATA_DATES — Per-card data dates: every card prints the date of the file it reads; stale inputs named, amber when behind the masthead date

- Each card's date comes from its payload (_meta.as_of / data_dates.json), never from the session clock
- _meta.inputs_stale names stale parts; a card older than the masthead date shows it in amber words, not colour alone
- Verified on all 13 screens at 1600 (verifier + captures)

### PE_STATE — Market-state vector + 2-state router (EXPANDING/CHOPPY), phases, breadth thrust, rotation, VIX, FII/DII streaks, expiry/results flags, correlation, Hurst+ADF secondary

- market_state.json nightly, no look-ahead test, both 21-EMA variants, post-flush reclaim tested on fixtures

### PLAN_ROOM_AND_MAX_FILL — Plan step: nearest earlier high above the buy price, room to it in units of risk, and the highest fill that still leaves twice the risk; a gap past it is logged as no fill

- levels drawn on the candle chart from step_bars.json and recomputed by the verifier; descriptive, labelled untested until a registered test says otherwise; no instruction to trade

### POLY_READ_ENGINE — Polymorphic read: market state, one playbook per stock, audited evidence and plan levels, built every cloud evening

- web/tools/poly_core.py + build_poly_read.py -> web/public/data/poly_read.json (983 rows, session 2026-11-13; cloud_sync step 11); no-look-ahead replay check; independent audit (TASKS.md:103-112 @287046b)

### POLY_READ_SCREEN — Tonight's read screen: headline, market block, the board (playbooks x states), what to do tonight

- Every number is poly_read.json's own (tools/ux_overhaul/verify_read_clean.cjs green)
- 3-second gate: tonight's state and playbook visible above the fold at 1600
- Owner-visible on the default route; light and dark captures

### RANGES_RESPECT_NEIGHBOURS — Re-read the earlier studies' positive findings with ranges that respect neighbouring evenings (block bootstrap)

- Leader tail lift, footprint-before-named-deal lift, promoter-purchase result and edge hunts P and Q each carry a block-bootstrap range beside the reported one; any reading that changes is corrected in its report, TASKS.md and on screen.

### RB_GEMINI_LEDGER — [Haiku] Implementation-status ledger for every item in QUANT_EDGE_UPGRADE_SPEC, EDGE_ENGINE_RESEARCH_DESIGN, POLYMORPHIC_AI_STUDY and EGE §C Gemini additions: BUILT / PARTIAL / MISSING / TESTED-result, each mapped to a node

- every item has a row with file:line evidence; counts in = out; MISSING items attached to a node

### RECENT_IPO_EARNINGS_CHECK — Recent IPO bases and earnings plays: what happened, case by case (owner question 22 Nov 2026)

- A case-by-case description with counts, tails and the market's state for the last few weeks, Q3 + Nov and January to June 2026; what is not covered is stated.

### SPECIAL_SESSION_HANDLING — Special sessions (Muhurat, Saturday/DR sessions): prices count, volume normals skip them, screens say so

- special_sessions.json calendar; every volume/turnover/range window in panel, footprint, features, build_* and teachers skips special-session bars (synthetic test per family); TRADED_CLOCK skips them; freshness carries the flag; HonestyLine and phase ticks show it on screen; the 8 Nov 2026 row ingested without changing any 20-session normal.

### STUDY_ASYM_MAP — Asymmetry map: every setup in units of its own risk (R), measured zero line, base rates, data-driven fund screen, portfolio stress; three leader forward lanes (13 Nov)

- design/data/asym_map.json (487 rows) and the report sections; asym_core tests pass; independent audit recorded (TASKS.md:234-285 @287046b)
- paper_ledger_asym.py lanes LEADER_95 / MOTION_20 / NEARHIGH_95 frozen from the 13 Nov close with universe fingerprint and read rule

### STUDY_COMBINED_FACTORS — Combined-factor study: stage, history of big moves, presence, ADR, base, right side, contraction; 43 pools tiered; combo_pool nightly

- 43 pools fixed in advance and tiered by the pre-written rule; web/public/data/combo_pool.json built every cloud evening; independent audit (TASKS.md:140 @287046b)

### STUDY_EXPLOSION_SIGNS — Upper-circuit precursor study: what explosive days showed the evening before; explosion_watch nightly

- Study report + design/data/explosion_signs.json; web/public/data/explosion_watch.json built every cloud evening (cloud_sync step build_explosion_watch.py); independent audit, two passes (TASKS.md:197 @287046b)

### STUDY_FOLLOWUP_A1_A3 — Follow-up tests A1-A3 (pre-registered, exploratory) and the who-is-buying forward lanes (PI, PS_FII); local 2010 runner written

- Registration md5 checked before the run; every result EXPLORATORY; paper_ledger_who.py lanes frozen with fingerprint and read rule; tools/research/run_local_2010.py fails closed (test 5/5); independent audit (TASKS.md:90-102 @287046b)

### STUDY_RIDE_THE_WAVE — Ride the wave: 96 management recipes x 6 volatile pools (pre-registered, exploratory) and its six forward lanes with the finality guard

- 576 cells; BH q <= 0.10: 0; registered support rule: 0; no recipe called an edge (RIDE_THE_WAVE_2026-11-14.md:15); independent audit (TASKS.md:61-73 @287046b)
- paper_ledger_wave.py: six lanes frozen before any signal, read rule in file and JSON, finality guard (fingerprint fecb515537d23480); in cloud_sync step 8; independent audits (TASKS.md:13-18, 34-42, 51-60 @287046b)

### TIER_CORRECTION_MOTION_20 — Dated tier correction: MOTION_20 (in motion, up 20%+ in 5 sessions) EDGE -> LEAD after the first-entry check; no setup is called "made money"

- Correction layer generated from the audited check (web/tools/build_tier_corrections.py -> design/data/tier_corrections.json, 125 figures by key path; absent file = no change, unknown row id or stale original tier = hard error; test 168 checks)
- Engine (poly_read.json), board (asym_board.json), findings (findings.json), LAB, Tonight's read, DESK and the consolidated report carry the corrected tier with the original kept and dated
- Original study files untouched (md5 = HEAD); forward lanes unchanged (paper_ledger_asym.py frozen; MOTION_20 lane is now the test)

### UI_STEP_CANDLES — Step screens: one stock is drawn as daily candles with volume and the 10-, 20- and 50-day averages, never a closing line (owner, 20 Nov)

- Step 3 small charts and Step 4 hero and close-up draw candles from step_bars.json with volume; averages 10, 20, 50 on the plan chart; candle count, dates and last-day figures equal the file; a closing line only when a stock has no candles, said on the face

### UX_OVERHAUL_2026_11 — UI/UX overhaul for a beginner trader: every datapoint kept, re-visualized; verdict words on screens, evidence on hover/LAB

- Per screen: one 1600x1000 viewport answers the question in a plain sentence + one hero visual; every pre-overhaul datapoint reachable on the same screen (drawer/hover) per DATAPOINT_INVENTORY ledger (zero 'missing'); zero ledger strings in body text outside LAB; zero NEW/CLASSIC toggles outside LAB; every analytic has a one-line plain meaning + a visual before its number; screenshot vs wireframe element-for-element; blue only on ACT; owner sign-off per screen.

### UX_P0_DATA_TRUTH — UX-P0 data truth: lane rows without entry/stop (EP 74/141, WASHOUT 9/19 unresolvable), lanes freeze despite later nightly failures, 'need EXPANDING while EXPANDING' bug, IPO 'Expired' (H4), LAB failure source

- 0 unresolvable rows in a fresh 2026-11-04 dry-run freeze; decisions written even when export fails; tests green; screenshots of TONIGHT/IPO/LAB

### V00B — Freeze professional working-surface routes, disclosure tiers and state model

- The working surfaces are EOD Desk (Tonight), Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR. Each route declares its dominant task, T0 / T1 / T2 disclosure and available / unavailable state; no dense map-first route is required.
- Build and validate the EOD Desk baseline before multiplying working surfaces. Its main Watch / Act / Skip action is recognizable within three seconds, with calm professional terminology.
- Focus order, drawer/page behavior, focus return, direct-link behavior, persistence, and empty/loading/error/unavailable/no-trade states are specified for every route.
- workflowPhase is BRIEF, DECIDE, REVEAL and REVIEW with explicit acknowledgement. Card lifecycle, reviewState and append-only Watch / Act / Skip records are canonical state, not rendering details.
- The six pillars and disclosed candidate-family overlap organise evidence. Composites remain unavailable until calibrated and approved; raw evidence, provenance and safety state remain available at T2.

### V3_DATA_PAYLOADS — Data behind the v3 design's pictures: outcome_shapes.json (dot pile, path fan) and group_history.json (rank race, dot rows, rotation quarters, market map, peer row)

- outcome shapes per the engine's ten kinds of setup, routed as-of each evening, reproduce the audited study figures on the studies' loader and are stable night to night
- group history's latest week equals cloud_groups.json; weekly returns, ranks and rotation recomputed by plain loops; no look-ahead on cut stores
- descriptive only; both files byte-stable and under 1.5 MB; evening steps in web/tools/cloud_sync.py

### WHO_ENGINE_CALIBRATED — Who is buying: named events (bulk and block deals, insider and promoter filings, quarterly holdings, FII/DII and FPI flows) as the truth, the daily-file footprints graded against them, every reading shown with its measured hit rate

- three layers kept apart on screen: named (a fact with its filing date), inferred from the daily file (with the share of past cases a named buyer later confirmed), market flow (an axis, never a gate); each inferred sign registered and graded before it is shown as more than a description
- every named field says "source stale" when its feed is behind the price date and "no qualifying disclosure found" when the feed is current and empty

### WHO_FPI_TRADEWISE — Foreign investors' trade-by-trade record by stock (SEBI, six-month lag) as the truth to grade the daily-file footprints against, 2010 onward

- files fetched on the local machine or with the owner's explicit yes for the cloud; purchases less sales per stock per day, amendments handled; each footprint's hit rate against actual net foreign buying, registered before the run; unknown stays missing

### WHO_PROMOTER_LANE — Forward paper lane: promoter market purchase filed, bought at the first open after the filing, held 20 sessions, against the average liquid stock

- rule frozen exactly as tested (entry, 20 sessions, 0.40% cost, a stock counts again after 20 sessions, liquid universe); fingerprinted; read at 150 finished trades, early stop at 60 only if clearly below zero; shown on the forward-paper page with its count toward the read; no order placed

### AR_R2_ALPHA_ENGINE — Alpha engine tools/research/alpha: as-of panel (RS, linearity, tightness, VDU, EP, IPO), tail-aware trade sim, portfolio sim, random twins, walk-forward grid

- 5 sim fixtures + no-look-ahead + portfolio tests green; smoke run 2011-2026 vs random twin reported as SMOKE

### BUYERS_SCREEN_BASE_RATE — Buyer screen: say how common each sign is, lead with stocks carrying several

- the card states how many of the universe show at least one sign tonight; ordering by number of signs; no screen, panel or figure removed; verifier recomputes the counts

### CARD_UP_DOWN_BASE_LABEL — UP_BASE / DOWN_BASE label on the stock card weekly pane, emitted by AR_R3D and shown in the UI

- The stock card weekly pane shows the UP_BASE or DOWN_BASE label from the structure payload, verified on the stock card screen.

### COMBO_FORWARD_LANE — Forward paper lane: the combination model's 20 a night against the slow-strength 20, frozen before the first evening

- model, measures and target frozen and fingerprinted before the first forward evening; scored only on evenings after the freeze; runners and early falls in each stock's own units; read at a count fixed beforehand from the spread seen in edge hunt O2

### DATA_NEEDS_FROM_DOCS — Data the supplied documents' ideas need and this copy lacks: results numbers, intraday bars, surveillance lists and price bands, promoter pledges, margin funding by stock, daily FII and DII flows

- each feed either refreshed by the local nightly or allowed for the cloud by the owner in his own words; a hazard flag (surveillance stage, narrow price band, pledge) shown on the plan step only from a dated file

### EDGE_F_SYMBOL_CONTINUITY — Follow a stock into its new symbol across the 2010-2026 store; re-run the slow rule, its random portfolios and the benchmark on it; liquidity floor that scales with the years; factor benchmark as a control

- a table of symbol changes built from the store by a stated rule and spot-checked; registered before any run; rule, random and benchmark on identical terms; the paper account's handling of a symbol change decided before its first monthly change

### EDGE_HUNT_B — Edge hunt B: the market's reaction to out-of-hours results, described and traded (drift map, 12 fixed cells, controls, holdout)

- registered before the run; independent audit recorded

### EDGE_HUNT_G — Tightening ranges with drying volume (edge hunt G), seasoned stocks and new listings, 2011-2025

- registration committed before the run; per-signal results on 11 unseen windows against a leader's first signal and any new listing; pre-set margins applied as written

### EDGE_HUNT_K — Edge hunt K: stretch at entry and the overnight gap on leader signals

- registered before the run; design and holdout periods; the average liquid stock at the same open as the control

### EDGE_HUNT_L — Edge hunt L: absorption days and distribution days (heavy delivery, close against the day's average traded price)

- registered before the run; design and holdout periods; the average liquid stock at the same open as the control

### EDGE_HUNT_N — Edge hunt N: ratio charts (stock over market, group over market)

- registered before the run; design and holdout periods; the average liquid stock at the same open as the control

### EXIT_DANGER_RULES — Exit and danger rules that need only daily bars, as one paired test on the same entries

- registered before the run; every rule applied to the same entries and fills on the unseen 2011-2025 windows; compared with the plain exit and with a random exit of the same average holding time; no exit credited on the entry bar

### EXIT_SQUAT_RULE — Squat rule: CHOPPY/FLUSH Day-1 DCR at or below 0.25 with close below entry flags cut 50% on HOLDINGS, from daily bars

- A held position meeting the rule shows a cut-50% alert on its HOLDINGS card, with fixture tests for fire and no-fire cases.

### FIRST_ENTRY_CHECK_STUDIES_1_2 — Check study 1 (asymmetry map) and study 2 (explosion signs) for newly-liquid entries

- Share of newly-liquid entries and each headline with and without them, for study 1 and study 2, traced by key and independently audited

### FWD_PAPER_LANES — Forward paper: 14 frozen lanes in four ledgers (paper_ledger 3, asym 3, who 2, wave 6) scored by the cloud evening run and read only by their written rules

- Each lane frozen before its first signal, with a fingerprint and a read rule written in the file and its JSON
- Scored every evening by web/tools/cloud_sync.py steps 4, 6, 7, 8; finished rows never change (append-only decision + reveal record; absorbs V15's residual)
- Every ledger independently audited
- Each lane read when it reaches its stated count; the verdict is the read rule's output, recorded in findings / LAB, never set by hand
- The who-is-buying lanes fill only after the local feed refresh (insider feed to 2026-11-07, shareholding to 2026-10-30)

### FWD_PAPER_PROOF_PAGE — PROOF > Forward paper page: every lane's counts (waiting / open / closed), read rule and read status

- One page lists all 14 lanes with counts, status and read rule; every number equals the ledgers (verifier script)
- Screenshot at 1600 in light and dark; absorbs PE_FORWARD_PAPER's 'LAB table'

### LAB_FRIDAY_RULE_TRIAL — Friday rule trial: weekly shadow log of skipped signals (blocked wins, blocked losses, saved disasters, re-cleared %) and the 15-20 day probe

- A weekly shadow-log file exists with the four counts, and the LAB screen shows the Friday rule trial card with those counts and the 15-20 day probe status.

### LAB_LONG_HISTORY — LAB shows the 18 Nov long-history tests: six findings, four cards

- every number on the cards read from a study file by key path; LAB house rules met; a verifier reads every drawn value back and fails on a changed file

### LAB_OPERATOR_2X2 — Operator 2x2: process followed or broken by win or loss, from the trade journal, feeding the next-trade size rule

- A 2x2 table built from the trade journal is written as a payload, and the LAB screen shows it with a size-rule sentence derived from it.

### LEARNING_TUTOR — SatMaps tutor: the Socratic tutoring method with a ten-subskill curriculum tied to the evidence, real past cases to drill on, progress saved in the repo

- upstream skill unmodified with licence and checksum; every file path the curriculum names exists; drill cases drawn at random from the rows the grades rest on, outcome kept apart from what is shown, reproducible

### LOAD_PANEL_CHAIN_FIX — Correct the adjustment-chain defect of the shared loader for every screen-feeding builder (chain restarts at the raw close after a missing session), without moving the frozen ledgers

- The corrected chain is its own module, web/tools/panel_fixed.py (load_panel = stalk_core.load_panel + fix_chain, same signature and panel); a regression test reproduces the synthetic split-across-a-gap case (+1.98% right vs -49.01% on the old loader), no-gap stocks bit-identical to the old loader, no look-ahead at store cuts, CCAVENUE 50-session average 142.68 on 13 Nov
- Every screen-feeding builder loads prices through panel_fixed (build_stalk_live, build_asym_board, build_explosion_watch, build_combo_pool, build_stock_axes, build_poly_read; build_findings loads none) and says so in _meta.price_loader; one breadth number everywhere it is stated
- Frozen forward ledgers keep the loader they were frozen with until each lane is read (paper_ledger, _asym, _who on stalk_core.load_panel; _wave on fix_chain): frozen cores byte-identical, fingerprints unchanged, and the measured effect of keeping the old loader written down
- The studies (asymmetry map and account simulation, explosion signs, combined factors) re-run on the corrected loader into scratch and the comparison published (design/data/chain_fix_comparison.json + design/LOADER_FIX_2026-11-15.md): no tier or verdict change, or any change reported as a finding; the screens keep the audited old-loader study numbers and the document says by how much each would differ
- Deferred to LOAD_PANEL_INPLACE_AFTER_READS: the in-place fix of stalk_core.load_panel and the regeneration of the study files, after the forward-paper lanes are read and with the local 2010 re-run
- Decision: 2026-11-15 (owner's standing rule, taken on his behalf by the builder and confirmed by the audit): do NOT edit stalk_core.load_panel now. Reason: four forward-paper ledgers were frozen on their loader (paper_ledger, paper_ledger_asym, paper_ledger_who on stalk_core.load_panel; paper_ledger_wave fingerprints fix_chain's source text); changing the shared loader under them would change frozen rules mid-test (queue rule: a code-version change invalidates the prior approval). The corrected loader is promoted to its own module for everything the owner sees, and the in-place fix waits for the lane reads.

### LOCAL_LLM_RUNTIME — Local LLM runtime installed and a regex-vs-LLM run on the 2025-12+ announcement slice (owner item)

- An Ollama or LM Studio runtime answers a health check, the owner approval is recorded first, and a regex-vs-LLM extraction JSON for the 2025-12+ slice is written with a row count.

### MARKET_STATE_BY_OWN_MOVE — The evening's market read: add the market line's own 20-session move beside breadth, and test on the long store whether it shifts runner odds

- registered before the run on 2011-2020 prices (years the model never saw); runners and early falls in own units by market state; the screen shows the measure with its record, no instruction to trade

### MEMORY_RULE_FILES_MISSING — Owner memory rule files (.claude/memory/) missing from the cloud snapshot

- .claude/memory/ with every file CLAUDE.md links is present in this repository

### NEWLY_LIQUID_CORRECTIONS — Newly-liquid corrections across the asymmetric-edge studies and the forward-paper cohort read

- Corrections appended to the study reports with every number traced; cohort reader and liquid_age audited

### PAPER_MOMENTUM_SOFT — Two softer versions of MOMENTUM_15 tracked forward (fall brake, steady 70/30) and shown on its card

- registration committed before any forward row; rule functions reproduce edge hunt H on the 2011-2026 line; the strip's numbers equal the file; started state checked with a fixture

### PE_FOOTPRINT — HV1/HVE/HVIPO, volume step-up, acc/dist delta, red-green VDU, Deliv_Z+Ticket_Z+close>VWAP (auction-aware), day-2 confirm, stage/freshness/base count, touch decay, beach ball

- fields in structure/footprint outputs with tests; fire rates reported

### PRETRADE_EXANTE_CHECKLIST — Ex-ante checklist: five pre-09:15 fields (objective, thesis, counterparty, pre-mortem, auto risk checks) stored per plan

- Each archived plan stores the five fields before 09:15 in its decision record, and the screen that shows the plan displays them or an explicit empty-state sentence.

### RB_AUCTION_FIX — [Sonnet] F&O closing-auction break (from 2026-08-03): LS / late-lift / LAST-vs-CLOSE / kyle features -> None for F&O rows after the switch, auction_close flag, separate post-switch definition; footprint.py, presence.py, features.py

- tests prove pre/post split; ACUTAAS/HILINFRA replay fixtures unchanged for cash names; suite green

### REG30_EXTRACT_PAYLOAD — Reg 30 extraction JSON (order_value_cr, execution_months, is_binding_and_new, conditional_terms_found) published to web/public/data with a row count

- web/public/data holds a Reg 30 extraction JSON with the four named fields and a row count, and the web app loads that file.

### RESULTS_FEED_AFTER_8NOV — Results filings after 8 November (alternate source: BSE announcements listing)

- design/data/feeds/results_bse.jsonl holds the results filings for 2026-11-09 to 2026-11-20 with NSE symbols and times, unmatched names listed; the IPO and earnings check is re-run on them.

### RESULTS_GROWTH_DOCS — Results PDFs: YoY / QoQ sales, operating profit (EBITDA) and PAT growth from NSE filings (owner decision 1, 14 Nov)

- Paced fetch from nsearchives.nseindia.com (one request at a time, 3-5 s, stop after 3 refusals), raw files out of git
- web/tools/results_extract.py + test, 20-record hand check, design/data/feeds/results_growth.jsonl with growth fields per filing
- Joined to the explosion-signs results bin

### RISK_DAY_LOCK_GUARD — Day-lock guard: minus 2R day lock and 12:00 off-list lock as payload fields with a HOLDINGS sentence

- positions_copilot.json carries the day-lock and off-list-lock fields, and the HOLDINGS screen shows a sentence built from them.

### RS_GROUP_STRENGTH — Stock strength x group strength study

- Study with an independent audit, numbers traced by key

### SETUP_FPP_CPP — First pocket pivot vs continuation pivot classifier with the 5-session upward-wedge veto, tested on fixtures

- Each setup row carries an FPP or CPP label after the 5-session wedge veto, the label shows on the SETUPS row, and fixture tests pass.

### SETUP_RS_VELOCITY — RS velocity: rs_change_20d word (rising / fading) on each setup row, with the field present in the payload

- Each setup row in the payload carries rs_change_20d, and the SETUPS and COMMAND rows show the rising or fading word.

### SETUP_TLR — Tandem low range (TLR) detector: two bars below ATR10 and 5-day tightness below 5% emitted as a lane with a verdict word

- A TLR lane row with a verdict word is written to the lane payload and appears in the TONIGHT lane table, with fixture tests for fire and no-fire cases.

### SIZING_PROFILE_NAMES — Sizing profile names: BAL/HIGH/ULTRA aliased to ULTRA_HIGH / STANDARD_1PCT / SHADOW_0_5PCT, 25% notional cap in the sizing math, three-column sizing drawer

- The sizing payload exposes the spec profile names as aliases, applies the 25% single-position notional cap in the sizing math, and the COMMAND sizing drawer shows three profile columns.

### SLOW_RULE_RANGE_ON_SCREENS — Quote the slow rule as +20.9% to +28.9% a year on every screen that shows it: paper-accounts card, LAB long card, findings headline

- no screen or document quotes +28.9% alone; each figure read from slow_rule_audit.json; verifiers updated with the change stated

### STAT_BH_FDR_Q — Benjamini-Hochberg q-values on each study cell with the 0.10 threshold, payload field and LAB pill

- Each study cell in the study payload carries a q-value field, and the LAB screen shows a q pill against the 0.10 threshold on each cell.

### STAT_NEFF_INSUFFICIENT_N — Effective sample size N_eff = N(1-rho)/(1+rho) with INSUFFICIENT-N below 30 stamped on every lane and study cell; N of at least 380 gate

- Every lane and study cell in the payloads carries n_eff and an INSUFFICIENT-N flag, and the LAB screen shows that flag on each cell.

### STAT_STREAK_REVERSAL — Streak-reversal study: prior sell/buy streak cohorts, forward 5/10/20 day outcomes, HAC or month-clustered N_eff, matched on router state

- A study file under design/data/diagnostics holds the streak cohorts with forward 5/10/20-day returns, HAC or month-clustered N_eff and matched-baseline columns, and a LAB row cites it.

### STOCK_STATE_VECTOR_L0_L7 — Per-stock L0-L7 state vector stamped on every SETUPS and COMMAND row, with a rendered backdrop sentence

- Every SETUPS and COMMAND row carries L0-L7 values in its payload and shows a backdrop sentence built from them on the SETUPS and COMMAND screens.

### STOP_TRUST_BAND — Stop-trust band: stop-reliability word computed from data each night, with its rule ID in hover, replacing the not-computed placeholder

- One stop-reliability reading per night is written to market_state.json with its rule ID, and the MARKET behaviour row shows the word with the rule ID on hover.

### TOOL_SIGNALS — Tool signals (Mswing, MBI-EM, Reactor): study, daily payload and screens

- Study with an independent audit (EXPLORATORY verdict, no edge claimed)
- Daily payload tool_signals_daily.json from the NSE daily files
- Screens: MBI-EM card on MARKET, pace and surge chips per stock, activity surges on TODAY, descriptive words only, values = payload (verifier)

### UX_P0_DECISION_STRIP — TONIGHT decision strip: holistic state sentence (router + breadth + large-vs-small spread + FII futures long trend) and one row per lane with tonight count, evidence word and action word (PILOT/WATCH/STAND ASIDE; blue only for PROVEN ACT)

- screenshot matches the audit wireframe element-for-element; owner approves wireframe first

### V00C — Freeze professional desk component and interaction grammar

- Reusable components cover the plan card, command panel (WATCH / ACT / SKIP with W / A / S), evidence and counterevidence, freshness, filter trail, plan, normalized risk, gap exposure, missingness, comparison and provenance. ACT uses planType DIRECT or CONDITIONAL and Stance is contextual management.
- A SKIP records a reason. Legacy records migrate to the canonical public command model without data loss; no alternative global-command grammar remains.
- Each component renders named normal/null/error/overflow fixtures and an accessible text equivalent; keyboard and reduced-motion paths provide equivalent information.
- Supporting and contrary evidence, weakest pillar, invalidation and unknowns are co-located; activity is labelled as a proxy, not institutional intent. The card is a calm professional checklist without reward-driven treatment.
- The card presents trigger and stop, normalized risk, gap exposure, evidence quality, data state and an always-present contrary line. Supply and heat are UNAVAILABLE in core and cannot produce personal-sizing or order claims.

### AR_FLOW_BACKFILL — Flow/macro history backfill: NSE participant OI to ~2012, FII/DII daily to 2010, FRED US10Y/USDINR/Brent, IPO cohort from the NSE IPO list (not first appearance in bhav)

- merge-safe feeds; coverage table per year; gaps recorded as NOT-COVERED, never imputed; all flow quantities Z-scored (60-day) or divided by NSE cash turnover, never nominal rupee thresholds; includes the streak-reversal test: positive-flow days (Z_FII60 > +1) partitioned by prior sell-streak length {0,1-3,4-6,>=7}, forward 5/10/20-day Nifty 50 and MidSmall 400 returns vs matched baselines (axis only)

### GROUP_RATIO_LONG — A stock at a ratio high inside a group at its own ratio high: one test on the 2011-2026 store with a group map as it stood

- registered before the run with exactly edge hunt N's definitions; the longer store so that each period has 200 or more events; the group map's date problem stated or solved

### LOAD_PANEL_INPLACE_AFTER_READS — After the forward-paper lanes are read: fix the chain in stalk_core.load_panel itself and regenerate the study files on the corrected loader

- Runs only after every forward-paper lane on stalk_core.load_panel has been read by its written rule (FWD_PAPER_LANES); a lane still open is started as a NEW ledger file on the corrected loader, never edited in place
- stalk_core.load_panel carries the chain across missing sessions (the fix_chain rule); test_panel_fixed.py's checks pass against it; panel_fixed.py then becomes a thin alias or is retired with every importer updated; paper_ledger_wave's fingerprint handled by its own versioning rule
- Study files (asym_map, asym_portfolio, explosion_signs, combo_factors, followup_tests) regenerated on the corrected loader, together with the local 2010 re-run (LOCAL_2010_RERUN, whose runner tools/research/run_local_2010.py must read the corrected loader); every screen number that moves is reported old -> new and no tier change is absorbed silently

### LOCAL_2010_RERUN — Re-run studies 1-3 and the follow-up tests on the store from 2010 on the local machine (owner decision 3)

- tools/research/run_local_2010.py with every input (2010 store, NSE fund list, board meetings, deals, insider, shareholding, fill-day intraday bars); outputs under --out only; same rules and tiers; diff table vs the 476-session results
- Adds the 2022 golden-table reproduction (A1d -0.351R n 10,508; A5a -0.192R n 98; A5c -0.251R n 115) before other years are trusted (absorbs CLOUD_BACKTEST_REPO)
- Adds teacher-setup x router-state sprint tables: lift vs matched control, N_eff, BH q, verdict words, never REJECTED (absorbs PE_SPRINTS; code written in the cloud first)

### PE_SURVIVAL — Survival layer inside ULTRA_HIGH: RC_t, 3-loss halving, 5% ADV cap, cap-tier turnover, gap buffer, round-number shading, no averaging down, EQ/circuit validator, pre-earnings trim, 10% theme cap, conviction lock until 100 live trades

- each rule has a test; sizing outputs show which rule bound

### RB_DIALS_A — [Sonnet] Price-action dials engine Phase A: rulebook + engine + sanity checks + behaviour tests + smoke (incl. BO100_CONFIRM named version)

- Opus review + orchestrator verify: random entries lose a little, cheat wins big, no-look-ahead property test, prereg hash (Phase A review blockers B1/B2 and majors M1-M5 gated in RB_DIALS_B)

### SETUP_CONTRACTION_SEQUENCE — Contraction inside a base (inside days, higher lows) as the alert, entry on the break, exit on a close back inside: one registered paired test from the first achievable entry

- registered before the run; return measured from the first achievable entry with the signal-close-to-open gap recorded separately; five sessions primary; whole periods held out; same-bar fills and exits not credited; plain controls

### SIZING_OVERLAYS — Sizing overlays as account tests: smaller pilot positions, halve after three failures in a row, add only after a gain

- registered before the run; overlays on the existing accounts over the unseen windows; plain controls (the same account without the overlay, and with cash dilution of equal average exposure)

### UI_CANDLES_EVERYWHERE — Candles with volume and averages on the remaining one-stock charts: classic stock workbench, LAB cards, holdings; weekly view; relative-strength line under the chart

- every picture of one stock's price in the tool is candles with volume, or says on its face why it is not; no screen, panel or figure removed

### UX_P0_IPO_LANE — IPO lane live: lane ledger for IPO windows / Chhirag classes; class + evidence word on each IPO row

- LAB shows IPO lane with frozen rows; IPO rows show class and PROMISING-IN-STATE where earned

### V00D — Version source, security and screen data contracts

- Versioned schemas define fields, units, enums, availability time, market session, generation time, source as-of, coverage, missing/stale reason and compatibility fixtures for every screen.
- Historical manifest records point-in-time universe membership, symbol changes, delistings, halts, taxonomy, source versions and omitted-symbol denominators.
- Security metadata includes exchange/segment, effective-dated lot/tick rules, surveillance state and settlement availability; unknown required safety data is ineligible.
- Past session reproduction is immutable and adding future records cannot change a past payload; null-with-reason is valid and never fabricated.
- The offline package contract retains all supported lenses, T2 evidence, charts and replay history with pinned/vendored runtime assets.
- Live Monitor source contracts are versioned, approved and attributable; only predeclared EOD plans may be monitored for trigger, gap-through / no-chase, invalidation, safety and data state. An absent or unapproved feed is UNAVAILABLE and nonblocking, never a fabricated signal or order path.

### AR_R3_CHOP_STUDIES — Chop-edge studies across every chop episode 2011-2026: families A1-A9 + teacher rows, full L0-L7 state vector, tight-stop / X-LUK / doc chop-harvest exits, residual alpha, RC_t sizing, walk-forward by episode, BH-FDR

- CHOP_EDGE_STUDIES_2026-11-04.md with a ranked chop edge book (out-of-episode headline), per-state tables, verdict words only; PROMISING triples appended to design/data/pe_forward_candidates.json

### PE_COMPANION — companion_<session>.json bundle + journal import for the Grok tablet app

- bundle schema satmaps-companion-1 written nightly; journal import round-trip test

### RB_ROUTER_REPL — [Sonnet] Take Gemini seriously: replicate the polymorphic study's All-4 action router (+0.10R [+0.039,+0.159] vs fixed E2_X5) and settle the breadth conflict (Gemini: breadth features top importance; payoff model: breadth <= 0) on one harness, prereg first

- Pre-registered harness (tools/testlab/replicate_router_breadth.py, 10 tests green); both halves (P1/P2); ADR units; 2-way clustered CI (date + symbol)
- Verdict recorded in ROUTER_BREADTH_REPLICATION_2026-11.md: router = ABSTENTION ONLY (+0.0028R [-0.011,+0.017] skill over blind action mix; E3_X4 passive limit order explains the +0.101R lift over E2_X5); breadth = ARTIFACT OF IMPORTANCE METHOD (random AR(1) series ranks #1 of 95 by LightGBM split count; date-block permutation OOS log-loss delta = 0.000)

### UX_P1_FLOW_PANEL — MARKET flow panel (context, not a trigger): FII index-futures long % line with bottom decile shaded, FII vs DII 20-day bars, Nifty50-Smallcap250 spread, MF/Ins block-buy strip; sponsorship chips on stock rows (FPI/MF QoQ, block buyer, Deliv-Z); MF cash-to-AUM shown category-split (large-cap vs small-cap schemes) next to the Nifty50-Smallcap250 spread, never one aggregate band

- panel answers 'who is buying, who is selling, where' in 3 seconds; screenshot review

### V00E — Freeze the professional desk, honest-state and playtest contract

- The three professional modes are EOD Desk (Tonight), Live Monitor (Live Watch) and Weekend Research / Investment Committee (Weekend Review). Risk Review and Replay / AAR are analytical surfaces available across those modes; each screen has one dominant task.
- WATCH (W), ACT (A) and SKIP (S) are the sole public commands. ACT locks a hypothetical plan with planType DIRECT or CONDITIONAL; Stance is a contextual record, never a global command. Legacy command records migrate without competing visible vocabulary.
- workflowPhase is BRIEF, DECIDE, REVEAL or REVIEW; cardLifecycle is HAND, RESERVE, LOCKED, RESOLVED or CRUMBLED; visibility is CONCEALED or REVEALED; executionEvidence is UNAVAILABLE, MODELED or ACTUAL; executionState is PLANNED, NOT_TRIGGERED, NO_FILL, FILL_UNKNOWN, LOCKED_MARKET or RESOLVED; dataState is AVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION or BUILD_DEGRADED; reviewState is UNREVIEWED or REVIEWED.
- reviewState records attention only and remains separate from evidence and dataState. Missingness, staleness, wrong session and duplicate session communicate evidence quality and never become attention states.
- Every decision record is append-only and contains session, symbol, command, reason, plan version, timestamp, source mode and later reveal state. ACT records planType; a reveal may attach evidence but cannot rewrite its original decision.
- Supply and heat use {availability, reason, cap}. In core availability is UNAVAILABLE, cap is absent, and a hypothetical normalized-R training decision must not claim personal-risk fit or create an executable order.
- Live Monitor watches only predeclared EOD plans for trigger, gap-through / no-chase, invalidation, safety and data state. It never sends orders; without an approved source contract it renders UNAVAILABLE and does not fabricate a signal.
- The six-pillar inventory uses T0 / T1 / T2 disclosure in each professional mode. Composites remain UNAVAILABLE until their exact experiment version is APPROVED; raw evidence, provenance and safety / honest states remain visible.
- The interaction and QA method borrows concepts only from game-design-skills-bundle (PolyForm Noncommercial), while novel-to-game and game-ui-design-workflow (MIT) inform the documented source-to-QA pipeline and screen/component contracts. No third-party assets, code or text are copied.
- The matched historical-session playtest protocol pairs sessions by regime and candidate count, uses a counterbalanced mechanic order, measures task time separately from decision error, and records directional conclusions only.
- Each named honest state has one non-color visual and accessible text treatment across the five working surfaces. Gap-through, same-bar trigger/stop, locked market, no fill, missing history, stale source, wrong session and unavailable risk remain distinct from pass/fail and actual fills.
- The current visual shell is replaceable. Data, honest-state, offline, accessibility and behaviour contracts remain binding while presentation may be rebuilt as a calm institutional desk with no dense map-first or reward-driven presentation.

### AR_R3B_ABLATION — Feature ablation in chop: out-of-episode rank IC + purged-CV model; 4-pillar vs full feature set vs 1-feature baseline

- feature table: signal vs noise in chop, with CIs

### AR_R3C_TEACHER_EXITS_AXES — R3c: teacher exit arms (Manas 20-MA close + emergency swing-low stop; Sakata x=1/(m+1) de-risk; Chhirag 25% at +4R) vs X-LUK/thirds/chop-harvest; graded axes (Umang stock-nature quartet, UP/DOWN base, MBI ratios, warning day; Chhirag FPP vs continuation PP + upward-wedge penalty; Sakata TLR, Landry pct; IPO time-compression and crowding context); two-tranche IPO shakeout entry; exit variants implemented inside sim.py ExitPlan per the exact table in the author-code review (CHOP_HARVEST_1R_BE, PRYZBY_LUK_R55/R81, MANAS_DUAL_TRAIL_20_10_5, SAKATA_CHHIRAG_DERISK_4R); no second simulator

- pre-registered <= 12 variants; exit-arm table by state with payoff/top-5%/MAE/DD per episode; inverted-U tightness result; verdict words only

### PE_KALMAN — 2D local-linear-trend Kalman with noise matching; velocity gate, residual-Z gate, uncertainty, trail; gap/listing re-init

- unit tests on synthetic series incl. gap re-init; no look-ahead

### RB_DIALS_B — [Sonnet] Dials Phase B funnel (after fixing Phase A review blockers B1/B2 & majors M1-M5/m2): 40k spread + common + as-traded versions; matched twins; universe A/B; two eras; includes catalogue F03 flip zone, F05 CHoCH, F23 BO100_CONFIRM

- Gate 0 (PA_DIALS_PHASE_A_REVIEW_2026-11.md): fix Phase A blockers/majors BEFORE grid run — B1 build 6-stage funnel driver; B2 purge 68 ETFs/Gold/Liquidbees from stock pool; M1 weekly setups use weekly ATR on twins; M2 fix twin IndexError on late-2026 bars; M4 fix BO100 ADR twin axis; M5 require close > pivot on ma_reclaim_after_failed_bo; m2 carry lower-circuit locked stops to first unlocked bar instead of filling on locked bar
- Configs hashed before run; 6-stage funnel table per setup; candidates + working setups hashed
- EGE §M rules enforced in Dials Phase B grid: include 1.25–1.8 ADR structural stops (avoiding <= 1.0 ADR 65% noise stop-out guillotine) and 10–20 session swing / EMA-trail exit dials alongside short time stops

### RESEARCH_LABEL_FIXES — Research hygiene from the outside review: doubler study downside measured like its upside; no exit credited on the bar of a resting-limit fill

- both fixed in new, registered versions (the old files stay as run); numbers that move are corrected wherever quoted

### UX_P2_POLISH — Layout/jargon/overload pass: MARKET hero clip, LAB ID overprint, TODAY INFLOW collision, TONIGHT/COMMAND dead space, plain words with hover jargon, grouped TODAY sorts, MARKET setup grid grouped, RADAR headline/badge agreement

- before/after screenshots of every touched tab at 1600x1000; nothing removed

### AR_R4_EDGE_BOOK — Edge book to lane definitions for forward paper (state-routed setups with mechanics and sizing)

- each lane: state, setup, entry/stop/exit, size rule, evidence cell, forward-paper promotion bar; wired via PE_FORWARD_PAPER

### PE_TEACHERS — Four teacher engines + polymorphic dispatcher; new setups (SVRO, San-po, flush-reclaim, Oops, Launch Pad, quiet-base, mother-child/WIB, deep-base cheat, inside-week, EP intraday-results rule); 18 setups mapped, none deleted

- decisions rows carry teacher, intended_state, mechanism; dispatcher fires only in intended states

### PRACTICE_DRILLS_SCREEN — Practice screen: a past case drawn to its signal day, the learner's call, then the reveal beside the pattern's long-run numbers

- cases from drill_cases.json only, in file order; the chart stops at the signal day until the call is made; the stock is not named before the reveal; every number on the reveal equals the file; nothing on the screen is an instruction to trade

### RB_BATCH1_STUDY — [Sonnet] Catalogue Batch 1 study families: F17 theme laggard vs leader, F11 insider buys, F12 deal events (buyer class, t+1), F04 trend pullback (ADR-capped stop), F18 momentum rank as ranker; payoff model as in-family ranker

- Pre-registered per family; absolute net R + ADR-unit net return + lift vs matched random; both halves (P1/P2); 2-way clustered CI (date + symbol); BH-FDR; verdict per family
- EGE §M backtest-design rules enforced across Batch 1 families: (1) F11 insider & F12 deals evaluated strictly within their verified non-NaN coverage windows (2026-01-01+); (2) F17 theme laggard stratified by theme_n >= 10 (and sub_theme_breadth) testing coiled laggards (RS63 55–80) against the #1 extended leader control (which has t_nw = -4.68 negative IC); (3) test 1.25–1.8 ADR structural stops + EMA/swing trails without X5 Day-2 prior-low choke; (4) include 10–20 session swing holds matching the 10d factor IC horizon; (5) fit payoff ranker within each family separately (never pooled across opposite archetypes); (6) exclude raw adr_pct as a positive ranker input so high-ADR noise is not chased
- DONE 2026-11-01 (BATCH1_CATALOGUE_STUDY_2026-11.md, prereg a7093848..., 6/6 tests green): 21 cells evaluated; 0 PROFITABLE AFTER COSTS, 4 LIFT ONLY (F17_LEADER_N10_E2_HOLD10 net +0.036R [-0.175,+0.260], lift +0.230R [+0.117,+0.346], q=0.007; F17_LEADER_N10_E2_X5 lift +0.169R, q=0.007; F17_LEADER_ALL_E2_X5 lift +0.161R, q=0.007; F17_LAGGARD_N10_E2_HOLD10 lift +0.180R [+0.039,+0.340], q=0.059), 7 PROMISING (incl. F11_INSIDER_E2_X5 lift +0.133R, F12_DEALS_E2_X5 lift +0.230R with F18 Q1 net +0.333R), 10 NO EDGE SEEN (F04 E3 trade-through limit fills 16.9% suffer -1.24R..-1.39R adverse selection)

### PE_IPO — Chhirag 5-class IPO taxonomy + initial-high breakout + fast trim

- ipo.json carries class per item; tests per class

### PE_REVIEW_FIXES — Fix the 7 verified findings of design/agent_briefs/CODEX_PE_ENGINE_REVIEW_report.md (RC exhausted, theme cap open book, dispatcher as-of artifacts, gates->grades, provisional labels, SK-089, missing liquidity)

- all 7 fixed with tests; teachers/decisions rebuilt; suite green

### PRESENCE_DVWAP120 — Presence tell: 120-day delivery VWAP cost basis (sum DELIV_QTY*AVG_PRICE / sum DELIV_QTY); flag when price is -5%..+3% of it with ATR10/ATR50 <= 0.70, DELIV_PER >= 65% and ticket size expanding (doc v2 sec 9.3). Registered UNTESTED; axis in R3

- as-of feature in footprint.py with no-look-ahead test; chip on presence rows; R3 reports lift by this axis

### RB_DIALS_C — [Sonnet] Dials Phase C locked year Nov-25..Oct-26: hash check, rehearsal on shifted discovery month, one logged unlock

- unlock logged once; results saved; later reads never touch sealed data

### PE_EXITS — Polymorphic breakeven, per-stock MA respect, two-close variants, extension trims, Kalman trail, 2.5R vs 5R floor + pivot distance

- exit versions selectable per regime; tests

### RB_LANES — [Sonnet] lanes.py + copilot/ledger parity: surviving or best-evidence families become versioned lanes (EXPERIMENTAL / HISTORICALLY_STUDIED) with frozen pre-session decisions, trade-through E3 ledger fills, event-aware copilot rules, and closed registry bypasses

- Nightly writes frozen pre-session decisions (decisions_YYYY-MM-DD.json before 09:15 IST); forward paper ledger keyed (session, symbol, lane, version) resolves next sessions; no lane lights ACT before registry gate; auto-demotes if 20-trade net R < -0.25R
- Fable §1.1 trade-through parity: snipe_ledger.py:206-212 updated from touch-fill (next_low <= entry) to trade-through fill (low <= limit - 1 tick) for E3 limit entries, matching study harnesses
- Fable §1.5 copilot & guardrail integrity: (a) wire day-3 < +0.5R time-stop (lp_note, copilot.py:985-990) into decide() on day 3 instead of text-only on day 4; (b) wire the 2-way pre-results rule (HOLD_THROUGH vs EXIT_BEFORE) into copilot.py; (c) flag held positions on lower-circuit lock as UNSELLABLE / LOCKED_MARKET; (d) close the ADD_BACK / RE_ENTER registry & cooldown bypass in copilot.py:759-765,1049-1053 and guardrails.py:101-103

### REGIME_TRANSITION_TABLE — Observable Markov transition matrix T_ij over router+phase states (and Cold/Neutral/Hot operator states) from market_state_history_asof.jsonl, rolling and per episode; each lane gets a base rate that its state holds for the trade horizon (doc v2 sec 11.2)

- function + test on the 3,900-row history; table in LAB; strip shows 'state holds N days with p=..'

### UI_MOBILE_NAV — P1: repair overlapping narrow masthead navigation

- At390px all twelve routes remain readable and reachable without overlapping labels; keyboard/focus and synthesized-touch checks, plus parent light/dark screenshots. Preserve native masthead identity and all routes.

### PCA_ABSORPTION — PCA absorption ratio lambda1/sum(lambda) of the 20-day correlation matrix already built in market_state._correlation (200 liquid names); replaces mean pairwise corr as the systemic-flush sensor; PC2-5 loadings as theme rotation hint (doc v2 sec 11.2)

- as-of value per session back to 2011; plausibility on Mar-2020 and Oct-2026; axis in R3; never a gate

### PE_TESTKIT — Dynamics-aware polymorphic test harness + single-variable sprint runner + forward-paper scoring

- state-conditioned event-time tests; N_eff; delisted included; trials logged

### RB_PRESENCE_V2 — [Sonnet] Presence v2: auction-aware footprint + 2y strip rebuild, six dimensions, multi-day sequences, Gemini micro tells (T1b NAV_FIX_POST_RMS_SWEEP, T3 KYLE_INVERSE with auction handling), DPC 3/5/6 fixes, weight-fit hook

- Replay 26->27 Oct hindcast >= v1; unit tests pass; no LS on post-switch (2026-08-03+) F&O rows; 6 dimensions (V, A, G, C, F, P) + multi-day sequences (QUIET_COIL, POST_WASH_ABSORB, DISTRIB_STREAK) + T1b/T3 micro-tells
- Closes PRESENCE_ENGINE_SPEC §10 & §5.2/§5.4/§9.2b open items: (a) DPC 5 weak-RS absorption labelled as reclaim hypothesis; (b) DPC 6 (§5.2 day-1 burst -> EP TRIGGER_READY); (c) §9.2b / DPC 3 lower discovery visibility floor in archetypes.py:64 from ₹20 Cr to ₹1 Cr so ₹1-20 Cr names (BBL, LTTS) are discovered and labelled SMALL / THIN_LIQ instead of hidden; (d) §5.4 rebuild 2-year on-disk footprint JSON strips (web/public/data/footprint/*.json) with post-Aug-2026 auction handling so stale 60-day pre-auction LS strips are purged; (e) correlated-family cap moved from attention.ts into presence.py rank
- DONE 2026-11-01 (attr-satmaps-presence-v2-ege-w3-20261101-001): presence.py 6 dimensions (V, A, G, C, F, P), multi-day sequences (QUIET_COIL, POST_WASH_ABSORB, DISTRIB_STREAK), T1b/T3 micro-tells with auction masking, DPC 5 weak-RS reclaim hypothesis, DPC 6 classify_day1 EP_BURST -> EP TRIGGER_READY, DPC 3 MIN_TURN_CR = 1.0 Cr visibility floor with SMALL_CAP_TIER / THIN_LIQ labels, and effective_flags / MAX_PER_FAMILY correlated cap verified in test_presence.py (28 passed, 1 skipped)

### UI_GROUP_KEYBOARD — P1: make group member sorting and stock opening keyboard accessible

- First reproduce source-confirmed click-only headers/rows in a group drawer. Native keyboard controls sort and open members; preserve table semantics/aria-sort and verify focus return with a real browser. Record runtime evidence without claiming existing reproduction.

### UI_IPO_CONTRAST — P1: fix IPO highlighted-row dry-volume text contrast

- Measure rendered dry-volume text/background at>=4.5:1 in light and dark, including highlighted rows. Preserve status meaning using native tokens; retain before/after screenshot and independent contrast calculation.

### UI_MOBILE_MARKET_HERO — P1: reflow fixed-width MARKET hero without clipping market context

- At390px gauge, breadth strip and market-state context are visible or deliberately reachable; no overflow-hidden clipping. Parent inspects full screen, not only document width or isolated engine card; retain desktop layout/data.

### GARCH_VOL_AXIS — GARCH(1,1) conditional sigma per stock as a volatility-compression axis for VCP/Chhirag bases and a stop-buffer scaler (doc v2 sec 11.2); tested only as an axis

- panel column; no-look-ahead test; R3 reports lift by sigma tercile

### IMPECCABLE_AUDIT_20261103 — Terra Impeccable technical audit with parent screenshot and contrast verification

- Pinned method, five scored dimensions, contextual detector triage and explicit verification limits; audit completion does not mean product quality passes.

### PE_VLM — EOD neuro-symbolic chart audit: 3-pane cards, schema, 3-gate arbitration, counterparty gate

- runs only 18:00-21:30 via owner-logged-in path; schema-validated output

### RB_UX_SPEC_V2 — [Fable+Opus] UX spec v2: brutalist newsprint + Electric Blue kept, more interactive and attractive (motion, hover depth, hero visual per analytic), TONIGHT routine, kill list + wireframes + element manifest per screen

- kill list, ASCII wireframe and element manifest for every screen; identity rules honoured; amended by SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md (all 12 tabs kept; destructive removals gated on owner OK N1-N24)

### V01 — Make sizing fail closed on liquidity, lots, cash and settlement

- One sizing function reports planned quantity and every limiting reason from risk, cash, commitments, liquidity participation, effective lot size and settlement-available proceeds.
- Quantity rounds down to valid lots; an unaffordable lot, stale/unknown metadata, missing cash or unavailable proceeds yields INELIGIBLE with zero executable quantity.
- Frozen boundary, null and unit fixtures cover thin names, locked markets and segment rules; every consumer displays the identical result.
- No new participation threshold, risk percentage or leverage default is introduced without an approved policy record.
- Preserved completed safety work remains a guardrail. The historical-simulator core does not expose personal-account state, account balances, supply/heat caps, broker orders or claimed actual fills.

### AR_R3D_GAP_AXES — Close NOT-COVERED teacher axes (weekly UP/DOWN base, base duration ratio, failed pivot cuts, warning_day_satmaps6), Sakata 1R/2R/3R ladder arms, IPO_EP tag, as-of GARCH(1,1) QML + stop-buffer variant

- weekly base, pivot cuts, warning_day_satmaps6, Sakata ladder arms, IPO_EP, as-of GARCH QML implemented with tests; prereg appended; coverage counts reported

### FUNNEL_GRADED — De-rigidify the setups funnel: every hard gate emits a graded distance (z/percentile vs own normal); ranking by weighted sum; boolean gates kept only for fillability (liquidity, circuit, series). Behind a flag; A/B vs boolean funnel in forward paper

- same screens, no removals; forward-paper lift of graded vs boolean reported in LAB

### PE_UI — Surface router/phase, teacher:setup, intended state, mechanism, stage, IPO class, survival numbers in existing screens (no removals)

- Preserve all twelve tabs and native brutalist newsprint. OwnerNov4 prioritizes desktop: parent screenshots of complete screens and framed panels at1280/1600, light/dark; verify hover/focus/filter/clear/card/evidence/LAB/holdings chains and text scaling. Resolve desktop audit defects and accessible explanations before full acceptance; mobile-only repairs are parked.

### PIT_NIFTY500_MEMBERSHIP — Point-in-time Nifty 500 membership feed (NSE Indices reconstitution releases back to 2018) + turnover-rank coverage proxy; REG30 prerequisite

- membership.jsonl with sourced add/drop intervals back to 2018, three spot dates verified by the orchestrator, covered_proxy_rank column; tests pass

### RB_UI_FOUNDATION — [Sonnet UI + Haiku CSS] U1-U3: glossary + plain words (codes in hover, banned-code test), TONIGHT 4-step routine + EXPLORE grouping, 6-element row anatomy, interactive brutalist tokens

- screenshots vs wireframes pass orchestrator vision check; tsc + vitest green; zero blue outside ACT

### V02 — Wire effective-dated surveillance eligibility

- A dated stage matrix and source coverage contract drive eligibility; configured disallowed GSM/ASM states fail with a visible reason.
- Unknown, stale or conflicting surveillance state fails closed; allowed states retain current behavior.
- Regression fixtures cover each supported stage, effective-date boundary and absent feed.

### P3_GRADED_FUNNEL_PRESENCE — Product: graded funnel shadow A/B beside the boolean funnel (registry-driven UNTESTED kernels), avg_price in the daily store, DVWAP120 presence chip, strip context lines (P(holds), PC1 share), MBI/Landry/TLR context on MARKET

- graded funnel shadow A/B file per session, avg_price coverage by year, DVWAP chip on COMMAND, strip context lines, MARKET MBI lines; screenshots; zero blue outside ACT; suites green

### PE_SPRINTS — Run sprints S1-S5 with tools/testlab/polykit (r5_run.main then r5_report.load_and_write); write design/research/PE_SPRINTS_S1_S5_2026-11-01.md and design/data/pe_forward_candidates.json

- tables per sprint x router state: lift vs matched control, N_eff, FDR q, verdict words (never REJECTED); forward candidates file

### RB_UI_WORKFLOW — [Sonnet UI + Haiku CSS] Screen fine-tune waves F0-F2 (SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md): X1-X7 shared functions, K1-K7 plain-word chip kit, per-screen fine-tunes across TONIGHT, COMMAND, SETUPS, HOLDINGS, Stock Card (drawer), Focus mode + AA

- Executes F0, F1, F2 of SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md (replaces destructive kill lists; N1-N24 removals stay untouched without owner OK)
- w7-style vision check of all 12 tabs + drawer; count of data-el unchanged or higher (nothing removed); one regime word and one breadth number everywhere; zero blue outside ACT; AA contrast check
- DONE 2026-11-01 (attr-satmaps-ui-workflow-f0-f1-20261101-001, attr-satmaps-ui-workflow-f2-20261101-002): Waves F0, F1, and F2 implemented across all 12 preserved tabs (TONIGHT, MARKET, TODAY, MAP, RADAR, COMMAND, FLOW, EP, IPO, SETUPS, HOLDINGS, LAB) and Stock Card drawer; tsc --noEmit 0 errors; vitest 11/11 files, 203/203 tests green

### REG30_ARCHIVE_EXTRACTOR — Announcements archive backfill 2019-04 -> 2025-11 (metadata + PDF URL), regex/LLM extractor harness with strict JSON schema, dry run on the 2025-12+ slice (41,686 rows, 1,025 order-like)

- archive 2019-04..2025-11 metadata with resumable cursor, extractor harness self-test on regex backend, 2025-12+ dry-run counts JSON; no verdicts

### REG30_DRIFT_STUDY — Regulation 30 order/contract disclosure-drift event study, ex-Nifty 500 (author spec AR_REG30_ORDER_DRIFT merged): PDF text for announcements (archive 2025-12+ now; FY2019+ needs an archive backfill), extractor JSON (event_class, is_binding_and_new, has_conditional_red_flags, order_value_cr, tax_inclusive_flag, execution_months, counterparty_tier, is_repeat_disclosure), dual shock = order/mcap and annualised order/T12M sales (execution_months floor 6), Day-0 by broadcast_ts (<15:30 -> t, entry t+1; else t+1, entry t+2), fillability booleans (high != low, close < upper circuit, tier turnover, size <= 5% of volume; t_fill in [t0+1, t0+5]), four arms: matched random / regex baseline / LLM pure drift / teacher-structure overlay (Chhirag 7 EP situations, Umang hidden EP), horizons +5/+10/+20/+30, BH-FDR, residual alpha vs Smallcap 250 + 6M momentum

- PROMISING-IN-STATE only if top-quintile Arm 2 or 3 net CAAR(t_fill..+20) >= +4% after 1.5-2.0% friction, t > 2 after FDR, positive residual alpha, monotonic by quintile, beats Arm 1 regex; kill flag WEAK-IN-STATE if < 50% of top-decile events are fillable at t0+1 (circuit locks); extracted JSON stored with PDF hash; a point-in-time Nifty 500 membership list is a prerequisite (none in repo today); no lane/size/ACT from the study; builder follows the review's fixes: regex matches crores (plural), shocks rank-normalised before compositing, upper limit = prev close x (1 + band) from price_bands.jsonl, N_eff by date clustering, CONTRADICTED reserved for forward paper, house MODEL_WORK_LOG record, state vector computed not labelled

### UI_OHLC_KEYBOARD — P2: provide or verify an accessible equivalent for per-session OHLC chart inspection

- Audit existing equivalent data first. If absent, provide keyboard-indexed day readout or semantic OHLC table and verify exact values against mouse readout in stock/EP/IPO panes. Do not change settled chart opacity from an entrance-animation screenshot.

### UI_PE_DISCLOSURES — P2: expose teacher, exit and sizing explanations beyond title-only hover

- Hidden teacher names, exit alternatives and sizing breakdowns have explicit keyboard/touch-accessible disclosure; verify focus, content parity and teacher-to-LAB definition/evidence link. Preserve trading policy and compact native composition.

### UI_STARTUP_PROFILE — P2: measure startup and evaluate route splitting against the eager single bundle

- Record cold/warm startup baseline, transfer/parse/render evidence and environment. Evaluate route splitting only against measured benefit; retain navigation/state regression checks and log an evidence-based keep/change decision. Bundle size alone is not a load-time failure.

### V03 — Centralize current authorized risk policy and adverse-gap disclosure

- A versioned policy service preserves current authorized defaults and gives eligibility safety precedence over opportunity scoring.
- Every regime and unknown-regime fixture returns identical risk and quantity in every consumer; invalid inputs fail closed.
- Planned stop loss is distinct from adverse-gap, lock and no-fill scenarios; no displayed value is called a guaranteed maximum loss.
- New cash/leverage, regime multiplier or risk-percentage defaults remain PARKED in V91 and cannot leak into this node.
- Preserved completed safety work remains a guardrail. The historical-simulator core does not expose personal-account state, account balances, supply/heat caps, broker orders or claimed actual fills.

### PE_WRAPPERS_ASOF — Make the 17 TagWrap + 6 ArchWrap teacher setups testable as-of (route a: re-run builder per session; b: daily archive forward-only; c: not testable now)

- route table design/research/PE_WRAPPER_ROUTES.md; adapters in tools/testlab/polykit/ with no-look-ahead tests

### RB_UI_SCREENS — [Sonnet UI + Haiku] Screen fine-tune waves F3-F8 (SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md): wire K3-K7 engine outputs across TODAY, RADAR, MAP, MARKET, EP, IPO, FLOW, LAB, COMMAND, TONIGHT, HOLDINGS, and drawer overlays (all 12 tabs kept)

- Executes F3-F8 of SCREEN_EDGE_FINETUNE_PLAN_2026-11-01.md as engine nodes land (EGE_W3 structure.json, EGE_W5 DPC 6, RB_BATCH1_STUDY/RB_DIALS_B verdicts, RB_LANES ledgers, RB_PRESENCE_V2 6-dim bar, RRG)
- Every screen screenshot vs fine-tune done-tests; no regressed visual; honesty layer on every tab; N1-N24 gated on explicit owner OK

### TR_CALL_AUDIT — Track Record: reconcile saved-call provenance, fill rules and success-metric denominators

- Reuse existing score_calls/build_track_record producers. Define positive-return rate, target-before-stop and net profitable filled-trade rate separately, including horizon/price basis/costs/maturity. Audit published timestamps versus retrospective replay/snapshots and preserve immutable records. Reconcile legacy E3 touch versus lane trade-through versions; independently reproduce sample outcomes and denominators. Missing provenance/fill/cost evidence remains unavailable.

### V04 — Implement the approved professional desk shell with deterministic offline templates

- External modules render the approved containers while a frozen input produces a semantically identical payload before and after extraction.
- Build output is a self-contained offline HTML with no runtime network fetch and deterministic asset/version manifest.
- Named lint and module-size limits apply to enumerated files; exceptions require a recorded reason rather than an arbitrary count.

### OPERATOR_STATE_MARKOV — Operator COLD/NEUTRAL/HOT state series from equity + last-5 trades (Wright W7.69) and its transition matrix; context only

- parked until forward paper has at least 50 closed trades

### PE_TEACHER_COVERAGE — Raise teacher rule coverage (design/research/teachers/RULE_IMPLEMENTATION_MAP.md, generated by web/tools/teachers/rule_map.py) by implementing NOT_YET rules as grade checks in web/tools/teachers/grade.py

- map regenerated; each new check cites rule ids and has fire/no-fire/missing fixtures; partial branches remain PARTIAL and excluded from full-coverage numerators; no padding

### RB_UI_LAB_EVIDENCE — [Sonnet] LAB evidence pages with provenance: studies, dials funnel, lane ledgers, FDR table; every number traced to a saved file by a second reader

- provenance file complete; second-reader diff empty; vision check; includes WASHOUT W5a, Payoff model, Router/Breadth replication, PA Dials funnel, and Batch 1 rows per SCREEN_EDGE_FINETUNE_PLAN §12

### TR_REVIEW — Restore integrated desktop Track Record review of recent calls and outcomes

- Native-newsprint LAB/list/card links to recent-session call review with provenance-tier,setup/teacher,state,version,maturity filters where supported. Show explicit metric/count denominators, return/MFE/MAE/expectancy/cost coverage and source calls; portfolio drawdown requires declared capital model. Parent screenshots1280/1600 light/dark, keyboard and back/filter/card chain; no second scoring implementation or fabricated missing inputs.

### EP_HORIZON_LADDER — EP/dEP outcome study by horizon D1/D3/D5/D10/D20 (+D60 as drift) from FILLABLE entries (day-2 open; buy-stop above day-1 high), MFE before a day-1-low break, share reaching +2 ADR before the stop, split by router state x gap bucket x shape; EP card shows the ladder instead of one 20-day dot

- ep.json study.ladder; EP card = horizon ladder per gap bucket with a state toggle. Owner 2026-11-01: is 30 days the right checkpoint for EP/dEP?

### RB_OPS — [Haiku + Sonnet] Nightly pipeline & ops safety: dependency order (fno_symbols, surveillance, auction flags, 2y footprint strips, structure, lanes, decisions, ledgers), 2027 nse_holidays.json fix, freshness/stale states

- refresh_all.py runs in strict dependency order so decisions.json is built from same-session inputs (never stale from prior run); failed runs emit explicit BUILD_DEGRADED / STALE state, never 'no opportunities'
- Fable §2.1 operational fixes: (a) update web/tools/nse_holidays.json with 2027 NSE calendar and make stamps.is_trading_day fail-safe with explicit warning instead of raising a pipeline-halting exception on 2027-01-01; (b) wire nightly fno_symbols.json refresh and surveillance.json age check (< 5 days); (c) include auction-aware footprint_build refresh so on-disk footprint JSON strips never serve stale pre-auction LS

### TR_WEAKNESS_DIAGNOSTICS — Diagnose data, selection, entry, fill, follow-through and exit weaknesses from saved calls

- Source-backed breakdown by supported setup/teacher/state/entry-style/liquidity/evidence fields; distinguish observations from causal hypotheses. Include counts,correlated-event caveats,uncertainty and declared matched controls/costs. Rank review candidates by net impact and evidence, with call links/counterevidence and independent arithmetic check. Linked desktop diagnostic view; insufficient cohorts remain insufficient. No automatic rule,selection or sizing change.

### IPO_OUTCOME_STUDY — IPO-base outcome study, same design as EP_HORIZON_LADDER: per Chhirag class x listing-age bucket x router state; fillable entries at base breakout / initial-high breakout; horizons D3/D5/D10/D20/D40; MFE; share reaching +2 ADR before the base low; IPO screen card "what usually happens after this base"

- ipo.json study block; card on the IPO screen. Owner 2026-11-01: why is there no such study for IPO bases?

### RB_FINAL_AUDIT — [Opus + Fable] Final audits: engine (data truth, no look-ahead, fills), AI (calibration, leakage, honesty), tool (nightly run end-to-end), usability + UX (screenshots every tab, first-time-user walk, ADHD load)

- all four audits PASS with evidence files; open defects zero or parked with reason

### TR_PATCH_VALIDATION — Validate proposed weakness repairs against frozen baseline and later-session or forward-paper evidence

- Existing experiment ledger records versioned hypothesis,baseline,one intended change,controls,source/code/costs and predeclared adoption/rollback criteria. Regressions+appropriate chronological validation; no spent holdout reuse, ambiguous fill invention or PE testkit/sprint/forward-paper gate bypass. Demonstrate reproducible comparison and guarded pending/insufficient/decision/monitoring paths. Later-session or forward-paper evidence precedes any authorized adoption; workflow DONE is not candidate approval.

### YOUNG_IPO_BLINDSPOTS — Make SatMaps see IPOs in their first 20 sessions: post-listing volume baseline, no-SMA20 near-pivot path, IPO_INITIAL lane for early-breakout classes, capacity from since-listing turnover, young-listings footprint strip + sector map

- 5 verified causes fixed as versioned rule IPO_YOUNG_V1 (old behaviour kept); new fields EXPERIMENTAL/attention-only; ZETWERK/JPL/TONBO/RENTOMOJO before->after for session 2026-11-03; no-look-ahead tests. Owner 2026-11-04: would Zetwerk, JPL, Tonbo, Rentomojo be caught on top priority?

### IMPECCABLE_RECHECK — Delta audit and parent screenshot acceptance after UI repairs and study integration

- OwnerNov4 desktop scope: delta recheck with complete1280/1600 light/dark screens, populated/empty studies, keyboard,200percent text scaling and full interlink chain. Mobile-only nav/hero nodes are parked and do not gate desktop acceptance. Preserve audit history and report scoped scores without implying mobile or whole-product WCAG certification. Preserve native newsprint and every route.

### PE_FORWARD_PAPER — Freeze PROMISING-IN-STATE triples from design/data/pe_forward_candidates.json as forward-paper lanes, score nightly, show on LAB

- lanes frozen pre-session; nightly scoring; LAB table

### V05 — Prove historical replay and availability-time joins

- A frozen set of historical sessions reproduces byte-stable source manifests and semantically stable payloads from data available at each decision time.
- Future-input invariance, delisted/renamed/halted symbols, taxonomy changes, warmup gaps and source revision fixtures pass.
- Every fitted transform is trained only on its training interval and serialized with code, formula and source versions.
- A readiness report lists usable history per feature; insufficient history stays unavailable and cannot be silently imputed into a production score.

### PRESENTATION_ADAPTER — Desk v2: independent presentation store + audited adapters + deterministic v2 builder

- design/desk_v2/ exists as a NEW root: desk_v2.html, desk_v2.css, desk_v2.js, adapters/{payload_adapter,domain_adapter,saved_record_adapter}.js; no patch/copy/import/restyle/wrap/overlay of legacy rts_game.html, rts_app.css, legacy renderers, DOM or global state (SPEC greenfield boundary). rts_atlas.js renderer prohibited.
- Independent v2 presentation store per SPEC 4.1 (workspace/deskMode/selectedSymbol/selectedThemeId/hoveredId/compareIds/lens/metric/displayFilter/cohortMode/quadrant/practice) with pure reducers returning state + analytic intent; DOM handlers never calculate metrics.
- saved_record_adapter migrates legacy decision/plan records (schema v3) preserving legacy fields exactly; idempotent; emits migration_source_version/migration_target_version; no persistence wired.
- tools/build_desk_v2.cjs builds a separate design/desk_v2/desk_v2.html deterministically (twice-build byte-identical) with a manifest of inlined v2 modules; network 0; no legacy PRESENTATION file inlined (rts_game.js, rts_game.html, rts_app.css, rts_tokens.css, modules/desk_*.js, rts_atlas.js). Audited payload stores (rts_data/rts_metrics/rts_histories/rts_ohlc/rts_events) are the only legacy-named files permitted, consumed through adapters as data.
- New tests exist RED-first then green: test_v2_structure.cjs (no legacy import, one state owner, no token leaks), test_desk_presentation_state.cjs (migration changes no decision; selection survives filter; display filter changes no denominator), test_v2_payload_parity.cjs (adapter preserves payload/null/provenance semantics).

### V06 — Build hypothetical execution and outcome simulator fixtures

- Outcome rules predeclare trigger timing, maturity, horizon, costs, slippage and ambiguous-bar treatment using only observable daily-bar information.
- Independent fixtures cover gaps through trigger/stop, limit locks, no fill, partial/invalid lot, same-bar trigger-stop ambiguity, suspension and immature outcomes.
- The simulator refuses precision that OHLC cannot support and distinguishes conditional next-session plans from live signals.
- A second implementation or hand-worked fixture set reconciles fill and R-multiple results.

### V07 — Create frozen experiment ledger and promotion state machine

- Append-only ledger retains approved, rejected and insufficient experiments, including failed trials, with formula, code, sources, cohort, splits, horizon, costs and metrics.
- Chronological purged validation excludes overlapping outcome windows; the final assessment is either an untouched holdout used once or a predeclared forward-paper period.
- Promotion states are EXPERIMENTAL, APPROVED, REJECTED and INSUFFICIENT; only APPROVED exact versions may influence production.
- Any formula, feature, source, cohort, split, horizon, cost-model or code-version change automatically invalidates approval and creates a new experiment id.
- No arbitrary dynamic metric threshold becomes trading policy; promotion criteria and uncertainty are predeclared in the frozen protocol.

### V2_INTERFACES — Freeze Desk v2 interfaces: store API, view-model shape, file-ownership map

- design/desk_v2/INTERFACES.md: the exact store API (function signatures + event names from SPEC 4.1/4.2), the metric view-model field list (SPEC section 6), and the renderer boundary rules.
- design/DESK_V2_EXECUTION_MAP.md: the node->file writer map (one writer per file) + the safe parallel pairs (HEAT_FLAT_HERO || CANDIDATE_WORKSPACE; ANALYTICS_REDUCERS || QUADRANT_SEMANTICS; MONITOR_VIEW || REVIEW_JOURNAL_LIBRARY) + the css rules-block ownership blocks.

### EOD_SHELL_SOURCE_STRIP — Desk v2: shell + source strip + one-line regime context + next-action prompt

- Shell per SPEC 5 shell: workspace tabs Desk/Research/Practice/Journal (roving tablist keys), source strip (mode, as-of, cohort basis, metric version, provenance, availability), right side mode/motion/search/selected-count; 56-64px desktop row; wraps above content on narrow.
- Primary EOD action recognizable within three seconds; no chart beneath sticky chrome; body text 16px+; keyboard route/focus return works. No blank ACK wall.
- css shell/tabs/source-strip rules live in their named desk_v2.css block only.

### HEAT_FLAT_HERO — Desk v2: flat heat hero (tiles, lenses, fixed colourScale metadata, coverage)

- Flat readable industry->sub-industry tiles (alphabetical/stable) with name, one selected lens value, availability/provenance, detector evidence and eligible/total/coverage; lens control Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage.
- One colour = one selected metric; colourScale metadata {metricKey,metricVersion,domain,transform,paletteVersion,cohortBasis,validFrom,validTo} fixed across time/drill/lens; min===max neutral single-value; missing metadata neutral + 'scale unavailable: metadata missing'; coverage null when denominator unknown, never 0.
- Click/tap selects; Enter drills; breadcrumb/back restores parent; search filters display only; Inspect always visible; 44px targets; selection state in outline+label+aria, never colour alone.

### CANDIDATE_WORKSPACE — Desk v2: candidate workspace - chart, evidence rail, coach, W/A/S, inspector

- Central price chart 60-70% decision width: candles/MAs/one provenance-labelled AVWAP/base bounds/RMV tags display-only, y ticks + volume scale + crosshair/readout; pointer AND keyboard scrub; values match source bar; the 7.31% vs 6.8% depth conflict renders both labels, never one silently.
- Evidence rail three equal sections for/against/unknown; absence stays absence; each item cites source/date/raw drill; six pillars map without hiding conflicts. Context Coach in-place (non-modal desktop, bottom sheet touch).
- Decision footer W/A/S: WATCH - keep observing, ACT hypothetical plan (DIRECT/CONDITIONAL, trigger, invalidation, reason; never order/fill), SKIP requires reason; keyboard W/A/S; append-only record; visually equal weights; no-action completion valid.
- tests/test_v2_e2e.cjs candidate-subset green; chart clear of shell at 1440/1024/420.

### EOD_THEME_HERO — Desk v2: one complete EOD session - Themes heat hero -> constituent -> candidate workspace -> W/A/S

- Shell (SPEC 5 shell): workspace tabs Desk/Research/Practice/Journal, source strip, mode/motion/search/selected count; 16px+ body; no chart beneath sticky chrome; keyboard route/focus return.
- EOD hero Themes heatmap: flat readable tiles default (industry -> sub-industry, alphabetical/stable), lens control (Strength/Change/Breadth/Participation/Tightness/Catalysts/Coverage), one selected metric controls colour, versioned fixed colourScale metadata, coverage eligible/total, neutral unavailable tiles when metadata missing (SPEC theme heatmap element).
- Drill theme -> constituent -> candidate workspace is the visible path; selecting a constituent opens (never auto-selects) the candidate workspace; no forced name (brief slice 4).
- Candidate workspace: central price chart (60-70%% decision width; candles/MAs/one provenance-labelled AVWAP/base bounds/RMV tags display-only; pointer+keyboard scrub with O/H/L/C/V/source readout), three-part evidence rail (for/against/unknown, equal sections), Context Coach, inspector, W/A/S footer with SKIP reason required and ACT never claiming an order/fill.
- Source disclosure: keep rts_data.js source_disclosure/universe.basis verbatim in discovery/context; cohort not PIT; no smart-money claim. Capture desktop + narrow layouts. New tests: test_v2_e2e.cjs (hero heat -> constituent -> candidate -> decision without legacy UI).

### SELECTION_FABRIC — Desk v2: shared selection fabric (symbol/theme/compare) with hidden-selection disclosure

- Selection wired across chart, candidate queue, heat tiles, quadrant and inspector (SPEC 4.2): click/tap selects; Enter/Space activates; Escape closes transient inspector/coach and returns focus; arrow roving focus; Home/End; C toggles compare on eligible visible entity; / focuses search; shortcuts ignored in inputs/dialogs.
- Touch: 44x44px targets and a visible Inspect affordance on every tile/point/card; long press never the only path. Hover previews with named tooltip; selection persists independently; selected = 2px outline + label + aria-selected; hover = 1px only; colour never the sole carrier.
- Hidden selection: a selection hidden by lens/filter renders a persistent 'Selected: SYMBOL - hidden by [lens/filter]' chip with show selected / clear selection; never silently cleared (SPEC 3).
- Pixel interaction budget honoured (selection 120ms, tooltip 120ms, panel 180ms, camera 240ms max); reduced-motion removes movement but keeps outline/labels/state announcement.
- Overlay fabric + P1 pin/compare tray (owner directive 2026-09-21; law in design/DESIGN_OVERLAYS_20260921.md): the pin/compare surface opens and closes inside the same screen as a pop-up - never a fixed section, never a route change; one overlay at a time; visible Close + Escape + backdrop click; focus trap and focus return to the invoker; aria-modal + labelled; reduced-motion parity; never auto-opens; state (pin set, compare set, filters, records) survives open/close. Tray holds the pinned name plus up to two compare entities with synchronized cursor and named scales (SPEC 4.2 / chart element). Conversions queued in the note: P2 decisions drawer, P3 queue picker, P4 why-this-group evidence, P5 W/A/S forms onto the same primitive (behaviour frozen).
- Overlay primitive built early as a standalone slice (views/overlay.js, styles/overlay.css, tests/test_overlay.cjs - new files); boot wiring rides this node.

### ANALYTICS_REDUCERS — Desk v2: descriptive analytics reducers (pure) per SPEC table + proposed detectors config

- adapters/metrics_reducers.js implements EXACTLY the 8 declared reducers (median_rs63_pp, delta5_median_rs63_pp, breadth_above20, delta5_breadth, median_rvol20, rmv_distribution, event_count, observed_value_concentration) with matched-member rules and valid/total denominators; absent inputs -> unavailable with reason (SPEC 5 table).
- HOT v0 / EMERGING v0 shipped only as PROPOSED/UNCALIBRATED configs with components/near-misses; INSUFFICIENT_DATA / MIXED honest states; no label when coverage floor absent; never rank/filter/size.
- tests/test_metrics_reducers.cjs covers each reducer happy-path + missing-input path + matched-set path; RED-first.

### QUADRANT_SEMANTICS — Desk v2: raw tightness/activity quadrant (x reversed raw RMV, y continuous rvol20, unplaced list)

- Raw continuous scatter: x = raw RMV/tightness from its declared source/version REVERSED so higher contraction is right; y = rvol20 continuous; axis labels state definition/unit/domain/direction/source/session; actual available domain, no invented cutoff/percentile/normalisation/zero imputation (SPEC quadrant element).
- Point with one missing coordinate omitted from plot and listed in 'Unplaced (N)' with metric-specific reasons; both missing stays there. No semantic four-quadrant action gates; research guide dashed lines only when not ledger-bound.
- Trails off by default; enable only when PIT history exists for every plotted observation, session control explicit, future dates excluded; otherwise unavailable (no trail).
- Shared selection with chart/theme; keyboard lasso checklist (focus point -> Space mark; arrows; Space toggle; Enter opens list; Escape clears). New test test_quadrant_semantics.cjs (x raw/reversed/labelled, missing not plotted, no cutoff gate, no future trail).

### THEME_HEAT_SEMANTICS — Desk v2: theme heat semantics - descriptive reducers, fixed scale, proposed detectors (display-only)

- Declared descriptive reducers implemented where exact inputs exist (median_rs63_pp, delta5_median_rs63_pp, breadth_above20, delta5_breadth, median_rvol20, rmv_distribution, event_count, observed_value_concentration) with formula/window/version/source, eligible/total/coverage, cohort basis, unit, provenance per card; absent inputs render unavailable (SPEC 5 heat + section 6 schema).
- One colour = one selected metric; colourScale metadata {metricKey,metricVersion,domain,transform,paletteVersion,cohortBasis,validFrom,validTo} fixed across time/drill/flat/pixel/iso/list within its version; min===max renders neutral single-value; missing metadata renders neutral tiles + 'scale unavailable: metadata missing'; coverage null when denominator unknown, never 0.
- HOT v0 / EMERGING v0 shipped only as PROPOSED/UNCALIBRATED display detectors with components and near misses; no label when coverage floor absent (INSUFFICIENT_DATA / MIXED honest states); never rank/filter/size/action.
- Pixel/isometric/list lenses produce identical metric values (parity); new test test_theme_heat_semantics.cjs (one metric drives colour; no silent rescale; coverage present; flat==lens values; selection syncs).

### V08 — Specify and evaluate COIL evidence

- Formula specifies RMV windows, slope, chop, inside bar, dry-up, units, ties, warmup and missing-history behavior with numeric fixtures.
- A same-context fixture distinguishes falling RMV from permanently low RMV without asserting predictive value.
- Production receives raw evidence only until the exact experiment version is APPROVED; rejected or insufficient variants remain in the ledger.

### MONITOR_VIEW — Desk v2: Live Monitor (observe predeclared plans only)

- Reads adapted domain state only: plan status, trigger/invalidation conditions, approved source condition, last observed state, evidence timeline; no create-plan action; links back to the EOD decision.
- Source absence = UNAVAILABLE; no order/fill/chase/live-data implication; e2e monitor-subset green.

### V09 — Specify and evaluate activity and distribution evidence

- Formula specifies reactor, streak, divergence, net pressure, direction, windows, units, warmup and missing-delivery behavior with numeric fixtures.
- Fixtures cover flat-price elevated activity, one-day spike, down-direction distribution and missing source data.
- Labels say activity/pressure proxy and include the strongest distribution case; they never claim institutional identity or buying intent.
- Production influence requires APPROVED exact experiment version.

### REVIEW_JOURNAL_LIBRARY — Desk v2: Weekend Review + Journal + Library (search-first, cited)

- Weekend: decision timeline, frozen evidence, calibration/source cards, journal entries; review never mutates pre-reveal decision; decision/reveal linkage one-to-one.
- Library: search-first, cited, collapsible secondary reading - never a wall before a decision; e2e review/journal subset green.

### V10 — Specify and evaluate thrust and base structure

- Local range gauge specifies window, percentile, units, green definition, ties, warmup and missing data; it makes no closed-source reproduction claim.
- Thrust and base structure have independent formula fixtures and versioned experiments; the old 1.5x ADR band is honestly renamed or removed.
- Production influence requires APPROVED exact experiment version.

### PRACTICE_PIT_BUNDLE — Practice: declared PIT bundle from frozen stores + no-leak verifier

- tools/build_practice_pit_bundle.py -> design/data/practice_pit_bundle.json + manifest (deterministic; --check byte-identical); every visible field date-provable <= asof; no as-of-final-session field in non-final bundles.
- tools/verify_practice_pit_bundle.py: independent leak check (visible values <= asof; reveal only where outcome exists; deterministic recompute); exit non-zero on any leak.

### V11 — Run frozen H1-H7 evaluation with conditional H6

- H1-H5 and H7 use the frozen protocol with predeclared metric, horizon, comparison, uncertainty and sample floor; results are APPROVED, REJECTED or INSUFFICIENT.
- H6 first checks point-in-time fundamental source coverage. If absent, H6 records INSUFFICIENT-SOURCE and remains a deferred experiment without fabricated values or blocking unrelated hypotheses.
- Conjunctions report incremental contribution versus components and correlated inputs; rejected and insufficient results remain visible.
- Only exact APPROVED versions may be exposed as calibrated or affect production; changing inputs forces rerun under V07.

### PRACTICE_VIEW — Desk v2: Practice session (blind PIT -> W/A/S -> labelled reveal + process rubric)

- One blind PIT candidate per session; source/date visibility indicator; chart/evidence rail; W/A/S; reveal AFTER pre-reveal decision only, evidence-labelled, never edits the decision; no P&L/speed/streak; no daily requirement.
- Practice availability declared by bundle state (never faked); career stages never lock Desk/research; tests/test_practice_pit.cjs RED-first green.

### PRACTICE_PIT — Desk v2: Practice apprenticeship on a declared PIT bundle + Career process exercises (no lockouts)

- One blind PIT candidate per session: source/date visibility indicator, chart/evidence rail, W/A/S decision, then evidence-labelled reveal and process rubric; no future bars or post-session membership reachable before reveal; reveal never edits the decision (SPEC practice element).
- Practice availability declared by bundle state, never faked; no daily requirement; no P&L/speed/streak score; career stages (Analyst/Trader/Desk Lead/PM/Founder) are process exercises that never lock Desk/research tools.
- New test test_practice_pit.cjs (future data unreachable before reveal; reveal does not mutate decision; no stage lockout).

### HUMAN_USABILITY — Desk v2: human usability protocol (V00E matched-session) - artifact/human status recorded separately

- Run the V00E matched-session protocol against the completed Desk v2 artifact; record task time and decision error separately; directional conclusions only.
- Results remain UNVERIFIED until conducted; artifact ships labelled human-usability unverified; artifact-complete and human-verified status recorded separately (R5/R11).

### V12 — Build EOD Desk with honest cohort and no-trade states

- EOD Desk presents the six-pillar evidence ladder, shared cohort, universe and filter trail across concise and detailed densities; counts reconcile at each candidate-family branch and disclosed overlap.
- Zero opportunities, restrictive filters, stale data, missing evidence and calibration pending have distinct explanations; none falls through to an arbitrary top candidate.
- Approved evidence, raw evidence and unavailable evidence are visually distinct; strongest contrary fact and invalidation are visible before drill-down at T1, with raw provenance at T2.
- The dominant command panel renders WATCH / ACT / SKIP with W / A / S hotkeys. It records hypothetical plans only, preserves user decisions against computed suggestions, and supports intentional no-trade completion.
- BRIEF, DECIDE, REVEAL and REVIEW are calm historical-session phases. Supply and heat remain UNAVAILABLE in core; neither can generate a personal-size, broker-order or executable-fill claim.

### V13 — Build candidate rows: eligibility and evidence without personal-money claims

- Candidate rows separate eligibility, opportunity evidence, uncertainty and plan state; an ineligible or unknown-safety name cannot become actionable through score or rank.
- Fresh-momentum and proven-leader-pullback families remain selectable with overlap disclosed; no universal serial funnel excludes either family.
- Rows show T0 decision summary, T1 counterevidence/invalidation and T2 provenance. Any composite is labelled APPROVED, EXPERIMENTAL, INSUFFICIENT or UNAVAILABLE with its exact version.
- Current authorized policy remains a safety guardrail. Core renders normalized historical risk and unavailable supply/heat rather than personal sizing, account balances or order instructions.
- The table is a concise professional candidate surface; lifecycle state and filter trail are visible without role-playing framing.

### V14 — Build theme and regime context with an accessible Quadrant

- Theme, regime and quadrant context share selection, cohort, filter trail and date with the working surfaces; context is secondary to the current EOD, live-monitor or review task.
- Quadrant has explicit axes, boundaries, units, raw/composite mode, missing-data state and keyboard access; no action label appears without APPROVED evidence.
- Session changes preserve identity and interpolate layout only between observed states; direct date jump, pause and reduced-motion modes retain all analysis.
- No marquee, moving click target, perpetual motion, reward animation, fictional-world metaphor or unsupported authoritative number exists. Visual richness follows evidence quality, never signal strength.

### V15 — Build Plan Dossier, simulated lifecycle, journal and Replay / AAR

- The Plan Dossier, journal and Replay / AAR operate only on simulated historical scenarios and hypothetical plans; they do not manage personal-account state, cash, commitments, portfolio heat, broker orders or claimed real fills.
- Each simulated scenario keeps its decision, rationale, contextual stance revisions and reveal evidence append-only. A later reveal attaches evidence without changing the pre-reveal record.
- The plan presentation reports stop distance, current normalized risk and gap exposure as separate fields. Widening a stop cannot appear as improved health.
- Stance confirmation or revision records a reason; an after-action review describes the historical outcome and its evidence state without issuing an executable instruction.
- Live Monitor watches only predeclared EOD plans for trigger, gap-through / no-chase, invalidation, safety and data state. It never sends orders; an unapproved source remains UNAVAILABLE.
- Dossier, EOD Desk, Risk Review, Replay / AAR and Weekend Review retain the full candidate set and filter trail, including no-trade and skipped candidates.

### V16 — Build Replay / AAR, blind runs and pre-outcome decision controls

- Replay / AAR supports blind, deterministic historical sessions: compare candidates, record WATCH / ACT / SKIP before reveal, then inspect the evidence-labelled outcome without mutating the frozen source session.
- Pinned comparisons synchronize a past-date cursor and show structure, liquidity, missing evidence, theme overlap, invalidation and filter trail with keyboard and reduced-motion parity.
- Gap-through, no-chase, lock, no-fill and same-bar ambiguity use the one V06 execution model. A replay never turns daily OHLC into an ACTUAL fill or a simulated plan into an order.
- Historical chapters may later measure process accuracy, evidence handling, task time and traceability. They cannot reward P&L, pressure activity or lock an analytical tool.

### V17 — Render provenance-correct chart events and historical bases

- Breakout and failed-poke markers use correct event date, availability time and base identity with no future leakage.
- Historical base overlays read the canonical store and state whether the then-current predicate matched; analog and overlay consumers share one implementation.
- Rendered coordinates and accessible event lists match source events across gaps, nulls and long histories.

### V18 — Render accessible RMV and activity histories

- T2 sparkline/gauge views declare exact series, dates, domains, units, gaps and experimental/approval state.
- Accessible tables/text provide equivalent values and missingness; charts do not imply institutional intent or interpolate missing observations.

### V19 — Pass accessibility, interaction performance and timed-correctness gates

- Normal text contrast is at least 4.5:1; non-color status, visible focus, semantic drawers/dialogs, focus trap/return, keyboard parity and assistive labels pass on every final surface.
- Reduced motion preserves every analytical task; no idle animation remains; target-hardware frame and input timings meet the frozen V00A budgets on declared density.
- Representative beginner and pro users complete normal, no-trade, missing-data and unsafe-name tasks within the vision targets and correctly explain eligibility and invalidation.
- Failures record task, viewport, timing and correctness; visual polish alone cannot pass this node.

### V20 — Unify professional modes, disclosure and production approval rendering

- One approved disclosure specification defines T0 / T1 / T2 across EOD Desk, Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR; it composes V25 declared-plan monitoring, density changes layout only and settings stay outside primary decisions.
- Every scalar, label or composite shows APPROVED version provenance or explicit EXPERIMENTAL / INSUFFICIENT / UNAVAILABLE state; hidden duplicates are removed and raw evidence remains inspectable.
- Live Monitor renders only predeclared-plan observations. An unapproved source is UNAVAILABLE; no working surface sends orders, claims fills or invents a live signal.

### V24 — Optionally prototype the off-by-default career progression overlay

- V24 remains PARKED and post-core until core playtests justify an off-by-default experimental career overlay: Junior Analyst, Trader, Desk Lead, Portfolio Manager and Fund Founder.
- Progression may provide exercises, guidance, cosmetic presentation and process summaries. It cannot hide analytical tools, alter risk, reward P&L, penalize rest or pressure the user to trade; disabled progression preserves every working-tool capability.
- The deterministic historical-scenario chapters map Junior Analyst to six-pillar evidence classification; Trader to plan, trigger, invalidation and Live Watch; Desk Lead to prioritization, theme exposure and Risk Review; Portfolio Manager to regime allocation, review and experiments; Fund Founder to operating model, compliance and research pipeline.
- Chapter progress measures process accuracy, evidence handling, task time and traceability, never P&L. The source bible is the feature matrix, graph and historical-session corpus; the adapted MIT pipeline is Source analysis, Concept, World/system design, risk-matched whitebox loop, Art direction, Production and QA.
- Any experiment uses the V00E matched-session protocol and preserves full core behaviour when disabled.

### V25 — Build declared-plan Live Monitor with offline fixture and unavailable states

- Live Monitor accepts only a predeclared EOD ACT plan and reports trigger, gap-through / no-chase, invalidation, safety and data state. It has no order action, broker integration, personal-fill record or implied execution.
- Offline fixtures cover AVAILABLE approved-source observations and explicit UNAVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION and BUILD_DEGRADED states. An absent or unapproved source never fabricates a signal.
- The same append-only decision, planType, evidence/provenance statement and non-color accessible state render in Live Monitor, EOD Desk, Risk Review and Replay / AAR.
- Named live-source activation remains PARKED in V95 and nonblocking for release; daily OHLC remains MODELED or ambiguous, never ACTUAL fill evidence.

### V26 — Verify the release-blocking core honest-state matrix

- V26 is the release-blocking core honest-state matrix for the canonical V00E dimensions and V25 declared-plan monitoring across EOD Desk, Live Monitor, Weekend Research / Investment Committee, Risk Review and Replay / AAR.
- Core fixtures separately cover gap-through, same-bar trigger/stop ambiguity, LOCKED_MARKET, NO_FILL, FILL_UNKNOWN, MISSING history, STALE source, WRONG_SESSION, DUPLICATE_SESSION, BUILD_DEGRADED and UNAVAILABLE supply/heat.
- No matrix cell collapses ambiguous evidence into pass/fail or labels daily-OHLC modeling as ACTUAL. Every cell includes a non-color indicator and accessible equivalent.
- The matrix verifies the same append-only decision record, reveal attachment and T0 / T1 / T2 evidence/provenance statement through every working surface, including Live Monitor UNAVAILABLE for an unapproved source.

### V21 — Run earnings dual-tag observation before any flip

- Exactly 20 eligible chronological sessions retain old and proposed tags, source coverage, shortlist differences and matured outcomes under a frozen experiment id.
- Absent point-in-time earnings/fundamental source records INSUFFICIENT-SOURCE and parks the flip without blocking unrelated release work.
- A flip requires APPROVED evidence under V07 and a rollback artifact; otherwise current behavior remains.

### V23 — Prove professional-core release closure, migration, offline parity and rollback

- Scenario matrix covers normal, empty, stale, missing, unsafe, immature, skipped, long-content and offline states across EOD Desk, V25 Live Monitor, Weekend Research, Risk Review and Replay / AAR.
- Saved Watch / Act / Skip records, hypothetical plans, lifecycle notes, decisions and replay history migrate with versioned forward/backward fixtures and no silent loss.
- Generated offline artifact matches served functionality, source/security state and supported history with no network requests; payload/performance budgets pass.
- A rehearsed rollback restores the prior artifact and saved-state schema; release manifest pins code, data contract, experiments, assets and checks.
- Cutover remains blocked until all dependencies are DONE; parked V90/V91/V93/V94/V95/V96 and conditional earnings V21 do not block preservation of current authorized behavior. The release closure covers source licensing, the baseline-screen three-second recognition check, and every shipped honest state.

### V22 — Cut over only after the professional-core release gate

- Old surfaces are removed only after V23 evidence is archived and the new professional workflow covers their declared scenarios.
- Cutover retains the self-contained offline artifact, source/provenance detail, hypothetical-plan and decision history, unavailable-state handling and rollback path.
- Post-cutover smoke test repeats safety, migration, accessibility, timed correctness and offline checks against the release manifest.

### V27 — Expand post-core honest-state scenarios beyond the release matrix

- The remaining 35-scenario expansion adds cases only after the core matrix and release closure are evidenced.
- Each added scenario preserves the V00E canonical state dimensions and cannot weaken an existing disclosure or evidence distinction.

### V28 — Add the GURU FILE cited-tips layer (vault concepts + ingested transcripts; display-only)

- Owner directive 2026-09-20: the trading-brain concepts and the ingested Umang/stocksgeeks transcripts surface in a separate GURU FILE layer so tips never overlap the default engine; built only at this later graph stage, after cut-over.
- Deterministic data path: tools/build_guru_tips.py emits a frozen design/data/guru_tips.json (+ sha) from the trading-brain vault; every tip cites its raw source path and carries source tier (SPINE / SECONDARY / SUPPORTING / OUTSIDE), horizon tag (swing / intraday / positional; desk defaults to swing, intraday shows as contrast only), verbatim numbers with ASR flags, and applies_to tags; contradictions between sources are shown side by side and never resolved.
- Display-only: tips cannot influence eligibility, ranking, confidence, sizing or labels; no scores, no color-only cues, no AI-generated conviction prose; every tip is text-backed with an accessible row and a display-only, never-a-trigger statement.
- Provenance separation per SPEC_INTRADAY_LIVE_20260920.md: Manas core rules and outside-voice context are never relabeled; prerequisites (Umang transcripts ingested transcribe-first into the vault; concept-selection pass recorded) complete before this node starts.

### V29 — Build the intraday trigger lane: Strong Start / Busted / Spot Burst rule engine (offline fixtures first)

- Owner directive 2026-09-20: the deterministic rule framework and the Fyers host spec form the canonical pair for the intraday lane (no third summary doc); the deterministic engine decides facts via PASS/FAIL/WATCH state machines, the LLM/UI only explains and never overrides a failed rule.
- Built offline-first on fixtures (synthetic 1-min/15-min series per the host spec acceptance): Strong Start / Busted / Spot Burst state machines with config-driven thresholds; every numeric tagged UNCALIBRATED until the falsification pass (4.5R / ADR / thrust / time-window hypotheses) is ledgered; risk/sizing constants (daily risk %, allocation, max positions, stop-out cutoff) stay withheld behind owner policy (V91/V96).
- Live mode requires the V95 owner activation; until then fixtures only, 200-symbol basket honesty (off-basket = 'not tracked live'), no pull-forward of parked live-feed work. Threshold conflict to resolve before calibration: the spec's max_gap_pct 0.10 ceiling vs the source guidance to avoid gaps already 5-6%.
- Provenance separation held (Manas core != Umang context; context downgrades a valid trade, never upgrades an invalid trigger); no desk-face additions: the lane lives in its own screen/block and must not grow the ticket/dossier density or the payload budget (reconciliation slice first).

### V30 — Add the extension-risk lens (AVWAP/EMA21 stretch in ADRs; display + exit-side first, rank only after promotion)

- Owner question 2026-09-20 ('do we need an extension-risk filter?') recorded as a deferred lens, not a build: this fills the #1 gap named by the concepts-coverage review (the exit/ride half) and rides the primitive the desk already draws (AVWAP) - it is NOT a discovery filter.
- Primitive reuse, never restated: avwap_extension_adr = distance from the anchored VWAP in ADR units (the same primitive momentum_burst already caps at max_avwap_extension_adr 3.0), plus ema21_distance_pct/adr_pct, run-in-ADRs and up-close-streak axes; buckets LOW/ELEVATED/HIGH with all thresholds as parameters (R14) set by calibration, never by the builder.
- Doctrine gates: display-only first (dossier/NAME card + the EXIT sheet + the T2 raw grid - numbers on cards only, never a chart overlay, never ticket-face density growth); extension NEVER filters discovery because EP entries are extended by construction, and the source's own staging is honored (first extension often tradeable, the SECOND extension is the biggest warning). Any ranking/penalty integration (entry_quality) requires the promotion-bar record + owner gate - only VALIDATED_PRODUCTION_RULE may rank or filter.
- Cross-desk axis consistency: when the unidesk stage-1 feature lands, the SatMaps metrics builder carries the same axis so both desks show one definition; the bucket study over the frozen event store (data/market/research/events) runs as a ledgered measure before any wiring, and the two axes are published never folded (confidence + extension).
- Owner observation 2026-09-20 (WELENT case: a strength-only discovery rank can present an extended name as actionable - WELENT on the frozen tape: +12.0% above EMA21 = 2.2 ADR, +22.6% above EMA50, +47.8% off the 40D low, close +17.7% above its EP AVWAP, ED low broken 2026-08-05, quality Weak): extension DOES modulate discovery presentation. CORRECTED RULE - extension never hard-EXCLUDES a name (hiding kills the pullback-watch flow the EP first-pullback entry depends on, and the source's own staging trades the first extension), but every discovery row must carry the stretch STATE (label now, display-only) and rank DEMOTION is allowed only after the bucket study shows monotone degradation plus the promotion bar (only VALIDATED_PRODUCTION_RULE may rank or filter). The moment-gate (wait for pullback / size down), not the name, is what extension governs.

### V31 — NUANCE + SIGNAL LAYER: the vault tips compile into deterministic signals that refine selection and management

- AMENDED 2026-09-21 (owner directive, verbatim: "so signal layer as well"): the tips are BOTH a reading layer and a SIGNAL layer. Every tip that can be grounded verbatim compiles into a deterministic signal spec (predicate over the desk's frozen inputs + exact wording + citation) that FIRES on the desk: fired/not-fired read-outs on the dossier, signal badges on tickets, management lines on the ENTRY/EXIT sheets, and gate/ranking refinements where the source is explicit. Evidence ladder applies: declared/uncalibrated until a study promotes it; nothing fabricated, nothing silent.
- Each encoded nuance is a named deterministic predicate with a verbatim citation (raw vault path + tip id), SPINE first.
- Nuances refine selection (eligibility gates / ranking inputs) and management (ENTRY/EXIT sheets, Live Watch, invalidation) as DECLARED, cited rules - never silent changes; any nuance that changes a verdict or rank is tagged NUANCE-* with its evidence state (declared, uncalibrated until studied).
- The GURU FILE surface shows per name which nuances are in play and which filter each refined (words + citation, no colour-only cues); the full catalog stays reachable.
- No fabrication: a nuance that cannot be grounded verbatim in the vault does not ship. No P&L gamification anywhere.
- First slice = the nuances that already have a desk vocabulary home: Busted ordering (daily setup first), Big Red Day reclaim + its age/crossed exceptions, consolidation-vs-20DMA quality, extension staging (second-extension warning), plus explicit traceability wiring of the existing no-chase / wide-stop / thin-liquidity reasons back to their tips.

### PE_LOCAL_HARNESS — Local neuro-symbolic harness (doc v2 sec 10): read-only tools over regime/candidates/risk for a local OpenAI-compatible model; EOD exploratory 18:00-21:30 only; veto/downgrade only. DEFERRED until a lane is PROMISING live. First unpark use = Reg 30 PDF extraction (REG30_DRIFT_STUDY), not chart audit

- harness audits <= 15 finalists in < 3 min; cannot change size or stops; MODEL_WORK_LOG line per run

### V90 — Owner activation: nightly vision-chain fresh reads

- Activation requires a named source contract, freshness limit, failure behavior and owner approval; it is outside V2 cutover.
- Decision: Owner enables the upstream nightly chain and names its source/freshness/failure contract.

### V91 — Owner policy: new cash/leverage, regime multiplier or risk defaults

- Until approval, current authorized policy remains and invalid inputs fail closed; this node cannot block safety fixes or V2 cutover.
- Decision: Owner explicitly approves each new money-policy value and scope.

### V92 — Legacy Band-1 multiplier proposal

- Replacement links are explicit; SUPERSEDED never satisfies another node dependency.
- Decision: Superseded as an executable task by V03 plus parked policy node V91.

### V93 — Upstream intimation route for EP_AHEAD

- Activation requires coverage, provenance, freshness and failure fixtures; absence does not fabricate dates.
- Decision: Upstream provides point-in-time intimations with availability timestamps.

### V94 — Owner-approved deeper filings history backfill

- Activation records effective coverage, omissions, provenance and reproducible backfill manifest.
- Decision: Owner approves source, cost and coverage target.

### V95 — Live Fyers and premarket/intraday scope

- Live scope defines credentials boundary, freshness, outage behavior and offline separation; it is not part of nightly V2 cutover.
- V95 remains PARKED and nonblocking until an owner-approved, versioned and attributable live source exists. Any future integration monitors predeclared EOD plans only, sends no orders, and renders UNAVAILABLE when its source contract is absent.
- Decision: Owner opens a separately scoped live session and feed contract.

### V96 — Owner policy: game-mechanics constants and data sources

- V96 remains PARKED. Supply, heat, personal fills and risk constants are UNAVAILABLE in core; no cap or default is supplied.
- A later owner policy must not turn a historical training decision into a personal holding, broker order or claimed actual fill.
- Decision: Owner policy remains parked: any future supply, heat, personal-fill or risk-constant policy requires an explicit approved record. Core provides no cap, default or broker integration.

### PRESENCE_ENGINE — Presence lane: footprint-first T-1 signature rank of the whole universe (presence.py, presence.json, 26-Oct replay fixtures)

- web/tools/test_presence.py 24 tests; 2026-10-26 replay: ACUTAAS PRESENT #1, HILINFRA IGNITED #5, MAHLOG negative row; no look-ahead; never emits ACT; windowRows = full results-in-1..3 join, no top-N

### PRESENCE_HINDCAST — Nightly hindcast + archive of ranked Presence rows and exclusions; PRESENCE_HIT/MISS/FALSE; INTRADAY vs OVERNIGHT filing split; refresh_all wiring

- test_top_movers_audit 44 + refresh tests 31 pass; archive carries rank/tier/score/exclusion per row (DPC review check 4); presence.json.hindcast written by the audit and carried across rebuilds

### PRESENCE_UI_W1 — COMMAND revamp wave 1: Presence panel, attention grammar (blue = ACT only), kills, one breadth number

- 1600x1000 screenshot matches UI_FINAL_VISION_AUDIT section 4 wave-1 done-test; 26-Oct replay lights ACUTAAS + HILINFRA; zero --signal fills outside ACT rows

### PRESENCE_WEIGHT_FIT — Dynamic signal contract D4-D5: fit Presence weights/thresholds from the live hindcast every 20 sessions; auto-demote decaying cells

- design/data/presence_weights.json with fit date and n sessions; panel shows the fit date; a cell with rolling-12m lift <= 0 stops lighting | calendar-gated: needs >= 20 live scored hindcast sessions (not replay)

### CHOP_BACKTEST_PHASE1 — Candidate-setup discovery study, 12 families from the owner docs, last 250 sessions, fillable entries, control-matched lift

- CANDIDATE_SETUPS_STUDY_2026-10-28.md with family | N | lift | CI | q | verdict; no registry change; survivors become lanes with ledgers, never PROVEN by the study

### DISCOVERY_REASONER — Discovery-and-comparison reasoning layer over the Presence pool (DECISION_ENGINE.md section 2-4): dossiers, recruit outside READY/WATCH, countercase, published decision contract

- Deferred until Presence hindcast has >= 20 live sessions; then evaluated against the deterministic ranking on the same as-of pool (DECISION_ENGINE section 6) | absorbs EGE_D (same investigator; EGE plan name)

### EGE_W0 — Profiles (BAL/HIGH/ULTRA) + lane-keyed ledger + registry byCell; delete hardcoded risk copies

- suite green; grep no CAPITAL, RISK_PCT; portfolio_sim accepts ULTRA 2/12/8

### EGE_W1 — Official flow feeds wave 1: results backfill Dec-25..Jun-26, short-selling leg, shareholding, pledge, SAST

- month/quarter coverage tables; feed_registry OK; fixtures

### EGE_W2 — Flow & microstructure feeds wave 2: AMC portfolios, NSDL FPI, participant OI, FII/DII, SLB, F&O ban/MWPL, IPO subscription, index events + daily NSE price-band feed + corporate-action ex-date feed + fno_symbols.json nightly refresh + surveillance age/ASM-1 check

- Coverage + lag per feed recorded in feed_registry.json
- Fable §2.1 / §6 #9 safety feeds: (a) daily NSE price-band feed (2%/5%/10%/20%/no-band) replacing H==L circuit-lock heuristic; (b) corporate-action ex-date feed (splits/bonuses/rights/special dividends) so unadjusted ex-dates do not trigger false washout/breakout/stop events; (c) nightly refresh of fno_symbols.json (was static since 2026-09-16, required by auction.py); (d) surveillance.json staleness age check (< 5 days, enforced in replays too) + ASM-1 0.5x size cap on non-F&O names

### EGE_W3 — structure.py classics + micro-burst tells T1-T5 + flow.py scores, all UNTESTED + Gemini §C (EMA50 determination zone, break-retest, MTF ladder) + BO100 detectors (hammer/engulf/gap/MA bounce/ma_reclaim_after_failed_bo) + QES Part 6 factors

- no-look-ahead test; replay chips; includes z97PnFIPoFg zone_touch_count (==1 fresh vs >=3 depleted) and 5zPGO-10yF0 BO100 confirmation detectors
- DONE 2026-11-01 (attr-satmaps-presence-v2-ege-w3-20261101-001): structure.py classics + SMC + micro-burst tells T1-T5 + flow.py + BO100 confirmation detectors + z97PnFIPoFg count_zone_touches (fresh_first_touch == 1 vs depleted_support >= 3) verified in test_structure.py (44/44 green)

### EGE_W4 — SMC detectors (CHoCH, OB, FVG, sweep alias) + volprofile.py

- fixtures; sweep agrees with UR >=95% — folded into EGE_F (plan v2)

### EGE_W5 — Phase 2 catalyst study: EP/dEP/PEAD re-run on 4,218 backfilled earnings events, DPC 6 (§5.2 day-1 burst -> EP) fix, and Fable §6 #8 event-aware position rule ('APOLLO case')

- Pre-registered before run; BH-FDR across tested cells + ADR-unit normalization on the 4,218-event EGE_W1 earnings dataset
- PRESENCE_ENGINE_SPEC §5.2 / DPC 6: archetypes.classify_day1 routes day-1 results bursts (gap < 2.5%, move >= 2 ADR) to EP (TRIGGER_READY) instead of DEP_BURST (dEP STALKING)
- Fable §1.5 / §6 #8 ('The APOLLO Case'): test and wire the 2-way pre-results holding rule for RESULTS_AHEAD <= 2 sessions — HOLD_THROUGH at reduced size when decline is BETA_FLUSH / RETAIL_SHAKEOUT and footprint != DISTRIBUTION, else EXIT_BEFORE (Phase D D11 +0.07R/trade) with RE_ENTER on day-1 reaction above AVWAP
- EGE §M backtest-design rules enforced: (1) restrict train/test strictly to verified non-NaN feed coverage windows in feed_registry.json using the 4,218-event EGE_W1 dataset; (3) test 1.25–1.8 ADR structural stops + EMA/swing trails alongside X4/X5; (4) include 10–20 session PEAD swing horizons; (5) fit any ranker per catalyst family separately

### EGE_W6 — lanes.py + shadow ledgers + COMMAND/drawer/LAB UI

- screenshot = wireframe; blue only ACT — replaced by EGE_A (plan v2)

### EGE_W7 — portfolio_sim + allocator risk controls: BAL/HIGH/ULTRA profiles, correlated-cluster caps, one-exposure-per-stock across lanes, overnight event-gap limits, and account-cash binding constraint (no Kelly from CI-low)

- Drawdown/loss-lock report per profile (BAL / HIGH / ULTRA) + experiment sleeve
- Reconciliation §6: kelly_cap remains None (no Kelly from noisy CI-low); enforces correlated-cluster caps, max one exposure per symbol across all lanes, and overnight event-gap limits
- Fable §1.2 / §1.4 cash-binding fix: position sizing and portfolio_sim compute account cash used across open positions and report binding = 'cash' when tight stops (< 2.5%) exhaust account cash before the R-heat cap

### EGE_W8 — ML meta-labelling, ranker only

- purged CV beats baseline ranker — folded into EGE_F (plan v2)

### EGE_W9 — Dhan intraday: minute backfill, ORB, VWAP reclaim, final-hour accumulation; + intraday teacher rules: Chhirag 2-at-2 (<= 2% range at 14:00), Manas Strong Start / Busted (first 15 min), Reg 30 t+1 open fills

- minute fixtures; prereg intraday study (needs owner Dhan re-auth); BLOCKED until tools/dhan_token.py status = OK (owner runs Dhan Login.cmd)

### EGE_A — Decision record + lifecycle/maturity states + Interesting/Actionable/Suitable + dispositions; all surfaces read it; UX U1-U3

- one archived decision renders identically everywhere; failed/stale never shows as no opportunities

### EGE_W5A — WASHOUT re-run with trade-through fills, same-bar stop rule, date+stock clustering, absolute net R, QS Model A axes, X_EMA50 exit

- prereg first; touch vs trade-through reported; verdict in WASHOUT_W5A_STUDY_2026-11.md (0/234 cells profitable after costs; P1 relative lift did not replicate in 2023-25 PRE window)

### EGE_D — Investigator (DISCOVERY_REASONER): dossiers, filings diff, peers, charts, countercase, recruit outside READY/WATCH

- >=20 live hindcast sessions; same-coverage comparison vs deterministic | SUPERSEDED 2026-11-01 by DISCOVERY_REASONER (duplicate node)

### EGE_F — Expansion: SMC axes (labelled estimates), economic links, ownership-conditioned entries, SEBI masked FPI data, ML three-outcome models

- Beats simpler version on forward evidence
- EGE §M ML ranker rules: train only within pre-filtered structural candidate pools (never universe-wide stock-days), fit per family separately (never pooling opposite mean-reversion and breakout archetypes into linear models), exclude raw adr_pct from positive ranker scoring, and restrict flow/catalyst features to non-NaN coverage windows

### MASTER_REBUILD_PLAN — Master rebuild plan: single controlling plan consolidating EGE v2, Presence, UI/UX, research and proof (2026-10-31)

- owner approves; all EGE_* nodes trace to a stage in §5

## Audit and requirement coverage

| Requirement | Nodes | Evidence |
|---|---|---|
| B1 point-in-time data | V00D, V05 | availability-time schemas, historical manifest, future-input invariance |
| B2 honest execution | V05, V06 | chronological replay plus gap/lock/no-fill/ambiguous-bar fixtures |
| B3 overfit-resistant research | V07, V11 | append-only trials, purged validation, untouched holdout or forward paper |
| B4 eligibility versus opportunity | V03, V12, V13, V20 | explicit verdict and approval states; no score bypass |
| B5 India risk realism | V01, V02, V03, V15 | lots, settlement cash, surveillance, gaps and commitments |
| B6 calibration lineage | V07, V08, V09, V10, V11 | exact experiment versions and automatic invalidation |
| B7 usability/accessibility | V00A, V00C, V14, V16, V19 | measured interactions, keyboard/reduced motion and timed correct tasks |
| B8 safe cutover | V23, V22 | full dependency closure, migration, offline parity and rollback |
| Missing historical/source manifest | V00D, V05 | frozen sessions and source availability |
| Missing experiment ledger | V07, V11 | failed trials retained and exact promotion state |
| Missing counterevidence/invalidation | V00C, V12, V15, V20 | case against visible beside plan |
| Missing blind replay/journal | V15, V16 | pre-outcome decision and logged reveal/reset |
| Missing release gate | V19, V23, V22 | timed correctness, performance, offline parity and rollback |
| Missing simulation journal and after-action review | V15, V23, V22 | append-only historical decisions, attached reveal evidence, versioned migration and offline release closure |
| Professional desk modes, commands and honest states | V00E, V00F, V00A, V00B, V00C, V12, V13, V15, V20, V25, V26 | EOD Desk, Live Monitor and Weekend Research modes; Watch/Act/Skip; BRIEF/DECIDE/REVEAL/REVIEW; six-pillar T0/T1/T2 evidence; append-only plans; unavailable supply/heat; five-surface honest-state matrix |
| Live Monitor source and non-order boundary | V00D, V15, V25, V20, V26 | versioned approved source contract, predeclared-plan monitoring only, explicit unavailable feed state, no order path |
| Post-core career progression and scenario expansion | V23, V24, V27 | release baseline before the off-by-default career overlay or the remaining 35-scenario expansion |
| Source-derived design and baseline-screen validation | V00E, V00F, V00B, V00C, V23 | PolyForm audit-lens boundary, MIT workflow and screen/component/asset contracts, EOD baseline before surface multiplication, three-second main-action recognition check |
| Professional working experience and linked analysis | V00A, V00C, V12, V14, V16 | professional desk baseline, Watch/Act/Skip interaction, optional theme context, EOD workflow and evidence-labelled replay |

## Legacy absorption

| Legacy | Disposition | V2 landing | Reason |
|---|---|---|---|
| G34 | absorbed | V21 | Retains 20-session dual-tag observation and frozen flip evidence. |
| G37 | absorbed | V19 | Expanded to all final surfaces and correct contrast criteria. |
| G48 | preserved | V15, V23 | Lifecycle and rebases migrate into Dossier/release state. |
| G50 | absorbed | V13 | Declared candidate-family predicate lives in Radar. |
| G51 | absorbed | V17 | Historical bases share the canonical store. |
| G52 | absorbed-narrowed | V17 | Only mechanically defensible breakout and failed-poke events remain. |
| G53 | replaced-expanded | V05, V06, V07, V11 | Replay, execution, ledger and frozen validation are separate gates. |
| G55 | partial-cut | V08 | Inside-bar remains within COIL; duplicate power-play, burst and RS ports are deliberately cut pending incremental evidence. |
| G62 | absorbed | V08 | COIL becomes versioned experimental evidence. |
| G63 | absorbed | V09 | Activity composite becomes versioned proxy evidence. |
| G64 | absorbed-corrected | V10 | Honest local range gauge replaces closed-source reproduction claim. |
| G65 | absorbed | V00C, V20 | Disclosure grammar and production states are explicit. |
| G66 | absorbed-corrected | V13, V20 | Evidence summary cannot authorize an unapproved risk increase. |
| G67 | absorbed | V12 | Stack remains home in both densities with shared semantics. |
| G68 | absorbed-corrected | V01 | Liquidity is one fail-closed sizing input; thresholds require policy authority. |
| G69 | absorbed | V02 | Effective-dated surveillance gate. |
| G70 | absorbed-corrected | V03, V91 | Current policy is centralized; new regime money defaults remain parked. |
| G71 | absorbed | V08 | RMV trajectory is formula-tested evidence. |
| G72 | absorbed | V09 | Divergence is tested with distribution countercases. |
| G73 | absorbed | V09 | Net pressure is labelled as proxy evidence. |
| G74 | absorbed-rescoped | V14 | Quadrant begins as Board lens rather than a separate screen. |
| G75 | absorbed | V18 | Exact accessible T2 histories. |
| P3 | parked | V90 | Owner activation and source contract required. |
| P4 | parked | V91 | No unauthorized cash/leverage rule. |
| P5 | superseded-and-parked | V03, V91, V92 | Current policy service proceeds; new multiplier remains owner decision. |
| P6 | parked | V93 | Requires upstream point-in-time intimations. |
| P7 | parked | V94 | Requires owner-approved backfill scope. |
| P8 | parked | V95 | Live trading remains separately scoped. |
| G47 | absorbed | V13 | A cracked card (game mechanics S4) is the wide-base gate made visible on the card face; the gate itself is unchanged, so V13 reads G47's wideBase verdict instead of deriving a second one. |
| G61 | absorbed | V13, V26 | Scenario D3's `young: n/200 sessions` badge is the dynamic young-base rule surfaced; young stays its own state and is never merged into pass or fail. |
| G4 | absorbed | V16 | S5's gap-through refusal and scenario E3's `realistic fill = open, not pivot` restate R at the open price on the same no-chase rule; one fill ladder, no second implementation. |
| G5 | absorbed | V26 | Scenario E4's `locked: no fill possible` inherits the circuit-day volume caveat: rvol is never read at face value on a lock, and locked is never merged with not-triggered. |
| G6 | absorbed | V26 | Scenario M1's T2T/ASM event marker and X6's exit-blocked state read the circuit-ladder detector (consecutive UC, exit-only), not a new surveillance path. |
| G7 | absorbed | V26 | Scenario E2's weak-volume trigger and the Fatigued status effect read the delivery-confirmation evidence; no new volume field is invented for the card. |
| G8 | absorbed | V26 | Scenario D2's `leader in weak group` tag is the divergent-strength badge re-surfaced, neutral, with the industry rank beside it. |
| G20 | absorbed | V26 | Scenario D1's `led by 2 of 18` disclosure and D7's `theme weakened since <date>` read theme leadership persistence and concentration, not new theme math. |
| G10 | absorbed | V26 | The unsafe/locked honest-state treatment reads ASM/GSM + block-deal surfacing; a surveillance state is a state of the rules, disclosed, never folded into pass or fail. |

## Queue rules

- V2 is the default executable queue; use --legacy explicitly for the preserved legacy queue.
- Only TODO nodes whose dependencies are all DONE are actionable. PARKED, SUPERSEDED and DROPPED are terminal but never satisfy a dependency.
- A parked policy decision gates only the new policy it authorizes. Current authorized behavior remains, and invalid or missing safety inputs fail closed.
- Experimental fields cannot influence eligibility, ranking, confidence, sizing or labels until their exact formula and frozen validation run have APPROVED state.
- Changing a formula, source contract, cohort, split, horizon, cost model or code version invalidates the prior approval and creates a new experiment version.
- The graph describes future work. No TODO acceptance statement is a claim that the behavior is implemented.
- BLOCKED nodes cannot run or satisfy dependencies. Existing partial work stays IN_PROGRESS until independent acceptance; executor test results alone do not establish DONE.
- 15 Nov 2026 fields: a SUPERSEDED node carries superseded_by (node ids, or 'decision:' for an owner drop), reason (evidence, file:line) and salvage (what moved where); a carrier lists what it took over in 'absorbs'; deps_note records every dependency edit on the edge's owner; runs_on cloud|local, lane/size (cloud) and local_step (local) route open work; accepted {date, evidence} records the independent acceptance pass behind DONE.
