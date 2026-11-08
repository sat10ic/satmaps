# -*- coding: utf-8 -*-
"""Earnings Pulse (earningspulse.ai) results restore (W4a node 1).

WHY EARNINGS WENT STALE (verified 2026-10-26)
  tools/ingest_ep_earnings.py never touches the network. Its only input is indicators/90_reference/EP.txt,
  a 4.3 MB Next.js RSC page dump of earningspulse.ai/earnings that a human saved by hand on 2026-09-14
  17:51 IST. In ep_earnings.jsonl the last PUBLISHED filing_day is 2026-09-11; the rows dated 09-14..09-21
  are `isUpcoming: true` projections from that dump. Nothing ever refreshed it. Two further problems:
    1. earningspulse.ai now answers non-browser clients with a Vercel Security Checkpoint (HTTP 429 +
       `X-Vercel-Mitigated: challenge`, a JS challenge). No unattended fetch is possible, and this module does
       not try to defeat the challenge.
    2. The page payload changed: records now nest objects (`dropTime`) and arrays (`index_membership`), so
       the old extractor (`\\{[^{}]{0,3000}?"eps_yoy"...\\}`) silently drops every published record. This
       module extracts records with a real JSON decoder instead.

SOURCE  (manual, unchanged in kind): a page snapshot taken in the owner's browser.
  Owner procedure (about 1 minute, repeat after each results week or whenever fresh data is needed):
    1. Open https://earningspulse.ai/earnings in Chrome (let the page finish loading; no login is needed).
       That is the current-month calendar. For the previous month press the left arrow
       (URL https://earningspulse.ai/earnings?week=-6).
    2. Press F12, open the Console, paste the contents of tools/feeds/ep_snapshot_snippet.js, press Enter.
       The browser downloads ep_page_<date>_<view>.txt.
    3. Move the file(s) into SatMaps/design/data/feeds/_snapshots/ .
    4. Run:  python tools/feeds/earnings_restore.py
  The parser reads every ep_*.txt in that folder (or --snapshot PATH, repeatable).

OUTPUT  design/data/feeds/ep_earnings_new.jsonl  (design/data/ep_earnings.jsonl-compatible: same keys, only
  non-empty fields kept, same dedupe key (symbol, quarter_label, filing_day) keeping the max event_ts, same sort),
  plus the new fields the page carries now (dropTime, operating_profit, opm, pat_qoq, pat_yoy, concall_*).
  The original ep_earnings.jsonl is never touched. By default only PUBLISHED filings (isUpcoming false) with
  filing_day >= --since (default 2026-09-21) are written; --include-upcoming keeps the projected rows.
STATUS  BLOCKED when no snapshot exists (meta carries the owner steps); FAILED when a snapshot yields no records
  in the window; OK otherwise (asof = latest published filing_day).
"""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl

NAME = "earnings"
DATA_FILE = "ep_earnings_new.jsonl"
SNAP_DIR = fl.OUT_DIR / "_snapshots"
DEFAULT_SINCE = dt.date(2026, 9, 21)
MARKER = '{"symbol":"'
SITE = "https://earningspulse.ai/earnings"

OWNER_STEPS = [
    "Open https://earningspulse.ai/earnings in Chrome and wait for it to load (no login needed). Previous month: the left arrow, i.e. https://earningspulse.ai/earnings?week=-6.",
    "F12 -> Console -> paste the contents of SatMaps/tools/feeds/ep_snapshot_snippet.js -> Enter. The browser downloads ep_page_<date>_<view>.txt.",
    "Move the file(s) into SatMaps/design/data/feeds/_snapshots/ (create the folder if missing).",
    "Run: python tools/feeds/earnings_restore.py  (then python tools/feeds/check_feeds.py).",
]
BLOCK_REASON = ("earningspulse.ai has no unattended export: non-browser requests get a Vercel Security Checkpoint "
                "(HTTP 429, X-Vercel-Mitigated: challenge) and the old ingester's input is a hand-saved page dump "
                "(indicators/90_reference/EP.txt, saved 2026-09-14). No snapshot newer than that exists in "
                "design/data/feeds/_snapshots/.")


# ----------------------------------------------------------------------------- parsing
def is_empty(v) -> bool:
    """Same rule as ingest_ep_earnings.is_empty: None / blank / [] / {} are no fact; False and 0 are facts."""
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip()
    if isinstance(v, (list, dict)):
        return not v
    return False


def slim(row: dict) -> dict:
    return {k: v for k, v in row.items() if not is_empty(v)}


def extract_records(text: str) -> list[dict]:
    """Every JSON object that starts with {"symbol":" and carries filing_day + eps_yoy (a filing record).
    Decode each quoted JS payload with the JSON string decoder before parsing its records.
    Raw JSON snapshots are also accepted; quotes inside field values keep their escapes."""
    dec = json.JSONDecoder()
    payloads, i = [text], 0
    while i < len(text):
        if text[i] != '"':
            i += 1
            continue
        try:
            quoted, end = dec.raw_decode(text, i)
        except ValueError:
            i += 1
            continue
        if isinstance(quoted, str) and MARKER in quoted:
            payloads.append(json.loads(text[i:end]))
        i = end
    out = []
    for t in payloads:
        out.extend(_extract_payload(t, dec))
    return out


def _extract_payload(t: str, dec) -> list[dict]:
    out, i = [], 0
    while True:
        i = t.find(MARKER, i)
        if i < 0:
            break
        try:
            obj, end = dec.raw_decode(t, i)
        except ValueError:
            i += len(MARKER)
            continue
        i = end
        if isinstance(obj, dict) and "filing_day" in obj and "eps_yoy" in obj:
            out.append(obj)
    return out


def _event_ts(r) -> float:
    try:
        return float(r.get("event_ts"))
    except (TypeError, ValueError):
        return float("-inf")


def dedupe_rows(rows: list[dict]) -> list[dict]:
    best = {}
    for r in rows:
        k = (r.get("symbol") or "", r.get("quarter_label") or "", r.get("filing_day") or "")
        p = best.get(k)
        if p is None or _event_ts(r) > _event_ts(p):
            best[k] = r
    return list(best.values())


def sort_key(r: dict):
    return (r.get("filing_day") or "", r.get("symbol") or "", r.get("quarter_label") or "")


def build_rows(texts: list[str], since: dt.date, until: dt.date, include_upcoming: bool = False):
    """(rows, stats). rows are slimmed, deduped, windowed and sorted."""
    raw = []
    for t in texts:
        raw.extend(extract_records(t))
    ded = dedupe_rows(raw)
    upcoming = [r for r in ded if r.get("isUpcoming")]
    keep = []
    for r in ded:
        d = fl.parse_date(r.get("filing_day"))
        if d is None or d < since or d > until:
            continue
        if r.get("isUpcoming") and not include_upcoming:
            continue
        keep.append(r)
    rows = [slim(r) for r in sorted(keep, key=sort_key)]
    stats = {"records_found": len(raw), "after_dedupe": len(ded), "upcoming_in_snapshot": len(upcoming),
             "published_in_window": sum(1 for r in rows if not r.get("isUpcoming")),
             "upcoming_in_window": sum(1 for r in rows if r.get("isUpcoming"))}
    return rows, stats


# ----------------------------------------------------------------------------- run
def find_snapshots(paths=None, snap_dir: Path = SNAP_DIR) -> list[Path]:
    if paths:
        return [Path(p) for p in paths]
    return sorted(Path(p) for p in glob.glob(str(Path(snap_dir) / "ep_*.txt")))


def run(since, until, *, snapshots=None, snap_dir=SNAP_DIR, out_dir=fl.OUT_DIR, dry_run=False,
        include_upcoming=False, probe=False) -> dict:
    out_dir = Path(out_dir)
    snaps = [p for p in find_snapshots(snapshots, snap_dir) if p.exists()]
    probe_note = None
    if probe:                                   # opt-in: ONE polite request to record whether the site is still walled
        try:
            import requests
            r = requests.get(SITE, headers={"User-Agent": "Mozilla/5.0"}, timeout=30, allow_redirects=True)
            probe_note = {"http_status": r.status_code, "vercel_mitigated": r.headers.get("X-Vercel-Mitigated"),
                          "checked_at": fl.now_ist().isoformat()}
        except Exception as e:                  # pragma: no cover - network dependent
            probe_note = {"error": f"{type(e).__name__}: {e}"}
    if not snaps:
        return fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=[], status=fl.BLOCKED, reason=BLOCK_REASON,
                              source_urls=[SITE], since=fl.iso(since), until=fl.iso(until), dry_run=dry_run,
                              extra={"owner_steps": OWNER_STEPS, "snapshot_dir": "design/data/feeds/_snapshots/",
                                     "probe": probe_note})
    texts, infos = [], []
    for p in snaps:
        b = p.read_bytes()
        texts.append(b.decode("utf-8", "replace"))
        infos.append({"file": p.name, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
                      "captured_at": dt.datetime.fromtimestamp(p.stat().st_mtime, fl.IST).replace(microsecond=0).isoformat()})
    rows, stats = build_rows(texts, since, until, include_upcoming)
    pub = [r for r in rows if not r.get("isUpcoming")]
    asof = max((r["filing_day"] for r in pub), default=None)
    status, reason = fl.OK, ""
    if not rows:
        status, reason = fl.FAILED, (f"{len(snaps)} snapshot(s) parsed to {stats['records_found']} record(s) but none inside "
                                     f"{fl.iso(since)}..{fl.iso(until)}")
    elif not pub:
        status, reason = fl.PARTIAL, "only upcoming (projected) rows in the window; no published filing"
    extra = {"snapshots": infos, **stats, "sort": ["filing_day", "symbol", "quarter_label"],
             "dedupe_key": ["symbol", "quarter_label", "filing_day"],
             "quality_counts": _count(rows, "quality"), "timing_counts": _count(rows, "timing"),
             "filing_day_span": [rows[0]["filing_day"], rows[-1]["filing_day"]] if rows else None,
             "probe": probe_note, "owner_steps": OWNER_STEPS,
             "note": "third-party facts (Earnings Pulse). Absent field = omitted, never defaulted. Compatible with "
                     "design/data/ep_earnings.jsonl; the original file is not modified."}
    return fl.finish_feed(NAME, out_dir=out_dir, data_file=DATA_FILE, rows=rows, asof=asof, source_urls=[SITE + " (browser snapshot)"],
                          status=status, reason=reason, since=fl.iso(since), until=fl.iso(until), dry_run=dry_run, extra=extra)


def _count(rows, key) -> dict:
    c = {}
    for r in rows:
        c[str(r.get(key))] = c.get(str(r.get(key)), 0) + 1
    return c


def main(argv=None) -> int:
    ap = fl.base_parser("Restore Earnings Pulse filings from a browser page snapshot.")
    ap.add_argument("--snapshot", action="append", help="snapshot file (repeatable); default design/data/feeds/_snapshots/ep_*.txt")
    ap.add_argument("--include-upcoming", action="store_true", help="also keep isUpcoming (projected) rows")
    ap.add_argument("--probe", action="store_true", help="make ONE request to earningspulse.ai to record whether it is still walled")
    a = ap.parse_args(argv)
    since, until = fl.resolve_window(a, DEFAULT_SINCE)
    meta = run(since, until, snapshots=a.snapshot, out_dir=Path(a.out_dir), dry_run=a.dry_run,
               include_upcoming=a.include_upcoming, probe=a.probe)
    fl.print_meta(meta)
    if meta["status"] == fl.BLOCKED:
        print("   OWNER ACTION NEEDED:")
        for i, s in enumerate(OWNER_STEPS, 1):
            print(f"   {i}. {s}")
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
