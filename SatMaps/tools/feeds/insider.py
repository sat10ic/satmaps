# -*- coding: utf-8 -*-
"""SEBI PIT (insider trading) disclosures from NSE (W4a node 4).

Two NSE sources, because NSE migrated the PIT disclosure format around 2026-05-03 (PIT XBRL V2.0):

  legacy  https://www.nseindia.com/api/corporates-pit?index=equities&from_date=DD-MM-YYYY&to_date=DD-MM-YYYY
          full transaction rows (acqName, personCategory, secAcq, secVal, tdpTransactionType, acqMode ...).
          VERIFIED: returns data for filings up to ~2026-05-02 and returns an EMPTY list for every later date.
  current https://www.nseindia.com/api/corporates-pit-gg?index=equities[&from_date=..&to_date=..]
          one row per FILING only (symbol, broadcastDateTime, regulation, appId, prevAppId, typeOfSubmission,
          xmlFileName). Coverage starts 2026-05-03. The transaction detail is inside the per-filing XBRL
          (xmlFileName), fetched one filing per request (<= 1 req/s) and parsed into one row per disclosed
          trade. Parsed filings are cached under _cache/pit_<appId>.json so reruns resume where they stopped.

A revision supersedes the filing named in its prevAppId (the superseded rows are dropped).

Output  design/data/feeds/insider.jsonl: symbol, company, person_name, person_category, regulation,
  acq_disp (ACQ / DISP / PLEDGE / REVOKE / INVOKE / OTHER), txn_type_raw, security_type, quantity, value (INR),
  mode (e.g. Market Purchase, Preferential Offer), trade_from, trade_to, intimated_on, filed_at, filed_date,
  exchange_traded, holding_before_qty/_pct, holding_after_qty/_pct, is_promoter, source (legacy|xbrl),
  app_id, revision, xml_url
Default window is the last 45 days (about 800 filings, ~13 minutes at 1 req/s); use --since to go further back.
Incremental: a run ADDS to insider.jsonl (de-duplicated; a Revision removes the filing it supersedes; rows older
than 400 days are pruned), so history can be built in pieces, e.g. the legacy months first, then the XBRL months.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "insider"
LEGACY_URL = "https://www.nseindia.com/api/corporates-pit"
GG_URL = "https://www.nseindia.com/api/corporates-pit-gg"
GG_START = dt.date(2026, 5, 3)            # first filing day the -gg endpoint covers (verified)
LEGACY_END = dt.date(2026, 5, 2)
DEFAULT_WINDOW_DAYS = 45
RETENTION_DAYS = 400


def acq_disp_of(raw) -> str:
    t = str(raw or "").strip().lower()
    if t in ("buy", "acquisition", "acquired", "acquire"):
        return "ACQ"
    if t in ("sell", "disposal", "disposed", "dispose"):
        return "DISP"
    if t.startswith(("revok", "revoc", "releas")):
        return "REVOKE"
    for k in ("pledge", "revoke", "invoke"):
        if t.startswith(k):
            return k.upper()
    return "OTHER" if t else "OTHER"


def _num(x):
    return fl.to_float(x)


# ----------------------------------------------------------------------------- legacy rows
def parse_legacy(rows) -> list[dict]:
    out = []
    for r in rows or []:
        sym = str(r.get("symbol") or "").strip().upper()
        filed = fl.parse_date(r.get("date"))
        if not sym or filed is None:
            continue
        cat = r.get("personCategory")
        out.append({
            "symbol": sym, "company": r.get("company"), "person_name": r.get("acqName"), "person_category": cat,
            "regulation": f"Regulation {r.get('anex')}" if r.get("anex") else None,
            "acq_disp": acq_disp_of(r.get("tdpTransactionType")), "txn_type_raw": r.get("tdpTransactionType"),
            "security_type": r.get("secType"), "quantity": _num(r.get("secAcq")), "value": _num(r.get("secVal")),
            "mode": r.get("acqMode"), "trade_from": fl.iso(fl.parse_date(r.get("acqfromDt"))),
            "trade_to": fl.iso(fl.parse_date(r.get("acqtoDt"))), "intimated_on": fl.iso(fl.parse_date(r.get("intimDt"))),
            "filed_at": str(r.get("date") or "").strip() or None, "filed_date": filed.isoformat(),
            "exchange_traded": r.get("exchange"),
            "holding_before_qty": _num(r.get("befAcqSharesNo")), "holding_before_pct": _num(r.get("befAcqSharesPer")),
            "holding_after_qty": _num(r.get("afterAcqSharesNo")), "holding_after_pct": _num(r.get("afterAcqSharesPer")),
            "is_promoter": bool(re.search(r"promoter", str(cat or ""), re.I)),
            "source": "legacy", "app_id": None, "revision": False, "xml_url": r.get("xbrl"),
        })
    return out


# ----------------------------------------------------------------------------- XBRL rows
def _strip(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_xbrl(xml_bytes: bytes, *, filing: dict) -> list[dict]:
    """One row per Disclosure<N> context in a PIT V2.0 instance. `filing` is the -gg row."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        raise FeedFetchError(f"unparseable PIT XBRL ({e})", url=filing.get("xmlFileName", ""))
    main, ctx = {}, {}
    for el in root:
        name = _strip(el.tag)
        ref = el.attrib.get("contextRef")
        if ref is None or el.text is None:
            continue
        text = el.text.strip()
        if ref == "MainI":
            main[name] = text
        elif ref.startswith("Disclosure"):
            ctx.setdefault(ref, {})[name] = text
    filed_raw = filing.get("broadcastDateTime") or filing.get("exchdisstime")
    filed = fl.parse_date(filed_raw) or fl.parse_date(main.get("DateOfFiling"))
    rows = []
    for ref in sorted(ctx, key=lambda k: int(re.sub(r"\D", "", k) or 0)):
        c = ctx[ref]
        qty = _num(c.get("SecuritiesAcquiredOrDisposedNumberOfSecurity"))
        val = _num(c.get("SecuritiesAcquiredOrDisposedValueOfSecurity"))
        if qty is None and val is None and not c.get("NameOfThePerson"):
            continue
        cat = c.get("CategoryOfPerson")
        raw_t = c.get("SecuritiesAcquiredOrDisposedTransactionType")
        rows.append({
            "symbol": (main.get("Symbol") or filing.get("symbol") or "").strip().upper(),
            "company": main.get("NameOfTheCompany") or filing.get("companyName"),
            "person_name": c.get("NameOfThePerson"), "person_category": cat,
            "regulation": main.get("DisclosureUnderRegulation") or filing.get("regulation"),
            "acq_disp": acq_disp_of(raw_t), "txn_type_raw": raw_t, "security_type": c.get("TypeOfInstrument"),
            "quantity": qty, "value": val, "mode": c.get("ModeOfAcquisitionOrDisposal"),
            "trade_from": fl.iso(fl.parse_date(c.get("DateOfAllotmentAdviceOrAcquisitionOfSharesOrSaleOfSharesSpecifyFromDate"))),
            "trade_to": fl.iso(fl.parse_date(c.get("DateOfAllotmentAdviceOrAcquisitionOfSharesOrSaleOfSharesSpecifyToDate"))),
            "intimated_on": fl.iso(fl.parse_date(c.get("DateOfIntimationToCompany"))),
            "filed_at": filed_raw, "filed_date": fl.iso(filed),
            "exchange_traded": c.get("ExchangeOnWhichTheTradeWasExecuted"),
            "holding_before_qty": _num(c.get("SecuritiesHeldPriorToAcquisitionOrDisposalNumberOfSecurity")),
            "holding_before_pct": _num(c.get("SecuritiesHeldPriorToAcquisitionOrDisposalPercentageOfShareholding")),
            "holding_after_qty": _num(c.get("SecuritiesHeldPostAcquistionOrDisposalNumberOfSecurity")),
            "holding_after_pct": _num(c.get("SecuritiesHeldPostAcquistionOrDisposalPercentageOfShareholding")),
            "is_promoter": bool(re.search(r"promoter", str(cat or ""), re.I)),
            "source": "xbrl", "app_id": str(filing.get("appId") or ""), "revision": filing.get("typeOfSubmission") == "Revision",
            "xml_url": filing.get("xmlFileName"),
        })
    return rows


def superseded_ids(filings: list[dict]) -> set:
    return {str(f.get("prevAppId")) for f in filings if f.get("typeOfSubmission") == "Revision" and f.get("prevAppId")}


def apply_revisions(filings: list[dict], rows_by_app: dict) -> dict:
    """Drop the rows of any filing that a later Revision names in prevAppId."""
    gone = superseded_ids(filings)
    return {k: v for k, v in rows_by_app.items() if k not in gone}


def merge_with_existing(existing: list[dict], new: list[dict], superseded: set, today: dt.date,
                        retention_days: int = RETENTION_DAYS) -> list[dict]:
    """Incremental runs add to the file: earlier rows stay (unless a Revision superseded their filing or they are
    older than the retention), identical trades are de-duplicated."""
    cutoff = (today - dt.timedelta(days=retention_days)).isoformat()
    keep = [r for r in existing if str(r.get("app_id") or "") not in superseded and (r.get("filed_date") or "") >= cutoff]
    return dedupe([r for r in new + keep if (r.get("filed_date") or "") >= cutoff])


def dedupe(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        k = (r["symbol"], r["person_name"], r["acq_disp"], r["quantity"], r["value"], r["trade_from"], r["trade_to"],
             r["mode"], r["security_type"], r["filed_date"])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    out.sort(key=lambda r: (r["filed_date"] or "", r["symbol"], r["person_name"] or ""))
    return out


# ----------------------------------------------------------------------------- run
def run(since, until, *, client=None, out_dir=fl.OUT_DIR, dry_run=False, include_sme=False, progress=True) -> dict:
    client = client or default_client()
    out_dir = Path(out_dir)
    errors, legacy_rows, xbrl_rows = [], [], []
    indexes = ["equities"] + (["sme"] if include_sme else [])

    # ---- legacy window (<= 2026-05-02)
    if since <= LEGACY_END:
        for a, b in fl.date_chunks(since, min(until, LEGACY_END), 31):
            for ix in indexes:
                try:
                    d = client.get_json(LEGACY_URL, {"index": ix, "from_date": fl.nse_date(a), "to_date": fl.nse_date(b)},
                                        cache=True, cache_ttl=30 * 86400)
                    legacy_rows.extend(parse_legacy(d.get("data") if isinstance(d, dict) else d))
                except FeedFetchError as e:
                    errors.append(f"legacy {ix} {a}..{b}: {e}")

    # ---- current window (>= 2026-05-03): list filings, then parse each XBRL
    filings, rows_by_app, listed, parsed, failed = [], {}, 0, 0, 0
    lo = max(since, GG_START)
    if until >= lo:
        for ix in indexes:
            try:
                d = client.get_json(GG_URL, {"index": ix, "from_date": fl.nse_date(lo), "to_date": fl.nse_date(until)})
                data = d.get("data") if isinstance(d, dict) else d
                if not isinstance(data, list):
                    raise FeedFetchError("pit-gg payload has no data list", url=GG_URL)
                filings.extend(data)
            except FeedFetchError as e:
                errors.append(f"filings {ix}: {e}")
        # keep only filings broadcast inside the window
        filings = [f for f in filings if (fl.parse_date(f.get("broadcastDateTime")) or lo) >= lo
                   and (fl.parse_date(f.get("broadcastDateTime")) or until) <= until]
        listed = len(filings)
        for i, f in enumerate(filings, 1):
            app = str(f.get("appId") or "")
            url = f.get("xmlFileName")
            if not app or not url:
                failed += 1
                errors.append(f"filing without appId/xml: {f.get('symbol')}")
                continue
            cf = out_dir / "_cache" / f"pit_{app}.json"
            cached = fl.read_json(cf)
            if isinstance(cached, dict) and "rows" in cached:
                rows_by_app[app] = cached["rows"]
                parsed += 1
                continue
            try:
                body = client.get_bytes(url, warm=False)
                rows = parse_xbrl(body, filing=f)
                fl.write_json_atomic(cf, {"rows": rows})
                rows_by_app[app] = rows
                parsed += 1
            except FeedFetchError as e:
                failed += 1
                if len(errors) < 25:
                    errors.append(f"xbrl {f.get('symbol')} {app}: {e}")
            if progress and i % 100 == 0:
                print(f"   insider: {i}/{listed} filings", flush=True)
        rows_by_app = apply_revisions(filings, rows_by_app)
        for v in rows_by_app.values():
            xbrl_rows.extend(v)

    rows = merge_with_existing(fl.read_jsonl(out_dir / "insider.jsonl"), dedupe(legacy_rows + xbrl_rows),
                               superseded_ids(filings), fl.today_ist())
    status, reason = fl.OK, ""
    if errors:
        status = fl.PARTIAL if rows else fl.FAILED
        reason = f"{len(errors)} problems; first: " + "; ".join(errors[:4])[:500]
    if failed and status == fl.OK:
        status = fl.PARTIAL
    fl.stamp_pit(rows, key=lambda r: (r.get("filed_date"), r.get("symbol"), r.get("person_name"), r.get("acq_disp")),
                 prev_rows=fl.read_jsonl(out_dir / "insider.jsonl"))                # audit m2: published_at / first_seen_at
    asof = max((r["filed_date"] for r in rows if r["filed_date"]), default=None)
    extra = {"coverage_filed_dates": [min((r["filed_date"] for r in rows if r["filed_date"]), default=None), asof],
             "legacy_rows": len(legacy_rows), "xbrl_rows": len(xbrl_rows), "filings_listed": listed,
             "filings_parsed": parsed, "filings_failed": failed, "indexes": indexes,
             "coverage_note": "since/until are THIS run's fetch window; coverage_filed_dates is what the file holds. legacy endpoint "
                              "covers filings <= 2026-05-02; the -gg + XBRL path covers >= 2026-05-03",
             "by_acq_disp": {}, "promoter_rows": sum(1 for r in rows if r["is_promoter"])}
    for r in rows:
        extra["by_acq_disp"][r["acq_disp"]] = extra["by_acq_disp"].get(r["acq_disp"], 0) + 1
    listing = [u for u in client.urls_used if "/api/corporates-pit" in u]
    xml_urls = [u for u in client.urls_used if "/api/" not in u]
    srcs = (listing[:8] or [LEGACY_URL, GG_URL]) + (
        [f"{len(xml_urls)} per-filing XBRL files (xmlFileName of the -gg rows), e.g. {xml_urls[0]}"] if xml_urls else [])
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof, source_urls=srcs, status=status, reason=reason,
                          since=fl.iso(since), until=fl.iso(until), dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("SEBI PIT insider disclosures from NSE.")
    ap.add_argument("--sme", action="store_true", help="also fetch the SME index")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, fl.today_ist() - dt.timedelta(days=DEFAULT_WINDOW_DAYS))
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run, include_sme=a.sme)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
