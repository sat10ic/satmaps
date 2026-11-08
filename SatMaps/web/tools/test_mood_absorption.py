"""DATA_POLY_LAYER_2 (2026-11-08): mood duration (transitions), absorption, vol and stop_trust blocks in market_state.json.
Every block is as-of: the value at session t must not change when later sessions are appended."""
import json
import os
import random
import shutil
import tempfile

import pytest

import regime_dynamics as RD
import market_state as M

ROUTERS = ("EXPANDING", "CHOPPY")
PHASES = ("FLUSH", "BOUNCE", "FAILED_RALLY", "ROTATION", "TREND")


def _sessions(n, start_day=1):
    import datetime as dt
    d0 = dt.date(2020, 1, 1)
    return [(d0 + dt.timedelta(days=start_day - 1 + i)).isoformat() for i in range(n)]


def _history(path, sessions, states):
    with open(path, "w", encoding="utf-8") as fh:
        for s, st in zip(sessions, states):
            if st is None:
                row = {"session": s, "router": None, "phase": None}
            else:
                r, p = st.split("|")
                row = {"session": s, "router": r, "phase": p}
            fh.write(json.dumps(row) + "\n")


@pytest.fixture
def tmpdir_():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d, ignore_errors=True)


def _seq(n, seed=7):
    rnd = random.Random(seed)
    labels = [f"{r}|{p}" for r in ROUTERS for p in PHASES]
    out, cur = [], rnd.choice(labels)
    for _ in range(n):
        if rnd.random() < 0.5:
            cur = rnd.choice(labels)
        out.append(cur)
    return out


def test_transitions_null_with_reason_below_ten_runs(tmpdir_):
    sess = _sessions(30)
    states = ["EXPANDING|TREND"] * 25 + ["CHOPPY|BOUNCE"] * 5   # one completed run of EXPANDING|TREND, current run is CHOPPY|BOUNCE
    hp = os.path.join(tmpdir_, "h.jsonl")
    _history(hp, sess, states)
    r = RD.transitions_at(sess[-1], history_path=hp, snap_dir=tmpdir_)
    assert r["state"] == "CHOPPY|BOUNCE"
    assert r["p_holds"] is None and r["median_run_sessions"] is None
    assert "fewer than 10" in r["not_covered"]


def test_transitions_values_when_enough_runs(tmpdir_):
    sess = _sessions(400)
    states = _seq(400)
    hp = os.path.join(tmpdir_, "h.jsonl")
    _history(hp, sess, states)
    r = RD.transitions_at(sess[-1], history_path=hp, snap_dir=tmpdir_)
    assert r["state"] == states[-1]
    assert r["n_runs"] >= RD.MOOD_MIN_RUNS
    assert set(r["p_holds"].keys()) == {"5", "10", "20"}
    for v in r["p_holds"].values():
        assert v is None or 0.0 <= v <= 1.0
    assert r["median_run_sessions"] is not None


def test_transitions_asof_unchanged_by_later_sessions(tmpdir_):
    sess = _sessions(400)
    states = _seq(400, seed=11)
    t = 300
    hp_short = os.path.join(tmpdir_, "short.jsonl")
    hp_long = os.path.join(tmpdir_, "long.jsonl")
    _history(hp_short, sess[:t + 1], states[:t + 1])
    _history(hp_long, sess, states)
    a = RD.transitions_at(sess[t], history_path=hp_short, snap_dir=tmpdir_)
    b = RD.transitions_at(sess[t], history_path=hp_long, snap_dir=tmpdir_)
    assert a == b


def test_transitions_fills_gap_from_snapshots_after_history(tmpdir_):
    sess = _sessions(60)
    states = ["EXPANDING|TREND"] * 60
    hp = os.path.join(tmpdir_, "h.jsonl")
    _history(hp, sess[:-2], states[:-2])            # history ends two sessions before the target
    snap = os.path.join(tmpdir_, "snap")
    os.makedirs(snap)
    target = sess[-1]
    with open(os.path.join(snap, f"{sess[-2]}.json"), "w", encoding="utf-8") as fh:
        json.dump({"router": {"state": {"value": "CHOPPY"}}, "phase": {"value": "FLUSH"}}, fh)
    with open(os.path.join(snap, f"{target}.json"), "w", encoding="utf-8") as fh:
        json.dump({"router": {"state": {"value": "CHOPPY"}}, "phase": {"value": "BOUNCE"}}, fh)
    r = RD.transitions_at(target, history_path=hp, snap_dir=snap)
    assert r["state"] == "CHOPPY|BOUNCE" and r["asof"] == target


def test_absorption_labels_and_asof(tmpdir_):
    sess = _sessions(60)
    pca = os.path.join(tmpdir_, "pca.jsonl")
    pc1 = [0.20 + 0.001 * i for i in range(60)]     # rising
    pc1[-1] = 0.60                                    # last session: above the fixed 55% cut
    with open(pca, "w", encoding="utf-8") as fh:
        for s, v in zip(sess, pc1):
            fh.write(json.dumps({"session": s, "pc1_share": v, "mean_pairwise_20d": 0.2, "reason": None}) + "\n")
    r = RD.absorption_at(sess[-1], pca_path=pca)
    assert r["fixed_bucket_label"] == "SYSTEMIC_LOCK"
    assert r["tercile_label"] == "high"
    assert r["n_history"] == 60
    # as-of: value at session 40 is identical with or without the rows after it
    short = os.path.join(tmpdir_, "short.jsonl")
    with open(short, "w", encoding="utf-8") as fh:
        for s, v in list(zip(sess, pc1))[:41]:
            fh.write(json.dumps({"session": s, "pc1_share": v, "mean_pairwise_20d": 0.2, "reason": None}) + "\n")
    assert RD.absorption_at(sess[40], pca_path=pca) == RD.absorption_at(sess[40], pca_path=short)


def test_absorption_null_with_reason_when_pc1_missing(tmpdir_):
    sess = _sessions(3)
    pca = os.path.join(tmpdir_, "pca.jsonl")
    with open(pca, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"session": sess[-1], "pc1_share": None, "reason": "fewer than 30 liquid names"}) + "\n")
    r = RD.absorption_at(sess[-1], pca_path=pca)
    assert r["pc1_share_20d"] is None and "fewer than 30" in r["not_covered"]


def test_vol_and_stop_trust_are_null_with_reasons():
    out = M.mood_blocks("2026-11-03")
    assert out["vol"]["garch_qml_vol_pct_rank"] is None and "not built as-of" in out["vol"]["not_covered"]
    assert out["stop_trust"]["band_active"] is None and out["stop_trust"]["not_covered"]
    assert set(out) == {"transitions", "absorption", "vol", "stop_trust"}


def test_sync_registry_p2_adds_untested_entries(tmpdir_):
    import registry as REG
    dst = os.path.join(tmpdir_, "feature_registry.json")
    shutil.copy(REG.PATH, dst)
    doc = json.load(open(dst, encoding="utf-8"))
    ours = {x[0] for x in RD.P2_REGISTRY}
    doc["features"] = [f for f in doc["features"] if f.get("id") not in ours]
    json.dump(doc, open(dst, "w", encoding="utf-8"))
    added = RD.sync_registry_p2(dst)
    assert set(added) == ours
    byid = {f["id"]: f for f in json.load(open(dst, encoding="utf-8"))["features"]}
    for fid in added:
        assert byid[fid]["status"] == "UNTESTED" and byid[fid]["fit_hook"] is None and byid[fid]["source"]
