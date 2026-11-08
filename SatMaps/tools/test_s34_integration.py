#!/usr/bin/env python3
"""S-34 integration acceptance tests. Stdlib only. Run: py -3.14 tools/test_s34_integration.py

Independence: expected numbers are hand-derived from the fixtures
(4 observations; per-symbol {KABRAEXTRU:2, TBZ:1, INDORAMA:1}; 600 s gap > 300 s stale rule
=> the KABRAEXTRU chain yields 2 first-above events + 1 stale gap; TBZ plan has null
invalidation => UNAVAILABLE). The harness compares module output against THOSE numbers,
not against itself.
"""
import glob
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "tools", "live_shortlist"))

FAILED = []


def check(name, fn):
    try:
        fn()
        print("PASS -", name)
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print("FAIL -", name, "->", repr(e))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def canonical_paths():
    maps = sorted(glob.glob(os.path.join(REPO, "market_map_2026-*.html")))
    paths = [maps[-1]] if maps else []
    paths.append(os.path.join(REPO, "design", "data", "track_record.json"))
    return [p for p in paths if os.path.exists(p)]


def run_into(tmp):
    import integration_replay
    return integration_replay.run(outdir=tmp)


def test_pipeline_and_independent_numbers():
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_into(tmp)
        # independent: 4 raw fixture observations
        assert rep["observation_count"] == 4, rep["observation_count"]
        # independent: KABRAEXTRU stream = 2 samples 600 s apart, both above trigger 500
        k = rep["per_symbol"]["KABRAEXTRU"]
        kinds = [e["kind"] for e in k["events"]]
        assert kinds.count("ABOVE_ON_FIRST_OBSERVATION") == 2, kinds
        # 600 s gap > 300 s stale rule -> one stale gap, chain broken, second above is a NEW first-above
        assert kinds.count("STALE_GAP") == 1, kinds
        assert k["state"] == "ABOVE_ON_FIRST_OBSERVATION", k["state"]
        # independent: TBZ invalidation null -> invalid plan -> UNAVAILABLE, nothing invented
        t = rep["per_symbol"]["TBZ"]
        assert t["state"] == "UNAVAILABLE", t
        assert t["suppressed"] and t["suppressed"][0]["reason"] == "invalid_frozen_plan", t
        # independent: INDORAMA has no frozen plan -> not evaluated
        assert rep["per_symbol"]["INDORAMA"]["state"] == "NOT_EVALUATED"


def test_idempotent_ledger():
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_into(tmp)
        assert rep["ledger"]["first_append_new"] == 3, rep["ledger"]  # 2 above + 1 stale gap
        assert rep["ledger"]["second_append_new"] == 0, rep["ledger"]
        lines = open(os.path.join(tmp, "events.jsonl"), encoding="utf-8").read().strip().splitlines()
        assert len(lines) == 3


def test_plan_payload_parity():
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_into(tmp)
        eod = json.load(open(os.path.join(REPO, "tools", "live_shortlist", "fixtures",
                                          "eod_payload_snippet.json"), encoding="utf-8"))
        doc = json.load(open(os.path.join(tmp, "live_shortlist_document.json"), encoding="utf-8"))
        assert doc["schema"] == "satmaps.live_shortlist.v1"
        assert len(doc["frozen"]) == len(eod) == 2
        for src, fro in zip(eod, doc["frozen"]):
            for field in ("symbol", "series", "setup_id", "setup_version", "plan_version",
                          "trigger", "invalidation"):
                assert fro[field] == src[field], (field, src, fro)
        assert len(doc["observations"]) == 4
        assert rep["document_schema"] == "satmaps.live_shortlist.v1"


def test_delivery_dry_run():
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_into(tmp)
        assert [d["decision"] for d in rep["delivery"]["decisions"]] == ["queued", "queued", "cooled", "queued"], rep["delivery"]["decisions"]
        lines = [json.loads(l) for l in open(os.path.join(tmp, "outbox.jsonl"), encoding="utf-8")
                 if l.strip()]
        assert len(lines) == 3, lines
        # invalidation (priority) flushes first
        assert lines[0]["text"].startswith("[KABRAEXTRU EQ] STOP_INVALIDATED"), lines[0]["text"][:80]
        for l in lines:
            assert l["decision"] == "would_send" and l["dry_run"] is True
            assert l["to_redacted"] == "(dry-run)"
            assert "exactly-once" in l["text"]
        assert rep["delivery"]["summary"]["sent"] >= 2


def test_canonical_eod_unchanged():
    paths = canonical_paths()
    assert paths, "no canonical artifacts found"
    before = {p: sha256_file(p) for p in paths}
    with tempfile.TemporaryDirectory() as tmp:
        run_into(tmp)
    after = {p: sha256_file(p) for p in paths}
    assert before == after, "integration run mutated canonical artifacts"


def test_evidence_files_exist():
    out = os.path.join(REPO, "views", "audit", "s34")
    for f in ("integration_receipt.txt", "integration_report.json", "live_shortlist_document.json",
              "events.jsonl", "outbox.jsonl"):
        assert os.path.exists(os.path.join(out, f)), f


TESTS = [
    ("pipeline + independent numbers", test_pipeline_and_independent_numbers),
    ("idempotent event ledger", test_idempotent_ledger),
    ("plan/payload parity + contract schema", test_plan_payload_parity),
    ("delivery dry-run (labeled, redacted, priority)", test_delivery_dry_run),
    ("canonical EOD artifacts unchanged", test_canonical_eod_unchanged),
    ("evidence files present", test_evidence_files_exist),
]


def main():
    print("S-34 integration tests -", len(TESTS), "cases")
    for name, fn in TESTS:
        check(name, fn)
    print("=" * 46)
    print("FAILED:", len(FAILED), "of", len(TESTS))
    for f in FAILED:
        print(" -", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
