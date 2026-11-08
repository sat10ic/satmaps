"use strict";
/* S-61 cold desktop review of the ACTUAL staged artifact, paired with the
 * reference artboard design/previews/newsprint_ipo_lab.html.
 *
 * Independent reconciliation on the artifact's OWN payload:
 *   - every row's seven-state classification is recomputed from its two exact
 *     coordinates with the frozen ipo-descriptive-v1.0 formula and must equal
 *     the payload state (the classifier is unchanged);
 *   - ladder / region / rail / tray / board counts must equal the recomputed
 *     partition (including the not-on-the-map count — the preview's 134 — as a
 *     COMPUTED value, never a constant);
 *   - the inspection order (rank projection) is recomputed and compared with
 *     the rendered table order;
 *   - plan projection: every row's plan block is still unavailable and the
 *     detail renders the S-60 plan graphic from those flags ("1 of 4 present").
 * True-viewport screenshots at 1600x1000 (+1280x800) for the scatter including
 * keyboard dot selection + tooltip, the null tray and the Cards (List) toggle,
 * plus paired same-viewport product/reference overview/map/detail/screener
 * captures. Readability floor + copy scan. Report + shots -> views/audit/s61/.
 *
 * Usage: node tools/s61_cold_review.cjs <artifact.html>
 * Attribution-ID: attr-satmaps-s61-ipo-graphic-parity-20261004-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s61");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s61_ipo_graphic_parity_20261004_hermes_sub01.html");
const reference = path.join(REPO, "design", "previews", "newsprint_ipo_lab.html");
const report = { artifact: path.basename(artifact), checks: [], failures: [], shots: [], consoleErrors: [], pageErrors: [], remoteRequests: [], readability: null, counts: null };
const check = (name, ok, detail) => { report.checks.push({ name, ok, detail: detail === undefined ? null : detail }); if (!ok) report.failures.push(name + (detail ? " :: " + detail : "")); };

/* ---- payload reader (single-line const DATA = window.DATA = {...};) -------- */
function payload(file) {
  const text = fs.readFileSync(file, "utf8");
  const start = text.indexOf("{", text.indexOf("const DATA = window.DATA = "));
  let depth = 0, instr = false, esc = false, end = -1;
  for (let i = start; i < text.length; i++) {
    const ch = text[i];
    if (instr) { if (esc) esc = false; else if (ch === "\\") esc = true; else if (ch === '"') instr = false; }
    else if (ch === '"') instr = true;
    else if (ch === "{") depth += 1;
    else if (ch === "}") { depth -= 1; if (depth === 0) { end = i + 1; break; } }
  }
  return JSON.parse(text.slice(start, end));
}

const SEVEN = ["below_weekly_average", "below_daily_within_weekly", "near_daily_within_weekly", "above_daily_within_weekly", "below_daily_above_weekly", "near_daily_above_weekly", "above_daily_above_weekly"];
function frozenState(daily, weekly) {
  if (typeof daily !== "number" || !Number.isFinite(daily) || typeof weekly !== "number" || !Number.isFinite(weekly)) return "unavailable";
  if (weekly < 0) return "below_weekly_average";
  const dailyBand = daily < -0.5 ? "below" : daily <= 1.0 ? "near" : "above";
  const weeklyBand = weekly <= 4.0 ? "within" : "above";
  return `${dailyBand}_daily_${weeklyBand}_weekly`;
}

const data = payload(artifact);
const rows = (data.ipoRadar && data.ipoRadar.cohort) || [];
const number = (x) => typeof x === "number" && Number.isFinite(x);
const pointOf = (row) => {
  const p = row.positionMap || {}, d = p.daily || {}, w = p.weekly || {};
  const daily = number(d.distanceAtrExact) ? d.distanceAtrExact : (number(d.distanceAtr) ? d.distanceAtr : null);
  const weekly = number(w.distanceAtrExact) ? w.distanceAtrExact : (number(w.distanceAtr) ? w.distanceAtr : null);
  return { daily, weekly, state: p.state, plotted: SEVEN.includes(p.state) && daily !== null && weekly !== null };
};

/* ---- independent recomputation on the payload ------------------------------ */
const computed = { counts: Object.fromEntries(SEVEN.map((key) => [key, 0])), plotted: 0, notPlotted: 0, provisional: 0, plansUnavailable: 0, classifierMismatches: [] };
const points = rows.map(pointOf);
points.forEach((point, index) => {
  const row = rows[index];
  const expected = frozenState(point.daily, point.weekly);
  if (expected !== (point.state || "unavailable")) computed.classifierMismatches.push(`${row.symbol}: payload ${point.state} vs recomputed ${expected}`);
  if (point.plotted) { computed.counts[point.state] += 1; computed.plotted += 1; } else computed.notPlotted += 1;
  if (row.identityState !== "verified") computed.provisional += 1;
  if (!row.plan || row.plan.status === "unavailable") computed.plansUnavailable += 1;
});
const computedSum = Object.values(computed.counts).reduce((a, b) => a + b, 0);
report.counts = computed;

/* the inspection order (buildIpoLabModel sort: availability, history, identity, symbol) */
const mapAvailable = (row, period) => number(row.positionMap && row.positionMap[period] && row.positionMap[period].distanceAtr);
const sortedRows = rows.slice().sort((a, b) => {
  const mapDelta = Number(mapAvailable(b, "daily")) + Number(mapAvailable(b, "weekly")) - Number(mapAvailable(a, "daily")) - Number(mapAvailable(a, "weekly"));
  if (mapDelta) return mapDelta;
  const historyA = a.positionMap && Array.isArray(a.positionMap.history) ? a.positionMap.history.length : 0;
  const historyB = b.positionMap && Array.isArray(b.positionMap.history) ? b.positionMap.history.length : 0;
  if (historyA !== historyB) return historyB - historyA;
  const identityA = a.identityState === "verified" ? 1 : 0;
  const identityB = b.identityState === "verified" ? 1 : 0;
  if (identityA !== identityB) return identityB - identityA;
  return String(a.symbol || "").localeCompare(String(b.symbol || ""));
});
const expectedOrder = sortedRows.map((row) => String(row.symbol));

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });

  const openProduct = async (width, height) => {
    const page = await browser.newPage({ viewport: { width, height } });
    page.setDefaultTimeout(30000);
    page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(`[${width}] ` + m.text().slice(0, 200)); });
    page.on("pageerror", (e) => report.pageErrors.push(`[${width}] ` + String(e).slice(0, 200)));
    page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 120000 });
    const more = page.locator("#nav-more");
    if (await more.count()) await more.click();
    await page.locator('[data-screen="lab"]').click();
    await page.locator("#lab-v1-artboard-ipo").waitFor({ state: "visible" });
    return page;
  };
  const shot = async (page, name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };
  const scrollTo = async (page, selector) => { await page.locator(selector).first().scrollIntoViewIfNeeded(); await page.waitForTimeout(250); };

  try {
    /* ═══ 1600 product pass ═══════════════════════════════════════════════ */
    const page = await openProduct(1600, 1000);
    const panel = page.locator("#lab-v1-artboard-ipo");

    // counts reconciliation against the recomputed partition
    const datasets = await panel.evaluate((node) => ({
      total: node.dataset.selectedCohortCount,
      plotted: node.dataset.ipoMapPlotted,
      notPlotted: node.dataset.ipoMapNotPlotted,
      tray: node.dataset.ipoTrayCount,
      states: Object.fromEntries(["below-weekly-average", "below-daily-within-weekly", "near-daily-within-weekly", "above-daily-within-weekly", "below-daily-above-weekly", "near-daily-above-weekly", "above-daily-above-weekly"].map((key) => [key.replace(/-/g, "_"), node.getAttribute("data-ipo-state-" + key)])),
      banner: node.querySelector(".lab-ipo-banner").textContent,
    }));
    check("classifier recomputation matches every payload state", computed.classifierMismatches.length === 0, computed.classifierMismatches.slice(0, 3).join(" | "));
    check("cohort partition reconciles: plotted + not-plotted == cohort", computed.plotted + computed.notPlotted === rows.length && computedSum === computed.plotted, JSON.stringify({ plotted: computed.plotted, notPlotted: computed.notPlotted, rows: rows.length }));
    check("ladder counts equal the recomputed partition", Number(datasets.total) === rows.length && Number(datasets.plotted) === computed.plotted && Number(datasets.notPlotted) === computed.notPlotted, JSON.stringify(datasets));
    check("the tray count equals the not-on-the-map count (the preview's computed 134)", Number(datasets.tray) === computed.notPlotted, `${datasets.tray} vs ${computed.notPlotted}`);
    check("seven region datasets equal the recomputed state counts", SEVEN.every((key) => Number(datasets.states[key]) === computed.counts[key]), JSON.stringify(datasets.states));
    check("banner states the stale source + computed provisional count", datasets.banner.includes("The saved listing source is stale.") && datasets.banner.includes(computed.provisional === rows.length ? `All ${rows.length} stock identities are provisional.` : `${computed.provisional} of ${rows.length} stock identities are provisional.`), datasets.banner);
    check("plan projection unchanged: every row's plan is still unavailable", computed.plansUnavailable === rows.length, `${computed.plansUnavailable}/${rows.length}`);

    // overview: ladder + board + caption
    await scrollTo(page, ".lab-ipo-views");
    const overview = await panel.evaluate((node) => ({
      ladder: [...node.querySelectorAll(".lab-ipo-overview .lad")].map((cell) => `${cell.querySelector(".nm").textContent}=${cell.querySelector(".ct").textContent}`),
      bars: [...node.querySelectorAll(".lab-ipo-ov-row")].map((row) => Number(row.children[2].textContent)),
      cards: node.querySelectorAll(".lab-ipo-event-card").length,
      caption: node.querySelector(".lab-ipo-board-caption").textContent,
      boardGroups: [...node.querySelectorAll(".lab-ipo-board .qg-h")].map((heading) => heading.textContent),
    }));
    check("overview ladder shows the computed cohort/map/not-on-map counts", overview.ladder[0] === `Saved cohort=${rows.length}` && overview.ladder[1] === `On the map=${computed.plotted}` && overview.ladder[2] === `Not on the map=${computed.notPlotted}`, JSON.stringify(overview.ladder));
    check("overview state bars equal the recomputed partition", SEVEN.every((key, index) => overview.bars[index] === computed.counts[key]), JSON.stringify(overview.bars));
    check("board lists one card per cohort row", overview.cards === rows.length, String(overview.cards));
    check("board caption publishes the computed not-evaluated count", overview.caption.includes(`${computed.notPlotted} not evaluated`), overview.caption.slice(0, 200));
    await shot(page, "s61_product_overview_1600.png");

    // map: scatter, regions, tray, keyboard selection, list toggle
    await page.locator("#lab-ipo-tab-map").click();
    await scrollTo(page, ".lab-ipo-scatter-wrap");
    const mapState = await panel.evaluate((node) => ({
      regions: [...node.querySelectorAll(".lab-ipo-plot .lab-ipo-region")].map((rect) => rect.parentElement.querySelector("title").textContent),
      dots: node.querySelectorAll(".lab-ipo-scatter circle.lab-ipo-dot").length,
      railStates: [...node.querySelectorAll(".lab-ipo-rail .lab-ipo-state b")].map((b) => Number(b.textContent)),
      railNote: node.querySelector(".lab-ipo-rail-note h3").textContent,
      trayBig: node.querySelector(".lab-ipo-tray-big").textContent,
      trayText: node.querySelector(".lab-ipo-tray").textContent.replace(/\s+/g, " "),
      summary: node.querySelector(".lab-ipo-map-table summary").textContent,
      overflow: node.scrollWidth <= node.clientWidth + 1,
    }));
    check("scatter renders seven region labels with computed counts", mapState.regions.length === 7 && SEVEN.every((key, index) => { const n = computed.counts[key]; return mapState.regions[index] === `${["Below weekly average", "Below daily band", "Near daily average", "Above daily band", "Below daily band · weekly stretched", "Near daily average · weekly stretched", "Above both bands"][index]} · ${n} stock${n === 1 ? "" : "s"}`; }), JSON.stringify({ rendered: mapState.regions, computed: computed.counts }));
    check("scatter plots one dot per measured row", mapState.dots === computed.plotted, `${mapState.dots} vs ${computed.plotted}`);
    check("rail state list equals the recomputed partition", SEVEN.every((key, index) => mapState.railStates[index] === computed.counts[key]), JSON.stringify(mapState.railStates));
    check("rail not-on-map note carries the computed count", mapState.railNote === `Not on this map · ${computed.notPlotted}`, mapState.railNote);
    check("null tray count equals the not-on-the-map count", Number(mapState.trayBig) === computed.notPlotted, mapState.trayBig);
    check("null tray states the named reason + NOT EVALUATED", mapState.trayText.includes("no daily or weekly measure. They have no position, so no dot.") && mapState.trayText.includes("NOT EVALUATED"), mapState.trayText.slice(0, 220));
    check("map table summary publishes the computed measured count", mapState.summary === `Read all ${computed.plotted} map values`, mapState.summary);
    check("panel does not overflow horizontally at 1600", mapState.overflow);
    await shot(page, "s61_product_map_1600.png");

    // keyboard dot selection + tooltip
    const firstDot = page.locator(".lab-ipo-scatter circle.lab-ipo-dot").first();
    const firstSymbol = await firstDot.getAttribute("data-symbol");
    await firstDot.focus();
    const keyboardState = await panel.evaluate((node) => ({
      tipHidden: node.querySelector(".lab-ipo-tip").hidden,
      tipText: node.querySelector(".lab-ipo-tip").textContent.replace(/\s+/g, " "),
      readout: node.querySelector(".lab-ipo-point-readout").textContent,
      pressed: node.querySelector(".lab-ipo-scatter circle[aria-pressed=true]") ? node.querySelector(".lab-ipo-scatter circle[aria-pressed=true]").getAttribute("data-symbol") : null,
    }));
    check("keyboard: focusing a dot shows its tooltip", keyboardState.tipHidden === false && keyboardState.tipText.includes(firstSymbol), JSON.stringify(keyboardState));
    check("keyboard: the readout carries the exact coordinates", keyboardState.readout.startsWith(`${firstSymbol}: daily`), keyboardState.readout);
    check("keyboard: the focused dot is the pressed dot", keyboardState.pressed === firstSymbol, String(keyboardState.pressed));
    await page.keyboard.press("ArrowRight");
    const movedTo = await page.evaluate(() => document.activeElement.getAttribute("data-symbol"));
    check("keyboard: arrow keys move between dots", movedTo && movedTo !== firstSymbol, String(movedTo));
    await page.keyboard.press("Enter");
    const selectedAfterEnter = await panel.evaluate((node) => node.querySelector(".lab-ipo-detail-body h3").textContent);
    check("keyboard: Enter selects the name for the detail", selectedAfterEnter === movedTo, `${selectedAfterEnter} vs ${movedTo}`);
    await shot(page, "s61_product_map_keyboard_1600.png");

    // cards toggle
    await page.locator("#lab-ipo-view-list").click();
    await scrollTo(page, ".lab-ipo-map-list");
    const listState = await panel.evaluate((node) => ({
      cards: node.querySelectorAll(".lab-ipo-list-card").length,
      scatterHidden: node.querySelector(".lab-ipo-scatter-wrap").hidden,
      pressed: node.querySelector("#lab-ipo-view-list").getAttribute("aria-pressed"),
    }));
    check("cards toggle: the accessible list shows one card per measured row", listState.cards === computed.plotted && listState.scatterHidden === true && listState.pressed === "true", JSON.stringify(listState));
    await shot(page, "s61_product_map_list_1600.png");
    await page.locator("#lab-ipo-view-scatter").click();

    // detail: readouts + plan graphic + inspection order
    await page.locator("#lab-ipo-tab-detail").click();
    await scrollTo(page, ".lab-ipo-detail-body");
    const detail = await panel.evaluate((node) => {
      const body = node.querySelector(".lab-ipo-detail-body");
      const graphic = body.querySelector(".sm-needed");
      return {
        symbol: body.querySelector("h3").textContent,
        persistence: body.querySelectorAll(".lab-ipo-persist-cell").length,
        identifiers: [...body.querySelectorAll(".lab-ipo-idg")].map((glyph) => `${glyph.querySelector(".lab-ipo-idg-g").textContent}:${glyph.querySelector(".lab-ipo-idg-u").textContent}`),
        clocks: [...body.querySelectorAll(".lab-ipo-mclock text")].map((t) => t.textContent),
        momentumCap: [...body.querySelectorAll(".lab-ipo-ro-cap")].map((cap) => cap.textContent).find((text) => text.includes("saved closes")) || "",
        ageCap: [...body.querySelectorAll(".lab-ipo-agebar .lab-ipo-ro-cap")].map((cap) => cap.textContent).join(" "),
        gauge: [...body.querySelectorAll(".lab-ipo-gauge text")].map((t) => t.textContent),
        planTitle: graphic ? graphic.querySelector(".sm-needed-name").textContent : null,
        planCount: graphic ? graphic.querySelector(".sm-needed-count").textContent : null,
        planFooter: graphic ? graphic.querySelector(".sm-needed-foot .sm-stamp").textContent : null,
        weeklyContext: node.querySelector(".lab-ipo-weekly").textContent.replace(/\s+/g, " "),
      };
    });
    const detailRow = rows.find((row) => String(row.symbol) === detail.symbol);
    check("detail is the keyboard-selected name", !!detailRow, detail.symbol);
    if (detailRow) {
      const dailyBars = number(detailRow.positionMap.daily.bars) ? detailRow.positionMap.daily.bars : null;
      const shown = Array.isArray(detailRow.positionMap.history) ? detailRow.positionMap.history.length : 0;
      check("listing-age bar uses the row's own saved bar count (no invented history)", detail.ageCap.includes(`${dailyBars} saved daily bars since listing on ${detailRow.listed}`) && detail.ageCap.includes(`the chart shows the last ${shown}.`), detail.ageCap.slice(0, 200));
      const windowBars = shown;
      check("momentum glyph names the missing clock from the actual window", windowBars < 127 ? detail.momentumCap.includes(`c126 needs 127 saved closes`) && detail.momentumCap.includes(`${windowBars} saved closes`) : detail.clocks.includes("c126"), detail.momentumCap);
      check("momentum clocks are computed from the saved closes", detail.clocks.filter((text) => /^c\d+ [+−]/.test(text)).length >= 2, JSON.stringify(detail.clocks));
    }
    check("plan graphic renders from the row's flags (prices present, plan missing)", detail.planTitle === "Plan unavailable" && detail.planCount === "1 of 4 present" && detail.planFooter === "NOT EVALUATED", JSON.stringify(detail));
    check("identifier glyphs: cohort present, earnings/liquidity as named needs", detail.identifiers.some((g) => g.startsWith("IPO:")) && detail.identifiers.some((g) => g === "E ?:needs: dated primary filing") && detail.identifiers.some((g) => g === "thin ?:needs: traded-value history"), JSON.stringify(detail.identifiers));
    check("weekly context shows the row's own weekly values or its reason", /10-week simple average/.test(detail.weeklyContext), detail.weeklyContext.slice(0, 160));
    await shot(page, "s61_product_detail_1600.png");

    // inspection order (rank projection) vs the rendered table
    await page.locator("#lab-ipo-tab-map").click();
    await page.locator(".lab-ipo-map-table").evaluate((node) => { node.open = true; });
    const tableOrder = await panel.evaluate((node) => [...node.querySelectorAll(".lab-ipo-map-table tbody tr .lab-ipo-select")].map((button) => button.textContent));
    check("inspection order (rank projection) unchanged", JSON.stringify(tableOrder) === JSON.stringify(expectedOrder), `first mismatch: ${tableOrder.find((symbol, index) => symbol !== expectedOrder[index])}`);

    // screener
    await page.locator("#lab-ipo-tab-screener").click();
    await scrollTo(page, ".lab-ipo-screener-grid");
    const screener = await panel.evaluate((node) => ({
      count: node.querySelector(".lab-ipo-screen-summary b").textContent,
      notEvaluated: [...node.querySelectorAll(".lab-ipo-screen-summary b")][1].textContent,
      rows: node.querySelectorAll(".lab-ipo-screen-table tbody tr").length,
      needed: node.querySelector(".lab-ipo-screen-needed .sm-needed") ? node.querySelector(".lab-ipo-screen-needed .sm-needed-count").textContent : null,
      neededTitle: node.querySelector(".lab-ipo-screen-needed .sm-needed-name") ? node.querySelector(".lab-ipo-screen-needed .sm-needed-name").textContent : null,
    }));
    check("screener default matches reconcile with the near/within state count", Number(screener.count.split(" ")[0]) === computed.counts.near_daily_within_weekly, `${screener.count} vs ${computed.counts.near_daily_within_weekly}`);
    check("screener publishes the computed not-evaluated count", screener.notEvaluated === `${computed.notPlotted} not evaluated` && screener.neededTitle === `${computed.notPlotted} names not evaluated`, JSON.stringify(screener));
    check("screener data-needed graphic reconciles its count", screener.needed === "1 of 3 present", String(screener.needed));
    await shot(page, "s61_product_screener_1600.png");

    // readability + copy scan on the new surfaces
    const read = await panel.evaluate((node) => {
      const tiers = [];
      node.querySelectorAll(".lab-ipo-views *, .lab-ipo-overview *, .lab-ipo-map *, .lab-ipo-detail *, .lab-ipo-screener *").forEach((el) => {
        if (el.children.length === 0 && el.textContent && el.textContent.trim() && !el.closest("svg")) {
          tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize) });
        }
      });
      return { min: Math.min(...tiers.map((t) => t.size)), smallest: tiers.filter((t) => t.size < 10.5).slice(0, 5) };
    });
    report.readability = read;
    check("readability: every visible text tier in the new surfaces >= 9.5px", read.min >= 9.5, `min ${read.min}px ${JSON.stringify(read.smallest)}`);

    const copy = await panel.evaluate((node) => {
      // S-61 surfaces only: the pre-existing context/age-supply annex and the
      // per-name context checklist keep their recorded copy (including the
      // payload's own benchmark note), which this node does not own.
      const surfaces = [".lab-ipo-views", ".lab-ipo-banner", ".lab-ipo-overview", ".lab-ipo-map", ".lab-ipo-readouts", ".lab-ipo-weekly", ".lab-ipo-screener-grid", ".lab-ipo-detail-body .sm-needed"];
      const text = surfaces.map((selector) => { const el = node.querySelector(selector); return el ? el.textContent : ""; }).join(" ");
      const graphic = node.querySelector(".lab-ipo-detail-body .sm-needed");
      return {
        badTokens: /DEC-\d|entry_cols|\bbaseHi\b|\bbaseLo\b|\badr20\b|\bnull\b|\bundefined\b|\bNaN\b/.test(text),
        zeroOf: /0 of \d/.test(graphic ? graphic.textContent : ""),
        mapBanned: ["research band", "selected cohort", "unavailable coordinates"].filter((token) => (node.querySelector(".lab-ipo-map").textContent || "").includes(token)),
      };
    });
    check("no internal IDs / schema tokens in the new surfaces", !copy.badTokens);
    check("missing-data graphics never print '0 of'", !copy.zeroOf);
    check("map panel copy keeps the pinned wording (no banned phrases)", copy.mapBanned.length === 0, JSON.stringify(copy.mapBanned));

    await page.close();

    /* ═══ 1280 product pass ═══════════════════════════════════════════════ */
    const page1280 = await openProduct(1280, 800);
    const panel1280 = page1280.locator("#lab-v1-artboard-ipo");
    await page1280.locator("#lab-ipo-tab-map").click();
    await scrollTo(page1280, ".lab-ipo-scatter-wrap");
    const fit1280 = await panel1280.evaluate((node) => {
      const scatter = node.querySelector(".lab-ipo-scatter");
      const tray = node.querySelector(".lab-ipo-tray");
      return {
        overflow: node.scrollWidth <= node.clientWidth + 1,
        documentOverflow: document.documentElement.scrollWidth <= window.innerWidth,
        scatterWidth: scatter.getBoundingClientRect().width,
        trayBelow: tray.getBoundingClientRect().top > scatter.getBoundingClientRect().bottom - 4,
        trayCount: node.querySelector(".lab-ipo-tray-big").textContent,
      };
    });
    check("1280: no horizontal overflow", fit1280.overflow && fit1280.documentOverflow, JSON.stringify(fit1280));
    check("1280: tray stacks below the plot (preview breakpoint)", fit1280.trayBelow, JSON.stringify(fit1280));
    check("1280: tray count still the computed not-on-the-map count", Number(fit1280.trayCount) === computed.notPlotted, fit1280.trayCount);
    await shot(page1280, "s61_product_map_1280.png");
    await page1280.locator(".lab-ipo-scatter circle.lab-ipo-dot").first().focus();
    await shot(page1280, "s61_product_map_keyboard_1280.png");
    await page1280.locator("#lab-ipo-tab-detail").click();
    await scrollTo(page1280, ".lab-ipo-detail-body");
    await shot(page1280, "s61_product_detail_1280.png");
    await page1280.close();

    /* ═══ paired reference captures (same viewports) ═══════════════════════ */
    const captureReference = async (width, height) => {
      const ref = await browser.newPage({ viewport: { width, height } });
      ref.setDefaultTimeout(30000);
      ref.on("pageerror", (e) => report.pageErrors.push(`[ref ${width}] ` + String(e).slice(0, 200)));
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(400);
      await ref.locator("#tab-overview").click();
      await ref.locator(".lab-ladder").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s61_reference_overview_${width}.png`);
      await ref.locator("#tab-map").click();
      await ref.locator("#scatter-view").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s61_reference_map_${width}.png`);
      await ref.locator("#tab-stock").click();
      await ref.locator("#candles").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s61_reference_detail_${width}.png`);
      await ref.locator("#tab-screener").click();
      await ref.locator(".screen-summary").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s61_reference_screener_${width}.png`);
      await ref.close();
    };
    await captureReference(1600, 1000);
    await captureReference(1280, 800);

    check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 2).join(" | "));
    check("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 2).join(" | "));
    check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 2).join(" | "));
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT, "s61_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-61 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
