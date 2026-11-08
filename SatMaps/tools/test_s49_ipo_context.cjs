"use strict";

// S-49 IPO context/data-sufficiency checklist: model + DOM fixtures at desktop width.
// Attribution-ID: attr-satmaps-s49-ipo-context-20261004-hermes02

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { chromium } = require(path.resolve(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"));
const source = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "lab.js"), "utf8");
const styles = ["app.css", "lab.css"].map(name => fs.readFileSync(path.join(__dirname, "..", "ui", "css", name), "utf8")).join("\n");
const sandbox = { window: {}, document: {} };
vm.runInNewContext(source, sandbox, { filename: "ui/js/lab.js" });
const { buildIpoLabModel } = sandbox.window.SATMAPS_LAB;

const history = (dates) => dates.map((date, i) => ({ date, o: 100 + i, h: 102 + i, l: 98 + i, c: 101 + i }));
const radar = {
  session: "2026-10-01",
  windowSessions: 15,
  benchmark: { name: "vsUniverse", nifty50: null, reason: "the NIFTY 50 close series is not loaded by this build — vsNiftyPct is null with a reason, never 0; the ranking reads vsUniversePct" },
  cohort: [
    { symbol: "AAA", origin: "mainboard", identityState: "verified", listed: "2026-09-20", mapped: true, stage: "Observed",
      context: { issuePrice: 100, listingDayClose: 112.5, listingResponsePct: 12.5, priceHistoryBars: 21,
        priceHistoryFirst: "2026-09-20", priceHistoryLast: "2026-10-01", priceHistoryFirstClose: 105.5, priceHistoryLastClose: 118.25 },
      positionMap: { definitionVersion: "ipo-descriptive-v1.0", history: history(["2026-09-29", "2026-09-30", "2026-10-01"]),
        daily: { ema21: 110, atr14: 4, distanceAtr: 2.06, distanceAtrExact: 2.06, bars: 21 }, weekly: { sma10: 100, atr14: 5, distanceAtr: 3.65, distanceAtrExact: 3.65, completedBars: 3, totalBars: 4 }, state: "above_daily_above_weekly" },
      episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "fixture lineage unavailable", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "BBB", origin: "sme", identityState: "provisional", listed: "2026-09-25", mapped: true, stage: "Observed",
      context: { issuePrice: 40, listingDayClose: 38, listingResponsePct: -5, priceHistoryBars: 1,
        priceHistoryFirst: "2026-09-25", priceHistoryLast: "2026-09-25", priceHistoryFirstClose: 38.1, priceHistoryLastClose: 38.1 },
      positionMap: { definitionVersion: "ipo-descriptive-v1.0", history: history(["2026-09-25"]), daily: { distanceAtr: null }, weekly: { distanceAtr: null }, state: "unavailable" },
      episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "insufficient history", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "CCC", origin: "mainboard", identityState: "unverified", listed: null, mapped: false, stage: "Unavailable",
      context: { issuePrice: null, listingDayClose: null, listingResponsePct: null, priceHistoryBars: 0,
        priceHistoryFirst: null, priceHistoryLast: null, priceHistoryFirstClose: null, priceHistoryLastClose: null },
      positionMap: null, episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "listing date unparsed", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "DDD", origin: "mainboard", identityState: "provisional", listed: "2026-09-28", mapped: false, stage: "Unavailable",
      context: { issuePrice: 10, listingDayClose: null, listingResponsePct: null, priceHistoryBars: 0,
        priceHistoryFirst: null, priceHistoryLast: null, priceHistoryFirstClose: null, priceHistoryLastClose: null },
      positionMap: null, episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "insufficient history", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
  ],
};
radar.lifecycleDefinition = { id: "ipo-descriptive-v1.0", researchOnly: true };

const model = buildIpoLabModel(radar, { sourceAsOf: "2026-09-21", sourceFile: "frozen.csv", ingestedAt: "2026-09-27T14:38:23", stale: true });
assert.strictEqual(model.rows.length, 4);
assert.strictEqual(model.benchmark.nifty50, null, "benchmark block rides into the model for the market row");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    const errors = [];
    page.on("pageerror", error => errors.push(String(error)));
    page.on("console", message => { if (["error", "warning"].includes(message.type())) errors.push(`${message.type()}: ${message.text()}`); });
    await page.setContent("<main id=\"labwrap\"></main>");
    await page.addStyleTag({ content: styles });
    await page.evaluate((input) => { window.DATA = input; }, { lab: null, ipoRadar: radar, ipoIdentity: { sourceAsOf: "2026-09-21", sourceFile: "frozen.csv", ingestedAt: "2026-09-27T14:38:23", stale: true } });
    await page.addScriptTag({ content: source });
    await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
    // S-61: the name table now lives in the "02 · Position map" tab panel (preview
    // 22b) inside its "Read all" disclosure. Activate and open before interacting;
    // every assertion below is unchanged.
    await page.locator("#lab-ipo-tab-map").click();
    await page.locator("#lab-v1-artboard-ipo .lab-ipo-map-table").evaluate(node => { node.open = true; });
    const panel = page.locator("#lab-v1-artboard-ipo");

    const initial = await panel.evaluate(node => ({
      issuePriceKnown: node.dataset.contextIssuePriceKnown,
      responseKnown: node.dataset.contextListingResponseKnown,
      historyAvailable: node.dataset.contextPriceHistoryAvailable,
      total: node.dataset.contextCohortTotal,
      contextFilter: !!node.querySelector("#lab-ipo-context-filter"),
      countsText: node.querySelector(".lab-ipo-context-counts")?.textContent || "",
      legendText: node.querySelector(".lab-ipo-ctx-legend")?.textContent || "",
      notesText: node.querySelector(".lab-ipo-ctx-notes")?.textContent || "",
    }));
    assert.strictEqual(initial.issuePriceKnown, "3", "CCC has no issue price; the other three do");
    assert.strictEqual(initial.responseKnown, "2", "AAA premium + BBB discount");
    assert.strictEqual(initial.historyAvailable, "2", "only names with dated bars");
    assert.strictEqual(initial.total, "4", "every name stays in the denominator");
    assert(initial.contextFilter, "issue-price filter control exists");
    assert(initial.countsText.includes("Issue price known: 3 of 4"), initial.countsText);
    assert(initial.countsText.includes("Listing response known: 2 of 4"), initial.countsText);
    assert(initial.countsText.includes("Price history from listing: 2 of 4"), initial.countsText);
    assert(initial.countsText.includes("not admitted for any name"), initial.countsText);
    for (const token of ["SATISFIED", "NOT_SATISFIED", "PARTIAL", "UNKNOWN", "EXCEPTION_APPLIES", "ADVANCED_DISCRETION_REQUIRED"]) {
      assert(initial.legendText.includes(token), `legend carries ${token}`);
    }
    assert(initial.legendText.includes("definition-needed"), "advanced-discretion value keeps its register note");
    for (const needle of ["PSP", "LATENTVIEW", "APOLLO", "AWL", "offer for sale", "premium listing", "Do not invent the missing fact"]) {
      assert(initial.notesText.includes(needle), `manual notes carry ${needle}`);
    }

    // --- supplied case (AAA): full checklist, exact evidence lines
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "AAA" }).click();
    const aaa = await panel.locator(".lab-ipo-ctx-review").evaluate(node => ({
      ids: [...node.querySelectorAll(".lab-ipo-ctx-item")].map(item => item.dataset.ctxId),
      statuses: Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-item")].map(item => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])),
      text: node.textContent,
    }));
    assert.deepStrictEqual(aaa.ids, ["listing-date", "price-history", "issue-price", "listing-response", "subscription", "result-dates", "demand", "market", "theme-catalyst", "float-ownership", "issue-size-ofs", "listing-type"], "checklist order");
    assert.strictEqual(aaa.statuses["listing-date"], "SATISFIED");
    assert.strictEqual(aaa.statuses["price-history"], "SATISFIED");
    assert.strictEqual(aaa.statuses["issue-price"], "SATISFIED");
    assert.strictEqual(aaa.statuses["listing-response"], "SATISFIED");
    assert.strictEqual(aaa.statuses["subscription"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["result-dates"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["demand"], "PARTIAL");
    assert.strictEqual(aaa.statuses["market"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["theme-catalyst"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["float-ownership"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["issue-size-ofs"], "UNKNOWN");
    assert.strictEqual(aaa.statuses["listing-type"], "UNKNOWN");
    assert(aaa.text.includes("2026-09-20 · identity verified"), aaa.text);
    assert(aaa.text.includes("21 dated session(s) observed, 2026-09-20 → 2026-10-01"), aaa.text);
    assert(aaa.text.includes("₹100.00"), aaa.text);
    assert(aaa.text.includes("+12.50% (listing-day close ₹112.50)"), aaa.text);
    assert(aaa.text.includes("first close ₹105.50 → latest close ₹118.25"), aaa.text);
    assert(aaa.text.includes("does not judge them"), aaa.text);
    assert(aaa.text.includes("the NIFTY 50 close series is not loaded by this build"), aaa.text);
    assert(!aaa.text.includes("recommendation"), "no recommendation wording in the checklist");

    // --- discount + partial-identity case (BBB)
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "BBB" }).click();
    const bbb = await panel.evaluate(node => Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-review .lab-ipo-ctx-item")].map(item => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])));
    assert.strictEqual(bbb["listing-date"], "PARTIAL", "provisional identity keeps the date partial");
    assert.strictEqual(bbb["listing-response"], "SATISFIED");
    const bbbText = await panel.locator(".lab-ipo-ctx-review").textContent();
    assert(bbbText.includes("-5.00% (listing-day close ₹38.00)"), bbbText);

    // --- missing date case (CCC): listing date unknown, history unknown
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "CCC" }).click();
    const ccc = await panel.evaluate(node => Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-review .lab-ipo-ctx-item")].map(item => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])));
    assert.strictEqual(ccc["listing-date"], "UNKNOWN");
    assert.strictEqual(ccc["price-history"], "UNKNOWN");
    assert.strictEqual(ccc["issue-price"], "UNKNOWN");
    assert.strictEqual(ccc["demand"], "UNKNOWN");

    // --- absent-history case (DDD): NOT_SATISFIED and close-missing response
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "DDD" }).click();
    const ddd = await panel.evaluate(node => Object.fromEntries([...node.querySelectorAll(".lab-ipo-ctx-review .lab-ipo-ctx-item")].map(item => [item.dataset.ctxId, item.querySelector(".lab-ipo-ctx-status").textContent])));
    assert.strictEqual(ddd["price-history"], "NOT_SATISFIED");
    assert.strictEqual(ddd["listing-response"], "UNKNOWN");
    const dddText = await panel.locator(".lab-ipo-ctx-review").textContent();
    assert(dddText.includes("Cannot be computed: the listing-day close is missing."), dddText);

    // --- filter reconciliation
    await page.locator("#lab-ipo-context-filter").selectOption("known");
    assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "3");
    assert.strictEqual(await panel.getAttribute("data-context-cohort-total"), "3");
    assert.deepStrictEqual((await panel.locator("tbody .lab-ipo-select").allTextContents()).sort(), ["AAA", "BBB", "DDD"]);
    const filteredCounts = await panel.locator(".lab-ipo-context-counts").textContent();
    assert(filteredCounts.includes("Issue price known: 3 of 3"), filteredCounts);
    await page.locator("#lab-ipo-context-filter").selectOption("unavailable");
    assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
    assert.deepStrictEqual(await panel.locator("tbody .lab-ipo-select").allTextContents(), ["CCC"]);
    await page.locator("#lab-ipo-context-filter").selectOption("all");
    assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "4");

    for (const viewport of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
      await page.setViewportSize(viewport);
      const widths = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
      assert(widths.document <= viewport.width && widths.body <= viewport.width,
        `checklist must not overflow at ${viewport.width}: ${JSON.stringify(widths)}`);
    }
    assert.deepStrictEqual(errors, [], "renderer reports no browser errors");
    console.log("S-49 IPO context checklist: model + DOM fixtures pass (supplied/missing/discount/partial/absent cases, filter reconciliation, desktop widths)");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
