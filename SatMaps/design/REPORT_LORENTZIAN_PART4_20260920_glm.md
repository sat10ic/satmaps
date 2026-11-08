# Lorentzian Part 4 — fresh-cohort rerun + the Kimi engine under the same protocol

Attribution-ID: attr-satmaps-lorentzian-fresh-20260920-152
Date: 2026-09-20 · Executor: GLM-5.3-Flash (ZCode)
Pre-registered: fresh cohort frozen before any run (`tools/lorentzian_fresh_glm.py`
header); protocol: `PROTOCOL_LORENTZIAN_20260920_glm.md`; horizon 4 sessions.

## Verdict board (6,564 labeled examples, 5 fresh names + HAL probe excluded)

| Arm | n(up) | hit | base | lift | CI | Verdict |
|---|---|---|---|---|---|---|
| PINE-FRESH (retest of the Part 3b APPROVED) | 3,020 | 50.1% | 49.6% | +0.5pp | [−1.3, +2.2] | **INSUFFICIENT** |
| KIMI-ASIS (their engine + their raw features) | 2,272 | 49.4% | 49.6% | −0.2pp | [−2.4, +1.9] | **INSUFFICIENT** |
| KIMI-NORM (their engine + fair normalization) | 2,416 | 49.6% | 49.6% | ±0.0pp | [−2.2, +2.1] | **INSUFFICIENT** |

## The KIMI-APPROVED that wasn't — a caught and corrected look-ahead

The first run of the Kimi engine reported **APPROVED: +8.7pp (ASIS) and +10.9pp
(NORM)**, CI well clear of zero. That result was **false**: the walk-forward corpus
folded neighbor examples whose forward labels reached *past* the query date — each
neighbor saw up to 3 days of the future at a 4-session horizon. Removing the leak
(corpus examples only with `t_neighbor + HORIZON < t_query`) collapsed the lift to
−0.2pp / 0.0pp. The two contaminated ledger entries (EXP-KIMI-ENGINE-ASIS/NORM,
seq 20/21) are **INVALIDATED** with full reasons (append-only; the ledger's own
invalidate mechanism), and the corrected numbers live in the artifact + this report.
The sibling's original backtest carries the same fold-order leak — its published
numbers should be treated as look-ahead-inflated until re-run with this fix.

## PINE-APPROVED failed to replicate — as its caveat predicted

Part 3b's PINE arm (+1.9pp, APPROVED on the cocktail) was flagged with a five-arm
multiplicity caveat. On the pre-registered fresh cohort it graded +0.5pp,
INSUFFICIENT. That is the process working: a chance crossing of zero did not survive
an honest retest, and nothing was shipped on it.

## Where this leaves the Lorentzian question

Every arm of both engines — faithful and modern, house and Pine features, trailing
and future labels, approximate and exact selection, raw and normalized — is
**INSUFFICIENT** under the frozen protocol on NSE EOD data. The deterministic stack
as a broad pool is likewise INSUFFICIENT (its value is setup-specific). The desk's
charter (evidence tags, never gates; no institutional-identity claims) was correct
*before* the grading, and the grading now supports it with numbers:
`EXP-LORENTZIAN-V1` INSUFFICIENT · `EXP-LORENTZIAN-PINE-FRESH` INSUFFICIENT ·
`EXP-KIMI-ENGINE-ASIS/NORM` INVALIDATED (look-ahead) with corrected INSUFFICIENT.

## Verification

`py tools/lorentzian_fresh_glm.py` → exit 0, artifact
`design/data/lorentzian_fresh_glm.json` · ledger validate → chain true, 0 problems ·
engine/features fixtures 13/13 + 21/21 (unchanged).

## Honesty

Certain: the look-ahead mechanics, before/after numbers, invalidations, fixture and
harness states (all reproducible). Likely: with a 4-session horizon and 1-pp-scale
effects, only a much deeper corpus (the 16.2y bhavcopy ingest) could ever detect an
edge this small — this protocol correctly reports that none was detectable here.
Unverified: none within scope; no ungraded claims made.
