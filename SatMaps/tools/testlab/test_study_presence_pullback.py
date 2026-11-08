"""Synthetic-only tests for tools/testlab/study_presence_pullback.py (conftest forbids real loaders)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import footprint as FP  # noqa: E402
import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402
import study_presence_pullback as PP  # noqa: E402

CB, CS = LEDGER.tier_costs("ge50cr")


def synth(T=220, N=30, seed=3):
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
    D = dict(dates=[f"d{k:04d}" for k in range(T)], syms=np.array([f"S{k}" for k in range(N)], dtype=object), o=o, h=h, l=l, c=c, prev=prev, v=v,
             turn=turn, avg=avg, trades=trades, dq=dq, ser=np.ones((T, N), dtype=np.int8), notetf=np.ones(N, dtype=bool))
    ext = dict(regime=np.array(["NORMAL"] * T, dtype=object), chop=np.array(["MIXED"] * T, dtype=object), idx_below200=np.zeros(T, dtype=bool),
               react=np.zeros((T, N), dtype=bool), bm_ahead=np.zeros((T, N), dtype=np.int8), listing_ord=np.full(N, np.nan), listing_idx=None, date_ord=date_ord)
    return D, ext


def extend(D, ext, rows=2, seed=9):
    D2 = {k: (v.copy() if isinstance(v, np.ndarray) else list(v) if isinstance(v, list) else v) for k, v in D.items()}
    e2 = dict(ext)
    rng = np.random.default_rng(seed)
    N = D["c"].shape[1]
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
        e2["react"] = np.vstack([e2["react"], np.zeros((1, N), dtype=bool)])
        e2["bm_ahead"] = np.vstack([e2["bm_ahead"], np.zeros((1, N), dtype=np.int8)])
        e2["date_ord"] = np.append(e2["date_ord"], e2["date_ord"][-1] + 1)
    return D2, e2


# ---------------------------------------------------------------- helpers to drive simulate on one hand-built trade
def one(opens, highs, lows, closes, avg=100.0, c=101.0, adr=2.0, low=95.0, entry="P1", exit_name="T15", **kw):
    """One event; bars are sessions t+1..t+len; padded to K with flat 100 bars."""
    def pad(x):
        x = list(x) + [100.0] * (PP.K - len(x))
        return np.array([x], dtype=float)
    W = dict(o=pad(opens), h=pad(highs), l=pad(lows), c=pad(closes))
    S = dict(c=np.array([c]), avg=np.array([avg]), low=np.array([low]), adr=np.array([adr]))
    r = PP.simulate(W, S, entry, exit_name, cb=np.array([CB]), cs=np.array([CS]), **kw)
    return {k: v[0] for k, v in r.items()}


FLAT = dict(opens=[101] * 8, highs=[101.5] * 8, lows=[100.5] * 8, closes=[101] * 8)


# ---------------------------------------------------------------- 1. no look-ahead
def test_future_bars_change_neither_signal_nor_limit_price():
    D, ext = synth()
    T = D["c"].shape[0]
    F = SC.compute_features(D, ext)
    cnt, _ = PP.presence_flags(D, F)
    dist = PP.distribution_class(D, F)
    D2, ext2 = extend(D, ext, rows=2)
    F2 = SC.compute_features(D2, ext2)
    cnt2, _ = PP.presence_flags(D2, F2)
    dist2 = PP.distribution_class(D2, F2)
    assert np.array_equal(cnt, cnt2[:T])
    assert np.array_equal(dist, dist2[:T])
    assert np.allclose(PP.tick_round(D["avg"]), PP.tick_round(D2["avg"][:T]), equal_nan=True)       # P1 limit price at t
    adr1 = D["c"] * F["adr"] / 100.0
    adr2 = D2["c"][:T] * F2["adr"][:T] / 100.0
    assert np.allclose(adr1, adr2, equal_nan=True)                                                  # ADR_rs at t
    assert int((cnt >= 3).sum()) > 0, "vacuous"


def test_flag_count_equals_study_candidates_presence_t1():
    D, ext = synth()
    F = SC.compute_features(D, ext)
    cnt, _ = PP.presence_flags(D, F)
    ref = SC.family_hits(D, F, ext, [("g", list(range(10)))])["PRESENCE_T1"]["count"]
    assert np.array_equal(cnt, ref)


def test_distribution_class_matches_footprint_on_synthetic():
    D, ext = synth(T=200, N=12, seed=5)
    F = SC.compute_features(D, ext)
    dist = PP.distribution_class(D, F)
    agree = tot = n_true = 0
    for j in range(12):
        for t in range(100, 200, 3):
            bars = [FP.Bar(o=float(D["o"][k, j]), h=float(D["h"][k, j]), l=float(D["l"][k, j]), c=float(D["c"][k, j]), prev=float(D["prev"][k, j]) if np.isfinite(D["prev"][k, j]) else None,
                           avg=float(D["avg"][k, j]), qty=float(D["v"][k, j]), turn=float(D["turn"][k, j]), trades=float(D["trades"][k, j]), dq=float(D["dq"][k, j])) for k in range(0, t + 1)]
            fp = FP.stock_footprint(bars, len(bars) - 1)
            if fp["class"] is None:
                continue
            tot += 1
            ref = fp["class"] == "DISTRIBUTION"
            agree += int(ref == bool(dist[t, j]))
            n_true += int(ref)
    assert tot > 200
    assert agree == tot, f"{agree}/{tot} agree ({n_true} DISTRIBUTION days)"


# ---------------------------------------------------------------- 2. fill rules
def test_touch_does_not_fill_trade_through_does():
    # limit = 100.00. Low exactly 100.00 = touch only; low 99.95 = one tick through.
    touch = one(opens=[101, 101, 101], highs=[102, 102, 102], lows=[100.00, 100.5, 100.5], closes=[101, 101, 101], avg=100.0, entry="P1")
    assert touch["status"] == 2                                                   # not filled in t+1..t+3
    assert one(**dict(opens=[101] * 3, highs=[102] * 3, lows=[100.00, 100.5, 100.5], closes=[101] * 3), avg=100.0, entry="P1t")["status"] == 1
    thru = one(opens=[101, 101, 101], highs=[102, 102, 102], lows=[99.95, 100.5, 100.5], closes=[101] * 3, avg=100.0, entry="P1")
    assert thru["status"] == 1 and thru["fday"] == 0 and thru["entry"] == pytest.approx(100.0)


def test_gap_below_limit_fills_at_open_not_limit():
    r = one(opens=[98.0, 101, 101], highs=[99.5, 102, 102], lows=[97.5, 100.5, 100.5], closes=[99, 101, 101], avg=100.0, entry="P1")
    assert r["status"] == 1 and r["entry"] == pytest.approx(98.0)


def test_no_fill_after_three_sessions_and_first_qualifying_session_wins():
    nf = one(opens=[101] * 4, highs=[102] * 4, lows=[100.5, 100.5, 100.5, 99.0], closes=[101] * 4, avg=100.0, entry="P1")
    assert nf["status"] == 2                                                     # the dip on session 4 is outside the t+1..t+3 window
    late = one(opens=[101] * 4, highs=[102] * 4, lows=[100.5, 99.5, 99.0, 99.0], closes=[101] * 4, avg=100.0, entry="P1")
    assert late["status"] == 1 and late["fday"] == 1


def test_strict_variant_needs_deeper_trade_through():
    # ADR 4 -> P1s needs low <= limit - max(0.05, 0.2) = 99.80
    shallow = one(opens=[101] * 3, highs=[102] * 3, lows=[99.9, 100.5, 100.5], closes=[101] * 3, avg=100.0, adr=4.0, low=90, entry="P1s")
    assert shallow["status"] == 2
    assert one(opens=[101] * 3, highs=[102] * 3, lows=[99.9, 100.5, 100.5], closes=[101] * 3, avg=100.0, adr=4.0, low=90, entry="P1")["status"] == 1
    deep = one(opens=[101] * 3, highs=[102] * 3, lows=[99.75, 100.5, 100.5], closes=[101] * 3, avg=100.0, adr=4.0, low=90, entry="P1s")
    assert deep["status"] == 1


def test_p2_limit_is_close_minus_half_adr():
    # close 104, adr 4 -> limit 102.00
    r = one(opens=[105, 105, 105], highs=[106] * 3, lows=[101.95, 104, 104], closes=[105] * 3, c=104.0, adr=4.0, avg=100.0, low=90, entry="P2")
    assert r["status"] == 1 and r["entry"] == pytest.approx(102.0)
    assert one(opens=[105] * 3, highs=[106] * 3, lows=[102.0, 104, 104], closes=[105] * 3, c=104.0, adr=4.0, avg=100.0, low=90, entry="P2")["status"] == 2


def test_c1_fills_at_next_open_unless_locked():
    r = one(opens=[103.0] + [103] * 7, highs=[104] * 8, lows=[102.5] * 8, closes=[103] * 8, entry="C1")
    assert r["status"] == 1 and r["entry"] == pytest.approx(103.0)
    locked = one(opens=[103.0] + [103] * 7, highs=[103.0] * 8, lows=[103.0] * 8, closes=[103] * 8, entry="C1")
    assert locked["status"] == 2


# ---------------------------------------------------------------- 3/4. exits, hand computed
def _net(entry, px, risk):
    return (px - entry) / risk - (CB * entry + CS * px) / risk


def test_target_exit_hand_computed_T15():
    # fill at 100.00 on day 0 (low 99.9, open 101 above limit -> credit target NOT on fill day); day1 high reaches 103.2 (target 103.0 + tick ok)
    r = one(opens=[101, 101.5, 101], highs=[101.8, 103.2, 101], lows=[99.9, 101, 100.8], closes=[101, 102, 101], avg=100.0, adr=2.0, exit_name="T15")
    assert r["ekind"] == 3 and r["xday"] == 1 and r["px"] == pytest.approx(103.0)
    assert r["netR"] == pytest.approx(_net(100.0, 103.0, 2.0), abs=1e-9)
    assert r["adru"] == pytest.approx(r["netR"])                                  # primary stop: R == ADR


def test_target_touch_without_tick_does_not_exit():
    # high 103.00 exactly = touch of the sell limit, not trade-through -> no target exit; falls to time exit at day-3 close (fill day 0 + 3)
    r = one(opens=[101, 101, 101, 101, 101, 101], highs=[101.8, 103.0, 101, 101, 101, 101], lows=[99.9, 100.5, 100.5, 100.5, 100.5, 100.5],
            closes=[101, 101, 101, 102.0, 101, 101], avg=100.0, adr=2.0, exit_name="T15")
    assert r["ekind"] == 0 and r["xday"] == 3 and r["px"] == pytest.approx(102.0)
    assert r["netR"] == pytest.approx(_net(100.0, 102.0, 2.0), abs=1e-9)


def test_stop_exit_hand_computed_and_gap_through_stop_exits_at_open():
    # entry 100, stop 98. day1 low 97.5 -> stop fill at 98
    r = one(opens=[101, 99.5, 100], highs=[101.8, 100, 100], lows=[99.9, 97.5, 99], closes=[101, 99, 100], avg=100.0, adr=2.0, exit_name="T20")
    assert r["ekind"] == 1 and r["px"] == pytest.approx(98.0)
    assert r["netR"] == pytest.approx(_net(100.0, 98.0, 2.0), abs=1e-9)
    # day1 opens at 96 (gap through the stop) -> exit at the open
    g = one(opens=[101, 96.0, 97], highs=[101.8, 97, 98], lows=[99.9, 95, 96], closes=[101, 96.5, 97], avg=100.0, adr=2.0, exit_name="T20")
    assert g["ekind"] == 2 and g["px"] == pytest.approx(96.0)
    assert g["netR"] == pytest.approx(_net(100.0, 96.0, 2.0), abs=1e-9) and g["netR"] < -2.0


def test_same_bar_stop_and_target_is_a_stop():
    r = one(opens=[101, 100.5, 100], highs=[101.8, 104.0, 100], lows=[99.9, 97.0, 99], closes=[101, 100, 100], avg=100.0, adr=2.0, exit_name="T15")
    assert r["ekind"] == 1 and r["px"] == pytest.approx(98.0)


def test_gap_up_through_target_exits_at_open():
    r = one(opens=[101, 105.0, 100], highs=[101.8, 106, 100], lows=[99.9, 104, 99], closes=[101, 105, 100], avg=100.0, adr=2.0, exit_name="T15")
    assert r["ekind"] == 4 and r["px"] == pytest.approx(105.0)


def test_time_exit_D5_and_T15_horizons():
    closes = [101, 101.2, 101.4, 101.6, 101.8, 102.0, 102.2, 102.4]
    kw = dict(opens=[101] * 8, highs=[101.9] * 8, lows=[99.9] + [100.5] * 7, closes=closes, avg=100.0, adr=2.0)
    d5 = one(exit_name="D5", **kw)
    assert d5["ekind"] == 0 and d5["xday"] == 5 and d5["px"] == pytest.approx(102.0)
    t15 = one(exit_name="T15", **kw)
    assert t15["xday"] == 3 and t15["px"] == pytest.approx(101.6)
    assert d5["netR"] == pytest.approx(_net(100.0, 102.0, 2.0), abs=1e-9)


def test_fill_day_target_credited_only_when_fill_at_open_or_optimistic_flag():
    # limit 100, opens 101 (above), fills later on day 0 after a high of 104 -> target 103 must NOT be credited on the fill day
    kw = dict(opens=[101, 101, 101, 101.5], highs=[104, 101, 101, 101.8], lows=[99.9, 100.5, 100.5, 100.5], closes=[101, 101, 101, 101.5], avg=100.0, adr=2.0, exit_name="T15")
    r = one(**kw)
    assert r["ekind"] == 0                                                        # time exit, no target credit
    assert one(fillday_target=True, **kw)["ekind"] == 3                           # the optimistic descriptive variant credits it
    # gap-below fill (open 98 < limit 100): fill at open, target 100.0+... entry 98 -> target 101; high 102 on fill day is post-fill -> credited
    g = one(opens=[98, 99, 99], highs=[101.5, 99, 99], lows=[97.5, 98.5, 98.5], closes=[99, 99, 99], avg=100.0, adr=2.0, exit_name="T15")
    assert g["entry"] == pytest.approx(98.0) and g["ekind"] == 3 and g["px"] == pytest.approx(98.0 + 3.0)


def test_secondary_stop_signal_day_low_and_invalid_when_entry_below_it():
    r = one(opens=[101, 94.0, 94], highs=[101.8, 95, 95], lows=[99.9, 93.5, 93.5], closes=[101, 94, 94], avg=100.0, adr=2.0, low=96.0, exit_name="T15", stop_kind="secondary")
    assert r["ekind"] == 2 and r["px"] == pytest.approx(94.0)                    # gap through the 96 stop
    # open-gap fill at 90 is below the signal-day low 96 -> no valid stop -> void (status 3)
    v = one(opens=[90, 91, 91], highs=[92, 92, 92], lows=[89, 90, 90], closes=[91, 91, 91], avg=100.0, adr=2.0, low=96.0, exit_name="T15", stop_kind="secondary")
    assert v["status"] == 3


def test_nan_in_window_voids():
    r = one(opens=[101, np.nan, 101], highs=[102] * 3, lows=[99.9, 100, 100], closes=[101] * 3, avg=100.0)
    assert r["status"] == 3


def test_mae_mfe_in_r():
    r = one(opens=[101, 101, 101], highs=[101.8, 102.4, 101], lows=[99.0, 100.5, 100.5], closes=[101, 101, 101], avg=100.0, adr=2.0, exit_name="D5")
    assert r["mae"] == pytest.approx(0.5)                                        # (100 - 99) / 2
    assert r["mfe"] == pytest.approx(1.2)                                        # (102.4 - 100) / 2


# ---------------------------------------------------------------- vectorised == independent scalar implementation
def scalar_trade(o, h, l, c, avg, close, adr, low, entry, exit_name, stop_kind, fillday_target):
    """Plain-Python second route (written separately from `simulate`)."""
    tick = 0.05
    tk = {"T15": 1.5, "T20": 2.0, "D5": None}[exit_name]
    hold = {"T15": 3, "T20": 5, "D5": 5}[exit_name]
    rt = lambda x: round(round(x / tick) * tick, 2)  # noqa: E731
    if entry == "C1":
        if not h[0] > l[0]:
            return None
        f, ent, at_open = 0, o[0], True
    else:
        limit = rt(avg) if entry in ("P1", "P1s", "P1t") else rt(close - 0.5 * adr)
        thr = {"P1": tick, "P1s": max(tick, 0.05 * adr), "P1t": 0.0, "P2": tick}[entry]
        f = next((s for s in range(3) if l[s] <= limit - thr + 1e-9 and h[s] > l[s]), None)
        if f is None:
            return None
        ent, at_open = min(limit, o[f]), o[f] <= limit
    stop = ent - adr if stop_kind == "primary" else low
    risk = ent - stop
    if risk <= 0 or stop <= 0:
        return "void"
    tgt = ent + tk * adr if tk else float("inf")
    for d in range(hold + 1):
        s = f + d
        if d > 0 and o[s] <= stop:
            px = o[s]; break
        if d > 0 and o[s] >= tgt:
            px = o[s]; break
        if l[s] <= stop:
            px = stop; break
        if (d > 0 or at_open or fillday_target) and h[s] >= tgt + tick - 1e-9:
            px = tgt; break
        if d == hold:
            px = c[s]; break
    return (px - ent) / risk - (CB * ent + CS * px) / risk


def test_vectorised_equals_scalar_second_route():
    rng = np.random.default_rng(11)
    n = 1500
    close = rng.uniform(80, 120, n)
    adr = close * rng.uniform(0.01, 0.05, n)
    avg = close * rng.uniform(0.97, 1.03, n)
    low = close - adr * rng.uniform(0.2, 1.5, n)
    base = close[:, None] * np.exp(np.cumsum(rng.normal(0, 0.012, (n, PP.K)), axis=1))
    O = base * (1 + rng.normal(0, 0.006, (n, PP.K)))
    Hh = np.maximum(base, O) * (1 + np.abs(rng.normal(0.008, 0.006, (n, PP.K))))
    Ll = np.minimum(base, O) * (1 - np.abs(rng.normal(0.008, 0.006, (n, PP.K))))
    Cc = base
    W = dict(o=O, h=Hh, l=Ll, c=Cc)
    S = dict(c=close, avg=avg, low=low, adr=adr)
    cb, cs = np.full(n, CB), np.full(n, CS)
    seen = 0
    for entry in ("P1", "P1s", "P1t", "P2", "C1"):
        for ex in ("T15", "T20", "D5"):
            for sk, fd in (("primary", False), ("secondary", False), ("primary", True)):
                res = PP.simulate(W, S, entry, ex, stop_kind=sk, fillday_target=fd, cb=cb, cs=cs)
                for i in range(0, n, 7):
                    ref = scalar_trade(O[i], Hh[i], Ll[i], Cc[i], avg[i], close[i], adr[i], low[i], entry, ex, sk, fd)
                    if ref is None:
                        assert res["status"][i] == 2, (entry, ex, sk, i)
                    elif ref == "void":
                        assert res["status"][i] == 3
                    else:
                        assert res["status"][i] == 1, (entry, ex, sk, i)
                        assert res["netR"][i] == pytest.approx(ref, abs=1e-9), (entry, ex, sk, i)
                        seen += 1
    assert seen > 2000


# ---------------------------------------------------------------- statistics helpers
def test_verdict_rule_branches():
    assert PP.verdict(10, 5, 0.1, [0.1, 0.1], 0.1, 0.01, 0.1) == "UNDERPOWERED"
    assert PP.verdict(100, 50, 0.05, [0.1, 0.2], 0.05, 0.05, 0.2) == "PROMISING"
    assert PP.verdict(100, 50, 0.05, [0.1, -0.2], 0.05, 0.05, 0.2) == "LIFT ONLY"          # one half negative -> not promising, lift CI-low > 0
    assert PP.verdict(100, 50, -0.01, [0.1, 0.2], 0.05, 0.05, -0.1) == "NO EDGE SEEN"
    assert PP.verdict(100, 50, 0.05, [0.1, 0.2], 0.05, 0.2, -0.1) == "NO EDGE SEEN"        # q above 0.10
    assert PP.verdict(100, 50, 0.05, [0.1, 0.2], -0.01, 0.01, -0.1) == "NO EDGE SEEN"      # ADR-unit check fails


def test_cooldown_five_sessions():
    t = np.array([10, 12, 15, 20])
    j = np.array([1, 1, 1, 1])
    keep = SC.apply_cooldown(t, j)
    assert list(t[keep]) == [10, 15, 20]


# ---------------------------------------------------------------- 5. pre-registration
def test_runner_refuses_without_prereg(tmp_path):
    missing = tmp_path / "prereg.json"
    with pytest.raises(PP.PreregError):
        PP.run(prereg_path=missing, out_path=tmp_path / "r.json", progress=False)       # raises before any loader (conftest would raise AssertionError otherwise)
    assert not (tmp_path / "r.json").exists()


def test_prereg_written_hashed_and_tamper_detected(tmp_path):
    p = tmp_path / "prereg.json"
    h = PP.write_prereg(p)
    assert h == PP.protocol_sha256() and len(h) == 64
    rec = PP.load_prereg(p)
    assert rec["protocol_sha256"] == h and len(rec["file_sha256"]) == 64
    assert PP.write_prereg(p) == h                                                      # idempotent for the same protocol
    bad = json.loads(p.read_text(encoding="utf-8"))
    bad["protocol"]["constants"]["TICK"] = 0.01
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(PP.PreregError):
        PP.load_prereg(p)
    bad["protocol_sha256"] = PP.protocol_sha256(bad["protocol"])                        # even a re-hashed edit is caught: it differs from the code
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(PP.PreregError):
        PP.load_prereg(p)


def test_written_prereg_file_in_repo_matches_code_if_present():
    if PP.PREREG_PATH.exists():
        assert PP.load_prereg(PP.PREREG_PATH)["protocol_sha256"] == PP.protocol_sha256()
