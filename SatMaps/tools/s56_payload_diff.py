"""S-56 payload conservation diff: accepted S-55 candidate vs the S-56 candidate.

The only permitted differences are:
  · additions under epBoard/followThrough (the documented S-56 addition);
  · the known volatiles (candleBuffer gzip container mtime, ipoIdentity
    ingestion/age counters).
Everything else - including the whole S-55 epBoard subtree - must be equal, the
rank/plan projection is compared field-by-field per symbol, and the S-56
follow-through counts are recomputed from the register's own records.

Usage: py -3.14 tools/s56_payload_diff.py <s55_payload.json> <s56_payload.json> [report.json]
Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01
"""
import base64
import gzip
import json
import sys
from pathlib import Path

ALLOWED_EXACT = {
    ("ipoIdentity", "ingestedAt"),
    ("ipoIdentity", "fileAgeDays"),
    ("ipoIdentity", "dateAgeDays"),
}

RANK_PLAN_FIELDS = ("planFamily", "planPivot", "planStop", "planTarget", "targetSource",
                    "overheadR", "rrShortfall", "targetFlag", "patternName", "qScore",
                    "qCoverage", "confidence", "fz", "stage", "lc", "epEvent", "ipoBase")

FT_STATE_NAMES = ("candidate", "first_response", "delayed_response", "follow_through",
                  "pullback", "constructive_reset", "severe_failure")


def _gunzip_b64(value: str) -> bytes:
    return gzip.decompress(base64.b64decode(value))


def is_allowed(path: tuple, old, new) -> str | None:
    if path[:2] == ("epBoard", "followThrough"):
        return "S-56 follow-through subtree (documented addition)"
    if path in ALLOWED_EXACT:
        return "volatile ingestion/age counter"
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


def _ft_recount(ft: dict) -> dict:
    episodes = ft.get("episodes") or []
    unmeasured = ft.get("unmeasured") or []
    states = {name: 0 for name in FT_STATE_NAMES}
    repeated = 0
    path_entries = 0
    response = {"immediate": 0, "delayed": 0, "not_yet": 0, "not_evaluated": 0}
    for u in unmeasured:
        states["candidate"] += 1
    for record in episodes:
        states[record.get("state")] += 1
        path_entries += len(record.get("path") or [])
        response[record.get("episodeOutcome", {}).get("responseTiming")] += 1
        if record.get("repeatedEpisode"):
            repeated += 1
    return {
        "records": len(episodes) + len(unmeasured),
        "episodes": len(episodes),
        "unmeasured": len(unmeasured),
        "states": states,
        "entryOutcomes": {"not_evaluated": len(episodes) + len(unmeasured)},
        "repeated": repeated,
        "firstEpisodes": len(episodes) + len(unmeasured) - repeated,
        "pathEntries": path_entries,
        "responseTiming": response,
    }


def main() -> int:
    baseline_path, candidate_path = sys.argv[1], sys.argv[2]
    report_path = sys.argv[3] if len(sys.argv) > 3 else None
    baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    candidate = json.loads(Path(candidate_path).read_text(encoding="utf-8"))
    diffs = []
    walk(baseline, candidate, (), diffs)

    allowed, unexpected = [], []
    for path, old, new, kind in diffs:
        verdict = is_allowed(path, old, new)
        if verdict:
            allowed.append({"path": "/".join(path), "kind": kind, "verdict": verdict})
        else:
            unexpected.append({"path": "/".join(path), "kind": kind,
                               "old": repr(old)[:140], "new": repr(new)[:140]})

    # ---- the S-56 addition: present, ok, internally reconciled -----------------
    ft = (candidate.get("epBoard") or {}).get("followThrough")
    ft_present = isinstance(ft, dict)
    ft_status = (ft or {}).get("status")
    ft_recount = _ft_recount(ft or {})
    declared = (ft or {}).get("counts") or {}
    ft_counts_match = all(declared.get(k) == v for k, v in ft_recount.items() if k != "states")
    ft_states_match = all(declared.get("states", {}).get(name) == v
                          for name, v in ft_recount["states"].items())
    ft_partition = (ft_recount["episodes"] + ft_recount["unmeasured"] == ft_recount["records"]
                    and sum(ft_recount["states"].values()) == ft_recount["records"])
    ft_labels = set()
    for record in (ft or {}).get("episodes") or []:
        ft_labels.add(record.get("entryOutcome", {}).get("label"))
        ft_labels.add(record.get("episodeOutcome", {}).get("label"))
    ft_labels_distinct = ("not_evaluated" in ft_labels
                          and not (set(FT_STATE_NAMES) & {"not_evaluated"})
                          and all(
        (r.get("entryOutcome", {}).get("label") == "not_evaluated"
         and r.get("episodeOutcome", {}).get("label") == r.get("state"))
        for r in (ft or {}).get("episodes") or [])
                          and all(
        (u.get("entryOutcome", {}).get("label") == "not_evaluated"
         and u.get("episodeOutcome", {}).get("label") == "candidate")
        for u in (ft or {}).get("unmeasured") or []))
    if not (ft_present and ft_status == "ok" and ft_counts_match and ft_states_match
            and ft_partition and ft_labels_distinct):
        unexpected.append({"path": "projection:followThrough", "kind": "verdict",
                           "old": "<none>",
                           "new": f"present={ft_present} status={ft_status} "
                                  f"countsMatch={ft_counts_match} statesMatch={ft_states_match} "
                                  f"partition={ft_partition} labelsDistinct={ft_labels_distinct}"})

    # ---- the S-55 board itself still reconciles --------------------------------
    ep = candidate.get("epBoard") or {}
    ep_events = ep.get("events") or []
    ep_recount = {
        "events": len(ep_events),
        "candidates": sum(1 for e in ep_events if e.get("state") == "candidate"),
        "priceConfirmed": sum(1 for e in ep_events if e.get("state") == "price_confirmed"),
        "distinctEventIds": len({e.get("eventId") for e in ep_events}),
    }
    ep_declared = ep.get("counts") or {}
    ep_ok = (ep.get("status") == "ok" and ep_recount["distinctEventIds"] == ep_recount["events"]
             and ep_recount["candidates"] + ep_recount["priceConfirmed"] == ep_recount["events"]
             and all(ep_declared.get(k) == v for k, v in ep_recount.items()))
    if not ep_ok:
        unexpected.append({"path": "projection:epBoard", "kind": "verdict",
                           "old": "<none>", "new": f"status={ep.get('status')} recount={ep_recount}"})

    # ---- rank/plan conservation, field-by-field per symbol ---------------------
    old_rows, new_rows = _rows_by_symbol(baseline), _rows_by_symbol(candidate)
    rank_plan_equal = old_rows == new_rows
    if not rank_plan_equal:
        bad = [sym for sym in sorted(set(old_rows) | set(new_rows))
               if old_rows.get(sym) != new_rows.get(sym)][:10]
        unexpected.append({"path": "projection:rank_plan_fields", "kind": "deep-diff",
                           "old": f"{len(old_rows)} symbols", "new": f"first differing: {bad}"})

    top_added = sorted(set(candidate) - set(baseline))
    top_removed = sorted(set(baseline) - set(candidate))
    if top_added or top_removed:
        unexpected.append({"path": "projection:topLevelKeys", "kind": "keys",
                           "old": top_removed, "new": top_added})

    report = {
        "baseline": Path(baseline_path).name,
        "candidate": Path(candidate_path).name,
        "followThroughPresent": ft_present,
        "followThroughStatus": ft_status,
        "followThroughCountsRecomputed": ft_recount,
        "followThroughCountsMatchDeclared": ft_counts_match,
        "followThroughStatesMatchDeclared": ft_states_match,
        "followThroughPartitionsReconcile": ft_partition,
        "followThroughLabelsDistinct": ft_labels_distinct,
        "epBoardStillReconciles": ep_ok,
        "rankPlanFieldsEqual": rank_plan_equal,
        "allowedDiffs": allowed[:40],
        "allowedDiffCount": len(allowed),
        "unexpectedDiffs": unexpected,
        "topLevelKeysAdded": top_added,
        "topLevelKeysRemoved": top_removed,
        "verdict": "PASS" if (not unexpected and ft_present and ft_status == "ok"
                              and ft_counts_match and ft_states_match and ft_partition
                              and ft_labels_distinct and ep_ok and rank_plan_equal
                              and not top_added and not top_removed) else "FAIL",
    }
    print(json.dumps({k: report[k] for k in
                      ("followThroughPresent", "followThroughStatus", "followThroughCountsMatchDeclared",
                       "followThroughStatesMatchDeclared", "followThroughPartitionsReconcile",
                       "followThroughLabelsDistinct", "epBoardStillReconciles", "rankPlanFieldsEqual",
                       "allowedDiffCount", "topLevelKeysAdded", "topLevelKeysRemoved", "verdict")}, indent=1))
    print("followThrough counts (recomputed from its own records):", json.dumps(ft_recount))
    if unexpected:
        print("UNEXPECTED DIFFS:")
        print(json.dumps(unexpected, indent=1)[:4000])
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote", report_path)
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
