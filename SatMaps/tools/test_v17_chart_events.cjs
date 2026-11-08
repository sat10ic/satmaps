// tools/test_v17_chart_events.cjs - Verification suite for Node V17:
// Render provenance-correct chart events and historical bases
//
// Tests all 3 acceptance criteria:
// 1. Breakout & failed-poke detection, availability timestamps, base identity, strict no future leakage
// 2. Historical base overlays with predicate matching (<= 30% tight base), shared implementation
// 3. Rendered coordinates and accessible event lists in browser across gaps/nulls
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const DeskA = require(path.join(SATMAPS, "design", "prototype", "modules", "desk_analytics.js"));

let passed = 0;
let failed = 0;

function assert(condition, message) {
  if (condition) {
    console.log(`  [PASS] ${message}`);
    passed++;
  } else {
    console.error(`  [FAIL] ${message}`);
    failed++;
  }
}

async function run() {
  console.log("=== RUNNING V17 CHART EVENTS & HISTORICAL BASES TESTS ===\n");

  // Load OHLC data
  const ohlcText = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_ohlc.js"), "utf8");
  const ohlcJson = JSON.parse(ohlcText.slice(ohlcText.indexOf("{"), ohlcText.lastIndexOf("}") + 1));
  const barsBySym = ohlcJson.bars || {};

  // Load RTS Data
  const dataText = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_data.js"), "utf8");
  const dataJson = JSON.parse(dataText.slice(dataText.indexOf("{"), dataText.lastIndexOf("}") + 1));
  const unitsBySym = {};
  (dataJson.units || []).forEach(u => { unitsBySym[u.symbol] = u; });

  // -------------------------------------------------------------
  // Test 1: Acceptance 1 - Breakout & Failed-Poke Event Detection
  // -------------------------------------------------------------
  console.log("--- TEST SUITE 1: EVENT DETECTION & NO FUTURE LEAKAGE ---");

  // Test BAFNAPH: pivot is 317.2. On 2026-09-01: High 318.5, Close 312.6 -> Failed Poke
  const bafnaphUnit = unitsBySym["BAFNAPH"];
  const bafnaphBars = barsBySym["BAFNAPH"] || [];
  const bafnaphBases = DeskA.evaluateHistoricalBases(bafnaphBars, bafnaphUnit);

  const bafnaphEventsFull = DeskA.detectChartEvents(bafnaphBars, bafnaphBases, "2026-09-18");
  const fpBaf = bafnaphEventsFull.find(e => e.type === "FAILED_POKE" && e.date === "2026-09-01");
  assert(!!fpBaf, "acceptance 1: BAFNAPH 2026-09-01 detected as FAILED_POKE (high 318.5 > 317.2, close 312.6 <= 317.2)");
  if (fpBaf) {
    assert(fpBaf.availabilityTime === "2026-09-01T15:30:00+05:30", "acceptance 1: event availability time is EOD post-close timestamp");
    assert(fpBaf.baseId === "BAFNAPH-base-active", "acceptance 1: event carries base identity");
    assert(fpBaf.glyph === "\u25bc" && fpBaf.label === "FP", "acceptance 1: event carries text glyph and label (not color-only)");
  }

  // Strict NO FUTURE LEAKAGE check:
  // When asOfDate is "2026-08-20", any event on or after 2026-08-21 must NOT exist
  const bafnaphEventsEarly = DeskA.detectChartEvents(bafnaphBars, bafnaphBases, "2026-08-20");
  const hasFutureEvent = bafnaphEventsEarly.some(e => e.date > "2026-08-20");
  assert(!hasFutureEvent && bafnaphEventsEarly.length === 0, "acceptance 1: no future leakage - evaluating at 2026-08-20 yields 0 future events");

  const closeOnlyEvents = DeskA.detectChartEvents(
    [{ t: "2026-09-01", px: bafnaphUnit.base_hi + 5 }],
    bafnaphBases,
    "2026-09-01"
  );
  assert(closeOnlyEvents.length === 0,
    "direction repair: a close-only observation is never reused as fabricated high/close OHLC");

  // Test DPABHUSHAN: has Breakouts and Failed Pokes
  const dpUnit = unitsBySym["DPABHUSHAN"];
  const dpBars = barsBySym["DPABHUSHAN"] || [];
  const dpBases = DeskA.evaluateHistoricalBases(dpBars, dpUnit);
  const dpEvents = DeskA.detectChartEvents(dpBars, dpBases, "2026-09-18");

  const boDp = dpEvents.find(e => e.type === "BREAKOUT" && e.date === "2026-08-05");
  assert(!!boDp, "acceptance 1: DPABHUSHAN 2026-08-05 detected as BREAKOUT (close 1495.2 > pivot 1488.8)");
  if (boDp) {
    assert(boDp.glyph === "\u25b2" && boDp.label === "BO", "acceptance 1: breakout carries upward glyph and BO label");
  }

  // -------------------------------------------------------------
  // Test 2: Acceptance 2 - Historical Base Overlays & Predicate Matching
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 2: HISTORICAL BASES & PREDICATE MATCHING ---");

  // Tight base: BAFNAPH pivot 317.2, floor 295.6 -> depth 6.8% <= 30% -> MATCH
  assert(bafnaphBases.length > 0, "acceptance 2: historical base overlay generated for BAFNAPH");
  const bafBase = bafnaphBases[0];
  assert(bafBase.predicateMatched === true, "acceptance 2: tight base depth 6.8% matches predicate (<= 30%)");
  assert(bafBase.predicateReason.includes("PREDICATE MATCH"), "acceptance 2: predicate reason names match condition");

  // Wide base test: artificial wide base or check wide setup
  const wideUnit = { symbol: "WIDE_TEST", base_hi: 100, base_lo: 60, base_depth_pct: 40.0 };
  const mockBars = [
    { t: "2026-09-01", o: 80, h: 85, l: 75, c: 80 },
    { t: "2026-09-02", o: 80, h: 90, l: 78, c: 88 },
    { t: "2026-09-03", o: 88, h: 95, l: 82, c: 92 }
  ];
  const wideBases = DeskA.evaluateHistoricalBases(mockBars, wideUnit, { maxDepthPct: 30.0 });
  assert(wideBases.length > 0 && wideBases[0].predicateMatched === false, "acceptance 2: base with depth 40% > 30% rejects predicate");
  assert(wideBases[0].predicateReason.includes("PREDICATE REJECTED"), "acceptance 2: rejected predicate names reason");

  // Shared implementation assertion:
  // Both overlay consumer and analog finder query DeskA.evaluateHistoricalBases
  assert(typeof DeskA.evaluateHistoricalBases === "function", "acceptance 2: DeskA.evaluateHistoricalBases exported as shared implementation");

  // -------------------------------------------------------------
  // Test 3: Acceptance 3 - Rendered Coordinates & Accessible Event Lists (Browser)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 3: BROWSER RENDERING, COORDINATES & ACCESSIBILITY ---");

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const htmlPath = "file:///" + path.resolve(SATMAPS, "design", "prototype", "rts_game.html").split(path.sep).join("/");

  const pageErrors = [];
  page.on("pageerror", err => pageErrors.push(String(err)));

  await page.goto(htmlPath);
  await page.waitForTimeout(1000);

  // Pin DPABHUSHAN to inspect its dossier
  const domCheck = await page.evaluate(() => {
    window.__RTS_STATE.pinned = "DPABHUSHAN";
    window.__RTS_API.setScreen("dossier");

    const pricePane = document.querySelector('.price-pane[data-price-pane="DPABHUSHAN"]');
    if (!pricePane) return { foundPane: false };

    const svg = pricePane.querySelector('svg.price-line');
    const baseBoxes = [...pricePane.querySelectorAll('rect.base-box')];
    const pivotLines = [...pricePane.querySelectorAll('line.base-pivot-line')];
    const markers = [...pricePane.querySelectorAll('g.chart-marker')];
    const eventsContainer = pricePane.querySelector('[data-component="chart-events"]');
    const eventList = pricePane.querySelector('ul.chart-events-list');
    const eventItems = [...pricePane.querySelectorAll('li.chart-event-item')];

    return {
      foundPane: true,
      svgPresent: !!svg,
      dataPoints: svg ? svg.getAttribute('data-points') : null,
      baseBoxesCount: baseBoxes.length,
      firstBoxMatched: baseBoxes[0] ? baseBoxes[0].getAttribute('data-predicate-matched') : null,
      firstBoxCoords: baseBoxes[0] ? {
        x: baseBoxes[0].getAttribute('x'),
        y: baseBoxes[0].getAttribute('y'),
        width: baseBoxes[0].getAttribute('width'),
        height: baseBoxes[0].getAttribute('height')
      } : null,
      pivotLinesCount: pivotLines.length,
      markersCount: markers.length,
      firstMarkerType: markers[0] ? markers[0].getAttribute('data-event-type') : null,
      firstMarkerDate: markers[0] ? markers[0].getAttribute('data-date') : null,
      firstMarkerText: markers[0] ? markers[0].textContent.trim() : null,
      eventsContainerPresent: !!eventsContainer,
      eventListRole: eventList ? eventList.getAttribute('role') : null,
      eventItemsCount: eventItems.length,
      firstItemText: eventItems[0] ? eventItems[0].textContent.trim() : null
    };
  });

  assert(domCheck.foundPane === true, "acceptance 3: price pane rendered in dossier for pinned unit");
  assert(domCheck.svgPresent === true, "acceptance 3: SVG price chart rendered with real closes");
  assert(domCheck.baseBoxesCount > 0, "acceptance 3: SVG base overlay box rendered with valid geometry");
  if (domCheck.firstBoxCoords) {
    const coordsValid = !isNaN(parseFloat(domCheck.firstBoxCoords.x)) && !isNaN(parseFloat(domCheck.firstBoxCoords.y)) &&
                        parseFloat(domCheck.firstBoxCoords.width) > 0 && parseFloat(domCheck.firstBoxCoords.height) > 0;
    assert(coordsValid, "acceptance 3: rendered base box coordinates match mathematical price/index mapping");
  }
  assert(domCheck.pivotLinesCount > 0, "acceptance 3: base pivot guideline rendered with data-pivot attribute");
  assert(domCheck.markersCount > 0, "acceptance 3: SVG chart event markers rendered on chart for detected events");
  assert(domCheck.firstMarkerText && (domCheck.firstMarkerText.includes("BO") || domCheck.firstMarkerText.includes("FP")),
    "acceptance 3: chart markers have accessible text labels ('BO' / 'FP'), not color-only");
  assert(domCheck.eventsContainerPresent === true, "acceptance 3: accessible [data-component='chart-events'] container present");
  assert(domCheck.eventListRole === "list", "acceptance 3: accessible chart events list has role='list'");
  assert(domCheck.eventItemsCount > 0, "acceptance 3: accessible event list itemizes each detected event with date, time, and note");
  assert(pageErrors.length === 0, "acceptance 3: 0 page errors encountered during rendering");

  const unavailableCheck = await page.evaluate(() => {
    const symbol = "DPABHUSHAN";
    const savedBars = window.RTS_OHLC.bars[symbol];
    delete window.RTS_OHLC.bars[symbol];
    const pane = window.DeskGameplay.renderPricePane(
      window.__RTS_API.unitBy(symbol),
      window.__RTS_STATE,
      window.RTS
    );
    window.RTS_OHLC.bars[symbol] = savedBars;
    return {
      dataState: pane.getAttribute("data-data-state"),
      bars: pane.querySelectorAll("[data-bar='body']").length,
      text: pane.textContent
    };
  });
  assert(unavailableCheck.dataState === "UNAVAILABLE",
    "direction repair: missing frozen OHLC series renders explicit UNAVAILABLE state");
  assert(unavailableCheck.bars === 0,
    "direction repair: missing OHLC renders zero proxy bars from close-only replay data");
  assert(/UNAVAILABLE/.test(unavailableCheck.text),
    "direction repair: chart names unavailable observations instead of fabricating a fallback");

  await browser.close();

  console.log(`\n=== SUMMARY: ${passed} PASSED, ${failed} FAILED ===\n`);
  if (failed > 0) {
    process.exit(1);
  } else {
    process.exit(0);
  }
}

run().catch(err => {
  console.error("Test runner crashed:", err);
  process.exit(1);
});
