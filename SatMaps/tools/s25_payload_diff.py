"""S-25 payload conservation diff: the accepted S-40 payload vs the S-25 candidate.

S-25 refreshes the track-record census into an ISOLATED audit directory (the
canonical design/data/track_record*.json files are protected by the S-53/S-55
lanes and were proven byte-identical to a fresh rebuild), so the expected
payload deltas vs the accepted S-40 build are ONLY:

  · candleBuffer - the gzip container carries the build wall-clock time in its
    header; the DECOMPRESSED candle bytes must be byte-identical;
  · ipoIdentity.ingestedAt / counts.fileAgeDays / dateAgeDays - build-time and
    mtime-derived counters;
  · the `lab` ledger/selfCheck/setupAgeStudy block - the concurrent engine lane
    (work-log row attr-satmaps-s24-seasonality-pit-20261004-sub01; the dispatch
    brief names the engine lane S-23) appended design/lab/ledger.jsonl entries
    at 2026-10-04 18:20:14 and 18:22:28 IST, between the S-40 build (17:49) and
    this build; the lab payload block is rebuilt from those files, so its
    leaves move.

STRICT conservation requirements this report proves:
  · trackRecord, trackRecordGz, callScore, outcomes, journal, fzZone: every
    leaf byte-equal to the accepted S-40 payload (the refreshed census rides
    in the SAME canonical record files the S-40 build already embedded);
  · no added/removed top-level keys; row columns and the rank/plan projection
    unchanged; numeric leaves equal outside the documented volatiles.

Any other diff fails with the exact path. Attribution evidence (mtimes of the
lab/data inputs) is captured so a concurrent-lane change can never be silent.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s25_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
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

# Concurrent engine lane (S-23 dispatch): design/lab/ledger.jsonl appends
# (row-83 descriptive seasonality panel study, ts 2026-10-04T18:20:14 and
# 18:22:28) land between the builds; the lab payload block is rebuilt from
# those files. Attribution evidence: the ledger's own ts fields + mtimes.
ENGINE_LANE_PREFIXES = (
    ("lab", "ledger"),
    ("lab", "selfCheck"),
    ("lab", "setupAgeStudy"),
)
ENGINE_LANE_VERDICT = ("concurrent engine lane (work-log row attr-satmaps-s24-seasonality-pit-20261004-sub01): "
                       "design/lab/ledger.jsonl appended row-83 descriptive seasonality panel study entries "
                       "(ts 2026-10-04T18:20:14, 18:22:28; mtime 2026-10-04 18:22:28 IST) between the accepted "
                       "S-40 build (17:49) and this build; the lab block is rebuilt from those files")

RANK_PLAN_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "targetSource",
                    "overheadR", "rrShortfall", "targetFlag", "patternName", "qScore",
                    "qCoverage", "confidence", "fz", "stage", "lc", "epEvent", "ipoBase")

# These projections must be byte-equal between the two builds.
STRICT_PROJECTIONS = ["trackRecord", "trackRecordGz", "callScore", "outcomes", "journal",
                      "fzZone", "themes", "themeRanks", "returnBenchmarks", "regime", "rrg"]

EVIDENCE_FILES = (
    "design/lab/ledger.jsonl",
    "design/lab/split_usage.jsonl",
    "design/data/focus_zone_log.jsonl",
    "design/data/call_scores.jsonl",
    "design/data/track_record.json",
    "design/data/track_record_full.json",
    "design/data/track_record_gz.json",
    "design/data/S23_BURST_FORWARD_RETURNS_2026-10-04.json",
    "design/data/E2B_NEXT_OPEN_2026-10-04.json",
    "design/data/EDGE_TABLE_V2_CELLS.json",
    "design/data/ipo_identity.json",
    "views/staging/s40_plans_compare_20261004_hermes_sub01.html",
)


def _gunzip_b64(value):
    return gzip.decompress(base64.b64decode(value))


def is_allowed(path, old, new):
    if path in ALLOWED_EXACT:
        return "volatile ingestion/age counter (build-time / mtime derived)"
    for prefix in ENGINE_LANE_PREFIXES:
        if path[:len(prefix)] == prefix:
            return ENGINE_LANE_VERDICT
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
    for key in STRICT_PROJECTIONS:
        projections_equal[key] = (json.dumps(baseline.get(key), sort_keys=True)
                                  == json.dumps(candidate.get(key), sort_keys=True))

    numeric_baseline = count_numeric_leaves(baseline)
    numeric_candidate = count_numeric_leaves(candidate)
    volatile_prefixes = {("candleBuffer",), ("ipoIdentity",), ("lab",)}
    numeric_strict_b = count_numeric_leaves({k: v for k, v in baseline.items()
                                             if (k,) not in volatile_prefixes})
    numeric_strict_c = count_numeric_leaves({k: v for k, v in candidate.items()
                                             if (k,) not in volatile_prefixes})

    root = Path(__file__).resolve().parents[1]
    evidence = {}
    for rel in EVIDENCE_FILES:
        p = root / rel
        if p.is_file():
            evidence[rel] = {
                "mtimeLocal": dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
                "bytes": p.stat().st_size,
            }

    strict_ok = all(v for k, v in projections_equal.items())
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
        "strictProjectionsEqual": projections_equal,
        "numericLeafCount": {"baseline": numeric_baseline, "candidate": numeric_candidate},
        "numericLeavesOutsideVolatiles": {"baseline": numeric_strict_b, "candidate": numeric_strict_c,
                                          "equal": numeric_strict_b == numeric_strict_c},
        "inputEvidenceMtimes": evidence,
        "verdict": "PASS" if (
            not unexpected and not added_keys and not removed_keys
            and rank_plan_equal and len(bcols) == len(ccols)
            and strict_ok and numeric_strict_b == numeric_strict_c
        ) else "FAIL",
    }
    if report_path:
        report_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "totalLeafDiffs", "allowedDiffCount", "addedTopLevelKeys", "removedTopLevelKeys",
        "rankPlanFieldsEqual", "rowColCount", "numericLeafCount",
        "numericLeavesOutsideVolatiles", "unexpectedDiffs", "verdict")}, indent=1))
    print("strict projections equal: %s" % json.dumps(report["strictProjectionsEqual"]))
    if report_path:
        print("wrote %s" % report_path.as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
