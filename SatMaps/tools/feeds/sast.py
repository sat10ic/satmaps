# -*- coding: utf-8 -*-
"""SAST Regulation 29 disclosures (EGE W1): substantial acquisitions / disposals (>=5 % holders, +/-2 % moves). UNTESTED data.

Endpoint (probed live 2026-10-31, needs the nseindia.com cookie warm-up that nse_http does):
  https://www.nseindia.com/api/corporate-sast-reg29?index=equities&from_date=DD-MM-YYYY&to_date=DD-MM-YYYY
  -> {"acqNameList": [...], "data": [...]}; the window filters on the FILING time (`timestamp`). One call for
  2025-11-01..2026-10-31 returned 5,483 rows = 5,483 distinct application_no, so no cap was seen; the run still walks
  month windows and compares the total with the whole-window row count (see `crosscheck` in the meta).
Per row (NSE keys): symbol, company, acquirerName, acqSaleType (Acquisition / Sale / Both / Others), acqType, acquisitionMode,
  regType (Reg29(1) = crossing 5 %, Reg29(2) = +/-2 % move), promoterType (Y/N/null), acquirerDate ("DD-MON-YYYY to DD-MON-YYYY"
  = transaction dates), noOfShareAcq / noOfShareSale / noOfShareAft, totAcqShare / totSaleShare / totAftShare (percent of
  total share capital), totAcqDiluted / totAftDiluted, timestamp (filing), attachement, application_no.
NSE gives no "before" column. pct_before is DERIVED = pct_after - pct_acquired + pct_sold and is flagged `pct_before_derived`
(None when pct_after is missing, or when the derivation falls outside 0..100 % because the filer's own figures do not add
up: then `pct_inconsistent` is true; ~14 of 5,483 rows on the first run). A "-" or empty NSE field is None, never 0.

Output design/data/feeds/sast.jsonl, one row per application_no:
  application_no, symbol, company, acquirer, direction (ACQ | SALE | BOTH | OTHER), acq_type, mode, regulation,
  is_promoter (True/False/None), txn_from, txn_to, filed_at, filed_date, lag_days (filed - txn_to),
  shares_acquired, shares_sold, shares_after, pct_acquired, pct_sold, pct_after, pct_before, pct_before_derived, pct_inconsistent,
  diluted_pct_after, remarks, attachment.
Point-in-time fields: isin (always null: the SAST payload carries no ISIN; resolve by symbol), period_end (= txn_to), published_at
(filing timestamp, IST), first_seen_at, source_url (the window URL), content_hash.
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

NAME = "sast"
URL = "https://www.nseindia.com/api/corporate-sast-reg29"
DEFAULT_DAYS = 365
CHUNK_DAYS = 31
_DIRECTION = {"acquisition": "ACQ", "sale": "SALE", "both": "BOTH"}


def _ts(s):
    """'29-Oct-2026 12:36' -> ('2026-10-29T12:36:00', date)."""
    d = fl.parse_date(s)
    if d is None:
        return None, None
    m = re.search(r"(\d{1,2}):(\d{2})", str(s))
    return (f"{d.isoformat()}T{int(m[1]):02d}:{m[2]}:00" if m else d.isoformat()), d


def _txn_dates(s):
    parts = re.findall(r"\d{1,2}-[A-Za-z]{3}-\d{4}", str(s or ""))
    ds = [fl.parse_date(p) for p in parts]
    ds = [d for d in ds if d]
    return (ds[0], ds[-1]) if ds else (None, None)


def _yn(x):
    t = str(x or "").strip().upper()
    return True if t == "Y" else False if t == "N" else None


def parse_sast(payload, source_url=None) -> list[dict]:
    """NSE corporate-sast-reg29 JSON -> normalised rows. A row without symbol, filing time or application_no is dropped."""
    data = payload.get("data") if isinstance(payload, dict) else payload
    out = []
    for r in data or []:
        filed_at, filed = _ts(r.get("timestamp") or r.get("sysTime"))
        app = str(r.get("application_no") or "").strip()
        sym = str(r.get("symbol") or "").strip().upper()
        if not (app and sym and filed):
            continue
        t0, t1 = _txn_dates(r.get("acquirerDate"))
        acq, sold, aft = fl.to_float(r.get("totAcqShare")), fl.to_float(r.get("totSaleShare")), fl.to_float(r.get("totAftShare"))
        before = round(aft - (acq or 0.0) + (sold or 0.0), 4) if aft is not None else None
        inconsistent = before is not None and not (-0.05 <= before <= 100.05)   # the filer's own numbers do not add up
        if inconsistent:
            before = None
        rem = (r.get("remarks") or "").strip() or None
        out.append({
            "application_no": app, "symbol": sym, "isin": None, "company": r.get("company"),
            "acquirer": re.sub(r"\s+", " ", str(r.get("acquirerName") or "")).strip() or None,
            "direction": _DIRECTION.get(str(r.get("acqSaleType") or "").strip().lower(), "OTHER"),
            "acq_type": r.get("acqType"), "mode": r.get("acquisitionMode"), "regulation": r.get("regType"),
            "is_promoter": _yn(r.get("promoterType")),
            "txn_from": fl.iso(t0), "txn_to": fl.iso(t1), "filed_at": filed_at, "filed_date": filed.isoformat(),
            "lag_days": (filed - t1).days if t1 else None,
            "shares_acquired": fl.to_int(r.get("noOfShareAcq")), "shares_sold": fl.to_int(r.get("noOfShareSale")),
            "shares_after": fl.to_int(r.get("noOfShareAft")),
            "pct_acquired": acq, "pct_sold": sold, "pct_after": aft,
            "pct_before": before, "pct_before_derived": before is not None, "pct_inconsistent": inconsistent,
            "diluted_pct_after": fl.to_float(r.get("totAftDiluted")),
            "remarks": rem, "attachment": r.get("attachement") or None,
            "period_end": fl.iso(t1), "published_at": fl.to_ist_iso(filed_at), "source_url": source_url,
        })
    return out


def dedupe(rows: list[dict]) -> list[dict]:
    best = {}
    for r in rows:
        k = r["application_no"]
        if k not in best or r["filed_at"] >= best[k]["filed_at"]:
            best[k] = r
    return sorted(best.values(), key=lambda r: (r["filed_at"], r["application_no"]))


def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    rows, errors, urls = [], [], []
    for a, b in fl.date_chunks(since, until, CHUNK_DAYS):
        urls.append(f"{URL}?index=equities&from_date={fl.nse_date(a)}&to_date={fl.nse_date(b)}")   # cached windows are not in client.urls_used
        try:
            payload = client.get_json(URL, {"index": "equities", "from_date": fl.nse_date(a), "to_date": fl.nse_date(b)},
                                      cache=(b < fl.today_ist() - dt.timedelta(days=3)), cache_ttl=30 * 86400)
            if not isinstance(payload, dict) or "data" not in payload:
                raise FeedFetchError(f"unexpected payload shape {a}..{b}", url=URL)
            rows.extend(parse_sast(payload, source_url=urls[-1]))
        except FeedFetchError as e:
            errors.append(f"{a}..{b}: {e}")
    fresh = dedupe(rows)
    prev = fl.read_jsonl(Path(out_dir) / "sast.jsonl")
    fresh_keys = {r["application_no"] for r in fresh}
    rows = sorted([r for r in prev if r["application_no"] not in fresh_keys] + fresh,
                  key=lambda r: (r["filed_at"], r["application_no"]))
    if not fresh and not errors:
        errors.append("fetch produced zero rows")
    fl.stamp_pit(rows, key=lambda r: r["application_no"], prev_rows=prev)
    extra = {}
    try:   # cross-check: the whole window in one call must hold as many distinct filings as the month windows
        whole = client.get_json(URL, {"index": "equities", "from_date": fl.nse_date(since), "to_date": fl.nse_date(until)})
        n_whole = len({str(r.get("application_no")) for r in whole.get("data", [])})
        extra["crosscheck"] = {"whole_window_distinct_filings": n_whole, "chunked_distinct_filings": len(fresh)}
        if n_whole != len(fresh):
            errors.append(f"chunked total {len(fresh)} != whole-window total {n_whole}")
    except FeedFetchError as e:
        extra["crosscheck"] = {"error": str(e)}
    status, reason = fl.OK, ""
    if errors:
        status, reason = (fl.PARTIAL if fresh else fl.FAILED), "; ".join(errors)[:600]
    extra["rows_fetched_this_run"] = len(fresh)
    extra["rows_held"] = len(rows)
    if rows:
        extra["by_direction"] = {k: sum(1 for r in rows if r["direction"] == k) for k in ("ACQ", "SALE", "BOTH", "OTHER")}
        extra["by_regulation"] = {k: sum(1 for r in rows if r["regulation"] == k) for k in sorted({r["regulation"] or "?" for r in rows})}
        extra["promoter_rows"] = sum(1 for r in rows if r["is_promoter"])
        extra["pct_inconsistent_rows"] = sum(1 for r in rows if r["pct_inconsistent"])
        by_m = {}
        for r in rows:
            by_m[r["filed_date"][:7]] = by_m.get(r["filed_date"][:7], 0) + 1
        extra["rows_by_filed_month"] = dict(sorted(by_m.items()))
        lags = sorted(r["lag_days"] for r in rows if r["lag_days"] is not None)
        extra["median_lag_days"] = lags[len(lags) // 2] if lags else None
    asof = max((r["filed_date"] for r in rows), default=None)
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=urls,
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until), dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("SAST Reg 29 disclosures (last 12 months by default).")
    a = ap.parse_args(argv)
    until = fl.parse_date(a.until) if a.until else fl.today_ist()
    since = fl.parse_date(a.since) if a.since else until - dt.timedelta(days=DEFAULT_DAYS - 1)
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
