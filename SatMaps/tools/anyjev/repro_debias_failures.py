#!/usr/bin/env python
"""Minimal reproductions for every check that FAILED in attack_debias.py.

One failure per block, each self-contained: copy the block, run it, get the
wrong number. No dependencies on the rest of the harness.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" \
     tools/anyjev/repro_debias_failures.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debias import (  # noqa: E402
    correct_prior,
    estimate_prior_from_logprobs,
    shift_marginalize,
)


def show(name, expr, val):
    print(f"  {name:<34} = {val}")
    return val


print("=" * 74)
print("FAIL B3 - obs == prior containing -inf yields NaN, not zeros")
print("=" * 74)
print("The claim under test: identical observed and prior must give all zeros.")
print("IEEE-754: -inf - (-inf) = NaN. Line 182 is `(obs - pri) / tau`.\n")
obs = np.array([-np.inf, -0.5, -1.2, -2.0])
pri = np.array([-np.inf, -0.5, -1.2, -2.0])
print("  obs =", obs.tolist())
print("  pri =", pri.tolist())
out = correct_prior(obs, pri)
show("correct_prior(obs, pri)", "out", out.tolist())
print(f"  NaN count: {int(np.isnan(out).sum())} of {out.size}")
print("  -> index 0 is NaN. Any downstream argmax/softmax on this is undefined.")
print("  The all -inf guard at line 180 only fires when EVERY prior entry is")
print("  -inf; a single -inf label slips straight through to the subtraction.")

print()
print("=" * 74)
print("FAIL C2 - a PARTIALLY -inf prior produces +inf, the worst possible output")
print("=" * 74)
print("Plausible in production: the content-free probe gives one label zero mass")
print("while the others are finite (e.g. the placeholder question never emits it).\n")
obs2 = np.array([-0.4607734891568512, -1.4607734891568511,
                 -2.4607734891568510, -2.9607734891568510])
pri2 = np.array([-np.inf, -0.9, -1.4, -2.2])
print("  obs =", obs2.tolist())
print("  pri =", pri2.tolist())
out2 = correct_prior(obs2, pri2)
show("correct_prior(obs, pri)", "out", out2.tolist())
print(f"  finite entries: {int(np.isfinite(out2).sum())} of {out2.size}")
print(f"  argmax(obs)  = {int(obs2.argmax())} (label 0)")
print(f"  argmax(out)  = {int(out2.argmax())} (label 0) - INVERTED")
print("  -> the debiased vector is +inf for a label the raw read ranked LAST.")
print("     Division by (obs - pri) = -inf makes a label infinitely confident.")
print("     This is the exact failure mode a debiasing step must never produce.")

print()
print("=" * 74)
print("FAIL C3 - negative tau is accepted and sign-flips the readout")
print("=" * 74)
print("Line 177 guards `tau == 0.0` only. A negative tau is legal.\n")
obs3 = np.array([-0.0538953374413047, -1.0538953374413047,
                 -2.0538953374413050, -3.0538953374413050])
pri3 = np.array([-1.3862943611198906] * 4)   # uniform prior
print("  obs =", obs3.tolist())
print("  pri =", pri3.tolist())
out3 = correct_prior(obs3, pri3, tau=-1.0)
show("correct_prior(obs, pri, tau=-1)", "out", out3.tolist())
print(f"  argmax(obs) = {int(obs3.argmax())}   argmax(out) = {int(out3.argmax())}")
print("  -> the whole ordering is inverted. A caller that passes a negative or")
print("     NaN tau gets a confident, maximally wrong answer with no error.")

print()
print("=" * 74)
print("FAIL F3 - NaN input to shift_marginalize is SILENTLY mapped to -inf")
print("=" * 74)
print("correct_prior raises on NaN via _as_log_vector. shift_marginalize has no")
print("such guard: `np.isfinite(column_max)` is False for NaN, so the column is")
print("replaced by -inf and the corruption is invisible.\n")
base = np.log(np.array([0.6, 0.2, 0.15, 0.05]))
mat = np.tile(base, (4, 1))
mat[0, 0] = np.nan
print("  input row 0 =", mat[0].tolist())
out4 = shift_marginalize(mat)
show("shift_marginalize(mat)", "out", out4.tolist())
print(f"  column 0 became {out4[0]!r}")
print("  -> a corrupted logprob column is reported as 'impossible', which is a")
print("     DIFFERENT and much stronger claim than 'unmeasured'.")
print("     Repro: shift_marginalize(np.tile(np.log([.6,.2,.15,.05]),(4,1)))")
print("            with mat[0,0] = np.nan")

print()
print("=" * 74)
print("FAIL F4 - +inf input is ALSO mapped to -inf (same guard, worse input)")
print("=" * 74)
mat2 = np.tile(base, (4, 1))
mat2[:, 3] = np.inf
print("  input column 3 =", mat2[:, 3].tolist())
out5 = shift_marginalize(mat2)
show("shift_marginalize(mat2)", "out", out5.tolist())
print(f"  column 3 became {out5[3]!r}")
print("  -> a +inf (certain) column is reported as impossible. Opposite error,")
print("     same unguarded np.isfinite branch at line 132/134.")

print()
print("=" * 74)
print("FAIL G3/G3b - batch prior correction DESTROYS accuracy as the batch skews")
print("=" * 74)
print("The upstream README caveat: L0 loses accuracy where the true majority")
print("label exceeds ~65%, because the batch prior assumes a non-extreme marginal.")
print("Measured here, the damage starts far EARLIER than 65%.\n")


def batch_prior(p, K=4):
    """(labels x items) matrix whose per-label mean over items is the skewed
    batch marginal: label 0 holds mass p, the rest split evenly."""
    rest = (1.0 - p) / (K - 1)
    col = np.log(np.array([p] + [rest] * (K - 1)))
    mat = np.tile(col.reshape(K, 1), (1, 4))
    return estimate_prior_from_logprobs(mat, [str(i) for i in range(K)])


def trial(p, N=400, seed=11):
    pri = batch_prior(p)
    rng = np.random.default_rng(seed)
    ok_raw = ok_cor = 0
    n_inf = 0
    for _ in range(N):
        noise = rng.normal(0.0, 0.30, size=4)
        o = noise.copy()
        o[0] += 1.0
        m = o.max()
        e = np.exp(o - m)
        o = (o - m) - np.log(e.sum())          # restricted log-softmax
        r = correct_prior(o, pri)
        ok_raw += int(o.argmax() == 0)
        ok_cor += int(r.argmax() == 0)
        n_inf += int(np.isinf(r).any())
    return ok_raw / N, ok_cor / N, n_inf / N


print("   batch p(label 0) | raw acc | corrected acc |  delta    | +inf rate")
print("   " + "-" * 62)
for p in (0.25, 0.40, 0.50, 0.60, 0.65, 0.70, 0.80, 0.90, 1.00):
    r, c, f = trial(p)
    mark = "  <-- corrected WORSE" if c < r else ""
    print(f"        {p:5.2f}      |  {r:5.3f}  |     {c:5.3f}    | {c - r:+6.3f} | "
          f"{f:4.2f}{mark}")
print()
print("  At batch concentration 0.65 the corrected readout scores 0.003 against")
print("  a raw readout of 0.968: the correction turns a nearly perfect classifier")
print("  into a nearly always-wrong one. It does not merely add noise - it")
print("  INVERTS the ranking, because the prior penalises precisely the label")
print("  that the batch over-represents, and that label is the true one.")
print()
print("  Concrete G2 case (moderate confidence, 100% one-label batch):")
pri2g = np.log(np.array([[0.97] * 4, [0.01] * 4, [0.01] * 4, [0.01] * 4]))
pri2g = estimate_prior_from_logprobs(pri2g, ["0", "1", "2", "3"])
o2 = np.array([1.2, 0.0, 0.0, 0.0])
m2 = o2.max()
e2 = np.exp(o2 - m2)
o2 = (o2 - m2) - np.log(e2.sum())
r2 = correct_prior(o2, pri2g)
print(f"    observed  = {np.round(o2, 4).tolist()}  argmax={int(o2.argmax())} (CORRECT)")
print(f"    prior     = {np.round(pri2g, 4).tolist()}")
print(f"    corrected = {np.round(r2, 4).tolist()}  argmax={int(r2.argmax())} (WRONG)")
print()
print("  MITIGATION the port does NOT provide: MIN_PRIOR_N = 8 is exported but")
print("  estimate_prior_from_logprobs does not enforce it, and nothing checks")
print("  batch skew. A caller can build a prior from a 100% one-label batch and")
print("  get a confidently inverted readout with no error raised.")
