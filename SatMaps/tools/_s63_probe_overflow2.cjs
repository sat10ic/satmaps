"use strict";
const path = require("path");
const CAND = [
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  path.join(process.cwd(), "node_modules", "playwright"),
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  for (const f of process.argv.slice(2)) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await page.goto(URLF(f), { waitUntil: "load", timeout: 300000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
    await page.evaluate(() => { window.openDrawer("OMAXE"); });
    await page.waitForTimeout(700);
    const out = await page.evaluate(() => {
      const over = document.documentElement.scrollWidth - window.innerWidth;
      const drawer = document.getElementById("drawer");
      const dRect = drawer ? drawer.getBoundingClientRect().toJSON() : null;
      const facet = document.getElementById("d-obs-facet");
      let widest = null;
      if (over > 1) {
        let max = 0;
        for (const el of Array.from(document.querySelectorAll("body *"))) {
          const r = el.getBoundingClientRect();
          if (r.right > window.innerWidth + 2 && r.width > max) { max = r.width; widest = (el.id ? "#" + el.id : el.tagName + "." + String(el.className).slice(0, 40)) + " right=" + Math.round(r.right); }
        }
      }
      return { over, scrollWidth: document.documentElement.scrollWidth, dRect, facet: facet ? facet.getBoundingClientRect().toJSON() : null, widest };
    });
    console.log(path.basename(f), JSON.stringify(out));
    await page.close();
  }
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
