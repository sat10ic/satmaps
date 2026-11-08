# -*- coding: utf-8 -*-
"""NSE "Corporate Filings - Pledged Data" (EGE W1). Probe-and-record: the endpoint exists but, probed 2026-10-31, serves NO rows.

Endpoints (the page's own JS, /dist/js/sections/corporate-filings.js, calls these; need the nseindia.com cookie warm-up):
  https://www.nseindia.com/api/corporate-pledgedata?index=equities[&symbol=XYZ][&from_date=..&to_date=..][&csv=true]
      JSON -> {"comNameList": [], "data": []}   (28 bytes, for: no params, index only, symbol=<8 listed names incl. SUZLON,
      ADANIENT, VEDL>, from/to dates, quarter; with and without the page Referer)
      csv=true -> a header-only CSV with the 15 columns below and zero data lines
  https://www.nseindia.com/api/corporate-pledge-holding -> {"data":[{"NUMBER_OF_COMPANY":"0","VALUE_OF_PLEDGE_HOLDING":null}]}
      i.e. NSE's own summary banner says 0 companies / no pledge value, so the empty table is not a client problem.
CSV columns: NAME OF COMPANY, TOTAL NO. OF ISSUED SHARES A+B+C, TOTAL PROMOTER HOLDING NO. OF SHARES (A), ... % A /(A+B+C),
  TOTAL PUBLIC HOLDING B, PROMOTER SHARES ENCUMBERED AS OF LAST QUARTER (X shares, % of promoter shares, % of total shares,
  value Rs cr), DISCLOSURE MADE BY PROMOTERS, NO. OF SHARES PLEDGED IN THE DEPOSITORY SYSTEM (pledged, total demat),
  (%) PLEDGE / DEMAT, Values(Rs. Cr.), BROADCAST DATE.
So there is no daily depository-pledge feed to ingest today. This module keeps asking: the day NSE serves rows it parses them into
design/data/feeds/pledge.jsonl (parse of real rows is Unverified: no real row has ever been seen), until then the feed is FAILED
with the reason recorded, and the registry shows it. The quarter-end promoter pledge % that DOES exist comes from
shareholding.py (XBRL pledge table, `promoter_pledge_pct`) and the Reg 31 pledge events are already in insider.jsonl (acq_disp PLEDGE).
"""
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "pledge"
URL = "https://www.nseindia.com/api/corporate-pledgedata"
SUMMARY_URL = "https://www.nseindia.com/api/corporate-pledge-holding"
REFERER = "https://www.nseindia.com/companies-listing/corporate-filings-pledged-data"
_COLS = [  # (output field, header prefix, kind)
    ("company", "NAME OF COMPANY", "s"), ("issued_shares", "TOTAL NO. OF ISSUED SHARES", "i"),
    ("promoter_shares", "TOTAL PROMOTER HOLDING NO. OF SHARES", "i"), ("promoter_pct", "TOTAL PROMOTER HOLDING %", "f"),
    ("public_shares", "TOTAL PUBLIC HOLDING", "i"), ("encumbered_shares", "PROMOTER SHARES ENCUMBERED AS OF LAST QUARTER NO. OF SHARES", "i"),
    ("encumbered_pct_of_promoter", "PROMOTER SHARES ENCUMBERED AS OF LAST QUARTER % OF PROMOTER", "f"),
    ("encumbered_pct_of_total", "PROMOTER SHARES ENCUMBERED AS OF LAST QUARTER % OF TOTAL", "f"),
    ("encumbered_value_cr", "PROMOTER SHARES ENCUMBERED AS OF LAST QUARTER VALUES", "f"),
    ("disclosure_by_promoters", "DISCLOSURE MADE BY PROMOTERS", "s"),
    ("depository_pledged_shares", "NO. OF SHARES PLEDGED IN THE DEPOSITORY SYSTEM NO. OF SHARES PLEDGED", "i"),
    ("depository_demat_shares", "NO. OF SHARES PLEDGED IN THE DEPOSITORY SYSTEM TOTAL NO. OF DEMAT", "i"),
    ("depository_pledge_pct_of_demat", "(%) PLEDGE / DEMAT", "f"),
    ("depository_pledged_value_cr", "VALUES(RS. CR.)", "f"), ("broadcast_date", "BROADCAST DATE", "d"),
]


def parse_pledge_csv(text: str) -> list[dict]:
    """The pledged-data CSV -> rows (header matched by prefix, upper-cased). Header-only text -> []."""
    rows = [r for r in csv.reader(io.StringIO(text.lstrip("﻿"))) if any(c.strip() for c in r)]
    if len(rows) < 2:
        return []
    header = [c.strip().upper() for c in rows[0]]
    idx = {}
    for field, prefix, _ in _COLS:
        idx[field] = next((i for i, h in enumerate(header) if h.startswith(prefix)), None)
    if idx["company"] is None:
        raise FeedFetchError(f"pledged-data CSV has an unexpected header: {rows[0][:4]}")
    out = []
    for r in rows[1:]:
        rec = {}
        for field, _, kind in _COLS:
            i = idx[field]
            v = r[i].strip() if i is not None and i < len(r) else ""
            rec[field] = (fl.to_int(v) if kind == "i" else fl.to_float(v) if kind == "f"
                          else fl.iso(fl.parse_date(v)) if kind == "d" else (v or None))
        if rec["company"]:
            out.append(rec)
    return out


def run(*, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    summary = None
    try:
        summary = client.get_json(SUMMARY_URL, referer=REFERER)
        s0 = (summary.get("data") or [{}])[0]
    except FeedFetchError as e:
        s0 = {"error": str(e)}
    rows, reason = [], ""
    try:
        text = client.get_bytes(URL, {"index": "equities", "csv": "true"}, referer=REFERER).decode("utf-8-sig", "replace")
        if text.lstrip()[:1] in "{<":
            raise FeedFetchError(f"expected CSV, got {text[:80]!r}", url=URL)
        rows = parse_pledge_csv(text)
    except FeedFetchError as e:
        reason = str(e)
    extra = {"summary_banner": s0, "endpoint_note": "api/corporate-pledgedata exists (CSV header served) but carries no data rows"}
    if not rows and not reason:
        reason = (f"NSE serves zero pledged-data rows (corporate-pledgedata csv header only; corporate-pledge-holding says "
                  f"NUMBER_OF_COMPANY={s0.get('NUMBER_OF_COMPANY')!r}); quarter-end promoter pledge is in shareholding.jsonl")
    asof = max((r["broadcast_date"] for r in rows if r.get("broadcast_date")), default=None)
    for r in rows:
        r.update({"isin": None, "period_end": None, "published_at": fl.to_ist_iso(r.get("broadcast_date")), "source_url": URL})
    fl.stamp_pit(rows, key=lambda r: (r["company"], r.get("broadcast_date")), prev_rows=fl.read_jsonl(Path(out_dir) / "pledge.jsonl"))
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=[URL + "?index=equities&csv=true", SUMMARY_URL],
                          status=(fl.OK if rows else fl.FAILED), reason=reason, dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("NSE pledged-data (probe; the endpoint served no rows on 2026-10-31).")
    a = ap.parse_args(argv)
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
