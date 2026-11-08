/* Micro-probe: header search button + topbar effective colours. Read-only. */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2200);
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("market"); } catch (e) {} });
  await page.waitForTimeout(1200);
  const out = await page.evaluate(() => {
    const g = (e) => { if (!e) return null; const c = getComputedStyle(e); const r = e.getBoundingClientRect(); return { rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)], bg: c.backgroundColor, color: c.color, border: c.borderColor }; };
    const btn = document.getElementById("header-search-button");
    const span = btn ? btn.querySelector("span") : null;
    const kbd = btn ? btn.querySelector("kbd") : null;
    const topbar = document.querySelector(".satmaps-topbar");
    const bodycs = getComputedStyle(document.body);
    return { topbar: g(topbar), btn: g(btn), span: g(span), kbd: g(kbd), bodyBg: bodycs.backgroundColor, htmlTheme: document.documentElement.getAttribute("data-theme") };
  });
  console.log(JSON.stringify(out, null, 2));
  await b.close();
})();
