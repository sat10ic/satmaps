import io, json, datetime

rec = {
    "timestamp": datetime.datetime.now().astimezone().replace(microsecond=0).isoformat(),
    "model": "deepseek-v4.1-flash",
    "host_tool": "hermes",
    "identity_basis": "self_reported",
    "attribution_id": "attr-satmaps-partc-c1-rail-20260923-018",
    "wave": "PartC",
    "phase": "C1",
    "role": "orchestrator",
    "deliverable": "Part C C1 (P3-40) — the R-ladder rail, LANDED IN THE PRODUCT ARTIFACT and gated on the shipped bytes. A 64px DOM rail right of the workspace chart's price scale: ticks stop/entry/+1R/+2R/target from this.lastPlan (computeLevels, R5), each y = candleSeries.priceToCoordinate(price), rendered from repaintOverlay() + one next-frame pass; labels 11px .num, >=14px apart, displaced labels get 1px leaders (R10). Artifact market_map_2026-09-22.html sha256 2b2e4eaf826aa746ea2f357c… 28,531,028 B (was e463524a… 28,517,256 B, +13,772 B), BUILD EXIT: 0 (rebuild_partc1.log), mtime 16:28:07.",
    "scope": "ui/js/chart_tv.js (ensureRRail/rRailEntries/renderRRail + initChart width handover + repaintOverlay hook + destroy teardown), ui/css/app.css (one append-only .cw-rrail block), tools/_c1_rail_probe.cjs (new), tools/_c1_extract_prerail.py (new), market_map_2026-09-22.html (rebuilt), views/build_checkpoints/C1/* (probe json + 5 screenshots + visual_audit output), design/archive/market_map_check_20260921/{rebuild_partc1.log, market_map_2026-09-22.pre-partc1.html, c1_measure_out.txt, c1_verify_out.txt, c1_verify_shipped_out.txt, c1_visual_audit_out.txt, partc_c1_rail_20260923.md}, design/MODEL_WORK_LOG.jsonl. No other lane's file touched.",
    "files": [
        "ui/js/chart_tv.js",
        "ui/css/app.css",
        "tools/_c1_rail_probe.cjs",
        "tools/_c1_extract_prerail.py",
        "market_map_2026-09-22.html",
        "views/build_checkpoints/C1/shipped.json",
        "views/build_checkpoints/C1/shipped_20MICRONS_1440x900.png",
        "views/build_checkpoints/C1/shipped_BHAGERIA_1440x900.png",
        "views/build_checkpoints/C1/shipped_DMCC_1440x900.png",
        "views/build_checkpoints/C1/shipped_stress_20MICRONS_compressed_1440x900.png",
        "design/archive/market_map_check_20260921/rebuild_partc1.log",
        "design/archive/market_map_check_20260921/market_map_2026-09-22.pre-partc1.html",
        "design/archive/market_map_check_20260921/partc_c1_rail_20260923.md",
        "design/MODEL_WORK_LOG.jsonl"
    ],
    "status": "shipped_and_gated",
    "verification_status": "verified",
    "checks": {
        "artifact": "sha256 2b2e4eaf826aa746ea2f357c… · 28,531,028 B · mtime 2026-09-23 16:28:07 · BUILD EXIT: 0 · find ui -type f -newer market_map_2026-09-22.html = 0 files (R6) · grep -c cw-rrail = 15, method names = 8",
        "shipped_probe": "node tools/_c1_rail_probe.cjs --verify --shipped (NO injection; the artifact's own chart_tv.js + css) at 1440x900 dsf1, fixtures 20MICRONS/BHAGERIA/DMCC + a compressed stress run: ALL PASS — max tick delta vs priceToCoordinate 0.01/0.01/0.02/0.01 px (tol 1px); ticks drawn for an off-pane price = 0 (2/3/1 levels correctly skipped); label overlaps 0; clipped labels 0; min label pitch 84/97/48 px normally and 28 px under stress (>= the 14px floor); leaders == displaced labels (0/0/0, 4/4); rail 64px at the chart container's right edge (container 1012->948 px) with priceScale('right').width()=60 px fully visible; no .cw-rrail inside the drawer; 0 page/console errors",
        "prebuild_probe": "the same probe with the CURRENT sources injected (views/build_checkpoints/C1/verify.json) — identical verdicts, so the injection path and the shipped path agree",
        "visual_audit": "node tools/visual_audit.cjs market_map_2026-09-22.html C1 --out views/build_checkpoints/C1/ exit 0: contrast_failures 0/384 text nodes, min_font_px 11, overflow 0, overlap 0, canvas crispness 7 pass/0 fail, console 0, page 0, fps median 59.9, max frame 33.3 ms, banned strings 0, determinism hash 51bda3ed086a1425…",
        "vision": "1:1 crops of the rail at 1440x900 read back by the vision tool: normal run — 3 ticks on the price-scale gridlines, right-aligned two-line labels (price above, tag below), legible, no overlap, no clipping; stress run — 5 labels each on its own line with visible 1px vertical leaders to their ticks",
        "suites": "node --check ui/js/chart_tv.js ok · node tools/test_chart_annot.cjs PASS · node tools/test_levels.cjs 85/0 · smoke harness 90 passed/13 failed — A/B control: the PRE-rail chart_tv.js extracted from the shipped artifact (tools/_c1_extract_prerail.py, SATMAPS_CHART override) gives the identical 90/13, so all 13 are the C7 round's stale strip-era checks, not this change",
        "rollback_point": "design/archive/market_map_check_20260921/market_map_2026-09-22.pre-partc1.html sha256 e463524a985a8877bc4e735278e1f0cda7ad2e9557403d0a835dce1b6e045f1b (== the artifact before this window)"
    },
    "notes_limitations": "DECISIONS taken without the owner (logged in the receipt, reversible): (1) the design's one-line label `₹315.35 · +1R` measures ~86px at 11px and cannot fit a 64px rail, so a label that does not fit renders as two right-aligned lines (price over R tag); the one-line form is implemented and used whenever it fits. (2) Levels whose price maps outside the visible pane are SKIPPED and counted (chart.rRailSkipped), not clamped — the same rule drawLevelTags already uses; a clamped tick would name a price at the wrong y (R3). (3) The rail duplicates stop/entry/target with the existing canvas axis-tag stack by design (C1 is additive and the rail is outside the chart, so nothing overlaps) — retiring one of the two is an owner design call, flagged in the receipt. NOT done: P3-41..P3-47 untouched; the smoke harness's 13 stale strip-era checks still need rewriting to the C7 contract (pre-existing, A/B-proven); the visual_audit gate shape skips #cw-tv-container ('present but not visible'), so the workspace surface is covered only by tools/_c1_rail_probe.cjs; screenshots are headless chromium at dsf 1 (canvas crispness at dsf 2 not re-measured here). OPEN, unchanged: Q7 (published-day constants 397/113/109 vs the re-planned 09-21 = 221), the XP-dial 'check inputs' consequence (B0.4 by design), B6 'no index closes', sectorAbove50's null last column, the owner's Gate BR words.",
    "completion_report": "design/archive/market_map_check_20260921/partc_c1_rail_20260923.md"
}

line = json.dumps(rec, ensure_ascii=False)
with io.open('design/MODEL_WORK_LOG.jsonl', 'a', encoding='utf-8', newline='\n') as f:
    f.write(line + "\n")
print("appended", len(line), "chars")
print("last line parses:", bool(json.loads(io.open('design/MODEL_WORK_LOG.jsonl', encoding='utf-8').read().strip().split("\n")[-1])))
