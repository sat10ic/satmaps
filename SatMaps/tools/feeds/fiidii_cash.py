# -*- coding: utf-8 -*-
"""NSE FII/DII cash-market buy / sell / net (EGE W2, node EGE_W2).

Endpoint (probed live 2026-10-31): https://www.nseindia.com/api/fiidiiTradeReact
  * returns a JSON list of two rows for the LATEST session only: category "FII/FPI" and "DII", date "30-Oct-2026",
    buyValue / sellValue / netValue in INR crore (strings).
  * the date parameter is ignored: ?date=29-10-2026 returned the 30-Oct-2026 session (probe 2026-10-31).
  * so the history is what the feed has accumulated run by run. The file is merged with its previous rows, a
    re-fetched day replaces its own rows, nothing is ever deleted. The status is PARTIAL on purpose: the depth
    is only what has been seen, not a backfill. No archive of the cash series was found in the probes (the
    nsearchives fii_stats files are derivatives statistics, a different series, and are not used).
  * validation: buy - sell must equal net (within 0.05 crore), otherwise the row is dropped and counted.

Output design/data/feeds/fiidii_cash.jsonl, one row per (date, category):
  category (FII | DII), date, as_of (= date), period_end (= date), published_at (null: no broadcast time in the
  response), buy_cr, sell_cr, net_cr, source_url, first_seen_at, content_hash.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "fiidii_cash"
URL = "https://www.nseindia.com/api/fiidiiTradeReact"
FILE = f"{NAME}.jsonl"
CATEGORY = {"FII/FPI": "FII", "FII": "FII", "DII": "DII"}
TOL_CR = 0.05


def parse_fiidii(payload, url: str = URL) -> tuple[list[dict], list[str]]:
    """-> (rows, problems). Unknown categories and rows whose net does not reconcile are dropped and reported."""
    if not isinstance(payload, list):
        raise FeedFetchError(f"fiidiiTradeReact: expected a list, got {type(payload).__name__}", url=url)
    rows, problems = [], []
    for r in payload:
        cat = CATEGORY.get(str(r.get("category") or "").strip().upper())
        d = fl.parse_date(r.get("date"))
        buy, sell, net = (fl.to_float(r.get(k)) for k in ("buyValue", "sellValue", "netValue"))
        if cat is None or d is None or None in (buy, sell, net):
            problems.append(f"unreadable row {r!r}")
            continue
        if abs((buy - sell) - net) > TOL_CR:
            problems.append(f"{cat} {d}: buy-sell {buy - sell:.2f} != net {net:.2f}")
            continue
        rows.append({"category": cat, "date": d.isoformat(), "as_of": d.isoformat(), "period_end": d.isoformat(),
                     "published_at": None, "buy_cr": buy, "sell_cr": sell, "net_cr": net, "source_url": url})
    return rows, problems


def _key(r: dict):
    return (r["date"], r["category"])


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    path = Path(out_dir) / FILE
    prev = fl.read_jsonl(path)
    errors, problems = [], []
    new = []
    try:
        payload = client.get_json(URL, cache=False)
        new, problems = parse_fiidii(payload, URL)
    except FeedFetchError as e:
        errors.append(str(e))
    new = [r for r in new if fl.parse_date(r["date"]) and since <= fl.parse_date(r["date"]) <= until]
    fresh = {_key(r) for r in new}
    kept = [r for r in prev if _key(r) not in fresh]          # history accumulated by earlier runs
    rows = sorted(kept + new, key=lambda r: (r["date"], r["category"]))
    fl.stamp_pit(rows, key=_key, prev_rows=prev)

    status, reason = fl.PARTIAL, "endpoint serves the latest session only; rows are what has been accumulated since the first run"
    if errors:
        status = fl.PARTIAL if rows else fl.FAILED
        reason = "; ".join(errors)[:600]
    if problems:
        reason += f"; {len(problems)} rows dropped: " + "; ".join(problems[:3])
    days = sorted({r["date"] for r in rows})
    extra = {"sessions_held": len(days), "first_session_held": days[0] if days else None,
             "latest_session": days[-1] if days else None, "rows_dropped_this_run": len(problems),
             "served_depth": "latest session only (date parameter ignored)",
             "request_count": getattr(client, "request_count", None)}
    asof = days[-1] if days else None
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=rows, asof=asof, source_urls=[URL],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("NSE FII/DII cash buy/sell/net; accumulates one session per run (latest-only endpoint).")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, fl.dt.date(2000, 1, 1))
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), data_file=FILE, rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
