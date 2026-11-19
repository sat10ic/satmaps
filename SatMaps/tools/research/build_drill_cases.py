#!/usr/bin/env python3
"""Drill cases for the SatMaps tutor (20 Nov 2026): real past signals of the seven daily patterns, drawn at random, each with what happened next.
Source: the per-slice signal files of tools/research/daily_patterns.py (the same rows its grades are made of; slices 1 and older, 2011 to mid-2025).
Drawn with a fixed seed, 20 a pattern, never chosen for their outcome. What the learner is shown ('shown') is separated from what is revealed ('outcome').
Usage, from SatMaps/: EDGE_LONG_CACHE=<cache> python3 tools/research/build_drill_cases.py   -> design/learning/drill_cases.json"""
import hashlib, json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / "web" / "tools"))
import patterns_core as PC
CACHE = Path(os.environ.get("EDGE_LONG_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_long")) / "daily_patterns"
STUDY = ROOT / "design" / "data" / "daily_patterns.json"; OUT = ROOT / "design" / "learning" / "drill_cases.json"; PER_PATTERN, SEED = 20, 20261120


def main():
    study = json.loads(STUDY.read_text(encoding="utf-8")); files = sorted(CACHE.glob("slice_*.json"), key=lambda p: int(p.stem.split("_")[1])); S = [json.loads(f.read_text()) for f in files]
    assert len(S) == len(study["_meta"]["slices"]), "the slice files are not the ones the study was made from"
    rng = np.random.default_rng(SEED); cases = []; check = {}
    for c, name in PC.PATTERNS.items():
        pool = [dict(r, k=s["slice"]["k"], base=s["base"][r["date"]]) for s in S if s["slice"]["k"] >= 1 for r in s["rows"][c]]
        assert len(pool) == study["patterns"][c]["graded"]["signals"], (c, len(pool))          # the same rows the grade rests on
        pick = sorted(rng.choice(len(pool), size=min(PER_PATTERN, len(pool)), replace=False).tolist())
        rng.shuffle(pick)
        for i, ix in enumerate(pick):
            r = pool[ix]
            cases.append({"id": f"{c}-{i + 1:02d}", "pattern": c,
                          "shown": {"pattern_name": name, "what_it_is": PC.PLAIN[c], "date": r["date"], "measure": PC.MEASURE[c], "measure_x": r["m"]},
                          "outcome": {"stock": r["sym"], "after_5_sessions_pct": round(100 * r["r5"], 1), "after_10_sessions_pct": round(100 * r["r10"], 1), "after_20_sessions_pct": round(100 * r["r20"], 1),
                                      "average_stock_after_20_pct": round(100 * r["base"]["r20"], 1), "against_the_average_stock_pct": round(100 * (r["r20"] - r["base"]["r20"]), 1),
                                      "a_close_10pct_up_within_20": r["up10"], "a_close_10pct_down_within_20": r["dn10"]}})
        ex = [x["outcome"]["against_the_average_stock_pct"] for x in cases if x["pattern"] == c]
        check[c] = {"cases": len(ex), "mean_against_average_pct_in_this_sample": round(float(np.mean(ex)), 2), "long_run_mean_pct": study["patterns"][c]["graded"]["mean_excess_pct"], "long_run_signals": study["patterns"][c]["graded"]["signals"]}
    doc = {"_meta": {"built_by": "tools/research/build_drill_cases.py", "seed": SEED, "per_pattern": PER_PATTERN, "study": "design/data/daily_patterns.json", "study_md5": hashlib.md5(STUDY.read_bytes()).hexdigest(),
                     "drawn_from": "slices 1 and older (signals 2011-10-10 to 2025-07-16), uniformly at random, not by outcome",
                     "measure": "from the next session's open, close to close, no cost, no exit price; the average stock = every stock looked at that evening",
                     "note": "Twenty cases are a small sample: their mean can sit well away from the pattern's long-run figure. That gap is part of the lesson.", "sample_against_long_run": check},
           "cases": cases}
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(cases), "cases;", {c: (v["mean_against_average_pct_in_this_sample"], v["long_run_mean_pct"]) for c, v in check.items()})


if __name__ == "__main__":
    main()
