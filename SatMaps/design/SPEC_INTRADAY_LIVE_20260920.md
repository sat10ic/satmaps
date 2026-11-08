# SPEC — Intraday Live Layer (Fyers) — the trigger SatMaps is blind to

Attribution-ID: attr-satmaps-intraday-live-20260920-048
Date: 2026-09-20 · Author: claude · Status: PROPOSED (read-only; recorded as graph node **V29** on 2026-09-20 — canonical rule framework filed as `design/Manas_Strong_Start_Busted_Deterministic_LLM_Spec_v2.md`, sha `4bb5a72c…404f`)
Companion to: `SPEC_RTS_GAME_2026-09-19.md` (the desk/host), `Manas_Strong_Start_Busted_Deterministic_LLM_Spec_v2.md` (the rule framework — canonical), `SPEC_IPO_EP_FOCUS_20260920.md`.

---

## 0. The one-sentence thesis

**EOD answers "should I trade this name?"; intraday answers "did the market confirm it today?"** SatMaps is EOD (bhavcopy = one bar/day) — a *selector*. It can arm candidates but is structurally blind to the trigger. The Fyers layer is the trigger. This is the intraday-focused build spec.

## 1. What already exists (verified live — reuse, don't rebuild)

| Asset | What it gives | Certainty |
|---|---|---|
| `SatMaps/live_server.py` | FastAPI + Fyers WebSocket daemon. Streams a **~130-symbol focal basket** (sector proxies + top-5 sector constituents + top-10 theme leaders + radar setups). Rolling sub-industry turnover/rVol/flip aggregation @1Hz, tick bursts @4Hz, **dynamic per-symbol subscribe** (`:291`), REST `/api/history` for 1-min candles (`:469`). | Certain |
| `orderflow/market_data/fyers_adapter.py` | WS adapter: quote + **5-level depth** (`DEPTH_LEVELS_PER_SIDE=5`), tick classification, exchange-time parse. Cleaner client than live_server's inline one. | Certain |
| `manas_os/providers/fyers.py` + `fyers_auth.py` | Most mature auth + REST provider, with tests. | Certain |
| Daily prerequisites in the payload | `coil`, `thrust`, `adr20`, `stage`, trend, RS, ADTV — everything the three setups need on the **daily side is already computed**. | Certain |
| v2 prototype fixture | has `regime`, `breadth`, `adr20`, `thrust`, `coil`, `accum` — **absent** `vwap`, `4_5R`, `adtvCr`, `stage`, `ipo`, `epCatalyst` (must be added to host the live layer). | Certain |

**Conclusion: the pipe is ~80% built.** This wires three intraday state machines + four context filters onto an existing stream — not a new integration. The 200-symbol cap is already the design (the focal basket).

## 2. The architectural split (hold exactly, per the Manas spec §3)

```
RAW MARKET DATA (Fyers ticks/1m/15m/depth)
   → FEATURE ENGINE  (deterministic: gap, open≈low, RVOL, undercut, VWAP, base range)
   → RULE ENGINE     (PASS / FAIL / WATCH — no language model)
   → STATE MACHINE   (armed → triggered → invalidated)
   → LLM / UI        (explains, never overrides)
```

- **SatMaps EOD = the qualifier** (G1: setup first, trigger second). A trigger never creates a setup.
- **Fyers intraday = the trigger.** Daily-side logic is done; this adds only the confirmation layer.
- **Hard line:** the deterministic engine decides WHAT HAPPENED; the LLM/UI may only explain WHY IT MATTERS. No override of a failed rule, no invented values.

## 3. The three setups - daily arms (have), intraday confirms (build)

| Setup | EOD arms it (SatMaps has) | Intraday confirms it (build on Fyers) | Frame |
|---|---|---|---|
| **Strong Start** (continuation) | tight coil + not extended + near pivot (`SS_DAILY_ARMED` ~ COIL + stage + distHi) | gap holds, open~low, opening RVOL>=1.5, early positive progress | 1-min, first 3-5 min |
| **Busted** (failed breakdown / shakeout) | quality daily stock in pullback (trend + base intact) | predefined low undercut -> **fails to follow through** -> fast reclaim in <=2-3 bars, close back above the level | 15-min |
| **Spot Burst** (Umang, separate family) | high-ADR fast mover + sector leading (THRUST + ADR>=3% gates) | first leg up -> tight base **above VWAP** -> breakout (opening: anticipation OK; mid-market: volume-confirm required) | 1/5-min |

These three cover the full entry taxonomy - continuation, reversal, momentum-pause. Dont add a fourth until these are calibrated.

### State machines (deterministic; from the spec, do not improvise)
- **Strong Start:** `CANDIDATE -> OBSERVING_OPEN -> TRIGGERED / REJECTED`. Trigger = gap within [min,max] + opening-drawdown >= -0.5% + close-after-window >= open + opening RVOL >= threshold. Stop = observation-window low or <=2% (whichever tighter); too wide -> NO TRADE.
- **Busted:** `REFERENCE_LOW_ARMED -> UNDERCUT -> REVERSAL_WINDOW -> TRIGGERED / EXPIRED / FAILED`. Trigger = undercut <0, then close > reference_low within 3x15-min bars with close-location >=0.70. Entry = reversal-bar high + tick (Mode C, most reproducible). Stop = post-undercut low - tick.
- **Spot Burst:** `FIRST_LEG_CONFIRMED -> BASE_FORMING -> SPOT_ARMED -> TRIGGERED / REJECTED`. Base must hold above VWAP (>=80% of bars); reject persistent below-VWAP bases.

## 4. The four context filters (Umang S42-43) - apply to ALL three setups

Highest-leverage additions because theyre **live environment gates**, fresher than the EOD regime:

1. **4.5R breadth** - `(% up >=4.5%) / (% down >=4.5%) x 100`, computed each tick from the 200-symbol basket. Source operating levels: <400 avoid, 400+ tradeable, 800-900 strong. **A live regime read.**
2. **VWAP hold rate** - of active candidates, fraction that tested-and-reclaimed vs lost VWAP. Real-time "is momentum being rewarded."
3. **ADR >= 3% movement capacity** - gate on your existing `adr20`.
4. **Time windows** - opening (09:15-10:15) vs mid-market (10:30-13:30) vs EOD. Spot Burst: anticipation in opening, volume-confirmation mandatory mid-market.

**Critical rule (hold it):** context can **downgrade** a valid trade, never **upgrade** an invalid trigger. (S62 trade-permission matrix.)

## 5. How it lives in the game (RTS spec, not a separate terminal)

- **Armed nodes glow on the campaign map.** Overnight-armed names show a "watch" state; on intraday confirmation the node transitions - Strong Start triggered / Busted reclaim / Spot armed. **The state machine is the animation.**
- **The dispatch gains a live block.** EOD: "watch ABC above X." At 09:18: *"ABC: gap held, open=low, RVOL 2.1 -> Strong Start TRIGGERED. Entry 412, stop 409 (0.7%)."* The ON/OFF/ADJUSTED verdict made live.
- **Fog of war = unsubscribed.** The 200-cap is honest: names outside the basket render "not tracked live." Dynamic subscribe (`live_server.py:291`) lifts fog on inspect. Uncertainty-as-geography, per the bias doc.
- **4.5R / VWAP = the maps live weather.** EOD regime is yesterdays; live breadth is *todays actual* conditions. BEAR regime + strong live 4.5R = "cautious tape but momentum rewarded today."

## 6. The hard lines (so this doesnt become a casino)

- **Deterministic engine decides facts; nothing overrides a failed rule.** No "the chart looks strong though."
- **200-cap = feature, not bug.** Forces focus on armed candidates - small-account discipline. Dont fight it with a bigger feed.
- **~Zero new daily analytics.** Three intraday state machines over data you already stream. Reuse `live_server.py`; add rule engines + the four context filters.
- **Calibration still gates it.** 4.5R (400/800), 0.5 Cr liquidity, the 3-min window, tightness factors - all `CONFIG` hypotheses per the spec, validated on data before they gate anything.
- **Provenance separation (S64):** Manas core rules != Umang context. Never relabel. `CONTEXT` modifies ranking/size/permission, never rewrites a core trigger.
- **Stop is not negotiable (G4).** Gap below stop -> exit at first executable price. Never `ASK_LLM_IF_RECOVER`.

## 7. Build order (priority)

- **P-A - context spine first** (cheap, applies to everything): 4.5R breadth + VWAP hold-rate + ADR gate + time-window tag, computed each tick from the existing 200-basket. The live "should I even trade today" read.
- **P-B - Strong Start detector** (1-min, opening window). Most-aligned with your existing EOD armed-list (coil + near-pivot).
- **P-C - Busted detector** (15-min). Reversal family; independent value.
- **P-D - Spot Burst detector** (1/5-min, above-VWAP base). Umang family; keep provenance separate.
- **P-E - game integration**: node glow/transitions, live dispatch block, fog-of-war for unsubscribed, live-weather regime.
- **P-F - calibration + falsification** (S67): does 4.5R<400 genuinely cut expectancy? does ADR>3% help after slippage? does above-VWAP base beat VWAP-reclaim? Answer from logged data before trusting any threshold.

## 8. Acceptance (grep/behaviour-verifiable)

1. `live_server.py` (or the orderflow adapter) emits per-tick 4.5R + VWAP-hold-rate for the basket; assert the fields exist and update.
2. Synthetic 1-min series: gaps up, holds open, RVOL>=1.5 -> `STRONG_START_TRIGGERED`; loses open -> `REJECTED`. (Rule engine, no LLM.)
3. Synthetic 15-min series: undercuts a reference low and reclaims within 3 bars with close-location >=0.70 -> `BUSTED_TRIGGERED`; keeps falling -> `FAILED`.
4. Spot Burst: base below VWAP -> `REJECTED`; tight above-VWAP base -> `SPOT_ARMED`.
5. Context gate: a passing trigger under 4.5R<400 -> downgraded/skipped; a FAILING trigger under strong context -> still NO TRADE.
6. Game surface: an armed name transitions state on a mocked tick stream; unsubscribed name renders fog; zero page errors.
7. All numeric thresholds read from a config file, never hard-coded, each tagged `UNCALIBRATED` until P-F.

## 9. Honest limits

- **Tick-rate / latency unverified** - I read `live_server.py`s design (1Hz/4Hz), didnt run it against your live token. Confirm real throughput before trusting the opening-window (3-min) timing.
- **Umang thresholds are source-stated personal rules, explicitly unvalidated edges** (S70 of your own spec). Treat as hypotheses; P-F falsifies.
- **Depth is 5-level on the standard socket** (`DEPTH_LEVELS_PER_SIDE=5`); no 50-level on this feed. Fine for these setups (price/volume/VWAP, not order-flow), but dont promise order-book signals.
- **200-cap means you will miss off-basket movers.** Accepted by design (focus); dynamic-subscribe mitigates on inspect. Not a flaw - a discipline.

---

Risks: **Certain** the plumbing exists and the daily prerequisites are in the payload (read source). **Likely** the three-setup framing is the right scope (continuation + reversal + momentum-pause = full entry taxonomy). **Unverified** - live tick rates, VWAP stability at open, and every Umang/Manas numeric threshold (all `CONFIG` until P-F calibration). Build P-A first; its the cheapest and gates everything else.
