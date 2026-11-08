"""Collector: token gate (no data call), resumable month jobs, 75m derivation, chunk limits, symbol forms. Mocked Dhan only."""
import json
from datetime import date

import pytest

from intraday import bars as B
from intraday import collect as C
from intraday.synth import flat_day

TODAY_LATER = date(2027, 1, 1)   # makes 2026 months closed, so manifest skips apply
GUARD = "a data call was made while the token gate should have stopped the run"
OK = lambda quiet=False: {"status": "VALID"}


def payload_for(day: date, n=3):
    """Dhan-shaped columnar payload: n five-minute bars on day, from 09:15."""
    bars = [B.Bar(B.epoch(day, B.hm("09:15") + 5 * i), 100 + i, 101 + i, 99 + i, 100.5 + i, 10 + i) for i in range(n)]
    return {"open": [b.open for b in bars], "high": [b.high for b in bars], "low": [b.low for b in bars],
            "close": [b.close for b in bars], "volume": [b.volume for b in bars], "timestamp": [b.ts for b in bars]}


def full_session_payload(day: date):
    bars = flat_day(day, "09:15", "15:25", step=5, price=100.0, vol=10.0)
    return {"open": [b.open for b in bars], "high": [b.high for b in bars], "low": [b.low for b in bars],
            "close": [b.close for b in bars], "volume": [b.volume for b in bars], "timestamp": [b.ts for b in bars]}


@pytest.mark.parametrize("status", ["EXPIRED", "NOT_CONFIGURED", "ERROR"])
def test_token_gate_stops_before_any_data_call(monkeypatch, tmp_path, capsys, status):
    def boom(*a, **k):
        raise AssertionError(GUARD)
    monkeypatch.setattr(C.DH, "one_chunk", boom)
    monkeypatch.setattr(C.DH, "security_id", boom)
    monkeypatch.setattr(C.DH, "creds", boom)
    rc = C.main(["--since", "2026-08-03", "--until", "2026-08-05", "--tf", "5", "--symbols", "RELIANCE,TCS",
                 "--out", str(tmp_path)], status_fn=lambda quiet=False: {"status": status}, today=date(2026, 11, 1))
    assert rc == C.EXIT_TOKEN == 2
    assert capsys.readouterr().out.strip() == r"Dhan token expired: run SatMaps\Dhan Login.cmd"
    assert not (tmp_path / "manifest.json").exists()


def test_plan_mode_never_checks_token_or_calls_api(tmp_path, capsys):
    def boom(*a, **k):
        raise AssertionError(GUARD)
    rc = C.main(["--plan", "--since", "2026-08-01", "--tf", "1,5,15,75", "--symbols", "RELIANCE", "--out", str(tmp_path)],
                status_fn=boom, today=date(2026, 11, 1))
    assert rc == 0
    assert "month jobs" in capsys.readouterr().out


def test_resumable_skips_done_months_and_retries_errors(monkeypatch, tmp_path):
    calls = []
    failing = {"aug": True}

    def fake_chunk(client, token, sid, tf, start, end):
        calls.append((sid, tf, start, end))
        if start.startswith("2026-08") and failing["aug"]:
            raise RuntimeError("Dhan 500: upstream busy")
        return payload_for(date.fromisoformat(start))

    monkeypatch.setattr(C.DH, "one_chunk", fake_chunk)
    monkeypatch.setattr(C.DH, "security_id", lambda sym: "2885")
    monkeypatch.setattr(C.DH, "creds", lambda: ("CLIENT-TEST", "TOKEN-TEST"))
    args = ["--since", "2026-07-01", "--until", "2026-08-31", "--tf", "5", "--symbols", "RELIANCE",
            "--no-index", "--rate", "0", "--out", str(tmp_path)]
    assert C.main(args, status_fn=OK, today=TODAY_LATER, sleep=lambda s: None) == 1   # August errored
    man = json.loads((tmp_path / "manifest.json").read_text())["jobs"]
    assert man["5|RELIANCE|2026-07"]["status"] == "done"
    assert man["5|RELIANCE|2026-08"]["status"] == "error"
    assert (tmp_path / "5m" / "RELIANCE" / "2026-07.csv").exists()

    failing["aug"] = False
    calls.clear()
    assert C.main(args, status_fn=OK, today=TODAY_LATER, sleep=lambda s: None) == 0
    assert len(calls) == 1 and calls[0][2].startswith("2026-08")      # July not refetched
    assert (tmp_path / "5m" / "RELIANCE" / "2026-08.csv").exists()


def test_current_month_is_always_refetched(monkeypatch, tmp_path):
    calls = []

    def fake(client, token, sid, tf, start, end):
        calls.append(start)
        return payload_for(date(2026, 10, 1))
    monkeypatch.setattr(C.DH, "one_chunk", fake)
    monkeypatch.setattr(C.DH, "security_id", lambda sym: "1")
    monkeypatch.setattr(C.DH, "creds", lambda: ("C", "T"))
    args = ["--since", "2026-10-01", "--until", "2026-10-31", "--tf", "5", "--symbols", "X", "--no-index",
            "--rate", "0", "--out", str(tmp_path)]
    C.main(args, status_fn=OK, today=date(2026, 10, 15), sleep=lambda s: None)
    C.main(args, status_fn=OK, today=date(2026, 10, 15), sleep=lambda s: None)
    assert len(calls) == 2


def test_token_expiry_mid_run_stops_cleanly(monkeypatch, tmp_path, capsys):
    def expired(*a):
        raise RuntimeError("Dhan 401: token invalid")
    monkeypatch.setattr(C.DH, "one_chunk", expired)
    monkeypatch.setattr(C.DH, "security_id", lambda sym: "1")
    monkeypatch.setattr(C.DH, "creds", lambda: ("C", "T"))
    rc = C.main(["--since", "2026-07-01", "--until", "2026-07-31", "--tf", "5", "--symbols", "X", "--no-index",
                 "--rate", "0", "--out", str(tmp_path)], status_fn=OK, today=TODAY_LATER, sleep=lambda s: None)
    assert rc == 2
    assert "Dhan token expired" in capsys.readouterr().out


def test_75m_is_resampled_from_5m_and_both_written(monkeypatch, tmp_path):
    monkeypatch.setattr(C.DH, "one_chunk", lambda client, token, sid, tf, start, end: full_session_payload(date.fromisoformat(start)))
    monkeypatch.setattr(C.DH, "security_id", lambda sym: "1")
    monkeypatch.setattr(C.DH, "creds", lambda: ("C", "T"))
    rc = C.main(["--since", "2026-07-01", "--until", "2026-07-01", "--tf", "75", "--symbols", "RELIANCE", "--no-index",
                 "--rate", "0", "--out", str(tmp_path)], status_fn=OK, today=TODAY_LATER, sleep=lambda s: None)
    assert rc == 0
    five = B.read_csv(tmp_path / "5m" / "RELIANCE" / "2026-07.csv")
    seventy = B.read_csv(tmp_path / "75m" / "RELIANCE" / "2026-07.csv")
    assert len(five) == 75 and len(seventy) == 5
    assert [b.minute for b in seventy] == [B.hm("09:15"), B.hm("10:30"), B.hm("11:45"), B.hm("13:00"), B.hm("14:15")]


def test_parse_payload_handles_ms_seconds_session_and_duplicates():
    day = date(2026, 8, 3)
    sec = B.epoch(day, B.hm("09:15"))
    pre = B.epoch(day, B.hm("08:55"))
    data = {"open": [1, 1, 1, 1], "high": [2, 2, 2, 2], "low": [0.5] * 4, "close": [1.5] * 4,
            "volume": [5, 5, 5, 5], "timestamp": [sec * 1000, sec, pre, sec]}
    got = C.parse_payload(data)
    assert len(got) == 1 and got[0].minute == B.hm("09:15")


def test_chunks_cover_the_range_within_the_api_window():
    """Second route for the Dhan limit: chunks are at most 90 calendar days inclusive (dhan_history steps +89 days),
    contiguous, no gaps or overlaps. The collector requests one month at a time, far inside this bound."""
    spans = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b in C.DH.chunks("2021-01-01", "2026-10-31")]
    assert spans[0][0] == date(2021, 1, 1) and spans[-1][1] == date(2026, 10, 31)
    for a, b in spans:
        assert (b - a).days + 1 <= 90
    for (_, b), (a2, _) in zip(spans, spans[1:]):
        assert a2.toordinal() == b.toordinal() + 1


def test_resolve_symbols_forms(tmp_path, monkeypatch):
    presence = tmp_path / "presence.json"
    presence.write_text(json.dumps({"rows": [{"s": "BBB", "rank": 2}, {"s": "AAA", "rank": 1}, {"s": "CCC", "rank": 3}]}))
    inplay = tmp_path / "in_play.json"
    inplay.write_text(json.dumps({"rows": [{"s": "X1", "verdict": "IN PLAY"}, {"s": "X2", "verdict": "WATCH"}]}))
    monkeypatch.setattr(C, "PRESENCE", presence)
    monkeypatch.setattr(C, "INPLAY", inplay)
    assert C.resolve_symbols("top2") == ["AAA", "BBB"]
    assert C.resolve_symbols("inplay") == ["X1"]
    lst = tmp_path / "syms.txt"
    lst.write_text("reliance\n# comment\ntcs, reliance\n")
    assert C.resolve_symbols(str(lst)) == ["RELIANCE", "TCS"]
    assert C.resolve_symbols("hdfc, icici ,hdfc") == ["HDFC", "ICICI"]


def test_index_security_id_from_master(tmp_path):
    master = tmp_path / "master.csv"
    master.write_text("SEM_SEGMENT,SEM_TRADING_SYMBOL,SEM_SMST_SECURITY_ID\nE,NIFTY,999\nI,NIFTY,13\nI,NIFTY MIDCAP SELECT,442\n")
    assert C.index_security_id("NIFTY", master) == "13"
    assert C.index_security_id("MIDCAP", master) == "442"
    assert C.index_security_id("NIFTY", tmp_path / "missing.csv") is None


def test_throttle_spaces_calls():
    now = [0.0]
    slept = []
    t = C.Throttle(1.5, clock=lambda: now[0], sleep=lambda s: slept.append(round(s, 3)))
    t.wait()
    now[0] = 0.5
    t.wait()
    now[0] = 5.0
    t.wait()
    assert slept == [1.0]


def test_backoff_retries_429_then_succeeds():
    seq = [RuntimeError("Dhan 429: slow down"), {"open": []}]
    naps = []

    def call(*a):
        item = seq.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    assert C._call_with_retry(call, naps.append) == {"open": []}
    assert naps == [C.BACKOFF_S]
