"""Append one SatMaps wave record to design/MODEL_WORK_LOG.jsonl.

Run:  py tools/sb_append_worklog.py
Idempotent on `id`: refuses to append a duplicate record.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LOG = HERE / "design" / "MODEL_WORK_LOG.jsonl"

RECORD = {
    "id": "attr-satmaps-spec-node10-checkpointa-20260929-001",
    "model": "deepseek-v4.1-flash",
    "host_tool": "Hermes desktop (Nous Research)",
    "identity_basis": "host_verified",
    "identity_source": "Hermes runtime system prompt (desktop session, 2026-09-29): Model: deepseek-v4.1-flash / Provider: opencode-go",
    "wave": "satmaps-v1-spec-completion (loop nodes S-01…S-12; Checkpoint A receipt pack)",
    "deliverable": "Spec-completion loop machinery (graph + picker + contract); D1c near-list/arrows/two-reason-trim completion on the Moves strip; D2 receipts + investigation replay; S-12 industry-join fix (6 whitespace joins, duplicate Telecom theme merged); Night + light contrast defect closures (42→0 night; 104+1+9→0 light on today+market); S-11 E_market overlap root-cause + fix (5-col grid vs 6 cells) + desk_audit ancestor-skip tool fix; the formal Checkpoint A receipt pack + delegated verdict.",
    "role": "executor (owner-role delegation for gates, logged in AUTONOMOUS_DECISIONS_2026-09-29.md DEC-001…DEC-021)",
    "scope": "Visual/DOM/receipt work + two tooling fixes (desk_audit ancestor skip; focus-zone guard in build_theme_matrix). No trade maths, ranking semantics, gates, levels, sizing or payload data changed; the one payload addition is discPrev (extractor-sourced comparison map) and one CSS grid column.",
    "files": [
        "SatMaps/design/build_graph_spec_v1.json",
        "SatMaps/design/spec_loop.py",
        "SatMaps/design/SPEC_LOOP_CONTRACT_2026-09-29.md",
        "SatMaps/design/AUTONOMOUS_DECISIONS_2026-09-29.md",
        "SatMaps/design/PREFLIGHT_SPEC_COMPLETION_2026-09-29.md",
        "SatMaps/design/D1_D2_RECEIPT_NOTE_2026-09-29.md",
        "SatMaps/design/S11_OVERLAPS_NOTE_2026-09-29.md",
        "SatMaps/design/CHECKPOINT_A_RECEIPT_2026-09-29.md",
        "SatMaps/design/CHECKPOINT_A_VERDICT_2026-09-29.md",
        "SatMaps/ui/js/app.js",
        "SatMaps/ui/js/today.js",
        "SatMaps/ui/css/hero.css",
        "SatMaps/design/previews/newsprint.css",
        "SatMaps/design/previews/newsprint_screens.css",
        "SatMaps/build_theme_matrix.py",
        "SatMaps/tools/sb_verify_d1c.cjs",
        "SatMaps/tools/sb_extract_strip.cjs",
        "SatMaps/tools/sb_contrast_night.cjs",
        "SatMaps/tools/sb_discovery_receipt.py",
        "SatMaps/tools/desk_audit.cjs",
        "SatMaps/tools/_restore_fz_rows_apply.py",
        "SatMaps/tools/_s12_join_check.py",
        "SatMaps/tools/_s10_drawers.cjs",
        "SatMaps/tools/_s11_locator.cjs",
        "SatMaps/tools/_s11_dom.cjs",
        "SatMaps/tools/_s10_icon.cjs"
    ],
    "status": "partial (program continues: S-13…S-29 open in the graph)",
    "verification_status": "verified",
    "verification": "Artifact market_map_preview_signal.html session 2026-09-28, sha256 0e53364a051b2db0375085618719327096cf57d16c9e4fb18b5d9d4ad8005329, 29,804,540 B: sb_verify_d1c 23/23, sb_verify_strip PASS, sb_d1_check 7/7 (186-card expectation updated for the S-12 merge), sb_verify_glyphs PASS (1306 chips), desk_audit 10 screens 0 bad/console, contrast today+market+night = 0 failures after fixes (post-build fixes measured on --sync-css overlays), 0 console/page/remote errors on every run. Incident (4-stock build) root-caused, zone rows restored, guard added.",
    "notes_limitations": "1) Post-build CSS fixes (S-08/S-10/S-11) verified via --sync-css overlays; the next build carries them — re-run desk_audit + contrast there. 2) The 2026-09-25 preview session cannot be rebuilt with the plain path (newest-session only); the failed 4-stock artifact is preserved under logs/. 3) E_record's stable 40-pair/clip/empty set and the Flow polish list remain open (S-25 + polish). 4) Mobile excluded (owner laptop-only); 10s recording deferred. 5) D3 corporate-family lane remains ship-without (DEC-004). 6) Program continues headless: python design/spec_loop.py --pick (S-13…S-29).",
    "completion_report": "SatMaps/design/CHECKPOINT_A_RECEIPT_2026-09-29.md",
    "completion_report_section": "whole doc; verdict in design/CHECKPOINT_A_VERDICT_2026-09-29.md",
    "date": "2026-09-29"
}



def main() -> int:
    if not LOG.is_file():
        print(f"FAIL: {LOG} not found")
        return 2
    existing = LOG.read_text(encoding="utf-8").splitlines()
    for line in existing:
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        if o.get("id") == RECORD["id"]:
            print(f"SKIP: {RECORD['id']} already present - not appending twice.")
            return 0

    before = len([l for l in existing if l.strip()])
    with LOG.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(RECORD, ensure_ascii=False) + "\n")
    after = len([l for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()])
    print(f"appended {RECORD['id']}")
    print(f"records: {before} -> {after}")
    print(f"model={RECORD['model']} host={RECORD['host_tool']} basis={RECORD['identity_basis']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
