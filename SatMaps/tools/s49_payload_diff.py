"""S-49 payload conservation diff: baseline vs candidate staging payloads.

Classifies every leaf difference between the two extracted payload JSONs. The
only allowed differences are the S-49 additions (ipoRadar cohort `context`
blocks) and known volatile identity metadata (ingestion timestamp / source-age
counters). Any other difference fails with the exact path.

Usage: py -3.14 tools/s49_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s49-ipo-context-20261004-hermes02
"""
import json
import sys
from pathlib import Path

ALLOWED_EXACT = {
    ("ipoIdentity", "ingestedAt"),
}
ALLOWED_PREFIX_NEW = [
    # the node's own addition: a `context` block under each cohort row
    ("ipoRadar", "cohort"),
]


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
    # newly added context blocks: old side is _MISSING_, new is a dict
    if len(path) == 4 and path[0] == "ipoRadar" and path[1] == "cohort" and path[3] == "context":
        return "S-49 context block (added)"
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


def main() -> int:
    baseline_path, candidate_path = sys.argv[1], sys.argv[2]
    report_path = sys.argv[3] if len(sys.argv) > 3 else None
    baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    candidate = json.loads(Path(candidate_path).read_text(encoding="utf-8"))
    diffs = []
    walk(baseline, candidate, (), diffs)

    # collapse the per-row context additions into a single summary
    def _is_ctx_add(d):
        return (len(d[0]) == 4 and d[0][0] == "ipoRadar" and d[0][1] == "cohort"
                and d[0][3] == "context")
    context_adds = [d for d in diffs if _is_ctx_add(d)]
    other = [d for d in diffs if not _is_ctx_add(d)]

    allowed = []
    unexpected = []
    for path, old, new, kind in other:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:120], "new": repr(new)[:120]})

    # sanity: the context block must only be ADDED, and its subkeys are the
    # declared set; verify on the candidate side directly
    ctx_keys_ok = True
    ctx_bad = []
    expected_ctx_keys = {"issuePrice", "listingDayClose", "listingResponsePct",
                         "priceHistoryBars", "priceHistoryFirst", "priceHistoryLast",
                         "priceHistoryFirstClose", "priceHistoryLastClose"}
    for row in candidate["ipoRadar"]["cohort"]:
        got = set((row.get("context") or {}).keys())
        if got != expected_ctx_keys:
            ctx_keys_ok = False
            ctx_bad.append({"symbol": row.get("symbol"), "keys": sorted(got)})
    removed_ctx = [d for d in context_adds if d[2] == "<missing>" or d[3] != "added"]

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

    # cohort rows must be equal except for the added context key
    cohort_old = [{k: v for k, v in row.items() if k != "context"} for row in baseline["ipoRadar"]["cohort"]]
    cohort_new = [{k: v for k, v in row.items() if k != "context"} for row in candidate["ipoRadar"]["cohort"]]
    cohort_equal = cohort_old == cohort_new
    projection_report["cohort_minus_context"] = cohort_equal
    if not cohort_equal:
        unexpected.append({"path": "projection:cohort_minus_context", "kind": "deep-diff"})

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "contextBlocksAdded": len(context_adds),
        "contextKeysOk": ctx_keys_ok,
        "contextNeverRemoved": not removed_ctx,
        "allowedOtherDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "projectionsEqual": projection_report,
        "topLevelKeysEqual": sorted(baseline.keys()) == sorted(candidate.keys()),
        "verdict": "PASS" if (not unexpected and ctx_keys_ok and not removed_ctx) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("contextBlocksAdded", "contextKeysOk", "contextNeverRemoved",
                       "verdict", "topLevelKeysEqual")}, indent=1))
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
