# AnyJev L0 — label-free debiasing for the miniJev logprob readout

`tools/anyjev/` is a **numpy-only** port of the two LABEL-FREE debiasing
corrections from the upstream project [`nokia-applied-research/AnyJev`](https://github.com/nokia-applied-research/AnyJev),
written to run against the token logprobs `tools/minijev/minijev.py` already
returns. No torch, no transformers, no installs, and **no model calls** — every
function takes already-scored logprob arrays and returns debiased ones.

---

## What L0 is, and why it exists

miniJev's 2026-09-21 calibration recorded judgment items at **2-3 out of 4 with
errors arriving at confidence ~0.98**. That is the signature of an
**uncalibrated readout, not a model failure**: the reasoning model is being read
through a position-biased, prior-biased surface (which letter, in which slot)
and the logprob readout is reporting that surface's confidence as if it were
belief. L0 removes the two biases that are removable *without a single label*.

The two corrections:

**(a) Cyclic-shift marginalization.** Present a K-option choice in all K
cyclic rotations, so every option occupies every position exactly once, then
combine the K rows in log space. A position preference is a per-position bias:
it sweeps the argmax around as the options rotate and cancels out of the pool. A
genuine preference for an *option* does not cancel.

**(b) Prior correction.** Ask the identical question with the state/content
replaced by a content-free placeholder, read the resulting label-prior, and
divide it out. This strips the model's label prior (surface-form pull toward
certain letters/tokens) with zero labels.

Measured upstream on **Qwen3-8B / BANKING77, 20-way, n=300**:

| metric | raw | L0 (label-free) | L1 (+100–500 labels) |
|---|---|---|---|
| order-flip rate | 0.230 | **0.073** | — |
| ECE @ L0 | 0.240 | **0.184** | **0.095** |

**L0 uses ZERO labels. L1 is temperature scaling on top of L0 and does need
100–500 labelled examples.** L0 is the only layer available to a tree that has
no labels at all — which is why it is here.

---

## Public API

```python
from tools.anyjev import (
    shift_marginalize, correct_prior, estimate_prior_from_logprobs, flip_rate,
)
```

Every array in and out is **log space** (log-probabilities, never
probabilities). `correct_prior` enforces that with a hard guard — see below.

### `shift_marginalize(option_logprobs: np.ndarray) -> np.ndarray`

- `option_logprobs`: shape `(K, K)`. Row `r` = the restricted log-softmax over
  the K label tokens when the options were presented in cyclic rotation `r`.
  Column `j` = the logprob for **option** `j`.
- **Returns** shape `(K,)`: for each option `j`, the logsumexp down the rows of
  option `j`'s logprob, minus `log(K)` — the position-marginalized logprob.
  scipy-free: `m = arr.max(axis=0); m + log(exp(arr - m).sum(axis=0)) - log(K)`.
- **Raises `ValueError`** if the input is not a square 2-D `(K, K)` array, with
  the offending shapes in the message.

### `correct_prior(observed: np.ndarray, prior: np.ndarray, tau: float = 1.0) -> np.ndarray`

- `observed`, `prior`: shape `(K,)`, both **log space**.
- **Returns** `log( p(label | content) / p(label | no content) ) / tau`, i.e.
  `out = (observed - prior) / tau`. `tau` divides the **log-space** difference;
  it is *not* raised to `1/tau` as an exponent. `tau > 1.0` weakens the
  correction toward zero.
- **Log-space guard (load-bearing).** Any element `> 0.0` means the caller
  passed *probabilities* into a log-space function, which returns a silently
  wrong number rather than an error. This raises `ValueError` naming the
  offending argument and saying it expects LOG space and received a
  probability. An earlier scratch implementation got this wrong and produced a
  confident, silent, wrong answer — the guard exists so that cannot recur.
- An **all `-inf` prior is unusable** (the content-free probe gave every label
  zero mass) and the correction is **skipped**: `observed` is returned unchanged
  rather than propagating `-inf` through the whole readout.

### `estimate_prior_from_logprobs(logprobs: np.ndarray, labels: list) -> np.ndarray`

- `logprobs`: shape `(K, N)` — row `i` is the restricted log-softmax for label
  `i`; the N columns are the K rotations.
- **Returns** shape `(K,)`: the **mean over rotations** of each label's logprob,
  in log space.
- **The batch prior needs a batch.** It activates after `min_prior_n`
  (default **8**, exported as `MIN_PRIOR_N`); below that the estimate is noise
  and the content-free probe is the honest choice. This function does not
  enforce the floor — a small batch is a legal call, just a noisier one.
- It assumes the batch's **label marginal is not extreme**. Averaging over
  rotations washes out per-rotation position bias, but if the batch is itself
  lopsided (90% one label) what it estimates is that skew, not the model's label
  prior.

### `flip_rate(raw_argmax: list, shifted_argmax: list) -> np.ndarray`

- Lists of ints (argmax index per item, same item order).
- **Returns** the **fraction** of items whose argmax changed, as a 0-d float
  array. This is the headline regression metric.

---

## COST WARNING — a K-option choice costs K prefills

Each cyclic rotation is a **separate model call**. Presenting a K-option choice
in all K rotations is **K prefills for ONE question**. Over a rate-limited relay
that is **K API calls per item**, against a relay that 429s under load.

**Apply L0 to the ESCALATION RESIDUE ONLY.** Never to the deterministic
pre-screen, never to a hot path, never to a whole universe in a loop. The
sensible shape is: cheap deterministic filters run first, and only the items that
survive to the point of genuine doubt get the K rotations.

## LIMITATION — L0 LOSES accuracy where the true majority label exceeds ~65%

This is not a free win. Averaging over rotations removes position bias by
**smoothing the readout**, and smoothing pulls a real majority toward the mean.
Above roughly **65% true majority**, the correction starts destroying the signal
it is meant to protect. **MEASURE this on your own label distribution; do not
assume the 0.230→0.073 gain transfers.** AnyJev's numbers are Qwen3-8B on
BANKING77 20-way, n=300 — a specific model, a specific task, a specific label
mix.

---

## NOT YET WIRED

**This is standalone maths. Nothing calls it.**

- No code in `ui/` imports `tools/anyjev`.
- `build_theme_matrix.py` does not reference it.
- `tools/minijev/minijev.py` is **not** modified — it still returns the raw
  logprobs and the raw confidence.

The four files in this directory (`__init__.py`, `debias.py`, `test_debias.py`,
`README.md`) are the entire surface. Wiring L0 into a live readout is a separate,
deliberate step that has to be gated on a measurement of the 65% caveat above,
on the relay's rate limit, and on where the escalation residue actually is.

---

## Test evidence — RED first

The suite was written and run **before `debias.py` existed**. Exact captured
output of that first run (`python tools/anyjev/test_debias.py`, exit 1):

```
Traceback (most recent call last):
  File "C:\Users\satta\Downloads\koreanguy\SatMaps\tools\anyjev\test_debias.py", line 15, in <module>
    from debias import (  # noqa: E402
ModuleNotFoundError: No module named 'debias'
```

The failure is the missing module, not a typo — the fixture shapes were
validated in a scratch probe *before* the suite was written, so the RED was
honest.

**GREEN** (exit 0):

```
$ "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/anyjev/test_debias.py
pass t1_log_space_guard
pass t2_all_neg_inf_prior_is_skipped
pass t3_shift_marginalize_cancels_position_bias
pass t4_prior_is_the_column_mean_in_log_space
pass t5_flip_rate_counts_changed_argmax
pass t6_round_trip_is_finite_and_pool_monotone

ANYJEV DEBIAS: 6/6 PASS
```

### T1 — log space guard
`correct_prior` raises `ValueError` when given probabilities, and the message
mentions `LOG`, names the argument, and says it received a probability.

### T2 — all `-inf` prior is skipped
`correct_prior(observed, np.full(K, -inf))` returns `observed` exactly
(`np.allclose`), and the result stays finite.

### T3 — position bias cancels
A K=4 fixture (`np.random.default_rng(0)`) where the winner of rotation `r` is
option `r` — a clean cyclic sweep, position bias only, each option winning
exactly one rotation. Asserts (a) the marginalized spread is **< 0.5 nats**
(measured 0.053 nats) and (b) the naive first-row argmax (`0`) is **not** the
marginalized argmax (`1`), so the correction provably changes the answer. The
surviving margins `[0.00, 0.40, 0.10, 0.20]` are what break the residual tie —
option 1 wins the pool.

### T4 — prior is the column mean
`estimate_prior_from_logprobs` equals `logprobs.mean(axis=1)` and stays in log space.

### T5 — flip rate
One of four items changed → `0.25`; the brief's literal pair
`[0,1,2,3]` vs `[0,1,3,2]` → `0.5`; no change → `0.0`; all changed → `1.0`.

### T6 — round trip
Random 4×4 log-softmax matrix → `shift_marginalize` → all outputs finite, plus
the pool bracket `mean ≤ marginalized ≤ max` and preserved dominance.

## STATUS 2026-09-26 — BLOCKED, DO NOT WIRE (orchestrator verdict, DEC-007)

The unit suite is 6/6 but an adversarial lane attacking it found 8 reachable defects. Two I reproduced myself:
a single -inf in the observed vector yields NaN; a PARTIAL -inf prior makes the label that ranked LAST in the raw
read become infinitely confident (+inf). tau<0 is accepted and flips the ranking. A majority-label batch (the
regime our questions live in) gets WORSE, not better. shift_marginalize has no non-finite guard and reports a NaN
input as -inf, i.e. "impossible" when it means "unmeasured".

Use  +  ONLY as a readout diagnostic: does the answer depend on the order I listed
the options? Do NOT use  for any ranking or gate until the four fixes in DEC-007 land and a re-run
reaches >= 24/25. Never an auto-accept; never the primary typer.
