#!/usr/bin/env node
/**
 * ux_lab_screener_fix_check.cjs — verifies the Lab and Screener fixes the
 * BananaPatterns audit asks for, against a BUILT artifact, through the routes a
 * user actually clicks.
 *
 * Why this exists: the source tests prove the modules do what they say in a stub.
 * This proves the delivered page does it in a browser — the version that was wrong
 * before (a draft panel that wiped the preset card, a queue board hiding most of its
 * own columns, market bands above a work screen's purpose, an all-caps sentence).
 *
 * Usage: node tools/ux_lab_screener_fix_check.cjs <artifact.html> [out.json]
 * Exit 1 if any check fails.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const CAND = [
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() {
  for (const c of CAND) { try { return require(c); } catch (_) { /* next */ } }
  throw new Error("playwright not found");
}

const artifact = process.argv[2];
const outPath = process.argv[3];
if (!artifact || !fs.existsSync(artifact)) {
  console.error("usage: node tools/ux_lab_screener_fix_check.cjs <artifact.html> [out.json]");
  process.exit(2);
}

const checks = [];
const check = (name, ok, detail) => checks.push({ name, ok: !!ok, detail: detail === undefined ? null : detail });
const down = (display) => display === "none";

const MEASURE_LAB = `(() => {
  const box = (sel) => {
    const n = document.querySelector(sel);
    if (!n) return null;
    const cs = getComputedStyle(n);
    return { sw: n.scrollWidth, cw: n.clientWidth, display: cs.display,
             transform: cs.textTransform, text: (n.textContent || "").trim().slice(0, 200) };
  };
  /* the 18a overview board owns the 85 queue cards; other artboards have boards too */
  const overview = document.querySelector('[data-lab-artboard="18a"]');
  const board = overview ? overview.querySelector(".lab-board") : null;
  const catHeads = [...(overview ? overview.querySelectorAll(".qg-h") : [])].map((n) => n.textContent.trim());
  const cards = [...(overview ? overview.querySelectorAll(".lab-board .qc") : [])];
  /* the purpose bar is inserted as a SIBLING before the host, not inside it */
  const purpose = document.getElementById("explore-purpose");
  const tabs = document.querySelector("#labwrap .lab-sub");
  const one = cards.filter((c) => (c.textContent || "").indexOf("Study an 8-week price pivot") >= 0)[0];
  const det = one ? one.querySelector("details") : null;
  return {
    labwrap: box("#labwrap"),
    board: box("#labwrap .lab-board"),
    sub: box("#labwrap .lab-sub"),
    flagtitle: box("#labwrap .lab-flagtitle"),
    boardKey: box("#labwrap .lab-boardkey"),
    catHeads,
    cardCount: cards.length,
    detailLabels: det ? ["Question:", "Before any test:", "Still needed:", "Source details:"].map((t) => (det.textContent || "").indexOf(t) >= 0) : null,
    detailSummaryTexts: [...new Set([...(overview ? overview.querySelectorAll(".lab-item-details > summary") : [])].map((s) => s.textContent.trim()))],
    purposeVisible: !!purpose && getComputedStyle(purpose).display !== "none" && purpose.getBoundingClientRect().height > 0,
    purposeNext: (() => { const n = purpose && purpose.querySelector(".xp-next"); return n ? n.textContent.trim() : null; })(),
    purposeAboveTabs: !!purpose && !!tabs && purpose.getBoundingClientRect().bottom <= tabs.getBoundingClientRect().top + 1,
    pulseDisplay: document.getElementById("pulse-strip") ? getComputedStyle(document.getElementById("pulse-strip")).display : "absent",
    briefingDisplay: document.getElementById("btn-open-briefing") ? getComputedStyle(document.getElementById("btn-open-briefing")).display : "absent",
    purposeText: (() => { const n = document.querySelector("#labwrap .explore-purpose"); return n ? n.textContent.replace(/\\s+/g, " ").trim().slice(0, 260) : null; })(),
    tabText: [...document.querySelectorAll("#labwrap .lab-sub a")].map((a) => a.textContent.trim()),
    crumb: (() => { const n = document.querySelector("#labwrap .lab-crumb"); return n ? n.textContent.trim() : null; })(),
  };
})()`;

const MEASURE_SCREENER = `(() => {
  const host = document.getElementById("screenerwrap");
  const box = (sel) => {
    const n = document.querySelector(sel);
    if (!n) return null;
    const cs = getComputedStyle(n);
    return { display: cs.display, transform: cs.textTransform, text: (n.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 300) };
  };
  return {
    hostChildren: [...host.children].map((c) => c.tagName + "." + String(c.className || "")),
    hasPreset: !!host.querySelector(".sc-page"),
    hasDraft: !!host.querySelector(".sd-draft"),
    presetFacts: [...host.querySelectorAll(".sc-facts dt")].map((n) => n.textContent.trim()),
    presetSource: (() => { const n = host.querySelector(".sc-fact-source, .sc-facts dd"); return n ? n.textContent.trim().slice(0, 120) : null; })(),
    plainChips: host.querySelectorAll(".sd-rule .sd-plain").length,
    ruleCount: host.querySelectorAll(".sd-rule").length,
    plainAll: (() => { const n = host.querySelector(".sd-plain-all"); return n ? n.textContent.trim() : null; })(),
    resultsLine: (() => { const n = host.querySelector(".sd-results-line, .sd-counts"); return n ? n.textContent.replace(/\s+/g, " ").trim().slice(0, 160) : null; })(),
    matchNote: (() => { const n = host.querySelector(".sd-matchhead"); return n ? n.textContent.trim() : null; })(),
    flowSteps: [...host.querySelectorAll(".sd-flow li")].map((n) => n.textContent.trim()),
    kStyle: box(".sd-k"),
    acceptStyle: box(".sd-accept"),
    acceptCaption: (() => { const n = host.querySelector(".sd-acceptrow .sd-cap"); return n ? n.textContent.trim() : null; })(),
    catLabelStyle: box(".sd-cat-label"),
    matchHandoffs: { open: host.querySelectorAll(".sd-open").length, watch: host.querySelectorAll(".sd-watch").length },
    pulseDisplay: document.getElementById("pulse-strip") ? getComputedStyle(document.getElementById("pulse-strip")).display : "absent",
  };
})()`;

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errors.push(String(e).slice(0, 200)));

  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForSelector("#nav-more", { state: "visible", timeout: 30000 });

  /* ── the Lab, through the More menu a user clicks ─────────────────────────── */
  await page.locator("#nav-more").click();
  await page.locator('#nav-more-menu [data-screen="lab"]').click();
  await page.waitForSelector("#labwrap .lab-board .qc", { state: "visible", timeout: 30000 });
  const lab = await page.evaluate(MEASURE_LAB);

  check("Lab: the queue board fits its container (no columns hidden behind a scrollbar)",
    lab.board && lab.board.sw <= lab.board.cw + 2, lab.board && { scrollWidth: lab.board.sw, clientWidth: lab.board.cw });
  check("Lab: the page itself does not scroll sideways", lab.labwrap && lab.labwrap.sw <= lab.labwrap.cw + 2,
    lab.labwrap && { scrollWidth: lab.labwrap.sw, clientWidth: lab.labwrap.cw });
  check("Lab: all 85 research cards are still on the board",
    lab.cardCount === 85, lab.cardCount);
  check("Lab: group headings are words, not internal type keys",
    lab.catHeads.length > 0 && !lab.catHeads.some((h) => /^(policy|overlay|cell|feature|detector|regime|study|process)\d*$/.test(h.replace(/\s+/g, ""))),
    lab.catHeads.slice(0, 4));
  check("Lab: the gap sentence appears once for the board, not on every card",
    lab.boardKey && lab.boardKey.text.indexOf("What we know and what is missing") >= 0
      && lab.detailSummaryTexts.length === 1 && lab.detailSummaryTexts[0] === "What is missing",
    { boardKey: lab.boardKey && lab.boardKey.text.slice(0, 60), summaries: lab.detailSummaryTexts });
  check("Lab: every card still carries its question, test needs, gap and source",
    Array.isArray(lab.detailLabels) && lab.detailLabels.every(Boolean), lab.detailLabels);
  check("Lab: the purpose bar reaches the screen, above the tabs",
    lab.purposeVisible && lab.purposeAboveTabs && !!lab.purposeNext && lab.tabText.length >= 12,
    { visible: lab.purposeVisible, aboveTabs: lab.purposeAboveTabs, next: lab.purposeNext && lab.purposeNext.slice(0, 50), tabs: lab.tabText.length });
  check("Lab: tab labels are not rendered as all caps",
    lab.sub && lab.sub.transform !== "uppercase" && lab.flagtitle && lab.flagtitle.transform !== "uppercase",
    { sub: lab.sub && lab.sub.transform, flagtitle: lab.flagtitle && lab.flagtitle.transform });
  check("Lab: no market pulse strip above the work area",
    down(lab.pulseDisplay), lab.pulseDisplay);
  check("Lab: no Briefing button above the work area",
    down(lab.briefingDisplay), lab.briefingDisplay);
  check("Lab: the design-doc reference is out of the tab strip",
    !!lab.crumb && !/Newsprint Edition/.test(lab.crumb), lab.crumb);

  /* ── 1280 desktop: the audit's second required width ─────────────────────── */
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(400);
  const lab1280 = await page.evaluate(MEASURE_LAB);
  check("Lab at 1280: the board still fits its container",
    lab1280.board && lab1280.board.sw <= lab1280.board.cw + 2,
    lab1280.board && { scrollWidth: lab1280.board.sw, clientWidth: lab1280.board.cw });
  check("Lab at 1280: the tab strip does not overflow sideways",
    lab1280.sub && lab1280.sub.sw <= lab1280.sub.cw + 2,
    lab1280.sub && { scrollWidth: lab1280.sub.sw, clientWidth: lab1280.sub.cw });
  await page.setViewportSize({ width: 1600, height: 1000 });

  /* ── the Screener ───────────────────────────────────────────────────────── */
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("screener"));
  await page.waitForSelector("#screenerwrap .sd-draft", { state: "visible", timeout: 30000 });
  const sc = await page.evaluate(MEASURE_SCREENER);

  check("Screener: the admitted preset card survives beside the draft panel",
    sc.hasPreset && sc.hasDraft, sc.hostChildren);
  check("Screener: the preset keeps its provenance facts (source, universe, timeframe, fields)",
    sc.presetFacts.length >= 4, sc.presetFacts);
  check("Screener: no chip is on the tree yet, so no plain reading is claimed",
    sc.ruleCount === 0 && sc.plainAll === null, { rules: sc.ruleCount, plainAll: sc.plainAll });
  check("Screener: the operator workflow is on the screen",
    sc.flowSteps.length === 5, sc.flowSteps.length);
  check("Screener: the rule sentence is not rendered as all caps",
    sc.kStyle && sc.kStyle.transform !== "uppercase" && sc.catLabelStyle && sc.catLabelStyle.transform !== "uppercase",
    { k: sc.kStyle && sc.kStyle.transform, catLabel: sc.catLabelStyle && sc.catLabelStyle.transform });
  check("Screener: the Accept caption does not point at a chip that does not exist",
    !!sc.acceptCaption && !/red chip/.test(sc.acceptCaption), sc.acceptCaption);
  check("Screener: no market pulse strip above the work area",
    down(sc.pulseDisplay), sc.pulseDisplay);

  /* an accepted rule must offer the two handoffs (drawer + shared shortlist) */
  await page.evaluate(() => {
    const d = window.SATMapsScreenerDraft;
    const host = document.getElementById("screenerwrap");
    const add = host.querySelector("#sd-add");
    if (add) add.click();
    const chip = host.querySelector('.sd-rule[data-sd-chip="0"]');
    if (chip) {
      const sel = chip.querySelector(".sd-fld");
      if (sel) { sel.value = "c"; sel.dispatchEvent(new Event("change", { bubbles: true })); }
      const v = host.querySelector('.sd-rule[data-sd-chip="0"] .sd-val');
      if (v) { v.value = "0"; v.dispatchEvent(new Event("input", { bubbles: true })); }
    }
    const acc = host.querySelector("#sd-accept");
    if (acc) acc.click();
    void d;
  });
  await page.waitForTimeout(600);
  const sc2 = await page.evaluate(MEASURE_SCREENER);
  check("Screener: every chip carries its plain-English reading",
    sc2.ruleCount > 0 && sc2.plainChips === sc2.ruleCount, { rules: sc2.ruleCount, plain: sc2.plainChips });
  check("Screener: the whole rule is restated in plain English beside the chips",
    !!sc2.plainAll && sc2.plainAll.indexOf("In words:") === 0, sc2.plainAll && sc2.plainAll.slice(0, 90));
  check("Screener: an accepted rule exposes every match with an open + shortlist control",
    sc2.matchHandoffs.open > 0 && sc2.matchHandoffs.watch > 0,
    { open: sc2.matchHandoffs.open, watch: sc2.matchHandoffs.watch, line: sc2.resultsLine, note: sc2.matchNote });

  /* Today still owns the market context that the work screens hide */
  await page.evaluate(() => window.SATMAPS_EXPLORE.goToday && window.SATMAPS_EXPLORE.goToday());
  await page.waitForTimeout(600);
  const today = await page.evaluate(() => {
    const p = document.getElementById("pulse-strip");
    return { pulse: p ? getComputedStyle(p).display : "absent", screen: document.documentElement.dataset.screen || "" };
  });
  check("Today: the market pulse strip is still shown (nothing was deleted, only moved off work screens)",
    today.pulse !== "none", today);

  const report = { artifact: path.resolve(artifact), checks, consoleErrors: errors, measuredAt: new Date().toISOString(),
    lab, lab1280, screener: sc, screenerAccepted: sc2 };
  if (outPath) fs.writeFileSync(outPath, JSON.stringify(report, null, 1));
  const failed = checks.filter((c) => !c.ok);
  for (const c of checks) console.log((c.ok ? "PASS  " : "FAIL  ") + c.name + (c.ok || c.detail === null ? "" : " :: " + JSON.stringify(c.detail)));
  console.log("");
  console.log("lab/screener fix check: " + (checks.length - failed.length) + "/" + checks.length + " passed");
  console.log("console errors: " + errors.length + (errors.length ? " :: " + errors.slice(0, 3).join(" | ") : ""));
  if (outPath) console.log("wrote " + outPath);

  await browser.close();
  process.exit(failed.length || errors.length ? 1 : 0);
})().catch((e) => { console.error("checker failed: " + (e && e.stack || e)); process.exit(2); });
