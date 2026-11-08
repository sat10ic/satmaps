"use strict";
/* S-62 cold desktop review of the ACTUAL staged artifact, paired with the
 * reference artboard design/previews/newsprint_ep_lab.html.
 *
 * Independent reconciliation on the artifact's OWN payload:
 *   - the board ladder, counts line and strip marks are recomputed from the
 *     payload records (news date / response date / missing flags per record);
 *   - the five-row cause checklist states are independently recomputed for a
 *     labeled SAMPLE of records (first record, candidate, non-earnings, delayed,
 *     IPO-linked, reversed gap, severe failure, missing event time, no growth
 *     figures) and compared with the rendered detail;
 *   - the follow-through register is recomputed (episodes by event id, entry
 *     outcomes all Not evaluated, path lengths) and compared with the rendered
 *     sequence rows;
 *   - the research panel is verified to render NO values (no digits in the four
 *     readout slots, no percentages, no register counts, footer NOT EVALUATED);
 *   - count/filter parity: cards == strips == table rows == the counts line.
 * True-viewport screenshots at 1600x1000 (+1280x800) for the board (incl.
 * keyboard focus), the detail (big strip + checklist + outcomes), the
 * follow-through sequence and the research panel, plus paired same-viewport
 * reference captures of design/previews/newsprint_ep_lab.html.
 * Readability floor + copy scan on the new surfaces. Report + shots -> views/audit/s62/.
 *
 * Usage: node tools/s62_cold_review.cjs <artifact.html>
 * Attribution-ID: attr-satmaps-s62-ep-graphic-parity-20261005-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s62");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s62_ep_graphic_parity_20261005_hermes_sub01.html");
const reference = path.join(REPO, "design", "previews", "newsprint_ep_lab.html");
const report = { artifact: path.basename(artifact), checks: [], failures: [], shots: [], consoleErrors: [], pageErrors: [], remoteRequests: [], readability: null, counts: null, sample: [] };
const check = (name, ok, detail) => { report.checks.push({ name, ok, detail: detail === undefined ? null : detail }); if (!ok) report.failures.push(name + (detail ? " :: " + detail : "")); };

/* ---- payload reader (single-line const DATA = window.DATA = {...};) -------- */
function payload(file) {
  const text = fs.readFileSync(file, "utf8");
  const marker = text.indexOf("const DATA = window.DATA = ");
  const start = text.indexOf("{", marker >= 0 ? marker : text.indexOf("window.DATA = "));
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

const data = payload(artifact);
const board = (data.epBoard) || {};
const events = Array.isArray(board.events) ? board.events : [];
const ft = board.followThrough && typeof board.followThrough === "object" ? board.followThrough : null;
const episodes = ft && Array.isArray(ft.episodes) ? ft.episodes : [];
const ftByEvent = new Map(episodes.map((e) => [String(e.eventId), e]));

/* ---- independent recomputation (same taxonomy, re-derived from the payload) */
const finite = (v) => v !== null && v !== undefined && v !== "" && typeof v !== "boolean" && Number.isFinite(Number(v));
function chkStates(rec) {
  const src = (rec.sourceStatus && typeof rec.sourceStatus === "object") ? rec.sourceStatus : {};
  const cat = (rec.catalyst && typeof rec.catalyst === "object") ? rec.catalyst : {};
  const nonE = rec.cause === "non-earnings";
  const states = [];
  states.push(cat.filingDay ? "Known" : "Needed");
  const growth = finite(src.epsYoy) || finite(src.revYoy);
  states.push(growth ? "Known" : (nonE ? "Needed" : "Unknown"));
  states.push("Needed");
  states.push("Needed");
  states.push((finite(src.adtvCr) || finite(src.adr20)) ? "Unknown" : "Needed");
  return states;
}
function stripModel(rec) {
  const cat = (rec.catalyst && typeof rec.catalyst === "object") ? rec.catalyst : {};
  const reaction = (rec.reaction && typeof rec.reaction === "object") ? rec.reaction : {};
  return {
    news: cat.filingDay ? String(cat.filingDay) : "",
    response: reaction.measured === true && reaction.session ? String(reaction.session) : "",
  };
}
const computed = {
  events: events.length,
  candidates: events.filter((e) => e.state === "candidate").length,
  confirmed: events.filter((e) => e.state === "price_confirmed").length,
  earnings: events.filter((e) => e.cause === "earnings").length,
  nonEarnings: events.filter((e) => e.cause === "non-earnings").length,
  excluded: Array.isArray(board.excluded) ? board.excluded.reduce((sum, e) => sum + (Number(e.count) || 0), 0) : 0,
  episodes: episodes.length,
  entryNotEvaluated: episodes.filter((e) => e.entryOutcome && e.entryOutcome.label === "not_evaluated").length,
};
report.counts = computed;

/* labeled sample for the checklist / strip reconciliation */
const samplePicks = [];
const pushPick = (label, rec) => { if (rec) samplePicks.push({ label, rec }); };
pushPick("first-record", events[0]);
pushPick("candidate", events.find((e) => e.state === "candidate"));
pushPick("non-earnings", events.find((e) => e.cause === "non-earnings"));
pushPick("delayed", events.find((e) => e.flags && e.flags.delayed));
pushPick("ipo-linked", events.find((e) => e.flags && e.flags.ipo));
pushPick("reversed-gap", events.find((e) => e.flags && e.flags.reverse));
pushPick("missing-event-time", events.find((e) => !e.catalyst || !e.catalyst.sourceEventTsMs));
pushPick("no-growth-figures", events.find((e) => e.cause === "earnings" && !(e.sourceStatus && (finite(e.sourceStatus.epsYoy) || finite(e.sourceStatus.revYoy)))));
pushPick("severe-failure-episode", events.find((e) => ftByEvent.get(String(e.eventId)) && ftByEvent.get(String(e.eventId)).state === "severe_failure"));

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });

  const openProduct = async (width, height) => {
    const page = await browser.newPage({ viewport: { width, height } });
    page.setDefaultTimeout(60000);
    page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(`[${width}] ` + m.text().slice(0, 200)); });
    page.on("pageerror", (e) => report.pageErrors.push(`[${width}] ` + String(e).slice(0, 200)));
    page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 180000 });
    const more = page.locator("#nav-more");
    if (await more.count()) await more.click();
    await page.locator('[data-screen="lab"]').click();
    await page.locator("#lab-v1-artboard-ep").waitFor({ state: "visible" });
    return page;
  };
  const shot = async (page, name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };
  const scrollTo = async (page, selector) => { await page.locator(selector).first().scrollIntoViewIfNeeded(); await page.waitForTimeout(300); };

  try {
    /* ═══ 1600 product pass ═══════════════════════════════════════════════ */
    const page = await openProduct(1600, 1000);
    const panel = page.locator("#lab-v1-artboard-ep");

    check("board status ok and every record carries a card and a strip",
      (await panel.getAttribute("data-ep-status")) === "ok" &&
      Number(await panel.getAttribute("data-ep-card-count")) === computed.events &&
      Number(await panel.getAttribute("data-ep-strip-count")) === computed.events,
      `cards ${await panel.getAttribute("data-ep-card-count")} strips ${await panel.getAttribute("data-ep-strip-count")} of ${computed.events}`);

    const ladder = await panel.evaluate((node) => ({
      events: node.querySelector(".lab-ladder").dataset.ladderEvents,
      candidates: node.querySelector(".lab-ladder").dataset.ladderCandidates,
      confirmed: node.querySelector(".lab-ladder").dataset.ladderConfirmed,
      excluded: node.querySelector(".lab-ladder").dataset.ladderExcluded,
    }));
    check("ladder counts equal the recomputed register",
      Number(ladder.events) === computed.events && Number(ladder.candidates) === computed.candidates &&
      Number(ladder.confirmed) === computed.confirmed && Number(ladder.excluded) === computed.excluded,
      JSON.stringify({ ladder, computed }));

    const countsText = await panel.locator(".lab-ep-counts").textContent();
    check("counts line reconciles with the register",
      countsText.includes(`Events shown: ${computed.events} of ${computed.events}`) &&
      countsText.includes(`News candidates: ${computed.candidates}`) &&
      countsText.includes(`Price response measured: ${computed.confirmed}`) &&
      countsText.includes(`Earnings: ${computed.earnings} · Non-earnings: ${computed.nonEarnings}`),
      countsText.slice(0, 260));

    // every rendered strip carries the schematic stamp and both mark attributes
    const stripAudit = await panel.evaluate((node) => {
      const strips = [...node.querySelectorAll(".lab-ep-event-card svg.ep-strip")];
      return {
        total: strips.length,
        stamped: strips.filter((s) => [...s.querySelectorAll("text")].some((t) => t.textContent === "SCHEMATIC · NOT PRICE HISTORY")).length,
        schematic: strips.filter((s) => s.getAttribute("data-schematic") === "true").length,
        aria: strips.filter((s) => (s.getAttribute("aria-label") || "").includes("two separate marks")).length,
        newsMarks: strips.filter((s) => s.querySelector(".newsmark")).length,
        respMarks: strips.filter((s) => s.querySelector(".resp")).length,
      };
    });
    check("every strip: schematic stamp + both separate marks",
      stripAudit.total === computed.events && stripAudit.stamped === computed.events &&
      stripAudit.schematic === computed.events && stripAudit.aria === computed.events &&
      stripAudit.newsMarks === computed.events && stripAudit.respMarks === computed.events,
      JSON.stringify(stripAudit));

    // non-earnings rows never invent a filing date; the candidate never invents a response date
    const nonE = events.filter((e) => e.cause === "non-earnings");
    if (nonE.length) {
      const first = nonE[0];
      const strip = await panel.locator(`.lab-ep-event-card[data-event-id='${first.eventId}'] svg.ep-strip`).evaluate((node) => ({
        news: node.getAttribute("data-news-date"), missing: node.getAttribute("data-news-missing"),
        labels: [...node.querySelectorAll("text")].map((t) => t.textContent),
      }));
      check("non-earnings strip: no filing date invented, surge named as the observation",
        strip.news === "" && strip.missing === "true" && strip.labels.some((t) => t.startsWith("NO FILING DATE")), JSON.stringify(strip));
    }
    const candidate = events.find((e) => e.state === "candidate");
    if (candidate) {
      const strip = await panel.locator(`.lab-ep-event-card[data-event-id='${candidate.eventId}'] svg.ep-strip`).evaluate((node) => ({
        response: node.getAttribute("data-response-date"), missing: node.getAttribute("data-response-missing"),
        hatch: node.querySelectorAll(".hatch-box").length,
        labels: [...node.querySelectorAll("text")].map((t) => t.textContent),
      }));
      check("candidate strip: response refused with its reason, after-news area hatched",
        strip.response === "" && strip.missing === "true" && strip.hatch === 1 &&
        strip.labels.includes("PRICE RESPONSE · not measured") && strip.labels.includes("NOT YET · no measured response"),
        JSON.stringify(strip));
    }

    // count/filter parity under a filter
    await page.locator("#lab-ep-cause-filter").selectOption("earnings");
    const filt = await panel.evaluate((node) => ({
      cohort: node.dataset.selectedCohortCount, cards: node.dataset.epCardCount,
      strips: node.dataset.epStripCount, table: node.dataset.epTableCount,
    }));
    check("filter parity: cards == strips == table == cohort",
      Number(filt.cohort) === computed.earnings && Number(filt.cards) === computed.earnings &&
      Number(filt.strips) === computed.earnings && Number(filt.table) === computed.earnings,
      JSON.stringify({ filt, earnings: computed.earnings }));
    await page.locator("#lab-ep-cause-filter").selectOption("all");

    // labeled sample: strip marks + checklist states recomputed vs rendered
    const detailStates = [];
    for (const pick of samplePicks) {
      const expectedStrip = stripModel(pick.rec);
      const expectedChk = chkStates(pick.rec);
      const expectedEpisode = ftByEvent.get(String(pick.rec.eventId));
      await page.locator("#lab-ep-query").fill(String(pick.rec.eventId));
      await page.locator(`.lab-ep-event-card[data-event-id='${pick.rec.eventId}']`).click();
      const rendered = await panel.locator(".lab-ep-detail-body").evaluate((node) => {
        const strip = node.querySelector("svg.ep-chart");
        return {
          news: strip ? strip.getAttribute("data-news-date") : null,
          response: strip ? strip.getAttribute("data-response-date") : null,
          newsMissing: strip ? strip.getAttribute("data-news-missing") : null,
          chkStates: node.dataset.chkStates,
          chkKnown: node.dataset.chkKnown,
          entryOutcome: node.dataset.entryOutcome,
          episodeOutcome: node.dataset.episodeOutcome,
          chkRows: [...node.querySelectorAll(".ep-chk li")].map((li) => li.dataset.state),
          outcomeStamps: [...node.querySelectorAll(".lab-ep-outcomes .ep-st")].map((s) => s.textContent.trim()),
          labels: strip ? [...strip.querySelectorAll("text")].map((t) => t.textContent) : [],
        };
      });
      const ok = rendered.news === expectedStrip.news && rendered.response === expectedStrip.response &&
        rendered.newsMissing === String(expectedStrip.news === "") &&
        rendered.chkStates === expectedChk.join(",") &&
        rendered.chkRows.join(",") === expectedChk.join(",") &&
        rendered.chkKnown === String(expectedChk.filter((s) => s === "Known").length) &&
        rendered.entryOutcome === "not_evaluated" &&
        rendered.episodeOutcome === (expectedEpisode ? expectedEpisode.state : "") &&
        rendered.outcomeStamps[0] === "Not evaluated";
      detailStates.push({ label: pick.label, eventId: pick.rec.eventId, ok, expected: { strip: expectedStrip, chk: expectedChk, episode: expectedEpisode ? expectedEpisode.state : "" }, rendered });
      check(`sample ${pick.label}: strip marks + checklist + outcomes recompute`, ok, JSON.stringify({ expected: { news: expectedStrip.news, response: expectedStrip.response, chk: expectedChk, episode: expectedEpisode ? expectedEpisode.state : "" }, rendered }));
    }
    report.sample = detailStates;
    await page.locator("#lab-ep-reset").click();

    // checklist summary never prints a zero count
    const chkSum = await panel.locator(".ep-chk-sum span").textContent();
    check("checklist summary never prints a zero count", /^(none of 5 known|[1-5] of 5 known)$/.test(chkSum), chkSum);

    // the price-response diamond is visible on card strips (not covered by the label)
    await scrollTo(page, ".lab-ep-event-card");
    const measuredId = await page.evaluate(() => {
      const card = [...document.querySelectorAll(".lab-ep-event-card")].find((c) => c.dataset.state === "price_confirmed");
      return card ? card.dataset.eventId : null;
    });
    const diamondCard = await panel.locator(`.lab-ep-event-card[data-event-id='${measuredId}'] svg.ep-strip`).evaluate((svg) => {
      svg.scrollIntoView({ block: "center" });
      const resp = svg.querySelector(".resp");
      const box = resp.getBoundingClientRect();
      const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
      return { w: box.width, h: box.height, hitIsResp: hit === resp, hitClass: hit ? String(hit.getAttribute("class")) : null };
    });
    check("card strip: the response diamond renders and is not covered",
      diamondCard.w > 8 && diamondCard.h > 8 && diamondCard.hitIsResp, JSON.stringify(diamondCard));

    // keyboard: focus a card and activate it with Enter
    await panel.locator(".lab-ep-event-card").first().focus();
    const focusState = await page.evaluate(() => ({ tag: document.activeElement.tagName, cls: document.activeElement.className }));
    check("keyboard: a board card can take focus", focusState.tag === "BUTTON" && focusState.cls.includes("lab-ep-event-card"), JSON.stringify(focusState));
    await shot(page, "s62_product_board_keyboard_1600.png");
    await page.keyboard.press("Enter");
    const afterEnter = await panel.locator(".lab-ep-detail-body").evaluate((node) => node.dataset.chkStates);
    check("keyboard: Enter selects the focused event for the detail", typeof afterEnter === "string" && afterEnter.split(",").length === 5, String(afterEnter));

    // board + detail + follow-through + research shots
    await scrollTo(page, ".lab-ep-board");
    await shot(page, "s62_product_board_1600.png");
    await panel.locator(".lab-ep-event-card").first().click();
    await scrollTo(page, ".lab-ep-detail-body");
    const diamondBig = await panel.locator(".lab-ep-detail-body svg.ep-chart").evaluate((svg) => {
      svg.scrollIntoView({ block: "center" });
      const resp = svg.querySelector(".resp");
      if (!resp) return { missing: true };
      const box = resp.getBoundingClientRect();
      const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
      return { w: box.width, h: box.height, hitIsResp: hit === resp, hitClass: hit ? String(hit.getAttribute("class")) : null };
    });
    check("detail chart: the response diamond renders and is not covered",
      !diamondBig.missing && diamondBig.w > 10 && diamondBig.h > 10 && diamondBig.hitIsResp, JSON.stringify(diamondBig));
    await shot(page, "s62_product_detail_1600.png");

    const ftPanel = page.locator("#lab-v1-artboard-ep-ft");
    await ftPanel.locator(".lab-ep-ft-table tbody tr button").first().click();
    await scrollTo(page, "#lab-v1-artboard-ep-ft .ep-seq");
    const seq = await ftPanel.locator(".ep-seq").evaluate((node) => ({
      rows: [...node.querySelectorAll(".ep-seq-row")].map((row) => ({ label: row.querySelector(".lbl").childNodes[0].textContent.trim(), stamp: row.querySelector(".ep-st").textContent.trim() })),
      entryHatch: [...node.querySelectorAll(".ep-seq-row")[0].querySelectorAll(".ep-bar > div")].every((cell) => cell.className === "is-hatch"),
      episodeBlocks: node.querySelectorAll(".ep-seq-row")[1].querySelectorAll(".blk").length,
    }));
    check("follow-through sequence keeps entry and episode apart",
      seq.rows.length === 2 && seq.rows[0].label === "Entry outcome" && seq.rows[0].stamp === "Not evaluated" &&
      seq.entryHatch && seq.episodeBlocks >= 1, JSON.stringify(seq));
    const ftCounts = await ftPanel.evaluate((node) => ({ episodes: node.dataset.ftEpisodes, entry: node.dataset.ftEntryNotEvaluated }));
    const expectedEntryNotEvaluated = ft && ft.counts && ft.counts.entryOutcomes ? Number(ft.counts.entryOutcomes.not_evaluated) : computed.episodes;
    check("follow-through counts reconcile; every entry outcome Not evaluated",
      Number(ftCounts.episodes) === computed.episodes && Number(ftCounts.entry) === expectedEntryNotEvaluated &&
      computed.entryNotEvaluated === computed.episodes &&
      episodes.every((e) => e.entryOutcome && e.entryOutcome.label === "not_evaluated"),
      JSON.stringify({ ftCounts, expectedEntryNotEvaluated, computed: { episodes: computed.episodes, entryNotEvaluated: computed.entryNotEvaluated } }));
    await shot(page, "s62_product_ft_1600.png");

    // research: not run — NO values
    const research = page.locator("#lab-v1-artboard-ep-research");
    await scrollTo(page, "#lab-v1-artboard-ep-research .sm-needed");
    const res = await research.evaluate((node) => ({
      status: node.dataset.epResearchStatus,
      present: node.dataset.epResearchPresent,
      missing: node.dataset.epResearchMissing,
      values: node.dataset.epResearchValues,
      title: node.querySelector(".sm-needed-name") ? node.querySelector(".sm-needed-name").textContent : null,
      count: node.querySelector(".sm-needed-count") ? node.querySelector(".sm-needed-count").textContent : null,
      footer: node.querySelector(".sm-needed-foot .sm-stamp") ? node.querySelector(".sm-needed-foot .sm-stamp").textContent : null,
      ghost: node.querySelector(".sm-needed-stamp") ? node.querySelector(".sm-needed-stamp").textContent : null,
      slots: [...node.querySelectorAll(".ep-slot")].map((slot) => slot.textContent),
      body: node.textContent,
    }));
    const expectedPresent = ft && ft.status === "ok" && ft.rulesVersion ? 1 : 0;
    check("research: not run — count reconciles, footer NOT EVALUATED, placeholder stamped",
      res.title === "Research not run" && Number(res.present) === expectedPresent && Number(res.missing) === 4 - expectedPresent &&
      res.footer === "NOT EVALUATED" && res.ghost === "PLACEHOLDER · NO VALUES" && res.values === "none",
      JSON.stringify(res));
    check("research: the four readout slots render no values",
      res.slots.length === 4 && res.slots.every((text) => !/[0-9%₹]/.test(text)), JSON.stringify(res.slots));
    const registerNumbers = [computed.events, computed.confirmed, computed.episodes, computed.excluded,
      ft && ft.counts && ft.counts.pathEntries ? Number(ft.counts.pathEntries) : 0].filter((n) => n >= 10);
    const panelDigits = res.body.match(/[0-9]+/g) || [];
    check("research: no register count or percentage leaks into the panel",
      !res.body.includes("%") && !res.body.includes("₹") &&
      registerNumbers.every((n) => !new RegExp(`\\b${n}\\b`).test(res.body)) &&
      panelDigits.every((n) => n === "1" || n === "4"),
      registerNumbers.join(",") + " | digits: " + panelDigits.join(","));
    await shot(page, "s62_product_research_1600.png");

    // readability + copy scan on the new surfaces
    const read = await panel.evaluate((node) => {
      const tiers = [];
      node.querySelectorAll(".lab-ep-board *, .lab-ep-detail-body *, .lab-ep-ft-detail *, .lab-ep-research *").forEach((el) => {
        if (el.children.length === 0 && el.textContent && el.textContent.trim() && !el.closest("svg")) {
          tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize) });
        }
      });
      const svgText = node.querySelector(".ep-strip text");
      return { min: Math.min(...tiers.map((t) => t.size)), smallest: tiers.filter((t) => t.size < 10.5).slice(0, 5), svgSize: svgText ? parseFloat(getComputedStyle(svgText).fontSize) : null };
    });
    report.readability = read;
    check("readability: visible text tiers >= 9.5px (strip SVG text included)", read.min >= 9.5 && read.svgSize >= 9.5, `min ${read.min}px svg ${read.svgSize}px ${JSON.stringify(read.smallest)}`);

    const copy = await panel.evaluate((node) => {
      const surfaces = [".lab-ep-board", ".lab-ep-detail-body", ".lab-ep-ft-detail", ".lab-ep-research"];
      const text = surfaces.map((selector) => { const el = node.querySelector(selector); return el ? el.textContent : ""; }).join(" ");
      return {
        badTokens: /DEC-\d|entry_cols|schemaVersion|ep-board-v1|ep-followthrough-v1|\bundefined\b|\bNaN\b|\[object/.test(text),
        preview: ["Case A", "Fictional", "Example stop-out", "ILLUSTRATIVE · Source", "DESIGN FIXTURES ONLY", "Not a stock"].filter((token) => text.includes(token)),
        dashes: 0,
      };
    });
    check("no internal IDs / schema tokens on the new surfaces", !copy.badTokens);
    check("no preview fixture content migrated into the product surfaces", copy.preview.length === 0, JSON.stringify(copy.preview));

    await page.close();

    /* ═══ 1280 product pass ═══════════════════════════════════════════════ */
    const page1280 = await openProduct(1280, 800);
    const panel1280 = page1280.locator("#lab-v1-artboard-ep");
    await scrollTo(page1280, ".lab-ep-board");
    const fit1280 = await panel1280.evaluate((node) => ({
      overflow: node.scrollWidth <= node.clientWidth + 1,
      documentOverflow: document.documentElement.scrollWidth <= window.innerWidth,
      strips: node.dataset.epStripCount,
    }));
    check("1280: no horizontal overflow; strips still present", fit1280.overflow && fit1280.documentOverflow && Number(fit1280.strips) === computed.events, JSON.stringify(fit1280));
    await shot(page1280, "s62_product_board_1280.png");
    await panel1280.locator(".lab-ep-event-card").first().click();
    await scrollTo(page1280, ".lab-ep-detail-body");
    await shot(page1280, "s62_product_detail_1280.png");
    await scrollTo(page1280, "#lab-v1-artboard-ep-research .sm-needed");
    await shot(page1280, "s62_product_research_1280.png");
    await page1280.close();

    /* ═══ paired reference captures (same viewports) ═══════════════════════ */
    const captureReference = async (width, height) => {
      const ref = await browser.newPage({ viewport: { width, height } });
      ref.setDefaultTimeout(30000);
      ref.on("pageerror", (e) => report.pageErrors.push(`[ref ${width}] ` + String(e).slice(0, 200)));
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(400);
      await ref.locator(".lab-ladder").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s62_reference_events_${width}.png`);
      await ref.locator("#tab-detail").click();
      await ref.locator(".chart-wrap").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s62_reference_detail_${width}.png`);
      await ref.locator("#tab-follow").click();
      await ref.locator(".ep-seq").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s62_reference_follow_${width}.png`);
      await ref.locator("#tab-research").click();
      await ref.locator("#research-needed").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, `s62_reference_research_${width}.png`);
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

  fs.writeFileSync(path.join(OUT, "s62_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-62 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
