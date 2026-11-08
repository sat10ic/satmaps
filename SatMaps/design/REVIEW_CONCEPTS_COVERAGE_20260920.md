# REVIEW — Concepts coverage: are we capturing the nuances?

Attribution-ID: `attr-satmaps-concepts-coverage-20260920-174` · 2026-09-20
Inputs: `CONCEPTS_DIGEST_20260920.md` (attr …-173; all 71 vault concept files, verbatim numbers) + live SatMaps capture inventory (v1 payload, v2 cohort, EP feed, E1 event data, SETTINGS_TIERS, SPEC_INTRADAY_LIVE, parked-graph state).
Owner question: *"take a look at this folder and see if we are capturing the nuances."*

## Verdict

The **engines capture the spine well**: tightness/contraction (RMV), EP mechanics (feed + EP tier), RS, base structure, breadth/regime, IPO/EP events, entry gates, honest-state discipline. What is **not captured is mostly the exit/ride half** (extension warnings, trail ladder, capture ratio, MAE/MFE), the **weekly-frame rejections** (>20% from 10-wk MA / 3+ green weeks / 3+ bases old), a handful of **quality nuances** (Big Red Day rule, red-cluster reversals, earnings clusters, purple-dot exact rule, move age), and everything **intraday** (Busted / Strong Start / Spot Burst — already specced in `SPEC_INTRADAY_LIVE_20260920.md`, not this desk). Risk/sizing/psych concepts are **deliberately parked** (fail-closed), and ~18 process/psych concepts are **reading-layer only** → future V28 GURU FILE, never engine.

Status legend: **CAPTURED** (live, tested) · **PARTIAL** (some of it live) · **MISSING** · **INTRADAY** (belongs to the intraday lane) · **PARKED** (deliberately withheld) · **READING** (no mechanical rule; tips layer only).

## Coverage table (all 71)

| # | Concept | Status | Where it lives today | Nuance we're missing |
|---|---|---|---|---|
| 1 | Bear Market Playbook | PARTIAL | TAPE regime (BEAR), breadth, EP feed works in bear | 6 Van Tharp types as first-class regime; EP-drought tracker (4+ quarters); pre-open routine |
| 2 | Big Red Day Rule | MISSING | — | Red day >10d old OR high since crossed = ignorable; base-cleanliness input |
| 3 | Broken Leaders | MISSING | — | Structure-break short side (no shorts by design) |
| 4 | Busted Entry | INTRADAY | SPEC_INTRADAY_LIVE P-B (proposed) | 2–3 bar urgency; double-breach sizing |
| 5 | Capture Ratio | MISSING | — | Post-trade audit metric (70%+ benchmark); journal field |
| 6 | Choppy Market | INTRADAY | 3×3 gap matrix = intraday spec; desk has gap fields | Opening-range/A TR flags |
| 7 | Circuit Limits (India) | PARTIAL | G5 circuit-day rvol caveat; G6 circuit-ladder detector (exit-only) | EP skip gap+ORH>12%; 5%-circuit avoid list; 10/20% band preference |
| 8 | Compounding (Account Growth) | PARKED | — | Allocation/compounding math (V91/V96 parked) |
| 9 | Consolidation Quality | PARTIAL | base_depth_pct, RMV, ChopScore, FP events | Up-heavy/down-light volume asymmetry measure; red-day exception rule |
| 10 | Continuation & Reversal Setups | PARTIAL | MA_PULLBACK, AVWAP_PP (continuation); UNDERCUT_RALLY, THREE_BAR_RESET (reversal-ish) | Red-cluster reversal detector (3–5 red days, low volume, force intact); weekly rejections |
| 11 | D2 Setup | **CAPTURED** | D2_CONTINUATION + EP feed (day0, D1 candle, EP_DELAYED) + D2 tier | — |
| 12 | Deep Dive / Procedural Memory | READING | CHARTGYM = practice analog | Practice-loop tooling (not engine) |
| 13 | Discretion vs System | READING | Detectors-not-scores doctrine; TAPE velocity context | Max-5-EPs cap; post-scan filter as UX |
| 14 | Drawdown Rules | PARKED | — | −3%/−5% brakes (risk policy parked) |
| 15 | Earnings Clusters (Cockroach) | PARTIAL | EP feed is per-name; theme aggregates exist | Sector cascade count (3–5 names/sector/quarter) = event-board candidate |
| 16 | Earnings Quality | PARTIAL | EP feed: eps_yoy, revenue_yoy, quality label, concall sentiment | OP growth, margins, consolidated vs standalone, exceptional/deferred-tax flags (source-limited) |
| 17 | Edge (Behavioral) | READING | — | — |
| 18 | Enter before the breakout | PARTIAL | Principle visible in entry gates; anticipation = contrast | Strong Start/Busted (intraday) |
| 19 | Entry Framework | PARTIAL | ENTRY sheet (basis/trigger/buffer/no-chase/expiry/gap/liquidity) | Fresh/trapped/latent supply typing |
| 20 | Episodic Pivots (EP) | **PARTIAL→strong** | EP feed (1,985), EP tier (day0/ED/VOID/AVWAP pullback), EP_DELAYED, EP×IPO cohort, golden-11 | Exit side: extension sell 15% from 10 EMA; 21-EMA trail; gap ≥3% filter; circuit skip >12%; 10/21 EMA pullback zone vs our AVWAP anchor (both, labelled) |
| 21 | Execution Setup | READING | — | Behaviour-reading checklist (tips layer) |
| 22 | Experience / Procedural Memory | READING | — | (dup of #12) |
| 23 | Extension Warnings | MISSING | — | 3–4 bases old / ~50% from move / ~30% from base / 7-of-8 green / second extension → partials 50–90%, trail 10→5-DMA |
| 24 | Failed EPs | PARTIAL | feed gap_status_label, ed_low_broken, D1 quality; FP chart events | Day 2+ entry tracker (pullback to 10/21 EMA; reclaim/failure signals) |
| 25 | Fear Management | READING | — | — |
| 26 | First 50 Trades | PARTIAL | journal, AAR exist | Progressive-overload sizing (parked); review-after-10-trades habit |
| 27 | Flush (Correction Mechanism) | PARTIAL | breadth cooling; base reset concept | Break-below-prior-resting-low count reset (needs stage) |
| 28 | Illiquidity & Impact Cost | PARTIAL | ADTV on tickets (thin flag), liquidity gate in ENTRY sheet | Slippage buffer 0.3–0.6%; turnover floors (₹5cr/₹10–20cr); ₹1cr scale ceiling (parked) |
| 29 | Kula Maggi | READING | — | — |
| 30 | Learning vs Thriving Phase | READING | — | — |
| 31 | MAE and MFE | MISSING | — | Post-trade excursion metrics (winners-only MAE distribution); journal lane |
| 32 | Market Breadth | PARTIAL | TAPE breadth % above 50DMA; v1 breadth columns | up/down >4.5% counts; 20%-in-5-days overheat column; "gears" response |
| 33 | Market Environment | PARTIAL | TAPE regime + breadth + theme matrix | Aggressive/defensive stance as a named output; 4-red-months stat |
| 34 | Market Foundations | PARTIAL | accel5, prior-up %, ATR/ADR, Dist | 3–4-bar duration rhythm; magnitude-by-cap band |
| 35 | Max Pain | PARKED | — | Open-risk sum (needs positions; V91/V96) |
| 36 | Mental Capital | READING | — | — |
| 37 | Mistake Sheet | PARTIAL | AAR/journal | Mistake column + 3-month blank check (scorecard parked) |
| 38 | MTF | PARKED | — | Leverage policy parked |
| 39 | Non-Interference Rule | PARTIAL | no time stop by default; append-only journal | Ride-lane exit doctrine (journal display) |
| 40 | Outcome Bias | PARTIAL | AAR + blind runs = literal countermeasure | — |
| 41 | Overfitting / Curve Fitting | READING | — | — |
| 42 | Pocket Pivot | PARTIAL | HVC_RECLAIM, VSCR, delivery conf; no named pocket-pivot detector | Tightness + stable MA touch + volume-not-the-signal combo |
| 43 | Position Sizing | PARKED | Sizing withheld (fail-closed, by design) | Calculator live only after risk policy |
| 44 | Pre-Breakout Tightness | PARTIAL→strong | RMV TIGHT/ULTRA tags + tightest ring; base depth | Single-tight-day flag (bar size vs own history) |
| 45 | Priority Filtering Post-Scan | READING | Detectors-not-scores + TAPE context | — |
| 46 | Progressive Overload | PARKED | — | Risk ramp parked |
| 47 | Purple Dot Indicator | PARTIAL | HVC/rVol/activity proxies | Exact rule (>5% move on >5L shares) as display meter |
| 48 | Pyramiding | PARKED | — | Position-building parked |
| 49 | Relative Strength | **CAPTURED** | RS63 pctile, rs20, 52WH dist, theme leaders | — |
| 50 | Risk Management | PARKED | — | All constants parked |
| 51 | Sector Rotation | PARTIAL | theme/industry RS matrix, TAPE territories | Group rank tracking (≤40, jumps); Buyer-Demand grades |
| 52 | Short Selling | MISSING | — | Long-only desk (out of scope) |
| 53 | Situational Awareness | PARTIAL | TAPE + breadth + themes ≈ SA surface | 3-line daily SA journal |
| 54 | Stage Analysis | PARTIAL (blocked) | base counting/annotations | PIT `stage` missing in snapshots (H1/H3/H7 blocked) |
| 55 | Stop Loss | PARTIAL | EP tier stop (ED low); exit sheet invalidation/gap-stop | Per-setup stop taxonomy (D2 1.5–2%, VCP base low, IPO 4%); cost-plus milestones |
| 56 | Strategic Thinking | READING | — | — |
| 57 | Strong Start Entry | INTRADAY | SPEC_INTRADAY_LIVE P-A (proposed) | Prior-close hold rule; 2–3 min window |
| 58 | Taxes & Frictional Cost | MISSING (stub) | — | Deliberately unfilled (corpus says: never fabricate) |
| 59 | Timeframe Arbitrage | INTRADAY | SPEC_INTRADAY_LIVE | 5/15/60-min adaptation |
| 60 | Trade Journal | PARTIAL→strong | append-only journal, AAR, plan records | Capture-ratio / MAE-MFE / allocation columns; win-rate stats |
| 61 | Trade Management | PARTIAL | exit sheet (failed-breakout, target-mode, time-stop off) | Partials-into-strength policy; 1:50 R thinking; trail ladder |
| 62 | Trading Screen Layout | PARTIAL | The desk IS the screen (TAPE/HAND/FILE/T2) | 10-wk MA distance number; weekly triple |
| 63 | Trading System Design | PARKED | — | Escalation architecture parked |
| 64 | Trailing Stop | PARTIAL | exit sheet invalidation | MA trail ladder 20→10→5-DMA closing-basis + emergency stop; breakeven rule |
| 65 | VCP | PARTIAL→strong | RMV = quantified contraction; base depth; SQUEEZE; tight-day logic | 4th-green-day exclusion; multi-timeframe VCP |
| 66 | Velocity Trading | INTRADAY | SPEC_INTRADAY_LIVE | Cost-plus milestones 2min/1hr |
| 67 | Velocity vs Magnitude | PARTIAL | REGULAR/IPO/EP tiers encode some split | Declared trade type (velocity/magnitude/hybrid) — needs risk policy |
| 68 | Watchlist Screening | PARTIAL | HAND candidates + detectors; 3-name switcher | Weekly rejections; buying-force %; 5–7-name cap logic |
| 69 | Wyckoff (SOS/LPS) | PARTIAL | HVC_RECLAIM; UNDERCUT_RALLY ≈ spring | Named SOS/LPS mapping (display) |
| 70 | Wyckoff Method | PARTIAL | reactor/activity ≈ accumulation; FP ≈ upthrust | 4-phase labelling (display) |
| 71 | Young vs Old Move | PARTIAL | accel5, prior-up %, dist from base | Move-age meter (60% in 34d = old; rest-bar counts) |

**Tally: 2 CAPTURED · 33 PARTIAL · 9 MISSING · 4 INTRADAY · 7 PARKED · 16 READING.**

## The missing nuances — action list (grouped)

### A. Engine-candidate (goes through the promotion path — display-only until VALIDATED)

**Owner 2026-09-20 (scope hold):** nothing from this list is added to the build yet — pick **max 2–3**, and only after the graph's current pick (V20) / the metrics plan closes. New items go to their own screen or a later stage, never onto the ticket/dossier face; any new tightness metric must reuse RMV or carry a distinct name.

1. **Big Red Day rule** (#2/#9) — cheap from OHLCV: red-day age + high-reclaimed flags into base quality.
2. **Weekly-extended rejection** (#10/#68) — >20% from 10-wk MA, 3+ green weeks, 3+ bases old → reject filter for HAND candidates (currently only 52WH dist exists).
3. **Red-cluster reversal detector** (#10) — 3–5 red days / 4-of-5, low volume, force intact (Manas' "catch the falling knife" family; we have no reversal detector).
4. **Earnings cluster (sector cascade)** (#15) — event-board aggregate: N EP filings per sector per 2–4 weeks.
5. **Single-tight-day flag** (#44/#65) — bar size vs own history percentile (the ">80% of winners had a tight prior day" statistic).
6. **Purple dot exact rule** (#47) — >5% move on >5L shares (display meter; cheap).
7. **Move-age meter** (#71) — % since base origin + bars since base (Young/Old read-out).
8. **Breadth additions** (#32) — up/down >4.5% counts, 20%-in-5-days overheat, "gears" text.
9. **Earnings quality fields** (#16) — OP growth/margins only when a source exists (else UNAVAILABLE-with-reason).
10. **Sector rank deltas** (#51) — group rank vs 3-mo ago (needs 197-group mapping).

### B. Exit-side lane (journal / exit sheet — the "ride" half)
11. **Extension Warnings checklist** (#23) — bases-old, %-from-move, green-day cluster, second extension → partials display.
12. **Trail ladder + emergency stop** (#64/#61) — 20→10→5-DMA closing-basis doctrine as journal display.
13. **Capture ratio + MAE/MFE** (#5/#31/#60) — post-trade metrics on the journal (needs trade log).
14. **Per-setup stop taxonomy** (#55) — EP day-low / D2 1.5–2% / VCP base low / IPO 4%.
15. **Failed-EP Day-2 tracker** (#24) — feed already carries the states; add the Day 2+ view.

### C. Intraday lane (already specced)
Busted (#4), Strong Start (#57), Spot Burst, Choppy 3×3 (#6), Timeframe Arbitrage (#59), Velocity (#66) → `SPEC_INTRADAY_LIVE_20260920.md` (P-A..P-F), gated by the parked V95 live feed.

### D. Parked policy (deliberate — do NOT unpark by accident)
Sizing (#43), risk constants (#50), MTF (#38), pyramiding (#48), drawdown brakes (#14), max pain (#35), progressive overload (#46), compounding targets (#8), trading-system escalation (#63) — all fail-closed until the owner sets policy (V91/V96).

### E. Reading-layer only → V28 GURU FILE
16 concepts with no mechanical rule: #12/#22 (procedural memory), #13, #17, #21, #25, #26 (habit), #29, #30, #36, #39, #40, #41, #45, #52 (contrast), #56, #58 (stub). Each carries its source + tier; contradictions (e.g., EP 30%-growth "doesn't apply in India" vs the guideline; volume-at-entry vs Purple Dot tension) shown side-by-side, never resolved.

## Notes
- **Nothing here changes ranking/confidence/labels** until its formula + frozen validation run has APPROVED state (graph queue rule). Display-only first.
- The vault itself flags **10 unresolved EP contradictions** — the tips layer is where they stay visible; the engine keeps its one documented rule set.
- Two concepts overlap our current *test* surface already (D2, RS) — no action; they're the spine working as intended.
