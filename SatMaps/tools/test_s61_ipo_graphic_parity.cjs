"use strict";
/* S-61 IPO Lab graphic parity — independent fixtures.
 *
 * A) model fixtures (vm sandbox, no browser): the weekly-X / daily-Y map
 *    projection, the seven source-state partition, count reconciliation and the
 *    null partition. The seven states are the EXISTING ipo-descriptive-v1.0
 *    classifier output; this file re-derives the expected state from the two
 *    coordinates with a local copy of the frozen formula (independent oracle)
 *    and asserts the Lab never invents a state for an unknown key.
 * B) DOM fixtures (playwright, stub labwrap): four view tabs, the scatter with
 *    its seven tinted regions and computed counts, keyboard dot selection,
 *    tooltip, arrow-key movement, the null tray, the Scatter/List (cards)
 *    toggle, the stock-detail readouts (persistence / identifiers / momentum /
 *    gauge / listing age), the S-60 plan graphic (present when missing, absent
 *    when an admitted plan carries every input) and the IPO screener count
 *    reconciliation.
 *
 * No invented history: every synthetic bar is labeled fixture data in this
 * file only; missing rows state why and never print a value.
 *
 * Attribution-ID: attr-satmaps-s61-ipo-graphic-parity-20261004-sub01
 */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { chromium } = require(path.resolve(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"));
const source = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "lab.js"), "utf8");
const neededSource = fs.readFileSync(path.join(__dirname, "..", "ui", "js", "needed.js"), "utf8");
const styles = ["app.css", "lab.css", "newsprint_needed.css"].map(name => fs.readFileSync(path.join(__dirname, "..", "ui", "css", name), "utf8")).join("\n");

const sandbox = { window: {}, document: {} };
vm.runInNewContext(source, sandbox, { filename: "ui/js/lab.js" });
const { ipoMapPoint, ipoMapModel, ipoMapStates } = sandbox.window.SATMAPS_LAB;

/* ---- the frozen classifier, copied here as the independent oracle --------- */
function frozenState(daily, weekly) {
  if (typeof daily !== "number" || !Number.isFinite(daily) || typeof weekly !== "number" || !Number.isFinite(weekly)) return "unavailable";
  if (weekly < 0) return "below_weekly_average";
  const dailyBand = daily < -0.5 ? "below" : daily <= 1.0 ? "near" : "above";
  const weeklyBand = weekly <= 4.0 ? "within" : "above";
  return `${dailyBand}_daily_${weeklyBand}_weekly`;
}

const SEVEN = ["below_weekly_average", "below_daily_within_weekly", "near_daily_within_weekly", "above_daily_within_weekly", "below_daily_above_weekly", "near_daily_above_weekly", "above_daily_above_weekly"];
assert.deepStrictEqual(Array.from(ipoMapStates.map(s => s.key)), SEVEN, "the seven source-defined states, in classifier order");

/* ---- fixture bars (labeled synthetic closes; ascending dates) ------------- */
const bars = (n, start = "2026-01-01") => Array.from({ length: n }, (_, i) => {
  const date = new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10);
  const close = 100 + i * 0.5;
  return { date, o: close - 0.5, h: close + 1, l: close - 1, c: close };
});
const mapRow = (symbol, daily, weekly, options = {}) => {
  const history = options.history || bars(130);
  return {
    symbol,
    origin: options.origin || "mainboard",
    listed: options.listed || "2026-01-01",
    identityState: options.identityState || "provisional",
    stage: "Unavailable",
    pattern: null,
    positionMap: daily === null && weekly === null
      ? { definitionVersion: "ipo-descriptive-v1.0", history: options.history || [], historyTotalBars: (options.history || []).length, daily: { distanceAtr: null, reason: options.reason || "no dated daily bars" }, weekly: { distanceAtr: null, reason: options.reason || "no dated weekly bars" }, state: "unavailable" }
      : {
        definitionVersion: "ipo-descriptive-v1.0",
        history, historyTotalBars: history.length,
        daily: { ema21: 150, atr14: 4, distanceAtr: daily, distanceAtrExact: daily, bars: history.length, reason: null },
        weekly: { sma10: 150, atr14: 5, distanceAtr: weekly, distanceAtrExact: weekly, completedBars: 20, totalBars: 21, reason: null },
        state: frozenState(daily, weekly),
      },
    episodes: [], latestEpisode: null, lifecycleState: "unavailable",
    lifecycleReason: "fixture lineage unavailable", candidateAgeBucket: "unknown",
    lifecycleDisposition: "unavailable",
    plan: { status: "unavailable", reason: "No admissible IPO engine plan is present in this source." },
  };
};
const FIXTURE_ROWS = [
  mapRow("BWA", -0.2, -1.5, { identityState: "verified" }),   // below_weekly_average (the one verified identity)
  mapRow("BDB", -1.0, 1.0, { history: bars(3) }),             // below_daily_within_weekly (short history)
  mapRow("NDA", 0.5, 2.0),                                    // near_daily_within_weekly
  mapRow("ADB", 1.5, 3.5),                                    // above_daily_within_weekly
  mapRow("BST", -0.7, 4.5),                                   // below_daily_above_weekly
  mapRow("NST", 1.0, 6.0),                                    // near_daily_above_weekly (daily boundary 1.0 -> near)
  mapRow("ABO", 2.2, 5.5),                                    // above_daily_above_weekly
  mapRow("BND", -0.5, 0.0),                                   // near daily at -0.5, weekly at 0 (both inclusive)
  mapRow("BND2", 1.0001, 4.0),                                // above daily, weekly at 4 (inclusive -> within)
  mapRow("NUL", null, null, { reason: "listing date unparsed; no dated bars" }), // not on the map
];
const EXPECTED_COUNTS = { below_weekly_average: 1, below_daily_within_weekly: 1, near_daily_within_weekly: 2, above_daily_within_weekly: 2, below_daily_above_weekly: 1, near_daily_above_weekly: 1, above_daily_above_weekly: 1 };

/* ---- A) model fixtures ----------------------------------------------------- */
const points = FIXTURE_ROWS.map(ipoMapPoint);
points.forEach((point, index) => {
  const row = FIXTURE_ROWS[index];
  const expectedState = frozenState(point.daily, point.weekly);
  assert.strictEqual(expectedState, row.positionMap.state, `${row.symbol}: fixture state matches the frozen classifier oracle`);
  if (point.plotted) {
    assert.strictEqual(point.state.key, row.positionMap.state, `${row.symbol}: the Lab reads the row's own state, never a new one`);
    assert.strictEqual(point.daily, row.positionMap.daily.distanceAtrExact, `${row.symbol}: X-side value is the exact daily distance`);
    assert.strictEqual(point.weekly, row.positionMap.weekly.distanceAtrExact, `${row.symbol}: Y-side value is the exact weekly distance`);
  }
});
assert.strictEqual(points.find(p => p.row.symbol === "NUL").plotted, false, "a row without both measures is never plotted");
assert.strictEqual(points.find(p => p.row.symbol === "BDB").plotted, true, "a short history still plots when both measures exist");
const unknownState = ipoMapPoint({ symbol: "UNK", positionMap: { daily: { distanceAtrExact: 0.1 }, weekly: { distanceAtrExact: 0.1 }, state: "made_up_state" } });
assert.strictEqual(unknownState.state, null, "an unknown state key stays unknown (no invented state)");
assert.strictEqual(unknownState.plotted, false, "an unknown state key is never plotted");

const model = ipoMapModel(FIXTURE_ROWS);
assert.deepStrictEqual(JSON.parse(JSON.stringify(model.counts)), EXPECTED_COUNTS, "state partition counts");
const sum = Object.values(model.counts).reduce((a, b) => a + b, 0);
assert.strictEqual(sum, model.plotted, "state counts sum to the plotted count");
assert.strictEqual(model.plotted + model.notPlotted, FIXTURE_ROWS.length, "plotted + not-plotted equals the cohort");
assert.strictEqual(model.plotted, 9);
assert.strictEqual(model.notPlotted, 1);
assert.strictEqual(model.counts.near_daily_within_weekly, 2, "boundary rows: daily -0.5 and weekly 0 count as near / within");

/* ---- B) DOM fixtures ------------------------------------------------------- */
const payload = {
  lab: null,
  ipoRadar: {
    session: "2026-10-01",
    windowSessions: 15,
    lifecycleDefinition: { id: "ipo-descriptive-v1.0", researchOnly: true },
    cohort: FIXTURE_ROWS,
  },
  ipoIdentity: { sourceAsOf: "2026-09-21", sourceFile: "fixture.csv", ingestedAt: "2026-09-27T14:38:23", stale: true },
};

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    const errors = [];
    page.on("pageerror", error => errors.push(String(error)));
    page.on("console", message => { if (["error", "warning"].includes(message.type())) errors.push(`${message.type()}: ${message.text()}`); });
    await page.setContent("<main id=\"labwrap\"></main>");
    await page.addStyleTag({ content: styles });
    await page.evaluate((input) => { window.DATA = input; }, payload);
    await page.addScriptTag({ content: neededSource });
    await page.addScriptTag({ content: source });
    await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
    const panel = page.locator("#lab-v1-artboard-ipo");

    // ── four view tabs (preview 22a–22d) ─────────────────────────────────────
    const tabState = await panel.evaluate(node => ({
      tabs: [...node.querySelectorAll("[role=tab]")].map(tab => ({ id: tab.id, selected: tab.getAttribute("aria-selected"), controls: tab.getAttribute("aria-controls") })),
      visible: [...node.querySelectorAll(".lab-ipo-page")].map(page => ({ id: page.id, hidden: page.hidden })),
      active: node.dataset.ipoActiveTab,
    }));
    assert.deepStrictEqual(tabState.tabs.map(t => t.id), ["lab-ipo-tab-overview", "lab-ipo-tab-map", "lab-ipo-tab-detail", "lab-ipo-tab-screener"], "four numbered view tabs");
    assert.deepStrictEqual(tabState.tabs.map(t => t.selected), ["true", "false", "false", "false"], "Overview is the default view (preview 22a)");
    assert.deepStrictEqual(tabState.visible, [
      { id: "lab-ipo-overview", hidden: false },
      { id: "lab-ipo-map", hidden: true },
      { id: "lab-ipo-detail", hidden: true },
      { id: "lab-ipo-screener", hidden: true },
    ], "exactly one panel is shown at a time");
    assert.strictEqual(tabState.active, "overview");
    // keyboard: ArrowRight moves selection to the next tab
    await page.locator("#lab-ipo-tab-overview").focus();
    await page.keyboard.press("ArrowRight");
    assert.strictEqual(await page.evaluate(() => document.activeElement.id), "lab-ipo-tab-map", "arrow keys move between tabs");
    assert.strictEqual(await panel.evaluate(node => node.dataset.ipoActiveTab), "map");
    await page.locator("#lab-ipo-tab-overview").click();

    // ── overview: computed ladder, state bars, board ─────────────────────────
    const overview = await panel.evaluate(node => ({
      ladder: [...node.querySelectorAll(".lab-ipo-overview .lad")].map(cell => `${cell.querySelector(".nm").textContent}=${cell.querySelector(".ct").textContent}`),
      subline: [...node.querySelectorAll(".lab-ipo-overview .lad .sub")].map(cell => cell.textContent),
      bars: [...node.querySelectorAll(".lab-ipo-ov-row")].map(row => `${row.children[0].textContent}=${row.children[2].textContent}`),
      cards: node.querySelectorAll(".lab-ipo-event-card").length,
      groups: [...node.querySelectorAll(".lab-ipo-board .qg-h")].map(heading => heading.textContent),
      caption: node.querySelector(".lab-ipo-board-caption").textContent,
      banner: node.querySelector(".lab-ipo-banner").textContent,
      datasets: {
        plotted: node.dataset.ipoMapPlotted, notPlotted: node.dataset.ipoMapNotPlotted, tray: node.dataset.ipoTrayCount,
        near: node.getAttribute("data-ipo-state-near-daily-within-weekly"),
        belowWeekly: node.getAttribute("data-ipo-state-below-weekly-average"),
      },
    }));
    assert.deepStrictEqual(overview.ladder, ["Saved cohort=10", "On the map=9", "Not on the map=1", "Discovery window=15"], "ladder counts are computed from the rows");
    assert(overview.subline[0] === "9 identities are provisional", overview.subline[0]);
    assert(overview.bars.includes("Near daily avg=2") && overview.bars.includes("Below weekly avg=1"), JSON.stringify(overview.bars));
    assert.strictEqual(overview.cards, 10, "the board lists every filtered name (mapped by state, the rest under Not on this map)");
    assert.strictEqual(overview.groups.length, 8, "seven state groups plus the not-on-map group");
    assert.strictEqual(overview.datasets.plotted, "9");
    assert.strictEqual(overview.datasets.notPlotted, "1");
    assert.strictEqual(overview.datasets.tray, "1");
    assert.strictEqual(overview.datasets.near, "2");
    assert.strictEqual(overview.datasets.belowWeekly, "1");
    assert(overview.banner.includes("The saved listing source is stale.") && overview.banner.includes("9 of 10 stock identities are provisional."), overview.banner);
    assert(overview.caption.includes("9 stocks mapped; 1 not evaluated because one or both measures are missing."), overview.caption);

    // ── position map: regions, dots, tray, toggle ────────────────────────────
    await page.locator("#lab-ipo-tab-map").click();
    const mapState = await panel.evaluate(node => {
      const regions = [...node.querySelectorAll(".lab-ipo-plot .lab-ipo-region")];
      const dots = [...node.querySelectorAll(".lab-ipo-scatter circle.lab-ipo-dot")];
      return {
        regionRects: regions.length,
        regionTitles: regions.map(rect => rect.parentElement.querySelector("title").textContent),
        dots: dots.length,
        dotSymbols: dots.map(dot => dot.getAttribute("data-symbol")).sort(),
        readout: node.querySelector(".lab-ipo-point-readout").textContent,
        trayBig: node.querySelector(".lab-ipo-tray-big").textContent,
        trayText: node.querySelector(".lab-ipo-tray").textContent,
        split: [...node.querySelectorAll(".lab-ipo-tray-split i")].map(cell => cell.style.width),
        stateRows: [...node.querySelectorAll(".lab-ipo-rail .lab-ipo-state")].map(row => `${row.querySelector("b").textContent}`),
        railNote: node.querySelector(".lab-ipo-rail-note").textContent,
        summary: node.querySelector(".lab-ipo-map-table summary").textContent,
        tableRows: node.querySelectorAll(".lab-ipo-map-table tbody tr").length,
        scatterHidden: node.querySelector(".lab-ipo-scatter-wrap").hidden,
        listHidden: node.querySelector(".lab-ipo-map-list").hidden,
      };
    });
    assert.strictEqual(mapState.regionRects, 7, "seven tinted state regions");
    // Accept BOTH grammatical forms. The product was repaired (F16) to say
    // "1 stock" / "2 stocks" instead of the old unconditional "1 stocks";
    // this assertion pinned the buggy plural and so failed the correct output.
    assert(mapState.regionTitles.every(title => / · \d+ stocks?$/.test(title)), JSON.stringify(mapState.regionTitles));
    // and the singular must actually be used where the count is 1
    assert(mapState.regionTitles.some(title => / · 1 stock$/.test(title)),
      "a single-name region must read '1 stock', not '1 stocks'");
    assert.strictEqual(mapState.dots, 9, "one dot per plotted name");
    assert.deepStrictEqual(mapState.dotSymbols, ["ABO", "ADB", "BDB", "BND", "BND2", "BST", "BWA", "NDA", "NST"]);
    assert.strictEqual(mapState.trayBig, "1");
    assert(mapState.trayText.includes("1 name has no daily or weekly measure. They have no position, so no dot."), mapState.trayText);
    assert(mapState.trayText.includes("NOT EVALUATED"));
    assert.strictEqual(mapState.split[0], "90%", "the measured share is computed from the cohort (9 of 10)");
    assert.strictEqual(mapState.split.length, 2, "measured + not-measured split");
    assert.deepStrictEqual(mapState.stateRows, ["1", "1", "2", "2", "1", "1", "1"], "rail counts follow the partition");
    assert(mapState.railNote.includes("Not on this map · 1"), mapState.railNote);
    assert.strictEqual(mapState.summary, "Read all 9 map values");
    assert.strictEqual(mapState.tableRows, 10, "the table lists every filtered name");
    assert.strictEqual(mapState.scatterHidden, false);
    assert.strictEqual(mapState.listHidden, true);

    // Scatter/List (cards) toggle
    await page.locator("#lab-ipo-view-list").click();
    const listState = await panel.evaluate(node => ({
      cards: node.querySelectorAll(".lab-ipo-list-card").length,
      scatterHidden: node.querySelector(".lab-ipo-scatter-wrap").hidden,
      listHidden: node.querySelector(".lab-ipo-map-list").hidden,
      pressed: [node.querySelector("#lab-ipo-view-scatter").getAttribute("aria-pressed"), node.querySelector("#lab-ipo-view-list").getAttribute("aria-pressed")],
    }));
    assert.strictEqual(listState.cards, 9, "the accessible list shows one card per mapped name");
    assert.strictEqual(listState.scatterHidden, true);
    assert.strictEqual(listState.listHidden, false);
    assert.deepStrictEqual(listState.pressed, ["false", "true"]);
    await page.locator("#lab-ipo-view-scatter").click();

    // keyboard dot selection + tooltip + arrow movement
    const dotABO = page.locator(".lab-ipo-scatter circle.lab-ipo-dot[data-symbol=ABO]");
    await dotABO.focus();
    let tipState = await panel.evaluate(node => ({ hidden: node.querySelector(".lab-ipo-tip").hidden, text: node.querySelector(".lab-ipo-tip").textContent, readout: node.querySelector(".lab-ipo-point-readout").textContent, pressed: node.querySelector(".lab-ipo-scatter circle[aria-pressed=true]")?.getAttribute("data-symbol") }));
    assert.strictEqual(tipState.hidden, false, "focus shows the tooltip");
    assert(tipState.text.includes("ABO") && tipState.text.includes("Weekly +5.500 ATR") && tipState.text.includes("Daily +2.200 ATR"), tipState.text);
    assert(tipState.readout.startsWith("ABO: daily 2.200 ATR"), tipState.readout);
    assert.strictEqual(tipState.pressed, "ABO");
    await page.keyboard.press("ArrowDown");
    const moved = await page.evaluate(() => document.activeElement.getAttribute("data-symbol"));
    assert.notStrictEqual(moved, "ABO", "arrow keys move focus to another dot");
    await page.keyboard.press("Escape");
    assert.strictEqual(await panel.evaluate(node => node.querySelector(".lab-ipo-tip").hidden), true, "Escape hides the tooltip");
    await dotABO.focus();
    await page.keyboard.press("Enter");
    assert.strictEqual(await panel.locator(".lab-ipo-detail-body h3").textContent(), "ABO", "Enter selects the name for the detail");
    assert.strictEqual(await dotABO.getAttribute("aria-pressed"), "true");

    // ── stock detail: readouts, honesty, S-60 plan graphic ───────────────────
    await page.locator("#lab-ipo-tab-detail").click();
    const detail = await panel.evaluate(node => {
      const body = node.querySelector(".lab-ipo-detail-body");
      const persistCells = [...body.querySelectorAll(".lab-ipo-persist-cell")];
      const persistLabels = [...body.querySelectorAll(".lab-ipo-persist-l span")].map(span => span.textContent);
      const clockLabels = [...body.querySelectorAll(".lab-ipo-mclock text")].map(text => text.textContent);
      const gaugeTexts = [...body.querySelectorAll(".lab-ipo-gauge text")].map(text => text.textContent);
      return {
        persistenceCells: persistCells.length,
        persistenceClasses: persistCells.map(cell => cell.className),
        persistenceLabels: persistLabels,
        persistenceCap: [...body.querySelectorAll(".lab-ipo-ro-cap")].map(cap => cap.textContent),
        glyphs: [...body.querySelectorAll(".lab-ipo-idg")].map(glyph => ({ g: glyph.querySelector(".lab-ipo-idg-g").textContent, u: glyph.querySelector(".lab-ipo-idg-u").textContent, need: glyph.classList.contains("need") })),
        clockLabels,
        gaugeTexts,
        ageCap: [...body.querySelectorAll(".lab-ipo-agebar .lab-ipo-ro-cap")].map(cap => cap.textContent),
        ageWinWidth: body.querySelector(".lab-ipo-age-win")?.style.width,
        planGraphic: (() => {
          const graphic = body.querySelector(".sm-needed");
          if (!graphic) return null;
          return {
            title: graphic.querySelector(".sm-needed-name").textContent,
            count: graphic.querySelector(".sm-needed-count").textContent,
            rows: [...graphic.querySelectorAll(".sm-needed-list li")].map(li => li.textContent),
            footer: graphic.querySelector(".sm-needed-foot .sm-stamp").textContent,
            stamp: graphic.querySelector(".sm-needed-stamp").textContent,
          };
        })(),
        weeklyContext: node.querySelector(".lab-ipo-weekly").textContent,
      };
    });
    assert.strictEqual(detail.persistenceCells, 5, "five-day persistence strip");
    assert(detail.persistenceClasses.every(cls => /up1|up2|up3|dn1|dn2|dn3|flat/.test(cls)), JSON.stringify(detail.persistenceClasses));
    assert.strictEqual(detail.persistenceLabels.length, 5);
    assert(detail.persistenceCap.some(cap => cap.includes("5 up · 0 down · 0 flat of 5 · close vs prior close (oldest → today)")), JSON.stringify(detail.persistenceCap));
    assert.deepStrictEqual(detail.glyphs.map(g => g.g), ["IPO", "E ?", "thin ?"], "identifier glyphs: cohort present, earnings and liquidity named as needs");
    assert(detail.glyphs[0].u.includes("listed 2026-01-01"));
    assert(detail.glyphs[1].need && detail.glyphs[1].u === "needs: dated primary filing");
    assert(detail.glyphs[2].need && detail.glyphs[2].u === "needs: traded-value history");
    // momentum: c7/c21/c63/c126 recomputed independently from the fixture closes (130 bars)
    const closes = bars(130).map(bar => bar.c);
    const expectedClock = (sessions) => (((closes[129] - closes[129 - sessions]) / 4).toFixed(1));
    assert(detail.clockLabels.includes(`c7 +${expectedClock(7)}`), JSON.stringify(detail.clockLabels));
    assert(detail.clockLabels.includes(`c21 +${expectedClock(21)}`));
    assert(detail.clockLabels.includes(`c63 +${expectedClock(63)}`));
    assert(detail.clockLabels.includes(`c126 +${expectedClock(126)}`));
    assert(detail.persistenceCap.some(cap => cap.includes("All four clocks are computed from the 130 saved closes in the chart window.")), JSON.stringify(detail.persistenceCap));
    assert(detail.gaugeTexts.includes("DAILY · from 21-day average") && detail.gaugeTexts.includes("WEEKLY · from 10-week average"));
    assert(detail.gaugeTexts.includes("+2.200 ATR") && detail.gaugeTexts.includes("+5.500 ATR"), JSON.stringify(detail.gaugeTexts));
    assert(detail.ageCap.some(cap => cap.includes("130 saved daily bars since listing on 2026-01-01 · 70 past the 60-session window · the chart shows the last 130.")), JSON.stringify(detail.ageCap));
    assert(detail.ageWinWidth === "30%", "60/200 track share");
    assert(detail.planGraphic, "the plan-unavailable graphic renders while the plan is missing");
    assert.strictEqual(detail.planGraphic.title, "Plan unavailable");
    assert.strictEqual(detail.planGraphic.count, "1 of 4 present");
    assert(detail.planGraphic.rows.some(row => row.includes("Saved daily prices") && row.includes("present")), JSON.stringify(detail.planGraphic.rows));
    assert(detail.planGraphic.rows.some(row => row.includes("Admitted engine plan") && row.includes("needs: admitted engine plan")));
    assert.strictEqual(detail.planGraphic.footer, "NOT EVALUATED");
    assert.strictEqual(detail.planGraphic.stamp, "PLACEHOLDER · NO VALUES");
    assert(detail.weeklyContext.includes("10-week simple average") && detail.weeklyContext.includes("₹150.00"), detail.weeklyContext);
    assert(detail.weeklyContext.includes("Setup history unknown") && detail.weeklyContext.includes("Unknown does not mean no base."), "setup-history graphic for an unavailable lifecycle");

    // short history: nothing is invented
    await page.locator("#lab-ipo-tab-map").click();
    await page.locator(".lab-ipo-map-table").evaluate(node => { node.open = true; });
    await page.locator("#lab-ipo-query").fill("BDB");
    await page.locator(".lab-ipo-map-table tbody .lab-ipo-select").filter({ hasText: "BDB" }).click();
    const shortRow = await panel.evaluate(node => {
      const body = node.querySelector(".lab-ipo-detail-body");
      return {
        persistence: body.querySelector(".lab-ipo-persist-cell") ? "strip" : [...body.querySelectorAll(".lab-unk")].map(item => item.textContent).join(" | "),
        clockText: [...body.querySelectorAll(".lab-ipo-mclock text")].map(text => text.textContent),
        ageCap: [...body.querySelectorAll(".lab-ipo-agebar .lab-ipo-ro-cap")].map(cap => cap.textContent),
      };
    });
    assert(shortRow.persistence.includes("The persistence strip needs 6 saved closes; this row holds 3."), shortRow.persistence);
    assert(shortRow.clockText.filter(text => / needed$/.test(text)).length === 4, JSON.stringify(shortRow.clockText));
    assert(shortRow.ageCap.some(cap => cap.includes("3 saved daily bars since listing")), JSON.stringify(shortRow.ageCap));
    await page.locator("#lab-ipo-query").fill("");

    // ── screener: count reconciliation + data-needed ─────────────────────────
    await page.locator("#lab-ipo-tab-screener").click();
    const screener = await panel.evaluate(node => ({
      count: node.querySelector(".lab-ipo-screen-summary b").textContent,
      mapped: node.querySelector(".lab-ipo-screen-summary .sub").textContent,
      notEvaluated: [...node.querySelectorAll(".lab-ipo-screen-summary b")][1].textContent,
      rows: [...node.querySelectorAll(".lab-ipo-screen-table tbody tr")].map(row => row.children[0].textContent),
      needed: (() => { const graphic = node.querySelector(".lab-ipo-screen-needed .sm-needed"); return graphic ? { title: graphic.querySelector(".sm-needed-name").textContent, count: graphic.querySelector(".sm-needed-count").textContent, footer: graphic.querySelector(".sm-needed-foot .sm-stamp").textContent } : null; })(),
    }));
    assert.strictEqual(screener.count, "2 matches", "default near/within filter equals the near_daily_within_weekly state count");
    assert.strictEqual(screener.mapped, "Matches in 9 stocks with both price measures.");
    assert.strictEqual(screener.notEvaluated, "1 not evaluated");
    assert.deepStrictEqual(screener.rows, ["BND", "NDA"]);
    assert(screener.needed && screener.needed.title === "1 name not evaluated", JSON.stringify(screener.needed));
    assert.strictEqual(screener.needed.count, "1 of 3 present");
    assert.strictEqual(screener.needed.footer, "1 not evaluated");
    await page.locator("#lab-ipo-screen-band").selectOption("all");
    await page.locator("#lab-ipo-screen-weekly").uncheck();
    assert.strictEqual(await panel.locator(".lab-ipo-screen-summary b").first().textContent(), "9 matches", "all positions with the weekly rule off");
    await page.locator("#lab-ipo-screen-symbol").fill("bnd2");
    assert.strictEqual(await panel.locator(".lab-ipo-screen-summary b").first().textContent(), "1 match", "case-insensitive symbol search");
    await page.locator("#lab-ipo-screen-reset").click();
    assert.strictEqual(await panel.locator(".lab-ipo-screen-summary b").first().textContent(), "2 matches", "reset restores the default filters");
    // Map → activates the map tab and selects the dot
    await page.locator(".lab-ipo-screen-table tbody tr").filter({ hasText: "NDA" }).locator(".lab-ipo-screen-map").click();
    assert.strictEqual(await panel.evaluate(node => node.dataset.ipoActiveTab), "map");
    assert.strictEqual(await page.locator(".lab-ipo-scatter circle.lab-ipo-dot[data-symbol=NDA]").getAttribute("aria-pressed"), "true");

    // ── the plan graphic is ABSENT when an admitted plan carries every input ─
    const admitted = JSON.parse(JSON.stringify(payload));
    admitted.ipoRadar.cohort[0].plan = { status: "admitted", entry: 100, stop: 90, target: 120, sizing: 50 };
    admitted.ipoRadar.cohort[0].lifecycleDisposition = "episode_evaluated";
    await page.evaluate((input) => { window.DATA = input; }, admitted);
    await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
    await page.locator("#lab-ipo-tab-detail").click();
    const admittedState = await panel.evaluate(node => ({
      symbol: node.querySelector(".lab-ipo-detail-body h3").textContent,
      planGraphic: !!node.querySelector(".lab-ipo-detail-body .sm-needed"),
      setupGraphic: !!node.querySelector(".lab-ipo-weekly .sm-needed"),
    }));
    assert.strictEqual(admittedState.symbol, "BWA", "the admitted fixture row (the verified identity) is selected first");
    assert.strictEqual(admittedState.planGraphic, false, "no plan graphic when every plan input is present");
    assert.strictEqual(admittedState.setupGraphic, false, "no setup-history graphic when the lifecycle was evaluated");

    assert.deepStrictEqual(errors, [], "renderer reports no browser errors or warnings");
    console.log("S-61 IPO Lab graphic parity: model + DOM fixtures PASS (tabs, scatter, tray, toggle, readouts, plan graphic, screener reconciliation)");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
