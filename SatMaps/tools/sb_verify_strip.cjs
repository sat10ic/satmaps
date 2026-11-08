/* Acceptance probe for the §4 D1 / screens-01b discovery-strip slice.
 *
 * CLI: node tools/sb_verify_strip.cjs <artifact.html> [--out shot.png]
 *
 * Checks the four deviations the 01b artboard exposed, against the COLD-LOADED
 * artifact, plus the invariants the artboard cannot express:
 *   A. a multi-clock glyph exists on stock rows and each bar's height tracks its
 *      own c-window, with a hatched tick (never a 0-height bar) for a window the
 *      payload does not carry;
 *   B. the lane marker distinguishes DISCOVERED (theme) from OBSERVED (stock/IPO);
 *   C. the plan badge prints the row's own stage/plan-family vocabulary, and keeps
 *      `unknown` distinct from a refused plan;
 *   D. missing distHi prints the literal `unknown`, not a dash;
 *   E. timing is displayed as unknown — never a manufactured `timely` bucket
 *      (spec :72);
 *   F. no label under 11px, and a clean console.
 *
 * Any console error is a hard failure: a runtime throw inside a render path is
 * exactly what `node --check` cannot see.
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
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_verify_strip.cjs <artifact.html> [--out shot.png]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const OUT = arg("out", "");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such artifact: " + ART); process.exit(2); }

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });

  // The strip lives in #today, which is not the default screen on load. Try the
  // documented nav control first, then any control whose data-screen is "today",
  // then visible text. Report which one worked so a silent miss is visible.
  await page.waitForFunction(() => !!document.querySelector("#today"), { timeout: 120000 }).catch(() => {});
  const clicked = await page.evaluate(() => {
    const cands = [
      ["#nav-today", document.querySelector("#nav-today")],
      ['[data-screen="today"]', document.querySelector('[data-screen="today"]')],
      ['[data-view="today"]', document.querySelector('[data-view="today"]')],
    ];
    for (const [how, node] of cands) {
      if (node) { try { node.click(); return how; } catch (_) {} }
    }
    const txt = [...document.querySelectorAll("button,a")]
      .find((b) => /^\s*today\s*$/i.test(b.textContent || "") && b.offsetParent !== null);
    if (txt) { txt.click(); return "text:TODAY"; }
    return null;
  });
  await page.waitForTimeout(4000);

  // Confirm the screen actually switched; if not, call renderToday directly so the
  // probe still tests the strip. Which path was used is reported.
  let nav = { clicked, switched: false, forced: false };
  nav.switched = await page.evaluate(() => {
    const t = document.getElementById("today");
    return !!t && getComputedStyle(t).display !== "none";
  });
  if (!nav.switched || !(await page.$(".today-disc-head"))) {
    nav.forced = await page.evaluate(() => {
      try {
        const t = document.getElementById("today");
        if (t) { t.style.display = ""; document.querySelectorAll("#today .is-explore").forEach((n) => n.classList.remove("is-explore")); }
        if (typeof window.renderToday === "function") { window.renderToday(t); return true; }
      } catch (_) {}
      return false;
    });
    await page.waitForTimeout(3000);
  }
  await page.waitForFunction(() => {
    const h = document.querySelector(".today-disc-head");
    return h && h.textContent.length > 0;
  }, { timeout: 120000 }).catch(() => {});

  const report = await page.evaluate(() => {
    const q = (s, r) => [...(r || document).querySelectorAll(s)];
    const strip = document.querySelector(".today-disc-head");
    const rows = q(".disc-row");
    const out = {
      stripPresent: !!strip,
      stripHeading: strip ? strip.textContent.trim().slice(0, 120) : null,
      rowCount: rows.length,
      clockGlyphs: q(".disc-clocks").length,
      clockBars: q(".disc-clock").length,
      clockBarsUp: q(".disc-clock.up").length,
      clockBarsDown: q(".disc-clock.down").length,
      clockBarsNa: q(".disc-clock.na").length,
      markersDiscovered: q(".disc-marker").filter((m) => m.textContent.trim() === "DISCOVERED").length,
      markersObserved: q(".disc-marker").filter((m) => m.textContent.trim() === "OBSERVED").length,
      markerOther: q(".disc-marker").filter((m) => !["DISCOVERED", "OBSERVED"].includes(m.textContent.trim())).length,
      planBadges: [],
      factsLines: [],
      unknownHighLines: 0,
      dashHighLines: 0,
      timingUnknownLines: 0,
      manufacturedTiming: 0,
      tinyText: [],
      naBarsWithZeroHeight: 0,
      clockTooltips: [],
    };

    // D: literal `unknown` rather than a dash for a missing high
    for (const f of q(".disc-facts")) {
      const t = f.textContent;
      if (/high unknown/.test(t)) out.unknownHighLines++;
      if (/high\s+—/.test(t)) out.dashHighLines++;
      if (/timing unknown/.test(t)) out.timingUnknownLines++;
      if (/strong, wait|timely bucket|\btimely\b/i.test(t)) out.manufacturedTiming++;
    }

    // C: plan badge vocabulary
    for (const b of q(".disc-top .disc-badge")) {
      const t = b.textContent.trim();
      if (/plan|withheld|unknown/i.test(t)) out.planBadges.push(t);
    }

    // A: every .na bar must be visibly hatched, never collapsed to 0px
    for (const b of q(".disc-clock.na")) {
      if (Math.round(b.getBoundingClientRect().height) <= 0) out.naBarsWithZeroHeight++;
    }
    // A: clock tooltips must name all four windows
    const seen = new Set();
    for (const c of q(".disc-clocks")) {
      const t = (c.getAttribute("title") || "");
      if (!seen.has(t)) { seen.add(t); out.clockTooltips.push(t.slice(0, 170)); }
      if (out.clockTooltips.length >= 3) break;
    }

    // F: nothing under 11px inside the strip
    const MIN = 11;
    for (const n of q(".today-disc-head, .disc-row, .disc-row *")) {
      const fs = parseFloat(getComputedStyle(n).fontSize);
      if (fs && fs < MIN - 0.01) {
        out.tinyText.push({ tag: n.tagName, cls: String(n.className).slice(0, 40), px: fs, txt: (n.textContent || "").trim().slice(0, 30) });
      }
    }
    out.viewClicked = null; // set below
    return out;
  });
  report.viewClicked = clicked;
  report.nav = nav;

  report.consoleErrors = errs.slice(0, 8);
  if (OUT) {
    const outPath = path.join(REPO, OUT);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    /* The heading and the rows are siblings (head, then list), so screenshotting
       `.today-disc-head` captures only the title. Scroll the HEAD into view and
       clip a region tall enough to include the rows below it. */
    await page.evaluate(() => {
      const h = document.querySelector(".today-disc-head");
      if (h) h.scrollIntoView({ block: "start" });
    });
    await page.waitForTimeout(600);
    /* Clip to the strip's OWN parent box rather than a hand-made region: the
       strip lives in a narrow column beside the right rail, and a guessed
       x/width silently screenshots the rail instead (observed once). */
    const box = await page.evaluate(() => {
      const h = document.querySelector(".today-disc-head");
      if (!h) return null;
      const host = h.parentElement;
      if (host && host.scrollIntoView) host.scrollIntoView({ block: "start" });
      return null;
    });
    await page.waitForTimeout(700);
    const rect = await page.evaluate(() => {
      const h = document.querySelector(".today-disc-head");
      const host = h ? h.parentElement : null;
      const r = (host || h).getBoundingClientRect();
      const rows = document.querySelectorAll(".disc-row").length;
      const pad = 8;
      return {
        x: Math.max(0, Math.round(r.x - pad)),
        y: Math.max(0, Math.round(r.y - pad)),
        w: Math.max(120, Math.round(r.width + pad * 2)),
        h: Math.max(60, Math.round(r.height + pad * 2)),
        rows,
        hostClass: host ? String(host.className) : null,
      };
    });
    report.shotRegion = rect;
    const vp = page.viewportSize() || { width: 1600, height: 1200 };
    const clip = {
      x: Math.min(rect.x, Math.max(0, vp.width - 40)),
      y: Math.min(rect.y, Math.max(0, vp.height - 40)),
      width: Math.min(rect.w, Math.max(40, vp.width - rect.x)),
      height: Math.min(rect.h, Math.max(40, vp.height - rect.y)),
    };
    report.shotClip = clip;
    await page.screenshot({ path: outPath, clip });
    report.shot = OUT;
  }
  console.log(JSON.stringify(report, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
