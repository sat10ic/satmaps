# -*- coding: utf-8 -*-
"""Results events derived from the NSE announcements feed, merged with the Earnings Pulse records (W4a follow-up).

Why: earningspulse.ai has no unattended export (see earnings_restore.py), so results DATES and TIMING are now taken
from NSE itself. Earnings Pulse still owns the QUALITY label, the growth fields and the post-earnings fields.

Input   design/data/feeds/announcements.jsonl  (tools/feeds/announcements.py; kind ANNOUNCEMENT rows)
        design/data/ep_earnings.jsonl          (existing Earnings Pulse file, never modified)
        design/data/feeds/ep_earnings_new.jsonl (optional: output of earnings_restore.py after a manual export)
Output  design/data/feeds/ep_earnings_merged.jsonl (+ ep_earnings_merged.meta.json, registry feed `results_nse`)

A results filing is an announcement of category "Outcome of Board Meeting" (or "Financial Results") whose subject
names financial results. One event per (symbol, period); the earliest filing wins. Record, in the
ep_earnings.jsonl shape:
  symbol, company_name, quality=null, source="nse_announcements", filing_day (IST calendar day of the filing),
  event_ts (epoch ms), market, exchange, on_nse, timing, quarter_label, period_end, attachment_url, isUpcoming=false,
  nse_seq_id, nse_category, nse_filed_at.
timing: Holiday = weekend or NSE holiday (web/tools/nse_holidays.json); else Pre < 09:15, During 09:15-15:30
(inclusive), After > 15:30 IST. quarter_label is "Q<n><FY>" (Q22027 = Jul-Sep 2026) and only set when the period
end is a quarter end (31 Mar / 30 Jun / 30 Sep / 31 Dec).
Merge: an NSE event is dropped when an existing record has the same symbol and the same filing_day, or the same
quarter_label within 3 days (the Earnings Pulse row, with its quality label, stays). It REPLACES an existing
`isUpcoming` projection for the same symbol within 10 days (the projection was superseded by the real filing).
Earlier NSE-derived rows in the previous merged file are kept (the announcements feed only holds 90 days).
Every Earnings Pulse row gets source="earningspulse".
meta.asof = the announcements feed's asof (the derivation is current through that day); quality_asof = the latest
filing_day carrying a non-null quality label (this is what goes stale without a manual export).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl

NAME = "results_nse"
DATA_FILE = "ep_earnings_merged.jsonl"
BACKFILL_FILE = "results_backfill.jsonl"                  # derived history rows, same record shape; run() folds them into DATA_FILE
BACKFILL_PROGRESS = "results_backfill.meta.json"          # months already fetched: makes the backfill resumable
# bhav_store has no session for these two ordinary Mondays/Tuesdays (data gaps, not NSE holidays): never call them holidays
BHAV_GAPS = frozenset({"2022-08-08", "2022-11-15"})
ANN_API_URL = "https://www.nseindia.com/api/corporate-announcements"
ANN_PATH = fl.OUT_DIR / "announcements.jsonl"
ANN_META = fl.OUT_DIR / "announcements.meta.json"
EP_BASE = fl.ROOT / "design" / "data" / "ep_earnings.jsonl"
EP_NEW = fl.OUT_DIR / "ep_earnings_new.jsonl"
HOLIDAYS = fl.ROOT / "web" / "tools" / "nse_holidays.json"
# NSE changed the filing category over the years: "Outcome of Board Meeting" (all years), "Financial Result(s) Updates"
# (a dedicated results category, 2021-2025, the bulk of 2023-24) and "Integrated Filing- Financial" (SEBI integrated
# filing, Oct 2024 on). The text rule below still has to name results, so a dividend-only outcome is never an event.
DEDICATED_CATEGORIES = {"financial results", "financial result updates", "financial results updates", "integrated filing- financial"}
RESULT_CATEGORIES = {"outcome of board meeting"} | DEDICATED_CATEGORIES
RESULT_RX = re.compile(r"financial results|results for the|\bresults\b.{0,60}(quarter|period|half|year|months)", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                           "september", "october", "november", "december"])}
MON3 = {k[:3]: v for k, v in MONTHS.items()}
_PERIOD_RX = [
    re.compile(r"(?:ended|ending)\s+(?:on\s+)?(?:the\s+)?([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", re.I),   # September 30, 2026
    re.compile(r"(?:ended|ending)\s+(?:on\s+)?(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", re.I),     # 30th September 2026
    re.compile(r"(?:ended|ending)\s+(?:on\s+)?(\d{1,2})[./-](\d{1,2})[./-](\d{4})", re.I),                                       # 30.09.2026
]
# 2021-2025 board-meeting intimations name only the month: "financial statements for the period ended June 2022"
_PERIOD_MONTH_RX = re.compile(r"(?:ended|ending)\s+(?:on\s+)?(?:the\s+)?([A-Za-z]{3,9})\.?,?\s+(\d{4})\b", re.I)
PRE_OPEN, MARKET_CLOSE = (9, 15), (15, 30)


# ----------------------------------------------------------------------------- calendar / timing
def load_holidays(path: Path = HOLIDAYS) -> dict:
    d = fl.read_json(path)
    if not isinstance(d, dict):
        return {}
    return {y: set(v) for y, v in d.items() if re.fullmatch(r"\d{4}", y) and isinstance(v, list)}


def is_trading_day(day: dt.date, hol: dict):
    if day is None or str(day.year) not in hol:
        return None
    if day.weekday() >= 5:
        return False
    return day.isoformat() not in hol[str(day.year)]


def timing_of(ts_iso: str, hol: dict) -> str:
    """Pre / During / After / Holiday, or Unknown without a covered calendar and filing time."""
    day = fl.parse_date(ts_iso)
    trading = is_trading_day(day, hol)
    m = re.search(r"T(\d{2}):(\d{2})(?::(\d{2}))?", ts_iso or "")
    if trading is None or not m:
        return "Unknown"
    hm, sec = (int(m[1]), int(m[2])), int(m[3] or 0)
    if hm[0] > 23 or hm[1] > 59 or sec > 59:
        return "Unknown"
    if not trading:
        return "Holiday"
    if hm < PRE_OPEN:
        return "Pre"
    if hm < MARKET_CLOSE or (hm == MARKET_CLOSE and sec == 0):
        return "During"
    return "After"


def event_ts_ms(ts_iso: str) -> int:
    t = dt.datetime.fromisoformat(ts_iso).replace(tzinfo=fl.IST)
    return int(t.timestamp() * 1000)


def _mon(name: str):
    return MON3.get(name.lower()[:3])


def parse_period_end(subject: str):
    s = str(subject or "")
    for i, rx in enumerate(_PERIOD_RX):
        m = rx.search(s)
        if not m:
            continue
        try:
            if i == 0:
                mo = _mon(m[1])
                return dt.date(int(m[3]), mo, int(m[2])) if mo else None
            if i == 1:
                mo = _mon(m[2])
                return dt.date(int(m[3]), mo, int(m[1])) if mo else None
            return dt.date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            return None
    m = _PERIOD_MONTH_RX.search(s)                       # month and year only: the period ends on that month's last day
    if m:
        mo = _mon(m[1])
        if mo:
            y = int(m[2])
            try:
                return dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1)
            except ValueError:
                return None
    return None


def quarter_label(period_end):
    """Q<n><FY>: FY2027 = Apr 2026 - Mar 2027. Only for quarter-end dates."""
    if period_end is None or (period_end.month, period_end.day) not in {(3, 31), (6, 30), (9, 30), (12, 31)}:
        return None
    q = {6: 1, 9: 2, 12: 3, 3: 4}[period_end.month]
    fy = period_end.year + (1 if period_end.month in (6, 9, 12) else 0)
    return f"Q{q}{fy}"


# ----------------------------------------------------------------------------- derivation
def is_results_filing(r: dict) -> bool:
    return (r.get("kind") == "ANNOUNCEMENT" and str(r.get("category") or "").strip().lower() in RESULT_CATEGORIES
            and bool(RESULT_RX.search(str(r.get("subject") or ""))) and bool(r.get("ts")))


def _record(r: dict, pe, hol: dict) -> dict:
    filing_day = fl.parse_date(r["ts"])
    rec = {
        "symbol": r["symbol"], "company_name": r.get("company"), "quality": None, "source": "nse_announcements",
        "filing_day": filing_day.isoformat(), "event_ts": event_ts_ms(r["ts"]), "market": "IN", "exchange": "NSE",
        "on_nse": True, "timing": timing_of(r["ts"], hol), "quarter_label": quarter_label(pe),
        "period_end": fl.iso(pe), "attachment_url": r.get("attachment"), "isUpcoming": False,
        "nse_seq_id": r.get("seq_id"), "nse_category": r.get("category"), "nse_filed_at": r["ts"],
        # point-in-time (EGE W1 amendment): the filing's own timestamp is when it became public; period_end is already set above
        "published_at": fl.to_ist_iso(r["ts"]), "source_url": r.get("attachment") or ANN_API_URL,
    }
    return {k: v for k, v in rec.items() if v is not None or k == "quality"}


def derive_events(ann_rows: list, hol: dict) -> list:
    best = {}
    for r in ann_rows:
        if not is_results_filing(r):
            continue
        pe = parse_period_end(r["subject"])
        filing_day = fl.parse_date(r["ts"])
        key = (r["symbol"], pe.isoformat() if pe else filing_day.isoformat())
        cur = best.get(key)
        if cur is not None and cur["nse_filed_at"] <= r["ts"]:
            continue
        best[key] = _record(r, pe, hol)
    return sorted(best.values(), key=lambda r: (r["filing_day"], r["symbol"]))


# ----------------------------------------------------------------------------- merge
def _d(r):
    return fl.parse_date(r.get("filing_day"))


def _days(a, b):
    return abs((a - b).days) if a and b else 10 ** 6


def _event_ts(r) -> float:
    try:
        return float(r.get("event_ts"))
    except (TypeError, ValueError):
        return float("-inf")


def dedupe_ep(rows: list) -> list:
    best = {}
    for r in rows:
        k = (r.get("symbol") or "", r.get("quarter_label") or "", r.get("filing_day") or "")
        p = best.get(k)
        if p is None or _event_ts(r) > _event_ts(p):
            best[k] = r
    return list(best.values())


def merge(ep_rows: list, nse_rows: list):
    """(merged, stats). ep_rows keep their quality labels; nse_rows only fill what EP does not have."""
    ep = [dict(r, source=r.get("source") or "earningspulse") for r in ep_rows]
    by_sym = {}
    for r in ep:
        by_sym.setdefault(r["symbol"], []).append(r)
    added, dup, superseded = [], 0, []
    for n in nse_rows:
        nd, existing = _d(n), by_sym.get(n["symbol"], [])
        match = None
        for e in existing:
            if e.get("source") == "nse_announcements":
                continue
            ed = _d(e)
            if e.get("isUpcoming"):
                continue
            if ed == nd or (n.get("quarter_label") and e.get("quarter_label") == n["quarter_label"] and _days(ed, nd) <= 3):
                match = e
                break
        if match is not None:
            dup += 1
            continue
        for e in existing:                                   # a projection superseded by the real filing
            if e.get("isUpcoming") and _days(_d(e), nd) <= 10 and e not in superseded:
                superseded.append(e)
        added.append(n)
        by_sym.setdefault(n["symbol"], []).append(n)
    drop = {id(e) for e in superseded}
    merged = [r for r in ep if id(r) not in drop] + added
    merged.sort(key=lambda r: (r.get("filing_day") or "", r.get("symbol") or "", r.get("quarter_label") or ""))
    return merged, {"nse_added": len(added), "nse_duplicates_skipped": dup, "projections_superseded": len(superseded)}


# ----------------------------------------------------------------------------- point-in-time stamps
def _pit_key(r):
    return (r.get("symbol"), r.get("period_end") or r.get("filing_day"), r.get("nse_seq_id"))


def _stamp_nse_rows(rows, prev_rows):
    """published_at / source_url / first_seen_at / content_hash on the NSE-derived rows only (Earnings Pulse rows are another
    source's and keep their own shape). A row first stamped by this change gets first_seen_at = the stamping run, not the
    original fetch (unknown for history): replays therefore key on published_at, which every NSE row has."""
    mine = [r for r in rows if r.get("source") == "nse_announcements"]
    for r in mine:
        if not r.get("published_at") and r.get("nse_filed_at"):
            r["published_at"] = fl.to_ist_iso(r["nse_filed_at"])
        if not r.get("source_url"):
            r["source_url"] = r.get("attachment_url") or ANN_API_URL
    fl.stamp_pit(mine, key=_pit_key, prev_rows=prev_rows)
    return mine


def restamp_backfill(out_dir=fl.OUT_DIR, dry_run=False) -> int:
    """Add the point-in-time fields to results_backfill.jsonl in place (no network). Returns the number of rows."""
    path = Path(out_dir) / BACKFILL_FILE
    rows = fl.read_jsonl(path)
    _stamp_nse_rows(rows, rows)
    if rows and not dry_run:
        fl.write_jsonl_atomic(path, rows)
    return len(rows)


# ----------------------------------------------------------------------------- run
def run(*, ann_path=ANN_PATH, ann_meta_path=ANN_META, ep_base=EP_BASE, ep_new=EP_NEW, holidays=HOLIDAYS,
        out_dir=fl.OUT_DIR, dry_run=False, today=None) -> dict:
    out_dir = Path(out_dir)
    today = today or fl.today_ist()
    ann = fl.read_jsonl(ann_path)
    am = fl.read_json(ann_meta_path) or {}
    if not ann:
        return fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=[], status=fl.FAILED,
                              reason=f"no announcements at {Path(ann_path).name}; run announcements.py first",
                              dry_run=dry_run)
    hol = load_holidays(holidays)
    notes = []
    if str(today.year) not in hol:
        notes.append(f"no NSE holiday list for {today.year} in nse_holidays.json: filing timing is Unknown for that year")
    derived = derive_events(ann, hol)
    prev = [r for r in fl.read_jsonl(out_dir / DATA_FILE) if r.get("source") == "nse_announcements"]
    back = fl.read_jsonl(out_dir / BACKFILL_FILE)             # the 2021-06..2025-11 history written by backfill()
    nse_all = {}
    for r in prev + back + derived:                           # earlier derivations stay; fresh ones win
        nse_all[(r["symbol"], r.get("period_end") or r["filing_day"])] = r
    ep_rows = dedupe_ep(fl.read_jsonl(Path(ep_base)) + fl.read_jsonl(Path(ep_new)))
    merged, st = merge(ep_rows, sorted(nse_all.values(), key=lambda r: (r["filing_day"], r["symbol"])))
    _stamp_nse_rows(merged, prev)
    published = [r for r in merged if not r.get("isUpcoming")]
    q_days = [r["filing_day"] for r in published if r.get("quality") not in (None, "")]
    ann_asof = fl.iso(fl.parse_date(am.get("asof"))) or max((r["date"] for r in ann if r.get("date")), default=None)
    status, reason = fl.OK, ""
    if not derived and not prev:
        status, reason = fl.PARTIAL, "no results filings found in the announcements window; only Earnings Pulse rows"
    extra = {"announcements_asof": ann_asof, "latest_filing_day": max((r["filing_day"] for r in published), default=None),
             "quality_asof": max(q_days, default=None), "derived_this_run": len(derived), "kept_from_previous_run": len(prev), "backfill_rows": len(back),
             "ep_rows_in": len(ep_rows), "ep_new_file_used": Path(ep_new).exists(), **st,
             "timing_counts": _count([r for r in merged if r.get("source") == "nse_announcements"], "timing"),
             "notes": notes,
             "rule": "NSE event = Outcome of Board Meeting / Financial Results announcement naming financial results; earliest per (symbol, period)"}
    meta = fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=merged, asof=ann_asof,
                          source_urls=["design/data/feeds/announcements.jsonl", "design/data/ep_earnings.jsonl"],
                          status=status, reason=reason, dry_run=dry_run, extra=extra)
    meta["_derived"] = derived
    return meta


# ----------------------------------------------------------------------------- history backfill (2021-06 .. 2025-11)
# Why the board-meeting list is the spine: before 2025 an "Outcome of Board Meeting" subject rarely says "results"
# ("...to consider financial statements for the period ended June 2022", or just "Other business matters"), so the
# text rule above finds only ~14% of the results filings. The board-meeting calendar (purpose "Financial results",
# keyed on the MEETING date) lists every results meeting; an Outcome filing from the same symbol on the meeting day
# (or up to CONFIRM_DAYS later) confirms the meeting happened AND gives the real filing time for the timing field.
# A results meeting with no such filing is NOT written (it may have been postponed): it is only counted.
BACKFILL_VERSION = 2                                       # bump when the fetch/derive rule changes: done months are then refetched
BACKFILL_SUBJECTS = ("Outcome of Board Meeting", "Financial Result Updates", "Financial Results Updates", "Integrated Filing- Financial")
CONFIRM_DAYS = 3
HELD_RX = re.compile(r"held on (\d{1,2})[-\s]([A-Za-z]{3,9})[-,\s]+(\d{4})", re.I)
STATEMENT_RX = re.compile(r"financial (?:results|statements)|results for the|\bunaudited\b|\baudited\b", re.I)
# Gap found 2026-10-31: BACKFILL_LAST stopped at 2025-11-30 while the announcements feed keeps only 90 days of ANNOUNCEMENT
# rows (board meetings: 400), so Dec-2025..Jun-2026 results filings were in neither source. Extended to 2026-06-30; Jul-Aug 2026
# is covered by Earnings Pulse rows and Sep-Oct 2026 by the live announcements window.
BACKFILL_FIRST, BACKFILL_LAST = dt.date(2021, 6, 1), dt.date(2026, 6, 30)


def _held_date(subject):
    m = HELD_RX.search(str(subject or ""))
    mo = _mon(m[2]) if m else None
    if not mo:
        return None
    try:
        return dt.date(int(m[3]), mo, int(m[1]))
    except ValueError:
        return None


def holidays_from_sessions(sessions, base: dict) -> dict:
    """Holiday sets for years the NSE holiday file lacks: weekdays with no bhavcopy session (a year is only filled in
    when the session list spans all of it; otherwise timing stays Unknown for that year). Weekend days are handled by
    is_trading_day itself, BHAV_GAPS are known store gaps that must not read as holidays."""
    hol = {y: set(v) for y, v in (base or {}).items()}
    days = sorted({str(s)[:10] for s in sessions or () if fl.parse_date(s)})
    if not days:
        return hol
    have = set(days)
    lo, hi = fl.parse_date(days[0]), fl.parse_date(days[-1])
    for y in range(lo.year, hi.year + 1):
        if str(y) in hol or lo > dt.date(y, 1, 1) or hi < dt.date(y, 12, 31):
            continue
        d, out = dt.date(y, 1, 1), set()
        while d.year == y:
            if d.weekday() < 5 and d.isoformat() not in have and d.isoformat() not in BHAV_GAPS:
                out.add(d.isoformat())
            d += dt.timedelta(days=1)
        hol[str(y)] = out
    return hol


def bhav_sessions():
    """The bhavcopy store's session dates (web/tools/bhav_store), or None when the store is absent."""
    try:
        wt = str(fl.ROOT / "web" / "tools")
        if wt not in sys.path:
            sys.path.insert(0, wt)
        import bhav_store as BS
        return list((BS._read_meta() or {}).get("dates") or []) or None
    except Exception:  # noqa: BLE001  a missing store only means timing stays Unknown for the old years
        return None


def derive_backfill_events(bm_rows: list, ann_rows: list, hol: dict):
    """(events, stats). events carry the results_nse record shape plus basis: outcome_text | board_meeting+outcome."""
    best = {}

    def put(rec):
        key = (rec["symbol"], rec.get("period_end") or rec["filing_day"])
        cur = best.get(key)
        if cur is None or rec["nse_filed_at"] < cur["nse_filed_at"]:
            best[key] = rec

    outcome = {}
    for r in ann_rows:
        if str(r.get("category") or "").strip().lower() in RESULT_CATEGORIES and r.get("ts") and r.get("symbol"):
            outcome.setdefault(r["symbol"], []).append(r)
    for r in ann_rows:
        if is_results_filing(r):
            put(dict(_record(r, parse_period_end(r["subject"]), hol), basis="outcome_text"))
    meetings = confirmed = 0
    for b in bm_rows:
        md = fl.parse_date(b.get("meeting_date"))
        if b.get("kind") != "BOARD_MEETING" or not b.get("is_results") or md is None:
            continue
        meetings += 1
        cands = []
        for r in outcome.get(b["symbol"], []):
            d = fl.parse_date(r["ts"])
            text = r.get("subject") or ""
            if d is None or not 0 <= (d - md).days <= CONFIRM_DAYS:
                continue
            dedicated = str(r.get("category") or "").strip().lower() in DEDICATED_CATEGORIES
            if dedicated or _held_date(text) == md or STATEMENT_RX.search(text) or RESULT_RX.search(text):
                cands.append(r)
        if not cands:
            continue
        confirmed += 1
        pick = min(cands, key=lambda r: r["ts"])
        pe = parse_period_end(b.get("subject")) or parse_period_end(pick.get("subject"))
        put(dict(_record(pick, pe, hol), basis="board_meeting+outcome"))
    events = sorted(best.values(), key=lambda r: (r["filing_day"], r["symbol"]))
    return events, {"results_meetings": meetings, "confirmed": confirmed, "unconfirmed": meetings - confirmed,
                    "events": len(events)}


def _month_windows(since: dt.date, until: dt.date):
    cur = since.replace(day=1)
    while cur <= until:
        nxt = (cur.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        yield max(cur, since), min(nxt - dt.timedelta(days=1), until)
        cur = nxt


def _bf_key(r):
    return (r["symbol"], r.get("period_end") or r["filing_day"])


def backfill(since=BACKFILL_FIRST, until=BACKFILL_LAST, *, client=None, out_dir=fl.OUT_DIR, holidays=HOLIDAYS,
             sessions=None, force=False, dry_run=False, today=None) -> dict:
    """Month-by-month fetch of NSE results history. Resumable (months recorded in results_backfill.meta.json),
    idempotent (rows keyed on (symbol, period); the earliest filing wins), polite (nse_http: <=1 request/s, retries,
    cache). Stops at the FIRST failed or empty fetch and says why: it never retries around a block."""
    from .announcements import ANN_URL, BM_URL, parse_announcements, parse_board_meetings
    from .nse_http import FeedFetchError, default_client
    client = client or default_client()
    out_dir, today = Path(out_dir), today or fl.today_ist()
    hol = holidays_from_sessions(sessions, load_holidays(holidays))
    prog = fl.read_json(out_dir / BACKFILL_PROGRESS) or {}
    months = dict(prog.get("months") or {}) if prog.get("version") == BACKFILL_VERSION else {}
    rows = {_bf_key(r): r for r in fl.read_jsonl(out_dir / BACKFILL_FILE)}
    stopped, fetched = None, 0
    for first, last in _month_windows(since, until):
        tag = first.strftime("%Y-%m")
        if tag in months and not force:
            continue
        a_to = min(last + dt.timedelta(days=CONFIRM_DAYS), today)
        try:
            ann_raw = []
            for k, subject in enumerate(BACKFILL_SUBJECTS):
                part = client.get_json(ANN_URL, {"index": "equities", "from_date": fl.nse_date(first), "to_date": fl.nse_date(a_to),
                                                 "subject": subject}, cache=a_to < today, cache_ttl=30 * 86400)
                if not isinstance(part, list):
                    raise FeedFetchError(f"unexpected payload shape for {tag} / {subject}", url=ANN_URL)
                if k == 0 and not part:                         # the main category is never empty for a real month: a block
                    raise FeedFetchError(f"empty payload for {tag} / {subject}: an empty month is implausible, treating it as a block", url=ANN_URL)
                ann_raw.extend(part)
            bm_raw = client.get_json(BM_URL, {"index": "equities", "from_date": fl.nse_date(first), "to_date": fl.nse_date(last)},
                                     cache=last < today, cache_ttl=30 * 86400)
            if not isinstance(bm_raw, list):
                raise FeedFetchError(f"unexpected payload shape for {tag} board meetings", url=BM_URL)
            if not bm_raw:
                raise FeedFetchError(f"empty payload for {tag} board meetings: an empty month is implausible, treating it as a block", url=BM_URL)
        except FeedFetchError as e:
            stopped = f"{tag}: {e}"
            break
        fetched += 1
        events, st = derive_backfill_events(parse_board_meetings(bm_raw), parse_announcements(ann_raw), hol)
        for e in events:
            if e["filing_day"] < since.isoformat():
                continue
            cur = rows.get(_bf_key(e))
            if cur is None or e["nse_filed_at"] <= cur["nse_filed_at"]:
                rows[_bf_key(e)] = e
        st.update(announcements=len(ann_raw), board_meeting_rows=len(bm_raw))
        if last + dt.timedelta(days=CONFIRM_DAYS + 1) <= today:          # a month still open is refetched next time
            months[tag] = st
        if not dry_run:
            _stamp_nse_rows(list(rows.values()), list(rows.values()))
            fl.write_jsonl_atomic(out_dir / BACKFILL_FILE, sorted(rows.values(), key=lambda r: (r["filing_day"], r["symbol"])))
            fl.write_json_atomic(out_dir / BACKFILL_PROGRESS, {"version": BACKFILL_VERSION, "months": months, "stopped": stopped, "updated": fl.now_ist().isoformat()})
    per_year, timing, basis = {}, {}, {}
    for r in rows.values():
        per_year[r["filing_day"][:4]] = per_year.get(r["filing_day"][:4], 0) + 1
        timing[r["timing"]] = timing.get(r["timing"], 0) + 1
        basis[r.get("basis")] = basis.get(r.get("basis"), 0) + 1
    if not dry_run and stopped:
        fl.write_json_atomic(out_dir / BACKFILL_PROGRESS, {"version": BACKFILL_VERSION, "months": months, "stopped": stopped, "updated": fl.now_ist().isoformat()})
    return {"months_fetched_now": fetched, "months_done": len(months), "stopped": stopped, "rows": len(rows),
            "rows_per_year": dict(sorted(per_year.items())), "timing": timing, "basis": basis,
            "unconfirmed_meetings": sum(m.get("unconfirmed", 0) for m in months.values()),
            "results_meetings": sum(m.get("results_meetings", 0) for m in months.values()),
            "requests": getattr(client, "request_count", None)}


def _count(rows, key) -> dict:
    c = {}
    for r in rows:
        c[str(r.get(key))] = c.get(str(r.get(key)), 0) + 1
    return c


def main(argv=None) -> int:
    ap = fl.base_parser("Derive results events from NSE announcements and merge with Earnings Pulse records.")
    ap.add_argument("--backfill", action="store_true",
                    help="fetch NSE results history month by month (default 2021-06-01..2025-11-30; --since/--until narrow it), then rebuild")
    ap.add_argument("--force", action="store_true", help="with --backfill: refetch months already recorded as done")
    a = ap.parse_args(argv)
    if a.backfill:
        since = fl.parse_date(a.since) if a.since else BACKFILL_FIRST
        until = fl.parse_date(a.until) if a.until else BACKFILL_LAST
        out = Path(a.out_dir)
        res = backfill(since, until, out_dir=out, sessions=bhav_sessions(), force=a.force, dry_run=a.dry_run)
        if not a.dry_run:
            restamp_backfill(out)
        print(json.dumps(res, indent=1))
        if res["stopped"]:
            print(f"STOPPED: {res['stopped']}")
        if not a.dry_run and res["rows"]:
            m = run(out_dir=out)
            m.pop("_derived", None)
            fl.print_meta(m)
        return 1 if res["stopped"] else 0
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run)
    derived = meta.pop("_derived", [])
    fl.print_meta(meta)
    print(f"   derived={meta.get('derived_this_run')} added={meta.get('nse_added')} dup_skipped={meta.get('nse_duplicates_skipped')} "
          f"projections_superseded={meta.get('projections_superseded')} quality_asof={meta.get('quality_asof')} "
          f"latest_filing_day={meta.get('latest_filing_day')}")
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
