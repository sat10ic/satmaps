# -*- coding: utf-8 -*-
"""Feed freshness registry: design/data/feeds/feed_registry.json (one entry per feed).

Each feed's finish step calls update_from_meta(); `python -m tools.feeds.feed_registry --rebuild`
(or check_feeds.py --rebuild) rebuilds every entry from the <feed>.meta.json files on disk.

Entry:  {last_success, last_attempt, asof, row_count, max_lag_days, status, reason, data_file, meta_file}
`status` is the status of the LAST ATTEMPT (OK / PARTIAL / FAILED / BLOCKED / NEVER_RUN); `asof` and
`last_success` come from the last attempt that produced data, so a FAILED rerun keeps showing how old the
retained data is. Staleness is computed at check time from asof and max_lag_days, not stored.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path
from typing import Optional

from .feedlib import (BLOCKED, FAILED, GOOD, OK, OUT_DIR, PARTIAL, now_ist, parse_date, read_json,
                      today_ist, write_json_atomic)

REGISTRY_NAME = "feed_registry.json"
NEVER_RUN = "NEVER_RUN"

# max_lag_days = calendar days between today (IST) and asof before the feed counts as stale.
# Daily exchange feeds: 4 covers a weekend plus one holiday. Sparse feeds get a wider tolerance.
FEED_SPECS = {
    "nifty500_membership": {"data_file": "nifty500_membership.jsonl", "meta_file": "nifty500_membership.meta.json",
                            "coverage_start": "2018-01-01", "max_lag_days": 190, "optional": True,
                            "note": "PIT reconstruction; historical intervals remain Unverified until release-chain review"},
    "announcements_archive": {"data_file": "announcements_archive.jsonl", "meta_file": "announcements_archive.meta.json",
                              "coverage_start": "2019-04-01", "max_lag_days": 3000, "optional": True,
                              "note": "Resumable monthly metadata-only filing archive; see cursor for coverage gaps"},
    "earnings":      {"data_file": "ep_earnings_new.jsonl", "meta_file": "earnings.meta.json", "coverage_start": None, "max_lag_days": 4, "manual": True,
                      "note": "earningspulse.ai filings; manual page snapshot (Vercel challenge blocks scripts)"},
    "results_nse":   {"data_file": "ep_earnings_merged.jsonl", "meta_file": "results_nse.meta.json", "coverage_start": None, "max_lag_days": 4,
                      "note": "results events derived from NSE announcements (dates/timing) merged with Earnings Pulse (quality labels)"},
    "deals":         {"data_file": "deals.jsonl", "meta_file": "deals.meta.json", "coverage_start": None, "max_lag_days": 4,
                      "note": "NSE bulk + block deals"},
    "announcements": {"data_file": "announcements.jsonl", "meta_file": "announcements.meta.json", "coverage_start": None, "max_lag_days": 4,
                      "note": "NSE corporate announcements + board-meeting intimations"},
    "insider":       {"data_file": "insider.jsonl", "meta_file": "insider.meta.json", "coverage_start": None, "max_lag_days": 5,
                      "note": "SEBI PIT disclosures (NSE)"},
    "fo_oi":         {"data_file": "fo_oi.jsonl", "meta_file": "fo_oi.meta.json", "coverage_start": None, "max_lag_days": 4,
                      "note": "NSE F&O UDiFF bhavcopy, stock futures OI + basis"},
    "ipo_identity":  {"data_file": "ipo_in_year_candidate.csv", "meta_file": "ipo_identity.meta.json", "coverage_start": None, "max_lag_days": 7,
                      "note": "NSE IPO tracker year list (candidate for design/data/ipo_in_year_*.csv)"},
    # EGE W1 feeds: UNTESTED, not yet consumed by any build. `optional` = problems are warnings, never a refresh gate failure.
    "deals_short":   {"data_file": "deals_short.jsonl", "meta_file": "deals_short.meta.json", "coverage_start": None, "max_lag_days": 5, "optional": True,
                      "note": "NSE short-selling report (daily short-sold qty per symbol), kept out of deals.jsonl"},
    "shareholding":  {"data_file": "shareholding.jsonl", "meta_file": "shareholding.meta.json", "coverage_start": None, "max_lag_days": 100, "optional": True,
                      "note": "quarterly shareholding pattern (NSE master list + XBRL): promoter/FPI/MF/insurance/public %, promoter pledge %, QoQ deltas"},
    "pledge":        {"data_file": "pledge.jsonl", "meta_file": "pledge.meta.json", "coverage_start": None, "max_lag_days": 4, "optional": True,
                      "note": "NSE pledged-data page: endpoint serves zero rows (probed 2026-10-31); FAILED until NSE publishes"},
    "sast":          {"data_file": "sast.jsonl", "meta_file": "sast.meta.json", "coverage_start": None, "max_lag_days": 5, "optional": True,
                      "note": "SAST Reg 29 acquirer disclosures (NSE)"},
    # EGE W2 feeds (node EGE_W2): index_history and fiidii_cash are PE_STATE inputs consumed by web/tools/market_state.py;
    # the rest are optional, not consumed by any build yet.
    "index_history": {"data_file": "index_history.jsonl", "meta_file": "index_history.meta.json", "coverage_start": "2023-11-01", "max_lag_days": 4,
                      "note": "NSE daily OHLC: NIFTY 50, MIDCAP 150, SMALLCAP 250, 500 (historicalOR/indicesHistory, from 2023-11-01); PE_STATE input"},
    "participant_oi": {"data_file": "participant_oi.jsonl", "meta_file": "participant_oi.meta.json", "coverage_start": "2025-11-01", "max_lag_days": 5, "optional": True,
                       "note": "FAO participant-wise OI, Client/DII/FII/Pro long+short per instrument (nsearchives, from 2025-11-01)"},
    "fiidii_cash":   {"data_file": "fiidii_cash.jsonl", "meta_file": "fiidii_cash.meta.json", "coverage_start": None, "max_lag_days": 4,
                      "note": "NSE FII/DII cash buy/sell/net; endpoint serves the latest session only, accumulated run by run; PE_STATE input"},
    "india_vix":     {"data_file": "india_vix.jsonl", "meta_file": "india_vix.meta.json", "coverage_start": "2023-11-01", "max_lag_days": 4, "optional": True,
                      "note": "NSE India VIX daily OHLC/close (historicalOR/vixhistory, backfilled from 2023-11-01); PE_STATE input"},
    "fo_ban":        {"data_file": "fo_ban.jsonl","meta_file": "fo_ban.meta.json", "coverage_start": "2023-11-01", "max_lag_days": 4, "optional": True,
                      "note": "NSE F&O securities in ban period (dated nsearchives files from 2023-11-01); MWPL not served"},
    "index_events":  {"data_file": "index_events.jsonl", "meta_file": "index_events.meta.json", "coverage_start": None, "max_lag_days": 45, "optional": True,
                      "note": "Nifty index add/drop/replacement press releases (niftyindices.com listing); members from a hand-read seed, PARTIAL"},
    "price_bands":   {"data_file": "price_bands.jsonl", "meta_file": "price_bands.meta.json", "coverage_start": None, "max_lag_days": 4, "optional": True,
                      "note": "NSE daily price bands (2%/5%/10%/20%/No Band) for circuit locks"},
    "corp_actions":  {"data_file": "corp_actions.jsonl", "meta_file": "corp_actions.meta.json", "coverage_start": None, "max_lag_days": 7, "optional": True,
                      "note": "NSE corporate actions (splits/bonuses/rights ex-dates) for quarantine"},
    "fno_symbols":   {"data_file": "fno_symbols.jsonl", "meta_file": "fno_symbols.meta.json", "coverage_start": None, "max_lag_days": 4, "optional": True,
                      "note": "NSE F&O underlying symbols nightly refresh for auction & surveillance"},
    "surveillance":  {"data_file": "surveillance_asm_esm.json", "meta_file": "surveillance.meta.json", "coverage_start": None, "max_lag_days": 5, "optional": True,
                      "note": "NSE ASM / ESM / GSM surveillance lists age check & sizing cap"},
}


def _meta_name(name: str) -> str:
    return FEED_SPECS.get(name, {}).get("meta_file", f"{name}.meta.json")


def load(out_dir: Path = OUT_DIR) -> dict:
    reg = read_json(Path(out_dir) / REGISTRY_NAME)
    if not isinstance(reg, dict) or "feeds" not in reg:
        reg = {"feeds": {}}
    return reg


def _entry_from_meta(name: str, meta: dict, prev: Optional[dict] = None) -> dict:
    spec = FEED_SPECS.get(name, {})
    prev = prev or {}
    good = meta.get("status") in GOOD
    return {
        "status": meta.get("status", FAILED),
        "reason": meta.get("reason"),
        "last_attempt": meta.get("fetched_at"),
        "last_success": meta.get("last_success") if not good else meta.get("fetched_at"),
        "asof": meta.get("asof") if good else (meta.get("previous_asof") or prev.get("asof")),
        "row_count": meta.get("row_count") if good else prev.get("row_count"),
        "max_lag_days": spec.get("max_lag_days", 4),
        "data_file": meta.get("data_file") or f"design/data/feeds/{spec.get('data_file', name + '.jsonl')}",
        "meta_file": f"design/data/feeds/{_meta_name(name)}",
        "note": spec.get("note"),
    }


def update_from_meta(name: str, meta: dict, out_dir: Path = OUT_DIR) -> dict:
    out_dir = Path(out_dir)
    reg = load(out_dir)
    reg["feeds"][name] = _entry_from_meta(name, meta, reg["feeds"].get(name))
    reg["generated_at"] = now_ist().isoformat()
    write_json_atomic(out_dir / REGISTRY_NAME, reg)
    return reg


def rebuild(out_dir: Path = OUT_DIR) -> dict:
    out_dir = Path(out_dir)
    reg = {"feeds": {}, "generated_at": now_ist().isoformat()}
    for name, spec in FEED_SPECS.items():
        meta = read_json(out_dir / spec["meta_file"])
        if isinstance(meta, dict):
            reg["feeds"][name] = _entry_from_meta(name, meta)
        else:
            reg["feeds"][name] = {"status": NEVER_RUN, "reason": "no meta file", "last_attempt": None,
                                  "last_success": None, "asof": None, "row_count": None,
                                  "max_lag_days": spec["max_lag_days"],
                                  "data_file": f"design/data/feeds/{spec['data_file']}",
                                  "meta_file": f"design/data/feeds/{spec['meta_file']}", "note": spec.get("note")}
    write_json_atomic(out_dir / REGISTRY_NAME, reg)
    return reg


MANUAL_WARNING = "quality labels: manual export needed"


def evaluate(reg: dict, today: Optional[dt.date] = None, required: Optional[list] = None) -> list:
    """Return one dict per problem feed: {feed, problem, detail, severity}. Empty list = everything fresh.
    severity is 'error', except for feeds that need a manual export (earnings): their problems are 'warning' because the
    dates and timing of results come from NSE (results_nse), only the quality labels depend on the export."""
    today = today or today_ist()
    names = required or list(FEED_SPECS)
    problems = []
    feeds = reg.get("feeds", {})
    for name in names:
        e = feeds.get(name)
        if not e:
            problems.append({"feed": name, "problem": "MISSING", "detail": "no registry entry (feed never ran)"})
            continue
        st = e.get("status")
        if st not in GOOD:
            problems.append({"feed": name, "problem": st or "UNKNOWN",
                             "detail": e.get("reason") or "last attempt did not produce data"})
            continue
        asof = parse_date(e.get("asof"))
        if asof is None:
            problems.append({"feed": name, "problem": "NO_ASOF", "detail": "registry entry has no asof date"})
            continue
        lag = (today - asof).days
        mx = e.get("max_lag_days", 4)
        if lag > mx:
            problems.append({"feed": name, "problem": "STALE",
                             "detail": f"asof {asof.isoformat()} is {lag} days old (max {mx})"})
        elif st == PARTIAL:
            pass                       # PARTIAL is data, flagged by status; not stale
    for p in problems:
        spec = FEED_SPECS.get(p["feed"], {})
        manual, optional = spec.get("manual"), spec.get("optional")
        p["severity"] = "warning" if (manual or optional) else "error"
        if manual:
            p["detail"] = f"{MANUAL_WARNING} ({p['problem']}: {p['detail']})"
        elif optional:
            p["detail"] = f"optional EGE feed, not consumed by the build yet ({p['problem']}: {p['detail']})"
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rebuild / show the feed registry.")
    ap.add_argument("--rebuild", action="store_true", help="rebuild from <feed>.meta.json files")
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    a = ap.parse_args(argv)
    reg = rebuild(Path(a.out_dir)) if a.rebuild else load(Path(a.out_dir))
    for n, e in reg["feeds"].items():
        print(f"{n:14s} {e.get('status'):9s} asof={e.get('asof')} rows={e.get('row_count')} max_lag={e.get('max_lag_days')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
