#!/usr/bin/env python
"""S-25 acceptance fixtures (stdlib + project stack, no pytest).

  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s25_track_refresh.py

Covers, against the REAL refreshed artifacts and the staging builds:
  (a) frozen input sha256 unchanged;
  (b) the isolated refresh is BYTE-IDENTICAL to the canonical track-record
      files (fresh rebuild of the current corpus, pinned generated_at) - the
      core "refresh resolves nothing / census already current" proof;
  (c) refreshed-document census: 137 days, tiers 8/3/126, 113,866 entries,
      8 published days, 3 reconstructed days with their day-level counts,
      corpus coverage (every snapshot parquet carried; 2026-09-28 carried as a
      publication-only day), filter record, zero-entry days, gaps;
  (d) v1 document constants of the refreshed census + v1 == v1_view(full);
  (e) packed wrapper: self-consistency (sha/gz/raw recomputed), decoded
      projections, sample dual-route rows vs the full doc, v1 entry bytes;
  (f) staging artifact: embedded payload - session, trackRecord (== v1 file),
      trackRecordGz (== wrapper blob string), callScore (reconstructed from
      design/data/call_scores.jsonl's last line, formatting identical to
      build_theme_matrix), outcomes; first/second build record-block parity;
      independent known-day counts;
  (g) call-scorecard census disclosure: 6 lines / 4 distinct pairs / 3
      duplicates of 09-25->09-28; the last pair 10-01->10-02 reproduces from
      the byte-identical 01-Oct bhavcopy (02-Oct was a market holiday - no
      market data exists for it); the documented nightly step today SKIPS (no
      prior artifact for prev_session 2026-09-30); four genuine forward pairs
      (09-16->17, 09-18->21, 09-21->22, 09-28->29) were never scored and stay
      unknown (no backfill);
  (h) drift report cross-reference when present.

Exit 0 = all gates pass. Writes views/audit/s25/fixture_report.json.
Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
"""
from __future__ import annotations

import base64
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import build_track_record as btr  # noqa: E402
import score_calls as sc  # noqa: E402

OUT = ROOT / "views" / "audit" / "s25"
OUT.mkdir(parents=True, exist_ok=True)

FROZEN_CSV = ROOT.parent / "data" / "bhavcopy" / "sec_bhavdata_full_02102026.csv"
FROZEN_SHA = "A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336"
REFRESH = OUT / "refresh"
V1_CANON = ROOT / "design" / "data" / "track_record.json"
FULL_CANON = ROOT / "design" / "data" / "track_record_full.json"
GZ_CANON = ROOT / "design" / "data" / "track_record_gz.json"
STAGING_FIRST = ROOT / "views" / "staging" / "s25_track_refresh_first_20261004_hermes_sub01.html"
STAGING = ROOT / "views" / "staging" / "s25_track_refresh_20261004_hermes_sub01.html"
CANON_ARTIFACT = ROOT / "market_map_2026-10-01.html"

FAILED, CHECKED, NOTES = [], 0, []


def check(name: str, cond: bool, detail: str = "") -> None:
    global CHECKED
    CHECKED += 1
    print(("[PASS] " if cond else "[FAIL] ") + name + (f"  [{detail}]" if detail else ""))
    if not cond:
        FAILED.append(name)


def note(name: str, detail: str = "") -> None:
    NOTES.append(name)
    print(f"[NOTE] {name}" + (f"  [{detail}]" if detail else ""))


def sha256_file(p: Path) -> str:
    d = hashlib.sha256()
    with p.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            d.update(block)
    return d.hexdigest().upper()


def near(a, b, tol=1e-12) -> bool:
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol


report: dict = {"checks": [], "notes": []}


def main() -> int:
    print(f"[S-25 fixtures] python {sys.version.split()[0]} | repo {ROOT}")

    # ---------------------------------------------------------------- (a) input
    check("frozen input csv sha256 == A59EF1... (unchanged)",
          FROZEN_CSV.is_file() and sha256_file(FROZEN_CSV) == FROZEN_SHA,
          sha256_file(FROZEN_CSV)[:16] if FROZEN_CSV.is_file() else "missing")

    # ------------------------------------------------- (b) refresh byte parity
    refresh_files = {
        "track_record.json": (REFRESH / "track_record.json", V1_CANON),
        "track_record_full.json": (REFRESH / "track_record_full.json", FULL_CANON),
        "track_record_gz.json": (REFRESH / "track_record_gz.json", GZ_CANON),
    }
    for name, (ref, canon) in refresh_files.items():
        check(f"refresh {name}: exists and byte-identical to canonical (sha256)",
              ref.is_file() and canon.is_file() and sha256_file(ref) == sha256_file(canon),
              f"{(sha256_file(ref)[:16] if ref.is_file() else 'missing')} vs "
              f"{(sha256_file(canon)[:16] if canon.is_file() else 'missing')}")

    v1 = json.loads(V1_CANON.read_text(encoding="utf-8"))
    full = json.loads(FULL_CANON.read_text(encoding="utf-8"))
    wrapper = json.loads(GZ_CANON.read_text(encoding="utf-8"))
    hist = full["history"]

    check("v1 == v1_view(full) (the published slice is exactly the full doc's slice)",
          btr.v1_view(full) == v1)

    # ---------------------------------------------------------- (c) census
    counts = hist["counts"]
    check("census: 137 days carried (136 snapshot parquets + 2026-09-28 publication-only)",
          counts["days"] == 137 and len(hist["days"]) == 137,
          f"days={counts['days']}")
    check("census: tiers published=8 / reconstructed-validated=3 / snapshot=126",
          counts["by_tier"] == {btr.TIER_PUBLISHED: 8, btr.TIER_RECON_VALIDATED: 3,
                                btr.TIER_SNAPSHOT: 126},
          json.dumps(counts["by_tier"]))
    check("census: entries 113,866 = published 1,659 + recon 798 + snapshot 111,409",
          counts["entries"] == 113866
          and counts["entries_by_tier"] == {btr.TIER_PUBLISHED: 1659,
                                            btr.TIER_RECON_VALIDATED: 798,
                                            btr.TIER_SNAPSHOT: 111409},
          json.dumps(counts["entries_by_tier"]))
    check("census: declared entries == rows actually carried",
          counts["entries"] == sum(len(d["entries"]) for d in hist["days"]))
    check("census: filter record declares the full-history scope",
          hist["filter"]["non_published_sessions_available"] == 129
          and hist["filter"]["non_published_sessions_selected"] == 129
          and hist["filter"]["limit"] is None and hist["filter"]["from_date"] is None
          and hist["filter"]["to_date"] is None,
          json.dumps(hist["filter"]))
    check("census: session_end 2026-10-01; oldest 2026-03-09; generated_at pinned",
          full["session_end"] == "2026-10-01" and hist["days"][0]["d"] == "2026-03-09"
          and hist["days"][-1]["d"] == "2026-10-01"
          and full["generated_at"] == "2026-10-03T13:29:50Z",
          f"{full['session_end']} {full['generated_at']}")

    # corpus coverage: every parquet stem carried; exactly one extra carried day
    stems = {p.stem for p in (ROOT / "history" / "snapshots").glob("*.parquet")}
    day_dates = {d["d"] for d in hist["days"]}
    check("coverage: every history/snapshots parquet stem appears in the record",
          stems <= day_dates, f"missing={sorted(stems - day_dates)}")
    check("coverage: the only carried day without a parquet is 2026-09-28 (publication-only)",
          sorted(day_dates - stems) == ["2026-09-28"], str(sorted(day_dates - stems)))
    check("coverage: days sorted oldest -> newest, every tier valid",
          [d["d"] for d in hist["days"]] == sorted(day_dates)
          and all(d["tier"] in btr.TIERS for d in hist["days"]))
    check("coverage: 2026-10-01 is carried as PUBLISHED (v1), not as a snapshot day",
          next(d for d in hist["days"] if d["d"] == "2026-10-01")["tier"] == btr.TIER_PUBLISHED
          and next(d for d in hist["days"] if d["d"] == "2026-10-01")["entry_format"] == btr.ENTRY_FORMAT_V1)

    recon = {d["d"]: d for d in hist["days"] if d["tier"] == btr.TIER_RECON_VALIDATED}
    check("recon days: 2026-09-17 (447) / 2026-09-24 (0) / 2026-09-29 (351), variant ladder_only",
          {k: v["n_entries"] for k, v in recon.items()}
          == {"2026-09-17": 447, "2026-09-24": 0, "2026-09-29": 351}
          and all(v["variant"] == "ladder_only" for v in recon.values()),
          json.dumps({k: v["n_entries"] for k, v in recon.items()}))
    check("zero-entry days: the 12 carried days with no setups are declared",
          counts["zero_entry_days"] == ["2026-03-09", "2026-03-10", "2026-03-11",
                                        "2026-03-12", "2026-03-13", "2026-03-16",
                                        "2026-03-17", "2026-03-18", "2026-03-19",
                                        "2026-03-20", "2026-03-23", "2026-09-24"],
          str(len(counts["zero_entry_days"])) + " days")

    # ------------------------------------------------------------- (d) v1 doc
    check("v1: 8 published days with n_entries [397,113,221,211,229,210,155,123]",
          [d["n_entries"] for d in v1["source_files"]] == [397, 113, 221, 211, 229, 210, 155, 123],
          str([d["n_entries"] for d in v1["source_files"]]))
    check("v1: published totals 1,659 entries; h1=1535, h3=1534",
          v1["aggregates"]["overall"]["entries"] == 1659
          and v1["aggregates"]["overall"]["horizons"]["1"]["n"] == 1535
          and v1["aggregates"]["overall"]["horizons"]["3"]["n"] == 1534,
          json.dumps({k: v["n"] for k, v in v1["aggregates"]["overall"]["horizons"].items()}))
    check("v1: gaps disclose every session without a published artifact",
          [g["d"] for g in v1["gaps"]] == ["2026-09-17", "2026-09-24", "2026-09-29", "2026-09-30"],
          str([g["d"] for g in v1["gaps"]]))
    check("v1: reconstructed_days carry their validation match rates verbatim",
          v1["reconstruction_validation"].get("chosen_variant") == "ladder_only"
          and v1["reconstruction_validation"].get("variant_match_rates", {}).get("ladder_only") == 0.859,
          json.dumps(v1["reconstruction_validation"])[:180])

    # ------------------------------------------------------------- (e) pack
    blob = wrapper["blob"]
    gz = base64.b64decode(blob)
    raw = gzip.decompress(gz)
    check("pack: wrapper evidence numbers recompute (gz/raw bytes + sha256)",
          wrapper["gz_bytes"] == len(gz) and wrapper["raw_bytes"] == len(raw)
          and wrapper["gz_sha256"] == hashlib.sha256(gz).hexdigest()
          and wrapper["raw_sha256"] == hashlib.sha256(raw).hexdigest(),
          f"gz={wrapper['gz_bytes']} raw={wrapper['raw_bytes']}")
    decoded = btr.decode_pack(blob)
    check("pack: decoded blob - 137 days, tiers 8/3/126, 113,866 entries, 2,896 symbols",
          len(decoded["days"]) == 137
          and decoded["tiers"] == {btr.TIER_PUBLISHED: 8, btr.TIER_RECON_VALIDATED: 3,
                                   btr.TIER_SNAPSHOT: 126}
          and decoded["counts"]["entries"] == 113866
          and decoded["counts"]["symbols"] == 2896,
          json.dumps(decoded["counts"])[:160])
    check("pack: basis flag fired on real rows (861 flagged, 0 unobserved)",
          decoded["counts"]["basis_flagged_rows"] == 861
          and decoded["counts"]["basis_unobserved_rows"] == 0,
          f"flagged={decoded['counts']['basis_flagged_rows']}")
    rep = btr.compare_packed_published(v1, decoded, full_doc=full, verbose=False)
    check("pack: published-day regression gate 0 mismatches vs v1; 11 v1 days byte-equal",
          rep["mismatches"] == [] and len(rep["entry_bytes"]) == 11
          and all(v.get("equal") for v in rep["entry_bytes"].values()),
          f"mismatches={len(rep['mismatches'])} days={len(rep['entry_bytes'])}")
    # sample dual-route: 3 SNAPSHOT days x every row, same field rules as the suite
    n_h = len(btr.HORIZONS)
    hist_by_day = {d["d"]: d for d in hist["days"]}
    snap_with_rows = [d["d"] for d in hist["days"]
                      if d["tier"] == btr.TIER_SNAPSHOT and d["entries"]]
    sample_days = [snap_with_rows[0], snap_with_rows[len(snap_with_rows) // 2], snap_with_rows[-1]]
    mism, rows_checked = 0, 0
    for day in decoded["days"]:
        if day["d"] not in sample_days:
            continue
        src = hist_by_day[day["d"]]["entries"]
        if len(src) != len(day["entries"]):
            mism += 1
            continue
        for a, b in zip(src, day["entries"]):
            rows_checked += 1
            mfe = [v for v in a[4 + n_h:4 + 2 * n_h] if v is not None]
            mae = [v for v in a[4 + 2 * n_h:4 + 3 * n_h] if v is not None]
            if (decoded["symbols"][b[0]] != a[0] or b[1] != a[1] or b[2] != a[3]
                    or b[3:3 + n_h] != a[4:4 + n_h]
                    or b[9] != (max(mfe) if mfe else None)
                    or b[10] != (min(mae) if mae else None)
                    or b[11] != a[4 + 3 * n_h + n_h - 1] or b[12] not in (0, 1)):
                mism += 1
    check("pack: sample dual-route over 3 snapshot days (all their rows) - 0 mismatches",
          mism == 0 and rows_checked > 0,
          f"days={sample_days} rows={rows_checked} mismatches={mism}")

    # ------------------------------------------------------- (f) staging artifact
    check("staging artifact (second build) exists", STAGING.is_file(),
          f"{STAGING.stat().st_size if STAGING.is_file() else 'missing'} bytes")
    if STAGING.is_file():
        payload = btr.read_payload(STAGING)
        check("staging payload: session 2026-10-01",
              payload.get("session") == "2026-10-01", str(payload.get("session")))
        check("staging payload: trackRecord == the canonical v1 file (dict equality)",
              payload.get("trackRecord") == v1)
        check("staging payload: trackRecordGz == the canonical wrapper's blob string",
              payload.get("trackRecordGz") == blob,
              f"chars={len(payload.get('trackRecordGz') or '')}")
        embedded = btr.decode_pack(payload.get("trackRecordGz") or "")
        check("staging payload: embedded blob decodes to the same 137-day document as the refresh",
              embedded == decoded)
        # callScore reconstructed from the log's last line, same formatting as the build
        rec = json.loads([l for l in (ROOT / "design" / "data" / "call_scores.jsonl")
                          .read_text(encoding="utf-8").splitlines() if l.strip()][-1])
        liq, uni, fill = rec["liquid"], rec["universe"], rec["triggeredFill"]

        def _pct(v):
            return round(v * 100.0, 2)
        want_line = (f"Yesterday's plans: {_pct(liq['median']):+.2f}% median vs market "
                     f"{_pct(uni['median']):+.2f}% · breakouts bought at the trigger: "
                     f"{_pct(fill['median']):+.2f}% median ({fill['above']:.0f}% closed above entry)")
        check("staging payload: callScore == reconstructed from call_scores.jsonl's last line",
              payload.get("callScore") == {"prev": rec["prev"], "planSession": rec["session"],
                                           "line": want_line},
              json.dumps(payload.get("callScore")))
        check("staging payload: outcomes block present and not insufficient",
              isinstance(payload.get("outcomes"), dict)
              and payload["outcomes"].get("insufficient") is False)
        # independent known-day counts (handoff item 4)
        d1001 = next(d for d in hist["days"] if d["d"] == "2026-10-01")
        v1_day = next(d for d in v1["source_files"] if d["d"] == "2026-10-01")
        check("known-day counts: 2026-10-01 history entries == v1 source_files n_entries (123)",
              len(d1001["entries"]) == v1_day["n_entries"] == 123,
              f"{len(d1001['entries'])} vs {v1_day['n_entries']}")
        check("known-day counts: 2026-09-29 (recon) 351 and 2026-09-17 (recon) 447",
              recon["2026-09-29"]["n_entries"] == 351 and recon["2026-09-17"]["n_entries"] == 447)
        check("known-day counts: 2026-09-24 (recon, empty pool) is a carried zero-entry day",
              recon["2026-09-24"]["n_entries"] == 0)

        # first/second build parity on the record blocks
        if STAGING_FIRST.is_file():
            p1 = btr.read_payload(STAGING_FIRST)
            check("first/second build parity: trackRecord / trackRecordGz / callScore equal",
                  p1.get("trackRecord") == payload.get("trackRecord")
                  and p1.get("trackRecordGz") == payload.get("trackRecordGz")
                  and p1.get("callScore") == payload.get("callScore"))
        else:
            check("first build artifact present for parity", False, "missing")

        # canonical artifact (accepted 2026-10-01) embeds the same record blocks
        canon = btr.read_payload(CANON_ARTIFACT)
        check("canonical market_map_2026-10-01.html embeds the same trackRecordGz blob",
              canon.get("trackRecordGz") == blob and canon.get("trackRecord") == v1)

    # ----------------------------------------- (g) call-scorecard census disclosure
    log_path = ROOT / "design" / "data" / "call_scores.jsonl"
    lines = [l for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    recs = [json.loads(l) for l in lines]
    pairs = [(r["prev"], r["session"]) for r in recs]
    distinct = sorted(set(pairs))
    check("call census: 6 log lines / 4 distinct prev->session pairs",
          len(recs) == 6 and len(distinct) == 4, f"lines={len(recs)} pairs={distinct}")
    check("call census: 3 duplicate lines for 09-25->09-28 (append-only re-runs)",
          pairs.count(("2026-09-25", "2026-09-28")) == 3)
    check("call census: scored pairs are the expected four",
          distinct == [("2026-09-22", "2026-09-23"), ("2026-09-23", "2026-09-24"),
                       ("2026-09-25", "2026-09-28"), ("2026-10-01", "2026-10-02")],
          str(distinct))
    check("call census: the last line is 10-01 -> 10-02 (the build reads the last line)",
          pairs[-1] == ("2026-10-01", "2026-10-02"))

    # 02-Oct: no market data exists (Gandhi Jayanti - market closed; no bhavcopy
    # with DATE1 02-Oct; the 02102026 file is byte-identical to the 01-Oct file)
    f0110 = ROOT.parent / "data" / "bhavcopy" / "sec_bhavdata_full_01102026.csv"
    f0210 = ROOT.parent / "data" / "bhavcopy" / "sec_bhavdata_full_02102026.csv"
    check("02-Oct holiday: 02102026 file is byte-identical to the 01-Oct file",
          f0110.is_file() and f0210.is_file() and sha256_file(f0110) == sha256_file(f0210),
          sha256_file(f0210)[:16] if f0210.is_file() else "missing")
    with f0210.open(encoding="utf-8", errors="replace") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        first = next(rd, [])
    check("02-Oct holiday: the file's own DATE1 is 01-Oct-2026 (no 02-Oct session exists)",
          len(first) > 2 and first[2].strip() == "01-Oct-2026", str(first[2] if len(first) > 2 else "?"))
    check("02-Oct holiday: no market_map_2026-10-02.html artifact exists",
          not (ROOT / "market_map_2026-10-02.html").exists())

    # the logged numbers REPRODUCE from the named inputs (the 01-Oct artifact rows
    # vs the byte-identical file the scorer consumed under the 02-Oct name)
    prev_rows = sc.load_payload_rows("2026-10-01")
    bhav = sc.load_bhav("2026-10-02")
    out = sc.score(prev_rows, bhav)
    check("call census: the 10-01->10-02 line reproduces exactly from its inputs "
          "(so its numbers ARE the 01-Oct session measured on the calls' own day)",
          near(out["liquid"]["median"], liq["median"]) and near(out["universe"]["median"], uni["median"])
          and near(out["triggeredFill"]["median"], fill["median"])
          and near(out["triggeredFill"]["above"], fill["above"], 1e-9),
          f"liquid {out['liquid']['median']:.6f} vs {liq['median']:.6f}; "
          f"fill {out['triggeredFill']['median']:.6f} vs {fill['median']:.6f}")

    # documented nightly step today: prev session for 2026-10-01 is 2026-09-30;
    # no prior artifact -> step skips (recorded, not hidden)
    check("documented step: no market_map_2026-09-30.html for prev_session 2026-09-30 "
          "-> the nightly score_calls step skips today",
          not (ROOT / "market_map_2026-09-30.html").exists()
          and (ROOT.parent / "data" / "bhavcopy" / "sec_bhavdata_full_30092026.csv").is_file())

    # genuine forward pairs that were never scored: inputs exist, stay unknown
    unscored = [("2026-09-16", "2026-09-17"), ("2026-09-18", "2026-09-21"),
                ("2026-09-21", "2026-09-22"), ("2026-09-28", "2026-09-29")]
    avail = []
    for prev, nxt in unscored:
        art = ROOT / f"market_map_{prev}.html"
        y, m, d = nxt.split("-")
        bhavp = ROOT.parent / "data" / "bhavcopy" / f"sec_bhavdata_full_{d}{m}{y}.csv"
        avail.append({"pair": f"{prev}->{nxt}", "artifact": art.is_file(), "bhavcopy": bhavp.is_file(),
                      "scored": (prev, nxt) in pairs})
    check("unscored genuine pairs: all 4 have artifact + bhavcopy and remain UNSCORED (unknown, no backfill)",
          all(a["artifact"] and a["bhavcopy"] and not a["scored"] for a in avail),
          json.dumps(avail))

    # --------------------------------------------------- (h) drift cross-ref
    drift = OUT / "drift_report.json"
    if drift.is_file():
        d = json.loads(drift.read_text(encoding="utf-8"))
        check("drift report: refresh-invariant, no unclassified failures, no expected values edited",
              d.get("refreshInvariant") is True and d.get("unclassifiedFailures") == []
              and d.get("expectedValuesEdited") is False,
              f"suite {d.get('suite', {}).get('passed')}/{d.get('suite', {}).get('total')}")
    else:
        note("drift report absent - run tools/s25_track_drift_diag.py first for the cross-ref")

    print(f"\nRECEIPT: {CHECKED - len(FAILED)} passed, {len(FAILED)} failed")
    if NOTES:
        print("NOTES: " + "; ".join(NOTES))
    if FAILED:
        print("FAILED: " + "; ".join(FAILED))
    report.update({"passed": CHECKED - len(FAILED), "total": CHECKED, "failed": FAILED, "notes": NOTES})
    (OUT / "fixture_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("wrote views/audit/s25/fixture_report.json")
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
