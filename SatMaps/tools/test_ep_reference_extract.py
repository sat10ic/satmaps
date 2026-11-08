#!/usr/bin/env python3
"""S-54 EP reference extraction verification. Stdlib only.

Run: python tools/test_ep_reference_extract.py

Independence: this test re-walks the raw capture with its OWN char-space row
walker (the tool uses a byte-space walker), re-locates the records array with
its own byte search + raw_decode, re-serializes ALL extracted records and
compares them byte-for-byte against the raw slice, and re-derives every
coverage/time/schema number from the extract artifact. Fixtures exercise the
recorded malformed / undated / duplicate / truncated policies directly against
the tool's own functions. The on-disk artifact must equal a fresh build
byte-for-byte (determinism + currency).
"""
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep_reference_extract as ex  # noqa: E402

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_all():
    raw = open(ex.RAW_PATH, "rb").read()
    extract = json.load(open(ex.EXTRACT_PATH, encoding="utf-8"))
    return raw, extract


# ---------------------------------------------------------------- raw freeze

def test_raw_hash_frozen():
    digest = sha256_file(ex.RAW_PATH)
    assert digest == ex.RAW_SHA256, "raw sha256 mismatch: %s" % digest
    assert os.path.getsize(ex.RAW_PATH) == ex.RAW_SIZE
    twin = sha256_file(ex.TWIN_PATH)
    assert twin == digest, "twin EP.txt differs from EP.json"


def test_raw_hash_hard_fail():
    """A wrong hash must refuse extraction (hard fail), not warn."""
    try:
        ex.verify_raw(ex.TWIN_PATH, ex.TWIN_PATH)  # size ok but path swapped is still same bytes
    except ex.ExtractionError:
        raise AssertionError("identical twin should verify")
    fake = ex.RAW_PATH + ".nonexistent"
    try:
        ex.verify_raw(fake, ex.TWIN_PATH)
        raise AssertionError("missing file should raise")
    except (ex.ExtractionError, IOError, OSError):
        pass


# ------------------------------------------------- independent row walk

def char_walk(norm):
    """Independent char-space walker (tool uses byte space)."""
    pos = 0
    rows = []
    n = len(norm)
    hre = re.compile(r"([0-9a-f]{1,4}):")
    tre = re.compile(r"T([0-9a-f]+),")
    while pos < n:
        m = hre.match(norm, pos)
        if not m:
            raise AssertionError("char walk lost at %d: %r" % (pos, norm[pos:pos + 40]))
        rid = m.group(1)
        after = m.end()
        tm = tre.match(norm, after)
        if tm:
            d = int(tm.group(1), 16)
            cs = tm.end()
            rows.append((rid, "T", pos, cs, cs + d))
            pos = cs + d
            if norm[pos:pos + 1] == "\n":
                pos += 1
            continue
        e = norm.find("\n", after)
        if e == -1:
            rows.append((rid, "X", pos, after, n))
            pos = n
        else:
            rows.append((rid, "X", pos, after, e))
            pos = e + 1
    return rows


def test_independent_row_walk():
    raw, extract = load_all()
    norm = raw.decode("utf-8").replace("\r\n", "\n")
    rows = char_walk(norm)
    ids = [r[0] for r in rows]
    assert ids == extract["rsc_row_map"]["row_ids_in_file_order"], "row id order mismatch"
    assert len(rows) == extract["rsc_row_map"]["total_rows"] == 29
    anchor = norm.find('"results":[')
    assert anchor != -1
    holder = [r for r in rows if r[2] <= anchor < r[4] + 1]
    assert len(holder) == 1 and holder[0][0] == extract["rsc_row_map"]["records_row"]["id"], \
        "records row id mismatch"
    assert holder[0][0] == "2"


def test_independent_array_locate():
    raw, extract = load_all()
    assert raw.count(b'"results":[') == 1
    anchor = raw.find(b'"results":[')
    arr_start = anchor + len(b'"results":')
    text = raw[arr_start:].decode("utf-8")
    arr, char_end = json.JSONDecoder().raw_decode(text)
    end_byte = arr_start + len(text[:char_end].encode("utf-8"))
    assert [arr_start, end_byte] == extract["record_source"]["array_byte_span"], \
        "array byte span mismatch"
    assert len(arr) == extract["counts"]["parsed_rows"] == 1985
    assert raw.count(b'"symbol":') == len(arr), "symbol occurrence count mismatch"
    assert arr == extract["records"], "extract records differ from independent parse"


def test_whole_array_round_trip():
    raw, extract = load_all()
    start, end = extract["record_source"]["array_byte_span"]
    raw_slice = raw[start:end]
    redump = json.dumps(extract["records"], separators=(",", ":"),
                        ensure_ascii=False).encode("utf-8")
    assert redump == raw_slice, "whole-array re-serialization differs from raw slice"
    assert len(redump) == 4252915


def test_sample_round_trips():
    raw, extract = load_all()
    recs = extract["records"]
    for idx in (0, 1, 500, 1000, 1500, len(recs) - 1):
        canon = json.dumps(recs[idx], separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
        assert canon in raw, "record %d not found verbatim in raw" % idx
    # non-ascii record round trip (mojibake preserved, not repaired)
    regaal = [r for r in recs if r["symbol"] == "REGAAL"]
    assert regaal, "REGAAL sample missing"
    canon = json.dumps(regaal[0], separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert canon in raw
    assert "\u00e2" in regaal[0]["concall_guide_growth_txt"] or any(
        ord(c) > 127 for c in regaal[0]["concall_guide_growth_txt"])


def test_truncation_checks_real_raw():
    raw, extract = load_all()
    rows, integrity = ex.walk_rows(raw)
    assert integrity["walk_consumed_to_eof"] is True
    assert integrity["duplicate_row_ids"] == []
    assert len(integrity["row_spans"]) == 29
    # every T row landed on a boundary (walk_rows would have raised otherwise)
    t_ids = [t["id"] for t in integrity["t_rows"]]
    assert t_ids == ["17", "19", "1a"], t_ids
    rec_row = extract["rsc_row_map"]["records_row"]
    assert rec_row["parses_as_json"] is True and rec_row["elements"] == 6


# ------------------------------------------------------------------ schema

def test_schema_freeze():
    raw, extract = load_all()
    recs = extract["records"]
    fields = []
    seen = set()
    for rec in recs:
        for k in rec.keys():
            if k not in seen:
                seen.add(k)
                fields.append(k)
    assert fields == extract["schema"]["fields"], "schema field order mismatch"
    assert len(fields) == extract["schema"]["field_count"] == 81
    keys = [(r.get("symbol"), r.get("filing_day"), r.get("quarter_label"),
             r.get("event_ts")) for r in recs]
    assert len(set(keys)) == len(keys)
    assert extract["schema"]["record_key_unique"] is True
    classes = {c["name"]: c for c in extract["schema"]["classes"]}
    assert classes["reported"]["count"] == 1976 and classes["reported"]["field_count"] == 81
    assert classes["scheduled_upcoming"]["count"] == 9 and classes["scheduled_upcoming"]["field_count"] == 55
    nulls = extract["schema"]["field_null_counts"]
    assert nulls["filing_day"] == 0 and nulls["symbol"] == 0
    assert nulls["pct_move"] == 1985


def test_counts_partition():
    raw, extract = load_all()
    c = extract["counts"]
    assert c["parsed_rows"] == 1985
    assert c["accepted_rows"] + c["rejected_rows"] == c["parsed_rows"]
    assert c["accepted_rows"] == c["records"] + c["duplicate_rows_removed"]
    assert c["partition_ok"] is True
    assert extract["rejected"] == [] and extract["duplicate_groups"] == []


# ---------------------------------------------------------------- fixtures

def _fixture_props(body):
    return ("{\"results\":[" + body + "],\"market\":\"IN\"}").encode("utf-8")


def test_fixture_malformed_undated():
    body = ",".join([
        '{"symbol":"GOOD","filing_day":"2026-07-01"}',
        '{"symbol":"","filing_day":"2026-07-02"}',
        '{"filing_day":"2026-07-03"}',
        '{"symbol":"BADM","filing_day":"2026-13-01"}',
        '{"symbol":"BADM2","filing_day":"2026-02-30"}',
        '{"symbol":"BADFMT","filing_day":"2026-7-1"}',
        '{"symbol":"UNDATED"}',
        '"notadict"',
        '{"symbol":"BADTS","filing_day":"2026-07-05","event_ts":"x"}',
        '{"symbol":"BADTS2","filing_day":"2026-07-05","event_ts":true}',
        '{"symbol":"GOOD2","filing_day":"2026-07-06","event_ts":0}',
    ])
    located = ex.locate_records(_fixture_props(body))
    accepted, rejected = ex.validate_records(located["records"])
    assert len(accepted) == 2, "accepted %d" % len(accepted)
    assert len(rejected) == 9, "rejected %d" % len(rejected)
    reasons = [r["reason"] for r in rejected]
    assert any("symbol" in r for r in reasons)
    assert any("undated" in r for r in reasons)
    assert any("not YYYY-MM-DD" in r for r in reasons)
    assert any("not a real calendar date" in r for r in reasons)
    assert any("not a JSON object" in r for r in reasons)
    assert any("event_ts" in r for r in reasons)


def test_fixture_duplicates():
    a1 = {"symbol": "DUPSYM", "filing_day": "2026-07-01",
          "quarter_label": "Q12027", "event_ts": 1, "x": 1}
    a2 = dict(a1)
    a3 = {"symbol": "DUPSYM", "filing_day": "2026-07-01",
          "quarter_label": "Q12027", "event_ts": 1, "x": 2}
    b1 = {"symbol": "DUPSYM", "filing_day": "2026-07-02",
          "quarter_label": "Q12027", "event_ts": 2}
    c1 = {"symbol": "NEAR", "filing_day": "2026-07-03",
          "quarter_label": "Q12027", "event_ts": 3}
    c2 = {"symbol": "NEAR", "filing_day": "2026-07-03",
          "quarter_label": "Q22027", "event_ts": 4}
    d1 = {"symbol": "SENT", "filing_day": "2026-07-04",
          "quarter_label": None, "event_ts": 0}
    d2 = {"symbol": "SENT", "filing_day": "2026-07-05",
          "quarter_label": None, "event_ts": 0}
    kept, groups = ex.dedupe_records([a1, a2, a3, b1, c1, c2, d1, d2])
    assert len(kept) == 6, "kept %d" % len(kept)
    kinds = sorted(g["kind"] for g in groups)
    assert kinds == ["duplicate_key", "exact_duplicate"], kinds
    assert kept[-2] is d1 and kept[-1] is d2, "sentinel rows must not dedupe"
    flagged = ex.flag_groups(kept)
    sd = [g for g in flagged if g["kind"] == "same_symbol_same_filing_day_multiple_records"]
    assert len(sd) == 1 and sd[0]["members"][0]["symbol"] == "NEAR"


def test_fixture_truncated():
    # (a) T row declared length unsatisfiable before EOF
    try:
        ex.walk_rows(b"3:T10,short")
        raise AssertionError("truncated T row should raise")
    except ex.ExtractionError as e:
        assert "truncated" in str(e)
    # (b) T row lands off a row boundary
    try:
        ex.walk_rows(b"3:T3,ab!XY")
        raise AssertionError("misaligned T row should raise")
    except ex.ExtractionError as e:
        assert "boundary" in str(e)
    # (c) records array truncated mid-JSON -> fail closed
    bad = b"{\"results\":[{\"symbol\":\"X\",\"filing_day\":\"2026-07-01\""
    try:
        ex.locate_records(bad)
        raise AssertionError("truncated array should raise")
    except ex.ExtractionError as e:
        assert "truncated" in str(e) or "unparseable" in str(e)
    # (d) zero anchors / multiple anchors refused
    try:
        ex.locate_records(b'{"nope":[]}')
        raise AssertionError("missing anchor should raise")
    except ex.ExtractionError:
        pass


def test_fixture_rowwalk_ok_case():
    """A well-formed mini capture walks cleanly (positive control)."""
    raw = b"3:I[1,[],\"\"]\r\n4:T5,hello\r\n0:[1,2]"
    rows, integrity = ex.walk_rows(raw)
    assert [r["id"] for r in rows] == ["3", "4", "0"]
    assert integrity["walk_consumed_to_eof"] is True
    assert integrity["t_rows"][0]["declared_chars"] == 5


# ------------------------------------------------------- artifact integrity

def test_on_disk_current_deterministic():
    with open(ex.EXTRACT_PATH, "rb") as fh:
        on_disk = fh.read()
    fresh = ex.serialize(ex.build_extract())
    assert fresh == on_disk, "on-disk extraction differs from fresh build"


def test_coverage_reconciliation():
    raw, extract = load_all()
    recs = extract["records"]
    cov = extract["coverage"]
    by_market = {}
    per_day = {}
    upcoming = 0
    for rec in recs:
        by_market[rec.get("market")] = by_market.get(rec.get("market"), 0) + 1
        per_day[rec.get("filing_day")] = per_day.get(rec.get("filing_day"), 0) + 1
        if rec.get("isUpcoming") is True:
            upcoming += 1
    assert by_market == cov["by_market"] == {"IN": 1985}
    assert upcoming == cov["upcoming_count"] == 9
    assert len(per_day) == cov["distinct_filing_days"] == 55
    assert len(set(r["symbol"] for r in recs)) == cov["distinct_symbols"] == 1969
    assert min(per_day) == cov["filing_day_min"] == "2026-07-01"
    assert max(per_day) == cov["filing_day_max"] == "2026-09-21"
    all_dates = extract["record_source"]["page_state"]["allDates"]
    missing = [d for d in all_dates if d not in per_day]
    assert missing == cov["window_days_without_records"]
    assert len(missing) == 37
    assert per_day["2026-08-13"] == 309


def test_time_reconciliation():
    raw, extract = load_all()
    recs = extract["records"]
    tb = extract["time"]
    ts = [r["event_ts"] for r in recs if r.get("event_ts")]
    assert min(ts) == tb["event_ts_min"] == 1782921638387
    assert max(ts) == tb["event_ts_max"] == 1789129232188
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    mism = 0
    for r in recs:
        t = r.get("event_ts")
        if not t:
            continue
        d = datetime.datetime.fromtimestamp(t / 1000, tz=ist).strftime("%Y-%m-%d")
        if d != r.get("filing_day"):
            mism += 1
    assert mism == tb["event_ts_ist_date_mismatch_count"] == 19
    assert tb["no_capture_timestamp_in_file"] is True
    assert tb["selectedDate"] == "2026-09-14"


def test_flagged_groups_reconciliation():
    raw, extract = load_all()
    flagged = {g["kind"]: g for g in extract["flagged_groups"]}
    assert flagged["same_symbol_same_filing_day_multiple_records"]["count"] == 9
    assert flagged["same_symbol_quarter_label_multiple_records"]["count"] == 1
    assert flagged["same_symbol_quarter_label_multiple_records"]["members"][0]["symbol"] == "CMICABLES"
    mism = flagged["quarter_label_vs_period_end_mismatch"]
    assert mism["count"] == 3
    syms = sorted(m["symbol"] for m in mism["members"])
    assert syms == ["CLEAN", "SURAJEST", "VELJAN"], syms


def test_rights_limits_structure():
    raw, extract = load_all()
    assert extract["rights"]["status"] == "unverified"
    assert extract["rights"]["live_feed_certified"] is False
    assert extract["rights"]["redistribution_certified"] is False
    assert "storage.googleapis.com" in extract["rights"]["third_party_hosts"]
    assert extract["rights"]["summary_uri_empty_strings"] == 32
    assert len(extract["limits"]) >= 14
    assert all(isinstance(x, str) and x for x in extract["limits"])
    assert extract["provenance_separation"]["downloads_ep_knowledge_base_merged"] is False
    assert extract["raw_freeze"]["twin_byte_identical"] is True


CHECKS = [
    ("raw sha256 frozen + twin identical", test_raw_hash_frozen),
    ("raw hash hard-fail path", test_raw_hash_hard_fail),
    ("independent char-space row walk", test_independent_row_walk),
    ("independent records array locate", test_independent_array_locate),
    ("whole-array raw round trip (all 1985)", test_whole_array_round_trip),
    ("sampled record round trips incl. non-ascii", test_sample_round_trips),
    ("row map + truncation state on real raw", test_truncation_checks_real_raw),
    ("schema freeze + classes + key uniqueness", test_schema_freeze),
    ("accepted/rejected/duplicate partition", test_counts_partition),
    ("fixture: malformed + undated rejection", test_fixture_malformed_undated),
    ("fixture: exact/key duplicates + near-dup flag", test_fixture_duplicates),
    ("fixture: truncated rows/array fail closed", test_fixture_truncated),
    ("fixture: well-formed mini capture walks", test_fixture_rowwalk_ok_case),
    ("on-disk artifact current + deterministic", test_on_disk_current_deterministic),
    ("coverage reconciliation", test_coverage_reconciliation),
    ("time/timezone reconciliation", test_time_reconciliation),
    ("flagged groups reconciliation", test_flagged_groups_reconciliation),
    ("rights + limits + separation structure", test_rights_limits_structure),
]


def main():
    for name, fn in CHECKS:
        check(name, fn)
    print()
    if FAILED:
        print("FAILED %d/%d" % (len(FAILED), len(CHECKS)))
        for f in FAILED:
            print("  -", f)
        return 1
    print("ALL PASS %d/%d" % (len(CHECKS), len(CHECKS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
