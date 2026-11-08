# -*- coding: utf-8 -*-
"""Freshness gate for the W4a feeds. Exit 0 = every feed fresh; 1 = at least one feed stale / failed /
blocked / never run (each one is NAMED on stdout); 2 = the registry itself is missing or unreadable.
The `earnings` feed needs a manual browser export: its problems are WARNINGS ("quality labels: manual export needed"),
printed but exit 0 unless --strict, because results dates and timing come from NSE (results_nse).

  python tools/feeds/check_feeds.py                 # check all feeds against design/data/feeds/feed_registry.json
  python tools/feeds/check_feeds.py --rebuild       # rebuild the registry from the <feed>.meta.json files first
  python tools/feeds/check_feeds.py --feeds deals,fo_oi --today 2026-10-30

Staleness = today (IST) minus the registry's `asof`, in calendar days, greater than the feed's max_lag_days.
A feed whose last attempt FAILED or is BLOCKED is reported even when its retained data is recent.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feed_registry as fr
from . import feedlib as fl


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fail when a W4a feed is stale, failed or blocked.")
    ap.add_argument("--registry-dir", default=str(fl.OUT_DIR))
    ap.add_argument("--rebuild", action="store_true", help="rebuild the registry from the meta files before checking")
    ap.add_argument("--feeds", help="comma list; default all registered feeds")
    ap.add_argument("--today", help="YYYY-MM-DD override (tests)")
    ap.add_argument("--strict", action="store_true", help="treat warnings (the manual earningspulse export) as failures too")
    a = ap.parse_args(argv)
    d = Path(a.registry_dir)
    reg = fr.rebuild(d) if a.rebuild else fr.load(d)
    if not (d / fr.REGISTRY_NAME).exists() or not reg.get("feeds"):
        print(f"REGISTRY MISSING: {d / fr.REGISTRY_NAME} (run a feed, or --rebuild)", file=sys.stderr)
        return 2
    today = fl.parse_date(a.today) if a.today else fl.today_ist()
    names = [n.strip() for n in a.feeds.split(",")] if a.feeds else None
    problems = fr.evaluate(reg, today, names)
    for n in (names or list(fr.FEED_SPECS)):
        e = reg["feeds"].get(n) or {}
        pr = next((p for p in problems if p["feed"] == n), None)
        flag = "ok" if pr is None else ("WARN" if pr["severity"] == "warning" else "STALE/BAD")
        print(f"{flag:9s} {n:14s} status={e.get('status')} asof={e.get('asof')} rows={e.get('row_count')} "
              f"max_lag={e.get('max_lag_days') if e.get('max_lag_days') is not None else '-'}d last_success={e.get('last_success')}")
    errors = [p for p in problems if p["severity"] == "error"]
    warns = [p for p in problems if p["severity"] == "warning"]
    if errors:
        print("\nNOT FRESH: " + ", ".join(p["feed"] for p in errors))
        for p in errors:
            print(f"  - {p['feed']}: {p['problem']} - {p['detail']}")
    if warns:
        print("\nWARNING (not a stale-data error): " + ", ".join(p["feed"] for p in warns))
        for p in warns:
            print(f"  - {p['feed']}: {p['detail']}")
    if errors or (warns and a.strict):
        return 1
    print("\nall feeds fresh" + (" (warnings above)" if warns else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
