/* Diagnostic: what is actually inside the drawer chart area once a drawer is
   open, and do the fixture proposal symbols exist in the day's payload rows?
   Read-only — writes one JSON to stdout. */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const artifact = process.argv[2];
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", e => errs.push(String(e).slice(0, 200)));
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(800);

  const out = await page.evaluate((d) => {
    window.__SATMAPS_S69_PACK__ = d.pack || null;
    window.__SATMAPS_S69_REPORT__ = d.report || null;
    window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
    if (window.SatMapsAnalyst && window.SatMapsAnalyst.boot) window.SatMapsAnalyst.boot();
    const props = (Array.isArray((d.report || {}).proposals) ? d.report.proposals : [])
      .map(p => p.symbol || p.s || p.ticker).filter(Boolean);
    const rows = (window.DATA && DATA.rows) ? DATA.rows : [];
    const syms = rows.map(r => r.s || r.symbol).filter(Boolean);
    return {
      fixtureSymbols: props,
      payloadRowCount: rows.length,
      payloadSample: syms.slice(0, 5),
      matches: props.map(s => ({ s, inPayload: syms.includes(s) })),
    };
  }, FIX.ready);

  await page.evaluate(() => { if (window.openDrawer) window.openDrawer((window.DATA.rows[0] || {}).s); });
  await page.waitForTimeout(2200);

  const chart = await page.evaluate(() => {
    const wrap = document.getElementById("lux-chart-container");
    const sec = document.getElementById("drawer-chart-wrap");
    const info = (el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return {
        w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top),
        display: cs.display, visibility: cs.visibility,
        children: el.children.length,
        childTags: [...el.children].map(c => c.tagName + (c.className ? "." + String(c.className).slice(0, 30) : "")).slice(0, 6),
        canvases: el.querySelectorAll("canvas").length,
        svgs: el.querySelectorAll("svg").length,
      };
    };
    return {
      wrap: info(wrap), section: info(sec),
      sectionVisible: sec ? getComputedStyle(sec).display !== "none" && sec.getBoundingClientRect().height > 20 : false,
      drawerChartSectionRect: sec ? (r => ({ w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top) }))(sec.getBoundingClientRect()) : null,
      anyCanvasInDrawer: document.querySelectorAll("#drawer canvas").length,
      anySvgInDrawer: document.querySelectorAll("#drawer svg").length,
      luxhud: !!document.getElementById("luxhud"),
      lightweightChartsGlobal: typeof window.LightweightCharts,
    };
  });
  console.log(JSON.stringify({ out, chart, errs }, null, 2));
  await browser.close();
})().catch(e => { console.error("ERR", e); process.exit(2); });