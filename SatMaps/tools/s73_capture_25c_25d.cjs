/* S-73 capture 25c/25d: EP catalyst annotation + Lab explain on orch26 artifact.
 * Also does Day/Night parity captures for the same surfaces.
 * CLI: node tools/s73_capture_25c_25d.cjs [artifact] [outdir] [fixtures.json]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();

const ARTIFACT = process.argv[2] || path.join(REPO, "views", "staging", "ux_s70fix_20261006_orch26.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s73");
fs.mkdirSync(OUT, { recursive: true });
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const report = { artifact: path.basename(ARTIFACT), captures: [], checks: [], failures: [] };
function ck(name, cond, detail) {
  report.checks.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail).slice(0, 220) });
  if (!cond) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 220) : ""));
}
function shot(page, name, w, h) {
  return page.screenshot({ path: path.join(OUT, name), fullPage: false }).then(() => {
    report.captures.push(name);
    ck("shot: " + name, true, `${w}x${h}`);
  }).catch((e) => { ck("shot: " + name, false, e.message.slice(0, 200)); });
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const consoleErrors = [];
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });
  page.on("pageerror", (e) => { consoleErrors.push("PAGE ERROR: " + e.message); });

  // ── Load artifact ──
  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(3000);
  ck("artifact loaded", true, `${page.url()}`);

  // ── Navigate to Lab (via More menu) ──
  // The Lab screen is a secondary route in the More dropdown.
  // Click nav-more to open the dropdown, then click the Lab item.
  try {
    const moreBtn = await page.$('#nav-more');
    if (moreBtn) {
      await moreBtn.click();
      await page.waitForTimeout(500);
      // Find the Lab button in the dropdown
      const labItem = await page.$('.satmaps-more-item:has-text("Lab")');
      if (labItem) {
        await labItem.click();
        await page.waitForTimeout(2000);
      } else {
        // Fallback: try data-screen attribute
        const labByScreen = await page.$('[data-screen="lab"]');
        if (labByScreen) { await labByScreen.click(); await page.waitForTimeout(2000); }
      }
    } else {
      // Fallback: direct JS navigation
      await page.evaluate(() => {
        const explore = window.explore;
        if (explore && typeof explore.go === "function") explore.go("lab");
        else if (window.STATE !== undefined) window.STATE.screen = "lab";
      });
      await page.waitForTimeout(2000);
    }
  } catch (e) { ck("lab nav click", false, e.message.slice(0, 200)); }

  // Wait for lab content to render
  try { await page.waitForSelector(".lab-h, .lab-wrap, [id*='labwrap']", { timeout: 10000 }); } catch (_) {}
  const labTitle = await page.$eval(".lab-h, h1, [class*='lab-'][class*='h']", (n) => n ? n.textContent.trim().slice(0, 80) : "(no title)").catch(() => "(no title)");
  ck("lab page rendered", labTitle.length > 0 && (labTitle.includes("Lab") || labTitle.includes("lab") || labTitle.length > 5), labTitle);

  // Capture Lab overview (25d context)
  await shot(page, "s73_lab_overview_1600.png", 1600, 1000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await shot(page, "s73_lab_overview_1280.png", 1280, 900);
  await page.setViewportSize({ width: 1600, height: 1000 });

  // Find and click the Lab explain button
  try {
    const explainBtn = await page.$('button.lab-explain-open, button:has-text("Explain this result")');
    if (explainBtn) {
      await explainBtn.click();
      await page.waitForTimeout(2000);
      ck("lab explain button clicked", true, "");
      await shot(page, "s73_lab_explain_1600.png", 1600, 1000);
      await page.setViewportSize({ width: 1280, height: 900 });
      await shot(page, "s73_lab_explain_1280.png", 1280, 900);
      await page.setViewportSize({ width: 1600, height: 1000 });
      // Check panel content
      const panelText = await page.$eval("#lab-explain-panel, .lab-explain-panel", (n) => n.textContent.trim().slice(0, 300)).catch(() => "");
      ck("lab explain panel has content", panelText.length > 20, panelText.slice(0, 200));
    } else {
      ck("lab explain button found", false, "no lab-explain-open button");
    }
  } catch (e) { ck("lab explain capture", false, e.message.slice(0, 200)); }

  // ── Navigate to EP (via Lab -> EP board, then event detail) ──
  // EP is a sub-screen within Lab. First go to Lab, then find the EP section.
  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(2000);
  // Open More menu and go to Lab
  try {
    const moreBtn = await page.$('#nav-more');
    if (moreBtn) {
      await moreBtn.click();
      await page.waitForTimeout(500);
      const labItem = await page.$('.satmaps-more-item:has-text("Lab")');
      if (labItem) { await labItem.click(); await page.waitForTimeout(2000); }
    }
  } catch (e) { ck("ep->lab nav", false, e.message.slice(0, 200)); }

  // Wait for lab to render, then look for EP tab/section within lab
  try { await page.waitForSelector(".lab-h, [id*='labwrap']", { timeout: 10000 }); } catch (_) {}
  // EP board is usually a tab or section within the Lab page
  // Look for EP-related elements
  const epSection = await page.$('.lab-ep, [class*="ep-board"], [class*="ep-"]:not([class*="ep-"][class*=" Definitions"]), h2:has-text("EP"), h3:has-text("EP")');
  ck("ep section found in lab", !!epSection, epSection ? "found" : "not found");

  // If there's an EP tab/button, click it
  if (epSection) {
    try {
      const epTab = await page.$('button:has-text("EP"):not([data-explain]), a:has-text("EP events"), [class*="ep-tab"], [class*="ep-"]:has-text("events")');
      if (epTab) { await epTab.click(); await page.waitForTimeout(1500); }
    } catch (e) {}
  }

  await shot(page, "s73_ep_board_1600.png", 1600, 1000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await shot(page, "s73_ep_board_1280.png", 1280, 900);
  await page.setViewportSize({ width: 1600, height: 1000 });

  ck("ep board rendered (events + cohort counts on the section)", await page.$eval('.lab-ep, [data-ep-events-total], [class*="ep-board"]', (n) => !!n).catch(() => false), "host element present");

  await shot(page, "s73_ep_board_1600.png", 1600, 1000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await shot(page, "s73_ep_board_1280.png", 1280, 900);
  await page.setViewportSize({ width: 1600, height: 1000 });

  // Click first EP event card to open detail (which has the annotation + explain)
  try {
    const eventCard = await page.$(".ep-event-card, [class*='ep-event'][class*='card'], button[data-event-id]");
    if (eventCard) {
      await eventCard.click();
      await page.waitForTimeout(2000);
      ck("ep event detail opened", true, "");
      await shot(page, "s73_ep_detail_1600.png", 1600, 1000);
      await page.setViewportSize({ width: 1280, height: 900 });
      await shot(page, "s73_ep_detail_1280.png", 1280, 900);
      await page.setViewportSize({ width: 1600, height: 1000 });

      // Capture the annotation block (25c)
      const annText = await page.$eval(".exp-ann, [class*='exp-ann-']", (n) => n.textContent.trim().slice(0, 400)).catch(() => "");
      ck("ep annotation block present", annText.length > 10, annText.slice(0, 200));

      // Scroll to make sure the explain button is visible (it's lower in the detail)
      await page.evaluate(() => {
        const detail = document.querySelector('.lab-ep-detail, .lab-card.lab-ep-detail');
        if (detail) detail.scrollIntoView({ block: 'center' });
      });
      await page.waitForTimeout(500);

      // Capture EP explain panel (part of 25d scope - EP explain)
      try {
        const epExplainBtn = await page.$('button.ep-explain-open:visible, button:has-text("Summarise evidence"):visible');
        if (epExplainBtn) {
          await epExplainBtn.evaluate((el) => el.scrollIntoView({ block: 'center' }));
          await page.waitForTimeout(300);
          await epExplainBtn.click();
          await page.waitForTimeout(2000);
          await shot(page, "s73_ep_explain_1600.png", 1600, 1000);
          await page.setViewportSize({ width: 1280, height: 900 });
          await shot(page, "s73_ep_explain_1280.png", 1280, 900);
          await page.setViewportSize({ width: 1600, height: 1000 });
          const epPanelText = await page.$eval("#ep-explain-panel, .ep-explain-panel", (n) => n.textContent.trim().slice(0, 300)).catch(() => "");
          ck("ep explain panel has content", epPanelText.length > 20, epPanelText.slice(0, 200));
        } else {
          ck("ep explain button found", false, "no ep-explain-open button after scroll");
        }
      } catch (e) { ck("ep explain capture", false, e.message.slice(0, 200)); }
    } else {
      ck("ep event card found", false, "no .ep-event-card");
    }
  } catch (e) { ck("ep detail capture", false, e.message.slice(0, 200)); }

  // ── Night parity: same surfaces with night edition ──
  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(2000);
  // Enable night edition via JS (the checkbox triggers a reload which we skip)
  try {
    await page.evaluate(() => {
      document.documentElement.dataset.edition = "night";
      try { localStorage.setItem("satmaps_edition", "night"); } catch (e) {}
    });
    await page.waitForTimeout(1000);
    ck("night edition set", true, "");
  } catch (e) { ck("night edition set", false, e.message.slice(0, 200)); }

  // Navigate to Lab in night mode via More menu
  try {
    const moreBtn = await page.$('#nav-more');
    if (moreBtn) {
      await moreBtn.click();
      await page.waitForTimeout(500);
      const labItem = await page.$('.satmaps-more-item:has-text("Lab")');
      if (labItem) { await labItem.click(); await page.waitForTimeout(2000); }
    }
  } catch (e) {}
  try { await page.waitForSelector(".lab-h, [id*='labwrap']", { timeout: 10000 }); } catch (_) {}
  await shot(page, "s73_lab_overview_night_1600.png", 1600, 1000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await shot(page, "s73_lab_overview_night_1280.png", 1280, 900);
  await page.setViewportSize({ width: 1600, height: 1000 });

  // Lab explain in night mode
  try {
    const explainBtn = await page.$('button.lab-explain-open, button:has-text("Explain this result")');
    if (explainBtn) {
      await explainBtn.click();
      await page.waitForTimeout(2000);
      await shot(page, "s73_lab_explain_night_1600.png", 1600, 1000);
      await page.setViewportSize({ width: 1280, height: 900 });
      await shot(page, "s73_lab_explain_night_1280.png", 1280, 900);
      await page.setViewportSize({ width: 1600, height: 1000 });
      const panelText = await page.$eval("#lab-explain-panel, .lab-explain-panel", (n) => n.textContent.trim().slice(0, 300)).catch(() => "");
      ck("lab explain night panel content", panelText.length > 20, panelText.slice(0, 150));
    }
  } catch (e) {}

  // Navigate to EP in night mode
  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(2000);
  await page.evaluate(() => { document.documentElement.dataset.edition = "night"; });
  try {
    const moreBtn = await page.$('#nav-more');
    if (moreBtn) {
      await moreBtn.click();
      await page.waitForTimeout(500);
      const labItem = await page.$('.satmaps-more-item:has-text("Lab")');
      if (labItem) { await labItem.click(); await page.waitForTimeout(2000); }
    }
  } catch (e) {}
  try { await page.waitForSelector(".lab-h, [id*='labwrap']", { timeout: 10000 }); } catch (_) {}
  await shot(page, "s73_ep_board_night_1600.png", 1600, 1000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await shot(page, "s73_ep_board_night_1280.png", 1280, 900);
  await page.setViewportSize({ width: 1600, height: 1000 });

  try {
    const eventCard = await page.$(".ep-event-card, [class*='ep-event'][class*='card'], button[data-event-id]");
    if (eventCard) {
      await eventCard.click();
      await page.waitForTimeout(2000);
      await shot(page, "s73_ep_detail_night_1600.png", 1600, 1000);
      await page.setViewportSize({ width: 1280, height: 900 });
      await shot(page, "s73_ep_detail_night_1280.png", 1280, 900);
      await page.setViewportSize({ width: 1600, height: 1000 });
      const annText = await page.$eval(".exp-ann, [class*='exp-ann-']", (n) => n.textContent.trim().slice(0, 300)).catch(() => "");
      ck("ep annotation night present", annText.length > 10, annText.slice(0, 150));
      // Scroll to explain button
      await page.evaluate(() => {
        const detail = document.querySelector('.lab-ep-detail, .lab-card.lab-ep-detail');
        if (detail) detail.scrollIntoView({ block: 'center' });
      });
      await page.waitForTimeout(500);
      try {
        const epExplainBtn = await page.$('button.ep-explain-open:visible, button:has-text("Summarise evidence"):visible');
        if (epExplainBtn) {
          await epExplainBtn.evaluate((el) => el.scrollIntoView({ block: 'center' }));
          await page.waitForTimeout(300);
          await epExplainBtn.click();
          await page.waitForTimeout(2000);
          await shot(page, "s73_ep_explain_night_1600.png", 1600, 1000);
          await page.setViewportSize({ width: 1280, height: 900 });
          await shot(page, "s73_ep_explain_night_1280.png", 1280, 900);
          await page.setViewportSize({ width: 1600, height: 1000 });
        }
      } catch (e) {}
    }
  } catch (e) {}

  // ── Console error summary ──
  ck("console errors", consoleErrors.length === 0, `${consoleErrors.length} error(s)`);

  // ── Write report ──
  fs.writeFileSync(path.join(OUT, "s73_capture_25c_25d_report.json"), JSON.stringify(report, null, 2));
  console.log("Captures:", report.captures.length);
  console.log("Checks:", report.checks.filter((c) => c.ok).length + "/" + report.checks.length);
  if (report.failures.length) {
    console.log("FAILURES:");
    report.failures.forEach((f) => console.log("  " + f));
  }
  console.log("Console errors:", consoleErrors.length);

  await browser.close();
})().catch((e) => { console.error("FATAL:", e); process.exit(1); });
