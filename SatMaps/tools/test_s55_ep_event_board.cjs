"use strict";

// S-55 EP event board: DOM fixtures at desktop widths (cold mount, filters,
// search, reset, detail, cross-link, not-evaluated notice, empty and
// raw-reference-unavailable states).
// Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(path.join(root, "ui", "js", "lab.js"), "utf8");
const styles = ["app.css", "lab.css"].map(name => fs.readFileSync(path.join(root, "ui", "css", name), "utf8")).join("\n");

const EVENTS = [
  { eventId: "EP:AAA:2026-08-13:111", symbol: "AAA", name: "Alpha Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-08-13", sourceEventTsMs: 111, sourceEventUtc: "2001-09-09T01:46:40.111Z", timing: "After", quarterLabel: "Q12027", note: null },
    reaction: { measured: true, session: "2026-08-14", sessionsSince: 33, reactionRvol: 4.2, edHigh: 131.83, edLow: 120.84, edLowHeld: true, postBaseHigh: 133.0, reason: null, note: null },
    state: "price_confirmed", flags: { reverse: true, delayed: false, ipo: true },
    sourceStatus: { gapStatus: "reversed", gapPct: 4.0, firstDayPct: 6.1, edLowBroken: false, edLowBrokenDate: null, d1CandleLabel: "strong", quality: "Good", verdict: null, epsYoy: 30, revYoy: 20, capType: "Small", exchange: "NSE/BSE" },
    ipo: { symbol: "AAA", companyName: "Alpha Ltd", listed: "2026-08-01", origin: "mainboard", identityState: "provisional", stage: "Observed" },
    delayed: null, flagged: ["same symbol and filing day as another source record — kept separate, not merged"] },
  { eventId: "EP:BBB:2026-09-10:222", symbol: "BBB", name: "Beta Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-09-10", sourceEventTsMs: 222, sourceEventUtc: "2001-09-09T01:46:40.222Z", timing: "After", quarterLabel: "Q12027", note: null },
    reaction: { measured: false, session: null, sessionsSince: null, reactionRvol: null, edHigh: null, edLow: null, edLowHeld: null, postBaseHigh: null, reason: "the reaction session is after the last loaded session", note: null },
    state: "candidate", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: null, gapPct: null, firstDayPct: null, edLowBroken: null, edLowBrokenDate: null, d1CandleLabel: null, quality: null, verdict: null, epsYoy: null, revYoy: null, capType: null, exchange: null },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EPD:EEE:2026-09-08", symbol: "EEE", name: "Echo Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-09-08", sourceEventTsMs: null, sourceEventUtc: null, timing: null, quarterLabel: null, note: "filing date from the announcements source (filed session); the feed carries no event time for this filing" },
    reaction: { measured: true, session: "2026-09-08", sessionsSince: 15, reactionRvol: null, edHigh: 51.0, edLow: 47.0, edLowHeld: null, postBaseHigh: null, reason: null, note: "delayed-EP join: the close held the 70% line of the earnings-day range, stayed above the 20-session average and the consolidation drift was at or under 15%" },
    state: "price_confirmed", flags: { reverse: false, delayed: true, ipo: false },
    sourceStatus: { subject: "Outcome of Board Meeting", period: "Q1FY27", qualityNote: "results quality unknown", feedMatched: false, joinNote: "the feed has no match for this filing; the older 2–15 session window applied and the results quality is unknown" },
    ipo: null,
    delayed: { ageSessions: 15, close: 50.0, holdLevel: 49.0, sma20: 48.0, consolDriftPct: 6.0, sourceUrl: "https://example.test/e.pdf" },
    flagged: [] },
  { eventId: "EPX:CCC:2026-10-01", symbol: "CCC", name: null, cause: "non-earnings",
    catalyst: { filingDay: null, sourceEventTsMs: null, sourceEventUtc: null, timing: null, quarterLabel: null, note: "no filing — the measured price/volume surge is the observation" },
    reaction: { measured: true, session: "2026-10-01", sessionsSince: 0, reactionRvol: 3.1, edHigh: null, edLow: null, edLowHeld: null, postBaseHigh: null, reason: null, note: "measured on the surge session itself" },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { surgeBasis: "the canonical W15-F4 signature test", sessionChangePct: 9.5, adtvCr: 12.0, adr20: 3.0 },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EP:FFF:2026-07-01:555", symbol: "FFF", name: "Foxtrot Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-07-01", sourceEventTsMs: 555, sourceEventUtc: "2001-09-09T01:46:40.555Z", timing: "During", quarterLabel: "Q12027", note: null },
    reaction: { measured: true, session: "2026-07-01", sessionsSince: 62, reactionRvol: 2.0, edHigh: 100.0, edLow: 99.0, edLowHeld: false, postBaseHigh: 105.0, reason: null, note: null },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: "faded", gapPct: 3.1, firstDayPct: 5.2, edLowBroken: true, edLowBrokenDate: "2026-07-06", d1CandleLabel: "weak", quality: "Weak", verdict: null, epsYoy: 4, revYoy: -1, capType: "Micro", exchange: "NSE/BSE" },
    ipo: null, delayed: null, flagged: [] },
];

const OK_BOARD = {
  schemaVersion: "ep-board-v1.0", status: "ok", reason: null, session: "2026-10-01",
  source: {
    feedFile: "design/data/ep_earnings.jsonl", feedSha256: "7e142433210296ad3bc2d1cdd39431a25244860beeb4d25ecb557f92b723345f",
    feedRows: 1985, feedSymbols: 1969,
    feedCensus: { lines: 1985, parsed: 1985, skippedTotal: 0 },
    sourceCapturedAt: "2026-09-14T17:51:09+05:30", sourceSha256: "c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a",
    sourceWindow: "2026-07-01..2026-09-21",
    rawReference: { path: "indicators/90_reference/EP.json", present: true, matchesFrozen: true },
    rawExtract: { path: "design/data/ep_reference_extract.json", present: true, matchesFrozen: true },
    rightsStatus: "unverified", pageDateModifiedUtc: "2026-09-14T12:18:25.127Z", session: "2026-10-01",
  },
  policy: { noScores: "no recommendation score" },
  events: EVENTS,
  excluded: [
    { reason: "no admitted price series for this symbol in this build", count: 2, examples: ["GGG", "HHH"] },
    { reason: "the source marks this record as upcoming/scheduled — it carries no event facts yet", count: 1, examples: ["UPX"] },
  ],
  counts: { events: 5, earnings: 4, nonEarnings: 1, candidates: 1, priceConfirmed: 4, reverse: 1, delayed: 1, ipoLinked: 1, flagged: 1, excluded: 3, upcomingExcluded: 1, estimatedAhead: 2, stocks: 5, distinctEventIds: 5, filingDays: 55, windowDays: 83, zeroRecordDays: 28 },
};

async function mountLab(browser, payload, width) {
  const page = await browser.newPage({ viewport: { width: width || 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", error => errors.push(String(error)));
  page.on("console", message => { if (["error", "warning"].includes(message.type())) errors.push(`${message.type()}: ${message.text()}`); });
  await page.setContent("<main id=\"labwrap\"></main>");
  await page.addStyleTag({ content: styles });
  await page.evaluate((input) => { window.DATA = input; }, payload);
  await page.addScriptTag({ content: source });
  await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
  return { page, errors };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    // ---- scenario 1: populated board — filters/search/reset/detail reconcile ----
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD });
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });

      assert.strictEqual(await panel.getAttribute("data-ep-status"), "ok", "board status ok");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "5", "all events shown");
      assert.strictEqual(await panel.getAttribute("data-ep-card-count"), "5", "cards equal the cohort");
      assert.strictEqual(await panel.getAttribute("data-ep-table-count"), "5", "table rows equal the cohort");
      assert.strictEqual(await panel.getAttribute("data-ep-candidate-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-confirmed-count"), "4");
      assert.strictEqual(await panel.getAttribute("data-ep-earnings-count"), "4");
      assert.strictEqual(await panel.getAttribute("data-ep-non-earnings-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-reverse-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-delayed-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-ipo-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-flagged-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-excluded-count"), "3");
      assert.strictEqual(await panel.getAttribute("data-ep-not-evaluated"), "false");
      const countsText = await panel.locator(".lab-ep-counts").textContent();
      for (const needle of ["Events shown: 5 of 5", "News candidates: 1", "Price response measured: 4",
        "Earnings: 4 · Non-earnings: 1", "Reversed gap: 1 · Delayed EP: 1 · IPO + EP: 1",
        "Excluded from this board: 3", "Flagged records kept separate: 1"]) {
        assert(countsText.includes(needle), `counts carry "${needle}": ${countsText}`);
      }
      const exclusionsText = await panel.locator(".lab-ep-exclusions").textContent();
      assert(exclusionsText.includes("2 record(s): no admitted price series"), "exclusion group with count");
      assert(exclusionsText.includes("upcoming/scheduled"), "upcoming exclusion reason shown");
      const sourceText = await panel.locator(".lab-ep-source").textContent();
      assert(sourceText.includes("2026-09-14T17:51:09+05:30"), "source capture date shown");
      assert(sourceText.includes("frozen hash verified"), "frozen hash verification shown");
      assert(sourceText.includes("unverified"), "rights status shown as unverified");
      assert(sourceText.includes("no current-time stamp"), "no-current-time stamp statement present");

      // cause filter: earnings / non-earnings / unsupported -> not evaluated notice
      await page.locator("#lab-ep-cause-filter").selectOption("earnings");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "4");
      await page.locator("#lab-ep-cause-filter").selectOption("non_earnings");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-cause-filter").selectOption("order");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "0", "order news: no invented match");
      assert.strictEqual(await panel.getAttribute("data-ep-not-evaluated"), "true", "not-evaluated state flagged");
      assert(await panel.locator(".lab-ep-not-evaluated").isVisible(), "not-evaluated notice visible");
      assert(await panel.locator(".lab-ep-empty").isVisible(), "empty notice visible for unsupported cause");
      const notEvalText = await panel.locator(".lab-ep-not-evaluated").textContent();
      assert(notEvalText.includes("Not evaluated"), "notice says Not evaluated");
      assert(notEvalText.includes("no event is invented"), "notice refuses invented events");
      await page.locator("#lab-ep-cause-filter").selectOption("policy");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "0");
      await page.locator("#lab-ep-cause-filter").selectOption("guidance");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "0");
      await page.locator("#lab-ep-cause-filter").selectOption("all");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "5");

      // response + class filters
      await page.locator("#lab-ep-response-filter").selectOption("candidate");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-response-filter").selectOption("price_confirmed");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "4");
      await page.locator("#lab-ep-response-filter").selectOption("all");
      await page.locator("#lab-ep-class-filter").selectOption("reverse");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-class-filter").selectOption("delayed");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-class-filter").selectOption("ipo_ep");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-class-filter").selectOption("all");

      // search + reset
      await page.locator("#lab-ep-query").fill("beta");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      assert.strictEqual(await panel.getAttribute("data-ep-card-count"), "1");
      await page.locator("#lab-ep-query").fill("EPD:EEE");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "1");
      await page.locator("#lab-ep-query").fill("zzz-nothing");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "0");
      assert(await panel.locator(".lab-ep-empty").isVisible(), "empty notice for a no-match search");
      await page.locator("#lab-ep-reset").click();
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "5", "reset restores the full cohort");
      assert.strictEqual(await page.locator("#lab-ep-query").inputValue(), "", "reset clears the search");

      // detail: measured event + IPO cross-link + flags
      await panel.locator(".lab-ep-event-card[data-event-id='EP:AAA:2026-08-13:111']").click();
      const detailText = await panel.locator(".lab-ep-detail").textContent();
      assert(detailText.includes("Event EP:AAA:2026-08-13:111"), "detail names the event ID");
      assert(detailText.includes("Alpha Ltd"), "detail shows the shared stock identity");
      assert(detailText.includes("111 ms epoch"), "detail shows the source event time verbatim");
      assert(detailText.includes("33 session(s) before the saved session"), "detail shows the measured reaction age");
      assert(detailText.includes("Held — no close below the earnings-day low since the filing"), "measured low state shown");
      assert(detailText.includes("reversed"), "source gap label shown");
      assert(detailText.includes("same stock record, not a second record"), "IPO cross-link wording present");
      assert(detailText.includes("Observation only"), "observation-only caption present");
      assert(await panel.locator(".lab-ep-jump").count() === 1, "IPO jump button present");
      assert(await panel.locator(".lab-ep-flags").count() === 1, "source flags block present");

      // detail: candidate carries its exact reason
      await panel.locator(".lab-ep-event-card[data-event-id='EP:BBB:2026-09-10:222']").click();
      const candText = await panel.locator(".lab-ep-detail").textContent();
      assert(candText.includes("News candidate — response not measured yet"), "candidate state wording");
      assert(candText.includes("the reaction session is after the last loaded session"), "candidate reason shown");
      assert(candText.includes("not in the IPO cohort"), "non-linked stock says so");

      // detail: delayed join block
      await panel.locator(".lab-ep-event-card[data-event-id='EPD:EEE:2026-09-08']").click();
      const delayedText = await panel.locator(".lab-ep-detail").textContent();
      assert(delayedText.includes("Delayed-EP join (measured)"), "delayed join block shown");
      assert(delayedText.includes("70% hold line"), "delayed join facts shown");

      // predicate function exposed for reuse
      const predicates = await page.evaluate(() => ({
        order: window.SATMAPS_LAB.epBoardMatches({ cause: "earnings", state: "candidate", flags: {} }, { cause: "order" }),
        earnings: window.SATMAPS_LAB.epBoardMatches({ cause: "earnings", state: "candidate", flags: {} }, { cause: "earnings" }),
        ipo: window.SATMAPS_LAB.epBoardMatches({ cause: "earnings", state: "candidate", flags: { ipo: true } }, { class: "ipo_ep" }),
        query: window.SATMAPS_LAB.epBoardMatches({ eventId: "EP:AAA:2026-08-13:111", symbol: "AAA" }, { query: "aaa" }),
      }));
      assert.deepStrictEqual(predicates, { order: false, earnings: true, ipo: true, query: true }, "predicate semantics");

      // widths: no horizontal overflow of the board section
      for (const viewport of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
        await page.setViewportSize(viewport);
        const widths = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
        assert(widths.document <= viewport.width && widths.body <= viewport.width,
          `board must not overflow at ${viewport.width}: ${JSON.stringify(widths)}`);
      }
      assert.deepStrictEqual(errors, [], "populated board reports no browser errors");
      console.log("PASS  populated board: filters/search/reset/detail/counts reconcile at 1600/1280");
    }

    // ---- scenario 2: raw-reference-unavailable state ---------------------------
    {
      const { page, errors } = await mountLab(browser, {
        lab: null,
        epBoard: { schemaVersion: "ep-board-v1.0", status: "source_unavailable",
          reason: "the frozen raw reference indicators/90_reference/EP.json is not present in this build",
          session: "2026-10-01", source: OK_BOARD.source, events: [], excluded: [],
          counts: { events: 0, earnings: 0, nonEarnings: 0, candidates: 0, priceConfirmed: 0, reverse: 0, delayed: 0, ipoLinked: 0, flagged: 0, excluded: 0, upcomingExcluded: 0, estimatedAhead: 0, stocks: 0, distinctEventIds: 0, filingDays: 0, windowDays: 0, zeroRecordDays: 0 } },
      });
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });
      assert.strictEqual(await panel.getAttribute("data-ep-status"), "source_unavailable");
      assert(await panel.locator(".lab-ep-unavailable").isVisible(), "unavailable state visible");
      const text = await panel.locator(".lab-ep-unavailable").textContent();
      assert(text.includes("not available in this build"), "unavailable state explains itself");
      assert(text.includes("frozen raw reference"), "unavailable state names the missing source");
      assert(text.includes("No events are shown and nothing is inferred"), "unavailable state refuses invented events");
      assert.strictEqual(await panel.locator(".lab-ep-event-card").count(), 0, "no cards in the unavailable state");
      assert.strictEqual(await panel.locator(".lab-ep-table").count(), 0, "no table in the unavailable state");
      await panel.locator(".lab-ep-unavailable").screenshot({ path: path.join(root, "views", "audit", "s55", "s55-ep-unavailable-fixture-1600.png") });
      assert.deepStrictEqual(errors, [], "unavailable state reports no browser errors");
      console.log("PASS  raw-reference-unavailable state: explicit, empty, no invented events");
    }

    // ---- scenario 3: absent epBoard block -> same explicit unavailable state ----
    {
      const { page, errors } = await mountLab(browser, { lab: null });
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });
      assert.strictEqual(await panel.getAttribute("data-ep-status"), "source_unavailable");
      const text = await panel.locator(".lab-ep-unavailable").textContent();
      assert(text.includes("No EP board source block is present in this build"), "absent block names itself");
      assert.strictEqual(await panel.locator(".lab-ep-event-card").count(), 0);
      assert.deepStrictEqual(errors, [], "absent block reports no browser errors");
      console.log("PASS  absent epBoard block: explicit unavailable state");
    }

    console.log("S-55 EP event board: DOM fixtures pass (filters/search/reset/detail/counts, not-evaluated notice, empty + unavailable states, desktop widths)");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
