const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const fileUrl = "file:///" + path.resolve(__dirname, "../market_map_2026-09-15.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const consoleErrors = [];
  page.on("pageerror", (e) => consoleErrors.push(e.message));

  await page.goto(fileUrl);
  await page.waitForTimeout(500);

  const results = {};

  // Check 1: Matrix view toggle and table rendering for Industry, Sub-Industry, and Sector grains
  const check1 = await page.evaluate(() => {
    const matrixBtn = document.querySelector('.viewmodes button[data-view="matrix"]');
    if (!matrixBtn) return { pass: false, reason: "matrix view button not found" };
    matrixBtn.click();

    const matrixWrap = document.getElementById("matrixwrap");
    const isVisible = matrixWrap && window.getComputedStyle(matrixWrap).display !== "none";
    const rows = document.querySelectorAll("#matrix-tbody tr");
    const indRowCount = rows.length;

    // Test switching to Sector grain
    const secBtn = document.querySelector('.grain-btn[data-grain="sector"]');
    secBtn.click();
    const secRowCount = document.querySelectorAll("#matrix-tbody tr").length;

    // Test switching to Sub-Industry grain
    const subBtn = document.querySelector('.grain-btn[data-grain="sub"]');
    subBtn.click();
    const subRowCount = document.querySelectorAll("#matrix-tbody tr").length;

    // Return back to industry grain
    document.querySelector('.grain-btn[data-grain="industry"]').click();

    const pass = isVisible && indRowCount > 20 && secRowCount >= 10 && subRowCount >= 100;
    return { pass, isVisible, indRowCount, secRowCount, subRowCount };
  });
  results["1_matrix_grains_render"] = check1;

  // Check 2: 5D Rank Deltas and State Tokens rendered on table rows
  const check2 = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#matrix-tbody tr"));
    let deltaCount = 0;
    let stateTokens = new Set();
    for (const r of rows) {
      const deltaEl = r.querySelector(".rk-up, .rk-down");
      if (deltaEl && deltaEl.textContent.trim() !== "—") deltaCount++;
      const stateEl = r.querySelector(".state-badge");
      if (stateEl) stateTokens.add(stateEl.textContent.trim());
    }
    const pass = deltaCount > 10 && (stateTokens.has("ACCEL") || stateTokens.has("PERSIST") || stateTokens.has("FADE") || stateTokens.has("DETER"));
    return { pass, deltaCount, stateTokens: Array.from(stateTokens) };
  });
  results["2_rank_deltas_and_state_tokens"] = check2;

  // Check 3: Matrix Column Sorting
  const check3 = await page.evaluate(() => {
    const nameHeader = document.querySelector('#matrixtable th[data-sort="name"]');
    nameHeader.click();
    const rowsA = Array.from(document.querySelectorAll("#matrix-tbody tr")).map(r => r.cells[0].textContent.trim());
    nameHeader.click();
    const rowsB = Array.from(document.querySelectorAll("#matrix-tbody tr")).map(r => r.cells[0].textContent.trim());
    const pass = rowsA.length > 0 && rowsA[0] !== rowsB[0];
    return { pass, firstA: rowsA[0], firstB: rowsB[0] };
  });
  results["3_matrix_column_sorting"] = check3;

  // Check 4: Global Search filters matrix and cards
  const check4 = await page.evaluate(() => {
    document.querySelector('.viewmodes button[data-view="cards"]').click();
    const initChips = document.querySelectorAll(".chip").length;

    const searchInput = document.getElementById("fb-search");
    searchInput.value = "tata";
    searchInput.dispatchEvent(new Event("input", { bubbles: true }));

    const filteredChips = document.querySelectorAll(".chip").length;

    document.querySelector('.viewmodes button[data-view="matrix"]').click();
    const filteredMatrixRows = document.querySelectorAll("#matrix-tbody tr").length;

    document.getElementById("fb-clear").click();
    const clearedMatrixRows = document.querySelectorAll("#matrix-tbody tr").length;

    const pass = initChips > 1000 && filteredChips < initChips && filteredChips > 0 && filteredMatrixRows < clearedMatrixRows;
    return { pass, initChips, filteredChips, filteredMatrixRows, clearedMatrixRows };
  });
  results["4_global_search_filtering"] = check4;

  // Check 5: Keyboard shortcut '/' focuses search, and exact symbol match + Enter opens dossier
  const check5 = await page.evaluate(() => {
    if (document.activeElement) document.activeElement.blur();
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    const focusedInput = document.activeElement === document.getElementById("fb-search");

    const searchInput = document.getElementById("fb-search");
    searchInput.value = "HDFCBANK";
    searchInput.dispatchEvent(new Event("input", { bubbles: true }));
    searchInput.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));

    const drawer = document.getElementById("drawer");
    const drawerOpen = drawer && drawer.classList.contains("open");
    const drawerSym = document.getElementById("d-symbol")?.textContent || "";

    const closeBtn = document.getElementById("d-close");
    if (closeBtn) closeBtn.click();
    document.getElementById("fb-clear").click();

    const pass = focusedInput && drawerOpen && drawerSym.includes("HDFCBANK");
    return { pass, focusedInput, drawerOpen, drawerSym };
  });
  results["5_keyboard_shortcut_and_exact_enter"] = check5;

  // Check 6: Liquidity Dimming and Hiding
  const check6 = await page.evaluate(() => {
    document.querySelector('.viewmodes button[data-view="cards"]').click();

    const dimmedChips = document.querySelectorAll(".chip.dimmed").length;
    const thinTags = document.querySelectorAll(".thin-tag").length;

    const hideRadio = document.querySelector('input[name="liqmode"][value="hide"]');
    hideRadio.click();
    const countWhenHidden = document.querySelectorAll(".chip").length;

    const dimRadio = document.querySelector('input[name="liqmode"][value="dim"]');
    dimRadio.click();
    const countWhenDimmed = document.querySelectorAll(".chip").length;

    const pass = dimmedChips > 50 && thinTags > 50 && countWhenHidden < countWhenDimmed;
    return { pass, dimmedChips, thinTags, countWhenHidden, countWhenDimmed };
  });
  results["6_liquidity_dim_and_hide"] = check6;

  // Check 7: Matrix Row Click navigates to Cards with hash, and Setup Badge click navigates to Radar
  const check7 = await page.evaluate(() => {
    document.querySelector('.viewmodes button[data-view="matrix"]').click();

    const setupBadge = document.querySelector("#matrix-tbody tr .setup-badge");
    let radarNavigated = false;
    if (setupBadge) {
      setupBadge.click();
      radarNavigated = window.getComputedStyle(document.getElementById("radarwrap")).display !== "none";
    }

    document.querySelector('.viewmodes button[data-view="matrix"]').click();
    const firstRow = document.querySelector("#matrix-tbody tr");
    firstRow.click();

    const cardsNavigated = window.getComputedStyle(document.getElementById("map")).display !== "none";
    const hasHash = window.location.hash.startsWith("#theme=");

    const pass = radarNavigated && cardsNavigated && hasHash;
    return { pass, radarNavigated, cardsNavigated, hasHash, hash: window.location.hash };
  });
  results["7_matrix_interactions_and_routing"] = check7;

  // Check 8: Global Reset Button resets filters
  const check8 = await page.evaluate(() => {
    document.getElementById("fb-search").value = "test";
    document.getElementById("filter-min-adtv").value = "10";
    document.querySelector('input[name="liqmode"][value="hide"]').checked = true;

    document.getElementById("fb-reset").click();

    const searchVal = document.getElementById("fb-search").value;
    const adtvVal = document.getElementById("filter-min-adtv").value;
    const dimChecked = document.querySelector('input[name="liqmode"][value="dim"]').checked;
    const statusText = document.getElementById("fb-status").textContent;

    const pass = searchVal === "" && adtvVal === "2" && dimChecked && statusText.includes("ADTV ≥ 2Cr");
    return { pass, searchVal, adtvVal, dimChecked, statusText };
  });
  results["8_filter_reset"] = check8;

  console.log(JSON.stringify(results, null, 2));
  if (consoleErrors.length) console.log("Console errors:", consoleErrors);
  else console.log("Console errors: none");

  await browser.close();
  const allPass = Object.values(results).every(r => r.pass);
  process.exit(allPass ? 0 : 1);
})();
