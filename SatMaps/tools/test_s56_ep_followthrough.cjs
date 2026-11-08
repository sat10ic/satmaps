"use strict";

// S-56 EP follow-through: DOM fixtures at desktop widths (cold mount, state
// filter, search, reset, episode selection with the dated path, entry/episode
// label separation, unmeasured list, unavailable states, S-55 board regression).
// Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(path.join(root, "ui", "js", "lab.js"), "utf8");
const styles = ["app.css", "lab.css"].map(name => fs.readFileSync(path.join(root, "ui", "css", name), "utf8")).join("\n");
const FT = JSON.parse(fs.readFileSync(path.join(root, "tools", "fixtures", "s56_ft_fixture_register.json"), "utf8"));
delete FT._fixture;

// A minimal event board consistent with the follow-through fixture register
// (10 records: 8 measured episodes + 2 unmeasured), so the S-55 board renders
// beside the follow-through view (regression check only).
function boardEvent(record, index) {
  const measured = Boolean(record.release);
  return {
    eventId: record.eventId, symbol: record.symbol, name: record.name || null,
    cause: record.cause,
    catalyst: { filingDay: record.filingDay || (record.release && record.release.filingDay) || null,
                sourceEventTsMs: null, sourceEventUtc: null,
                timing: record.timing || (record.release && record.release.timing) || null,
                quarterLabel: null, note: null },
    reaction: measured
      ? { measured: true, session: record.release.releaseSession, sessionsSince: 5, reactionRvol: 2.5,
          edHigh: record.levels ? record.levels.edHigh : null, edLow: record.levels ? record.levels.edLow : null,
          edLowHeld: true, postBaseHigh: null, reason: null, note: null }
      : { measured: false, session: null, sessionsSince: null, reactionRvol: null, edHigh: null, edLow: null,
          edLowHeld: null, postBaseHigh: null, reason: record.reason, note: null },
    state: measured ? "price_confirmed" : "candidate",
    flags: { reverse: false, delayed: false, ipo: false },
    sourceStatus: { gapStatus: "continued", gapPct: 4.0, firstDayPct: 6.0, edLowBroken: false,
                    edLowBrokenDate: null, d1CandleLabel: "strong", quality: "Good", verdict: null,
                    epsYoy: 30, revYoy: 20, capType: "Small", exchange: "NSE/BSE" },
    ipo: null, delayed: null, flagged: [],
  };
}

const ALL_RECORDS = [...FT.episodes, ...FT.unmeasured];
const BOARD_EVENTS = ALL_RECORDS.map(boardEvent);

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
  events: BOARD_EVENTS,
  excluded: [],
  counts: { events: ALL_RECORDS.length, earnings: ALL_RECORDS.length, nonEarnings: 0,
            candidates: FT.counts.unmeasured, priceConfirmed: FT.counts.episodes,
            reverse: 0, delayed: 0, ipoLinked: 0, flagged: 0, excluded: 0, upcomingExcluded: 0,
            estimatedAhead: 0, stocks: ALL_RECORDS.length, distinctEventIds: ALL_RECORDS.length,
            filingDays: 8, windowDays: 20, zeroRecordDays: 12 },
  followThrough: FT,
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
    // ---- scenario 1: populated follow-through register -----------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD });
      const ft = page.locator("#lab-v1-artboard-ep-ft");
      await ft.waitFor({ state: "visible" });

      assert.strictEqual(await ft.getAttribute("data-ft-status"), "ok", "follow-through status ok");
      assert.strictEqual(await ft.getAttribute("data-ft-rules-version"), "ep-followthrough-v1.0", "frozen rule version shown");
      assert.strictEqual(await ft.getAttribute("data-ft-episodes"), String(FT.counts.episodes), "episode total");
      assert.strictEqual(await ft.getAttribute("data-ft-records"), String(FT.counts.records), "record total");
      assert.strictEqual(await ft.getAttribute("data-ft-unmeasured"), String(FT.counts.unmeasured), "unmeasured total");
      assert.strictEqual(await ft.getAttribute("data-ft-repeated"), String(FT.counts.repeated), "repeated total");
      assert.strictEqual(await ft.getAttribute("data-ft-entry-not-evaluated"), String(FT.counts.records), "entry outcomes all Not evaluated");
      for (const [state, count] of Object.entries(FT.counts.states)) {
        assert.strictEqual(await ft.getAttribute(`data-ft-count-${state.replace(/_/g, "-")}`), String(count), `state count ${state}`);
      }
      assert.strictEqual(await ft.getAttribute("data-ft-table-count"), String(FT.counts.episodes), "table rows == episodes");

      const countsText = await ft.locator(".lab-ep-counts").textContent();
      for (const needle of [`Episodes shown: ${FT.counts.episodes} of ${FT.counts.episodes}`,
        "Entry outcomes: Not evaluated 10 - no admitted fill evidence",
        `Repeated episodes: ${FT.counts.repeated}`,
        "Candidates (unmeasured): 2 of 10 record(s)"]) {
        assert(countsText.includes(needle), `counts carry "${needle}": ${countsText}`);
      }
      const headerText = await ft.locator("h2").textContent();
      assert(headerText.includes("entry and the episode"), "heading keeps entry and episode separate");
      const intro = await ft.locator("p.lab-cap").first().textContent();
      assert(intro.includes("stop-out alone would not be an episode failure"), "intro states the separation rule");

      // sub-nav link
      const navLink = page.locator(".lab-sub a", { hasText: "EP follow-through" });
      assert.strictEqual(await navLink.count(), 1, "sub-nav entry present");
      assert.strictEqual(await navLink.getAttribute("href"), "#lab-v1-artboard-ep-ft", "sub-nav target");

      // S-55 board regression
      const board = page.locator("#lab-v1-artboard-ep");
      assert.strictEqual(await board.getAttribute("data-ep-status"), "ok", "S-55 board still ok");
      assert.strictEqual(await board.getAttribute("data-ep-card-count"), String(ALL_RECORDS.length), "S-55 board cards unchanged");

      // entry column never shows a fill/stop label
      const tableText = await ft.locator(".lab-ep-ft-table").textContent();
      assert(!/stop-out|fill|win|loss|target hit/i.test(tableText), "no fill/stop/outcome language in the episode table");
      assert(tableText.includes("Not evaluated"), "entry outcome column says Not evaluated");

      // state filter
      await page.locator("#lab-ep-ft-state-filter").selectOption("severe_failure");
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), String(FT.counts.states.severe_failure));
      await page.locator("#lab-ep-ft-state-filter").selectOption("constructive_reset");
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), String(FT.counts.states.constructive_reset));
      await page.locator("#lab-ep-ft-state-filter").selectOption("candidate");
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), "0", "candidates are unmeasured, not episodes");
      assert(await ft.locator(".lab-ep-ft-empty").isVisible(), "empty notice for candidate filter");
      await page.locator("#lab-ep-ft-state-filter").selectOption("all");

      // search + reset
      await page.locator("#lab-ep-ft-query").fill("GOLF");
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), "2", "search finds both GOLF episodes");
      await page.locator("#lab-ep-ft-reset").click();
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), String(FT.counts.episodes), "reset restores the cohort");

      // selection: the repeated GOLF episode -> dated path + prior link + entry line
      const golf2 = FT.episodes.find(e => e.symbol === "GOLF" && e.repeatedEpisode);
      assert(golf2, "fixture carries a repeated episode");
      await page.locator(`.lab-ep-ft-table tr[data-event-id='${golf2.eventId}'] button`).click();
      assert.strictEqual(await ft.getAttribute("data-ft-selected"), golf2.eventId, "selected episode id");
      assert.strictEqual(await ft.getAttribute("data-ft-path-steps"), String(golf2.path.length), "path steps rendered");
      const detailText = await ft.locator(".lab-ep-ft-detail").textContent();
      assert(detailText.includes(golf2.repeatedEpisode.priorEventId), "repeated episode links back to the prior event id");
      assert(detailText.includes("Not evaluated - no admitted fill evidence"), "entry outcome Not evaluated with the reason");
      assert(detailText.includes("entry outcome stays separate from the episode outcome"), "separation caption");
      const stepDates = await ft.locator(".lab-ep-ft-path .lab-ep-ft-step b").allTextContents();
      assert.deepStrictEqual(stepDates, [...stepDates].sort(), "path step dates are chronological");
      assert.strictEqual(stepDates.length, golf2.path.length, "one rendered step per recorded transition");

      // selection: a severe failure shows the structural evidence
      const failEp = FT.episodes.find(e => e.state === "severe_failure");
      await page.locator(`.lab-ep-ft-table tr[data-event-id='${failEp.eventId}'] button`).click();
      const failText = await ft.locator(".lab-ep-ft-detail").textContent();
      assert(failText.includes("strictly below the earnings-day low"), "severe failure evidence shown");

      // unmeasured records kept visible with reasons
      const unmeasuredText = await ft.locator(".lab-ep-ft-unmeasured").textContent();
      assert(unmeasuredText.includes("after the last loaded session"), "unmeasured reason 1 shown");
      assert(unmeasuredText.includes("no admitted price series"), "unmeasured reason 2 shown");

      // rules box carries the frozen definitions
      await ft.locator(".lab-ep-ft-rules summary").click();
      const rulesText = (await ft.locator(".lab-ep-ft-rules").textContent()).toLowerCase();
      for (const needle of ["candidate", "first response", "delayed response", "follow-through",
        "pullback", "constructive reset", "severe failure", "repeated episode"]) {
        assert(rulesText.includes(needle), `rules list carries ${needle}`);
      }

      // no current-time stamp in the follow-through section
      const today = new Date().toISOString().slice(0, 10);
      const sectionText = await ft.evaluate(node => node.textContent);
      assert(!sectionText.includes(today), `review date ${today} must not appear in the follow-through view`);
      assert(sectionText.includes("no current-time stamp"), "no-current-time statement present");

      assert.deepStrictEqual(errors, [], "no browser errors on the populated register");
      await page.close();
    }

    // ---- scenario 2: epBoard present, follow-through block absent -------------
    {
      const boardNoFt = { ...OK_BOARD };
      delete boardNoFt.followThrough;
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: boardNoFt });
      const ft = page.locator("#lab-v1-artboard-ep-ft");
      await ft.waitFor({ state: "visible" });
      assert.strictEqual(await ft.getAttribute("data-ft-status"), "source_unavailable");
      const text = await ft.locator(".lab-ep-ft-unavailable").textContent();
      assert(text.includes("No EP follow-through block is present"), "absent block reason");
      assert(text.includes("No state is inferred"), "absent block refuses inference");
      assert.strictEqual(await page.locator("#lab-v1-artboard-ep").getAttribute("data-ep-status"), "ok", "board unaffected");
      assert.deepStrictEqual(errors, []);
      await page.close();
    }

    // ---- scenario 3: epBoard absent entirely ----------------------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null });
      const ft = page.locator("#lab-v1-artboard-ep-ft");
      await ft.waitFor({ state: "visible" });
      assert.strictEqual(await ft.getAttribute("data-ft-status"), "source_unavailable");
      assert.strictEqual(await page.locator("#lab-v1-artboard-ep").getAttribute("data-ep-status"), "source_unavailable", "board also unavailable");
      assert.deepStrictEqual(errors, []);
      await page.close();
    }

    // ---- scenario 4: 1280 width renders cleanly -------------------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null, epBoard: OK_BOARD }, 1280);
      const ft = page.locator("#lab-v1-artboard-ep-ft");
      await ft.waitFor({ state: "visible" });
      assert.strictEqual(await ft.getAttribute("data-ft-shown"), String(FT.counts.episodes));
      assert.strictEqual(await ft.getAttribute("data-ft-path-steps") !== "0", true, "a path is selected at 1280");
      assert.deepStrictEqual(errors, []);
      await page.close();
    }

    console.log("S-56 follow-through DOM fixtures: PASS (populated, absent-block, absent-board, 1280)");
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message, stack: e.stack }, null, 2)); process.exitCode = 1; });
