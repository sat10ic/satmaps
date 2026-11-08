# SatMaps — Champion Trader + UX Champion Audit
Attribution-ID: attr-satmaps-champion-ux-audit-20260919-019
Date: 2026-09-19 · Personas: USIC swing champion (fast money, small account) + UX lead (TradingView/Deepvue bar). Craft verified against source; two load-bearing claims re-verified by orchestrator (ADTV guard, GSM gap). No live runtime — visual claims Likely-grade.

## VERDICT
Craft skeleton is now genuinely good — one base, one pivot/stop, honest disclosure, real aggression stack (EP + ACCUM_IN_BASE + REACTOR_SURGE). But three things still hurt a small fast-money account: sizing ignores liquidity (no % of ADTV), confidence can sit high on an untradeable name, regime gate is cosmetic. On UX, the drawer trade-plan is the best surface and the chrome around it is the worst — competing ribbons/badges/glyphs bury the one decision that matters.

## PART A — SWING CHAMPION
### Strong points
1. **Entry geometry fixed.** G46/G45: one base store, one pivot+stop per symbol, store priority. Drawer/radar/S4/workspace/chart/copy-levels all call same `computeLevels({pivot,stop})` (`levels.js:5-30`). Distance-to-pivot shown 3 places (`app.js:694,1347,2128`).
2. **Aggression stack is real edge, correctly scoped.** EP (vol-shock+gap+RS), REACTOR_SURGE (activity ≥5.0, dir by close-vs-VWAP `build_theme_matrix.py:1871`), ACCUM_IN_BASE (≥3-sess streak inside forming base `:2120`). All evidence tags, never auto-gates.
3. **Honesty layer unusual.** Gate-withheld plans, thin-liquidity tags, per-factor disclosure, UNVERIFIED/ILLUSTRATIVE labels.

### Big risks
- **R1 — No liquidity participation cap.** `levels.js:6-15` destructures `{pivot,stop,capital,riskPct,maxExpPct}` — `adtvCr` never passed. Verified. ₹5L/100% maxExp into ₹3Cr-ADTV name = 1.7% of day volume; exit is days of its volume. Biggest hole.
- **R2 — Confidence high on junk.** 8 factors (RS .20, vol .15, liq .10, base .15, trend .10, deliv .10, close .10, catalyst .10, `:2338`) ×regime. Liquidity only 10%, floors ₹3Cr. High score ≠ tradeable.
- **R3 — Stop-width not a plan gate.** `app.js:693` computes `stopAdr`, only highlights red if >2 ADR; wideBase gate uses box span not pivot→stop risk. 2.4×ADR box passes with 2-ADR stop.
- **R4 — GSM/ASM not in gates.** `app.js:2196` literally "no GSM". GSM Stage-II/III margin-curbed names pass `evaluateStockGates`.
- **R5 — Regime cosmetic for risk.** In BEAR setup still renders/sizes at full riskPct; regime only scales confidence ×0.7 + banner (`2611`).
- **R6 — Gap-through-stop not modelled.** Risk assumes stop fills at baseLo; results-gap name gaps 8% through 2% stop. `lv.loss` is a fantasy floor.

### Patches
- **P1** liquidity veto in `computeLevels`: cap shares at `0.5%×adtvCr×1e7/pivot`, third pillar of `min()`, surface "exceeds X% of ADTV".
- **P2** liquidity as confidence veto (`:2317`): `adtv_cr<2.0` ⇒ cap confidence at 40.
- **P3** enforce stop-in-ADR: `stopAdr>2.0` ⇒ withhold sizing like gate path (`805-808`), not red text.
- **P4** regime-linked risk: BEAR ⇒ force `riskPct=min(riskPct,1.0)`, show it.
- **P5** gap buffer: `risk=max(pivot*0.02, pivot-stop, 0.5×adr%×pivot)`.
- **P6** wire GSM/ASM into `evaluateStockGates` (`app.js:4604`) from asm evidence store (`build_theme_matrix.py:900`).
- **P7** grade G54 USIC tags via `compute_outcome_scorecard` (`:538`) before they influence anything.


## PART B — UX CHAMPION
### Strong points
1. **Drawer trade-plan best-in-class for speed-to-plan.** Pivot/Stop/Target in three fixed boxes (`shell.html:441-445`) + sizing HUD (shares/committed₹/risk₹). Beats Deepvue stock page.
2. **Beginner funnel real, not a skin.** S1→S4 stepper, plain-language renderers, jargon gloss; mode changes click behaviour.
3. **Calm-down discipline.** `body.calm`, badges off default, `prefers-reduced-motion` honoured.
4. **Funnel carries forward.** sector/ticker/theme pill → filter+flash; no dead ends on main path.

### Clutter & confusion
- **C1 — Ribbon triplicate.** `sectorribbon` + `themeribbon` + two marquee tickers = near-identical sector/industry RS. ~30+ chrome elements before a single stock in pro mode.
- **C2 — Badge sprawl.** Up to 9 badges on one radar card row (`app.js:1655-1671`); confidence `63` has no `/100` scale.
- **C3 — Emoji as information.** ⚡ = reactor/thrust/F&O/EP column (4 meanings); 🌱/⚡ mode buttons unlabeled.
- **C4 — Settings modal is a second product** off the most prominent header button, competing with mode switch.
- **C5 — Four parallel classification systems** (beginner badges / radar tokens / USIC tags / z-score zones) to cross-reference.

### Biggest UX risks
- **Mode schism** — beginner & pro share almost nothing; toggle is two unlabeled glyph buttons, no onboarding.
- **First-10-seconds pro fails "what do I do"** — radar (the decision surface) is 5th view tab.
- **Sizing inputs split across 3 places** (radar `<details>`, drawer HUD, S4) — desync = wrong position size = money bug in a UX costume.
- **Marquee pills are buttons** moving under cursor — Fitts's-law violation; accidental industry-filter changes feel like app "jumped away".

### Top patches (perceived-quality per LOC)
1. **Collapse ribbon triplicate into one strip** — delete marquee tickers; keep one sortable theme ribbon with click→filter.
2. **Decision-grade trade-plan** — session timestamp + "entry only if open ≥ pivot" + inline ADTV/liquidity verdict; ahead of metrics fold.
3. **One pill, one meaning** — cap radar cards at 2 badges (confidence `63/100` + worst hazard); rest to drawer.
4. **Mode toggle → labeled segmented control** + one-line consequence note.
5. **Single source of sizing truth** — radar `<details>` reads from, not owns, capital/risk inputs.

If only three: **1, 2, 3.**

## CROSS-PERSONA SYNTHESIS (the overlap is the priority)
Both personas land on the same surface: **the drawer trade-plan is where craft and UX meet.** Champion wants liquidity+gap+regime wired into size; UX lead wants that verdict surfaced inline ahead of the fold. One fix serves both:

> **Make the drawer trade-plan a single decision-grade verdict**: pivot/stop/target + size capped by ADTV participation + liquidity label + gap-risk note + regime-adjusted risk, all in the three boxes, timestamped. Then strip chrome (ribbons, badges, marquee) so that verdict is the loudest thing on screen.

**Sequenced patch order (highest value first):**
1. **P1+P2** — liquidity veto in sizing + confidence → stops the account-killer.
2. **UX#2** — decision-grade trade-plan → surfaces it.
3. **P3+P5** — stop-in-ADR gate + gap buffer → entry-geometry integrity.
4. **UX#1+#3** — ribbon/badge diet → declutter so verdict leads.
5. **P4+P6** — regime-linked risk + GSM/ASM gates → situational-awareness honesty.
6. **P7** — grade USIC tags, only after G33 outcome data matures.

## VERIFICATION LEDGER
- ADTV not in `computeLevels`: **Certain** (orchestrator re-read `levels.js:6-15`).

## PART C — CROSS-FEATURE SYNTHESIS (do the signals actually combine?)
**Owner question:** do Reactor Scale, VCP, coil, tightness, thrust, burst etc. combine to estimate confidence of a breakout forming? **Answer: NO. They are emitted in parallel, never fused.**

Read of `build_theme_matrix.py:2344-2386` (the G33-CONF scorer). The 8 factors are:
`rs_strength, volume, liquidity, base_quality, trend, delivery, close_strength, catalyst`.

**What is NOT a factor (verified — emitted but never read by the scorer):**
- `reactor_score` (`:1705`) — the Reactor Scale activity score. **Absent from conf_factors.** The single best accumulation tell does not move confidence.
- `reactor_streak` / `reactor_hist` (`:1716-1720`) — the multi-day surge streak. Emitted, unconsumed.
- `rmv` (`:2318`) — Relative Measured Volatility, the tightness/coil measure (RMV≤15 = VCP Stage II, ≤10 = ultra-tight, `:1347`). **Not a factor.**
- `tight` (`:2319`) — the boolean coil flag. Not a factor.
- `thrust` (`:2317`) — the thrust tag. Not a factor.
- `pp` / `ppStreak` (pocket pivot), `burst` (burst power) (`:2338-2340`) — emitted, unconsumed by confidence.
- `stage` (G48 lifecycle: forming/breaking/running/played) — **not a factor.** A "played-out" base scores the same as a "forming" one.
- `closeVsVwap` (`:2327`) — conviction into the close. Not a factor.

**What this means:** the confidence score is an 8-factor linear blend of *generic* quality (RS, volume, liquidity, trend, delivery, close, catalyst, base-depth). It has **no coil/tightness term, no reactor/accumulation term, no lifecycle-stage term, and no multiplicative synergy.** A loose, choppy, reactor-silent name with good RS+trend can out-score a tight coiled base sitting on a 3-day accumulation streak under its pivot — which is exactly backwards for a breakout forming.

**The two failure modes:**
1. **No conjunction.** The highest-probability breakout = tight coil (low RMV) **AND** reactor accumulation streak **AND** forming stage **AND** near pivot **AND** close>vwap. The scorer never ANDs these; it just averages independent sub-scores. Synergy is the whole edge and it's absent.
2. **Tightness is invisible.** `base_quality` (`:2356`) uses base *depth* (hi-lo span), not *tightness/contraction*. A deep-but-coiled VCP and a shallow-but-sloppy base score identically on depth while being opposites on the coil axis.

**Patch (P8 — the real confidence score):**
Add a **coil/accumulation cluster** as a first-class factor group, and make stage a **gate**, not a scalar:
- `coil = f(rmv, tight, eff20)` — tightness/contraction term (weight ~0.15).
- `accum = f(reactor_score, reactor_streak, ACCUM_IN_BASE, pp/burst)` — the reactor/accumulation term (weight ~0.15). This is the fast-money signal currently ignored.
- `stage` as a **multiplier/veto**: `played` ⇒ hard-cap confidence (or exclude); `forming` ⇒ 1.0; `breaking` ⇒ boost. Lifecycle stage should gate, not average.
- **Interaction bonus**: when `coil high AND accum high AND stage=forming/breaking AND dist-to-pivot small`, add a synergy bump — model the conjunction, not just the sum.
- Rebalance: drop `catalyst`/`delivery` to fund coil+accum. Re-grade against `compute_outcome_scorecard` (`:538`) before trusting — same discipline as P7.

**Caveat:** the factors are claimed "calibrated from our own outcome scorecard" (`:2345`) but the comment also shows hand-set weights; verify the calibration actually ran before adding more terms. Unverified.

- GSM absent from gates: **Certain** (`app.js:2196` "no GSM").
- Confidence factors/weights: **Certain** (`build_theme_matrix.py:2338-2342`).
- Regime-only-scales-confidence: **Likely** (`:2765`).
- Chrome/badge visual counts: **Likely** — static read, no live render.
- G54 USIC tag edge: **Unverified** (charter says ILLUSTRATIVE until measured).
- **Not done:** no live build run, no payload inspection, no interaction timing. Sizing-desync (UX R3) unverified at runtime.
