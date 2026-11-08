"use strict";
// S-49 cold review of the actual staged artifact: independent context-number
// reverification + real desktop interactions at 1600x1000 and 1280x800.
// Usage: node tools/s49_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s49-ipo-context-20261004-hermes02
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");
const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const data = payload(target);
const rows = data.ipoRadar.cohort;
const report = { session: data.session, cohort: rows.length, context: {}, checks: [], errors: [] };
const number = (x) => typeof x === "number" && Number.isFinite(x);
const displayed = (a, b, label) => assert.ok(Math.abs(a - b) <= 0.005000001, `${label}: ${a} vs ${b}`);

// --- independent numerical reverification of every context block
let known = 0, responseKnown = 0, historyKnown = 0, nullResponseWithPrices = 0;
for (const r of rows) {
  const c = r.context || {};
  const priceOk = number(c.issuePrice) && c.issuePrice > 0 && number(c.listingDayClose) && c.listingDayClose > 0;
  const expected = priceOk ? Math.round(((c.listingDayClose / c.issuePrice - 1) * 100) * 100) / 100 : null;
  if (number(c.listingResponsePct) !== (expected !== null)) {
    assert.fail(`${r.symbol}: response presence mismatch (payload ${c.listingResponsePct}, recomputed ${expected})`);
  }
  if (expected !== null) { displayed(c.listingResponsePct, expected, r.symbol + " response"); responseKnown++; }
  else if (number(c.issuePrice) || number(c.listingDayClose)) nullResponseWithPrices++;
  if (number(c.issuePrice) && c.issuePrice > 0) known++;
  const bars = number(c.priceHistoryBars) ? c.priceHistoryBars : 0;
  assert.equal(bars === 0, c.priceHistoryFirst === null && c.priceHistoryLast === null,
    `${r.symbol}: bar count must agree with the dated span`);
  if (bars > 0) {
    historyKnown++;
    assert.ok(c.priceHistoryFirst <= c.priceHistoryLast, `${r.symbol}: history span ordered`);
    const hist = (r.positionMap && Array.isArray(r.positionMap.history)) ? r.positionMap.history : [];
    assert.ok(bars >= hist.length, `${r.symbol}: full bar count cannot be smaller than the shown window`);
    if (hist.length) assert.equal(c.priceHistoryLast, hist[hist.length - 1].date, `${r.symbol}: last history date matches the last shown bar`);
  } else {
    assert.equal(c.priceHistoryFirstClose, null, `${r.symbol}: no first close without bars`);
    assert.equal(c.priceHistoryLastClose, null, `${r.symbol}: no last close without bars`);
  }
}
report.context = { issuePriceKnown: known, responseKnown, historyKnown,
  rowsWithOnePriceMissing: nullResponseWithPrices, of: rows.length };
const withPrice = rows.find((r) => number((r.context || {}).issuePrice) && r.context.issuePrice > 0);
const withoutPrice = rows.find((r) => !number((r.context || {}).issuePrice) && !number((r.context || {}).listingDayClose));
assert.ok(withPrice, "at least one cohort row carries a supplied issue price");
report.context.suppliedExample = { symbol: withPrice.symbol, response: withPrice.context.listingResponsePct };
report.context.missingExample = withoutPrice ? withoutPrice.symbol : null;

// --- real desktop interactions on the actual artifact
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

      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), rows.length, "cohort total");
      assert.equal(Number(await panel.getAttribute("data-context-cohort-total")), rows.length, "context denominator equals the cohort");
      assert.equal(Number(await panel.getAttribute("data-context-issue-price-known")), known, "issue-price known count");
      assert.equal(Number(await panel.getAttribute("data-context-listing-response-known")), responseKnown, "response known count");
      assert.equal(Number(await panel.getAttribute("data-context-price-history-available")), historyKnown, "history count");
      const countsText = await panel.locator(".lab-ipo-context-counts").textContent();
      assert.ok(countsText.includes(`Issue price known: ${known} of ${rows.length}`), countsText);
      assert.ok(countsText.includes(`Listing response known: ${responseKnown} of ${rows.length}`), countsText);
      assert.ok((await panel.locator(".lab-ipo-context").textContent()).includes("not admitted for any name"));

      // supplied example: select by query, then assert the checklist chips
      await page.locator("#lab-ipo-query").fill(withPrice.symbol);
      await panel.locator("tbody .lab-ipo-select").filter({ hasText: withPrice.symbol }).click();
      const chips = await panel.evaluate((node) => Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-review .lab-ipo-ctx-item")].map((item) => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])));
      assert.equal(chips["listing-date"], withPrice.identityState === "verified" ? "SATISFIED" : "PARTIAL", `${withPrice.symbol} listing date chip`);
      assert.equal(chips["issue-price"], "SATISFIED");
      assert.equal(chips["listing-response"], "SATISFIED");
      assert.equal(chips["subscription"], "UNKNOWN");
      assert.equal(chips["result-dates"], "UNKNOWN");
      assert.equal(chips["demand"], withPrice.context.priceHistoryBars > 0 ? "PARTIAL" : "UNKNOWN");
      const detailText = await panel.locator(".lab-ipo-ctx-review").textContent();
      const expectedStr = `${withPrice.context.listingResponsePct > 0 ? "+" : ""}${withPrice.context.listingResponsePct.toFixed(2)}% (listing-day close ₹${withPrice.context.listingDayClose.toFixed(2)})`;
      assert.ok(detailText.includes(expectedStr), `${expectedStr} missing in: ${detailText.slice(0, 300)}`);
      assert.ok(!/recommend/i.test(detailText), "no recommendation wording");
      if (withoutPrice) {
        await page.locator("#lab-ipo-query").fill(withoutPrice.symbol);
        await panel.locator("tbody .lab-ipo-select").filter({ hasText: withoutPrice.symbol }).click();
        const missingChips = await panel.evaluate((node) => Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-review .lab-ipo-ctx-item")].map((item) => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])));
        assert.equal(missingChips["issue-price"], "UNKNOWN", `${withoutPrice.symbol} missing issue price stays UNKNOWN`);
        assert.equal(missingChips["listing-response"], "UNKNOWN");
      }
      await page.locator("#lab-ipo-query").fill("");

      // filter reconciliation on the real cohort
      await page.locator("#lab-ipo-context-filter").selectOption("known");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), known, "known filter reconciles");
      await page.locator("#lab-ipo-context-filter").selectOption("unavailable");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), rows.length - known, "unavailable filter reconciles");
      await page.locator("#lab-ipo-context-filter").selectOption("all");

      assert.ok(await panel.evaluate((e) => e.scrollWidth <= e.clientWidth + 1), `panel must not overflow at ${width}`);
      await panel.locator(".lab-ipo-context").screenshot({ path: path.join(root, "output/playwright", `s49-context-${width}.png`) });
      // S-61: the selected-name card lives in the "03 · Stock detail" tab panel.
      await page.locator("#lab-ipo-tab-detail").click();
      await panel.locator(".lab-ipo-detail").screenshot({ path: path.join(root, "output/playwright", `s49-detail-${width}.png`) });
      report.checks.push({ width, known, responseKnown, historyKnown, chips: true, filter: true });
      await page.close();
    }
    assert.deepEqual(report.errors, []);
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.stack, report }, null, 2)); process.exitCode = 1; });
