"use strict";

// S-50 age/type/supply evidence: model + DOM fixtures at desktop width.
// Attribution-ID: attr-satmaps-s50-ipo-age-supply-20261004-hermes04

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
const settings = { windowSessions: 15, jCurveMinBars: 3, jCurveMaxBars: 7, contractBars: 3, flagMinBars: 7, flagMaxBars: 14, baseMinBars: 7, baseMaxDepthPct: 35, tightRunBars: 3 };
const classifier = { formation: "ipo_radar_pattern + IPO_RADAR_RULES", supply: "ipo_radar_supply + IPO_RADAR_RULES", descriptiveDefinition: "ipo-descriptive-v1.0", episodeDefinition: "ipo-base-episode-v1.0", settings };

const radar = {
  session: "2026-10-01",
  windowSessions: 15,
  benchmark: { name: "vsUniverse", nifty50: null, reason: "the NIFTY 50 close series is not loaded by this build" },
  cohort: [
    { symbol: "AAA", origin: "mainboard", identityState: "verified", listed: "2026-09-05", mapped: true, stage: "Observed",
      context: { issuePrice: 100, listingDayClose: 112.5, listingResponsePct: 12.5, priceHistoryBars: 21, priceHistoryFirst: "2026-09-05", priceHistoryLast: "2026-10-01", priceHistoryFirstClose: 105.5, priceHistoryLastClose: 118.25 },
      ageSupply: {
        classifier,
        age: { sessionsTonight: 21, listed: "2026-09-05", firstSession: "2026-09-05", lastSession: "2026-10-01", reason: null },
        depth: { depthPct: 12.5, high: 110, highDate: "2026-09-15", low: 96.25, lowDate: "2026-09-08", reason: null },
        duration: { contractingRunBars: 4, tightRunBars: 3, tightRunStart: "2026-09-25", tightRunEnd: "2026-09-29", episodeAgeSessions: 9, reason: null },
        supply: { pass: true, clause: "shrinking 3-bar sequence, 2 inside bar(s), turnover through the pause 0.50× its own earlier bars", insideCount: 2, higherLow: true, pullbackPct: 1.25, rangeSeq: "shrinking", turnoverRatio: 0.5, pauseBars: 3, earlierBars: 18, recentRanges: [{ date: "2026-09-29", rangePct: 2.4 }, { date: "2026-09-30", rangePct: 1.9 }, { date: "2026-10-01", rangePct: 1.2 }], reason: null },
      },
      pattern: { state: "Base watch", nearMiss: false, failedClause: null, pivot: 108, stop: 100, distancePct: 1.2, distanceRangeMult: 2.0 },
      positionMap: { definitionVersion: "ipo-descriptive-v1.0", history: history(["2026-09-29", "2026-09-30", "2026-10-01"]),
        daily: { ema21: 110, atr14: 4, distanceAtr: 2.06, distanceAtrExact: 2.06, bars: 21 }, weekly: { sma10: 100, atr14: 5, distanceAtr: 3.65, distanceAtrExact: 3.65, completedBars: 3, totalBars: 4 }, state: "above_daily_above_weekly" },
      episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "fixture lineage unavailable", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "BBB", origin: "sme", identityState: "provisional", listed: "2026-09-28", mapped: true, stage: "Observed",
      context: { issuePrice: null, listingDayClose: null, listingResponsePct: null, priceHistoryBars: 2, priceHistoryFirst: "2026-09-28", priceHistoryLast: "2026-09-29", priceHistoryFirstClose: 96.0, priceHistoryLastClose: 93.84 },
      ageSupply: {
        classifier,
        age: { sessionsTonight: null, listed: "2026-09-28", firstSession: "2026-09-28", lastSession: "2026-09-29", reason: "exchange-session calendar continuity is not certified by the admitted source" },
        depth: { depthPct: 8.0, high: 102, highDate: "2026-09-28", low: 93.84, lowDate: "2026-09-29", reason: null },
        duration: { contractingRunBars: null, tightRunBars: null, tightRunStart: null, tightRunEnd: null, episodeAgeSessions: null, reason: "fewer than 3 dated sessions — no contraction or tight-run read yet" },
        supply: { pass: false, clause: "range sequence unavailable (2 bar(s))", insideCount: 1, higherLow: null, pullbackPct: 3.1, rangeSeq: null, turnoverRatio: null, pauseBars: null, earlierBars: null, recentRanges: [{ date: "2026-09-28", rangePct: 4.0 }, { date: "2026-09-29", rangePct: 3.2 }], reason: null },
      },
      pattern: { state: "Warm-up", nearMiss: false, failedClause: "only 2 priced session(s) — the formation read needs 3 (a missing read, not a failed one)", pivot: null, stop: null, distancePct: null, distanceRangeMult: null },
      positionMap: { definitionVersion: "ipo-descriptive-v1.0", history: history(["2026-09-28", "2026-09-29"]), daily: { distanceAtr: null }, weekly: { distanceAtr: null }, state: "unavailable" },
      episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "insufficient history", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "CCC", origin: "mainboard", identityState: "unverified", listed: null, mapped: false, stage: "Unavailable",
      context: { issuePrice: 30, listingDayClose: null, listingResponsePct: null, priceHistoryBars: 0, priceHistoryFirst: null, priceHistoryLast: null, priceHistoryFirstClose: null, priceHistoryLastClose: null },
      ageSupply: {
        classifier: {},
        age: { sessionsTonight: null, listed: null, firstSession: null, lastSession: null, reason: "no priced session for this name yet in the loaded window" },
        depth: { depthPct: null, high: null, highDate: null, low: null, lowDate: null, reason: "no priced session for this name yet in the loaded window" },
        duration: { contractingRunBars: null, tightRunBars: null, tightRunStart: null, tightRunEnd: null, episodeAgeSessions: null, reason: "no priced session for this name yet in the loaded window" },
        supply: { pass: null, clause: null, insideCount: null, higherLow: null, pullbackPct: null, rangeSeq: null, turnoverRatio: null, pauseBars: null, earlierBars: null, recentRanges: [], reason: "no priced session for this name yet in the loaded window" },
      },
      pattern: {},
      positionMap: null, episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "listing date unparsed", candidateAgeBucket: "unknown", lifecycleDisposition: "unavailable",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
    { symbol: "DDD", origin: "mainboard", identityState: "verified", listed: "2026-08-20", mapped: true, stage: "Observed",
      context: { issuePrice: 250, listingDayClose: 300, listingResponsePct: 20, priceHistoryBars: 30, priceHistoryFirst: "2026-08-20", priceHistoryLast: "2026-10-01", priceHistoryFirstClose: 300, priceHistoryLastClose: 176.4 },
      ageSupply: {
        classifier,
        age: { sessionsTonight: 34, listed: "2026-08-20", firstSession: "2026-08-20", lastSession: "2026-10-01", reason: null },
        depth: { depthPct: 41.2, high: 300, highDate: "2026-08-20", low: 176.4, lowDate: "2026-10-01", reason: null },
        duration: { contractingRunBars: 2, tightRunBars: null, tightRunStart: null, tightRunEnd: null, episodeAgeSessions: null, reason: null },
        supply: { pass: false, clause: "the last 3 ranges are mixed (3.10% → 2.40% → 2.90%)", insideCount: 4, higherLow: false, pullbackPct: 41.2, rangeSeq: "mixed", turnoverRatio: 1.4, pauseBars: 3, earlierBars: 27, recentRanges: [{ date: "2026-09-29", rangePct: 3.1 }, { date: "2026-09-30", rangePct: 2.4 }, { date: "2026-10-01", rangePct: 2.9 }], reason: null },
      },
      pattern: { state: "No contraction yet", nearMiss: true, failedClause: "base: depth 41.2% is over the 35% ceiling (bottom carving)", pivot: null, stop: null, distancePct: null, distanceRangeMult: null },
      positionMap: { definitionVersion: "ipo-descriptive-v1.0", history: history(["2026-09-29", "2026-09-30", "2026-10-01"]), daily: { distanceAtr: -1.2, bars: 30 }, weekly: { distanceAtr: null }, state: "below_daily_within_weekly" },
      episodes: [], latestEpisode: null, lifecycleState: "unavailable", lifecycleReason: "canonical IPO radar rule has not observed a Base watch candidate", candidateAgeBucket: "unknown", lifecycleDisposition: "no_base_observed",
      plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." } },
  ],
};
radar.lifecycleDefinition = { id: "ipo-descriptive-v1.0", researchOnly: true };

const model = buildIpoLabModel(radar, { sourceAsOf: "2026-09-21", sourceFile: "frozen.csv", ingestedAt: "2026-09-27T14:38:23", stale: true });
assert.strictEqual(model.rows.length, 4);
assert.strictEqual(model.rows.find(r => r.symbol === "AAA").ageSupply.age.sessionsTonight, 21, "model rides the ageSupply block through");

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
      total: node.dataset.ageSupplyCohortTotal,
      age: node.dataset.ageSupplyAgeMeasured,
      depth: node.dataset.ageSupplyDepthMeasured,
      supply: node.dataset.ageSupplySupplyReadable,
      countsText: node.querySelector(".lab-ipo-agesupply-counts")?.textContent || "",
      legendText: node.querySelector(".lab-ipo-as-legend")?.textContent || "",
      conceptsText: node.querySelector(".lab-ipo-as-concepts")?.textContent || "",
      cardText: node.querySelector(".lab-ipo-agesupply")?.textContent || "",
    }));
    assert.strictEqual(initial.total, "4", "every name stays in the denominator");
    assert.strictEqual(initial.age, "2", "AAA + DDD have a measured age; BBB is gated, CCC has no bars");
    assert.strictEqual(initial.depth, "3", "AAA + BBB + DDD have a measured depth");
    assert.strictEqual(initial.supply, "2", "AAA + DDD have a readable range sequence");
    assert(initial.countsText.includes("Listing age measured: 2 of 4"), initial.countsText);
    assert(initial.countsText.includes("Base depth measured: 3 of 4"), initial.countsText);
    assert(initial.countsText.includes("Supply rung readable: 2 of 4"), initial.countsText);
    assert(initial.countsText.includes("Not evaluated for every name: the five-type assignment"), initial.countsText);
    for (const token of ["OBSERVED", "NOT_EVALUATED", "UNAVAILABLE"]) assert(initial.legendText.includes(token), `legend carries ${token}`);
    for (const needle of ["J-Curve and IPO Flag", "bottom-carving", "Right-side completion", "Time compression and failure", "VCP / squeeze and defended lows", "Crow bar, hook, fast flag", "Distorted outer bars", "mini coils", "overlap", "extended IPO-family", "20%-30%", "2-5 weeks", "type names beyond them are explanations"]) {
      assert(initial.conceptsText.includes(needle), `concepts carry ${needle}`);
    }
    assert(!/recommend/i.test(initial.cardText), "no recommendation wording in the card");

    // --- AAA: every observed row measured, evidence lines exact
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "AAA" }).click();
    const aaa = await panel.locator(".lab-ipo-as-review").evaluate(node => ({
      ids: [...node.querySelectorAll(".lab-ipo-as-item")].map(item => item.dataset.asId),
      statuses: Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-item")].map(item => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])),
      groups: [...node.querySelectorAll(".lab-ipo-as-group h5")].map(h => h.textContent),
      text: node.textContent,
    }));
    assert.deepStrictEqual(aaa.ids, ["listing-age", "base-depth", "base-duration", "pattern-state", "supply-absorption", "volume-by-age", "type-taxonomy", "advanced-concepts"], "item order: observed then discretionary");
    assert.deepStrictEqual(aaa.groups, ["Observed facts (measured from dated candles)", "Interpretation and discretion — not evaluated"]);
    for (const id of ["listing-age", "base-depth", "base-duration", "pattern-state", "supply-absorption", "volume-by-age"]) assert.strictEqual(aaa.statuses[id], "OBSERVED", id);
    assert.strictEqual(aaa.statuses["type-taxonomy"], "NOT_EVALUATED");
    assert.strictEqual(aaa.statuses["advanced-concepts"], "NOT_EVALUATED");
    assert(aaa.text.includes("21 session(s) from the admitted listing date 2026-09-05 to the last priced session 2026-10-01"), aaa.text.slice(0, 400));
    assert(aaa.text.includes("12.50% = (max high ₹110.00 on 2026-09-15 − min low ₹96.25 on 2026-09-08)"), aaa.text.slice(0, 400));
    assert(aaa.text.includes("4 consecutive shrinking range(s) ending tonight"), aaa.text);
    assert(aaa.text.includes("tight run over 3 bar(s) 2026-09-25 → 2026-09-29"), aaa.text);
    assert(aaa.text.includes("Base watch"), aaa.text);
    assert(aaa.text.includes("shrinking 3-bar sequence, 2 inside bar(s), turnover through the pause 0.50× its own earlier bars"), aaa.text);
    assert(aaa.text.includes("last 3 ranges 2026-09-29 2.40% → 2026-09-30 1.90% → 2026-10-01 1.20%"), aaa.text);
    assert(aaa.text.includes("rung passes on its own terms"), aaa.text);
    assert(aaa.text.includes("turnover through the pause 0.50× the name's own earlier bars (3 pause bar(s) vs 18 earlier bar(s))"), aaa.text);
    assert(aaa.text.includes("not a type certification"), aaa.text);
    assert(!/recommendation score/i.test(aaa.text), "no recommendation score in the review");

    // --- BBB: short history -> refusals carry the reason, depth still measured
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "BBB" }).click();
    const bbb = await panel.evaluate(node => Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-review .lab-ipo-as-item")].map(item => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])));
    assert.strictEqual(bbb["listing-age"], "UNAVAILABLE");
    assert.strictEqual(bbb["base-depth"], "OBSERVED");
    assert.strictEqual(bbb["base-duration"], "UNAVAILABLE");
    assert.strictEqual(bbb["supply-absorption"], "UNAVAILABLE");
    assert.strictEqual(bbb["volume-by-age"], "UNAVAILABLE");
    const bbbText = await panel.locator(".lab-ipo-as-review").textContent();
    assert(bbbText.includes("calendar continuity is not certified"), bbbText.slice(0, 400));
    assert(bbbText.includes("cannot make this measurement yet: range sequence unavailable (2 bar(s))"), bbbText);
    assert(bbbText.includes("Warm-up"), bbbText);

    // --- CCC: nothing admitted -> all six observed rows refuse with reasons
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "CCC" }).click();
    const ccc = await panel.evaluate(node => Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-review .lab-ipo-as-item")].map(item => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])));
    for (const id of ["listing-age", "base-depth", "base-duration", "pattern-state", "supply-absorption", "volume-by-age"]) assert.strictEqual(ccc[id], "UNAVAILABLE", id);
    assert.strictEqual(ccc["type-taxonomy"], "NOT_EVALUATED");
    const cccText = await panel.locator(".lab-ipo-as-review").textContent();
    assert(cccText.includes("no priced session for this name yet in the loaded window"), cccText);
    assert(cccText.includes("No canonical pattern read is present in this row."), cccText);

    // --- DDD: deep base -> failed clause rides into the observed row, type still not evaluated
    await panel.locator("tbody .lab-ipo-select").filter({ hasText: "DDD" }).click();
    const ddd = await panel.locator(".lab-ipo-as-review").evaluate(node => ({
      statuses: Object.fromEntries([...node.querySelectorAll(".lab-ipo-as-item")].map(item => [item.dataset.asId, item.querySelector(".lab-ipo-as-status").textContent])),
      text: node.textContent,
    }));
    assert(ddd.text.includes("bottom carving"), "the canonical failed clause is shown, not a type label");
    assert.strictEqual(ddd.statuses["type-taxonomy"], "NOT_EVALUATED");
    assert.strictEqual(ddd.statuses["base-depth"], "OBSERVED");
    assert(ddd.text.includes("does not pass yet"), ddd.text);

    // --- existing context filter must reconcile the ageSupply counts too
    await page.locator("#lab-ipo-context-filter").selectOption("known");
    assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "3", "known issue price: AAA, CCC, DDD");
    assert.strictEqual(await panel.getAttribute("data-age-supply-cohort-total"), "3");
    assert.strictEqual(await panel.getAttribute("data-age-supply-age-measured"), "2");
    assert.strictEqual(await panel.getAttribute("data-age-supply-depth-measured"), "2");
    assert.strictEqual(await panel.getAttribute("data-age-supply-supply-readable"), "2");
    await page.locator("#lab-ipo-context-filter").selectOption("all");
    assert.strictEqual(await panel.getAttribute("data-age-supply-cohort-total"), "4");

    for (const viewport of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
      await page.setViewportSize(viewport);
      const widths = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
      assert(widths.document <= viewport.width && widths.body <= viewport.width,
        `evidence panel must not overflow at ${viewport.width}: ${JSON.stringify(widths)}`);
    }
    assert.deepStrictEqual(errors, [], "renderer reports no browser errors");
    console.log("S-50 IPO age/supply evidence: model + DOM fixtures pass (observed/refused/absent/deep cases, counts, filter reconciliation, desktop widths)");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
