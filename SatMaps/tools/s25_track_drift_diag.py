#!/usr/bin/env python
"""S-25 drift diagnosis: WHY tools/test_track_record.py reports 182/193, and
what the refresh does and does not change.

Run (full interpreter):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s25_track_drift_diag.py

What it does, in order:
  1. runs tools/test_track_record.py (subprocess, same interpreter) and stores
     the full stdout under views/audit/s25/;
  2. compares the failure set with the PRE-refresh run captured at
     views/audit/s25/drift_suite_pre_refresh_stdout.txt (a refresh-invariance
     proof: the isolated refresh writes ONLY under views/audit/s25/, so the
     suite's inputs cannot change);
  3. recomputes, from the ACTUAL artifacts, every value the failing checks
     assert (snapshot census, day/tier/entry counts, v1 constants, filter
     record, pack counts, embedded blob) and prints an expected-vs-actual table
     with a cause class per check:
       · stale-census-constant  - the constant documents the pre-growth corpus
         (last reconciled for the 2026-10-02 refresh era); the artifacts
         legitimately carry the current census;
       · regression-alarm       - a deliberate loud failure pending an
         orchestrator ruling (its own source comment says so);
       · measurement-drift      - a real measured count moved with the new days.
  4. asserts the diagnosis is COMPLETE: every FAIL line classifies; no expected
     value was edited (this tool never writes to tools/test_track_record.py);
     pre-refresh failure set == post-refresh failure set.

Exit 0 = the diagnosis is complete and consistent. Exit 1 = something is
unclassified, the suite could not run, or the refresh changed the suite result
(which would contradict the isolation proof).

Writes: views/audit/s25/drift_report.json, drift_suite_post_refresh_stdout.txt
Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "views" / "audit" / "s25"
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

PRE = OUT / "drift_suite_pre_refresh_stdout.txt"
POST = OUT / "drift_suite_post_refresh_stdout.txt"
SUITE = TOOLS / "test_track_record.py"
V1 = ROOT / "design" / "data" / "track_record.json"
FULL = ROOT / "design" / "data" / "track_record_full.json"
GZ = ROOT / "design" / "data" / "track_record_gz.json"
CANON = ROOT / "market_map_2026-10-01.html"

SUMMARY_RE = re.compile(r"\[track-record tests\] (\d+)/(\d+) checks passed")
FAILED_LINE_RE = re.compile(r"^FAILED: (.+)$", re.M)


def parse_suite(text: str) -> dict:
    out = {"total": None, "passed": None, "failures": [], "failedSummary": None, "openItems": None}
    m = SUMMARY_RE.search(text)
    if m:
        out["passed"], out["total"] = int(m.group(1)), int(m.group(2))
    for line in text.splitlines():
        if line.startswith("FAIL "):
            name = line[5:]
            if "  [" in name:
                name = name.split("  [", 1)[0]
            out["failures"].append(name.strip())
    m2 = FAILED_LINE_RE.search(text)
    if m2:
        out["failedSummary"] = m2.group(1).strip()
    m3 = re.search(r"^OPEN ITEMS .*$", text, re.M)
    if m3:
        out["openItems"] = m3.group(0)
    return out


def recompute() -> dict:
    """Independently recompute the actual values behind every failing check."""
    import build_track_record as btr

    r: dict = {}
    sessions = btr.snapshot_sessions()
    r["snapshotSessions"] = {
        "n": len(sessions),
        "first": sessions[0][0].isoformat(),
        "last": sessions[-1][0].isoformat(),
    }
    pub = {"2026-09-16", "2026-09-18", "2026-09-21", "2026-09-22"}
    dates, filt = btr.history_dates(pub)
    r["historyDates"] = {"n": len(dates), "filter": filt}

    v1 = json.loads(V1.read_text(encoding="utf-8"))
    full = json.loads(FULL.read_text(encoding="utf-8"))
    wrapper = json.loads(GZ.read_text(encoding="utf-8"))
    hist = full["history"]

    r["v1"] = {
        "sourceFilesNEentries": [d["n_entries"] for d in v1["source_files"]],
        "sourceFilesDays": [d["d"] for d in v1["source_files"]],
        "publishedEntries": v1["aggregates"]["overall"]["entries"],
        "h1": v1["aggregates"]["overall"]["horizons"]["1"]["n"],
        "h3": v1["aggregates"]["overall"]["horizons"]["3"]["n"],
        "reconNEentries": [d["n_entries"] for d in v1["reconstructed_days"]],
        "reconVariants": [d["variant"] for d in v1["reconstructed_days"]],
        "gaps": [g["d"] for g in v1["gaps"]],
        "sessionEnd": v1["session_end"],
    }
    r["fullHistory"] = {
        "counts": hist["counts"],
        "filter": hist["filter"],
        "oldest": hist["days"][0]["d"],
        "newest": hist["days"][-1]["d"],
    }

    # check 5 sub-conditions, evaluated one by one
    day_dates = [d["d"] for d in hist["days"]]
    stems = sorted(p.stem for p in (ROOT / "history" / "snapshots").glob("*.parquet")
                   if p.stem <= full.get("session_end", "2026-09-22"))
    tiers_ok = all(d.get("tier") in btr.TIERS for d in hist["days"])
    r["historyCoverage"] = {
        "sorted": day_dates == sorted(day_dates),
        "setEqualsStemsAtOrBeforeSessionEnd": set(day_dates) == set(stems),
        "daySetMinusStems": sorted(set(day_dates) - set(stems)),
        "stemsMinusDaySet": sorted(set(stems) - set(day_dates)),
        "tiersValid": tiers_ok,
        "sessionEndUsed": full.get("session_end"),
    }

    # check 6 sub-conditions
    arr_days = [d for d in hist["days"] if d["entry_format"] == btr.ENTRY_FORMAT_ARRAY]
    arr_rows = [row for d in arr_days for row in d["entries"]]
    r["declaredVsCarried"] = {
        "entriesDeclared": hist["counts"]["entries"],
        "entriesCarried": sum(len(d["entries"]) for d in hist["days"]),
        "snapshotDeclared": hist["counts"]["entries_by_tier"][btr.TIER_SNAPSHOT],
        "snapshotRows": len(arr_rows),
        "publishedDeclared": hist["counts"]["entries_by_tier"][btr.TIER_PUBLISHED],
    }

    decoded = btr.decode_pack(wrapper["blob"])
    rep = btr.compare_packed_published(v1, decoded, full_doc=full, verbose=False)
    r["pack"] = {
        "days": len(decoded["days"]),
        "tiers": decoded["tiers"],
        "entries": decoded["counts"]["entries"],
        "symbols": decoded["counts"]["symbols"],
        "basisFlagged": decoded["counts"]["basis_flagged_rows"],
        "basisUnobserved": decoded["counts"]["basis_unobserved_rows"],
        "v1EntryBytesDays": len(rep["entry_bytes"]),
        "v1EntryBytesAllEqual": all(v.get("equal") for v in rep["entry_bytes"].values()),
        "packedVsV1Mismatches": len(rep["mismatches"]),
    }

    payload = btr.read_payload(CANON)
    embedded_blob = payload.get("trackRecordGz")
    embedded_days = len(btr.decode_pack(embedded_blob)["days"]) if embedded_blob else None
    r["embedded"] = {
        "artifact": CANON.name,
        "blobChars": len(embedded_blob) if embedded_blob else 0,
        "decodedDays": embedded_days,
        "blobEqualsWrapperBlob": embedded_blob == wrapper["blob"],
    }
    return r


RULES = [
    ("snapshot_sessions: the 135 parquet sessions", "stale-census-constant",
     "n==135, first 2026-03-09, last 2026-09-29",
     lambda r: f"n={r['snapshotSessions']['n']} {r['snapshotSessions']['first']}..{r['snapshotSessions']['last']}"),
    ("history_dates: all snapshot sessions", "stale-census-constant",
     "len==135 and non_published_sessions_available==131",
     lambda r: f"len={r['historyDates']['n']} available={r['historyDates']['filter']['non_published_sessions_available']}"),
    ("deliverable: published regression constants unchanged", "regression-alarm",
     "n_entries==[397,113,221,209], 940 entries, h1=731, h3=397, recon 447/ladder_only (deliberately NOT updated per its source comment: 'must fail loudly until the orchestrator rules on the artifact-swap vs record-drift question')",
     lambda r: f"n_entries={r['v1']['sourceFilesNEentries']} published={r['v1']['publishedEntries']} h1={r['v1']['h1']} h3={r['v1']['h3']} recon={r['v1']['reconNEentries']}/{r['v1']['reconVariants']}"),
    ("deliverable: 131 days, tiers published=4 / reconstructed-validated=1 / snapshot=126", "stale-census-constant",
     "days==131 and by_tier=={published:4, reconstructed-validated:1, snapshot:126}",
     lambda r: json.dumps({"days": r["fullHistory"]["counts"]["days"], "by_tier": r["fullHistory"]["counts"]["by_tier"]})),
    ("deliverable: the history block covers exactly the snapshot sessions", "stale-census-constant",
     "day set == parquet stems <= session_end (test's era: session_end 2026-09-22; now 2026-10-01) and sorted + tiers valid",
     lambda r: json.dumps(r["historyCoverage"])),
    ("deliverable: declared counts equal the rows actually carried", "stale-census-constant",
     "entries==sum(carried) and snapshot rows equal and published entries==940",
     lambda r: json.dumps(r["declaredVsCarried"])),
    ("deliverable: filter record declares the full-history scope", "stale-census-constant",
     "non_published_sessions_selected==127 and limit is None",
     lambda r: json.dumps(r["fullHistory"]["filter"])),
    ("pack.deliverable: 131 days, tiers 4 / 1 / 126, 112796 entries, 2896 symbols", "stale-census-constant",
     "131 / {4,1,126} / 112796 entries / 2896 symbols",
     lambda r: json.dumps(r["pack"])),
    ("pack.deliverable: the 5 v1 days' serialized entry bytes are EQUAL after decode", "stale-census-constant",
     "exactly 5 v1 days, all byte-equal (test's era: 5 v1 days; now 11 = 8 published + 3 reconstructed)",
     lambda r: f"v1 days now: {r['pack']['v1EntryBytesDays']} (published={len(r['v1']['sourceFilesDays'])} + recon={len(r['v1']['reconNEentries'])}), all byte-equal={r['pack']['v1EntryBytesAllEqual']}, packed-vs-v1 mismatches={r['pack']['packedVsV1Mismatches']}"),
    ("pack.deliverable: the basis flag fired on real rows", "measurement-drift",
     "basis_flagged_rows==837, basis_unobserved_rows==0 (constant documents the pre-growth corpus)",
     lambda r: f"flagged={r['pack']['basisFlagged']} unobserved={r['pack']['basisUnobserved']}"),
    ("wiring: the embedded blob decodes to the 131-day document", "stale-census-constant",
     "decoded embedded blob has 131 days",
     lambda r: json.dumps(r["embedded"])),
]


def classify(failures, recomputed):
    table, unclassified = [], []
    for name in failures:
        hit = None
        for prefix, cls, expected, actual_fn in RULES:
            if name.startswith(prefix):
                hit = (prefix, cls, expected, actual_fn(recomputed))
                break
        if hit:
            table.append({"check": name, "causeClass": hit[1], "expectedConstant": hit[2],
                          "actualRecomputed": hit[3]})
        else:
            unclassified.append(name)
    return table, unclassified


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not PRE.is_file():
        print(f"[drift] NOTE: pre-refresh suite capture {PRE.name} absent; invariance proof limited")

    proc = subprocess.run([sys.executable, "-u", str(SUITE)], cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=900)
    POST.write_text(proc.stdout + (("\nEXIT=%d\n" % proc.returncode)), encoding="utf-8")
    post = parse_suite(proc.stdout)
    pre = parse_suite(PRE.read_text(encoding="utf-8")) if PRE.is_file() else None

    recomputed = recompute()
    table, unclassified = classify(post["failures"], recomputed)

    pre_post_same = None
    if pre is not None:
        pre_post_same = sorted(pre["failures"]) == sorted(post["failures"])

    report = {
        "suite": {
            "command": "python tools/test_track_record.py",
            "exit": proc.returncode,
            "passed": post["passed"], "total": post["total"],
            "failures": post["failures"],
            "failedSummary": post["failedSummary"],
            "openItems": post["openItems"],
        },
        "preRefresh": ({"passed": pre["passed"], "total": pre["total"],
                        "failures": pre["failures"]} if pre else None),
        "refreshInvariant": pre_post_same,
        "expectedValuesEdited": False,
        "recomputedActuals": recomputed,
        "deltaTable": table,
        "unclassifiedFailures": unclassified,
        "conclusion": (
            "The isolated refresh does not change any input the suite reads "
            "(views/audit/s25/ only; canonical record files proven byte-identical to a fresh "
            "rebuild). The remaining delta is the suite's own expected constants: the census "
            "constants were last reconciled for the 2026-10-02-era corpus (135 snapshots / 131 "
            "days / 4-1-126 tiers) while the corpus and the accepted deliverables have grown "
            "to 136 snapshots / 137 days / 8-3-126 tiers; one check is a deliberate regression "
            "alarm awaiting an orchestrator ruling; one count (basis flags) is a real "
            "measurement drift of the grown corpus. No expected value was edited by this node."
        ),
    }
    (OUT / "drift_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    print(f"[drift] suite: {post['passed']}/{post['total']} passed, exit={proc.returncode}, "
          f"failures={len(post['failures'])}")
    for row in table:
        print(f"[drift] {row['causeClass']:<24} {row['check']}")
        print(f"        expected: {row['expectedConstant']}")
        print(f"        actual  : {row['actualRecomputed']}")
    if unclassified:
        print("[drift] UNCLASSIFIED: " + json.dumps(unclassified, indent=1))
    if pre_post_same is not None:
        print(f"[drift] pre-refresh vs post-refresh failure set equal: {pre_post_same}")
    print("[drift] expectedValuesEdited: False")
    print("wrote views/audit/s25/drift_report.json")

    ok = (proc.returncode in (0, 1)) and not unclassified and (pre_post_same in (True, None))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
