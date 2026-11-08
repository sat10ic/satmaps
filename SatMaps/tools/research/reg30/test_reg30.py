"""Offline fixtures; no LLM quota, no live network, bounded price-panel tests."""
import datetime as dt
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.feeds import announcements_archive as archive
from tools.feeds import feedlib as fl
from tools.feeds import nifty500_membership as membership
from tools.feeds.nse_http import FeedFetchError
from tools.research.reg30 import dryrun, extract, pdf_text
from tools.research.reg30.common import append_jsonl, jsonl

FIXTURES = Path(__file__).resolve().parents[2] / "feeds/fixtures"


def test_press_release_fixture():
    url = "https://www.niftyindices.com/Press_Release/ind_prs22122022.pdf"
    rows = membership.parse_press_release((FIXTURES / "reg30_press_release.txt").read_text(), url)
    assert [(r["symbol"], r["action"], r["effective_date"]) for r in rows] == [
        ("SAREGAMA", "DROP", "2022-12-30"), ("RAINBOW", "ADD", "2022-12-30")]
    assert all(r["source_url"] == url for r in rows)


def test_membership_half_open_reentry_and_snapshot():
    events = [{"symbol": s, "action": a, "effective_date": d, "source_url": "https://source/" + d}
              for s, a, d in [("A", "ADD", "2022-03-31"), ("A", "DROP", "2021-01-01"), ("A", "ADD", "2019-09-30")]]
    rows, contradictions = membership.reconstruct({"A"}, events + [events[0]], "2026-11-08")
    assert not contradictions
    assert not membership.membership_at(rows, "2019-09-29")
    assert len(membership.membership_at(rows, "2019-09-30")) == 1
    assert not membership.membership_at(rows, "2021-01-01")
    assert len(membership.membership_at(rows, "2022-03-31")) == 1
    assert membership.membership_at(rows, "2026-11-08")[0]["confidence"] == "Certain"
    assert not membership.membership_at(rows, "2026-11-09")
    assert all(r["confidence"] == "Unverified" for r in membership.membership_at(rows, "2026-09-30"))


def test_wrapped_pdf_row_and_revocation():
    text = """Changes shall become effective from March 28, 2024.
1) Nifty 500
The following companies are being included:
1 Johnson Controls - Hitachi Air Conditioning India
Ltd.
JCHAC
2) Nifty 100
The following companies are being included:
1 Other Company OTHER
"""
    rows = membership.parse_press_release(text, "https://fixture/wrapped.pdf")
    assert [(r["symbol"], r["action"]) for r in rows] == [("JCHAC", "ADD")]
    revoke = """Changes shall become effective from March 28, 2024.
1 Nifty 500
Indian Renewable Energy Dev.
Agency Ltd. IREDA Inclusion revoked
V-Guard Industries Ltd. VGUARD Exclusion revoked
2 Nifty Midcap 150
BSE Ltd. BSE Inclusion
"""
    cancelled = membership.parse_press_release(revoke, "https://fixture/revoke.pdf")
    assert [(r["symbol"], r["action"]) for r in cancelled] == [("IREDA", "REVOKE_ADD"), ("VGUARD", "REVOKE_DROP")]
    changes = cancelled + [{**r, "action": r["action"].removeprefix("REVOKE_")} for r in cancelled]
    intervals, errors = membership.reconstruct({"VGUARD"}, changes, "2026-11-08")
    assert not errors
    assert {r["symbol"] for r in membership.membership_at(intervals, "2024-03-28")} == {"VGUARD"}


SUBJECTS = json.loads((FIXTURES / "reg30_subjects.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("subject", SUBJECTS)
def test_regex_subjects(subject):
    result = extract.regex_extract(subject["text"])
    assert result["order_value_cr"] == subject["value"]
    assert result["has_conditional_red_flags"] == subject.get("conditional", False)
    assert result["is_repeat_disclosure"] == subject.get("repeat", False)
    if subject.get("conditional") or subject.get("repeat"):
        assert not result["is_binding_and_new"]


def test_regex_tax_duration_ambiguous_value_and_foreign_currency():
    assert extract.regex_extract(SUBJECTS[1]["text"])["execution_months"] == 24
    assert extract.regex_extract(SUBJECTS[2]["text"])["tax_inclusive_flag"] is False
    assert extract.regex_extract(SUBJECTS[7]["text"])["tax_inclusive_flag"] is True
    assert extract.regex_extract("Bagged order INR 20 crore and INR 30 crore")["order_value_cr"] is None
    assert extract.regex_extract("Received order Rs 56 crore. Work order INR 56 crores.")["order_value_cr"] == 56
    assert extract.regex_extract("Received contract GBP 20 million")["order_value_cr"] is None
    assert extract.regex_extract("Received contract GBP 20 crores")["order_value_cr"] is None


@pytest.mark.parametrize("field,value", [("extra", 1), ("order_value_cr", -1), ("order_value_cr", True),
    ("order_value_cr", float("nan")), ("execution_months", 0), ("event_class", "made-up"),
    ("broadcast_ts", "2026-11-08"), ("broadcast_ts", "2026-11-08T12:00:00"),
    ("counterparty_tier", "BEST"), ("is_binding_and_new", 1)])
def test_schema_rejects_invalid(field, value):
    result = extract.regex_extract("Received order INR 20 crore")
    result[field] = value
    with pytest.raises(ValueError):
        extract.validate(result)


def test_schema_missing_field_and_json_block():
    result = extract.regex_extract("Bagged order Rs 23 crores")
    assert extract.parse_json_block("log\n```json\n" + json.dumps(result) + "\n```") == result
    result.pop("order_value_cr")
    with pytest.raises(ValueError):
        extract.validate(result)


class ArchiveClient:
    def __init__(self, fail_month=None):
        self.calls, self.fail_month = [], fail_month

    def get_json(self, url, params, **kw):
        self.calls.append(params["from_date"])
        day = dt.datetime.strptime(params["from_date"], "%d-%m-%Y")
        if day.month == self.fail_month:
            raise FeedFetchError("fixture outage")
        return [{"symbol": "EXAMPLE", "an_dt": day.strftime("%d-%b-%Y 12:00:00"),
                 "seq_id": day.strftime("%Y%m"), "attchmntText": "New contracts worth Rs 30 crores", "desc": "General Updates"}]


def test_cursor_resume_and_crash_recovery(tmp_path):
    args = dict(out_dir=tmp_path, since=dt.date(2025, 10, 1), until=dt.date(2025, 11, 30))
    first = ArchiveClient(fail_month=10)
    result = archive.run(client=first, **args)
    assert result["status"] == fl.PARTIAL
    assert len(list(jsonl(tmp_path / "announcements_archive.jsonl"))) == 1
    # Simulate an append followed by cursor loss, proving idempotent recovery.
    cursor = fl.read_json(tmp_path / "announcements_archive.cursor.json")
    cursor["months"].pop("2025-11-01:2025-11-30")
    fl.write_json_atomic(tmp_path / "announcements_archive.cursor.json", cursor)
    second = ArchiveClient()
    result = archive.run(client=second, **args)
    assert result["status"] == fl.OK
    rows = list(jsonl(tmp_path / "announcements_archive.jsonl"))
    assert len(rows) == len({r["event_id"] for r in rows}) == 2
    assert all(r["order_like"] for r in rows)
    third = ArchiveClient()
    archive.run(client=third, **args)
    assert third.calls == []


def test_archive_budget_stops_before_network(tmp_path):
    client = ArchiveClient()
    result = archive.run(client=client, out_dir=tmp_path, budget_seconds=0)
    assert not client.calls and len(result["pending_windows"]) == 80


def test_batch_resume_and_provenance(tmp_path):
    source, output = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    append_jsonl(source, [{"event_id": "e1", "text": "Received work order Rs 32 crore"}])
    extract.batch(source, output)
    extract.batch(source, output)
    rows = list(jsonl(output))
    assert len(rows) == 1
    assert rows[0]["model_id"] == "regex-arm1-v1" and rows[0]["rung"] == 5
    assert len(rows[0]["prompt_sha256"]) == 64 and rows[0]["extracted_at"]


def test_ladder_timeout_falls_through_without_live_llm(monkeypatch):
    monkeypatch.setattr(extract.shutil, "which", lambda _: "fixture-opencode")
    calls = []
    def fail(command, **kw):
        calls.append(command)
        raise extract.subprocess.TimeoutExpired(command, 1)
    monkeypatch.setattr(extract, "run_cli", fail)
    result = extract.extract("Received order INR 25 crore", backend="opencode_cli")
    assert result["model_id"] == "regex-arm1-v1"
    assert len(result["fallback_errors"]) == 2
    assert calls[0][3] == "opencode/grok-4.7"
    assert calls[1][-2:] == ["--variant", "max"]


def test_codex_output_file_without_live_llm(monkeypatch):
    monkeypatch.setattr(extract.shutil, "which", lambda _: "fixture-codex.exe")
    value = extract.regex_extract("Received order INR 25 crore")
    def fake_run(command, **kw):
        assert command[:4] == ["fixture-codex.exe", "exec", "--model", "gpt-6.1-sol"]
        assert "FILING:" in kw["stdin"].read()
        Path(command[command.index("-o") + 1]).write_text(json.dumps(value), encoding="utf-8")
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(extract.subprocess, "run", fake_run)
    result = extract.extract("Received order INR 25 crore", backend="codex_exec")
    assert result["model_id"] == "gpt-6.1-sol" and result["rung"] == 3


def test_local_compatible_config_without_live_llm(tmp_path, monkeypatch):
    config = tmp_path / "reg30_llm.json"
    config.write_text(json.dumps({"base_url": "http://127.0.0.1:1234/v1", "model": "fixture-local"}))
    value = extract.regex_extract("Received order INR 25 crore")
    class Reply:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def read(self, cap):
            return json.dumps({"choices": [{"message": {"content": json.dumps(value)}}]}).encode()
    def fake_urlopen(request, **kw):
        assert request.full_url == "http://127.0.0.1:1234/v1/chat/completions"
        assert json.loads(request.data)["model"] == "fixture-local"
        return Reply()
    monkeypatch.setattr(extract.urllib.request, "urlopen", fake_urlopen)
    result = extract.extract("Received order INR 25 crore", backend="openai_compatible", config_path=config)
    assert result["model_id"] == "fixture-local" and result["rung"] == 4


def test_streaming_pdf_cap_closes_response():
    class Response:
        url, closed = "https://nsearchives.nseindia.com/fixture.pdf", False
        def iter_content(self, chunk_size):
            yield b"a" * 1_000_000
            yield b"b" * 1_000_001
        def close(self):
            self.closed = True
    response = Response()
    with pytest.raises(FeedFetchError, match="2 MB cap"):
        pdf_text.CappedResponse(response).content
    assert response.closed


def test_pdf_cap_cache_resume(tmp_path):
    source = tmp_path / "filings.jsonl"
    url = "https://nsearchives.nseindia.com/corporate/fixture.pdf"
    append_jsonl(source, [{"kind": "ANNOUNCEMENT", "date": "2026-01-02", "symbol": "A", "subject": "Orders", "attachment": url},
                         {"kind": "ANNOUNCEMENT", "date": "2026-01-02", "symbol": "B", "subject": "Orders", "attachment": "-"},
                         {"kind": "ANNOUNCEMENT", "date": "2019-01-01", "subject": "Orders", "attachment": url + "old"}])
    class Client:
        def __init__(self):
            self.calls = []
        def get_bytes(self, url, **kw):
            self.calls.append(url)
            return b"x" * (pdf_text.CAP + 1)
    client = Client()
    pdf_text.run(input_path=source, cache_dir=tmp_path / "pdf", client=client)
    pdf_text.run(input_path=source, cache_dir=tmp_path / "pdf", client=client)
    assert client.calls == [url]
    assert fl.read_json(pdf_text.cache_path(url, tmp_path / "pdf"))["status"] == "oversize"
    assert pdf_text.summarize_cache(source, tmp_path / "pdf")["invalid_attachment_urls"] == ["-"]
    assert pdf_text.summarize_cache(source, tmp_path / "pdf")["invalid_attachment_filings"] == 1


def test_broadcast_boundaries_and_fill_after_locked_day():
    days = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10"]
    assert dryrun.day_zero("2026-11-02T15:29:59", days) == 0
    assert dryrun.day_zero("2026-11-02T15:30:00", days) == 1
    assert dryrun.day_zero("2026-11-07T12:00:00", days) == 5
    assert dryrun.day_zero("2026-11-02T10:00:00+00:00", days) == 1
    assert dryrun.day_zero("2026-11-02", days) is None
    md = SimpleNamespace(dates=days, S={"A": {"series": ["EQ"] * 7}},
                         pos=lambda s, i: i, bar=lambda s, i: dict(open=100, high=102, low=99, close=101, volume=10))
    result = dryrun.first_fillable(md, "A", 0, {}, lock_fn=lambda m, s, i: i == 1)
    assert result["date"] == "2026-11-04" and result["locked_sessions"] == 1


def test_proxy_has_no_lookahead_and_requires_126_sessions(tmp_path):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars (symbol TEXT,date TEXT,turnover_cr REAL)")
    days = [(dt.date(2025, 7, 1) + dt.timedelta(days=i)).isoformat() for i in range(170)]
    for i, day in enumerate(days):
        db.executemany("INSERT INTO bars VALUES (?,?,?)", [("A", day, 10000 if i == 160 else 1), ("B", day, 2)])
    dryrun.compute_proxy(db, output=tmp_path / "proxy.jsonl")
    assert db.execute("SELECT rank FROM proxy WHERE symbol='A' AND date=?", (days[160],)).fetchone() == (2,)
    assert db.execute("SELECT median FROM proxy WHERE symbol='A' AND date=?", (days[161],)).fetchone() == (1.0,)


def test_house_single_price_lock_used():
    from tools.research.alpha.sim import entry_locked
    md = SimpleNamespace(bar=lambda s, i: dict(high=100, low=100))
    assert entry_locked(md, SimpleNamespace(symbol="A"), 0)


def test_proxy_weekend_after_last_panel_session(tmp_path):
    import sqlite3
    import statistics
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars (symbol TEXT,date TEXT,turnover_cr REAL)")
    last = dt.date(2026, 11, 6)
    for i in range(170):
        day = (last - dt.timedelta(days=169-i)).isoformat()
        db.execute("INSERT INTO bars VALUES (?,?,?)", ("A", day, i + 1))
    sessions = dryrun.compute_proxy(db, output=tmp_path / "proxy.jsonl")
    assert sessions[-1] == "2026-11-06"  # never add a fake trading session
    weekend = db.execute("SELECT rank,median,n FROM proxy WHERE date='2026-11-07'").fetchone()
    assert weekend == (1, statistics.median(range(45, 171)), 126)


def test_derived_band_uses_previous_close_and_missing_band_is_unverified():
    days = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09"]
    md = SimpleNamespace(dates=days, S={"A": {"series": ["EQ"] * 6}}, pos=lambda s, i: i,
                         bar=lambda s, i: dict(open=101, high=105, low=99, close=105 if i == 1 else 101,
                                               prev_close=100, volume=10))
    result = dryrun.first_fillable(md, "A", 0, {("A", days[1]): 5, ("A", days[2]): 5}, lock_fn=lambda *args: False)
    assert result["date"] == days[2] and result["locked_sessions"] == 1 and result["confidence"] == "Certain"
    missing = dryrun.first_fillable(md, "A", 0, {}, lock_fn=lambda *args: False)
    assert missing["date"] == days[1] and missing["confidence"] == "Unverified"
