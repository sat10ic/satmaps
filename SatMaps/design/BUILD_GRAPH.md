# SatMaps improvement graph — collated from every review file

Machine-readable board: `design/build_graph.json`. Picker: `python design/build_graph.py --pick`
(aliases: `--show`, `--mark <id> <status>`). Ledger: `design/MODEL_WORK_LOG.jsonl`.

Collated 2026-09-18 from: REVIEW_COCKPIT_2026-09-16 · REVIEW_WAVES_W1-W14_2026-09-17 ·
REVIEW_VISUAL_UX_2026-09-17 · REVIEW_TRADER_UX_2026-09-17 · GLM_AUDIT_TRADING_CRAFT_2026-09-18 ·
HANDOFF_W15_CONSOLIDATED · IMPROVEMENTS.md · DESIGN_BEGINNER_V3 · DESIGN_EARNINGS_AWARE_EP ·
DESIGN_V2_ADAPTATIONS · HANDOFF_BUILD_BRIEF.

## Method

1. **Extraction:** every actionable item in every doc was extracted by three
   verification passes, each item checked against the current code/built-HTML for
   present status (DONE items carry file/line or DOM-string evidence).
2. **Collation:** duplicates merged across docs; dependencies inferred; craft
   corrections from the USIC-persona audit added as the G-craft series.
3. **Drops:** only four items were dropped, each with a researched justification
   recorded in the graph JSON (`X1–X4`): the nested payload shape (superseded by the
   enforced columnar schema contract), the candles-only diet target (the universal
   candleBuffer feeds the drawer/workspace for all names), the live-mode charter
   amendment (superseded by the shipped http(s)-guarded live stack), and the
   1.0% default-risk doc value (superseded by the owner's own 2% setting).
4. **Parked:** owner-gated / upstream-gated items are graph nodes with
   `PARKED-OWNER` / `PARKED-UPSTREAM` status — visible, never lost, never blocking.

## Board (priority order; full detail in build_graph.json)

| ID | Title | Status |
|---|---|---|
| G1 | Base-depth gate on MA_PULLBACK / DELAYED_EP plans | TODO |
| G2 | Wide-stop plan gate (radar + drawer) | TODO (dep G1) |
| G3 | Minimum position-viability warning | TODO |
| G4 | Gap-past-pivot no-chase rule | TODO |
| G5 | Circuit-day volume caveat | TODO |
| G6 | Circuit-ladder detector (exit-only) | TODO (dep G5) |
| G7 | Delivery confirmation into EP/PP | TODO |
| G8 | Divergent-strength tag | TODO |
| G9 | Exit/management guidance per plan | TODO (dep G1) |
| G10 | ASM/GSM + block-deal surfacing on Stock Story | TODO |
| G11 | Dedup OHLCV cross-check | TODO |
| G12 | Content-date fail-closed | TODO |
| G13 | Session-complete return windows | TODO (dep G12) |
| G14 | compound_series second-route re-derivation | TODO (dep G13) |
| G15 | Bare-except triage | TODO |
| G16 | AVG_PRICE close-vs-VWAP conviction | TODO |
| G17 | Industry-relative RS | TODO |
| G18 | 52w distance + efficiency20 | TODO |
| G19 | rturn20 + trades_rel20 | TODO |
| G20 | Theme persistence + concentration warning | TODO |
| G21 | Radar min-price / fresh-listing filters | TODO |
| G22 | Full aria-live announcements | TODO |
| G23 | Dynamic-badge aria-hidden remainder | TODO |
| G24 | RRG small multiples | TODO |
| G25 | RRG legend + label rewrite | TODO |
| G26 | Chip auto-width | TODO |
| G27 | Empty-radar-column live verify | TODO |
| G28 | Session replay scrubber | TODO |
| G29 | Analog finder | TODO |
| G30 | Scenario cursor | TODO |
| G31 | Session-clock guardrails | TODO |
| G32 | PNG export of stock story | TODO |
| G33 | Backtest engine (event-driven, NSE fills) | TODO (deps G1 G5 G11 G13) |
| G34 | Earnings E4: parallel-run + recalibration + flip | TODO |
| G35 | Doc consolidation + archive/ | TODO |
| G36 | No-second-implementation rule codified | TODO (dep G35) |
| G37 | Screen-reader + colour-blind pass | TODO |
| G38 | Payload-deviation record + IMPROVEMENTS size fix | TODO |
| G39 | IMPROVEMENTS P0.2/P0.4 claim reconciliation | TODO (dep G12 G13) |
| P1–P8 | Owner/upstream-parked (E10, E11, U4 activation, sizing rule, regime multiplier, intimations, history backfill, live stack) | PARKED |
| X1–X4 | DROPPED with researched justification (see JSON) | DROPPED |

Statuses of previously-shipped work (regime window, px, no-fabrication, matrix,
store, scorecard, E1–E7/E9/E13/E15, …) are recorded as DONE inside the JSON with
their evidence — 54+ ledger records back them.

## Added 2026-09-18 — G41–G53 (claude-opus-5)

**Corrections first (G41–G44).** Two nodes marked DONE were measured broken on the rendered
page. One statistic in the docs is computed by no code, and one drop was made on the wrong evidence.
Source: `REVIEW_GLM_WAVES_2026-09-18.md`. The picker selects these before G28.

- **G41** chip ink: `inkFor()` works, but `app.css:165-166` forces `#fff` on the children → 81% of chip text fails. Two words.
- **G42** G10 loader: `import duckdb` fails → empty surveillance, 417 ASM symbols unread. Switch to pandas and show the source date.
- **G43** `uncalibrated opaque composite (figure withdrawn)` in CALIBRATION/BUILD_MAP: no code computes it. Strike it or script it.
- **G44** Day-1 EP: calibration predates the catalyst layer, is close-to-close with no stop, and averages the <₹1Cr and ₹1–10Cr cohorts. Status becomes "not yet measured" until the R harness runs (after G33).

**Setup-lifecycle cluster (G45–G53).** Built **only** on SatMaps' own bhavcopy and snapshot
store. No third-party data.

```
G13 ─► G45 base store ─► G46 one-definition base box ─► G47 depth SHORTLIST gate ─► G50 predicate floor
                  │                    │                                                   │
                  │                    ├─► G52 event markers                               ├─► G51 past-base overlay (+G45)
                  │                    │                                                   │
                  └───────────────► G48 lifecycle stages ─► G49 stage-aware radar           │
                                                                                            │
G33 backtest ──────────────────────────────────────────────────────────────────────────────┴─► G53 calibrate constants
         └─► G44 catalysed-EP re-measure
```

Why this order: G46 fixes the geometry defect (median stop 2.78 ADR, 421/432 stops wider than 1.5 ADR)
by taking pivot and stop from the *same* base. G47 then makes depth a real gate: today all 309/309
`wideBase` names stay in the shortlist. G50 folds the remaining craft gates into one predicate:
200DMA `None` no longer passes, `distHi ≥ −25`, ≤1% of ADTV. Constants stay provisional until G53
verifies them with R-based evidence. Verify, don't optimise.

<!-- BOARD:START -->
| ID | Title | Status |
|---|---|---|
| G1 | Base-depth gate on MA_PULLBACK / DELAYED_EP plans | DONE |
| G2 | Wide-stop plan gate on radar + drawer (same rule, both surfaces) | DONE |
| G3 | Minimum position-viability warning | DONE |
| G40 | adtvCr=0 defect: names trading today get zero 20-day ADTV | DONE |
| G4 | Gap-past-pivot no-chase rule | DONE |
| G5 | Circuit-day volume caveat (rvol lies on locks) | DONE |
| G6 | Circuit-ladder detector (consecutive UC, exit-only) | DONE |
| G7 | Delivery confirmation into EP/PP detectors | DONE |
| G8 | Divergent-strength tag (leader in weak industry) | DONE |
| G9 | Exit/management guidance line per plan | DONE |
| G10 | ASM/GSM + block-deal surfacing on Stock Story | DONE |
| G11 | Dedup OHLCV cross-check (sec_bhavdata collision) | DONE |
| G12 | Content-date fail-closed | DONE |
| G13 | Session-complete return windows | DONE |
| G14 | compound_series independent re-derivation | DONE |
| G15 | Bare-except triage (13 sites warn or fail with context) | DONE |
| G16 | AVG_PRICE session-VWAP metrics (close-vs-VWAP conviction) | DONE |
| G17 | Industry-relative RS metric (industry_rs20_pp) | DONE |
| G18 | 52-week high/low distance + efficiency20 metrics | DONE |
| G19 | Relative turnover + trade-count metrics (rturn20, trades_rel20) | DONE |
| G20 | Theme leadership persistence + concentration warning | DONE |
| G21 | Radar filter axes: min price, fresh-listing toggle | DONE |
| G22 | Full aria-live region (filter/view/mode announcements) | DONE |
| G23 | Emoji remainder -> aria-hidden/SVG on dynamic badge sites | DONE |
| G24 | RRG small multiples (weekly/daily context) | DONE |
| G25 | RRG full rewrite: legend + robust labels | DONE |
| G26 | Chip auto-width (tickers >10 chars never clip) | DONE |
| G27 | Empty-radar-column live verification | DONE |
| G41 | Chip ink regression: app.css .chip b/.chip span hardcode #fff, defeating inkFor() | DONE |
| G42 | G10 surveillance loader returns empty (duckdb not installed) -> pandas + visible source date | DONE |
| G43 | Strike uncomputed 'r = +0.012' Theme Score claim (or add the script that computes it) | DONE |
| G28 | Session replay scrubber (fixed Flow Replay successor) | DONE |
| G29 | Analog finder (3 closest historical setups per candidate) | DONE |
| G30 | Scenario cursor on drawer chart (loss-at-stop live) | DONE |
| G31 | Session-clock guardrails (IST banners) | DONE |
| G32 | PNG export of stock-story card | DONE |
| G33 | Backtest engine (event-driven, NSE fill fantasies refused) | DONE |
| G44 | Re-measure the CATALYSED EP with the R harness (Day-1 EP status: not yet measured) | DONE |
| G35 | Doc consolidation: README/DESIGN/TASKS + archive/ | DONE |
| G56 | REACTOR_SURGE evidence tag: reactor >=1.8 with direction resolution + spike/streak distinction | DONE |
| G36 | No-second-implementation rule codified | DONE |
| G57 | Reactor surge markers on the drawer chart (G52 marker grammar) | DONE |
| G60 | Breadth hover explanations: substantive plain-English tooltips for every breadth metric + tape row | DONE |
| G38 | Payload-diet deviation record + IMPROVEMENTS size claim fix | DONE |
| G58 | Accumulation composite: multi-day reactor streak inside a forming base (reactor x setup) | DONE |
| G39 | Divergence between IMPROVEMENTS P0.2/P0.4 'W1 complete' claims and code truth reconciled | DONE |
| G59 | Market-level reactor roll-up: S1 abnormal-activity count + industry concentration | DONE |
| G45 | Own base-history store: one base definition detected from bhavcopy/snapshots | DONE |
| G54 | Port USIC playbook setups (8 detectors) into the builder as evidence tags | DONE |
| G46 | Single-definition base box: pivot and stop from the SAME base (replace mixed 10d-high / 5d-low) | DONE |
| G55 | Port UniDesk momentum detector menu: power_play, inside_bar, momentum_burst, rs_peer_breakout | TODO |
| G47 | Base-depth SHORTLIST gate (wideBase flag -> removal, disclosed) | DONE |
| G61 | Dynamic young-base rule: context requirement scales with listing history | DONE |
| G48 | Setup lifecycle stages: forming -> breaking -> running -> played out (with rebases) | DONE |
| G49 | Stage-aware radar: group by stage, played hidden by default, distance-to-pivot on forming | DONE |
| G50 | Screen as a predicate over a declared floor (gate, not tag) | TODO |
| G51 | Past-base overlay tied to the active predicate | TODO |
| G52 | Chart event markers: breakout, failed poke, squat, past base | TODO |
| G53 | Calibrate floor + base-depth constants on own store (verify, don't optimise) | TODO |
| G37 | Screen-reader + colour-blind simulation pass | TODO |
| G34 | E4: parallel-run dual tags + recalibration + shortlist flip | TODO |
| P1 | PARKED-OWNER: E10 controls popover | DONE |
| P2 | PARKED-OWNER: E11 badges off by default | DONE |
| P3 | PARKED-OWNER: U4 vision-chain activation (fresh reads) | PARKED-OWNER |
| P4 | PARKED-OWNER: position-sizing rule (cash delivery vs leverage) | PARKED-OWNER |
| P5 | PARKED-OWNER: Band-1 regime position-size multiplier | PARKED-OWNER |
| P6 | PARKED-UPSTREAM: intimation route for EP_AHEAD (fresh forward dates) | PARKED-UPSTREAM |
| P7 | PARKED-OWNER: deeper filings history backfill | PARKED-OWNER |
| P8 | PARKED-OWNER: live stack adoption + premarket delta + intraday pace (Fyers session required) | PARKED-OWNER |
| X1 | DROPPED: nested payload metrics shape (IMPROVEMENTS 8) | DROPPED |
| X2 | DROPPED: candles-only-for-setup-rows payload diet target | DROPPED |
| X3 | DROPPED: live-mode charter amendment decision (BEGINNER_V3 9.3) | DROPPED |
| X4 | DROPPED: default risk 1.0% doc value (CALIBRATION §7.1) | DROPPED |
<!-- BOARD:END -->

## Added 2026-09-19 - G62-G70 + amendments (claude, champion+UX+feature-matrix synthesis)

Source: `AUDIT_CHAMPION_UX_2026-09-19.md` - `FEATURE_MATRIX_2026-09-19.md` - `AUDIT_G28-G47_2026-09-19.md`.
This wave folds the three 2026-09-19 audits into the board. Theme: stop adding parallel sensors;
fuse what exists into 4 composites, then stack those into one auditable Edge Stack.

**Urgent safety fixes (picker selects these first):**

| ID | Title | Status |
|---|---|---|
| G68 | Sizing liquidity veto: cap shares at 0.5% of ADTV; adtv<2.0 caps confidence at 40 | TODO (dep G40) |
| G69 | GSM/ASM gate: wire asm evidence store into evaluateStockGates (currently "no GSM") | TODO |
| G70 | Regime risk governor: BEAR forces riskPct<=1.0 (regime gates size, not just confidence) | TODO |

**Composite + Edge-Stack cluster (fuses Groups 1-9 orphans into 4 composites -> 1 stack):**

| ID | Title | Status |
|---|---|---|
| G62 | COIL composite (RMV+Chop+InsideBar+dry-up+eff20) | TODO (dep G53) |
| G63 | ACCUM composite (reactor+streak+ACCUM_IN_BASE+VSCR+pp/burst+HV1Y) | TODO (dep G53) |
| G64 | THRUST composite + structural base-quality score (needs fixed ADRMAX F11) | TODO (dep G53) |
| G65 | Progressive disclosure T0/T1/T2 (composites at glance, granular on expand) | TODO (dep G62/63/64) |
| G66 | Edge Stack T0: 6-checkbox pillar confluence, A+ = 5-6 stacked | TODO (dep G62/63/64/G53) |
| G67 | Beginner Tonight's-Stack tab (renderS0): 6 pillar rows from EOD state | TODO (dep G62/63) |

**Amended pending nodes (see JSON for full text):**

| ID | Amendment |
|---|---|
| G55 | DROP candidate: only inside_bar survives (folds into G62 COIL); power_play/momentum_burst/rs_peer_breakout duplicate existing sensors - drop, else they become new orphans |
| G50 | ABSORBED into G66 Edge Stack (the stack IS the predicate/floor); mark DONE-by-G66 when G66 ships |
| G52 | NARROWED to breakout + failed-poke markers only (squat/past-base cut as clutter); failed-poke = the one new detector worth building |
| G53 | EXPANDED to calibrate the composites + stack constants (verify, dont optimise) - now GATES G62-G66 |
| G37 | Screen-reader/colour-blind pass now also covers the 4 composites + Edge Stack (text, not colour-only) |

**Nothing else dropped.** The 4 composites + Edge Stack subsume the orphaned features
(reactor/RMV/thrust/etc.) by FUSING them, not by deleting the sensors - so no prior DONE
work is wasted; it is reorganised under the 6-pillar model (PART E).

### Build order this wave implies
1. G68/G69/G70 (safety - stop the account-killers, correctness not alpha).
2. G53 (calibration harness gate).
3. G62/G63/G64 (the 4 composites, calibrated hidden factors).
4. G65 + G66 (progressive disclosure + Edge Stack T0).
5. G67 (beginner stack tab) once composites are real.
6. G52-narrowed + G37 + G34 (markers, a11y, earnings E4) after the stack lands.

### Added 2026-09-19 (PART G) - G71-G75: RMV + Reactor leveraged further

Owner insight: RMV and Reactor are underleveraged. Root cause: both read as single point-in-time
scalars when the edge lives in the SERIES and the JOINT state. All fold into COIL(G62)/ACCUM(G63),
never become new badges (owner overload rule); thresholds calibrated in G53.

| ID | Title | Status |
|---|---|---|
| G71 | RMV slope/trajectory (5/10/20d path -> coiling/loosening, not just <=15 level) | TODO (dep G53) |
| G72 | Reactor divergence: activity elevated while price flat/inside base = footprint | TODO (dep G53) |
| G73 | Net reactor pressure: ACCUM-days minus DIST-days over 10-20 sessions | TODO (dep G53) |
| G74 | Coil x Activity quadrant (2x2: RMV x reactor) - 4 decision zones, build-first visual | TODO (dep G62/63) |
| G75 | Drawer RMV contraction sparkline + reactor net-pressure gauge | TODO (dep G71/73) |
