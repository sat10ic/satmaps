#!/usr/bin/env python3
"""Paced fetcher for NSE quarterly-results documents (owner decision 14 Nov 2026, results filings only).

Targets: results filings in design/data/feeds/ep_earnings_merged.jsonl (the file explosion_signs.results_calendar reads), first row per
(symbol, filing_day) as there, filing day inside study 2's signal window (2025-06-16..2026-11-12), timing After or Holiday: the union of
the three timing versions (i)-(iii) of study 2. The study's own counts (2,885 / 3,313 / 3,320) are those filings restricted to its liquid
universe, which needs the price store and is not rebuilt here, so this list is a superset.

Fetch rules: one request at a time, >= 3 s apart plus 0-2 s jitter, the browser-style User-Agent + Referer that cloud_sync.py sends (owner 14 Nov), no cookies, documents saved under
OUT (never in git), resumable (state.jsonl: one line per URL attempted). Hard stop: 3 consecutive refusals (HTTP 403/429/5xx, empty reply,
connection reset). Refusals are never retried in the same run.

Usage:
  python web/tools/fetch_results_docs.py plan                      # counts by quarter and timing, no network
  python web/tools/fetch_results_docs.py pilot  OUT [--n 60]       # spread sample (quarter x size bucket)
  python web/tools/fetch_results_docs.py all    OUT                # every target, resumes from OUT/state.jsonl
"""
import hashlib, json, random, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEED = ROOT / "design" / "data" / "feeds" / "ep_earnings_merged.jsonl"
WINDOW = ("2025-06-16", "2026-11-12")          # study 2 signal window (explosion_signs.json _meta.signal_window)
TIMINGS = ("After", "Holiday")                 # versions (i)-(iii): public after the close / on a non-trading day before t+1
HOST = "https://nsearchives.nseindia.com/"
UA = "Mozilla/5.0 (X11; Linux x86_64)"           # owner 14 Nov: "Allow the browser-style header here." Same header as cloud_sync.py
REFERER = "https://www.nseindia.com/"
GAP_S, JITTER_S, MAX_REFUSALS = 3.0, 2.0, 3


def targets():
    seen, out = set(), []
    for line in open(FEED, encoding="utf-8"):
        r = json.loads(line); s, fd = r.get("symbol"), r.get("filing_day")
        if not s or not fd or (s, fd) in seen: continue
        seen.add((s, fd))                       # same first-row rule as results_calendar
        u = r.get("attachment_url") or ""
        if not (WINDOW[0] <= fd <= WINDOW[1]) or r.get("timing") not in TIMINGS or not u.startswith(HOST): continue
        out.append({"symbol": s, "filing_day": fd, "event_ts": r.get("event_ts"), "timing": r.get("timing"),
                    "quarter_label": r.get("quarter_label"), "period_end": r.get("period_end"), "source": r.get("source"),
                    "cap_type": r.get("cap_type"), "url": u})
    return out


def doc_name(url): return hashlib.sha1(url.encode()).hexdigest()[:16] + ".pdf"


def pilot_pick(T, n=60, seed=20261114):
    """even across the main period_end quarters; inside a quarter, rows with a known cap_type (earningspulse only) are taken across
    buckets first. fable: size is unknown for NSE-only rows (no turnover here), so the size spread is partial; deterministic"""
    rng = random.Random(seed); cells = defaultdict(list); qn = Counter(t["period_end"] for t in T)
    for t in T:
        if t["period_end"] and qn[t["period_end"]] >= 30: cells[t["period_end"]].append(t)   # main quarters only
    keys = sorted(cells); pick = []
    for k in keys:
        rng.shuffle(cells[k]); by = defaultdict(list)
        for t in cells[k]: by[t["cap_type"] or "~"].append(t)
        cells[k] = [t for grp in zip(*[by[c] for c in sorted(by) if c != "~"]) for t in grp][:2] + by["~"]   # 2 sized rows, then the rest
        cells[k].reverse()
    while len(pick) < n and any(cells[k] for k in keys):
        for k in keys:
            if cells[k] and len(pick) < n: pick.append(cells[k].pop())
    return pick


def fetch(T, out):
    out = Path(out); (out / "docs").mkdir(parents=True, exist_ok=True); st = out / "state.jsonl"
    done = {json.loads(l)["url"] for l in open(st, encoding="utf-8")} if st.exists() else set()
    todo = [t for t in T if t["url"] not in done]; refusals = 0; last = 0.0
    print(f"{len(T)} targets, {len(T) - len(todo)} already attempted, {len(todo)} to go", flush=True)
    for i, t in enumerate(todo):
        wait = last + GAP_S + random.uniform(0, JITTER_S) - time.time()
        if wait > 0: time.sleep(wait)
        last = time.time(); rec = dict(t, doc=doc_name(t["url"]), at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        try:
            req = urllib.request.Request(t["url"], headers={"User-Agent": UA, "Referer": REFERER, "Accept": "application/pdf,*/*"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read(); rec.update(status=r.status, bytes=len(b), ctype=r.headers.get("Content-Type"))
            (out / "docs" / rec["doc"]).write_bytes(b); refusals = 0
        except urllib.error.HTTPError as e:
            rec.update(status=e.code, error="http")
            refusals = refusals + 1 if e.code in (403, 429) or e.code >= 500 else 0
        except Exception as e:                  # empty reply / reset / timeout count as refusals
            rec.update(status=None, error=f"{type(e).__name__}: {e}"[:200]); refusals += 1
        with open(st, "a", encoding="utf-8") as f: f.write(json.dumps(rec) + "\n")
        if (i + 1) % 50 == 0: print(f"{i + 1}/{len(todo)} attempted", flush=True)
        if refusals >= MAX_REFUSALS:
            print(f"HARD STOP after {refusals} consecutive refusals; last: {rec.get('status')} {rec.get('error')}", flush=True); return 2
    return 0


def main(a):
    T = targets()
    if not a or a[0] == "plan":
        q, tm, src = Counter(t["period_end"] for t in T), Counter(t["timing"] for t in T), Counter(t["source"] for t in T)
        print(json.dumps({"targets": len(T), "window": WINDOW, "by_period_end": dict(sorted(q.items(), key=str)),
                          "by_timing": dict(tm), "by_source": dict(src)}, indent=1)); return 0
    if len(a) < 2: print(__doc__); return 1
    if a[0] == "pilot":
        n = int(a[a.index("--n") + 1]) if "--n" in a else 60
        return fetch(pilot_pick(T, n), a[1])
    if a[0] == "all": return fetch(T, a[1])
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
