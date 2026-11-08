# -*- coding: utf-8 -*-
"""NSE bulk + block deals feed (W4a node 2).

Endpoint (verified live 2026-10-26):
  https://www.nseindia.com/api/historicalOR/bulk-block-short-deals
      ?optionType=bulk_deals|block_deals&from=DD-MM-YYYY&to=DD-MM-YYYY&csv=true
  NOTE: without csv=true the JSON form silently returns only the FIRST DAY of the range, capped at 70 rows
  (probe: 01-01-2026..26-10-2026 -> 70 rows, all 01-JAN-2026). csv=true returns the complete range, so that
  is what is used. Cross-check: https://www.nseindia.com/api/snapshot-capital-market-largedeal (latest day).
  BSE bulk deals: api.bseindia.com answers 403 Access Denied to scripted clients (Akamai); not fetched.
  SHORT SELLING (EGE W1, verified live 2026-10-31): same endpoint, optionType=short_selling (csv=true) ->
  CSV "Date ","Symbol ","Security Name ","Quantity " (daily short-sold quantity per symbol: no client, no price, no side).
  The JSON form (no csv=true) keys are SS_DATE, SS_SYMBOL, SS_NAME, SS_QTY. Stored in its OWN file deals_short.jsonl
  (feed `deals_short`, kind SHORT), NOT in deals.jsonl: consumers such as web/tools/top_movers_audit.py:530-533 treat every
  deals.jsonl row as a bulk/block buy and format value_cr, which is None for a short row (TypeError). Latest day is T+1:
  the 2026-10-31 pull ended at 2026-10-29.

Output  design/data/feeds/deals.jsonl  (one deal per line):
  date, symbol, security_name, client, client_class, side, quantity, price, value_cr, exchange, kind,
  remarks, round_trip (the same client trades BOTH sides of the same symbol on the same day)
Classification: tools/feeds/client_map.json (owner-editable).
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "deals"
URL = "https://www.nseindia.com/api/historicalOR/bulk-block-short-deals"
SNAPSHOT_URL = "https://www.nseindia.com/api/snapshot-capital-market-largedeal"
KINDS = {"BULK": "bulk_deals", "BLOCK": "block_deals"}
SHORT_NAME = "deals_short"
SHORT_OPTION = "short_selling"
SHORT_FILE = "deals_short.jsonl"
JSON_CAP = 70
CLIENT_MAP_PATH = Path(__file__).resolve().parent / "client_map.json"
DEFAULT_SINCE = fl.dt.date(2026, 1, 1)
CHUNK_DAYS = 92


# ----------------------------------------------------------------------------- classification
def norm_client(name) -> str:
    return re.sub(r"\s+", " ", str(name or "").upper()).strip()


class ClientClassifier:
    def __init__(self, spec: dict):
        self.overrides = {norm_client(k): v for k, v in (spec.get("overrides") or {}).items()}
        self.rules = []
        valid = set(spec.get("classes") or [])
        for r in spec.get("rules") or []:
            if valid and r["class"] not in valid:
                raise ValueError(f"client_map rule has unknown class {r['class']!r}")
            self.rules.append((re.compile(r["regex"], re.I), r["class"]))

    @classmethod
    def load(cls, path: Path = CLIENT_MAP_PATH) -> "ClientClassifier":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def classify(self, name) -> str:
        n = norm_client(name)
        if not n:
            return "UNKNOWN"
        if n in self.overrides:
            return self.overrides[n]
        for rx, cls in self.rules:
            if rx.search(n):
                return cls
        return "UNKNOWN"


# ----------------------------------------------------------------------------- parsing
def parse_deals_csv(text: str, kind: str) -> list[dict]:
    """Parse one NSE bulk/block CSV body. Header cells carry trailing spaces; numbers use Indian grouping."""
    text = text.lstrip("﻿")
    rdr = csv.reader(io.StringIO(text))
    rows = [r for r in rdr if any(c.strip() for c in r)]
    if not rows:
        return []
    header = [c.strip().lower() for c in rows[0]]

    def col(*names):
        for n in names:
            for i, h in enumerate(header):
                if h.startswith(n):
                    return i
        return None

    ci = {"date": col("date"), "symbol": col("symbol"), "name": col("security name"),
          "client": col("client name"), "side": col("buy"), "qty": col("quantity"),
          "price": col("trade price", "price"), "remarks": col("remarks")}
    if None in (ci["date"], ci["symbol"], ci["client"], ci["side"], ci["qty"], ci["price"]):
        raise FeedFetchError(f"deals CSV has an unexpected header: {rows[0]}")
    out = []
    for r in rows[1:]:
        def g(k):
            i = ci[k]
            return r[i].strip() if i is not None and i < len(r) else ""
        d = fl.parse_date(g("date"))
        qty, px = fl.to_int(g("qty")), fl.to_float(g("price"))
        side = g("side").upper()
        if d is None or not g("symbol") or side not in ("BUY", "SELL"):
            continue                       # a row we cannot read is dropped, never guessed
        out.append({
            "date": d.isoformat(), "symbol": g("symbol").upper(), "security_name": g("name") or None,
            "client": norm_client(g("client")), "side": side, "quantity": qty, "price": px,
            "value_cr": round(qty * px / 1e7, 4) if (qty is not None and px is not None) else None,
            "exchange": "NSE", "kind": kind, "remarks": (g("remarks") if g("remarks") not in ("", "-") else None),
        })
    return out


def parse_deals_json(payload: dict, kind: str) -> list[dict]:
    """NSE historicalOR JSON rows (BD_* keys). Only used for fixtures / fallback; the live path uses CSV."""
    out = []
    for r in payload.get("data", []):
        d = fl.parse_date(r.get("BD_DT_DATE"))
        side = str(r.get("BD_BUY_SELL") or "").upper()
        if d is None or side not in ("BUY", "SELL"):
            continue
        qty, px = fl.to_int(r.get("BD_QTY_TRD")), fl.to_float(r.get("BD_TP_WATP"))
        rem = r.get("BD_REMARKS")
        out.append({"date": d.isoformat(), "symbol": str(r.get("BD_SYMBOL") or "").upper(),
                    "security_name": r.get("BD_SCRIP_NAME"), "client": norm_client(r.get("BD_CLIENT_NAME")),
                    "side": side, "quantity": qty, "price": px,
                    "value_cr": round(qty * px / 1e7, 4) if (qty is not None and px is not None) else None,
                    "exchange": "NSE", "kind": kind, "remarks": rem if rem not in (None, "", "-") else None})
    return out


def _short_row(d, sym, name, qty):
    return {"date": d.isoformat(), "symbol": str(sym).upper(), "security_name": name or None,
            "client": None, "client_class": "NA", "side": "SHORT", "quantity": qty, "price": None, "value_cr": None,
            "exchange": "NSE", "kind": "SHORT", "remarks": None, "round_trip": False}


def parse_short_csv(text: str) -> list[dict]:
    """NSE short-selling CSV ("Date ","Symbol ","Security Name ","Quantity "). Rows keep the deals.jsonl schema; fields the
    report does not carry are None (client, price, value_cr, remarks), side is "SHORT", client_class "NA"."""
    rows = [r for r in csv.reader(io.StringIO(text.lstrip("\ufeff"))) if any(c.strip() for c in r)]
    if not rows:
        return []
    header = [c.strip().lower() for c in rows[0]]

    def col(name):
        return next((i for i, h in enumerate(header) if h.startswith(name)), None)

    ci = {"date": col("date"), "symbol": col("symbol"), "name": col("security name"), "qty": col("quantity")}
    if None in (ci["date"], ci["symbol"], ci["qty"]):
        raise FeedFetchError(f"short-selling CSV has an unexpected header: {rows[0]}")
    out = []
    for r in rows[1:]:
        def g(k):
            i = ci[k]
            return r[i].strip() if i is not None and i < len(r) else ""
        d, qty = fl.parse_date(g("date")), fl.to_int(g("qty"))
        if d is None or not g("symbol") or qty is None:
            continue                       # a row we cannot read is dropped, never guessed
        out.append(_short_row(d, g("symbol"), g("name"), qty))
    return out


def parse_short_json(payload: dict) -> list[dict]:
    """The JSON form of the same report (keys SS_*); used for the newest-day cross-check and fixtures."""
    out = []
    for r in (payload or {}).get("data", []):
        d, qty = fl.parse_date(r.get("SS_DATE")), fl.to_int(r.get("SS_QTY"))
        if d is None or not r.get("SS_SYMBOL") or qty is None:
            continue
        out.append(_short_row(d, r["SS_SYMBOL"], r.get("SS_NAME"), qty))
    return out


def dedupe_short(rows: list[dict]) -> list[dict]:
    best = {}
    for r in rows:
        best[(r["date"], r["symbol"])] = r          # one aggregate per symbol per day; a re-published day replaces it
    return sorted(best.values(), key=lambda r: (r["date"], r["symbol"]))


def enrich(rows: list[dict], clf: ClientClassifier) -> list[dict]:
    both = {}
    for r in rows:
        both.setdefault((r["date"], r["symbol"], r["client"], r["kind"]), set()).add(r["side"])
    for r in rows:
        r["client_class"] = clf.classify(r["client"])
        r["round_trip"] = len(both[(r["date"], r["symbol"], r["client"], r["kind"])]) == 2
    return rows


def _key(r: dict):
    return (r["date"], r["symbol"], r["client"], r["side"], r["quantity"], r["price"], r["kind"])


def dedupe(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        k = _key(r)
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    out.sort(key=lambda r: (r["date"], r["kind"], r["symbol"], r["client"], r["side"]))
    return out


# ----------------------------------------------------------------------------- run
def run(since, until, *, client=None, clf=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    client = client or default_client()
    clf = clf or ClientClassifier.load()
    rows, errors = [], []
    for kind, opt in KINDS.items():
        for a, b in fl.date_chunks(since, until, CHUNK_DAYS):
            params = {"optionType": opt, "from": fl.nse_date(a), "to": fl.nse_date(b), "csv": "true"}
            try:
                body = client.get_bytes(URL, params, cache=(b < fl.today_ist()), cache_ttl=30 * 86400)
                text = body.decode("utf-8-sig", "replace")
                if text.lstrip()[:1] in "{<":
                    raise FeedFetchError(f"expected CSV, got {text[:80]!r}", url=URL)
                rows.extend(parse_deals_csv(text, kind))
            except FeedFetchError as e:
                errors.append(f"{kind} {a}..{b}: {e}")
    fresh = enrich(dedupe(rows), clf)

    status, reason, extra = fl.OK, "", {}
    if errors:
        status = fl.PARTIAL if fresh else fl.FAILED
        reason = "; ".join(errors)[:600]

    # cross-check the newest day against the exchange snapshot (counts must agree)
    try:
        snap = client.get_json(SNAPSHOT_URL)
        sd = fl.parse_date(snap.get("as_on_date"))
        snap_bulk = len(snap.get("BULK_DEALS_DATA") or [])
        snap_block = len(snap.get("BLOCK_DEALS_DATA") or [])
        csv_bulk = sum(1 for r in fresh if r["kind"] == "BULK" and r["date"] == fl.iso(sd))
        extra["crosscheck"] = {"snapshot_as_on": fl.iso(sd), "snapshot_bulk_rows": snap_bulk,
                               "csv_bulk_rows_same_day": csv_bulk, "snapshot_block_rows": snap_block}
        if sd and since <= sd <= until and snap_bulk != csv_bulk:
            status = fl.PARTIAL if status == fl.OK else status
            reason = (reason + "; " if reason else "") + f"bulk count mismatch on {sd}: csv {csv_bulk} vs snapshot {snap_bulk}"
    except FeedFetchError as e:
        extra["crosscheck"] = {"error": str(e)}

    prev = fl.read_jsonl(Path(out_dir) / f"{NAME}.jsonl")
    fresh_keys = {_key(r) for r in fresh}
    rows = dedupe([r for r in prev if _key(r) not in fresh_keys] + fresh)
    if not fresh and not errors:
        status, reason = fl.FAILED, "fetch produced zero rows"
    if rows:
        extra["by_kind"] = {k: sum(1 for r in rows if r["kind"] == k) for k in KINDS}
        extra["by_class"] = {}
        for r in rows:
            extra["by_class"][r["client_class"]] = extra["by_class"].get(r["client_class"], 0) + 1
        extra["trading_days"] = len({r["date"] for r in rows})
    extra["rows_fetched_this_run"] = len(fresh)
    extra["rows_held"] = len(rows)
    extra["bse"] = "NOT FETCHED: api.bseindia.com returns 403 Access Denied to scripted clients"
    fl.stamp_pit(rows, key=lambda r: (r["date"], r["kind"], r["symbol"], r["client"], r["side"]),
                 prev_rows=prev)                                                        # audit m2: published_at / first_seen_at
    asof = max((r["date"] for r in rows), default=None)
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=client.urls_used or [URL],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def run_short(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False) -> dict:
    """Short-selling leg: its own feed (`deals_short`) and file, same fetch pattern as run()."""
    client = client or default_client()
    rows, errors = [], []
    for a, b in fl.date_chunks(since, until, CHUNK_DAYS):
        params = {"optionType": SHORT_OPTION, "from": fl.nse_date(a), "to": fl.nse_date(b), "csv": "true"}
        try:
            body = client.get_bytes(URL, params, cache=(b < fl.today_ist()), cache_ttl=30 * 86400)
            text = body.decode("utf-8-sig", "replace")
            if text.lstrip()[:1] in "{<":
                raise FeedFetchError(f"expected CSV, got {text[:80]!r}", url=URL)
            part = parse_short_csv(text)
            for r in part:
                r["source_url"] = f"{URL}?optionType={SHORT_OPTION}&from={fl.nse_date(a)}&to={fl.nse_date(b)}&csv=true"
            rows.extend(part)
        except FeedFetchError as e:
            errors.append(f"SHORT {a}..{b}: {e}")
    fresh = dedupe_short(rows)
    for r in fresh:
        r["period_end"] = r["date"]                      # published_at stays null: the report carries no broadcast time (latest day is T+1)
    status, reason, extra = fl.OK, "", {}
    if errors:
        status, reason = (fl.PARTIAL if fresh else fl.FAILED), "; ".join(errors)[:600]
    fresh_asof = max((r["date"] for r in fresh), default=None)
    if fresh_asof:                 # cross-check the newest fetched day: the JSON form of the same report must list the same symbols
        d = fl.parse_date(fresh_asof)
        try:
            j = parse_short_json(client.get_json(URL, {"optionType": SHORT_OPTION, "from": fl.nse_date(d), "to": fl.nse_date(d)}))
            day = {r["symbol"]: r["quantity"] for r in fresh if r["date"] == fresh_asof}
            capped = len(j) >= JSON_CAP          # the JSON form silently stops at 70 rows (same cap as the bulk/block JSON)
            bad = [x["symbol"] for x in j if day.get(x["symbol"]) != x["quantity"]]
            extra["crosscheck"] = {"day": fresh_asof, "csv_rows": len(day), "json_rows": len(j), "json_capped_at_70": capped,
                                   "json_rows_not_matching_csv": len(bad)}
            if bad or (not capped and len(j) != len(day)):
                status = fl.PARTIAL if status == fl.OK else status
                reason = (reason + "; " if reason else "") + f"short-selling csv/json disagree on {fresh_asof}: {len(bad)} json rows differ, csv {len(day)} vs json {len(j)}"
        except FeedFetchError as e:
            extra["crosscheck"] = {"error": str(e)}
    prev = fl.read_jsonl(Path(out_dir) / SHORT_FILE)
    fresh_keys = {(r["date"], r["symbol"]) for r in fresh}
    rows = sorted([r for r in prev if (r["date"], r["symbol"]) not in fresh_keys] + fresh,
                  key=lambda r: (r["date"], r["symbol"]))
    if not fresh and not errors:
        status, reason = fl.FAILED, "fetch produced zero rows"
    fl.stamp_pit(rows, key=lambda r: (r["date"], r["symbol"]), prev_rows=prev)
    if rows:
        extra["trading_days"] = len({r["date"] for r in rows})
        extra["symbols"] = len({r["symbol"] for r in rows})
        by_m = {}
        for r in rows:
            by_m[r["date"][:7]] = by_m.get(r["date"][:7], 0) + 1
        extra["rows_by_month"] = dict(sorted(by_m.items()))
    extra["rows_fetched_this_run"] = len(fresh)
    extra["rows_held"] = len(rows)
    extra["note"] = "daily short-sold quantity per symbol only (no client, no price); kept out of deals.jsonl on purpose"
    asof = max((r["date"] for r in rows), default=None)
    urls = [f"{URL}?optionType={SHORT_OPTION}&from={fl.nse_date(a)}&to={fl.nse_date(b)}&csv=true"
            for a, b in fl.date_chunks(since, until, CHUNK_DAYS)]
    return fl.finish_feed(SHORT_NAME, out_dir=out_dir, data_file=SHORT_FILE, rows=rows, asof=asof, source_urls=urls,
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until), dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("NSE bulk + block deals (history from 2026-01-01) and the short-selling report.")
    ap.add_argument("--no-short", action="store_true", help="skip the short-selling leg")
    ap.add_argument("--short-only", action="store_true", help="run only the short-selling leg")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, DEFAULT_SINCE)
    code = 0
    if not a.short_only:
        try:
            meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
        except FeedFetchError as e:
            meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e),
                                  since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
        fl.print_meta(meta)
        code = fl.exit_code(meta)
    if not a.no_short:
        try:
            sm = run_short(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
        except FeedFetchError as e:
            sm = fl.finish_feed(SHORT_NAME, out_dir=Path(a.out_dir), data_file=SHORT_FILE, rows=[], status=fl.FAILED, reason=str(e),
                                since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
        fl.print_meta(sm)
        code = max(code, fl.exit_code(sm))
    return code


if __name__ == "__main__":
    sys.exit(main())
