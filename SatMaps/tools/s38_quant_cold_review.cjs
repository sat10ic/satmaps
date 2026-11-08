/* S-38 admitted-path cold review probe (playwright) — read-only against the staging artifact.
 * Verifies the ADMITTED result interactions against the artifact's OWN embedded payload:
 * counts/states, typed sort, detail (actual dated candles; rule vs shape vs tested
 * performance NOT EVALUATED), existing stock detail + shortlist handoff (underlying
 * identity), honest freshness labeling. Missing-data states + the disabled fallback are
 * exercised with a LABELED runtime fixture (never in the artifact). True-viewport
 * screenshots are written to views/audit/s38/.
 * CLI: <codex-node> tools/s38_quant_cold_review.cjs <artifact.html> [outdir]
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

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s38_quant_admitted_20261004_hermes_sub01.html");
const report = { artifact: path.basename(artifact), cases: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
const fail = (cond, msg) => { if (!cond) report.failures.push(msg); };

const stableSortBy = (rows, key, dir) => rows.map((r, i) => ({ r, i }))
  .sort((a, b) => {
    const va = a.r[key], vb = b.r[key];
    const na = va === null || va === undefined, nb = vb === null || vb === undefined;
    if (na && nb) return a.i - b.i;
    if (na) return 1;
    if (nb) return -1;
    const c = va - vb;
    return c === 0 ? a.i - b.i : c * (dir === "desc" ? -1 : 1);
  }).map((x) => x.r);

async function openCtx(browser, vp) {
  const ctx = await browser.newContext({ viewport: vp });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 180000 });
  return { ctx, page };
}
async function goto_screener(page) {
  await page.evaluate(() => {
    const b = document.querySelector('#satmaps-view-nav button[data-view="screener"], [data-view="screener"]');
    if (b) { b.click(); return; }
    if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") window.SATMAPS_EXPLORE.go("screener");
  });
  await page.waitForTimeout(900);
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();

  // ---------- Case A: 1600x1000, admitted payload interactions ----------
  {
    const { ctx, page } = await openCtx(browser, { width: 1600, height: 1000 });
    await goto_screener(page);
    const state = await page.evaluate(() => {
      const w = document.getElementById("screenerwrap");
      const node = document.getElementById("screener-quant-result");
      const payload = node ? JSON.parse(node.textContent) : null;
      const rc = { matched: 0, notMatched: 0, unavailable: 0, error: 0 };
      (payload ? payload.rows : []).forEach((r) => {
        if (r.outcome === "true") rc.matched++;
        else if (r.outcome === "false") rc.notMatched++;
        else if (r.outcome === "unavailable") rc.unavailable++;
        else rc.error++;
      });
      const counts = "matched " + rc.matched + " · not matched " + rc.notMatched + " · unavailable " + rc.unavailable +
        " · error " + rc.error + " · evaluated " + (rc.matched + rc.notMatched) + " of " + payload.rows.length;
      document.querySelectorAll("#screenerwrap details").forEach((d) => { d.open = true; });
      return {
        payload,
        visible: !!w && w.offsetHeight > 0,
        countsExpected: counts,
        countsLine: (w.querySelector(".sc-results-counts") || {}).textContent || "",
        freshness: (w.querySelector(".sc-freshness") || {}).textContent || "",
        legend: (w.querySelector(".sc-legend") || {}).textContent || "",
        facts: (w.querySelector(".sc-facts") || {}).textContent || "",
        ruleText: (w.querySelector(".sc-rule-details") || {}).innerText || "",
        rows: w.querySelectorAll(".sc-table tbody tr").length,
        cards: w.querySelectorAll(".sc-card").length,
        domMatched: w.querySelectorAll('.sc-table tbody tr[data-outcome="true"]').length,
        stateCells: w.querySelectorAll(".sc-state").length,
        statusText: (w.querySelector(".sc-status") || {}).textContent || "",
      };
    });
    const P = state.payload;
    report.cases.push({ case: "A-cold-admitted", visible: state.visible, rows: state.rows, cards: state.cards,
      countsLine: state.countsLine, freshness: state.freshness, domMatched: state.domMatched });
    fail(state.visible, "A: screener host not visible");
    fail(!!P && P.status === "admitted", "A: embedded payload missing or not admitted");
    if (!P) { await ctx.close(); }
    else {
      fail(state.rows === P.rows.length, "A: rows != payload rows (" + state.rows + " vs " + P.rows.length + ")");
      fail(state.cards === P.rows.length, "A: cards != payload rows");
      fail(state.countsLine === state.countsExpected, "A: counts line mismatch: " + state.countsLine);
      fail(state.freshness === "Freshness: unverified", "A: freshness label: " + state.freshness);
      fail(/unavailable \(unknown\)/.test(state.legend) && /error \(failed\)/.test(state.legend), "A: legend vocabulary missing");
      fail(/master-built dated universe/.test(state.facts), "A: universe provenance missing");
      fail(/2026-10-01/.test(state.facts), "A: data-through missing");
      fail(/DEC-085/.test(state.facts), "A: admission stamp missing");
      fail(/15-minute candles/.test(state.facts), "A: timeframe missing");
      fail(/O1, H1, L1, C1, C2/.test(state.facts), "A: required fields missing");
      fail(/× 1\.5/.test(state.ruleText) && /signed denominator/.test(state.ruleText), "A: rule summary lost 1.5/signed");
      fail(state.domMatched === 6, "A: matched rows in DOM != 6 (" + state.domMatched + ")");
      fail(state.stateCells === P.rows.length, "A: state cells != rows");
      await page.screenshot({ path: path.join(OUT, "s38quant_caseA_screener_1600.png") });
      await page.locator("#screenerwrap .sc-results").screenshot({ path: path.join(OUT, "s38quant_caseA_results_1600.png") });

      // typed sort: C2 asc/desc against a payload-derived expectation
      const domOrder = () => page.evaluate(() => [...document.querySelectorAll("#screenerwrap .sc-table tbody tr")].map((tr) => tr.getAttribute("data-symbol")));
      await page.evaluate(() => { document.querySelector('#screenerwrap .sc-sort[data-key="C2"]').click(); });
      await page.waitForTimeout(250);
      const ascDom = await domOrder();
      const ascExpected = stableSortBy(P.rows, "C2", "asc").map((r) => r.symbol);
      fail(JSON.stringify(ascDom) === JSON.stringify(ascExpected), "A: C2 asc order mismatch");
      await page.evaluate(() => { document.querySelector('#screenerwrap .sc-sort[data-key="C2"]').click(); });
      await page.waitForTimeout(250);
      const descDom = await domOrder();
      const descExpected = stableSortBy(P.rows, "C2", "desc").map((r) => r.symbol);
      fail(JSON.stringify(descDom) === JSON.stringify(descExpected), "A: C2 desc order mismatch");
      report.cases.push({ case: "A-sort", ascOk: JSON.stringify(ascDom) === JSON.stringify(ascExpected),
        descOk: JSON.stringify(descDom) === JSON.stringify(descExpected) });

      // detail from a card of a matched row: ACTUAL dated candles + rule/shape/performance
      const m = P.rows.find((r) => r.outcome === "true");
      await page.evaluate((sym) => {
        const card = document.querySelector('#screenerwrap .sc-card[data-symbol="' + sym + '"]');
        card.scrollIntoView({ block: "center" });
        card.click();
      }, m.symbol);
      await page.waitForTimeout(400);
      const detail = await page.evaluate(() => {
        const d = document.querySelector("#screenerwrap .sc-detail");
        return { hidden: d.hidden, text: d.innerText };
      });
      fail(detail.hidden === false, "A: detail did not open");
      const dtl = detail.text.toLowerCase(); // section headings render CSS-uppercase
      fail(detail.text.indexOf(m.symbol) >= 0, "A: detail symbol missing");
      fail(dtl.indexOf("actual dated candles — session 2026-10-01") >= 0, "A: actual dated candles heading missing");
      fail(detail.text.indexOf("09:15–09:30") >= 0, "A: first bar time missing");
      fail(detail.text.indexOf(String(m.bar1.open)) >= 0 && detail.text.indexOf(String(m.bar1.close)) >= 0, "A: actual bar1 values missing");
      fail(detail.text.indexOf(String(m.C2)) >= 0, "A: C2 value missing");
      fail(detail.text.indexOf("All session candles (26 bars)") >= 0, "A: full session candles missing");
      fail(dtl.indexOf("rule match") >= 0 && dtl.indexOf("shape description") >= 0 && dtl.indexOf("tested performance") >= 0,
        "A: rule/shape/performance sections missing");
      fail(detail.text.indexOf("NOT EVALUATED") >= 0, "A: tested performance must be NOT EVALUATED");
      fail(detail.text.indexOf(String(m.legs.leg2.ratio)) >= 0, "A: leg2 ratio missing");
      fail(detail.text.indexOf(String(m.bar2.high)) >= 0, "A: second candle values missing");
      report.cases.push({ case: "A-detail", symbol: m.symbol, opened: !detail.hidden,
        hasCandles: dtl.indexOf("actual dated candles") >= 0, notEvaluated: detail.text.indexOf("NOT EVALUATED") >= 0 });
      await page.screenshot({ path: path.join(OUT, "s38quant_caseA_detail_1600.png") });

      // shortlist handoff from the detail: underlying identity, source/session stamped
      const beforeWatch = await page.evaluate(() => (JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]")).length);
      const watchInfo = await page.evaluate(() => {
        const b = document.querySelector("#screenerwrap .sc-detail .sc-watch");
        return { src: b.getAttribute("data-source"), session: b.getAttribute("data-session"), wsym: b.getAttribute("data-watch-symbol"), title: b.title };
      });
      fail(watchInfo.src === "quant-chartink-v1" && watchInfo.session === "2026-10-01", "A: detail watch identity attrs missing");
      fail(watchInfo.wsym === m.underlying, "A: detail watch identity != underlying");
      await page.evaluate(() => { document.querySelector("#screenerwrap .sc-detail .sc-watch").click(); });
      await page.waitForTimeout(250);
      const afterAdd = await page.evaluate(() => JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]"));
      fail(afterAdd.indexOf(m.underlying) >= 0 && afterAdd.length === beforeWatch + 1, "A: watch add failed: " + JSON.stringify(afterAdd));
      await page.evaluate(() => { document.querySelector("#screenerwrap .sc-detail .sc-watch").click(); });
      await page.waitForTimeout(250);
      const afterRemove = await page.evaluate(() => JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]"));
      fail(afterRemove.indexOf(m.underlying) < 0, "A: watch remove failed");
      report.cases.push({ case: "A-watch", wsym: watchInfo.wsym, afterAdd: afterAdd.length, afterRemove: afterRemove.length });

      // detail -> existing stock drawer on the underlying; shortlist untouched by opening
      await page.evaluate(() => { document.querySelector("#screenerwrap .sc-detail .sc-detail-open").click(); });
      await page.waitForTimeout(900);
      const drawer = await page.evaluate(() => {
        const d = document.getElementById("drawer");
        return { open: !!(d && d.classList.contains("open")), sym: (document.getElementById("d-symbol") || {}).textContent || null };
      });
      fail(drawer.open, "A: drawer did not open from the detail");
      fail(drawer.sym === m.underlying, "A: drawer symbol mismatch: " + drawer.sym + " != " + m.underlying);
      const watchDuringDrawer = await page.evaluate(() => (JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]")).length);
      fail(watchDuringDrawer === beforeWatch, "A: opening the stock detail mutated the shortlist");
      await page.screenshot({ path: path.join(OUT, "s38quant_caseA_drawer_1600.png") });
      await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
      await page.waitForTimeout(500);
      report.cases.push({ case: "A-drawer", open: drawer.open, sym: drawer.sym });

      // table row symbol click -> existing stock detail (underlying), no auto-add
      const firstRow = await page.evaluate(() => {
        const tr = document.querySelector("#screenerwrap .sc-table tbody tr");
        return { sym: tr.getAttribute("data-symbol"), handoff: tr.querySelector(".sc-sym").getAttribute("data-handoff") };
      });
      await page.evaluate(() => {
        const tr = document.querySelector("#screenerwrap .sc-table tbody tr");
        tr.querySelector(".sc-sym").scrollIntoView({ block: "center" });
        tr.querySelector(".sc-sym").click();
      });
      await page.waitForTimeout(900);
      const drawer2 = await page.evaluate(() => {
        const d = document.getElementById("drawer");
        return { open: !!(d && d.classList.contains("open")), sym: (document.getElementById("d-symbol") || {}).textContent || null };
      });
      const rowUnderlying = (P.rows.find((r) => r.symbol === firstRow.sym) || {}).underlying;
      fail(drawer2.open && drawer2.sym === rowUnderlying, "A: row click did not open the underlying stock detail (" + drawer2.sym + ")");
      const watchAfterRow = await page.evaluate(() => (JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]")).length);
      fail(watchAfterRow === beforeWatch, "A: row click mutated the shortlist");
      report.cases.push({ case: "A-row-open", row: firstRow.sym, handoff: firstRow.handoff, drawer: drawer2.sym });
      await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
      await page.waitForTimeout(400);
    }
    await ctx.close();
  }

  // ---------- Case B: 1280x800 laptop ----------
  {
    const { ctx, page } = await openCtx(browser, { width: 1280, height: 800 });
    await goto_screener(page);
    const fit = await page.evaluate(() => {
      const w = document.getElementById("screenerwrap");
      const node = document.getElementById("screener-quant-result");
      const payload = node ? JSON.parse(node.textContent) : { rows: [] };
      return {
        rows: w.querySelectorAll(".sc-table tbody tr").length,
        expect: payload.rows.length,
        overflowX: w.scrollWidth - w.clientWidth,
        docOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        freshness: !!w.querySelector(".sc-freshness"),
      };
    });
    fail(fit.rows === fit.expect, "B: rows missing at 1280 (" + fit.rows + ")");
    fail(fit.overflowX <= 2, "B: screener overflow " + fit.overflowX + "px at 1280");
    fail(fit.docOverflow <= 2, "B: document overflow " + fit.docOverflow + "px at 1280");
    fail(fit.freshness, "B: freshness label missing at 1280");
    report.cases.push({ case: "B-laptop-1280", ...fit });
    await page.screenshot({ path: path.join(OUT, "s38quant_caseB_screener_1280.png") });
    await page.locator("#screenerwrap .sc-results").screenshot({ path: path.join(OUT, "s38quant_caseB_results_1280.png") });
    await ctx.close();
  }

  // ---------- Case C: labeled fixture states + disabled fallback (runtime only) ----------
  {
    const { ctx, page } = await openCtx(browser, { width: 1600, height: 1000 });
    await goto_screener(page);
    const fx = {
      label: "LABELED FIXTURE — test-only, never product data",
      status: "admitted", session: "2026-10-01",
      preset: { id: "quant-chartink-v1", version: "1.0", name: "Quant", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02", timeframe: "15-minute candles", fields: ["O1", "H1", "L1", "C1", "C2"] },
      universe: { kind: "LABELED FIXTURE universe (missing-data states)", memberCount: 4, asOf: "2026-10-01", expiries: { "2026-10-27": 4 } },
      freshness: { class: "unverified", note: "fixture note" },
      scan: { gate: "LABELED FIXTURE", requested: 4, withCandles: 2, candlesFetched: 52 },
      columns: [{ key: "symbol", label: "Symbol" }, { key: "state", label: "Rule state" }, { key: "O1", label: "O1" }, { key: "C2", label: "C2" }],
      rows: [
        { symbol: "FIXA", outcome: "true", state: "matched", O1: 100, H1: 103, L1: 98, C1: 101, C2: 105, shape: "fixture shape A", legs: null },
        { symbol: "FIXB", outcome: "false", state: "not matched", O1: 100, H1: 103, L1: 90, C1: 160, C2: 105, shape: "fixture shape B", legs: null },
        { symbol: "FIXC", outcome: "unavailable", state: "unavailable", reason: "no_candles_for_session" },
        { symbol: "FIXD", outcome: "error", state: "error", reason: "zero_denominator" },
      ],
      counts: { matched: 1, notMatched: 1, unavailable: 1, error: 1, evaluated: 2, total: 4 },
    };
    const fxState = await page.evaluate((f) => {
      window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap"), { result: f });
      const w = document.getElementById("screenerwrap");
      const states = [...w.querySelectorAll(".sc-state")].map((n) => n.textContent);
      const counts = (w.querySelector(".sc-results-counts") || {}).textContent || "";
      return { states, counts };
    }, fx);
    fail(JSON.stringify(fxState.states) === JSON.stringify(["matched", "not matched", "unavailable", "error"]),
      "C: fixture states wrong: " + JSON.stringify(fxState.states));
    fail(fxState.counts === "matched 1 · not matched 1 · unavailable 1 · error 1 · evaluated 2 of 4", "C: fixture counts wrong: " + fxState.counts);
    const fxDetail = await page.evaluate(() => {
      document.querySelector('#screenerwrap .sc-card[data-symbol="FIXC"]').click();
      const d = document.querySelector("#screenerwrap .sc-detail");
      return { text: d.innerText, hidden: d.hidden };
    });
    fail(fxDetail.hidden === false && fxDetail.text.indexOf("No 15-minute candles were returned") >= 0,
      "C: unavailable state detail lost its reason");
    fail(fxDetail.text.indexOf("NOT EVALUATED") >= 0, "C: unavailable state lost the performance disclaimer");
    await page.screenshot({ path: path.join(OUT, "s38quant_caseC_fixture_states_1600.png") });
    report.cases.push({ case: "C-fixture-states", states: fxState.states, counts: fxState.counts });

    // disabled fallback: explicit null payload
    const dis = await page.evaluate(() => {
      window.SATMAPS_SCREENER.mount(document.getElementById("screenerwrap"), { result: null });
      const w = document.getElementById("screenerwrap");
      return {
        disclaimer: /not a zero-match result/.test(w.innerText),
        rows: w.querySelectorAll(".sc-table tbody tr").length,
        tables: w.querySelectorAll("table").length,
        results: !!w.querySelector(".sc-results"),
      };
    });
    fail(dis.disclaimer, "C: disabled disclaimer missing");
    fail(dis.rows === 0 && dis.tables === 0 && !dis.results, "C: disabled state rendered results");
    report.cases.push({ case: "C-disabled", ...dis });
    await ctx.close();
  }

  await browser.close();
  fs.writeFileSync(path.join(OUT, "s38_quant_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({
    artifact: report.artifact, failures: report.failures,
    consoleErrors: report.consoleErrors.slice(0, 5), pageErrors: report.pageErrors.slice(0, 5),
    remoteRequests: report.remoteRequests.slice(0, 5), cases: report.cases,
  }, null, 2).slice(0, 5000));
  process.exit(report.failures.length || report.pageErrors.length ? 1 : 0);
})().catch((e) => { console.error("PROBE_ERROR", e && e.message ? e.message : e); process.exit(2); });
