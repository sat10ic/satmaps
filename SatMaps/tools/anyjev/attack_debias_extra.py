#!/usr/bin/env python
"""Extra adversarial probes beyond the A-G checklist.

1. Is shift_marginalize's output even a normalisable distribution?
2. Does the -inf guard mask a genuine "all rows impossible" column?
3. Object-identity / aliasing: does the -inf prior branch return a copy?
4. Does flip_rate do the right thing on ties and non-int inputs?
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debias import correct_prior, flip_rate, shift_marginalize  # noqa: E402


def ls(scores):
    s = np.atleast_2d(np.asarray(scores, dtype=float))
    m = s.max(axis=-1, keepdims=True)
    return (s - m) - np.log(np.exp(s - m).sum(axis=-1, keepdims=True))


print("=" * 74)
print("X1. Is the marginalized output a valid probability vector?")
print("=" * 74)
print("A caller who softmaxes shift_marginalize()'s output gets a distribution.")
print("Check sum(exp(out)) <= 1, i.e. logsumexp(out) <= 0.\n")
for K, spread in ((4, 0.2), (4, 1.0), (6, 2.0), (20, 1.0)):
    rng = np.random.default_rng(K + int(spread * 10))
    mat = np.empty((K, K))
    content = rng.normal(0, spread, K)
    posbias = np.zeros(K)
    posbias[0] = 1.5
    for r in range(K):
        sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
        mat[r] = ls(sc).ravel()
    out = shift_marginalize(mat)
    tot = float(np.exp(out).sum())
    lse = float(np.log(np.exp(out - out.max()).sum()) + out.max())
    tag = f"UNDER-normalised (mass {1 - tot:.2%} lost)" if tot < 1.0 else "normalised"
    print(f"  K={K:2d} posbias_spread={spread}: sum(exp(out))={tot:.6f}  "
          f"logsumexp(out)={lse:+.6f}  max(out)={float(out.max()):+.4f}")
    print(f"       -> {tag}")
print()
print("  Reading: the marginalized output is the GEOMETRIC MEAN of K")
print("  normalised rows, so by Hoelder sum(exp(out)) <= 1 with equality only")
print("  when every row is identical. If the rows genuinely differ - i.e. there")
print("  IS real position bias to remove - the output UNDER-normalises, and the")
print("  mass lost grows with the bias. It is then a SCORE vector, not a")
print("  log-probability vector, despite the module docstring claiming")
print("  'Every array in and out of this module is in LOG space:")
print("  log-probabilities'. A caller who softmax()s it gets a distribution")
print("  whose calibration error GROWS with exactly the bias L0 removes.")
print()
print("  Direct test of that claim - a fixture with LARGE genuine row spread:")
rng = np.random.default_rng(5)
worst = 0.0
for trial_i in range(200):
    K = 6
    content = rng.normal(0.0, 0.5, K)
    posbias = np.zeros(K)
    posbias[0] = 4.0                       # heavy first-position preference
    mat = np.empty((K, K))
    for r in range(K):
        sc = np.array([content[j] + posbias[(j - r) % K] for j in range(K)])
        mat[r] = ls(sc).ravel()
    out = shift_marginalize(mat)
    tot = float(np.exp(out).sum())
    worst = min(worst, tot)
    if trial_i == 0:
        print(f"    example: posbias[0]=4.0, sum(exp(out)) = {tot:.6f}, "
              f"mass lost = {1 - tot:.2%}")
        print(f"    row spread (row0 - row3) = "
              f"{float(mat[0].argmax())} vs {float(mat[3].argmax())} argmax")
final = ("    -> under-normalised: the output loses probability mass"
         if worst < 0.999999 else "    -> normalised in every fixture")
print(f"    over 200 heavy-bias fixtures: min sum(exp(out)) = {worst:.6f}")
print(final)

print()
print("=" * 74)
print("X2. Does the -inf guard hide a column that is impossible in ALL rows?")
print("=" * 74)
mat = np.tile(ls([1.0, 0.0, -1.0, -2.0]).ravel(), (4, 1))
mat[:, 2] = -np.inf
out = shift_marginalize(mat)
print("  column 2 is -inf in all 4 rotations -> out[2] =", out[2])
print("  that is CORRECT behaviour (a genuinely impossible option).")
print("  The gap is F3/F4: a NaN or +inf column takes the same branch.")

print()
print("=" * 74)
print("X3. Aliasing: does the -inf prior branch return a copy or a view?")
print("=" * 74)
obs = ls([1.4, 0.2, -0.3, -1.1]).ravel()
pri = np.full(4, -np.inf)
out = correct_prior(obs, pri)
print(f"  out is obs: {out is obs}")
print(f"  shares memory: {np.shares_memory(out, obs)}")
print(f"  array_equal:   {np.array_equal(out, obs)}")
out[0] = -999.0
print(f"  after mutating out[0]: obs = {obs.tolist()}")
print("  -> obs unchanged, so it IS a copy. The no-harm guarantee is real.")

print()
print("=" * 74)
print("X4. flip_rate edge cases")
print("=" * 74)
print("  identical lists        :", float(flip_rate([0, 1, 2], [0, 1, 2])))
print("  all flipped            :", float(flip_rate([0, 1, 2], [1, 0, 2])))
print("  float inputs 0.0/1.0  :", float(flip_rate([0.0, 1.0], [1.0, 0.0])))
print("  numpy int inputs      :", float(flip_rate(np.array([0, 1]),
                                                   np.array([0, 0]))))
print("  tie-blind (0.4 vs 0.5 argmax differs but prob is a tie): "
      "flip_rate has no notion of a tie margin")
try:
    flip_rate([], [])
except ValueError as exc:
    print("  empty lists           : ValueError -", str(exc)[:60])
try:
    flip_rate([0], [0, 1])
except ValueError as exc:
    print("  length mismatch       : ValueError -", str(exc)[:60])
print()
print("  Note: flip_rate counts DISAGREEMENT between two reads, so a")
print("  well-behaved correction that makes the model RIGHT more often will")
print("  still show a nonzero rate against an already-correct raw read, and a")
print("  broken correction that agrees with a broken raw read shows 0.0.")
print("  The upstream 'flip rate 0.230 -> 0.073' number is an order-sensitivity")
print("  metric measured by REVERSING the options, not raw-vs-marginalized.")
