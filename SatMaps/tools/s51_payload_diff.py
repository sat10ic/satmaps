"""S-51 payload conservation diff: S-50 baseline vs S-51 candidate staging payloads.

S-51 changes only the client-side setup-explanation registry and its drawer
rendering. The payload must therefore be byte-identical except for known
volatiles: the candleBuffer gzip container mtime, ipoIdentity.ingestedAt and
the mtime-derived fileAgeDays/dateAgeDays counters. Every other difference —
including any added or removed key anywhere — fails with the exact path.

Usage: py -3.14 tools/s51_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
"""
import json
import sys
from pathlib import Path

ALLOWED_EXACT = {
    ("ipoIdentity", "ingestedAt"),
}

CONSERVED_PATHS = [
    "rows",
    "themes",
    "themeRanks",
    "themePositionMap",
    "returnBenchmarks",
    "journal",
    "callScore",
    "outcomes",
    "trackRecord",
    "lab",
    "breadth",
    "regime",
    "ipoRadar",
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

    allowed = []
    unexpected = []
    for path, old, new, kind in diffs:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:140], "new": repr(new)[:140]})

    # desk-critical projections must be deep-equal
    projections = {}
    for key in CONSERVED_PATHS:
        equal = baseline.get(key) == candidate.get(key)
        projections[key] = equal
        if not equal and not any(u["path"].startswith(key) for u in unexpected):
            unexpected.append({"path": "projection:" + key, "kind": "deep-diff",
                               "old": "<baseline>", "new": "<candidate>"})

    identity_old = json.loads(json.dumps(baseline.get("ipoIdentity")))
    identity_new = json.loads(json.dumps(candidate.get("ipoIdentity")))
    for val in (identity_old, identity_new):
        val.pop("ingestedAt", None)
    projections["identity_excl_volatile"] = identity_old == identity_new

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "totalLeafDiffs": len(diffs),
        "allowedOtherDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "addedKeys": sum(1 for d in diffs if d[3] == "added"),
        "removedKeys": sum(1 for d in diffs if d[3] == "removed"),
        "projectionsEqual": projections,
        "topLevelKeysEqual": sorted(baseline.keys()) == sorted(candidate.keys()),
        "verdict": "PASS" if (not unexpected and baseline.keys() == candidate.keys()) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("totalLeafDiffs", "addedKeys", "removedKeys",
                       "topLevelKeysEqual", "verdict")}, indent=1))
    print("allowed other diffs:", json.dumps(allowed))
    print("projections equal:", json.dumps(projections))
    if unexpected:
        print("UNEXPECTED DIFFS:")
        print(json.dumps(unexpected, indent=1)[:4000])
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote", report_path)
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
