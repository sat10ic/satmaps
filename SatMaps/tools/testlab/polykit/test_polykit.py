"""Synthetic-only tests for PE_TESTKIT. No market data is read; the autouse guard in tools/testlab/conftest.py forbids the loaders."""
from __future__ import annotations

import dataclasses
import json

import numpy as np
import pytest

from tools.testlab.polykit import design as D
from tools.testlab.polykit import factors, hygiene, ops, run, sprints, stats, state, trials, universe, verdict
from tools.testlab.polykit.design import Spec


# ---------------------------------------------------------------- stats
def test_n_eff_hand_example():
    # x = [1, 1, -1, -1]: rho_1 = 0.25, L = floor(4^(1/3)) = 1, N_eff = 4 / (1 + 2 * 0.5 * 0.25) = 3.2
    assert stats.n_eff([1, 1, -1, -1]) == pytest.approx(3.2)


def test_n_eff_iid_close_to_n_and_blocks_shrink():
    rng = np.random.default_rng(1)
    iid = rng.choice([1.0, -1.0], size=3000)
    assert stats.n_eff(iid) / 3000 > 0.8
    blocks = np.repeat(np.tile([1.0, -1.0], 30), 50)          # 50-long win and loss runs
    assert stats.n_eff(blocks) / blocks.size < 0.3


def test_n_eff_constant_and_tiny():
    assert stats.n_eff([1, 1, 1, 1]) == 1.0
    assert stats.n_eff([1, -1]) == 2.0


def test_bh_q_hand_example_and_empty():
    q = stats.bh_q([0.01, 0.04, 0.03, 0.005])
    assert q == pytest.approx([0.02, 0.04, 0.04, 0.02])
    assert stats.bh_q([]) == []


def test_cluster_boot_needs_three_clusters():
    assert stats.cluster_boot([1.0, 2.0], ["a", "b"])[1] is None
    mean, lo, hi, p = stats.cluster_boot([1.0, 2.0, 3.0, 4.0], ["a", "b", "c", "d"], B=300)
    assert lo < mean < hi


def test_ols_nw_recovers_alpha():
    rng = np.random.default_rng(7)
    x = rng.normal(size=2000)
    y = 0.001 + 0.5 * x + rng.normal(scale=0.01, size=2000)
    X = np.column_stack([np.ones(2000), x])
    f = stats.ols_nw(y, X, lags=5)
    assert abs(f["coef"][0] - 0.001) < 3 * f["se"][0]
    assert f["coef"][1] == pytest.approx(0.5, abs=0.05)


def test_ops_are_causal():
    a = np.arange(1.0, 31.0).reshape(30, 1)
    base = ops.ema(a, 5)
    b = a.copy()
    b[20:] = 999.0
    assert np.allclose(ops.ema(b, 5)[:20], base[:20], equal_nan=True)
    with pytest.raises(ValueError):
        ops.shift(a, -1)


# ---------------------------------------------------------------- universe (as-of, no look-ahead)
def _panel(T=160, N=20, seed=3):
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(0, 1, size=(T, N)), axis=0) * 0.1 + 100
    close = np.abs(close) + 30
    prev = np.vstack([np.full((1, N), np.nan), close[:-1]])
    turn = rng.uniform(300, 1500, size=(T, N))
    return close, prev, turn


def test_universe_no_look_ahead():
    close, prev, turn = _panel()
    full, _ = universe.liquid_universe(turn, close, prev)
    t0 = 120
    trunc, _ = universe.liquid_universe(turn[:t0 + 1], close[:t0 + 1], prev[:t0 + 1])
    assert np.array_equal(full[:t0 + 1], trunc)
    rng = np.random.default_rng(99)
    turn2, close2, prev2 = turn.copy(), close.copy(), prev.copy()
    turn2[t0 + 1:] = rng.uniform(0, 1e6, size=turn2[t0 + 1:].shape)
    close2[t0 + 1:] = rng.uniform(1, 1e4, size=close2[t0 + 1:].shape)
    prev2[t0 + 1:] = rng.uniform(1, 1e4, size=prev2[t0 + 1:].shape)
    changed, _ = universe.liquid_universe(turn2, close2, prev2)
    assert np.array_equal(full[:t0 + 1], changed[:t0 + 1])


def test_universe_corporate_action_guard_and_thresholds():
    close, prev, turn = _panel(T=200, N=5)
    prev[100, 0] = close[99, 0] * 0.5        # unadjusted ex-date for stock 0
    ok, m20 = universe.liquid_universe(turn, close, prev)
    assert not ok[100:230, 0].any()
    assert ok[50, 0] == universe.liquid_universe(turn[:51], close[:51], prev[:51])[0][50, 0]
    turn_low = turn.copy()
    turn_low[:, 1] = 100.0                    # below Rs 5 Cr median
    ok2, _ = universe.liquid_universe(turn_low, close, prev)
    assert not ok2[:, 1].any()
    etf = np.zeros(5, dtype=bool)
    etf[2] = True
    ok3, _ = universe.liquid_universe(turn, close, prev, etf=etf)
    assert not ok3[:, 2].any()


# ---------------------------------------------------------------- state vector and single causal pass
class _FakeMS:
    def __init__(self):
        self.upto_calls = []

    def load_inputs(self, last):
        return {"last": last}

    def compute_series(self, inp, upto):
        self.upto_calls.append(upto)
        return [{"date": d, "k": d} for d in ["2025-10-29", "2025-10-30", "2025-10-31"]]

    def _public(self, r, inp, s):
        return {"router": {"state": {"value": "CHOPPY"}}, "phase": {"value": "ROTATION"},
                "days_since_flush": {"value": 3}, "breadth": {"pct_above_50d": {"value": 57.9}}}


def test_compute_states_single_causal_pass():
    ms = _FakeMS()
    out = state.compute_states(["2025-10-30", "2025-10-31"], ms=ms)
    assert ms.upto_calls == ["2025-10-31"]         # one pass, cut at the last requested session
    assert out["2025-10-31"]["router"] == "CHOPPY" and out["2025-10-31"]["router_code"] == 0.0
    assert out["2025-10-31"]["pct_above_50d"] == 57.9


def test_vector_missing_inputs_are_none_not_zero():
    v = state.vector({})
    assert v["router"] is None and v["router_code"] is None and v["vix"] is None


def test_verify_against_state_at_detects_mismatch():
    class Ms:
        def state_at(self, s):
            return {"router": {"state": {"value": "EXPANDING"}}, "phase": {"value": "TREND"}, "days_since_flush": {"value": 9}}
    cached = {"2025-10-31": dict(router="CHOPPY", phase="TREND", days_since_flush=9)}
    res = state.verify_against_state_at("2025-10-31", cached, ms=Ms())
    assert res["match"] is False and "router" in res["diffs"]


# ---------------------------------------------------------------- design validation
def test_spec_refusals():
    base = D.SMOKE_SPEC
    base.validate()
    with pytest.raises(ValueError, match="intended_states is empty"):
        dataclasses.replace(base, intended_states=()).validate()
    with pytest.raises(ValueError, match="unknown router"):
        dataclasses.replace(base, intended_states=(("NEUTRAL", "BOUNCE"),)).validate()
    dataclasses.replace(base, joint=(("stage", ("STAGE2",)),)).validate()          # stage joint built in round 4
    with pytest.raises(ValueError, match="not in"):
        dataclasses.replace(base, joint=(("stage", ("x",)),)).validate()
    with pytest.raises(ValueError, match="unknown joint dimension"):
        dataclasses.replace(base, joint=(("unknown_dim", ("x",)),)).validate()
    with pytest.raises(ValueError, match="unavailable"):
        dataclasses.replace(base, mechanism="IPO_UNDEROWNERSHIP").validate()
    dataclasses.replace(base, anchor="RESULTS_DAY0").validate()          # implemented in round 2
    with pytest.raises(ValueError, match="not in"):
        dataclasses.replace(base, joint=(("footprint", ("NOT_A_CLASS",)),)).validate()
    with pytest.raises(ValueError, match="anchor_n"):
        dataclasses.replace(base, anchor="POST_FLUSH_RECLAIM", anchor_n=7).validate()
    with pytest.raises(ValueError, match="unknown anchor|anchor"):
        dataclasses.replace(base, anchor="NOT_AN_ANCHOR").validate()


def test_allows_only_intended_states():
    assert D.SMOKE_SPEC.allows("CHOPPY", "BOUNCE")
    assert not D.SMOKE_SPEC.allows("CHOPPY", "FLUSH")
    assert not D.SMOKE_SPEC.allows("EXPANDING", "BOUNCE")


def test_sweep_mechanism_mask():
    # prior 20-session low is 10.0 from row 0..19; row 21 undercuts it to 9.0 and closes back above 10 -> sweep
    T = 23
    l = np.full((T, 1), 10.0)
    c = np.full((T, 1), 10.5)
    l[21, 0], c[21, 0] = 9.0, 10.5
    l[22, 0], c[22, 0] = 10.2, 10.6     # no undercut: prior low now includes the 9.0 of row 21
    l[20, 0], c[20, 0] = 10.0, 10.5     # equal to the prior low: not an undercut
    h = c + 0.5
    m = D.sweep_reclaim_mask({"l": l, "c": c, "h": h})
    assert m[21, 0] and not m[20, 0] and not m[22, 0]


# ---------------------------------------------------------------- fills and costs
TIERS_GE50 = (0.001, 0.0015)


def _sim(mode, ref, stop, O, H, L, C, E21=None, rule="HOLD", hard=None, be=None, tp=None, adr=1.0, tier=0):
    O, H, L, C = (np.atleast_2d(np.asarray(x, float)) for x in (O, H, L, C))
    E21 = np.full_like(C, np.nan) if E21 is None else np.atleast_2d(np.asarray(E21, float))
    M = O.shape[0]
    cb = np.full(M, TIERS_GE50[0])
    cs = np.full(M, TIERS_GE50[1])
    return run.simulate(mode, np.full(M, ref), np.full(M, stop), np.full(M, adr), cb, cs, O, H, L, C, E21, rule,
                        hard if hard is not None else O.shape[1], be=None if be is None else np.full(M, be),
                        tp=None if tp is None else np.full(M, tp))


def test_e2_hold_exit_and_costs():
    r = _sim("E2", ref=10.0, stop=9.0, O=[[10.0, 10.2]], H=[[10.3, 10.6]], L=[[9.9, 10.0]], C=[[10.1, 10.5]])
    assert r["filled"][0] and r["entry"][0] == 10.0
    gross = (10.5 - 10.0) / 1.0          # HOLD 2: exit at close of day 2
    cost = (0.001 * 10.0 + 0.0015 * 10.5) / 1.0
    assert r["netR"][0] == pytest.approx(gross - cost)
    assert r["day"][0] == 2 and r["kind"][0] == 6


def test_same_bar_stop_first_beats_target():
    # day 1: low through the stop and high through the +1R target on the same bar -> stop wins
    r = _sim("E2", ref=10.0, stop=9.5, O=[[10.0, 10.0]], H=[[11.0, 10.2]], L=[[9.4, 9.9]], C=[[10.0, 10.0]], tp=1.0, hard=2)
    assert r["exitp"][0] == pytest.approx(9.5) and r["kind"][0] == 1 and r["day"][0] == 1


def test_gap_at_open_from_day_two_only():
    # day 1 open is above the stop: no gap rule, stop fills at the stop price on the low
    r = _sim("E2", ref=10.0, stop=9.5, O=[[10.0, 9.0]], H=[[10.0, 9.2]], L=[[9.4, 8.9]], C=[[9.8, 9.0]], hard=2)
    assert r["exitp"][0] == pytest.approx(9.5) and r["kind"][0] == 1 and r["day"][0] == 1
    # day 2 opens through the stop: exit at the open (gap)
    r2 = _sim("E2", ref=10.0, stop=9.5, O=[[10.0, 9.0]], H=[[10.1, 9.2]], L=[[9.9, 8.9]], C=[[10.0, 9.0]], hard=2)
    assert r2["exitp"][0] == pytest.approx(9.0) and r2["kind"][0] == 2 and r2["day"][0] == 2


def test_e2_refused_when_open_below_stop():
    r = _sim("E2", ref=10.0, stop=9.5, O=[[9.4, 10.0]], H=[[9.6, 10.0]], L=[[9.3, 10.0]], C=[[9.5, 10.0]], hard=2)
    assert not r["filled"][0]
    assert r["refused_entry_below_stop"] == 1


def test_e1_trade_through_and_fill_price():
    no = _sim("E1", ref=10.0, stop=9.0, O=[[9.9]], H=[[10.0]], L=[[9.8]], C=[[9.95]], hard=1)
    assert not no["filled"][0]                       # touching the level is not a trade-through
    yes = _sim("E1", ref=10.0, stop=9.0, O=[[9.9]], H=[[10.05]], L=[[9.8]], C=[[10.0]], hard=1)
    assert yes["filled"][0] and yes["entry"][0] == pytest.approx(10.0)
    gap = _sim("E1", ref=10.0, stop=9.0, O=[[10.3]], H=[[10.5]], L=[[10.2]], C=[[10.4]], hard=1)
    assert gap["entry"][0] == pytest.approx(10.3)    # gap up fills at the open


def test_e3_limit_trade_through_and_gap_fill():
    r = _sim("E3", ref=10.0, stop=9.0, O=[[10.1]], H=[[10.2]], L=[[9.96]], C=[[10.0]], hard=1)
    assert not r["filled"][0]                        # low 9.96 does not reach ref - 1 tick (9.95)
    r1 = _sim("E3", ref=10.0, stop=9.0, O=[[10.1]], H=[[10.2]], L=[[9.95]], C=[[10.0]], hard=1)
    assert r1["filled"][0] and r1["entry"][0] == pytest.approx(10.0)   # low exactly at ref - 1 tick is a trade-through
    r2 = _sim("E3", ref=10.0, stop=9.0, O=[[10.1]], H=[[10.2]], L=[[9.9]], C=[[10.0]], hard=1)
    assert r2["filled"][0] and r2["entry"][0] == pytest.approx(10.0)
    r3 = _sim("E3", ref=10.0, stop=9.0, O=[[9.8]], H=[[9.9]], L=[[9.7]], C=[[9.85]], hard=1)
    assert r3["entry"][0] == pytest.approx(9.8)


def test_breakeven_moves_stop_from_next_bar():
    # day 1 high reaches +1R (11.0) -> stop to entry; day 2 low hits the entry -> exit at 10.0, zero gross
    r = _sim("E2", ref=10.0, stop=9.0, O=[[10.0, 10.2]], H=[[11.0, 10.4]], L=[[9.9, 10.0]], C=[[10.5, 10.3]], be=1.0, hard=2)
    assert r["exitp"][0] == pytest.approx(10.0) and r["kind"][0] == 1 and r["day"][0] == 2
    assert r["grossR"][0] == pytest.approx(0.0)


def test_ema21_r55_two_closes_exit_next_open():
    E = np.array([[10.0, 10.0, 10.0, 10.0, 10.0]])
    C = np.array([[10.5, 9.8, 9.7, 9.6, 9.5]])  # closes below EMA on days 2 and 3 -> pending at day 3 close -> exit day 4 open
    O = np.array([[10.0, 10.0, 9.7, 9.6, 9.4]])
    H = O + 0.2
    L = O - 0.2
    r = _sim("E2", ref=10.0, stop=8.0, O=O, H=H, L=L, C=C, E21=E, rule="EMA21_R55", hard=20 if False else 5)
    assert r["kind"][0] == 4 and r["exitp"][0] == pytest.approx(O[0, 3])


def test_ema21_r81_needs_prior_low_break():
    E = np.full((1, 4), 10.0)
    C = np.array([[9.8, 9.7, 9.9, 9.9]])                # second close below EMA but above prior low (9.6 low on day 2): no pending
    L = np.array([[9.5, 9.6, 9.6, 9.6]])
    O = C.copy()
    H = O + 0.1
    r = _sim("E2", ref=10.0, stop=8.0, O=O, H=H, L=L, C=C, E21=E, rule="EMA21_R81", hard=4)
    assert r["kind"][0] == 6                             # no R81 trail: hard close


def test_tier_codes_mirror_snipe_ledger():
    codes = run.tier_codes([60000.0, 20000.0, 100.0, float("nan")])
    assert list(codes) == [0, 0, 2, 2]
    L = run._ledger()
    for cr in (0.5, 9.99, 10.0, 49.9, 50.0, 1000.0):
        assert run.LIQ_TIERS[run.tier_codes([cr * 100.0])[0]] == L.liquidity_tier_cr(cr), cr
    assert L.liquidity_tier_cr(float("nan")) == "lt10cr"


# ---------------------------------------------------------------- controls draw from the SAME cell and window
def test_controls_same_cell_window_tier_and_not_event_stock():
    T, N = 80, 30
    rng = np.random.default_rng(5)
    P = dict(c=100 + rng.uniform(size=(T, N)), h=None, l=None, o=None, prev=None, turn=None)
    cellcode = np.array([0] * 40 + [1] * 40, dtype=np.int32)
    tier = np.zeros((T, N), dtype=np.int8)
    tier[:, :10] = 1                                     # half the stocks in tier 1
    ctx = dict(P=P, liq=np.ones((T, N), bool), cellcode=cellcode, tier=tier, in_window=np.ones(T, bool),
               router=np.array(["CHOPPY"] * T, dtype=object), phase=np.array(["BOUNCE"] * T, dtype=object))
    spec = dataclasses.replace(D.SMOKE_SPEC, intended_states=(("CHOPPY", "BOUNCE"),))
    ev = dict(t=np.array([50]), j=np.array([3]), cell=np.array([1]), tier=np.array([0], dtype=np.int8), d_adr=np.array([1.0]))
    ev_tier0 = ev["tier"]
    ctl = run.draw_controls(spec, ctx, ev, np.ones((T, N)), np.random.default_rng(0), k_ctrl=8, window=20)
    assert ctl["t"].size > 0
    assert np.all(cellcode[ctl["t"]] == 1)               # same state cell
    assert np.all(ctl["t"] >= 30) and np.all(ctl["t"] <= 69)   # same window (+-20 around 50, horizon-capped)
    assert np.all(tier[ctl["t"], ctl["j"]] == ev_tier0[0])     # same liquidity tier
    assert np.all(ctl["j"] != 3)


def test_controls_none_when_no_candidates_in_cell():
    T, N = 40, 5
    P = dict(c=np.full((T, N), 100.0))
    ctx = dict(P=P, liq=np.ones((T, N), bool), cellcode=np.zeros(T, dtype=np.int32), tier=np.zeros((T, N), np.int8),
               in_window=np.ones(T, bool))
    spec = dataclasses.replace(D.SMOKE_SPEC, intended_states=(("CHOPPY", "BOUNCE"),))
    ev = dict(t=np.array([10]), j=np.array([0]), cell=np.array([5]), tier=np.array([0], dtype=np.int8), d_adr=np.array([1.0]))
    ctl = run.draw_controls(spec, ctx, ev, np.ones((T, N)), np.random.default_rng(0))
    assert ctl["t"].size == 0 and ctl["n_nocand"] == 1


# ---------------------------------------------------------------- trial ledger: append-only, hash-chained, FDR
def test_trial_ledger_append_only(tmp_path):
    p = tmp_path / "trials.jsonl"
    trials.append_trial(dict(spec="A", p_two_sided=0.01), p)
    before = p.read_bytes()
    trials.append_trial(dict(spec="B", p_two_sided=0.04), p)
    after = p.read_bytes()
    assert after.startswith(before)                      # earlier bytes never change
    assert trials.verify_chain(p)
    rows = trials.read_trials(p)
    assert [r["seq"] for r in rows] == [1, 2] and rows[1]["prev_hash"] == rows[0]["hash"]
    q = trials.bh_q_all(p)
    assert set(q) == {rows[0]["trial_id"], rows[1]["trial_id"]}


def test_trial_ledger_detects_edit(tmp_path):
    p = tmp_path / "trials.jsonl"
    trials.append_trial(dict(spec="A", p_two_sided=0.01), p)
    trials.append_trial(dict(spec="B", p_two_sided=0.5), p)
    lines = p.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[0])
    rec["p_two_sided"] = 0.0001
    lines[0] = json.dumps(rec, sort_keys=True, separators=(",", ":"))
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert not trials.verify_chain(p)


def test_trial_counts_missing_p_as_one(tmp_path):
    p = tmp_path / "trials.jsonl"
    trials.append_trial(dict(spec="A", p_two_sided=None), p)
    trials.append_trial(dict(spec="B", p_two_sided=0.001), p)
    rows = trials.read_trials(p)
    q = trials.bh_q_all(p)
    assert q[rows[1]["trial_id"]] == pytest.approx(0.002)


# ---------------------------------------------------------------- verdicts and forward score
def test_state_verdict_vocabulary():
    v = verdict.state_verdict(n=50, sessions=40, ci_lo=0.1, ci_hi=0.5, mean=0.3, half_means=[0.2, 0.4], q_fdr=0.05)
    assert v["label"] == "PROMISING-IN-STATE"
    v2 = verdict.state_verdict(n=50, sessions=40, ci_lo=0.1, ci_hi=0.5, mean=0.3, half_means=[0.2, 0.4], q_fdr=0.5)
    assert v2["label"] == "UNPROVEN (state-conditioned)"
    v3 = verdict.state_verdict(n=50, sessions=40, ci_lo=-0.5, ci_hi=-0.1, mean=-0.3, half_means=[-0.2, -0.4], q_fdr=0.5)
    assert v3["label"] == "WEAK-IN-STATE"
    v4 = verdict.state_verdict(n=10, sessions=5, ci_lo=0.1, ci_hi=0.5, mean=0.3, half_means=[0.2, 0.4], q_fdr=0.0)
    assert v4["label"] == "UNPROVEN (state-conditioned)"
    for x in (v, v2, v3, v4):
        assert x["label"] not in ("PROVEN", "REJECTED")


def _ledger_rows(lane, n, mean, sess_prefix="2026-0"):
    rng = np.random.default_rng(11)
    out = []
    for i in range(n):
        out.append(dict(lane=lane, session=f"{sess_prefix}{i % 9 + 1}-{i:03d}", symbol=f"S{i}",
                        outcome=dict(netR=float(mean + rng.normal(0, 0.5)))))
    return out


def test_forward_score_reads_only_resolved_rows_of_the_lane(tmp_path):
    p = tmp_path / "lanes_ledger.jsonl"
    rows = _ledger_rows("EP", 40, 0.6)
    rows += [dict(lane="EP", session="2026-01-01", symbol="X", outcome=None)]         # unresolved: ignored
    rows += _ledger_rows("OTHER", 40, -2.0)                                             # other lane: ignored
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    fs = verdict.forward_score("EP", path=p)
    assert fs["n_resolved"] == 40 and fs["verdict"] == "FORWARD-POSITIVE"
    assert fs["verdict"] in verdict.FORWARD_LABELS


def test_forward_score_pending_below_n30(tmp_path):
    p = tmp_path / "lanes_ledger.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in _ledger_rows("EP", 12, 0.6)) + "\n", encoding="utf-8")
    fs = verdict.forward_score("EP", path=p)
    assert fs["verdict"] == "FORWARD-PENDING (n<30)" and fs["n_resolved"] == 12


def test_forward_score_negative(tmp_path):
    p = tmp_path / "lanes_ledger.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in _ledger_rows("L", 40, -0.8)) + "\n", encoding="utf-8")
    assert verdict.forward_score("L", path=p)["verdict"] == "FORWARD-NEGATIVE"


# ---------------------------------------------------------------- sprints: lock-baseline mechanics
def test_each_variant_changes_exactly_one_key():
    for s in sprints.SPRINT_DIMS:
        for cfg in sprints.variants(s):
            assert len(sprints.changed_keys(cfg)) == 1
            sprints.lock_check(cfg, s)


def test_lock_check_refuses_other_sprint_dimensions_and_double_changes():
    cfg = dict(sprints.BASELINE, exit_version="R81", footprint="ON")
    with pytest.raises(ValueError, match="locks"):
        sprints.lock_check(cfg, "S1")
    cfg2 = dict(sprints.BASELINE, exit_version="R81", be_R_expanding=2.5)
    with pytest.raises(ValueError, match="unknown configuration key"):
        sprints.lock_check(cfg2, "S1")
    cfg3 = dict(sprints.BASELINE, exit_version="poly_default", gate="ON")
    with pytest.raises(ValueError, match="locks"):
        sprints.lock_check(cfg3, "S1")
    cfg4 = dict(sprints.BASELINE, reward_floor_R=5.0, pivot_max_pct=1.5)
    with pytest.raises(ValueError, match="single-variable"):
        sprints.lock_check(cfg4, "S2")


def test_every_exit_version_is_simulable_by_the_full_simulator():
    # round 5: scale-out partials, EMA10 / SMA50 / Kalman / SELECT trails and trims are simulated (exitfull.py)
    from tools.testlab.polykit import exits
    for vid in sprints._archetypes().EXIT_VERSIONS:
        assert not any(exits.version_support(vid).values()), vid


def test_sprints_import_exit_versions_from_archetypes():
    assert not hasattr(sprints, "EXIT_VERSIONS")          # the round-1 duplicate is gone
    A = sprints._archetypes()
    assert "poly_be_r81" in A.EXIT_VERSIONS and "legacy_be1r" in A.EXIT_VERSIONS


def test_sprint_baseline_is_the_legacy_exit():
    assert sprints.BASELINE["exit_version"] == "legacy_be1r"
    assert sprints.BASELINE["reward_floor_R"] == 2.5


# ---------------------------------------------------------------- hygiene
def test_back_adjust_bonus_removes_jump():
    raw = np.array([100.0, 100.0, 50.0, 50.0])           # 1:1 bonus ex-date at index 2
    adj = hygiene.back_adjust(raw, 2, 0.5)
    assert adj[1] == pytest.approx(adj[2])               # continuous after adjustment


def test_known_bonus_case_unverified_by_default():
    assert hygiene.known_bonus_case()["status"] == "UNVERIFIED"


# ---------------------------------------------------------------- factor and integration on a synthetic panel
def test_momentum_factor_uses_prior_session_sort():
    T, N = 300, 60
    rng = np.random.default_rng(2)
    c = np.exp(np.cumsum(rng.normal(0, 0.01, size=(T, N)), axis=0)) * 100
    liq = np.ones((T, N), bool)
    f = factors.momentum_factor(c, liq)
    assert np.isnan(f[:253]).all() and np.isfinite(f[260:]).all()


def test_run_spec_end_to_end_synthetic(tmp_path):
    T, N = 320, 40
    rng = np.random.default_rng(21)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, size=(T, N)), axis=0))
    o = c * (1 + rng.normal(0, 0.005, size=(T, N)))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.01, size=(T, N))))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.01, size=(T, N))))
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])
    turn = np.full((T, N), 5000.0)
    P = dict(dates=[f"2024-{(i // 28) % 12 + 1:02d}-{i % 28 + 1:02d}-{i}" for i in range(T)], syms=np.array([f"S{j}" for j in range(N)]),
             o=o, h=h, l=l, c=c, prev=prev, turn=turn)
    P["dates"] = [f"d{i:04d}" for i in range(T)]
    states = {d: dict(router="CHOPPY", phase="ROTATION", router_code=0.0) for d in P["dates"]}
    empty = tmp_path / "no_results.jsonl"
    empty.write_text("", encoding="utf-8")
    ctx = run.prepare(P, states, window=(P["dates"][0], P["dates"][-1]), results_path=empty, industry_map={})
    sig = D.SETUPS["UR_SWEEP"](P)
    tp = tmp_path / "trials.jsonl"
    res = run.run_spec(D.SMOKE_SPEC, ctx, sig, register=True, trials_path=tp, pipeline_check=True)
    assert res["n_base_signals"] >= res["n_events"] >= 0
    assert res["pipeline_check"] is True and res["verdict"]["label"] in verdict.HIST_LABELS
    assert len(trials.read_trials(tp)) == 1 and trials.verify_chain(tp)
    assert res["survivorship"].startswith("Survivorship")
    assert res["_daily_returns"].shape == (T,)
    json.dumps({k: v for k, v in res.items() if k != "_daily_returns"}, default=float)
