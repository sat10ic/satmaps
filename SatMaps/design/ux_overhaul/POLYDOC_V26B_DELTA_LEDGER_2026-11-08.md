# SatMaps master spec v2.6 edition (2) vs first ledger: DELTA ledger (2026-11-08)

Read-only audit. No code, payload, graph or other doc was changed. Only this file was written.

## Basis

- Edition 2: `C:\Users\satta\Downloads\satmaps_v2_6_master_specification (2).md` (254 lines, read in full).
- Edition 1: `C:\Users\satta\Downloads\satmaps_v2_6_master_specification (1).md` (932 lines), read in full for the diff, plus term-presence counts across both editions.
- First ledger: `design/ux_overhaul/POLYDOC_V26_UI_LEDGER_2026-11-08.md` (198 rows). Each E2 item was checked against its rows (ids 1.01 to 14.81).
- Graph: `design/build_graph_v2.json`, 172 nodes (see D-list: the first ledger says 155).
- Payloads: `web/public/data/*.json`. Top-level and setup-level keys parsed for teachers, lane_ledgers, decision_strip, kalman, market_state, presence, setups, flow_panel, exit_versions, ipo, positions_copilot. Other files checked by key-substring grep only (substring hits are marked Unverified).
- UI: `web/src` (238 non-test .ts/.tsx), grep for each term. Glossary `web/src/lib/plain.ts` has 26 term keys.
- Vocabulary: `design/ux_overhaul/UI_OVERHAUL_SPEC_2026-11-08.md` section 3; translations AUTHOR_P1 to P5.
- Reconciliation: `design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md` (98 lines, read in full).
- Captures: `design/screens/overhaul/ipo/r10_1600.png` (viewed in this pass). The other four accepted captures (tonight r14, market r5, command r5, flow r5) were NOT re-viewed here; their UI verdicts rest on the first ledger's evidence rows and on the UI source grep.
- E2 section 14 is a summary of the five pages; its page names and node tags match the first ledger's 14.x rows, so it adds no delta rows.

Markers: Certain = checked in a named file or capture. Likely = inferred from a key name or grep hit. Unverified = not checked. Verdict legend as the first ledger: IN, IN (doc-only), PARTIAL, MISSING, REJECTED (with reason).

Scope rule: an E2 item that already has a first-ledger row is NOT a delta row. Those items are listed in A0 so nothing is double-counted.

## Section A0. E2 items already in the first ledger (not delta)

- E2 1 AND-gate cliff: 1.01. L0 to L7 vector at market level: 1.07 and 1.08.
- E2 2.1 Manas pullback (>=75% above rising 20EMA, R16): 2.01. EP gap 8-12% (+3.9% D20, n=63): 2.08. Sakata stage-2 pivot (+0.55 ADR, n=561): 2.13. Dalton 94% figure (Unverified): 2.14. Tandem Low Range (TLR): 2.15 (note: its row says "no node", but SETUP_TLR now exists, see D).
- E2 2.1 Strong Start, runaway gap, Busted, dual trail, 10MA after +30%, 60% climax sale: 2.02 to 2.07.
- E2 2.2 Area of Interest, stock-nature quartet, inverted-U: 2.09 to 2.11. MBI ratios: 2.12. Thresholds (20_Ratio >75/<50, 50_Ratio >85/<60, 4.5R >400, warning day) are new detail: add to 2.12's "what would make it IN"; not a separate row.
- E2 2.3 Sakata risk neutralisation x=1/(m+1): 2.17. Situational squat matrix: 2.18. Auction lanes (Flush-Reclaim, Oops, Undercut, Shakeout, Flag, Contraction): 2.19.
- E2 2.4 Mother-child nesting: 2.20. 5-class IPO taxonomy and IPO_EP: 2.22 (IPO_EP fields ofs_pct and subscription_total are new detail, add to 2.22). Shallow-narrow: 2.23. Three IPO clocks: 2.24. Time-compression (x0.40): 2.25. First Pocket Pivot and wedge veto: 2.26. Momentum burst +4R 25%: 2.27. Chhirag lanes: 2.28.
- E2 3 Deliv_Z, Ticket_Z, absorption rule, wait-for-Day-2 (-0.07R), DVWAP120 and STEALTH chip: 3.01 to 3.06.
- E2 4.01 to 4.09: Hurst not a veto, Hurst scale, Kalman gap reset, Kalman trail, ULTRA_HIGH, STANDARD_1PCT, SHADOW_0_5PCT, 25% cap, per-stock sizing line.
- E2 5.01 one-way LLM boundary, parked VLM, Reg 30 extraction, LLM runtime: 5.01 to 5.04.
- E2 6 (module upgrade table): regime.py to 6.03; FUNNEL_GRADED to 6.02; footprint/Reg 30 to 6.04; exits tournament to 6.01 and 1.03; sizing and 2022 sanitiser to 6.05 and 8.03/13.13.
- E2 7.4 N_eff >=380 and INSUFFICIENT-N: 8.02. 2x2 process x outcome: 14.76. 25% hurdle and friction cap 20%: 14.77. W2.24 runaway gap: 2.03. W4.25 noon cutoff: 14.56. W4.60-61 Friday audit: 14.75. W6.20 Flush-Reclaim: 2.19. W7.43 GARCH stop buffer: 14.23. W8.27 EQ validator: 1.04. W3.48/W8.55 hurdle: 14.77. OLS residual alpha (W5.40, W6.04, W6.05): 11.01. W4.05 small-cap event edge: 12.02.
- E2 7.2 Pryzby row 47 15-min shakeout: 14.65. Row 38 5.0R floor: 14.43 (partial). Rows 42/44/45 delayed BE and 20%-above-5EMA trim: 1.03 and 2.07.
- E2 7.3 Dalton rows 8 (one-timeframing) is covered by the new D-row 2.15 below, not the ledger.
- E2 7.1 R16 clean/choppy trenders: 2.01. R47 max chase 1.5%: 14.51. R14 step-up: see D-3.09.
- E2 9 (not in E2; ledger rows 9.01 to 9.09 stay as edition-1 items). E2 12.1 Q1 to Q4: 9.07, 10.01, 9.03, 9.04.
- E2 12.2 items 2, 4, 6, 7, 10, 11, 12: 2.02 to 2.07, 2.09 to 2.11, 2.24 to 2.25, 2.26, 2.18 (item 10 squat), 2.17 (item 9 risk neutralisation).
- E2 12.3 Nifty 500 concentration, 30-minute disclosure, dual-shock formula: 12.01, 12.02, 12.03.
- E2 14 five pages: 14.01 to 14.81 (no delta).

## Section A1. Delta rows, E2 sections 1 to 13 (verdicts as defined above)

Columns: id | §ref | item (E2 wording, shortened) | graph node(s) (status) | payload field (y/n, file) | on new UI? | verdict | what would make it IN

| id | §ref | item | graph node(s) | payload | on new UI? | verdict | what would make it IN |
|---|---|---|---|---|---|---|---|
| D-§1.01 | §1 | Published anomalies: ~26% out-of-sample edge decay; ~58% post-publication compression | no node | n | absent | IN (doc-only) | Figures Unverified, no source cited; label Unverified if shown |
| D-§1.02 | §1 | Static support and VCP pivots fail up to 80% of the time under forced flow | no node | n | absent | IN (doc-only) | Unverified; cite before use |
| D-§1.03 | §1 | Dual-error trap: tight rules starve velocity (Type II); loose rules compound 1R stop-outs (Type I) | no node | n | absent | IN (doc-only) | Explainer copy on LAB only |
| D-§1.04 | §1 | Target asymmetric R:R of 5R to 30R to compound small capital | PE_EXITS (DONE) partial; no node for the band | n (no band field) | absent (COMMAND ruler shows buy-at, wrong-below, one-risk-up; no 5R target, ledger 14.43) | PARTIAL | R:R band sentence on the setup row |
| D-§1.05 | §1 | Polymorphic state machine ingests sectoral capital velocity | no node (no sector_vel key) | n | absent (MARKET "where the move is" is spec only) | MISSING | Sector velocity input in market_state plus a node |
| D-§1.06 | §1 | Engine instantiation keyed to stock lifecycle stage | PE_STATE (DONE, market level only) | partial: "stage" keys in setups, teachers, ipo, market_state (meaning Unverified) | absent | PARTIAL | Stage word per row and the router rule |
| D-§1.07 | §1 | Kalman replaces fixed lookbacks; stop and target geometry adjusts in real time | PE_KALMAN (DONE); PE_EXITS (DONE) | y: kalman.json (params, symbols, cols); exit_versions.json poly_be_kalman | absent (src-grep: "Kalman read: UNTESTED, PROVISIONAL" in PeEngine only) | PARTIAL | Kalman trail level on the HOLDINGS ruler |
| D-§2.01 | §2 Tier1 | Shares = floor(risk / (entry - stop)); risk 0.5-1.0% of capital (example Rs 5,000 on Rs 5,00,000) | PE_SURVIVAL (DONE); EGE_W7 (DONE) | partial: setups.json plan entry/stop; no shares key (Unverified) | absent (COMMAND ruler: buy at, wrong below, one risk up; no shares) | PARTIAL | Shares line on the stock card (ledger 14.49) |
| D-§2.02 | §2 Tier1 | Dynamic Volatility Scaling: daily swing expanding 3-4% to 8-10% cuts size; compress before earnings or macro gaps | no node | n | absent | MISSING | ADR-regime size multiplier node and a warning on the card |
| D-§2.03 | §2 Tier1 | MANAS_SVRO setup: settled volume and range breakout, EOD data only | PE_TEACHERS (DONE) | y: teachers.json setups id MANAS_SVRO | absent (TONIGHT shows 5 plain lanes; SVRO not a row) | PARTIAL | SVRO count in the TONIGHT engine drawer |
| D-§2.04 | §2 Tier1 | Swing-to-positional hunt of 1:20-1:30 R:R when Hurst > 0.55 and market in markup | PE_EXITS (DONE) partial; no node for band | n | absent | MISSING | Target band on the card |
| D-§2.05 | §2 Tier2 | MBI-EM exposure model: breadth maps to aggressive, cash or contrarian mode | no node (PE_STATE breadth only; ledger 2.12) | partial: market_state breadth.pct_above_20d/50d; no exposure field | absent ("43 of 100 stocks ... mixed" only) | MISSING | Exposure-mode word on the MARKET state card |
| D-§2.06 | §2 Tier2 | Strategy-Constraint Compatibility: small accounts edge in multi-day swing, not tick-level HFT | no node (policy) | n/a | absent | IN (doc-only) | Rationale line on LAB |
| D-§2.07 | §2 Tier2 | Recursions: fractal micro-pullback or inside-bar contraction inside an impulse, used as early entry | no node | y: teachers.json UMANG_RECURSION; lane_ledgers and decisions carry "recursion" keys | absent (no recursion row on TONIGHT) | PARTIAL | Recursion lane row with verdict word |
| D-§2.08 | §2 Tier2 | Spurts: sudden velocity expansion off MA confluence, used as early entry | no node | y: teachers.json UMANG_SPURT | absent | PARTIAL | Spurt lane row with verdict word |
| D-§2.09 | §2 Tier2 | Triple-Layered Capital Protection: structural stop; partial profit at ADR multiples above 5/10/21 EMA; trail on closing MA violation; larger size in big movers | no node | n | absent | MISSING | Three-layer ruler on the HOLDINGS card |
| D-§2.10 | §2 Tier2 | EP catalyst types: earnings surprise, large order wins vs annual sales, policy or tariff shift | EP_HORIZON_LADDER (IN_PROGRESS) partial | partial: ep.json study rows n5/n20/n60 only | TONIGHT "Jumped 8-12% on results" (results only) | PARTIAL | Catalyst word on the EP row |
| D-§2.11 | §2 Tier3 | San-po (Rising Three Methods) with NSE delivery footprint: D1 marubozu DCR >= 0.80, volume >= 1.5x SMA20, delivery 50-70%+; D2-4 inside candles with volume and delivery both contracting; D5 entry on renewed volume and delivery | PE_TEACHERS (DONE) | y: teachers.json SAKATA_SAN_PO_DELIVERY | absent | PARTIAL | Day 1-5 strip on the SETUPS row showing the day-2-4 contraction check |
| D-§2.12 | §2 Tier3 | San-sen (Three Rivers, undercut bottoms) and San-ku (Three Gaps) | PE_TEACHERS (DONE; undercut-reclaim lanes only) partial | n (san_sen, san_ku absent) | absent | MISSING | Two setup ids and their lane rows |
| D-§2.13 | §2 Tier3 | Initial Balance A+B (09:15-10:15) and 30-minute TPO periods A-M | no node (EGE_W9 TODO, intraday) | n | absent | MISSING | Intraday bars after Dhan re-auth (EGE_W9) |
| D-§2.14 | §2 Tier3 | 3-to-1 Day: initiative buying tail (2+ TPOs at low), positive rotation factor, one-sided range extension above IB | PE_TEACHERS (DONE), EOD version | y: teachers.json DALTON_3TO1_EOD (no IB fields) | absent | PARTIAL | EOD lane visible; intraday form MISSING (EGE_W9) |
| D-§2.15 | §2 Tier3 | One-Timeframing on daily bars: L_t >= L_(t-1) on consecutive bars; hold until first undercut of prior low | PE_TEACHERS (DONE) | y: teachers.json DALTON_ONE_TIMEFRAMING | absent | PARTIAL | Trend-day counter on the HOLDINGS card |
| D-§2.16 | §2 Tier3 | Stop below Day-1 marubozu or Value Area Low (VAL); early exit on 2 closes below entry-candle low | no node | n (no VAL key) | absent | MISSING | VAL field and stop sentence on the card |
| D-§2.17 | §2 Tier3 | Open-Drive and Test-Drive opening types | no node (EGE_W9 TODO) | n | absent | MISSING | Intraday bars (EGE_W9) |
| D-§2.18 | §2 Tier4 | Chhirag utility function: Earn Money, Save Capital, Save Profit, Save Time | no node (doctrine) | n | absent | IN (doc-only) | Optional: label exit reasons on HOLDINGS |
| D-§2.19 | §2 Tier4 | Behavioural TA triad Context / Setup / Entry; psychology of greed, trapped supply, urgency, exhaustion | no node | n | absent | IN (doc-only) | Copy only |
| D-§2.20 | §2 Tier4 | Hierarchical nesting score: Score = f(Mother Stage, Intermediate Base, Child Trigger) | PE_TEACHERS (DONE; mother-child tags) | n (no score field) | absent | MISSING | Nested score field plus three-pane card (ledger 2.20, 2.21) |
| D-§2.21 | §2 Tier4 | Depth rules: > 10% correction needs successive contractions T1 > T2 > T3; > 40% goes to Bottom Carving; time filter "overdoing the base" | PE_IPO (DONE) partial | partial: ipo.json classRules and items.baseClass (thresholds Unverified) | IPO r10: class chips shown ("Deep wide", "Shallow 13%"); depth rules and time filter absent | PARTIAL | Depth-rule sentence on the IPO row |
| D-§2.22 | §2 Tier4 | Class boundary overlap: Shallow-Wide (< 20-25% depth) and Deep-Wide (20-35%) both cover 20-25% | PE_IPO (DONE) | partial: ipo.json classRules (Unverified) | IPO r10 chips only | MISSING | One boundary in classRules, reconciled (see D-list) |
| D-§2.23 | §2 Tier4 | Published IPO examples: J-Curve +230% in 8 weeks (+340% in 9 weeks); JYOTICNC +200%; QUADFUTURE 29% base; AWHCL 52% base | no node | n | absent | IN (doc-only) | Unverified; never shown on screen as fact |
| D-§2.24 | §2 Tier4 | Volume dry-up trigger: red-day volume to negligible levels plus extreme daily spread tightness | PE_TEACHERS (DONE; vdu key); FUNNEL_GRADED (TODO) | y: vdu key in teachers.json and setups.json | IPO r10: "volume drying up (good in a base)" arrow shown | PARTIAL | VDU threshold on the row |
| D-§3.01 | §3 | Four retail errors: absolute delivery % as signal (HUL 70-80% always); buying the discovery spike at 14:30; ignoring high-delivery red days; delivery spikes in a sideways Nifty | PE_FOOTPRINT (DONE) partial | n (rules, not fields) | absent | MISSING | Guard sentence on the delivery chip |
| D-§3.02 | §3 | Absorption also needs DCR >= 0.70 and close above AVG_PRICE; small-cap (Mcap < Rs 10,000 cr, turnover >= Rs 5 cr) block-deal cross-check | PRESENCE_ENGINE (DONE); EGE_W2 (IN_PROGRESS) | partial: presence.json parts.dvz, parts.tz; DCR present; block check n | COMMAND chips show z values; DCR, VWAP and block check absent | PARTIAL | Block cross-check flag on the chip |
| D-§3.03 | §3 | Session Volume Factor VF_k = V(t,k) / mean 7-day V(k) over 13 thirty-minute periods A-M | no node (EGE_W9 TODO) | n | absent | MISSING | Intraday volume after Dhan re-auth |
| D-§3.04 | §3 | The Staircase: VF_A..F elevated on consecutive periods with > 70% EOD delivery (example [1.05, 1.30, 1.70, 1.85, 2.10, 1.45]) | no node (EGE_W9) | n | absent | MISSING | Intraday volume (EGE_W9) |
| D-§3.05 | §3 | The Lunch Anomaly: VF 1.5-3.0 across periods G-I (12:15-13:45) with price above daily VWAP | no node (EGE_W9) | n | absent | MISSING | Intraday volume (EGE_W9) |
| D-§3.06 | §3 | The Closing Ramp J-M (13:45-15:30); official close = last-30-min VWAP | no node (EGE_W9) | n | absent | MISSING | Intraday close series (EGE_W9) |
| D-§3.07 | §3 | Accumulation Day (Vol > SMA30, DELIV_PER >= 50%, DCR > 0.50) and Distribution Day (Vol > SMA30 with fall > 2% on elevated delivery, or rise on < 30% delivery) | no node | n | absent | MISSING | Day-count strip on the presence row |
| D-§3.08 | §3 | Net Accumulation Delta across NSE industry groups over a 4-12 week base | no node | n | absent | MISSING | Group delta on a MARKET drawer |
| D-§3.09 | §3 | Average-Volume Step-Up (R14): SMA50(Vol)_t / SMA50(Vol)_(t-60) >= 1.5 | PE_FOOTPRINT (DONE; title) | n (no step_up key) | absent | PARTIAL | Step-up chip on the presence row |
| D-§3.10 | §3 | HV1 / HVE / HVIPO flags: 250-session max, all-time max, post-IPO-week max | PE_FOOTPRINT (DONE) | y: hv1 in structure.json and decisions.json (HVE/HVIPO Unverified) | absent on captured screens | PARTIAL | Flag word on the presence row |
| D-§3.11 | §3 | Lock-up confirmation: red-day volume < 0.75x SMA20 for 10-20 sessions and 10-day ATR < 0.60-0.70x 50-day ATR | PE_TEACHERS (vdu key) partial; no ATR-ratio node | y: vdu present; ATR ratio n | absent (IPO r10 shows dry-up word only) | PARTIAL | ATR-compression word on the presence row |
| D-§3.12 | §3 | DII Contrarian Cushion: FIIs sell in cash while DIIs absorb supply (L0-L2 vector) | UX_P1_FLOW_PANEL (IN_PROGRESS) partial | n (flow_panel has blocks, no cushion field) | absent (MARKET "Big buyers this month" only) | MISSING | Cushion sentence from flow_panel fields |
| D-§3.13 | §3 | India VIX and expiry context stamped as a conditioning axis | PE_STATE (DONE) for VIX; no expiry-context node | y: market_state.vix; no expiry-context field | partial: VIX band on MARKET r5; expiry context absent | PARTIAL | Expiry sentence on the state card |
| D-§3.14 | §3 | Freshness and Stage-2 alignment: weekly close above rising 30-week SMA; daily 50EMA above 200EMA; within 15% of 52-week high; preceded by a Stage-1 base | no node | partial: "stage" keys in setups, teachers, ipo, market_state (meaning Unverified) | absent | MISSING | Stage word on the card and the alignment fields |
| D-§3.15 | §3 | Base count since Stage-2 ignition; stage weights 1.25x (stages 1-2), 0.75x (stage 3), veto (stage 4+) | no node | n | absent | MISSING | Stage multiplier in FUNNEL_GRADED |
| D-§3.16 | §3 | Touch-count decay (R42): first pullback touch of 50SMA or 10-week SMA is highest-probability; second and third touches progressively weaker | PE_TEACHERS and PE_FOOTPRINT partial | y: "touch" keys in teachers and setups (meaning Unverified) | absent | MISSING | Touch-count word on the card |
| D-§3.17 | §3 | Horizontal support tested 3-5 times is a crowded stop cluster, not strong support | no node | n | absent | IN (doc-only) | Copy only |
| D-§3.18 | §3 | RS new high before price (rsBefore) and drawdown resilience during a > 10% index drawdown | PE_FOOTPRINT (DONE); AR_R3D_GAP_AXES (DONE) | y: leaders.json rsbefore key | absent (RS rank shown; rsBefore not) | PARTIAL | "RS led price" word on the card |
| D-§3.19 | §3 | Beach Ball Under Water (Pryzby row 6; R26-R28): beats Nifty 500 on >= 60% of correction days; holds 21EMA while index undercuts; RS new high before price clears base pivot | PE_FOOTPRINT (DONE; title) | y: structure.json beach key (fields Unverified) | absent | PARTIAL | Resilience word on the card |
| D-§4.01 | §4 | 2D local-linear-trend Kalman: level L_t and slope T_t; process noise Q_L, Q_T; measurement noise R_t | PE_KALMAN (DONE) | y: kalman.json params and cols | absent | PARTIAL | Slope word (rising, flat, falling) on the card |
| D-§4.02 | §4 | Innovation e_t and Kalman gain K_t; Myers-Tapley / Stengel noise-adaptive covariance over N=10 | PE_KALMAN (DONE; adaptive step Unverified) | partial: kalman.json innovation-like keys (Unverified) | absent | PARTIAL | Hover on the Kalman read |
| D-§4.03 | §4 | Velocity filter: T_t > T_thresh before arming Manas or Umang continuation | PE_KALMAN (DONE) | partial (Unverified) | absent | MISSING | Gate in setup logic and a reason word |
| D-§4.04 | §4 | Non-chasing entry gate: Z_res = (z_t - L_t)/sqrt(P_L) inside [-0.5, +0.5] and T_t > 0 | PE_KALMAN (DONE) partial | n | absent | MISSING | Z_res field and a near-value / extended word |
| D-§4.05 | §4 | Posterior uncertainty sizing: size scaled by 1/sqrt(P_t) | EGE_W7 (DONE) partial; no Kalman-sizing node | n | absent | MISSING | Kalman sizing term in the sizing math |
| D-§4.06 | §4 | Regime-adaptive trail L_t - k*sqrt(P_L), tightening as T_t goes to 0 | PE_EXITS (DONE) | y: exit_versions.json poly_be_kalman; kalman.json | absent (HOLDINGS not captured) | PARTIAL | Trail level on the position ruler |
| D-§4.07 | §4 | Generalised Hurst: log-variance vs lag tau in [2,20]; H = slope/2 | PE_STATE (DONE) | y: market_state trend_tests.hurst_H (20-day value only) | absent (no Hurst word on MARKET r5) | PARTIAL | Three-word Hurst scale (ledger 4.02, 14.08) |
| D-§4.08 | §4 | Three-state master regime router: Persistent (H > 0.55, Corr < 0.40, PC1 < 35%, VIX < 18, Nifty above 200SMA and 21EMA); Transitional (H 0.45-0.55, Corr 0.40-0.65, VIX 18-24); Choppy (H < 0.45 or PC1 > 55%, VIX >= 25, Nifty below 200SMA) | PE_STATE (DONE) router; thresholds Unverified | y: market_state router | MARKET "Trend: expanding" (r5); thresholds absent | PARTIAL | State word with thresholds in hover |
| D-§4.09 | §4 | Teacher activation by regime: Persistent (SVRO, Pryzby 5R, Spurts, Shallow-Narrow, San-po / 3-to-1); Transitional (EP/PEAD, Reg 30, Launch Pad, WIB); Choppy (Flush-Reclaim, Oops, Undercut-Rally, Deep-Base Cheat, post-flush 20EMA reclaim) | PE_TEACHERS (DONE); RB_LANES (DONE) | y: lane_ledgers.json; decision_strip.json | TONIGHT lanes partial (5 rows) | PARTIAL | Regime-gated lane table |
| D-§4.10 | §4 | Standard breakouts hard-gated OFF in Choppy and Bear (W7.11) | no node | n | absent (TONIGHT shows "Watch only" and "Not working now") | MISSING | Gate-reason sentence |
| D-§4.11 | §4 | Sizing multiplier matrix: Cold 0.5x (Type II/III, no Type I); Neutral I 0.75x, II 1.0x, III 1.5x; Hot I 1.0x, II 1.5x, III 2.0x (cap 2.0x). Type I/II/III are not defined in E2 or E1 | EGE_W7 (DONE) partial; SIZING_PROFILE_NAMES (TODO) | n | absent | MISSING | Define Type I/II/III; multiplier field per setup |
| D-§4.12 | §4 | Transitional throttle cut 0.5-0.75x on Neutral and Hot; reject unconfirmed Type I breakouts | RB_LANES (DONE) partial | n | absent | MISSING | Throttle word on TONIGHT |
| D-§4.13 | §4 | Choppy and Bear: pilot 0.25-0.50x or cash; 50% size cut on overnight holds; Day-1 squat cut | EXIT_SQUAT_RULE (TODO); UX_P0_DECISION_STRIP (DONE; pilot word) | n | absent (PILOT 0.25x is a vocabulary row only) | MISSING | Squat rule and pilot size word |
| D-§4.14 | §4 | Standard Sharpe rejected as objective; rolling 60-day Sortino and Sharpe used only as an earned-leverage and smoothness gate (W3.36, W3.37, W6.29) | no node | n | absent | MISSING | Gate on the sizing drawer and LAB |
| D-§4.15 | §4 | Return per capital-day velocity = Expected Net R / Expected Holding Days (W3.53) | no node | n | absent | MISSING | Velocity field on setups and LAB |
| D-§4.16 | §4 | Volatility drag: G approx R - sigma^2/2; G(L) = L*R - L^2*sigma^2/2. Examples: +50%/-50% gives -25%; +50%/-40% gives -0.053 log per flip; 20 flips give 0.349 (-65.1%) | no node | n | absent | IN (doc-only) | Arithmetic checked (Certain): all three examples reproduce |
| D-§4.17 | §4 | Adjusted Risk Capital RC_t and tiered state machine | PE_SURVIVAL (DONE) | y: setups.json rc_t | absent | PARTIAL | RC_t state word on HOLDINGS or the sizing drawer |
| D-§4.18 | §4 | Fractional (quarter) Kelly cap on risk | EGE_W7 (DONE; Kelly named) | n | absent | PARTIAL | Kelly cap line in the sizing drawer |
| D-§5.01 | §5 | Naive VLM failure modes: pareidolia, confirmation bias, spatial scale errors | no node | n/a | n/a | IN (doc-only) | Rationale |
| D-§5.02 | §5 | Dual-pass pipeline: Python does filtering, graded scoring and bounding boxes; LLM or VLM does extraction and audits | PE_VLM (TODO); PE_LOCAL_HARNESS (PARKED) | n | absent (correct: no LLM surface) | IN (doc-only) | None; by design |
| D-§5.03 | §5 | VLM role: Visual Character Auditor | PE_VLM (TODO) | n | absent | MISSING | Parked behind R4 (by design) |
| D-§5.04 | §5 | LLM role: Red-Team Risk Officer (pre-mortem) | PE_LOCAL_HARNESS (PARKED); LOCAL_LLM_RUNTIME (TODO) | n | absent | MISSING | Runtime installed (owner item) |
| D-§5.05 | §5 | Phase 1 (18:00-21:30 IST) EOD research: ingest bhavcopy, delivery, FII; score; top 15 finalists; three-pane chart cards | FUNNEL_GRADED (TODO); RB_UI_SCREENS (IN_PROGRESS) | y: setups.json shortlist and cards | SETUPS not captured (Unverified) | PARTIAL | Top-15 with graded score on SETUPS |
| D-§5.06 | §5 | Phase 1 output trade_plan_YYYY-MM-DD: Focus 1-3 names, exact trigger, shaded stop, 5R target check, share count | PE_SURVIVAL (DONE) partial | n (no trade_plan file in web/public/data) | absent | MISSING | Focus-plan file and card |
| D-§5.07 | §5 | Phase 2 (09:00-09:30): verify 08:50 Dhan token heartbeat; barfi_15m at 09:30; gap-veto > 5%; first-15-min volume run-rate >= 150% | EGE_W9 (TODO); V25 (IN_PROGRESS) | y: barfi_15m.json exists (fields Unverified) | absent (src-grep "Live mode" = 0) | MISSING | Dhan re-auth (EGE_W9) |
| D-§5.08 | §5 | Phase 2: zero live LLM calls 09:00-09:30 | policy | n/a | n/a | IN (doc-only) | None |
| D-§5.09 | §5 | Phase 2 says the system "places automated Dhan API limit snipes.py and immediate GTT hard stop-loss orders" | snipes: no node; GTT: EGE_W9 (TODO) | n | absent (src-grep "Send to Dhan" = 0; no order buttons) | REJECTED (pending owner) | Conflicts with the P4 translation and ledger 14.69 ("never places an order") and E1 Override 1. Owner decision needed (see D-list) |
| D-§5.10 | §5 | Phase 3 headless: monitor +4R de-risk, Dual Trail, Pryzby 15-min shakeout, -2R day lock; mobile summary only on +4R or Day-1 squat | RISK_DAY_LOCK_GUARD (TODO); EGE_W9 (TODO) | partial: positions_copilot.json guardrails and alerts | absent | MISSING | Mobile summary spec and lock state |
| D-§5.11 | §5 | Automatic size halving after 3 consecutive losses | RISK_DAY_LOCK_GUARD (TODO) | n | absent | MISSING | Halving state word on HOLDINGS |
| D-§5.12 | §5 | Phase 4 closing: 15:15-15:30 VWAP lift; close vs 20/10/5 MA and 3-bar swing stop | PE_EXITS (DONE) partial; 15:30 sweep in ledger 14.67 | partial | absent | PARTIAL | Close-check sentence on HOLDINGS |
| D-§5.13 | §5 | Post-close execution audit: broker fill vs model decision price; implicit slippage; early and late exit deviation; 2x2 compliance score | LAB_OPERATOR_2X2 (TODO); EGE_W5A (DONE) partial | n | absent | MISSING | Slippage table on LAB (needs broker fills) |
| D-§5.14 | §5 | Updates Adjusted_RC and operator state (Hot / Neutral / Cold) for the evening run | OPERATOR_STATE_MARKOV (PARKED) | n | absent | MISSING | Conflicts with reconciliation 3.4 (DEFER); see D-list |
| D-§6.01 | §6 | Current-state claim: regime.py labels FLUSH, STRIKE, RECOVERY, NORMAL by day count; breadth is context only | PE_STATE (DONE) | n/a | MARKET shows washout and bounce words (r5) | IN (doc-only) | Unverified: code not read; check before the router rewrite |
| D-§7.01 | §7.1 | R23-R24 extreme-volume edges: HV1 (250-session max, DCR > 40%, positive return, turnover floor); hvc_reclaim hard-codes vol_mult = 2.5 | PE_FOOTPRINT (DONE) | y: hv1 in structure.json, decisions.json | absent | PARTIAL | Replace the hard-code with the HV1 gate |
| D-§7.02 | §7.1 | build_leaders: vcp pivot (line 74), rsBefore (line 143), rsChg20, adrDefinition, TT8 (Minervini 8-check), R89 3-month RS leaderboard | no node for TT8 | y: leaders.json rsChg20, rsbefore; TT8 n | absent | PARTIAL | TT8 pass count on the card |
| D-§7.03 | §7.1 | R02 Trader Stage 1-4 classifier from equity-curve shape | V15 (IN_PROGRESS) partial | n | absent | MISSING | Stage classifier on the journal |
| D-§7.04 | §7.1 | R09 3-bar swing pivot definition (used by the emergency stop) | PE_EXITS (DONE) | n | absent | PARTIAL | Swing-low marker on the ruler |
| D-§7.05 | §7.1 | R11 per-stock MA respect over 250 days | AR_R3C_TEACHER_EXITS_AXES (PARKED) | n | absent (P3 "EMA respected 84%" not built) | PARTIAL | MA-respect word on the stock card |
| D-§7.06 | §7.1 | R12 multi-timeframe pivot confluence within +/-1 ADR | no node | n | absent | MISSING | Confluence field and card line |
| D-§7.07 | §7.1 | R17 and R21 lifecycle opportunity zones: IPO Boom, Growth Transition (6-12 months post-IPO), New Momentum Zone | YOUNG_IPO_BLINDSPOTS (TODO) partial | n | absent | MISSING | Zone word on IPO and SETUPS rows |
| D-§7.08 | §7.1 | R25 biotech trial veto | no node | n | absent | MISSING | Veto flag |
| D-§7.09 | §7.1 | R31 Neidich 5-MA Launch Pad | PE_TEACHERS (DONE) | y: teachers.json LAUNCH_PAD | absent | PARTIAL | Launch Pad lane row |
| D-§7.10 | §7.1 | R32 first 1-2 gappers rule | no node | n | absent | MISSING | Gapper flag |
| D-§7.11 | §7.1 | R34 and R48 pre-breach pivot approach and dual alerts | no node | n | absent | MISSING | Alert pair on the card |
| D-§7.12 | §7.1 | R38 Ross Haber right-side consolidation pivot breakout | no node | n | absent | MISSING | Setup id and lane row |
| D-§7.13 | §7.1 | R44 and R45 intraday base on gap day 1; HVC pivot on day 2 | EGE_W9 (TODO) | n | absent | MISSING | Intraday bars (EGE_W9) |
| D-§7.14 | §7.1 | R50 out-of-sample rule-of-three stop cap | no node | n | absent | MISSING | Stop-cap field |
| D-§7.15 | §7.1 | R51 dual close plus intraday catastrophic stop | PE_EXITS (DONE) partial | n | absent | MISSING | Catastrophic-stop line on the ruler |
| D-§7.16 | §7.1 | R53 post-stop-out re-arm rule | no node | n | absent | MISSING | Re-arm state |
| D-§7.17 | §7.1 | R54-R55 and R80-R81 regime breakeven timing and two-close EMA21 exit variants | PE_EXITS (DONE) | y: exit_versions.json poly_be_r55, poly_be_r81 | absent | PARTIAL | Variant name on the LAB exit card |
| D-§7.18 | §7.1 | R57 Stage-3 trail switch | no node | n | absent | MISSING | Trail-switch state |
| D-§7.19 | §7.1 | R60, R63, R65-R68 tranche and pilot sizing | RB_LANES (DONE) partial | n | absent | MISSING | Tranche sizing row |
| D-§7.20 | §7.1 | R71, R73, R75-R77 six-point key-reversal cluster and base-extension trims | no node | n | absent | MISSING | Reversal-cluster count on HOLDINGS |
| D-§7.21 | §7.1 | R85-R95 watchlist decoupling; TIGERS; screen-passer Z-score; power DCR >= 0.80 on index down days ("TIGERS" undefined in E2) | no node | n | absent | MISSING | Define TIGERS; power-DCR flag |
| D-§7.22 | §7.1 | R99-R120 three-week post-exit shakeout probe (_probe_outcomes.py); scratch band [-1%, +1%]; equity-contribution metric; climax-top >= 400% in 24 weeks | no node | n | absent | MISSING | Probe outcome on LAB |
| D-§7.23 | §7.2 | Pryzby rows 1, 3-4: Index 200-SMA gate; 4-step post-FLUSH 20EMA overtake and reclaim | PE_STATE (DONE) partial | n | absent (200-SMA gate as trend word only) | PARTIAL | Reclaim state on the card |
| D-§7.24 | §7.2 | Pryzby rows 6, 8, 10, 11: top-10% industry-group rank; theme = 3+ group breakouts in 10 sessions (theme_tells.py) | EOD_THEME_HERO (DONE) | y: theme_tells.json | absent in captured screens (Unverified) | PARTIAL | Theme word on TODAY or MAP |
| D-§7.25 | §7.2 | Pryzby row 18 downside-earnings flag | no node | n | absent | MISSING | Earnings flag on the card |
| D-§7.26 | §7.2 | Pryzby rows 20, 22-26: Cup and Handle; OLS-fitted falling wedge and descending channel; inverse H&S; failed breakdown or bear trap within N=3 sessions; S/R flip within 1 ATR | no node (AR_R3C PARKED partial) | n | absent | MISSING | Pattern labels on the stock card |
| D-§7.27 | §7.2 | Pryzby rows 27-28: three-day range-run precondition; 5-EMA bounce veto | no node | n | absent | MISSING | Veto flags |
| D-§7.28 | §7.2 | Pryzby rows 29 and 34: inside-day entry at 10/20EMA; missed-new-high first 10-EMA pullback | no node | n | absent | MISSING | Entry-type label |
| D-§7.29 | §7.2 | Pryzby rows 30-31: intraday 5-min EMA reclaim; one tick Rs 0.05 above morning high | EGE_W9 (TODO) | n | absent | MISSING | Intraday bars (EGE_W9) |
| D-§7.30 | §7.2 | Pryzby rows 33 and 50: two-leg front-run inside base; breakout add | no node | n | absent | MISSING | Add-on rule on the card |
| D-§7.31 | §7.2 | Pryzby row 35 Friday low-volume inside-week setup | PE_TEACHERS (MANAS_INSIDE_WEEK_FRIDAY) | y: teachers.json | absent | PARTIAL | Setup row on SETUPS |
| D-§7.32 | §7.2 | Pryzby row 37 round-number stop shading Rs 0.15-0.50 below whole, half or quarter levels | no node | n | absent | MISSING | Shaded-stop field |
| D-§7.33 | §7.2 | Pryzby row 41 2% unmonitored hard-stop buffer (0.98 x EMA10) | PE_SURVIVAL (DONE) partial | n | absent | PARTIAL | Buffer line on the stop sentence |
| D-§7.34 | §7.2 | Pryzby row 48 10-week and 5-week trail | no node | n | absent | MISSING | Trail option on the ruler |
| D-§7.35 | §7.2 | Pryzby row 49 hard block on averaging down | no node | n | absent | MISSING | Hard-block flag |
| D-§7.36 | §7.2 | Pryzby rows 52-53: 5% total open-heat cap (conflicts with the owner's 12% heat in ULTRA_HIGH) | PE_SURVIVAL (DONE) (12%) | n | absent | MISSING | Resolve 5% vs 12% (see D-list) |
| D-§7.37 | §7.2 | Pryzby rows 58-59: NSE 75-minute and 62.5-minute equal time-grid alignment; continuity score 0-3 | no node | n | absent | MISSING | Intraday grid (EGE_W9) |
| D-§7.38 | §7.2 | Pryzby rows 63-66: IPO initial-high breakout and fast-trim rule | PE_IPO (DONE) partial | partial: ipo.json (Unverified) | IPO r10 shows "2/0" counts; fast trim absent | PARTIAL | Fast-trim line on the IPO row |
| D-§7.39 | §7.3 | Dalton rows 6-7: single-print buying tail vs poor high or poor low; 1-5 session revisit rate | no node | n | absent | MISSING | Poor-high and poor-low flags |
| D-§7.41 | §7.3 | Dalton row 13 neutral-extreme day; row 14 double-distribution trend day (single-print waist invalidation) | no node | n | absent | MISSING | Day-type label |
| D-§7.42 | §7.3 | Dalton rows 17-21: five opening types (open-drive, open-test-drive, open-rejection-reverse, open-auction in or out of range) | no node (EGE_W9 TODO) | n | absent | MISSING | Intraday bars (EGE_W9) |
| D-§7.43 | §7.3 | Dalton rows 22-24: true gap outside prior high or low; 60-minute rejected gap-fill rule | no node | n | absent | MISSING | Gap-fill rule on the card |
| D-§7.44 | §7.3 | Dalton rows 25-26: 3-to-1 and 2I-1R days as testable hypotheses | PE_TEACHERS (DALTON_3TO1_EOD) partial | y | absent | PARTIAL | Hypothesis label on the lane |
| D-§7.45 | §7.3 | Dalton row 27 value-area rule gated by narrow VA width and trend alignment | no node | n | absent | MISSING | VA-width gate |
| D-§7.46 | §7.3 | Dalton row 28 late-session spike in final 30-60 minutes | EGE_W9 (TODO) | n | absent | MISSING | Intraday bars (EGE_W9) |
| D-§7.47 | §7.3 | Dalton row 30 auction failure fade (range-fade archetype) | no node | n | absent | MISSING | Setup id and lane row |
| D-§7.48 | §7.3 | Dalton row 32 double-print transition | no node | n | absent | MISSING | Transition label |
| D-§7.49 | §7.3 | Dalton row 36 short-covering "P-shape" vs real buying test | no node | n | absent | MISSING | Test label |
| D-§7.50 | §7.3 | Dalton row 37 long-term anchored profile, non-overlapping VA | no node | n | absent | MISSING | Anchored profile |
| D-§7.51 | §7.3 | Dalton row 40 green-pin trade-location journal (snipe_ledger.py) | no node | y: snipe_ledger_summary.json | absent | PARTIAL | Pin field on the journal |
| D-§7.52 | §7.3 | Dalton row 43 eight-case news-reaction matrix | no node | n | absent | MISSING | News-reaction label |
| D-§7.53 | §7.3 | Dalton rows 45-46 halfback (H+L)/2 midpoint anchor; visual-destination trades | no node | n | absent | MISSING | Midpoint target line |
| D-§7.54 | §7.4 | W1.05 exclusion list first | no node | n | absent | MISSING | Exclusion-list screen or field |
| D-§7.55 | §7.4 | W1.29-W1.30: survivorship-free 4,401-symbol Bhavcopy store; BH-FDR q <= 0.10 | PIT_NIFTY500_MEMBERSHIP (PARKED); STAT_BH_FDR_Q (TODO) | n | absent | MISSING | Store coverage report and q field |
| D-§7.56 | §7.4 | W2.23 and W3.18: instant-fill adverse-selection abort | no node | n | absent | MISSING | Abort state |
| D-§7.57 | §7.4 | W2.28: yearly VWAP plus 3-sigma veto | no node | n | absent | MISSING | Veto flag |
| D-§7.58 | §7.4 | W3.08 Bayesian sluggish follow-through cut | no node | n | absent | MISSING | Cut rule |
| D-§7.59 | §7.4 | W3.44-W3.45: net-of-friction ranking; aggressive-limit bias on imminent alpha | no node | n | absent | MISSING | Net-of-friction rank field |
| D-§7.60 | §7.4 | W4.10-W4.16: forced-flow calendar | no node | n | absent | MISSING | Calendar on MARKET |
| D-§7.61 | §7.4 | W4.23: 10-minute block-deal dislocation | EGE_W2 (IN_PROGRESS) partial | n | absent | MISSING | Dislocation flag |
| D-§7.62 | §7.4 | W4.31-W4.34: post-outlier-win size cut; 50% intraday profit floor | no node | n | absent | MISSING | Size-cut state |
| D-§7.63 | §7.4 | W4.38 and W7.77: 11:00 IST morning execution focus (vs W4.25 12:00 cutoff) | no node | n | absent | MISSING | Resolve 11:00 vs 12:00 (see D-list) |
| D-§7.64 | §7.4 | W5.01-W5.27: backtest haircuts; -6R weekly hibernate; quarter-Kelly cap; RC_t; -2R daily lock; 15:30 sweep; server-side GTT verification | EGE_W7 (DONE); RISK_DAY_LOCK_GUARD (TODO) | partial | absent | PARTIAL | -6R weekly hibernate state on HOLDINGS |
| D-§7.65 | §7.4 | W5.29: six-field bundled risk audit | PRETRADE_EXANTE_CHECKLIST (TODO) | n | absent | MISSING | Six-field audit form |
| D-§7.66 | §7.4 | W6.13 bad-news high-DCR absorption | no node | n | absent | MISSING | Absorption flag |
| D-§7.67 | §7.4 | W6.21 10,000-path bootstrap Monte Carlo on closed R-multiples | no node (ledger 11.10 has CI only) | n | absent | PARTIAL | Path-count field on the CI band |
| D-§7.68 | §7.4 | W7.14-W7.15: hard veto on fading liquidation cascades and on averaging down | no node | n | absent | MISSING | Veto flag |
| D-§7.69 | §7.4 | W7.37 single-loop vs double-loop 3-month strategy decay | no node (OPERATOR_STATE_MARKOV PARKED partial) | n | absent | MISSING | Decay check on LAB |
| D-§7.70 | §7.4 | W7.64 four-factor macro stress test: USDINR, 10Y yield, VIX, Brent | no node (FRED files validated, reconciliation 6.4) | n | absent | MISSING | Stress output on MARKET |
| D-§7.71 | §7.4 | W8.03 20% closed-stake career halt | no node | n | absent | MISSING | Halt state |
| D-§7.72 | §7.4 | W8.27-W8.28: two-day pre-earnings trim | no node | n | absent | MISSING | Trim rule on the card |
| D-§7.73 | §7.4 | "22 second-pass forensic rules" (named only; not enumerated in E2) | no node | n/a | n/a | MISSING | Source list required (see D-list) |
| D-§12.01 | §12.2 item 1 | Chhirag momentum burst: 25% trim at +4R, original stop kept; "2-at-2" scan (<= 2% range at 14:00 IST) | PE_EXITS (DONE) partial; no node for 2-at-2 | y: teachers.json CHHIRAG_MOMENTUM_BURST | absent | PARTIAL | 2-at-2 scan (needs intraday; EGE_W9) |
| D-§12.02 | §12.2 item 3 | Pre-emptive IPO shakeout starter: 0.5R starter on base-low undercut and reclaim, 5-6% stop, full size on right-side pivot | no node | n | absent | MISSING | Starter state on the IPO row |
| D-§12.03 | §12.2 item 9 | Landry ADX breadth: ADX(14) >= 30 | no node | n (no adx key) | absent | MISSING | ADX breadth field and state word |
| D-§12.04 | §12.1 Q5 | Dalton PDF pages 121-171 and 191-216 are blank in the supplied PDF; recover from EPUB or scan | no node | n | absent | MISSING | Source recovery (process item) |
| D-§13.01 | §13 | Edition 2 says nine nodes are "implemented in full in Section 13"; §13 is a one-paragraph pointer with no code | REG30_DRIFT_STUDY (PARKED); AR_R3C (PARKED); PRESENCE_DVWAP120 (TODO); FUNNEL_GRADED (TODO); REGIME_TRANSITION_TABLE (IN_PROGRESS); GARCH_VOL_AXIS (TODO); UX_P1_FLOW_PANEL (IN_PROGRESS) | n/a | n/a | MISSING | Restore the code block or drop the claim (reconciliation 8 says reg30_order_drift.py and r3_exit_variants.py were NOT adopted) |

## Section A2. E2 section 15: plain-English rows (29 explanation units)

Columns: id | §15 row | term (technical) | plain-English wording the author supplies (quote, <= 25 words) | graph node(s) | payload | on new UI? | verdict | what would make it IN

| id | §15 row | term | author's plain-English wording (quote) | graph node(s) | payload | on new UI? | verdict | what would make it IN |
|---|---|---|---|---|---|---|---|---|
| D-§15.01 | §1 & §2 | Analogy: engine | "An All-Terrain SUV + 0-to-100 Point Report Card" | PE_STATE (DONE) | n/a | absent | MISSING | Analogy only in LAB explainer (not body text, per spec section 2) |
| D-§15.02 | §1 & §2 | FUNNEL_GRADED 0-100 grade | "grades every stock smoothly from 0 to 100 and shifts gears automatically" | FUNNEL_GRADED (TODO) | n (setups.json top-level score, basis Unverified) | absent (COMMAND shows rank "beats 86 in 100") | MISSING | Score bar with a word (ledger 1.06, 14.31); reconciliation 2.4 says rank only, see D-list |
| D-§15.03 | §1 & §2 | Market gears: EXPANDING, CHOPPY, FLUSH | "the market weather is Sunny (EXPANDING), Bumpy (CHOPPY), or Stormy (FLUSH)" | PE_STATE (DONE) | y: market_state router | partial: "Trend: expanding" and washout words (MARKET r5) | PARTIAL | Weather words on the state card |
| D-§15.04 | §1 & §2 | 0-to-100 Point Report Card (glossary) | "0-to-100 Point Report Card" | FUNNEL_GRADED (TODO) | n | absent | MISSING | Glossary entry in plain.ts plus score bar |
| D-§15.05 | §2.1-§2.4 | Four teacher engines as coaches | "Your 4 Specialist Cricket Coaches" | PE_TEACHERS (DONE) | y: teachers.json | absent (no coach framing) | IN (doc-only) | Optional LAB explainer; tags on TONIGHT rows already partly exist |
| D-§15.06 | §2.1 | Manas: 15-minute routine for a 9-to-5 job | "Manas handles the 15-minute morning/evening routine for a 9-to-5 job" | PE_TEACHERS (DONE) | y: teachers.json | absent | MISSING | Routine sentence on TONIGHT step 1 |
| D-§15.07 | §2.2 | Umang: catalysts and market health | "Umang hunts big news catalysts (`PEAD`) and checks market health (`MBI`)" | EP_HORIZON_LADDER (IN_PROGRESS); PE_STATE (DONE) | partial | partial: "Results jump 8-12%" lane (r14); MBI absent | PARTIAL | Teacher tag on the EP and MARKET rows |
| D-§15.08 | §2.3 | Sakata and Dalton: buyer/seller tug-of-war | "Sakata & Dalton read multi-day buyer/seller tug-of-war" | PE_TEACHERS (DONE) | y: teachers.json | absent | MISSING | Tug-of-war sentence on the lane row |
| D-§15.09 | §2.4 | Chhirag: new IPOs and "Cheat" entries | "Chhirag maps newly listed IPOs (`5-Class Taxonomy`) and early low-risk 'Cheat' entries inside calm pockets" | PE_IPO (DONE); PE_TEACHERS (DONE) | y: ipo.json baseClass | partial: IPO r10 class chips and "listed 10d ago" | PARTIAL | Class word plus "Cheat" tag on the IPO row |
| D-§15.10 | §3 & §9.3 | Footprints of big buyers | "Following the Footprints of Market Elephants" | PE_FOOTPRINT (DONE) | y: presence.json | absent (vocab row "signs of big buyers" not seen on captured screens) | PARTIAL | Vocabulary row used on COMMAND presence stack |
| D-§15.11 | §3 & §9.3 | Deliv_Z: shares taken into demat | "Checks how many shares were actually taken home into Demat accounts (`Deliv_Z`)" | PRESENCE_ENGINE (DONE) | y: presence.json parts.dvz | partial: "delivery z 3.78" chip (r5); plain words absent | PARTIAL | Vocabulary phrase "far more shares changed hands than usual" in the chip |
| D-§15.12 | §3 & §9.3 | Ticket_Z: institutional shopping carts | "whether orders came in huge institutional shopping carts (`Ticket_Z`)" | PRESENCE_ENGINE (DONE) | y: presence.json parts.tz | partial: "tickets z 3.37" chip (r5) | MISSING | Plain phrase for ticket z in the chip hover |
| D-§15.13 | §3 & §9.3 | DVWAP120: 6-month cost price | "the exact 6-month average price paid by those big buyers (`DVWAP120`) so you buy near their cost price" | PRESENCE_DVWAP120 (TODO) | n | partial: plain.ts "DVWAP: average price paid" exists; no chip or ruler line | PARTIAL | DVWAP chip with ruler (ledger 14.34) |
| D-§15.14 | §4 & §11 | Kalman: smart trend-line | "Kalman is a smart trend-line that resets after big news gaps" | PE_KALMAN (DONE) | y: kalman.json | partial: "Kalman read: UNTESTED" (PeEngine, src-grep) | PARTIAL | Plain sentence on the HOLDINGS trail |
| D-§15.15 | §4 & §11 | Hurst and ADF: trend persistence | "Hurst & ADF check if trends are sticking or snapping back" | PE_STATE (DONE) | y: market_state trend_tests | absent | MISSING | Three-word Hurst scale on MARKET state card (ledger 4.02) |
| D-§15.16 | §4 & §11 | PCA: herd panic over 55% | "PCA checks if all 500 stocks are falling together in herd panic (>55%)" | PCA_ABSORPTION (DONE) | n (no pc1 key) | partial: "Herd behaviour: not computed nightly yet" (r5); vocab row exists | PARTIAL | PC1 share fed to payload; 55% line shown as comparison only (see D-list) |
| D-§15.17 | §4 & §11 | GARCH: coiling spring | "GARCH measures whether a stock's daily swings are calming down like a coiling spring before a jump" | GARCH_VOL_AXIS (TODO) | n | partial: plain.ts "GARCH vol: how jumpy prices are now"; MARKET placeholder | PARTIAL | GARCH feed after look-ahead fix (reconciliation 4.1); copy "coiling spring" not used |
| D-§15.18 | §4.2 & §7.4 | Non-ergodic sizing title | "Never Going Broke While Pressing Winners" | EGE_W7 (DONE) | n | absent | MISSING | Explainer title on LAB or sizing drawer |
| D-§15.19 | §4.2 & §7.4 | Cold and Hot scaling | "Scales your trade size down automatically during losing streaks (`Cold`) and scales up using profits (`Hot`)." | OPERATOR_STATE_MARKOV (PARKED) | n | absent | MISSING | Operator state (reconciliation 3.4 says DEFER; see D-list) |
| D-§15.20 | §4.2 & §7.4 | 25% single-stock cap | "Caps any single stock at max 25% of your account" | PE_SURVIVAL (DONE) | n | partial: 25% cap in spec only; card sizing line absent | PARTIAL | Sizing line on stock card (ledger 4.09) |
| D-§15.21 | §4.2 & §7.4 | Server-side safety stop (GTT) | "uses a server-side safety stop (`GTT`) so a freak gap never ruins your year" | EGE_W9 (TODO) (GTT verification in ledger 14.67) | n | absent | PARTIAL | Broker stop status word on HOLDINGS (needs Dhan re-auth) |
| D-§15.22 | §5, §10, §12.3 | Night-shift PDF intern (analogy) | "Your Night-Shift PDF Intern" | REG30_DRIFT_STUDY (PARKED); REG30_ARCHIVE_EXTRACTOR (DONE) | n | absent | MISSING | Analogy in LAB explainer only |
| D-§15.23 | §5, §10, §12.3 | Python does the safety math | "Python does 100% of the strict safety math in 3 seconds" | PE_SURVIVAL (DONE) | n | absent | IN (doc-only) | Claim is Unverified (speed not measured); do not show as fact |
| D-§15.24 | §5, §10, §12.3 | Local AI reads exchange PDFs in small companies | "your home PC AI reads hundreds of daily exchange PDF notices in smaller companies that have zero analysts watching them" | REG30_EXTRACT_PAYLOAD (TODO); LOCAL_LLM_RUNTIME (TODO) | n | absent | MISSING | Extraction payload and runtime (owner item) |
| D-§15.25 | §5, §10, §12.3 | Shock_Sales_Ann: order vs yearly sales | "flagging companies that just won huge orders compared to their yearly sales (`Shock_Sales_Ann`)" | REG30_DRIFT_STUDY (PARKED) | n | absent | MISSING | Shock fields on the EP order-win row |
| D-§15.26 | §8.5, §13, §14 | Truth Lab and Luck Filter (LAB) | "The Truth Lab & Luck Filter" | RB_UI_LAB_EVIDENCE (TODO); PE_FORWARD_PAPER (TODO) | n | partial: LAB screen exists; LAB not captured in first ledger | PARTIAL | Governance line on LAB (ledger 14.70) |
| D-§15.27 | §8.5, §13, §14 | Matched Random Control | "tests it on frozen pre-9:15 AM paper trades against a 'random dart-throwing monkey' (`Matched Random Control`)" | PE_FORWARD_PAPER (TODO); RB_LANES (DONE) | y: lane_ledgers.json | absent | MISSING | Race chart with random control (ledger 14.71) |
| D-§15.28 | §8.5, §13, §14 | Residual Alpha vs passive fund | "checks if it beat a passive index fund (`Residual Alpha`)" | AR_R2_ALPHA_ENGINE (DONE) | partial: lab_provenance, edge.json alpha keys (Unverified) | absent (alpha class word not built, ledger 11.01) | MISSING | Alpha class word on the LAB study row |
| D-§15.29 | §8.5, §13, §14 | BH-FDR: not a lucky fluke | "uses `BH-FDR` math to prove the results weren't just a lucky fluke" | STAT_BH_FDR_Q (TODO) | n (no q key) | partial: "strength of proof" word in UI source (2 hits) | PARTIAL | q value behind the strength-of-proof word |

## Section B. Counts

Counted from the verdict column of Section A1 and A2 (see the counts block below). Edition 2 has no §8-§11 bodies, so there is no E2 row for them; their first-ledger rows stand as edition-1 items.

**B1. Delta rows, E2 (189 rows: 160 in A1 for sections 1-13, 29 in A2 for section 15)**

| § | IN (of which doc-only) | PARTIAL | MISSING | REJECTED | total |
|---|---|---|---|---|---|
| §1 | 3 (3) | 3 | 1 | 0 | 7 |
| §2 | 4 (4) | 10 | 10 | 0 | 24 |
| §3 | 1 (1) | 7 | 11 | 0 | 19 |
| §4 | 1 (1) | 8 | 9 | 0 | 18 |
| §5 | 3 (3) | 2 | 8 | 1 | 14 |
| §6 | 1 (1) | 0 | 0 | 0 | 1 |
| §7 | 0 | 15 | 57 | 0 | 72 |
| §8-§11 | none (no E2 bodies) | none | none | none | 0 |
| §12 | 0 | 1 | 3 | 0 | 4 |
| §13 | 0 | 0 | 1 | 0 | 1 |
| §14 | none (no delta; see Basis) | none | none | none | 0 |
| §15 | 2 (2) | 13 | 14 | 0 | 29 |
| all | 15 (15) | 59 | 114 | 1 | 189 |

**B2. First ledger (198 rows), re-derived from its rows:** IN 29 (14 doc-only), PARTIAL 70, MISSING 91, REJECTED 8. Matches its own Section B.

**B3. Combined totals (first ledger + delta = 387 rows):**

| § | IN (of which doc-only) | PARTIAL | MISSING | REJECTED | total |
|---|---|---|---|---|---|
| §1 | 6 (5) | 4 | 5 | 0 | 15 |
| §2 | 5 (5) | 22 | 25 | 0 | 52 |
| §3 | 3 (1) | 9 | 13 | 0 | 25 |
| §4 | 1 (1) | 15 | 11 | 0 | 27 |
| §5 | 5 (5) | 2 | 10 | 1 | 18 |
| §6 | 2 (2) | 0 | 5 | 0 | 7 |
| §7 | 3 (1) | 19 | 57 | 0 | 79 |
| §8 | 0 | 0 | 2 | 1 | 3 |
| §9 | 0 | 5 | 4 | 0 | 9 |
| §10 | 2 (2) | 0 | 1 | 0 | 3 |
| §11 | 0 | 5 | 3 | 3 | 11 |
| §12 | 3 (3) | 1 | 8 | 0 | 12 |
| §13 | 0 | 6 | 7 | 3 | 16 |
| §14 | 12 (2) | 28 | 40 | 1 | 81 |
| §15 | 2 (2) | 13 | 14 | 0 | 29 |
| all | 44 (29) | 129 | 205 | 9 | 387 |

Caveat: the combined counts keep the first ledger's verdicts as written. About 17 of its "no node" rows are stale (D24 below); they were not re-judged here.

The ten most important new MISSING items (for the report, from section A1): D-§2.02 (Dynamic Volatility Scaling), D-§2.09 (Triple-Layered protection), D-§4.11 (sizing multiplier matrix, Type I/II/III undefined), D-§4.10 (regime hard-gate: breakouts OFF in chop), D-§3.14/§3.15 (Stage-2 alignment and base count), D-§3.07/§3.08 (accumulation and distribution days, net delta), D-§3.03 to §3.06 (session volume factor family; blocked by EGE_W9), D-§4.04/§4.05 (Kalman non-chasing gate and posterior sizing), D-§4.14/§4.15 (Sortino gate and velocity metric), D-§5.06 and D-§5.13 (trade_plan Focus 1-3; post-close execution audit). Also D-§2.12 (San-sen, San-ku) and D-§2.16 (VAL stop).

## Section C. Plain-English wording table (§15)

Each term maps to the author's explanation (A2 quote) and the screen it should appear on. Screen order per UI spec section 4: TONIGHT, MARKET, COMMAND, TODAY, MAP, RADAR, FLOW, EP, IPO, SETUPS, HOLDINGS, LAB.

| term | author's explanation (short) | where it should appear |
|---|---|---|
| Polymorphic state machine / FUNNEL_GRADED | Grades every stock 0-100 and shifts gears with market weather | SETUPS row (score word) and COMMAND row; weather words on the MARKET state card |
| Market weather: EXPANDING / CHOPPY / FLUSH | Sunny, Bumpy, Stormy | MARKET state card and the TONIGHT hero (already partly used as "market mood") |
| Four teacher engines | Specialist coaches: Manas routine, Umang catalysts, Sakata/Dalton tug-of-war, Chhirag IPOs | TONIGHT lane table (teacher tag per row); LAB explainer for the coach framing |
| Deliv_Z | Shares taken home into demat | COMMAND presence chip (plain phrase in hover); SETUPS row |
| Ticket_Z | Huge institutional shopping carts | COMMAND presence chip hover |
| DVWAP120 | 6-month average price paid by big buyers; buy near their cost | COMMAND ruler and stock card (plain.ts "average price paid" already exists) |
| Kalman | Smart trend-line that resets after big news gaps | HOLDINGS trail and stock card (state "UNTESTED" word) |
| Hurst and ADF | Trends sticking or snapping back | MARKET state card (three-word scale with hover) |
| PCA absorption | Stocks falling together in herd panic above 55% | MARKET herd strip (plain "how much stocks move together") |
| GARCH | Swings calming down like a coiling spring before a jump | MARKET jumpy strip, after the feed exists (plain.ts: "how jumpy prices are now") |
| Non-ergodic sizing | Never going broke while pressing winners | COMMAND size drawer and LAB (explainer title) |
| Cold / Hot scaling | Smaller after losing streaks, larger on profits | HOLDINGS (operator state) only after owner decision (see D-list) |
| 25% cap | Max 25% of account in one stock | COMMAND size drawer; stock card sizing line |
| GTT safety stop | Server-side stop so a gap cannot ruin the year | HOLDINGS safety checks (Dhan re-auth first) |
| Night-shift PDF intern | Local AI reads exchange PDFs for small companies with no analysts | EP order-win rows (with "list not live yet" until the extraction exists); LAB explainer |
| Shock_Sales_Ann | Order won vs yearly sales | EP order-win row |
| Truth Lab and Luck Filter | Frozen pre-9:15 paper trades tested against chance | LAB governance line and race chart |
| Matched Random Control | "random dart-throwing monkey" | LAB race chart (plain phrase "random picks") |
| Residual Alpha | Beat a passive index fund | LAB study row (alpha class word) |
| BH-FDR | Proves results are not a lucky fluke | LAB and study cells as "strength of proof" word, with q in hover |

Note: "monkey" and "dart-throwing" are the author's words. The UI spec (section 2) requires plain words in body text, so the analogy belongs on LAB as explainer text only.

## Section D. Contradictions and conflicts

Severity: H = changes an action or a number; M = changes a rule or a label; L = wording or count.

| # | sev | edition / file A says | edition / file B says | note |
|---|---|---|---|---|
| D1 | H | E2 header: "100% Unabridged Verbatim §1-§11" | E2 has no headings or bodies for §8, §9, §10, §11; E1 §6 5-sprint roadmap is absent; E2 §6 is a different table | Header claim is false. Missing: E1 §8 overrides (Dhan deferral, N_eff note, 2022 sanitiser), §9 flow picture, §10 hardware, §11 tier list (incl. HMM, VAE/GAN, Bachelier and tree rejections, which are absent from E2). |
| D2 | H | E2 §5 Phase 2: system "places automated Dhan API limit snipes.py and immediate GTT hard stop-loss orders" at 09:30 | P4 translation and ledger 14.69: tool never places orders; E1 §8 Override 1 defers intraday until Dhan re-auth; reconciliation §5 says intraday rules wait on Dhan re-auth | Auto-order placement is an owner decision. Not decided by this audit. |
| D3 | H | E2 §2 Tier 3 and §5 Phase 3: Sakata +4R de-risk x = 1/(m+1), i.e. 20% at 4R | E2 §4 and §12.2 item 1: SAKATA_CHHIRAG_DERISK_4R trims 25% at +4R; Chhirag +4R = 25% | 20% vs 25% at the same trigger. E1 §2.3 uses 20%. Name merges two rules. |
| D4 | H | E2 §4 table, §5 and §15: PCA 55% and 35% are state gates (herd panic above 55%) | Reconciliation 3.6: primary bucket is terciles of the as-of history; the fixed cut is a second UNTESTED label only | Fixed cut presented as operative. |
| D5 | H | E2 §4 sizing matrix and §15 row 5: Cold / Neutral / Hot operator-state multipliers are live | Reconciliation 3.4: OPERATOR_STATE_MARKOV DEFER (needs realised R; forward paper n >= 50); graph node PARKED | Live vs deferred. |
| D6 | H | E2 §7.2 rows 52-53: 5% total open-heat cap | E2 §4, §6 and reconciliation 9.4: ULTRA_HIGH 12% heat (profiles 2/12/8, 1/6/6, 0.5/5/10) | Two heat caps. Resolve before any heat bar is built. |
| D7 | H | E2 §6 (sanitise 2022 scale bug via sanitize_sim_returns_and_scale in run_r3_chop_suite) recommended as an upgrade | Reconciliation 9.2: SKIP, "Certain harmful" (clamping rewrites real prices); ledger 8.03 and 13.13 REJECTED | E2 still recommends what the reconciliation rejected. |
| D8 | H | E2 §4 sizing and §15: GARCH is a working axis; E1 §11 says "A-Tier (Built)" | Reconciliation 4.1: Certain look-ahead in current code; 4.4 DEFER; graph GARCH_VOL_AXIS TODO | Spec overstates; graph and reconciliation are right. |
| D9 | M | E2 §1 and §15 row 1: score graded 0-100 for each stock | Reconciliation 2.4: score published as rank only; no ACT from score until the lane gate passes; P2 translation shows a score bar with words | Display rule conflict. |
| D10 | M | E2 §12.3 and §13: study id AR_REG30_ORDER_DRIFT; §13 says reg30_order_drift.py is "implemented" | Graph id REG30_DRIFT_STUDY (PARKED); reconciliation 8: reg30_order_drift.py NOT adopted (second simulator) | Same item, two ids; "implemented" claim is contradicted. |
| D11 | M | E2 §2 Tier 3: Dalton 94% "3-to-1" continuation is a figure from "Dalton's benchmark studies" | E1 §2.3: single 1986-87 US T-bond sample, unverified hypothesis, never a constant | E2 dropped the caveat. Keep "Unverified" wherever cited. |
| D12 | M | E2 §2 Tier 4: 5-class IPO taxonomy (J-Curve and Flags combined in class 1) | E1 §2.4 and payload: 6 base labels (J_CURVE, IPO_FLAG, SHALLOW_NARROW, SHALLOW_WIDE, DEEP_WIDE, BOTTOM_CARVING) plus IPO_EP; Shallow-Wide (< 20-25%) and Deep-Wide (20-35%) overlap at 20-25% | Count and boundary. |
| D13 | M | E2 §4 regime table and §5 Phase 2: Type I / II / III used as sizing classes; "Type I technical breakouts" | Neither E2 nor E1 defines Type I, II or III (E1 count: 0) | Undefined term drives a sizing matrix. |
| D14 | M | E2 §3: FII index-futures open interest "primarily reflects hedging" and must not be read as direction | P1 translation and UI spec section 5.2: "Foreign money is leaning long: 24.6%" built from the same index-futures long share | UI copy would use the signal E2 says to distrust. Reword before build. |
| D15 | M | E2 §5 Phase 2: gap-veto > 5% | E2 §12.2 item 11: Strong Start skipped if gap >= 5-6%; E1 §2.1 same range | Threshold 5% vs 5-6% (within E2). |
| D16 | L | E2 §5 Phase 3 and §7.4 W4.25: no new off-list ideas after 12:00 IST | E2 §7.4 W4.38 and W7.77: 11:00 IST morning execution focus | Two times; not necessarily a conflict. |
| D17 | L | E2 §5 Phase 2: 5 ex-ante journal fields (W2.12) | E2 §7.4 W5.29: 6-field bundled risk audit | Different sets? Confirm. |
| D18 | L | E2 §7.1: "Trader's Handbook (122 Rules, R01-R121)" | 122 rules but 121 ids | One rule unaccounted. |
| D19 | L | E2 §15 headers cite §8.5, §9.3, §10, §11, §4.2 | E2 has no §8.5, §9.3, §10, §11 and §4.2 is not numbered | Dangling references; §15 says it covers "every single concept in §1-§14" but covers 7 rows. |
| D20 | L | E2 §15 header: "Plain-English Interactive HTML Guide" | File contains a 7-row Markdown table; no HTML | Header promise not met (the satmaps_desk_wireframe.html is a separate file). |
| D21 | L | E2 §12.1 cites §9.2c, §9.3, §10.1, §7.3 and §3 | E2 has no §9.x or §10.x | Dangling references. |
| D22 | L | E2 §3: "five multi-day quantitative footprints" | E2 lists Deliv_Z, session volume factor, accumulation vs distribution, FII/DII (macro, not a footprint), freshness | Count mismatch: four footprints plus one macro item. |
| D23 | L | E2 §2 Tier 2 writes "Umang (StocksGeeks)" | E1 §2.2 writes "Umang Garg" | Name form differs between editions; both refer to the same teacher. |
| D24 | L (ledger) | First ledger: graph has 155 nodes; Section D says 17 proposed nodes are "no node" | build_graph_v2.json now has 172 nodes; the 17 nodes match the first ledger's Section D list exactly (all TODO) | First-ledger "no node" verdicts are stale for rows 1.07 (STOCK_STATE_VECTOR_L0_L7), 2.09 (CARD_UP_DOWN_BASE_LABEL), 2.15 (SETUP_TLR), 2.16 (SETUP_RS_VELOCITY), 2.18 (EXIT_SQUAT_RULE), 2.26 (SETUP_FPP_CPP), 4.05-4.07 (SIZING_PROFILE_NAMES), 5.03 (REG30_EXTRACT_PAYLOAD), 8.02 (STAT_NEFF_INSUFFICIENT_N), 10.03 (LOCAL_LLM_RUNTIME), 13.03 (STAT_BH_FDR_Q), 14.09 (STOP_TRUST_BAND), 14.54 (PRETRADE_EXANTE_CHECKLIST), 14.57 (RISK_DAY_LOCK_GUARD), 14.64 (EXIT_SQUAT_RULE), 14.75 (LAB_FRIDAY_RULE_TRIAL), 14.76 (LAB_OPERATOR_2X2). Not re-edited here. |
| D25 | L (ledger) | First ledger 9.07 and 6.6 treat streak-reversal as "no node" | STAT_STREAK_REVERSAL (TODO) now exists | Same as D24. |

## Risks

- Certain: Edition 2 lacks the §8-§11 and §13 bodies and the §6 sprint roadmap; this is checked by heading scan and by term counts.
- Likely: payload matches are key-level for 11 files and substring-level for the rest. Substring hits (e.g. "stage", "touch", "clock") are marked Unverified where meaning was not read.
- Unverified: most rule-level delta rows (Section A1 §7) are graph-absent checks by title and acceptance text; the rule text itself was read from E2, not from the source manuals. Per-rule status in RB_GEMINI_LEDGER was not opened.
- Unverified: four of the five accepted captures (tonight r14, market r5, command r5, flow r5) were not re-viewed in this pass; their verdicts rely on the first ledger.
- Unverified: E2 numbers (+230%, 94%, 26%, 58%, 80%, the 20-flip example) are reproduced or flagged; only the volatility-drag arithmetic was recomputed (Certain, reproduces).
- Not done: MODEL_WORK_LOG.jsonl was not appended (the user's order allowed one written file only).
