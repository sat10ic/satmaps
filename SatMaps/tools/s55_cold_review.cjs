"use strict";
// S-55 cold review of the actual staged artifact: independent recount of the
// epBoard register over the embedded payload + real desktop interactions at
// 1600x1000 and 1280x800 (filters, search, reset, detail, source line,
// no-current-timestamp check) with screenshots under views/audit/s55/.
// Usage: node tools/s55_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const outDir = path.join(root, "views", "audit", "s55");
fs.mkdirSync(outDir, { recursive: true });
const data = payload(target);
const ep = data.epBoard;
const report = { session: data.session, artifact: path.basename(target), epBoard: {}, checks: [], errors: [] };
assert.ok(ep && typeof ep === "object", "artifact carries payload.epBoard");

// ---- independent recount of the register (no builder code reused) -----------
const events = ep.events || [];
const recomputed = {
  events: events.length,
  earnings: events.filter(e => e.cause === "earnings").length,
  nonEarnings: events.filter(e => e.cause === "non-earnings").length,
  candidates: events.filter(e => e.state === "candidate").length,
  priceConfirmed: events.filter(e => e.state === "price_confirmed").length,
  reverse: events.filter(e => e.flags && e.flags.reverse).length,
  delayed: events.filter(e => e.flags && e.flags.delayed).length,
  ipoLinked: events.filter(e => e.flags && e.flags.ipo).length,
  flagged: events.filter(e => Array.isArray(e.flagged) && e.flagged.length).length,
  excluded: (ep.excluded || []).reduce((sum, x) => sum + (x.count || 0), 0),
  stocks: new Set(events.map(e => e.symbol)).size,
  distinctEventIds: new Set(events.map(e => e.eventId)).size,
};
report.epBoard.status = ep.status;
report.epBoard.recomputed = recomputed;
assert.equal(ep.status, "ok", "staged board status is ok");
assert.equal(recomputed.distinctEventIds, recomputed.events, "every event ID is distinct");
assert.equal(recomputed.earnings + recomputed.nonEarnings, recomputed.events, "cause partition");
assert.equal(recomputed.candidates + recomputed.priceConfirmed, recomputed.events, "state partition");
assert.ok(recomputed.events > 1000, `staged board carries the real register (${recomputed.events})`);
for (const key of Object.keys(recomputed)) {
  assert.equal(ep.counts[key], recomputed[key], `declared count ${key} equals the independent recount`);
}
// no fabricated current/live timestamps: every ISO datetime string is a source event time
const iso = /\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;
const allowedUtc = new Set(events.map(e => e.catalyst && e.catalyst.sourceEventUtc).filter(Boolean));
for (const e of events) {
  for (const value of JSON.stringify(e).split('"')) {
    if (iso.test(value)) assert.ok(allowedUtc.has(value), `non-source datetime in ${e.eventId}: ${value}`);
  }
}
// shared stock identity: every IPO-linked event cross-references the cohort symbol
const cohortSymbols = new Set(((data.ipoRadar || {}).cohort || []).map(r => r.symbol));
for (const e of events) {
  if (e.flags && e.flags.ipo) {
    assert.ok(cohortSymbols.has(e.symbol), `${e.eventId}: IPO link points at the cohort symbol`);
    assert.equal(e.ipo && e.ipo.symbol, e.symbol, `${e.eventId}: cross-link is the same stock record`);
  }
}
// pick interaction targets
const firstEvent = events[0];
const ipoEvent = events.find(e => e.flags && e.flags.ipo && e.reaction && e.reaction.measured) || null;
const delayedEvent = events.find(e => e.flags && e.flags.delayed) || null;
const candidateEvent = events.find(e => e.state === "candidate") || null;
report.epBoard.examples = { first: firstEvent && firstEvent.eventId, ipo: ipoEvent && ipoEvent.eventId, delayed: delayedEvent && delayedEvent.eventId, candidate: candidateEvent && candidateEvent.eventId };

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const height = width === 1600 ? 1000 : 800;
      const page = await browser.newPage({ viewport: { width, height } });
      page.setDefaultTimeout(30000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href, { timeout: 120000 });
      const more = page.locator("#nav-more");
      if (await more.count()) await more.click();
      await page.locator('[data-screen="lab"]').click();
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible", timeout: 60000 });

      assert.equal(await panel.getAttribute("data-ep-status"), "ok", `[${width}] board status`);
      assert.equal(Number(await panel.getAttribute("data-ep-events-total")), recomputed.events, `[${width}] total events`);
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.events, `[${width}] full cohort selected`);
      assert.equal(Number(await panel.getAttribute("data-ep-card-count")), recomputed.events, `[${width}] cards == cohort`);
      assert.equal(Number(await panel.getAttribute("data-ep-table-count")), recomputed.events, `[${width}] table == cohort`);
      for (const [attr, key] of [["data-ep-candidate-count", "candidates"], ["data-ep-confirmed-count", "priceConfirmed"],
        ["data-ep-earnings-count", "earnings"], ["data-ep-non-earnings-count", "nonEarnings"],
        ["data-ep-reverse-count", "reverse"], ["data-ep-delayed-count", "delayed"],
        ["data-ep-ipo-count", "ipoLinked"], ["data-ep-flagged-count", "flagged"],
        ["data-ep-excluded-count", "excluded"]]) {
        assert.equal(Number(await panel.getAttribute(attr)), recomputed[key], `[${width}] ${attr} matches the recount`);
      }
      const countsText = await panel.locator(".lab-ep-counts").textContent();
      assert.ok(countsText.includes(`Events shown: ${recomputed.events} of ${recomputed.events}`), countsText);
      assert.ok(countsText.includes(`Excluded from this board: ${recomputed.excluded}`), countsText);

      // filters: cause earnings / unsupported, class delayed, search, reset
      await page.locator("#lab-ep-cause-filter").selectOption("earnings");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.earnings, `[${width}] earnings filter`);
      await page.locator("#lab-ep-cause-filter").selectOption("non_earnings");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.nonEarnings, `[${width}] non-earnings filter`);
      await page.locator("#lab-ep-cause-filter").selectOption("guidance");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), 0, `[${width}] guidance = Not evaluated, no invented match`);
      assert.equal(await panel.getAttribute("data-ep-not-evaluated"), "true", `[${width}] not-evaluated state flagged`);
      assert.ok(await panel.locator(".lab-ep-not-evaluated").isVisible(), `[${width}] not-evaluated notice visible`);
      await page.locator("#lab-ep-cause-filter").selectOption("all");
      await page.locator("#lab-ep-class-filter").selectOption("delayed");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.delayed, `[${width}] delayed filter`);
      await page.locator("#lab-ep-class-filter").selectOption("ipo_ep");
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.ipoLinked, `[${width}] IPO+EP filter`);
      await page.locator("#lab-ep-class-filter").selectOption("all");
      await page.locator("#lab-ep-query").fill(String(firstEvent.symbol));
      const shown = Number(await panel.getAttribute("data-selected-cohort-count"));
      const expectedShown = events.filter(e => [e.eventId, e.symbol, e.name, e.cause,
        e.catalyst && e.catalyst.filingDay, e.catalyst && e.catalyst.quarterLabel,
        e.reaction && e.reaction.session].filter(Boolean).join(" ").toUpperCase()
        .includes(String(firstEvent.symbol).toUpperCase())).length;
      assert.equal(shown, expectedShown, `[${width}] search count for ${firstEvent.symbol}`);
      await page.locator("#lab-ep-reset").click();
      assert.equal(Number(await panel.getAttribute("data-selected-cohort-count")), recomputed.events, `[${width}] reset restores`);

      // detail: measured IPO-linked event carries the cross-link + source facts
      if (ipoEvent) {
        await panel.locator(`.lab-ep-event-card[data-event-id='${ipoEvent.eventId}']`).click();
        const detailText = await panel.locator(".lab-ep-detail").textContent();
        assert.ok(detailText.includes(`Event ${ipoEvent.eventId}`), `[${width}] detail names the event`);
        assert.ok(detailText.includes("same stock record, not a second record"), `[${width}] IPO cross-link wording`);
        assert.ok(detailText.includes("Observation only"), `[${width}] observation-only caption`);
        if (width === 1600) await panel.locator(".lab-ep-detail").screenshot({ path: path.join(outDir, "s55-ep-detail-1600.png") });
      }
      if (delayedEvent) {
        await panel.locator(`.lab-ep-event-card[data-event-id='${delayedEvent.eventId}']`).click();
        const detailText = await panel.locator(".lab-ep-detail").textContent();
        assert.ok(detailText.includes("Delayed-EP join (measured)"), `[${width}] delayed join block`);
      }

      // source line: source dates present, no current-time stamp, no live badge
      const sourceText = await panel.locator(".lab-ep-source").textContent();
      assert.ok(sourceText.includes("frozen hash verified"), `[${width}] frozen hashes verified in the artifact`);
      assert.ok(sourceText.includes("no current-time stamp"), `[${width}] no-current-time statement`);
      assert.ok(!/\bLIVE\b/.test(sourceText), `[${width}] no live badge wording`);
      const today = new Date().toISOString().slice(0, 10);
      const sectionText = await panel.evaluate((node) => node.textContent);
      assert.ok(!sectionText.includes(today), `[${width}] review-date ${today} must not appear in the board (no fabricated current timestamp)`);
      assert.ok(sectionText.includes(ep.source.sourceCapturedAt), `[${width}] source capture date shown verbatim`);
      report.checks.push({ width, events: recomputed.events, searchShown: shown, sourceCapture: ep.source.sourceCapturedAt });

      // exclusions + screenshots
      const exclusionText = await panel.locator(".lab-ep-exclusions").textContent();
      assert.ok(exclusionText.includes("upcoming/scheduled"), `[${width}] exclusion reasons shown`);
      if (width === 1600) {
        await panel.locator(".lab-ep-controls").screenshot({ path: path.join(outDir, "s55-ep-controls-1600.png") });
        await panel.locator(".lab-ep-board").screenshot({ path: path.join(outDir, "s55-ep-board-1600.png") });
        await panel.locator(".lab-ep-source").screenshot({ path: path.join(outDir, "s55-ep-source-1600.png") });
        await panel.locator(".lab-ep-exclusions").screenshot({ path: path.join(outDir, "s55-ep-exclusions-1600.png") });
      } else {
        await panel.locator(".lab-ep-board").screenshot({ path: path.join(outDir, "s55-ep-board-1280.png") });
      }
      const widths = await page.evaluate(() => {
        window.scrollTo(500, 0);
        const scrolledX = window.scrollX;
        window.scrollTo(0, 0);
        return { document: document.documentElement.scrollWidth, body: document.body.scrollWidth, scrolledX };
      });
      // The accepted S-51 artifact also carries a 44px body-only overflow at 1600
      // (pre-existing Lab chrome); the page itself must not scroll horizontally and
      // the EP section itself must fit its viewport.
      assert.ok(widths.document <= width, `[${width}] page must not scroll horizontally: ${JSON.stringify(widths)}`);
      assert.ok(widths.scrolledX === 0, `[${width}] horizontal scroll attempt must not move the page: ${widths.scrolledX}`);
      const sectionWidths = await panel.evaluate((node) => ({
        scrollW: node.scrollWidth, clientW: node.clientWidth,
        right: Math.round(node.getBoundingClientRect().right),
      }));
      assert.ok(sectionWidths.scrollW <= sectionWidths.clientW + 1,
        `[${width}] EP section must not overflow internally: ${JSON.stringify(sectionWidths)}`);
      assert.ok(sectionWidths.right <= width,
        `[${width}] EP section right edge must fit the viewport: ${JSON.stringify(sectionWidths)}`);
    }
    assert.deepEqual(report.errors, [], "artifact reports no browser errors");
    fs.writeFileSync(path.join(outDir, "cold_review_report.json"), JSON.stringify(report, null, 1));
    console.log(JSON.stringify(report, null, 1));
    console.log("S-55 cold review: PASS (independent recount, filters/search/reset/detail at 1600/1280, no current-time stamp)");
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message, report }, null, 2)); process.exitCode = 1; });
