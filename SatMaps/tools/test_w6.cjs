const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const url = "file:///" + path.resolve(__dirname, "../market_map_2026-09-15.html").replace(/\\/g, "/");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto(url);
  await page.waitForTimeout(500);

  const results = {};

  // Check 1: Tape 4-Block Layout & Headings
  const check1 = await page.evaluate(() => {
    const strip = document.getElementById("regimestrip");
    if (!strip) return { pass: false, reason: "no regimestrip found" };
    const text = strip.textContent || "";
    const hasDir = text.includes("DIRECTION") && text.includes("median") && text.includes('adv/dec');
    const hasPart = text.includes("PARTICIPATION") && text.includes("breadth>50d") && text.includes("5d delta");
    const hasConv = text.includes("CONVICTION") && text.includes("Universe Vol:") && text.includes("med rVol");
    const hasRisk = text.includes("RISK") && text.includes("med ATRP") && text.includes("dispersion");
    const badgeRegime = document.querySelector(".tape-badge-regime")?.textContent || "";
    const badgeSlope = document.querySelector(".tape-badge-slope")?.textContent || "";
    const pass = hasDir && hasPart && hasConv && hasRisk && badgeRegime === "BEAR" && badgeSlope === "narrowing";
    return { pass, hasDir, hasPart, hasConv, hasRisk, badgeRegime, badgeSlope };
  });
  results["1_tape_4block_layout"] = check1;

  // Check 2: Breadth 60-Session Sparkline & Dynamic Flip Date
  const check2 = await page.evaluate(() => {
    const sparkline = document.querySelector(".tape-sparkline");
    const flipText = document.querySelector(".tape-flip-text")?.textContent || "";
    const poly = sparkline ? sparkline.querySelector("polyline") : null;
    const pts = poly ? poly.getAttribute("points") : "";
    const hasSvg = !!sparkline && pts.length > 10;
    const hasFlip = flipText.includes("flipped BEAR") && flipText.includes("2026-09-11");
    const pass = hasSvg && hasFlip;
    return { pass, hasSvg, hasFlip, ptsLen: pts.length, flipText };
  });
  results["2_sparkline_and_flip_date"] = check2;

  // Check 3: Empirical Base-Rate Disclosure Line
  const check3 = await page.evaluate(() => {
    const brText = document.getElementById("tape-baserate-text")?.textContent || "";
    const methodBtn = document.querySelector(".tape-method-btn")?.textContent || "";
    const hasText = brText.includes("BEAR") && brText.includes("NARROWING");
    const hasInsufficient = brText.includes("insufficient history") && brText.includes("n=0");
    const hasBaseline = brText.includes("Baseline across all states: 67.1%");
    const pass = hasText && hasInsufficient && hasBaseline && methodBtn.includes("method");
    return { pass, hasText, hasInsufficient, hasBaseline, brText, methodBtn };
  });
  results["3_empirical_base_rates"] = check3;

  // Check 4: Drawer Benchmark-Relative HUD
  const check4 = await page.evaluate(() => {
    window.openDrawer("RELIANCE");
    const bmHud = document.getElementById("d-bm-hud");
    const bmMetric = document.getElementById("d-bm-metric")?.textContent || "";
    const row = window.DATA.rows.find(r => r.s === "RELIANCE");
    const expected = row && row.rs63 !== null ? `${row.rs63 >= 0 ? "+" : ""}${row.rs63.toFixed(1)}pp` : "—";
    const pass = !!bmHud && bmMetric === expected && bmMetric.includes("pp");
    return { pass, sym: "RELIANCE", bmMetric, expected };
  });
  results["4_drawer_benchmark_hud"] = check4;

  // Check 5: In-Theme Rank & Theme Dynamics in Drawer
  const check5 = await page.goto(url).then(() => page.evaluate(() => {
    window.openDrawer("RELIANCE");
    const themeMeta = document.getElementById("d-theme-text")?.textContent || "";
    const themeRank = document.getElementById("d-theme-rank-text")?.textContent || "";
    const hasMeta = (themeMeta.includes("Petroleum") || themeMeta.includes("Refineries")) && themeMeta.includes("breadth") && themeMeta.includes("n=");
    const hasRank = themeRank.includes("by RS63") && themeRank.includes("by rVol") && themeRank.includes("#");
    const pass = hasMeta && hasRank;
    return { pass, themeMeta, themeRank };
  }));
  results["5_in_theme_rank_and_meta"] = check5;

  // Check 6: ACCEL5 Raw Value + Classification Arrow
  const check6 = await page.evaluate(() => {
    window.openDrawer("RELIANCE");
    const accelState = document.getElementById("d-accel-state")?.textContent || "";
    const pass = accelState.includes("→") && (accelState.includes("ACCEL") || accelState.includes("PERSIST") || accelState.includes("FADE") || accelState.includes("DETER") || accelState.includes("NEUTRAL"));
    return { pass, accelState };
  });
  results["6_accel5_raw_and_classification"] = check6;

  // Check 7: ADTV «thin Caveat in Drawer
  const check7 = await page.evaluate(() => {
    const thinRow = window.DATA.rows.find(r => r.adtvCr !== null && r.adtvCr < 2.0);
    const liquidRow = window.DATA.rows.find(r => r.adtvCr !== null && r.adtvCr >= 2.0);
    if (!thinRow || !liquidRow) return { pass: false, reason: "rows not found" };

    window.openDrawer(thinRow.s);
    const thinHtml = document.getElementById("d-adtv")?.innerHTML || "";
    const hasThinTag = thinHtml.includes("thin-tag");

    window.openDrawer(liquidRow.s);
    const liquidHtml = document.getElementById("d-adtv")?.innerHTML || "";
    const noThinTag = !liquidHtml.includes("thin-tag");

    const pass = hasThinTag && noThinTag;
    return { pass, thinSym: thinRow.s, hasThinTag, liquidSym: liquidRow.s, noThinTag };
  });
  results["7_adtv_thin_caveat"] = check7;

  // Check 8: Held History Coverage & Tactical Setups in Drawer
  const check8 = await page.evaluate(() => {
    const setupRow = window.DATA.rows.find(r => r.setups && r.setups.length > 0);
    const noSetupRow = window.DATA.rows.find(r => !r.setups || r.setups.length === 0);

    window.openDrawer(setupRow.s);
    const setupText = document.getElementById("d-setups-text")?.textContent || "";
    const histText = document.getElementById("d-history")?.textContent || "";

    window.openDrawer(noSetupRow.s);
    const noSetupText = document.getElementById("d-setups-text")?.textContent || "";

    const hasSetups = setupRow.setups.some(s => setupText.includes(s));
    const hasNoSetupsMsg = noSetupText.includes("none detected");
    const hasHist = histText.includes("sessions") && histText.includes("253");

    const pass = hasSetups && hasNoSetupsMsg && hasHist;
    return { pass, setupSym: setupRow.s, setupText, noSetupSym: noSetupRow.s, noSetupText, histText };
  });
  results["8_history_and_setups_display"] = check8;

  console.log(JSON.stringify(results, null, 2));
  console.log("Console errors during test:", errors.length ? errors.join("; ") : "none");
  await browser.close();
})();
