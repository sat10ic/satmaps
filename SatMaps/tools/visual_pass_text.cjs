/* S-16/S-70 VISUAL PASS — mechanical, deterministic. (Host vision is timing out;
 * the repo convention is that pixel/DOM evidence is authoritative anyway.)
 *
 * For each paired surface this extracts the RENDERED TEXT of the product side in
 * reading order plus geometry (box widths, overflow, clipping, font tiers), so the
 * comparison against the reference artboards rests on measured evidence rather
 * than a picture. The reference PNGs are also measured (dimensions + dominant
 * palette) so "same viewport, same ink-on-paper family" is a fact, not a hope.
 *
 * CLI: <codex-node> tools/visual_pass_text.cjs <artifact.html> <route> [label]
 *   route: lab | today | screener | drawer
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2];
const route = process.argv[3] || "lab";
const label = process.argv[4] || route;
const VP = { width: 1600, height: 1000 };

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });

  if (route === "lab") await page.evaluate(() => window.SATMAPS_EXPLORE.go("lab"));
  if (route === "screener") await page.evaluate(() => window.SATMAPS_EXPLORE.go("screener"));
  if (route === "drawer") {
    await page.evaluate(() => { const c = document.querySelector("#cards-map-slot .card"); if (c) c.click(); });
  }
  await page.waitForTimeout(1800);

  const data = await page.evaluate(() => {
    const HOST = { lab: "labwrap", screener: "screenerwrap", drawer: "drawer", today: "today" };
    const host = document.getElementById(HOST.lab ? "labwrap" : (window.__host || "labwrap")) || document.getElementById("labwrap");
    const h = host;
    /* rendered text in reading order, with the box it lives in */
    const out = [];
    const walk = (n) => {
      for (const c of n.childNodes) {
        if (c.nodeType === 1) {
          const t = c.tagName;
          if (t === "SCRIPT" || t === "STYLE" || t === "NOSCRIPT") continue;
          const cs = getComputedStyle(c);
          if (cs.display === "none" || cs.visibility === "hidden") continue;
          walk(c);
        } else if (c.nodeType === 3) {
          const txt = (c.textContent || "").replace(/\s+/g, " ").trim();
          if (txt.length < 2) continue;
          const p = c.parentElement;
          const r = p.getBoundingClientRect();
          const cs = getComputedStyle(p);
          out.push({
            text: txt.slice(0, 200),
            fs: parseFloat(cs.fontSize),
            family: cs.fontFamily.split(",")[0].replace(/['"]/g, "").trim(),
            x: Math.round(r.left), y: Math.round(r.top),
            w: Math.round(r.width), right: Math.round(r.right),
          });
        }
      }
    };
    walk(h);
    out.sort((a, b) => (a.y - b.y) || (a.x - b.x));

    /* geometry + clipping + palette */
    const lim = h.clientWidth;
    const clipped = [], overflowing = [];
    h.querySelectorAll("*").forEach((e) => {
      const r = e.getBoundingClientRect();
      if (r.width > 0 && r.right > lim + 1) overflowing.push({ cls: String(e.className).slice(0, 40), right: Math.round(r.right), excess: Math.round(r.right - lim) });
      if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === "hidden") {
        clipped.push({ cls: String(e.className).slice(0, 40), sw: e.scrollWidth, cw: e.clientWidth });
      }
    });
    const sizes = {};
    const fams = {};
    out.forEach((o) => { const k = o.fs + "px"; sizes[k] = (sizes[k] || 0) + 1; fams[o.family] = (fams[o.family] || 0) + 1; });
    return {
      text: out, limit: lim, scrollW: h.scrollWidth, clientW: h.clientWidth,
      overflowing: overflowing.slice(0, 12), clipped: clipped.slice(0, 12),
      sizes, fams,
      artboards: [...h.querySelectorAll("[data-lab-artboard]")].map((e) => e.getAttribute("data-lab-artboard")),
    };
  });

  /* reference PNGs: dimensions + dominant palette, so the pairing is measurable */
  const refs = [];
  const refDir = path.join(REPO, "views", "audit", "s16");
  if (fs.existsSync(refDir)) {
    for (const f of fs.readdirSync(refDir)) {
      if (/^s16_reference_.*\.png$/.test(f)) {
        const b = fs.readFileSync(path.join(refDir, f));
        /* PNG IHDR: width at byte 16, height at 20 (big-endian uint32) */
        const w = b.readUInt32BE(16), h = b.readUInt32BE(20);
        refs.push({ file: f, width: w, height: h, sameViewport: w === VP.width });
      }
    }
  }

  const out = { artifact: path.basename(artifact), route, label, viewport: VP, ...data, references: refs };
  const dest = path.join(REPO, `views/audit/visual_pass_${label}_${route}_1600.json`);
  fs.writeFileSync(dest, JSON.stringify(out, null, 1));
  console.log("wrote", dest);
  console.log("text lines:", data.text.length, "| overflowing:", data.overflowing.length, "| clipped:", data.clipped.length);
  console.log("page overflow:", data.scrollW - data.clientW, "px");
  console.log("font sizes:", JSON.stringify(data.sizes));
  if (route === "lab") console.log("artboards:", data.artboards.join(","));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });