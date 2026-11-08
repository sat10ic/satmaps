#!/usr/bin/env node
/* Cold-load regression for live-vs-history session selection. Drives public UI controls. */
"use strict";
const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "..");
const candidates = [path.join(root, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(root, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => candidates.push(path.join(p, "playwright")));
let playwright;
for (const candidate of candidates) { try { playwright = require(candidate); break; } catch (_) {} }
if (!playwright) throw new Error("playwright not found");
const artifactArg = process.argv[2];
const wave = process.argv[3] || "visual_v1_replay_live";
if (!artifactArg) { console.error("usage: node tools/sb_replay_live_check.cjs <artifact.html> [wave]"); process.exit(2); }
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(root, artifactArg);
const out = path.join(root, "views", "audit", wave, "replay-live");
const report = { artifact, wave, cases: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
let browser;
const fail = (condition, message) => { if (!condition) report.failures.push(message); };
async function load(testArtifact, canonicalReturns) {
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await context.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 400)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 400)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 240)); });
  await page.goto("file:///" + testArtifact.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.querySelector("#replay-date-label") && !!window.DATA?.rows?.length, null, { timeout: 120000 });
  await page.waitForFunction(() => !!document.querySelector("#cards-map-slot .card"), null, { timeout: 120000 });
  const read = () => page.evaluate((expectedReturns) => {
    const row = DATA.rows.find((r) => r.s === "NURECA");
    const unavailableRow = DATA.rows.find((r) => r.s === "QMSMEDI");
    const idx = STATE.replayIdx;
    const date = DATA.replay.dates[idx];
    return { session: DATA.session, replayActive: STATE.replayActive, replayIdx: idx, historyDate: date || null,
      historyEnd: DATA.replay.dates.at(-1), rowC: row?.c, canonicalC: expectedReturns.NURECA,
      replayC: date ? DATA.replay.c1.NURECA?.[idx] : null, label: document.querySelector("#replay-date-label")?.textContent,
      windowLabel: document.querySelector("#window-label")?.textContent, unavailableRowC: unavailableRow?.c,
      unavailableReplayC: date ? DATA.replay.c1.QMSMEDI?.[idx] : null, regimeBadgeExists: !!document.querySelector(".tape-badge-card") };
  }, canonicalReturns);
  return { context, page, read };
}
function valueEnd(text, start) {
  let depth = 0, inString = false, escaped = false;
  for (let i = start; i < text.length; i++) {
    const ch = text[i];
    if (inString) {
      if (escaped) escaped = false;
      else if (ch === "\\") escaped = true;
      else if (ch === '"') inString = false;
      continue;
    }
    if (ch === '"') { inString = true; continue; }
    if (ch === "{" || ch === "[") depth++;
    else if (ch === "}" || ch === "]") { depth--; if (depth === 0) return i + 1; }
  }
  throw new Error("unterminated embedded JSON value");
}
function makeMissingLiveFixture(fixturePath) {
  const html = fs.readFileSync(artifact, "utf8");
  const dataStart = html.indexOf("const DATA = window.DATA =");
  let rowCursor = dataStart;
  let canonicalReturns = null;
  while ((rowCursor = html.indexOf('"rows":', rowCursor)) >= 0) {
    const colon = html.indexOf(":", rowCursor) + 1;
    let start = colon; while (/\s/.test(html[start] || "")) start++;
    if (html[start] === "{") {
      const end = valueEnd(html, start);
      let block;
      try { block = JSON.parse(html.slice(start, end)); } catch (_) { rowCursor = end; continue; }
      if (Array.isArray(block.cols) && Array.isArray(block.data)) {
        const symbolCol = block.cols.indexOf("s"), returnCol = block.cols.indexOf("c");
        if (symbolCol >= 0 && returnCol >= 0) canonicalReturns = Object.fromEntries(block.data.map((row) => [row[symbolCol], row[returnCol]]));
        if (canonicalReturns) break;
      }
      rowCursor = end;
    } else rowCursor = colon + 1;
  }
  if (!canonicalReturns || canonicalReturns.NURECA == null || canonicalReturns.QMSMEDI == null) throw new Error("could not decode packed source DATA.rows s/c columns");
  let cursor = html.indexOf("const DATA = window.DATA =");
  while ((cursor = html.indexOf('"replay":', cursor)) >= 0) {
    const colon = html.indexOf(":", cursor) + 1;
    let start = colon; while (/\s/.test(html[start] || "")) start++;
    if (html[start] === "{") {
      const end = valueEnd(html, start);
      let replay;
      try { replay = JSON.parse(html.slice(start, end)); } catch (_) { cursor = start + 1; continue; }
      if (Array.isArray(replay.dates) && replay.c1 && replay.dates.at(-1)) {
        const liveDate = replay.dates.at(-1);
        const canonical = Object.fromEntries(["NURECA", "QMSMEDI"].map((s) => [s, replay.c1[s]?.at(-1) ?? null]));
        replay.dates.pop();
        for (const series of Object.values(replay.c1)) if (Array.isArray(series)) series.pop();
        if (Array.isArray(replay.regimes)) replay.regimes.pop();
        // Fixture-only source-backed stale endpoint: baseline 2026-09-25 NURECA c1 was +2.67%.
        if (replay.c1.NURECA) replay.c1.NURECA[replay.c1.NURECA.length - 1] = 2.67;
        // Synthetic missing-value edge (not a claim about baseline data).
        if (replay.c1.QMSMEDI) replay.c1.QMSMEDI[replay.c1.QMSMEDI.length - 1] = null;
        const fixture = html.slice(0, start) + JSON.stringify(replay) + html.slice(end);
        fs.writeFileSync(fixturePath, fixture);
        return { canonicalReturns, metadata: { liveDate, historyDate: replay.dates.at(-1), fixtureOnlyValues: { NURECA: 2.67, QMSMEDI: null },
          provenance: "Canonical live returns decoded from immutable embedded packed DATA.rows s/c columns before browser boot. NURECA +2.67% is the decoded baseline 2026-09-25 replay endpoint; QMSMEDI null is a synthetic missing-c1 edge. Fixture only, not product data." } };
      }
      cursor = end;
    } else cursor = colon + 1;
  }
  throw new Error("could not locate embedded DATA.replay object for fixture");
}
(async () => {
  try {
    fs.mkdirSync(out, { recursive: true });
    const fixturePath = path.join(out, "missing-live-session-fixture.html");
    const fixtureInfo = makeMissingLiveFixture(fixturePath);
    report.fixture = fixtureInfo.metadata;
    browser = await playwright.chromium.launch();
    const latest = await load(artifact, fixtureInfo.canonicalReturns);
    const latestBoot = await latest.read();
    fail(!latestBoot.replayActive && latestBoot.historyDate === latestBoot.session && latestBoot.rowC === latestBoot.replayC && latestBoot.label.includes(latestBoot.session + " (live)"), "latest-present boot remains canonical live");
    report.cases.push({ name: "latest-present-live-boot", facts: latestBoot });
    await latest.page.locator("#btn-view-menu").click();
    await latest.page.locator("#btn-replay-play").click();
    const played = await latest.read();
    fail(played.replayActive && played.replayIdx === 0 && played.rowC === played.replayC, "explicit Play from live starts at the oldest available historical session");
    report.cases.push({ name: "explicit-play-from-live", facts: played });
    await latest.page.locator("#btn-replay-play").click();
    await latest.page.locator("#btn-replay-live").click();
    await latest.page.locator("#btn-replay-prev").click();
    const historical = await latest.read();
    fail(historical.replayActive && historical.rowC === historical.replayC && historical.label.includes(historical.historyDate) && historical.windowLabel.includes("build " + historical.session), "explicit previous selects historical returns and exposes dual-clock label");
    report.cases.push({ name: "explicit-history", facts: historical });
    await latest.page.locator("#btn-replay-live").click();
    const restored = await latest.read();
    fail(!restored.replayActive && restored.rowC === restored.canonicalC && restored.label.includes(restored.session + " (live)"), "LIVE restores canonical current returns");
    report.cases.push({ name: "live-restoration", facts: restored });
    await latest.context.close();

    const missing = await load(fixturePath, fixtureInfo.canonicalReturns);
    const missingBoot = await missing.read();
    fail(missingBoot.historyEnd !== missingBoot.session && missingBoot.canonicalC != null && !missingBoot.replayActive && missingBoot.rowC === missingBoot.canonicalC
      && missingBoot.label.includes(missingBoot.session + " (live)"), "missing-live-session boot preserves canonical returns without impersonating history");
    report.cases.push({ name: "missing-live-session-boot", facts: missingBoot });
    await missing.page.locator("#btn-view-menu").click();
    await missing.page.locator("#btn-replay-prev").click();
    const missingPrev = await missing.read();
    fail(missingPrev.replayActive && missingPrev.historyDate === missingPrev.historyEnd && missingPrev.rowC === missingPrev.replayC,
      "Prev from absent-live sentinel enters latest historical session");
    fail(missingPrev.rowC === 2.67 && missingPrev.unavailableReplayC == null && missingPrev.unavailableRowC == null,
      "fixture-only source-backed return is replayed; absent symbol return stays unavailable, not live");
    report.cases.push({ name: "missing-live-prev", facts: missingPrev });
    await missing.page.locator("#btn-replay-live").click();
    const missingRestored = await missing.read();
    fail(!missingRestored.replayActive && missingRestored.rowC === missingRestored.canonicalC, "LIVE restores canonical data when current date is outside replay window");
    report.cases.push({ name: "missing-live-restoration", facts: missingRestored });
    await missing.context.close();
    fail(report.consoleErrors.length === 0, "no browser console errors");
    fail(report.pageErrors.length === 0, "no page errors");
    fail(report.remoteRequests.length === 0, "no remote requests");
    report.artifactHash = require("crypto").createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
    report.ok = report.failures.length === 0;
  } catch (e) {
    report.failures.push("fatal: " + String(e && e.stack || e).slice(0, 1400));
  } finally {
    try { fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2)); } catch (e) { console.error("could not persist partial report:", e.message); }
    if (browser) { try { await browser.close(); } catch (e) { console.error("could not close browser:", e.message); } }
  }
  console.log(JSON.stringify({ artifact, artifactHash: report.artifactHash || null, ok: report.ok === true, cases: report.cases.map((c) => c.name), failures: report.failures, report: path.relative(root, path.join(out, "report.json")).replace(/\\/g, "/") }, null, 2));
  process.exitCode = report.ok ? 0 : 1;
})();
