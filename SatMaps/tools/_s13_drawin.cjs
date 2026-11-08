/* S-13 stat-row draw-in check: the masthead >50DMA spark columns rise on the
 * load's first strip; reduced motion lands them instantly; numbers never animate.
 * CLI: node tools/_s13_drawin.cjs <artifact.html>   (prints JSON; read-only)
 */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");

const SAMPLE = () => {
  const svg = document.querySelector("#pulse-above50 .pulse-spark");
  if (!svg) return null;
  const cols = [...svg.querySelectorAll(".pulse-spark-col")];
  const rd = (el) => {
    const cs = getComputedStyle(el);
    return { t: cs.transform, o: cs.opacity, an: cs.animationName, ad: cs.animationDelay };
  };
  const pick = (i) => cols[i] ? rd(cols[i]) : null;
  return {
    n: cols.length,
    svgClass: svg.getAttribute("class"),
    first: pick(0), mid: pick(Math.floor(cols.length / 2)), last: pick(cols.length - 1),
    numText: (document.querySelector("#pulse-above50 .pulse-v") || {}).textContent || null,
  };
};

async function run(browser, reduce, out) {
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: reduce ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF, { waitUntil: "commit", timeout: 180000 });
  const samples = [];
  const t0 = Date.now();
  for (let i = 0; i < 40; i++) {
    let s = null;
    try { s = await page.evaluate(SAMPLE); } catch (_) {}
    if (s) { samples.push({ ms: Date.now() - t0, ...s }); if (samples.length >= 14) break; }
    await page.waitForTimeout(60);
  }
  await page.waitForTimeout(1100);
  const final = await page.evaluate(SAMPLE);
  await ctx.close();
  out[reduce ? "reduced" : "normal"] = { samples, final, errs };
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const out = { artifact: path.basename(FILE) };
  await run(browser, false, out);
  await run(browser, true, out);
  await browser.close();

  // verdicts
  const v = [];
  const nrm = out.normal || {};
  const sN = nrm.samples || [], sR = (out.reduced || {}).samples || [];
  const first = sN[0] || null;
  v.push(["spark present on cold load", !!first, first ? { n: first.n, cls: first.svgClass } : null]);
  const animated = sN.some((s) => s.first && s.first.an === "pulse-col-in" && s.first.t !== "none" && s.first.o !== "1");
  v.push(["columns animate on first strip (pulse-col-in)", animated, sN.slice(0, 5).map((s) => s.first && s.first.t).slice(0, 5)]);
  const staggered = sN.length >= 2 && sN.some((s, i) => i > 0 && s.last && sN[0].last && s.last.ad !== sN[0].last.ad) || (first && first.last && first.last.ad !== (first.first || {}).ad);
  v.push(["left-to-right stagger (per-column delay)", staggered, first ? { first: first.first && first.first.ad, last: first.last && first.last.ad } : null]);
  const settled = nrm.final && nrm.final.first && (nrm.final.first.t === "none" || /matrix\(1,\s*0,\s*0,\s*1/.test(nrm.final.first.t)) && nrm.final.first.o === "1";
  v.push(["settled at final state (no leftover transform)", settled, nrm.final ? { f: nrm.final.first, l: nrm.final.last } : null]);
  const r0 = sR[0] || null;
  const rInstant = !!r0 && r0.first && r0.first.an === "none";
  v.push(["reduced motion: animation not run (instant)", rInstant, r0 ? { an: r0.first && r0.first.an, t: r0.first && r0.first.t, o: r0.first && r0.first.o } : null]);
  const numStable = nrm.final && nrm.final.numText && sN.every((s) => s.numText === nrm.final.numText);
  v.push(["the number never animates (text constant)", !!numStable, nrm.final ? nrm.final.numText : null]);
  const errsAll = [...(nrm.errs || []), ...((out.reduced || {}).errs || [])];
  v.push(["no console/page errors", errsAll.length === 0, errsAll.slice(0, 4)]);

  out.checks = v.map(([name, pass, detail]) => ({ name, pass: !!pass, detail }));
  out.passed = out.checks.filter((c) => c.pass).length;
  out.failed = out.checks.length - out.passed;
  console.log(JSON.stringify(out, null, 2));
  process.exit(out.failed ? 1 : 0);
})();
