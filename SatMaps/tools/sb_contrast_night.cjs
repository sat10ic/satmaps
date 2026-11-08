/* Night Edition contrast check — design pack artboards (S-08, §6.2(d), 2026-09-29).
 *
 * CLI: node tools/sb_contrast_night.cjs [screens.html] [--json out.json]
 *
 * The product has no Night surface yet; "Night Edition" exists as artboards 15 (TODAY
 * Night) and 16 (Drawer Night) in design/previews/newsprint_screens.html, each a
 * `div.sm-artboard[data-theme="dark"]`. This measures every visible text node inside
 * each dark artboard with the SAME WCAG engine as sb_contrast.cjs (4.5 normal / 3.0
 * large) and exits 1 when a defect is present. Read-only.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--")) || "design/previews/newsprint_screens.html";
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const JSON_OUT = arg("json", "");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such file: " + ART); process.exit(2); }

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(2500);

  const result = await page.evaluate(() => {
    const parse = (c) => {
      const m = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\s*\)/i.exec(String(c || ""));
      if (!m) return null;
      return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
    };
    const lum = (c) => {
      const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
    };
    const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
    const over = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 });
    const bgOf = (el, stopAt) => {
      let n = el, acc = null;
      while (n && n.nodeType === 1) {
        const c = parse(getComputedStyle(n).backgroundColor);
        if (c && c.a > 0) acc = acc ? over(acc, c) : c;
        if (acc && acc.a >= 0.999) return acc;
        if (n === stopAt) break;
        n = n.parentElement;
      }
      const body = parse(getComputedStyle(document.body).backgroundColor);
      if (acc) return body ? over(acc, body) : acc;
      return body || { r: 255, g: 255, b: 255, a: 1 };
    };
    const hex = (c) => "#" + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("").toUpperCase();

    const frames = [...document.querySelectorAll('div[data-theme="dark"]')];
    const out = { frames: [] };
    for (const fr of frames) {
      const label = (fr.parentElement && fr.parentElement.querySelector(".sm-screen-title"))
        ? fr.parentElement.querySelector(".sm-screen-title").textContent.trim()
        : (fr.querySelector(".sm-label-strip") ? fr.querySelector(".sm-label-strip").textContent.trim() : "(unlabelled)");
      const nodes = [...fr.querySelectorAll("*")].filter((el) => {
        if (!el.getClientRects().length) return false;
        const cs = getComputedStyle(el);
        if (cs.visibility === "hidden" || cs.display === "none" || +cs.opacity === 0) return false;
        return [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 0);
      });
      const rows = [];
      for (const el of nodes) {
        const cs = getComputedStyle(el);
        const fg = parse(cs.color);
        if (!fg) continue;
        const bg = bgOf(el, fr);
        const fgEff = fg.a < 1 ? over(fg, bg) : fg;
        const size = parseFloat(cs.fontSize) || 13;
        const weight = parseInt(cs.fontWeight, 10) || 400;
        const large = size >= 24 || (size >= 18.66 && weight >= 700);
        const need = large ? 3.0 : 4.5;
        const cr = ratio(fgEff, bg);
        rows.push({ text: (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 42),
          tag: el.tagName.toLowerCase(), cls: String(el.className || "").slice(0, 40),
          fg: hex(fg), bg: hex(bg), size: +size.toFixed(1), ratio: +cr.toFixed(2), need,
          pass: cr >= need - 0.005 });
      }
      out.frames.push({ label, textNodes: rows.length,
        failures: rows.filter((r) => !r.pass).length,
        minRatio: rows.length ? Math.min(...rows.map((r) => r.ratio)) : null,
        failRows: rows.filter((r) => !r.pass).slice(0, 30),
        sample: rows.slice(0, 8) });
    }
    return out;
  });

  const SHOTS = arg("shots", "");
  if (SHOTS) {
    const dir = path.isAbsolute(SHOTS) ? SHOTS : path.join(REPO, SHOTS);
    fs.mkdirSync(dir, { recursive: true });
    const handles = await page.$$('div[data-theme="dark"]');
    for (let i = 0; i < handles.length; i++) {
      try { await handles[i].screenshot({ path: path.join(dir, "night_frame_" + (i + 1) + ".png") }); } catch (_) {}
    }
    console.log("shots -> " + dir);
  }
  await browser.close();

  const totalFails = result.frames.reduce((a, f) => a + f.failures, 0);
  const summary = { file: path.relative(REPO, ART), frames: result.frames.map((f) => ({ label: f.label, textNodes: f.textNodes, failures: f.failures, minRatio: f.minRatio })), totalFailures: totalFails };
  console.log(JSON.stringify(summary, null, 2));
  for (const f of result.frames) {
    if (f.failRows.length) {
      console.log("\n-- " + f.label + " failures --");
      for (const r of f.failRows) console.log(`  ${r.ratio} < ${r.need}  ${r.fg} on ${r.bg}  ${r.size}px  ${r.tag}.${r.cls}  "${r.text}"`);
    }
  }
  if (JSON_OUT) {
    const p = path.isAbsolute(JSON_OUT) ? JSON_OUT : path.join(REPO, JSON_OUT);
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, JSON.stringify({ summary, frames: result.frames }, null, 2));
    console.log("json -> " + p);
  }
  process.exit(totalFails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
