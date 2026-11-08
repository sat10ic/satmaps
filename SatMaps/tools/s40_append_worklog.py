"""Append the S-40 work-log row (ONE row, clone of the last row's shape).

Idempotent: refuses to append when the id already exists. Appends one JSON
line to design/MODEL_WORK_LOG.jsonl (UTF-8, LF, trailing newline preserved).

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/s40_append_worklog.py
Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "design" / "MODEL_WORK_LOG.jsonl"
ROW_ID = "attr-satmaps-s40-plans-compare-20261004-sub01"

row = {
    "id": ROW_ID,
    "model": "deepseek-v4.1-flash",
    "host_tool": "Hermes subagent (Nous Research)",
    "identity_basis": "host_verified",
    "identity_source": "Hermes runtime session header (subagent, 2026-10-04): Model: deepseek-v4.1-flash / Provider: opencode-go",
    "wave": "build-graph S-40 (G6 - existing TODAY-to-Plans comparison lanes; orchestrator audit + record pending)",
    "deliverable": (
        "S-40: a scoped 'Plan comparison' block INSIDE the existing TODAY -> Plans panel "
        "(ui/js/today.js renderPlanComparison + ui/css/hero.css S-40 block; presentation only, no payload change). "
        "One lane per plan row in the same order, reading the SAME planFor(row) result the rows printed: current price, "
        "entry/stop/target marks, ONE shared axis in ADR - x = (level - tonight's close) / tonight's close * 100 / ADR20, "
        "reference: tonight's close = 0, denominator: the row's own ADR20 (20-session average daily range, a percent of price), "
        "named unit + reference + denominator stated in the caption; raw rupee levels stay on every lane "
        "(close ₹108.78 · stop ₹105.35 · entry ₹109.69 · target ₹124.90 · R:R 3.5 for the session's one plotted lane, OMAXE); "
        "distances print as words (below/above close), never signed numbers; states preserved exactly as the rows render them today "
        "(withheld x2 with the same sentence and NO geometry, no-plan, missing close, missing ADR20, refused with the plan's own reason, "
        "passed/no target states). Moves/Plans tabs and the five Moves entries untouched (proven byte-equal to the accepted S-53 artifact). "
        "No entry band, 2R target, sizing, ranking or history strip is created; geometry derives from the same plan values."
    ),
    "role": "subagent build (S-40)",
    "scope": (
        "S-40 only; single BUILD lane. Canonical artifacts untouched (market_map_2026-10-01.html sha 182F5AD612BB2187D1768CEF68CD3E1E5C7B0E3F87DA24DBE25A3F537E13E00D unchanged; "
        "accepted S-53 staging artifact sha 84D070652A99DCB57DADC6B89FB58CF909DA74F35C8A8DB1BE9EAF11CA8B5F8C unchanged); "
        "config/gates.json, design/data/EDGE_TABLE_V2_*.json, tools/build_edge_table_v2.py, tools/trade_sim.py untouched (engine lane); "
        "design/build_graph_spec_v1.json NOT edited by this node (read-only; concurrent lane owns it); no spec_loop --record; "
        "no trading-rule admission; no payload field added or changed; the only source edits are ui/js/today.js + ui/css/hero.css; no files outside the repo."
    ),
    "files": [
        "design/RECEIPT_S40_PLANS_COMPARE_2026-10-04.md",
        "ui/js/today.js",
        "ui/css/hero.css",
        "tools/test_s40_plans_compare.py",
        "tools/test_s40_plans_compare.cjs",
        "tools/s40_protection_check.py",
        "tools/s40_protection_compare.py",
        "tools/s40_payload_extract.cjs",
        "tools/s40_payload_diff.py",
        "tools/s40_capture.cjs",
        "tools/s40_mark_pixels.cjs",
        "views/staging/s40_plans_compare_20261004_hermes_sub01.html",
        "views/audit/s40/",
    ],
    "status": "delivered",
    "verification_status": "verified",
    "verification": (
        "tools/test_s40_plans_compare.py 31/31 PASS exit 0 (frozen input sha; artifact-embedded today.js/hero.css byte-equal to the working tree; delta vs the accepted "
        "S-53 artifact is exactly ONE inserted block per file - difflib opcodes, no delete/replace; formula/reference/denominator/named-unit pins; banned-arithmetic pins; "
        "TOP=5 + two-tab pins; payload session/FZ/fields; per-symbol ADR expectations recomputed from raw payload fields -> views/audit/s40/axis_expectations.json). "
        "tools/test_s40_plans_compare.cjs 35/35 PASS exit 0 (tabs/Moves/plan-rows/data-el/planFor parity vs the accepted S-53 artifact; one axis; geometry + labels "
        "recomputed from plan source values and matched to the python expectations; raw ₹ levels; fixture states S40FX* through the SAME resolver: plotted/withheld/"
        "no-plan/no-adr/no-close/refused/passed-target/no-target/empty-FZ; cold click/keyboard/router nav; 0 console/page errors, 0 remote requests). "
        "tools/s40_mark_pixels.cjs + PNG pixel sampling: stop (200,16,46), close (18,18,18), entry (31,59,255), target (0,122,80) at computed positions. "
        "Conservation vs the accepted S-53 payload (tools/s40_payload_diff.py): 11 leaf diffs, ALL allowed (candleBuffer gzip mtime with decompressed bytes identical; "
        "ipoIdentity.ingestedAt; 9 diffs under `lab` from the concurrent S-22 lane's 17:10-17:17 design/lab/* rewrites - receipt design/RECEIPT_S22_HARNESS_RERUNS_2026-10-04.md); "
        "no top-level key added/removed; row cols 165=165; rank/plan fields equal; numeric leaves outside `lab` 2,323,250 = 2,323,250. "
        "Protection before/freeze/after: canonical + accepted + engine + frozen-csv + history byte-identical across the window (views/audit/s40/protection_compare.json). "
        "Regressions: tools/test_s46_copy_checkpoint.cjs 20/20; tools/test_explore_early_route_intent.cjs 4/4 + 2/2. "
        "Screenshots at true viewports 1600x1000 and 1280x800 under views/audit/s40/ (moves/plans/compare) + capture_report.json geometry."
    ),
    "notes_limitations": (
        "The 'invalid' lane state (lv present, stop/entryPrice non-finite) is defensive only - planFor cannot reach it (computeLevels returns null first); recorded, not fixture-exercised. "
        "Withheld lanes deliberately show no levels/geometry (matching today's withheld card); their values stay one click away in the drawer as today. "
        "The protection 'before' snapshot was taken after the source edits had landed (before == freeze for all sources); the sources' delta vs S-53 is proven by the artifact-embedded diff instead. "
        "The `lab` payload diffs belong to the concurrent S-22 lane (file mtimes in payload_diff_report.json). "
        "A vision pass misread the 2px lane ticks; the pixel sampling is the authoritative evidence. "
        "The first build attempt was killed by a foreground-tool timeout at ~95% and produced no artifact; the re-run (background, unique output name) completed with BUILD EXIT=0. "
        "No spec_loop --record; the orchestrator audits (screenshots vs previews) then records."
    ),
    "completion_report": "design/RECEIPT_S40_PLANS_COMPARE_2026-10-04.md",
    "completion_report_section": "all",
    "date": "2026-10-04",
}


def main() -> int:
    text = LOG.read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if isinstance(obj, dict) and obj.get("id") == ROW_ID:
            print("ALREADY PRESENT:", ROW_ID)
            return 0
    line = json.dumps(row, ensure_ascii=False)
    with LOG.open("a", encoding="utf-8", newline="") as fh:
        fh.write(line + "\n")
    # verify: read back and locate the appended row
    back = LOG.read_text(encoding="utf-8").splitlines()
    found = None
    for l in reversed(back):
        if not l.strip():
            continue
        obj = json.loads(l)
        if obj.get("id") == ROW_ID:
            found = obj
            break
    if not found:
        print("FAIL: appended row not found on read-back")
        return 1
    print("appended", ROW_ID, "| keys:", len(found), "| line bytes:", len(line.encode("utf-8")))
    print("total lines now:", len(back))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
