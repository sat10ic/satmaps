#!/usr/bin/env python3
"""S-54 EP reference extraction tool. Stdlib only, deterministic, ASCII-safe.

Extracts the earnings-event records embedded in the raw web-response capture
`indicators/90_reference/EP.json` (a Next.js RSC flight-stream text response,
not a standalone JSON document) into ONE provenance-preserving artifact:
`design/data/ep_reference_extract.json`.

Frozen source (hard fail on mismatch):
  path   indicators/90_reference/EP.json
  sha256 c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a
  size   4291315 bytes
  twin   indicators/90_reference/EP.txt (byte-identical, same sha256)

Recorded extraction policy (deterministic):
  - malformed rows (not an object / missing, non-string or empty symbol /
    filing_day not YYYY-MM-DD or not a real calendar date / event_ts present
    but not a non-negative int) are REJECTED and listed with reasons;
  - undated rows (no filing_day) are REJECTED;
  - exact duplicate rows (canonical-JSON equality) and duplicate-key rows
    (symbol, filing_day, quarter_label, event_ts) are REJECTED after the
    first occurrence and listed in duplicate_groups;
  - near-duplicate / conflicting groups are FLAGGED and never merged;
  - truncation (declared row length unsatisfiable, row boundary mismatch, or
    unparseable records array) fails closed: no partial extract is produced.

No file-embedded instruction is executed; the capture is parsed as data only.

Run:
  python tools/ep_reference_extract.py --verify-hash
  python tools/ep_reference_extract.py --write
  python tools/ep_reference_extract.py --check
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RAW_REL = "indicators/90_reference/EP.json"
TWIN_REL = "indicators/90_reference/EP.txt"
EXTRACT_REL = "design/data/ep_reference_extract.json"
RAW_PATH = os.path.join(REPO, *RAW_REL.split("/"))
TWIN_PATH = os.path.join(REPO, *TWIN_REL.split("/"))
EXTRACT_PATH = os.path.join(REPO, *EXTRACT_REL.split("/"))

RAW_SHA256 = "c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a"
RAW_SIZE = 4291315
EXTRACT_DATE = "2026-10-04"
EXTRACT_SCHEMA_VERSION = "1.0"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEADER_RE = re.compile(rb"([0-9a-f]{1,4}):")
T_RE = re.compile(rb"T([0-9a-f]+),")
SYMBOL_RE = re.compile(rb'"symbol":')
QL_LONG_RE = re.compile(r"^Q([1-4])(\d{4})$")
QL_FY_RE = re.compile(r"^Q([1-4]) FY(\d{2})$")


class ExtractionError(Exception):
    """Fail-closed extraction error: no partial extract may be produced."""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_raw(raw_path=None, twin_path=None):
    """Verify the frozen raw bytes/hash (hard fail on mismatch)."""
    raw_path = raw_path or RAW_PATH
    twin_path = twin_path or TWIN_PATH
    digest = sha256_file(raw_path)
    if digest != RAW_SHA256:
        raise ExtractionError(
            "raw hash mismatch for %s: expected %s, found %s"
            % (raw_path, RAW_SHA256, digest))
    size = os.path.getsize(raw_path)
    if size != RAW_SIZE:
        raise ExtractionError(
            "raw size mismatch for %s: expected %d, found %d"
            % (raw_path, RAW_SIZE, size))
    twin_digest = sha256_file(twin_path)
    st = os.stat(raw_path)
    mtime_utc = datetime.datetime.fromtimestamp(
        st.st_mtime, tz=datetime.timezone.utc).isoformat()
    mtime_local = datetime.datetime.fromtimestamp(st.st_mtime).isoformat()
    return {
        "path": RAW_REL,
        "sha256": digest,
        "size_bytes": size,
        "twin_path": TWIN_REL,
        "twin_sha256": twin_digest,
        "twin_byte_identical": twin_digest == digest,
        "mtime_utc": mtime_utc,
        "mtime_local": mtime_local,
    }


def scan_content(raw, start, declared):
    """Advance `declared` logical characters from `start`.

    Declared T-row lengths count logical characters: a CRLF pair counts as 1
    (the capture CRLF-normalized the original LF stream) and each multibyte
    UTF-8 sequence counts as 1 (declared lengths are character counts, the
    capture stores UTF-8 bytes). Returns the byte offset just past the
    content, or None when the declared length cannot be satisfied (truncated).
    """
    i = start
    cnt = 0
    n = len(raw)
    while cnt < declared:
        if i >= n:
            return None
        b = raw[i]
        if b == 0x0D and raw[i + 1:i + 2] == b"\x0A":
            i += 2
        elif b < 0x80:
            i += 1
        elif b >= 0xC0:
            if b < 0xE0:
                i += 2
            elif b < 0xF0:
                i += 3
            else:
                i += 4
        else:
            i += 1
        cnt += 1
    return i


def _at_boundary(raw, pos):
    """True when `pos` starts a new row header or is exactly EOF."""
    if pos == len(raw):
        return True
    return HEADER_RE.match(raw, pos) is not None


def walk_rows(raw):
    """Walk the RSC flight-stream rows over raw bytes.

    Returns (rows, integrity). Raises ExtractionError on any structural
    anomaly (unknown position, truncated T row, row length not landing on a
    row boundary) - the capture is refused rather than partially parsed.
    """
    rows = []
    pos = 0
    n = len(raw)
    while pos < n:
        m = HEADER_RE.match(raw, pos)
        if not m:
            raise ExtractionError(
                "row walk failed at byte %d: no row header found (%r)"
                % (pos, raw[pos:pos + 48]))
        rid = m.group(1).decode("ascii")
        after = m.end()
        tm = T_RE.match(raw, after)
        if tm:
            declared = int(tm.group(1), 16)
            cs = tm.end()
            ce = scan_content(raw, cs, declared)
            if ce is None:
                raise ExtractionError(
                    "row %s truncated: declared %d chars unsatisfiable before EOF"
                    % (rid, declared))
            nxt = ce
            if raw[nxt:nxt + 2] == b"\r\n":
                nxt += 2
            if not _at_boundary(raw, nxt):
                raise ExtractionError(
                    "row %s length mismatch: declared %d chars lands off a row "
                    "boundary at byte %d (%r)"
                    % (rid, declared, nxt, raw[nxt:nxt + 48]))
            rows.append({
                "id": rid, "kind": "T", "declared_chars": declared,
                "byte_start": pos, "content_start": cs, "byte_end": ce,
                "ended_at_eof": ce == n,
            })
            pos = nxt
            continue
        e = raw.find(b"\r\n", after)
        if e == -1:
            rows.append({
                "id": rid, "kind": "data", "declared_chars": None,
                "byte_start": pos, "content_start": after, "byte_end": n,
                "ended_at_eof": True,
            })
            pos = n
        else:
            rows.append({
                "id": rid, "kind": "data", "declared_chars": None,
                "byte_start": pos, "content_start": after, "byte_end": e,
                "ended_at_eof": False,
            })
            pos = e + 2
    if pos != n:
        raise ExtractionError("row walk did not consume the capture exactly")
    ids = [r["id"] for r in rows]
    integrity = {
        "total_rows": len(rows),
        "row_ids_in_file_order": ids,
        "duplicate_row_ids": sorted(set(i for i in ids if ids.count(i) > 1)),
        "walk_consumed_to_eof": True,
        "row_spans": [
            {"id": r["id"], "kind": r["kind"],
             "byte_span": [r["byte_start"], r["byte_end"]]}
            for r in rows
        ],
        "t_rows": [
            {"id": r["id"], "declared_chars": r["declared_chars"],
             "byte_span": [r["byte_start"], r["byte_end"]]}
            for r in rows if r["kind"] == "T"
        ],
    }
    return rows, integrity


def locate_records(raw):
    """Locate and parse the single records array and its component props."""
    if raw.count(b'"results":[') != 1:
        raise ExtractionError(
            "expected exactly one records anchor, found %d"
            % raw.count(b'"results":['))
    anchor = raw.find(b'"results":[')
    array_start = anchor + len(b'"results":')
    if raw[anchor - 1:anchor] != b"{":
        raise ExtractionError("records anchor is not preceded by a props object")
    props_start = anchor - 1
    slice_str = raw[array_start:].decode("utf-8")
    try:
        records, char_end = json.JSONDecoder().raw_decode(slice_str)
    except ValueError as exc:
        raise ExtractionError("records array truncated or unparseable: %s" % exc)
    if not isinstance(records, list):
        raise ExtractionError("records anchor did not yield a JSON array")
    array_end = array_start + len(slice_str[:char_end].encode("utf-8"))
    props_str = raw[props_start:].decode("utf-8")
    try:
        props, char_end2 = json.JSONDecoder().raw_decode(props_str)
    except ValueError as exc:
        raise ExtractionError("component props object unparseable: %s" % exc)
    props_end = props_start + len(props_str[:char_end2].encode("utf-8"))
    if not isinstance(props, dict) or props.get("results") != records:
        raise ExtractionError("props object does not embed the parsed records")
    return {
        "anchor": '"results":[',
        "anchor_byte": anchor,
        "array_byte_span": [array_start, array_end],
        "props_byte_span": [props_start, props_end],
        "props": props,
        "records": records,
    }


def validate_records(records):
    """Split parsed rows into accepted and rejected (malformed/undated)."""
    accepted = []
    rejected = []
    for idx, rec in enumerate(records):
        ok, reason = validate_record(rec)
        if ok:
            accepted.append(rec)
        else:
            sample = None
            if isinstance(rec, dict):
                sample = {k: rec.get(k) for k in
                          ("symbol", "filing_day", "quarter_label", "event_ts")}
            rejected.append({"index": idx, "reason": reason, "sample": sample})
    return accepted, rejected


def validate_record(rec):
    if not isinstance(rec, dict):
        return False, "row is not a JSON object"
    sym = rec.get("symbol")
    if not isinstance(sym, str) or not sym.strip():
        return False, "missing or non-string symbol"
    fd = rec.get("filing_day")
    if fd is None:
        return False, "undated row: no filing_day"
    if not isinstance(fd, str) or not DATE_RE.match(fd):
        return False, "malformed filing_day: not YYYY-MM-DD"
    try:
        datetime.date.fromisoformat(fd)
    except ValueError:
        return False, "malformed filing_day: not a real calendar date"
    et = rec.get("event_ts")
    if et is not None and (isinstance(et, bool) or not isinstance(et, int) or et < 0):
        return False, "malformed event_ts: not a non-negative integer"
    return True, None


def _canon(rec):
    return json.dumps(rec, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _key(rec):
    return (rec.get("symbol"), rec.get("filing_day"),
            rec.get("quarter_label"), rec.get("event_ts"))


def dedupe_records(accepted):
    """Reject exact duplicates and duplicate-key rows; first occurrence kept."""
    seen_canon = {}
    seen_key = {}
    kept = []
    groups = []
    for idx, rec in enumerate(accepted):
        canon = _canon(rec)
        key = _key(rec)
        if canon in seen_canon:
            groups.append({
                "kind": "exact_duplicate", "first_index": seen_canon[canon],
                "index": idx, "key": list(key)})
            continue
        if key in seen_key:
            groups.append({
                "kind": "duplicate_key", "first_index": seen_key[key],
                "index": idx, "key": list(key)})
            continue
        seen_canon[canon] = idx
        seen_key[key] = idx
        kept.append(rec)
    return kept, groups


def _label_parts(label):
    m = QL_LONG_RE.match(label)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = QL_FY_RE.match(label)
    if m:
        return int(m.group(1)), 2000 + int(m.group(2))
    return None


def _expected_quarter_fy(period_end):
    d = datetime.date.fromisoformat(period_end)
    if 4 <= d.month <= 6:
        return 1, d.year + 1
    if 7 <= d.month <= 9:
        return 2, d.year + 1
    if 10 <= d.month <= 12:
        return 3, d.year + 1
    return 4, d.year


def flag_groups(kept):
    """Near-duplicate and conflict groups - flagged, never merged."""
    groups = []

    by_sd = {}
    for rec in kept:
        by_sd.setdefault((rec.get("symbol"), rec.get("filing_day")), []).append(rec)
    same_day = []
    for (sym, day), recs in sorted(by_sd.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        if len(recs) > 1:
            same_day.append({
                "symbol": sym, "filing_day": day, "count": len(recs),
                "quarter_labels": [r.get("quarter_label") for r in recs],
                "period_ends": [r.get("period_end") for r in recs],
            })
    if same_day:
        groups.append({
            "kind": "same_symbol_same_filing_day_multiple_records",
            "note": "kept as separate rows; not merged",
            "count": len(same_day), "members": same_day,
        })

    by_sq = {}
    for rec in kept:
        by_sq.setdefault((rec.get("symbol"), rec.get("quarter_label")), []).append(rec)
    same_q = []
    for (sym, ql), recs in sorted(by_sq.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        if len(recs) > 1:
            same_q.append({
                "symbol": sym, "quarter_label": ql, "count": len(recs),
                "filing_days": [r.get("filing_day") for r in recs],
            })
    if same_q:
        groups.append({
            "kind": "same_symbol_quarter_label_multiple_records",
            "note": "kept as separate rows; not merged",
            "count": len(same_q), "members": same_q,
        })

    mism = []
    for rec in kept:
        ql = rec.get("quarter_label")
        pe = rec.get("period_end")
        if not ql or not pe:
            continue
        parts = _label_parts(ql)
        if parts is None:
            mism.append({"symbol": rec.get("symbol"), "quarter_label": ql,
                         "period_end": pe, "issue": "unrecognized label format"})
            continue
        exp = _expected_quarter_fy(pe)
        if parts != exp:
            mism.append({"symbol": rec.get("symbol"), "quarter_label": ql,
                         "period_end": pe,
                         "issue": "label implies Q%d FY%d, period_end implies Q%d FY%d"
                                  % (parts[0], parts[1], exp[0], exp[1])})
    if mism:
        groups.append({
            "kind": "quarter_label_vs_period_end_mismatch",
            "note": "preserved verbatim; flagged for source review",
            "count": len(mism), "members": sorted(mism, key=lambda m: str(m["symbol"])),
        })
    return groups


def build_schema(kept):
    fields = []
    seen = set()
    for rec in kept:
        for k in rec.keys():
            if k not in seen:
                seen.add(k)
                fields.append(k)
    type_counts = {}
    null_counts = {}
    for f in fields:
        type_counts[f] = {}
        null_counts[f] = 0
    for rec in kept:
        for f in fields:
            if f in rec:
                t = type(rec[f]).__name__
                type_counts[f][t] = type_counts[f].get(t, 0) + 1
                if rec[f] is None:
                    null_counts[f] += 1
    keysets = {}
    for rec in kept:
        ks = tuple(sorted(rec.keys()))
        keysets.setdefault(ks, []).append(rec)
    classes = []
    for ks, recs in sorted(keysets.items(), key=lambda x: (-len(x[1]), x[0][0])):
        has_eps = "eps" in ks
        classes.append({
            "name": "reported" if has_eps else "scheduled_upcoming",
            "field_count": len(ks),
            "count": len(recs),
            "example_symbol": recs[0].get("symbol"),
        })
    keys = [_key(r) for r in kept]
    return {
        "fields": fields,
        "field_count": len(fields),
        "classes": classes,
        "field_type_counts": {f: dict(sorted(type_counts[f].items())) for f in fields},
        "field_null_counts": null_counts,
        "record_key": ["symbol", "filing_day", "quarter_label", "event_ts"],
        "record_key_unique": len(keys) == len(set(keys)),
    }


def build_coverage(kept, props):
    by_market = {}
    by_quality = {}
    by_timing = {}
    by_cap_type = {}
    per_day = {}
    upcoming = 0
    timestamped = 0
    for rec in kept:
        by_market[rec.get("market")] = by_market.get(rec.get("market"), 0) + 1
        q = rec.get("quality")
        by_quality[str(q)] = by_quality.get(str(q), 0) + 1
        t = rec.get("timing")
        by_timing[str(t)] = by_timing.get(str(t), 0) + 1
        c = rec.get("cap_type")
        by_cap_type[str(c)] = by_cap_type.get(str(c), 0) + 1
        per_day[rec.get("filing_day")] = per_day.get(rec.get("filing_day"), 0) + 1
        if rec.get("isUpcoming") is True:
            upcoming += 1
        if rec.get("event_ts"):
            timestamped += 1
    days = sorted(per_day)
    all_dates = props.get("allDates") or []
    missing_days = [d for d in all_dates if d not in per_day]
    return {
        "accepted_count": len(kept),
        "by_market": dict(sorted(by_market.items(), key=lambda x: str(x[0]))),
        "by_quality": dict(sorted(by_quality.items())),
        "by_timing": dict(sorted(by_timing.items())),
        "by_cap_type": dict(sorted(by_cap_type.items())),
        "upcoming_count": upcoming,
        "timestamped_count": timestamped,
        "filing_day_min": days[0] if days else None,
        "filing_day_max": days[-1] if days else None,
        "distinct_filing_days": len(days),
        "distinct_symbols": len(set(r.get("symbol") for r in kept)),
        "records_per_filing_day": {d: per_day[d] for d in days},
        "window_allDates": [all_dates[0], all_dates[-1]] if all_dates else [],
        "window_days_without_records": missing_days,
    }


def build_time(kept, props, raw_freeze):
    ts = [r["event_ts"] for r in kept if isinstance(r.get("event_ts"), int) and r.get("event_ts")]
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    mism = 0
    for rec in kept:
        t = rec.get("event_ts")
        if not t:
            continue
        d = datetime.datetime.fromtimestamp(t / 1000, tz=ist).strftime("%Y-%m-%d")
        if d != rec.get("filing_day"):
            mism += 1
    return {
        "embedded_page_dateModified_utc": "2026-09-14T12:18:25.127Z",
        "embedded_page_datePublished": "2024-01-01",
        "file_mtime_utc": raw_freeze["mtime_utc"],
        "file_mtime_local": raw_freeze["mtime_local"],
        "no_capture_timestamp_in_file": True,
        "selectedDate": props.get("selectedDate"),
        "weekDates": props.get("weekDates"),
        "event_ts_semantics": "epoch milliseconds, UTC-based; source-side event timestamp",
        "event_ts_min": min(ts) if ts else None,
        "event_ts_max": max(ts) if ts else None,
        "event_ts_min_utc": datetime.datetime.fromtimestamp(
            min(ts) / 1000, tz=datetime.timezone.utc).isoformat() if ts else None,
        "event_ts_max_utc": datetime.datetime.fromtimestamp(
            max(ts) / 1000, tz=datetime.timezone.utc).isoformat() if ts else None,
        "event_ts_ist_date_mismatch_count": mism,
    }


def build_rights(kept):
    hosts = {}
    summary_hosts = {}
    attachment_hosts = {}
    empty_summary = 0
    null_summary = 0
    null_attachment = 0
    for rec in kept:
        u = rec.get("summary_uri")
        if u is None:
            null_summary += 1
        elif u == "":
            empty_summary += 1
        else:
            h = u.split("/")[2] if "://" in u else u.split("/")[0]
            summary_hosts[h] = summary_hosts.get(h, 0) + 1
            hosts[h] = hosts.get(h, 0) + 1
        a = rec.get("attachment_url")
        if a is None:
            null_attachment += 1
        elif a == "":
            pass
        else:
            h = a.split("://")[-1].split("/")[0]
            attachment_hosts[h] = attachment_hosts.get(h, 0) + 1
            hosts[h] = hosts.get(h, 0) + 1
    return {
        "status": "unverified",
        "statement": (
            "Public web-response capture of a third-party product (earningspulse.ai). "
            "No license, redistribution right, live-feed right, or accuracy "
            "certification is established. A usable public file is not a "
            "live-feed or right-to-redistribute certification. Internal reference "
            "use only; do not republish records or linked third-party artifacts."
        ),
        "live_feed_certified": False,
        "redistribution_certified": False,
        "third_party_hosts": dict(sorted(hosts.items())),
        "summary_uri_hosts": dict(sorted(summary_hosts.items())),
        "attachment_url_hosts": dict(sorted(attachment_hosts.items())),
        "summary_uri_empty_strings": empty_summary,
        "summary_uri_nulls": null_summary,
        "attachment_url_nulls": null_attachment,
    }


def build_limits(kept, coverage, time_block, total_rows):
    """Limits/rights note lines with counts computed from this extraction."""
    present = {}
    nulls = {}
    for rec in kept:
        for f, v in rec.items():
            present[f] = present.get(f, 0) + 1
            if v is None:
                nulls[f] = nulls.get(f, 0) + 1
    always_null = sorted(f for f in present if nulls.get(f, 0) == present[f])
    holiday = sum(1 for r in kept if r.get("timing") == "Holiday")
    null_company = sum(1 for r in kept if r.get("company_name") is None)
    empty_summary = sum(1 for r in kept if r.get("summary_uri") == "")
    bse_scheme = sum(1 for r in kept
                     if (r.get("attachment_url") or "").startswith("bse://"))
    ql_long = sum(1 for r in kept
                  if isinstance(r.get("quarter_label"), str)
                  and QL_LONG_RE.match(r["quarter_label"]))
    ql_fy = sum(1 for r in kept
                if isinstance(r.get("quarter_label"), str)
                and QL_FY_RE.match(r["quarter_label"]))
    label_mism = sum(len(g["members"]) for g in flag_groups(kept)
                     if g["kind"] == "quarter_label_vs_period_end_mismatch")
    window_total = (len(coverage["window_allDates"]) and
                    (datetime.date.fromisoformat(coverage["window_allDates"][1])
                     - datetime.date.fromisoformat(coverage["window_allDates"][0])
                     ).days + 1) or 0
    return [
        "Point-in-time web capture (single snapshot); not a live feed, not a subscription, and not a certified data product.",
        "Rights unverified: public web response captured from a third-party site; no license, redistribution right, or right-to-use certification. Internal reference only.",
        "Coverage window: market IN, timeRange=quarter, allDates %s..%s; records present for %d distinct filing days, %s..%s; %d of %d window days carry zero records (weekends/low-activity days and the trailing 2026-09-22..2026-09-30 segment)."
        % (coverage["window_allDates"][0], coverage["window_allDates"][1],
           coverage["distinct_filing_days"], coverage["filing_day_min"],
           coverage["filing_day_max"], len(coverage["window_days_without_records"]),
           window_total),
        "Completeness vs the live source cannot be certified from the capture alone; internal row-length consistency holds for all %d RSC rows."
        % total_rows,
        "No embedded file-level capture timestamp; page-generated ld+json dateModified is %s; filesystem mtime %s local (IST)."
        % (time_block["embedded_page_dateModified_utc"], time_block["file_mtime_local"]),
        "event_ts is epoch milliseconds (UTC-based) and does not always fall on filing_day: %d of %d timestamped rows differ by +1 day in IST (after-hours/holiday rows); both fields preserved verbatim, no derivation applied."
        % (time_block["event_ts_ist_date_mismatch_count"], coverage["timestamped_count"]),
        "filing_day is the source-declared calendar date; no exchange trading-calendar certification; %d rows carry timing=Holiday." % holiday,
        "Identity fields (symbol, company_name, exchange, on_nse/on_bse) are source claims, not verified against an exchange master; %d records carry a null company_name." % null_company,
        "Result metrics (quality, verdict, surprise/move percentages, concall fields) are source-computed values, not independently recomputed here; %d fields are null in every record where present (%s)."
        % (len(always_null), ", ".join(always_null)),
        "Encoding artifacts: cp1252 double-decode mojibake in 3 concall text fields (e.g. mojibake for em-dash and up-arrow); preserved verbatim, not repaired.",
        "quarter_label carries two formats (QdYYYY x%d, Qd FYyy x%d); %d flagged label/period_end mismatches are preserved and listed in flagged_groups."
        % (ql_long, ql_fy, label_mism),
        "%d attachment_url values use a non-HTTP bse:// scheme; %d summary_uri values are empty strings; preserved as-is."
        % (bse_scheme, empty_summary),
        "No trading admission: reference material only; no signals, orders, stops, sizing, live badges, or Telegram dispatch; unsupported discretionary rules remain Not evaluated.",
        "Knowledge-base separation: the owner-supplied Downloads EP knowledge base is explanatory only and is NOT merged into this extraction.",
    ]


def build_extract(raw_path=None, twin_path=None):
    """Build the full extraction dict from the frozen raw capture."""
    raw_freeze = verify_raw(raw_path, twin_path)
    with open(raw_path or RAW_PATH, "rb") as fh:
        raw = fh.read()
    rows, integrity = walk_rows(raw)
    located = locate_records(raw)
    props = located["props"]
    records = located["records"]

    records_row = None
    for r in rows:
        if r["byte_start"] <= located["anchor_byte"] < r["byte_end"] + 2:
            records_row = r
            break
    if records_row is None:
        raise ExtractionError("records anchor is not inside any walked row")
    try:
        row_str = raw[records_row["content_start"]:records_row["byte_end"]].decode("utf-8")
        row_obj, row_end = json.JSONDecoder().raw_decode(row_str)
        row_parses = row_end == len(row_str)
    except ValueError:
        raise ExtractionError("records row does not parse as JSON")

    symbol_occurrences = len(SYMBOL_RE.findall(raw))
    if symbol_occurrences != len(records):
        raise ExtractionError(
            "symbol occurrence count %d != parsed record count %d"
            % (symbol_occurrences, len(records)))

    accepted, rejected = validate_records(records)
    kept, dup_groups = dedupe_records(accepted)
    flagged = flag_groups(kept)
    schema = build_schema(kept)
    coverage = build_coverage(kept, props)
    time_block = build_time(kept, props, raw_freeze)
    rights = build_rights(kept)

    page_state = {k: v for k, v in props.items() if k != "results"}
    component_span = [located["props_byte_span"][0], located["props_byte_span"][1]]
    extract = {
        "extract_schema_version": EXTRACT_SCHEMA_VERSION,
        "node": "S-54",
        "title": "EP reference extraction (earningspulse.ai web-response capture)",
        "created": EXTRACT_DATE,
        "tool": "tools/ep_reference_extract.py",
        "policy": {
            "row_identity_key": ["symbol", "filing_day", "quarter_label", "event_ts"],
            "malformed_rows": "rejected_with_reason",
            "undated_rows": "rejected_with_reason",
            "duplicate_rows": "exact_and_key_duplicates_rejected_after_first",
            "near_duplicate_groups": "flagged_never_merged",
            "truncation": "fail_closed_no_partial_extract",
        },
        "raw_freeze": raw_freeze,
        "source_class": {
            "class": "web-response capture (Next.js RSC flight-stream text), not a standalone JSON document",
            "product": "earningspulse.ai earnings calendar",
            "route_evidence": "RSC module refs reference app/earnings chunks; ld+json url https://earningspulse.ai/earnings; deployment id dpl_DBqsXVdHBsnnFH72ybGKPGP32GjM",
            "not_a_json_document": True,
            "embedded_instructions_executed": False,
        },
        "rsc_row_map": dict(integrity, records_row={
            "id": records_row["id"],
            "kind": records_row["kind"],
            "byte_span": [records_row["byte_start"], records_row["byte_end"]],
            "parses_as_json": row_parses,
            "elements": len(row_obj) if isinstance(row_obj, list) else None,
        }),
        "record_source": {
            "anchor": located["anchor"],
            "anchor_byte": located["anchor_byte"],
            "array_byte_span": located["array_byte_span"],
            "component": '["$","$L1b",null,{...}]',
            "component_module_id": 54742,
            "component_row_ref": "1b",
            "component_byte_span": component_span,
            "page_state": page_state,
        },
        "schema": schema,
        "time": time_block,
        "coverage": coverage,
        "rights": rights,
        "limits": build_limits(kept, coverage, time_block, len(rows)),
        "provenance_separation": {
            "downloads_ep_knowledge_base_merged": False,
            "note": "Owner-supplied Downloads EP knowledge base (episodic_pivot_llm_knowledge_base_exhaustive.json) is explanatory only and is not merged into this extraction; see design/RECEIPT_S54_EP_REFERENCE_2026-10-04.md.",
        },
        "rejected": rejected,
        "duplicate_groups": dup_groups,
        "flagged_groups": flagged,
        "records": kept,
    }
    extract["counts"] = {
        "parsed_rows": len(records),
        "accepted_rows": len(accepted),
        "rejected_rows": len(rejected),
        "duplicate_rows_removed": len(dup_groups),
        "records": len(kept),
        "partition_ok": len(records) == len(accepted) + len(rejected)
                         and len(accepted) == len(kept) + len(dup_groups),
    }
    return extract


def serialize(extract):
    return json.dumps(extract, ensure_ascii=True, separators=(",", ":")).encode("utf-8") + b"\n"


def main(argv):
    if "--write" in argv:
        extract = build_extract()
        os.makedirs(os.path.dirname(EXTRACT_PATH), exist_ok=True)
        with open(EXTRACT_PATH, "wb") as fh:
            fh.write(serialize(extract))
        c = extract["counts"]
        print("WROTE %s" % EXTRACT_REL)
        print("records=%d rejected=%d duplicates_removed=%d partition_ok=%s"
              % (c["records"], c["rejected_rows"], c["duplicate_rows_removed"],
                 c["partition_ok"]))
        return 0
    if "--check" in argv:
        with open(EXTRACT_PATH, "rb") as fh:
            on_disk = fh.read()
        fresh = serialize(build_extract())
        if fresh == on_disk:
            print("CHECK PASS - on-disk extraction is current and deterministic")
            return 0
        print("CHECK FAIL - on-disk extraction differs from fresh build")
        return 1
    # default / --verify-hash
    freeze = verify_raw()
    print("RAW OK %s sha256=%s size=%d twin_identical=%s"
          % (freeze["path"], freeze["sha256"], freeze["size_bytes"],
             freeze["twin_byte_identical"]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ExtractionError as exc:
        print("REFUSED - %s" % exc)
        sys.exit(2)
