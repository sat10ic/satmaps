#!/usr/bin/env python3
"""S-33 delivery tests. Stdlib only. Run: py -3.14 tools/live_shortlist/test_delivery.py"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import delivery  # noqa: E402  (module under test)

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


T0 = datetime(2026, 10, 2, 10, 0, 0, tzinfo=timezone.utc)


class FakeClock:
    def __init__(self, start=T0):
        self.now = start
        self.slept = []

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now = self.now + timedelta(seconds=s)


class MockTransport:
    """Scripted transport: list of responses; records calls; never touches network."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, payload):
        self.calls.append({"method": method, "payload": payload})
        if self.responses:
            return self.responses.pop(0)
        return {"ok": True, "status": 200, "body": {"ok": True}}


def ev(kind="SETUP_CONFIRMED", symbol="X", ts=None, price=101.0, series="EQ",
       plan_version="v1", setup_version="v1", **extra):
    e = {"kind": kind, "symbol": symbol, "series": series, "price": price,
         "exchange_ts": ts or T0.isoformat(), "source": "replay-fixture",
         "plan_version": plan_version, "setup_version": setup_version,
         "reason": "fixture observation"}
    e.update(extra)
    return e


def make(tmp, clock, transport=None, dry_run=False, cfg_extra=None):
    cfg = {"delivery": {"enabled": False, "cooldown_seconds": 300, "max_age_seconds": 900,
                        "max_attempts": 3, "backoff_seconds": [1, 4, 16],
                        "owner_test_authorized": False}}
    if cfg_extra:
        cfg["delivery"].update(cfg_extra)
    return delivery.Delivery(cfg, transport=transport,
                             state_path=os.path.join(tmp, "state.json"),
                             outbox_path=os.path.join(tmp, "outbox.jsonl"),
                             clock=clock, sleep=clock.sleep, dry_run=dry_run)


def read_outbox(tmp):
    p = os.path.join(tmp, "outbox.jsonl")
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding="utf-8").read().splitlines() if l.strip()]


# 1 ---------------------------------------------------------------- deterministic ids
def test_event_id_deterministic():
    a = delivery.make_event_id("X", "EQ", "SETUP_CONFIRMED", "T", "v1", "v1")
    b = delivery.make_event_id("X", "EQ", "SETUP_CONFIRMED", "T", "v1", "v1")
    c = delivery.make_event_id("X", "EQ", "SETUP_CONFIRMED", "T2", "v1", "v1")
    assert a == b and a != c and a.startswith("evt-")


# 2 ---------------------------------------------------------------- disabled default: nothing sent
def test_disabled_default_holds():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock)  # enabled False, dry_run False
        d.submit(ev())
        r = d.flush()
        assert r["flushed"] == 0 and "disabled" in r["note"], r
        entries = read_outbox(tmp)
        assert entries and entries[0]["decision"] == "held" and entries[0]["reason"] == "disabled"
        assert d.counts["sent"] == 0


# 3 ---------------------------------------------------------------- dry-run produces receipts, zero transport
def test_dry_run_no_network_and_receipts():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        tr = MockTransport([{"ok": True, "status": 200, "body": {}}])
        d = make(tmp, clock, transport=tr, dry_run=True)
        d.submit(ev())
        r = d.flush()
        assert r["flushed"] == 1, r
        assert tr.calls == [], "dry-run must not call the transport"
        entries = read_outbox(tmp)
        assert entries[0]["decision"] == "would_send" and entries[0]["dry_run"] is True
        assert entries[0]["to_redacted"] == "(dry-run)", entries[0]


# 4 ---------------------------------------------------------------- dedup persists across instances
def test_dedup_persisted():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        e = ev()
        d1 = make(tmp, clock, dry_run=True)
        assert d1.submit(e)["decision"] == "queued"
        d1.flush()
        d2 = make(tmp, clock, dry_run=True)  # same state_path
        r = d2.submit(e)
        assert r["decision"] == "deduped", r
        d2.flush()
        assert len(read_outbox(tmp)) == 1, "no second outbox line for a deduped event"


# 5 ---------------------------------------------------------------- invalidation first
def test_invalidation_priority():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        d.submit(ev(kind="SETUP_CONFIRMED", symbol="A"))
        d.submit(ev(kind="STOP_INVALIDATED", symbol="B"))
        d.flush()
        entries = read_outbox(tmp)
        assert len(entries) == 2
        assert entries[0]["event_id"] != entries[1]["event_id"]
        first_event = [l for l in entries[0]["text"].splitlines() if l.startswith("[")][0]
        assert "B" in first_event, "invalidation must flush first: " + first_event


# 6 ---------------------------------------------------------------- cooldown vs distinct invalidation
def test_cooldown_never_loses_invalidation():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        d.submit(ev(kind="SETUP_CONFIRMED", symbol="A", ts=T0.isoformat()))
        clock.now = T0 + timedelta(seconds=10)
        r2 = d.submit(ev(kind="SETUP_CONFIRMED", symbol="A", ts=clock.now.isoformat()))
        assert r2["decision"] == "cooled", r2
        r3 = d.submit(ev(kind="STOP_INVALIDATED", symbol="A", ts=clock.now.isoformat()))
        assert r3["decision"] == "queued", "distinct invalidation must pass cooldown: " + str(r3)


# 7 ---------------------------------------------------------------- stale suppression
def test_stale_suppression():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        old = (T0 - timedelta(seconds=901)).isoformat()
        d = make(tmp, clock, dry_run=True)
        r = d.submit(ev(ts=old))
        assert r["decision"] == "stale", r
        assert d.summary()["stale"] == 1


# 8 ---------------------------------------------------------------- 429 retry_after honoured, then success
def test_429_backoff_then_success():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        tr = MockTransport([
            {"ok": False, "status": 429, "body": {"ok": False, "parameters": {"retry_after": 2}}},
            {"ok": True, "status": 200, "body": {"ok": True}},
        ])
        d = make(tmp, clock, transport=tr, dry_run=False,
                 cfg_extra={"enabled": True, "owner_test_authorized": True})
        os.environ["SATMAPS_TELEGRAM_TOKEN"] = "test-token-not-real"
        os.environ["SATMAPS_TELEGRAM_CHAT"] = "123456"
        try:
            d.submit(ev())
            r = d.flush()
            assert r["flushed"] == 1, r
            assert clock.slept and clock.slept[0] == 2, clock.slept
            assert len(tr.calls) == 2
        finally:
            del os.environ["SATMAPS_TELEGRAM_TOKEN"]
            del os.environ["SATMAPS_TELEGRAM_CHAT"]


# 9 ---------------------------------------------------------------- bounded retries -> failed
def test_retry_exhaustion_bounded():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        tr = MockTransport([{"ok": False, "status": 500, "body": {}}] * 5)
        d = make(tmp, clock, transport=tr, cfg_extra={"enabled": True, "owner_test_authorized": True})
        os.environ["SATMAPS_TELEGRAM_TOKEN"] = "t"
        os.environ["SATMAPS_TELEGRAM_CHAT"] = "1"
        try:
            d.submit(ev())
            d.flush()
            assert len(tr.calls) == 3, "max_attempts=3, got " + str(len(tr.calls))
            assert d.summary()["failed"] == 1
        finally:
            del os.environ["SATMAPS_TELEGRAM_TOKEN"]
            del os.environ["SATMAPS_TELEGRAM_CHAT"]


# 10 --------------------------------------------------------------- reconnect drops stale backlog
def test_reconnect_no_flood():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        for i in range(3):
            d.submit(ev(symbol="A" + str(i), ts=(T0 - timedelta(seconds=i)).isoformat()))
        clock.now = T0 + timedelta(seconds=1800)  # time passes while disconnected
        d.submit(ev(symbol="B", ts=clock.now.isoformat()))
        r = d.on_reconnect()
        assert r["dropped"] == 3 and r["kept"] == 1, r


# 11 --------------------------------------------------------------- pause / resume / kill
def test_pause_resume_kill():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        d.submit(ev())
        d.pause()
        assert d.flush()["flushed"] == 0
        assert read_outbox(tmp)[0]["decision"] == "held"
        d.resume()
        d.submit(ev(symbol="Y"))
        assert d.flush()["flushed"] == 1
        d.kill()
        d.submit(ev(symbol="Z"))
        assert d.flush()["flushed"] == 0 and d.killed


# 12 --------------------------------------------------------------- message content + wording guards
def test_message_fields_and_wording():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        d.submit(ev(kind="STOP_INVALIDATED", ts=T0.isoformat(), price=88.5))
        d.flush()
        text = read_outbox(tmp)[0]["text"]
        for needle in ["[X EQ]", "Event evt-", "exchange ts", "source replay-fixture",
                       "broker quote", "not a buy/sell instruction", "exactly-once"]:
            assert needle in text, "missing: " + needle + " in " + text
        upper = text.upper()
        for banned in ["BUY NOW", "SELL NOW", "GUARANTEED", "SURE PROFIT"]:
            assert banned not in upper, "banned phrase: " + banned


# 13 --------------------------------------------------------------- redaction: no token/chat leakage
def test_redaction_no_secrets_in_outbox():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        tr = MockTransport([{"ok": True, "status": 200, "body": {"ok": True}}])
        d = make(tmp, clock, transport=tr, cfg_extra={"enabled": True, "owner_test_authorized": True})
        os.environ["SATMAPS_TELEGRAM_TOKEN"] = "SUPERSECRETTOKEN"
        os.environ["SATMAPS_TELEGRAM_CHAT"] = "987654321"
        try:
            d.submit(ev())
            d.flush()
            blob = json.dumps(read_outbox(tmp)) + json.dumps(d.summary())
            assert "SUPERSECRETTOKEN" not in blob and "987654321" not in blob, "secret leaked"
            assert "chat:***21" in blob, "expected redacted destination"
        finally:
            del os.environ["SATMAPS_TELEGRAM_TOKEN"]
            del os.environ["SATMAPS_TELEGRAM_CHAT"]


# 14 --------------------------------------------------------------- retry_after parse helper
def test_parse_retry_after():
    assert delivery.parse_retry_after({"body": {"parameters": {"retry_after": 7}}}) == 7
    assert delivery.parse_retry_after({"body": {}}) is None
    assert delivery.parse_retry_after({}) is None


# 15 --------------------------------------------------------------- summary consistency
def test_summary_counts():
    with tempfile.TemporaryDirectory() as tmp:
        clock = FakeClock()
        d = make(tmp, clock, dry_run=True)
        d.submit(ev(symbol="A"))
        d.submit(ev(symbol="A", ts=(T0 + timedelta(seconds=10)).isoformat()))  # new id, within cooldown -> cooled
        d.submit(ev(symbol="B", ts=(T0 - timedelta(seconds=1000)).isoformat()))  # stale
        d.submit(ev(kind="STOP_INVALIDATED", symbol="C"))
        d.flush()
        s = d.summary()
        assert s["sent"] == 2 and s["cooled"] == 1 and s["stale"] == 1, s


TESTS = [
    ("event-id deterministic", test_event_id_deterministic),
    ("disabled default holds (nothing sent)", test_disabled_default_holds),
    ("dry-run: receipts, zero transport calls", test_dry_run_no_network_and_receipts),
    ("dedup persisted across instances", test_dedup_persisted),
    ("invalidation flushes before setup", test_invalidation_priority),
    ("cooldown never loses a distinct invalidation", test_cooldown_never_loses_invalidation),
    ("stale suppression", test_stale_suppression),
    ("429 retry_after honoured then success", test_429_backoff_then_success),
    ("bounded retries -> failed, no infinite loop", test_retry_exhaustion_bounded),
    ("reconnect drops stale backlog (no flood)", test_reconnect_no_flood),
    ("pause / resume / kill switch", test_pause_resume_kill),
    ("message fields + wording guards", test_message_fields_and_wording),
    ("no token/chat leakage in outbox or summary", test_redaction_no_secrets_in_outbox),
    ("retry_after parse helper", test_parse_retry_after),
    ("summary counts consistent", test_summary_counts),
]


def main():
    print("S-33 delivery tests -", len(TESTS), "cases")
    for name, fn in TESTS:
        check(name, fn)
    print("=" * 46)
    print("FAILED:", len(FAILED), "of", len(TESTS))
    for f in FAILED:
        print(" -", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
