"""S-52 payload conservation diff: the accepted S-51 payload vs the S-52 candidate.

S-52 changes only the client-side setup-explanation registry (a new
management/exit block) and its drawer rendering. It adds NO payload key, NO
row field and NO rank/plan value: the payload must be byte-identical except
for known volatiles (candleBuffer gzip container mtime, ipoIdentity
ingestedAt and the mtime-derived fileAgeDays/dateAgeDays counters). Every
other difference — including any added or removed key anywhere, and any
change to the rank/plan projection — fails with the exact path.

This is the node's "independent numeric conservation/refusal" gate: the
client-side copy may not smuggle a number, a level or a default into the
payload.

Usage: py -3.14 tools/s51_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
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



RANK_PLAN_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "targetSource",
                    "overheadR", "rrShortfall", "targetFlag", "patternName", "qScore",
                    "qCoverage", "confidence", "fz", "stage", "lc", "epEvent", "ipoBase",
                    "setups", "px", "baseHi", "baseLo", "adtvCr", "circuit", "circuitBand",
                    "hazards", "isT2T", "listedSessions", "epCatalyst")


def _rows_by_symbol(payload: dict) -> dict:
    block = payload.get("rows") or {}
    cols, data = block.get("cols") or [], block.get("data") or []
    idx = {name: i for i, name in enumerate(cols)}
    out = {}
    for row in data:
        sym = row[idx["s"]] if "s" in idx else None
        if sym is None:
            continue
        out[sym] = {field: row[idx[field]] for field in RANK_PLAN_FIELDS if field in idx}
    return out


def _numbers(payload: dict) -> dict:
    """Every numeric leaf in the payload, keyed by path, for a count-conservation check."""
    found = {}

    def walk(node, path):
        if isinstance(node, dict):
            for key in sorted(node):
                walk(node[key], path + [str(key)])
        elif isinstance(node, (list, tuple)):
            for i, item in enumerate(node):
                walk(item, path + [str(i)])
        elif isinstance(node, bool):
            return
        elif isinstance(node, (int, float)):
            found["/".join(path)] = node

    walk(payload, [])
    return found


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

    # ---- numeric conservation: the multiset of numeric leaves must be equal ----
    old_nums, new_nums = _numbers(baseline), _numbers(candidate)
    old_only = sorted(set(old_nums) - set(new_nums))
    new_only = sorted(set(new_nums) - set(old_nums))
    changed_vals = sorted(p for p in set(old_nums) & set(new_nums) if old_nums[p] != new_nums[p])
    numbers_equal = not (old_only or new_only or changed_vals)
    if not numbers_equal:
        unexpected.append({"path": "projection:numeric_leaves", "kind": "deep-diff",
                           "old": {"missing": old_only[:10], "changed": changed_vals[:10]},
                           "new": {"added": new_only[:10]}})

    # ---- rank/plan/measure projection, field-by-field per symbol ---------------
    old_rows, new_rows = _rows_by_symbol(baseline), _rows_by_symbol(candidate)
    rank_plan_equal = old_rows == new_rows
    if not rank_plan_equal:
        bad = [sym for sym in sorted(set(old_rows) | set(new_rows))
               if old_rows.get(sym) != new_rows.get(sym)][:10]
        unexpected.append({"path": "projection:rank_plan_fields", "kind": "deep-diff",
                           "old": "%d symbols" % len(old_rows), "new": "first differing: %s" % bad})

    # ---- row column set must not grow or shrink -------------------------------
    old_cols = (baseline.get("rows") or {}).get("cols") or []
    new_cols = (candidate.get("rows") or {}).get("cols") or []
    cols_added = sorted(set(new_cols) - set(old_cols))
    cols_removed = sorted(set(old_cols) - set(new_cols))
    if cols_added or cols_removed:
        unexpected.append({"path": "projection:rows_cols", "kind": "keys",
                           "old": cols_removed, "new": cols_added})

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "totalLeafDiffs": len(diffs),
        "allowedOtherDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "addedKeys": sum(1 for d in diffs if d[3] == "added"),
        "removedKeys": sum(1 for d in diffs if d[3] == "removed"),
        "projectionsEqual": projections,
        "numericLeavesEqual": numbers_equal,
        "numericLeafCount": {"baseline": len(old_nums), "candidate": len(new_nums)},
        "numericLeafPathsAdded": new_only[:10],
        "numericLeafPathsRemoved": old_only[:10],
        "numericLeafPathsChanged": changed_vals[:10],
        "rankPlanFieldsEqual": rank_plan_equal,
        "rowColsAdded": cols_added,
        "rowColsRemoved": cols_removed,
        "rowColCount": {"baseline": len(old_cols), "candidate": len(new_cols)},
        "topLevelKeysEqual": sorted(baseline.keys()) == sorted(candidate.keys()),
        "verdict": "PASS" if (not unexpected and baseline.keys() == candidate.keys()
                              and numbers_equal and rank_plan_equal) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("totalLeafDiffs", "addedKeys", "removedKeys",
                       "topLevelKeysEqual", "numericLeavesEqual", "numericLeafCount",
                       "rankPlanFieldsEqual", "rowColCount", "verdict")}, indent=1))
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
