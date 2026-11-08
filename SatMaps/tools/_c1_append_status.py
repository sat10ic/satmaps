import io, datetime

now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")

plan = ".hermes/plans/2026-09-23_004350-design-uplift-integrated.md"
block = (
    "\n**C1 STATUS " + now + " (heartbeat) — P3-40 (C1 the R-ladder rail) LANDED, REBUILT AND GATED ON THE SHIPPED BYTES.**\n"
    "`ui/js/chart_tv.js` (`ensureRRail` / `rRailEntries` / `renderRRail`, `initChart` hands the rail `calc(100% - 64px)` of the chart\n"
    "container, `repaintOverlay` renders it plus one next-frame pass, `destroy` tears it down) + one append-only `.cw-rrail` block at the\n"
    "end of `ui/css/app.css`. Ticks stop/entry/+1R/+2R/target, values only from `this.lastPlan` (computeLevels, R5), each y =\n"
    "`candleSeries.priceToCoordinate(price)`; labels 11px `.num` right-aligned, >=14px apart, displaced labels get 1px `--ink-3` leaders (R10).\n"
    "Artifact `market_map_2026-09-22.html` sha256 `2b2e4eaf826aa746ea2f357c…` **28,531,028 B** (was `e463524a…` 28,517,256 B, +13,772 B),\n"
    "`BUILD EXIT: 0` (`rebuild_partc1.log`), backup `market_map_2026-09-22.pre-partc1.html` = the old sha, `find ui -type f -newer` = 0 (R6).\n"
    "Gate: `tools/_c1_rail_probe.cjs --verify --shipped` (the artifact's OWN code, no injection) at 1440x900 — 20MICRONS / BHAGERIA / DMCC +\n"
    "a compressed stress run: **all PASS**, max tick delta 0.01/0.01/0.02/0.01 px (tol 1px), off-pane levels correctly skipped (2/3/1),\n"
    "0 label overlaps, 0 clipped labels, leaders == displaced (0/0/0, 4/4 under stress), rail 64px at the container's right edge with the 60px\n"
    "price scale fully visible, no rail in the drawer, 0 page/console errors. `visual_audit C1` exit 0: contrast 0/384, min font 11px,\n"
    "overflow 0, overlap 0, crispness 7/0, fps 59.9 / max frame 33.3 ms, banned 0. Suites: `test_chart_annot` PASS, `test_levels` 85/0,\n"
    "smoke harness 90/13 — A/B control against the pre-rail `chart_tv.js` from the shipped artifact gives the identical 90/13, so all 13 are\n"
    "the C7 round's stale strip-era checks. Evidence `design/archive/market_map_check_20260921/partc_c1_rail_20260923.md`,\n"
    "`views/build_checkpoints/C1/`; log `attr-satmaps-partc-c1-rail-20260923-018`.\n"
    "Decisions taken without the owner (logged, reversible): two-line labels because the design's one-line form is ~86px in a 64px rail;\n"
    "off-pane levels skipped not clamped (R3); the rail duplicates stop/entry/target with the canvas axis-tag stack — retiring one is an owner call.\n"
    "**NEXT RUN:** P3-41 (C2 the target line) — dashed `--positive` line + `2.3R` tag when `target` is non-null; EXTEND the existing target\n"
    "price line, never a second one (R5). Then P3-42..P3-47, then the combined D/E/F owner gate (P3-48).\n"
)
with io.open(plan, "a", encoding="utf-8", newline="\n") as f:
    f.write(block)

ledger = "design/V1_MASTER_COVERAGE_LEDGER_2026-09-22.md"
lblock = (
    "\n**2026-09-23 " + now + " — Part C C1 (P3-40) the R-ladder rail: SHIPPED + GATED.**\n"
    "64px DOM rail right of the workspace chart's price scale; ticks stop/entry/+1R/+2R/target from `computeLevels` via `this.lastPlan`,\n"
    "each y = `priceToCoordinate`; labels 11px `.num`, >=14px apart, displaced ones led back to their tick by 1px leaders.\n"
    "Artifact `market_map_2026-09-22.html` sha `2b2e4eaf826aa746ea2f357c…` (28,531,028 B, `BUILD EXIT: 0`, +13,772 B over `e463524a…`).\n"
    "Shipped-bytes probe `tools/_c1_rail_probe.cjs --verify --shipped`: 4/4 runs PASS (max tick delta 0.02 px, 0 overlaps, 0 clipped, leaders 4/4\n"
    "under stress, no drawer rail). `visual_audit C1` 0 failures. Receipt `design/archive/market_map_check_20260921/partc_c1_rail_20260923.md`,\n"
    "log `attr-satmaps-partc-c1-rail-20260923-018`. NEXT: P3-41 (C2 the target line), then P3-42..P3-47.\n"
)
with io.open(ledger, "a", encoding="utf-8", newline="\n") as f:
    f.write(lblock)

print("plan tail:", io.open(plan, encoding="utf-8").read()[-300:].replace("\n", " | ")[:200])
print("ledger tail:", io.open(ledger, encoding="utf-8").read()[-200:].replace("\n", " | "))
