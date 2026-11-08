#!/usr/bin/env python3
"""Append ONE S-61 work-log row to design/MODEL_WORK_LOG.jsonl (run once)."""
import hashlib
import json
import datetime as dt
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = "views/staging/s61_ipo_graphic_parity_20261004_hermes_sub01.html"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    row = {
        "id": "attr-satmaps-s61-ipo-graphic-parity-20261004-sub01",
        "model": "deepseek-v4.1-flash",
        "host_tool": "Hermes subagent (Nous Research)",
        "identity_basis": "host_verified",
        "identity_source": "Hermes runtime session header (subagent, 2026-10-04): Model: deepseek-v4.1-flash / Provider: opencode-go / Platform: subagent",
        "wave": "S-61 (G7): IPO Lab graphic parity — preview-parity scatter on the EXISTING IPO Lab + classifier, four view tabs, computed counts, detail readouts, S-60 plan graphic",
        "deliverable": (
            "S-61 IPO Lab graphic parity delivered by REUSING the existing IPO Lab and the frozen ipo-descriptive-v1.0 classifier (row.positionMap.state; build_theme_matrix.ipo_position_state untouched). "
            "(1) SCATTER (preview 22b): weekly-distance X / daily-distance Y display orientation (display-only flip; no boundary, formula, rank or plan change), the seven source-defined states as tinted regions with labels and computed counts inside the plot, one keyboard-selectable dot per measured name (role=button, tabindex roving, arrow-key movement between dots, Enter selects, Escape hides the tooltip), a hover/focus tooltip, the pinned aria-label/readout sentences, and the hatched null tray (count only, NOT EVALUATED; the preview's 134 equivalent is computed = cohort − measured). "
            "(2) FOUR VIEW TABS + IPO/EP switch (preview 22a–22d): 01 · Overview / 02 · Position map / 03 · Stock detail / 04 · Screener with role=tablist, aria-selected, roving tabindex and arrow/Home/End keys; the IPO/EP family switch jumps to the EP Lab section; the computed source banner and PROVISIONAL stamps (stale flag + provisional count from the payload, never constants). "
            "(3) OVERVIEW: computed ladder (saved cohort / on the map / not on the map / discovery window), state bars, mini-map, and the card board grouped by state with the accessible Scatter/List (Cards) toggle on the map. "
            "(4) DETAIL (preview 22c): source-backed five-day persistence strip, identifier glyphs (IPO present; earnings/liquidity as named needs), multi-clock momentum glyph computed from the saved closes (missing clocks named with their required close counts — nothing filled in), ATR-extension gauge (daily/weekly distance vs the saved range), listing-age bar vs the 60-session window from the row's own bar count, weekly-context rail with the setup-history graphic, and the S-60 shared plan graphic (window.SATMapsNeeded.planSpec/dataNeeded) driven by the row's own flags ('1 of 4 present', footer NOT EVALUATED; absent when an admitted plan carries every input). "
            "(5) SCREENER (preview 22d): the same position bands over the measured cohort, count reconciliation (default matches == the near-daily/within-weekly state count), the computed '<N> names not evaluated' data-needed graphic ('Not evaluated is not a zero-match result.'), full-precision boundaries, rounded table values. "
            "(6) COUNTS: every number on the surface is computed from the rows on screen (ladder, regions, rail, tray, board, screener, datasets); nothing is a constant; missing data is a named why + unlock, never blank/dash/zero."
        ),
        "role": "subagent build lane (S-61 IPO Lab graphic parity)",
        "scope": (
            "ui/js/lab.js (IPO Lab block rebuilt around the preview structure, classifier/model reused) + ui/css/lab.css (S-61 IPO parity styles) + tools/test_s61_ipo_graphic_parity.cjs (new fixtures) + tools/s61_cold_review.cjs (paired product/reference shots) + tools/s61_protection_check.py / tools/s61_protection_compare.py + pinned suites extended with explicit tab activation (tools/test_lab_ipo_cohort.cjs, tools/test_s49_ipo_context.cjs, tools/test_s50_ipo_age_supply.cjs, tools/root_s36_cold_review.cjs, tools/s49_cold_review.cjs, tools/s50_cold_review.cjs — assertions unchanged) + "
            "views/staging/s61_ipo_graphic_parity_20261004_hermes_sub01.html + views/audit/s61/ evidence + design/RECEIPT_S61_IPO_LAB_GRAPHIC_PARITY_2026-10-04.md + one worklog row. "
            "No graph edit, no spec_loop --record, no promotion, no canonical writes. Orchestrator 2026-10-04 remediation files re-read fresh and left untouched."
        ),
        "files": [
            "ui/js/lab.js", "ui/css/lab.css",
            "tools/test_s61_ipo_graphic_parity.cjs", "tools/s61_cold_review.cjs",
            "tools/s61_protection_check.py", "tools/s61_protection_compare.py",
            "tools/test_lab_ipo_cohort.cjs", "tools/test_s49_ipo_context.cjs", "tools/test_s50_ipo_age_supply.cjs",
            "tools/root_s36_cold_review.cjs", "tools/s49_cold_review.cjs", "tools/s50_cold_review.cjs",
            ARTIFACT,
            "design/RECEIPT_S61_IPO_LAB_GRAPHIC_PARITY_2026-10-04.md", "design/MODEL_WORK_LOG.jsonl",
        ],
        "status": "delivered",
        "verification_status": "verified_within_authorized_scope",
        "verification": (
            "node tools/test_s61_ipo_graphic_parity.cjs -> PASS (model + DOM fixtures: seven-state partition, boundary rows, coordinate projection, count reconciliation, tabs, scatter regions, keyboard dot selection, tooltip, tray, cards toggle, readouts, plan graphic present/absent, screener reconciliation); "
            "regressions green after the tab-structure update: test_lab_ipo_cohort, test_s49_ipo_context, test_s50_ipo_age_supply, test_s52_ipo_management, test_s53_ipo_casebook (consoles in views/audit/s61/); "
            "node tools/s61_cold_review.cjs <staging> -> checks PASS with true-viewport 1600/1280 shots incl. keyboard selection + tray + cards toggle + paired product/reference overview/map/detail/screener captures (s61_cold_review_report.json); "
            "cold reviews root_s36/s49/s50 re-run green on the artifact; "
            "protection before/after + compare OK (must_not_change moved: NONE; canonical market_map_2026-10-01.html byte-identical; history untouched)."
        ),
        "notes_limitations": (
            "The IPO Lab keeps its existing cohort filters, context/age-supply research cards and casebook section ABOVE/BELOW the four preview panels (the preview does not cover them; they stay visible as the section's research annex). "
            "The four view tabs replace the previous single-scroll IPO layout; the pinned suites (s36/s49/s50 + three cold reviews) were extended with explicit tab activation, every assertion unchanged. "
            "Fixture values are labeled fixtures only; nothing becomes product data; no provider/model admission, no live/calibrated claim, no promotion. "
            "S-61 stays RUNNING in the graph; recording/verify/promotion is the orchestrator's step."
        ),
        "completion_report": "design/RECEIPT_S61_IPO_LAB_GRAPHIC_PARITY_2026-10-04.md",
        "completion_report_section": "n/a (new receipt; sections 1-6)",
        "date": "2026-10-04",
        "node": "S-61",
        "summary": (
            "S-61 IPO Lab graphic parity: the existing IPO Lab + frozen classifier reused; weekly-X/daily-Y scatter with the seven source states as tinted regions and computed counts, keyboard dots + tooltip + null tray, four view tabs + IPO/EP switch + computed PROVISIONAL banner, accessible Cards toggle, detail readouts (persistence/identifiers/momentum/gauge/listing age) and the S-60 plan graphic; "
            "independent coordinate/count/partition/listing-age/null fixtures + cold review with paired same-viewport product/reference screenshots; staging build only; canonical untouched; no promotion."
        ),
        "artifacts": [
            "ui/js/lab.js (sha256 " + sha(REPO / "ui/js/lab.js") + ")",
            "ui/css/lab.css (sha256 " + sha(REPO / "ui/css/lab.css") + ")",
            "tools/test_s61_ipo_graphic_parity.cjs (sha256 " + sha(REPO / "tools/test_s61_ipo_graphic_parity.cjs") + ")",
            "tools/s61_cold_review.cjs (sha256 " + sha(REPO / "tools/s61_cold_review.cjs") + ")",
            "tools/s61_protection_check.py (sha256 " + sha(REPO / "tools/s61_protection_check.py") + ")",
            "tools/s61_protection_compare.py (sha256 " + sha(REPO / "tools/s61_protection_compare.py") + ")",
            "views/staging/s61_ipo_graphic_parity_20261004_hermes_sub01.html (sha256 " + sha(REPO / ARTIFACT) + "; " + str((REPO / ARTIFACT).stat().st_size) + " B)",
            "design/RECEIPT_S61_IPO_LAB_GRAPHIC_PARITY_2026-10-04.md (sha256 " + sha(REPO / "design/RECEIPT_S61_IPO_LAB_GRAPHIC_PARITY_2026-10-04.md") + ")",
            "views/audit/s61/ consoles + reports + protection JSONs + paired screenshots",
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
