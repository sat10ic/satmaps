"""Synthetic-only tests for tools/testlab/study_candidates.py (conftest forbids real loaders)."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import footprint as FP  # noqa: E402
import study_candidates as SC  # noqa: E402


def synth(T=220, N=30, seed=3):
    """Random-walk bhav-like arrays with delivery / trades / VWAP, a few listings and sparse results days."""
    rng = np.random.default_rng(seed)
    ret = rng.normal(0.0005, 0.02, size=(T, N))
    c = 100.0 * np.exp(np.cumsum(ret, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + rng.normal(0, 0.004, size=(T, N)))
    h = np.maximum(c, o) * (1 + np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    l = np.minimum(c, o) * (1 - np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])
    v = np.exp(rng.normal(13, 0.5, size=(T, N)))
    avg = (h + l + c) / 3.0
    dq = v * np.clip(rng.normal(0.45, 0.12, size=(T, N)), 0.05, 0.95)
    trades = np.exp(rng.normal(8, 0.4, size=(T, N)))
    turn = v * avg / 1e5
    date_ord = np.arange(T) + 739000
    dates = [f"d{k:04d}" for k in range(T)]
    D = dict(dates=dates, syms=np.array([f"S{k}" for k in range(N)], dtype=object), o=o, h=h, l=l, c=c, prev=prev, v=v, turn=turn, avg=avg,
             trades=trades, dq=dq, ser=np.ones((T, N), dtype=np.int8), notetf=np.ones(N, dtype=bool))
    react = rng.random((T, N)) < 0.01
    bm = np.where(rng.random((T, N)) < 0.01, rng.integers(1, 4, size=(T, N)), 0).astype(np.int8)
    lord = np.full(N, np.nan)
    lidx = np.full(N, -1, dtype=int)
    for j, k in ((2, 60), (5, 90)):
        lord[j], lidx[j] = date_ord[k], k
    ext = dict(regime=np.array(["NORMAL"] * T, dtype=object), chop=np.array(["MIXED"] * T, dtype=object), idx_below200=np.zeros(T, dtype=bool),
               react=react, bm_ahead=bm, listing_ord=lord, listing_idx=lidx, date_ord=date_ord)
    return D, ext


def extend(D, ext, rows=1, seed=9):
    """Append `rows` extreme future bars (jump, volume spike) to every array."""
    D2, e2 = {k: (v.copy() if isinstance(v, np.ndarray) else list(v) if isinstance(v, list) else v) for k, v in D.items()}, dict(ext)
    rng = np.random.default_rng(seed)
    T, N = D["c"].shape
    for _ in range(rows):
        last = D2["c"][-1]
        c = last * rng.uniform(1.25, 1.6, size=N)
        new = dict(o=last * 1.2, h=c * 1.02, l=last * 1.1, c=c, prev=last, v=D2["v"][-1] * 40, avg=c * 0.99, dq=D2["v"][-1] * 30, trades=D2["trades"][-1] * 9)
        new["turn"] = new["v"] * new["avg"] / 1e5
        for k, x in new.items():
            D2[k] = np.vstack([D2[k], x[None, :]])
        D2["ser"] = np.vstack([D2["ser"], np.ones((1, N), dtype=np.int8)])
        D2["dates"] = D2["dates"] + [f"d{len(D2['dates']):04d}"]
        for k, fill in (("regime", "NORMAL"), ("chop", "MIXED")):
            e2[k] = np.append(e2[k], fill)
        e2["idx_below200"] = np.append(e2["idx_below200"], False)
        e2["react"] = np.vstack([e2["react"], rng.random((1, N)) < 0.5])
        e2["bm_ahead"] = np.vstack([e2["bm_ahead"], np.ones((1, N), dtype=np.int8)])
        e2["date_ord"] = np.append(e2["date_ord"], e2["date_ord"][-1] + 1)
    return D2, e2


def test_future_bar_does_not_change_any_signal_at_t():
    D, ext = synth()
    T = D["c"].shape[0]
    groups = [("g", list(range(10)))]
    F = SC.compute_features(D, ext)
    H = SC.family_hits(D, F, ext, groups)
    D2, ext2 = extend(D, ext, rows=2)
    F2 = SC.compute_features(D2, ext2)
    H2 = SC.family_hits(D2, F2, ext2, groups)
    skip = {"fwd_adj"}                                  # the one deliberately forward-looking field: a corporate-action void inside the holding window
    for k, a in F.items():
        if k in skip or not isinstance(a, np.ndarray) or a.shape[0] != T:
            continue
        b = F2[k][:T]
        assert a.shape == b.shape, k
        if a.dtype.kind == "f":
            assert np.allclose(a, b, equal_nan=True), f"feature {k} changed when a future bar was appended"
        else:
            assert np.array_equal(a, b), f"feature {k} changed when a future bar was appended"
    n_hits = 0
    for fam, h in H.items():
        if h.get("mask") is not None:
            assert np.array_equal(h["mask"], H2[fam]["mask"][:T]), f"{fam} signal at t changed"
            n_hits += int(h["mask"].sum())
        else:
            t1, j1 = h["tj"]
            t2, j2 = H2[fam]["tj"]
            a = {(int(t), int(j)) for t, j in zip(t1, j1)}
            b = {(int(t), int(j)) for t, j in zip(t2, j2) if t < T}
            assert a == b, f"{fam} signal list changed"
            n_hits += len(a)
    assert n_hits > 0, "synthetic data produced no signals at all: the test would be vacuous"


def test_zprior_matches_footprint_zscore():
    rng = np.random.default_rng(1)
    x = rng.normal(10, 2, size=(150, 3))
    x[rng.random(x.shape) < 0.1] = np.nan
    z = SC.zprior(x)
    for j in range(3):
        series = [None if not np.isfinite(v) else float(v) for v in x[:, j]]
        for i in (30, 70, 149):
            ref = FP.zscore(series, i)
            if ref is None:
                assert not np.isfinite(z[i, j])
            else:
                assert z[i, j] == pytest.approx(ref, abs=1e-9)


def test_rsi2_matches_features_after_warmup():
    import features as FT
    rng = np.random.default_rng(2)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, size=(120, 1)), axis=0))
    mine = SC.rsi2_cols(c)
    seq = list(c[:, 0])
    H = FT.Hist(seq, seq, seq, seq, [None] * len(seq), [None] * len(seq))
    for i in (60, 90, 119):
        ref, _, _ = FT.connors_rsi2(H, i)
        assert mine[i, 0] == pytest.approx(ref, abs=1e-4)


def test_cooldown_keeps_first_then_waits_five_sessions():
    t = np.array([10, 12, 14, 15, 20, 21, 10])
    j = np.array([1, 1, 1, 1, 1, 1, 2])
    keep = SC.apply_cooldown(t, j)
    kept = sorted(zip(t[keep].tolist(), j[keep].tolist()))
    assert kept == [(10, 1), (10, 2), (15, 1), (20, 1)]      # 12, 14 inside 5 sessions of 10; 15 is exactly 5 later; 21 inside 5 of 20


def test_bh_qvalues_known_case():
    p = [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216]
    q = SC.bh_qvalues(p)
    # textbook BH: q_(i) = min_{k>=i} p_(k) * m / k
    assert q[0] == pytest.approx(0.01)
    assert q[1] == pytest.approx(0.04)
    assert q[2] == pytest.approx(0.042 * 10 / 5)
    assert all(q[i] <= q[i + 1] + 1e-12 for i in range(len(q) - 1))
    assert SC.bh_qvalues([None, None]) == [1.0, 1.0]


def test_cluster_boot_ci_covers_mean_and_zero_effect_has_large_p():
    rng = np.random.default_rng(5)
    g = np.repeat(np.arange(40), 5)
    x = rng.normal(0.0, 1.0, size=200)
    mean, lo, hi, p = SC.cluster_boot(x, g, B=500, seed=1)
    assert lo < mean < hi
    assert p > 0.05
    x2 = x + 3.0
    _, lo2, hi2, p2 = SC.cluster_boot(x2, g, B=500, seed=1)
    assert lo2 > 0 and p2 < 0.05


def _bars(o1=100.0, rest=((104, 99, 103), (105, 101, 104), (106, 102, 105), (107, 103, 106))):
    hi = [101.0] + [b[0] for b in rest]
    lo = [97.0] + [b[1] for b in rest]
    cl = [100.0] + [b[2] for b in rest]
    op = [o1, 103, 104, 105, 106]
    return np.array(hi), np.array(lo), np.array(cl), np.array(op)


def test_fixed_close_exits_at_day_k_close_with_ledger_costs():
    hi, lo, cl, op = _bars()
    r = SC.resolve_fixed_close(100.0, 95.0, hi, lo, cl, op, 2, "ge50cr")
    cb, cs = SC.LEDGER.tier_costs("ge50cr")
    risk = max(100.0 - 95.0, 100.0 - 95.0)
    px = cl[1]
    expect = (px - 100.0) / risk - (cb * 100.0 + cs * px) / risk
    assert r["exit"] == "fixed_close" and r["day"] == 2
    assert r["netR"] == pytest.approx(expect, abs=1e-3)


def test_fixed_close_stop_comes_first_and_pending_when_short():
    hi, lo, cl, op = _bars()
    lo2 = lo.copy()
    lo2[0] = 94.0                                           # day-1 low pierces the stop
    r = SC.resolve_fixed_close(100.0, 95.0, hi, lo2, cl, op, 2, "ge50cr")
    assert r["exit"] == "stop" and r["day"] == 1
    assert SC.resolve_fixed_close(100.0, 95.0, hi[:1], lo[:1], cl[:1], op[:1], 2, "ge50cr") is None


def test_dcr_rule_switches_on_day1_close_location():
    hi, lo, cl, op = _bars()
    weak_hi, weak_lo, weak_cl = hi.copy(), lo.copy(), cl.copy()
    weak_hi[0], weak_lo[0], weak_cl[0] = 104.0, 98.0, 98.5      # DCR = 0.083 < 0.4
    r = SC.resolve_dcr_rule(100.0, 95.0, weak_hi, weak_lo, weak_cl, op, "ge50cr")
    assert r["exit"] == "fixed_close" and r["day"] == 2
    strong = SC.resolve_dcr_rule(100.0, 95.0, hi, lo, cl, op, "ge50cr")   # day-1 DCR = 0.75 -> plain time3
    assert strong["exit"] != "fixed_close"


def test_control_means_exclude_own_hits_and_paired_control_falls_back_to_session():
    T, N = 6, 50
    R = np.full((T, N), 0.5, dtype=np.float32)
    own = np.zeros((T, N), dtype=bool)
    own[3, :5] = True
    R[3, :5] = 100.0                                         # own hits carry a huge value that must not leak into the control
    mask = np.ones((T, N), dtype=bool)
    tier = np.zeros((T, N), dtype=np.int8)
    tier[:, 40:] = 1                                         # tier 1 has only 10 names -> below min_c
    S, C = SC.control_means(R, mask, tier, own, 0, T - 1)
    cm = SC.paired_control(np.array([3, 3]), np.array([0, 1]), S, C)
    assert cm[0] == pytest.approx(0.5)
    assert cm[1] == pytest.approx(0.5)                       # fell back to the all-tier session mean


def test_verdict_rules():
    assert SC.verdict_for(10, 5, 0.1, 0.2, [0.1, 0.1], 0.1) == "UNDERPOWERED"
    assert SC.verdict_for(80, 30, -0.05, 0.1, [0.1, 0.0], 0.1) == "NO EDGE SEEN"
    assert SC.verdict_for(80, 30, -0.2, -0.05, [-0.1, -0.1], -0.1) == "NO EDGE SEEN (negative lift)"
    assert SC.verdict_for(80, 30, 0.02, 0.2, [0.1, 0.1], 0.03) == "PROMISING"
    assert SC.verdict_for(80, 30, 0.02, 0.2, [0.1, -0.1], 0.03) == "UNSTABLE"
    assert SC.verdict_for(80, 30, 0.02, 0.2, [0.1, 0.1], -0.01) == "UNSTABLE"


def test_tier_and_buy_stop_tick():
    assert SC.tier_index(np.array([6000.0, 1500.0, 700.0])).tolist() == [0, 1, 2]
    assert SC.tick_up(np.array(100.0)) == pytest.approx(100.1)
    assert SC.tick_up(np.array(10.0)) == pytest.approx(10.05)
