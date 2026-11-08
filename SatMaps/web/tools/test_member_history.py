"""member_history: 20-session per-member d1 / r5 arrays as of each session, no look-ahead, nulls on bad or missing prices.

Synthetic data only (no bhav store, no web/public/data). The file round-trip writes under tmp_path.
"""
import ast
import datetime as dt
import json
from datetime import date, timedelta
from pathlib import Path

import member_history as MH
import refresh_all as R
import stamps as S


def _cal(n=40, start=date(2026, 8, 3)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _closes(cal, seed):
    """Deterministic, varied closes so every return is different."""
    return {d: round(100 + i * 0.7 + (((i * seed) % 7) - 3) * 1.1, 2) for i, d in enumerate(cal)}


def _opens(closes):
    return {d: c for d, c in closes.items()}  # open = close: no split-like gaps, so bad_days only flags real spikes


def test_payload_has_twenty_sessions_and_twenty_values_per_member():
    cal = _cal(40)
    session = cal[-1]
    closes = {"AAA": _closes(cal, 3), "BBB": _closes(cal, 5)}
    out = MH.compute(session, closes, {s: _opens(c) for s, c in closes.items()}, cal)
    assert len(out["dates"]) == 20
    assert out["dates"] == cal[-20:]
    assert out["n"] == 2 and set(out["members"]) == {"AAA", "BBB"}
    for m in out["members"].values():
        assert len(m["d1"]) == 20 and len(m["r5"]) == 20
        assert all(v is None or round(v, 2) == v for v in m["d1"] + m["r5"])


def test_no_look_ahead_truncating_history_at_t_leaves_values_up_to_t_identical():
    cal = _cal(40)
    S, t = cal[-1], cal[-8]
    full_c = {"AAA": _closes(cal, 3), "BBB": _closes(cal, 5)}
    # a large move after t must not change anything dated t or earlier
    spiked = {s: {d: (c * 3 if d > t else c) for d, c in cs.items()} for s, cs in full_c.items()}
    full = MH.compute(S, spiked, {s: _opens(c) for s, c in spiked.items()}, cal)

    cut_cal = cal[: cal.index(t) + 1]
    cut_c = {s: {d: c for d, c in cs.items() if d <= t} for s, cs in full_c.items()}
    cut = MH.compute(t, cut_c, {s: _opens(c) for s, c in cut_c.items()}, cut_cal)

    overlap = [d for d in cut["dates"] if d in full["dates"]]
    assert len(overlap) >= 10   # t is 7 sessions before S: 13 dates of the cut window sit inside S's window
    for sym in cut["members"]:
        for d in overlap:
            i_full, i_cut = full["dates"].index(d), cut["dates"].index(d)
            assert full["members"][sym]["d1"][i_full] == cut["members"][sym]["d1"][i_cut], (sym, d, "d1")
            assert full["members"][sym]["r5"][i_full] == cut["members"][sym]["r5"][i_cut], (sym, d, "r5")


def test_five_session_return_is_against_five_market_sessions_earlier():
    cal = _cal(30)
    c = _closes(cal, 3)
    out = MH.compute(cal[-1], {"AAA": c}, {}, cal)
    i = cal.index(cal[-1])
    want = round((c[cal[i]] / c[cal[i - 5]] - 1) * 100, 2)
    assert out["members"]["AAA"]["r5"][-1] == want
    want1 = round((c[cal[i]] / c[cal[i - 1]] - 1) * 100, 2)
    assert out["members"]["AAA"]["d1"][-1] == want1


def test_bad_price_day_is_null_on_that_day_and_the_day_after():
    cal = _cal(30)
    c = _closes(cal, 3)
    k = cal[-10]
    c[k] = c[cal[cal.index(k) - 1]] * 1.6   # a 60% jump with no matching open: a bad price
    out = MH.compute(cal[-1], {"AAA": c}, {"AAA": {d: c[d] for d in c}}, cal)
    dates, m = out["dates"], out["members"]["AAA"]
    assert m["d1"][dates.index(k)] is None
    assert m["d1"][dates.index(cal[cal.index(k) + 1])] is None
    assert m["r5"][dates.index(k)] is None


def test_missing_session_gives_null_not_a_return_across_the_gap():
    cal = _cal(30)
    c = _closes(cal, 3)
    gap = cal[-6]
    del c[gap]
    out = MH.compute(cal[-1], {"AAA": c}, {}, cal)
    dates, m = out["dates"], out["members"]["AAA"]
    assert m["d1"][dates.index(gap)] is None
    assert m["d1"][dates.index(cal[cal.index(gap) + 1])] is None


def test_write_round_trip_under_tmp_path(tmp_path):
    cal = _cal(30)
    out = MH.compute(cal[-1], {"AAA": _closes(cal, 3)}, {}, cal)
    p = tmp_path / "member_history.json"
    size = MH.write(out, str(p))
    assert size == p.stat().st_size and size > 0
    assert json.loads(p.read_text(encoding="utf-8"))["members"]["AAA"]["d1"] == out["members"]["AAA"]["d1"]
    assert not (tmp_path / "member_history.json.tmp").exists()


# ---- nightly wiring (refresh_all.member_history_step): non-fatal, named step, stamped as a registered output ----

def test_member_history_step_runs_the_builder_and_stamps_its_output(monkeypatch):
    calls = []
    monkeypatch.setattr(R, "run", lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R, "stamp_step_output", lambda label, out_file, E, run_id: calls.append(("stamp", out_file)))
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.member_history_step(dt.date(2026, 10, 30), {}, "run-1")
    assert calls[0][0] == "member history"
    assert Path(calls[0][1][1]).name == "member_history.py" and calls[0][1][-2:] == ["--session", "2026-10-30"]
    assert calls[1] == ("stamp", "member_history.json")
    assert R._BUILD["steps"][-1] == {"step": "member history", "status": "OK", "reason": ""}


def test_member_history_failure_is_a_named_failed_step_and_the_run_goes_on(monkeypatch):
    stamped = []

    def boom(label, args, cwd=None, env=None):
        raise RuntimeError("member history failed (exit 1)")

    monkeypatch.setattr(R, "run", boom)
    monkeypatch.setattr(R, "stamp_step_output", lambda *a, **k: stamped.append(a))
    monkeypatch.setattr(R, "log", lambda *a: None)
    R.reset_build()
    R.member_history_step(dt.date(2026, 10, 30), {}, "run-1")          # must not raise
    step = R._BUILD["steps"][-1]
    assert step["step"] == "member history" and step["status"] == "FAILED" and "exit 1" in step["reason"]
    assert "member history" in R.failed_steps() and stamped == []     # not stamped: the previous file keeps its old _meta


def test_member_history_runs_after_features_and_before_presence_and_decisions():
    tree = ast.parse(Path(R.__file__).read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    lines = {n.value.func.id: n.lineno for n in ast.walk(main)
             if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)}
    assert lines["features_step"] < lines["member_history_step"] < lines["w2_wire"] < lines["decisions_step"]


def test_member_history_output_is_a_registered_stamped_output_not_a_checked_file(tmp_path, monkeypatch):
    assert S.OUTPUTS["member_history.json"] == ("web/tools/member_history.py", ["bhavcopy"])
    assert "member_history.json" not in S.FILES                        # check_stamps only enforces FILES; this one is stamped per step
    monkeypatch.setattr(S, "source_dates", lambda d: {"bhavcopy": dict(label="NSE bhavcopy", as_of="2026-09-28", max_lag=0)})
    cal = _cal(40)
    MH.write(MH.compute(cal[-1], {"AAA": _closes(cal, 3)}, {}, cal), str(tmp_path / "member_history.json"))
    meta = S.stamp_output(str(tmp_path), "member_history.json", dt.date.fromisoformat(cal[-1]), "run-h")
    assert meta["builder"] == "web/tools/member_history.py" and meta["status"] == "OK"
    assert meta["sources"] == [{"id": "bhavcopy", "as_of": "2026-09-28"}]
    back = json.loads((tmp_path / "member_history.json").read_text(encoding="utf-8"))
    assert back["_meta"]["run_id"] == "run-h" and len(back["dates"]) == 20 and back["members"]["AAA"]["d1"][-1] is not None
