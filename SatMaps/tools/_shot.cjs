// tools/_shot.cjs - screenshot helper used during the V00A visual build.
// Usage: node tools/_shot.cjs <file.html> <out.png> [width] [height] [selector]
"use strict";
const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NODE_MODULES = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NODE_MODULES, "playwright"));

(async () => {
  const [rel, out, w = "1440", h = "900", selector = ""] = process.argv.slice(2);
  const url = "file:///" + path.join(SATMAPS, rel).replace(/\\/g, "/");
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({
    viewport: { width: Number(w), height: Number(h) },
    deviceScaleFactor: 1,
    colorScheme: "light",
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errs.push("console: " + m.text()); });
  await page.goto(url, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(500);
  const target = selector ? await page.$(selector) : page;
  await (target || page).screenshot({ path: path.join(SATMAPS, out), fullPage: !selector });
  console.log("shot -> " + out);
  console.log("errors: " + (errs.length ? JSON.stringify(errs, null, 1) : "none"));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
