/* tools/audit_step5_shots.cjs — step 5 verification captures & audit */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const SHOTS = path.join(ROOT, "views", "audit", "step5");

(async () => {
  fs.mkdirSync(SHOTS, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));
  page.on("console", (m) => { if (m.type() === "error") pageErrors.push("console.error: " + m.text()); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3000);

  // 1. Explore Menu Open
  await page.click(".explore-wrap button");
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SHOTS, "explore_menu.png") });

  // 2. Breadth Screen (8 blocks)
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth"));
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(SHOTS, "breadth_top.png") });
  await page.screenshot({ path: path.join(SHOTS, "breadth_full.png"), fullPage: true });

  const breadthAudit = await page.evaluate(() => {
    const blocks = document.querySelectorAll(".bc-block");
    const titles = [...document.querySelectorAll(".bc-block-title")].map(t => t.textContent.trim());
    const mbiRows = document.querySelectorAll(".bc-mbi-row").length;
    const canvases = document.querySelectorAll("#breadthwrap canvas").length;
    return {
      blockCount: blocks.length,
      titles,
      mbiRows,
      canvases
    };
  });
  console.log("Breadth audit:", JSON.stringify(breadthAudit, null, 2));

  // 3. All Setups Screen with Tabs
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("setups"));
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(SHOTS, "setups_ready.png") });

  // Click Almost tab
  await page.click('.radar-tab[data-tab="almost"]');
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SHOTS, "setups_almost.png") });

  // Click New Listings tab
  await page.click('.radar-tab[data-tab="new-listings"]');
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SHOTS, "setups_new_listings.png") });

  // 4. Data Health Screen
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("health"));
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(SHOTS, "data_health.png") });

  const healthAudit = await page.evaluate(() => {
    const wrap = document.getElementById("datahealthwrap");
    const age = wrap ? [...wrap.querySelectorAll(".dh-item")].find((e) => e.textContent.startsWith("Surveillance Age:")) : null;
    const d = (typeof DATA !== "undefined" && DATA) ? DATA : {};
    const session = d.session ? String(d.session) : null;
    const meta = d.intel && d.intel.meta ? d.intel.meta : null;
    const asOf = meta && meta.as_of ? String(meta.as_of) : null;
    const dates = Array.isArray(d.sessionDates) ? d.sessionDates.map(String) : [];
    const sourceI = asOf ? dates.indexOf(asOf) : -1;
    const sessionI = session ? dates.indexOf(session) : -1;
    const gap = sourceI >= 0 && sessionI >= 0 ? sessionI - sourceI : null;
    const ageText = age ? age.textContent : "";
    const warningCard = wrap ? [...wrap.querySelectorAll(".dh-card")].find((e) => {
      const h = e.querySelector("h3");
      return h && h.textContent.trim() === "Active Warnings";
    }) : null;
    const warningText = warningCard ? warningCard.innerText : "";
    const surfaceIds = ["map", "breadthwrap", "matrixwrap", "bubblewrap", "rrgwrap", "radarwrap", "trackwrap", "datahealthwrap", "screen-s1", "screen-s2", "screen-s3", "screen-s4"];
    const visibleSurfaces = surfaceIds.filter((id) => {
      const e = document.getElementById(id);
      if (!e) return false;
      const r = e.getBoundingClientRect();
      const s = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && s.display !== "none" && s.visibility !== "hidden";
    });
    const honest = !asOf || !session
      ? /unavailable/i.test(ageText)
      : gap === 0
        ? ageText.includes(asOf) && /aligned/i.test(ageText)
        : ageText.includes(asOf) && ageText.includes(session) && ageText.includes(String(gap)) && !/Aligned to session/i.test(ageText);
    const warningHonest = gap > 0
      ? warningText.includes(asOf) && warningText.includes(session) && warningText.includes(String(gap))
        && /surveillance feed/i.test(warningText) && /behind/i.test(warningText)
        && !/all market feeds and breadth series are nominal/i.test(warningText)
      : gap < 0
        ? warningText.includes(asOf) && warningText.includes(session) && warningText.includes(String(Math.abs(gap)))
          && /surveillance feed/i.test(warningText) && /ahead/i.test(warningText)
          && !/all market feeds and breadth series are nominal/i.test(warningText)
        : gap === 0
          ? !/surveillance feed.*(?:behind|ahead|unavailable)/i.test(warningText)
          : /surveillance feed.*unavailable/i.test(warningText);
    return {
      visible: !!wrap && getComputedStyle(wrap).display !== "none",
      text: wrap ? wrap.innerText : "",
      surveillanceAsOf: asOf,
      buildSession: session,
      sessionGap: gap,
      surveillanceAgeText: ageText,
      surveillanceAgeHonest: honest,
      warningText,
      surveillanceWarningHonest: warningHonest,
      visibleSurfaces,
      oneScreenOnly: visibleSurfaces.length === 1 && visibleSurfaces[0] === "datahealthwrap"
    };
  });
  if (!healthAudit.surveillanceAgeHonest) {
    pageErrors.push("Data Health surveillance age contradicts the payload: " + JSON.stringify(healthAudit));
  }
  if (!healthAudit.surveillanceWarningHonest) {
    pageErrors.push("Data Health Active Warnings contradict the surveillance age: " + JSON.stringify(healthAudit));
  }
  if (!healthAudit.oneScreenOnly) {
    pageErrors.push("Data Health renders more than its own screen: " + JSON.stringify(healthAudit.visibleSurfaces));
  }
  console.log("Health audit:", JSON.stringify(healthAudit, null, 2));

  console.log("Page errors during entire Step 5 audit:", pageErrors.length);
  if (pageErrors.length > 0) {
    console.error("Errors:", pageErrors);
  }

  await browser.close();
  process.exit(pageErrors.length > 0 ? 1 : 0);
})();
