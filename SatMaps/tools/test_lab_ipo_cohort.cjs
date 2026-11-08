"use strict";

// Attribution-ID: attr-satmaps-luna-s36-render-repair-20261003-001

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

const radar = {
  session: "2026-10-01",
  windowSessions: 15,
  fresh: [
    { symbol: "AAA", origin: "mainboard", identityState: "verified", listed: "2026-09-20", ageSessions: 8, stage: "Developing", pattern: { state: "Base watch", pivot: 105, stop: 98 }, positionMap: {
      definitionVersion: "ipo-descriptive-v1.0", history: Array.from({ length: 21 }, (_, i) => ({ date: new Date(Date.UTC(2026, 8, 10 + i)).toISOString().slice(0, 10), o: 100, h: 102, l: 98, c: 100 })), historyTotalBars: 26,
      daily: { ema21: 100, atr14: 4, distanceAtr: 0, distanceAtrExact: 0, bars: 26, reason: null }, weekly: { sma10: 100, atr14: 4, distanceAtr: 0, distanceAtrExact: 0, completedBars: 17, totalBars: 18, reason: null }, state: "near_daily_within_weekly",
    } },
    { symbol: "BBB", origin: "sme", identityState: "unverified", listed: "2026-09-25", ageSessions: 4, stage: "Discovered", pattern: { state: "Not evaluated" }, positionMap: {
      definitionVersion: "ipo-descriptive-v1.0", history: [{ date: "2026-09-25", o: 10, h: 11, l: 9, c: 10 }],
      daily: { ema21: null, atr14: null, distanceAtr: null, reason: "EMA21 needs 21 dated daily bars; 1 available" },
      weekly: { sma10: null, atr14: null, distanceAtr: null, reason: "SMA10 needs 10 completed listing-week bars; 0 available" }, state: "unavailable",
    } },
    { symbol: "CCC", origin: "mainboard", listed: "2026-09-30", ageSessions: 1, stage: "Discovered", pattern: { state: "Not evaluated" } },
  ],
};
radar.lifecycleDefinition = { id: "ipo-descriptive-v1.0", researchOnly: true };
radar.cohort = radar.fresh.map(row => ({ ...row, episodes: [], latestEpisode: null, lifecycleState: "unavailable", candidateAgeBucket: "unknown", lifecycleReason: "session lineage fixture is unavailable" }));
radar.cohort[0].episodes = [{ formedOn: "2026-09-20", listingAgeSessionsAtFormation: 8, ageBucket: "fresh_base", pivot: 105, stop: 98, latestState: "retest_observed", events: [{ type: "break", date: "2026-09-21" }, { type: "retest", date: "2026-09-22" }] }];
radar.cohort[0].latestEpisode = radar.cohort[0].episodes[0];
radar.cohort[0].lifecycleState = "retest_observed";
radar.cohort[0].lifecycleReason = null;
radar.cohort[0].candidateAgeBucket = "fresh_base";
radar.cohort[0].lifecycleDisposition = "episode_evaluated";
radar.cohort[0].lifecycleReason = "source is stale (fileAgeDays 10, dateAgeDays 10)";
radar.cohort[0].plan = { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." };
radar.cohort.push({ ...radar.cohort[0], symbol: "AAX", episodes: [], latestEpisode: null,
  lifecycleState: "unavailable", lifecycleReason: "fixture lineage unavailable", candidateAgeBucket: "unknown",
  lifecycleDisposition: "unavailable" });
radar.cohort[1].lifecycleDisposition = "no_base_observed";
radar.cohort[1].lifecycleState = "no_base_observed";
radar.cohort[1].lifecycleReason = "canonical IPO radar rule has not observed a Base watch candidate";
radar.cohort[2].lifecycleDisposition = "unavailable";
radar.cohort[2].positionMap = { history: [{ date: "2026-09-30", o: null, h: 12, l: 9, c: 11 }], daily: { distanceAtr: null }, weekly: { distanceAtr: null }, state: "unavailable" };
const model = buildIpoLabModel(radar, { sourceAsOf: "2026-09-21", sourceFile: "frozen.csv", ingestedAt: "2026-09-27T14:38:23", stale: true });
assert.strictEqual(model.rows.length, 4);
assert.deepStrictEqual(JSON.parse(JSON.stringify(model.counts.byOrigin)), { mainboard: 3, sme: 1, unknown: 0 });
assert.strictEqual(model.counts.identityUnknown, 2, "missing and unverified identity stay in the denominator and count unknown");
assert.strictEqual(model.counts.dailyPositionAvailable, 2, "daily position availability requires explicit source measures");
assert.strictEqual(model.counts.weeklyPositionAvailable, 2, "weekly position availability requires explicit source measures");
assert.strictEqual(model.lifecycleDefinitions.id, "ipo-descriptive-v1.0");
assert.strictEqual(model.counts.positionStateCounts.near_daily_within_weekly, 2);
assert.strictEqual(model.counts.positionStateCounts.unavailable, 2);
assert.deepStrictEqual([model.counts.lifecycleEpisodeEvaluated, model.counts.lifecycleNoBaseObserved, model.counts.lifecycleUnavailable], [1, 1, 2]);
assert.strictEqual(model.source.sourceAsOf, "2026-09-21");
assert.strictEqual(model.source.ingestedAt, "2026-09-27T14:38:23", "ingestion is not represented as source fetch time");
assert.strictEqual(model.rows[0].symbol, "AAA", "inspection order is stable by source measures then symbol");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const errors = [];
    page.on("pageerror", error => errors.push(String(error)));
    page.on("console", message => { if (["error", "warning"].includes(message.type())) errors.push(`${message.type()}: ${message.text()}`); });
    await page.setContent("<main id=\"labwrap\"></main>");
    await page.addStyleTag({ content: styles });
    await page.evaluate((input) => { window.DATA = input; }, { lab: null, ipoRadar: radar, ipoIdentity: { sourceAsOf: "2026-09-21", sourceFile: "frozen.csv", ingestedAt: "2026-09-27T14:38:23", stale: true } });
    await page.addScriptTag({ content: source });
    await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
    // S-61: the IPO Lab carries four view tabs (preview 22a–22d). Activate the
    // panel under test before each interaction block; every assertion is
    // unchanged. Detail first (its disclosure geometry is measured below), then
    // the position map for the scatter blocks.
    await page.locator("#lab-ipo-tab-detail").click();
    const initial = await page.locator("#lab-v1-artboard-ipo").evaluate(node => ({
      count: node.dataset.selectedCohortCount,
      map: node.dataset.mapCohortCount,
      cards: node.dataset.cardCohortCount,
      table: node.dataset.tableCohortCount,
      detail: node.dataset.detailCohortCount,
      rows: node.querySelectorAll(".lab-ipo-map-table tbody tr").length,
      cardsN: node.querySelectorAll(".lab-ipo-event-card").length,
      lifecycleControls: !!node.querySelector("#lab-ipo-age-filter") && !!node.querySelector("#lab-ipo-event-filter"),
      pairedPoints: node.querySelectorAll(".lab-ipo-scatter circle").length,
      lifecyclePartition: Number(node.dataset.lifecycleEpisodeCount) + Number(node.dataset.lifecycleNoBaseCount) + Number(node.dataset.lifecycleUnavailableCount) === Number(node.dataset.selectedCohortCount),
      dailyAvailable: node.textContent.includes("Names with a daily measure: 2"),
      weeklyAvailable: node.textContent.includes("Names with a weekly measure: 2"),
      chartCandles: node.querySelectorAll(".lab-ipo-candle-svg rect").length,
      plottedCoords: [...node.querySelectorAll(".lab-ipo-scatter circle")].every(point => point.getAttribute("role") === "button" && point.hasAttribute("tabindex") && /daily.*EMA21.*ATR14.*SMA10.*weekly ATR14/.test(point.getAttribute("aria-label"))),
      pointLabels: [...node.querySelectorAll(".lab-ipo-scatter circle")].map(point => point.getAttribute("aria-label")),
      mapHeadingSmall: node.querySelector(".lab-ipo-map .lab-h small")?.textContent || "",
      mapText: node.querySelector(".lab-ipo-map")?.textContent || "",
      noRawSmallMarkup: !node.textContent.includes("<SMALL>"),
      planText: node.querySelector(".lab-ipo-detail-body")?.textContent || "",
      planReasonSummary: node.querySelector(".lab-ipo-detail-body details summary")?.textContent || "",
      sourceDisclosureLayout: (() => {
        const body = node.querySelector(".lab-ipo-detail-body");
        const disclosure = body?.querySelector(".lab-ipo-source-detail");
        if (!body || !disclosure) return null;
        const nextLabel = [...disclosure.parentElement.children].slice([...disclosure.parentElement.children].indexOf(disclosure) + 1).find(child => child.tagName === "DT");
        const d = disclosure.getBoundingClientRect();
        const b = body.getBoundingClientRect();
        const n = nextLabel?.getBoundingClientRect();
        return { gridColumn: getComputedStyle(disclosure).gridColumn, width: d.width, bodyWidth: b.width, nextLabelLeft: n?.left ?? null, nextLabelTop: n?.top ?? null, disclosureBottom: d.bottom, bodyLeft: b.left };
      })(),
      freshnessText: node.querySelector(".lab-ipo-detail-body")?.textContent || "",
      pointReadout: node.querySelector(".lab-ipo-point-readout")?.textContent || "",
      visiblePointLabels: node.querySelectorAll(".lab-ipo-point-label").length,
      historyDisclosure: node.querySelector(".lab-ipo-detail-body")?.textContent || "",
    }));
    assert.strictEqual(initial.count, "4");
    assert.strictEqual(initial.map, "4");
    assert.strictEqual(initial.cards, "4");
    assert.strictEqual(initial.table, "4");
    assert.strictEqual(initial.detail, "4");
    assert.strictEqual(initial.rows, 4);
    assert.strictEqual(initial.cardsN, 4);
    assert.strictEqual(initial.lifecycleControls, true);
    assert.strictEqual(initial.pairedPoints, 2);
    assert.strictEqual(initial.lifecyclePartition, true);
    assert.strictEqual(initial.dailyAvailable, true);
    assert.strictEqual(initial.weeklyAvailable, true);
    assert.strictEqual(initial.chartCandles, 21);
    assert(initial.plottedCoords, `each point exposes exact coordinates as an accessible keyboard button: ${JSON.stringify(initial.pointLabels)}`);
    assert.strictEqual(initial.mapHeadingSmall, "Same names as the filters, map, cards, table, and detail.");
    assert(initial.mapText.includes("Names shown after filters: 4"));
    assert(initial.mapText.includes("Daily range: −0.5 to +1 ATR; weekly range: 0 to +4 ATR."));
    assert(initial.mapText.includes("Not on this map: 2"));
    assert(!initial.mapText.includes("research band") && !initial.mapText.includes("selected cohort") && !initial.mapText.includes("unavailable coordinates"));
    assert(initial.noRawSmallMarkup, "headings must not print markup tags");
    assert(initial.planText.includes("Trade planNo approved IPO trade plan is available."), initial.planText);
    assert.strictEqual(initial.planReasonSummary, "Source reason");
    assert(initial.planText.includes("No admissible IPO engine plan is present in this source."), initial.planText);
    assert(initial.sourceDisclosureLayout, "plan source reason disclosure is present");
    assert.strictEqual(initial.sourceDisclosureLayout.gridColumn, "1 / -1", JSON.stringify(initial.sourceDisclosureLayout));
    assert(initial.sourceDisclosureLayout.width >= initial.sourceDisclosureLayout.bodyWidth - 1, JSON.stringify(initial.sourceDisclosureLayout));
    assert(initial.sourceDisclosureLayout.nextLabelTop >= initial.sourceDisclosureLayout.disclosureBottom - 1, JSON.stringify(initial.sourceDisclosureLayout));
    assert(Math.abs(initial.sourceDisclosureLayout.nextLabelLeft - initial.sourceDisclosureLayout.bodyLeft) <= 1, JSON.stringify(initial.sourceDisclosureLayout));
    assert(initial.freshnessText.includes("Source freshnessThe identity file is 10 days old; its latest data is 10 days old. Source status: stale."));
    assert(initial.pointReadout.includes("AAA") && initial.pointReadout.includes("daily 0.000 ATR") && initial.pointReadout.includes("weekly 0.000 ATR"));
    assert.strictEqual(initial.visiblePointLabels, 0, "only one text readout is visible; points do not collide with permanent labels");
    assert(initial.historyDisclosure.includes("Daily EMA21 and ATR14 use 26 dated daily source bars; the chart shows the last 21 of 26 daily rows."));
    await page.locator("#lab-ipo-tab-map").click();
    await page.locator("#lab-v1-artboard-ipo .lab-ipo-map-table").evaluate(node => { node.open = true; });
    for (const viewport of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
      await page.setViewportSize(viewport);
      const widths = await page.evaluate(() => {
        const rect = (selector) => { const el = document.querySelector(selector); return el ? el.getBoundingClientRect() : null; };
        const map = rect("#lab-v1-artboard-ipo .lab-ipo-map");
        const wrap = rect("#lab-v1-artboard-ipo .lab-ipo-scatter-wrap");
        const scatter = rect("#lab-v1-artboard-ipo .lab-ipo-scatter");
        const tray = rect("#lab-v1-artboard-ipo .lab-ipo-tray");
        const rail = rect("#lab-v1-artboard-ipo .lab-ipo-map-grid .lab-ipo-rail");
        return {
          document: document.documentElement.scrollWidth,
          body: document.body.scrollWidth,
          mapWidth: map.width,
          wrapWidth: wrap.width,
          scatterWidth: scatter.width,
          scatterRight: Math.ceil(scatter.right),
          trayWidth: tray ? tray.width : 0,
          trayBeside: tray ? Math.abs(tray.top - scatter.top) < 40 : false,
          railWidth: rail ? rail.width : 0,
          viewport: window.innerWidth,
        };
      });
      assert(widths.document <= viewport.width && widths.body <= viewport.width && widths.scatterRight <= viewport.width,
        `temporary renderer must not overflow at ${viewport.width}: ${JSON.stringify(widths)}`);
      // S-61: the map block still spans the page; the rail (300px) and the tray
      // (200px) are the preview's own columns, so the plot fills what remains.
      assert(widths.mapWidth >= viewport.width * 0.88, `map card should span the page at ${viewport.width}: ${JSON.stringify(widths)}`);
      assert(widths.wrapWidth >= widths.mapWidth - widths.railWidth - 14 - 40, `results column should fill the space beside the rail at ${viewport.width}: ${JSON.stringify(widths)}`);
      assert(widths.trayBeside ? widths.scatterWidth >= widths.wrapWidth - widths.trayWidth - 12 - 40 : widths.scatterWidth >= widths.wrapWidth - 40,
        `scatter should fill its column at ${viewport.width}: ${JSON.stringify(widths)}`);
    }
    const secondPoint = page.locator(".lab-ipo-scatter circle").nth(1);
    await secondPoint.focus();
    await page.keyboard.press("Enter");
    assert.strictEqual(await page.locator(".lab-ipo-detail-body h3").textContent(), "AAX", "keyboard activation selects the matching point detail");
    assert((await page.locator(".lab-ipo-point-readout").textContent()).startsWith("AAX: daily 0.000 ATR"));
    assert.strictEqual(await secondPoint.getAttribute("aria-pressed"), "true");
    await page.locator("#lab-ipo-age-filter").selectOption("fresh_base");
    assert.strictEqual(await page.locator("#lab-v1-artboard-ipo").getAttribute("data-selected-cohort-count"), "1", "fresh age filter selects only the eligible fixture");
    await page.locator("#lab-ipo-event-filter").selectOption("retest_observed");
    assert.strictEqual(await page.locator("#lab-v1-artboard-ipo").getAttribute("data-selected-cohort-count"), "1", "event filter uses the latest episode state");
    await page.locator("#lab-ipo-event-filter").selectOption("reclaim_observed");
    assert.strictEqual(await page.locator("#lab-v1-artboard-ipo").getAttribute("data-selected-cohort-count"), "0", "event and age filters intersect");
    await page.locator("#lab-ipo-event-filter").selectOption("all");
    await page.locator("#lab-ipo-age-filter").selectOption("all");
    await page.locator("#lab-ipo-event-filter").selectOption("no_base");
    assert.strictEqual(await page.locator("#lab-v1-artboard-ipo").getAttribute("data-selected-cohort-count"), "1", "no-base state is separate from unavailable lineage");
    assert.deepStrictEqual(await page.locator("#lab-v1-artboard-ipo tbody .lab-ipo-select").allTextContents(), ["BBB"]);
    await page.locator("#lab-ipo-event-filter").selectOption("all");
    await page.locator("#lab-v1-artboard-ipo tbody .lab-ipo-select").filter({ hasText: "CCC" }).click();
    const invalidChart = await page.locator(".lab-ipo-detail").evaluate(node => ({
      candles: node.querySelectorAll(".lab-ipo-candle-svg rect").length,
      omitted: node.textContent.includes("1 source bar(s) omitted"),
      refused: node.textContent.includes("no valid dated OHLC bar remains"),
    }));
    assert.deepStrictEqual(invalidChart, { candles: 0, omitted: true, refused: true }, "null OHLC is refused rather than drawn at zero");
    await page.locator("#lab-ipo-origin-filter").selectOption("sme");
    await page.locator("#lab-ipo-identity-filter").selectOption("unknown");
    const filtered = await page.locator("#lab-v1-artboard-ipo").evaluate(node => ({
      count: node.dataset.selectedCohortCount,
      map: node.dataset.mapCohortCount,
      cards: node.dataset.cardCohortCount,
      table: node.dataset.tableCohortCount,
      detail: node.dataset.detailCohortCount,
      symbols: [...node.querySelectorAll("tbody tr .lab-ipo-select")].map(button => button.textContent),
      detailText: node.querySelector(".lab-ipo-detail-body")?.textContent || "",
    }));
    assert(filtered.count === "1" && filtered.map === "1" && filtered.cards === "1" && filtered.table === "1" && filtered.detail === "1");
    assert.deepStrictEqual(filtered.symbols, ["BBB"]);
    assert(filtered.detailText.includes("Daily positionEMA21 needs 21 dated daily bars; 1 available"));
    assert(filtered.detailText.includes("TargetNo IPO target level is present in this source. No target is added."));
    const lineageText = await page.locator("#lab-v1-artboard-ipo").textContent();
    assert(lineageText.includes("Latest listing date: 2026-09-21."));
    assert(lineageText.includes("Snapshot added: 2026-09-27T14:38:23."));
    assert(lineageText.includes("Source check time: unknown"));
    assert.deepStrictEqual(errors, [], "renderer reports no browser errors");
    console.log("IPO Lab cohort + DOM: model checks pass; actual desktop renderer filter/selection and 5-way cohort reconciliation pass");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
