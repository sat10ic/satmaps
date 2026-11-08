// tools/test_v25_live_monitor.cjs - Verification suite for Node V25:
// Build declared-plan Live Monitor with offline fixture and unavailable states
//
// Acceptance Criteria:
// acceptance 1: Live Monitor accepts only a predeclared EOD ACT plan and reports
//   trigger, gap-through / no-chase, invalidation, safety and data state. It has no
//   order action, broker integration, personal-fill record or implied execution.
// acceptance 2: Offline fixtures cover AVAILABLE approved-source observations and
//   explicit UNAVAILABLE, MISSING, STALE, WRONG_SESSION, DUPLICATE_SESSION and
//   BUILD_DEGRADED states. An absent or unapproved source never fabricates a signal.
// acceptance 3: The same append-only decision, planType, evidence/provenance statement
//   and non-color accessible state render in Live Monitor, EOD Desk, Risk Review and
//   Replay / AAR.
// acceptance 4: Named live-source activation remains PARKED in V95 and nonblocking for
//   release; daily OHLC remains MODELED or ambiguous, never ACTUAL fill evidence.

"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const DeskC = require(path.join(SATMAPS, "design", "prototype", "modules", "desk_contracts.js"));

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
  console.log("=== RUNNING V25 LIVE MONITOR TESTS ===\n");

  // -------------------------------------------------------------
  // Test Suite 1: Contract Data State Engine (Acceptance 2)
  // -------------------------------------------------------------
  console.log("--- TEST SUITE 1: DATA STATE VOCABULARY & ENGINE ---");

  // Verify vocabulary includes all 6 V00E/V25 data states
  const vocab = DeskC.VOCAB.dataState;
  const expectedStates = ["AVAILABLE", "MISSING", "STALE", "WRONG_SESSION", "DUPLICATE_SESSION", "BUILD_DEGRADED"];
  expectedStates.forEach(st => {
    assert(vocab.includes(st), `acceptance 2: dataState vocabulary includes ${st}`);
  });

  // Verify dataStateOf resolution
  assert(DeskC.dataStateOf({ unavailable: true }) === "UNAVAILABLE", "acceptance 2: unavailable flag resolves to UNAVAILABLE");
  assert(DeskC.dataStateOf({ build_degraded: true }) === "BUILD_DEGRADED", "acceptance 2: build_degraded flag resolves to BUILD_DEGRADED");
  assert(DeskC.dataStateOf({ duplicate_session: true }) === "DUPLICATE_SESSION", "acceptance 2: duplicate_session flag resolves to DUPLICATE_SESSION");
  assert(DeskC.dataStateOf({ wrong_session: true }) === "WRONG_SESSION", "acceptance 2: wrong_session flag resolves to WRONG_SESSION");
  assert(DeskC.dataStateOf({ stale: true }) === "STALE", "acceptance 2: stale flag resolves to STALE");
  assert(DeskC.dataStateOf({ insufficient: "12 sessions" }) === "MISSING", "acceptance 2: insufficient history resolves to MISSING");
  assert(DeskC.dataStateOf({ nullFields: { rvol20: "missing" } }) === "MISSING", "acceptance 2: null fields resolves to MISSING");
  assert(DeskC.dataStateOf({ symbol: "CLEAN" }) === "AVAILABLE", "acceptance 2: clean observation resolves to AVAILABLE");

  // -------------------------------------------------------------
  // Test Suite 2: Browser Live Monitor & Plan Acceptance (Acceptance 1, 3, 4)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 2: LIVE MONITOR RENDERING & BOUNDARIES ---");

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const htmlPath = "file:///" + path.resolve(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");

  await page.goto(htmlPath, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  // Acknowledge brief
  const ack = await page.$("#brief-ack");
  if (ack) await ack.click();

  // Test 2.1: Predeclared Plan Gating (Acceptance 1)
  // When no ACT plan is locked, Live Monitor is empty
  await page.evaluate(() => {
    window.__RTS_API.setMode("live");
  });

  const emptyNotice = await page.$eval('#live-lines [data-live-empty="true"]', el => el.textContent);
  assert(emptyNotice.includes("no predeclared ACT plans are locked"),
    "acceptance 1: Live Monitor shows empty state when 0 ACT plans are predeclared");

  // Lock decisions: WATCH on BAFNAPH, SKIP on GCSL, ACT on SANSERA (CONDITIONAL)
  await page.evaluate(() => {
    window.__RTS_API.setMode("eod");
    window.__RTS_API.command("watch", "BAFNAPH");
    window.__RTS_API.command("skip", "GCSL", { reason: "wide stop" });
    window.__RTS_API.command("act", "SANSERA", { planType: "CONDITIONAL" });
    window.__RTS_API.setMode("live");
  });

  // Check that ONLY SANSERA (the ACT plan) is in Live Monitor; BAFNAPH and GCSL are excluded
  const liveRows = await page.$$eval("[data-live-plan]", els => els.map(el => el.getAttribute("data-live-plan")));
  assert(liveRows.includes("SANSERA"), "acceptance 1: SANSERA (ACT plan) is accepted in Live Monitor");
  assert(!liveRows.includes("BAFNAPH"), "acceptance 1: BAFNAPH (WATCH) is NOT accepted in Live Monitor");
  assert(!liveRows.includes("GCSL"), "acceptance 1: GCSL (SKIP) is NOT accepted in Live Monitor");

  // Test 2.2: Five Declared Fields & Boundary Metadata (Acceptance 1)
  const sanseraRow = await page.$('[data-live-plan="SANSERA"]');
  assert(!!sanseraRow, "acceptance 1: Live Monitor plan row exists for SANSERA");

  if (sanseraRow) {
    const trigger = await sanseraRow.getAttribute("data-watch-trigger");
    const gap = await sanseraRow.getAttribute("data-watch-gap");
    const inv = await sanseraRow.getAttribute("data-watch-invalidation");
    const safety = await sanseraRow.getAttribute("data-watch-safety");
    const data = await sanseraRow.getAttribute("data-watch-data");

    assert(trigger === "hit" || trigger === "pending", `acceptance 1: reports declared trigger field (${trigger})`);
    assert(gap === "gap-through-no-chase" || gap === "none", `acceptance 1: reports declared gap field (${gap})`);
    assert(inv === "invalidated" || inv === "intact", `acceptance 1: reports declared invalidation field (${inv})`);
    assert(safety === "clear" || safety.startsWith("blocked:"), `acceptance 1: reports declared safety field (${safety})`);
    assert(data === "AVAILABLE", `acceptance 1: reports declared data state (${data})`);

    // Strict absence of order actions, broker integration, personal fills
    const orderAction = await sanseraRow.getAttribute("data-order-action");
    const brokerInteg = await sanseraRow.getAttribute("data-broker-integration");
    const impliedExec = await sanseraRow.getAttribute("data-implied-execution");
    const execState = await sanseraRow.getAttribute("data-execution-state");

    assert(orderAction === "none", "acceptance 1: data-order-action is strictly 'none'");
    assert(brokerInteg === "none", "acceptance 1: data-broker-integration is strictly 'none'");
    assert(impliedExec === "false", "acceptance 1: data-implied-execution is strictly 'false'");
    assert(execState === "PLANNED", "acceptance 1: executionState remains 'PLANNED'");

    const buttons = await sanseraRow.$$("button");
    assert(buttons.length === 0, "acceptance 1: row carries zero order buttons or execution triggers");
  }

  // Test 2.3: Consistency Across Surfaces (Acceptance 3)
  // Check that SANSERA carries planType CONDITIONAL in Live Monitor, EOD Desk, and Review
  const livePlanTag = await page.$eval('[data-live-plan="SANSERA"] [data-plan-tag]', el => el.textContent.trim());
  assert(livePlanTag === "CONDITIONAL", "acceptance 3: Live Monitor renders planType CONDITIONAL");

  // In EOD Desk
  await page.evaluate(() => {
    window.__RTS_API.setMode("eod");
    window.__RTS_API.setScreen("dossier");
    window.__RTS_STATE.pinned = "SANSERA";
    window.__RTS_API.setScreen("dossier");
  });
  const eodPlanTag = await page.$eval('[data-plan-tag="CONDITIONAL"]', el => el.textContent);
  assert(eodPlanTag.includes("CONDITIONAL"), "acceptance 3: EOD Desk dossier renders planType CONDITIONAL");

  // In Dispatch / Risk Review
  await page.evaluate(() => {
    window.__RTS_API.setScreen("dispatch");
  });
  const dispatchText = await page.$eval("#dispatch-journal", el => el.textContent);
  assert(dispatchText.includes("SANSERA") && dispatchText.includes("CONDITIONAL"),
    "acceptance 3: Risk Review dispatch journal records SANSERA with CONDITIONAL planType");

  // -------------------------------------------------------------
  // Test Suite 3: Offline Fixtures & Degraded States (Acceptance 2)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 3: OFFLINE FIXTURES & DATA STATES ---");

  await page.evaluate(() => {
    window.__RTS_API.setMode("live");
  });

  const fixturesToTest = [
    { id: "wrong_session", expectedData: "WRONG_SESSION", keyword: "WRONG SESSION" },
    { id: "duplicate_session", expectedData: "DUPLICATE_SESSION", keyword: "DUPLICATE SESSION" },
    { id: "build_degraded", expectedData: "BUILD_DEGRADED", keyword: "BUILD DEGRADED" },
    { id: "unavailable_source", expectedData: "UNAVAILABLE", keyword: "UNAVAILABLE SOURCE" },
    { id: "stale_source", expectedData: "STALE", keyword: "STALE" }
  ];

  for (const fix of fixturesToTest) {
    await page.evaluate((f) => {
      window.__RTS_API.setFixture(f);
    }, fix.id);

    const bannerText = await page.$eval('[data-component="live-fixture-notice"]', el => el.textContent);
    assert(bannerText.includes(fix.keyword), `acceptance 2: fixture ${fix.id} renders diagnostic banner with ${fix.keyword}`);
    assert(bannerText.includes(fix.expectedData), `acceptance 2: fixture ${fix.id} declares dataState ${fix.expectedData}`);

    const rowData = await page.$eval('[data-live-plan="SANSERA"]', el => el.getAttribute("data-watch-data"));
    assert(rowData === fix.expectedData, `acceptance 2: SANSERA watch row carries dataState ${fix.expectedData} under fixture ${fix.id}`);

    const rowText = await page.$eval('[data-live-plan="SANSERA"]', el => el.textContent);
    assert(rowText.includes("never fabricates a signal"),
      `acceptance 2: row explicitly states unapproved source never fabricates a signal under ${fix.id}`);
  }

  // Restore normal fixture
  await page.evaluate(() => {
    window.__RTS_API.setFixture("normal");
  });

  // -------------------------------------------------------------
  // Test Suite 4: Source Activation Parked in V95 (Acceptance 4)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 4: LIVE SOURCE ACTIVATION PARKED IN V95 ---");

  const sourceNotice = await page.$('[data-component="live-source"]');
  assert(!!sourceNotice, "acceptance 4: Live Monitor carries source notice component");

  if (sourceNotice) {
    const liveSrc = await sourceNotice.getAttribute("data-live-source");
    const execEv = await sourceNotice.getAttribute("data-execution-evidence");
    const broker = await sourceNotice.getAttribute("data-broker-integration");
    const text = await sourceNotice.textContent();

    assert(liveSrc === "unavailable", "acceptance 4: data-live-source is 'unavailable'");
    const parked = await sourceNotice.getAttribute("data-live-source-parked");
    assert(parked === "v95", "acceptance 4: live source is parked in v95");
    assert(execEv === "modeled", "acceptance 4: data-execution-evidence is 'modeled'");
    assert(broker === "none", "acceptance 4: data-broker-integration is 'none'");
    assert(text.includes("PARKED in V95"), "acceptance 4: notice states live source is PARKED in V95");
    assert(text.includes("Daily OHLC observations provide MODELED outcomes, never ACTUAL fill evidence"),
      "acceptance 4: notice states daily OHLC provides MODELED outcomes, never ACTUAL fill evidence");
    assert(text.includes("never fabricates a signal"),
      "acceptance 4: notice states absent or unapproved source never fabricates a signal");
  }

  await browser.close();

  console.log(`\n=== V25 TESTS COMPLETE: ${passed} PASSED, ${failed} FAILED ===`);
  if (failed > 0) {
    process.exit(1);
  }
}

run().catch(err => {
  console.error("FATAL ERROR in test suite:", err);
  process.exit(1);
});
