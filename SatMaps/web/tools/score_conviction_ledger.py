"""Grade the conviction ledger: did high-confidence names do better than the rest of that day's list?

Reads design/data/conviction_ledger.jsonl (one line per session, written by build_conviction.py) and
design/data/track_record_full.json (close-to-close move, best and worst excursion per listed name at 1/3/5/10/21/63
sessions, measured from the list day's close). Writes web/public/data/conviction_score.json.

Basis and limits, stated in the output:
  - return is close-to-close from the list day's close (the track record's P0), not from the trigger; it measures
    "was this a good name to watch", not the trade's R. Trade R needs daily bars and belongs to the local nightly.
  - a name is graded only if the track record lists it that day and the horizon has closed.
  - excess = the name's move minus the mean move of every name on that day's list.
  - below 20 graded names in a band the output says "not enough yet" and prints no average.
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "design" / "data"
PUB = ROOT / "web" / "public" / "data"
HORIZONS = (5, 10)
MIN_N = 20


def main():
    ledger_path = DATA / "conviction_ledger.jsonl"
    tr_path = DATA / "track_record_full.json"
    out = {"_meta": {"built_by": "web/tools/score_conviction_ledger.py",
                     "basis": "close-to-close move from the list day's close, minus the mean of that day's whole list; closed horizons only",
                     "min_n": MIN_N}, "sessions_logged": 0, "bands": {}, "status": "no ledger yet"}
    if ledger_path.exists() and tr_path.exists():
        lines = [json.loads(x) for x in ledger_path.open(encoding="utf-8") if x.strip()]
        tr = json.loads(tr_path.read_text(encoding="utf-8"))
        hist = tr["history"]
        ci = {c: i for i, c in enumerate(hist["entry_cols"])}
        by_day = {}
        for d in hist["days"]:
            rows = {}
            for e in d["entries"]:
                if isinstance(e, dict):
                    fwd = e.get("fwd") or {}
                    rows.setdefault(e["s"], {h: ((fwd.get(str(h)) or {}).get("mv"), not (fwd.get(str(h)) or {}).get("open", True)) for h in HORIZONS})
                else:
                    rows.setdefault(e[ci["s"]], {h: (e[ci[f"mv{h}"]], (e[ci[f"el{h}"]] or 0) >= h) for h in HORIZONS})
            by_day[d["d"]] = rows
        acc = collections.defaultdict(lambda: collections.defaultdict(list))
        for line in lines:
            rows = by_day.get(line["session"]) or {}
            for h in HORIZONS:
                closed = [v[h][0] for v in rows.values() if v[h][1] and v[h][0] is not None]
                if not closed:
                    continue
                base = sum(closed) / len(closed)
                for band, names in (("focus", line.get("focus") or []), ("bench", line.get("bench") or [])):
                    for n in names:
                        got = rows.get(n["s"])
                        if got and got[h][1] and got[h][0] is not None:
                            key = n.get("confidence", band) if band == "focus" else "bench"
                            acc[key][h].append(got[h][0] - base)
        out["sessions_logged"] = len(lines)
        out["status"] = "graded"
        for band, by_h in acc.items():
            out["bands"][band] = {}
            for h in HORIZONS:
                xs = by_h.get(h, [])
                out["bands"][band][str(h)] = ({"n": len(xs), "word": "not enough yet"} if len(xs) < MIN_N else
                                              {"n": len(xs), "mean_excess_pct": round(100 * sum(xs) / len(xs), 2),
                                               "beat_list_pct": round(100 * sum(1 for x in xs if x > 0) / len(xs))})
        if not out["bands"]:
            out["status"] = "logged, no horizon closed yet"
    (PUB / "conviction_score.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("conviction_score.json:", out["status"], "| sessions logged", out["sessions_logged"], "|", json.dumps(out["bands"])[:300])


if __name__ == "__main__":
    main()
