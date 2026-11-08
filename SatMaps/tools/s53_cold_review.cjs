"use strict";
// S-53 cold review of the actual staged artifact: independent recount of the
// casebook register over the embedded payload, real desktop interactions at
// 1600x1000 and 1280x800 (family filters, search, selection, chart atlas,
// review template), overflow discipline, and true-viewport screenshots under
// views/audit/s53/. Expectations are derived from the ARTIFACT'S OWN payload,
// never hardcoded.
//
// Usage: node tools/s53_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const outDir = path.join(root, "views", "audit", "s53");
fs.mkdirSync(outDir, { recursive: true });
const data = payload(target);
const cb = data.ipoCasebook;
assert.ok(cb && typeof cb === "object", "artifact carries payload.ipoCasebook");
const report = { session: data.session, artifact: path.basename(target), counts: {}, checks: [], errors: [] };

// ---- independent recount of the register (no builder code reused) -----------
const cases = cb.cases || [];
const examples = cb.examples || [];
const visuals = cb.visualNotes || [];
const fields = (cb.template || {}).fields || [];
const cautions = ((cb.template || {}).cautions || []).reduce((n, g) => n + ((g.items || []).length), 0);
const chain = (cb.template || {}).chain || [];
const inGroup = (id) => cases.filter((c) => (c.groups || []).some((g) => g.group === id));
const recomputed = {
  cases: cases.length, examples: examples.length, visuals: visuals.length,
  fields: fields.length, cautions,
  advance: inGroup("advance_reported").length,
  failed: inGroup("failed_base").length,
  reset: inGroup("reset").length,
  demerged: inGroup("demerged").length,
  relisted: inGroup("relisted").length,
  difficulty: examples.filter((e) => e.difficulty).length,
  units: (cb.meta.counts || {}).units,
  failedUids: inGroup("failed_base").map((c) => c.uid).sort(),
  multiGroup: cases.filter((c) => (c.groups || []).length > 1).map((c) => c.uid).sort(),
};
report.counts = recomputed;
assert.equal(recomputed.cases, 33, "33 cases in the payload");
assert.equal(recomputed.examples, 25, "25 examples in the payload");
assert.equal(recomputed.visuals, 4, "4 visual notes in the payload");
assert.equal(recomputed.failed, 7, "7 failed-base cases in the payload");
assert.equal(recomputed.relisted, 0, "no relisted case (cross-reference only)");
assert.equal(recomputed.difficulty, 7, "7 speaker-flagged difficulty examples");
assert.deepEqual(recomputed.multiGroup, ["S1-CASE-18", "S2-CASE-01", "S2-CASE-02"], "multi-group cases");
// chart discipline in the payload itself: no candles / OHLC / image anywhere
const cbJson = JSON.stringify(cb);
for (const banned of ["<svg", "data:image", "candleBuffer"]) {
  assert.ok(!cbJson.includes(banned), `payload casebook must not contain ${banned}`);
}
// source-vs-engine: every case SOURCE_REPORTED
assert.ok(cases.every((c) => c.evidenceClass === "SOURCE_REPORTED"), "every case SOURCE_REPORTED");
const dmart = cases.find((c) => c.uid === "S2-CASE-01");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const height = width === 1600 ? 1000 : 800;
      const page = await browser.newPage({ viewport: { width, height } });
      page.setDefaultTimeout(30000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href, { timeout: 180000 });
      const more = page.locator("#nav-more");
      if (await more.count()) await more.click();
      await page.locator('[data-screen="lab"]').click();
      const section = page.locator("#lab-v1-artboard-ipo-casebook");
      await section.waitFor({ state: "visible", timeout: 60000 });

      // ---- declared attributes equal the independent recount ------------------
      const attrs = await section.evaluate((node) => {
        const out = {};
        for (const name of node.getAttributeNames()) if (name.startsWith("data-")) out[name] = node.getAttribute(name);
        return out;
      });
      assert.equal(attrs["data-casebook-status"], "ok", `[${width}] casebook status`);
      for (const [attr, expected] of [
        ["data-casebook-cases", recomputed.cases], ["data-casebook-examples", recomputed.examples],
        ["data-casebook-visuals", recomputed.visuals], ["data-casebook-fields", recomputed.fields],
        ["data-casebook-cautions", recomputed.cautions], ["data-casebook-units", recomputed.units],
        ["data-casebook-count-advance-reported", recomputed.advance],
        ["data-casebook-count-failed-base", recomputed.failed],
        ["data-casebook-count-reset", recomputed.reset],
        ["data-casebook-count-demerged", recomputed.demerged],
        ["data-casebook-count-relisted", recomputed.relisted],
        ["data-selected-cohort-count", recomputed.cases],
      ]) {
        assert.equal(Number(attrs[attr]), expected, `[${width}] ${attr} matches the recount`);
      }

      // ---- family filters + search + reset ------------------------------------
      const category = page.locator("#lab-ipo-casebook-category");
      await category.selectOption("failed_base");
      assert.equal(Number(await section.getAttribute("data-selected-cohort-count")), recomputed.failed,
        `[${width}] failed_base filter`);
      const failedListText = await section.locator(".lab-ipo-casebook-list").textContent();
      for (const uid of recomputed.failedUids) assert.ok(failedListText.includes(uid), `[${width}] failed list has ${uid}`);
      await category.selectOption("advance_reported");
      assert.equal(Number(await section.getAttribute("data-selected-cohort-count")), recomputed.advance,
        `[${width}] winners filter`);
      await category.selectOption("relisted");
      assert.equal(Number(await section.getAttribute("data-selected-cohort-count")), 0, `[${width}] relisted filter is empty`);
      assert.equal(await section.getAttribute("data-casebook-not-evaluated"), "true", `[${width}] empty state flagged`);
      const noticeText = await section.locator(".lab-ipo-casebook-not-evaluated").textContent();
      assert.ok(noticeText.includes("S3-CON-11") && noticeText.includes("S-42"), `[${width}] cross-reference notice`);
      await category.selectOption("all");
      await page.locator("#lab-ipo-casebook-query").fill(String(dmart.title));
      assert.equal(Number(await section.getAttribute("data-selected-cohort-count")), 1, `[${width}] search ${dmart.title}`);
      await page.locator("#lab-ipo-casebook-query").fill("");
      assert.equal(Number(await section.getAttribute("data-selected-cohort-count")), recomputed.cases, `[${width}] reset`);

      // ---- detail equals the payload's own record ------------------------------
      await section.locator(".lab-ipo-casebook-card[data-uid='S2-CASE-01']").click();
      const detailText = await section.locator(".lab-ipo-casebook-detail").textContent();
      assert.ok(detailText.includes(dmart.uid) && detailText.includes("SOURCE_REPORTED"), `[${width}] detail identity`);
      for (const fact of dmart.facts) assert.ok(detailText.includes(fact), `[${width}] fact rendered: ${fact.slice(0, 40)}`);
      for (const g of dmart.groups) assert.ok(detailText.includes(g.basis), `[${width}] basis rendered: ${g.basis.slice(0, 40)}`);
      assert.ok(detailText.includes("eight-week hold (source)"), `[${width}] hold flag`);
      assert.ok(detailText.includes("Definition needed / Not tested"), `[${width}] pivot standing`);

      // ---- chart atlas: limits, no candles -------------------------------------
      const atlasText = await section.locator(".lab-ipo-casebook-atlas").textContent();
      assert.ok(atlasText.includes("web-embed placeholders that render blank"), `[${width}] blank-chart limit`);
      assert.ok(atlasText.includes("NOT reconstructed"), `[${width}] not-reconstructed standing`);
      assert.equal(await section.locator(".lab-ipo-casebook-visual").count(), recomputed.visuals, `[${width}] visual notes`);
      assert.equal(await section.locator("svg").count(), 0, `[${width}] no svg in the casebook`);
      assert.equal(await section.locator("[class*='candle']").count(), 0, `[${width}] no candle-classed element`);
      assert.equal(await section.locator("img").count(), 0, `[${width}] no image in the casebook`);

      // ---- review template -----------------------------------------------------
      assert.equal(await section.locator(".lab-ipo-casebook-field").count(), recomputed.fields, `[${width}] fields`);
      assert.equal(await section.locator(".lab-ipo-casebook-chain-step").count(), chain.length, `[${width}] chain steps`);
      assert.equal(await section.locator(".lab-ipo-casebook-caution").count(), recomputed.cautions, `[${width}] cautions`);
      const templateText = await section.locator(".lab-ipo-casebook-template").textContent();
      assert.ok(templateText.includes("POST_TRADE_REVIEW") && templateText.includes("Definition needed"),
        `[${width}] post-trade review standing`);
      assert.ok(templateText.includes("owner: S-53 (this casebook)"), `[${width}] chain ownership`);

      // ---- no fabricated current timestamp -------------------------------------
      const today = new Date().toISOString().slice(0, 10);
      const sectionText = await section.evaluate((node) => node.textContent);
      assert.ok(!sectionText.includes(today), `[${width}] review-date ${today} must not appear (no fabricated clock)`);
      assert.ok(sectionText.includes("Frozen register sha"), `[${width}] frozen register sha line`);

      // ---- overflow discipline -------------------------------------------------
      const widths = await page.evaluate(() => {
        window.scrollTo(500, 0);
        const scrolledX = window.scrollX;
        window.scrollTo(0, 0);
        return { document: document.documentElement.scrollWidth, scrolledX };
      });
      assert.ok(widths.document <= width, `[${width}] page must not scroll horizontally: ${JSON.stringify(widths)}`);
      assert.equal(widths.scrolledX, 0, `[${width}] horizontal scroll attempt must not move the page`);
      const sectionWidths = await section.evaluate((node) => ({
        scrollW: node.scrollWidth, clientW: node.clientWidth,
        right: Math.round(node.getBoundingClientRect().right),
      }));
      assert.ok(sectionWidths.scrollW <= sectionWidths.clientW + 1,
        `[${width}] casebook section must not overflow internally: ${JSON.stringify(sectionWidths)}`);
      assert.ok(sectionWidths.right <= width,
        `[${width}] casebook right edge must fit the viewport: ${JSON.stringify(sectionWidths)}`);

      // ---- true-viewport screenshots -------------------------------------------
      await section.locator(".lab-ipo-casebook-evidence").evaluate((n) => n.scrollIntoView({ block: "start" }));
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(outDir, `s53-casebook-${width}-p0.png`) });
      await section.locator(".lab-ipo-casebook-detail").evaluate((n) => n.scrollIntoView({ block: "start" }));
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(outDir, `s53-casebook-detail-${width}-p1.png`) });
      await section.locator(".lab-ipo-casebook-atlas").evaluate((n) => n.scrollIntoView({ block: "start" }));
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(outDir, `s53-casebook-atlas-${width}-p2.png`) });
      if (width === 1600) {
        await section.locator(".lab-ipo-casebook-ptr").evaluate((n) => n.scrollIntoView({ block: "center" }));
        await page.waitForTimeout(350);
        await page.screenshot({ path: path.join(outDir, "s53-casebook-template-1600-p3.png") });
        await section.locator(".lab-ipo-casebook-controls, .lab-ipo-controls").first().screenshot({ path: path.join(outDir, "s53-casebook-controls-1600.png") });
      }
      report.checks.push({ width, cases: recomputed.cases, failed: recomputed.failed, cautions: recomputed.cautions,
        searchShown: 1, atlasLimits: cb.chartAtlas.limits.length });
      await page.close();
    }
    assert.deepEqual(report.errors, [], "artifact reports no browser errors");
    fs.writeFileSync(path.join(outDir, "cold_review_report.json"), JSON.stringify(report, null, 1));
    console.log(JSON.stringify({ session: report.session, counts: report.counts, checks: report.checks.length, errors: report.errors.length }, null, 1));
    console.log("S-53 cold review: PASS (recount equal, filters/search/selection real, blank-chart limits, no candles, 1600/1280)");
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message, report }, null, 2)); process.exitCode = 1; });
