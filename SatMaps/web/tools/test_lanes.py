"""Unit tests for RB_LANES:
1. Registered surviving / best-evidence lanes (F17_LEADER_N10, F11_INSIDER, F12_DEALS, WASHOUT, EP).
2. Frozen pre-session decisions (decisions_YYYY-MM-DD.json).
3. Forward paper ledger keyed (session, symbol, lane, version).
4. Registry gate: no lane lights ACT before registry gate (can_act()).
5. Auto-demotion: rolling 20-trade net R < -0.25R auto-demotes to DEMOTED / CONTRADICTED.
6. Snipe ledger E3 trade-through fill parity & lower-circuit lock check.
"""
import json
import os
import sys
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import lanes as LN
import snipe_ledger as SL
import registry as RG


def test_surviving_lanes_registered():
    catalog = LN.get_lane_catalog()
    expected = ["F17_LEADER_N10", "F11_INSIDER", "F12_DEALS", "WASHOUT", "EP"]
    for eid in expected:
        assert eid in catalog, f"Missing surviving family {eid}"
        cfg = catalog[eid]
        assert cfg.version.startswith("v"), f"Lane {eid} must have version tag"
        assert cfg.maturity in ("EXPERIMENTAL", "HISTORICALLY_STUDIED", "CONTRADICTED")  # WASHOUT demoted 2026-11-01 (W5a + live ledger)
        assert cfg.entry_mode in ("E1", "E2", "E3", "E4")
        assert cfg.exit_rule in ("time3", "hold5", "hold10", "X5")
        assert cfg.horizon > 0


def test_frozen_pre_session_decisions(tmp_path):
    session = "2026-11-02"
    candidates = [
        {"symbol": "TATAMOTORS", "lane": "F17_LEADER_N10", "entry": 950.0, "stop": 920.0, "status": "ACT"},
        {"symbol": "INFY", "lane": "EP", "entry": 1800.0, "stop": 1750.0, "status": "ACT"},
        {"symbol": "RELIANCE", "lane": "WASHOUT", "entry": 2700.0, "stop": 2600.0, "status": "ACT"},
    ]
    out_file = LN.write_frozen_pre_session_decisions(session, candidates, out_dir=str(tmp_path),
                                                  now=__import__("datetime").datetime(2026, 11, 1, 20, 0, tzinfo=__import__("datetime").timezone(__import__("datetime").timedelta(hours=5, minutes=30))))
    assert os.path.isfile(out_file)
    with open(out_file, encoding="utf-8") as f:
        doc = json.load(f)
    assert doc["session"] == session
    assert doc["timing"] == "pre_session_frozen_before_0915_ist"
    assert len(doc["rows"]) == 3
    for r in doc["rows"]:
        assert r["ledger_key"] == f"{session}|{r['symbol']}|{r['lane']}|{r['version']}"
        # Unproven features must not light ACT
        assert r["status"] == "STALK"
        assert not r["act_ok"]


def test_registry_gate_blocks_act():
    # An unregistered or unproven feature must return False for can_act
    assert LN.can_act_for_lane("F17_LEADER_N10") is False
    assert LN.can_act_for_lane("F11_INSIDER") is False
    assert LN.can_act_for_lane("F12_DEALS") is False
    assert LN.can_act_for_lane("UNKNOWN_LANE") is False


def test_auto_demotion_at_negative_25_r():
    # 20 trades averaging -0.30R (< -0.25R) -> demoted!
    bad_trades = [{"lane": "F17_LEADER_N10", "version": "v1.0.0", "net_r": -0.30} for _ in range(20)]
    demoted, r = LN.check_auto_demotion(bad_trades)
    assert demoted is True
    assert r == pytest.approx(-0.30, abs=1e-3)

    # 20 trades averaging +0.10R (>= -0.25R) -> not demoted
    good_trades = [{"lane": "F17_LEADER_N10", "version": "v1.0.0", "net_r": 0.10} for _ in range(20)]
    demoted2, r2 = LN.check_auto_demotion(good_trades)
    assert demoted2 is False
    assert r2 == pytest.approx(0.10, abs=1e-3)

    # Fewer than 20 trades -> not demoted yet
    few_trades = [{"lane": "F17_LEADER_N10", "version": "v1.0.0", "net_r": -0.50} for _ in range(10)]
    demoted3, _ = LN.check_auto_demotion(few_trades)
    assert demoted3 is False


def test_trade_through_parity_e3_limit():
    entry, stop = 100.0, 95.0
    hi = [102.0, 102.0, 102.0, 102.0, 105.0]
    lo_touch = [100.0, 100.0, 100.0, 100.0, 100.0]  # low touched 100.0 exactly (no trade through)
    cl = [101.0, 101.0, 101.0, 101.0, 105.0]
    op = [101.0, 101.0, 101.0, 101.0, 101.0]

    # 1. Touch only without trade-through (low == 100.0, open == 101.0) -> NOT filled!
    res_touch = SL.resolve_trade(entry, stop, hi, lo_touch, cl, rule="hold5", fill_mode="E3", op=op)
    assert res_touch == dict(void="not filled", day=1)

    # 2. Trade-through by 1 tick (0.05): low == 99.95 <= 100.0 - 0.05 -> FILLED!
    lo_through = [99.95, 100.0, 100.0, 100.0, 100.0]
    res_through = SL.resolve_trade(entry, stop, hi, lo_through, cl, rule="hold5", fill_mode="E3", op=op)
    assert res_through is not None and "void" not in res_through
    assert res_through["exit"] == "day5"

    # 3. Gap down at open (open < entry) -> FILLED at open!
    op_gap = [98.0, 100.0, 100.0, 100.0, 100.0]
    res_gap = SL.resolve_trade(entry, stop, hi, lo_touch, cl, rule="hold5", fill_mode="E3", op=op_gap)
    assert res_gap is not None and "void" not in res_gap

    # 4. Locked circuit on day 1 (high == low): buy limit CANNOT fill!
    hi_locked = [98.0, 100.0, 100.0, 100.0, 100.0]
    lo_locked = [98.0, 100.0, 100.0, 100.0, 100.0]
    op_locked = [98.0, 100.0, 100.0, 100.0, 100.0]
    res_locked = SL.resolve_trade(entry, stop, hi_locked, lo_locked, cl, rule="hold5", fill_mode="E3", op=op_locked)
    assert res_locked == dict(void="not filled", day=1)


# ---------------------------------------------------------------- RB_LANES round-2 fixes (2026-11-01)
import datetime as dt
import hashlib

import pandas as pd

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NIGHT = dt.datetime(2026, 11, 1, 20, 0, tzinfo=IST)          # the night before session 2026-11-02
SESSIONS = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10",
            "2026-11-11", "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17"]


def _cand(symbol="TATAMOTORS", lane="F17_LEADER_N10", entry=950.0, stop=920.0, **kw):
    return dict(symbol=symbol, lane=lane, entry=entry, stop=stop, status="ACT", **kw)


def _frames(dates, syms, ohlc):
    """ohlc: {symbol: [(open, high, low, close), ...]} aligned to dates -> the snipe_ledger.resolve_pending frame shape."""
    return {k: pd.DataFrame({s: [row[j] for row in ohlc[s]] for s in syms}, index=dates) for k, j in (("open", 0), ("high", 1), ("low", 2), ("close", 3))}


def _bars(stop_on=None):
    flat = [(101.0, 102.0, 100.5, 101.0)] * 12
    if stop_on is not None:                                    # day `stop_on` (1-based from the entry session) trades through the 95 stop
        flat[stop_on - 1] = (101.0, 101.5, 94.0, 96.0)
    return flat


def test_frozen_write_once_refuses_an_overwrite(tmp_path):
    p = LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path), now=NIGHT)
    before = open(p, "rb").read()
    with pytest.raises(FileExistsError):
        LN.write_frozen_pre_session_decisions("2026-11-02", [_cand(entry=1.0)], out_dir=str(tmp_path), now=NIGHT)
    assert open(p, "rb").read() == before


def test_freeze_excludes_rows_without_a_usable_plan_and_states_the_reason(tmp_path):
    """UX-P0: 74 EP / 9 WASHOUT frozen rows were UNRESOLVABLE because the producer froze rows whose plan was null.
    A fresh freeze may only carry entry > stop > 0; every other row is excluded with the reason recorded in the file."""
    cands = [
        _cand("NULLPLAN", "EP", entry=None, stop=None, lifecycle_state="INVALIDATED"),
        _cand("STOPOVER", "EP", entry=100.0, stop=101.0, lifecycle_state="ARMED"),
        _cand("ZEROSTOP", "EP", entry=100.0, stop=0.0, lifecycle_state="FORMING"),
        _cand("GOOD", "EP", entry=100.0, stop=95.0),
        _cand("STALE", "WASHOUT", entry=100.0, stop=95.0, stale=True, stale_sources=["archetypes"]),
        _cand("GOODWASH", "WASHOUT", entry=50.0, stop=47.5),
    ]
    p = LN.write_frozen_pre_session_decisions("2026-11-02", cands, out_dir=str(tmp_path), now=NIGHT)
    doc = json.load(open(p, encoding="utf-8"))
    assert [r["symbol"] for r in doc["rows"]] == ["GOOD", "GOODWASH"]
    assert all(r["entry"] > r["stop"] > 0 for r in doc["rows"])
    assert doc["rows_seen"] == 6 and doc["candidates_count"] == 2 and doc["excluded_count"] == 4
    reasons = {r["symbol"]: r["reason"] for r in doc["excluded_rows"]}
    assert "no entry/stop pair" in reasons["NULLPLAN"] and "lifecycle INVALIDATED" in reasons["NULLPLAN"]
    assert "stop 101 is not under the entry 100" in reasons["STOPOVER"]
    assert "no entry/stop pair" in reasons["ZEROSTOP"]
    assert "stale source(s): archetypes" in reasons["STALE"]
    idx = [json.loads(x) for x in open(os.path.join(str(tmp_path), "lanes_index.jsonl"), encoding="utf-8") if x.strip()][-1]
    assert idx["rows"] == 2 and idx["excluded"] == 4


def _run_nightly(tmp_path, source, candidates=None):
    return LN.run("2026-11-02", candidates=candidates or [_cand()], now=NIGHT, out_dir=str(tmp_path),
                  ledger_path=str(tmp_path / "ledger.jsonl"), source_session=source)


def test_run_fresh_write_is_written_and_stamps_the_source(tmp_path):
    res = _run_nightly(tmp_path, "2026-10-30")
    assert res["status"] == "WRITTEN"
    assert json.load(open(res["decisions"], encoding="utf-8"))["source_session"] == "2026-10-30"


def test_run_same_source_rerun_is_already_frozen_and_never_overwrites(tmp_path):
    first = _run_nightly(tmp_path, "2026-10-30")
    before = open(first["decisions"], "rb").read()
    again = _run_nightly(tmp_path, "2026-10-30", candidates=[_cand(entry=1.0)])
    assert again["status"] == "ALREADY_FROZEN"
    assert again["generated_at"] == json.loads(before)["generated_at"]
    assert open(first["decisions"], "rb").read() == before


def test_run_different_source_existing_file_is_refused_and_names_the_file(tmp_path):
    first = _run_nightly(tmp_path, "2026-10-29")
    before = open(first["decisions"], "rb").read()
    res = _run_nightly(tmp_path, "2026-10-30")
    assert res["status"] == "REFUSED"
    assert first["decisions"] in res["reason"] and "2026-10-29" in res["reason"]
    assert open(first["decisions"], "rb").read() == before


def test_run_existing_file_with_no_recorded_source_is_refused(tmp_path):
    LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path), now=NIGHT)   # written without a source_session
    res = _run_nightly(tmp_path, "2026-10-30")
    assert res["status"] == "REFUSED" and "not recorded" in res["reason"]


def test_frozen_write_is_refused_at_or_after_0915_ist_unless_replay_and_the_replay_is_recorded(tmp_path):
    late = dt.datetime(2026, 11, 2, 9, 15, 0, tzinfo=IST)
    with pytest.raises(LN.LateWriteError):
        LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path), now=late)
    assert not (tmp_path / "decisions_2026-11-02.json").exists()
    assert LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path / "ok"), now=dt.datetime(2026, 11, 2, 9, 14, 59, tzinfo=IST))
    p = LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path), now=late, replay=True)
    doc = json.load(open(p, encoding="utf-8"))
    assert doc["replay"] is True
    idx = [json.loads(x) for x in open(tmp_path / "lanes_index.jsonl", encoding="utf-8")]
    assert idx[-1]["replay"] is True and idx[-1]["session"] == "2026-11-02" and idx[-1]["sha256"] == hashlib.sha256(open(p, "rb").read()).hexdigest()


def test_generated_at_is_the_real_write_time_not_a_fixed_0845(tmp_path):
    p = LN.write_frozen_pre_session_decisions("2026-11-02", [_cand()], out_dir=str(tmp_path), now=NIGHT)
    doc = json.load(open(p, encoding="utf-8"))
    assert doc["generated_at"] == NIGHT.isoformat(timespec="seconds") and doc["rows"][0]["created_at"] == doc["generated_at"]
    assert "T08:45" not in doc["generated_at"]


def test_every_lane_stays_closed_for_act_and_size_on_the_registry_and_gets_a_reason():
    for lane_id in LN.SURVIVING_LANES:
        assert LN.lane_gate(lane_id) [0] is False and LN.lane_gate(lane_id, cell="c1")[0] is False
        assert LN.can_act_for_lane(lane_id) is False
    assert "UNTESTED" in LN.lane_gate("F17_LEADER_N10")[1] and "UNTESTED" in LN.lane_gate("WASHOUT")[1]
    assert "UNPROVEN" in LN.lane_gate("EP")[1]                    # ep is already in the registry as UNPROVEN


def test_act_and_size_need_can_promote_for_the_lane_and_cell(tmp_path):
    evidence = tmp_path / "evidence.txt"
    evidence.write_text("washout forward study: n=350, ci low 0.05", encoding="utf-8")
    feat = dict(id="washout", status="PROVEN", n=350, ciLow=0.05, last12mMeanR=0.1, source=str(evidence))
    reg = tmp_path / "reg.json"
    reg.write_text(json.dumps(dict(features=[feat])), encoding="utf-8")
    ok, reason = LN.lane_gate("WASHOUT", registry_path=str(reg))
    assert ok and "can_promote passed" in reason
    p = LN.write_frozen_pre_session_decisions("2026-11-02", [_cand("RELIANCE", "WASHOUT", 2700.0, 2600.0)], out_dir=str(tmp_path / "out"),
                                              registry_path=str(reg), now=NIGHT)
    row = json.load(open(p, encoding="utf-8"))["rows"][0]
    assert row["act_ok"] is True and row["status"] == "ACT" and row["size_mult"] == 1.0
    reg.write_text(json.dumps(dict(features=[dict(feat, ciLow=-0.01)])), encoding="utf-8")
    RG._CACHE.clear()
    ok, reason = LN.lane_gate("WASHOUT", registry_path=str(reg))
    assert ok is False and "can_promote failed" in reason
    p = LN.write_frozen_pre_session_decisions("2026-11-03", [_cand("RELIANCE", "WASHOUT", 2700.0, 2600.0)], out_dir=str(tmp_path / "out2"),
                                              registry_path=str(reg), now=dt.datetime(2026, 11, 2, 20, 0, tzinfo=IST))
    row = json.load(open(p, encoding="utf-8"))["rows"][0]
    assert row["status"] == "STALK" and row["size_mult"] == 0.0


def test_forward_ledger_resolves_two_sessions_forward_with_the_snipe_fill_rules(tmp_path):
    ledger = str(tmp_path / "lanes_ledger.jsonl")
    recs = [dict(v=1, key=LN.format_ledger_key(s, sym, "WASHOUT", "v1.0.0"), session=s, symbol=sym, lane="WASHOUT", version="v1.0.0", status="STALK",
                 act_ok=False, size_mult=0.0, entry=100.0, stop=95.0, entry_mode="E2", exit_rule="X5", outcome=None)
            for s, sym in (("2026-11-02", "AAA"), ("2026-11-03", "BBB"))]
    LN.append_lane_ledger(recs, ledger)
    ohlc = {"AAA": _bars(stop_on=3), "BBB": _bars()}
    frames = _frames(SESSIONS, ["AAA", "BBB"], ohlc)
    early = LN.resolve_lane_ledger("2026-11-05", frames, ledger)            # bars before 11-05 only: X5 needs 10 sessions, nothing resolves yet
    assert early["resolved"] == 0 and early["pending"] == 2
    late = LN.resolve_lane_ledger("2026-11-17", frames, ledger)            # 11 bars before 11-17: both windows are complete
    assert late["resolved"] == 2 and late["voided"] == 0
    rows = {r["symbol"]: r for r in LN._read_jsonl(ledger)}
    assert rows["AAA"]["outcome"]["exit"] == "stop" and rows["AAA"]["outcome"]["resolved_session"] == "2026-11-04"
    expected = SL.resolve_trade(100.0, 95.0, [b[1] for b in ohlc["AAA"][:10]], [b[2] for b in ohlc["AAA"][:10]],
                                [b[3] for b in ohlc["AAA"][:10]], rule="X5", fill_mode="E2", op=[b[0] for b in ohlc["AAA"][:10]])
    assert rows["AAA"]["outcome"]["netR"] == expected["netR"]
    hist = LN.resolved_history("2026-11-17", ledger)
    assert [h["symbol"] for h in hist] == ["AAA", "BBB"]


def test_forward_history_auto_demotes_the_lane_in_the_next_frozen_decision(tmp_path):
    ledger = str(tmp_path / "lanes_ledger.jsonl")
    recs = []
    for i in range(20):
        s = f"2026-10-{i + 1:02d}"
        recs.append(dict(v=1, key=f"{s}|X{i}|WASHOUT|{LN.SURVIVING_LANES['WASHOUT'].version}", session=s, symbol=f"X{i}", lane="WASHOUT", version=LN.SURVIVING_LANES['WASHOUT'].version, status="STALK", act_ok=False,
                         size_mult=0.0, entry=100.0, stop=95.0, entry_mode="E2", exit_rule="X5", outcome=dict(void=False, netR=-0.30, exit="stop")))
    LN._write_jsonl(ledger, recs)
    hist = LN.resolved_history("2026-11-02", ledger)
    assert len(hist) == 20
    p = LN.write_frozen_pre_session_decisions("2026-11-02", [_cand("RELIANCE", "WASHOUT", 2700.0, 2600.0)], trade_history=hist,
                                              out_dir=str(tmp_path), now=NIGHT)
    row = json.load(open(p, encoding="utf-8"))["rows"][0]
    assert row["demoted"] is True and row["status"] == "DEMOTED" and row["maturity"] == "CONTRADICTED" and row["size_mult"] == 0.0


def test_run_resolves_then_writes_once_appends_the_paper_rows_and_refuses_the_second_write(tmp_path):
    ledger = str(tmp_path / "lanes_ledger.jsonl")
    frames = _frames(SESSIONS, ["AAA", "BBB"], {"AAA": _bars(stop_on=3), "BBB": _bars()})
    cands = [_cand("AAA", "WASHOUT", 100.0, 95.0)]
    first = LN.run("2026-11-17", frames=frames, candidates=cands, now=dt.datetime(2026, 11, 16, 20, 0, tzinfo=IST), out_dir=str(tmp_path / "d"),
                   ledger_path=ledger)
    assert first["status"] == "WRITTEN" and first["ledger_added"] == {"added": 1, "existing": 0}
    second = LN.run("2026-11-17", frames=frames, candidates=cands, now=dt.datetime(2026, 11, 16, 20, 0, tzinfo=IST), out_dir=str(tmp_path / "d"),
                    ledger_path=ledger)
    assert second["status"] == "REFUSED" and "never overwritten" in second["reason"]
    assert len(LN._read_jsonl(ledger)) == 1


def test_e3_gap_open_through_the_stop_is_booked_as_a_stop_at_the_open_not_a_void():
    r = SL.resolve_trade(100.0, 95.0, [101.0] * 5, [94.0] * 5, [101.0] * 5, rule="hold5", fill_mode="E3", op=[93.0] + [101.0] * 4)
    assert "void" not in r and r["exit"] == "stop" and r["day"] == 1 and r["price"] == 93.0 and r["grossR"] == 0.0
    assert r["netR"] == pytest.approx(-(0.001 + 0.0015) * 93.0 / 5.0)
