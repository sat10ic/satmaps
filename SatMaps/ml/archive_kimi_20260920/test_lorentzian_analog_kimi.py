"""Tests for Part 1 — the pure Lorentzian ANN engine (no I/O).

Attribution-ID: attr-satmaps-lorentzian-part1-20260920-049
Run: python -m pytest SatMaps/ml/test_lorentzian_analog_kimi.py -v
   or: python SatMaps/ml/test_lorentzian_analog_kimi.py   (plain asserts)
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lorentzian_analog_kimi import (
    AnalogResult,
    LabeledExample,
    classify,
    find_analogs,
    lorentzian_distance,
)


def _ex(sym, sess, vec, fwd):
    return LabeledExample(symbol=sym, session=sess, feature_vector=tuple(vec),
                          forward_return=fwd)


# --- distance -----------------------------------------------------------------

def test_distance_zero_for_identical():
    assert lorentzian_distance([1, 2, 3], [1, 2, 3]) == 0.0


def test_distance_formula_single_feature():
    # d = log(1 + |5 - 2|) = log(4)
    assert math.isclose(lorentzian_distance([5.0], [2.0]), math.log(4.0))


def test_distance_sums_across_features():
    # two features each differing by 1 -> 2 * log(2)
    d = lorentzian_distance([1.0, 3.0], [2.0, 4.0])
    assert math.isclose(d, 2.0 * math.log(2.0))


def test_distance_outlier_compression():
    # Lorentzian should compress a large single-feature gap vs linear.
    # |Δ|=100 on one feature -> log(101) ~ 4.6, NOT 100. Euclidean would be 100.
    d = lorentzian_distance([100.0, 0.0], [0.0, 0.0])
    assert math.isclose(d, math.log(101.0))
    assert d < 10.0  # heavily compressed vs euclidean 100


def test_distance_rejects_length_mismatch():
    try:
        lorentzian_distance([1.0], [1.0, 2.0])
        assert False, "should have raised"
    except ValueError:
        pass


def test_distance_rejects_empty():
    try:
        lorentzian_distance([], [])
        assert False, "should have raised"
    except ValueError:
        pass


# --- find_analogs ---------------------------------------------------------------

def _corpus():
    # 20 examples; query target is [0,0]. Example i sits at distance ~i away.
    return [
        _ex(f"S{i:02d}", f"2024-01-{i+1:02d}", [float(i), 0.0], 0.01 * (i % 3 - 1))
        for i in range(20)
    ]


def test_find_analogs_returns_k_nearest_sorted():
    corpus = _corpus()
    hits = find_analogs([0.0, 0.0], corpus, k=5, chrono_step=1)
    assert len(hits) == 5
    dists = [h.distance for h in hits]
    assert dists == sorted(dists)
    # nearest to [0,0] is S00 (vec [0,0]) -> distance 0
    assert hits[0].symbol == "S00"
    assert hits[0].distance == 0.0


def test_find_analogs_chrono_step_skips():
    corpus = _corpus()
    # with chrono_step=4 we only scan indices 0,4,8,12,16 -> nearest is still S00
    hits = find_analogs([0.0, 0.0], corpus, k=3, chrono_step=4)
    assert all(int(h.symbol[1:]) % 4 == 0 for h in hits)


def test_find_analogs_max_bars_back_limits_window():
    corpus = _corpus()
    # last 4 examples are indices 16..19; nearest of those to [0,0] is S16
    hits = find_analogs([0.0, 0.0], corpus, k=2, chrono_step=1, max_bars_back=4)
    assert hits[0].symbol == "S16"


def test_find_analogs_k_larger_than_pool():
    corpus = _corpus()[:3]
    hits = find_analogs([0.0, 0.0], corpus, k=10, chrono_step=1)
    assert len(hits) == 3  # honestly returns fewer than k


# --- classify -------------------------------------------------------------------

def test_classify_majority_long():
    corpus = [
        _ex("A", "2024-01-01", [0.0, 0.0], 0.05),
        _ex("B", "2024-01-02", [0.1, 0.0], 0.03),
        _ex("C", "2024-01-03", [0.2, 0.0], 0.04),
        _ex("D", "2024-01-04", [0.3, 0.0], -0.02),
    ]
    res = classify([0.0, 0.0], corpus, k=4, chrono_step=1)
    assert res.prediction == 1            # 3 up vs 1 down
    assert math.isclose(res.avg_forward_return, (0.05 + 0.03 + 0.04 - 0.02) / 4)
    assert res.neighbor_count == 4


def test_classify_tie_is_neutral():
    corpus = [
        _ex("A", "2024-01-01", [0.0, 0.0], 0.05),
        _ex("B", "2024-01-02", [0.1, 0.0], -0.05),
    ]
    res = classify([0.0, 0.0], corpus, k=2, chrono_step=1)
    assert res.prediction == 0


def test_classify_empty_corpus_is_honest_zero():
    res = classify([0.0, 0.0], [], k=8)
    assert res.prediction == 0
    assert res.avg_forward_return == 0.0
    assert res.neighbor_count == 0


def test_classify_provenance_present():
    corpus = _corpus()
    res = classify([0.0, 0.0], corpus, k=3, chrono_step=1)
    # every neighbor carries symbol+session+distance+forward_return (T2 drill-down)
    for h in res.neighbors:
        assert h.symbol and h.session
        assert isinstance(h.distance, float)
        assert isinstance(h.forward_return, float)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"\n{len(fns)} tests passed.")
