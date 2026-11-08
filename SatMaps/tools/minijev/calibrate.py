#!/usr/bin/env python
"""miniJev calibration runner: known-answer fixtures -> hit-rate by confidence bucket.

Pack format (JSON): [{id, state, question{id,type,instructions,criteria}, expected}]
- choice: expected = label key
- noul  : expected = true/false  (answer is P(yes); correct = answer >= 0.5 matches expected)
- score : expected = index (float), correct = |answer - expected| <= tol (default 0.75)

Writes design/data/minijev_calibration.json and prints a bucket table.
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minijev import ask

HERE = os.path.dirname(os.path.abspath(__file__))
SATMAPS = os.path.abspath(os.path.join(HERE, "..", ".."))
PACK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "packs", "triage_v1.json")
OUT = os.path.join(SATMAPS, "design", "data", "minijev_calibration.json")

pack = json.load(open(PACK, encoding="utf-8"))
rows = []
t0 = time.time()
for item in pack:
    q = dict(item["question"])
    q["id"] = item["id"]
    r = ask(item["state"], q)
    exp = item["expected"]
    if q["type"] == "choice":
        hit = (r["answer"] == exp)
    elif q["type"] == "noul":
        hit = (isinstance(r["answer"], (int, float)) and (r["answer"] >= 0.5) == bool(exp))
    else:
        tol = item.get("tol", 0.75)
        hit = (isinstance(r["answer"], (int, float)) and abs(r["answer"] - exp) <= tol)
    rows.append({"id": item["id"], "type": q["type"], "expected": exp,
                 "answer": r["answer"], "confidence": r["confidence"],
                 "probabilities": r["probabilities"], "hit": bool(hit)})
    extra = "" if r["answer"] is not None else "  raw=" + (r.get("raw_text") or "").replace("\n", " ")[-110:]
    print(f"{'HIT ' if hit else 'MISS'} {item['id']:<28} expected={exp!r:<18} got={r['answer']!r:<18} conf={r['confidence']}{extra}")

n = len(rows)
hits = sum(1 for r in rows if r["hit"])
print(f"\nTOTAL {hits}/{n} = {hits / n:.1%}   ({time.time() - t0:.1f}s)")

buckets = [(0.9, 1.01), (0.7, 0.9), (0.5, 0.7), (0.0, 0.5)]
print("\ncalibration by confidence bucket:")
for lo, hi in buckets:
    sub = [r for r in rows if r["confidence"] is not None and lo <= r["confidence"] < hi]
    if sub:
        h = sum(1 for r in sub if r["hit"])
        print(f"  conf [{lo:.1f},{hi:.1f}): n={len(sub)} hit={h / len(sub):.0%}")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"pack": os.path.basename(PACK), "n": n, "hits": hits,
           "hit_rate": round(hits / n, 4), "rows": rows,
           "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "model": "opencode-go/deepseek-v4.1-flash"},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT)
