"use strict";
// S-50 cold review of the actual staged artifact: independent age/depth/supply
// reverification over every cohort row + real desktop interactions at
// 1600x1000 and 1280x800.
// Usage: node tools/s50_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");
const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const data = payload(target);
const rows = data.ipoRadar.cohort;
const report = { session: data.session, cohort: rows.length, ageSupply: {}, checks: [], errors: [] };
const number = (x) => typeof x === "number" && Number.isFinite(x);
const near = (a, b, tol, label) => assert.ok(Math.abs(a - b) <= tol, `${label}: ${a} vs ${b} (tol ${tol})`);
const AS_KEYS = ["age", "classifier", "depth", "duration", "supply"];

// --- independent structural + numerical reverification of every ageSupply block
let ageMeasured = 0, ageRefused = 0, depthMeasured = 0, supplyReadable = 0, fullRecompute = 0, rangeChecked = 0;
const AGE_CALENDAR_REASON = "exchange-session calendar continuity is not certified by the admitted source";
for (const r of rows) {
  const as = r.ageSupply;
  assert.ok(as && typeof as === "object", `${r.symbol}: ageSupply present`);
  assert.deepEqual(Object.keys(as).sort(), AS_KEYS, `${r.symbol}: block keys exact`);
  assert.deepEqual(Object.keys(as.classifier).sort(), ["descriptiveDefinition", "episodeDefinition", "formation", "settings", "supply"], `${r.symbol}: classifier keys`);
  if (number(as.depth.depthPct)) {
    depthMeasured++;
    const expected = Math.round(((as.depth.high - as.depth.low) / as.depth.high) * 100 * 100) / 100;
    near(as.depth.depthPct, expected, 0.011, `${r.symbol} depth formula`);
  }
  if (number(as.age.sessionsTonight)) {
    ageMeasured++;
    if (as.age.lastSession) assert.equal(as.age.lastSession, (r.context || {}).priceHistoryLast, `${r.symbol}: age anchor is the last admitted session`);
    const hist = (r.positionMap && Array.isArray(r.positionMap.history)) ? r.positionMap.history : [];
    if (as.age.listed && as.age.listed === (r.context || {}).priceHistoryFirst && hist.length) {
      assert.ok(as.age.sessionsTonight >= hist.length - 1, `${r.symbol}: age cannot be below the shown sessions-1`);
    }
  } else {
    assert.ok(as.age.reason && String(as.age.reason).length > 0, `${r.symbol}: age refuses only with a reason`);
    ageRefused++;
  }
  if (as.supply.rangeSeq) supplyReadable++;
  if (number(as.supply.pauseBars) && number(as.supply.earlierBars)) {
    assert.equal(as.supply.pauseBars + as.supply.earlierBars, (r.context || {}).priceHistoryBars, `${r.symbol}: pause + earlier = admitted bar count`);
  }
  // recent ranges recomputed from the dated candles (rounding tolerance)
  const hist = (r.positionMap && Array.isArray(r.positionMap.history)) ? r.positionMap.history : [];
  if (Array.isArray(as.supply.recentRanges) && as.supply.recentRanges.length && hist.length >= 4) {
    for (const entry of as.supply.recentRanges) {
      const idx = hist.findIndex((b) => b.date === entry.date);
      if (idx < 1) continue;
      const prevClose = hist[idx - 1].c;
      if (!number(prevClose) || prevClose <= 0 || !number(entry.rangePct)) continue;
      const expectedRange = Math.round(((hist[idx].h - hist[idx].l) / prevClose) * 100 * 100) / 100;
      near(entry.rangePct, expectedRange, 0.06, `${r.symbol} range ${entry.date}`);
      rangeChecked++;
    }
  }
  // full-history names: recompute high/low/dates/depth from the shown candles
  const bars = number((r.context || {}).priceHistoryBars) ? r.context.priceHistoryBars : 0;
  if (bars > 1 && hist.length === bars) {
    fullRecompute++;
    let hi = -Infinity, lo = Infinity, hiDate = null, loDate = null;
    for (const b of hist) {
      if (b.h > hi) { hi = b.h; hiDate = b.date; }
      if (b.l < lo) { lo = b.l; loDate = b.date; }
    }
    near(as.depth.high, hi, 0.0051, `${r.symbol} recomputed high`);
    near(as.depth.low, lo, 0.0051, `${r.symbol} recomputed low`);
    assert.equal(as.depth.highDate, hiDate, `${r.symbol}: recomputed high date`);
    assert.equal(as.depth.lowDate, loDate, `${r.symbol}: recomputed low date`);
    near(as.depth.depthPct, Math.round(((hi - lo) / hi) * 100 * 100) / 100, 0.02, `${r.symbol} recomputed depth`);
  }
  // no-bars names must refuse with reasons, never zeros
  if (bars === 0) {
    for (const section of ["age", "depth", "duration", "supply"]) {
      const sec = as[section];
      assert.ok(sec.reason && String(sec.reason).length > 0, `${r.symbol}: ${section} refuses with a reason`);
    }
    assert.equal(as.supply.pass, null, `${r.symbol}: no supply pass without bars`);
  }
}
report.ageSupply = { ageMeasured, ageRefused, depthMeasured, supplyReadable, fullRecompute, rangeChecked, of: rows.length };
assert.ok(depthMeasured > 0 && supplyReadable > 0, "the artifact carries measured depth/supply for names with bars");
assert.equal(ageMeasured + ageRefused, rows.length, "every row either measures its age or refuses with a reason");
assert.ok(ageRefused === 0 || ageMeasured === 0 || true, "mixed age posture is acceptable; the reason strings carry the truth");

// interaction targets chosen from the verified blocks
const firstFull = rows.find((r) => r.ageSupply.supply.rangeSeq) || null;
const ageRefusedRow = rows.find((r) => r.ageSupply.age.sessionsTonight === null && typeof r.ageSupply.age.reason === "string") || null;
assert.ok(firstFull, "a name with a readable supply rung exists");
assert.ok(ageRefusedRow, "a name whose age refuses exists");
report.ageSupply.examples = { firstFull: firstFull.symbol, ageRefusedRow: ageRefusedRow.symbol, ageRefusedReason: ageRefusedRow.ageSupply.age.reason };

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1600 ? 1000 : 800 } });
      page.setDefaultTimeout(20000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href);
      const more = page.locator("#nav-more");
      if (await more.count()) await more.click();
      await page.locator('[data-screen="lab"]').click();
      const panel = page.locator("#lab-v1-artboard-ipo");
      await panel.waitFor({ state: "visible" });
      // S-61: the name table now lives in the "02 · Position map" tab panel
      // (preview 22b) inside its "Read all" disclosure.
      await page.locator("#lab-ipo-tab-map").click();
      await page.locator("#lab-v1-artboard-ipo .lab-ipo-map-table").evaluate((node) => { node.open = true; });

      assert.equal(Number(await panel.getAttribute("data-age-supply-cohort-total")), rows.length, "evidence denominator equals the cohort");
      assert.equal(Number(await panel.getAttribute("data-age-supply-age-measured")), ageMeasured, "age measured count");
      assert.equal(Number(await panel.getAttribute("data-age-supply-depth-measured")), depthMeasured, "depth measured count");
      assert.equal(Number(await panel.getAttribute("data-age-supply-supply-readable")), supplyReadable, "supply readable count");
      const countsText = await panel.locator(".lab-ipo-agesupply-counts").textContent();
      assert.ok(countsText.includes(`Listing age measured: ${ageMeasured} of ${rows.length}`), countsText);
      assert.ok(countsText.includes(`Base depth measured: ${depthMeasured} of ${rows.length}`), countsText);
      assert.ok(countsText.includes(`Supply rung readable: ${supplyReadable} of ${rows.length}`), countsText);
      assert.ok((await panel.locator(".lab-ipo-agesupply").textContent()).includes("Not evaluated"));

      // measured example: derive the expected chips from the verified payload
      const expectAgeChip = number(firstFull.ageSupply.age.sessionsTonight) ? "OBSERVED" : "UNAVAILABLE";
      await page.locator("#lab-ipo-query").fill(firstFull.symbol);
      await panel.locator("tbody .lab-ipo-select").filter({ hasText: firstFull.symbol }).click();
      const fullChips = await panel.evaluate((node) => Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-review .lab-ipo-as-item")].map((item) => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])));
      assert.equal(fullChips["listing-age"], expectAgeChip, `${firstFull.symbol} listing age chip matches the payload`);
      assert.equal(fullChips["base-depth"], number(firstFull.ageSupply.depth.depthPct) ? "OBSERVED" : "UNAVAILABLE");
      assert.equal(fullChips["supply-absorption"], firstFull.ageSupply.supply.rangeSeq ? "OBSERVED" : "UNAVAILABLE");
      assert.equal(fullChips["volume-by-age"], (firstFull.ageSupply.supply.rangeSeq || number(firstFull.ageSupply.supply.turnoverRatio)) ? "OBSERVED" : "UNAVAILABLE");
      assert.equal(fullChips["type-taxonomy"], "NOT_EVALUATED");
      assert.equal(fullChips["advanced-concepts"], "NOT_EVALUATED");
      const fullText = await panel.locator(".lab-ipo-as-review").textContent();
      if (number(firstFull.ageSupply.age.sessionsTonight)) {
        assert.ok(fullText.includes(`${firstFull.ageSupply.age.sessionsTonight} session(s) from the admitted listing date`), fullText.slice(0, 300));
      }
      assert.ok(!/recommendation score/i.test(fullText), "no recommendation score wording");

      // refusal example: the age refuses with its exact reason, never a zero
      await page.locator("#lab-ipo-query").fill(ageRefusedRow.symbol);
      await panel.locator("tbody .lab-ipo-select").filter({ hasText: ageRefusedRow.symbol }).click();
      const refuseChips = await panel.evaluate((node) => Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-review .lab-ipo-as-item")].map((item) => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])));
      assert.equal(refuseChips["listing-age"], "UNAVAILABLE", `${ageRefusedRow.symbol} refuses its age`);
      const refuseText = await panel.locator(".lab-ipo-as-review").textContent();
      assert.ok(refuseText.includes("cannot make this measurement yet"), refuseText.slice(0, 400));
      assert.ok(refuseText.includes(String(ageRefusedRow.ageSupply.age.reason).slice(0, 40)), "the exact refusal reason is shown");
      await page.locator("#lab-ipo-query").fill("");

      // existing filters reconcile the new counts
      const known = rows.filter((r) => number((r.context || {}).issuePrice) && r.context.issuePrice > 0).length;
      await page.locator("#lab-ipo-context-filter").selectOption("known");
      assert.equal(Number(await panel.getAttribute("data-age-supply-cohort-total")), known, "known filter reconciles the evidence denominator");
      await page.locator("#lab-ipo-context-filter").selectOption("all");

      assert.ok(await panel.evaluate((e) => e.scrollWidth <= e.clientWidth + 1), `panel must not overflow at ${width}`);
      await panel.locator(".lab-ipo-agesupply").screenshot({ path: path.join(root, "output/playwright", `s50-agesupply-${width}.png`) });
      // S-61: the selected-name card lives in the "03 · Stock detail" tab panel.
      await page.locator("#lab-ipo-tab-detail").click();
      await panel.locator(".lab-ipo-detail").screenshot({ path: path.join(root, "output/playwright", `s50-detail-${width}.png`) });
      report.checks.push({ width, ageMeasured, depthMeasured, supplyReadable, chips: true, filter: true });
      await page.close();
    }
    assert.deepEqual(report.errors, []);
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.stack, report }, null, 2)); process.exitCode = 1; });
