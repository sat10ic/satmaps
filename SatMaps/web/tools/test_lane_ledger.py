"""RB_LANES per-lane forward paper: write-once entries, cut-off exclusion, snipe_ledger parity, seeded controls, nightly order,
LAB teacher lanes. All fixtures are synthetic and written under tmp_path only."""
import datetime as dt
import inspect
import json
import os
import sys
import types

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import lane_ledger as LL  # noqa: E402
import lanes as LN  # noqa: E402
import refresh_all as R  # noqa: E402
import snipe_ledger as SL  # noqa: E402

DATES = [f"2026-10-{d:02d}" for d in range(1, 31)]
ENTRY_I = 20                     # 2026-10-21
SYMS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"]
OHLC = dict(open=100.0, high=101.5, low=98.5, close=100.0)


def _frames(symbol_bars=None, turnover=6000.0):
    """30 sessions x 7 symbols; all bars 100/101.5/98.5/100, same tier and ADR band unless `symbol_bars` overrides one symbol."""
    bars = {s: [[OHLC["open"], OHLC["high"], OHLC["low"], OHLC["close"]] for _ in DATES] for s in SYMS}
    for sym, rows in (symbol_bars or {}).items():
        bars[sym] = rows
    out = {}
    for k, j in (("open", 0), ("high", 1), ("low", 2), ("close", 3)):
        out[k] = pd.DataFrame({s: [r[j] for r in bars[s]] for s in SYMS}, index=DATES)
    out["turnover_lacs"] = pd.DataFrame({s: [turnover] * len(DATES) for s in SYMS}, index=DATES)
    return out


def _decision(session="2026-10-21", symbol="AAA", lane="EP", entry=100.0, stop=95.0, mode="E2", rule="X5",
              kind="setup", teacher=None, setup=None, row_id=None, router_state="RECOVERY", size_mult=0.0,
              exit_policy=None, trigger=None, strategy_version="v1.1.0"):
    return dict(session=session, symbol=symbol, lane=lane, version=strategy_version, ledger_key=f"{session}|{symbol}|{lane}|v",
                maturity="EXPERIMENTAL", status="STALK", reason="test", size_mult=size_mult, entry=entry, stop=stop,
                entry_mode=mode, exit_rule=rule, exit_policy=exit_policy or rule, liquidity_tier="ge50cr", horizon=10,
                rank=1, demoted=False, rolling_20_r=None, act_ok=False, kind=kind, setup=setup or lane, teacher=teacher,
                row_id=row_id or f"{session}|security:{symbol}|{lane}", router_state=router_state, created_at="2026-10-20T12:00:00+05:30")


def _write_frozen(directory, session, rows, generated_at="2026-10-20T12:00:00+05:30", replay=False):
    os.makedirs(directory, exist_ok=True)
    doc = dict(schema="satmaps-lanes-decisions-1", session=session, source_session="2026-10-20", generated_at=generated_at,
               generated=generated_at, timing="pre_session_frozen_before_0915_ist", replay=replay, lanes_count=5,
               router_state=rows[0].get("router_state") if rows else None, candidates_count=len(rows), rows=rows)
    path = os.path.join(directory, f"decisions_{session}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    return path


def _run(tmp_path, frames, rows=None, asof=DATES[-1], decisions_json=None):
    dec = tmp_path / "decisions"
    led = tmp_path / "ledgers"
    _write_frozen(str(dec), "2026-10-21", rows or [_decision()])
    summary = tmp_path / "lane_ledgers.json"
    if decisions_json is None:
        decisions_json = tmp_path / "decisions.json"
        decisions_json.write_text(json.dumps(dict(session="2026-10-21", rows=rows or [_decision()])), encoding="utf-8")
    res = LL.run(asof, frames=frames, lane_dir=str(led), decisions_dir=str(dec), summary_path=str(summary),
                 decisions_json=str(decisions_json), flags=set())
    return res, led, summary


def _ledger_rows(led, lane="EP"):
    return [json.loads(x) for x in open(os.path.join(str(led), f"{lane}.jsonl"), encoding="utf-8")]


def test_the_frozen_entry_is_written_once_and_resolved_by_snipe_ledger_exactly(tmp_path):
    bars = [[100, 101.5, 98.5, 100] for _ in DATES]
    bars[ENTRY_I] = [101.0, 102.0, 99.0, 101.0]
    bars[ENTRY_I + 3] = [100.0, 101.0, 94.0, 96.0]
    frames = _frames({"AAA": bars})
    res, led, summary = _run(tmp_path, frames)
    assert res["entries_added"] == 1 and res["resolved"] == 1 and res["open"] == 0
    rows = _ledger_rows(led)
    entry = next(r for r in rows if r["type"] == "entry")
    resolution = next(r for r in rows if r["type"] == "resolution")
    assert entry["entry_rule"] == "E2" and entry["exit_rule"] == "X5" and entry["sizing"] == "attention-only"
    assert entry["row_id"] == "2026-10-21|security:AAA|EP" and entry["router_state"] == "RECOVERY"
    expected = SL.resolve_trade(100.0, 95.0, frames["high"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0],
                                frames["low"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0],
                                frames["close"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0], rule="X5", fill_mode="E2",
                                op=frames["open"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0], liquidity_tier="ge50cr")
    assert resolution["netR"] == expected["netR"] and resolution["grossR"] == expected["grossR"]
    assert resolution["costR"] == expected["costR"] and resolution["exit"] == expected["exit"]
    assert resolution["fill_price"] == 101.0 and resolution["days_held"] == expected["day"]
    assert resolution["maeR"] is not None and resolution["mfeR"] is not None
    assert len(resolution["controls"]) == 5 and resolution["liftR"] is not None
    summ = json.load(open(summary, encoding="utf-8"))
    ep = summ["lanes"]["EP"]
    assert ep["n_frozen"] == 1 and ep["n_filled"] == 1 and ep["net_r"]["n"] == 1
    assert ep["lift"]["n"] == 1 and ep["first_session"] == "2026-10-21" and ep["last_session"] == "2026-10-21"
    assert ep["sizing"] == {"pilot": 0, "attention_only": 1}
    assert "frozen" in ep["note"]


def test_the_second_run_rewrites_nothing_and_never_adds_a_second_resolution(tmp_path):
    frames = _frames()
    _, led, _ = _run(tmp_path, frames)
    path = os.path.join(str(led), "EP.jsonl")
    before = open(path, "rb").read()
    LL.run(DATES[-1], frames=frames, lane_dir=str(led), decisions_dir=str(tmp_path / "decisions"),
           summary_path=str(tmp_path / "lane_ledgers.json"), decisions_json=str(tmp_path / "decisions.json"), flags=set())
    assert open(path, "rb").read() == before
    rows = _ledger_rows(led)
    assert sum(1 for r in rows if r["type"] == "entry") == 1
    assert sum(1 for r in rows if r["type"] == "resolution") == 1


def test_a_correction_is_appended_and_the_original_bytes_survive(tmp_path):
    frames = _frames()
    _, led, _ = _run(tmp_path, frames)
    path = os.path.join(str(led), "EP.jsonl")
    before = open(path, "rb").read()
    LL.append_correction("2026-10-21|AAA|EP", "EP", DATES[-1], dict(state="RESOLVED", filled=True, netR=-9.0), "test correction",
                         lane_dir=str(led))
    after = open(path, "rb").read()
    assert after.startswith(before)
    assert json.loads(after.splitlines()[-1])["type"] == "correction"


def test_a_replay_late_or_unstamped_frozen_file_is_excluded_and_counted(tmp_path):
    d = tmp_path / "decisions"
    _write_frozen(str(d), "2026-10-21", [_decision()], generated_at="2026-10-21T09:15:00+05:30")       # late
    _write_frozen(str(d), "2026-10-22", [_decision(session="2026-10-22")], replay=True)               # replay
    _write_frozen(str(d), "2026-10-23", [_decision(session="2026-10-23")], generated_at=None)          # unstamped
    good = _write_frozen(str(d), "2026-10-24", [_decision(session="2026-10-24")])                      # qualifies
    assert os.path.exists(good)
    entries, report = LL.collect_entries(str(d))
    assert report["files_total"] == 4 and report["files_qualified"] == 1
    assert report["files_late"] == 1 and report["files_replay"] == 1 and report["files_unverified"] == 1
    assert [e["session"] for e in entries] == ["2026-10-24"]
    assert {x["reason"] for x in report["excluded"]} == {"late", "replay", "unverified"}


def test_resolve_parity_for_e1_not_filled_and_e3_time3(tmp_path):
    # E1 buy-stop: the trigger 110 is never touched.
    e1 = _decision(entry=110.0, stop=105.0, mode="E1", rule="X5")
    ctx = LL._frame_context(_frames(), DATES[-1], set())
    r1 = LL.resolve_entry(LL._entry_from_row("2026-10-21", e1, "f.json", None, "RECOVERY")[0], ctx, "2026-10-30T20:00:00+05:30")
    assert r1["state"] == "NOT_FILLED" and r1["filled"] is False and r1["reason"] == "not filled"
    direct = SL.resolve_trade(110.0, 105.0, ctx["A"]["high"][ENTRY_I:ENTRY_I + 10, 0], ctx["A"]["low"][ENTRY_I:ENTRY_I + 10, 0],
                              ctx["A"]["close"][ENTRY_I:ENTRY_I + 10, 0], rule="X5", fill_mode="E1",
                              op=ctx["A"]["open"][ENTRY_I:ENTRY_I + 10, 0], liquidity_tier="ge50cr")
    assert direct["void"] == "not filled"

    # E3 limit: trade-through on day 1, day-3 close below entry + 0.5R -> time3.
    bars = [[100, 101.5, 98.5, 100] for _ in DATES]
    bars[ENTRY_I] = [100.0, 101.0, 99.90, 101.0]
    bars[ENTRY_I + 2] = [100.0, 100.8, 99.8, 100.2]
    frames = _frames({"AAA": bars})
    ctx = LL._frame_context(frames, DATES[-1], set())
    e3 = _decision(entry=100.0, stop=95.0, mode="E3", rule="time3")
    r3 = LL.resolve_entry(LL._entry_from_row("2026-10-21", e3, "f.json", None, "RECOVERY")[0], ctx, "2026-10-30T20:00:00+05:30")
    direct = SL.resolve_trade(100.0, 95.0, frames["high"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0],
                              frames["low"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0], frames["close"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0],
                              rule="time3", fill_mode="E3", op=frames["open"].to_numpy()[ENTRY_I:ENTRY_I + 10, 0], liquidity_tier="ge50cr")
    assert r3["netR"] == direct["netR"] and r3["exit"] == direct["exit"] and r3["day"] == direct["day"]
    assert r3["fill_price"] == 100.0


def test_controls_are_seeded_deterministic_and_match_tier_and_adr_band():
    frames = _frames()
    ctx = LL._frame_context(frames, DATES[-1], set())
    entry = LL._entry_from_row("2026-10-21", _decision(), "f.json", None, "RECOVERY")[0]
    band = LL._adr_band(LL._adr_at(ctx, ctx["cols"]["AAA"], ENTRY_I - 1))
    assert band is not None
    a = LL._select_controls(entry, ctx, ENTRY_I, "ge50cr", band, set())
    b = LL._select_controls(entry, ctx, ENTRY_I, "ge50cr", band, set())
    assert a == b and len(a) == 5 and "AAA" not in a
    assert all(s in SYMS for s in a)
    assert LL._control_seed(entry) == LL._control_seed(dict(entry))
    assert LL._control_seed(dict(entry, trigger=101.0)) != LL._control_seed(entry)


def test_a_row_without_entry_or_stop_is_recorded_and_marked_unresolvable(tmp_path):
    row = _decision()
    row.update(entry=None, stop=None)
    frames = _frames()
    res, led, summary = _run(tmp_path, frames, rows=[row])
    assert res["entries_added"] == 1 and res["open"] == 0
    resolution = next(r for r in _ledger_rows(led) if r["type"] == "resolution")
    assert resolution["state"] == "UNRESOLVABLE" and resolution["filled"] is False
    summ = json.load(open(summary, encoding="utf-8"))
    assert summ["lanes"]["EP"]["n_unresolvable"] == 1 and summ["backfill"]["unresolvable"] == 1


def test_a_fresh_freeze_has_zero_unresolvable_rows(tmp_path):
    """UX-P0: the producer used to freeze rows with a null plan, so the ledger opened 74 EP / 9 WASHOUT rows UNRESOLVABLE.
    A fresh freeze now excludes them with a reason; the ledger from that file carries no unresolvable row."""
    dec = tmp_path / "decisions"
    led = tmp_path / "ledgers"
    rows = [
        _decision(symbol="BADEP", entry=None, stop=None),
        _decision(symbol="OVER", entry=100.0, stop=101.0),
        _decision(symbol="GOODEP", entry=100.0, stop=95.0),
        _decision(symbol="GOODWASH", lane="WASHOUT", entry=50.0, stop=47.5),
    ]
    p = LN.write_frozen_pre_session_decisions("2026-10-21", rows, out_dir=str(dec),
                                              now=dt.datetime(2026, 10, 20, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))))
    doc = json.load(open(p, encoding="utf-8"))
    assert doc["excluded_count"] == 2 and [r["symbol"] for r in doc["rows"]] == ["GOODEP", "GOODWASH"]
    djson = tmp_path / "decisions.json"
    djson.write_text(json.dumps(dict(session="2026-10-21", rows=rows)), encoding="utf-8")
    LL.run("2026-10-30", frames=_frames(), lane_dir=str(led), decisions_dir=str(dec),
           summary_path=str(tmp_path / "lane_ledgers.json"), decisions_json=str(djson), flags=set())
    summ = json.load(open(tmp_path / "lane_ledgers.json", encoding="utf-8"))
    assert summ["backfill"]["unresolvable"] == 0
    assert summ["lanes"]["EP"]["n_unresolvable"] == 0 and summ["lanes"]["WASHOUT"]["n_unresolvable"] == 0


def test_missing_decision_sessions_are_listed(tmp_path):
    """UX-P0: 3-4 Nov were lost; a day with no frozen file must be named, not silently absent."""
    d = tmp_path / "decisions"
    _write_frozen(str(d), "2026-10-21", [_decision()])
    _write_frozen(str(d), "2026-10-23", [_decision(session="2026-10-23")])
    _, report = LL.collect_entries(str(d), asof="2026-10-23")
    assert report["missing_sessions"] == ["2026-10-22", "2026-10-26"]   # between two frozen days, and the next expected freeze
    assert "2026-10-21" not in report["missing_sessions"] and "2026-10-23" not in report["missing_sessions"]
    d2 = tmp_path / "next"
    _write_frozen(str(d2), "2026-10-23", [_decision(session="2026-10-23")])
    _, report2 = LL.collect_entries(str(d2), asof="2026-10-23")
    assert report2["missing_sessions"] == ["2026-10-26"]        # the next session the nightly should have frozen (Fri -> Mon)
    # and the summary the UI reads carries the same list
    LL.run("2026-10-23", frames=_frames(), lane_dir=str(tmp_path / "led"), decisions_dir=str(d2),
           summary_path=str(tmp_path / "s.json"), decisions_json=str(tmp_path / "decisions.json"), flags=set())
    summary = json.load(open(tmp_path / "s.json", encoding="utf-8"))
    assert summary["missing_decision_sessions"] == ["2026-10-26"] and summary["backfill"]["missing_sessions"] == ["2026-10-26"]


def test_teacher_lanes_are_frozen_as_attention_only_forward_paper(tmp_path):
    decisions = tmp_path / "decisions.json"
    row = dict(session="2026-10-21", subject_kind="security", subject="AAA", lane="SAKATA_DALTON:SAKATA_UR_ARCH",
               lifecycle_state="ARMED", plan=dict(entry=100.0, stop=95.0), capacity=dict(mdvt_cr=60.0), cell=None,
               variant="SAKATA_UR_ARCH", strategy_version="SAKATA_UR_ARCH@teachers-1", row_id="2026-10-21|security:AAA|SAKATA_DALTON:SAKATA_UR_ARCH",
               exit_policy=dict(text="SAKATA_PIVOT_LOW_TRAIL"), horizon=dict(sessions=8))
    decisions.write_text(json.dumps(dict(session="2026-10-21", regime="CHOPPY", rows=[row])), encoding="utf-8")
    cands = LN.lane_candidates_from_decisions("2026-10-21", path=str(decisions))
    assert len(cands) == 1 and cands[0]["kind"] == "teacher" and cands[0]["entry_mode"] == "E1"
    p = LN.write_frozen_pre_session_decisions("2026-10-21", cands, out_dir=str(tmp_path / "dec"),
                                              now=dt.datetime(2026, 10, 20, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))))
    frozen = json.load(open(p, encoding="utf-8"))["rows"][0]
    assert frozen["status"] == "STALK" and frozen["size_mult"] == 0.0 and frozen["kind"] == "teacher"
    assert frozen["teacher"] == "SAKATA_DALTON" and frozen["router_state"] == "CHOPPY"
    assert frozen["exit_policy"] == "SAKATA_PIVOT_LOW_TRAIL" and frozen["row_id"] == row["row_id"]

    led = tmp_path / "ledgers"
    summary = tmp_path / "lane_ledgers.json"
    LL.run("2026-10-30", frames=_frames(), lane_dir=str(led), decisions_dir=str(tmp_path / "dec"),
           summary_path=str(summary), decisions_json=str(decisions), flags=set())
    assert "SAKATA_DALTON_SAKATA_UR_ARCH.jsonl" in os.listdir(str(led))
    assert json.load(open(summary, encoding="utf-8"))["lanes"]["SAKATA_DALTON:SAKATA_UR_ARCH"]["kind"] == "teacher"


def test_freeze_is_committed_before_a_later_failure_rolls_back(monkeypatch, tmp_path):
    """UX-P0: a later nightly step failing must not cost the frozen decisions. The pre-rollback hook writes the next
    session's file from a fresh decision record and leaves an already-frozen file untouched."""
    monkeypatch.setattr(R, "DATA", str(tmp_path))
    monkeypatch.setattr(R, "log", lambda msg: None)
    (tmp_path / "decisions.json").write_text(json.dumps(dict(session="2026-10-26")), encoding="utf-8")
    calls = []
    dec_dir = tmp_path / "dec"
    fake = types.SimpleNamespace(
        DECISIONS_DIR=str(dec_dir),
        lane_candidates_from_decisions=lambda session: [{"symbol": "AAA", "lane": "EP"}],
        run=lambda nxt, frames=None, candidates=None, source_session=None: (
            calls.append((nxt, frames, candidates, source_session)),
            (dec_dir.mkdir(parents=True, exist_ok=True), (dec_dir / f"decisions_{nxt}.json").write_text(json.dumps({"source_session": "2026-10-26"}), encoding="utf-8")),
            {"status": "WRITTEN"})[-1])
    monkeypatch.setitem(sys.modules, "lanes", fake)
    R.reset_build()
    assert R.freeze_lanes_before_rollback(dt.date(2026, 10, 26), {}) is True
    assert calls == [("2026-10-27", None, [{"symbol": "AAA", "lane": "EP"}], "2026-10-26")]
    assert (dec_dir / "decisions_2026-10-27.json").exists()
    assert any(s["step"] == "lanes" and s["status"] == "OK" for s in R._BUILD["steps"])
    # a second call (the retry after a rollback) sees the committed file and does not rewrite it
    calls.clear()
    assert R.freeze_lanes_before_rollback(dt.date(2026, 10, 26), {}) is True
    assert calls == []
    # a stale decision record is never used to invent a freeze
    (tmp_path / "decisions.json").write_text(json.dumps(dict(session="2026-10-23")), encoding="utf-8")
    (dec_dir / "decisions_2026-10-27.json").unlink()
    assert R.freeze_lanes_before_rollback(dt.date(2026, 10, 26), {}) is False and calls == []
    R.reset_build()


def test_lane_ledgers_summary_is_a_registered_nonfatal_output():
    assert R.stamps.OUTPUTS["lane_ledgers.json"] == ("web/tools/lane_ledger.py", ["prices"])
    assert "lane_ledgers.json" not in R.stamps.FILES


def test_nightly_order_is_after_lanes_and_before_companion():
    src = inspect.getsource(R.main)
    i_lanes = src.index("lanes_step(E, env, run_id)")
    i_ledger = src.index("lane_ledger_step(E, env, run_id)")
    i_companion = src.index("companion_step(E,")
    assert i_lanes < i_ledger < i_companion


def test_lane_ledger_step_is_non_fatal(monkeypatch):
    monkeypatch.setattr(R, "log", lambda msg: None)
    monkeypatch.setattr(R, "stamp_step_output", lambda *a, **k: None)
    monkeypatch.setitem(sys.modules, "regime", types.SimpleNamespace(load_frames=lambda *a, **k: {"close": None}))
    monkeypatch.setitem(sys.modules, "lane_ledger", types.SimpleNamespace(run=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ledger broke"))))
    R.reset_build()
    R.lane_ledger_step(dt.date(2026, 10, 26), {}, "run-1")
    assert R._BUILD["steps"][-1]["step"] == "lane ledger" and R._BUILD["steps"][-1]["status"] == "FAILED"
    assert "ledger broke" in R._BUILD["steps"][-1]["reason"]
