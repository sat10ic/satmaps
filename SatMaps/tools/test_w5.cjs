const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const fileUrl = "file:///" + path.resolve(__dirname, "../market_map_2026-09-15.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const consoleErrors = [];
  page.on("pageerror", (e) => consoleErrors.push(e.message));

  await page.goto(fileUrl);
  await page.waitForTimeout(500);

  const results = {};

  // Check 1: Radar Shortlist View Rendering and 4 Columns Capped at 8 by default
  const check1 = await page.evaluate(() => {
    const radarBtn = document.querySelector('.viewmodes button[data-view="radar"]');
    if (!radarBtn) return { pass: false, reason: "radar button missing" };
    radarBtn.click();

    const wrap = document.getElementById("radarwrap");
    const isVisible = wrap && window.getComputedStyle(wrap).display !== "none";
    const colEp = document.getElementById("col-ep");
    const colIpo = document.getElementById("col-ipo");
    const colPb = document.getElementById("col-pullback");
    const colSq = document.getElementById("col-squeeze");

    const epCount = colEp.querySelectorAll(".radar-card").length;
    const ipoCount = colIpo.querySelectorAll(".radar-card").length;
    const pbCount = colPb.querySelectorAll(".radar-card").length;
    const sqCount = colSq.querySelectorAll(".radar-card").length;

    // Check top 8 default cap
    const epCapped = epCount <= 8;
    const ipoCapped = ipoCount <= 8;
    const pbCapped = pbCount <= 8;
    const sqCapped = sqCount <= 8;

    const pass = isVisible && colEp && colIpo && colPb && colSq && epCapped && ipoCapped && pbCapped && sqCapped;
    return { pass, isVisible, epCount, ipoCount, pbCount, sqCount };
  });
  results["1_shortlist_render_and_top8_cap"] = check1;

  // Check 2: Position Sizing and Dynamic Calculation on Card Face
  const check2 = await page.evaluate(() => {
    const inpCap = document.getElementById("inp-capital");
    const inpRisk = document.getElementById("inp-risk-pct");
    const inpMax = document.getElementById("inp-max-exp");
    if (!inpCap || !inpRisk || !inpMax) return { pass: false, reason: "inputs missing" };

    const firstCard = document.querySelector(".radar-card");
    if (!firstCard) return { pass: false, reason: "no radar card found" };

    const initialSizeText = firstCard.querySelector(".rc-size-line")?.textContent || "";

    // Change capital to 10,00,000 and risk to 2.0%
    inpCap.value = "1000000";
    inpCap.dispatchEvent(new Event("change"));
    inpRisk.value = "2.0";
    inpRisk.dispatchEvent(new Event("change"));

    const updatedCard = document.querySelector(".radar-card");
    const updatedSizeText = updatedCard.querySelector(".rc-size-line")?.textContent || "";

    // Verify localStorage persistence
    const savedCap = localStorage.getItem("satmaps_capital");
    const savedRisk = localStorage.getItem("satmaps_risk_pct");

    const pass = initialSizeText !== "" && updatedSizeText !== "" && initialSizeText !== updatedSizeText &&
                 savedCap === "1000000" && savedRisk === "2";
    return { pass, initialSizeText, updatedSizeText, savedCap, savedRisk };
  });
  results["2_position_sizing_calculation_and_persistence"] = check2;

  // Check 3: Trigger / Stop / 1.5R Trade Levels on Card Face
  const check3 = await page.evaluate(() => {
    const cards = Array.from(document.querySelectorAll(".radar-card"));
    let validLevelsCount = 0;
    let sampleLevels = null;

    for (const card of cards) {
      const lvls = card.querySelectorAll(".rc-lvl");
      if (lvls.length === 3) {
        const trigText = lvls[0].querySelector(".lvl-val")?.textContent || "";
        const stopText = lvls[1].querySelector(".lvl-val")?.textContent || "";
        const r15Text = lvls[2].querySelector(".lvl-val")?.textContent || "";   // Phase 2b: the structural target column
        const trigDist = lvls[0].querySelector(".lvl-dist")?.textContent || "";
        const stopDist = lvls[1].querySelector(".lvl-dist")?.textContent || "";

        // Phase 2b: column 1 = trigger (+ signed distance, "+ means price must RISE"),
        // column 2 = stop (+ its ADR width and band word), column 3 = the structural
        // target (+ R:R, or "— / no structural target"). Assertion updated, not dropped.
        const tgtDist = lvls[2].querySelector(".lvl-dist")?.textContent || "";
        if (trigText.includes("₹") && stopText.includes("₹") && (r15Text.includes("₹") || r15Text.includes("—")) &&
            trigDist.includes("%") && stopDist.includes("ADR") && (tgtDist.includes("R:R") || tgtDist.includes("no structural target"))) {
          validLevelsCount++;
          if (!sampleLevels) {
            sampleLevels = { trigText, stopText, r15Text, trigDist, stopDist };
          }
        }
      }
    }

    const pass = validLevelsCount > 0 && sampleLevels !== null;
    return { pass, validLevelsCount, sampleLevels };
  });
  results["3_trade_levels_and_distance_percentages"] = check3;

  // Check 4: Setup Age, Newness Badges, and Hide Carried-Over Filter
  const check4 = await page.evaluate(() => {
    const newBadges = document.querySelectorAll(".badge-new");
    const ageBadges = document.querySelectorAll(".badge-age");
    const initialNewCount = newBadges.length;
    const initialAgeCount = ageBadges.length;

    const cbHide = document.getElementById("cb-hide-carried");
    if (!cbHide) return { pass: false, reason: "hide carried checkbox missing" };

    // Toggle hide carried-over
    cbHide.checked = true;
    cbHide.dispatchEvent(new Event("change"));

    const filteredAgeBadges = document.querySelectorAll(".badge-age");
    const filteredNewBadges = document.querySelectorAll(".badge-new");

    const pass = initialNewCount > 0 && filteredAgeBadges.length === 0 && filteredNewBadges.length > 0;

    // Reset toggle
    cbHide.checked = false;
    cbHide.dispatchEvent(new Event("change"));

    return { pass, initialNewCount, initialAgeCount, afterFilterAgeCount: filteredAgeBadges.length };
  });
  results["4_setup_age_badges_and_carried_over_filter"] = check4;

  // Check 5: Theme Context and Deterioration Warning
  const check5 = await page.evaluate(() => {
    const themeLines = Array.from(document.querySelectorAll(".rc-theme-line"));
    let themesWithRank = 0;
    let sampleThemeText = "";
    let deterWarnCount = 0;

    themeLines.forEach(tl => {
      const txt = tl.textContent || "";
      if (txt.includes("theme #")) {
        themesWithRank++;
        if (!sampleThemeText) sampleThemeText = txt;
      }
      if (tl.querySelector(".theme-warn")) {
        deterWarnCount++;
      }
    });

    const pass = themesWithRank > 0;
    return { pass, themesWithRank, deterWarnCount, sampleThemeText };
  });
  results["5_theme_context_and_deter_warning"] = check5;

  // Check 6: Squeeze Detector ETF Elimination
  const check6 = await page.evaluate(() => {
    const sqCol = document.getElementById("col-squeeze");
    const sqCards = Array.from(sqCol.querySelectorAll(".radar-card"));
    const sqSymbols = sqCards.map(c => c.getAttribute("data-sym"));

    const etfSymbols = ["LIQUIDBEES", "ELIQUID", "HDFCLIQUID", "CASHIETF", "NIFTYBEES", "GOLDBEES", "SILVERBEES"];
    const foundEtfs = sqSymbols.filter(s => etfSymbols.includes(s));

    // Also check ATRP >= 1.5% condition in window.DATA.rows
    const sqRows = window.DATA.rows.filter(r => r.setups && r.setups.includes("SQUEEZE"));
    const belowMinAtrp = sqRows.filter(r => (r.atrp20 || 0) < 1.5);

    const pass = foundEtfs.length === 0 && belowMinAtrp.length === 0 && sqRows.length > 0;
    return { pass, sqNamesCount: sqRows.length, foundEtfs, belowMinAtrpCount: belowMinAtrp.length };
  });
  results["6_squeeze_detector_etf_elimination"] = check6;

  // Check 7: Itemised Suppression Bar Breakdown
  const check7 = await page.evaluate(() => {
    const suppEl = document.getElementById("shortlist-suppression");
    const text = suppEl ? suppEl.textContent : "";

    const hasSuppressed = text.includes("suppressed:");
    const hasAdtv = text.includes("sub-threshold ADTV");
    const hasEtf = text.includes("ETFs");
    const hasRankCut = text.includes("below rank cut");

    const pass = hasSuppressed && hasAdtv && hasEtf && hasRankCut;
    return { pass, text };
  });
  results["7_itemised_suppression_breakdown"] = check7;

  // Check 8: Keyboard Navigation and Drawer Prev/Next/Copy
  const check8 = await page.evaluate(() => {
    // Dispatch 'j' keydown
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "j" }));
    const focusedCard1 = document.querySelector(".radar-card.focused");
    const sym1 = focusedCard1 ? focusedCard1.getAttribute("data-sym") : null;

    // Dispatch 'Enter' to open drawer
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    const drawer = document.getElementById("drawer");
    const drawerOpen1 = drawer && drawer.classList.contains("open");
    const drawerSym1 = document.getElementById("d-symbol")?.textContent || "";

    // Click 'next' button in drawer
    const btnNext = document.getElementById("btn-next-sym");
    if (btnNext) btnNext.click();
    const drawerSym2 = document.getElementById("d-symbol")?.textContent || "";

    // Verify copy levels button exists
    const btnCopy = document.getElementById("btn-copy-levels");
    const hasCopyBtn = btnCopy !== null;

    // Verify drawer sizing HUD
    const sizeHud = document.getElementById("tp-size-hud");
    const hasSizeHud = sizeHud && sizeHud.textContent.includes("POSITION AT");

    const pass = focusedCard1 !== null && drawerOpen1 && drawerSym1 === sym1 &&
                 drawerSym2 !== "" && hasCopyBtn && hasSizeHud;

    return { pass, sym1, drawerSym1, drawerSym2, hasCopyBtn, hasSizeHud };
  });
  results["8_keyboard_navigation_and_drawer_controls"] = check8;

  console.log(JSON.stringify(results, null, 2));
  if (consoleErrors.length) console.log("Console errors:", consoleErrors);
  else console.log("Console errors: none");

  await browser.close();
  const allPass = Object.values(results).every(r => r.pass);
  process.exit(allPass ? 0 : 1);
})();
