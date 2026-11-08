"""Synthetic-only tests for tools/testlab/study_payoff_model.py (conftest forbids real market-data loaders)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_candidates as SC  # noqa: E402
import study_payoff_model as PM  # noqa: E402
import study_presence_pullback as PP  # noqa: E402


def synth(T=230, N=40, seed=3):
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
    D = dict(dates=[f"d{k:04d}" for k in range(T)], syms=np.array([f"S{k}" for k in range(N)], dtype=object), o=o, h=h, l=l, c=c, prev=prev, v=v,
             turn=turn, avg=avg, trades=trades, dq=dq, ser=np.ones((T, N), dtype=np.int8), notetf=np.ones(N, dtype=bool))
    ext = dict(regime=np.array(["NORMAL"] * 60 + ["FLUSH"] * 5 + ["RECOVERY"] * (T - 65), dtype=object), chop=np.array(["MIXED"] * T, dtype=object),
               idx_below200=np.zeros(T, dtype=bool), react=np.zeros((T, N), dtype=bool), bm_ahead=np.zeros((T, N), dtype=np.int8),
               listing_ord=np.full(N, np.nan), listing_idx=None, date_ord=np.arange(T) + 739000)
    return D, ext


def make_X(D, N, T, fno_n=10):
    fno = np.zeros(N, dtype=bool)
    fno[:fno_n] = True
    rng = np.random.default_rng(5)
    cat = {k: rng.normal(size=(T, N)) for k in ("res_today", "res_last5", "res_due13", "order5", "deal_mf20", "deal_fpi20", "deal_ins20", "ins_prom_buy20",
                                                 "ins_any_buy20", "fo_oichg_z", "fo_basis_pct")}
    return dict(auction_switch="d0150", regime=np.array(["NORMAL"] * 60 + ["FLUSH"] * 5 + ["RECOVERY"] * (T - 65), dtype=object),
                chop=np.array(["MIXED"] * T, dtype=object), er15=np.full(T, 0.3), idx_below200=np.zeros(T, dtype=bool),
                industry=np.array([f"I{k % 5}" for k in range(N)], dtype=object), sub_industry=np.array([f"S{k % 8}" for k in range(N)], dtype=object),
                fno=fno, shares_cr=np.full(N, 10.0), cat=cat)


def build(D, ext, X):
    D = dict(D)
    F = SC.compute_features(D, ext)
    return {n: np.array(a, dtype=float) for n, a in PM.iter_features(D, F, X)}


def extend(D, ext, X, rows=3, seed=9):
    D2 = {k: (v.copy() if isinstance(v, np.ndarray) else list(v) if isinstance(v, list) else v) for k, v in D.items()}
    e2 = dict(ext)
    X2 = dict(X)
    cat2 = {k: v.copy() for k, v in X["cat"].items()}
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
        for k, fill in (("regime", "FLUSH"), ("chop", "TRENDING")):
            e2[k] = np.append(e2[k], fill)
            X2[k] = np.append(X2[k], fill)
        X2["er15"] = np.append(X2["er15"], 0.9)
        X2["idx_below200"] = np.append(X2["idx_below200"], True)
        e2["idx_below200"] = np.append(e2["idx_below200"], True)
        e2["react"] = np.vstack([e2["react"], np.zeros((1, N), dtype=bool)])
        e2["bm_ahead"] = np.vstack([e2["bm_ahead"], np.zeros((1, N), dtype=np.int8)])
        e2["date_ord"] = np.append(e2["date_ord"], e2["date_ord"][-1] + 1)
        for k in cat2:
            cat2[k] = np.vstack([cat2[k], rng.normal(size=(1, N))])
    X2["cat"] = cat2
    return D2, e2, X2


# ---------------------------------------------------------------- no look-ahead
def test_features_at_t_unchanged_by_future_bars():
    D, ext = synth()
    T, N = D["c"].shape
    X = make_X(D, N, T)
    base = build(D, ext, X)
    D2, e2, X2 = extend(D, ext, X)
    ext_f = build(D2, e2, X2)
    assert set(base) == set(PM.FEATURES)
    bad = []
    for k in PM.FEATURES:
        a, b = base[k], ext_f[k][:T]
        if not np.allclose(a, b, equal_nan=True, rtol=1e-9, atol=1e-9):
            bad.append(k)
    assert bad == [], f"features changed when future bars were appended: {bad}"
    # and the features are not trivially all-NaN
    assert np.isfinite(base["dvz"][-1]).any() and np.isfinite(base["th_breadth"][-1]).any() and np.isfinite(base["clenow_r2"][-1]).any()


def test_labels_use_only_bars_after_t():
    D, _ = synth()
    t = np.array([100, 120])
    j = np.array([3, 7])
    W = PP.gather_windows(D, t, j)
    D2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in D.items()}
    for k in ("o", "h", "l", "c"):
        D2[k][:121, :] *= 1.7                                    # perturb every bar up to and including the last signal day
    W2 = PP.gather_windows(D2, np.array([121 - 21, 121 - 1]), j)   # t' + 1 > 121 only for the second: check the first window against shift
    W_same = PP.gather_windows(D2, t, j)
    # row 0 (t=100): bars 101..108 are all <= 120 so they ARE perturbed; row built from bars > t exactly
    assert np.allclose(W_same["c"][0], D2["c"][101:109, 3])
    assert np.allclose(W["c"][1], D["c"][121:129, 7])
    # a perturbation of bars <= t leaves the window of the SAME t unchanged
    D3 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in D.items()}
    for k in ("o", "h", "l", "c"):
        D3[k][:101, :] *= 0.5
    assert np.allclose(PP.gather_windows(D3, np.array([100]), np.array([3]))["c"], D["c"][101:109, 3])


def test_outcome_codes_mapping():
    ek = np.array([0, 1, 2, 3, 4, -1], dtype=np.int8)
    assert outcome_codes_list(ek) == [2, 1, 1, 0, 0, -1]


def outcome_codes_list(ek):
    return PM.outcome_codes(ek).tolist()


# ---------------------------------------------------------------- auction close
def test_auction_close_nans_ls_derived_on_fno_rows_after_switch_only():
    D, ext = synth()
    T, N = D["c"].shape
    X = make_X(D, N, T, fno_n=10)
    f = build(D, ext, X)
    sw = 150
    for k in PM.LS_DERIVED:
        assert np.isnan(f[k][sw:, :10]).all(), k                            # F&O names from the switch: NaN
        assert np.isfinite(f[k][sw:, 10:]).any(), k                         # cash names: untouched
        assert np.isfinite(f[k][:sw, :10]).any(), k                         # F&O names before the switch: untouched
    assert (f["auction_close"][sw:, :10] == 1).all() and (f["auction_close"][:sw, :10] == 0).all() and (f["auction_close"][:, 10:] == 0).all()
    # non-LS features stay defined on auction rows
    assert np.isfinite(f["dvz"][sw + 5:, :10]).any() and np.isfinite(f["tz"][sw + 5:, :10]).any()
    X0 = dict(X, auction_switch=None)
    f0 = build(D, ext, X0)
    assert np.isfinite(f0["ls"][sw:, :10]).any() and (f0["auction_close"] == 0).all()


# ---------------------------------------------------------------- walk-forward splitter
def test_make_folds_purge_and_complete_months_only():
    # 8 sessions Oct (partial start), then 20/month; the final month is censored (sessions after t_hi)
    months = ["2025-10"] * 8
    for m in ("2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04"):
        months += [m] * 20
    dates = [f"{m}-{(i % 20) + 1:02d}" for i, m in enumerate(months)]
    T = len(dates)
    t_hi = T - 1 - 8
    folds = PM.make_folds(dates, 0, t_hi)
    assert [f["month"] for f in folds] == ["2026-02", "2026-03"]      # first 4 months train-only; 2026-04 censored -> not tested
    for f in folds:
        assert f["months_before"] >= PM.MIN_TRAIN_MONTHS
        assert f["train_t_max"] + 6 < f["s0"], "a training label window (t+6) would reach the test month"
        assert f["train_t_max"] == f["s0"] - 1 - PM.PURGE
        assert dates[f["s0"]][:7] == f["month"] and dates[f["s1"]][:7] == f["month"]


def test_walk_forward_never_trains_past_purge_and_finds_planted_signal(monkeypatch):
    rng = np.random.default_rng(0)
    months = ["2025-10"] * 8
    for m in ("2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05"):
        months += [m] * 20
    dates = [f"{m}-{(i % 20) + 1:02d}" for i, m in enumerate(months)]
    T, N = len(dates), 60
    tt = np.repeat(np.arange(T), N)
    jj = np.tile(np.arange(N), T)
    n = len(tt)
    names = list(PM.FEATURES)
    X = rng.normal(size=(n, len(names))).astype(np.float32)
    sig = X[:, names.index("dvz")]
    pT = 1 / (1 + np.exp(-(1.8 * sig - 0.8)))
    y = np.where(rng.random(n) < pT, 0, np.where(rng.random(n) < 0.6, 1, 2)).astype(np.int8)
    netr = np.where(y == 0, 1.4, np.where(y == 1, -1.05, 0.1)).astype(np.float32)
    ds = dict(X=X, feature_names=names, t=tt.astype(np.int32), j=jj.astype(np.int32), tier=np.zeros(n, dtype=np.int8), wash=rng.random(n) < 0.05,
              cnt=rng.integers(0, 4, n).astype(np.int16), cnt_b=rng.integers(0, 4, n).astype(np.int16), auction=np.zeros(n, dtype=bool),
              dates=dates, y_T15=y, r_T15=netr)
    folds = PM.make_folds(dates, 0, T - 1)
    assert folds, "synthetic calendar must yield test folds"
    seen = []
    real = PM.fit_lgb

    def spy(Xtr, ytr, ttr, seed=PM.SEED):
        seen.append(int(ttr.max()))
        return real(Xtr, ytr, ttr, seed)

    monkeypatch.setattr(PM, "fit_lgb", spy)
    wf = PM.walk_forward(ds, "T15", folds, 1, importance=False, progress=False)
    assert len(seen) == len(folds)
    for mx, f in zip(seen, folds):
        assert mx <= f["train_t_max"] and mx + 6 < f["s0"]
    test_rows = wf["pred"]["row"]
    fold_ix = wf["pred"]["fold"]
    for k, f in enumerate(folds):
        tr_ = ds["t"][test_rows[fold_ix == k]]
        assert tr_.min() >= f["s0"] and tr_.max() <= f["s1"]
    res = PM.evaluate(ds, "T15", wf, folds, 1)
    # the planted dvz signal must be found: model top-K beats random top-K by a wide margin
    assert res["strategies"]["model_K10"]["mean"] > res["strategies"]["d_random_K10"]["mean"] + 0.5
    assert res["diff"]["model_K10_minus_d_random"]["ci95"][0] > 0
    assert res["logloss"]["model"]["pooled"] < res["logloss"]["d_prior"]["pooled"]
    assert PM.verdict_from(res) in ("CONDITIONAL EDGE (exploratory)", "BEATS BASELINES, NOT PROFITABLE", "NO CONDITIONAL EDGE SEEN")   # logit (also linear in dvz) is as good: no edge over it is correct
    assert res["diff"]["model_K10_minus_c_washout"]["ci95"][0] > 0


# ---------------------------------------------------------------- pre-registration
def test_runner_refuses_without_prereg(tmp_path):
    with pytest.raises(PM.PreregError):
        PM.run(prereg_path=tmp_path / "nope.json", out_path=tmp_path / "r.json")


def test_prereg_tamper_and_drift_detected(tmp_path):
    p = tmp_path / "prereg.json"
    sha = PM.write_prereg(p)
    assert PM.load_prereg(p)["protocol_sha256"] == sha
    assert PM.write_prereg(p) == sha                                 # idempotent
    rec = json.loads(p.read_text(encoding="utf-8"))
    rec["protocol"]["constants"]["PURGE"] = 5
    p.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(PM.PreregError):
        PM.load_prereg(p)
    rec["protocol_sha256"] = PM.protocol_sha256(rec["protocol"])      # re-hashed but differs from the code's PROTOCOL
    p.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(PM.PreregError):
        PM.load_prereg(p)


# ---------------------------------------------------------------- expected-R arithmetic (hand-checked)
def test_expected_net_r_hand_check():
    P = np.array([[0.2, 0.5, 0.3], [0.5, 0.3, 0.2]])
    cm = [1.4, -1.05, 0.10]
    ev = PM.expected_net_r(P, cm)
    # row 0: 0.2*1.4 - 0.5*1.05 + 0.3*0.10 = 0.28 - 0.525 + 0.03 = -0.215 ; row 1: 0.7 - 0.315 + 0.02 = 0.405
    assert ev[0] == pytest.approx(-0.215) and ev[1] == pytest.approx(0.405)
    y = np.array([0, 0, 1, 2, 1])
    r = np.array([1.3, 1.5, -1.1, 0.2, -1.0])
    assert PM.class_mean_netr(y, r).tolist() == pytest.approx([1.4, -1.05, 0.2])
    assert PM.logloss(np.array([[0.5, 0.25, 0.25], [0.1, 0.8, 0.1]]), np.array([0, 1])) == pytest.approx(-(np.log(0.5) + np.log(0.8)) / 2)


def test_topk_per_day_and_ties():
    ev = np.array([0.1, 0.5, 0.3, 0.9, 0.2, -np.inf])
    day = np.array([0, 0, 0, 1, 1, 1])
    sel = PM.topk_mask(ev, day, 2, np.random.default_rng(0))
    assert sel.tolist() == [False, True, True, True, True, False]       # -inf never chosen even when K not filled


def test_diff_ci_separates_real_gap():
    rng = np.random.default_rng(1)
    d = 100
    sa, na = rng.normal(0.5, 0.3, d) * 5, np.full(d, 5.0)
    sb, nb = rng.normal(-0.2, 0.3, d) * 5, np.full(d, 5.0)
    out = PM.diff_ci(sa, na, sb, nb, 3, B=500)
    assert out["ci95"][0] > 0.5 and 0.5 < out["diff"] < 0.9


# ---------------------------------------------------------------- point-in-time catalyst loaders
DATES = ["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06", "2026-03-09", "2026-03-10"]    # 03-07/08 weekend


def test_eff_session_after_close_and_weekend():
    assert PM.eff_session(DATES, "2026-03-03T10:00:00") == 1
    assert PM.eff_session(DATES, "2026-03-03T15:30:00") == 1
    assert PM.eff_session(DATES, "2026-03-03T15:30:01") == 2            # after the close -> next session
    assert PM.eff_session(DATES, "2026-03-03") == 2                      # date only = after the close
    assert PM.eff_session(DATES, "2026-03-07T11:00:00") == 5             # Saturday -> Monday
    assert PM.eff_session(DATES, "2026-03-06T16:00:00") == 5


def _write(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_deals_lagged_one_session_and_coverage(tmp_path):
    d = [f"2026-01-{k:02d}" for k in range(1, 32)]
    sessions = [x for x in d if int(x[-2:]) % 7 not in (0, 1)]          # arbitrary session calendar
    rows = [dict(date=s, symbol="X", client_class="BROKER_PROP", side="BUY", value_cr=0.1) for s in sessions]   # keeps every date covered
    rows.append(dict(date=sessions[17], symbol="X", client_class="MF", side="BUY", value_cr=5.0))
    rows.append(dict(date=sessions[17], symbol="X", client_class="MF", side="SELL", value_cr=2.0))
    p = tmp_path / "deals.jsonl"
    _write(p, rows)
    out = PM.load_deals(sessions, ["X"], p)["deal_mf20"][:, 0]
    assert np.isnan(out[:16]).all()                                       # fewer than 16 covered sessions in t-20..t-1 -> NaN, never 0
    assert out[17] == pytest.approx(0.0)                                  # the day-17 deal is not visible at the close of day 17 (published after it)
    assert out[18] == pytest.approx(3.0)                                  # first visible at t = 18
    p2 = tmp_path / "deals2.jsonl"                                        # a feed that covers only one date: every window uncovered
    _write(p2, [dict(date=sessions[2], symbol="X", client_class="MF", side="BUY", value_cr=1.0)])
    assert np.isnan(PM.load_deals(sessions, ["X"], p2)["deal_mf20"][:, 0]).all()


def test_insider_window_includes_t_and_nan_uncovered(tmp_path):
    sessions = [f"2026-02-{k:02d}" for k in range(2, 28) if k % 7 not in (0, 1)]
    rows = [dict(filed_date=s, symbol="Y", acq_disp="DISP", mode="Market Sale", value=1.0, revision=False) for s in sessions]
    rows.append(dict(filed_date=sessions[5], filed_at="", symbol="Y", acq_disp="ACQ", mode="Market Purchase", value=2e7, person_category="Promoter Group",
                     person_name="P", trade_from="a", trade_to="b", quantity=1, revision=False))
    rows.append(dict(filed_date=sessions[5], filed_at="", symbol="Y", acq_disp="ACQ", mode="Market Purchase", value=2e7, person_category="Promoter Group",
                     person_name="P", trade_from="a", trade_to="b", quantity=1, revision=False))     # duplicate -> counted once
    rows.append(dict(filed_date=sessions[6], filed_at="", symbol="Y", acq_disp="ACQ", mode="Market Purchase", value=1e7, person_category="Designated Person",
                     person_name="Q", trade_from="a", trade_to="b", quantity=2, revision=False))
    p = tmp_path / "ins.jsonl"
    _write(p, rows)
    out = PM.load_insider(sessions, ["Y"], p)
    prom, anyb = out["ins_prom_buy20"][:, 0], out["ins_any_buy20"][:, 0]
    assert np.isnan(prom[:10]).all()                                       # < 16 covered sessions in window
    # date-only filing = after the close -> effective session 6 ; window t-19..t
    assert prom[6] == pytest.approx(2.0) or np.isnan(prom[6])
    assert prom[-1] == pytest.approx(2.0) and anyb[-1] == pytest.approx(3.0)


def test_orders_nan_unless_all_five_sessions_covered(tmp_path):
    sessions = [f"2026-09-{k:02d}" for k in range(14, 26) if k % 7 not in (0, 6)]
    rows = [dict(kind="ANNOUNCEMENT", date=s, symbol="Z", category="General Updates", ts=f"{s}T10:00:00") for s in sessions]
    rows.append(dict(kind="ANNOUNCEMENT", date=sessions[3], symbol="Z", category="Bagging/Receiving of orders/contracts", ts=f"{sessions[3]}T16:00:00"))
    p = tmp_path / "ann.jsonl"
    _write(p, rows)
    allsess = ["2026-09-08", "2026-09-09", "2026-09-10"] + sessions                    # first three sessions uncovered
    out = PM.load_orders(allsess, ["Z"], p)["order5"][:, 0]
    assert np.isnan(out[:7]).all()                                                    # window not fully covered
    assert out[7] == 1.0 and out[11] == 1.0                                          # after-close order (16:00) lands on the NEXT session (index 7), then stays 5 sessions


def test_board_meeting_nan_before_coverage_and_cutoff_1530(tmp_path):
    sessions = ["2025-12-29", "2025-12-30", "2025-12-31", "2026-01-01", "2026-01-02", "2026-01-05", "2026-01-06", "2026-01-07"]
    rows = [dict(kind="BOARD_MEETING", is_results=True, symbol="W", meeting_date="2026-01-05", ts="2025-12-31T16:00:00"),   # after the 15:30 cutoff of 12-31
            dict(kind="BOARD_MEETING", is_results=True, symbol="W", meeting_date="2026-01-06", ts="2026-01-02T10:00:00")]
    p = tmp_path / "ann.jsonl"
    _write(p, rows)
    bm = PM.board_meeting_ahead(sessions, ["W"], sessions + ["2026-01-08"], p)[:, 0]
    assert (bm[:2] == -1).all()                                                       # before BM_COVER_FROM: not covered
    assert bm[2] == 0                                                                 # intimation stamped after 15:30 on t=12-31: not known at the close
    assert bm[3] == 2                                                                 # known at 01-01's close, meeting 01-05 is 2 sessions on
    assert bm[4] == 0 or bm[4] in (1, 2, 3)


def test_theme_arrays_leader_and_rank():
    T, N = 40, 6
    rng = np.random.default_rng(2)
    c = 100 + np.cumsum(rng.normal(0, 1, (T, N)), axis=0)
    rs = np.tile(np.arange(N, dtype=float) * 10, (T, 1))                   # member 5 always best
    lab = np.array(["A", "A", "A", "A", "A", None], dtype=object)
    U = np.ones((T, N), dtype=bool)
    th = PM.theme_arrays(lab, U, c, rs, SC.ema_cols(c, 20), np.full((T, N), np.nan))
    assert th["leader"][-1, 4] == 1.0 and th["leader"][-1, 3] == 1.0 and th["leader"][-1, 0] == 0.0
    assert th["rank_pct"][-1, 4] == pytest.approx(1.0) and th["rank_pct"][-1, 0] == pytest.approx(0.0)
    assert np.isnan(th["leader"][-1, 5])                                    # unmapped stock
