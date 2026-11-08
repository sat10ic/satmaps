// tools/test_v18_rmv_activity.cjs - Verification suite for Node V18:
// Render accessible RMV and activity histories (legacy G75)
//
// Acceptance Criteria:
// acceptance 1: T2 sparkline/gauge views declare exact series, dates, domains, units,
//   gaps, and experimental/approval state (AMENDED 2026-09-21, attr-satmaps-proxy-outcome-20260921-203:
//   APPROVED for RMV EXP-BASE-RMV-V1 via the ledger registry; INSUFFICIENT for Activity EXP-H1-V1)
// acceptance 2: accessible tables/text provide equivalent values and missingness;
//   charts do not imply institutional intent or interpolate missing observations.

"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const DeskA = require(path.join(SATMAPS, "design", "prototype", "modules", "desk_analytics.js"));
// AMENDED 2026-09-21 (attr-satmaps-proxy-outcome-20260921-203): the RMV series' approval state now
// derives from the payload's ledger registry (window.RTS.composite_registry) instead of a hardcoded
// tag. Load the generated payload into a window global so this node context sees the same registry
// the browser does. No RTS_HISTORIES is injected - analytics' own data path is unchanged.
global.window = global.window || {};
require(path.join(SATMAPS, "design", "prototype", "rts_data.js"));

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
  console.log("=== RUNNING V18 RMV & ACTIVITY HISTORIES TESTS ===\n");

  // -------------------------------------------------------------
  // Test Suite 1: Analytics Contract, Metadata & No Future Leakage
  // -------------------------------------------------------------
  console.log("--- TEST SUITE 1: ANALYTICS CONTRACT & DECLARATIONS ---");

  // 1.1 BAFNAPH full series
  const bafHist = DeskA.getSymbolHistories("BAFNAPH", "2026-09-18");
  assert(!!bafHist, "acceptance 1: getSymbolHistories returns history object for BAFNAPH");
  assert(bafHist.symbol === "BAFNAPH" && bafHist.asOfDate === "2026-09-18", "acceptance 1: history records symbol and asOfDate");

  // RMV metadata assertions
  const rmv = bafHist.rmv;
  assert(rmv.name.includes("Volatility (RMV)"), "acceptance 1: RMV declares exact series name");
  assert(rmv.experiment_id === "EXP-BASE-RMV-V1", "acceptance 1: RMV declares experiment ID EXP-BASE-RMV-V1");
  assert(rmv.approval_state === "APPROVED", "acceptance 1: RMV declares approval state APPROVED (ledger registry - proxy-outcome promotion 2026-09-21)");
  assert(Array.isArray(rmv.domain) && rmv.domain[0] === 0 && rmv.domain[1] === 100, "acceptance 1: RMV domain is [0, 100]");
  assert(rmv.units.includes("volatility"), "acceptance 1: RMV units is 'volatility index points'");
  assert(typeof rmv.current_value === "number" && rmv.current_value > 0, "acceptance 1: RMV provides numeric current observation");
  assert(typeof rmv.slope_5d === "number", "acceptance 1: RMV computes 5-session slope");
  assert(typeof rmv.gaps_count === "number", "acceptance 1: RMV declares gaps count");
  assert(rmv.points.length === 20, "acceptance 1: RMV includes full 20-session points array");

  // RMV threshold assertions
  assert(rmv.thresholds && rmv.thresholds.length === 2 && rmv.thresholds[0].level === 15.0 && rmv.thresholds[1].level === 10.0,
    "acceptance 1: RMV thresholds declare tight (15) and ultra (10)");
  assert(rmv.current_value === 13.9 && rmv.is_tight === true,
    "acceptance 1: BAFNAPH current RMV is 13.9 (tight contraction <= 15)");

  // Activity metadata assertions
  const act = bafHist.activity;
  assert(act.name.includes("Participation Proxy"), "acceptance 1: Activity declares exact series name");
  assert(act.experiment_id === "EXP-H1-V1", "acceptance 1: Activity declares experiment ID EXP-H1-V1");
  assert(act.approval_state === "INSUFFICIENT", "acceptance 1: Activity declares approval state INSUFFICIENT");
  assert(act.domain_activity[0] === 0 && act.domain_activity[1] === 10, "acceptance 1: Activity domain is [0, 10]");
  assert(act.units_activity === "activity score", "acceptance 1: Activity units is 'activity score'");
  assert(typeof act.gaps_count === "number", "acceptance 1: Activity declares gaps count");
  assert(act.points.length === 20, "acceptance 1: Activity includes 20-session points array");

  // Policy Notice check (Acceptance 2)
  assert(act.policy_notice.includes("Participation footprint proxy only"), "acceptance 2: Activity carries PARTICIPATION PROXY notice");
  assert(act.policy_notice.includes("NEVER implies institutional identity or buying intent"),
    "acceptance 2: Activity explicitly states NEVER implies institutional identity or buying intent");

  // 1.2 Strict No Future Leakage
  const bafHistEarly = DeskA.getSymbolHistories("BAFNAPH", "2026-09-01");
  assert(bafHistEarly.dates.every(d => d <= "2026-09-01"), "acceptance 1: strict date filtering - no future dates past 2026-09-01");
  assert(bafHistEarly.rmv.points.every(p => p.date <= "2026-09-01"), "acceptance 1: RMV points contain zero future leakage");
  assert(bafHistEarly.activity.points.every(p => p.date <= "2026-09-01"), "acceptance 1: Activity points contain zero future leakage");

  // 1.3 Missing Observations & Gaps (Zero Interpolation)
  const menonHist = DeskA.getSymbolHistories("MENONBE", "2026-09-18");
  assert(menonHist.activity.available === false, "acceptance 2: MENONBE activity correctly identified as unavailable due to missing delivery data");
  assert(menonHist.activity.points.every(p => p.activity_score === null && p.is_gap === true),
    "acceptance 2: missing observations remain null/gap, zero fabricated or interpolated numbers");

  // 1.4 Net Pressure check
  const sswlHist = DeskA.getSymbolHistories("SSWL", "2026-09-18");
  assert(sswlHist.activity.current_net_pressure === -2.15,
    "acceptance 2: SSWL has negative net pressure (-2.15), distribution participation proxy");

  // -------------------------------------------------------------
  // Test Suite 2: Browser Render, Accessibility & Visual Semantics
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 2: BROWSER RENDER & ACCESSIBILITY ---");

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const htmlPath = "file:///" + path.resolve(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");

  await page.goto(htmlPath, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  // Acknowledge brief to enter decide phase
  const ack = await page.$("#brief-ack");
  if (ack) await ack.click();

  // Switch to dossier and pin BAFNAPH
  await page.evaluate(() => {
    window.__RTS_STATE.pinned = "BAFNAPH";
    window.__RTS_API.setScreen("dossier");
  });

  // Verify T2 tier details exist
  const t2Details = await page.$('details[data-tier="t2"]');
  assert(!!t2Details, "browser: T2 details element exists in dossier");

  // Open T2 tier to examine rendered DOM
  await page.evaluate(() => {
    const d = document.querySelector('details[data-tier="t2"]');
    if (d) d.open = true;
  });

  // Verify RMV history view
  const rmvView = await page.$('.t2-history-block[data-component="rmv-history"]');
  assert(!!rmvView, "acceptance 1: rendered RMV history view block present in T2");

  if (rmvView) {
    const expTag = await rmvView.$eval('.ev-chip', el => el.textContent.trim());
    assert(expTag === "APPROVED · EXP-BASE-RMV-V1", "acceptance 1: RMV header wears APPROVED · EXP-BASE-RMV-V1 tag (updated 2026-09-21, ledger promotion)");

    const metaText = await rmvView.$eval(".t2-hist-meta", el => el.textContent);
    assert(metaText.includes("0–100 index points"), "acceptance 1: RMV metadata declares domain and units (0-100 index points)");
    assert(metaText.includes("Range Multiverse Volatility") || metaText.includes("Relative Measured Volatility"), "acceptance 1: RMV metadata declares series name");

    // SVG sparkline checks
    const svgSpark = await rmvView.$('svg.rmv-sparkline[role="img"]');
    assert(!!svgSpark, "acceptance 1: RMV sparkline SVG has role='img'");
    const ariaLabel = await svgSpark.getAttribute("aria-label");
    assert(ariaLabel.includes("RMV Sparkline Chart"), "acceptance 1: RMV sparkline SVG provides descriptive aria-label");

    // Threshold lines in SVG
    const refLines = await rmvView.$$(".ref-line");
    assert(refLines.length >= 2, "acceptance 1: RMV sparkline includes reference threshold lines (tight and ultra)");

    // Accessible Table & Prose checks (Acceptance 2)
    const table = await rmvView.$("table.history-table");
    assert(!!table, "acceptance 2: RMV view includes accessible equivalent table");
    const caption = await table.$eval("caption", el => el.textContent);
    assert(caption.includes("RMV Contraction History"), "acceptance 2: table has accessible caption");

    const rows = await table.$$("tbody tr");
    assert(rows.length === 20, "acceptance 2: table has 20 observation rows");

    const summaryProse = await rmvView.$eval(".history-summary", el => el.textContent);
    assert(summaryProse.includes("tight") || summaryProse.includes("contraction"), "acceptance 2: text summary provides non-visual explanation of regime");
  }

  // Verify Activity history view
  const actView = await page.$('.t2-history-block[data-component="activity-history"]');
  assert(!!actView, "acceptance 1: rendered Activity history view block present in T2");

  if (actView) {
    const expTag = await actView.$eval('.ev-chip', el => el.textContent.trim());
    assert(expTag === "INSUFFICIENT · EXP-H1-V1", "acceptance 1: Activity header wears INSUFFICIENT · EXP-H1-V1 tag");

    // Policy Notice check (Acceptance 2)
    const policyNotice = await actView.$eval(".policy-notice", el => el.textContent);
    assert(policyNotice.includes("PARTICIPATION PROXY ONLY"), "acceptance 2: DOM policy notice displays PARTICIPATION PROXY ONLY");
    assert(policyNotice.includes("NEVER implies institutional identity"),
      "acceptance 2: DOM policy notice explicitly states NEVER implies institutional intent");

    // Net Pressure Bipolar Gauge
    const gauge = await actView.$('svg.net-pressure-gauge[role="img"]');
    assert(!!gauge, "acceptance 1: Net Pressure gauge SVG rendered with role='img'");

    // Activity bar strip
    const barChart = await actView.$('svg.activity-bars[role="img"]');
    assert(!!barChart, "acceptance 1: Activity bar strip SVG rendered with role='img'");

    // Accessible Table & Prose checks (Acceptance 2)
    const table = await actView.$("table.history-table");
    assert(!!table, "acceptance 2: Activity view includes accessible equivalent table");
    const headers = await table.$$eval("th", ths => ths.map(t => t.textContent.trim()));
    assert(headers.includes("Activity Score") && headers.includes("Net Pressure (5d)") && headers.includes("Direction"),
      "acceptance 2: table headers cover Activity Score, Net Pressure (5d), Direction");

    const rows = await table.$$("tbody tr");
    assert(rows.length === 20, "acceptance 2: Activity table has 20 observation rows");

    const summaryProse = await actView.$eval(".history-summary", el => el.textContent);
    assert(summaryProse.includes("participation footprint"), "acceptance 2: Activity text summary names participation footprint");
  }

  // Check MENONBE in browser (missing delivery data)
  await page.evaluate(() => {
    window.__RTS_STATE.pinned = "MENONBE";
    window.__RTS_API.setScreen("dossier");
    const d = document.querySelector('details[data-tier="t2"]');
    if (d) d.open = true;
  });

  const menonActView = await page.$('.t2-history-block[data-component="activity-history"]');
  if (menonActView) {
    const callout = await menonActView.$eval(".svg-callout.unavail", el => el.textContent);
    assert(callout.includes("UNAVAILABLE"), "acceptance 2: MENONBE missing delivery renders UNAVAILABLE callout");

    const gapBars = await menonActView.$$(".act-bar-gap");
    assert(gapBars.length === 20, "acceptance 2: all 20 missing sessions render as distinct gap indicators, not interpolated");

    const summary = await menonActView.$eval(".history-summary", el => el.textContent);
    assert(summary.includes("delivery missing") || summary.includes("delivery gaps"),
      "acceptance 2: MENONBE prose honestly explains delivery series is unavailable");
  }

  // 2.3 Typography Check.
  // DISCLOSED AMENDMENT (2026-09-20, attr-satmaps-v19-20260920-184): this check originally
  // required >= 12px inside the history blocks. That floor is SUPERSEDED by the owner-approved
  // SIZE-BUDGET ruling carried in rts_tokens.css and design/build/desk.html:
  //   SIZE-BUDGET {"min_size_px": 8, "rationale": "Press Start 2P is native at 8px.
  //   12px interpolates and looks low-res."}
  // — pixel text 8-10px is owner-approved, so the floor is the owner's 8px. The check keeps the
  // structural claim the rationale rests on instead of dropping to a bare number: every sub-12px
  // size in the blocks must render the pixel face (SatPixel / Press Start 2P).
  const typography = await page.evaluate(() => {
    const els = document.querySelectorAll('.t2-history-block, .t2-history-block *');
    const sizes = [];
    const offFace = [];
    els.forEach(el => {
      const st = getComputedStyle(el);
      const fs = parseFloat(st.fontSize);
      if (!isNaN(fs)) sizes.push(fs);
      if (fs < 12 && !/SatPixel/.test(st.fontFamily)) offFace.push(String(el.className || el.tagName) + ' @' + fs + 'px');
    });
    return { min: Math.min.apply(null, sizes), count: sizes.length, offFace: offFace.slice(0, 8) };
  });
  assert(typography.min >= 8, `a11y: minimum font size in history blocks is ${typography.min}px (>= 8px owner-approved SIZE-BUDGET floor)`);
  assert(typography.offFace.length === 0, `a11y: every sub-12px size in the history blocks renders the pixel face (Press Start 2P)`);

  await browser.close();

  console.log(`\n=== V18 TESTS COMPLETE: ${passed} PASSED, ${failed} FAILED ===`);
  if (failed > 0) {
    process.exit(1);
  }
}

run().catch(err => {
  console.error("FATAL ERROR in test suite:", err);
  process.exit(1);
});
