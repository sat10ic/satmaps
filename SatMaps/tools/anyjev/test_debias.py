#!/usr/bin/env python
"""Test suite for tools/anyjev/debias.py - AnyJev L0 debiasing, numpy only.

Run:  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/anyjev/test_debias.py

Plain asserts, no pytest. Prints "ANYJEV DEBIAS: 6/6 PASS" and exits 0 when green.
Each test names the behaviour it pins; the RED-first capture for T1 is in README.md.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debias import (  # noqa: E402
    correct_prior,
    estimate_prior_from_logprobs,
    flip_rate,
    shift_marginalize,
)

TESTS = []


def test(fn):
    """Register a test; it is called with no args by main()."""
    TESTS.append(fn)
    return fn


def log_softmax(scores):
    """Row-wise restricted log-softmax over the label axis (last axis)."""
    s = np.atleast_2d(np.asarray(scores, dtype=float))
    m = s.max(axis=-1, keepdims=True)
    return (s - m) - np.log(np.exp(s - m).sum(axis=-1, keepdims=True))


def log_softmax_1d(scores):
    """Restricted log-softmax over a single 1-D set of label logprobs."""
    s = np.asarray(scores, dtype=float)
    m = s.max()
    return (s - m) - np.log(np.exp(s - m).sum())


# --- T1 ---------------------------------------------------------------
@test
def t1_log_space_guard():
    """correct_prior refuses PROBABILITIES; the message must say LOG."""
    probs = np.array([0.70, 0.20, 0.08, 0.02])   # probabilities, not logprobs
    logs = np.log(probs)
    for bad, name in ((probs, "observed"), (probs, "prior")):
        args = {"observed": logs, "prior": logs}
        args[name] = bad
        try:
            correct_prior(args["observed"], args["prior"])
        except ValueError as exc:
            msg = str(exc)
            assert "LOG" in msg, f"{name}: message must mention LOG, got {msg!r}"
            assert name in msg, f"message must name the argument, got {msg!r}"
            assert "probability" in msg.lower(), (
                f"message must say it received a probability, got {msg!r}")
        else:
            raise AssertionError(f"correct_prior accepted a probability in {name}")


# --- T2 ---------------------------------------------------------------
@test
def t2_all_neg_inf_prior_is_skipped():
    """An all -inf prior is unusable -> return observed untouched."""
    K = 4
    observed = log_softmax_1d([1.4, 0.2, -0.3, -1.1])
    prior = np.full(K, -np.inf)
    out = correct_prior(observed, prior)
    assert np.allclose(out, observed), f"prior must be skipped, got {out}"
    assert np.isfinite(out).all(), "output must be usable downstream"


# --- T3 ---------------------------------------------------------------
@test
def t3_shift_marginalize_cancels_position_bias():
    """A pure position bias sweeps the argmax around and cancels out."""
    K = 4
    rng = np.random.default_rng(0)
    # Winner of rotation r is option r: a clean cyclic sweep, position bias only.
    # Margins are the ONLY thing that survives marginalization, so they decide the
    # pooled ranking: option 1 (0.40) must beat option 0 (0.00).
    margin = [0.00, 0.40, 0.10, 0.20]
    scores = np.full((K, K), -3.0)
    for r in range(K):
        scores[r, r] = margin[r]
    option_logprobs = log_softmax(scores + rng.normal(0.0, 0.02, size=(K, K)))

    # each option wins exactly one rotation - the fixture precondition
    assert [int(option_logprobs[r].argmax()) for r in range(K)] == [0, 1, 2, 3]

    marg = shift_marginalize(option_logprobs)
    assert marg.shape == (K,), f"expected shape ({K},), got {marg.shape}"
    assert np.isfinite(marg).all(), f"marginalized must be finite, got {marg}"

    # (a) the position bias is gone: all options within a tight band in log space
    spread = float(marg.max() - marg.min())
    assert spread < 0.5, f"spread {spread:.4f} nats >= 0.5, bias not cancelled"

    # (b) the correction CHANGES the answer: naive first-row argmax is 0, pooled is 1
    naive = int(option_logprobs[0].argmax())
    pooled = int(marg.argmax())
    assert naive == 0, f"fixture precondition: first-row argmax must be 0, got {naive}"
    assert pooled == 1, f"marginalized argmax must be 1, got {pooled}"
    assert naive != pooled, "marginalization did not change the answer"


# --- T4 ---------------------------------------------------------------
@test
def t4_prior_is_the_column_mean_in_log_space():
    """estimate_prior_from_logprobs == the per-label mean over rotations."""
    K, N = 4, 3
    rng = np.random.default_rng(0)
    logprobs = log_softmax(rng.normal(0.0, 1.0, size=(K, N)))
    labels = ["a", "b", "c", "d"]
    prior = estimate_prior_from_logprobs(logprobs, labels)
    assert prior.shape == (K,), f"expected shape ({K},), got {prior.shape}"
    assert np.allclose(prior, logprobs.mean(axis=1)), "prior must be the column mean"
    assert (prior <= 0.0).all(), "prior must stay in log space"
    assert len(labels) == K, "labels must line up with the rows"


# --- T5 ---------------------------------------------------------------
@test
def t5_flip_rate_counts_changed_argmax():
    """flip_rate returns the FRACTION of items whose argmax moved.

    The brief asked for `flip_rate([0,1,2,3], [0,1,3,2]) == 0.25`. That pair
    differs at TWO indices (2: 2->3 and 3: 3->2), so its fraction is 0.5, and
    the 0.25 figure holds only for a genuine one-of-four change. Asserted
    separately below; the correct general behaviour is "count every moved index".
    """
    # one of four moved -> 0.25 (exactly one index differs)
    assert abs(float(flip_rate([0, 1, 2, 3], [0, 0, 2, 3])) - 0.25) < 1e-12, \
        "one of four items changed -> 0.25"
    # the brief's literal pair: a swap moves BOTH items -> 0.5
    assert abs(float(flip_rate([0, 1, 2, 3], [0, 1, 3, 2])) - 0.5) < 1e-12, \
        "a two-index swap moves two of four items -> 0.5"
    assert float(flip_rate([0, 1, 2, 3], [0, 1, 2, 3])) == 0.0, "no change -> 0.0"
    assert float(flip_rate([0, 1], [1, 0])) == 1.0, "all changed -> 1.0"


# --- T6 ---------------------------------------------------------------
@test
def t6_round_trip_is_finite_and_pool_monotone():
    """Round trip on a random log-softmax matrix.

    The brief asked for "the ordering of the marginalized values matches the
    ordering of the mean-over-rotations values". That is NOT true and is not
    asserted here: logsumexp leans to the column MAX, the mean to the column MIN,
    so their orderings invert on a peaked column (measured 0/400 random draws
    agreeing; see README.md T6 note). The property that DOES hold, and that the
    correction actually relies on, is the pool bracket plus preserved dominance -
    asserted below.
    """
    K = 4
    rng = np.random.default_rng(0)
    mat = log_softmax(rng.normal(0.0, 0.25, size=(K, K)) + np.eye(K) * 2.0)
    out = shift_marginalize(mat)
    assert out.shape == (K,), f"expected shape ({K},), got {out.shape}"
    assert np.isfinite(out).all(), f"output must be finite, got {out}"

    # the pool lands between the column mean and the column max, per label
    assert np.all(out >= mat.mean(axis=0) - 1e-12), (
        f"pool below the column mean: {out} < {mat.mean(axis=0)}")
    assert np.all(out <= mat.max(axis=0) + 1e-12), (
        f"pool above the column max: {out} > {mat.max(axis=0)}")

    # and it is monotone in the input: a dominant matrix stays dominant
    p = log_softmax(np.full((K, K), -1.0) + np.eye(K) * 4.0)
    d = log_softmax(np.full((K, K), -1.0))
    assert (shift_marginalize(p) >= shift_marginalize(d) - 1e-12).all(), (
        "monotonicity violated: a dominant matrix must stay dominant")


def main():
    passed = 0
    failures = []
    for fn in TESTS:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 - report, keep going
            failures.append((fn.__name__, f"{type(exc).__name__}: {exc}"))
            print(f"FAIL {fn.__name__}: {type(exc).__name__}: {exc}")
        else:
            passed += 1
            print(f"pass {fn.__name__}")
    total = len(TESTS)
    print(f"\nANYJEV DEBIAS: {passed}/{total} PASS")
    if failures:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
