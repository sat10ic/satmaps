"""Synthetic-only tests for tools/testlab/study_washout_w5a.py (conftest forbids real loaders)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402
import study_washout_w5a as W  # noqa: E402

K = 10


def bars(rows):
    """rows: list of (o, h, l, c) -> padded to K sessions with a flat bar at the last close (never trips anything)."""
    rows = list(rows)
    while len(rows) < K:
        c = rows[-1][3]
        rows.append((c, c, c, c))
    a = np.array(rows, dtype=float)
    return a[:, 0][None, :], a[:, 1][None, :], a[:, 2][None, :], a[:, 3][None, :]


def one(rows, L=100.0, stop=95.0, tgt=np.nan, fill="tt", exit_rule="X4", sma5=None, lc1=False, adr_rs=3.0, tier=0, **kw):
    O, H, Lo, C = bars(rows)
    S5 = np.full((1, K), 1e9) if sma5 is None else np.array([sma5 + [sma5[-1]] * (K - len(sma5))], dtype=float)
    return W.simulate(np.array([L]), np.array([stop]), np.array([tgt]), np.array([adr_rs]), np.array([tier]), O, H, Lo, C, S5, np.array([lc1]),
                      fill=fill, exit_rule=exit_rule, **kw)


# ---------------------------------------------------------------- prereg
def test_runner_refuses_without_prereg(tmp_path):
    with pytest.raises(RuntimeError, match="no pre-registration"):
        W.require_prereg(tmp_path / "prereg.json")


def test_prereg_hash_roundtrip_tamper_and_no_overwrite(tmp_path):
    p = tmp_path / "prereg.json"
    rec = W.write_prereg(p)
    assert rec["protocol_sha256"] == W.protocol_sha() and len(rec["protocol_sha256"]) == 64
    assert W.require_prereg(p)["protocol_sha256"] == rec["protocol_sha256"]
    with pytest.raises(FileExistsError):
        W.write_prereg(p)
    d = json.loads(p.read_text())
    d["protocol"]["fills"]["tt"] = "fills on touch"
    p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError, match="edited"):
        W.require_prereg(p)
    d = json.loads(json.dumps(rec))
    d["protocol"]["fills"]["tt"] = "x"
    d["protocol_sha256"] = W.protocol_sha(d["protocol"])
    p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError, match="no longer matches"):
        W.require_prereg(p)


def test_protocol_uses_only_allowed_verdict_words():
    v = W.protocol()["verdict"]
    assert set(k for k in v if k != "never_used") == {"PROFITABLE AFTER COSTS", "LIFT ONLY", "NO EDGE SEEN"}
    assert "PROVEN" in v["never_used"]


# ---------------------------------------------------------------- fills
def test_touch_fills_at_limit_but_trade_through_does_not():
    rows = [(101, 102, 100.0, 101)]                       # low == limit exactly: a touch, not a trade-through
    assert one(rows, fill="touch")["filled"][0]
    assert not one(rows, fill="tt")["filled"][0]
    rows = [(101, 102, 99.95, 101)]                       # one tick through
    r = one(rows, fill="tt")
    assert r["filled"][0] and r["entry"][0] == 100.0
    assert not one([(101, 102, 99.97, 101)], fill="tt")["filled"][0]     # 3 paise through is not a tick


def test_deeper_trade_through_needs_005_adr():
    rows = [(101, 102, 99.95, 101)]
    assert one(rows, fill="tt05", adr_rs=0.5)["filled"][0]               # max(tick, 0.025) = 0.05
    assert not one(rows, fill="tt05", adr_rs=3.0)["filled"][0]           # needs 0.15 below
    assert one([(101, 102, 99.80, 101)], fill="tt05", adr_rs=3.0)["filled"][0]


def test_gap_below_limit_fills_at_the_open_and_planned_risk_does_not_inflate_r():
    rows = [(98.0, 99.0, 97.5, 99.0), (99, 99.5, 98.5, 99.0)]
    r = one(rows, fill="tt", exit_rule="X4", sma5=[98.5, 98.0])
    assert r["filled"][0] and r["entry"][0] == 98.0 and r["gap_fill"][0]
    # day-1 close 99 > sma5 98.5 -> exit 99. gross (99-98)/planned risk 5 = 0.2R, not (99-98)/(98-95)=0.33R
    assert r["grossR"][0] == pytest.approx(0.2)
    # open exactly at the limit is NOT a gap: it needs the trade-through
    assert not one([(100.0, 101, 99.99, 100.5)], fill="tt")["filled"][0]


def test_lower_circuit_session_never_fills():
    rows = [(95, 95, 95, 95)]
    assert not one(rows, fill="touch", lc1=True)["filled"][0]
    assert not one([(99.0, 99.0, 98.0, 98.0)], fill="tt", lc1=True)["filled"][0]


def test_gap_fill_with_open_through_the_stop_exits_at_the_fill_day_low():
    rows = [(94.0, 94.5, 93.0, 94.2)]
    r = one(rows, fill="tt", stop=95.0)
    assert r["filled"][0] and r["kind"][0] == 2 and r["exitp"][0] == 93.0 and r["day"][0] == 1


# ---------------------------------------------------------------- stops, targets, exits
def test_same_bar_stop_and_target_is_a_stop_and_gap_through_stop_exits_at_open():
    rows = [(101, 101.5, 99.5, 100.5), (100, 130, 94.0, 125)]      # day 2 touches both stop (95) and a target (110)
    r = one(rows, fill="tt", exit_rule="X10", tgt=110.0)
    assert r["kind"][0] == 1 and r["exitp"][0] == 95.0
    rows = [(101, 101.5, 99.5, 100.5), (92.0, 93.0, 91.0, 92.5)]  # opens below the stop
    r = one(rows, fill="tt", exit_rule="X4")
    assert r["kind"][0] == 2 and r["exitp"][0] == 92.0


def test_target_needs_trade_through_gap_fills_at_open_and_never_on_fill_bar():
    base = (101, 101.5, 99.5, 100.5)
    r = one([base, (101, 110.0, 100, 105)], exit_rule="X_EMA50", tgt=110.0)           # high == target: a touch only
    assert r["kind"][0] == 6 and r["day"][0] == 10
    r = one([base, (101, 110.05, 100, 105)], exit_rule="X_EMA50", tgt=110.0)
    assert r["kind"][0] == 3 and r["exitp"][0] == 110.0 and r["day"][0] == 2
    r = one([base, (112, 113, 111, 112)], exit_rule="X_EMA50", tgt=110.0)             # gaps over the target: the open
    assert r["kind"][0] == 4 and r["exitp"][0] == 112.0
    r = one([(101, 130, 99.5, 100.5)], exit_rule="X_EMA50", tgt=110.0)                # fill bar reaches the target: ignored
    assert r["day"][0] == 10 and r["kind"][0] == 6


def test_target_and_close_exit_in_one_bar_takes_the_lower_price():
    base = (101, 101.5, 99.5, 100.0)
    rows = [base, (101, 112.0, 100, 104.0)]                                           # target 110 hit, close 104 > sma5
    r = one(rows, exit_rule="X10", tgt=110.0, sma5=[200.0, 102.0])
    assert r["kind"][0] == 3 and r["exitp"][0] == 104.0                               # min(110, close 104)
    r = one(rows, exit_rule="X4", tgt=110.0, sma5=[200.0, 102.0])
    assert r["kind"][0] == 5 and r["exitp"][0] == 104.0
    r = one(rows, exit_rule="X_EMA50", tgt=np.nan, sma5=[200.0, 102.0])              # no ceiling, no sma5 rule: time exit
    assert r["kind"][0] == 6 and r["day"][0] == 10


def test_x4_first_close_over_sma5_includes_the_fill_bar_and_time_exit_is_day_10():
    r = one([(101, 101.5, 99.5, 103.0)], exit_rule="X4", sma5=[102.0])
    assert r["day"][0] == 1 and r["kind"][0] == 5
    r = one([(101, 101.5, 99.5, 100.2)], exit_rule="X4")
    assert r["day"][0] == 10 and r["kind"][0] == 6


def test_costs_are_tier_costs_over_planned_risk():
    for tier, name in enumerate(W.TIERS):
        r = one([(101, 101.5, 99.5, 103.0)], exit_rule="X4", sma5=[102.0], tier=tier)
        cb, cs = LEDGER.tier_costs(name)
        want = (103.0 - 100.0) / 5.0 - (cb * 100.0 + cs * 103.0) / 5.0
        assert r["netR"][0] == pytest.approx(want)
    r2 = one([(101, 101.5, 99.5, 103.0)], exit_rule="X4", sma5=[102.0], extra_side=0.001)
    r1 = one([(101, 101.5, 99.5, 103.0)], exit_rule="X4", sma5=[102.0])
    assert r2["netR"][0] == pytest.approx(r1["netR"][0] - 0.001 * 203.0 / 5.0)


def test_nonfinite_window_voids_the_trade():
    O, H, Lo, C = bars([(101, 102, 99.5, 101)])
    C[0, 4] = np.nan
    r = W.simulate(np.array([100.0]), np.array([95.0]), np.array([np.nan]), np.array([3.0]), np.array([0]), O, H, Lo, C, np.full((1, K), 1e9), np.array([False]))
    assert not r["filled"][0]


# ---------------------------------------------------------------- parity with the one ledger
def test_ledger_mode_matches_snipe_ledger_limit_connors():
    rng = np.random.default_rng(11)
    M, Kb = 600, 5
    c0 = rng.uniform(50, 500, M)
    adr = rng.uniform(1.5, 5, M)
    L = np.round(c0 * (1 - 0.0075 * adr), 2)
    stop = np.round(c0 * (1 - 0.015 * adr), 2)
    o = L[:, None] * (1 + rng.normal(0.004, 0.012, (M, Kb)))
    cl = o * (1 + rng.normal(0.003, 0.015, (M, Kb)))
    hi = np.maximum(o, cl) * (1 + np.abs(rng.normal(0.004, 0.005, (M, Kb))))
    lo = np.minimum(o, cl) * (1 - np.abs(rng.normal(0.004, 0.005, (M, Kb))))
    s5 = L[:, None] * (1 + rng.normal(0.0, 0.01, (M, Kb)))
    tier = rng.integers(0, 3, M)
    # snipe_ledger's limit rule is trade-through (E3, Fable 1.1): the harness arm with the same rule is "tt". "touch" is the Phase-1 sensitivity arm.
    got = W.simulate(L, stop, np.full(M, np.nan), c0 * adr / 100, tier, o, hi, lo, cl, s5, np.zeros(M, bool), fill="tt", exit_rule="X4",
                     conservative=False, max_hold=Kb, risk_basis="actual")
    n_ok = 0
    for i in range(M):
        r = LEDGER.resolve_trade(float(L[i]), float(stop[i]), hi[i], lo[i], cl[i], rule="connors", fill_mode="limit", op=o[i], liquidity_tier=W.TIERS[tier[i]], sma5=s5[i])
        if r is None or "void" in r:
            assert not got["filled"][i], i
            continue
        n_ok += 1
        assert got["filled"][i], i
        assert got["netR"][i] == pytest.approx(r["netR"], abs=2e-4), i
        assert got["day"][i] == r["day"], i
    assert n_ok > 150


# ---------------------------------------------------------------- features, events, controls
def synth(T=260, N=40, seed=5):
    rng = np.random.default_rng(seed)
    ret = rng.normal(0.0003, 0.02, size=(T, N))
    c = 200.0 * np.exp(np.cumsum(ret, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + rng.normal(0, 0.004, size=(T, N)))
    h = np.maximum(c, o) * (1 + np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    l = np.minimum(c, o) * (1 - np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])
    turn = np.full((T, N), 900.0) * np.exp(rng.normal(0, 0.1, size=(T, N)))
    D = dict(dates=[f"d{k:04d}" for k in range(T)], syms=np.array([f"S{k}" for k in range(N)], dtype=object), o=o, h=h, l=l, c=c,
             prev=prev.astype(np.float32), turn=turn.astype(np.float32), ser=np.ones((T, N), dtype=np.int8))
    return D


def test_features_have_no_lookahead_except_the_declared_void_flags():
    D = synth()
    nt = np.ones(D["c"].shape[1], dtype=bool)
    F1 = W.build_features(D, nt, block=15)
    D2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in D.items()}
    cut = 180
    for k in ("o", "h", "l", "c"):
        D2[k][cut + 1:] *= 1.5
    D2["prev"][cut + 1:] *= np.float32(1.5)
    F2 = W.build_features(D2, nt, block=15)
    for k in ("adr", "stop", "sma5", "rsi2", "ema10", "ema50", "ret63", "rs63", "rs21", "mask", "liq", "locked", "up50", "wash", "near21", "tier"):
        a, b = F1[k][:cut + 1], F2[k][:cut + 1]
        if a.dtype.kind == "f":
            np.testing.assert_allclose(a, b, equal_nan=True, err_msg=k)
        else:
            assert (a == b).all(), k
    assert (F1["fwd10"][:cut - 12] == F2["fwd10"][:cut - 12]).all()


def test_block_size_does_not_change_features():
    D = synth()
    nt = np.ones(D["c"].shape[1], dtype=bool)
    a, b = W.build_features(D, nt, block=7), W.build_features(D, nt, block=40)
    for k in ("adr", "stop", "rs63", "mask", "tier", "ema50", "lc"):
        assert np.array_equal(np.nan_to_num(a[k].astype(float), nan=-9), np.nan_to_num(b[k].astype(float), nan=-9)), k


def test_signal_events_respect_cooldown_and_row_floor():
    D = synth(N=60, seed=2)
    nt = np.ones(D["c"].shape[1], dtype=bool)
    F = W.build_features(D, nt)
    tt, jj = W.signal_events(F, 150)
    assert len(tt) > 0 and (tt >= 150).all()
    for j in np.unique(jj):
        t = np.sort(tt[jj == j])
        assert (np.diff(t) >= SC.COOLDOWN).all()
    assert F["mask"][tt, jj].all()


def test_limit_floors_to_tick_and_ceiling_target_rules():
    assert W.floor_tick(100.04) == 100.0 and W.floor_tick(100.05) == 100.05 and W.floor_tick(99.999) == 99.95
    D = synth()
    nt = np.ones(D["c"].shape[1], dtype=bool)
    F = W.build_features(D, nt)
    tt = np.array([200, 210]); jj = np.array([3, 4])
    tgt, slope = W.ema50_ceiling(D, F, tt, jj)
    for q in range(2):
        if np.isfinite(tgt[q]):
            e = F["ema50"][tt[q], jj[q]]
            assert D["c"][tt[q], jj[q]] < e and slope[q] < 0.05 and D["h"][tt[q] - 9:tt[q] + 1, jj[q]].max() < e
    # deterministic untapped / tapped cases: EMA50 falling 120 -> 100, close 90, highs under 100 = applicable; one high above = tapped
    F["ema50"][190:201, 3] = np.linspace(120, 100, 11)
    D["c"][200, 3] = 90.0
    D["h"][191:201, 3] = 95.0
    t1, s1 = W.ema50_ceiling(D, F, np.array([200]), np.array([3]))
    assert t1[0] == pytest.approx(100.0) and s1[0] < 0.05
    D["h"][197, 3] = 101.0
    t2, _ = W.ema50_ceiling(D, F, np.array([200]), np.array([3]))
    assert np.isnan(t2[0])
    D["h"][197, 3] = 95.0
    D["c"][200, 3] = 105.0                            # above its EMA50: no overhead level
    t3, _ = W.ema50_ceiling(D, F, np.array([200]), np.array([3]))
    assert np.isnan(t3[0])


def test_sample_controls_same_session_same_tier_else_same_session():
    rng = np.random.default_rng(1)
    pool_t = np.repeat(np.arange(5), 60)
    pool_tier = np.tile(np.repeat([0, 1, 2], 20), 5)
    pool_j = np.arange(300)
    ev_t = np.array([2, 2, 4])
    ev_tier = np.array([1, 2, 2])
    cj, valid, fb = W.sample_controls(ev_t, ev_tier, pool_t, pool_tier, pool_j, 30, rng, min_c=20)
    assert valid.all() and not fb.any()
    for q in range(3):
        assert (pool_t[cj[q]] == ev_t[q]).all() and (pool_tier[cj[q]] == ev_tier[q]).all()
    cj, valid, fb = W.sample_controls(ev_t, ev_tier, pool_t, pool_tier, pool_j, 30, rng, min_c=21)     # 20 per tier < 21: same-session fallback
    assert valid.all() and fb.all() and (pool_t[cj[0]] == 2).all() and len(set(pool_tier[cj[0]])) > 1
    cj, valid, fb = W.sample_controls(np.array([9]), np.array([0]), pool_t, pool_tier, pool_j, 5, rng)   # no candidates on that session
    assert not valid[0]


def test_control_means_use_event_geometry_and_exclude_unfilled_draws():
    D = synth(T=120, N=30, seed=9)
    nt = np.ones(30, dtype=bool)
    F = W.build_features(D, nt)
    tt = np.array([60, 70]); jj = np.array([1, 2])
    g = W.event_geometry(D, F, tt, jj)
    ev = dict(t=tt, j=jj, **g)
    pool = W.liq_ok_mask(F) & ~F["fwd10"]
    pool[:, [1, 2]] = False
    ctrl, meta = W.control_means(D, F, ev, np.full(2, np.nan), pool, 40, 100, ("touch", "tt"), ("X4",), np.random.default_rng(3), K=40, chunk=500, progress=False)
    assert meta["controls_per_event"] == 40
    n_touch, n_tt = ctrl[("touch", "X4")]["n"], ctrl[("tt", "X4")]["n"]
    assert (n_tt <= n_touch).all() and (n_touch <= 40).all()


# ---------------------------------------------------------------- statistics + verdict
def test_boot2_takes_the_wider_interval():
    rng = np.random.default_rng(0)
    x = rng.normal(0.1, 1, 800)
    gd = np.arange(800) // 2
    gs = np.zeros(800, dtype=int)
    gs[:] = np.arange(800) % 5                        # 5 stocks: huge stock clusters -> much wider
    m, lo, hi, p, cd, cs = W.boot2(x, gd, gs, 1)
    assert lo == min(cd[0], cs[0]) and hi == max(cd[1], cs[1]) and (cs[1] - cs[0]) > (cd[1] - cd[0])


def test_verdict_labels_are_only_the_three_and_gates_hold():
    base = dict(n=300, sessions=120, ci95=[0.05, 0.2], q_abs=0.01, mean_by_half=[0.1, 0.12], lift_ci95=[0.1, 0.3], q_lift=0.01, lift_by_half=[0.2, 0.1],
                lift_adr_units_ci95=[0.05, 0.2])
    assert W.verdict(base) == "PROFITABLE AFTER COSTS"
    assert W.verdict({**base, "mean_by_half": [0.1, -0.01]}) == "LIFT ONLY"
    assert W.verdict({**base, "ci95": [-0.02, 0.2]}) == "LIFT ONLY"
    assert W.verdict({**base, "q_abs": 0.4, "q_lift": 0.4}) == "NO EDGE SEEN"
    assert W.verdict({**base, "ci95": [-0.02, 0.2], "lift_adr_units_ci95": [-0.01, 0.2]}) == "NO EDGE SEEN"
    assert W.verdict({**base, "n": 60}) == "NO EDGE SEEN"
    assert W.verdict({"n": 400, "sessions": 100}) == "NO EDGE SEEN"


def test_partial_pooling_shrinks_the_noisy_small_cell_toward_the_parent():
    def blk(mean, lo, hi):
        return dict(mean=mean, ci95=[lo, hi], lift=mean, lift_ci95=[lo, hi])
    cells = {"tt|X4|ALL=all": blk(0.0, -0.1, 0.1)}
    for ax, lv in ((a, l) for a in W.AXES for l in W.AXIS_LEVELS[a]):
        cells[f"tt|X4|{ax}={lv}"] = blk(0.0, -0.1, 0.1)
    cells["tt|X4|chop=CHOP"] = blk(0.9, -1.1, 2.9)                    # huge, very noisy
    cells["tt|X4|chop=MIXED"] = blk(0.01, -0.05, 0.07)
    cells["tt|X4|chop=TRENDING"] = blk(-0.02, -0.08, 0.04)
    W.partial_pool(cells, W.AXIS_LEVELS)
    assert abs(cells["tt|X4|chop=CHOP"]["shrunk_mean"]) < 0.9 * 0.5
    assert abs(cells["tt|X4|chop=MIXED"]["shrunk_mean"] - 0.0) < 0.05


def test_axis_labels_cover_every_axis():
    n = 6
    ev = dict(t=np.arange(n), chop=np.array(["CHOP"] * n, dtype=object), stretch=np.linspace(-2, 0, n), rs63=np.array([10, 60, 85, np.nan, 90, 50.0]),
              regime=np.array(["NORMAL"] * n, dtype=object), tier=np.array([0, 1, 2, 0, 1, 2]), theme_ft=np.array([10, 50, 90, np.nan, 20, 80.0]),
              auction=np.array([True, False] * 3), tgt=np.array([np.nan, 100.0] * 3))
    cuts = W.tercile_cuts(ev)
    lab = W.axis_labels(ev, cuts)
    assert set(lab) == set(W.AXES)
    for ax in W.AXES:
        assert set(lab[ax]) <= set(W.AXIS_LEVELS[ax]), ax
    assert list(lab["rs"]) == ["<50", "50-80", ">=80", "NA", ">=80", "50-80"]
    assert list(lab["ceiling"]) == ["not_applicable", "applicable"] * 3


def test_end_to_end_on_a_synthetic_panel_has_consistent_fill_ordering():
    D = synth(T=300, N=80, seed=12)
    nt = np.ones(80, dtype=bool)
    F = W.build_features(D, nt)
    tt, jj = W.signal_events(F, 150)
    keep = (tt <= 300 - 1 - W.MAX_HOLD) & ~F["fwd10"][tt, jj]
    tt, jj = tt[keep], jj[keep]
    g = W.event_geometry(D, F, tt, jj)
    bs = W.gather_bars(D, F, tt, jj, W.MAX_HOLD)
    fr = {f: W.run_sim_set(D, F, tt, jj, g["L"], g["stop"], np.full(len(tt), np.nan), g["adr_rs"], f, "X4", bars=bs)["filled"].sum() for f in W.FILLS}
    assert fr["touch"] >= fr["tt"] >= fr["tt05"] and fr["touch"] > 0
