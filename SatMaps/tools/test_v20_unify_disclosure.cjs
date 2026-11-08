/**
 * test_v20_unify_disclosure.cjs
 * Comprehensive test suite for Node V20:
 * "Unify professional modes, disclosure and production approval rendering"
 */

const path = require("path");
const fs = require("fs");

const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));
const PROTO = path.join(SATMAPS, "design", "prototype");
const PAGE_URL = "file://" + path.join(PROTO, "rts_game.html").replace(/\\/g, "/");

async function run() {
  console.log("=== RUNNING V20 UNIFIED DISCLOSURE & MODES TESTS ===");

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1440, height: 900 });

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

  await page.goto(PAGE_URL, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  // -------------------------------------------------------------
  // Test Suite 1: Unified Disclosure Spec (T0/T1/T2) Across Surfaces & Modes
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 1: UNIFIED DISCLOSURE ACROSS SURFACES & MODES (Acceptance 1) ---");

  // Verify all 5 routes have defined T0/T1/T2 disclosure structures
  const routeTiers = await page.evaluate(() => {
    // Ack brief so surfaces are fully populated
    window.__RTS_API.acknowledgeBrief();
    window.__RTS_STATE.pinned = "BAFNAPH";

    const res = {};
    const routes = ["stack", "map", "dossier", "dispatch"];
    routes.forEach(r => {
      window.__RTS_API.setScreen(r);
      const root = r === 'stack' ? document.getElementById('screen-stack')
        : r === 'map' ? document.getElementById('screen-map')
        : r === 'dossier' ? document.getElementById('screen-dossier')
        : document.getElementById('screen-dispatch');

      res[r] = {
        hasT0: !!root.querySelector('[data-tier="t0"]'),
        hasT1: !!root.querySelector('[data-tier="t1"]'),
        hasT2: !!root.querySelector('[data-tier="t2"]'),
        t0Facts: Array.from(root.querySelectorAll('[data-tier="t0"] [data-fact]')).map(el => el.getAttribute('data-fact')),
        t1Facts: Array.from(root.querySelectorAll('[data-tier="t1"] [data-fact]')).map(el => el.getAttribute('data-fact')),
        t2Facts: Array.from(root.querySelectorAll('[data-tier="t2"] [data-fact]')).map(el => el.getAttribute('data-fact'))
      };
    });
    return res;
  });

  ['stack', 'map', 'dossier', 'dispatch'].forEach(r => {
    assert(routeTiers[r].hasT0, `acceptance 1: route ${r} renders standard T0 tier`);
    assert(routeTiers[r].hasT1, `acceptance 1: route ${r} renders standard T1 tier`);
    assert(routeTiers[r].hasT2, `acceptance 1: route ${r} renders standard T2 tier`);
    assert(routeTiers[r].t0Facts.includes('pillar-status'), `acceptance 1: route ${r} T0 contains pillar-status`);
    assert(routeTiers[r].t0Facts.includes('edge-count'), `acceptance 1: route ${r} T0 contains edge-count`);
    assert(routeTiers[r].t0Facts.includes('action'), `acceptance 1: route ${r} T0 contains action`);
    assert(routeTiers[r].t1Facts.includes('plan-verdict'), `acceptance 1: route ${r} T1 contains plan-verdict`);
  });

  // Verify Mode Invariance: T0/T1/T2 facts do not diverge between EOD, Live, and Weekend modes
  const modeInvariance = await page.evaluate(() => {
    const snap = () => {
      const out = {};
      window.__RTS_API.routes().forEach(r => {
        out[r] = JSON.stringify(window.__RTS_API.tiers(r));
      });
      return out;
    };
    window.__RTS_API.setMode("eod");
    const eod = snap();
    window.__RTS_API.setMode("live");
    const live = snap();
    window.__RTS_API.setMode("weekend");
    const weekend = snap();
    window.__RTS_API.setMode("eod");
    return {
      sameEodLive: JSON.stringify(eod) === JSON.stringify(live),
      sameEodWeekend: JSON.stringify(eod) === JSON.stringify(weekend)
    };
  });
  assert(modeInvariance.sameEodLive, "acceptance 1: disclosure tiers are identical between EOD and Live modes");
  assert(modeInvariance.sameEodWeekend, "acceptance 1: disclosure tiers are identical between EOD and Weekend modes");

  // Density Changes Layout Only (no evidence or policy gating)
  const densityParity = await page.evaluate(() => {
    window.__RTS_API.setScreen("dossier");
    window.__RTS_API.setDensity("pro");
    const proT1Open = document.querySelector('[data-tier="t1"]').open;
    const proFacts = Array.from(document.querySelectorAll('[data-fact]')).map(el => el.getAttribute('data-fact')).sort();

    window.__RTS_API.setDensity("beginner");
    const begT1Open = document.querySelector('[data-tier="t1"]').open;
    const begFacts = Array.from(document.querySelectorAll('[data-fact]')).map(el => el.getAttribute('data-fact')).sort();

    return {
      proT1Open,
      begT1Open,
      factsEqual: JSON.stringify(proFacts) === JSON.stringify(begFacts)
    };
  });
  assert(densityParity.proT1Open === true, "acceptance 1: pro density defaults T1 details to open");
  assert(densityParity.begT1Open === false, "acceptance 1: beginner density defaults T1 details to closed");
  assert(densityParity.factsEqual === true, "acceptance 1: beginner and pro densities expose the exact same fact set");

  // Settings Demotion (settings controls outside primary decisions)
  const settingsLocation = await page.evaluate(() => {
    const bar = document.getElementById("commandbar");
    const top = document.getElementById("topbar");
    const cmdBtns = Array.from(bar.querySelectorAll("button")).map(b => b.getAttribute("data-cmd"));
    const settingsInBar = bar.querySelector("select, #density-toggle, #motion-toggle, #fixture-select");
    const settingsInTop = top.querySelector("#fixture-select, #motion-toggle, #density-toggle, #mode-select");
    return {
      cmdBtns,
      hasSettingsInBar: !!settingsInBar,
      hasSettingsInTop: !!settingsInTop
    };
  });
  assert(settingsLocation.cmdBtns.includes("watch") && settingsLocation.cmdBtns.includes("act") && settingsLocation.cmdBtns.includes("skip"),
    "acceptance 1: primary decision bar contains WATCH, ACT, SKIP");
  assert(!settingsLocation.hasSettingsInBar, "acceptance 1: commandbar contains zero settings controls");
  assert(settingsLocation.hasSettingsInTop, "acceptance 1: settings reside in top chrome outside primary decisions");

  // -------------------------------------------------------------
  // Test Suite 2: Provenance & Production Approval Rendering (Acceptance 2)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 2: PROVENANCE & PRODUCTION APPROVAL RENDERING (Acceptance 2) ---");

  const approvalData = await page.evaluate(() => {
    window.__RTS_API.setScreen("dossier");
    const chips = Array.from(document.querySelectorAll('[data-component="composite-bars"] .ev-chip')).map(c => ({
      text: c.textContent,
      status: c.getAttribute('data-composite-status')
    }));

    const evStrip = Array.from(document.querySelectorAll('[data-component="evidence-strip"] [data-evidence-class]')).map(e => ({
      cls: e.getAttribute('data-evidence-class'),
      text: e.textContent
    }));

    const rmvHeader = document.querySelector('[data-component="rmv-history"] [data-approval-status]');
    const actHeader = document.querySelector('[data-component="activity-history"] [data-approval-status]');

    const pips = Array.from(document.querySelectorAll('.tier-pips .tpip')).map(p => ({
      p: p.getAttribute('data-p'),
      prov: p.getAttribute('data-prov')
    }));

    return {
      chips,
      evStrip,
      rmvStatus: rmvHeader ? rmvHeader.getAttribute('data-approval-status') : null,
      actStatus: actHeader ? actHeader.getAttribute('data-approval-status') : null,
      pips
    };
  });

  // Check composite chips
  const allowedStatuses = ["APPROVED", "EXPERIMENTAL", "INSUFFICIENT", "UNAVAILABLE"];
  approvalData.chips.forEach(c => {
    assert(allowedStatuses.includes(c.status), `acceptance 2: composite chip status is declared (${c.status})`);
    assert(c.text.includes(" · "), `acceptance 2: composite chip displays version provenance (${c.text})`);
  });

  // Check evidence classes
  const evClasses = approvalData.evStrip.map(e => e.cls);
  assert(evClasses.includes("approved"), "acceptance 2: evidence strip renders approved class");
  assert(evClasses.includes("raw"), "acceptance 2: evidence strip renders raw class");
  assert(evClasses.includes("unavailable"), "acceptance 2: evidence strip renders unavailable class");

  // Check RMV and Activity approval status chips
  assert(approvalData.rmvStatus === "APPROVED", "acceptance 2: RMV history displays APPROVED provenance (ledger registry - updated 2026-09-21)");
  assert(approvalData.actStatus === "INSUFFICIENT", "acceptance 2: Activity history displays INSUFFICIENT provenance");

  // Check all pillars carry non-null provenance
  approvalData.pips.forEach(p => {
    assert(p.prov && p.prov !== "null" && p.prov !== "", `acceptance 2: pillar ${p.p} carries provenance tag (${p.prov})`);
  });

  // Check removal of hidden duplicates and inspectability of raw evidence
  const rawInspectable = await page.evaluate(() => {
    const rawGrid = document.querySelector('.fx-grid');
    const cells = rawGrid ? rawGrid.querySelectorAll('.fx-cell').length : 0;
    const confidenceElements = document.querySelectorAll('[data-fact="confidence"], [data-confidence]');
    return {
      rawFieldsCount: cells,
      confidenceScoreFound: confidenceElements.length > 0
    };
  });
  assert(rawInspectable.rawFieldsCount >= 10, `acceptance 2: raw fields grid renders ${rawInspectable.rawFieldsCount} inspectable inputs at T2`);
  assert(!rawInspectable.confidenceScoreFound, "acceptance 2: duplicate/unsupported confidence NN/100 score is eliminated");

  // -------------------------------------------------------------
  // Test Suite 3: Live Monitor Composes V25 & Weekend Boundary (Acceptance 3)
  // -------------------------------------------------------------
  console.log("\n--- TEST SUITE 3: LIVE MONITOR BOUNDARIES & WEEKEND MODE (Acceptance 3) ---");

  // Acceptance 3: Live Monitor renders only predeclared ACT plans
  await page.evaluate(() => {
    window.__RTS_API.setMode("eod");
    window.__RTS_API.setScreen("stack");
    window.__RTS_API.command("watch", "BAFNAPH");
    window.__RTS_API.command("skip", "GCSL", { reason: "wide stop" });
    window.__RTS_API.command("act", "SANSERA", { planType: "CONDITIONAL" });
    window.__RTS_API.setMode("live");
  });

  const liveState = await page.evaluate(() => {
    const plans = Array.from(document.querySelectorAll("#live-lines [data-live-plan]")).map(el => ({
      sym: el.getAttribute("data-live-plan"),
      orderAction: el.getAttribute("data-order-action"),
      broker: el.getAttribute("data-broker-integration"),
      implied: el.getAttribute("data-implied-execution"),
      exec: el.getAttribute("data-execution-state")
    }));
    const src = document.querySelector('[data-component="live-source"]');
    return {
      plans,
      sourceUnavailable: src ? src.getAttribute("data-live-source") === "unavailable" : false,
      parkedV95: src ? src.getAttribute("data-live-source-parked") === "v95" : false
    };
  });

  assert(liveState.plans.length === 1 && liveState.plans[0].sym === "SANSERA",
    "acceptance 3: Live Monitor renders only predeclared ACT plan (SANSERA)");
  assert(liveState.plans[0].orderAction === "none", "acceptance 3: data-order-action is strictly 'none'");
  assert(liveState.plans[0].broker === "none", "acceptance 3: data-broker-integration is strictly 'none'");
  assert(liveState.plans[0].implied === "false", "acceptance 3: data-implied-execution is strictly 'false'");
  assert(liveState.sourceUnavailable, "acceptance 3: unapproved live source is UNAVAILABLE");
  assert(liveState.parkedV95, "acceptance 3: live source feed is PARKED in V95");

  // Test Weekend Mode boundary: forbids retrospective rewrite of decisions
  const weekendBoundary = await page.evaluate(() => {
    window.__RTS_API.setMode("weekend");
    const countBefore = window.__RTS_STATE.decisions.length;
    const res = window.__RTS_API.command("skip", "SANSERA", { reason: "regime" });
    const countAfter = window.__RTS_STATE.decisions.length;
    window.__RTS_API.setMode("eod");
    return {
      res,
      countBefore,
      countAfter,
      unchanged: countBefore === countAfter
    };
  });

  assert(weekendBoundary.res === false, "acceptance 3: command() returns false in weekend review mode");
  assert(weekendBoundary.unchanged, "acceptance 3: weekend review mode forbids retrospective decision rewrites");

  await browser.close();

  console.log(`\n=== V20 TESTS COMPLETE: ${passed} PASSED, ${failed} FAILED ===`);
  if (failed > 0) {
    process.exit(1);
  }
}

run().catch(err => {
  console.error("FATAL ERROR in V20 test suite:", err);
  process.exit(1);
});
