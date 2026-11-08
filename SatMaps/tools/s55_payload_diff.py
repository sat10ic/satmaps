"""S-55 payload conservation diff: accepted S-51 baseline vs the S-55 candidate.

S-55 adds ONE payload key (`epBoard`); every other value must be byte-equal to
the accepted S-51 candidate payload except the known volatiles (candleBuffer
gzip container mtime, ipoIdentity.ingestedAt, mtime-derived age counters). The
rank/plan projection is compared field-by-field per symbol, the epBoard counts
are recomputed from its own events, and any other difference fails with the
exact path.

Usage: py -3.14 tools/s55_payload_diff.py <baseline.json> <candidate.json> [report.json]
Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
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
    "fzZone",
    "s1",
    "rrg",
    "baseRate",
    "intraday",
]

RANK_PLAN_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "targetSource",
                    "overheadR", "rrShortfall", "targetFlag", "patternName", "qScore",
                    "qCoverage", "confidence", "fz", "stage", "lc", "epEvent", "ipoBase")


def _gunzip_b64(value: str) -> bytes:
    import base64
    import gzip
    return gzip.decompress(base64.b64decode(value))


def is_allowed(path: tuple, old, new) -> str | None:
    if path == ("epBoard",):
        return "S-55 epBoard register (added)"
    if path and path[0] == "epBoard":
        return "S-55 epBoard subtree (added)"
    if path in ALLOWED_EXACT:
        return "volatile ingestion timestamp"
    if path == ("candleBuffer",) and isinstance(old, str) and isinstance(new, str) \
            and old.startswith("H4sI") and new.startswith("H4sI"):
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


def _ep_counts_recomputed(ep: dict) -> dict:
    events = ep.get("events") or []
    return {
        "events": len(events),
        "earnings": sum(1 for e in events if e.get("cause") == "earnings"),
        "nonEarnings": sum(1 for e in events if e.get("cause") == "non-earnings"),
        "candidates": sum(1 for e in events if e.get("state") == "candidate"),
        "priceConfirmed": sum(1 for e in events if e.get("state") == "price_confirmed"),
        "reverse": sum(1 for e in events if (e.get("flags") or {}).get("reverse")),
        "delayed": sum(1 for e in events if (e.get("flags") or {}).get("delayed")),
        "ipoLinked": sum(1 for e in events if (e.get("flags") or {}).get("ipo")),
        "flagged": sum(1 for e in events if e.get("flagged")),
        "distinctEventIds": len({e.get("eventId") for e in events}),
        "stocks": len({e.get("symbol") for e in events}),
    }


def main() -> int:
    baseline_path, candidate_path = sys.argv[1], sys.argv[2]
    report_path = sys.argv[3] if len(sys.argv) > 3 else None
    baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    candidate = json.loads(Path(candidate_path).read_text(encoding="utf-8"))
    diffs = []
    walk(baseline, candidate, (), diffs)

    ep_diffs = [d for d in diffs if d[0] and d[0][0] == "epBoard"]
    other = [d for d in diffs if not (d[0] and d[0][0] == "epBoard")]

    allowed, unexpected = [], []
    for path, old, new, kind in other:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:120], "new": repr(new)[:120]})

    # ---- the S-55 addition itself: present, ok, and internally reconciled ------
    ep = candidate.get("epBoard")
    ep_present = isinstance(ep, dict)
    ep_status = (ep or {}).get("status")
    ep_recount = _ep_counts_recomputed(ep or {})
    declared = (ep or {}).get("counts") or {}
    ep_counts_match = all(declared.get(k) == v for k, v in ep_recount.items())
    ep_ids_unique = ep_recount["distinctEventIds"] == ep_recount["events"]
    ep_partition = (ep_recount["earnings"] + ep_recount["nonEarnings"] == ep_recount["events"]
                    and ep_recount["candidates"] + ep_recount["priceConfirmed"] == ep_recount["events"])
    if not (ep_present and ep_status == "ok" and ep_counts_match and ep_ids_unique and ep_partition):
        unexpected.append({"path": "projection:epBoard", "kind": "verdict",
                           "old": "<none>", "new": f"present={ep_present} status={ep_status} "
                                                  f"countsMatch={ep_counts_match} "
                                                  f"uniqueIds={ep_ids_unique} partition={ep_partition}"})

    # ---- conserved top-level projections must be equal -------------------------
    projection_report = {}
    for name in CONSERVED_PATHS:
        old_val, new_val = baseline.get(name), candidate.get(name)
        if name == "intraday" and old_val is None and new_val is None:
            equal = True
        else:
            equal = old_val == new_val
        projection_report[name] = equal
        if not equal:
            unexpected.append({"path": f"projection:{name}", "kind": "deep-diff",
                               "old": "<baseline>", "new": "<candidate>"})

    # ---- rank/plan conservation, field-by-field per symbol ---------------------
    old_rows, new_rows = _rows_by_symbol(baseline), _rows_by_symbol(candidate)
    rank_plan_equal = old_rows == new_rows
    projection_report["rank_plan_fields"] = rank_plan_equal
    if not rank_plan_equal:
        bad = []
        for sym in sorted(set(old_rows) | set(new_rows)):
            if old_rows.get(sym) != new_rows.get(sym):
                bad.append(sym)
                if len(bad) >= 10:
                    break
        unexpected.append({"path": "projection:rank_plan_fields", "kind": "deep-diff",
                           "old": f"{len(old_rows)} symbols", "new": f"first differing: {bad}"})

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "epBoardPresent": ep_present,
        "epBoardStatus": ep_status,
        "epBoardCountsRecomputed": ep_recount,
        "epBoardCountsMatchDeclared": ep_counts_match,
        "epBoardIdsUnique": ep_ids_unique,
        "epBoardPartitionsReconcile": ep_partition,
        "epBoardDiffCount": len(ep_diffs),
        "allowedOtherDiffs": allowed,
        "unexpectedDiffs": unexpected,
        "projectionsEqual": projection_report,
        "topLevelKeysAdded": sorted(set(candidate) - set(baseline)),
        "topLevelKeysRemoved": sorted(set(baseline) - set(candidate)),
        "verdict": "PASS" if (not unexpected and ep_present and ep_status == "ok"
                              and ep_counts_match and ep_ids_unique and ep_partition
                              and sorted(set(candidate) - set(baseline)) == ["epBoard"]) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("epBoardPresent", "epBoardStatus", "epBoardCountsMatchDeclared",
                       "epBoardIdsUnique", "epBoardPartitionsReconcile",
                       "topLevelKeysAdded", "topLevelKeysRemoved", "verdict")}, indent=1))
    print("epBoard counts (recomputed from its own events):", json.dumps(ep_recount))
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
