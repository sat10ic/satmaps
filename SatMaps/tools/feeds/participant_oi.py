# -*- coding: utf-8 -*-
"""FAO participant-wise open interest (EGE W2): Client / DII / FII / Pro, long and short contracts per instrument.

Endpoint (probed live 2026-10-31):
  https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_DDMMYYYY.csv
  * one file per trading day, published after the session; weekends and exchange holidays return HTTP 404 (no file,
    recorded as a no-file day, never as an error)
  * file layout: line 1 is the title "Participant wise Open Interest (no. of contracts) in Equity Derivatives as on
    <Mon DD, YYYY>", line 2 the header ("Client Type", "Future Index Long", ... "Total Short Contracts"), then rows
    Client, DII, FII, Pro, TOTAL. Header names carry trailing spaces; numbers are plain integers.
  * the CSV's own title date must equal the requested day, otherwise that day is skipped and counted.
  * validation: for every numeric column, Client + DII + FII + Pro must equal TOTAL. A column that does not add up
    is listed in extra.sum_mismatches and the feed is PARTIAL.

Nightly window: the last stored session minus 7 days (floored at DEFAULT_SINCE); an explicit --since wins.
Rows merge with the file already on disk, so a re-run never drops earlier history.

Output design/data/feeds/participant_oi.jsonl, one row per (date, participant):
  participant (client | dii | fii | pro | total), date, as_of (= date), period_end (= date), published_at (null: the file
  carries no time), source_url, then one integer field per CSV column, named from the header: future_index_long,
  future_index_short, future_stock_long, future_stock_short, option_index_call_long, option_index_put_long,
  option_index_call_short, option_index_put_short, option_stock_call_long, option_stock_put_long,
  option_stock_call_short, option_stock_put_short, total_long_contracts, total_short_contracts.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "participant_oi"
URL_TMPL = "https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{ddmmyyyy}.csv"
DEFAULT_SINCE = dt.date(2025, 11, 1)
FILE = f"{NAME}.jsonl"
PARTICIPANTS = {"client": "client", "dii": "dii", "fii": "fii", "pro": "pro", "total": "total"}
TITLE_RX = re.compile(r"as on\s+([A-Za-z]{3,9})\s*(\d{1,2}),?\s*(\d{4})", re.I)
# NSE's own TOTAL can differ from the sum of the four participants by one contract (live 2026-10-30: total_short_contracts).
# Differences up to this many contracts are kept as a rounding note; anything larger is a sum mismatch (PARTIAL).
ROUNDING_TOL = 1


def url_for(day: dt.date) -> str:
    return URL_TMPL.format(ddmmyyyy=day.strftime("%d%m%Y"))


def _key(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_")


def title_date(line: str):
    m = TITLE_RX.search(line or "")
    if not m:
        return None
    try:
        return dt.datetime.strptime(f"{m[1][:3]} {int(m[2])} {m[3]}", "%b %d %Y").date()
    except ValueError:
        return None


def parse_participant_csv(text: str, day: dt.date, url: str = "") -> dict:
    """One FAO participant file -> {"rows": [...], "sum_mismatches": [...], "title_date": date|None}.
    Raises FeedFetchError when the layout is not the one documented above."""
    lines = [r for r in csv.reader(io.StringIO(text.lstrip("﻿"), newline=None)) if any(c.strip() for c in r)]
    if len(lines) < 3:
        raise FeedFetchError(f"participant OI file too short ({len(lines)} lines)", url=url)
    tdate = title_date(",".join(lines[0]))           # the title has a comma inside ("Oct 30, 2026"): rejoin the cells
    hdr_i = next((i for i, r in enumerate(lines) if r and _key(r[0]) == "client_type"), None)
    if hdr_i is None:
        raise FeedFetchError("participant OI header row ('Client Type') not found", url=url)
    header = [_key(c) for c in lines[hdr_i][1:]]
    rows, by_p = [], {}
    for r in lines[hdr_i + 1:]:
        label = (r[0] or "").strip().lower()
        if label not in PARTICIPANTS:
            continue
        vals = {}
        for h, cell in zip(header, r[1:]):
            vals[h] = fl.to_int(cell)
        by_p[label] = vals
        rows.append({"participant": PARTICIPANTS[label], "date": day.isoformat(), "as_of": day.isoformat(),
                     "period_end": day.isoformat(), "published_at": None, "source_url": url, **vals})
    mism, rounding = [], []
    if {"client", "dii", "fii", "pro", "total"} <= set(by_p):
        for h in header:
            parts = [by_p[p].get(h) for p in ("client", "dii", "fii", "pro")]
            tot = by_p["total"].get(h)
            if None in parts or tot is None:
                continue
            diff = sum(parts) - tot
            if abs(diff) > ROUNDING_TOL:
                mism.append(f"{h}: sum {sum(parts)} != total {tot}")
            elif diff:
                rounding.append(f"{h}: parts sum {sum(parts)} vs total {tot} ({diff:+d})")
    return {"rows": rows, "sum_mismatches": mism, "rounding": rounding, "title_date": tdate}


def weekdays(since: dt.date, until: dt.date):
    d = since
    while d <= until:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def default_since(out_dir=fl.OUT_DIR):
    """Nightly window start when no --since is given: the last stored session minus 7 days, floored at DEFAULT_SINCE.
    With no stored file (first run) it is DEFAULT_SINCE, i.e. the full backfill. An explicit --since always wins."""
    dates = [fl.parse_date(r.get("date")) for r in fl.read_jsonl(Path(out_dir) / FILE)]
    dates = [d for d in dates if d]
    if not dates:
        return DEFAULT_SINCE
    return max(DEFAULT_SINCE, max(dates) - dt.timedelta(days=7))


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    today = fl.today_ist()
    rows, errors, no_file, title_bad, mism, rounding, urls = [], [], [], [], [], [], []
    for d in weekdays(since, until):
        url = url_for(d)
        urls.append(url)
        try:
            body = client.get_bytes(url, cache=(d < today), cache_ttl=30 * 86400)
        except FeedFetchError as e:
            if e.status == 404:
                no_file.append(d.isoformat())            # exchange holiday or not yet published
            else:
                errors.append(f"{d.isoformat()}: {e}")
            continue
        text = body.decode("utf-8-sig", "replace")
        if text.lstrip()[:1] in "<{":
            errors.append(f"{d.isoformat()}: non-CSV body {text[:60]!r}")
            continue
        try:
            parsed = parse_participant_csv(text, d, url)
        except FeedFetchError as e:
            errors.append(f"{d.isoformat()}: {e}")
            continue
        if parsed["title_date"] != d:
            title_bad.append(f"{d.isoformat()} title says {parsed['title_date']}")
            continue
        for m in parsed["sum_mismatches"]:
            mism.append(f"{d.isoformat()} {m}")
        rounding.extend(f"{d.isoformat()} {m}" for m in parsed["rounding"])
        rows.extend(parsed["rows"])
    fresh = sorted(rows, key=lambda r: (r["date"], r["participant"]))
    prev = fl.read_jsonl(Path(out_dir) / FILE)
    fresh_keys = {(r["date"], r["participant"]) for r in fresh}
    rows = sorted([r for r in prev if (r["date"], r["participant"]) not in fresh_keys] + fresh,
                  key=lambda r: (r["date"], r["participant"]))
    if not fresh and not errors:
        errors.append("fetch produced zero rows")
    fl.stamp_pit(rows, key=lambda r: (r["date"], r["participant"]), prev_rows=prev)

    status, reason = fl.OK, ""
    if errors:
        status, reason = (fl.PARTIAL if fresh else fl.FAILED), "; ".join(errors[:5])[:600]
    if title_bad or mism:
        status = fl.PARTIAL if status == fl.OK else status
        reason = (reason + "; " if reason else "") + (f"{len(title_bad)} title-date mismatches; " if title_bad else "") \
            + (f"{len(mism)} column sums do not reconcile" if mism else "")
    trading = sorted({r["date"] for r in rows})
    by_m = {}
    for dd in trading:
        by_m[dd[:7]] = by_m.get(dd[:7], 0) + 1
    extra = {
        "weekdays_checked": len(urls), "trading_days": len(trading), "no_file_days": len(no_file),
        "rows_fetched_this_run": len(fresh), "rows_held": len(rows),
        "no_file_sample": no_file[:12], "title_date_mismatch": title_bad[:10], "sum_mismatches": mism[:20],
        "sum_mismatch_count": len(mism), "rounding_notes": rounding[:20], "rounding_note_count": len(rounding),
        "rows_by_month": dict(sorted(by_m.items())),
        "request_count": getattr(client, "request_count", None),
    }
    asof = trading[-1] if trading else None
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=rows, asof=asof, source_urls=urls[:1] + urls[-1:],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("FAO participant-wise open interest, Client/DII/FII/Pro (from 2025-11-01).")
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
