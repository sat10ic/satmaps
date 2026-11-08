# -*- coding: utf-8 -*-
"""Quarterly shareholding pattern per symbol (EGE W1). UNTESTED data: nothing here is a promoted signal.

Endpoints (probed live 2026-10-31, need the nseindia.com cookie warm-up that nse_http does):
  filing list   https://www.nseindia.com/api/corporate-share-holdings-master?index=equities
                  [&from_date=DD-MM-YYYY&to_date=DD-MM-YYYY]   (filters on the BROADCAST date, not the quarter)
                  [&symbol=XYZ]                                 (that symbol's whole history, ~22 quarters)
                -> JSON list; per filing: symbol, name, isin, date (quarter end DD-MON-YYYY), submissionDate,
                   broadcastDate, pr_and_prgrp (promoter %), public_val (public %), xbrl (per-filing XBRL url).
                   `period_ended=` is IGNORED by the endpoint (probe: it returned the default quarter).
                   Without from/to the list holds only the newest quarter (2369 filings on 2026-10-31).
  per filing    https://nsearchives.nseindia.com/corporate/xbrl/SHP_*.xml  (BSE/NSE shareholding XBRL, SHP V1.2)
                -> % by category (MF, insurance, FPI cat I/II, domestic institutions, public ...) and the promoter
                   pledge table. The master list carries ONLY promoter % and public %.
Percentages in the XBRL are fractions (0.1031 = 10.31 %); stored here in percent.
Promoter pledge % = EncumberedShareUnderPledgedAsPercentageOfTotalNumberOfShares in the promoter-group context. That is
the share of the PROMOTERS' OWN shares that is pledged (recomputed on two real filings: pledged / promoter shares equals it,
pledged / total shares does not).

Point-in-time fields (EGE W1 amendment): quarter_end / period_end = the as-of date of the pattern; filed_date = submission date;
published_at = NSE broadcast timestamp (IST ISO) of the chosen filing; first_seen_at; source_url (the XBRL url); content_hash.
isin = master-list ISIN, else the XBRL ISIN fact (the master list has isin=null for some large caps, e.g. RELIANCE).
Output design/data/feeds/shareholding.jsonl, one row per (symbol, quarter_end):
  symbol, isin, company, quarter_end, filed_date, lag_days (filed - quarter end), source (xbrl | master_only),
  promoter_pct, fpi_pct, mf_pct, insurance_pct, other_dii_pct, dii_pct, public_pct, promoter_pledge_pct,
  promoter_pledged_shares, total_shares, xbrl_url, then QoQ deltas in percentage points vs the previous quarter end
  when that row exists: d_promoter_pp, d_fpi_pp, d_mf_pp, d_insurance_pp, d_other_dii_pp, d_public_pp, d_pledge_pp,
  d_inst_pp (= d_fpi + d_mf + d_insurance).
fpi_pct = FPI category I + II. other_dii_pct = domestic institutions - MF - insurance (AIF, banks, PF/pension, SWF, NBFC...).
Resumable: every parsed filing is appended to _cache/shareholding_parsed.jsonl (keyed by xbrl url), so a stopped run
continues where it stopped; the final file is rebuilt from that store.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client

NAME = "shareholding"
MASTER_URL = "https://www.nseindia.com/api/corporate-share-holdings-master"
FEATURES_PATH = fl.ROOT / "web" / "public" / "data" / "features.json"
PARSED_STORE = fl.OUT_DIR / "_cache" / "shareholding_parsed.jsonl"
N_QUARTERS = 4
WINDOW_DAYS = 30
FILING_WINDOW_DAYS = 100          # broadcast window searched after each quarter end (deadline is 21 days; stragglers later)
NS_XBRLI = "{http://www.xbrl.org/2003/instance}"
NS_DI = "{http://xbrl.org/2006/xbrldi}"
PROMOTER_CTX = "ShareholdingOfPromoterAndPromoterGroup_ContextI"
TOTAL_CTX = "ShareholdingPattern_ContextI"
PUBLIC_CTX = "PublicShareholding_ContextI"
CAT = {  # output field -> list of ContextI ids that are summed
    "mf_pct": ["MutualFundsOrUTI_ContextI"],
    "insurance_pct": ["InsuranceCompanies_ContextI"],
    "fpi_pct": ["InstitutionsForeignPortfolioInvestorCategoryOne_ContextI",
                "InstitutionsForeignPortfolioInvestorCategoryTwo_ContextI"],
}
DOMESTIC_INST_CTX = "InstitutionsDomestic_ContextI"
DELTA_FIELDS = (("promoter_pct", "d_promoter_pp"), ("fpi_pct", "d_fpi_pp"), ("mf_pct", "d_mf_pp"),
                ("insurance_pct", "d_insurance_pp"), ("other_dii_pct", "d_other_dii_pp"), ("public_pct", "d_public_pp"),
                ("promoter_pledge_pct", "d_pledge_pp"))


# ----------------------------------------------------------------------------- calendar
def quarter_end_on_or_before(d: dt.date) -> dt.date:
    for m, day in ((12, 31), (9, 30), (6, 30), (3, 31)):
        c = dt.date(d.year, m, day)
        if c <= d:
            return c
    return dt.date(d.year - 1, 12, 31)


def quarter_ends(latest: dt.date, n: int) -> list[dt.date]:
    """The n quarter ends ending at `latest` (a quarter end), newest first."""
    out, cur = [], latest
    for _ in range(n):
        out.append(cur)
        cur = quarter_end_on_or_before(cur.replace(day=1) - dt.timedelta(days=1))
    return out


# ----------------------------------------------------------------------------- parsing
def _pct(x):
    v = fl.to_float(x)
    return round(v * 100.0, 4) if v is not None else None


def parse_shp_xbrl(xml_bytes: bytes) -> dict:
    """One SHP XBRL file -> the percentage fields. Missing facts stay None (null is never zero)."""
    root = ET.fromstring(xml_bytes)
    facts: dict = {}
    for e in root:
        tag = e.tag.split("}")[-1]
        if tag in ("context", "unit", "schemaRef"):
            continue
        facts.setdefault(tag, {})[e.get("contextRef")] = (e.text or "").strip()

    def f(tag, ctx):
        return facts.get(tag, {}).get(ctx)

    pct = {c: _pct(v) for c, v in facts.get("ShareholdingAsAPercentageOfTotalNumberOfShares", {}).items()}
    out = {"isin": (f("ISIN", "MainD") or None), "promoter_pct": pct.get(PROMOTER_CTX), "public_pct": pct.get(PUBLIC_CTX)}
    for k, ctxs in CAT.items():
        vals = [pct.get(c) for c in ctxs]
        out[k] = round(sum(v for v in vals if v is not None), 4) if any(v is not None for v in vals) else None
    dom = pct.get(DOMESTIC_INST_CTX)
    out["dii_pct"] = dom
    # A category with no holders is simply absent from the filing (not reported as 0). When the pattern itself is present
    # (promoter and public both read), an absent category is a true 0.0 and is listed in `absent_as_zero`, so the QoQ
    # deltas exist instead of going null for every small cap without an insurer. A filing without promoter or public stays null.
    absent = []
    if out["promoter_pct"] is not None and out["public_pct"] is not None:
        for k in ("mf_pct", "insurance_pct", "fpi_pct", "dii_pct"):
            if out[k] is None:
                out[k] = 0.0
                absent.append(k)
        dom = out["dii_pct"]
    if dom is not None and out["mf_pct"] is not None and out["insurance_pct"] is not None:
        out["other_dii_pct"] = round(max(dom - out["mf_pct"] - out["insurance_pct"], 0.0), 4)
    else:
        out["other_dii_pct"] = None
    out["absent_as_zero"] = absent
    total = fl.to_float(f("NumberOfShares", TOTAL_CTX))
    out["total_shares"] = int(total) if total is not None else None
    pledged_flag = str(f("WhetherAnySharesHeldByPromotersAreEncumberedUnderPledged", "MainI") or "").lower()
    if pledged_flag == "true":
        out["promoter_pledge_pct"] = _pct(f("EncumberedShareUnderPledgedAsPercentageOfTotalNumberOfShares", PROMOTER_CTX))
        ps = fl.to_float(f("NumberOfSharesEncumberedUnderPledged", PROMOTER_CTX))
        out["promoter_pledged_shares"] = int(ps) if ps is not None else None
    elif pledged_flag == "false":
        out["promoter_pledge_pct"], out["promoter_pledged_shares"] = 0.0, 0
    else:
        out["promoter_pledge_pct"], out["promoter_pledged_shares"] = None, None
    return out


def parse_master(rows, quarter_end: dt.date) -> list[dict]:
    """Master-list rows for one quarter end -> one normalised filing per symbol (the latest submission wins)."""
    best: dict = {}
    for r in rows or []:
        if fl.parse_date(r.get("date")) != quarter_end or not r.get("symbol"):
            continue
        sub = fl.parse_date(r.get("submissionDate"))
        rec = {"symbol": str(r["symbol"]).upper(), "isin": r.get("isin") or None, "company": r.get("name"),
               "quarter_end": quarter_end.isoformat(), "filed_date": fl.iso(sub),
               "published_at": fl.to_ist_iso(r.get("broadcastDate")) or fl.to_ist_iso(r.get("systemDate")),
               "lag_days": (sub - quarter_end).days if sub else None,
               "master_promoter_pct": fl.to_float(r.get("pr_and_prgrp")), "master_public_pct": fl.to_float(r.get("public_val")),
               "xbrl_url": r.get("xbrl") if re.match(r"https?://.+/[^/]+\.xml$", str(r.get("xbrl") or "")) else None,   # NSE serves ".../xbrl/-" for some filings
               "_sys": str(r.get("systemDate") or r.get("broadcastDate") or "")}
        cur = best.get(rec["symbol"])
        if cur is None or _sys_key(rec["_sys"]) >= _sys_key(cur["_sys"]):
            best[rec["symbol"]] = rec
    out = sorted(best.values(), key=lambda x: x["symbol"])
    for r in out:
        r.pop("_sys", None)
    return out


def _sys_key(s: str):
    m = re.match(r"(\d{1,2})-([A-Za-z]{3})-(\d{4})(?: (\d{2}):(\d{2}):(\d{2}))?", s or "")
    if not m:
        return (0, 0, 0, 0, 0, 0)
    mon = fl._MON.get(m[2].upper(), 0)
    return (int(m[3]), mon, int(m[1]), int(m[4] or 0), int(m[5] or 0), int(m[6] or 0))


def add_deltas(rows: list[dict]) -> list[dict]:
    """QoQ deltas in percentage points against the immediately preceding quarter end of the same symbol."""
    by = {(r["symbol"], r["quarter_end"]): r for r in rows}
    for r in rows:
        qe = fl.parse_date(r["quarter_end"])
        prev = by.get((r["symbol"], quarter_end_on_or_before(qe.replace(day=1) - dt.timedelta(days=1)).isoformat()))
        for src, dst in DELTA_FIELDS:
            a, b = r.get(src), (prev or {}).get(src)
            r[dst] = round(a - b, 4) if (a is not None and b is not None) else None
        parts = [r.get("d_fpi_pp"), r.get("d_mf_pp"), r.get("d_insurance_pp")]
        r["d_inst_pp"] = round(sum(parts), 4) if all(p is not None for p in parts) else None
    return rows


def finalize_row(master: dict, parsed: dict | None) -> dict:
    row = {"symbol": master["symbol"], "isin": master["isin"], "company": master["company"],
           "quarter_end": master["quarter_end"], "period_end": master["quarter_end"], "filed_date": master["filed_date"],
           "published_at": master["published_at"], "lag_days": master["lag_days"],
           "source": "xbrl" if parsed else "master_only"}
    if parsed:
        row.update(parsed)
        row["isin"] = master["isin"] or parsed.get("isin")
        if row.get("promoter_pct") is None:
            row["promoter_pct"] = master["master_promoter_pct"]
        if row.get("public_pct") is None:
            row["public_pct"] = master["master_public_pct"]
    else:
        row.update({"promoter_pct": master["master_promoter_pct"], "public_pct": master["master_public_pct"]})
    row["xbrl_url"] = master["xbrl_url"]
    row["source_url"] = master["xbrl_url"] or MASTER_URL
    return row


# ----------------------------------------------------------------------------- fetch
def load_universe(path: Path = FEATURES_PATH) -> list[str]:
    d = fl.read_json(path)
    st = (d or {}).get("stocks") if isinstance(d, dict) else None
    return sorted(st) if isinstance(st, dict) else []


def fetch_quarter_master(client, quarter_end: dt.date, today: dt.date, base_rows=None) -> list[dict]:
    """All filings for one quarter end: `base_rows` (the un-windowed list, which holds the newest quarter) plus the
    broadcast-date windows from the day after quarter end to FILING_WINDOW_DAYS later (capped at today)."""
    rows = list(base_rows or [])
    first = quarter_end + dt.timedelta(days=1)
    last = min(quarter_end + dt.timedelta(days=FILING_WINDOW_DAYS), today)
    for a, b in fl.date_chunks(first, last, WINDOW_DAYS):
        part = client.get_json(MASTER_URL, {"index": "equities", "from_date": fl.nse_date(a), "to_date": fl.nse_date(b)},
                               cache=(b < today - dt.timedelta(days=5)), cache_ttl=30 * 86400)
        if not isinstance(part, list):
            raise FeedFetchError(f"unexpected payload shape for {quarter_end} {a}..{b}", url=MASTER_URL)
        rows.extend(part)
    return parse_master(rows, quarter_end)


def _load_store(path: Path) -> dict:
    return {r["xbrl_url"]: r for r in fl.read_jsonl(path) if r.get("xbrl_url") and "isin" in r}   # older parses lack `isin`: refetched


def _append_store(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def run(*, client=None, universe=None, n_quarters=N_QUARTERS, out_dir=fl.OUT_DIR, store_path=None, today=None,
        max_fetch=None, dry_run=False) -> dict:
    client = client or default_client()
    out_dir, today = Path(out_dir), today or fl.today_ist()
    store_path = Path(store_path) if store_path else out_dir / "_cache" / "shareholding_parsed.jsonl"
    universe = [s.upper() for s in (universe if universe is not None else load_universe())]
    if not universe:
        return fl.finish_feed(NAME, out_dir=out_dir, rows=[], status=fl.FAILED,
                              reason="empty universe (web/public/data/features.json has no stocks)", dry_run=dry_run)
    uni = set(universe)
    errors, store = [], _load_store(store_path)
    default_rows = client.get_json(MASTER_URL, {"index": "equities"}, cache=False)
    if not isinstance(default_rows, list) or not default_rows:
        raise FeedFetchError("shareholding master list is empty", url=MASTER_URL)
    newest = quarter_end_on_or_before(max(d for d in (fl.parse_date(r.get("date")) for r in default_rows) if d))
    qes = quarter_ends(newest, n_quarters)
    masters = {}
    for i, qe in enumerate(qes):
        try:
            masters[qe] = fetch_quarter_master(client, qe, today, base_rows=default_rows if i == 0 else None)
        except FeedFetchError as e:
            errors.append(f"master {qe}: {e}")
            masters[qe] = []
    fetched = 0
    stopped = None
    todo = [(qe, m) for qe in qes for m in masters[qe] if m["symbol"] in uni]
    for qe, m in todo:
        url = m["xbrl_url"]
        if not url or url in store:
            continue
        if max_fetch is not None and fetched >= max_fetch:
            stopped = f"max_fetch {max_fetch} reached"
            break
        try:
            body = client.get_bytes(url, cache=False)
            parsed = parse_shp_xbrl(body)
        except (FeedFetchError, ET.ParseError) as e:
            errors.append(f"{m['symbol']} {qe}: {e}")
            print(f"[shareholding] FAIL {m['symbol']} {qe}: {str(e)[:160]}", flush=True)
            if hasattr(client, "reset_session"):
                client.reset_session()        # observed 2026-10-31: after ~1,000 downloads the session reads time out until replaced
            if isinstance(e, FeedFetchError) and e.status in (401, 403, 429):
                stopped = f"blocked at {m['symbol']} {qe}: {e}"
                break
            continue
        fetched += 1
        if fetched % 100 == 0:
            print(f"[shareholding] {fetched} filings parsed this run ({m['symbol']} {qe})", flush=True)
        rec = {"xbrl_url": url, **parsed}
        store[url] = rec
        if not dry_run:
            _append_store(store_path, rec)

    rows = []
    for qe in qes:
        for m in masters[qe]:
            if m["symbol"] not in uni:
                continue
            p = store.get(m["xbrl_url"]) if m["xbrl_url"] else None
            p = {k: v for k, v in p.items() if k != "xbrl_url"} if p else None
            rows.append(finalize_row(m, p))
    rows.sort(key=lambda r: (r["quarter_end"], r["symbol"]))
    add_deltas(rows)
    prev = fl.read_jsonl(out_dir / "shareholding.jsonl")
    fresh_count = len(rows)
    fresh_keys = {(r["symbol"], r["quarter_end"]) for r in rows}
    rows = sorted([r for r in prev if (r["symbol"], r["quarter_end"]) not in fresh_keys] + rows,
                  key=lambda r: (r["quarter_end"], r["symbol"]))
    fl.stamp_pit(rows, key=lambda r: (r["symbol"], r["quarter_end"]), prev_rows=prev)
    return _finish(rows, qes, masters, uni, errors, stopped, client, today, out_dir, dry_run, fresh_count)


def _finish(rows, qes, masters, uni, errors, stopped, client, today, out_dir, dry_run, fresh_count=None) -> dict:
    by_q = {}
    for qe in qes:
        in_uni = [m for m in masters[qe] if m["symbol"] in uni]
        got = [r for r in rows if r["quarter_end"] == qe.isoformat()]
        by_q[qe.isoformat()] = {
            "filings_in_master": len(masters[qe]), "filings_in_universe": len(in_uni), "rows": len(got),
            "rows_xbrl": sum(1 for r in got if r["source"] == "xbrl"),
            "median_lag_days": sorted(r["lag_days"] for r in got if r["lag_days"] is not None)[len(got) // 2] if got else None,
            "max_filed_date": max((r["filed_date"] for r in got if r["filed_date"]), default=None)}
    missing = sorted(uni - {r["symbol"] for r in rows if r["quarter_end"] == qes[0].isoformat()})
    status, reason = fl.OK, ""
    xbrl_short = sum(v["rows"] - v["rows_xbrl"] for v in by_q.values())
    if errors or stopped or xbrl_short:
        status = fl.PARTIAL if rows else fl.FAILED
        reason = "; ".join(([stopped] if stopped else []) + errors[:5])[:600]
        if xbrl_short:
            reason = (reason + "; " if reason else "") + f"{xbrl_short} rows are master_only (XBRL not fetched or unreadable)"
    extra = {"quarters": by_q, "universe_size": len(uni), "universe_missing_newest_quarter": len(missing),
             "rows_fetched_this_run": fresh_count, "rows_held": len(rows),
             "universe_missing_sample": missing[:15], "request_count": getattr(client, "request_count", None),
             "pledge_note": "promoter_pledge_pct = pledged share of the PROMOTERS' own shares (quarter-end, from the XBRL pledge table)",
             "field_note": "percent units; fpi = category I + II; other_dii = domestic institutions - MF - insurance"}
    asof = max((r["filed_date"] for r in rows if r["filed_date"]), default=None)
    return fl.finish_feed(NAME, out_dir=out_dir, rows=rows, asof=asof,
                          source_urls=[MASTER_URL + "?index=equities", "per-filing XBRL, e.g. " + next((r["xbrl_url"] for r in rows if r.get("xbrl_url")), "n/a")],
                          status=status, reason=reason, since=qes[-1].isoformat(), until=qes[0].isoformat(),
                          dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("Quarterly shareholding pattern (NSE master list + per-filing XBRL), last 4 quarters.")
    ap.add_argument("--quarters", type=int, default=N_QUARTERS)
    ap.add_argument("--max-fetch", type=int, default=None, help="stop after this many XBRL downloads (resumable)")
    a = ap.parse_args(argv)
    try:
        meta = run(n_quarters=a.quarters, max_fetch=a.max_fetch, out_dir=Path(a.out_dir), dry_run=a.dry_run)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), rows=[], status=fl.FAILED, reason=str(e), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
