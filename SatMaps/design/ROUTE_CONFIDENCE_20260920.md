# ROUTE: confidence, not prediction — the practical institutional build

Attribution-ID: attr-satmaps-route-confidence-20260920-057
Date: 2026-09-20 · Owner directive: practical, institutional-not-retail, confidence-instead-of-prediction, all buckets finetuned to NSE.

## 0. The one-line doctrine

The tool never says "this will go up X%". It says: "this setup is ACT / WATCH / STAND DOWN because: rank #R of 150, regime MODE, family trailing hit H% over last N, size S shares at K% risk." Every clause traces to a computed field. Confidence = calibrated permission, not a forecast.

## 1. What the evidence proved (closed ledger — do not relitigate)

| Question | Test | Verdict |
|---|---|---|
| Per-name direction (Lorentzian kNN) | 14y deep store, 5 names, leak-free | NO EDGE — sign flips name to name |
| Per-name direction (GBM retrained on NSE) | 30,553 events, 16y walk-forward, base+CI | INSUFFICIENT (+0.4pp, CI straddles 0) |
| GARCH vol vs ATR | 10 names, corr to realized vol | ATR WINS (+0.187 vs +0.105) — keep ATR |
| Day-of-week bias | ~23k sessions | NO USABLE EDGE (0.44-0.46 flat) |
| 1-lag return autocorrelation | pooled + per name | WEAK but real as context (+0.042 pooled; NETWEB/SUZLON continuation-leaning) |
| Cross-sectional rank (GBM, same features) | 2081 days, 149 names, yearly walk-forward | EDGE: mean IC +0.0335, CI [+0.028,+0.039], decile spread +0.21%/4d |

Reading: direction-from-shape is priced in (twice confirmed, two model families). Ranking-across-names is not fully priced — small, significant, every year 2018-2025. Vol-from-range (ATR) beats vol-from-returns (GARCH) on NSE daily data.
## 2. The four build pillars (each maps to a bucket, NSE-finetuned)

PILLAR A — RANK (from Bucket 1, redeemed as ranking, not direction).
- Nightly cross-sectional score for every liquid name: P(up) from the GBM on 8 structural features, trained on strictly-prior years, retrained yearly, scored daily.
- Displayed ONLY as a rank: "#12 of 150" + decile (D1..D10) + the rank percentile. Never a probability, never a direction call.
- Ablation rule (open): drop mom5/mom21/rs63, re-run; if IC survives, rank earns its pillar; if it collapses, rank = momentum proxy and the RS percentile already covers it — do not ship a duplicate.

PILLAR B — REGIME (from Bucket 3, the context bucket).
- Per-session market_mode (SELECTIVE / DEFENSIVE / NO_TRADE) already in regime_snapshots; the rank is READ ONLY in SELECTIVE.
- The 2026 IC fade (+0.003) is the live proof: when the rank disagrees with the regime, regime wins. Stand-downs are a feature.
- Per-name autocorrelation tag ships as context: continuation-leaning (NETWEB/SUZLON-type) vs mean-reverting (large-cap-type) — tells the trader whether THIS name rewards buying strength or buying dips.

PILLAR C — RISK (from Bucket 4, minus GARCH).
- ATR stays the vol estimator (won outright). Size = f(account, risk%, ATR distance to stop, ADTV cap) — the sizing the tool already does.
- Probabilities-Module pattern ADOPTED AS THE KILL-SWITCH (see section 4): a per-setup-family trailing hit-rate that stands the desk down when the family is cold. This is the one Bucket-4 import.
- GARCH: evaluated, rejected, recorded. Do not revisit without new evidence.

PILLAR D — PROVENANCE (from the project rules, not a bucket).
- Every rank, regime read, and kill-switch state links to its evidence: which past dates, which family record, which CI. T2 drill-down on every claim. No number without a source.
## 3. What the UI becomes (the confidence card)

Each shortlisted name gets exactly one card. No scores-as-signals, no probability dials, no "AI says buy". The card:

```
[SYMBOL]  [ACT | WATCH | STAND DOWN]  Rank #R/150 (D_d)
Regime: SELECTIVE — leaders working.  Style tag: continuation | mean-reversion.
Family: <setup family> — trailing H% (n=N, last 60 sessions).
Plan: entry E · stop S (k% risk) · size Q shares (ADTV-capped).
Why (tap): rank history spark · family record · regime path · evidence rows.
```

- ACT requires all four checks green: rank in D1-D3 AND regime SELECTIVE AND family trailing >= 45% over >= 20 AND size computable within ADTV cap.
- WATCH = setup valid, one check amber (rank D4-D6, or family 35-45%, or DEFENSIVE regime with rank D1).
- STAND DOWN = family cold (<35%), or NO_TRADE regime, or rank in D8-D10, or size uncomputable. Stated plainly: "nothing to do here tonight."
- Retail-shaped language ("87% win chance") is banned. The card speaks permission, evidence, and size.

## 4. The kill-switch (the one Bucket-4 mechanism that ships)

Adopted from the Probabilities-Module pattern, rebuilt honestly:
- Per setup-family trailing hit-rate over the last 60 scored sessions (min 20 to report; below that: "insufficient record" — never a number).
- Family cold (<35% trailing) => every name of that family renders STAND DOWN regardless of rank. The rank can be #1 and the family record still vetoes it.
- Family recovers (>=45% over 20+) => veto lifts automatically. No manual reset, no discretion.
- This is the negative-edge detector idea from the Lorentzian thread, rebuilt at the right level (family record, not per-name margin) after the per-name version was retracted with the look-ahead leak.
## 5. Build order (cheapest-to-stand-up first, each gated)

R1 — Kill-switch + family records. No new model. Compute per-family trailing hit from existing outcomes; render STAND DOWN when cold. Days of work, immediate risk reduction. Gate: unit tests on trailing logic; a cold family vetoes in a fixture.

R2 — Regime gate on rank visibility. rank renders ONLY in SELECTIVE; DEFENSIVE => rank hidden, WATCH max; NO_TRADE => card shows stand-down reason. Gate: three regime fixtures.

R3 — Rank pipeline (Pillar A) as a nightly job ONLY AFTER the momentum ablation passes. If the ablation fails, R3 is CANCELLED and the RS percentile stands alone. Gate: IC reproduced on a fresh name set without retuning.

R4 — Style tag (continuation vs mean-reversion) from the 1-lag autocorrelation, per name, recomputed monthly. Cosmetic-but-useful context. Gate: tag matches the measured sign on the 10 test names.

R5 — Card assembly: ACT/WATCH/STAND DOWN logic from the four checks, with T2 provenance drill-down. Gate: every state reachable in fixtures; no probability or %-chance language anywhere.

## 6. What does NOT get built (and why)

- Per-name direction signals of any kind (twice falsified).
- XGBoost/kNN "prediction" widgets imported from TradingView (marketing funnels; the one good idea — ranking — is rebuilt in-house).
- Grid/DCA systems (wrong instrument class: no 24/7 two-sided NSE book).
- GARCH (ATR beat it; recorded, not revisited).
- Day-of-week bias (no usable effect).
- The Lorentzian classifier as a signal (kept only as archived evidence machinery; no per-bar streaming port).
## 7. Acceptance (measurable, per node)

- Kill-switch: cold family (<35%, n>=20) forces STAND DOWN on 100% of its names in fixture; warm family does not veto. Zero false vetoes on a warm control family.
- Regime gate: rank invisible outside SELECTIVE in all three fixtures.
- Rank (if R3 ships): fresh-cohort IC CI floor > 0 without retuning; rank decile spread reported with CI; momentum ablation documented either way.
- Style tag: sign matches measurement for >=8 of 10 reference names.
- Card: no state can render a probability, a forecast, or a percent-chance claim; every clause has a payload field or is omitted.

## 8. Honesty and open items

Certain: all verdicts in section 1 are from run backtests on real NSE data (deep store + manas.db), code and artifacts on disk (ml/*.py, design/REPORT_*).
Likely: cross-sectional rank carries usable confirmation value at T2 even though it is too small to trade net of retail costs (+0.21%/4d spread pre-cost, unshorted bottom decile on NSE).
Unverified: the rank pipeline has not been productionised; 2026 IC fade (+0.003) may persist — the regime gate is the mitigation, not a fix; the momentum ablation has not run yet (R3's go/no-go).
Open decision for the owner: ship R1+R2 now (pure risk reduction, no model), and hold R3 until the ablation returns.
