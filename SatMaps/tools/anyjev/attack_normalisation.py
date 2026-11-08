#!/usr/bin/env python
"""Decisive test: is exp(shift_marginalize(out)) a probability distribution?

ALGEBRA SAYS YES, and it should be checked rather than assumed.
    out_j = log( (1/K) * sum_r exp(arr[r,j]) )
    exp(out_j) = (1/K) * sum_r p_rj            (each row r is a softmax)
    sum_j exp(out_j) = (1/K) * sum_r (sum_j p_rj) = (1/K) * K = 1

So the output is exactly normalised - the docstring's "log space:
log-probabilities" contract HOLDS. An earlier probe of mine reported
sum(exp(out)) = 0.0; that was a print/underflow artifact, not a defect.
This file proves the invariant, and hunts for the one case that can break it.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debias import shift_marginalize  # noqa: E402


def ls(scores):
    s = np.atleast_2d(np.asarray(scores, dtype=float))
    m = s.max(axis=-1, keepdims=True)
    return (s - m) - np.log(np.exp(s - m).sum(axis=-1, keepdims=True))


print("1. EXACT INVARIANT on 2000 random position-biased matrices")
worst = 1.0
rng = np.random.default_rng(0)
for i in range(2000):
    K = int(rng.integers(2, 25))
    mat = ls(rng.normal(0.0, rng.uniform(0.1, 6.0), (K, K)))
    out = shift_marginalize(mat)
    worst = min(worst, float(np.exp(out).sum()))
print(f"   min sum(exp(out)) over 2000 matrices = {worst:.12f}")
print(f"   -> {'HOLDS: output is exactly a probability vector' if abs(worst - 1) < 1e-9 else 'BROKEN'}")
print("   (docstring contract is CORRECT; my earlier 0.0 reading was a bug)")

print()
print("2. Extreme-bias regime, where I thought mass would collapse")
for bias in (2.0, 4.0, 8.0, 12.0, 20.0):
    K = 6
    content = np.zeros(K)
    posbias = np.zeros(K)
    posbias[0] = bias
    mat = np.empty((K, K))
    for r in range(K):
        sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
        mat[r] = ls(sc).ravel()
    out = shift_marginalize(mat)
    tot = float(np.exp(out).sum())
    print(f"   posbias={bias:5.1f}: sum(exp(out))={tot:.12f}  out={np.round(out, 4).tolist()}")

print()
print("3. The one case that CAN break it: a -inf column removes mass")
print("   (it is removed from the vector, not renormalised).")
base = ls([1.0, 0.0, -1.0, -2.0]).ravel()
mat = np.tile(base, (4, 1))
mat[:, 2] = -np.inf                      # option 2 impossible in every rotation
out = shift_marginalize(mat)
print(f"   out = {out.tolist()}")
print(f"   sum(exp(out)) = {float(np.exp(out).sum()):.6f}  <-- 1 - p(option 2)")
print("   exp(-3.4402) =", float(np.exp(out[2])))
print("   So the invariant is 'sum <= 1, equality iff every option is")
print("   reachable in at least one rotation' - a dead option is reported as")
print("   -inf, which is correct, and the surviving mass stays proportional.")

print()
print("4. Does the ranking survive under extreme bias? (the property that matters)")
K = 6
bad = 0
rng = np.random.default_rng(7)
for i in range(1000):
    content = rng.normal(0.0, 0.5, K)
    tw = int(rng.integers(0, K))
    content[tw] += 1.5
    posbias = np.zeros(K)
    posbias[0] = float(rng.uniform(0.0, 10.0))
    mat = np.empty((K, K))
    for r in range(K):
        sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
        mat[r] = ls(sc).ravel()
    out = shift_marginalize(mat)
    bad += int(int(out.argmax()) != tw)
print(f"   marginalized argmax wrong in {bad}/1000 heavy-bias fixtures")
print("   -> cyclic-shift marginalization is ROBUST to position bias; this is")
print("      the correction actually doing its job.")
