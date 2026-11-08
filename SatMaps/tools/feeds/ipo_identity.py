# -*- coding: utf-8 -*-
"""Non-interactive refresh of the IPO identity list (W4a node 6; bug F6: the identity list is stale).

Consumer: build_theme_matrix.load_ipo_identity() reads design/data/ipo_in_year_<date>.csv (path in
IPO_IDENTITY_REL). Header and cell formats expected (verified against the live file, 2026-10-26):
  Company Name,Symbol,Listed On,Issue Price,Listing Day Close,Listing Day Gain/Loss Change,
  Listing Day Gain/Loss Percentage Change,LTP,Gain/Loss Change,Gain/Loss Percentage Change
  Listed On = DD-MM-YYYY; prices are quoted with thousands separators (e.g. "1,675.00"); '-' is the
  placeholder; the percentage cells are unquoted with a leading space (" -7.32%").

Source (verified live 2026-10-26; found by the 2026-10-18 refresh in design/data/_refresh_20261018/):
  https://www.nseindia.com/api/NextApi/apiClient?functionName=getIPOTrackerSummary&type=ipo_year
  JSON {"data": [{SYMBOL, COMPANYNAME, LISTED_ON, ISSUE_PRICE, LISTED_DAY_CLOSE, LISTED_DAY_GAIN,
  LISTED_DAY_GAIN_PER, LTP, GAIN_LOSS, GAIN_LOSS_PER, MARKETTYPE (MAINBOARD|SME), CURRENT_PRICE}]}
  (the year-list the NSE IPO tracker page shows). The older getIPOTracker function name returns
  {"error": "Invalid function"}.

Outputs (the LIVE identity file is never touched):
  design/data/feeds/ipo_in_year_candidate.csv   candidate for the builder (NSE rows + old rows NSE dropped)
  design/data/feeds/ipo_identity_candidate.json  NSE rows verbatim + MARKETTYPE, for ipoOrigin / audit
  design/data/feeds/ipo_identity.meta.json       status, counts, validation, fidelity check vs the live file
To adopt: review the meta, then copy the candidate over the live file (or point IPO_IDENTITY_REL at it).
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "ipo_identity"
URL = "https://www.nseindia.com/api/NextApi/apiClient"
PARAMS = {"functionName": "getIPOTrackerSummary", "type": "ipo_year"}
REFERER = "https://www.nseindia.com/ipo-tracker?type=ipo_year"
HDR = ("Company Name,Symbol,Listed On,Issue Price,Listing Day Close,Listing Day Gain/Loss Change,"
       "Listing Day Gain/Loss Percentage Change,LTP,Gain/Loss Change,Gain/Loss Percentage Change")
LIVE_REL = Path("design") / "data" / "ipo_in_year_2026-09-23.csv"      # build_theme_matrix.IPO_IDENTITY_REL
MIN_ROWS = 100                                                        # a year list under this is a broken fetch
DATA_FILE = "ipo_in_year_candidate.csv"


def _num(v, zero_dash=False) -> str:
    if v is None or str(v).strip() in ("", "-"):
        return '"-"'
    try:
        x = float(str(v).replace(",", ""))
    except ValueError:
        return '"-"'
    if zero_dash and x == 0:
        return '"-"'
    return '"' + f"{x:,.2f}" + '"'


def _pct(v) -> str:
    if v is None or str(v).strip() in ("", "-"):
        return " -"
    try:
        return f" {float(v):.2f}%"
    except ValueError:
        return " -"


def _name(s) -> str:
    s = str(s).strip()
    return '"' + s.replace('"', '""') + '"' if ("," in s or '"' in s) else s


def to_csv_line(x: dict) -> str:
    return ",".join([_name(x["COMPANYNAME"]), str(x["SYMBOL"]).strip(), str(x["LISTED_ON"]).strip(),
                     _num(x.get("ISSUE_PRICE")), _num(x.get("LISTED_DAY_CLOSE"), True), _num(x.get("LISTED_DAY_GAIN")),
                     _pct(x.get("LISTED_DAY_GAIN_PER")), _num(x.get("LTP")), _num(x.get("GAIN_LOSS")),
                     _pct(x.get("GAIN_LOSS_PER"))])


def parse_year_list(payload) -> list[dict]:
    """Validate and return the NSE year-list rows. Raises FeedFetchError on anything that is not a real list."""
    if isinstance(payload, dict) and payload.get("error"):
        raise FeedFetchError(f"NSE answered an error: {payload.get('error')}", url=URL)
    data = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(data, list) or not data:
        raise FeedFetchError("IPO year list payload has no data rows", url=URL)
    rows = []
    for x in data:
        if not isinstance(x, dict) or not str(x.get("SYMBOL") or "").strip() or not x.get("COMPANYNAME"):
            continue
        if fl.parse_date(x.get("LISTED_ON")) is None:
            continue                                        # a row with no readable listing date is not an identity
        rows.append(x)
    if len(rows) < MIN_ROWS:
        raise FeedFetchError(f"IPO year list has only {len(rows)} usable rows (< {MIN_ROWS}); refusing it", url=URL)
    return rows


def split_live(text: str) -> dict:
    """{SYMBOL: (raw_line, parsed_row)} from the live identity CSV text."""
    text = text.lstrip("﻿")
    lines = text.split("\n")
    out = {}
    for l in lines[1:]:
        if not l.strip():
            continue
        r = next(csv.reader([l]))
        if len(r) >= 3:
            out[r[1].strip()] = (l.rstrip("\r"), r)
    return out


def build_candidate(nse_rows: list[dict], live_text: str | None, retain_old: bool = True):
    """(csv_text, stats). NSE rows first, then live rows NSE no longer lists (when retain_old)."""
    nse_syms = {str(x["SYMBOL"]).strip() for x in nse_rows}
    lines = [HDR] + [to_csv_line(x) for x in nse_rows]
    live = split_live(live_text) if live_text else {}
    retained = [s for s in live if s not in nse_syms] if retain_old else []
    lines += [live[s][0] for s in retained]
    mism = []
    for x in nse_rows:                                      # static columns 0-6 must be byte-identical to the live format
        s = str(x["SYMBOL"]).strip()
        if s in live:
            new = next(csv.reader([to_csv_line(x)]))
            if new[:7] != live[s][1][:7]:
                mism.append({"symbol": s, "new": new[:7], "live": live[s][1][:7]})
    stats = {"nse_rows": len(nse_rows), "retained_old_only": retained, "new_symbols": sorted(nse_syms - set(live)),
             "overlap": len(nse_syms & set(live)), "fidelity_mismatches": mism[:10], "fidelity_mismatch_count": len(mism)}
    return "\n".join(lines), stats


def validate(nse_rows: list[dict], today) -> dict:
    keys, dup, fut, bad_px, dates = {}, [], [], [], []
    for x in nse_rows:
        d = fl.parse_date(x["LISTED_ON"])
        k = (str(x["SYMBOL"]).strip(), d)
        if k in keys:
            dup.append(k[0])
        keys[k] = 1
        dates.append(d)
        if d > today:
            fut.append(k[0])
        ip, lc = fl.to_float(x.get("ISSUE_PRICE")), fl.to_float(x.get("LISTED_DAY_CLOSE"))
        if not ip or ip <= 0 or not lc or lc <= 0:
            bad_px.append(k[0])
    mt = {}
    for x in nse_rows:
        mt[x.get("MARKETTYPE")] = mt.get(x.get("MARKETTYPE"), 0) + 1
    return {"max_listing_date": fl.iso(max(dates)), "min_listing_date": fl.iso(min(dates)),
            "duplicate_symbol_date_keys": sorted(set(dup)), "future_listing_dates": fut,
            "invalid_prices": bad_px, "market_types": mt}


def run(*, client=None, out_dir=fl.OUT_DIR, dry_run=False, live_path: Path | None = None, retain_old: bool = True) -> dict:
    client = client or default_client()
    out_dir = Path(out_dir)
    live_path = live_path or (fl.ROOT / LIVE_REL)
    today = fl.today_ist()
    try:
        payload = client.get_json(URL, PARAMS, referer=REFERER)
        nse_rows = parse_year_list(payload)
    except FeedFetchError as e:
        return fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=[], status=fl.FAILED, reason=str(e),
                              source_urls=[URL + "?functionName=getIPOTrackerSummary&type=ipo_year"], dry_run=dry_run)
    try:
        live_text = Path(live_path).read_text(encoding="utf-8-sig")
    except OSError:
        live_text = None
    csv_text, stats = build_candidate(nse_rows, live_text, retain_old)
    val = validate(nse_rows, today)
    status, reason = fl.OK, ""
    problems = []
    if stats["fidelity_mismatch_count"]:
        problems.append(f"{stats['fidelity_mismatch_count']} overlapping rows differ from the live file in the static columns")
    if val["duplicate_symbol_date_keys"]:
        problems.append(f"duplicate keys {val['duplicate_symbol_date_keys'][:5]}")
    if val["future_listing_dates"]:
        problems.append(f"future listing dates {val['future_listing_dates'][:5]}")
    if problems:
        status, reason = fl.PARTIAL, "; ".join(problems)
    extra = {"validation": val, **stats, "live_file": str(LIVE_REL).replace("\\", "/"),
             "max_listing_age_days": (today - fl.parse_date(val["max_listing_date"])).days,
             "note": "asof is the fetch date (the year list is complete as of the fetch). The builder's own "
                     "dateAgeDays check measures the MAX LISTING DATE against the session; a quiet week with no "
                     "listing can read stale even with a fresh file. The LIVE identity file was not modified."}
    meta = fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=nse_rows, text_data=csv_text,
                          asof=today.isoformat(), source_urls=client.urls_used or [URL], status=status, reason=reason,
                          dry_run=dry_run, extra=extra)
    if not dry_run and meta["status"] in fl.GOOD:
        fl.write_json_atomic(out_dir / "ipo_identity_candidate.json", {"asof": today.isoformat(), "rows": nse_rows})
    return meta


def main(argv=None) -> int:
    ap = fl.base_parser("Refresh the IPO identity list candidate from the NSE IPO tracker.")
    ap.add_argument("--live-file", help="path of the live identity CSV to diff against")
    ap.add_argument("--no-retain-old", action="store_true", help="do not append live rows NSE no longer lists")
    a = ap.parse_args(argv)
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run, live_path=Path(a.live_file) if a.live_file else None,
               retain_old=not a.no_retain_old)
    fl.print_meta(meta)
    print(f"   nse_rows={meta.get('nse_rows')} new_symbols={len(meta.get('new_symbols') or [])} "
          f"retained_old_only={len(meta.get('retained_old_only') or [])} max_listing={meta.get('validation', {}).get('max_listing_date')}")
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
