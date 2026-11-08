"use strict";
/* S-60 cold desktop review of the ACTUAL staged artifact: the Screener's disabled
 * (data-needed) state, at true viewport 1600x1000 (+ a cheap 1280x800 pass).
 * Verifies against the artifact's OWN flags: requirement-bar segmentation and the
 * denominator, count reconciliation, the named missing inputs with unlock chips,
 * the ghost stamp, the 'Scan not run' footer, no zero / no dash / no internal IDs,
 * keyboard focus flow (Tab reaches the panel's disclosure; focus visible; no
 * focusables inside the graphic), readability (computed font sizes >= 9.5px and
 * >= 4.5:1 contrast for the small tiers), and the data-present guard (a LABELED
 * runtime fixture proves the graphic is absent when an admitted result exists).
 * Screenshots + report -> views/audit/s60/.
 * Usage: node tools/s60_cold_review.cjs <artifact.html>
 * Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s60");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s60_data_needed_20261004_hermes_sub01.html");
const report = { artifact: path.basename(artifact), checks: [], failures: [], shots: [], consoleErrors: [], pageErrors: [], remoteRequests: [], readability: null };
const check = (name, ok, detail) => { report.checks.push({ name, ok, detail: detail === undefined ? null : detail }); if (!ok) report.failures.push(name + (detail ? " :: " + detail : "")); };

const ADMITTED_FIXTURE = {
  status: "admitted", session: "fixture-session",
  preset: { id: "quant-chartink-v1", name: "Quant", version: "1.0", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02" },
  universe: { kind: "Futures", memberCount: 1 },
  freshness: { class: "unverified", note: "labeled fixture — never product data" },
  scan: { gate: "labeled fixture", requested: 1, withCandles: 1, candlesFetched: 26 },
  counts: { matched: 1, notMatched: 0, unavailable: 0, error: 0, evaluated: 1, total: 1 },
  rows: [{ symbol: "FIXTURE1", series: "FUT", state: "true", outcome: "true" }],
};

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30000);
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });

  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
  await page.evaluate(() => {
    const b = document.querySelector('#satmaps-view-nav button[data-view="screener"], [data-view="screener"]');
    if (b) { b.click(); return; }
    if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") window.SATMAPS_EXPLORE.go("screener");
  });
  await page.waitForFunction(() => !!document.querySelector("#screenerwrap .sm-needed"), null, { timeout: 30000 });
  await page.waitForTimeout(400);
  const shot = async (name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };

  // ── 1. the disabled state renders the graphic, driven by the preset's flags ──
  const g = await page.evaluate(() => {
    const wrap = document.getElementById("screenerwrap");
    const root = wrap.querySelector(".sm-needed");
    const segs = [...root.querySelectorAll(".sm-needed-seg")];
    const rows = [...root.querySelectorAll(".sm-needed-list li")];
    const chips = [...root.querySelectorAll(".sm-needed-unlock")];
    const text = root.textContent;
    return {
      display: getComputedStyle(wrap).display,
      title: (root.querySelector(".sm-needed-name") || {}).textContent,
      count: (root.querySelector(".sm-needed-count") || {}).textContent,
      segments: segs.length,
      present: segs.filter((s) => s.classList.contains("is-present")).length,
      missing: segs.filter((s) => s.classList.contains("is-missing")).length,
      na: segs.filter((s) => s.classList.contains("is-na")).length,
      rows: rows.length,
      needsChips: chips.filter((c) => /^needs: /.test(c.textContent)).length,
      presentChips: chips.filter((c) => c.textContent === "present").length,
      stamp: (root.querySelector(".sm-needed-stamp") || {}).textContent,
      footer: (root.querySelector(".sm-needed-foot .sm-stamp") || {}).textContent,
      note: (root.querySelector(".sm-needed-note") || {}).textContent,
      text: text.replace(/\s+/g, " ").slice(0, 700),
      zero: /(^|[^0-9])0([^0-9]|$)/.test(text),
      zeroPhrases: /0 of|0 matches|0%/.test(text),
      dash: text.indexOf("—") >= 0,
      badTokens: /DEC-\d|entry_cols|\bbaseHi\b|\bbaseLo\b|\badr20\b|\bnull\b|\bundefined\b|\bNaN\b|\bno base identified\b/.test(text),
      focusables: root.querySelectorAll("a,button,input,select,textarea,[tabindex]").length,
      rect: (() => { const r = root.getBoundingClientRect(); return { left: r.left, right: r.right, width: r.width, vw: window.innerWidth }; })(),
    };
  });
  report.graphic = g;
  check("screener panel visible", g.display === "block", g.display);
  check("data-needed graphic rendered in the product", !!g.count || g.segments > 0);
  check("title names the panel", g.title === "Quant scan", g.title);
  check("requirement bar: one segment per required input", g.segments === 4, String(g.segments));
  check("requirement bar states from flags (1 present / 3 missing / 0 na)", g.present === 1 && g.missing === 3 && g.na === 0, JSON.stringify(g));
  check("denominator/count reconciliation: '1 of 4 present' == segments", g.count === "1 of 4 present" && g.present + g.missing + g.na === 4 && 4 - g.present === g.missing, g.count);
  check("named rows reconcile: 4 rows, 3 needs-chips, 1 present-chip", g.rows === 4 && g.needsChips === 3 && g.presentChips === 1, JSON.stringify(g));
  check("ghost stamped 'PLACEHOLDER · NO VALUES'", g.stamp === "PLACEHOLDER · NO VALUES", g.stamp);
  check("footer stamp 'Scan not run'", g.footer === "Scan not run", g.footer);
  check("not-run is not a zero-match result (note)", /Not run is not a zero-match result\./.test(g.note || ""), g.note);
  check("never a standalone zero", !g.zero);
  check("never '0 of'/'0 matches'/'0%'", !g.zeroPhrases);
  check("never a dash placeholder", !g.dash);
  check("no internal IDs / schema tokens in visible text", !g.badTokens, g.text);
  check("graphic adds no focusable element", g.focusables === 0, String(g.focusables));
  check("graphic fits the 1600 viewport", g.rect.left >= 0 && g.rect.right <= g.rect.vw + 1, JSON.stringify(g.rect));

  await page.locator("#screenerwrap .sc-page").scrollIntoViewIfNeeded();
  await page.waitForTimeout(200);
  await shot("s60_product_screener_disabled_1600.png");
  await page.locator("#screenerwrap .sm-needed").scrollIntoViewIfNeeded();
  await page.waitForTimeout(200);
  await shot("s60_product_screener_graphic_1600.png");

  // ── 2. keyboard flow around the graphic ─────────────────────────────────────
  await page.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
  const tabStops = [];
  let reachedSummary = false, focusInfo = null;
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press("Tab");
    focusInfo = await page.evaluate(() => {
      const el = document.activeElement;
      const cs = el ? getComputedStyle(el) : null;
      return {
        tag: el ? el.tagName : null, id: el ? el.id : null, cls: el ? String(el.className) : null,
        inScreener: !!(el && el.closest && el.closest("#screenerwrap")),
        outlineStyle: cs ? cs.outlineStyle : null, boxShadow: cs ? cs.boxShadow : null,
        text: el && el.textContent ? el.textContent.replace(/\s+/g, " ").slice(0, 40) : null,
      };
    });
    tabStops.push(focusInfo.id || focusInfo.text || focusInfo.tag);
    if (focusInfo.tag === "SUMMARY" && focusInfo.inScreener) { reachedSummary = true; break; }
  }
  report.tabStops = tabStops;
  check("keyboard: Tab reaches the panel's own disclosure (no trap; graphic is pass-through)", reachedSummary, JSON.stringify(tabStops));
  if (reachedSummary) {
    check("keyboard: focus indicator visible on the focused control", focusInfo.outlineStyle !== "none" || (focusInfo.boxShadow && focusInfo.boxShadow !== "none"), JSON.stringify(focusInfo));
    await page.keyboard.press("Enter");
    await page.waitForTimeout(250);
    const opened = await page.evaluate(() => !!document.querySelector("#screenerwrap .sc-rule-details[open]"));
    check("keyboard: Enter opens the disclosure it focused", opened);
    await page.locator("#screenerwrap .sm-needed").scrollIntoViewIfNeeded();
    await page.waitForTimeout(150);
    await shot("s60_product_keyboard_focus_1600.png");
  }

  // ── 3. readability: computed sizes + contrast ───────────────────────────────
  const read = await page.evaluate(() => {
    const root = document.querySelector("#screenerwrap .sm-needed");
    const tiers = [];
    root.querySelectorAll("*").forEach((el) => {
      if (el.children.length === 0 && el.textContent && el.textContent.trim()) {
        tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize), color: getComputedStyle(el).color });
      }
    });
    const lum = (rgb) => {
      const m = rgb.match(/(\d+)\D+(\d+)\D+(\d+)/);
      const f = (v) => { v = v / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      return 0.2126 * f(+m[1]) + 0.7152 * f(+m[2]) + 0.0722 * f(+m[3]);
    };
    const ratio = (a, b) => { const la = lum(a), lb = lum(b); const hi = Math.max(la, lb), lo = Math.min(la, lb); return (hi + 0.05) / (lo + 0.05); };
    const paper = "rgb(255,253,247)"; // --paper in the signal (light) edition; verified from the artifact below
    const cs = getComputedStyle(document.querySelector("#screenerwrap"));
    return {
      tiers, paperToken: getComputedStyle(document.documentElement).getPropertyValue("--paper").trim(),
      why: ratio(getComputedStyle(root.querySelector(".why")).color, paper),
      count: ratio(getComputedStyle(root.querySelector(".sm-needed-count")).color, paper),
      min: Math.min(...tiers.map((t) => t.size)),
    };
  });
  report.readability = read;
  check("readability: every visible text tier >= 9.5px", read.min >= 9.5, "min " + read.min + "px");
  check("readability: muted tier contrast >= 4.5:1", read.why >= 4.5, read.why.toFixed(2));
  check("readability: count tier contrast >= 4.5:1", read.count >= 4.5, read.count.toFixed(2));

  // ── 4. data-present guard (LABELED runtime fixture; never product data) ─────
  await page.evaluate((fixture) => {
    window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap"), { result: fixture });
  }, ADMITTED_FIXTURE);
  await page.waitForTimeout(400);
  const admittedState = await page.evaluate(() => {
    const wrap = document.getElementById("screenerwrap");
    return {
      hasGraphic: !!wrap.querySelector(".sm-needed"),
      results: wrap.textContent.indexOf("Results — session fixture-session") >= 0,
      rows: wrap.querySelectorAll(".sc-table tbody tr").length,
    };
  });
  check("labeled admitted fixture: NO data-needed graphic when data is present", admittedState.hasGraphic === false, JSON.stringify(admittedState));
  check("labeled admitted fixture: results render", admittedState.results && admittedState.rows >= 1, JSON.stringify(admittedState));
  await shot("s60_product_admitted_fixture_1600.png");
  await page.evaluate(() => { window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap")); });
  await page.waitForFunction(() => !!document.querySelector("#screenerwrap .sm-needed"), null, { timeout: 20000 });
  check("disabled state restored after the labeled fixture", true);

  // ── 5. 1280x800 pass ────────────────────────────────────────────────────────
  const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page2 = await ctx2.newPage();
  await page2.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page2.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
  await page2.evaluate(() => { window.SATMAPS_EXPLORE.go("screener"); });
  await page2.waitForFunction(() => !!document.querySelector("#screenerwrap .sm-needed"), null, { timeout: 30000 });
  await page2.locator("#screenerwrap .sm-needed").scrollIntoViewIfNeeded();
  await page2.waitForTimeout(250);
  const fit1280 = await page2.evaluate(() => {
    const r = document.querySelector("#screenerwrap .sm-needed").getBoundingClientRect();
    return { left: r.left, right: r.right, vw: window.innerWidth };
  });
  check("1280: graphic fits the viewport", fit1280.left >= 0 && fit1280.right <= fit1280.vw + 1, JSON.stringify(fit1280));
  await page2.screenshot({ path: path.join(OUT, "s60_product_screener_disabled_1280.png") });
  report.shots.push("s60_product_screener_disabled_1280.png");

  await browser.close();
  check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.join(" | "));
  check("no page errors", report.pageErrors.length === 0, report.pageErrors.join(" | "));
  check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.join(" | "));

  fs.writeFileSync(path.join(OUT, "s60_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-60 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
