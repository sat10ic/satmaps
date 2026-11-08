# Corpus → SatMaps Relevance Map

**Date:** 2026-09-27 · **Corpus:** `book/trading-digests/corpus` — 368 concepts, 4 books (art-business 190 · pinpoint 108 · real-trading 54 · quantum-leap 16), 446 rules, 581 edge cases.
**Method:** full `concepts.jsonl` title inventory per stage (all 15 stages listed with concept IDs); mapped against SatMaps as built (builder, CALIBRATION.md, gates.json, TODAY/radar/drawer/breadth/track).
**Reading guide:** each topic gets a verdict — ✅ Covered · ⚠️ Partial · ❌ Missing — plus the highest-value build items. Framework/judgment concepts are marked KEEP-OUT (correctly not in the tool).

---

## 1. Regime (35 concepts) — ✅ Covered, extendable

**Concepts:** WRI-01-006/007, WRI-03-005, WRI-04-007, WRI-12-001/007, WRI-14-001/002/005–013, WRI-16-007, PIN-04-002/003, PIN-09-001/002/003, PIN-10-002/003/005, PIN-11-001–005, PIN-12-001, QL-11-002/004, QL-18-003.
**SatMaps now (Certain):** BULL/CHOP/BEAR + slope + flip dates + MBI 6-column + 20/50/200DMA + Weinstein `wStageS` + regime×family base rates (CALIBRATION §4) + T2 defensive sentences.
**Gaps → build:**
1. PIN-09-003 breakout-failure clustering as regime tell — count failed breakouts nightly from track record; spike → peak warning banner. (High value, cheap.)
2. PIN-11-002/004 20-EMA recapture ladder — progressive-exposure steps already in T2 words; add the 10/20 cross + retest-hold as drawer checklist states.
3. WRI-14-010 regime dependency matrix — CALIBRATION §4 IS this; surface it per-card (this setup in this regime: n + win rate).
4. PIN-11-003 capitulation marker (heavy volume + sharp drop + reversal, explicitly NOT a buy until follow-through) — new badge, `CAPIT_WATCH`.
**Keep-out:** WRI-04-007 fog-of-war (already honored via n<50 refusal), QL-18-003 carbon policy, QL-11-004 adoption thesis.

## 2. Universe (15) — ✅ Covered

**Concepts:** WRI-01-004, WRI-03-008, WRI-07-002, PIN-06-001/002/003, PIN-17-001/002/003, RT-00-002, RT-05-001/002/006, RT-06-005, RT-09-001.
**SatMaps now:** F&O/Cash/IPO filters, ADTV tiers + dim/hide, SME exclusion disclosed, RS leadership everywhere (PIN-06-001/002 are the product's spine).
**Gaps → build:**
1. PIN-06-003 overhead supply — distance-to-52w-high exists; add trapped-holder proxy (volume-at-high from candle window) as drawer gauge.
2. PIN-17-002 price floor — add NSE ₹-equivalent sub-₹20/₹50 illiquid filter toggle (cheap, high noise-cut).
3. PIN-17-003 beach-ball RS in corrections — in-theme RS rank during BEAR/CHOP already computed; surface "held RS through the dip" badge.
**Keep-out:** RT frontier demographics, prop-firm mancan.

## 3. Screen (19) — ⚠️ Partial (best ROI area)

**Concepts:** WRI-11-003, PIN-03-001, PIN-15-001/002/003/004, PIN-17-004/005/007, PIN-19-001/002, PIN-20-001/002/003, PIN-21-002/003, QL-03-001/002/003/005.
**SatMaps now:** theme primacy + rotation watchlist + IPO screen + earnings watchlist built reaction-first (EP_EVENT/DELAYED/AHEAD/UNVERIFIED) — PIN-19-002/PIN-20-001 are literally implemented.
**Gaps → build:**
1. PIN-15-003 theme case ledger — snapshot store can already emit per-theme persistence (sessions ACCEL, win rate of its setups); new matrix column set.
2. PIN-17-004/005 earnings/revenue growth — `tools/build_screener_fundamentals.py` exists; wire growth + acceleration into IPO/earnings cards (CANSLIM C/A without which the screen is price-only).
3. PIN-19-001 three watchlists (targets/focus/earnings) — radar tabs (Ready/Almost/Watch/New listings) are 80% there; add explicit earnings tab fed by EP_AHEAD.
**Keep-out:** QL-03-* accounting forensics (reverse factoring, DSO/DPO) — no fundamentals pipeline; correctly out of scope until screener fundamentals land.

## 4. Setup (14) — ⚠️ Partial

**Concepts:** PIN-12-004, PIN-13-002, PIN-14-001–009, PIN-21-001/004/005, QL-02-002.
**SatMaps now:** base breakout (parent pattern) + earnings flag (flagship) + IPO breakout + MA reclaim families + DELAYED_EP (56.1%) — the highest-edge subset is covered.
**Gaps → build:**
1. PIN-14-004/005 wedge/pennant/descending channel — computable from the 120-bar candle window; cheapest new detectors.
2. PIN-14-002 cup-and-handle five-stage + PIN-14-007 H&S — needs pivot labeling; medium effort, high recognition value.
3. PIN-14-008 failed-bearish (failed breakdown reversal) — invert existing breakdown logic; small.
4. PIN-14-009 shorts (~7%) — no-short policy is correct for cash EOD; disclose, don't build.
**Keep-out:** QL-02-002 document examination (trade-finance, N/A).

## 5. Geometry (6) — ✅ Covered core, score it

**Concepts:** PIN-07-001/002, PIN-08-001, PIN-12-002, PIN-13-001, RT-07-002.
**SatMaps now:** SQUEEZE + RMV + base depth/width/duration + baseHi R/S flip + Donchian layer.
**Gaps → build:**
1. Base quality score from PIN-12-002 anatomy (depth/width/duration/dry-up) as ONE confidence input — differentiates setups currently treated equal.
2. PIN-08-001 inflection both-side triggers — emit breakdown level alongside breakout trigger (withheld-plan logic already gates display).
3. PIN-13-001 R/S flip backtest — track record can grade "held retest" vs "failed retest" from candles; new base-rate line.

## 6. Trigger (17) — ⚠️ Partial

**Concepts:** WRI-01-011, WRI-03-010, WRI-05-006, WRI-06-009, WRI-12-002/008/013, WRI-15-003, WRI-16-002/009, PIN-08-002/003, PIN-16-002, PIN-17-006, QL-02-001, RT-07-003/004.
**SatMaps now:** predicate gates + rVol confirmation + suppression bar (kill list!) + RS tie-break in rank score + catalyst checklist.
**Gaps → build:**
1. PIN-08-002 both-side discipline — see §5.2; the chart draws trigger, rarely the invalidation side with equal weight.
2. WRI-16-009 pre-execution kill list — suppression bar shows system kills; add trader kill list (late entry >8% past trigger, warning-day, 3-loss streak) as S4 checkboxes.
3. PIN-16-002 timeframe continuity — weekly stage + daily setup agreement chip (wStageS × setup family already in payload; just render the conjunction).
**Keep-out:** RT-07-003 tape/depth timing, QL-02-001 documents (N/A), WRI-15-003 OODA (framework).

## 7. Entry (19) — ⚠️ Partial (EOD-expressible subset)

**Concepts:** WRI-03-002/003, WRI-07-003/005/006, WRI-12-011/012, PIN-10-004, PIN-23-001–010, RT-01-005.
**SatMaps now:** EMA reclaim family (PIN-23-004 SMCI mechanics ≈ MA_RECLAIM/HVC_RECLAIM), first-pullback-after-high logic partially, entry = baseHi with stop.
**Gaps → build (EOD-expressible only):**
1. PIN-23-002 inside-day at support + PIN-23-008 first pullback after range move — both computable EOD from candles + base levels.
2. PIN-23-010 first pullback after NEW high — "do not delete the name" = setupAge/Watch persistence rule; already half-built via carried-over tracking.
3. WRI-03-002 easy-fill-owns-lemon — slippage ladder exists (`tools/slippage_ladder.py`); surface expected-slippage per card soEntries price the lemon.
**Keep-out:** PIN-23-003/005/007/009 intraday mechanics (TWLO/ORB/$1-above-10EMA/Friday) — intraday, correctly out of an EOD tool.

## 8. Risk (53, largest stage) — ⚠️ Partial, highest-stakes gaps

**Concepts (key):** WRI-02-005/014, WRI-04-003/004/006/014, WRI-05-004, WRI-06-002/004/008, WRI-08-008/010, WRI-10-005/006/007/010, WRI-13-001–006/010/012, WRI-14-014, WRI-16-003/005/006, PIN-05-001/002, PIN-06-004, PIN-18-001/002/003, QL-11-001, RT-01-003, RT-02-007, RT-04-003/004.
**SatMaps now:** baseLo−0.5ATR stops, T2T/circuit/liquidity gates, expectancy tables, friction 0.30%, 4-outcomes logic, liquidity-aware offsets (tiered ADR ≈ PIN-18-002).
**Gaps → build:**
1. PIN-05-001 5R minimum vs tool's 2.5R/1.5R — surface R:R per card and add min-R filter; flag the standard gap explicitly rather than silently differing.
2. WRI-10-006 three killers (path/liquidity/hidden correlation) — liquidity gated; add watchlist concentration alert (same-theme correlation, U2 risk heat).
3. WRI-16-006 correlation stress + WRI-16-005 monthly audit — positions engine (Task 10) is the host; add correlation readout when journal exists.
4. WRI-08-008 give-back + WRI-08-010 circuit breaker + WRI-14-014 throttle/cash-as-position — T2 sentences gesture here; add equity-state-aware size governor (3-loss streak → half size).
**Keep-out:** Knightian-uncertainty metaphysics (honored via refusal logic), QL-11-001 hedge doctrine (no derivatives desk), RT-02-007 flash-crash (no intraday).

## 9. Sizing (21) — ✅ Core covered, governor missing

**Concepts:** WRI-05-005, WRI-09-001–013, WRI-13-007/008/009/011, WRI-16-008, PIN-25-001–004.
**SatMaps now:** fixed-% risk + capital cap + lot rounding (v01_sizing, fail-closed) + 5%-at-risk thinking + concentration 4–10 (top-8 cap ≈ PIN-25-002).
**Gaps → build:**
1. WRI-09-012 volatility-normalized governor + WRI-16-008 sizing matrix — regime size multiplier (0.5×/1.0×/1.5×) is owner-pending; ADR-normalized risk per share completes it.
2. WRI-09-011 risk-capital-not-equity + WRI-09-002 sample-size protection — add risk-capital input distinct from account equity in sizing inputs.
3. WRI-09-004/013 backtest tax — G33 engine must shrink parameters before any Kelly-adjacent claim; document "fractional-only" stance (Kelly correctly avoided).
**Keep-out:** WRI-13-007 Shannon's demon, leverage privilege (no-leverage cash tool — correctly absent).

## 10. Management (9) — ❌ Missing engine, text only

**Concepts:** WRI-03-009, PIN-08-004, PIN-10-006, PIN-24-001/002/004/005/006/007.
**SatMaps now:** static exit line ("⅓ at +1R · breakeven · trail 10DMA"), 7 nightly next-action rules spec'd (Task 10 pending).
**Gaps → build (in order):**
1. PIN-24-002 10-EMA trail + 2% hard stop as computed nightly levels per open position (Task 10 completion).
2. PIN-24-001/007 trim-into-extension + prior-resistance — extension-% badge from candles (5-EMA distance) as take-profit nudge.
3. PIN-24-005 parabolic 20% rule — extension guardrail: >20% vertical in ≤4 sessions → trim建议 badge.
4. PIN-10-006 weekly trail ("never shaken out") — weekly-EMA trail option alongside daily.

## 11. Exit (4) — ❌ Thinnest stage, build it

**Concepts:** PIN-12-003, PIN-21-005, PIN-24-003, RT-07-005.
**SatMaps now:** static exit sentence; stage-3/4 tighten logic partially via lifecycle chips.
**Gaps → build:**
1. PIN-12-003 stage-3/4 actions as computed states (tighten → exit) from wStageS + price vs base — mostly a wiring job.
2. PIN-21-005 IPO exit behavior (fast partials, wide trails) — IPO-family exit template distinct from base-breakout template.
3. RT-07-005 holding-period + value-of-no-trade — time-stop rule + "no setup = no trade" S4 empty state copy.
**Keep-out:** PIN-24-003 15-minute rule (intraday).

## 12. Feedback (37) — ✅ Strongest alignment in the corpus

**Concepts:** WRI-02-002/003/004/006/013, WRI-04-002/005/008/013, WRI-05-007, WRI-06-001/006/011, WRI-07-004, WRI-08-012, WRI-09-008, WRI-11-001–008/010, WRI-12-010, WRI-15-001/002/004/005/006, WRI-16-001/004/010/011, PIN-28-001/002, RT-05-005, RT-06-004.
**SatMaps now:** CALIBRATION.md + track record + U1 outcome scorecard + n<50 refusal + decomposition thinking + edge-decay awareness — this stage is the tool's philosophy.
**Gaps → build:**
1. PIN-28-001 journal-as-database + WRI-16-004 post-trade review — journal exists partially; add review screen (what happened to last 10 closed trades vs plan).
2. WRI-11-001/007 decomposition (beta + factors + alpha on a real year) — yearly decomposition strip on track record (how much was market vs selection).
3. WRI-16-010/011 weekly review + 66-day commitment — S4 weekly checklist render (cheap, high-discipline value).
4. WRI-06-011/WRI-07-004 edge decay monitoring — re-run family win rates on rolling 63-session window; decay alert when DELAYED_EP edge compresses.

## 13. Psychology (39) — ⚠️ Correctly thin (KEEP-OUT most)

**Concepts:** WRI-02-001/007–012/015, WRI-03-007, WRI-04-001/009/012, WRI-05-003, WRI-08-001–009/011/013, WRI-10-002, WRI-12-014, WRI-15-007, PIN-03-002/003, PIN-15-004, PIN-26-001–004, PIN-27-001, RT-01-007, RT-03-001/002, RT-07-006/007.
**SatMaps now (rightly):** guardrails not mindset — top-8 cap, session-clock banners, calm mode, T2 defensive sentences, S4 checklist ≈ pre-flight ritual (WRI-08-011), bullets-not-dollars sizing display (≈ PIN-26-002).
**Gaps → build (only the architecturable ones):**
1. WRI-08-002/005/015 mechanism-design (move decision onto desk, system trades despite you, precommitment) — the tool already IS this; add plan-lock (entry/stop/size frozen at log time, edits require reason).
2. PIN-27-001 trust-the-trail emotional cost — drawdown-on-open-position display with trail-distance context ("−0.6R, trail 2.1% away — normal").
**Keep-out:** everything else (apophenia, tilt, biases, gamification, stages-of-competence) — framework material, correctly not product features. Do not bloat the tool with mindset content.

## 14. Microstructure (17) — ⚠️ Covered for EOD, NSE specifics missing

**Concepts:** WRI-03-001/004, QL-11-003, QL-18-001/002, RT-01-001/002/004, RT-02-001–007, RT-03-003/004/005.
**SatMaps now:** SERIES/T2T tagging, circuit collars, delivery %, turnover/ADTV tiers, easy-fill lemon awareness via slippage ladder (tool-side).
**Gaps → build:**
1. RT-03-005 tick size (NSE!) — tick-aware stop/trigger rounding per price band; uniquely NSE-actionable, none of the US-book concepts transfer as directly.
2. WRI-03-001 lemons/adverse selection — expected-slippage-per-card from ADTV tier (slippage ladder already computed; surface it).
3. QL-11-003 four preconditions (tradable-market checklist) — map to gates: liquidity ✓, settlement ✓, no-halt ✓, data-current ✓ as drawer "tradable" checklist.
**Keep-out:** US venue mechanics (ATS/ECN/NMS/maker-taker/dark pools/PFOF) — N/A to NSE cash; SME series note already disclosed.

## 15. Taxonomy (63, largest) — ✅ Philosophy covered, name the objective

**Concepts (key):** WRI-01-001/002/003/005/008/009/010, WRI-03-006, WRI-04-010/011, WRI-05-001/002/008, WRI-06-003/007/010, WRI-07-001, WRI-11-009, WRI-12-003–006, WRI-13-013, WRI-14-003, WRI-17-*, PIN-01-001, PIN-13-003, PIN-16-001, PIN-22-001/002/003, RT-*, QL-10-001.
**SatMaps now:** edge layering (G33 8-factor ≈ PIN-13-003/PIN-22-001), EV×exposure−friction (0.30% assumption ≈ WRI-06-003), negative-sum awareness, second-order thinking in calibration, verified track record (WRI-17-005), six-layer stack thinking (PIN-01-001 ≈ Bands 1–5 + gates).
**Gaps → build:**
1. WRI-06-010 objective function — write the tool's objective down (e.g. "maximize 63-session net-R of published shortlist under 6% heat cap") and gate every new feature against it.
2. PIN-22-002 layer inventory as UI — G33 confFactors already disclose layers; render the layer stack per card (which layers fired).
3. WRI-01-008/12-005 crowded-trade paradox — breadth + theme-concentration + failure-clustering (§1.1) compose a crowding gauge; new tape metric.

---

## Cross-book notes

- **Pinpoint (108) is the build book:** highest direct-implementability density (setups, geometry, entries, management, screens). Prioritize its gaps (§4, §7, §10) for edge.
- **Art-business/Wright (190) is the constitution:** risk/feedback/psychology framework. Mostly honored already (§12 proof); build only architecturable protocols (§8.4, §12.3–4).
- **Real-trading (54) is the NSE adapter:** US microstructure mostly N/A; professional-practice concepts (plans, gates, simulators, risk rules) transfer. Tick size + tradability checklist are the two NSE-native wins.
- **Quantum-leap (16) is out of scope except one:** QL-11-002 (derivatives curve as equity-cost forecast) for commodity/input-driven themes — park until fundamentals pipeline exists.

## Top-10 build list (corpus-grounded, ordered by edge-per-effort)

1. Breakout-failure clustering regime tell (PIN-09-003) — §1.1
2. Regime×family confidence multiplier (WRI-14-010) — §1.3
3. Wedge/pennant + failed-breakdown-reversal detectors (PIN-14-004/005/008) — §4.1/4.3
4. Base quality score (PIN-12-002) — §5.1
5. Inside-day-at-support + first-pullback entries (PIN-23-002/008) — §7.1
6. Min-R filter + 5R-gap disclosure (PIN-05-001) — §8.1
7. Nightly trail/exit engine completion (PIN-24-002, PIN-12-003) — §10.1/§11.1
8. Theme case ledger (PIN-15-003) + rolling edge-decay monitor (WRI-06-011) — §3.1/§12.4
9. NSE tick-aware rounding + per-card slippage (RT-03-005, WRI-03-002) — §14.1/14.2
10. Objective function + layer-stack render (WRI-06-010, PIN-22-002) — §15.1/15.2

*Coverage claims Certain (read from corpus JSONL + SatMaps sources); effort/value orderings Likely: (judgment); rule counts Certain (446 rules rows, 581 edge rows).*
