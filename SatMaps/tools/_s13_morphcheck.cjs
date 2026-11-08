/* S-13 morph check: PRO (Numbers) mode chip -> drawer, x-position aware (read-only).
 * CLI: node tools/_s13_morphcheck.cjs <artifact.html>
 * Prints JSON: chip click result, drawer rect (left must be < viewport), morph trace kind,
 * overlay present mid-flight, reduced-motion instant path.
 */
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
  const browser = await chromium.launch();
  const out = { artifact: path.basename(FILE) };

  async function run(reduce) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: reduce ? "reduce" : "no-preference" });
    const page = await ctx.newPage();
    const errs = [];
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
    page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
    await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 20, { timeout: 90000 });
    await page.waitForTimeout(1000);
    // switch to NUMBERS (pro) mode via the real header toggle if present
    const mode = await page.evaluate(() => {
      const pro = document.getElementById("btn-mode-pro");
      if (pro && !pro.classList.contains("on")) pro.click();
      return { proOn: pro ? pro.classList.contains("on") : null, state: (window.STATE && window.STATE.mode) || null };
    });
    await page.waitForTimeout(700);
    const before = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      const r = d ? d.getBoundingClientRect() : null;
      return { drawer: r ? [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] : null, open: !!(d && d.classList.contains("open")) };
    });
    // click a real theme-card chip
    const clicked = await page.evaluate(() => {
      const chip = document.querySelector("#cards-map-slot .card .chip");
      if (!chip) return null;
      const r = chip.getBoundingClientRect();
      chip.click();
      return { sym: chip.getAttribute("data-symbol"), rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] };
    });
    // sample mid-flight (morph overlay + drawer rect while animating)
    const mid = [];
    for (let i = 0; i < 4; i++) {
      await page.waitForTimeout(120);
      mid.push(await page.evaluate(() => {
        const d = document.getElementById("drawer");
        const ov = document.querySelector("[data-satmaps-morph]");
        const r = d ? d.getBoundingClientRect() : null;
        return { ov: !!ov, drawerLeft: r ? Math.round(r.left) : null, open: !!(d && d.classList.contains("open")) };
      }));
    }
    await page.waitForTimeout(900);
    const after = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      const r = d ? d.getBoundingClientRect() : null;
      const M = window.SatMapsMotion;
      const tr = M && M.lastTrace ? M.lastTrace("card-drawer") : null;
      return {
        drawer: r ? [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] : null,
        open: !!(d && d.classList.contains("open")),
        display: d ? getComputedStyle(d).display : null,
        text: d ? (d.innerText || "").trim().slice(0, 90) : null,
        morphTrace: tr ? { kind: tr.kind, instant: !!tr.instant, frames: tr.samples ? tr.samples.length : null } : null,
        overlay: !!document.querySelector("[data-satmaps-morph]"),
        sym: (document.getElementById("d-symbol") || {}).textContent || null,
      };
    });
    out[reduce ? "reduced" : "normal"] = { mode, before, clicked, mid, after, errs };
    await ctx.close();
  }

  await run(false);
  await run(true);
  await browser.close();
  console.log(JSON.stringify(out, null, 2));
})();
