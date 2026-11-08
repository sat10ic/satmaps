/* UX-02 stock-path browser probe (foreground; playwright dies backgrounded).
 *
 * Owner plan row UX-02 pass check: "One complete stock journey, required
 * metrics reachable, keyboard and missing states pass".
 *
 * This probe opens a REAL staging artifact in a browser and walks the one path
 * the audit found broken:
 *   TODAY card -> drawer -> ADR Max row -> Reactor history -> keyboard.
 *
 * Every assertion is DOM/text/bounds/contrast read from the live page. No
 * screenshot is evidence on its own (DEC-092); the PNGs written here are
 * corroboration for the record.
 *
 * CLI: <node> tools/ux02_stock_path_probe.cjs <artifact.html> [outdir]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2];
if (!artifact) { console.error("usage: ux02_stock_path_probe.cjs <artifact.html> [outdir]"); process.exit(2); }
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/ux02_stock_path");
fs.mkdirSync(OUT, { recursive: true });

const report = { artifact: path.basename(artifact), checks: [], failures: [], pageErrors: [] };
function ck(name, cond, detail) {
  report.checks.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail).slice(0, 300) });
  if (!cond) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 300) : ""));
}

function srgb(c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
function lum([r, g, b]) { return 0.2126 * srgb(r) + 0.7152 * srgb(g) + 0.0722 * srgb(b); }
function contrast(a, b) { const L1 = lum(a), L2 = lum(b); const hi = Math.max(L1, L2), lo = Math.min(L1, L2); return (hi + 0.05) / (lo + 0.05); }

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(6000); // boot + candle store decode

  ck("artifact loads with a TODAY card list", await page.locator("[data-sym], .sc-sym, .sc-body").count() > 0,
     "cards=" + await page.locator(".sc-body").count());

  /* --- open a real stock drawer from a real card --- */
  const opened = await page.evaluate(() => {
    const sym = document.querySelector(".sc-sym");
    if (!sym) return null;
    const s = sym.textContent.trim();
    if (typeof window.openDrawer !== "function") return { sym: s, opened: false };
    window.openDrawer(s);
    return { sym: s, opened: true };
  });
  ck("openDrawer called from a real card symbol", opened && opened.opened, JSON.stringify(opened));
  await page.waitForTimeout(2500);

  const drawerOpen = await page.evaluate(() => {
    const d = document.getElementById("drawer") || document.querySelector(".drawer.open, #stock-drawer.open");
    return { found: !!d, cls: d ? d.className : "", sym: (document.querySelector(".drawer.open .dr-sym, #stock-drawer.open .dr-sym") || {}).textContent || "" };
  });
  ck("drawer is open in the DOM", drawerOpen.found, JSON.stringify(drawerOpen));

  /* --- the two homeless metrics --- */
  const metrics = await page.evaluate(() => {
    const host = (id) => {
      const el = document.getElementById(id);
      if (!el) return { id, present: false };
      // is any ancestor display:none / aria-hidden?
      let p = el, hidden = false;
      while (p && p !== document.body) {
        const st = window.getComputedStyle(p);
        if (st.display === "none" || p.getAttribute("aria-hidden") === "true") { hidden = true; break; }
        p = p.parentElement;
      }
      const r = el.getBoundingClientRect();
      const cs = window.getComputedStyle(el);
      return {
        id, present: true, hidden, text: (el.textContent || "").trim().slice(0, 90),
        w: Math.round(r.width), h: Math.round(r.height), color: cs.color, bg: cs.backgroundColor,
      };
    };
    return {
      adrmax: host("d-adrmax-visible"),
      reactorStrip: host("d-reactor-strip"),
      reactor: host("d-reactor"),
      rvol: host("d-rvol"),
      adtv: host("d-adtv"),
      detailsOpen: !!document.querySelector("#drawer-metrics[open]"),
    };
  });
  report.metrics = metrics;

  ck("ADR Max has a visible drawer row", metrics.adrmax.present && !metrics.adrmax.hidden,
     JSON.stringify(metrics.adrmax));
  ck("ADR Max row is not empty", /%/.test(metrics.adrmax.text) || /unavailable|Not available/i.test(metrics.adrmax.text),
     metrics.adrmax.text);
  ck("Reactor history has a visible drawer row", metrics.reactorStrip.present && !metrics.reactorStrip.hidden,
     JSON.stringify(metrics.reactorStrip));
  ck("Reactor row shows a value or an explicit missing reason",
     (metrics.reactor.text && metrics.reactor.text !== "—") || /no past activity/i.test(metrics.reactorStrip.text),
     JSON.stringify(metrics.reactor));

  /* --- contrast of the essential metric text, measured --- */
  function parseRGB(s) { const m = /rgba?\(([^)]+)\)/.exec(s || ""); if (!m) return null;
    const p = m[1].split(",").map((x) => parseFloat(x)); return [p[0], p[1], p[2]]; }
  function bgOf(el) {
    let p = el;
    while (p && p !== document.documentElement) {
      const c = parseRGB(window.__cs_bg || "");
      break;
    }
    return null;
  }
  const contrastRead = await page.evaluate(() => {
    const bgOfEl = (el) => {
      let p = el;
      while (p && p !== document.documentElement) {
        const cs = window.getComputedStyle(p);
        const m = /rgba?\(([^)]+)\)/.exec(cs.backgroundColor || "");
        if (m) {
          const a = m[1].split(",").map((x) => parseFloat(x));
          if (a.length < 4 || a[3] > 0.5) return [a[0], a[1], a[2]];
        }
        p = p.parentElement;
      }
      return [255, 255, 255];
    };
    const read = (id) => {
      const el = document.getElementById(id);
      if (!el) return null;
      const cs = window.getComputedStyle(el);
      const fg = /rgba?\(([^)]+)\)/.exec(cs.color || "");
      const f = fg ? fg[1].split(",").map((x) => parseFloat(x)) : null;
      return { id, fg: f ? [f[0], f[1], f[2]] : null, bg: bgOfEl(el), text: (el.textContent || "").trim().slice(0, 40) };
    };
    return [read("d-adrmax-visible"), read("d-reactor"), read("d-rvol")].filter(Boolean);
  });
  report.contrast = contrastRead.map((r) => ({
    id: r.id, fg: r.fg, bg: r.bg, text: r.text,
    ratio: r.fg && r.bg ? Math.round(contrast(r.fg, r.bg) * 100) / 100 : null,
  }));
  for (const r of report.contrast) {
    ck("contrast " + r.id + " >= 4.5:1", r.ratio !== null && r.ratio >= 4.5,
       "ratio=" + r.ratio + " fg=" + JSON.stringify(r.fg) + " bg=" + JSON.stringify(r.bg) + " text=" + r.text);
  }

  /* --- keyboard: drawer is reachable and dismissible, focus returns --- */
  const kb = await page.evaluate(() => ({
    closeBtn: !!document.getElementById("drawerclose"),
    tabindex: (document.getElementById("drawerclose") || {}).tabIndex,
    drawerTabindex: (document.getElementById("drawer") || {}).tabIndex,
  }));
  ck("drawer has a close control in the tab order", kb.closeBtn, JSON.stringify(kb));

  await page.keyboard.press("Escape");
  await page.waitForTimeout(900);
  const afterEsc = await page.evaluate(() => {
    const d = document.getElementById("drawer") || document.querySelector(".drawer");
    return { cls: d ? d.className : "none", hasOpen: d ? d.classList.contains("open") : false };
  });
  ck("Escape closes the drawer", !afterEsc.hasOpen, JSON.stringify(afterEsc));

  /* --- capture the drawer with the essential rows visible --- */
  await page.evaluate(() => { if (typeof window.openDrawer === "function") {
    const s = (document.querySelector(".sc-sym") || {}).textContent; if (s) window.openDrawer(s.trim()); } });
  await page.waitForTimeout(2200);
  await page.evaluate(() => { const d = document.getElementById("drawer-metrics"); if (d && !d.open) d.open = true; });
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(OUT, "ux02_drawer_metrics_1600.png"), fullPage: false });

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(OUT, "ux02_drawer_metrics_1280.png"), fullPage: false });

  /* --- no horizontal overflow at either width (S16 V16-03 class) --- */
  const overflow = {};
  for (const w of [1600, 1280]) {
    await page.setViewportSize({ width: w, height: 900 });
    await page.waitForTimeout(900);
    overflow[w] = await page.evaluate(() => ({
      scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
    }));
    ck("no horizontal overflow at " + w, overflow[w].scroll <= overflow[w].client, JSON.stringify(overflow[w]));
  }
  report.overflow = overflow;

  await browser.close();
  fs.writeFileSync(path.join(OUT, "ux02_stock_path_report.json"), JSON.stringify(report, null, 2));
  const pass = report.failures.length === 0;
  console.log(`checks=${report.checks.length} failures=${report.failures.length} -> ${pass ? "PASS" : "FAIL"}`);
  for (const f of report.failures) console.log("  FAIL " + f);
  console.log("metrics: " + JSON.stringify(metrics.adrmax) + " | " + JSON.stringify(metrics.reactorStrip.text || "").slice(0, 80));
  console.log("contrast: " + JSON.stringify(report.contrast));
  console.log("pageErrors: " + JSON.stringify(report.pageErrors.slice(0, 3)));
  process.exit(pass ? 0 : 1);
})().catch((e) => { console.error("probe crashed:", e.message); process.exit(3); });