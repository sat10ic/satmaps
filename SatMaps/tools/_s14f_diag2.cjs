/* temp diagnostic #2: does mouseenter reach #masthead-ticker? what's at the point? */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2500);
  await page.evaluate(() => {
    window.__ev = { enter: 0, leave: 0, over: 0, out: 0 };
    const h = document.getElementById("masthead-ticker");
    h.addEventListener("mouseenter", () => window.__ev.enter++);
    h.addEventListener("mouseleave", () => window.__ev.leave++);
    h.addEventListener("mouseover", () => window.__ev.over++);
    h.addEventListener("mouseout", () => window.__ev.out++);
  });
  const tb = await page.locator("#masthead-ticker").boundingBox();
  console.log("ticker box:", JSON.stringify(tb));
  const pt = { x: Math.round(tb.x + tb.width / 2), y: Math.round(tb.y + tb.height / 2) };
  const at = await page.evaluate((p) => {
    const el = document.elementFromPoint(p.x, p.y);
    const chain = [];
    let n = el;
    while (n && chain.length < 5) { chain.push(n.tagName + "." + String(n.className).slice(0, 40)); n = n.parentElement; }
    return { el: el ? chain[0] : null, chain };
  }, pt);
  console.log("elementFromPoint at center:", JSON.stringify(at));
  // two-step move: topbar first, then into the ticker
  await page.mouse.move(pt.x, Math.max(2, Math.round(tb.y) - 6));
  await page.waitForTimeout(120);
  await page.mouse.move(pt.x, pt.y);
  await page.waitForTimeout(250);
  const s1 = await page.evaluate(() => ({
    ev: window.__ev,
    hover: !!document.querySelector("#masthead-ticker:hover"),
    t: (document.querySelector("#masthead-ticker .mtick-track") || {}).style ? document.querySelector("#masthead-ticker .mtick-track").style.transform : null
  }));
  await page.waitForTimeout(450);
  const s2 = await page.evaluate(() => ({
    ev: window.__ev,
    hover: !!document.querySelector("#masthead-ticker:hover"),
    t: document.querySelector("#masthead-ticker .mtick-track").style.transform
  }));
  console.log("s1:", JSON.stringify(s1));
  console.log("s2:", JSON.stringify(s2));
  console.log("paused?", s1.t === s2.t);
  await browser.close();
})().catch((e) => { console.error("FAIL: " + (e && e.stack || e && e.message)); process.exit(1); });
