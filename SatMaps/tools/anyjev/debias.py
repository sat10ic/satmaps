#!/usr/bin/env python
"""AnyJev L0 debiasing, ported to numpy only (no torch, no transformers).

Port of the two LABEL-FREE corrections from the upstream project
`nokia-applied-research/AnyJev`, applied to the token logprobs that
`tools/minijev/minijev.py` already returns. Nothing here calls a model: every
function takes already-scored logprob arrays and returns debiased ones.

The two corrections
-------------------
(a) CYCLIC-SHIFT MARGINALIZATION (`shift_marginalize`). Present a K-option
    choice in all K cyclic rotations, so every option occupies every position
    exactly once, then combine the K rows in log space. Position preference is
    a per-position bias: it sweeps the argmax around as the options rotate and
    cancels out of the pool, while a real preference to an OPTION does not.

(b) PRIOR CORRECTION (`correct_prior`). Ask the identical question with the
    state/content replaced by a content-free placeholder, read the resulting
    label-prior, and divide it out. This removes the model's label prior
    (surface-form bias toward certain letters/tokens) with no labels at all.

Why L0 exists
-------------
miniJev's 2026-09-21 calibration recorded judgment items at 2-3 out of 4 with
errors arriving at confidence ~0.98. That is an uncalibrated READOUT, not a
model failure. Upstream AnyJev measures the fix on Qwen3-8B / BANKING77 20-way,
n=300: order-flip rate 0.230 -> 0.073, ECE 0.240 -> 0.184 at L0, and 0.095 with
100-500 labels at L1 (L1 = temperature scaling on top of L0, and it DOES need
labels). L0 uses ZERO labels.

Conventions
-----------
Every array in and out of this module is in LOG space: log-probabilities, not
probabilities. `correct_prior` enforces that with a hard guard, because passing
probabilities into a log-space function returns a silently wrong number rather
than an error. All functions return `np.ndarray` with float dtype.

Cost warning
------------
A K-option choice costs K prefills, because each cyclic rotation is a SEPARATE
model call. Over a rate-limited relay that is K API calls for one question.
Apply L0 to the ESCALATION RESIDUE only - never to the deterministic
pre-screen, and never to a hot path.
"""
from __future__ import annotations

import numpy as np

__all__ = [
    "shift_marginalize",
    "correct_prior",
    "estimate_prior_from_logprobs",
    "flip_rate",
    "MIN_PRIOR_N",
]

# The batch prior needs a batch. Upstream AnyJev activates it only once the
# batch carries at least this many items; below that, the label-prior estimate
# is noise and L0 should use the content-free probe instead. This module does
# NOT enforce the floor (a small batch is a legal call - you just get a noisier
# prior); it is exported so callers can gate on it.
MIN_PRIOR_N = 8

_EPS = 1e-12


def _as_log_vector(x: np.ndarray, name: str) -> np.ndarray:
    """Coerce to a 1-D float array and prove it is LOG space, not probabilities.

    The guard is load-bearing: an earlier scratch implementation took
    probabilities here and returned a silently wrong answer, so a bad unit is
    now a hard error that says what was wrong.
    """
    arr = np.asarray(x, dtype=float)
    if arr.ndim != 1:
        raise ValueError(
            f"{name} must be a 1-D log-probability vector, got shape {arr.shape}")
    if np.isnan(arr).any():
        raise ValueError(
            f"{name} contains NaN ({int(np.isnan(arr).sum())} of {arr.size} "
            f"elements); a log-probability vector must be fully observed")
    if (arr > 0.0).any():
        bad = int((arr > 0.0).sum())
        worst = float(arr[arr > 0.0].max())
        raise ValueError(
            f"{name} expects LOG space, it received a probability: {bad} of "
            f"{arr.size} elements are > 0.0 (max {worst:.6g}). A log-probability "
            f"vector is all <= 0.0; pass np.log(p) instead of p.")
    return arr


def shift_marginalize(option_logprobs: np.ndarray) -> np.ndarray:
    """Marginalize a K-option choice over all K cyclic rotations, in log space.

    Parameters
    ----------
    option_logprobs : np.ndarray, shape (K, K)
        Row r holds the restricted log-softmax over the K label tokens when the
        options were presented in cyclic rotation r (r = 0..K-1). Column j is
        the logprob assigned to OPTION j, so the same option lands in a
        different position in every row.

    Returns
    -------
    np.ndarray, shape (K,)
        For each option j, the logsumexp down the rows of option j's logprob,
        minus log(K): the position-marginalized logprob. A pure position
        preference cancels (every option sees every position once); a genuine
        preference for an option survives.

    Raises
    ------
    ValueError
        If the input is not a square 2-D (K, K) array. The shapes appear in the
        message.
    """
    arr = np.asarray(option_logprobs, dtype=float)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1]:
        raise ValueError(
            "shift_marginalize expects a square 2-D (K, K) array - rows are the "
            f"K cyclic rotations, columns the K options - got ndim={arr.ndim}, "
            f"shape={arr.shape}")

    k = arr.shape[0]
    if k == 0:
        raise ValueError("shift_marginalize got an empty (0, 0) array")

    # scipy-free logsumexp with the all -inf column handled: subtracting -inf
    # would produce NaN, and an option no rotation ever scored is genuinely
    # -inf, not NaN.
    column_max = arr.max(axis=0)
    finite_max = np.where(np.isfinite(column_max), column_max, 0.0)
    pooled = finite_max + np.log(np.exp(arr - finite_max).sum(axis=0)) - np.log(k)
    return np.where(np.isfinite(column_max), pooled, -np.inf)


def correct_prior(observed: np.ndarray, prior: np.ndarray,
                  tau: float = 1.0) -> np.ndarray:
    """Divide the content-free label-prior out of an observed label readout.

    Parameters
    ----------
    observed : np.ndarray, shape (K,)
        LOG p(label | content) for the K labels.
    prior : np.ndarray, shape (K,)
        LOG p(label | no content) for the same K labels - read by asking the
        identical question with the state/content replaced by a content-free
        placeholder.
    tau : float, default 1.0
        Debias STRENGTH. The LOG-space difference is divided by tau
        (`out = (observed - prior) / tau`), NOT raised to a 1/tau power.
        tau = 0.0 skips the correction; tau > 1.0 weakens it toward 0.

    Returns
    -------
    np.ndarray, shape (K,)
        log( p(label | content) / p(label | no content) ) / tau.

    Raises
    ------
    ValueError
        If either argument is not LOG space (any element > 0.0), if the two
        lengths differ, or if tau is 0.

    Notes
    -----
    An all -inf prior is UNUSABLE (the content-free probe assigned zero mass to
    every label) and the correction is SKIPPED - `observed` is returned
    unchanged rather than propagating -inf through the whole readout.
    """
    obs = _as_log_vector(observed, "observed")
    pri = _as_log_vector(prior, "prior")
    if obs.shape != pri.shape:
        raise ValueError(
            f"observed and prior must have the same length, got {obs.shape} "
            f"and {pri.shape}")
    if float(tau) == 0.0:
        raise ValueError("tau must be non-zero; pass tau=1.0 for the full correction")

    if np.isneginf(pri).all():
        return obs.copy()
    return (obs - pri) / float(tau)


def estimate_prior_from_logprobs(logprobs: np.ndarray, labels: list) -> np.ndarray:
    """Estimate the label prior as the MEAN over rotations of each label's logprob.

    Parameters
    ----------
    logprobs : np.ndarray, shape (K, N)
        Row i is the restricted log-softmax for LABEL i; the N columns are the
        K cyclic rotations of the same batch of items.
    labels : list, length K
        The label names, in row order. Used to check the rows line up.

    Returns
    -------
    np.ndarray, shape (K,)
        LOG-space prior estimate, one entry per label.

    Notes
    -----
    THE BATCH PRIOR NEEDS A BATCH. This estimator is only usable once a batch
    has accumulated - upstream AnyJev activates it after `min_prior_n`
    (default 8, exported here as `MIN_PRIOR_N`) items. Below that the estimate
    is noise; use the content-free probe (`correct_prior` with an all -inf
    prior, which skips the correction) instead. This function does NOT enforce
    the floor, so a caller can still inspect a small batch - it just gets a
    noisier prior.

    It also assumes the batch's label marginal is NOT extreme: averaging over
    rotations washes out a per-rotation position bias, but if the batch is
    itself lopsided (90% one label) the "prior" it estimates is that skew, not
    the model's label prior. Check the batch composition before trusting it.
    """
    arr = np.asarray(logprobs, dtype=float)
    if arr.ndim != 2:
        raise ValueError(
            f"estimate_prior_from_logprobs expects a 2-D (K, N) array - rows are "
            f"labels, columns are rotations - got ndim={arr.ndim}, shape={arr.shape}")
    if arr.shape[0] != len(labels):
        raise ValueError(
            f"labels must have one entry per row: {len(labels)} labels for "
            f"{arr.shape[0]} rows of logprobs")
    return arr.mean(axis=1)


def flip_rate(raw_argmax: list, shifted_argmax: list) -> np.ndarray:
    """Fraction of items whose argmax moved between the raw and debiased readout.

    This is the headline regression metric for the correction: on Qwen3-8B /
    BANKING77 20-way, n=300, cyclic-shift marginalization moves order-flip rate
    0.230 -> 0.073. A small move rate is the point - most items already agreed,
    and the ones that move are the ones whose read was position noise.

    Parameters
    ----------
    raw_argmax, shifted_argmax : list of int
        argmax index per item, in the same item order.

    Returns
    -------
    np.ndarray
        0-d float array: changed / total, in [0, 1].

    Raises
    ------
    ValueError
        If the two lists differ in length, or are empty (the rate is undefined).
    """
    raw = list(raw_argmax)
    shifted = list(shifted_argmax)
    if len(raw) != len(shifted):
        raise ValueError(
            f"raw_argmax and shifted_argmax must be the same length, got "
            f"{len(raw)} and {len(shifted)}")
    if not raw:
        raise ValueError("flip_rate got no items; the flip rate is undefined")
    moved = sum(1 for a, b in zip(raw, shifted) if a != b)
    return np.asarray(moved / len(raw), dtype=float)
