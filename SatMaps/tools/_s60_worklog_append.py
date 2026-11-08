#!/usr/bin/env python3
"""Append ONE S-60 work-log row to design/MODEL_WORK_LOG.jsonl (run once)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s60-data-needed-graphic-20261004-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-04): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-60 (G7): shared Data needed graphic — ONE reusable component driven by actual present/missing/not-applicable flags + fixtures + cold desktop review",
        "deliverable": (
            "S-60 shared Data needed graphic delivered as ONE reusable product component. "
            "(1) COMPONENT: ui/js/needed.js — window.SATMapsNeeded.dataNeeded({title, inputs:[{name,state:'present|missing|na',why,unlock}], ghost:'riskbar|candles|timeline|table', footer, note?, compact?}) "
            "rendering the requirement bar (one segment per input: present ink / missing hatch / not-applicable muted outline; denominator excludes NA; count '1 of 4 present', 'none of N present' when zero, 'not applicable in this panel' when none apply, never '0 of 0'), "
            "the named missing input with why + unlock chips, the ghost chart with NO axis values stamped 'PLACEHOLDER · NO VALUES', and the footer stamp 'NOT EVALUATED' (Screener variant 'Scan not run'). "
            "Unknown is never zero and never 'no base'; the design copy rule 'Unknown does not mean no base.' is carried by the setup-history variant; internal IDs never enter visible text. "
            "MISSING EVIDENCE vs GATE-FAILED-WITH-MEASUREMENTS is an explicit contract: resolveState() returns 'data-needed' | 'gate-failed-with-measurements' | 'not-applicable' | 'ready', and dataNeeded() returns null when nothing is missing (never impersonates a missing-data state). "
            "Flag-driven spec builders: screenerSpec(preset) (reads the preset's own status/dataThrough/source/sourceChecked), planSpec(state), staleSourceSpec(src). "
            "(2) CSS: ui/css/newsprint_needed.css — family sm-needed*, ported from the approved preview design/previews/newsprint_needed.css on the shared newsprint tokens; every text tier >= 11px. "
            "(3) WIRING: build_theme_matrix.py appends the CSS after live_facet.css and inlines needed.js before every consumer; ui/js/screener.js renders the graphic in the Quant preset's disabled state from the preset's OWN flags (additive; the pinned S-38/S-39 honesty sentences stay). "
            "(4) FIXTURES: tools/s60_fixture_specs.json (11 cases: present/missing/NA/mixed/empty/all-missing/all-NA/present-only, stale-source, data-present gate failure, admitted-screener) + tools/test_s60_needed.cjs (208 checks: partition + count reconciliation per case and across cases, segment/row/chip counts, digit-free ghost text, no-zero/no-dash/no-internal-ID scans, no focusables) + tools/s60_fixture_shots.cjs (62 checks, 14 true-viewport shots incl. keyboard focus). "
            "(5) COLD REVIEW: tools/s60_cold_review.cjs on the staging artifact at 1600x1000 + 1280x800 — 29/29 checks, 5 true-viewport screenshots: graphic present with '1 of 4 present', footer 'Scan not run', keyboard Tab reaches the panel disclosure with visible focus and Enter opens it, min font 11px, contrast 5.69:1 / 18.42:1, 0 console/page errors, 0 remote requests; a LABELED admitted runtime fixture proves the graphic is absent when data is present. "
            "(6) STAGING: views/staging/s60_data_needed_20261004_hermes_sub01.html (41,648,954 B, sha 1a2bb3fe…; --no-history --no-persist, unique name, frozen input sha verified). "
            "(7) CONSERVATION: canonical market_map_2026-10-01.html byte-identical (61eee998…); protection compare OK (all must-not-change files unmoved, incl. the 2026-10-04 orchestrator remediation sources); history store untouched; no promotion, no graph edit, no spec_loop --record."
        ),
        "role": "subagent build lane (S-60 shared Data needed graphic)",
        "scope": (
            "ui/js/needed.js + ui/css/newsprint_needed.css (new) + build_theme_matrix.py (css append + js bundle) + ui/js/screener.js (disabled-state wiring) + tools/test_s60_needed.cjs + tools/s60_fixture_specs.json + tools/s60_fixture_shots.cjs + tools/s60_cold_review.cjs + tools/s60_protection_check.py + tools/s60_protection_compare.py + views/staging/s60_data_needed_20261004_hermes_sub01.html + views/audit/s60/ evidence + design/RECEIPT_S60_DATA_NEEDED_GRAPHIC_2026-10-04.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes, no token files. Orchestrator 2026-10-04 remediation files re-read fresh and left untouched."
        ),
        "files": [
            "ui/js/needed.js", "ui/css/newsprint_needed.css", "build_theme_matrix.py",
            "ui/js/screener.js", "tools/test_s60_needed.cjs", "tools/s60_fixture_specs.json",
            "tools/s60_fixture_shots.cjs", "tools/s60_cold_review.cjs",
            "tools/s60_protection_check.py", "tools/s60_protection_compare.py",
            "views/staging/s60_data_needed_20261004_hermes_sub01.html",
            "design/RECEIPT_S60_DATA_NEEDED_GRAPHIC_2026-10-04.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "node tools/test_s60_needed.cjs -> RECEIPT: 208 passed, 0 failed exit 0 (views/audit/s60/s60_fixtures_console_20261004.txt); "
            "node tools/s60_fixture_shots.cjs -> 62/62 checks PASS, 14 shots (s60_fixture_shots_report.json); "
            "node tools/s60_cold_review.cjs <staging> -> 29/29 checks PASS, 5 shots, 0 console errors, 0 page errors, 0 remote requests (s60_cold_review_report.json); "
            "regressions green: screener_surface 26/26, screener_results all PASS, screener_eval 12 checks, s38 admitted DOM 59 checks, levels 97/97, s47 sizing 17/17; "
            "protection before/after + compare OK (must_not_change moved: NONE; history untouched 367 files / 5,230,432,950 B). "
            "Pre-existing red recorded: tools/live_shortlist/test_live_facet.cjs (stale stub lacks setAttribute; loads only the untouched live_facet.js) — not a regression of this node."
        ),
        "notes_limitations": (
            "The Quant screener panel keeps its pinned S-38/S-39 honesty sentences alongside the graphic (additive in this node; replacement would break five pinned suites owned by recorded nodes — S-61 or an orchestrator re-baseline owns that pass). "
            "planSpec/staleSourceSpec and the riskbar/candles/timeline ghosts ship as the shared contract; the surfaces that will consume them are S-61/S-62/S-63/S-67/S-70 — only the Screener surface is wired here. "
            "Fixture values are labeled fixtures only; nothing becomes product data; no provider/model admission, no live/calibrated claim, no promotion. "
            "S-60 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S60_DATA_NEEDED_GRAPHIC_2026-10-04.md",
        "completion_report_section": "n/a (new receipt; sections 1-6)",
        "date": "2026-10-04",
        "node": "S-60",
        "summary": (
            "S-60 shared Data needed graphic: ONE reusable flag-driven component (requirement bar with NA-excluded denominator, named missing inputs with why/unlock, digit-free ghost chart stamped PLACEHOLDER · NO VALUES, footer NOT EVALUATED / 'Scan not run'), "
            "distinct from a data-present gate failure by an explicit resolveState contract; wired into the Quant screener's disabled state from its own preset flags; "
            "11 fixture cases + 208 harness checks + 62 browser checks + 29 cold-review checks with true-viewport screenshots; staging build sha 1a2bb3fe…; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/needed.js (sha256 " + sha(REPO / "ui/js/needed.js") + ")",
            "ui/css/newsprint_needed.css (sha256 " + sha(REPO / "ui/css/newsprint_needed.css") + ")",
            "ui/js/screener.js (sha256 " + sha(REPO / "ui/js/screener.js") + ")",
            "build_theme_matrix.py (sha256 " + sha(REPO / "build_theme_matrix.py") + ")",
            "tools/test_s60_needed.cjs (sha256 " + sha(REPO / "tools/test_s60_needed.cjs") + "; 208/208 PASS)",
            "tools/s60_fixture_specs.json (sha256 " + sha(REPO / "tools/s60_fixture_specs.json") + "; 11 cases)",
            "tools/s60_fixture_shots.cjs (sha256 " + sha(REPO / "tools/s60_fixture_shots.cjs") + "; 62/62 checks)",
            "tools/s60_cold_review.cjs (sha256 " + sha(REPO / "tools/s60_cold_review.cjs") + "; 29/29 checks)",
            "tools/s60_protection_check.py (sha256 " + sha(REPO / "tools/s60_protection_check.py") + ")",
            "tools/s60_protection_compare.py (sha256 " + sha(REPO / "tools/s60_protection_compare.py") + ")",
            "views/staging/s60_data_needed_20261004_hermes_sub01.html (sha256 " + sha(REPO / "views/staging/s60_data_needed_20261004_hermes_sub01.html") + "; 41,648,954 B)",
            "design/RECEIPT_S60_DATA_NEEDED_GRAPHIC_2026-10-04.md (sha256 " + sha(REPO / "design/RECEIPT_S60_DATA_NEEDED_GRAPHIC_2026-10-04.md") + ")",
            "views/audit/s60/ consoles + reports + protection JSONs + 19 screenshots + labeled fixture page",
        ],
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    p = REPO / "design" / "MODEL_WORK_LOG.jsonl"
    raw = p.read_text(encoding="utf-8")
    if raw and not raw.endswith("\n"):
        raw += "\n"
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("appended row id:", row["id"])
    last = p.read_text(encoding="utf-8").strip().splitlines()[-1]
    r2 = json.loads(last)
    print("last row parses OK | id:", r2["id"], "| node:", r2["node"],
          "| total lines:", len(p.read_text(encoding="utf-8").splitlines()))


if __name__ == "__main__":
    main()
