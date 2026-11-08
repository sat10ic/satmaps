"""S-50 payload conservation diff: baseline vs candidate staging payloads.

Classifies every leaf difference between the two extracted payload JSONs. The
only allowed differences are the S-50 additions (ipoRadar cohort `ageSupply`
blocks) and known volatile identity metadata (ingestion timestamp / source-age
counters), plus the S-49 `context` blocks that already exist on both sides.
Any other difference fails with the exact path.

Usage: py -3.14 tools/s50_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04
"""
import json
import sys
from pathlib import Path

ALLOWED_EXACT = {
    ("ipoIdentity", "ingestedAt"),
}

AGE_SUPPLY_KEYS = {"classifier", "age", "depth", "duration", "supply"}
CLASSIFIER_KEYS = {"formation", "supply", "descriptiveDefinition", "episodeDefinition", "settings"}
AGE_KEYS = {"sessionsTonight", "listed", "firstSession", "lastSession", "reason"}
DEPTH_KEYS = {"depthPct", "high", "highDate", "low", "lowDate", "reason"}
DURATION_KEYS = {"contractingRunBars", "tightRunBars", "tightRunStart", "tightRunEnd",
                 "episodeAgeSessions", "reason"}
SUPPLY_KEYS = {"pass", "clause", "insideCount", "higherLow", "pullbackPct", "rangeSeq",
               "turnoverRatio", "pauseBars", "earlierBars", "recentRanges", "reason"}
CONTEXT_KEYS = {"issuePrice", "listingDayClose", "listingResponsePct",
                "priceHistoryBars", "priceHistoryFirst", "priceHistoryLast",
                "priceHistoryFirstClose", "priceHistoryLastClose"}


def _gunzip_b64(value: str) -> bytes:
    import base64
    import gzip
    return gzip.decompress(base64.b64decode(value))


def is_allowed(path: tuple, old, new) -> str | None:
    if path in ALLOWED_EXACT:
        return "volatile ingestion timestamp"
    if path == ("candleBuffer",) and isinstance(old, str) and isinstance(new, str) \
            and old.startswith("H4sI") and new.startswith("H4sI"):
        # gzip header carries the build wall-clock time; compare the payload itself.
        try:
            if _gunzip_b64(old) == _gunzip_b64(new):
                return "gzip container mtime only; decompressed candle content byte-identical"
        except Exception:
            return None
        return None
    if path and path[0] == "ipoIdentity" and path[-1] in ("fileAgeDays", "dateAgeDays"):
        return "source-age counter (file mtime derived)"
    # the node's own addition: an `ageSupply` block under each cohort row
    if len(path) >= 4 and path[0] == "ipoRadar" and path[1] == "cohort" and path[3] == "ageSupply":
        return "S-50 ageSupply block (added)"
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
            diffs.append((path, f"len {len(old)}", f"len {len(new)}", "length"))
            return
        for i, (a, b) in enumerate(zip(old, new)):
            walk(a, b, path + (str(i),), diffs)
    else:
        if old != new:
            diffs.append((path, old, new, "changed"))


def _is_agesupply_diff(d):
    return len(d[0]) >= 4 and d[0][0] == "ipoRadar" and d[0][1] == "cohort" and d[0][3] == "ageSupply"


def main() -> int:
    baseline_path, candidate_path = sys.argv[1], sys.argv[2]
    report_path = sys.argv[3] if len(sys.argv) > 3 else None
    baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    candidate = json.loads(Path(candidate_path).read_text(encoding="utf-8"))
    diffs = []
    walk(baseline, candidate, (), diffs)

    as_adds = [d for d in diffs if _is_agesupply_diff(d)]
    other = [d for d in diffs if not _is_agesupply_diff(d)]

    allowed = []
    unexpected = []
    for path, old, new, kind in other:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:120], "new": repr(new)[:120]})

    # sanity: the ageSupply block must only be ADDED, with the declared key set
    as_keys_ok = True
    as_bad = []
    blocks_added = 0
    for row in candidate["ipoRadar"]["cohort"]:
        got = row.get("ageSupply")
        if got is None:
            as_keys_ok = False
            as_bad.append({"symbol": row.get("symbol"), "issue": "ageSupply missing"})
            continue
        if set(got.keys()) != AGE_SUPPLY_KEYS:
            as_keys_ok = False
            as_bad.append({"symbol": row.get("symbol"), "keys": sorted(got.keys())})
            continue
        if set((got.get("classifier") or {}).keys()) != CLASSIFIER_KEYS \
                or set((got.get("age") or {}).keys()) != AGE_KEYS \
                or set((got.get("depth") or {}).keys()) != DEPTH_KEYS \
                or set((got.get("duration") or {}).keys()) != DURATION_KEYS \
                or set((got.get("supply") or {}).keys()) != SUPPLY_KEYS:
            as_keys_ok = False
            as_bad.append({"symbol": row.get("symbol"), "issue": "subblock key mismatch"})
    for d in as_adds:
        if d[3] == "added" and len(d[0]) == 4:
            blocks_added += 1
    removed_as = [d for d in as_adds if d[3] != "added"]

    # the S-49 context block must remain exactly what it was (both sides carry it)
    ctx_keys_ok = True
    ctx_bad = []
    for row in candidate["ipoRadar"]["cohort"]:
        got = set((row.get("context") or {}).keys())
        if got != CONTEXT_KEYS:
            ctx_keys_ok = False
            ctx_bad.append({"symbol": row.get("symbol"), "keys": sorted(got)})
    base_by_symbol = {row.get("symbol"): row for row in baseline["ipoRadar"]["cohort"]}
    ctx_equal = True
    for row in candidate["ipoRadar"]["cohort"]:
        base = base_by_symbol.get(row.get("symbol"))
        if base is None or (base.get("context") or {}) != (row.get("context") or {}):
            ctx_equal = False
            unexpected.append({"path": f"context:{row.get('symbol')}", "kind": "deep-diff",
                               "old": "baseline context", "new": "candidate context"})

    # desk-critical projections must be byte-equal
    projections = {
        "fresh": ("ipoRadar", "fresh"),
        "lanes": ("ipoRadar", "lanes"),
        "audit": ("ipoRadar", "audit"),
        "benchmark": ("ipoRadar", "benchmark"),
        "lifecycleDefinition": ("ipoRadar", "lifecycleDefinition"),
        "identity_excl_volatile": ("ipoIdentity",),
    }
    projection_report = {}
    for name, path in projections.items():
        old_val, new_val = baseline, candidate
        for key in path:
            old_val, new_val = old_val.get(key), new_val.get(key)
        if name == "identity_excl_volatile":
            old_val = json.loads(json.dumps(old_val))
            new_val = json.loads(json.dumps(new_val))
            for val in (old_val, new_val):
                val.pop("ingestedAt", None)
                for counter in ("fileAgeDays", "dateAgeDays"):
                    val.get("counts", {}).pop(counter, None)
        equal = old_val == new_val
        projection_report[name] = equal
        if not equal:
            unexpected.append({"path": f"projection:{name}", "kind": "deep-diff",
                               "old": "<projection>", "new": "<projection>"})

    # cohort rows must be equal except for the added ageSupply key
    # (the baseline already carries the S-49 context blocks)
    cohort_old = [dict(row) for row in baseline["ipoRadar"]["cohort"]]
    cohort_new = [{k: v for k, v in row.items() if k != "ageSupply"} for row in candidate["ipoRadar"]["cohort"]]
    cohort_equal = cohort_old == cohort_new
    projection_report["cohort_minus_agesupply"] = cohort_equal
    if not cohort_equal:
        unexpected.append({"path": "projection:cohort_minus_agesupply", "kind": "deep-diff"})

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "ageSupplyBlocksAdded": blocks_added,
        "ageSupplyKeysOk": as_keys_ok,
        "ageSupplyBad": as_bad[:20],
        "ageSupplyNeverRemoved": not removed_as,
        "contextKeysOk": ctx_keys_ok,
        "contextBad": ctx_bad[:20],
        "contextEqualBothSides": ctx_equal,
        "allowedOtherDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "projectionsEqual": projection_report,
        "topLevelKeysEqual": sorted(baseline.keys()) == sorted(candidate.keys()),
        "verdict": "PASS" if (not unexpected and as_keys_ok and not removed_as
                              and ctx_keys_ok and ctx_equal) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("ageSupplyBlocksAdded", "ageSupplyKeysOk", "ageSupplyNeverRemoved",
                       "contextKeysOk", "contextEqualBothSides", "verdict",
                       "topLevelKeysEqual")}, indent=1))
    print("allowed other diffs:", json.dumps(allowed))
    if unexpected:
        print("UNEXPECTED DIFFS:")
        print(json.dumps(unexpected, indent=1)[:4000])
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote", report_path)
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
