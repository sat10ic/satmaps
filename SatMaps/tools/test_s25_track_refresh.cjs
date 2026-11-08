"use strict";
// S-25 RECORD-tab DOM acceptance + screenshots, driven cold against the REAL
// staged artifact:
//   · RECORD nav button exists; a cold click routes to the tab;
//   · the one-shot gzip decode succeeds (cache ok, decodes = 1);
//   · the headline == DATA.callScore.line + the tier/entry header derived from
//     the DECODED document's own fields (not hardcoded from a previous build);
//   · the freshness line == decoded session_end / generated_at;
//   · tier chips derive from the decoded doc (All / Published / Reconstructed /
//     Snapshots) and filter the day list;
//   · day list is newest-first, the newest day is selected by default, its row
//     count equals the decoded day's entry count;
//   · the 2026-09-29 reconstructed day opens with its own count;
//   · NO stale banner (record end == build session - the fresh state);
//   · zero console/page errors, zero remote requests;
//   · true-viewport screenshots at 1600x1000 and 1280x800.
//
// Usage: node tools/test_s25_track_refresh.cjs [artifact.html]
// Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const target = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(root, "views", "staging", "s25_track_refresh_20261004_hermes_sub01.html");
const outDir = path.join(root, "views", "audit", "s25");
fs.mkdirSync(outDir, { recursive: true });

let checks = 0;
const failures = [];
function check(label, ok, detail) {
  checks += 1;
  if (ok) { console.log("[PASS] " + label + (detail ? "  [" + detail + "]" : "")); }
  else { failures.push(label + (detail ? "  [" + detail + "]" : "")); console.log("[FAIL] " + label + (detail ? "  [" + detail + "]" : "")); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const num = (n) => Number(n).toLocaleString("en-US");

(async () => {
  const browser = await chromium.launch();
  const report = { artifact: path.basename(target), checks: [], failures, consoleErrors: [], pageErrors: [], remoteRequests: [], shots: [], viewports: {} };
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await context.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 300)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });

  await page.goto(pathToFileURL(target).href, { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => typeof DATA !== "undefined" && !!DATA.session, null, { timeout: 120000 });
  await sleep(800);

  // ---- cold nav click to the RECORD tab
  const navCount = await page.locator('.viewmodes button[data-view="track"]').count();
  check("RECORD nav button exists", navCount >= 1, navCount + " matches");
  await page.locator('.viewmodes button[data-view="track"]').first().click();
  await sleep(700);
  const navState = await page.evaluate(() => ({
    view: STATE.view,
    wrapVisible: getComputedStyle(document.getElementById("trackwrap")).display !== "none",
    cache: (window.TrackTabCore && window.TrackTabCore.cache.state) || null,
  }));
  check("cold click routes to the track view and shows #trackwrap", navState.view === "track" && navState.wrapVisible, JSON.stringify(navState));

  // ---- decode (one-shot)
  await page.waitForFunction(() => {
    const c = window.TrackTabCore && window.TrackTabCore.cache;
    return c && (c.state === "ok" || c.state === "error");
  }, null, { timeout: 90000 });
  const decoded = await page.evaluate(async () => {
    const c = window.TrackTabCore.cache;
    const doc = c.doc;
    const snapDays = doc ? doc.days.filter((d) => d.tier === "snapshot").map((d) => d.d).sort() : [];
    return {
      state: c.state, decodes: c.decodes, gunzipMs: c.gunzipMs, parseMs: c.parseMs,
      sessionEnd: doc && doc.session_end, generatedAt: doc && doc.generated_at,
      tiers: doc && doc.tiers, counts: doc && doc.counts, days: doc && doc.days.length,
      firstDay: doc && doc.days[0] && doc.days[0].d, lastDay: doc && doc.days && doc.days[doc.days.length - 1].d,
      newestSnap: snapDays[snapDays.length - 1] || null, snapCount: snapDays.length,
      buildSession: DATA.session, callScore: DATA.callScore,
    };
  });
  check("one-shot decode ok (decodes == 1, timed)", decoded.state === "ok" && decoded.decodes === 1,
    `gunzip ${decoded.gunzipMs}ms + parse ${decoded.parseMs}ms`);
  check("decoded doc: 137 days ending 2026-10-01, tiers 8/3/126",
    decoded.days === 137 && decoded.sessionEnd === "2026-10-01"
    && decoded.tiers && decoded.tiers["published"] === 8
    && decoded.tiers["reconstructed-validated"] === 3 && decoded.tiers["snapshot"] === 126,
    JSON.stringify(decoded.tiers));

  // ---- headline: callScore line + tier/entry header, derived from the payload's own fields
  const ui = await page.evaluate(() => ({
    headline: document.getElementById("tr-headline").textContent,
    fresh: document.getElementById("tr-fresh").textContent,
    chips: Array.from(document.querySelectorAll("#tr-chips button")).map((b) => ({ text: b.textContent.trim(), on: b.classList.contains("on") })),
    days: Array.from(document.querySelectorAll("#tr-days button")).map((b) => b.dataset.day),
    firstDayText: document.querySelector("#tr-days button") ? document.querySelector("#tr-days button").textContent.trim() : null,
    banner: document.getElementById("tr-stale-banner") ? getComputedStyle(document.getElementById("tr-stale-banner")).display : null,
    selected: STATE.trackDay,
    tbodyRows: document.querySelectorAll("#tr-tbody tr").length,
    dayhead: document.getElementById("tr-dayhead").textContent,
    aggTable: !!document.querySelector("#tr-agg table"),
    flagsHidden: document.getElementById("tr-table").classList.contains("tr-flags-hidden"),
    flagsCaption: document.querySelector("#tr-table caption.tr-flags-caption") ? document.querySelector("#tr-table caption.tr-flags-caption").textContent : null,
    beeDots: document.querySelectorAll("#tr-bee circle").length,
    calItems: document.querySelectorAll("#tr-cal-rail > *").length,
    wrapScrollW: document.getElementById("trackwrap").scrollWidth,
    winW: window.innerWidth,
    docScrollW: document.documentElement.scrollWidth,
  }));
  const wantHeader = "Published days: " + decoded.tiers["published"] + " · reconstructed days: "
    + decoded.tiers["reconstructed-validated"] + " · saved snapshots: " + decoded.tiers["snapshot"]
    + " · entries: " + num(decoded.counts.entries);
  const wantHeadline = (decoded.callScore && decoded.callScore.line ? decoded.callScore.line + " · " : "") + wantHeader;
  check("headline == DATA.callScore.line + tier/entry header (payload-derived)",
    ui.headline === wantHeadline, ui.headline);
  check("freshness line == decoded session_end / generated_at",
    ui.fresh === "Data ends on " + decoded.sessionEnd + " · record made " + decoded.generatedAt, ui.fresh);
  const wantChips = ["All " + num(137), "Published " + num(8), "Reconstructed " + num(3), "Snapshots " + num(126)];
  check("tier chips: All/Published/Reconstructed/Snapshots with decoded counts; All selected",
    ui.chips.length === 4 && ui.chips[0].on === true && ui.chips.map((c) => c.text).join("|") === wantChips.join("|"),
    JSON.stringify(ui.chips));
  check("day list: 137 days, newest-first (first 2026-10-01)", ui.days.length === 137 && ui.days[0] === "2026-10-01" && ui.days[ui.days.length - 1] === "2026-03-09",
    `${ui.days.length} days ${ui.days[0]}..${ui.days[ui.days.length - 1]}`);
  check("default selection is the newest day; its 123 rows render",
    ui.selected === "2026-10-01" && ui.tbodyRows === 123, `sel=${ui.selected} rows=${ui.tbodyRows}`);
  check("day head carries the published tier badge + families census",
    ui.dayhead.indexOf("2026-10-01") !== -1 && ui.dayhead.indexOf("published") !== -1
    && ui.dayhead.indexOf("EP 10 · IPO 12 · PULLBACK 98 · SQUEEZE 3") !== -1,
    ui.dayhead.slice(0, 120));
  check("no stale banner: record end == build session (2026-10-01)", ui.banner === null || ui.banner === "none", String(ui.banner));
  check("day aggregates table present; flags column collapsed with caption",
    ui.aggTable && ui.flagsHidden && !!ui.flagsCaption, String(ui.flagsCaption).slice(0, 80));
  check("beeswarm dots + calendar rail populated", ui.beeDots > 100 && ui.calItems === 137,
    `dots=${ui.beeDots} rail=${ui.calItems}`);
  check("no horizontal overflow at 1600 (doc + trackwrap)", ui.docScrollW <= ui.winW + 1 && ui.wrapScrollW <= ui.winW + 1,
    `doc=${ui.docScrollW} wrap=${ui.wrapScrollW} win=${ui.winW}`);

  // ---- reconstructed day + tier filter (real clicks)
  await page.locator('#tr-days button[data-day="2026-09-29"]').click();
  await sleep(500);
  const recon = await page.evaluate(() => ({
    selected: STATE.trackDay,
    rows: document.querySelectorAll("#tr-tbody tr").length,
    dayhead: document.getElementById("tr-dayhead").textContent,
  }));
  check("reconstructed day 2026-09-29 opens with 351 rows + reconstructed badge",
    recon.selected === "2026-09-29" && recon.rows === 351 && recon.dayhead.indexOf("reconstructed") !== -1,
    `rows=${recon.rows}`);
  await page.locator('#tr-chips button[data-tier="snapshot"]').click();
  await sleep(500);
  const snapOnly = await page.evaluate(() => ({
    days: Array.from(document.querySelectorAll("#tr-days button")).map((b) => b.dataset.day),
    chips: Array.from(document.querySelectorAll("#tr-chips button")).map((b) => ({ t: b.textContent.trim(), on: b.classList.contains("on") })),
  }));
  check("Snapshots chip filters to 126 days, newest snapshot first",
    snapOnly.days.length === 126 && snapOnly.days[0] === decoded.newestSnap && snapOnly.chips.filter((c) => c.on).length === 1
    && snapOnly.chips.filter((c) => c.on)[0].t.indexOf("Snapshots") === 0,
    `${snapOnly.days.length} days first=${snapOnly.days[0]} (payload newest snapshot ${decoded.newestSnap})`);
  await page.locator('#tr-chips button[data-tier="all"]').click();
  await sleep(400);

  // ---- screenshots (true viewports)
  async function shot(name) {
    const p = path.join(outDir, name);
    await page.screenshot({ path: p });
    report.shots.push(path.basename(p));
    return p;
  }
  await page.locator('#tr-days button[data-day="2026-10-01"]').click();
  await sleep(400);
  await page.evaluate(() => window.scrollTo(0, 0));
  await shot("s25-record-1600-p0.png");
  await page.evaluate(() => { document.getElementById("tr-table").scrollIntoView({ block: "center" }); });
  await sleep(300);
  await shot("s25-record-1600-p1.png");
  await page.locator('#tr-days button[data-day="2026-09-29"]').click();
  await sleep(400);
  await page.evaluate(() => { document.getElementById("tr-table").scrollIntoView({ block: "center" }); });
  await sleep(300);
  await shot("s25-record-1600-day0929.png");
  // 1280 viewport
  await page.setViewportSize({ width: 1280, height: 800 });
  await sleep(600);
  await page.locator('#tr-days button[data-day="2026-10-01"]').click();
  await sleep(400);
  await page.evaluate(() => window.scrollTo(0, 0));
  await shot("s25-record-1280-p0.png");
  await page.evaluate(() => { document.getElementById("tr-table").scrollIntoView({ block: "center" }); });
  await sleep(300);
  await shot("s25-record-1280-p1.png");
  const ui1280 = await page.evaluate(() => ({
    winW: window.innerWidth, docScrollW: document.documentElement.scrollWidth,
    wrapScrollW: document.getElementById("trackwrap").scrollWidth,
    headline: document.getElementById("tr-headline").textContent,
  }));
  check("no horizontal overflow at 1280", ui1280.docScrollW <= ui1280.winW + 1 && ui1280.wrapScrollW <= ui1280.winW + 1,
    `doc=${ui1280.docScrollW} wrap=${ui1280.wrapScrollW} win=${ui1280.winW}`);
  check("headline identical at 1280", ui1280.headline === wantHeadline);

  check("zero console errors", report.consoleErrors.length === 0, JSON.stringify(report.consoleErrors.slice(0, 3)));
  check("zero page errors", report.pageErrors.length === 0, JSON.stringify(report.pageErrors.slice(0, 3)));
  check("zero remote requests (file/data/blob only)", report.remoteRequests.length === 0, JSON.stringify(report.remoteRequests.slice(0, 3)));

  report.checks = checks;
  fs.writeFileSync(path.join(outDir, "dom_report.json"), JSON.stringify(report, null, 1));
  console.log("\nRECEIPT: " + (checks - failures.length) + " passed, " + failures.length + " failed");
  if (failures.length) { console.log("FAILED: " + failures.join(" | ")); }
  console.log("wrote views/audit/s25/dom_report.json; shots: " + report.shots.join(", "));
  await browser.close();
  process.exit(failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL " + e.stack); process.exit(2); });
