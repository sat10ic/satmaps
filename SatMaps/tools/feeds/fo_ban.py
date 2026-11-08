# -*- coding: utf-8 -*-
"""NSE F&O securities in ban period (EGE W2, node EGE_W2).

Endpoints (probed live 2026-10-31):
  dated   https://nsearchives.nseindia.com/archives/fo/sec_ban/fo_secban_DDMMYYYY.csv   (by trade date)
          served back to 2023-11-01 (probe). Weekends and holidays return HTTP 404 (no file, not an error).
  latest  https://nsearchives.nseindia.com/content/fo/fo_secban.csv   (undated: the NEXT session's list, published
          the evening before it trades; probe 2026-10-31 showed trade date 02-NOV-2026)
  Layout: line 1 "Securities in Ban For Trade Date DD-MON-YYYY:", then "n,SYMBOL" lines, or the single word NIL on
  a day with no ban. The trade date in the header must equal the requested date (dated file), else the day is skipped.

MWPL utilisation: no public CSV was found. Nine candidate nsearchives paths (nsccl/mwpl, fo/mwpl, *.i1.csv, ...) all
returned 404 in the probe, so MWPL is NOT part of this feed and is reported as not served.

Output design/data/feeds/fo_ban.jsonl, one row per (trade_date, symbol) for a banned security, plus one NO_BAN marker
row per session with an empty list (symbol null), so a replay can tell "no ban that day" from "no file":
  kind (BAN | NO_BAN), trade_date, symbol, seq, as_of (= trade_date), period_end (= trade_date), published_at (null),
  source_url, first_seen_at, content_hash.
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

NAME = "fo_ban"
DATED_TMPL = "https://nsearchives.nseindia.com/archives/fo/sec_ban/fo_secban_{ddmmyyyy}.csv"
LATEST_URL = "https://nsearchives.nseindia.com/content/fo/fo_secban.csv"
DEFAULT_SINCE = dt.date(2023, 11, 1)
FILE = f"{NAME}.jsonl"
HEADER_RX = re.compile(r"Trade Date\s+(\d{1,2}-[A-Za-z]{3}-\d{4})", re.I)
SYM_RX = re.compile(r"^[A-Z0-9][A-Z0-9&\-\.]*$")


def dated_url(day: dt.date) -> str:
    return DATED_TMPL.format(ddmmyyyy=day.strftime("%d%m%Y"))


def parse_ban_csv(text: str, url: str = "") -> dict:
    """-> {"trade_date": date, "symbols": [..], "nil": bool}. Raises FeedFetchError on a layout it does not know."""
    lines = [ln.strip() for ln in text.lstrip("﻿").splitlines() if ln.strip()]
    if not lines:
        raise FeedFetchError("empty F&O ban file", url=url)
    m = HEADER_RX.search(lines[0])
    tdate = fl.parse_date(m[1]) if m else None
    if tdate is None:
        raise FeedFetchError(f"F&O ban header has no trade date: {lines[0][:80]!r}", url=url)
    body = lines[1:]
    if len(body) == 1 and body[0].upper() == "NIL" or not body:
        return {"trade_date": tdate, "symbols": [], "nil": True}
    syms, bad = [], []
    for ln in body:
        parts = [p.strip() for p in ln.split(",")]
        sym = parts[1].upper() if len(parts) >= 2 else ""
        if SYM_RX.match(sym):
            syms.append(sym)
        else:
            bad.append(ln)
    if bad:
        raise FeedFetchError(f"F&O ban file has unreadable lines: {bad[:3]}", url=url)
    return {"trade_date": tdate, "symbols": syms, "nil": False}


def _rows_for(parsed: dict, url: str) -> list[dict]:
    td = parsed["trade_date"].isoformat()
    base = {"trade_date": td, "as_of": td, "period_end": td, "published_at": None, "source_url": url}
    if parsed["nil"]:
        return [{"kind": "NO_BAN", "symbol": None, "seq": None, **base}]
    return [{"kind": "BAN", "symbol": s, "seq": i + 1, **base} for i, s in enumerate(parsed["symbols"])]


def _key(r: dict):
    return (r["trade_date"], r["kind"], r["symbol"])


def weekdays(since: dt.date, until: dt.date):
    d = since
    while d <= until:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False, include_latest=True) -> dict:
    client = client or default_client()
    today = fl.today_ist()
    rows, errors, no_file, mism, urls = [], [], [], [], []
    for d in weekdays(since, until):
        url = dated_url(d)
        urls.append(url)
        try:
            body = client.get_bytes(url, cache=(d < today), cache_ttl=30 * 86400)
        except FeedFetchError as e:
            if e.status == 404:
                no_file.append(d.isoformat())
            else:
                errors.append(f"{d.isoformat()}: {e}")
            continue
        try:
            parsed = parse_ban_csv(body.decode("utf-8-sig", "replace"), url)
        except FeedFetchError as e:
            errors.append(f"{d.isoformat()}: {e}")
            continue
        if parsed["trade_date"] != d:
            mism.append(f"{d.isoformat()} header says {parsed['trade_date'].isoformat()}")
            continue
        rows.extend(_rows_for(parsed, url))
    latest_trade = None
    if include_latest:
        try:
            parsed = parse_ban_csv(client.get_bytes(LATEST_URL, cache=False).decode("utf-8-sig", "replace"), LATEST_URL)
            latest_trade = parsed["trade_date"].isoformat()
            if parsed["trade_date"] >= today:              # the next session, published before it trades
                rows.extend(_rows_for(parsed, LATEST_URL))
        except FeedFetchError as e:
            errors.append(f"latest: {e}")

    seen, uniq = set(), []
    for r in sorted(rows, key=lambda r: (r["trade_date"], r["kind"], r["symbol"] or "")):
        if _key(r) not in seen:
            seen.add(_key(r))
            uniq.append(r)
    fresh = uniq
    prev = fl.read_jsonl(Path(out_dir) / FILE)
    fresh_keys = {_key(r) for r in fresh}
    fresh_days = {r["trade_date"] for r in fresh}
    # One dated file is the whole session's ban list, so a freshly fetched trade date replaces all its earlier rows
    # (a BAN -> NO_BAN change must not leave both behind). Other stored sessions are kept.
    rows = sorted([r for r in prev if _key(r) not in fresh_keys and r["trade_date"] not in fresh_days] + fresh,
                  key=lambda r: (r["trade_date"], r["kind"], r["symbol"] or ""))
    if not fresh and not errors:
        errors.append("fetch produced zero rows")
    fl.stamp_pit(rows, key=_key, prev_rows=prev)

    status, reason = fl.OK, ""
    if errors:
        status, reason = (fl.PARTIAL if fresh else fl.FAILED), "; ".join(errors[:5])[:600]
    if mism:
        status = fl.PARTIAL if status == fl.OK else status
        reason = (reason + "; " if reason else "") + f"{len(mism)} dated files whose header date differs from the request"
    sessions = sorted({r["trade_date"] for r in rows if r["trade_date"] <= today.isoformat()})
    by_m = {}
    for r in rows:
        if r["kind"] == "NO_BAN" or r["symbol"]:
            by_m[r["trade_date"][:7]] = by_m.get(r["trade_date"][:7], 0) + 1
    extra = {
        "weekdays_checked": len(urls), "sessions_with_file": len({r["trade_date"] for r in rows
                                                              if r["trade_date"] <= today.isoformat()}),
        "rows_fetched_this_run": len(fresh), "rows_held": len(rows),
        "no_file_days": len(no_file), "no_file_sample": no_file[:12], "header_mismatch": mism[:10],
        "latest_file_trade_date": latest_trade, "rows_by_month": dict(sorted(by_m.items())),
        "mwpl": "NOT SERVED: no public CSV at nine probed nsearchives paths (2026-10-31)",
        "request_count": getattr(client, "request_count", None),
    }
    asof = sessions[-1] if sessions else None
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=rows, asof=asof,
                          source_urls=urls[:1] + urls[-1:] + [LATEST_URL] if include_latest else urls[:1] + urls[-1:],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("NSE F&O securities in ban period, daily (from 2023-11-01) plus the next session's list.")
    ap.add_argument("--no-latest", action="store_true", help="skip the undated next-session file")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, DEFAULT_SINCE)
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run, include_latest=not a.no_latest)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), data_file=FILE, rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
