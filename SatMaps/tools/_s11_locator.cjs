/* S-11 locator: identify the E_market overlap pairs' elements (read-only).
 * CLI: node tools/_s11_locator.cjs <artifact.html> */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const argv = process.argv.slice(2);
const FILE = path.resolve(argv[0]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2200);
  await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("market"); } catch (e) {} });
  await page.waitForTimeout(1600);
  const out = await page.evaluate(() => {
    const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && parseFloat(s.opacity) > 0.05; };
    const sel = (e) => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + ("." + (String(e.className || "").split(" ")[0] || "x")) + ("." + (String(e.className || "").split(" ")[1] || ""));
    const all = [...document.querySelectorAll("body *")].filter(vis);
    const leaf = all.filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length));
    const txt = (e) => [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join(" ").trim();
    const labels = leaf.filter((e) => t4(e).length > 0 && t4(e).length < 40).map((e) => ({ t: t4(e), r: e.getBoundingClientRect(), s: sel(e), fs: getComputedStyle(e).fontSize }));
    function t4(e) { return txt(e); }
    const ov = [];
    for (let i = 0; i < labels.length && ov.length < 60; i++) for (let j = i + 1; j < labels.length; j++) {
      const a = labels[i].r, c = labels[j].r;
      const w = Math.min(a.right, c.right) - Math.max(a.left, c.left), h = Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top);
      if (w > 3 && h > 3 && w * h > 0.3 * Math.min(a.width * a.height, c.width * c.height)) {
        ov.push({ a: labels[i].t, b: labels[j].t, sa: labels[i].s, sb: labels[j].s, ra: [Math.round(a.left), Math.round(a.top), Math.round(a.width), Math.round(a.height)], rb: [Math.round(c.left), Math.round(c.top), Math.round(c.width), Math.round(c.height)], wa: Math.round(w), ha: Math.round(h) });
        if (ov.length >= 60) break;
      }
    }
    return { pairs: ov, leafCount: labels.length };
  });
  fs.writeFileSync("views/audit/_spec_loop/s11/locator.json", JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out, null, 2).slice(0, 3600));
  await b.close();
})();
