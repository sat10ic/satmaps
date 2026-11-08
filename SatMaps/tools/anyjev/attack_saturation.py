#!/usr/bin/env python
"""Resolve a contradiction in attack_saturation.py.

That file reported, at posbias=15: spread(out) = 0.0000 AND 94.8% of fixtures
"tied" AND marg_acc = 0.938. Those cannot all be true: if the output were an
exact uniform tie, np.argmax would return index 0 and accuracy would be 1/6.

Resolution being tested: the pool is EXACTLY uniform in exact arithmetic, but
the surviving content signal lives at the 1e-16 level. The ranking still holds
(argmax correct) while every magnitude is destroyed. So the output is
indistinguishable from uniform to any caller that looks at probabilities, yet
the argmax is still right - the two facts are compatible.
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


K = 6
MARGIN = 1.5
print("A. Exact spread(out) at rising bias, single fixture per level")
print("   posbias   spread=out.max()-out.min()      max(out)      distinct values")
for bias in (0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0):
    rng = np.random.default_rng(4242)
    content = rng.normal(0.0, 0.5, K)
    content[3] += MARGIN
    posbias = np.zeros(K)
    posbias[0] = bias
    mat = np.empty((K, K))
    for r in range(K):
        sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
        mat[r] = ls(sc).ravel()
    out = shift_marginalize(mat)
    spread = float(out.max() - out.min())
    ndist = int(np.unique(out).size)
    print(f"   {bias:6.1f}    {spread:.3e}                   "
          f"{float(out.max()):.10f}   {ndist}")
print(f"   log(1/{K}) = {np.log(1.0 / K):.10f}  <- the uniform saturation point")

print()
print("B. So is the ranking still right while the magnitude is gone?")
print("   measuring argmax accuracy and the implied PROBABILITY of the winner")
N = 1000
print("   posbias   marg_acc   P(winner) from out   implied confidence gap")
for bias in (0.0, 4.0, 8.0, 10.0, 12.0, 15.0, 20.0):
    rng = np.random.default_rng(31337)
    ok = 0
    probs, gaps = [], []
    for _ in range(N):
        content = rng.normal(0.0, 0.5, K)
        tw = int(rng.integers(0, K))
        content[tw] += MARGIN
        posbias = np.zeros(K)
        posbias[0] = bias
        mat = np.empty((K, K))
        for r in range(K):
            sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
            mat[r] = ls(sc).ravel()
        out = shift_marginalize(mat)
        ok += int(int(out.argmax()) == tw)
        p = np.exp(out)
        probs.append(float(p[int(out.argmax())]))
        gaps.append(float(p.max() - np.sort(p)[-2]))
    print(f"   {bias:6.1f}     {ok / N:6.3f}     {float(np.mean(probs)):.6f}"
          f"                {float(np.mean(gaps)):.3e}")

print()
print("C. What a downstream consumer actually sees")
print("   At posbias>=12 the returned vector is, to 12 decimal places, uniform:")
bias = 15.0
rng = np.random.default_rng(1)
content = rng.normal(0.0, 0.5, K)
content[2] += MARGIN
posbias = np.zeros(K)
posbias[0] = bias
mat = np.empty((K, K))
for r in range(K):
    sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
    mat[r] = ls(sc).ravel()
out = shift_marginalize(mat)
print(f"   out               = {out.tolist()}")
print(f"   np.round(out, 12) = {np.round(out, 12).tolist()}")
print(f"   all equal to 12dp : {len(set(np.round(out, 12).tolist())) == 1}")
print(f"   softmax(out)      = {np.round(np.exp(out) / np.exp(out).sum(), 12).tolist()}")
print(f"   true winner index = 2, argmax = {int(out.argmax())} (still correct)")
print()
print("   CONSEQUENCE: the correction returns a vector that is numerically")
print("   indistinguishable from a flat 1/K prior, so EVERY probability read")
print("   off it - ECE, confidence thresholds, the 'auto-decidable at <=5%")
print("   error' gate the whole L0 pitch rests on - collapses to chance.")
print("   The argmax happens to survive because the residual ordering lives in")
print("   the last 2-3 ulp. No guard fires, no NaN, no warning.")
print()
print("   This is a property of geometric-mean pooling in float64, not a")
print("   transcription error in the port: out_j = log((1/K) sum_r p_rj) is the")
print("   textbook debiasing estimator, and its saturation at large bias is a")
print("   known property of that estimator. It is NOT listed in the upstream")
print("   README's Limitations section, and the port does not document it.")
