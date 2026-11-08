# Lorentzian Part 3b — frozen-protocol evaluation: results and close

Attribution-ID: attr-satmaps-lorentzian-eval-20260920-151
Date: 2026-09-20 · Executor: GLM-5.3-Flash (ZCode) · Node: Part 3b of the Lorentzian build
Protocol: `PROTOCOL_LORENTZIAN_20260920_glm.md` (frozen) · Spec: `SPEC_LORENTZIAN_20260920_glm.md`
Data: manas.db daily_prices 2021-07 → 2026-09, cocktail of 8, censoring per SPEC 9.2

## Verdict board (8,397 scored events; hit-rate lift vs era base; bootstrap 95% CI)

| Arm | n(up) | hit | base | lift | CI | Verdict |
|---|---|---|---|---|---|---|
| **HOUSE-LORENTZIAN-APPROX-TRAIL** (faithful default) | 2,816 | 48.9% | 48.5% | +0.5pp | [−1.4, +2.4] | **INSUFFICIENT** |
| HOUSE-FUTURE label | 2,231 | 48.3% | 48.5% | −0.2pp | [−2.2, +2.0] | INSUFFICIENT |
| HOUSE-EUCLIDEAN | 3,457 | 48.0% | 48.5% | −0.5pp | [−2.1, +1.1] | INSUFFICIENT |
| HOUSE-EXACT selection | 2,143 | 49.9% | 48.5% | +1.4pp | [−0.6, +3.6] | INSUFFICIENT |
| PINE-LORENTZIAN | 2,999 | 50.4% | 48.5% | **+1.9pp** | **[+0.3, +3.6]** | **APPROVED** |
| Deterministic any-setup | 1,536 | 50.1% | 48.5% | +1.6pp | [−1.0, +4.1] | INSUFFICIENT |

Era base rates: SELECTIVE 48.0% · DEFENSIVE 52.1% · NO_TRADE 48.3% (pooled 48.5%).
Per-era detail is in `design/data/lorentzian_evaluation_glm.json`; notable: the best
house lifts appear in NO_TRADE eras (+5.4pp, n=395), SELECTIVE is dead-flat (−0.4pp).

## The five honest readings

1. **The faithful original is INSUFFICIENT.** The algorithm exactly as shipped, graded
   on 2,816 up-votes with base denominators, adds ~half a point over coin-flip-given-
   base with a CI straddling zero. The TradingView reputation does not transfer to
   honest NSE EOD grading at its own 4-session horizon.
2. **Trailing vs future label: no difference** (±0.2pp). The source's trailing-label
   quirk is not hiding a fixed version — neither semantics predicts.
3. **Lorentzian vs Euclidean: ~1pp apart in Lorentzian's favor** (−0.5pp vs +0.5pp),
   both insufficient. The curved-space metric is the least-bad part of the method,
   but not enough to matter alone.
4. **The PINE-feature arm APPROVED — with the multiplicity caveat stated up front.**
   Five pre-declared arms; the headline (HOUSE) was not the one that crossed zero.
   One-in-five crossing by chance is consistent with this result, and the pine
   normalizations are declared MEDIUM-confidence reconstructions. Per protocol this
   becomes a *hypothesis for a fresh pre-registered run on names outside the
   cocktail* — not a shippable edge, and T2-evidence-only regardless.
5. **Complementarity with the deterministic stack is absent at honest denominators:**
   classifier-up on deterministic days 49.5% vs silent days 48.8% (both CIs straddle
   their bases). The earlier cross-tab's "70% vs 69.2%" was the mismatched-window
   artifact this protocol was built to kill.

## Bottom line for the desk

`EXP-LORENTZIAN-V1` = INSUFFICIENT (seeded in the ledger): the classifier stays
**T2-inspect evidence only, never a gate, never an action label** — exactly the
fencing V00E/V14 imposed before any of this was graded. The one APPROVED arm
(PINE features) is recorded as a hypothesis with its caveat, awaiting a fresh-name
pre-registered rerun. The deterministic stack's own INSUFFICIENT as a broad pool is
equally honest: its value has always been setup-specific, not pool-wide — per-setup
grades are the follow-up this data now supports.

## Disclosed engineering notes

- First run invalidated the EUCLIDEAN arm (a shared precomputed-distance vector
  ignored the arm's metric — caught because its results were byte-identical to the
  Lorentzian arm's; fixed, rerun, numbers now differ as they must).
- The vectorized RMV/COIL mirrors (Part 3a) are equality-verified against the frozen
  functions and surfaced that the frozen slope window is `rmv[t−4] − rmv[t]`.

## Verification

`py tools/lorentzian_knn_glm.py` → 13/13 · `py tools/lorentzian_features_glm.py` →
21/21 · `py tools/lorentzian_eval_glm.py` → exit 0, artifact + ledger seed. Standing
desk harness: currently red from the separate in-flight metrics wave (disclosed in
attr -147/-148); the states gate is 8/8 and this slice touches no prototype files.
