# -*- coding: utf-8 -*-
"""NSE F&O bhavcopy (current UDiFF format): stock-futures open interest + basis, last 60 sessions (W4a node 5).

Endpoint (verified live 2026-10-26):
  https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_YYYYMMDD_F_0000.csv.zip
  one CSV per session (~7 MB unzipped, ~1.3 MB zipped). 404 = holiday / not published yet
  (today's file appears after ~18:00 IST). Columns used: TradDt, FinInstrmTp (STF = stock future),
  TckrSymb, XpryDt, ClsPric, LastPric, SttlmPric, UndrlygPric (spot), OpnIntrst, ChngInOpnIntrst,
  TtlTradgVol (contracts), TtlTrfVal (INR), NewBrdLotQty.

Output  design/data/feeds/fo_oi.jsonl  - one row per (stock-futures symbol, session):
  date, symbol, lot_size, fut_oi (shares, ALL expiries summed), fut_oi_contracts (= fut_oi / lot_size),
  oi_chg (fut_oi minus the previous session's fut_oi in this file; null on the first session),
  oi_chg_pct, oi_chg_reported (sum of the exchange's ChngInOpnIntrst; blind to contracts that expired),
  near_expiry, dte_near, fut_close (near contract), fut_settle (near), fut_last (near), spot_close
  (UndrlygPric), basis (fut_close - spot), basis_pct, fut_volume_contracts, fut_turnover_cr, oi_by_expiry,
  and, when the local cash bhavcopy store has that session, spot_cash_close + basis_vs_cash_pct.
Parsed per-session rows are cached under design/data/feeds/_cache/fo_YYYYMMDD.rows.json (immutable once a
session is published), so a rerun only downloads new sessions.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "fo_oi"
URL_FMT = "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{ymd}_F_0000.csv.zip"
DEFAULT_SESSIONS = 60
MAX_LOOKBACK_DAYS = 120


def url_for(day: dt.date) -> str:
    return URL_FMT.format(ymd=day.strftime("%Y%m%d"))


def parse_fo_csv(text: str) -> list[dict]:
    """Aggregate one UDiFF F&O CSV into per-symbol stock-futures rows (no cross-day fields yet)."""
    rd = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    need = {"TradDt", "FinInstrmTp", "TckrSymb", "XpryDt", "ClsPric", "OpnIntrst"}
    if not rd.fieldnames or not need.issubset(set(rd.fieldnames)):
        raise FeedFetchError(f"F&O CSV has unexpected columns: {rd.fieldnames}")
    by_sym: dict[str, list[dict]] = {}
    tdate = None
    for r in rd:
        if r["FinInstrmTp"] != "STF":
            continue
        d = fl.parse_date(r["TradDt"])
        if d is None:
            continue
        tdate = tdate or d
        by_sym.setdefault(r["TckrSymb"].strip().upper(), []).append(r)
    out = []
    for sym, cons in sorted(by_sym.items()):
        cons = [c for c in cons if fl.parse_date(c["XpryDt"]) is not None]
        if not cons:
            continue
        cons.sort(key=lambda c: fl.parse_date(c["XpryDt"]))
        d = fl.parse_date(cons[0]["TradDt"])
        near = next((c for c in cons if fl.parse_date(c["XpryDt"]) >= d), cons[0])
        lot = fl.to_int(near.get("NewBrdLotQty"))
        expiry_oi = [fl.to_int(c.get("OpnIntrst")) for c in cons]
        oi = sum(expiry_oi) if all(v is not None for v in expiry_oi) else None
        chg_rep = sum(fl.to_int(c.get("ChngInOpnIntrst")) or 0 for c in cons)
        close = fl.to_float(near.get("ClsPric"))
        spot = fl.to_float(near.get("UndrlygPric"))
        basis = round(close - spot, 4) if (close is not None and spot not in (None, 0)) else None
        vol = sum(fl.to_int(c.get("TtlTradgVol")) or 0 for c in cons)
        val = sum(fl.to_float(c.get("TtlTrfVal")) or 0.0 for c in cons)
        nx = fl.parse_date(near["XpryDt"])
        out.append({
            "date": d.isoformat(), "symbol": sym, "lot_size": lot,
            "fut_oi": oi, "fut_oi_contracts": round(oi / lot, 2) if lot and oi is not None else None,
            "oi_chg_reported": chg_rep,
            "near_expiry": nx.isoformat(), "dte_near": (nx - d).days,
            "fut_close": close, "fut_settle": fl.to_float(near.get("SttlmPric")), "fut_last": fl.to_float(near.get("LastPric")),
            "spot_close": spot, "basis": basis,
            "basis_pct": round(basis / spot * 100, 4) if basis is not None and spot else None,
            "fut_volume_contracts": vol, "fut_turnover_cr": round(val / 1e7, 3),
            "oi_by_expiry": {fl.parse_date(c["XpryDt"]).isoformat(): fl.to_int(c.get("OpnIntrst")) for c in cons},
        })
    return out


def add_oi_change(rows_by_day: dict) -> list[dict]:
    """Flatten {date: [rows]} adding oi_chg / oi_chg_pct vs the previous session present in the data."""
    out, prev = [], {}
    for day in sorted(rows_by_day):
        cur = {}
        for r in rows_by_day[day]:
            r = dict(r)
            # Old session caches may contain a partial sum from the former zero-fill.
            if any(v is None for v in (r.get("oi_by_expiry") or {}).values()):
                r["fut_oi"] = r["fut_oi_contracts"] = None
            p = prev.get(r["symbol"])
            if p is not None and r["fut_oi"] is not None:
                r["oi_chg"] = r["fut_oi"] - p
                r["oi_chg_pct"] = round(r["oi_chg"] / p * 100, 3) if p else None
            else:
                r["oi_chg"], r["oi_chg_pct"] = None, None
            cur[r["symbol"]] = r["fut_oi"]
            out.append(r)
        prev = cur
    return out


CASH_DIR = fl.ROOT.parent / "data" / "bhavcopy"        # read-only: the project's cash bhavcopy store


def load_cash_closes(day: dt.date, cash_dir: Path = CASH_DIR):
    """{SYMBOL: CLOSE_PRICE} (EQ series) from the local sec_bhavdata_full file, or None when absent."""
    f = Path(cash_dir) / f"sec_bhavdata_full_{day.strftime('%d%m%Y')}.csv"
    if not f.exists():
        return None
    out = {}
    try:
        for row in csv.DictReader(io.StringIO(f.read_text(encoding="utf-8", errors="replace"))):
            row = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
            if row.get("SERIES") == "EQ":
                px = fl.to_float(row.get("CLOSE_PRICE"))
                if px:
                    out[row.get("SYMBOL", "").upper()] = px
    except OSError:
        return None
    return out


def add_cash_spot(rows: list[dict], cash_dir: Path = CASH_DIR) -> dict:
    """Optional enrichment: spot_cash_close + basis_vs_cash_pct where the local cash bhavcopy exists.
    Returns {'days_matched': n, 'max_abs_diff_pct': x} for the meta block."""
    cache, diffs, days = {}, [], set()
    for r in rows:
        d = r["date"]
        if d not in cache:
            cache[d] = load_cash_closes(fl.parse_date(d), cash_dir)
        cash = cache[d]
        px = cash.get(r["symbol"]) if cash else None
        if px and r.get("fut_close") is not None:
            r["spot_cash_close"] = px
            r["basis_vs_cash_pct"] = round((r["fut_close"] - px) / px * 100, 4)
            if r.get("spot_close"):
                diffs.append(abs(px - r["spot_close"]) / px * 100)
            days.add(d)
    return {"days_matched": len(days), "max_abs_diff_pct": round(max(diffs), 4) if diffs else None,
            "mean_abs_diff_pct": round(sum(diffs) / len(diffs), 4) if diffs else None}


def _cache_file(out_dir: Path, day: dt.date) -> Path:
    return Path(out_dir) / "_cache" / f"fo_{day.strftime('%Y%m%d')}.rows.json"


def fetch_session(client, day: dt.date, out_dir: Path):
    """Rows for one session, or None when NSE has no file (404). Raises FeedFetchError otherwise."""
    cf = _cache_file(out_dir, day)
    cached = fl.read_json(cf)
    if isinstance(cached, list) and cached:
        return cached
    try:
        body = client.get_bytes(url_for(day))
    except FeedFetchError as e:
        if e.status == 404:
            return None
        raise
    try:
        z = zipfile.ZipFile(io.BytesIO(body))
        text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    except (zipfile.BadZipFile, IndexError) as e:
        raise FeedFetchError(f"bad zip for {day}: {e}", url=url_for(day))
    rows = parse_fo_csv(text)
    if not rows:
        raise FeedFetchError(f"no stock-futures rows in the {day} file", url=url_for(day))
    fl.write_json_atomic(cf, rows)
    return rows


def run(since, until, *, sessions=DEFAULT_SESSIONS, client=None, out_dir=fl.OUT_DIR, dry_run=False,
        explicit_window=False) -> dict:
    client = client or default_client()
    out_dir = Path(out_dir)
    rows_by_day, skipped, errors = {}, [], []
    day = until
    floor = since if explicit_window else until - dt.timedelta(days=MAX_LOOKBACK_DAYS)
    need = sessions + 1                       # one extra leading session so the oldest kept row gets an oi_chg
    while day >= floor and (explicit_window or len(rows_by_day) < need):
        if day.weekday() < 5:
            try:
                rows = fetch_session(client, day, out_dir)
                if rows is None:
                    skipped.append(day.isoformat())
                else:
                    rows_by_day[day.isoformat()] = rows
            except FeedFetchError as e:
                errors.append(f"{day}: {e}")
        day -= dt.timedelta(days=1)
    fresh = add_oi_change(rows_by_day)
    if not explicit_window and len(rows_by_day) > sessions:
        lead = min(rows_by_day)
        fresh = [r for r in fresh if r["date"] != lead]
        rows_by_day = {d: v for d, v in rows_by_day.items() if d != lead}
    spot_check = add_cash_spot(fresh) if fresh else {}
    prev = fl.read_jsonl(out_dir / f"{NAME}.jsonl")
    fresh_keys = {(r["date"], r["symbol"]) for r in fresh}
    rows = sorted([r for r in prev if (r["date"], r["symbol"]) not in fresh_keys] + fresh,
                  key=lambda r: (r["date"], r["symbol"]))
    status, reason = fl.OK, ""
    if errors:
        status = fl.PARTIAL if fresh else fl.FAILED
        reason = "; ".join(errors)[:600]
    if not fresh and not errors:
        status, reason = fl.FAILED, "fetch produced zero rows"
    if fresh and not explicit_window and len(rows_by_day) < sessions:
        status = fl.PARTIAL
        reason = (reason + "; " if reason else "") + f"only {len(rows_by_day)} of {sessions} sessions found in {MAX_LOOKBACK_DAYS} days"
    held_sessions = sorted({r["date"] for r in rows})
    asof = held_sessions[-1] if held_sessions else None
    latest_symbols = len({r["symbol"] for r in rows if r["date"] == asof}) if asof else 0
    extra = {"sessions": len(held_sessions), "sessions_fetched_this_run": len(rows_by_day),
             "session_range": [held_sessions[0], held_sessions[-1]] if held_sessions else None,
             "rows_fetched_this_run": len(fresh), "rows_held": len(rows),
             "weekdays_without_file": sorted(skipped),
             "symbols_latest": latest_symbols,
             "spot_check_vs_cash_bhavcopy": spot_check,
             "note": "weekdays_without_file are NSE holidays, or today's file before ~18:00 IST. spot_close is the "
                     "exchange's UndrlygPric; spot_cash_close (local cash bhavcopy) is added where that file exists"}
    fl.stamp_pit(rows, key=lambda r: (r["date"], r["symbol"]), prev_rows=prev)         # audit m2: published_at / first_seen_at
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=(client.urls_used or [URL_FMT])[-5:] + (
        ["... %d session files: %s" % (len(rows_by_day), URL_FMT)] if len(rows_by_day) > 5 else []),
        status=status, reason=reason, since=min(rows_by_day) if rows_by_day else fl.iso(since), until=fl.iso(until),
        dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("NSE F&O bhavcopy: stock-futures OI + basis (last 60 sessions).")
    ap.add_argument("--sessions", type=int, default=DEFAULT_SESSIONS, help="how many sessions back from --until")
    a = ap.parse_args(argv)
    until = fl.parse_date(a.until) if a.until else fl.today_ist()
    explicit = bool(a.since)
    since = fl.parse_date(a.since) if a.since else until - dt.timedelta(days=MAX_LOOKBACK_DAYS)
    if since is None or until is None or since > until:
        raise SystemExit("bad --since/--until")
    try:
        meta = run(since, until, sessions=a.sessions, out_dir=Path(a.out_dir), dry_run=a.dry_run, explicit_window=explicit)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
