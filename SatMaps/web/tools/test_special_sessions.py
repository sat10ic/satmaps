"""DATA_SPECIAL_SESSION_MUHURAT (2026-11-08): calendar loads, lookup, volume flag, freshness flag, registry entry."""
import datetime as dt
import json
import os
import shutil
import tempfile

import pytest

import special_sessions as SS


def test_calendar_loads_and_is_sorted_and_valid():
    entries = SS.load()
    dates = [e["date"] for e in entries]
    assert dates == sorted(dates)
    assert "2024-01-20" in dates and "2026-11-08" in dates
    for e in entries:
        assert e["kind"] in SS.KINDS and e["volume_excluded"] is True


def test_lookup_and_volume_flag_are_calendar_driven():
    assert SS.for_date("2026-11-08")["kind"] == "MUHURAT"
    assert SS.for_date("2026-11-08")["minutes"] == 60
    assert SS.volume_excluded("2026-11-08") is True
    assert SS.for_date("2026-11-06") is None
    assert SS.volume_excluded("2026-11-06") is False


def test_malformed_entries_are_rejected(tmp_path):
    p = tmp_path / "cal.json"
    p.write_text(json.dumps({"sessions": [{"date": "2026-11-08", "kind": "BOGUS", "minutes": 60}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        SS.load(str(p))
    p.write_text(json.dumps({"sessions": [{"date": "2026-11-08", "kind": "MUHURAT", "minutes": 0}]}), encoding="utf-8")
    with pytest.raises(ValueError):
        SS.load(str(p))


def test_stamp_freshness_writes_the_flag_for_today_only():
    d = tempfile.mkdtemp()
    try:
        fp = os.path.join(d, "freshness.json")
        with open(fp, "w", encoding="utf-8") as fh:
            json.dump({"status": "OK"}, fh)
        out = SS.stamp_freshness(data_dir=d, today=dt.date(2026, 11, 8))
        doc = json.load(open(fp, encoding="utf-8"))
        assert doc["status"] == "OK"                       # existing keys survive
        assert doc["special_session"]["kind"] == "MUHURAT" and doc["special_session"]["minutes"] == 60
        assert "prices counted, volume not compared" in doc["special_session"]["line"]
        SS.stamp_freshness(data_dir=d, today=dt.date(2026, 11, 9))
        assert json.load(open(fp, encoding="utf-8"))["special_session"] is None
        assert out["special_session"]["date"] == "2026-11-08"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_registry_entry_is_untested_with_source(tmp_path):
    import registry as REG
    dst = tmp_path / "feature_registry.json"
    shutil.copy(REG.PATH, dst)
    doc = json.load(open(dst, encoding="utf-8"))
    doc["features"] = [f for f in doc["features"] if f.get("id") != "special_session_volume_excluded"]
    json.dump(doc, open(dst, "w", encoding="utf-8"))
    added = SS.sync_registry(str(dst))
    assert added == ["special_session_volume_excluded"]
    e = [f for f in json.load(open(dst, encoding="utf-8"))["features"] if f["id"] == "special_session_volume_excluded"][0]
    assert e["status"] == "UNTESTED" and e["fit_hook"] is None and e["source"]
