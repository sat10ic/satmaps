"use strict";
/* S-62 targeted detail captures: the five-row cause checklist and the
 * entry/episode outcome rows at true viewports (1600/1280), scrolled into view.
 * Supplementary to tools/s62_cold_review.cjs (whose evidence stays frozen).
 * Usage: node tools/s62_detail_shots.cjs <artifact.html>
 * Attribution-ID: attr-satmaps-s62-ep-graphic-parity-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s62");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s62_ep_graphic_parity_20261005_hermes_sub02.html");
const shots = [];
const errors = [];

(async () => {
  const browser = await chromium.launch({ headless: true });
  const capture = async (width, height) => {
    const page = await browser.newPage({ viewport: { width, height } });
    page.setDefaultTimeout(60000);
    page.on("pageerror", (e) => errors.push(`[${width}] ` + String(e).slice(0, 200)));
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
    const more = page.locator("#nav-more");
    if (await more.count()) await more.click();
    await page.locator('[data-screen="lab"]').click();
    const panel = page.locator("#lab-v1-artboard-ep");
    await panel.waitFor({ state: "visible" });
    // select a measured earnings event so the checklist shows Known rows too
    const pick = await page.evaluate(() => {
      const card = [...document.querySelectorAll(".lab-ep-event-card")].find((c) => c.dataset.state === "price_confirmed"
        && c.dataset.cause === "earnings");
      return card ? card.dataset.eventId : null;
    });
    await panel.locator(`.lab-ep-event-card[data-event-id='${pick}']`).click();
    await page.locator(".ep-chk-wrap").first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(OUT, `s62_product_detail_checklist_${width}.png`) });
    shots.push(`s62_product_detail_checklist_${width}.png`);
    await page.locator(".lab-ep-outcomes").first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(OUT, `s62_product_detail_outcomes_${width}.png`) });
    shots.push(`s62_product_detail_outcomes_${width}.png`);
    const chk = await page.locator("#lab-v1-artboard-ep .lab-ep-detail-body").evaluate((node) => ({
      states: node.dataset.chkStates, known: node.dataset.chkKnown,
      sum: node.querySelector(".ep-chk-sum span").textContent,
      outcomeStamps: [...node.querySelectorAll(".lab-ep-outcomes .ep-st")].map((s) => s.textContent.trim()),
      event: node.querySelector("h3").textContent,
    }));
    await page.close();
    return { width, pick, chk };
  };
  const at1600 = await capture(1600, 1000);
  const at1280 = await capture(1280, 800);
  await browser.close();
  console.log("S-62 detail shots:", JSON.stringify({ at1600, at1280, shots, errors }, null, 2));
  process.exit(errors.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
