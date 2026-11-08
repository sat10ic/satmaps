"""Synthetic-only tests for tools/testlab/study_router_repl.py (conftest forbids real market-data loaders)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_router_repl as R  # noqa: E402


@pytest.fixture(autouse=True)
def small_boot(monkeypatch):
    monkeypatch.setattr(R, "BOOT", 400)


# ------------------------------------------------------------------ pre-registration
def test_prereg_roundtrip_and_refusals(tmp_path):
    p = tmp_path / "prereg.json"
    with pytest.raises(R.PreregError):
        R.load_prereg(p)
    sha = R.write_prereg(p)
    rec = R.load_prereg(p)
    assert rec["protocol_sha256"] == sha and rec["file_sha256"]
    assert R.write_prereg(p) == sha                       # idempotent for an identical protocol
    bad = json.loads(p.read_text(encoding="utf-8"))
    bad["protocol"]["constants"]["BOOT"] = 5
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(R.PreregError):
        R.load_prereg(p)


def test_runner_refuses_without_prereg_before_loading_anything(tmp_path):
    with pytest.raises(R.PreregError):
        R.run(prereg_path=tmp_path / "nope.json", out_path=tmp_path / "r.json", cache_dir=tmp_path / "c", progress=False)
    assert not (tmp_path / "c").exists() and not (tmp_path / "r.json").exists()


def test_protocol_rules():
    proto = R.build_protocol()
    assert R.PURGE >= 10 and proto["constants"]["PURGE"] >= 10
    assert proto["claim1"]["verdict_rules"].keys() == {"NOT REPRODUCED", "REAL EDGE", "ABSTENTION ONLY"}
    assert {"INCONCLUSIVE", "ARTIFACT OF IMPORTANCE METHOD"} <= set(proto["claim2"]["verdict_rules"])
    blob = json.dumps({k: v for k, v in proto.items() if k != "forbidden_word"})
    assert "PROVEN" not in blob
    assert proto["frozen_inputs"]["study_polymorphic_ai.py"] and proto["gemini_reference"]["delta"] == 0.1002


def test_purge_below_ten_is_refused():
    with pytest.raises(ValueError):
        R.make_blocks(np.arange(300), 100, 200, 20, purge=9)
    b = R.make_blocks(np.arange(300), 100, 200, 20, purge=10)
    assert all(x["train_t_max"] == x["s0"] - 11 for x in b) and b[0]["s0"] == 100 and b[-1]["s1"] == 200


# ------------------------------------------------------------------ statistics
def test_two_way_ratio_and_halves():
    rng = np.random.default_rng(1)
    n = 3000
    t = rng.integers(0, 100, n)
    j = rng.integers(0, 300, n)
    x = rng.normal(0.2, 1.0, n)
    r = R.two_way_mean(x, t, j)
    assert abs(r["mean"] - x.mean()) < 1e-3 and r["ci95"][0] < 0.2 < r["ci95"][1] + 0.05
    d = R.two_way_ratio(x, np.ones(n), t, j, num_b=x * 0.0, den_b=np.ones(n))
    assert abs(d["mean"] - x.mean()) < 1e-3
    h = R.half_means(x, t)
    assert len(h) == 2 and None not in h


# ------------------------------------------------------------------ claim 1 decomposition
def make_actions(n=6000, seed=2):
    rng = np.random.default_rng(seed)
    fixed = rng.normal(-0.13, 1.0, n)
    S = np.zeros((n, 4))
    filled = np.zeros((n, 4), dtype=bool)
    S[:, R.I_E2X5] = fixed
    filled[:, R.I_E2X5] = True
    S[:, R.I_E2X6] = fixed + rng.normal(0, 0.3, n)
    filled[:, R.I_E2X6] = True
    for a, rate in ((R.I_E1, 0.4), (R.I_E3, 0.3)):
        f = rng.random(n) < rate
        filled[:, a] = f
        S[:, a] = np.where(f, 0.5 * fixed + rng.normal(0, 1.0, n), 0.0)
    return S, filled, fixed


def test_decomposition_identity_and_abstention_is_mechanical_for_random_router():
    S, filled, fixed = make_actions()
    n = len(fixed)
    rng = np.random.default_rng(5)
    chosen = rng.choice(4, size=n, p=[0.35, 0.15, 0.1, 0.4])             # features-blind router that mostly picks the thin-fill actions
    ser = R.decomposition_series(S, filled, chosen)
    assert np.allclose(ser["delta"], sum(ser["cat"].values()))
    t = rng.integers(0, 150, n)
    j = rng.integers(0, 400, n)
    out = R.decompose_router(S, filled, chosen, t, j, "R")
    assert out["identity_check"] < 1e-9
    assert out["delta_router_minus_fixed"]["mean"] > 0.05                  # looks like a lift: it trades less in a losing pool
    sk = out["skill_total"]
    assert abs(sk["mean"]) < 0.05 and sk["ci95"][0] <= 0 <= sk["ci95"][1]  # but no skill beyond the mechanical mix
    assert out["parts"]["abstention"]["actual"]["mean"] > 0
    assert 0.3 < out["share_unfilled_routed"] < 0.6
    assert out["abstention_detail"]["avoided_R_per_signal"] > 0


def test_informed_router_has_skill_and_wins_verdict_inputs():
    S, filled, fixed = make_actions()
    n = len(fixed)
    rng = np.random.default_rng(6)
    # oracle-ish: among the filled E2_X6 / E2_X5 pick the better one; skip (E1 unfilled) when fixed < 0
    chosen = np.where(S[:, R.I_E2X6] > S[:, R.I_E2X5], R.I_E2X6, R.I_E2X5)
    chosen = np.where((fixed < -0.5) & ~filled[:, R.I_E1], R.I_E1, chosen)
    t = rng.integers(0, 150, n)
    j = rng.integers(0, 400, n)
    out = R.decompose_router(S, filled, chosen, t, j, "R")
    assert out["skill_total"]["ci95"][0] > 0
    assert out["parts"]["per_trade_exit"]["skill"]["mean"] > 0
    base = R.baseline_table(S, filled, chosen, t, j)
    assert set(base) == {"always_E1_X5", "always_E2_X5", "always_E2_X6", "always_E3_X4", "skip_all"}
    assert base["skip_all"]["mean"]["mean"] == 0.0 and base["always_E2_X5"]["it_minus_E2_X5"]["mean"] == 0.0


def test_claim1_verdict_rules():
    def blk(mean, lo, hi, halves=None):
        d = dict(mean=mean, ci95=[lo, hi])
        if halves:
            d["halves"] = halves
        return d
    good = dict(rerun_delta=blk(0.1002, 0.04, 0.16), R=dict(skill_total=blk(0.05, 0.01, 0.09, [0.04, 0.06])), ADR=dict(skill_total=blk(0.03, 0.01, 0.05, [0.02, 0.04])),
                baselines_R={"a": dict(router_minus_it=blk(0.1, 0.02, 0.2)), "skip_all": dict(router_minus_it=blk(0.05, 0.01, 0.1))})
    assert R.claim1_verdict(good)["verdict"] == "REAL EDGE"
    nosk = dict(good, R=dict(skill_total=blk(0.0, -0.03, 0.03, [0.01, -0.01])))
    assert R.claim1_verdict(nosk)["verdict"] == "ABSTENTION ONLY"
    notbeat = dict(good, baselines_R={"skip_all": dict(router_minus_it=blk(-0.03, -0.06, 0.0))})
    assert R.claim1_verdict(notbeat)["verdict"] == "ABSTENTION ONLY"
    off = dict(good, rerun_delta=blk(0.03, 0.0, 0.06))
    assert R.claim1_verdict(off)["verdict"] == "NOT REPRODUCED"
    wide = dict(good, rerun_delta=blk(0.1002, -0.01, 0.2))
    assert R.claim1_verdict(wide)["verdict"] == "NOT REPRODUCED"


# ------------------------------------------------------------------ claim 2 harness
def test_permute_group_date_mode_keeps_date_vectors():
    rng = np.random.default_rng(0)
    date_ix = np.repeat(np.arange(10), 7)
    X = rng.normal(size=(70, 5)).astype(np.float32)
    X[:, [1, 2]] = X[np.repeat(np.arange(10) * 7, 7)][:, [1, 2]]          # make cols 1,2 constant within a date
    Xp = R.permute_group(X, [1, 2], date_ix, "date", np.random.default_rng(3))
    for d in range(10):
        blk = Xp[date_ix == d][:, [1, 2]]
        assert np.allclose(blk, blk[0])                                    # still constant within a date
    assert np.array_equal(Xp[:, [0, 3, 4]], X[:, [0, 3, 4]])
    assert not np.array_equal(Xp[:, [1, 2]], X[:, [1, 2]])
    Xr = R.permute_group(X, [0], date_ix, "row", np.random.default_rng(3))
    assert sorted(Xr[:, 0]) == sorted(X[:, 0])


def test_topk_by_date():
    score = np.array([3.0, 1.0, 2.0, 9.0, 8.0, 7.0])
    r = np.array([1.0, 1.0, 1.0, 2.0, 2.0, 2.0])
    date_ix = np.array([0, 0, 0, 1, 1, 1])
    s, c = R.topk_by_date(score, r, date_ix, 2, 1, 2)
    assert list(c) == [2, 2] and list(s) == [2.0, 4.0]


def test_lag_placebo_is_date_level_shifted_copy():
    t = np.repeat(np.arange(20), 3)
    vals = {i: float(i) for i in range(20)}
    pl = R.lag_placebo(t, vals, 5)
    assert np.allclose(pl.reshape(20, 3)[:, 0], np.roll(np.arange(20, dtype=float), 5))
    assert np.allclose(pl.reshape(20, 3)[:, 0], pl.reshape(20, 3)[:, 2])
    ar = R.ar1_placebo(t, np.arange(20.0), 0.9, 1)
    assert np.allclose(ar.reshape(20, 3)[:, 0], ar.reshape(20, 3)[:, 1])


def synth_events(n_dates=170, per_date=25, seed=11):
    rng = np.random.default_rng(seed)
    t = np.repeat(np.arange(n_dates), per_date)
    n = len(t)
    breadth = np.cumsum(rng.normal(size=n_dates))[t]                       # market-wide, smooth, unrelated to outcomes
    signal = rng.normal(size=n)
    noise1, noise2 = rng.normal(size=n), rng.normal(size=n)
    y = 0.6 * signal + rng.normal(size=n) * 0.8
    X = np.column_stack([signal, noise1, noise2, breadth, breadth * 0.5 + rng.normal(size=n) * 0.0]).astype(np.float32)
    names = ["signal", "noise1", "noise2", "breadth_a", "breadth_b"]
    return X, names, y.astype(np.float32), t


def test_harness_flags_informative_group_not_unrelated_breadth():
    X, names, y, t = synth_events()
    blocks = R.make_blocks(t, 80, 169, 30, 10)
    params = dict(max_depth=3, num_leaves=7, min_child_samples=20, learning_rate=0.1, n_estimators=40)
    perm = {"breadth": dict(cols=["breadth_a", "breadth_b"], modes=["date", "row"], repeats=2), "signal": dict(cols=["signal"], modes=["row"], repeats=2),
            "null00": dict(cols=["noise1", "noise2"], modes=["row"], repeats=2)}
    abl = {"breadth": ["breadth_a", "breadth_b"], "signal": ["signal"]}
    plc = {"plc_lag": R.lag_placebo(t, {i: float(X[t == i][0, 3]) for i in range(170)}, 40)}
    H = R.run_harness(X, names, y, t, blocks, params, perm, abl, ["breadth_a"], plc, seed=3, n_jobs=1, progress=False, label="syn")
    tb = []
    for b in blocks:
        te = (t >= b["s0"]) & (t <= b["s1"])
        tb.append(t[te])
    out = R.summarize_harness(H, tb, perm, abl)
    sig = out["permutation"]["signal|row"]["delta_logloss"]
    assert sig["ci95"][0] > 0
    assert R.ci_lo(out["ablation"]["signal"]["logloss_without_minus_with"]) > 0
    bre = out["ablation"]["breadth"]["logloss_without_minus_with"]
    assert bre["mean"] < sig["mean"]
    assert out["permutation"]["breadth|date"]["delta_logloss"]["ci95"][0] < out["permutation"]["signal|row"]["delta_logloss"]["ci95"][0]
    assert out["n_features"] == 5 and out["placebo_augmented"]["real:breadth_a"]["of"] == 6
    assert R.null_percentile(out["permutation"], "signal", "row")["n_nulls"] == 1
    assert "PROVEN" not in json.dumps(out)


# ------------------------------------------------------------------ claim 2 axis + verdict
def test_axis_stats_high_minus_low():
    rng = np.random.default_rng(4)
    n_dates, per = 120, 20
    t = np.repeat(np.arange(n_dates), per)
    j = rng.integers(0, 500, len(t))
    level = np.sin(np.arange(n_dates) / 9.0)[t]
    terc = np.digitize(level, np.percentile(level, [33.3, 66.6]))
    r = rng.normal(-0.1, 1, len(t)) + 0.4 * (terc == 2)
    out = R.axis_stats(r, r * 0.8, t, j, terc, np.ones(len(t), dtype=bool), name="syn")
    sp = out["spread_high_minus_low"]["R"]
    assert sp["high_minus_low"] > 0.2 and sp["ci95_block_bootstrap"][0] > 0
    assert out["HIGH"]["mean_netR"]["mean"] > out["LOW"]["mean_netR"]["mean"]


def test_expanding_cuts_are_causal():
    s = np.concatenate([np.linspace(0, 1, 100), np.full(50, 5.0)])
    c1 = R.expanding_tercile_cuts(s, np.array([100]), min_hist=60)
    s2 = s.copy()
    s2[120:] = -50.0                                                        # change the future
    c2 = R.expanding_tercile_cuts(s2, np.array([100]), min_hist=60)
    assert c1[100] == c2[100]


def _sec(perm_lo, abl_lo, k5=0.01):
    return dict(permutation={"breadth_primary|date": dict(delta_logloss=dict(mean=0.001, ci95=[perm_lo, 0.01]))},
                ablation={"breadth_primary": dict(logloss_without_minus_with=dict(mean=0.001, ci95=[abl_lo, 0.01]), topK5_R_with_minus_without=dict(mean=k5, ci95=[-0.1, 0.1]))},
                split_importance_top15=[dict(feature=f) for f in R.G_BREADTH_PRIMARY[:3]] + [dict(feature=f"x{i}") for i in range(12)],
                axis=dict(spread_high_minus_low=dict(R=dict(high_minus_low=0.05, ci95_block_bootstrap=[-0.05, 0.15], halves=[0.04, 0.06]),
                                                     ADR=dict(high_minus_low=0.04, ci95_block_bootstrap=[-0.04, 0.12], halves=[0.03, 0.05]))))


def test_claim2_verdicts():
    G, P = _sec(-0.001, -0.001), _sec(-0.002, -0.001)
    assert R.claim2_verdict(G, P)["verdict"] == "ARTIFACT OF IMPORTANCE METHOD"
    G2 = _sec(-0.001, -0.001)
    G2["split_importance_top15"] = [dict(feature=f"x{i}") for i in range(15)]
    assert R.claim2_verdict(G2, P)["verdict"] == "INCONCLUSIVE"
    Gs, Ps = _sec(0.001, 0.001), _sec(0.001, 0.001)
    assert R.claim2_verdict(Gs, Ps)["verdict"] == "BREADTH MATTERS (as ranker feature)"
    Ga = _sec(-0.001, -0.001)
    Ga["axis"]["spread_high_minus_low"]["R"]["ci95_block_bootstrap"] = [0.02, 0.15]
    Ga["axis"]["spread_high_minus_low"]["ADR"]["ci95_block_bootstrap"] = [0.01, 0.12]
    assert R.claim2_verdict(Ga, P)["verdict"] == "BREADTH MATTERS (as axis)"
    Gb = _sec(0.001, 0.001)
    Gb["axis"] = Ga["axis"]
    assert R.claim2_verdict(Gb, Ps)["verdict"] == "BREADTH MATTERS (as axis / as ranker feature)"
    Gk = _sec(0.001, 0.001, k5=-0.05)                                       # log-loss helps but top-K gets worse: not RF
    assert R.claim2_verdict(Gk, Ps)["RF_G"] is False
