# -*- coding: utf-8 -*-
"""NSE corporate announcements + board-meeting intimations (W4a node 3).

Endpoints (verified live 2026-10-26, all need the nseindia.com cookie warm-up that nse_http does):
  announcements   https://www.nseindia.com/api/corporate-announcements?index=equities&from_date=DD-MM-YYYY&to_date=DD-MM-YYYY
                  -> JSON list: an_dt, desc (category), attchmntText (subject), symbol, sm_name, attchmntFile, seq_id
  board meetings  https://www.nseindia.com/api/corporate-board-meetings?index=equities&from_date=..&to_date=..
                  -> JSON list; the window filters on the MEETING date (bm_date), not on the intimation date:
                     bm_symbol, bm_date, bm_purpose, bm_desc, bm_timestamp (intimation broadcast), sm_name, attachment
                     The same meeting appears once per purpose row ("Board Meeting Intimation" and e.g.
                     "Financial Results"); rows are merged on (symbol, meeting_date).

Output  design/data/feeds/announcements.jsonl, one row per line, two kinds:
  kind=ANNOUNCEMENT  symbol, company, date, ts, category, subject, purpose=None, meeting_date=None, attachment, seq_id, tags
  kind=BOARD_MEETING symbol, company, date (intimation day), ts, category='Board Meeting', subject, purpose,
                     meeting_date, is_results, attachment
`tags` is a keyword heuristic over category+subject (ORDER, CAPACITY, APPROVAL, M_AND_A, FUNDRAISE, BUYBACK,
DIVIDEND, MGMT_CHANGE, RATING, CONCALL, RESULTS) and is a convenience, not a classification of record.

Incremental: rows already on disk are kept unless re-fetched, and pruned past RETENTION_DAYS.
`--since/--until` bound the announcement window (default last 10 days); the board-meeting window is
[since, until + 75 days] so results dates are known in advance.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "announcements"
ANN_URL = "https://www.nseindia.com/api/corporate-announcements"
BM_URL = "https://www.nseindia.com/api/corporate-board-meetings"
RETENTION_DAYS = 90            # announcements
BM_RETENTION_DAYS = 400        # board meetings (results-date history is useful for gap statistics)
DEFAULT_WINDOW_DAYS = 10
BM_FORWARD_DAYS = 75
ANN_CHUNK_DAYS = 2

_TAGS = [
    ("RESULTS", r"financial results|quarterly results|unaudited.*results|outcome of board meeting"),
    ("ORDER", r"\border(s)?\b|\bcontract\b|letter of (award|intent)|\bLOA\b|\bLOI\b|work order|purchase order|awarded|bagged|secures?"),
    ("CAPACITY", r"capacity|expansion|\bcapex\b|new plant|commission(ing|ed)|greenfield|brownfield|manufacturing facility"),
    ("APPROVAL", r"\bapproval\b|\bUSFDA\b|\bCDSCO\b|\bDCGI\b|\blicen[cs]e\b|\bEIR\b|\bANDA\b|\bNDA\b|clearance|\bCCI\b"),
    ("M_AND_A", r"acquisition|acquire|merger|amalgamation|demerger|scheme of arrangement|takeover|joint venture|stake"),
    ("FUNDRAISE", r"\bQIP\b|preferential|rights issue|fund ?raising|\bNCD\b|warrants?|allotment"),
    ("BUYBACK", r"buy-?back"),
    ("DIVIDEND", r"dividend|record date"),
    ("MGMT_CHANGE", r"resignation|appointment|cessation|\bCEO\b|\bCFO\b|\bMD\b|auditor"),
    ("RATING", r"credit rating|\bCRISIL\b|\bICRA\b|\bCARE\b ratings|\bIND-?RA\b"),
    ("CONCALL", r"earnings call|con(ference)? call|analyst|investor meet|transcript"),
]
_TAG_RX = [(t, re.compile(rx, re.I)) for t, rx in _TAGS]


def tag_text(*parts) -> list:
    text = " ".join(str(p or "") for p in parts)
    return [t for t, rx in _TAG_RX if rx.search(text)]


def _ts(s):
    """'26-Oct-2026 13:49:33' -> ('2026-10-26', '2026-10-26T13:49:33'); None parts when unreadable."""
    t = str(s or "").strip()
    d = fl.parse_date(t)
    if d is None:
        return None, None
    m = re.search(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", t)
    if m:
        return d.isoformat(), f"{d.isoformat()}T{int(m[1]):02d}:{m[2]}:{m[3] or '00'}"
    return d.isoformat(), d.isoformat()


def parse_announcements(rows) -> list:
    out = []
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        sym = str(r.get("symbol") or "").strip().upper()
        date, ts = _ts(r.get("an_dt") or r.get("sort_date"))
        if not sym or not date:
            continue
        cat, subj = (r.get("desc") or "").strip(), re.sub(r"\s+", " ", str(r.get("attchmntText") or "")).strip()
        out.append({"kind": "ANNOUNCEMENT", "symbol": sym, "company": r.get("sm_name"), "date": date, "ts": ts,
                    "category": cat or None, "subject": subj or None, "purpose": None, "meeting_date": None,
                    "is_results": None, "attachment": r.get("attchmntFile"), "seq_id": r.get("seq_id"),
                    "tags": tag_text(cat, subj)})
    return out


def parse_board_meetings(rows) -> list:
    merged = {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        sym = str(r.get("bm_symbol") or "").strip().upper()
        md = fl.parse_date(r.get("bm_date"))
        date, ts = _ts(r.get("bm_timestamp") or r.get("sysTime"))
        if not sym or md is None:
            continue
        purpose = re.sub(r"\s+", " ", str(r.get("bm_purpose") or "")).strip()
        desc = re.sub(r"\s+", " ", str(r.get("bm_desc") or "")).strip()
        k = (sym, md.isoformat())
        cur = merged.get(k)
        if cur is None:
            cur = merged[k] = {"kind": "BOARD_MEETING", "symbol": sym, "company": r.get("sm_name"), "date": date,
                               "ts": ts, "category": "Board Meeting", "subject": desc or None, "purposes": [],
                               "meeting_date": md.isoformat(), "attachment": r.get("attachment"), "seq_id": None}
        if purpose and purpose not in cur["purposes"]:
            cur["purposes"].append(purpose)
        # the specific purpose row ("Financial Results") carries the clearer subject than the generic intimation
        if desc and purpose and purpose != "Board Meeting Intimation":
            cur["subject"] = desc
        if ts and (cur["ts"] is None or ts < cur["ts"]):
            cur["ts"], cur["date"] = ts, date                   # first intimation time
    out = []
    for cur in merged.values():
        purposes = [p for p in cur.pop("purposes") if p != "Board Meeting Intimation"] or ["Board Meeting Intimation"]
        cur["purpose"] = "; ".join(purposes)
        text = " ".join(purposes + [cur.get("subject") or ""])
        cur["is_results"] = bool(re.search(r"financial results|\bresults\b", text, re.I))
        cur["tags"] = tag_text(text)
        out.append(cur)
    return out


def row_key(r) -> tuple:
    if r["kind"] == "BOARD_MEETING":
        return ("B", r["symbol"], r["meeting_date"])
    return ("A", r.get("seq_id") or (r["symbol"], r["ts"], r.get("subject")))


def merge_rows(existing, new, today: dt.date, retention_days: int = RETENTION_DAYS,
               bm_retention_days: int = BM_RETENTION_DAYS) -> list:
    cutoff = (today - dt.timedelta(days=retention_days)).isoformat()
    bm_cutoff = (today - dt.timedelta(days=bm_retention_days)).isoformat()
    by = {}
    for r in list(existing) + list(new):
        is_bm = r.get("kind") == "BOARD_MEETING"
        anchor = r.get("meeting_date") if is_bm else r.get("date")
        if not anchor or anchor < (bm_cutoff if is_bm else cutoff):
            continue
        by[row_key(r)] = r                                      # new overrides old
    rows = sorted(by.values(), key=lambda r: (r["kind"], r.get("meeting_date") or r["date"], r["symbol"], r.get("ts") or ""))
    return rows


def upcoming_results(rows, today: dt.date, n: int = 5, include_today: bool = True) -> list:
    lo = today.isoformat()
    cand = [r for r in rows if r["kind"] == "BOARD_MEETING" and r.get("is_results")
            and (r["meeting_date"] >= lo if include_today else r["meeting_date"] > lo)]
    cand.sort(key=lambda r: (r["meeting_date"], r["symbol"]))
    return cand[:n]


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False, bm_forward_days=BM_FORWARD_DAYS,
        bm_since=None, skip_announcements=False) -> dict:
    client = client or default_client()
    out_dir = Path(out_dir)
    errors, ann, bms = [], [], []
    bm_since = bm_since or since
    for a, b in ([] if skip_announcements else fl.date_chunks(since, until, ANN_CHUNK_DAYS)):
        try:
            data = client.get_json(ANN_URL, {"index": "equities", "from_date": fl.nse_date(a), "to_date": fl.nse_date(b)},
                                   cache=(b < fl.today_ist()), cache_ttl=30 * 86400)
            if not isinstance(data, list):
                raise FeedFetchError(f"announcements payload is {type(data).__name__}, expected a list", url=ANN_URL)
            ann.extend(parse_announcements(data))
        except FeedFetchError as e:
            errors.append(f"announcements {a}..{b}: {e}")
    bm_to = until + dt.timedelta(days=bm_forward_days)
    for a, b in fl.date_chunks(bm_since, bm_to, 31):
        try:
            data = client.get_json(BM_URL, {"index": "equities", "from_date": fl.nse_date(a), "to_date": fl.nse_date(b)})
            if not isinstance(data, list):
                raise FeedFetchError(f"board-meeting payload is {type(data).__name__}, expected a list", url=BM_URL)
            bms.extend(parse_board_meetings(data))
        except FeedFetchError as e:
            errors.append(f"board meetings {a}..{b}: {e}")

    today = fl.today_ist()
    existing = fl.read_jsonl(out_dir / "announcements.jsonl")
    rows = merge_rows(existing, ann + bms, today)
    fetched_ann = [r for r in rows if r["kind"] == "ANNOUNCEMENT"]
    status, reason = fl.OK, ""
    if errors:
        status = fl.PARTIAL if (ann or bms) else fl.FAILED
        reason = "; ".join(errors)[:600]
    if not ann and not errors and not skip_announcements:
        status, reason = fl.FAILED, "announcements endpoint returned no rows for the window"
    fl.stamp_pit(rows, key=lambda r: (r.get("kind"), r.get("symbol"), r.get("meeting_date") or r.get("date"), r.get("ts")),
                 prev_rows=existing)                                                 # audit m2: published_at / first_seen_at
    asof = max((r["date"] for r in fetched_ann), default=None)
    nxt = upcoming_results(rows, today)
    extra = {"fetched_announcements": len(ann), "fetched_board_meetings": len(bms),
             "kept_announcements": len(fetched_ann), "kept_board_meetings": len(rows) - len(fetched_ann),
             "board_meeting_window": [fl.iso(bm_since), fl.iso(bm_to)], "retention_days": RETENTION_DAYS,
             "board_meeting_retention_days": BM_RETENTION_DAYS,
             "next_results": [{"symbol": r["symbol"], "meeting_date": r["meeting_date"], "purpose": r["purpose"]} for r in nxt]}
    meta = fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=client.urls_used or [ANN_URL, BM_URL],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until), dry_run=dry_run, extra=extra)
    meta["_rows"] = rows
    return meta


def main(argv=None) -> int:
    ap = fl.base_parser("NSE announcements + board-meeting intimations.")
    ap.add_argument("--show-upcoming", type=int, default=5, help="print the next N results board meetings")
    ap.add_argument("--bm-since", help="YYYY-MM-DD: start of the board-meeting window (default --since); meetings are "
                                      "filtered on meeting date, so a past start backfills results-date history")
    ap.add_argument("--skip-announcements", action="store_true", help="only (re)fetch board meetings")
    a = ap.parse_args(argv)
    today = fl.today_ist()
    since, until = fl.resolve_window(a, today - dt.timedelta(days=DEFAULT_WINDOW_DAYS - 1))
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run,
                   bm_since=fl.parse_date(a.bm_since) if a.bm_since else None, skip_announcements=a.skip_announcements)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    rows = meta.pop("_rows", [])
    fl.print_meta(meta)
    for r in upcoming_results(rows, today, a.show_upcoming):
        print(f"   next results: {r['meeting_date']}  {r['symbol']:12s} {r['purpose']}")
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
