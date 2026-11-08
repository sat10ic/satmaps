"use strict";
/* S-62 quick probe: is the price-response diamond visible (not covered by the
   label background) on the staged artifact? Mechanical check only. */
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s62_ep_graphic_parity_20261005_hermes_sub01.html");

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.setDefaultTimeout(60000);
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
  const more = page.locator("#nav-more");
  if (await more.count()) await more.click();
  await page.locator('[data-screen="lab"]').click();
  await page.locator("#lab-v1-artboard-ep").waitFor({ state: "visible" });

  // pick the first MEASURED event card
  const firstMeasured = await page.evaluate(() => {
    const card = [...document.querySelectorAll(".lab-ep-event-card")].find((c) => c.dataset.state === "price_confirmed");
    return card ? card.dataset.eventId : null;
  });
  console.log("first measured event:", firstMeasured);
  await page.locator(`.lab-ep-event-card[data-event-id='${firstMeasured}']`).click();

  const probe = await page.locator(".lab-ep-detail-body svg.ep-chart").evaluate((svg) => {
    const resp = svg.querySelector(".resp");
    const box = resp.getBoundingClientRect();
    const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    const hit = document.elementFromPoint(cx, cy);
    const styles = getComputedStyle(resp);
    return {
      box: { x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) },
      fill: styles.fill, stroke: styles.stroke, visibility: styles.visibility, display: styles.display,
      hitTag: hit ? hit.tagName : null, hitClass: hit ? String(hit.getAttribute("class")) : null,
      hitIsResp: hit === resp,
      lane: svg.querySelector(".lane") ? true : false,
    };
  });
  console.log("big chart diamond probe:", JSON.stringify(probe, null, 2));

  const cardProbe = await page.locator(`.lab-ep-event-card[data-event-id='${firstMeasured}'] svg.ep-strip`).evaluate((svg) => {
    const resp = svg.querySelector(".resp");
    const box = resp.getBoundingClientRect();
    const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    const hit = document.elementFromPoint(cx, cy);
    return {
      box: { x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) },
      hitTag: hit ? hit.tagName : null, hitClass: hit ? String(hit.getAttribute("class")) : null, hitIsResp: hit === resp,
    };
  });
  console.log("card strip diamond probe:", JSON.stringify(cardProbe, null, 2));

  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
