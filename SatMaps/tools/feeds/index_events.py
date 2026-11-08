# -*- coding: utf-8 -*-
"""Nifty index add / drop / replacement announcements with announce and effective dates (EGE W2, node EGE_W2). PARTIAL.

Source: https://www.niftyindices.com/press-release  (HTML listing, one <div class="pressItem"> per press release:
  data-date="Oct 23, 2026", <a href='/Press_Release/ind_prs23102026_1.pdf'>Replacements in indices w.e.f. October 30, 2026</a>)
  The listing carries the title, the announce date and the PDF link. The member symbols are ONLY in the PDF, so they
  come from the manual seed file design/data/feeds/index_events_seed.csv, which holds only the PDFs read by hand
  (each row names the PDF it was read from). Events without a seed row keep symbol = null and are counted.

Fetch: one GET of the listing through a 1 request/second throttle (niftyindices.com is not NSE, so the NSE client
is not used). A bot challenge, a non-200 status or a page with no press items fails the feed closed.

Seed file columns (header required):
  event_pdf    PDF file name as in the listing, e.g. ind_prs23102026_1.pdf
  index        index name exactly as the press release names it, e.g. NIFTY 50
  member_action ADD or DROP
  symbol       NSE symbol (upper case)
  company      company name as written in the PDF
  read_from    the PDF URL that was read, e.g. https://www.niftyindices.com/Press_Release/ind_prs23102026_1.pdf
  note         optional

Output design/data/feeds/index_events.jsonl, one row per (press release, symbol) when seeded, else one row per
press release with symbol null:
  event_pdf, announce_date, effective_date (from "w.e.f."; null if absent), event_type (ADD | DROP | REPLACE | CHANGE |
  REVISION | CA_ADJ | OTHER), family (FIXED_INCOME | IPO | SME | THEMATIC | GENERAL | NAMED), title, index, member_action,
  symbol, company, read_from, published_at (announce date at end of day IST: date-only, conservative), as_of (= announce
  date), source_url (absolute PDF URL), first_seen_at, content_hash.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import re
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

import requests

from . import feedlib as fl
from .nse_http import FeedFetchError

NAME = "index_events"
LISTING_URL = "https://www.niftyindices.com/press-release"
PDF_BASE = "https://www.niftyindices.com/Press_Release/"
SEED_PATH = fl.OUT_DIR / "index_events_seed.csv"
DEFAULT_SINCE = dt.date(2023, 11, 1)
FILE = f"{NAME}.jsonl"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36")
MIN_INTERVAL = 1.0
ITEM_RX = re.compile(r'<div class="pressItem" data-date="([^"]+)"[^>]*>.*?<a href=[\'"]([^\'"]+)[\'"][^>]*>(.*?)</a>', re.S)
KEEP_RX = re.compile(r"(?i)inclusion|exclusion|replacement|addition|deletion|\bchanges? in\b|reconstitution|rebalanc|revision")
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
DATE_RX = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})")
WEF_RX = re.compile(r"w\.e\.f\.?\s*" + DATE_RX.pattern, re.I)
_last = [-1e9]


def parse_any_date(s: str):
    m = DATE_RX.search(s or "")
    if not m or m[1][:3].upper() not in MONTHS:
        return None
    try:
        return dt.date(int(m[3]), MONTHS[m[1][:3].upper()], int(m[2]))
    except ValueError:
        return None


def event_type(title: str) -> str:
    t = title.lower()
    if t.startswith("inclusion") or t.startswith("addition"):
        return "ADD"
    if t.startswith("exclusion") or t.startswith("deletion"):
        return "DROP"
    if t.startswith("replacement"):
        return "REPLACE"
    if t.startswith("revision"):
        return "REVISION"
    if "corporate action adjustment" in t or t.startswith("corporate adjustment"):
        return "CA_ADJ"
    if re.match(r"change[s]? in|change in|changes? to", t):
        return "CHANGE"
    return "OTHER"


def family(title: str) -> str:
    t = title.lower()
    if "fixed income" in t:
        return "FIXED_INCOME"
    if "ipo" in t:
        return "IPO"
    if "sme" in t:
        return "SME"
    if any(k in t for k in ("shariah", "esg", "fpi", "waves", "sugar", "thematic", "capital market")):
        return "THEMATIC"
    if "indices" in t and "nifty" not in t:
        return "GENERAL"
    return "NAMED"


def index_hint(title: str) -> str | None:
    head = re.split(r"(?i)\s+w\.e\.f\.?", title)[0]
    m = re.search(r"(?i)\b(?:in|from|of|for)\s+((?:Nifty|NIFTY)[^,;]*?)(?:\s+index(?:es)?\b|$)", head)
    return re.sub(r"\s+", " ", m[1]).strip() if m else None


def parse_listing(text: str, since: dt.date, until: dt.date) -> tuple[list[dict], int]:
    """Listing HTML -> (events inside [since, until] by announce date, number of press items seen)."""
    items = ITEM_RX.findall(text or "")
    out = []
    for data_date, href, title_html in items:
        ann = parse_any_date(data_date)
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", title_html))).strip()
        if ann is None or not KEEP_RX.search(title):
            continue
        if not (since <= ann <= until):
            continue
        wef = WEF_RX.search(title)
        eff = parse_any_date(wef.group(0)[len("w.e.f."):].strip()) if wef else None
        pdf = href.strip()
        pdf_name = pdf.rsplit("/", 1)[-1]
        out.append({"event_pdf": pdf_name, "announce_date": ann.isoformat(), "effective_date": eff.isoformat() if eff else None,
                    "event_type": event_type(title), "family": family(title), "title": title,
                    "index_hint": index_hint(title),
                    "source_url": pdf if pdf.startswith("http") else "https://www.niftyindices.com" + (pdf if pdf.startswith("/") else "/" + pdf)})
    return out, len(items)


def load_seed(path: Path = SEED_PATH) -> tuple[list[dict], list[str]]:
    """-> (valid seed rows, problems). A row with a missing or unreadable field is dropped and reported."""
    if not Path(path).exists():
        return [], []
    rows, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for i, r in enumerate(csv.DictReader(fh), start=2):
            pdf = (r.get("event_pdf") or "").strip()
            ma = (r.get("member_action") or "").strip().upper()
            sym = (r.get("symbol") or "").strip().upper()
            idx = (r.get("index") or "").strip()
            if not pdf or ma not in ("ADD", "DROP") or not re.match(r"^[A-Z0-9][A-Z0-9&\-\.]*$", sym) or not idx:
                problems.append(f"line {i}: incomplete or invalid seed row")
                continue
            rows.append({"event_pdf": pdf, "index": idx, "member_action": ma, "symbol": sym,
                         "company": (r.get("company") or "").strip() or None,
                         "read_from": (r.get("read_from") or "").strip() or None,
                         "note": (r.get("note") or "").strip() or None})
    return rows, problems


def merge(events: list[dict], seed: list[dict]) -> tuple[list[dict], int]:
    """Explode seeded events to one row per member symbol; unseeded events stay as one row with symbol null.
    Returns (rows, count of seed rows whose PDF is not in the listing window)."""
    by_pdf = {}
    for s in seed:
        by_pdf.setdefault(s["event_pdf"].lower(), []).append(s)
    rows, used = [], set()
    for e in events:
        base = {k: e[k] for k in ("event_pdf", "announce_date", "effective_date", "event_type", "family", "title", "index_hint")}
        common = {**base, "published_at": fl.to_ist_iso(e["announce_date"]), "as_of": e["announce_date"],
                  "source_url": e["source_url"]}
        members = by_pdf.get(e["event_pdf"].lower())
        if not members:
            rows.append({**common, "index": e["index_hint"], "member_action": None, "symbol": None, "company": None,
                         "read_from": None, "note": None})
            continue
        used.add(e["event_pdf"].lower())
        for m in members:
            rows.append({**common, "index": m["index"], "member_action": m["member_action"], "symbol": m["symbol"],
                         "company": m["company"], "read_from": m["read_from"], "note": m["note"]})
    orphans = sum(len(v) for k, v in by_pdf.items() if k not in used)
    return rows, orphans


def _key(r: dict):
    return (r["event_pdf"], r["index"] or "", r["member_action"] or "", r["symbol"] or "")


def fetch_listing(get=None) -> str:
    """One throttled GET of the press-release listing. Raises FeedFetchError on anything that is not the listing."""
    wait = MIN_INTERVAL - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.monotonic()
    if get is None:
        r = requests.get(LISTING_URL, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*"}, timeout=40)
        status, text = r.status_code, r.text
    else:
        status, text = get()
    if status != 200:
        raise FeedFetchError(f"HTTP {status} from the press-release listing", url=LISTING_URL, status=status)
    if "Just a moment" in text[:4000] or "cf-chl" in text[:4000]:
        raise FeedFetchError("bot challenge page returned by niftyindices.com (not bypassed)", url=LISTING_URL)
    if 'class="pressItem"' not in text:
        raise FeedFetchError("listing has no press items (layout change or bot wall)", url=LISTING_URL)
    return text


def run(since, until, *, out_dir=fl.OUT_DIR, dry_run=False, listing_text=None, seed_path=None) -> dict:
    out_dir = Path(out_dir)
    seed, seed_problems = load_seed(Path(seed_path) if seed_path else out_dir / "index_events_seed.csv")
    errors = []
    text = listing_text
    if text is None:
        try:
            text = fetch_listing()
        except FeedFetchError as e:
            errors.append(str(e))
    events, seen = parse_listing(text or "", since, until) if text else ([], 0)
    fresh, orphans = merge(events, seed)
    fresh.sort(key=lambda r: (r["announce_date"], r["event_pdf"], r["symbol"] or ""))
    prev = fl.read_jsonl(out_dir / FILE)
    fresh_keys = {_key(r) for r in fresh}
    rows = sorted([r for r in prev if _key(r) not in fresh_keys] + fresh,
                  key=lambda r: (r["announce_date"], r["event_pdf"], r["symbol"] or ""))
    fl.stamp_pit(rows, key=_key, prev_rows=prev)

    seeded_events = len({r["event_pdf"] for r in fresh if r["symbol"]})
    status = fl.PARTIAL
    reason = (f"member symbols come from a hand-read seed: {seeded_events} of {len(events)} press releases seeded; "
              "all other releases carry no symbols (PDF-only)")
    if errors:
        reason = "; ".join(errors)[:600]
    if seed_problems or orphans:
        reason += f"; seed problems {len(seed_problems)}, seed rows for PDFs outside the window or not listed {orphans}"
    extra = {"listing_items_seen": seen, "events_in_window": len(events), "events_seeded": seeded_events,
             "events_unseeded": len(events) - seeded_events, "seed_rows": len(seed),
             "rows_fetched_this_run": len(fresh), "rows_held": len(rows),
             "seed_problems": seed_problems[:10],
             "by_event_type": {t: sum(1 for e in events if e["event_type"] == t) for t in sorted({e["event_type"] for e in events})},
             "by_family": {f: sum(1 for e in events if e["family"] == f) for f in sorted({e["family"] for e in events})},
             "seed_file": "design/data/feeds/index_events_seed.csv", "throttle": "1 request per second"}
    asof = max((r["announce_date"] for r in rows), default=None)
    if not fresh and not errors:
        errors.append("no add/drop press releases in the window")
        status = fl.FAILED
        reason = errors[-1]
    if errors and not fresh:
        status = fl.FAILED
    if errors and fresh:
        status = fl.PARTIAL
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=FILE, rows=rows, asof=asof, source_urls=[LISTING_URL],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until),
                          dry_run=dry_run, extra=extra)


def main(argv=None) -> int:
    ap = fl.base_parser("Nifty index add/drop/replacement press releases from niftyindices.com (PDF members via seed).")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, DEFAULT_SINCE)
    try:
        meta = run(since, until, out_dir=Path(a.out_dir), dry_run=a.dry_run)
    except FeedFetchError as e:
        meta = fl.finish_feed(NAME, out_dir=Path(a.out_dir), data_file=FILE, rows=[], status=fl.FAILED, reason=str(e),
                              since=fl.iso(since), until=fl.iso(until), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
