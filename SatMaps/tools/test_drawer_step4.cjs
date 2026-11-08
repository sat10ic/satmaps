/* tools/test_drawer_step4.cjs — Step 4 Drawer verification & screenshot probe
 *
 * Checks:
 *   1. Opening any P row shows the drawer with 0 audit violations.
 *   2. Drawer height <= 1,000px with Details collapsed.
 *   3. Target price appears ONCE in text (in Alerts).
 *   4. Capture screenshots of 3 drawers (EP, Breakout, IPO) into views/audit/step4/.
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT_DIR = path.join(ROOT, "views", "audit", "step4");
fs.mkdirSync(OUT_DIR, { recursive: true });

(async () => {
  if (!fs.existsSync(ART)) {
    console.error("Artifact missing:", ART);
    process.exit(1);
  }

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });

  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));
  page.on("console", (m) => {
    if (m.type() === "error") pageErrors.push("console.error: " + m.text());
  });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3000);

  // Find candidate symbols
  const candidates = await page.evaluate(() => {
    const rows = window.DATA && window.DATA.rows ? window.DATA.rows : [];
    const epRow = rows.find((r) => r.epCatalyst || (r.setups && r.setups.some((s) => s.includes("EP"))) || r.planFamily === "EP") || rows[0];
    const boRow = rows.find((r) => (r.setups && r.setups.some((s) => s.includes("BREAKOUT") || s.includes("VCP"))) || r.planFamily === "BREAKOUT") || rows[1];
    const ipoRow = rows.find((r) => r.ipo || (r.listedSessions && r.listedSessions <= 90)) || rows[2];
    
    // Also check TODAY's P rows
    const pRows = Array.from(document.querySelectorAll("#today .today-p-row[data-symbol]")).map((el) => el.getAttribute("data-symbol"));

    return {
      ep: epRow ? epRow.s : null,
      breakout: boRow ? boRow.s : null,
      ipo: ipoRow ? ipoRow.s : null,
      pRows: pRows
    };
  });

  console.log("Found candidates:", JSON.stringify(candidates));

  const testList = [
    { sym: candidates.ep, label: "EP" },
    { sym: candidates.breakout, label: "breakout" },
    { sym: candidates.ipo, label: "IPO" }
  ];

  if (candidates.pRows && candidates.pRows.length > 0 && !testList.some((t) => t.sym === candidates.pRows[0])) {
    testList.push({ sym: candidates.pRows[0], label: "today_p_row" });
  }

  const results = [];
  let allPass = true;

  for (const item of testList) {
    if (!item.sym) continue;

    console.log(`Testing drawer for ${item.sym} (${item.label})...`);

    const evalRes = await page.evaluate((sym) => {
      window.openDrawer(sym);
      const drawer = document.getElementById("drawer");
      const det = document.getElementById("drawer-metrics");
      if (det) det.open = false; // ensure collapsed

      const rect = drawer.getBoundingClientRect();
      const scrollH = drawer.scrollHeight;
      const clientH = drawer.clientHeight;

      // Extract text content of drawer sections
      const whyText = document.getElementById("drawer-why")?.innerText || "";
      const planText = document.getElementById("drawer-plan")?.innerText || "";
      const alertsText = document.getElementById("drawer-alerts")?.innerText || "";
      const dropText = document.getElementById("drawer-drop")?.innerText || "";
      const actionsText = document.getElementById("drawer-actions")?.innerText || "";

      // Check target count across visible sections (excluding collapsed details)
      const targetMatches = (whyText + "\n" + planText + "\n" + alertsText + "\n" + dropText + "\n" + actionsText)
        .match(/target/gi) || [];

      // Check developer strings in drawer visible text
      const devRe = /\bn\s*=|vsNiftyPct|\brmvR\b|\bchopscore\b|\bMBI\b|--no-history|pctile|\bciLo\b|data-el=|schemaVersion|payload\.|function\s*\(|developer (text|note|string)|\bTODO\b|undefined|NaN/i;
      const devMatch = devRe.test(drawer.innerText);

      return {
        sym: sym,
        scrollH: scrollH,
        clientH: clientH,
        rectH: rect.height,
        targetMatchesCount: targetMatches.length,
        hasDevStrings: devMatch,
        whyText: whyText.slice(0, 100),
        planText: planText.slice(0, 150),
        alertsText: alertsText.slice(0, 100),
        dropText: dropText.slice(0, 80)
      };
    }, item.sym);

    await page.waitForTimeout(500);

    // Capture screenshot of the drawer
    const shotPath = path.join(OUT_DIR, `drawer_${item.label}_${item.sym}.png`);
    const drawerEl = await page.$("#drawer");
    if (drawerEl) {
      await drawerEl.screenshot({ path: shotPath });
      console.log(`Screenshot saved: ${shotPath}`);
    }

    const heightOk = evalRes.scrollH <= 1000;
    const targetOnce = evalRes.targetMatchesCount === 1; // "Target" appears only in Alerts (Line 3: 1R Target)
    const devOk = !evalRes.hasDevStrings;

    const pass = heightOk && targetOnce && devOk;
    if (!pass) allPass = false;

    results.push({
      sym: item.sym,
      label: item.label,
      height: evalRes.scrollH,
      heightOk: heightOk,
      targetMatchesCount: evalRes.targetMatchesCount,
      targetOnce: targetOnce,
      hasDevStrings: evalRes.hasDevStrings,
      pass: pass
    });
  }

  // Also test clicking a P row from #today directly
  const clickRes = await page.evaluate(async () => {
    const pRow = document.querySelector("#today .today-p-row");
    if (!pRow) return { ok: false, reason: "no P row on today" };
    pRow.click();
    const d = document.getElementById("drawer");
    return { ok: d && d.classList.contains("open"), sym: pRow.getAttribute("data-symbol") };
  });

  console.log("P-row click test:", JSON.stringify(clickRes));

  console.log("\nResults Summary:");
  console.log(JSON.stringify(results, null, 2));

  await browser.close();

  const outReport = path.join(ROOT, "design", "data", "STEP4_DRAWER_REPORT.json");
  fs.writeFileSync(outReport, JSON.stringify({ results, clickRes, pageErrors, allPass, timestamp: new Date().toISOString() }, null, 2));

  if (!allPass || pageErrors.length > 0) {
    console.error("FAIL: Drawer checks failed. Page errors:", pageErrors);
    process.exit(1);
  }

  console.log("ALL STEP 4 CHECKS PASSED!");
  process.exit(0);
})();
