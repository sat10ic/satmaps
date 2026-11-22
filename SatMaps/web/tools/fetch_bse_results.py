#!/usr/bin/env python3
"""Results filings from BSE's public corporate-announcements listing (22 Nov 2026), an alternate source for the days the NSE-derived feed does not cover.

RUN FROM THE CLOUD ON 22 NOV 2026 AND REFUSED BY THE SITE: with the host allowed in the cloud environment and the owner's allow rule for this one command in place, BSE's own
servers answered the first page with HTTP 403 "Access Denied" (an HTML page, not the session's network proxy). Nothing was written and nothing was retried or routed
around. Run it on the local machine. Nothing here places orders or logs in anywhere.

What it does: asks api.bseindia.com for announcements in the "Result" category between two dates, one page at a time with a pause between pages (public
listing, no login), keeps each filing's company, BSE code, headline and dissemination time, maps the company to its NSE symbol by name using the company names
already in design/data/feeds/ep_earnings_merged.jsonl, and writes design/data/feeds/results_bse.jsonl plus a .meta.json. Unmatched names are listed in the meta
file, never guessed. The endpoint and its parameters are the ones the open-source `bse` client (v3.3.4, BennyThadikaran/BseIndiaApi) uses; like that client it
sends a browser-style header, which the site requires.

Usage, from SatMaps/: python3 web/tools/fetch_bse_results.py --from 2026-11-09 --to 2026-11-20 [--pause 2.5] [--max-pages 80]
Then: tools that read results events can add rows of results_bse.jsonl whose symbol and time are present (field names match the NSE-derived feed: symbol,
company_name, source="bse_announcements", nse_filed_at = the BSE dissemination time, filing_day)."""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; FEEDS = ROOT / "design" / "data" / "feeds"; OUT = FEEDS / "results_bse.jsonl"; META = FEEDS / "results_bse.meta.json"
URL = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
HEAD = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/json, text/plain, */*", "Origin": "https://www.bseindia.com/", "Referer": "https://www.bseindia.com/"}
DROP = re.compile(r"\b(LIMITED|LTD|THE|INDIA|CO|COMPANY|CORPORATION|CORP|AND)\b|[^A-Z0-9]")


def norm(name): return DROP.sub("", str(name or "").upper().replace("&", " AND "))


def name_map():
    """company name -> NSE symbol, from the feed already on file; a name that maps to two symbols is dropped (never guessed)"""
    seen = {}
    for line in open(FEEDS / "ep_earnings_merged.jsonl", encoding="utf-8"):
        if not line.strip(): continue
        r = json.loads(line); k = norm(r.get("company_name")); s = r.get("symbol")
        if k and s: seen.setdefault(k, set()).add(s)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def page(d0, d1, n):
    q = urllib.parse.urlencode({"pageno": n, "strCat": "Result", "subcategory": "-1", "strPrevDate": d0.strftime("%Y%m%d"), "strToDate": d1.strftime("%Y%m%d"), "strSearch": "P", "strScrip": "", "strType": "C"})
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + "?" + q, headers=HEAD), timeout=40) as r: return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:  # say who refused (the site or the session's network proxy) and stop; nothing is retried or routed around
        raise SystemExit(f"page {n}: HTTP {e.code} {e.reason}; server={e.headers.get('Server')!r} via={e.headers.get('Via')!r} type={e.headers.get('Content-Type')!r}; body starts: {e.read()[:300]!r}")


def when(row):
    """the dissemination time as 'YYYY-MM-DDTHH:MM:SS' (several field names have been seen in BSE's replies; the first that parses is used)"""
    for k in ("DissemDT", "DT_TM", "News_submission_dt", "NEWS_DT"):
        v = row.get(k)
        if not v: continue
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%d %b %Y %H:%M:%S", "%d/%m/%Y %H:%M:%S"):
            try: return datetime.strptime(str(v)[:26], fmt).strftime("%Y-%m-%dT%H:%M:%S")
            except ValueError: pass
    return None


def main(argv):
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    d0 = datetime.strptime(arg("--from"), "%Y-%m-%d"); d1 = datetime.strptime(arg("--to"), "%Y-%m-%d"); pause = float(arg("--pause", "2.5")); cap = int(arg("--max-pages", "80"))
    names = name_map(); rows = []; total = None; n = 1; unmatched = {}
    while n <= cap:
        data = page(d0, d1, n); tab = data.get("Table") or []
        if total is None: total = int((data.get("Table1") or [{}])[0].get("ROWCNT") or 0)
        if not tab: break
        for r in tab:
            t = when(r); comp = r.get("SLONGNAME") or r.get("COMPANYNAME"); sym = names.get(norm(comp))
            if sym is None: unmatched[str(comp)] = unmatched.get(str(comp), 0) + 1
            rows.append({"symbol": sym, "company_name": comp, "bse_code": r.get("SCRIP_CD"), "source": "bse_announcements", "headline": r.get("NEWSSUB") or r.get("HEADLINE"), "category": r.get("CATEGORYNAME"), "subcategory": r.get("SUBCATNAME"),
                         "nse_filed_at": t, "filing_day": t[:10] if t else None, "attachment": r.get("ATTACHMENTNAME"), "news_id": r.get("NEWSID")})
        if len(rows) >= total > 0: break
        n += 1; time.sleep(pause)
    seen = set(); keep = []
    for r in rows:
        k = r.get("news_id") or (r["bse_code"], r["nse_filed_at"], r["headline"])
        if k in seen: continue
        seen.add(k); keep.append(r)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), encoding="utf-8")
    META.write_text(json.dumps({"built_by": "web/tools/fetch_bse_results.py", "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"), "from": arg("--from"), "to": arg("--to"), "source": "BSE corporate announcements, category Result (public listing)",
                                "rows": len(keep), "site_row_count": total, "pages": n, "with_nse_symbol": sum(1 for r in keep if r["symbol"]), "with_time": sum(1 for r in keep if r["nse_filed_at"]),
                                "unmatched_company_names": dict(sorted(unmatched.items(), key=lambda kv: -kv[1])[:400]),
                                "note": "A BSE filing time is BSE's dissemination time; the same result is usually filed with NSE within minutes, not checked here. A company with no NSE symbol match is kept without a symbol."}, indent=1), encoding="utf-8")
    print(f"results_bse.jsonl: {len(keep)} filings ({sum(1 for r in keep if r['symbol'])} with an NSE symbol), site count {total}, {n} page(s)")


if __name__ == "__main__":
    main(sys.argv)
