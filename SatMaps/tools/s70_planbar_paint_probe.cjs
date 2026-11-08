/*
 * S-70 / V70-03 PAINT probe.  DEC-092: DOM presence is not paint.
 *
 * The orch24 capture contains ZERO pixels of --down (#C8102E) and ZERO pixels of
 * --up (#007A50) even though `.an-pb-risk{fill:var(--down)}` and
 * `.an-pb-reward{fill:var(--up)}` are present and solid in the embedded CSS and
 * the DOM probe finds both rects.  Either the rects are not painted (zero size,
 * collapsed, or an ancestor clips them) or they are painted outside the captured
 * region.  This probe measures the rendered result:
 *   - computed geometry of every plan-bar rect (x/y/w/h in CSS px)
 *   - computed fill + opacity on the rect, the svg and every ancestor
 *   - whether the element has a painted box (getBoundingClientRect, clientWidth,
 *     getScreenCTM, isConnected)
 *   - whether the sheet is horizontally scrolled such that the bar is off-view
 * plus a Pillow pixel sample of the actual screenshot, run by the caller against
 * the reported bounding box.
 *
 * CLI: <node> tools/s70_planbar_paint_probe.cjs <artifact.html> [outdir] [fixtures.json]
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70/paintprobe");
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });

  /* same labelled-fixture injection shape the cold review uses */
  const d = FIX.ready;
  await page.evaluate((doc) => {
    window.__SATMAPS_S69_PACK__ = doc.pack || null;
    window.__SATMAPS_S69_REPORT__ = doc.report || null;
    window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach((n) => n.parentNode && n.parentNode.removeChild(n));
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, d);
  await page.waitForTimeout(400);
  await page.evaluate(() => { const b = document.getElementById("btn-open-briefing"); if (b) b.click(); });
  await page.waitForTimeout(700);

  const info = await page.evaluate(() => {
    const svgs = Array.from(document.querySelectorAll(".an-planbar-svg"));
    const rects = Array.from(document.querySelectorAll(".an-pb-risk, .an-pb-reward"));
    const chain = [];
    let n = document.querySelector(".an-planbar-svg");
    while (n && chain.length < 16) {
      const cs = getComputedStyle(n);
      chain.push({
        tag: n.tagName.toLowerCase(),
        id: n.id || "",
        cls: String((n.getAttribute && n.getAttribute("class")) || "").slice(0, 80),
        opacity: cs.opacity, visibility: cs.visibility, display: cs.display,
        overflowX: cs.overflowX, overflowY: cs.overflowY,
        transform: cs.transform, clipPath: cs.clipPath, filter: cs.filter, zIndex: cs.zIndex,
        contentVisibility: cs.contentVisibility,
      });
      n = n.parentElement;
    }
    const shape = (el) => {
      const cs = getComputedStyle(el);
      const bb = el.getBoundingClientRect();
      const ctm = el.getScreenCTM ? el.getScreenCTM() : null;
      return {
        cls: el.getAttribute("class"),
        fill: cs.fill, fillOpacity: cs.fillOpacity, opacity: cs.opacity,
        display: cs.display, visibility: cs.visibility,
        attrX: el.getAttribute("x"), attrW: el.getAttribute("width"),
        attrY: el.getAttribute("y"), attrH: el.getAttribute("height"),
        bb: { x: +bb.x.toFixed(2), y: +bb.y.toFixed(2), w: +bb.width.toFixed(2), h: +bb.height.toFixed(2) },
        ctm: ctm ? { a: ctm.a, d: ctm.d, e: ctm.e, f: ctm.f } : null,
        isConnected: el.isConnected,
      };
    };
    const sheet = document.getElementById("analyst-sheet");
    const sv = sheet ? getComputedStyle(sheet) : null;
    return {
      planbars: document.querySelectorAll(".an-planbar").length,
      svgs: svgs.length,
      rects: rects.map(shape),
      svgInfo: svgs.slice(0, 3).map((s) => {
        const bb = s.getBoundingClientRect();
        const cs = getComputedStyle(s);
        return {
          viewBox: s.getAttribute("viewBox"),
          client: { w: s.clientWidth, h: s.clientHeight },
          bb: { x: +bb.x.toFixed(2), y: +bb.y.toFixed(2), w: +bb.width.toFixed(2), h: +bb.height.toFixed(2) },
          display: cs.display, height: cs.height, width: cs.width,
          overflow: cs.overflow, preserveAspectRatio: s.getAttribute("preserveAspectRatio"),
        };
      }),
      chain,
      sheet: sheet ? {
        scrollW: sheet.scrollWidth, clientW: sheet.clientWidth,
        scrollH: sheet.scrollHeight, clientH: sheet.clientHeight,
        display: sv.display, overflow: sv.overflow, overflowX: sv.overflowX,
        overflowY: sv.overflowY, maxH: sv.maxHeight, height: sv.height,
        transform: sv.transform,
      } : null,
      pageScroll: { scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth },
    };
  });

  const shot = path.join(OUT, "s70_planbar_paint_1600.png");
  await page.screenshot({ path: shot });
  const report = { artifact, at: new Date().toISOString(), info, consoleErrors: errs };
  fs.writeFileSync(path.join(OUT, "s70_planbar_paint_report.json"), JSON.stringify(report, null, 2));
  await browser.close();
  console.log(JSON.stringify({
    planbars: info.planbars, svgs: info.svgs, rects: info.rects, svgInfo: info.svgInfo,
    sheet: info.sheet, pageScroll: info.pageScroll, consoleErrors: errs,
    chain: info.chain.slice(0, 8),
  }, null, 2));
})();
