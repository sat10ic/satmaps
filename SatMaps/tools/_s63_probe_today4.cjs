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
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
  const out = await page.evaluate(() => {
    const row = document.querySelector('#today .today-p-row[data-sym="OMAXE"]');
    const chain = [];
    let n = row;
    while (n && n !== document.documentElement) {
      const st = getComputedStyle(n);
      chain.push({ tag: n.tagName, id: n.id || null, cls: String(n.className).slice(0, 60),
        display: st.display, vis: st.visibility, hidden: n.hidden, height: n.getBoundingClientRect().height });
      n = n.parentElement;
    }
    const tabs = Array.from(document.querySelectorAll("#today [data-today-tab], #today-rail [data-tab], #today button")).slice(0, 20).map((b) => (b.textContent || "").trim().slice(0, 30));
    return { chain, tabs, railId: document.getElementById("today-rail") ? document.getElementById("today-rail").className : null };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
