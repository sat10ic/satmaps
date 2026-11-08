# -*- coding: utf-8 -*-
"""NSE India VIX daily history (PE_STATE input).

Endpoint (probed live 2026-11-01): https://www.nseindia.com/api/historicalOR/vixhistory?from=DD-MM-YYYY&to=DD-MM-YYYY
  * returns {"data": [...]} with one row per session: EOD_TIMESTAMP ("01-OCT-2026"), EOD_OPEN_INDEX_VAL,
    EOD_HIGH_INDEX_VAL, EOD_LOW_INDEX_VAL, EOD_CLOSE_INDEX_VAL, EOD_PREV_CLOSE, VIX_PTS_CHG, VIX_PERC_CHG.
  * the older api/historical/vixhistory path answered HTTP 503 on the same probe, so it is not used.
  * the endpoint returns at most ~70 rows per request (probed 2026-11-01: a 366-day window came back as the first
    ~3 months only, silently). So the window is requested in 60-day chunks (at most ~42 sessions each), one request
    per chunk via nse_http. A chunk that returns fewer rows than its sessions is NOT detected as truncated here:
    the chunk size is the guard.
  * validation: close must be finite and > 0, high >= low; otherwise the row is dropped and counted.
  * the file is merged with its previous rows: a re-fetched date replaces its own row, nothing else is deleted.

Output design/data/feeds/india_vix.jsonl, one row per session:
  date, as_of, period_end (= date), published_at (null), open, high, low, close, prev_close, pts_chg, perc_chg,
  source_url, first_seen_at, content_hash.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "india_vix"
URL = "https://www.nseindia.com/api/historicalOR/vixhistory"
FILE = f"{NAME}.jsonl"
CHUNK_DAYS = 60              # the endpoint caps a response at ~70 rows (see module doc)
COVERAGE_START = fl.dt.date(2023, 11, 1)


def parse_vix(payload, url: str = URL) -> tuple[list[dict], list[str]]:
    """-> (rows, problems). Rows without a usable date/close, or with high < low, are dropped and reported."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise FeedFetchError(f"vixhistory: expected {{'data': [...]}}, got {type(payload).__name__}", url=url)
    rows, problems = [], []
    for r in payload["data"]:
        d = fl.parse_date(r.get("EOD_TIMESTAMP"))
        o, h, lo, c = (fl.to_float(r.get(k)) for k in ("EOD_OPEN_INDEX_VAL", "EOD_HIGH_INDEX_VAL", "EOD_LOW_INDEX_VAL", "EOD_CLOSE_INDEX_VAL"))
        prev = fl.to_float(r.get("EOD_PREV_CLOSE"))
        pts, perc = fl.to_float(r.get("VIX_PTS_CHG")), fl.to_float(r.get("VIX_PERC_CHG"))
        if d is None or c is None or c <= 0 or None in (h, lo):
            problems.append(f"unreadable row {r.get('EOD_TIMESTAMP')!r}")
            continue
        if h < lo:
            problems.append(f"{d}: high {h} below low {lo}")
            continue
        rows.append({"date": d.isoformat(), "as_of": d.isoformat(), "period_end": d.isoformat(), "published_at": None,
                     "open": o, "high": h, "low": lo, "close": c, "prev_close": prev, "pts_chg": pts, "perc_chg": perc,
                     "source_url": url})
    return rows, problems


def _key(r: dict):
    return r["date"]


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    path = Path(out_dir) / FILE
    prev = fl.read_jsonl(path)
    errors, problems, new, failed_chunks = [], [], [], 0
    for a, b in fl.date_chunks(since, until, CHUNK_DAYS):
        params = {"from": fl.nse_date(a), "to": fl.nse_date(b)}
        try:
            payload = client.get_json(URL, params, cache=False)
            rows, probs = parse_vix(payload, URL)
            new.extend(rows)
            problems.extend(probs)
        except FeedFetchError as e:
            failed_chunks += 1
            errors.append(f"{a}..{b}: {e}")
    new = [r for r in new if since <= fl.parse_date(r["date"]) <= until]
    fresh = {_key(r) for r in new}
    kept = [r for r in prev if _key(r) not in fresh]
    rows = sorted(kept + new, key=_key)
    fl.stamp_pit(rows, key=_key, prev_rows=prev)

    status, reason = fl.OK, ""
    if errors:
        status = fl.PARTIAL if rows else fl.FAILED
        reason = "; ".join(errors)[:600]
    if problems:
        reason += ("; " if reason else "") + f"{len(problems)} rows dropped: " + "; ".join(problems[:3])
    days = sorted(r["date"] for r in rows)
    extra = {"sessions_held": len(days), "first_session_held": days[0] if days else None,
             "latest_session": days[-1] if days else None, "rows_dropped_this_run": len(problems),
             "chunks_failed": failed_chunks, "request_count": getattr(client, "request_count", None)}
    asof = days[-1] if days else None
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=rows, asof=asof, source_urls=[URL],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def default_since(out_dir) -> dt.date:
    """Nightly window start when no --since is given: the last stored session minus 7 days, floored at COVERAGE_START.
    With no stored file (first run) it is COVERAGE_START, i.e. the full backfill. An explicit --since always wins (see main)."""
    dates = [fl.parse_date(r.get("date")) for r in fl.read_jsonl(Path(out_dir) / FILE)]
    dates = [d for d in dates if d]
    if not dates:
        return COVERAGE_START
    return max(COVERAGE_START, max(dates) - dt.timedelta(days=7))


def main(argv=None) -> int:
    ap = fl.base_parser("NSE India VIX daily close history (backfill from 2023-11-01; merges with earlier runs).")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, default_since(Path(a.out_dir)))
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), data_file=FILE, rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
