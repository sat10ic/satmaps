# tools/scrape_screener_float.py - Phase 2d float slice (cohort-first).
# Attribution-ID: attr-satmaps-float-cohort-20260920-161
#
# Scrapes https://www.screener.in/company/<SYMBOL>/ for the 32 frozen cohort names
# (COHORT is read out of tools/build_rts_histories.py - single source, never duplicated)
# and extracts NSE code, BSE code, Promoter %, FII %, DII %, Public % and No. of
# shareholders from the header + the Shareholding Pattern section.
#
# Politeness rules (hard):
#   * real browser User-Agent header
#   * >= 2.0 s delay between requests
#   * <= 3 attempts per page with backoff (network errors / 5xx only)
#   * every fetched page is saved RAW to design/data/raw/screener_company/<SYMBOL>.html
#   * HTTP 429 / 403 -> STOP AND REPORT immediately (never hammer, never bypass)
#
# Honesty rules (hard):
#   * nothing is fabricated: an unparsed or absent field is null AND carries a reason
#     string in that symbol's null_reasons{} (or the symbol lands in unavailable[])
#   * quarterly table is the primary source; when a row is absent there it is read from the
#     yearly table ONLY with an explicit fallback_fields provenance marker per field
#   * float_pct is a PROXY = 100 - promoter_pct, labelled as such
#   * shares_out_cr / turnover_float_x are null unless actually computable from
#     sources that exist at run time (page-derived, then read-only payload fallback)
#
# Usage:
#   python tools/scrape_screener_float.py               # fetch missing pages (2 s delay) + emit JSON
#   python tools/scrape_screener_float.py --force       # re-fetch every page
#   python tools/scrape_screener_float.py --parse-only  # no network: re-parse saved HTML only
#   python tools/scrape_screener_float.py --symbols BAFNAPH,SANSERA
# Universe-wide scrape (~2.5k pages) is NOT this tool's default mode - cohort only.
import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW_DIR = ROOT / "design" / "data" / "raw" / "screener_company"
OUT_PATH = ROOT / "design" / "data" / "float_cohort.json"
BASE = "https://www.screener.in/company/"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB;q=0.9,en;q=0.8",
    "Upgrade-Insecure-Requests": "1",
    "Connection": "keep-alive",
}
DELAY_S = 2.0
MAX_ATTEMPTS = 3
BACKOFF_S = 5.0
STOP_STATUSES = (429, 403)

NULLABLE_FIELDS = ["nse_code", "bse_code", "promoter_pct", "public_pct", "fii_pct", "dii_pct",
                   "shareholders", "float_pct", "shares_out_cr", "turnover_float_x"]

# shareholding rows we care about: (json field, human row label as screener prints it)
ROW_FIELDS = [("promoter_pct", "Promoters"), ("fii_pct", "FIIs"), ("dii_pct", "DIIs"),
              ("public_pct", "Public"), ("shareholders", "No. of Shareholders")]

_TAG = re.compile(r"<[^>]+>")
_ENT = [("&nbsp;", " "), ("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&lt;", "<"), ("&gt;", ">")]


# --------------------------------------------------------------------------- helpers
def load_cohort():
    """Read the frozen cohort from tools/build_rts_histories.py (single source of truth)."""
    src = (HERE / "build_rts_histories.py").read_text(encoding="utf-8")
    m = re.search(r"COHORT\s*=\s*\[(.*?)\]", src, re.S)
    if not m:
        raise RuntimeError("COHORT list not found in tools/build_rts_histories.py")
    return re.findall(r'"([^"]+)"', m.group(1))


def company_url(symbol):
    return BASE + quote(symbol, safe="") + "/"


def _text(frag):
    t = _TAG.sub(" ", frag or "")
    for a, b in _ENT:
        t = t.replace(a, b)
    t = t.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t).strip()


def _num(txt):
    if txt is None:
        return None
    t = str(txt).replace(",", "").replace("%", "").strip()
    t = t.rstrip(".") if t.endswith(".") and t[:-1].replace(".", "").isdigit() else t
    if t in ("", "-", "--", "NA", "N/A", "None"):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _num_int(txt):
    v = _num(txt)
    return None if v is None else int(round(v))


# --------------------------------------------------------------------------- page parsing
def _codes(html):
    """NSE + BSE codes out of the page header (hrefs first, then the visible span text)."""
    nse = bse = None
    m = re.search(r"get-quotes/equity\?symbol=([A-Za-z0-9&%\-]+)", html)
    if m:
        nse = unquote(m.group(1))  # IL&FSENGG is served percent-encoded (IL%26FSENGG)
    m = re.search(r"stock-share-price/[^\"'<>]*?/(\d{3,8})/", html)
    if m:
        bse = m.group(1)
    if nse is None:
        m = re.search(r"NSE:?\s*([A-Za-z0-9&%\-]{2,20})\s*</span>", html, re.S)
        if m:
            nse = _text(unquote(m.group(1)))
    if bse is None:
        m = re.search(r"BSE:?\s*(\d{3,8})\s*</span>", html, re.S)
        if m:
            bse = m.group(1)
    return nse, bse


def _ratios(html):
    """Top-ratios list -> {'market cap': Cr, 'current price': Rs, 'face value': Rs}."""
    out = {}
    i = html.find('id="top-ratios"')
    if i < 0:
        return out
    seg = html[i:html.find("</ul>", i)]
    for li in re.findall(r"<li\b[^>]*>(.*?)</li>", seg, re.S):
        name = re.search(r'class="name"[^>]*>(.*?)</span>', li, re.S)
        val = re.search(r'class="number"[^>]*>(.*?)</span>', li, re.S)
        if not name or not val:
            continue
        k = _text(name.group(1)).lower()
        v = _num(_text(val.group(1)))
        if v is not None:
            out[k] = v
    return out


def _equity_capital_cr(html):
    """Latest Equity Capital (Rs Cr) from the Balance Sheet section, if present."""
    i = html.find('id="balance-sheet"')
    if i < 0:
        return None
    seg = html[i:i + 60000]
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", seg, re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
        if not cells:
            continue
        if _text(cells[0]).lower().startswith("equity capital"):
            for cell in reversed(cells[1:]):
                v = _num(_text(cell))
                if v is not None and v > 0:
                    return v
    return None


def _holding_tables(html):
    """{'quarterly': html, 'yearly': html} slices of the Shareholding Pattern section."""
    i = html.find('id="shareholding"')
    if i < 0:
        return {}
    j = html.find("</section>", i)
    seg = html[i:j if j > i else len(html)]
    out = {}
    # anchor on real div tags: the bare string also occurs in data-tab-id="..." (tab buttons)
    mq = re.search(r'<div\b id="quarterly-shp"[^>]*>', seg)
    my = re.search(r'<div\b id="yearly-shp"[^>]*>', seg)
    q = mq.start() if mq else -1
    y = my.start() if my else -1
    if q >= 0:
        out["quarterly"] = seg[q: y if y > q else len(seg)]
    if y >= 0:
        out["yearly"] = seg[y:]
    return out


def _row_series(seg):
    """[(label, [raw cell texts allocated to columns], last_value, last_value_idx, dates)]"""
    dates, rows = [], []
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", seg, re.S):
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)
        if not cells:
            continue
        label = _text(cells[0])
        texts = [_text(c) for c in cells[1:]]
        if not label:  # header row -> column labels (dates)
            dates = [t for t in texts if t]
            continue
        rows.append((label, texts))
    return dates, rows


def _latest(texts):
    """(value, column index) of the last cell that carries a number."""
    for idx in range(len(texts) - 1, -1, -1):
        v = _num(texts[idx])
        if v is not None:
            return v, idx
    return None, None


def _classify(label):
    low = label.lower()
    if low.startswith("promoter"):
        return "promoter_pct"
    if low.startswith("fii") or low.startswith("foreign"):
        return "fii_pct"
    if low.startswith("dii") or low.startswith("domestic"):
        return "dii_pct"
    if low.startswith("public"):
        return "public_pct"
    if low.startswith("no. of share") or low.startswith("number of share"):
        return "shareholders"
    if low.startswith("govern"):
        return "govt_pct"
    return None


def _load_adtv_cr():
    """Read-only: ADTV (Rs Cr) per symbol from the frozen session payload. Never written to."""
    out = {}
    p = ROOT / "design" / "prototype" / "rts_data.js"
    try:
        txt = p.read_text(encoding="utf-8")
        m = re.search(r"window\.RTS\s*=\s*(\{.*\})\s*;?\s*$", txt, re.S)
        if not m:
            return out
        doc = json.loads(m.group(1))

        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("symbol"), str) and o.get("adtv_cr") is not None:
                    out.setdefault(o["symbol"], o["adtv_cr"])
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(doc)
    except Exception:
        return {}
    return out


# --------------------------------------------------------------------------- per-page entry
def parse_company_html(html, symbol, source_url, fetched_at=None, adtv_cr=None):
    """Parse one saved screener company page into the float_cohort row shape.

    Pure function of the HTML - no network, no clock. Re-running it on the same saved
    page must produce byte-identical values (locked by tools/test_float_cohort.py).
    """
    row = {
        "nse_code": None, "bse_code": None,
        "promoter_pct": None, "public_pct": None, "fii_pct": None, "dii_pct": None,
        "shareholders": None, "float_pct": None,
        "shares_out_cr": None, "turnover_float_x": None,
        "source_url": source_url, "status": "snapshot \u00b7 UNCALIBRATED",
        "fetched_at": fetched_at, "null_reasons": {},
    }
    reasons = row["null_reasons"]

    def note(key, why):
        if row.get(key) is None:
            reasons[key] = why

    nse, bse = _codes(html)
    row["nse_code"] = nse
    row["bse_code"] = bse
    note("nse_code", "no NSE symbol in the page header (BSE-only listing)")
    note("bse_code", "no BSE code in the page header")

    tables = _holding_tables(html)
    if not tables:
        for k in ["promoter_pct", "public_pct", "fii_pct", "dii_pct", "shareholders", "float_pct"]:
            note(k, "no Shareholding Pattern section in the saved page")
        row["shareholding_table"] = None
        row["shareholding_asof"] = None
        row["parsed_ok"] = False
        return row

    primary = "quarterly" if "quarterly" in tables else "yearly"
    dates, rows = _row_series(tables[primary])
    alt = "yearly" if primary == "quarterly" else "quarterly"
    alt_dates, alt_rows = _row_series(tables[alt]) if alt in tables else ([], [])

    def _coerce(key, val):
        if val is None:
            return None
        return int(round(val)) if key == "shareholders" else val

    asof = None
    present = []
    for label, texts in rows:
        key = _classify(label)
        if key is None or key == "govt_pct":
            continue
        present.append(label.rstrip("+ ").strip())
        val, idx = _latest(texts)
        if val is not None:
            row[key] = _coerce(key, val)
            if key == "promoter_pct" and idx is not None and idx < len(dates):
                asof = dates[idx]

    # A row missing from the quarterly table but present in the yearly one keeps its value
    # WITH explicit provenance (never silently mixed, never invented).
    for key, human in ROW_FIELDS:
        if row.get(key) is not None:
            continue
        for label, texts in alt_rows:
            if _classify(label) != key:
                continue
            val, idx = _latest(texts)
            if val is not None:
                col = alt_dates[idx] if idx is not None and idx < len(alt_dates) else "latest column"
                row[key] = _coerce(key, val)
                row.setdefault("fallback_fields", {})[key] = "%s table, %s" % (alt, col)
                if key == "promoter_pct":
                    asof = col
            break

    row["shareholding_table"] = primary
    row["shareholding_asof"] = asof

    # reasons for the shareholding rows that are absent from BOTH tables
    for key, human in ROW_FIELDS:
        note(key, "row '%s' absent in the %s and %s shareholding tables (page rows: %s)"
             % (human, primary, alt, ", ".join(present) or "none parsed"))

    # float proxy = non-promoter share (this is the whole point of the slice)
    if row["promoter_pct"] is not None:
        row["float_pct"] = round(100 - row["promoter_pct"], 2)
        if not (0 <= row["float_pct"] <= 100):
            reasons["float_pct"] = "derived float_pct out of range (promoter %.2f) - treated as unusable" % row["promoter_pct"]
            row["float_pct"] = None
    else:
        note("float_pct", "needs promoter_pct (float is the non-promoter share)")

    # shares outstanding: page Balance Sheet equity capital / face value, else mcap / price
    ratios = _ratios(html)
    fv = ratios.get("face value")
    eq = _equity_capital_cr(html)
    mcap = ratios.get("market cap")
    cmp_ = ratios.get("current price")
    row["cmp"] = cmp_
    row["market_cap_cr"] = mcap
    if eq is not None and fv:
        row["shares_out_cr"] = round(eq / fv, 4)
        row["shares_out_src"] = "balance sheet equity capital %.4g Cr / face value %.4g" % (eq, fv)
    elif mcap and cmp_:
        row["shares_out_cr"] = round(mcap / cmp_, 4)
        row["shares_out_src"] = "market cap %.4g Cr / price %.4g (both page-rounded)" % (mcap, cmp_)
    else:
        note("shares_out_cr", "needs equity capital+face value or market cap+price on the page")

    # turnover on float: ADTV(Cr) / (float shares x price)
    if row["shares_out_cr"] and row["float_pct"] is not None and cmp_:
        float_val_cr = row["shares_out_cr"] * (row["float_pct"] / 100.0) * cmp_
        if adtv_cr is not None and float_val_cr > 0:
            row["turnover_float_x"] = round(float(adtv_cr) / float_val_cr, 4)
            row["turnover_float_src"] = "ADTV %.4g Cr (frozen session 2026-09-18) / float value %.4g Cr" % (adtv_cr, float_val_cr)
        else:
            note("turnover_float_x", "ADTV (Rs Cr) unavailable for this symbol in the frozen payload")
    else:
        note("turnover_float_x", "needs shares_out_cr + float_pct + price")

    row["parsed_ok"] = row["promoter_pct"] is not None
    return row


def parse_all(raw_dir, cohort, fetch_reasons=None):
    """Deterministic document built from the SAVED raw pages only (no network, no clock)."""
    raw_dir = Path(raw_dir)
    fetch_reasons = fetch_reasons or {}
    adtv = _load_adtv_cr()
    symbols, unavailable = {}, []
    for sym in cohort:
        p = raw_dir / ("%s.html" % sym)
        url = company_url(sym)
        if not p.exists():
            unavailable.append({"symbol": sym, "reason": fetch_reasons.get(
                sym, "no saved page under design/data/raw/screener_company/")})
            continue
        stamp = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            html = p.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            unavailable.append({"symbol": sym, "reason": "saved page unreadable: %r" % (exc,)})
            continue
        if sym in fetch_reasons and fetch_reasons[sym].startswith("HTTP "):
            unavailable.append({"symbol": sym, "reason": fetch_reasons[sym]})
            continue
        row = parse_company_html(html, sym, url, fetched_at=stamp, adtv_cr=adtv.get(sym))
        if not row["parsed_ok"]:
            partial = {k: row.get(k) for k in ("public_pct", "fii_pct", "dii_pct", "shareholders")
                       if row.get(k) is not None}
            entry = {"symbol": sym,
                     "reason": "page saved but no Promoters row parsed (%s)"
                               % row["null_reasons"].get("promoter_pct", "unknown")}
            if partial:
                entry["partial"] = partial
            unavailable.append(entry)
            continue
        symbols[sym] = row
    doc = {
        "attribution_id": "attr-satmaps-float-cohort-20260920-161",
        "source": "screener.in company pages - header (NSE/BSE codes, price, mcap, face value) + "
                  "Shareholding Pattern section + Balance Sheet equity capital",
        "float_label": "proxy = non-promoter share (100 - promoter_pct); NOT a free-float-vendor figure",
        "scrape_rules": {"user_agent": "real Chrome UA", "delay_s": DELAY_S,
                         "attempts": MAX_ATTEMPTS, "raw_dir": "design/data/raw/screener_company/"},
        "note": "snapshot data captured by tools/scrape_screener_float.py; UNCALIBRATED. "
                "Nothing here is a trigger. Nulls always carry a reason string. Rows absent from "
                "the quarterly table are read from the yearly table only when marked in "
                "fallback_fields; anything absent from both stays null.",
        "symbols": {k: symbols[k] for k in sorted(symbols)},
        "unavailable": sorted(unavailable, key=lambda u: u["symbol"]),
        "coverage": {"requested": len(cohort), "parsed": len(symbols), "unavailable": len(unavailable)},
    }
    doc["coverage"]["raw_pages_present"] = sum(1 for s in cohort if (raw_dir / ("%s.html" % s)).exists())
    return doc


# --------------------------------------------------------------------------- fetching
def fetch_one(session, symbol, timeout=30):
    """(html|None, status_code|None, reason). Aborts the run on 429/403 (caller stops)."""
    url = company_url(symbol)
    last = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            r = session.get(url, headers=HEADERS, timeout=timeout)
        except Exception as exc:
            last = "network error: %r" % (exc,)
            print("   attempt %d/%d failed: %s" % (attempt, MAX_ATTEMPTS, last))
            if attempt < MAX_ATTEMPTS:
                time.sleep(BACKOFF_S * attempt)
            continue
        if r.status_code == 200 and len(r.text) > 2000:
            return r.text, 200, None
        if r.status_code in STOP_STATUSES:
            return None, r.status_code, "HTTP %d - blocked/rate-limited (stopped, not retried)" % r.status_code
        if r.status_code == 200:
            return None, 200, "HTTP 200 but response too small to be a company page (%d bytes)" % len(r.text)
        last = "HTTP %d" % r.status_code
        if 500 <= r.status_code < 600 and attempt < MAX_ATTEMPTS:
            print("   attempt %d/%d: %s - backing off" % (attempt, MAX_ATTEMPTS, last))
            time.sleep(BACKOFF_S * attempt)
            continue
        return None, r.status_code, last
    return None, None, last or "unknown failure"


def scrape(cohort, raw_dir, force=False):
    """Fetch (and save raw HTML for) every cohort symbol. Returns {symbol: fetch_reason}."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    fetch_reasons = {}
    todo = [s for s in cohort if force or not (raw_dir / ("%s.html" % s)).exists()]
    print("fetching %d of %d cohort pages (delay %.1fs, <=%d attempts, UA=Chrome)"
          % (len(todo), len(cohort), DELAY_S, MAX_ATTEMPTS))
    for n, sym in enumerate(todo, 1):
        if n > 1:
            time.sleep(DELAY_S)
        html, status, reason = fetch_one(session, sym)
        if status in STOP_STATUSES:
            print("\n*** STOP - HTTP %d on %s. Blocked/rate-limited: not hammering, not bypassing. ***" % (status, sym))
            print("*** Remaining pages: %s" % ", ".join([s for s in todo[n:] if s != sym]))
            fetch_reasons[sym] = reason
            for s in todo[n:]:
                fetch_reasons[s] = "scrape aborted after HTTP %d on %s (not re-attempted)" % (status, sym)
            return fetch_reasons, True
        if html is None:
            print(" [%2d/%d] %-12s %s" % (n, len(todo), sym, reason))
            fetch_reasons[sym] = reason
            continue
        (raw_dir / ("%s.html" % sym)).write_text(html, encoding="utf-8")
        print(" [%2d/%d] %-12s 200 OK  %d bytes saved" % (n, len(todo), sym, len(html)))
    return fetch_reasons, False


# --------------------------------------------------------------------------- main
def _fmt(v):
    if v is None:
        return "\u2014"
    if isinstance(v, int):
        return "{:,}".format(v)
    if isinstance(v, float):
        return ("%.2f" % v).rstrip("0").rstrip(".")
    return str(v)


def coverage_table(doc):
    lines = []
    lines.append("")
    lines.append("symbol        NSE         BSE      promo%   FII%    DII%   public%  holders    float%")
    lines.append("-" * 92)
    for sym, r in doc["symbols"].items():
        lines.append("%-12s  %-10s  %-8s %s  %s  %s  %s  %s  %s" % (
            sym, _fmt(r.get("nse_code")), _fmt(r.get("bse_code")),
            _fmt(r.get("promoter_pct")).rjust(6), _fmt(r.get("fii_pct")).rjust(6),
            _fmt(r.get("dii_pct")).rjust(6), _fmt(r.get("public_pct")).rjust(7),
            _fmt(r.get("shareholders")).rjust(8), _fmt(r.get("float_pct")).rjust(7)))
    lines.append("-" * 92)
    for u in doc["unavailable"]:
        lines.append("UNAVAILABLE  %-12s %s" % (u["symbol"], u["reason"]))
    c = doc["coverage"]
    lines.append("coverage: parsed %d/%d   unavailable %d   raw pages on disk %d"
                 % (c["parsed"], c["requested"], c["unavailable"], c["raw_pages_present"]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Phase 2d cohort float scrape (screener.in)")
    ap.add_argument("--force", action="store_true", help="re-fetch pages even if saved")
    ap.add_argument("--parse-only", action="store_true", help="no network: re-parse saved HTML")
    ap.add_argument("--symbols", default="", help="comma-separated subset of the cohort")
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args(argv)

    cohort = load_cohort()
    if args.symbols.strip():
        wanted = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
        cohort = [s for s in cohort if s.upper() in wanted]
        if not cohort:
            print("no cohort symbol matched --symbols=%s" % args.symbols)
            return 1

    aborted = False
    fetch_reasons = {}
    if not args.parse_only:
        fetch_reasons, aborted = scrape(cohort, RAW_DIR, force=args.force)

    doc = parse_all(RAW_DIR, cohort, fetch_reasons)
    doc["scrape_aborted"] = ({"reason": "HTTP 429/403 - stopped without retrying",
                              "raw_pages_present": doc["coverage"]["raw_pages_present"]} if aborted else None)
    Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=False, ensure_ascii=False) + "\n", encoding="utf-8")
    print(coverage_table(doc))
    print("\nwrote %s (%d symbols, %d unavailable)" % (args.out, doc["coverage"]["parsed"], doc["coverage"]["unavailable"]))
    if aborted:
        print("\n*** RUN ENDED EARLY (blocked). Re-run later with --parse-only to reuse saved pages. ***")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
