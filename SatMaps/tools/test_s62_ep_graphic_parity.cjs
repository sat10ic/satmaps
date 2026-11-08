"use strict";

// S-62 EP Lab graphic parity: model + DOM fixtures at desktop widths.
// Covers the node's done condition: event identity/time fixtures (two marks kept
// separate, missing time never invented), the five-row cause checklist states
// (Known / Unknown / Needed) recomputed from each record, entry-versus-episode
// separation, research-not-run rendering NO values, absent release/price data
// refused, count/filter parity, and the no-preview-migration guard.
// Attribution-ID: attr-satmaps-s62-ep-graphic-parity-20261005-sub01

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(path.join(root, "ui", "js", "lab.js"), "utf8");
const needed = fs.readFileSync(path.join(root, "ui", "js", "needed.js"), "utf8");
const styles = ["app.css", "lab.css", "newsprint_needed.css"]
  .map((name) => fs.readFileSync(path.join(root, "ui", "css", name), "utf8")).join("\n");

const ENTRY_REASON = "no admitted fill evidence: this build records no fills, orders or intraday candles, so an entry outcome cannot be assigned; a hypothetical stop-out would not be an episode failure";

const EVENTS = [
  { eventId: "EP:AAA:2026-08-13:111", symbol: "AAA", name: "Alpha Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-08-13", sourceEventTsMs: 111, sourceEventUtc: "2001-09-09T01:46:40.111Z", timing: "After", quarterLabel: "Q12027", note: null },
    reaction: { measured: true, session: "2026-08-14", sessionsSince: 33, reactionRvol: 4.2, edHigh: 131.83, edLow: 120.84, edLowHeld: true, postBaseHigh: 133.0, reason: null, note: null },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: "continued", gapPct: 4.0, firstDayPct: 6.1, edLowBroken: false, edLowBrokenDate: null, d1CandleLabel: "strong", quality: "Good", verdict: null, epsYoy: 30, revYoy: 20, capType: "Small", exchange: "NSE/BSE" },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EP:BBB:2026-09-10:222", symbol: "BBB", name: "Beta Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-09-10", sourceEventTsMs: 222, sourceEventUtc: "2001-09-09T01:46:40.222Z", timing: "After", quarterLabel: "Q12027", note: null },
    reaction: { measured: false, session: null, sessionsSince: null, reactionRvol: null, edHigh: null, edLow: null, edLowHeld: null, postBaseHigh: null, reason: "the reaction session is after the last loaded session", note: null },
    state: "candidate", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: null, gapPct: null, firstDayPct: null, edLowBroken: null, edLowBrokenDate: null, d1CandleLabel: null, quality: "Good", verdict: null, epsYoy: null, revYoy: null, capType: null, exchange: null },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EPX:CCC:2026-10-01", symbol: "CCC", name: null, cause: "non-earnings",
    catalyst: { filingDay: null, sourceEventTsMs: null, sourceEventUtc: null, timing: null, quarterLabel: null, note: "no filing — the measured price/volume surge is the observation" },
    reaction: { measured: true, session: "2026-10-01", sessionsSince: 0, reactionRvol: 3.1, edHigh: null, edLow: null, edLowHeld: null, postBaseHigh: null, reason: null, note: "measured on the surge session itself" },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { surgeBasis: "the canonical W15-F4 signature test", sessionChangePct: 9.5, adtvCr: 12.0, adr20: 3.0 },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EP:DDD:2026-07-01:444", symbol: "DDD", name: "Delta Ltd", cause: "earnings",
    catalyst: { filingDay: null, sourceEventTsMs: null, sourceEventUtc: null, timing: null, quarterLabel: null, note: "filing date unavailable in the source" },
    reaction: { measured: true, session: "2026-07-01", sessionsSince: 62, reactionRvol: 2.0, edHigh: 100.0, edLow: 99.0, edLowHeld: false, postBaseHigh: 105.0, reason: null, note: null },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: "faded", gapPct: 3.1, firstDayPct: 5.2, edLowBroken: true, edLowBrokenDate: "2026-07-06", d1CandleLabel: "weak", quality: "Weak", verdict: null, epsYoy: null, revYoy: 12, capType: "Micro", exchange: "NSE/BSE" },
    ipo: null, delayed: null, flagged: [] },
  { eventId: "EP:AAA:2026-08-13:222", symbol: "AAA", name: "Alpha Ltd", cause: "earnings",
    catalyst: { filingDay: "2026-08-13", sourceEventTsMs: 222, sourceEventUtc: "2001-09-09T01:46:40.222Z", timing: "During", quarterLabel: "Q12027", note: null },
    reaction: { measured: true, session: "2026-08-14", sessionsSince: 33, reactionRvol: 3.0, edHigh: 131.83, edLow: 120.84, edLowHeld: true, postBaseHigh: null, reason: null, note: null },
    state: "price_confirmed", flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: "continued", gapPct: 4.0, firstDayPct: 6.1, edLowBroken: false, edLowBrokenDate: null, d1CandleLabel: "strong", quality: "Good", verdict: null, epsYoy: 30, revYoy: 20, capType: "Small", exchange: "NSE/BSE" },
    ipo: null, delayed: null, flagged: ["same symbol and filing day as another source record — kept separate, not merged"] },
];

const FT = {
  schemaVersion: "ep-followthrough-v1.0", status: "ok", rulesVersion: "ep-followthrough-v1.0", session: "2026-10-01",
  rules: { scope: "observable transitions only - frozen before outcomes", states: [
    { name: "first_response", kind: "transition", definition: "close at or above the 70% line" },
    { name: "follow_through", kind: "transition", definition: "high strictly above the prior episode high" },
    { name: "pullback", kind: "transition", definition: "close below the 70% line with the earnings-day low held" },
    { name: "severe_failure", kind: "transition", definition: "close strictly below the earnings-day low" },
  ] },
  episodes: [
    { eventId: "EP:AAA:2026-08-13:111", symbol: "AAA", name: "Alpha Ltd", cause: "earnings", boardState: "price_confirmed",
      release: { filingDay: "2026-08-13", timing: "After", timingKnown: true, releaseSession: "2026-08-14", alignment: "next-session", note: null, boardReactionSession: "2026-08-14", sessionsSinceRelease: 33 },
      levels: { edLow: 120.84, edHigh: 131.83, range: 10.99, holdLine: 128.53 },
      path: [
        { kind: "first_response", session: "2026-08-14", sessionsSinceRelease: 0, evidence: { close: 130.0, previousClose: 124.0, closeAtOrAboveHoldLine: true } },
        { kind: "follow_through", session: "2026-08-20", sessionsSinceRelease: 4, evidence: { high: 135.0, priorEpisodeHigh: 133.0 } },
      ],
      state: "follow_through",
      episodeOutcome: { label: "follow_through", labelText: "Follow-through", observedTransitions: ["first_response", "follow_through"], lastTransitionSession: "2026-08-20", responseTiming: "immediate" },
      entryOutcome: { label: "not_evaluated", reason: ENTRY_REASON },
      repeatedEpisode: null, untradedSessions: 0, untradedDates: [], untradedTruncated: false, skippedCandles: [], notEvaluated: [] },
    { eventId: "EP:DDD:2026-07-01:444", symbol: "DDD", name: "Delta Ltd", cause: "earnings", boardState: "price_confirmed",
      release: { filingDay: null, timing: null, timingKnown: false, releaseSession: "2026-07-01", alignment: "release-session", note: "filing date unavailable in the source", boardReactionSession: "2026-07-01", sessionsSinceRelease: 62 },
      levels: { edLow: 99.0, edHigh: 100.0, range: 1.0, holdLine: 99.7 },
      path: [
        { kind: "first_response", session: "2026-07-01", sessionsSinceRelease: 0, evidence: { close: 99.8, previousClose: 99.2, closeAtOrAboveHoldLine: true } },
        { kind: "pullback", session: "2026-07-03", sessionsSinceRelease: 2, evidence: { close: 99.5, holdLine: 99.7, edLow: 99.0 } },
        { kind: "severe_failure", session: "2026-07-08", sessionsSinceRelease: 5, evidence: { close: 98.4, edLow: 99.0 } },
      ],
      state: "severe_failure",
      episodeOutcome: { label: "severe_failure", labelText: "Severe failure", observedTransitions: ["first_response", "pullback", "severe_failure"], lastTransitionSession: "2026-07-08", responseTiming: "delayed" },
      entryOutcome: { label: "not_evaluated", reason: ENTRY_REASON },
      repeatedEpisode: null, untradedSessions: 0, untradedDates: [], untradedTruncated: false, skippedCandles: [], notEvaluated: ["returns, outcome horizons and success rates - no authorized horizon, cost model or denominator at this node"] },
  ],
  unmeasured: [{ eventId: "EP:BBB:2026-09-10:222", symbol: "BBB", reason: "the reaction session is after the last loaded session" }],
  counts: { records: 5, episodes: 2, unmeasured: 1,
    states: { candidate: 0, first_response: 0, delayed_response: 0, follow_through: 1, pullback: 0, constructive_reset: 0, severe_failure: 1 },
    entryOutcomes: { not_evaluated: 5 }, repeated: 0, firstEpisodes: 5, unknownTiming: 1,
    withUntradedSessions: 0, withSkippedCandles: 0, pathEntries: 5, transitionsByKind: {} },
  checks: { countPartition: true, entryEpisodeLabelsDistinct: true, pathsChronological: true },
};

const OK_BOARD = {
  schemaVersion: "ep-board-v1.0", status: "ok", reason: null, session: "2026-10-01",
  source: {
    feedFile: "design/data/ep_earnings.jsonl", feedSha256: "7e142433210296ad3bc2d1cdd39431a25244860beeb4d25ecb557f92b723345f",
    feedRows: 1985, feedSymbols: 1969, feedCensus: { lines: 1985, parsed: 1985, skippedTotal: 0 },
    sourceCapturedAt: "2026-09-14T17:51:09+05:30", sourceSha256: "c625045c59c0036a02587523aa9406f742f766c5e2173c80e7e348f7fcc9d15a",
    sourceWindow: "2026-07-01..2026-09-21",
    rawReference: { path: "indicators/90_reference/EP.json", present: true, matchesFrozen: true },
    rawExtract: { path: "design/data/ep_reference_extract.json", present: true, matchesFrozen: true },
    rightsStatus: "unverified", pageDateModifiedUtc: "2026-09-14T12:18:25.127Z", session: "2026-10-01",
  },
  policy: { noScores: "no recommendation score" },
  events: EVENTS,
  excluded: [{ reason: "no admitted price series for this symbol in this build", count: 2, examples: ["GGG", "HHH"] }],
  counts: { events: 5, earnings: 4, nonEarnings: 1, candidates: 1, priceConfirmed: 4, reverse: 0, delayed: 0,
    ipoLinked: 0, flagged: 1, excluded: 2, upcomingExcluded: 0, estimatedAhead: 0, stocks: 4,
    distinctEventIds: 5, filingDays: 5, windowDays: 10, zeroRecordDays: 5 },
  followThrough: FT,
};

async function mountLab(browser, payload, width, withNeeded) {
  const page = await browser.newPage({ viewport: { width: width || 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (error) => errors.push(String(error)));
  page.on("console", (message) => { if (["error", "warning"].includes(message.type())) errors.push(`${message.type()}: ${message.text()}`); });
  await page.setContent("<main id=\"labwrap\"></main>");
  await page.addStyleTag({ content: styles });
  if (withNeeded !== false) await page.addScriptTag({ content: needed });
  await page.evaluate((input) => { window.DATA = input; }, payload);
  await page.addScriptTag({ content: source });
  await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
  return { page, errors };
}

const stripState = (strip) => strip.evaluate((node) => ({
  news: node.getAttribute("data-news-date"),
  response: node.getAttribute("data-response-date"),
  newsMissing: node.getAttribute("data-news-missing"),
  responseMissing: node.getAttribute("data-response-missing"),
  state: node.getAttribute("data-state"),
  schematic: node.getAttribute("data-schematic"),
  aria: node.getAttribute("aria-label"),
  labels: [...node.querySelectorAll("text")].map((t) => t.textContent),
  hatch: node.querySelectorAll(".hatch-box").length,
  stampbox: [...node.querySelectorAll("text")].some((t) => t.textContent === "SCHEMATIC · NOT PRICE HISTORY"),
}));

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    // ---- scenario 1: populated board + follow-through + research -------------
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD });
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });

      assert.strictEqual(await panel.getAttribute("data-ep-status"), "ok");
      assert.strictEqual(await panel.getAttribute("data-ep-card-count"), "5", "one card per record");
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "5", "one strip per card");
      assert.strictEqual(await panel.getAttribute("data-ep-table-count"), "5");

      // ladder: computed counts, never constants
      const ladder = await panel.evaluate((node) => ({
        events: node.querySelector(".lab-ladder").dataset.ladderEvents,
        candidates: node.querySelector(".lab-ladder").dataset.ladderCandidates,
        confirmed: node.querySelector(".lab-ladder").dataset.ladderConfirmed,
        excluded: node.querySelector(".lab-ladder").dataset.ladderExcluded,
        names: [...node.querySelectorAll(".lab-ladder .lad .nm")].map((n) => n.textContent),
        counts: [...node.querySelectorAll(".lab-ladder .lad .ct")].map((n) => n.textContent),
      }));
      assert.deepStrictEqual(ladder, { events: "5", candidates: "1", confirmed: "4", excluded: "2",
        names: ["Event records", "Waiting for response", "Response measured", "Excluded with reasons"],
        counts: ["5", "1", "4", "2"] }, "ladder reconciles with the register");

      // strips: two separate marks, schematic stamp, per-record dates
      const strips = {};
      for (const id of ["EP:AAA:2026-08-13:111", "EP:BBB:2026-09-10:222", "EPX:CCC:2026-10-01", "EP:DDD:2026-07-01:444"]) {
        strips[id] = await stripState(panel.locator(`.lab-ep-event-card[data-event-id='${id}'] svg.ep-strip`));
      }
      const a = strips["EP:AAA:2026-08-13:111"];
      assert.strictEqual(a.news, "2026-08-13", "publication mark carries the source filing date");
      assert.strictEqual(a.response, "2026-08-14", "price-response mark carries the measured session");
      assert.strictEqual(a.newsMissing, "false");
      assert.strictEqual(a.responseMissing, "false");
      assert.strictEqual(a.schematic, "true");
      assert(a.stampbox, "strip carries SCHEMATIC · NOT PRICE HISTORY");
      assert(a.aria.includes("Schematic only, not price history") && a.aria.includes("2026-08-13") && a.aria.includes("2026-08-14")
        && a.aria.includes("two separate marks"), `aria label: ${a.aria}`);
      assert(a.labels.includes("NEWS RELEASED · 2026-08-13") && a.labels.includes("PRICE RESPONSE · 2026-08-14"),
        `strip labels: ${JSON.stringify(a.labels)}`);

      const b = strips["EP:BBB:2026-09-10:222"];
      assert.strictEqual(b.news, "2026-09-10", "candidate keeps its dated news mark");
      assert.strictEqual(b.response, "", "no response date is invented");
      assert.strictEqual(b.responseMissing, "true");
      assert(b.hatch === 1, "not-measured state hatches the after-news area");
      assert(b.labels.includes("PRICE RESPONSE · not measured") && b.labels.includes("NOT YET · no measured response"),
        `candidate strip labels: ${JSON.stringify(b.labels)}`);
      assert(b.aria.includes("the reaction session is after the last loaded session"), "candidate reason carried in the aria label");

      const c = strips["EPX:CCC:2026-10-01"];
      assert.strictEqual(c.newsMissing, "true", "non-earnings surge has no filing date — never invented");
      assert.strictEqual(c.response, "2026-10-01");
      assert(c.labels.includes("NO FILING DATE · the surge is the observation"), `surge strip labels: ${JSON.stringify(c.labels)}`);

      const d = strips["EP:DDD:2026-07-01:444"];
      assert.strictEqual(d.newsMissing, "true");
      assert(d.labels.some((text) => text.startsWith("NEWS TIME MISSING")), `missing news label: ${JSON.stringify(d.labels)}`);

      // shape + word state stamps on the card heads
      const headStamps = await panel.evaluate((node) => [...node.querySelectorAll(".lab-ep-event-card .t .ep-st")].map((stamp) => ({
        word: stamp.textContent.trim(), shapes: stamp.querySelectorAll("svg *").length })));
      assert(headStamps.length === 5 && headStamps.every((stamp) => stamp.shapes > 0), `stamps carry shapes: ${JSON.stringify(headStamps)}`);
      assert(headStamps.filter((stamp) => stamp.word === "Response measured").length === 4
        && headStamps.filter((stamp) => stamp.word === "News candidate").length === 1, JSON.stringify(headStamps));

      await page.evaluate(() => document.querySelector(".lab-ep-event-card[data-event-id='EP:AAA:2026-08-13:111'] svg.ep-strip").scrollIntoView({ block: "center" }));
      const diamondHit = await panel.locator(".lab-ep-event-card[data-event-id='EP:AAA:2026-08-13:111'] svg.ep-strip").evaluate((svg) => {
        const resp = svg.querySelector(".resp");
        const box = resp.getBoundingClientRect();
        const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
        return { w: box.width, h: box.height, hitIsResp: hit === resp, hitClass: hit ? String(hit.getAttribute("class")) : null };
      });
      assert(diamondHit.w > 8 && diamondHit.h > 8 && diamondHit.hitIsResp,
        `response diamond renders and is not covered by the label background: ${JSON.stringify(diamondHit)}`);

      // count/filter parity across cards, strips, table and counts line
      await page.locator("#lab-ep-cause-filter").selectOption("earnings");
      assert.strictEqual(await panel.getAttribute("data-selected-cohort-count"), "4");
      assert.strictEqual(await panel.getAttribute("data-ep-card-count"), "4");
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "4");
      assert.strictEqual(await panel.getAttribute("data-ep-table-count"), "4");
      await page.locator("#lab-ep-cause-filter").selectOption("non_earnings");
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "1");
      await page.locator("#lab-ep-cause-filter").selectOption("order");
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "0", "unsupported cause: no invented strip");
      assert(await panel.locator(".lab-ep-not-evaluated").isVisible());
      await page.locator("#lab-ep-cause-filter").selectOption("all");
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "5");

      // detail: big strip + checklist + outcomes (entry vs episode separate)
      await panel.locator(".lab-ep-event-card[data-event-id='EP:AAA:2026-08-13:111']").click();
      const detailA = await panel.locator(".lab-ep-detail-body").evaluate((node) => ({
        bigStrip: node.querySelectorAll("svg.ep-chart").length,
        bigNews: node.querySelector("svg.ep-chart") ? node.querySelector("svg.ep-chart").getAttribute("data-news-date") : null,
        illus: [...node.querySelectorAll(".lab-illus")].map((n) => n.textContent),
        chkRows: [...node.querySelectorAll(".ep-chk li")].map((li) => ({ label: li.children[1].textContent, state: li.dataset.state, note: li.querySelector(".ep-chk-note").textContent })),
        chkSum: node.querySelector(".ep-chk-sum span").textContent,
        chkStates: node.dataset.chkStates,
        chkKnown: node.dataset.chkKnown,
        entryOutcome: node.dataset.entryOutcome,
        episodeOutcome: node.dataset.episodeOutcome,
        outcomeRows: [...node.querySelectorAll(".lab-ep-outcomes .ep-seq-row")].map((row) => ({ label: row.querySelector(".lbl").childNodes[0].textContent.trim(), stamp: row.querySelector(".ep-st").textContent.trim() })),
        entryNote: node.querySelector(".lab-ep-outcomes .ep-outcome-note").textContent,
      }));
      assert.strictEqual(detailA.bigStrip, 1, "detail renders the big strip");
      assert.strictEqual(detailA.bigNews, "2026-08-13");
      assert(detailA.illus.includes("Schematic · not price history"), JSON.stringify(detailA.illus));
      assert.strictEqual(detailA.chkRows.length, 5, "five checklist rows");
      assert.deepStrictEqual(detailA.chkRows.map((row) => row.label),
        ["Primary filing", "Sales / profit quality", "One-offs / low base", "Earlier price rise", "Liquidity / circuit room"]);
      assert.deepStrictEqual(detailA.chkRows.map((row) => row.state), ["Known", "Known", "Needed", "Needed", "Needed"]);
      assert.strictEqual(detailA.chkSum, "2 of 5 known");
      assert.strictEqual(detailA.chkStates, "Known,Known,Needed,Needed,Needed");
      assert.strictEqual(detailA.chkKnown, "2");
      assert(detailA.chkRows[0].note.includes("filing dated 2026-08-13"), detailA.chkRows[0].note);
      assert(detailA.chkRows[1].note.includes("EPS YoY 30%") && detailA.chkRows[1].note.includes("revenue YoY 20%"), detailA.chkRows[1].note);
      assert(detailA.chkRows[2].note.includes("needs: admitted adjustments detail"), detailA.chkRows[2].note);
      assert(detailA.chkRows[3].note.includes("needs: admitted pre-event price history"), detailA.chkRows[3].note);
      assert(detailA.chkRows[4].note.includes("needs: admitted liquidity and circuit-band data"), detailA.chkRows[4].note);
      assert.strictEqual(detailA.entryOutcome, "not_evaluated");
      assert.strictEqual(detailA.episodeOutcome, "follow_through", "episode outcome read from the follow-through register");
      assert.deepStrictEqual(detailA.outcomeRows.map((row) => row.label), ["Entry outcome", "Episode outcome"]);
      assert.strictEqual(detailA.outcomeRows[0].stamp, "Not evaluated");
      assert.strictEqual(detailA.outcomeRows[1].stamp, "Follow-through");
      assert(detailA.entryNote.startsWith("Not evaluated — no admitted fill evidence"), detailA.entryNote);

      // candidate record: sales/profit quality reads Unknown (present-but-unstated), never filled in
      await panel.locator(".lab-ep-event-card[data-event-id='EP:BBB:2026-09-10:222']").click();
      const detailB = await panel.locator(".lab-ep-detail-body").evaluate((node) => ({
        states: node.dataset.chkStates,
        salesNote: node.querySelectorAll(".ep-chk li")[1].querySelector(".ep-chk-note").textContent,
        episodeOutcome: node.dataset.episodeOutcome,
      }));
      assert.strictEqual(detailB.states, "Known,Unknown,Needed,Needed,Needed");
      assert(detailB.salesNote.includes("states no growth figures"), detailB.salesNote);
      assert.strictEqual(detailB.episodeOutcome, "", "unmeasured candidate carries no episode outcome");

      // non-earnings surge: liquidity reads Unknown (turnover known, circuit band not admitted)
      await panel.locator(".lab-ep-event-card[data-event-id='EPX:CCC:2026-10-01']").click();
      const detailC = await panel.locator(".lab-ep-detail-body").evaluate((node) => ({
        states: node.dataset.chkStates,
        sum: node.querySelector(".ep-chk-sum span").textContent,
        filingNote: node.querySelectorAll(".ep-chk li")[0].querySelector(".ep-chk-note").textContent,
        liquidityNote: node.querySelectorAll(".ep-chk li")[4].querySelector(".ep-chk-note").textContent,
      }));
      assert.strictEqual(detailC.states, "Needed,Needed,Needed,Needed,Unknown");
      assert.strictEqual(detailC.sum, "none of 5 known", "a zero known-count reads 'none of 5 known', never a bare 0");
      assert(detailC.filingNote.includes("no filing exists for this record"), detailC.filingNote);
      assert(detailC.liquidityNote.includes("ADTV ₹12 cr") && detailC.liquidityNote.includes("circuit-band"), detailC.liquidityNote);

      // event identity: same symbol + same filing day stays two separate records
      const twins = await panel.evaluate((node) => [...node.querySelectorAll(".lab-ep-event-card")].filter((card) => card.dataset.eventId.startsWith("EP:AAA:2026-08-13")).map((card) => card.dataset.eventId));
      assert.deepStrictEqual(twins, ["EP:AAA:2026-08-13:111", "EP:AAA:2026-08-13:222"], "duplicate-looking rows stay separate");

      // follow-through detail: the post-break sequence keeps the two outcomes apart
      const ft = page.locator("#lab-v1-artboard-ep-ft");
      await ft.locator(".lab-ep-ft-table tr[data-event-id='EP:DDD:2026-07-01:444'] button").click();
      const seq = await ft.locator(".ep-seq").evaluate((node) => ({
        rows: [...node.querySelectorAll(".ep-seq-row")].map((row) => ({ label: row.querySelector(".lbl").childNodes[0].textContent.trim(), stamp: row.querySelector(".ep-st").textContent.trim() })),
        entryBlocks: [...node.querySelectorAll(".ep-seq-row")[0].querySelectorAll(".blk")].length,
        entryHatch: [...node.querySelectorAll(".ep-seq-row")[0].querySelectorAll(".ep-bar > div")].every((cell) => cell.className === "is-hatch"),
        episodeBlocks: [...node.querySelectorAll(".ep-seq-row")[1].querySelectorAll(".blk")].length,
        caps: [...node.querySelectorAll(".ep-seq-row")[1].querySelectorAll(".cap b")].map((b) => b.textContent),
        note: node.textContent,
        stepShapes: document.querySelectorAll("#lab-v1-artboard-ep-ft .lab-ep-ft-path .ep-st svg").length,
      }));
      assert.deepStrictEqual(seq.rows.map((row) => row.label), ["Entry outcome", "Episode outcome"]);
      assert.strictEqual(seq.rows[0].stamp, "Not evaluated");
      assert.strictEqual(seq.rows[1].stamp, "Severe failure");
      assert.strictEqual(seq.entryBlocks, 4, "entry row is hatched — not evaluated");
      assert(seq.entryHatch, "entry blocks are hatched");
      assert.strictEqual(seq.episodeBlocks, 4, "3 recorded transitions + the window end");
      assert.deepStrictEqual(seq.caps, ["1 · First response", "2 · Pullback", "3 · Severe failure", "Window end"]);
      assert(seq.note.includes("no fills or returns are calculated"), "sequence refuses fills/returns");
      assert(seq.stepShapes >= 3, "path step stamps carry shapes");

      // research: not run — NO values
      const research = page.locator("#lab-v1-artboard-ep-research");
      await research.waitFor({ state: "visible" });
      const res = await research.evaluate((node) => ({
        status: node.dataset.epResearchStatus,
        present: node.dataset.epResearchPresent,
        missing: node.dataset.epResearchMissing,
        values: node.dataset.epResearchValues,
        title: node.querySelector(".sm-needed-name").textContent,
        count: node.querySelector(".sm-needed-count").textContent,
        footer: node.querySelector(".sm-needed-foot .sm-stamp").textContent,
        note: node.querySelector(".sm-needed-note") ? node.querySelector(".sm-needed-note").textContent : "",
        slotCount: node.querySelectorAll(".ep-slot").length,
        slotDigits: [...node.querySelectorAll(".ep-slot")].map((slot) => (slot.textContent.match(/[0-9]/g) || []).length),
        ghostStamp: node.querySelector(".sm-needed-stamp").textContent,
        neededRows: [...node.querySelectorAll(".sm-needed-list li")].map((li) => li.querySelector(".in").textContent),
        body: node.textContent,
      }));
      assert.strictEqual(res.status, "ok");
      assert.strictEqual(res.present, "1");
      assert.strictEqual(res.missing, "3");
      assert.strictEqual(res.values, "none");
      assert.strictEqual(res.title, "Research not run");
      assert.strictEqual(res.count, "1 of 4 present");
      assert.strictEqual(res.footer, "NOT EVALUATED");
      assert.strictEqual(res.ghostStamp, "PLACEHOLDER · NO VALUES");
      assert(res.note.includes("Not run is not a zero-result"), res.note);
      assert.strictEqual(res.slotCount, 4, "four readout slots");
      assert(res.slotDigits.every((n) => n === 0), `readout slots carry no digits: ${JSON.stringify(res.slotDigits)}`);
      assert.deepStrictEqual(res.neededRows, ["Frozen transition rules", "Frozen outcome protocol", "Corrected-engine outcomes", "Verified event rows"]);
      assert(!res.body.includes("%") && !res.body.includes("₹"), "research panel carries no value/percentage marks");
      assert(!/\b(1973|1972|6835)\b/.test(res.body), "no register counts leak into the research panel");

      // never migrate preview fixtures/curves into product data
      const epText = await page.evaluate(() => {
        const ids = ["lab-v1-artboard-ep", "lab-v1-artboard-ep-ft", "lab-v1-artboard-ep-research"];
        return ids.map((id) => document.getElementById(id).textContent).join(" \n ");
      });
      for (const banned of ["Case A", "Case B", "Case C", "Case D", "Case E", "Case F",
        "Fictional", "Example stop-out", "ILLUSTRATIVE · Source", "DESIGN FIXTURES ONLY", "Not a stock", "FIXTURES · NO SESSION"]) {
        assert(!epText.includes(banned), `preview fixture token "${banned}" must not appear on the EP surfaces`);
      }

      // widths
      for (const viewport of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
        await page.setViewportSize(viewport);
        const widths = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
        assert(widths.document <= viewport.width && widths.body <= viewport.width,
          `EP surfaces must not overflow at ${viewport.width}: ${JSON.stringify(widths)}`);
      }
      assert.deepStrictEqual(errors, [], "populated surfaces report no browser errors");
      await page.close();
      console.log("PASS  populated: strips/two marks/checklist/outcomes/research reconcile at 1600/1280");
    }

    // ---- scenario 2: follow-through block absent -> research + outcomes honest
    {
      const boardNoFt = { ...OK_BOARD };
      delete boardNoFt.followThrough;
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: boardNoFt });
      const research = page.locator("#lab-v1-artboard-ep-research");
      await research.waitFor({ state: "visible" });
      const res = await research.evaluate((node) => ({
        status: node.dataset.epResearchStatus, present: node.dataset.epResearchPresent,
        count: node.querySelector(".sm-needed-count").textContent,
      }));
      assert.strictEqual(res.status, "source_unavailable");
      assert.strictEqual(res.present, "0");
      assert.strictEqual(res.count, "none of 4 present", "no digit-zero is printed for the missing state");
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.locator(".lab-ep-event-card[data-event-id='EP:AAA:2026-08-13:111']").click();
      const outcomes = await panel.locator(".lab-ep-detail-body").evaluate((node) => ({
        episodeOutcome: node.dataset.episodeOutcome,
        rows: [...node.querySelectorAll(".lab-ep-outcomes .ep-seq-row")].map((row) => row.querySelector(".ep-st").textContent.trim()),
        notes: [...node.querySelectorAll(".lab-ep-outcomes .ep-outcome-note")].map((n) => n.textContent),
      }));
      assert.strictEqual(outcomes.episodeOutcome, "", "no episode state is invented without the register");
      assert.deepStrictEqual(outcomes.rows, ["Not evaluated", "Not evaluated"]);
      assert(outcomes.notes[1].includes("the follow-through register is not available in this build"), outcomes.notes[1]);
      assert.deepStrictEqual(errors, []);
      await page.close();
      console.log("PASS  follow-through absent: research + episode outcome stay honest");
    }

    // ---- scenario 3: epBoard absent entirely ---------------------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null });
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });
      assert.strictEqual(await panel.getAttribute("data-ep-status"), "source_unavailable");
      assert.strictEqual(await panel.locator(".lab-ep-event-card").count(), 0);
      const research = page.locator("#lab-v1-artboard-ep-research");
      await research.waitFor({ state: "visible" });
      assert.strictEqual(await research.getAttribute("data-ep-research-status"), "source_unavailable");
      assert.strictEqual(await research.locator(".sm-needed-count").textContent(), "none of 4 present");
      assert.strictEqual(await research.locator(".sm-needed-foot .sm-stamp").textContent(), "NOT EVALUATED");
      assert.strictEqual(await page.locator("#lab-v1-artboard-ep-ft").getAttribute("data-ft-status"), "source_unavailable");
      assert.deepStrictEqual(errors, []);
      await page.close();
      console.log("PASS  epBoard absent: board/FT/research unavailable, no invented values");
    }

    // ---- scenario 4: shared component absent -> named fallback, still no values
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD }, 1600, false);
      const research = page.locator("#lab-v1-artboard-ep-research");
      await research.waitFor({ state: "visible" });
      assert.strictEqual(await research.locator(".sm-needed").count(), 0, "no shared graphic without the component");
      const fallback = await research.locator(".lab-unk").textContent();
      assert(fallback.includes("Research not run") && fallback.includes("No values are shown"), fallback);
      assert.deepStrictEqual(errors, []);
      await page.close();
      console.log("PASS  shared component absent: named fallback, no values");
    }

    // ---- scenario 5: 1280 renders the whole EP set cleanly --------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD }, 1280);
      const panel = page.locator("#lab-v1-artboard-ep");
      await panel.waitFor({ state: "visible" });
      assert.strictEqual(await panel.getAttribute("data-ep-strip-count"), "5");
      const widths = await page.evaluate(() => ({ document: document.documentElement.scrollWidth, body: document.body.scrollWidth }));
      assert(widths.document <= 1280 && widths.body <= 1280, JSON.stringify(widths));
      await page.locator("#lab-v1-artboard-ep-ft").waitFor({ state: "visible" });
      assert.deepStrictEqual(errors, []);
      await page.close();
      console.log("PASS  1280: strips + follow-through render without overflow");
    }

    console.log("S-62 EP graphic parity: model + DOM fixtures pass (strips, two marks, five-row checklist, entry/episode separation, research not run with no values, identity/time, no preview migration)");
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(JSON.stringify({ failure: error.message, stack: error.stack }, null, 2)); process.exitCode = 1; });
