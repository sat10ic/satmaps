# -*- coding: utf-8 -*-
"""Daily OHLC history for NIFTY 50, NIFTY MIDCAP 150, NIFTY SMALLCAP 250 and NIFTY 500 (EGE W2, node EGE_W2).

Endpoint (probed live 2026-10-31, served by the same NSE API for all four indices):
  https://www.nseindia.com/api/historicalOR/indicesHistory?indexType=<NAME>&from=DD-MM-YYYY&to=DD-MM-YYYY
  * the server refuses a span above 365 days ("Please select date range not more than 365 days."), so the range is chunked
  * csv=true must be sent: without it the response silently holds only 70 rows (probe 2026-11-01: 70 rows for a
    year, 248 with csv=true). A chunk that comes back with exactly 70 rows is treated as a failure, not data.
  * indexType takes the display name: "NIFTY 50", "NIFTY MIDCAP 150", "NIFTY SMALLCAP 250", "NIFTY 500"
    (the response names the SMALLCAP index "NIFTY SMLCAP 250"; the stored `served_name` keeps that spelling)
  * record keys: EOD_OPEN_INDEX_VAL, EOD_HIGH_INDEX_VAL, EOD_LOW_INDEX_VAL, EOD_CLOSE_INDEX_VAL, HIT_TURN_OVER,
    HIT_TRADED_QTY, EOD_TIMESTAMP ("30-OCT-2026"), HI_TIMESTAMP (midnight IST of the day, not a broadcast time).
  Turnover unit is taken as served (stored as `turnover_raw`); no unit conversion is claimed.
  Fallback niftyindices.com was not needed: the NSE endpoint answered for every index.

Output design/data/feeds/index_history.jsonl, one row per (index, date):
  index, served_name, date, as_of (= date), period_end (= date), open, high, low, close, turnover_raw, traded_qty,
  published_at (null: the response carries no broadcast time), source_url, first_seen_at, content_hash.
Validation: a row with a missing close, or high < low, or a close outside [low, high], is dropped and counted in
extra.invalid_rows (PARTIAL), never repaired.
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

NAME = "index_history"
URL = "https://www.nseindia.com/api/historicalOR/indicesHistory"
INDICES = ("NIFTY 50", "NIFTY MIDCAP 150", "NIFTY SMALLCAP 250", "NIFTY 500")
DEFAULT_SINCE = fl.dt.date(2023, 11, 1)
CHUNK_DAYS = 360            # the server caps a request at 365 days
JSON_CAP = 70               # rows the non-CSV form returns, silently, for any range
FILE = f"{NAME}.jsonl"


def _num(x):
    return fl.to_float(x)


def parse_index_history(payload: dict, requested: str, url: str = URL) -> tuple[list[dict], int]:
    """One indicesHistory response -> (rows, dropped). Rows that cannot be read are dropped and counted, never guessed."""
    rows, dropped = [], 0
    for r in (payload or {}).get("data") or []:
        d = fl.parse_date(r.get("EOD_TIMESTAMP"))
        o, h, l, c = (_num(r.get(k)) for k in ("EOD_OPEN_INDEX_VAL", "EOD_HIGH_INDEX_VAL", "EOD_LOW_INDEX_VAL", "EOD_CLOSE_INDEX_VAL"))
        if d is None or c is None or h is None or l is None or h < l or not (l <= c <= h) or (o is not None and not (l <= o <= h)):
            dropped += 1
            continue
        rows.append({
            "index": requested, "served_name": str(r.get("EOD_INDEX_NAME") or "").strip() or None,
            "date": d.isoformat(), "as_of": d.isoformat(), "period_end": d.isoformat(),
            "open": o, "high": h, "low": l, "close": c,
            "turnover_raw": _num(r.get("HIT_TURN_OVER")), "traded_qty": fl.to_int(r.get("HIT_TRADED_QTY")),
            "published_at": None, "source_url": url,
        })
    return rows, dropped


def _chunk_url(index: str, a, b) -> str:
    return f"{URL}?indexType={index.replace(' ', '+')}&from={fl.nse_date(a)}&to={fl.nse_date(b)}"


def _key(r: dict):
    return (r.get("index"), str(r.get("date"))[:10])


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False, indices=INDICES) -> dict:
    client = client or default_client()
    prev = fl.read_jsonl(Path(out_dir) / FILE)
    rows, errors, dropped, urls = [], [], 0, []
    for ix in indices:
        for a, b in fl.date_chunks(since, until, CHUNK_DAYS):
            # csv=true is required: without it the JSON form silently returns only 70 rows per request (probe 2026-11-01)
            params = {"indexType": ix, "from": fl.nse_date(a), "to": fl.nse_date(b), "csv": "true"}
            urls.append(_chunk_url(ix, a, b))
            try:
                payload = client.get_json(URL, params, cache=(b < fl.today_ist()), cache_ttl=30 * 86400)
                if len((payload or {}).get("data") or []) == JSON_CAP:
                    raise FeedFetchError(f"{ix} {a}..{b}: exactly {JSON_CAP} rows, the capped JSON form", url=URL)
                part, bad = parse_index_history(payload, ix, url=urls[-1])
                dropped += bad
                rows.extend(r for r in part if a <= fl.parse_date(r["date"]) <= b)
            except FeedFetchError as e:
                errors.append(f"{ix} {a}..{b}: {e}")
    rows.sort(key=lambda r: (r["index"], r["date"]))
    # The incremental window replaces only the (index, date) rows it fetched; every earlier row is kept, as india_vix does.
    fresh = {_key(r) for r in rows}
    held = sorted([r for r in prev if _key(r) not in fresh] + rows, key=lambda r: (r["index"], str(r["date"])[:10]))
    fl.stamp_pit(held, key=lambda r: (r["index"], str(r["date"])[:10]), prev_rows=prev)

    status, reason = fl.OK, ""
    if not rows:
        status, reason = fl.FAILED, "; ".join(errors)[:600] if errors else "fetch produced zero rows"
    elif errors:
        status, reason = fl.PARTIAL, "; ".join(errors)[:600]
    held_dates = {ix: {r["date"] for r in held if r["index"] == ix} for ix in indices}
    union = set().union(*held_dates.values()) if held_dates else set()
    gaps = {ix: len(union - ds) for ix, ds in held_dates.items()}
    if dropped or any(gaps.values()):
        status = fl.PARTIAL if status == fl.OK else status
        reason = (reason + "; " if reason else "") + f"{dropped} invalid rows dropped; index dates missing vs union: {gaps}"
    extra = {
        "indices": {ix: {"rows": sum(1 for r in held if r["index"] == ix),
                         "first": min(held_dates[ix], default=None), "last": max(held_dates[ix], default=None)}
                    for ix in indices},
        "rows_fetched_this_run": len(rows), "rows_held": len(held),
        "invalid_rows": dropped, "dates_missing_vs_union": gaps, "request_count": getattr(client, "request_count", None),
        "served_names": sorted({r["served_name"] for r in rows if r["served_name"]}),
        "turnover_note": "turnover_raw is stored as the endpoint serves it; unit not converted",
    }
    if held:
        by_m = {}
        for r in held:
            by_m[r["date"][:7]] = by_m.get(r["date"][:7], 0) + 1
        extra["rows_by_month"] = dict(sorted(by_m.items()))
    asof = max((r["date"] for r in held), default=None)
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=held, asof=asof, source_urls=urls,
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def default_since(out_dir) -> dt.date:
    """Nightly window start when no --since is given: the last stored session minus 7 days, floored at DEFAULT_SINCE.
    With no stored file (first run) it is DEFAULT_SINCE, i.e. the full backfill. An explicit --since always wins (see main)."""
    dates = [fl.parse_date(r.get("date")) for r in fl.read_jsonl(Path(out_dir) / FILE)]
    dates = [d for d in dates if d]
    if not dates:
        return DEFAULT_SINCE
    return max(DEFAULT_SINCE, max(dates) - dt.timedelta(days=7))


def main(argv=None) -> int:
    ap = fl.base_parser("NSE daily OHLC for NIFTY 50 / MIDCAP 150 / SMALLCAP 250 / 500 (from 2023-11-01).",
                        default_since_days=None)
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
