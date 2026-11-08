#!/usr/bin/env python
"""RED-first fixtures for the Stock DNA maths (Gate G5b).

Two properties matter and neither is visible from a number:

1. POINT-IN-TIME. An episode must see only that symbol's trades that closed BEFORE its
   own signal date. A per-symbol mean over all rows is the obvious implementation and it
   leaks the future, inflating every DNA value. These fixtures build a symbol whose
   history changes after a given date and assert the DNA at that date is unaffected.

2. SHRINKAGE. (n*child + k*parent)/(n + k) must reduce to the parent when n = 0, to the
   child when n is large, and must never leave [min(child,parent), max(child,parent)].
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from tools.stock_dna import median_heap_add, median_heap_value

CHECKS = []


def check(name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(cond), detail))


def approx(a, b, tol=1e-12) -> bool:
    return abs(float(a) - float(b)) <= tol


# ── the shrinkage formula, exactly as §4.2 writes it ────────────────────────
def shrink(child, parent, n, k=20):
    return (n * child + k * parent) / (n + k)


check("shrinkage with n=0 returns the parent exactly",
      approx(shrink(0.9, 0.3, 0, 20), 0.3), f"got {shrink(0.9, 0.3, 0, 20)}")
check("shrinkage with a large n approaches the child",
      approx(shrink(0.9, 0.3, 100000, 20), 0.9, 1e-3),
      f"got {shrink(0.9, 0.3, 100000, 20)} - with k=20 the weight on the parent is "
      "20/100020, so the result is 0.9 minus 0.00012 by construction, not a defect")
check("shrinkage with n=k is the midpoint",
      approx(shrink(1.0, 0.0, 20, 20), 0.5), f"got {shrink(1.0, 0.0, 20, 20)}")
check("shrinkage stays between the child and the parent",
      all(min(0.1, 0.8) <= shrink(0.1, 0.8, n, 20) <= max(0.1, 0.8)
          for n in (0, 1, 5, 20, 100, 1000)),
      "an estimate outside the two inputs means the weights are wrong")
check("a bigger k pulls harder toward the parent",
      abs(shrink(1.0, 0.0, 10, 100) - 0.0) < abs(shrink(1.0, 0.0, 10, 10) - 0.0))


# ── the point-in-time cumulative build, the same shape the study uses ───────
def prior_counts(sym, session, tested, clean):
    """For each row, the number of that symbol's EARLIER tested trades and how many
    were clean. Mirrors the study's forward pass.

    THE SORT MUST BE (symbol, date) - PRIMARY symbol, SECONDARY date. The first
    version sorted by date ALONE, and that silently destroyed the whole computation:
    with two symbols interleaved by date, the boundaries landed between consecutive
    rows of DIFFERENT symbols, every group held exactly one row, and every prior count
    came out 0. The study would then have reported the parent rate for every episode -
    a plausible, quiet, completely wrong answer (caught 2026-09-26 by the fixture that
    checks two symbols do not contaminate each other; the single-symbol fixtures all
    passed, because with one symbol the two sorts coincide).

    That is the same class of bug as the character's np.lexsort: a sort that does not
    group by its intended key, producing empty output rather than an error.
    """
    n = len(sym)
    sym_a = np.asarray(sym)
    sess_a = np.asarray(session, dtype=str)
    # primary key = symbol, secondary = date
    order = np.lexsort((sess_a, sym_a.astype(str)))
    sym_o = sym_a[order]
    tested_o = np.asarray(tested)[order]
    clean_o = np.asarray(clean)[order]
    prior_n = np.zeros(n, dtype=np.int64)
    prior_hit = np.zeros(n, dtype=np.int64)
    bounds = np.flatnonzero(np.r_[True, sym_o[1:] != sym_o[:-1], True])
    sess_o = sess_a[order]
    for gi in range(len(bounds) - 1):
        a, b = bounds[gi], bounds[gi + 1]
        tn = hn = 0
        j = a
        while j < b:
            end = j + 1
            while end < b and sess_o[end] == sess_o[j]:
                end += 1
            for q in range(j, end):
                prior_n[order[q]] = tn
                prior_hit[order[q]] = hn
            for q in range(j, end):
                if tested_o[q]:
                    tn += 1
                    if clean_o[q]:
                        hn += 1
            j = end
    return prior_n, prior_hit


# A symbol whose first 10 trades are all misses, then 10 clean wins, then more.
syms = ["AAA"] * 22
sess = [f"2021-01-{i:02d}" for i in range(1, 23)]
tested = [True] * 22
# trades 0..9 miss, 10..19 clean
clean = [False] * 10 + [True] * 10 + [False] * 2
pn, ph = prior_counts(syms, sess, tested, clean)
check("a symbol's first row sees no prior trades", int(pn[0]) == 0 and int(ph[0]) == 0,
      f"n={pn[0]} hits={ph[0]}")
check("row 10 (the first clean trade) sees 10 prior, 0 hits",
      int(pn[10]) == 10 and int(ph[10]) == 0, f"n={pn[10]} hits={ph[10]}")
check("row 11 (the second clean trade) sees 11 prior, 1 hit",
      int(pn[11]) == 11 and int(ph[11]) == 1, f"n={pn[11]} hits={ph[11]}")
check("row 20 sees 20 prior, 10 hits", int(pn[20]) == 20 and int(ph[20]) == 10,
      f"n={pn[20]} hits={ph[20]}")

# THE LEAK TEST. Evaluate the DNA at row 5, then add 1000 perfect future wins, then
# evaluate again. Row 5's prior counts must be identical - a per-symbol mean over ALL
# rows would have moved.
future_syms = syms + ["AAA"] * 1000
future_sess = sess + [f"2099-{i:06d}" for i in range(1000)]
future_tested = tested + [True] * 1000
future_clean = clean + [True] * 1000
pn2, ph2 = prior_counts(future_syms, future_sess, future_tested, future_clean)
check("FUTURE ROWS DO NOT CHANGE AN EARLIER ROW'S PRIOR COUNTS",
      int(pn2[5]) == int(pn[5]) and int(ph2[5]) == int(ph[5]),
      f"before n={pn[5]}/{ph[5]}, after n={pn2[5]}/{ph2[5]} - a leak if these differ")
check("the future rows are themselves counted (the pass is not simply broken)",
      int(ph2[1005]) > int(ph[5]), f"{ph2[1005]} vs {ph[5]}")

# and two symbols must not contaminate each other. The dates must be DISTINCT: the
# first version of this fixture gave all six trades the same date, so the stable sort
# tied and the within-symbol order became arbitrary - which is a property of the
# fixture, not of the code under test.
pn3, ph3 = prior_counts(["AAA", "AAA", "AAA", "BBB", "BBB", "BBB"],
                        ["2021-01-01", "2021-01-02", "2021-01-03",
                         "2021-01-01", "2021-01-02", "2021-01-03"],
                        [True] * 6, [True, False, True, True, False, True])
check("a second symbol's trades do not enter the first's counts",
      int(ph3[0]) == 0 and int(ph3[1]) == 1 and int(ph3[2]) == 1,
      f"AAA row0/1/2 hits = {ph3[0]}/{ph3[1]}/{ph3[2]}")

pn4, ph4 = prior_counts(["AAA", "AAA", "AAA"],
                        ["2021-01-01", "2021-01-01", "2021-01-02"],
                        [True, True, True], [True, False, True])
check("same-session policy outcomes do not enter each other's prior history",
      list(pn4) == [0, 0, 2] and list(ph4) == [0, 0, 1],
      f"n={list(pn4)} hits={list(ph4)}")


# ── exact running median used by point-in-time dnaMaeAdr ────────────────────
lo, hi = [], []
seen = []
for x in (4.0, 1.0, 7.0, 2.0, 9.0, 3.0):
    median_heap_add(lo, hi, x)
    seen.append(x)
    check(f"running MAE median is exact after {len(seen)} values",
          approx(median_heap_value(lo, hi), np.median(seen)),
          f"heap={median_heap_value(lo, hi)} numpy={np.median(seen)}")


# ── the +1R-before-stop definition, and its stated bias ─────────────────────
def r_geo(fill, stop, exit_):
    d = fill - stop
    return (exit_ - fill) / d if d > 0 else np.nan


check("a trade reaching exactly +1R counts as clean", r_geo(100, 90, 110) >= 1.0)
check("a trade stopping out at -1R does not", not (r_geo(100, 90, 80) >= 1.0))
check("a stop above the fill has no long geometry (NaN, not a number)",
      not np.isfinite(r_geo(100, 110, 120)))
check("a breakeven exit is not clean", not (r_geo(100, 90, 100) >= 1.0))

fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:170]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_stock_dna: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
