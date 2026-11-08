"""PE_STATE tests: synthetic series and fixtures only; every file write goes to tmp_path (never web/public/data or design/data).
Run from SatMaps/:  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_pestate
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import market_state as M  # noqa: E402
import regime as RG  # noqa: E402
from tools.feeds import india_vix as V  # noqa: E402
from tools.feeds import feed_registry  # noqa: E402
from tools.feeds.nse_http import FeedFetchError  # noqa: E402

FIXTURE = ROOT / "tools" / "feeds" / "fixtures" / "india_vix_oct2026.json"


# ------------------------------------------------------------------ rule tests (pure functions)
def test_ema_seed_and_none_gaps():
    e = M.ema_series([1, 2, 3, None, 5], 3)
    assert e[:2] == [None, None]
    assert e[2] == pytest.approx(2.0)          # seeded by the mean of the first 3 values
    assert e[3] is None                        # a missing close gives no EMA that day
    assert e[4] is not None                    # and the EMA carries on from the last valid value


def test_cycle_r55_turns_off_where_r81_stays_on():
    ema = [100.0] * 4
    closes = [101.0, 99.5, 99.0, 101.0]
    lows = [100.0, 99.0, 98.0, 100.0]          # day 2 close 99 > prior low 98: R81 needs a close below the prior low
    r55 = M.cycle_states(closes, lows, ema, "R55")
    r81 = M.cycle_states(closes, lows, ema, "R81")
    assert r55[:3] == ["ON", "ON", "OFF"]
    assert r81[:3] == ["ON", "ON", "ON"]
    assert r81[3] == "ON"                      # back above the 21-EMA turns it ON


def test_cycle_r81_turns_off_when_second_close_is_below_prior_low():
    ema = [100.0] * 3
    closes = [101.0, 99.5, 99.0]
    lows = [100.0, 99.8, 99.5]                 # 99.0 < 99.5 prior low
    assert M.cycle_states(closes, lows, ema, "R81")[2] == "OFF"


def _neutral(n):
    return [{"result": "NONE", "flagged": False, "on_index": None}] * n


def _reclaim(dsf, closes, lows, e10, e20, stress=None):
    return M.reclaim_states(dsf, closes, lows, e10, e20, stress or _neutral(len(closes)))


def test_reclaim_four_steps_complete_and_bridge_holds_then_ends():
    n = 30
    dsf = list(range(n))                       # flush on day 0
    closes = [99.0] * n
    closes[1] = 101.0                          # step 1: close above the 20-EMA (day 1, within 10)
    lows = [98.0] * n
    lows[5] = 100.4                            # step 3 retest: low within 0.5% of 100.0 and close 101 >= 100
    closes[5] = 101.0
    e20 = [100.0] * n
    e10 = [99.0] * n
    for k in range(3, n):                      # step 2: 10-EMA above the 20-EMA from day 3 (after step 1)
        e10[k] = 101.0
    rec = _reclaim(dsf, closes, lows, e10, e20)
    assert rec[5]["bridge_on"] is True and rec[5]["stage"] == 3
    assert rec[5 + M.RECLAIM_HOLD]["bridge_on"] is True
    assert rec[5 + M.RECLAIM_HOLD + 1]["bridge_on"] is False
    assert rec[5 + M.RECLAIM_HOLD + 1]["end"] == "HELD_TO_LIMIT"


def test_reclaim_bridge_revoked_by_r83_fail():
    n = 16
    dsf = list(range(n))
    closes = [99.0] * n
    closes[1] = 101.0
    lows = [98.0] * n
    lows[5] = 100.4
    closes[5] = 101.0
    e20, e10 = [100.0] * n, [101.0] * n
    e10[:3] = [99.0] * 3
    stress = _neutral(n)
    stress[10] = {"result": "FAIL", "flagged": True, "on_index": 5}
    rec = _reclaim(dsf, closes, lows, e10, e20, stress)
    assert rec[9]["bridge_on"] is True
    assert rec[10]["bridge_on"] is False and rec[10]["end"] == "REVOKED_CYCLE_STRESS_FAIL"


def test_reclaim_no_retest_means_no_completion():
    n = 10
    dsf = list(range(n))
    closes = [99.0] * n
    closes[1] = 101.0
    lows = [98.0] * n
    lows[5] = 102.0                            # no retest: low far above the 20-EMA
    closes[5] = 101.0
    e20, e10 = [100.0] * n, [101.0] * n
    e10[:3] = [99.0] * 3
    rec = _reclaim(dsf, closes, lows, e10, e20)
    assert rec[-1]["stage"] == 2 and rec[-1]["bridge_on"] is False


def test_reclaim_step_one_after_window_expires():
    n = 14
    dsf = list(range(n))
    closes = [99.0] * n
    closes[11] = 101.0                         # day 11 is outside the 10-session window
    lows, e20, e10 = [98.0] * n, [100.0] * n, [101.0] * n
    rec = _reclaim(dsf, closes, lows, e10, e20)
    assert all(r["stage"] == 0 for r in rec)
    assert rec[-1]["expired"] is True


def _cycle_on(n):
    return ["ON"] * n


def test_r83_pass_when_index_reclaims_prior_low():
    n = 9
    cyc = _cycle_on(n)
    closes = [100.0, 100.5, 101.0, 101.5, 100.0, 99.0, 101.0, 102.0, 102.5]   # day 4 close 100 < 101.5 (negative day)
    lows = [99.0, 99.5, 100.0, 97.5, 97.0, 98.0, 100.0, 101.0, 101.5]        # prior low of day 4 = low of day 3 = 97.5
    st = M.cycle_stress_states(cyc, closes, lows)
    assert st[3]["result"] == "NOT_YET"
    assert st[4]["result"] == "UNDER_TEST" and st[4]["flagged"] is True
    assert st[5]["result"] == "PASS"           # 99.0 > 97.5: index reclaimed the flagged day's prior low
    assert st[8]["result"] == "PASS"


def test_r83_fail_when_prior_low_never_reclaimed_by_day_6():
    n = 9
    cyc = _cycle_on(n)
    closes = [100.0, 100.5, 101.0, 101.5, 100.0, 97.0, 97.2, 97.1, 96.9]     # negative day 4, never back above 97.5
    lows = [99.0, 99.5, 100.0, 97.5, 96.5, 96.8, 96.9, 96.8, 96.5]
    st = M.cycle_stress_states(cyc, closes, lows)
    assert st[5]["result"] == "UNDER_TEST"
    assert st[6]["result"] == "FAIL" and st[6]["flagged"] is True
    assert st[8]["result"] == "FAIL"           # sticky until the cycle turns OFF


def test_r83_no_down_day_passes_and_cycle_off_is_none():
    n = 8
    closes = [100.0 + i for i in range(n)]    # no negative day
    lows = [c - 0.5 for c in closes]
    st = M.cycle_stress_states(_cycle_on(n), closes, lows)
    assert st[6]["result"] == "PASS" and st[6]["flagged"] is False
    off = M.cycle_stress_states(["OFF"] * n, closes, lows)
    assert all(x["result"] == "NONE" for x in off)


def test_r83_new_cycle_restarts_the_count():
    cyc = ["ON"] * 5 + ["OFF"] * 2 + ["ON"] * 3
    closes = [100.0] * 10
    lows = [99.0] * 10
    st = M.cycle_stress_states(cyc, closes, lows)
    assert st[9]["on_index"] == 7 and st[9]["result"] == "NOT_YET"


def test_router_combination_rule():
    assert M.router_state(True, "ON", False) == "EXPANDING"
    assert M.router_state(True, "OFF", False) == "CHOPPY"
    assert M.router_state(False, "ON", False) == "CHOPPY"
    assert M.router_state(False, "OFF", True) == "EXPANDING"     # reclaim bridge overrides the trend test
    assert M.router_state(None, "ON", False) == "UNKNOWN"
    assert M.router_state(True, "ON", False, "FAIL") == "CHOPPY"  # R83 FAIL blocks cycle expansion
    assert M.router_state(True, "ON", False, "UNDER_TEST") == "EXPANDING"


def test_phase_rules():
    assert M.phase_at(0, "CHOPPY", 90.0, 100.0, False) == "FLUSH"
    assert M.phase_at(3, "CHOPPY", 101.0, 100.0, False) == "BOUNCE"
    assert M.phase_at(3, "CHOPPY", 99.0, 100.0, False) == "FAILED_RALLY"
    assert M.phase_at(40, "EXPANDING", 101.0, 100.0, True) == "TREND"
    assert M.phase_at(40, "CHOPPY", 101.0, 100.0, True) == "ROTATION"
    assert M.phase_at(40, "CHOPPY", 99.0, 100.0, False) == "FAILED_RALLY"


@pytest.mark.parametrize("close,ema", [(None, 100.0), (101.0, None), (None, None), (float('nan'), 100.0), (101.0, float('nan'))])
def test_post_flush_phase_requires_index_close_and_ema(close, ema):
    assert M.phase_at(3, "UNKNOWN", close, ema, None) == "UNKNOWN"
    assert M.phase_at(3, "CHOPPY", close, ema, False) == "UNKNOWN"


def test_known_flush_and_other_supported_phases_survive_missing_index():
    assert M.phase_at(0, "UNKNOWN", None, None, None) == "FLUSH"
    assert M.phase_at(3, "UNKNOWN", 101.0, 100.0, None) == "BOUNCE"
    assert M.phase_at(3, "UNKNOWN", 99.0, 100.0, None) == "FAILED_RALLY"
    assert M.phase_at(40, "UNKNOWN", 101.0, 100.0, True) == "UNKNOWN"
    assert M.phase_at(40, None, 101.0, 100.0, True) == "UNKNOWN"
    assert M.phase_at(40, "EXPANDING", None, None, None) == "TREND"


def test_missing_index_phase_does_not_use_future_close():
    past = [100.0] * 25 + [None]
    e = M.ema_series(past, 20)
    before = M.phase_at(3, "UNKNOWN", past[-1], e[-1], None)
    extended = past + [1000.0, 2000.0]
    e_future = M.ema_series(extended, 20)
    assert M.phase_at(3, "UNKNOWN", extended[len(past) - 1], e_future[len(past) - 1], None) == before == "UNKNOWN"


def test_thrust_and_washout():
    adv = [0.30] * 10 + [0.50, 0.70]           # 10-session average crosses from 0.30 to >= 0.615 on the last day
    avg = [None] * 9 + [0.30, 0.31, 0.33, 0.35, 0.37, 0.39, 0.41, 0.45, 0.50, 0.62]
    assert M.thrust_flag(avg, 18) is True      # prior 10 sessions contain 0.30 <= 0.40 and today 0.62 >= 0.615
    assert M.thrust_flag(avg, 15) is False     # 0.45 is not >= 0.615
    assert M.washout_flag(15.0, 0.20, -2.0) is True
    assert M.washout_flag(35.0, 0.20, -2.0) is False
    assert M.washout_flag(15.0, 0.50, -2.0) is False
    assert adv[-1] == 0.70


def test_hurst_linear_drift_is_flagged_by_adf():
    rng = np.random.RandomState(7)
    t = np.arange(260)
    drift = np.log(100.0) + 0.0002 * t + rng.uniform(-0.01, 0.01, 260)
    closes = list(np.exp(drift))
    tt = M._trend_tests(closes, len(closes) - 1)
    assert tt is not None
    assert tt["H"] < 0.45
    assert tt["adf_stationary_around_trend"] is True
    assert tt["drift_artifact"] is True


def test_random_walk_is_not_flagged():
    rng = np.random.RandomState(11)
    rw = np.exp(np.log(100.0) + np.cumsum(rng.normal(0.0, 0.01, 260)))
    tt = M._trend_tests(list(rw), len(rw) - 1)
    assert tt is not None
    assert 0.30 < tt["H"] < 0.70
    assert tt["drift_artifact"] is False


def test_expiry_rule_matches_fo_oi_dates_and_holiday_shift():
    hol = {"2026-11-24"}                       # a Tuesday holiday: expiry moves to the previous trading day
    assert M.expiry_for(2026, 8, set()) == dt.date(2026, 8, 25)
    assert M.expiry_for(2026, 9, set()) == dt.date(2026, 9, 29)
    assert M.expiry_for(2026, 10, set()) == dt.date(2026, 10, 27)
    assert M.expiry_for(2026, 11, hol) == dt.date(2026, 11, 23)
    info = M.expiry_info(dt.date(2026, 10, 30), set())
    assert info["week"] is True and info["expiry"] == "2026-10-27"
    assert info["next"] == "2026-11-24" and info["moved_by_holiday"] is False
    info2 = M.expiry_info(dt.date(2026, 11, 20), hol)     # Friday before the expiry week: next expiry is the 23rd
    assert info2["next"] == "2026-11-23" and info2["week"] is False
    info3 = M.expiry_info(dt.date(2026, 11, 23), hol)     # the moved expiry sits inside its own week
    assert info3["expiry"] == "2026-11-23" and info3["moved_by_holiday"] is True


# ------------------------------------------------------------------ synthetic full pipeline
def _synthetic_inputs(n_sessions=330, n_syms=260, seed=3):
    rng = np.random.RandomState(seed)
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2024-01-01", periods=n_sessions)]
    syms = [f"S{j:03d}" for j in range(n_syms)] + ["ZZETF"]
    rets = rng.normal(0.0004, 0.018, size=(n_sessions, len(syms)))
    rets[120:126, :] -= 0.03                   # a sharp common selloff so FLUSH days occur
    close = 100.0 * np.exp(np.cumsum(rets, axis=0))
    high = close * (1 + np.abs(rng.normal(0, 0.006, close.shape)))
    low = close * (1 - np.abs(rng.normal(0, 0.006, close.shape)))
    turn = np.full(close.shape, 5000.0)
    idx = pd.Index(dates, name="date")
    cols = pd.Index(syms, name="symbol")
    frames = {"close": pd.DataFrame(close, index=idx, columns=cols),
              "high": pd.DataFrame(high, index=idx, columns=cols),
              "low": pd.DataFrame(low, index=idx, columns=cols),
              "turnover_lacs": pd.DataFrame(turn, index=idx, columns=cols)}
    # Nifty 500 proxy: a smooth index with its own low
    ix_c = 20000.0 * np.exp(np.cumsum(rng.normal(0.0002, 0.009, n_sessions)))
    ix_l = ix_c * (1 - np.abs(rng.normal(0, 0.005, n_sessions)))
    index = {d: (float(c), float(l)) for d, c, l in zip(dates, ix_c, ix_l)}
    vix = {d: float(12 + 4 * abs(np.sin(i / 30.0))) for i, d in enumerate(dates)}
    fii = {d: (float(1000 * np.sin(i)), float(-500 * np.sin(i))) for i, d in enumerate(dates[-40:], start=n_sessions - 40)}
    industry = {s: f"IND{j % 9}" for j, s in enumerate(syms[:-1])}
    res = sorted({(dates[i], syms[j]) for i in range(0, n_sessions, 7) for j in range(0, 40)})
    return M.Inputs(frames=frames, etf={"ZZETF"}, index=index, vix=vix, fii=fii, results=res, industry=industry,
                    holidays=set(), sources={})


def _canon(row):
    return json.dumps(row, sort_keys=True, default=str)


def test_no_look_ahead_truncation_gives_identical_values():
    inp = _synthetic_inputs()
    dates = sorted(inp.frames["close"].index)
    cut = dates[260]
    full = M.compute_series(inp, upto=dates[-1])
    trunc = M.compute_series(inp, upto=cut)
    by_date = {r["date"]: r for r in full}
    checked = 0
    for r in trunc:
        assert _canon(r) == _canon(by_date[r["date"]]), r["date"]
        checked += 1
    assert checked > 200


def test_state_at_returns_public_vector_with_labels():
    inp = _synthetic_inputs()
    session = sorted(inp.frames["close"].index)[-1]
    out = M.state_at(session, inp)
    assert out["session"] == session and out["asof"] == session
    assert out["router"]["state"]["value"] in ("EXPANDING", "CHOPPY", "UNKNOWN")
    assert out["phase"]["value"] in ("FLUSH", "BOUNCE", "FAILED_RALLY", "ROTATION", "TREND", "UNKNOWN")

    def leaves(node):
        if isinstance(node, dict):
            if "value" in node:
                yield node
            for v in node.values():
                yield from leaves(v)
        elif isinstance(node, list):
            for v in node:
                yield from leaves(v)

    labelled = list(leaves(out))
    assert labelled, "payload has no fields"
    for leaf in labelled:
        assert isinstance(leaf.get("label"), str) and leaf["label"], leaf
    assert out["trend_tests"]["hurst_H"]["label"].lower().find("secondary") >= 0
    assert out["correlation"]["mean_pairwise_20d"]["label"].lower().find("secondary") >= 0


def test_unknown_router_label_names_the_stale_index_input():
    inp = _synthetic_inputs()
    inp.index = {}
    inp.sources = {"index_history_last": "2026-10-30"}
    session = sorted(inp.frames["close"].index)[-1]
    out = M.state_at(session, inp)
    assert out["router"]["state"]["value"] == "UNKNOWN"
    assert "index history last 2026-10-30" in out["router"]["state"]["label"]


def test_build_fails_closed_and_writes_only_to_tmp(tmp_path):
    empty = M.Inputs(frames={}, etf=set())
    out_json = tmp_path / "market_state.json"
    hist = tmp_path / "hist"
    payload = M.build("2026-10-30", inp=empty, out_json=str(out_json), hist_dir=str(hist), write=True)
    assert payload["state_unknown"] is True and payload["router"]["state"]["value"] == "UNKNOWN"
    assert json.loads(out_json.read_text(encoding="utf-8"))["reason"]
    assert (hist / "2026-10-30.json").exists()


def test_state_at_missing_session_raises():
    inp = _synthetic_inputs()
    with pytest.raises(RG.RegimeInputError):
        M.state_at("2030-01-01", inp)


# ------------------------------------------------------------------ India VIX feed (fixture; no network)
class _FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload, self.error, self.request_count, self.calls = payload, error, 0, []

    def get_json(self, url, params=None, **kw):
        self.request_count += 1
        self.calls.append((url, params))
        if self.error:
            raise self.error
        return self.payload


def test_vix_fixture_parses_all_rows_and_last_close():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    rows, problems = V.parse_vix(payload)
    assert problems == []
    assert len(rows) == 20
    assert rows[-1]["date"] == "2026-10-30" and rows[-1]["close"] == 15.3
    assert all(r["high"] >= r["low"] and r["close"] > 0 for r in rows)


def test_vix_run_writes_rows_to_tmp_and_registers(tmp_path):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    client = _FakeClient(payload=payload)
    meta = V.run(dt.date(2026, 10, 1), dt.date(2026, 10, 30), client=client, out_dir=tmp_path)
    assert meta["status"] == "OK" and meta["row_count"] == 20 and meta["asof"] == "2026-10-30"
    assert client.calls[0][1] == {"from": "01-10-2026", "to": "30-10-2026"}
    assert (tmp_path / "india_vix.jsonl").exists()
    assert "india_vix" in feed_registry.FEED_SPECS


def test_vix_run_fails_closed_on_fetch_error(tmp_path):
    client = _FakeClient(error=FeedFetchError("HTTP 503: test"))
    meta = V.run(dt.date(2026, 10, 1), dt.date(2026, 10, 30), client=client, out_dir=tmp_path)
    assert meta["status"] == "FAILED" and meta["row_count"] == 0
    assert not (tmp_path / "india_vix.jsonl").exists()


def test_vix_rejects_non_list_shape():
    with pytest.raises(FeedFetchError):
        V.parse_vix({"nope": []})
