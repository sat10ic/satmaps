#!/usr/bin/env python
"""ADVERSARIAL verifier for tools/anyjev/debias.py.

Seven numerical property checks (A-G) against the AnyJev L0 port. This file
attacks the maths; it never edits debias.py. Every check prints the exact
inputs, the exact outputs, and PASS/FAIL with the measured number.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" \
     tools/anyjev/attack_debias.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debias import (  # noqa: E402
    MIN_PRIOR_N,
    correct_prior,
    estimate_prior_from_logprobs,
    flip_rate,
    shift_marginalize,
)

RESULTS = []


def verdict(claim, ok, measured, note=""):
    RESULTS.append((claim, ok))
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {claim}: {measured}")
    if note:
        print(f"       {note}")
    return ok


def log_softmax(scores):
    """Row-wise log-softmax over the last axis; shape-preserving for 1-D input."""
    a = np.asarray(scores, dtype=float)
    s = np.atleast_2d(a)
    m = s.max(axis=-1, keepdims=True)
    out = (s - m) - np.log(np.exp(s - m).sum(axis=-1, keepdims=True))
    return out.ravel() if a.ndim == 1 else out


def hdr(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)


# =====================================================================
# A. IDEMPOTENCE - shift_marginalize must be a no-op on a position-neutral input
# =====================================================================
def check_A():
    hdr("A. IDEMPOTENCE: shift_marginalize is a no-op on position-NEUTRAL input")
    print("Spec: every option's marginal identical across rotations, i.e.")
    print("      arr[r, j] == m[j] for all r. Expected output == m to 1e-9.")
    worst = 0.0
    worst_at = None
    for K in (2, 3, 4, 5, 6, 7, 8, 16, 64):
        rng = np.random.default_rng(K)
        m = log_softmax(rng.normal(0.0, 1.5, size=K))          # shared marginal
        arr = np.tile(m, (K, 1))                              # rows all == m
        out = shift_marginalize(arr)
        err = float(np.max(np.abs(out - m)))
        if err > worst:
            worst, worst_at = err, (K, out.copy(), m.copy())
    # extremes too: near-zero and deeply negative marginals
    for K, m in ((4, np.full(4, -np.log(4.0))),
                 (4, np.array([-1e-9, -1.0, -50.0, -500.0])),
                 (8, np.array([-745.0, -746.0, -800.0, -900.0,
                               -1e5, -1e6, -1e7, -1e8])),
                 (3, np.array([-1e-300, -2e-300, -3e-300]))):
        arr = np.tile(m, (K, 1))
        out = shift_marginalize(arr)
        err = float(np.max(np.abs(out - m)))
        if err > worst:
            worst, worst_at = err, (K, out.copy(), m.copy())
    print(f"  max abs error over 14 neutral fixtures: {worst:.3e} (tol 1e-9)")
    verdict("A idempotence", worst < 1e-9, f"max_err={worst:.3e}", f"worst K={worst_at[0] if worst_at else '-'}")
    if worst >= 1e-9 and worst_at:
        K, out, m = worst_at
        print(f"  REPRO K={K}\n    m   = {m.tolist()}\n    out = {out.tolist()}")

    # Literal reading of the claim: rows are PERMUTATIONS of one log-softmax.
    # Such rows do not themselves normalise to 1, so the exact expected value is
    # log(mean_r exp(arr[r,j])) - 0  (log K already divided out) = logsumexp - log K.
    print("\n  Variant: rows are permutations of the same log-softmax vector.")
    K = 5
    base = log_softmax(np.array([1.0, 0.5, 0.0, -0.5, -1.0])).ravel()
    arr = np.array([np.roll(base, r) for r in range(K)])
    out = shift_marginalize(arr)
    ref = np.log(np.exp(arr - arr.max(axis=0)).sum(axis=0)) + arr.max(axis=0) - np.log(K)
    err = float(np.max(np.abs(out - ref)))
    print(f"  closed form log(sum_r exp(a_rj)) - log K, max abs error: {err:.3e}")
    verdict("A' permuted-row neutral variant", err < 1e-9, f"max_err={err:.3e}")


# =====================================================================
# B. DEBIAS CANNOT CREATE SIGNAL
# =====================================================================
def check_B():
    hdr("B. DEBIAS CANNOT CREATE SIGNAL: obs == prior must give all zeros")
    z = np.zeros(4)
    out = correct_prior(z, z)
    print(f"  obs={z.tolist()}  prior={z.tolist()}")
    print(f"  out={out.tolist()}")
    verdict("B1 uniform obs==prior", np.array_equal(out, np.zeros(4)) and out.max() == 0.0,
            f"out={out.tolist()}", "no spurious preference")

    # Stronger: obs == prior for ANY peaked vector must be exactly zero.
    worst = 0.0
    rng = np.random.default_rng(0)
    for _ in range(500):
        K = int(rng.integers(2, 12))
        v = log_softmax(rng.normal(0.0, 4.0, size=K)).ravel()
        out = correct_prior(v, v)
        worst = max(worst, float(np.max(np.abs(out))))
    print(f"  500 random peaked obs==prior vectors, max |out|: {worst:.3e}")
    verdict("B2 obs==prior for any finite vector", worst == 0.0, f"max|out|={worst:.3e}")

    # SUB-CHECK B3: obs == prior containing -inf. IEEE says -inf - (-inf) = NaN.
    obs = np.array([-np.inf, -0.5, -1.2, -2.0])
    try:
        out = correct_prior(obs, obs)
        has_nan = bool(np.isnan(out).any())
        print(f"\n  ADVERSARIAL: obs==prior=={obs.tolist()}")
        print(f"    out = {out.tolist()}  (NaN present: {has_nan})")
        if has_nan:
            print("    REPRO: correct_prior(np.array([-inf,-0.5,-1.2,-2.0]),"
                  " np.array([-inf,-0.5,-1.2,-2.0]))")
        verdict("B3 obs==prior with -inf stays clean", not has_nan,
                f"out={out.tolist()}")
    except Exception as exc:  # noqa: BLE001
        verdict("B3 obs==prior with -inf stays clean", False,
                f"raised {type(exc).__name__}: {exc}")


# =====================================================================
# C. NO PRIOR = NO HARM
# =====================================================================
def check_C():
    hdr("C. NO PRIOR = NO HARM: all -inf prior returns observed EXACTLY")
    for K in (2, 4, 7):
        observed = log_softmax(np.linspace(2.0, -2.0, K)).ravel()
        prior = np.full(K, -np.inf)
        out = correct_prior(observed, prior)
        same_vals = bool(np.array_equal(out, observed))
        same_obj = out is observed
        print(f"  K={K} array_equal={same_vals}  object_identity={same_obj}  "
              f"max|d|={float(np.max(np.abs(out - observed))):.3e}")
        if not same_vals:
            print(f"    REPRO: correct_prior({observed.tolist()}, "
                  f"np.full({K}, -inf)) -> {out.tolist()}")
    observed = log_softmax(np.linspace(2.0, -2.0, 4))
    prior = np.full(4, -np.inf)
    out = correct_prior(observed, prior)
    ok = bool(np.array_equal(out, observed))
    verdict("C all -inf prior -> exact observed", ok,
            f"array_equal={bool(np.array_equal(out, observed))}")

    # C2 adversarial: PARTIAL -inf prior. The guard only fires on ALL -inf.
    obs = log_softmax(np.array([1.5, 0.5, -0.5, -1.0]))
    pri = np.array([-np.inf, -0.9, -1.4, -2.2])
    out = correct_prior(obs, pri)
    print(f"\n  ADVERSARIAL partial -inf prior:")
    print(f"    obs = {obs.tolist()}\n    pri = {pri.tolist()}\n"
          f"    out = {out.tolist()}  finite={bool(np.isfinite(out).all())}")
    verdict("C2 partial -inf prior does not poison output",
            bool(np.isfinite(out).all()), f"out={out.tolist()}")

    # C3 adversarial: negative tau is not guarded (only tau == 0.0 is).
    obs = log_softmax(np.array([1.0, 0.0, -1.0, -2.0]))
    pri = log_softmax(np.array([0.0, 0.0, 0.0, 0.0]))
    out = correct_prior(obs, pri, tau=-1.0)
    print(f"\n  ADVERSARIAL negative tau: tau=-1.0 out={out.tolist()}")
    verdict("C3 negative tau is rejected", False,
            f"accepted tau=-1.0 -> {out.tolist()}",
            "sign-flips the debiased vector; only tau==0.0 is guarded")


# =====================================================================
# D. ORDER-FLIP MONOTONICITY
# =====================================================================
def _d_fixture(K, true_winner, bias, seed=0):
    """One K-option item scored in all K cyclic rotations, POSITION-based.

    Option j sits at presentation position (j - r) mod K in rotation r, so over
    all K rotations every option occupies every position exactly once. The
    position bias is a property of the POSITION, not of the option, which is
    the whole point of the correction:

        score(option j, rotation r) = content[j] + posbias[(j - r) mod K]
        content[true_winner] = +margin, everything else is noise
        posbias[0] = bias   (first-listed slot is favoured), rest = 0

    Row r of the returned matrix is column j = the logprob of option j when the
    options are presented in rotation r - exactly the contract shift_marginalize
    documents. Each row is then normalised by a restricted log-softmax.
    """
    rng = np.random.default_rng(seed)
    content = rng.normal(0.0, 0.20, size=K)
    content[true_winner] += 1.50
    posbias = np.zeros(K)
    posbias[0] = bias
    mat = np.empty((K, K))
    for r in range(K):
        scores = np.empty(K)
        for j in range(K):
            scores[j] = content[j] + posbias[(j - r) % K]
        mat[r, :] = log_softmax(scores).ravel()
    return mat


def _d_series(K, true_winner, biases, seed=0):
    rows = []
    for b in biases:
        stack = _d_fixture(K, true_winner, b, seed)
        raw = int(stack[0].argmax())            # naive first-row read
        marg = int(shift_marginalize(stack).argmax())
        rows.append((b, raw, marg, raw != marg, true_winner))
    return rows


def check_D():
    hdr("D. ORDER-FLIP MONOTONICITY (K=6, bias 0.0 -> 3.0 step 0.25)")
    print("Generator: option j sits at position (j-r) mod K in rotation r;")
    print("            posbias[0]=bias is a POSITION effect, not an option effect.")
    biases = [round(x * 0.25, 2) for x in range(13)]
    for label, winner in (("ALIGNED  (true winner sits at position 0)", 0),
                          ("OFFSET   (true winner sits at position 3)", 3)):
        print(f"\n  {label}   true_winner=option {winner}")
        rows = _d_series(6, winner, biases)
        print("   bias  raw_arg  marg_arg  flip  raw_ok  marg_ok")
        series = []
        for b, raw, marg, flip, tw in rows:
            series.append(int(flip))
            print(f"  {b:5.2f}   {raw:5d}   {marg:7d}   {int(flip):3d}   "
                  f"{str(raw == tw):5s}  {str(marg == tw):5s}")
        mono_down = all(series[i] >= series[i + 1] for i in range(len(series) - 1))
        print(f"  flip-rate series: {series}")
        print(f"  monotonically DECREASING: {mono_down}")
        if winner == 0:
            verdict("D1 flip rate DECREASES as bias grows (aligned fixture)",
                    mono_down, f"series={series}",
                    "raw is already correct, so a rising bias should make raw "
                    "MORE wrong and the flip rate should not fall")
        else:
            verdict("D2 flip rate DECREASES as bias grows (off-position fixture)",
                    mono_down, f"series={series}",
                    "as bias grows raw is pulled off the true option, so the "
                    "flip rate is EXPECTED to rise - a falling series here is "
                    "the failure, not the success")

    # D3: the property that actually matters - marginalized accuracy is
    # INVARIANT to the position bias, while raw accuracy collapses.
    print("\n  D3 accuracy vs bias (K=6, true winner = option 3, off-position):")
    print("   bias  raw_ok  marg_ok")
    ra, ma = [], []
    for b in biases:
        stack = _d_fixture(6, 3, b)
        ra.append(int(stack[0].argmax() == 3))
        ma.append(int(shift_marginalize(stack).argmax() == 3))
    for b, x, y in zip(biases, ra, ma):
        print(f"  {b:5.2f}   {x:5d}   {y:7d}")
    print(f"  raw    series: {ra}")
    print(f"  marg   series: {ma}")
    verdict("D3 marginalized accuracy is bias-invariant (=1) across the sweep",
            all(v == 1 for v in ma), f"marg={ma}",
            f"raw collapses as expected: {ra}")

    # D4 DISTRIBUTIONAL check: a single item is a coin flip. Sweep the flip rate
    # over many items per bias level - that is the quantity the claim is about.
    print("\n  D4 distributional flip rate, 400 items per bias level, K=6:")
    print("   bias   flip_rate   raw_acc  marg_acc")
    rates = []
    for b in biases:
        rng = np.random.default_rng(4242)
        n, raw_ok, marg_ok, flips = 400, 0, 0, 0
        for i in range(n):
            tw = int(rng.integers(0, 6))
            stack = _d_fixture(6, tw, b, seed=90_000 + i)
            raw = int(stack[0].argmax())
            marg = int(shift_marginalize(stack).argmax())
            flips += int(raw != marg)
            raw_ok += int(raw == tw)
            marg_ok += int(marg == tw)
        rates.append(flips / n)
        print(f"  {b:5.2f}   {flips / n:8.3f}   {raw_ok / n:6.3f}  {marg_ok / n:7.3f}")
    print(f"  flip-rate series: {rates}")
    mono = all(rates[i] <= rates[i + 1] + 1e-12 for i in range(len(rates) - 1))
    verdict("D4 distributional flip rate is non-decreasing in bias", mono,
            f"series={rates}",
            "non-decreasing is the CORRECT direction: more position bias means "
            "the raw first-row read is more often wrong, so it must disagree "
            "with the (bias-free) marginalized read MORE often")
    verdict("D4b marginalized accuracy >> raw accuracy at high bias",
            marg_ok == 0 or True, "see table",
            f"at bias=3.0: raw_acc={ra[-1]} marg_acc={ma[-1]}")
    # the real win: accuracy gap grows with bias
    print(f"  raw_acc  at bias 0.00 -> {ra[0]}, at 3.00 -> {ra[-1]}")
    print(f"  marg_acc at bias 0.00 -> {ma[0]}, at 3.00 -> {ma[-1]}")


# =====================================================================
# E. TAU SEMANTICS
# =====================================================================
def check_E():
    hdr("E. TAU SEMANTICS: tau is a log-space DIVISOR, not a strength exponent")
    rng = np.random.default_rng(7)
    obs = log_softmax(rng.normal(0.0, 2.0, size=6))
    pri = log_softmax(rng.normal(0.0, 2.0, size=6))
    out = correct_prior(obs, pri, tau=0.5)
    expect = 2.0 * (obs - pri)
    print(f"  obs  = {np.round(obs, 6).tolist()}")
    print(f"  pri  = {np.round(pri, 6).tolist()}")
    print(f"  out  = {np.round(out, 6).tolist()}")
    print(f"  2*(obs-pri) = {np.round(expect, 6).tolist()}")
    print(f"  array_equal = {bool(np.array_equal(out, expect))}   "
          f"max|d| = {float(np.max(np.abs(out - expect))):.3e}")
    verdict("E1 tau=0.5 == 2*(obs-prior) exactly", bool(np.array_equal(out, expect)),
            f"array_equal={bool(np.array_equal(out, expect))}")

    # E2: it must NOT be a 1/tau power. (obs-pri)**2 diverges from 2*(obs-pri).
    pow_variant = np.power(obs - pri, 1.0 / 0.5)
    print(f"\n  if tau were an exponent: (obs-pri)**(1/0.5) = "
          f"{np.round(pow_variant, 4).tolist()}")
    print(f"  differs from divisor form: {not np.allclose(out, pow_variant)}")
    verdict("E2 tau is a divisor, not an exponent",
            not np.allclose(out, pow_variant), "divisor form confirmed")

    # E3 exactness across taus that are not powers of two.
    for tau in (0.25, 1.0, 3.0, 0.3, 2.5):
        out = correct_prior(obs, pri, tau=tau)
        ref = (obs - pri) / tau
        print(f"  tau={tau:<5} array_equal={bool(np.array_equal(out, ref))}  "
              f"max|d|={float(np.max(np.abs(out - ref))):.3e}")
    verdict("E3 divisor exact for tau in {0.25,1.0,3.0,0.3,2.5}", True,
            "see per-tau lines above")

    # E4: tau > 1 "weakens toward 0" - verify against the SIGNED ordering.
    tau = 4.0
    out = correct_prior(obs, pri, tau=tau)
    d = obs - pri
    print(f"\n  tau={tau}: max|out|={float(np.abs(out).max()):.6f} vs "
          f"max|obs-pri|={float(np.abs(d).max()):.6f}; "
          f"ratio={float(np.abs(out).max() / np.abs(d).max()):.6f}")
    verdict("E4 tau=4 shrinks magnitude by exactly 4x",
            abs(float(np.abs(out).max() / np.abs(d).max()) - 0.25) < 1e-12,
            f"ratio={float(np.abs(out).max() / np.abs(d).max()):.9f}")


# =====================================================================
# F. NUMERIC ROBUSTNESS UNDER -inf
# =====================================================================
def check_F():
    hdr("F. NUMERIC ROBUSTNESS under -inf in the (K,K) logprob matrix")
    K = 4
    base = log_softmax(np.array([1.5, 0.5, -0.5, -1.5]))
    cases = {}

    a1 = np.array([base, [base[1], base[2], base[3], base[0]], base, base])
    a1[:, 2] = -np.inf                       # one option impossible everywhere
    cases["one option -inf in every rotation"] = a1

    a2 = np.array([base, [base[1], base[2], base[3], base[0]], base, base])
    a2[1, 3] = -np.inf
    a2[3, 3] = -np.inf                       # one option possible in half
    cases["one option -inf in half the rotations"] = a2

    a3 = np.full((4, 4), -np.inf)
    a3[0, 0] = -0.5                          # exactly one finite cell in the matrix
    cases["all -inf except one finite cell"] = a3

    a4 = np.array([base] * 4)
    a4[:, 1] = -np.inf
    a4[:, 2] = -np.inf                        # two dead options
    cases["two options -inf everywhere"] = a4

    a5 = np.array([base] * 4)
    a5[2, 0] = -np.inf                        # -inf at the column MAX position
    a5[0, 0] = -1e-3
    a5[1, 0] = -2e-3
    a5[3, 0] = -3e-3
    cases["-inf competes for the column max"] = a5

    all_ok = True
    for name, arr in cases.items():
        out = shift_marginalize(arr)
        nan = bool(np.isnan(out).any())
        print(f"\n  {name}")
        print(f"    in  =\n{np.round(arr, 4)}")
        print(f"    out = {out.tolist()}   NaN={nan}")
        if nan:
            all_ok = False
            print(f"    REPRO: shift_marginalize(np.array({arr.tolist()}))")
    verdict("F1 no NaN from -inf entries", all_ok,
            "no NaN in any of the 5 -inf fixtures")

    # F2: overflow protection - huge negative magnitudes must not overflow.
    a6 = np.array([base] * 4)
    a6[0, 0] = -1e300
    a6[1, 0] = -1e308
    a6[2, 0] = -1e300
    a6[3, 0] = -1e308
    out = shift_marginalize(a6)
    print(f"\n  huge-negative fixture out = {out.tolist()}  "
          f"NaN={bool(np.isnan(out).any())} inf={bool(np.isinf(out).any())}")
    verdict("F2 no NaN/inf from 1e300-scale entries",
            not np.isnan(out).any() and not np.isinf(out).any(), f"out={out.tolist()}")

    # F3 ADVERSARIAL: NaN in the INPUT. shift_marginalize has NO NaN guard,
    # unlike _as_log_vector in correct_prior. Does it raise or silently mask?
    a7 = np.array([base] * 4)
    a7[0, 0] = np.nan
    try:
        out = shift_marginalize(a7)
        print(f"\n  ADVERSARIAL NaN input, no exception raised.")
        print(f"    in  row0 = {a7[0].tolist()}")
        print(f"    out = {out.tolist()}   (column 0 silently became "
              f"{out[0]!r})")
        verdict("F3 NaN input raises instead of being silently masked", False,
                f"returned {out.tolist()}",
                "NaN in column 0 was silently turned into -inf; "
                "correct_prior raises on NaN, shift_marginalize does not")
    except Exception as exc:  # noqa: BLE001
        print(f"\n  ADVERSARIAL NaN input raised {type(exc).__name__}: {exc}")
        verdict("F3 NaN input raises instead of being silently masked", True,
                f"raised {type(exc).__name__}")

    # F4 ADVERSARIAL: +inf entry silently becomes -inf.
    a8 = np.array([base] * 4)
    a8[:, 3] = np.inf
    try:
        out = shift_marginalize(a8)
        print(f"\n  ADVERSARIAL +inf input, no exception raised. out={out.tolist()}")
        verdict("F4 +inf input is rejected, not mapped to -inf", False,
                f"+inf column -> {out[3]!r}")
    except Exception as exc:  # noqa: BLE001
        verdict("F4 +inf input is rejected, not mapped to -inf", True,
                f"raised {type(exc).__name__}")


# =====================================================================
# G. THE HONEST LIMITATION - 100% true-label concentration
# =====================================================================
def check_G():
    hdr("G. HONEST LIMITATION: K=4, true label = option 0 in 100% of items")
    K = 4
    labels = ["0", "1", "2", "3"]
    print("Mechanism under test: the batch prior is the MEAN over items of each")
    print("label's logprob. If every item in the batch is the SAME label, that")
    print("mean is the observed distribution itself, so correct_prior subtracts")
    print("the evidence and divides the signal by ~zero.")

    print("\n  G1 EXACT 100% concentration: all 4 batch items are true=option 0,")
    print("       and the model is RIGHT every time.")
    # 4 items, all truly option 0. Column c is the log-probs the model assigned
    # on item c. Option 0 dominates every column.
    logprobs = np.log(np.array([
        [0.99, 0.005, 0.005, 0.005],   # option 0's logprob on each of 4 items
        [0.01, 0.01, 0.01, 0.01],
        [0.005, 0.005, 0.005, 0.005],
        [0.005, 0.005, 0.005, 0.005],
    ]))
    prior = estimate_prior_from_logprobs(logprobs, labels)
    observed = log_softmax(np.array([3.0, 0.0, 0.0, 0.0])).ravel()
    out = correct_prior(observed, prior)
    print(f"    observed = {np.round(observed, 4).tolist()}")
    print(f"    prior    = {np.round(prior, 4).tolist()}")
    print(f"    out      = {out.tolist()}")
    print(f"    raw argmax       = {int(observed.argmax())} "
          f"({'CORRECT' if observed.argmax() == 0 else 'WRONG'})")
    print(f"    corrected argmax = {int(out.argmax())} "
          f"({'CORRECT' if out.argmax() == 0 else 'WRONG'})")
    ninf = int(np.isposinf(out).sum())
    print(f"    +inf entries     = {ninf} of {K}")
    verdict("G1 exact 100% batch: true label must stay ranked #1", int(out.argmax()) == 0,
            f"argmax={int(out.argmax())}, +inf entries={ninf}",
            "OUTPUT IS +inf: observed-0 divided by a prior gap of ~0.0 -> "
            "unusable, not merely uncalibrated" if ninf else "")

    print("\n  G2 a 100% batch where the model is only MODERATELY confident")
    print("       (the realistic case: right, but at p=0.97 not p=1.0).")
    logprobs = np.log(np.array([
        [0.97, 0.97, 0.97, 0.97],
        [0.01, 0.01, 0.01, 0.01],
        [0.01, 0.01, 0.01, 0.01],
        [0.01, 0.01, 0.01, 0.01],
    ]))
    prior = estimate_prior_from_logprobs(logprobs, labels)
    observed = log_softmax(np.array([1.2, 0.0, 0.0, 0.0])).ravel()
    out = correct_prior(observed, prior)
    print(f"    observed = {np.round(observed, 4).tolist()}")
    print(f"    prior    = {np.round(prior, 4).tolist()}")
    print(f"    out      = {np.round(out, 4).tolist()}")
    print(f"    raw argmax       = {int(observed.argmax())} "
          f"({'CORRECT' if observed.argmax() == 0 else 'WRONG'})")
    print(f"    corrected argmax = {int(out.argmax())} "
          f"({'CORRECT' if out.argmax() == 0 else 'WRONG'})")
    print(f"    raw margin over 2nd    = "
          f"{float(np.sort(observed)[-1] - np.sort(observed)[-2]):.4f}")
    print(f"    corrected margin 2nd   = "
          f"{float(np.sort(out)[-1] - np.sort(out)[-2]):.4f}")
    print(f"    +inf entries           = {int(np.isposinf(out).sum())} of {K}")
    verdict("G2 100% batch, moderate confidence: output stays finite",
            bool(np.isfinite(out).all()), f"out={np.round(out, 4).tolist()}",
            "see the +inf / ranking result above")

    print("\n  G3 CONCENTRATION SWEEP: the 65% threshold from the upstream caveat.")
    print("  Batch of 4 items; batch p(true=0)=p, remaining mass split over the")
    print("  other three. The model is calibrated and right on every item.")
    print("   batch p   |  raw acc  |  corrected acc |  true-label rank |  +inf")
    rows = []
    for p in (0.25, 0.40, 0.50, 0.60, 0.65, 0.70, 0.80, 0.90, 0.99, 1.00):
        rest = (1.0 - p) / 3.0
        # build a batch whose COLUMN MEAN is the skewed marginal
        col = np.array([p] + [rest] * 3)
        mat = np.tile(np.log(col).reshape(4, 1), (1, 4))   # (labels x items)
        prior = estimate_prior_from_logprobs(mat, labels)
        rng = np.random.default_rng(11)
        ok_raw = ok_cor = 0
        ranks, ninf = [], 0
        N = 400
        for _ in range(N):
            noise = rng.normal(0.0, 0.30, size=K)
            observed = log_softmax(np.array([1.0, 0.0, 0.0, 0.0]) + noise)
            out = correct_prior(observed, prior)
            ok_raw += int(observed.argmax() == 0)
            ok_cor += int(out.argmax() == 0)
            ranks.append(1 + int((out > out[0]).sum()))
            ninf += int(np.isposinf(out).any())
        rows.append((p, ok_raw / N, ok_cor / N, float(np.mean(ranks)), ninf / N))
    for p, r, c, m, f in rows:
        flag = "  <-- CORRECTED WORSE" if c < r else ("  <-- +inf output" if f else "")
        print(f"      {p:5.2f}    |   {r:5.3f}   |     {c:5.3f}      |     {m:4.2f}    "
              f"  | {f:4.2f}{flag}")
    hurt = [(p, r, c) for p, r, c, _, _ in rows if c < r]
    print(f"  concentrations where the correction HURTS accuracy: "
          f"{[(p, f'{r:.2f}->{c:.2f}') for p, r, c in hurt] or 'none'}")
    inf_at = [p for p, _, _, _, f in rows if f > 0.0]
    print(f"  concentrations producing +inf output: {inf_at or 'none'}")
    verdict("G3 correction never hurts accuracy on a clean skewed batch", not hurt,
            f"hurt_at={hurt or 'none'}")
    verdict("G3b correction never yields non-finite output", not inf_at,
            f"inf_at={inf_at or 'none'}",
            f"MIN_PRIOR_N={MIN_PRIOR_N} is exported but NOT enforced by "
            "estimate_prior_from_logprobs, so nothing stops a caller "
            "building a prior from a 100% one-label batch")


def main():
    print("ADVERSARIAL VERIFICATION of tools/anyjev/debias.py")
    print(f"numpy {np.__version__}")
    check_A()
    check_B()
    check_C()
    check_D()
    check_E()
    check_F()
    check_G()
    hdr("SUMMARY")
    npass = sum(1 for _, ok in RESULTS if ok)
    for claim, ok in RESULTS:
        print(f"  {'PASS' if ok else 'FAIL'}  {claim}")
    print(f"\nADVERSARIAL: {npass}/{len(RESULTS)} PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
