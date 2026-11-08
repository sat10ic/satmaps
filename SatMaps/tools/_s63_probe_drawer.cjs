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
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
  const out = await page.evaluate(() => {
    const t = typeof window.openDrawer;
    let opened = null;
    try { window.openDrawer("OMAXE"); } catch (e) { opened = "ERR " + e.message; }
    const d = document.getElementById("drawer");
    return { openDrawerType: t, opened, drawerOpen: d ? d.classList.contains("open") : null,
      dSym: (document.getElementById("d-symbol") || {}).textContent };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
