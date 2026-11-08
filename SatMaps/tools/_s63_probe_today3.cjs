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
  const before = await page.evaluate(() => {
    const t = document.getElementById("today");
    const row = document.querySelector("#today .today-p-row");
    const st = t ? getComputedStyle(t) : null;
    return { todayDisplay: st ? st.display : null, todayVis: st ? st.visibility : null,
      todayHidden: t ? t.hidden : null, todayParent: t && t.parentElement ? t.parentElement.id : null,
      rowDisplay: row ? getComputedStyle(row).display : null,
      activeNav: Array.from(document.querySelectorAll(".satmaps-nav-tab.is-active")).map((b) => b.textContent.trim()),
      navTodayClass: document.getElementById("nav-today").className,
      screens: Array.from(document.querySelectorAll("[data-screen]")).slice(0, 12).map((b) => b.getAttribute("data-screen")) };
  });
  await page.locator("#nav-today").click();
  await page.waitForTimeout(700);
  const after = await page.evaluate(() => {
    const t = document.getElementById("today");
    const row = document.querySelector("#today .today-p-row");
    const st = t ? getComputedStyle(t) : null;
    const host = document.querySelector("#today .today-disc-list");
    return { todayDisplay: st ? st.display : null, todayHidden: t ? t.hidden : null,
      rowVisible: row ? !!(row.offsetParent || row.getClientRects().length) : null,
      hostDisplay: host ? getComputedStyle(host).display : null,
      bodyClass: document.body.className, htmlClass: document.documentElement.className,
      todayRect: t ? t.getBoundingClientRect().toJSON() : null,
      scrollY: window.scrollY, docH: document.documentElement.scrollHeight };
  });
  console.log(JSON.stringify({ before, after }, null, 1));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
