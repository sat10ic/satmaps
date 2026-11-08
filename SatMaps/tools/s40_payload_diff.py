"""S-40 payload conservation diff: the accepted S-53 payload vs the S-40 candidate.

S-40 is a presentation-only node (ui/js/today.js + ui/css/hero.css). It adds NO
payload key and changes NO payload value: every leaf outside the known
volatiles must be equal to the accepted S-53 candidate payload. Known volatiles:

  · candleBuffer — the gzip container carries the build wall-clock time in its
    header; the DECOMPRESSED candle bytes must be byte-identical;
  · ipoIdentity.ingestedAt — ingestion timestamp written at build time;
  · ipoIdentity.counts.fileAgeDays / dateAgeDays — mtime-derived age counters.

One concurrent, documented external change is also expected: the S-22 engine
lane rewrote design/lab/* (ledger.jsonl, results/row_*.md, split_usage.jsonl)
BETWEEN the two builds (17:10-17:17 vs the S-53 build at 16:58), so the `lab`
payload block legitimately differs; those diffs are allow-listed by path with
the S-22 attribution and the numeric-leaf comparison is re-run EXCLUDING the
lab block to keep the conservation claim strict.

Anything else (added/removed/changed leaf, top-level key, row column) fails
with the exact path. The rank/plan projection is compared field-by-field per
symbol and the row column set must be unchanged.

Usage: py -3.14 tools/s40_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
"""
import base64
import datetime as dt
import gzip
import json
import sys
from pathlib import Path

ALLOWED_EXACT = {
    ("ipoIdentity", "ingestedAt"),
    ("ipoIdentity", "counts", "fileAgeDays"),
    ("ipoIdentity", "counts", "dateAgeDays"),
}

# S-22 lane's concurrent, documented rewrites of design/lab/* (see
# design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md). The lab payload block is
# rebuilt from those files, so its leaves move between the two builds.
S22_LAB_PREFIXES = (
    ("lab", "ledger"),
    ("lab", "selfCheck"),
    ("lab", "setupAgeStudy"),
)
S22_LAB_EXACT = {
    ("lab", "queue", "rows", "0", "evidenceLabel"),
    ("lab", "queue", "rows", "28", "evidenceLabel"),
}
S22_VERDICT = "S-22 concurrent lane: design/lab/* rewritten between the two builds (17:10-17:17 IST vs the S-53 build 16:58; design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md)"

RANK_PLAN_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "targetSource",
                    "overheadR", "rrShortfall", "targetFlag", "patternName", "qScore",
                    "qCoverage", "confidence", "fz", "stage", "lc", "epEvent", "ipoBase")

CONSERVED_PROJECTIONS = [
    "themes", "themeRanks", "themePositionMap", "returnBenchmarks", "journal",
    "callScore", "outcomes", "trackRecord", "lab", "breadth", "regime",
    "ipoRadar", "epBoard", "fzZone", "s1", "rrg", "baseRate",
]


def _gunzip_b64(value):
    return gzip.decompress(base64.b64decode(value))


def is_allowed(path, old, new):
    if path in ALLOWED_EXACT:
        return "volatile ingestion/age counter (build-time / mtime derived)"
    for prefix in S22_LAB_PREFIXES:
        if path[:len(prefix)] == prefix:
            return S22_VERDICT
    if path in S22_LAB_EXACT:
        return S22_VERDICT
    if path == ("candleBuffer",) and isinstance(old, str) and isinstance(new, str) \
            and old.startswith("H4sI") and new.startswith("H4sI"):
        try:
            if _gunzip_b64(old) == _gunzip_b64(new):
                return "gzip container mtime only; decompressed candle content byte-identical"
        except Exception:
            return None
        return None
    return None


def walk(old, new, path, diffs):
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(set(old) | set(new)):
            sub = path + (key,)
            if key not in old:
                diffs.append((sub, "<missing>", new[key], "added"))
            elif key not in new:
                diffs.append((sub, old[key], "<missing>", "removed"))
            else:
                walk(old[key], new[key], sub, diffs)
    elif isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            diffs.append((path, "len %d" % len(old), "len %d" % len(new), "length"))
            return
        for i, (a, b) in enumerate(zip(old, new)):
            walk(a, b, path + (str(i),), diffs)
    else:
        if old != new:
            diffs.append((path, old, new, "changed"))


def rows_projection(payload):
    rows = payload.get("rows") or {}
    cols = rows.get("cols") or []
    data = rows.get("data") or []
    try:
        si = cols.index("s")
    except ValueError:
        si = None
    out = {}
    for row in data:
        if si is None:
            continue
        sym = row[si]
        out[sym] = {c: row[cols.index(c)] for c in RANK_PLAN_FIELDS if c in cols}
    return out, list(cols)


def count_numeric_leaves(node):
    n = 0
    stack = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, bool):
            pass
        elif isinstance(cur, (int, float)):
            n += 1
    return n


def main():
    baseline = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    candidate = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    report_path = Path(sys.argv[3]) if len(sys.argv) > 3 else None

    diffs = []
    walk(baseline, candidate, (), diffs)

    allowed, unexpected = [], []
    for path, old, new, kind in diffs:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:160], "new": repr(new)[:160]})

    bkeys, ckeys = set(baseline.keys()), set(candidate.keys())
    added_keys = sorted(ckeys - bkeys)
    removed_keys = sorted(bkeys - ckeys)

    # rank/plan projection per symbol + row columns
    bproj, bcols = rows_projection(baseline)
    cproj, ccols = rows_projection(candidate)
    rank_plan_equal = (bproj == cproj)
    rank_plan_mismatch = []
    if not rank_plan_equal:
        for sym in sorted(set(bproj) | set(cproj)):
            if bproj.get(sym) != cproj.get(sym):
                rank_plan_mismatch.append({"s": sym, "baseline": bproj.get(sym), "candidate": cproj.get(sym)})
                if len(rank_plan_mismatch) >= 10:
                    break

    projections_equal = {}
    for key in CONSERVED_PROJECTIONS:
        projections_equal[key] = (json.dumps(baseline.get(key), sort_keys=True)
                                  == json.dumps(candidate.get(key), sort_keys=True))

    numeric_baseline = count_numeric_leaves(baseline)
    numeric_candidate = count_numeric_leaves(candidate)
    # strict conservation excluding the S-22 lab block
    numeric_no_lab_baseline = count_numeric_leaves({k: v for k, v in baseline.items() if k != "lab"})
    numeric_no_lab_candidate = count_numeric_leaves({k: v for k, v in candidate.items() if k != "lab"})

    # evidence for the S-22 attribution (mtimes on disk, read-only)
    root = Path(__file__).resolve().parents[1]
    evidence = {}
    for rel in ("design/lab/ledger.jsonl", "design/lab/results/row_29.md",
                "design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md",
                "views/staging/s53_ipo_casebook_20261004_hermes_sub01.html",
                "views/staging/s40_plans_compare_20261004_hermes_sub01.html"):
        p = root / rel
        if p.is_file():
            evidence[rel] = dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat()

    report = {
        "baseline": str(sys.argv[1]),
        "candidate": str(sys.argv[2]),
        "totalLeafDiffs": len(diffs),
        "allowedDiffCount": len(allowed),
        "allowedDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "addedTopLevelKeys": added_keys,
        "removedTopLevelKeys": removed_keys,
        "rankPlanFieldsEqual": rank_plan_equal,
        "rankPlanMismatchSample": rank_plan_mismatch,
        "rowColCount": {"baseline": len(bcols), "candidate": len(ccols)},
        "rowColsAdded": sorted(set(ccols) - set(bcols)),
        "rowColsRemoved": sorted(set(bcols) - set(ccols)),
        "projectionsEqual": projections_equal,
        "numericLeafCount": {"baseline": numeric_baseline, "candidate": numeric_candidate},
        "numericLeafDelta": numeric_candidate - numeric_baseline,
        "numericLeavesOutsideLab": {"baseline": numeric_no_lab_baseline, "candidate": numeric_no_lab_candidate,
                                    "equal": numeric_no_lab_baseline == numeric_no_lab_candidate},
        "s22AttributionEvidenceMtimes": evidence,
        "verdict": "PASS" if (
            not unexpected and not added_keys and not removed_keys
            and rank_plan_equal and len(bcols) == len(ccols)
            and all(k == "lab" or v for k, v in projections_equal.items())
            and numeric_no_lab_baseline == numeric_no_lab_candidate
        ) else "FAIL",
    }
    if report_path:
        report_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "totalLeafDiffs", "allowedDiffCount", "addedTopLevelKeys", "removedTopLevelKeys",
        "rankPlanFieldsEqual", "rowColCount", "numericLeafCount", "numericLeafDelta",
        "numericLeavesOutsideLab", "unexpectedDiffs", "verdict")}, indent=1))
    print("projections equal: %s" % json.dumps(report["projectionsEqual"]))
    if report_path:
        print("wrote %s" % report_path.as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
