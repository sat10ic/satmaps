# V11 — Frozen H1–H7 evaluation: results

Attribution-ID: attr-satmaps-v11-h-eval-20260920-136
Date: 2026-09-20 · Node: V11 · Executor: GLM (ZCode) · Status: executor-complete
Protocol: `design/PROTOCOL_V11_H1_H7_20260920.md` (frozen pre-results; includes
PRE-RUN CORRECTION 1) · Runner: `tools/v11_h_eval.py` (sensors imported frozen)

## Verdicts (4,755 events, 32 symbols, 2025-10-20 → 2026-04-29, metric: median forward R @ 10 sessions, ATR-14 denominator)

| Hypothesis | Verdict | n_arm | median R | Increment vs best component | 95% CI |
|---|---|---|---|---|---|
| **H2 thrust-on-coil** | **APPROVED** | 140 | **0.899** | **+0.501** (vs thrust-only 0.398) | [+0.121, +1.100] |
| H1 coil+accum+stage+nearpivot | INSUFFICIENT | 0 | — | — | — |
| H3 regime conditioning of H1 | INSUFFICIENT | 0 | — | — | — |
| H7 liquidity split of H1 | INSUFFICIENT | 0 | — | — | — |
| H4 tight-base gradient | INSUFFICIENT | 2 | −1.705 | −2.354 | floor |
| H5 streak persistence | INSUFFICIENT | 6 | +0.375 | +0.063 | [−2.337, +6.275] |
| H6 EP + fundamentals | INSUFFICIENT-SOURCE | 0 | — | — | — |

## H2 is the headline, and it is the desk's core claim

A range-expansion day (V10 ADRMAX sensor) arriving out of a coiled state
(COIL(t−1) ≤ 30) earned median +0.899 R over the next 10 sessions versus +0.398
for thrust out of a non-coiled state and +0.165 for the complement — a
pre-registered increment of +0.501 R whose bootstrap CI clears zero. The
protocol-mandated correlation disclosure: Spearman(COIL, RMV) = −0.015 across
events — the two tightness-family inputs are effectively uncorrelated as
computed, so the increment is not a collinearity artefact. APPROVED here means
calibration evidence under the frozen protocol and nothing more: per acceptance
4 only this exact experiment version may ever be cited downstream, and nothing
was wired as a production influence.

## Why the rest are INSUFFICIENT (visible by design, acceptance 3)

- **H1/H3/H7 — structural**: the protocol's STAGE(t) enum has no PIT source —
  neither the desk payload nor the 129 V05 snapshots carry lifecycle history —
  so stage is "absent" at every historical t and H1's arm is empty by the
  protocol's own definition. The unlock is concrete: **persist per-session
  lifecycle stage into `history/snapshots`**; H1/H3/H7 then grade on the next
  rerun under V07 with no protocol change.
- **H4 — genuine rarity**: across 4,755 events only 2 combine RMV ≤ 15 with
  near-pivot. Tight bases are real but rare in this mover cohort; the floor
  did its job.
- **H5 — floor**: only 6 coiled events carry a 3+ hot-session streak.
- **H6 — coverage check ran FIRST (36 Chartsmaze datasets inventoried)**:
  surveillance/deals/scanner price datasets only; `earnings_events` holds
  announcement dates, not EPS/sales values with publication timestamps. No
  fabricated values; no other hypothesis blocked.

## Disclosed protocol correction (pre-results)

The frozen text had arms at `COIL ≥ 70`; the frozen V08 sensor's polarity is
lower = more coiled (BAFNAPH, the tightest name, scores 22.0). **PRE-RUN
CORRECTION 1** (committed before the runner produced any result) set the coiled
arm to COIL ≤ 30, chosen against the frozen V08 distribution, not tuned to
outcomes. V08's composite was also extracted verbatim into an importable
`coil_composite()` (protocol rule 3: no copied constants); output values are
byte-identical before/after.

## Limitations (named, not buried)

Overlapping-event dependence (same symbol in arm and complement on adjacent
sessions) is not modeled — the protocol froze the i.i.d. bootstrap; a
block-bootstrap variant would need a protocol v2 and a full V07 rerun. Single
frozen horizon (10 sessions). Single cohort (frozen 32). Transaction costs are
not modeled (ATR-relative R). The ATR-denominator means R is a volatility-unit
return, not a stop-based trade R.

## Verification

- `node tools/verify_rts_game.cjs` → **checks: 159, failed: 0** (158 + the v11
  standing check `v11.frozen_eval_complete_and_ledgered`)
- `node tools/verify_rts_states.cjs` → 8/8
- `py tools/experiment_ledger.py validate` → chain true, 0 problems; 7 new
  EXP-H1…H7 entries carry each verdict and its metrics.

## Honesty

Certain: every number above is reproduced by `py tools/v11_h_eval.py` and stored
in `design/data/v11_h_evaluation.json`. Likely: that H2's edge is driven by the
coil precondition, not the thrust day alone (the component split supports it).
Unverified: whether H2 survives costs, longer histories, or a broader cohort —
out of this protocol's scope by construction.
