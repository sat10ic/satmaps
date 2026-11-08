/* S-38 cold review probe: disabled-state cold load + labeled-fixture result interactions.
 * Read-only against the artifact; the fixture is mounted at runtime via page.evaluate only
 * (LABELED fixture-review data — never in the artifact, never product output). Fixture symbols
 * are read from the LIVE UI (theme-card chips) so detail navigation exercises real rows.
 * CLI: <codex-node> tools/s38_cold_review.cjs <artifact.html> [outdir]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s38");
fs.mkdirSync(OUT, { recursive: true });

const report = { artifact: "", cases: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
const fail = (cond, msg) => { if (!cond) report.failures.push(msg); };

async function goto_screener(page) {
  const clicked = await page.evaluate(() => {
    const b = document.querySelector('#satmaps-view-nav button[data-view="screener"], [data-view="screener"]');
    if (b) { b.click(); return "data-view"; }
    if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") {
      window.SATMAPS_EXPLORE.go("screener"); return "explore.go";
    }
    return "none";
  });
  await page.waitForTimeout(700);
  return clicked;
}
const tbodySymbols = (page) => page.evaluate(() => {
  const tb = document.querySelector("#screenerwrap tbody");
  return tb ? [...tb.querySelectorAll("tr")].map((tr) => tr.getAttribute("data-symbol")) : null;
});

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const file = process.argv[2];
  report.artifact = path.basename(file);

  async function openCtx(vp) {
    const ctx = await browser.newContext({ viewport: vp });
    const page = await ctx.newPage();
    page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
    page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
    page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
    await page.goto(URLF(file), { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 120000 });
    return { ctx, page };
  }

  const realSymbols = (page) => page.evaluate(() => {
    const out = [];
    document.querySelectorAll("#cards-map-slot .card [data-symbol]").forEach((n) => {
      const s = n.getAttribute("data-symbol");
      if (s && out.indexOf(s) < 0) out.push(s);
    });
    return out.slice(0, 4);
  });

  const buildFixture = (syms) => {
    const [a, b, c, d] = syms.length >= 4 ? syms : ["KABRAEXTRU", "TBZ", "INDORAMA", "ARCIL"];
    const rows = [
      { symbol: a, series: "EQ", c63: 120.5 },
      { symbol: b, series: "EQ", c63: 2.0 },
      { symbol: c, series: "EQ", c63: null },
      { symbol: d, series: "EQ", c63: 10.0 },
      { symbol: a, series: "EQ", c63: 99.0 },
    ];
    return {
      label: "fixture-review-only (labeled; not admitted product data)",
      status: "admitted", session: "2026-10-01",
      columns: [ { key: "symbol", label: "Symbol" }, { key: "series", label: "Series" }, { key: "c63", label: "C63 %" } ],
      rows,
      counts: { matched: 3, notMatched: 1, unavailable: 1, error: 0, evaluated: 4, total: 5 },
      expectAsc: [b, d, a, a, c],
      expectDesc: [a, a, d, b, c],
    };
  };

  // --- Case A: disabled state, cold, 1600x1000 ---
  {
    const { ctx, page } = await openCtx({ width: 1600, height: 1000 });
    const route = await goto_screener(page);
    const state = await page.evaluate(() => {
      const w = document.getElementById("screenerwrap");
      const nr = w ? w.querySelector(".sc-no-results") : null;
      const hosts = [...document.querySelectorAll("body *")].filter((el) => el.offsetHeight > 150 && el.id)
        .map((el) => el.id).filter((v, i, a) => a.indexOf(v) === i).slice(0, 20);
      return { visible: !!w && w.offsetHeight > 0, disclaimer: nr ? nr.textContent : null,
               visibleHosts: hosts,
               tables: w ? w.querySelectorAll("table").length : 0, buttons: w ? w.querySelectorAll("button").length : 0 };
    });
    report.cases.push({ case: "A-disabled", route, state });
    fail(state.visible, "A: screener host not visible");
    fail(/not a zero-match result/.test(state.disclaimer || ""), "A: missing not-a-zero-match disclaimer");
    fail(state.tables === 0 && state.buttons === 0, "A: default rendered table/buttons (fixtures leaked into product?)");
    await page.screenshot({ path: path.join(OUT, "caseA_screener_1600.png") });
    await ctx.close();
  }

  // --- Case B: fixture remount + real interactions, 1600x1000 ---
  {
    const { ctx, page } = await openCtx({ width: 1600, height: 1000 });
    const syms = await realSymbols(page);
    const FX = buildFixture(syms);
    report.cases.push({ case: "B-symbols", syms });
    await goto_screener(page);
    await page.evaluate((fx) => {
      window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap"), { result: fx });
    }, FX);
    await page.waitForTimeout(300);
    const mounted = await page.evaluate(() => {
      const w = document.getElementById("screenerwrap");
      return { rows: w.querySelectorAll("tbody tr").length, cards: w.querySelectorAll(".sc-card").length,
               counts: (w.querySelector(".sc-results-counts") || {}).textContent || "" };
    });
    fail(mounted.rows === 5, "B: expected 5 result rows, got " + mounted.rows);
    fail(mounted.cards === 5, "B: cards != rows");
    fail(/matched 3 · not matched 1 · unavailable 1 · error 0 · evaluated 4 of 5/.test(mounted.counts), "B: counts line wrong: " + mounted.counts);
    await page.locator("#screenerwrap .sc-results").screenshot({ path: path.join(OUT, "caseB_results_1600.png") });
    await page.screenshot({ path: path.join(OUT, "caseB_viewport_1600.png") });

    await page.click('#screenerwrap button[data-key="c63"]');
    await page.waitForTimeout(200);
    const asc = await tbodySymbols(page);
    fail(JSON.stringify(asc) === JSON.stringify(FX.expectAsc), "B: asc order wrong: " + JSON.stringify(asc));
    await page.click('#screenerwrap button[data-key="c63"]');
    await page.waitForTimeout(200);
    const desc = await tbodySymbols(page);
    fail(JSON.stringify(desc) === JSON.stringify(FX.expectDesc), "B: desc order wrong: " + JSON.stringify(desc));
    await page.locator("#screenerwrap .sc-results").screenshot({ path: path.join(OUT, "caseB_sorted_1600.png") });

    // detail navigation via the existing drawer, on a REAL artifact symbol, no auto-watch
    const target = FX.rows[0].symbol;
    const beforeWatch = await page.evaluate(() => (JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]")).length);
    await page.click(`#screenerwrap tr[data-symbol="${target}"] .sc-sym`);
    await page.waitForTimeout(1000);
    const drawer = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      return { open: !!(d && d.classList.contains("open")), sym: (document.getElementById("d-symbol") || {}).textContent || null };
    });
    fail(drawer.open, "B: drawer did not open from result click (" + target + ")");
    fail(drawer.sym === target, "B: drawer symbol mismatch: " + drawer.sym + " != " + target);
    await page.screenshot({ path: path.join(OUT, "caseB_detail_1600.png") });
    const afterWatch = await page.evaluate(() => (JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]")).length);
    fail(afterWatch === beforeWatch, "B: detail open mutated the shortlist");
    await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
    await page.waitForTimeout(500);

    // watch add / remove through the shared contract (symbol b = the "2.0" row)
    const wsym = FX.rows[1].symbol;
    await page.click(`#screenerwrap .sc-watch[data-symbol="${wsym}"]`);
    await page.waitForTimeout(250);
    const afterAdd = await page.evaluate(() => JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]"));
    fail(afterAdd.indexOf(wsym) >= 0 && afterAdd.length === beforeWatch + 1, "B: watch add failed: " + JSON.stringify(afterAdd));
    await page.click(`#screenerwrap .sc-watch[data-symbol="${wsym}"]`);
    await page.waitForTimeout(250);
    const afterRemove = await page.evaluate(() => JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]"));
    fail(afterRemove.indexOf(wsym) < 0, "B: watch remove failed: " + JSON.stringify(afterRemove));
    report.cases.push({ case: "B-fixture", mounted, asc, desc, drawer, watchAdd: afterAdd, watchRemove: afterRemove });
    await ctx.close();
  }

  // --- Case C: laptop 1280x800 ---
  {
    const { ctx, page } = await openCtx({ width: 1280, height: 800 });
    const syms = await realSymbols(page);
    const FX = buildFixture(syms);
    await goto_screener(page);
    await page.evaluate((fx) => {
      window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap"), { result: fx });
    }, FX);
    await page.waitForTimeout(300);
    const fit = await page.evaluate(() => {
      const w = document.getElementById("screenerwrap");
      return { overflowX: w.scrollWidth - w.clientWidth, rows: w.querySelectorAll("tbody tr").length };
    });
    fail(fit.rows === 5, "C: rows missing at 1280");
    fail(fit.overflowX <= 2, "C: horizontal overflow " + fit.overflowX + "px at 1280");
    report.cases.push({ case: "C-laptop", fit });
    await page.locator("#screenerwrap .sc-results").screenshot({ path: path.join(OUT, "caseC_results_1280.png") });
    await page.screenshot({ path: path.join(OUT, "caseC_viewport_1280.png") });
    await ctx.close();
  }

  await browser.close();
  fs.writeFileSync(path.join(OUT, "cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ failures: report.failures, consoleErrors: report.consoleErrors.slice(0, 5),
    pageErrors: report.pageErrors.slice(0, 5), remote: report.remoteRequests.slice(0, 5),
    cases: report.cases }, null, 2).slice(0, 4200));
  process.exit(report.failures.length || report.pageErrors.length ? 1 : 0);
})();
