"""Backwards Nifty 500 reconstruction with explicit incomplete-chain uncertainty.

Intervals are half-open [in_from, in_to). Historical candidates are never silently
treated as confirmed membership: completeness of ad-hoc/rename releases needs review.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import re
from pathlib import Path

from . import feedlib as fl
from .index_events import LISTING_URL, parse_listing
from .nse_http import FeedFetchError, default_client
from tools.research.reg30.common import limit_memory

CURRENT_URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
START = "2018-01-01"
SPOT_DATES = ("2019-09-30", "2022-03-31", "2026-09-30")
DATE = r"([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}[-\s]+[A-Za-z]+[-\s]+\d{4})"


def parse_effective_date(text):
    match = re.search(r"(?:effective\s+(?:from|on)|w\.?\s*e\.?\s*f\.?)\s*" + DATE, text, re.I)
    if not match:
        return None
    raw = re.sub(r"\s+", " ", match[1].strip())
    for fmt in ("%B %d, %Y", "%B %d %Y", "%d %B %Y", "%d-%B-%Y", "%d-%b-%Y", "%b %d, %Y"):
        try:
            return dt.datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_press_release(text, source_url):
    """Parse numbered Symbol tables only inside exact Nifty 500 sections.

    Unsupported layouts fail closed and remain visible in the source manifest.
    """
    effective = parse_effective_date(text)
    if not effective:
        return []
    active, action, rows, pending = False, None, [], ""
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        header = re.match(r"^(?:\d+(?:[).:]\s*|\s+)|[A-Z][).:]\s*)?(Nifty\s*\d[^:]*?)(?:\s+index)?\s*:?$", line, re.I)
        if header:
            active = bool(re.fullmatch(r"Nifty\s*500", header[1], re.I))
            action = None
            pending = ""
            continue
        # Named index headings without a numeric family (e.g. Nifty Total Market).
        if re.match(r"^\d+(?:[).:]\s*|\s+)Nifty\b", line, re.I):
            active, action, pending = False, None, ""
            continue
        if not active:
            continue
        revoked = re.search(r"\b([A-Z0-9][A-Z0-9&.\-]*)\s+(Inclusion|Exclusion)\s+revoked\b", line)
        if revoked:
            rows.append({"symbol": revoked[1], "action": "REVOKE_ADD" if revoked[2] == "Inclusion" else "REVOKE_DROP",
                         "effective_date": effective, "source_url": source_url, "source_kind": "index_reconstitution_pdf"})
            continue
        if re.search(r"(?:being|be)\s+(?:excluded|deleted)|exclusions?\b", line, re.I):
            action, pending = "DROP", ""
            continue
        if re.search(r"(?:being|be)\s+(?:included|added)|inclusions?\b", line, re.I):
            action, pending = "ADD", ""
            continue
        if re.search(r"^The above|^About |^Note|^B\.", line):
            action, pending = None, ""
        if not action or not line or re.search(r"Company Name|^Sr\.", line):
            continue
        if re.match(r"^\d+(?:\s|$)", line):
            pending = line
        elif pending and not line.startswith("*"):
            pending += " " + line
        match = re.match(r"^\d+\s+.+?\s+([A-Z0-9][A-Z0-9&.\-]*)\s*\*?$", pending)
        if action and match:
            rows.append({"symbol": match[1], "action": action, "effective_date": effective,
                         "source_url": source_url, "source_kind": "index_reconstitution_pdf"})
            pending = ""
    return list({(r["symbol"], r["action"], r["effective_date"]): r for r in rows}.values())


def reconstruct(current, changes, snapshot_date, *, historical_confidence="Unverified"):
    upper = (dt.date.fromisoformat(snapshot_date) + dt.timedelta(days=1)).isoformat()
    # A snapshot verifies its own date, never a fabricated historical inception date.
    rows = [{"symbol": sym, "in_from": snapshot_date, "in_to": upper, "source_url": CURRENT_URL,
             "source_kind": "current_constituents_csv", "confidence": "Certain"} for sym in sorted(current)]
    opened = {sym: (snapshot_date, CURRENT_URL) for sym in current}
    unique = {}
    revoked = {(r["symbol"], r["action"].removeprefix("REVOKE_"), r["effective_date"])
               for r in changes if r["action"].startswith("REVOKE_")}
    for row in changes:
        key = (row["symbol"], row["action"], row["effective_date"])
        if row["action"] in ("ADD", "DROP") and key not in revoked:
            unique.setdefault(key, row)
    events = sorted([r for r in unique.values() if START <= r["effective_date"] <= snapshot_date],
                    key=lambda r: (r["effective_date"], r["action"], r["symbol"]), reverse=True)
    contradictions = []
    for event in events:
        symbol, date, url = event["symbol"], event["effective_date"], event["source_url"]
        if event["action"] == "ADD":
            if symbol not in opened:
                contradictions.append(event)
                continue
            end, end_url = opened.pop(symbol)
            if date < end:
                rows.append({"symbol": symbol, "in_from": date, "in_to": end, "source_url": url,
                             "end_source_url": end_url, "source_kind": "backward_reconstruction",
                             "confidence": historical_confidence})
        else:
            if symbol in opened:
                contradictions.append(event)
                continue
            opened[symbol] = (date, url)
    for symbol, (end, url) in opened.items():
        if START < end:
            rows.append({"symbol": symbol, "in_from": START, "in_to": end, "source_url": url,
                         "source_kind": "backward_reconstruction", "confidence": historical_confidence})
    return sorted(rows, key=lambda r: (r["symbol"], r["in_from"])), contradictions


def membership_at(rows, date):
    return [r for r in rows if r["in_from"] <= date and (r["in_to"] is None or date < r["in_to"])]


def run(*, client=None, out_dir=fl.OUT_DIR, snapshot_date=None):
    client = client or default_client()
    snapshot_date = snapshot_date or fl.today_ist().isoformat()
    out_dir = Path(out_dir)
    errors, manifest, changes = [], [], []
    current = set()
    try:
        raw = client.get_bytes(CURRENT_URL, cache=True, cache_ttl=86400)
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if "Symbol" not in (reader.fieldnames or []):
            raise FeedFetchError("current membership CSV has no Symbol column")
        current = {r["Symbol"].strip().upper() for r in reader if r.get("Symbol")}
        if not 450 <= len(current) <= 550:
            raise FeedFetchError(f"implausible current membership count {len(current)}")
        fl.write_text_atomic(out_dir / "nifty500_current.csv", raw.decode("utf-8-sig"))
    except (FeedFetchError, ValueError) as exc:
        errors.append(f"current list: {exc}")
    try:
        html = client.get_bytes(LISTING_URL, cache=True, cache_ttl=86400).decode("utf-8", "replace")
        releases, seen = parse_listing(html, dt.date(2018, 1, 1), dt.date.fromisoformat(snapshot_date))
        if not seen:
            raise FeedFetchError("press listing has no parseable press items")
        fl.write_text_atomic(out_dir / "nifty500_press_listing.html", html)
    except (FeedFetchError, ValueError) as exc:
        releases = []
        errors.append(f"press listing: {exc}")
    cache = out_dir / "nifty500_press_text"
    for event in releases:
        if any(word in event["title"].lower() for word in ("fixed income", "shariah", "sdl", "g-sec")):
            continue
        url = event["source_url"]
        path = cache / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        stored = fl.read_json(path)
        try:
            if stored is None:
                body = client.get_bytes(url, cache=True, cache_ttl=365 * 86400)
                if len(body) > 10_000_000 or not body.lstrip().startswith(b"%PDF"):
                    raise FeedFetchError("press release is not a PDF under 10 MB")
                from pypdf import PdfReader
                text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(body)).pages)
                stored = {"url": url, "text": text, "pdf_sha256": hashlib.sha256(body).hexdigest()}
                fl.write_json_atomic(path, stored)
            parsed = parse_press_release(stored["text"], url)
            changes.extend(parsed)
            manifest.append({**event, "parsed_changes": len(parsed),
                             "status": "parsed" if parsed else "no_supported_nifty500_table"})
            if parsed:
                print(f"membership {event['announce_date']}: {len(parsed)} changes", flush=True)
        except Exception as exc:
            manifest.append({**event, "status": "failed", "error": str(exc)[:300]})
            errors.append(f"{url}: {exc}")
    return _finish(current, changes, manifest, errors, snapshot_date, out_dir)


def reparse_cached(out_dir=fl.OUT_DIR):
    """Apply parser fixes to the frozen source corpus without making HTTP requests."""
    out_dir = Path(out_dir)
    meta = fl.read_json(out_dir / "nifty500_membership.meta.json")
    if not meta:
        raise ValueError("fetch membership sources before --cached-only")
    with (out_dir / "nifty500_current.csv").open(encoding="utf-8-sig") as source:
        current = {row["Symbol"].strip().upper() for row in csv.DictReader(source)}
    manifest, changes = [], []
    for event in fl.read_jsonl(out_dir / "nifty500_sources.jsonl"):
        path = out_dir / "nifty500_press_text" / (hashlib.sha256(event["source_url"].encode()).hexdigest() + ".json")
        stored = fl.read_json(path)
        if stored:
            parsed = parse_press_release(stored["text"], event["source_url"])
            changes.extend(parsed)
            event.update(parsed_changes=len(parsed), status="parsed" if parsed else "no_supported_nifty500_table")
        manifest.append(event)
    return _finish(current, changes, manifest, meta.get("errors", []), meta["snapshot_date"], out_dir)


def _finish(current, changes, manifest, errors, snapshot_date, out_dir):
    # An unproven archive cannot establish historical absence either. Consumer must use tri-state.
    rows, contradictions = reconstruct(current, changes, snapshot_date) if current else ([], [])
    fl.write_jsonl_atomic(out_dir / "nifty500_membership.jsonl", rows)
    fl.write_jsonl_atomic(out_dir / "nifty500_changes.jsonl", changes)
    fl.write_jsonl_atomic(out_dir / "nifty500_sources.jsonl", manifest)
    spots = []
    for date in SPOT_DATES:
        members = membership_at(rows, date)
        spot = {"date": date, "candidate_members": len(members),
                "certain_members": sum(r["confidence"] == "Certain" for r in members),
                "unverified_members": sum(r["confidence"] == "Unverified" for r in members),
                "symbols": sorted(r["symbol"] for r in members)}
        spots.append(spot)
        print(f"spot {date}: {spot['candidate_members']} candidates, {spot['unverified_members']} Unverified", flush=True)
    meta = {"feed": "nifty500_membership", "status": fl.PARTIAL if rows else fl.FAILED,
            "asof": snapshot_date, "snapshot_date": snapshot_date, "current_members": len(current),
            "row_count": len(rows), "fetched_at": fl.now_ist().isoformat(), "changes": len(changes),
            "sources": len(manifest), "source_urls": [CURRENT_URL, LISTING_URL], "errors": errors,
            "contradictions": contradictions, "spot_checks": spots, "historical_chain_complete": False,
            "reason": "Historical ad-hoc, symbol changes and unsupported PDF layouts require source review; absence is unknown."}
    fl.write_json_atomic(out_dir / "nifty500_membership.meta.json", meta)
    return meta


def main():
    limit_memory()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=fl.OUT_DIR)
    ap.add_argument("--cached-only", action="store_true", help="reparse frozen release texts without HTTP requests")
    args = ap.parse_args()
    if args.cached_only:
        reparse_cached(args.out_dir)
    else:
        run(out_dir=args.out_dir)


if __name__ == "__main__":
    main()
