"use strict";
// S-56 cold review of the actual staged artifact: independent recount of the
// follow-through register over the embedded payload + real desktop interactions
// at 1600x1000 and 1280x800 (state filter, search, reset, episode selection
// with the dated path, entry/episode separation, unmeasured list, S-55 board
// regression, no current-time stamp) with screenshots under views/audit/s56/.
// Usage: node tools/s56_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s56-ep-followthrough-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const outDir = path.join(root, "views", "audit", "s56");
fs.mkdirSync(outDir, { recursive: true });
const data = payload(target);
const ep = data.epBoard;
const ft = ep && ep.followThrough;
const report = { session: data.session, artifact: path.basename(target), followThrough: {}, checks: [], errors: [] };
assert.ok(ft && typeof ft === "object", "artifact carries payload.epBoard.followThrough");

// ---- independent recount of the register (no builder code reused) -----------
const episodes = ft.episodes || [];
const unmeasured = ft.unmeasured || [];
const STATE_NAMES = ["candidate", "first_response", "delayed_response", "follow_through",
  "pullback", "constructive_reset", "severe_failure"];
const recomputed = {
  records: episodes.length + unmeasured.length,
  episodes: episodes.length,
  unmeasured: unmeasured.length,
  states: Object.fromEntries(STATE_NAMES.map(name => [name, 0])),
  entryNotEvaluated: 0,
  repeated: 0,
  pathEntries: 0,
  responseTiming: { immediate: 0, delayed: 0, not_yet: 0, not_evaluated: 0 },
};
for (const u of unmeasured) recomputed.states.candidate += 1;
for (const record of episodes) {
  recomputed.states[record.state] += 1;
  recomputed.pathEntries += (record.path || []).length;
  recomputed.responseTiming[record.episodeOutcome.responseTiming] += 1;
  if (record.repeatedEpisode) recomputed.repeated += 1;
  assert.equal(record.entryOutcome.label, "not_evaluated", `${record.eventId}: entry outcome label`);
  assert.ok(record.entryOutcome.reason.includes("no admitted fill evidence"),
    `${record.eventId}: entry outcome reason names the missing evidence`);
  assert.equal(record.episodeOutcome.label, record.state, `${record.eventId}: episodeOutcome.label == state`);
}
recomputed.entryNotEvaluated = episodes.length + unmeasured.length;
report.followThrough.status = ft.status;
report.followThrough.rulesVersion = ft.rulesVersion;
report.followThrough.recomputed = recomputed;
assert.equal(ft.status, "ok", "staged follow-through status is ok");
assert.equal(ft.rulesVersion, "ep-followthrough-v1.0", "frozen rule version");
assert.ok(Array.isArray(ft.rules.states) && ft.rules.states.length === 8, "rulebook carries the eight states");
assert.equal(recomputed.records, ep.counts.events, "records reconcile with the S-55 event board");
for (const u of unmeasured) {
  assert.equal(u.entryOutcome.label, "not_evaluated", `${u.eventId}: unmeasured entry label`);
  assert.equal(u.episodeOutcome.label, "candidate", `${u.eventId}: unmeasured episode label`);
}
for (const key of ["records", "episodes", "unmeasured", "repeated", "pathEntries"]) {
  assert.equal(ft.counts[key], recomputed[key], `declared count ${key} equals the independent recount`);
}
for (const name of STATE_NAMES) {
  assert.equal(ft.counts.states[name], recomputed.states[name], `state count ${name} equals the recount`);
}
for (const key of Object.keys(recomputed.responseTiming)) {
  assert.equal(ft.counts.responseTiming[key], recomputed.responseTiming[key], `response timing ${key} equals the recount`);
}
assert.equal(ft.counts.entryOutcomes.not_evaluated, recomputed.entryNotEvaluated, "entry partition equals the recount");
assert.equal(recomputed.states.candidate, recomputed.unmeasured, "candidate count == unmeasured count");
// distinct label spaces: entry vs episode
const entryLabels = new Set(episodes.map(r => r.entryOutcome.label));
const episodeLabels = new Set(episodes.map(r => r.episodeOutcome.label));
for (const label of entryLabels) assert.ok(!episodeLabels.has(label), `entry label ${label} never appears as an episode label`);
// chronological immutable evidence + one observation per kind
for (const record of episodes) {
  const steps = record.path || [];
  const dates = steps.map(s => s.session);
  assert.deepEqual(dates, [...dates].sort(), `${record.eventId}: path sessions non-decreasing`);
  assert.equal(new Set(steps.map(s => s.kind)).size, steps.length, `${record.eventId}: one observation per kind`);
  for (let i = 1; i < steps.length; i++) {
    if (steps[i].session === steps[i - 1].session) {
      assert.notEqual(steps[i - 1].kind, "delayed_response",
        `${record.eventId}: same-session pair is ordered structural-then-delayed`);
    }
  }
  const rels = steps.map(s => s.sessionsSinceRelease);
  assert.deepEqual(rels, [...rels].sort((a, b) => a - b), `${record.eventId}: sessionsSinceRelease non-decreasing`);
  assert.equal(steps[0].kind, "first_response", `${record.eventId}: path starts at the release session`);
  if (record.repeatedEpisode) {
    const prior = episodes.find(x => x.eventId === record.repeatedEpisode.priorEventId);
    assert.ok(prior, `${record.eventId}: prior episode exists`);
    assert.ok(prior.release.releaseSession <= record.release.releaseSession, `${record.eventId}: prior release is earlier`);
  }
  assert.ok(Array.isArray(record.notEvaluated) && record.notEvaluated.length >= 3,
    `${record.eventId}: notEvaluated list present`);
}
for (const u of unmeasured) assert.ok(u.reason && u.reason.length > 10, `${u.eventId}: unmeasured reason present`);
// no current/live timestamps: every ISO datetime string is a source event time
const iso = /\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;
const allowedUtc = new Set((ep.events || []).map(e => e.catalyst && e.catalyst.sourceEventUtc).filter(Boolean));
for (const record of episodes) {
  for (const value of JSON.stringify(record).split('"')) {
    if (iso.test(value)) assert.ok(allowedUtc.has(value), `non-source datetime in ${record.eventId}: ${value}`);
  }
}
// pick interaction targets from the payload itself
const longest = episodes.slice().sort((a, b) => (b.path || []).length - (a.path || []).length)[0];
const repeated = episodes.find(r => r.repeatedEpisode) || null;
const severe = episodes.find(r => r.state === "severe_failure") || null;
const firstEpisode = episodes[0];
report.followThrough.examples = {
  longest: longest && { eventId: longest.eventId, steps: (longest.path || []).length },
  repeated: repeated && repeated.eventId,
  severe: severe && severe.eventId,
  first: firstEpisode && firstEpisode.eventId,
};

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
      const panel = page.locator("#lab-v1-artboard-ep-ft");
      await panel.waitFor({ state: "visible", timeout: 60000 });

      assert.equal(await panel.getAttribute("data-ft-status"), "ok", `[${width}] follow-through status`);
      assert.equal(await panel.getAttribute("data-ft-rules-version"), "ep-followthrough-v1.0", `[${width}] rule version`);
      assert.equal(Number(await panel.getAttribute("data-ft-episodes")), recomputed.episodes, `[${width}] episode total`);
      assert.equal(Number(await panel.getAttribute("data-ft-records")), recomputed.records, `[${width}] record total`);
      assert.equal(Number(await panel.getAttribute("data-ft-unmeasured")), recomputed.unmeasured, `[${width}] unmeasured total`);
      assert.equal(Number(await panel.getAttribute("data-ft-repeated")), recomputed.repeated, `[${width}] repeated total`);
      assert.equal(Number(await panel.getAttribute("data-ft-entry-not-evaluated")), recomputed.entryNotEvaluated, `[${width}] entry not-evaluated total`);
      for (const name of STATE_NAMES) {
        assert.equal(Number(await panel.getAttribute(`data-ft-count-${name.replace(/_/g, "-")}`)),
          recomputed.states[name], `[${width}] state count ${name}`);
      }
      assert.equal(Number(await panel.getAttribute("data-ft-table-count")), recomputed.episodes, `[${width}] table == episodes`);
      const countsText = await panel.locator(".lab-ep-counts").textContent();
      assert.ok(countsText.includes(`Episodes shown: ${recomputed.episodes} of ${recomputed.episodes}`), countsText);
      assert.ok(countsText.includes(`Entry outcomes: Not evaluated ${recomputed.entryNotEvaluated} - no admitted fill evidence`), countsText);

      // state filter + search + reset on the real register
      await page.locator("#lab-ep-ft-state-filter").selectOption("severe_failure");
      assert.equal(Number(await panel.getAttribute("data-ft-shown")), recomputed.states.severe_failure, `[${width}] severe failure filter`);
      await page.locator("#lab-ep-ft-state-filter").selectOption("all");
      await page.locator("#lab-ep-ft-query").fill(String(firstEpisode.symbol));
      const expectedShown = episodes.filter(r => [r.eventId, r.symbol, r.name, r.cause,
        r.release && r.release.filingDay, r.release && r.release.releaseSession,
        r.release && r.release.alignment].filter(Boolean).join(" ").toUpperCase()
        .includes(String(firstEpisode.symbol).toUpperCase())).length;
      assert.equal(Number(await panel.getAttribute("data-ft-shown")), expectedShown, `[${width}] search count`);
      await page.locator("#lab-ep-ft-reset").click();
      assert.equal(Number(await panel.getAttribute("data-ft-shown")), recomputed.episodes, `[${width}] reset restores`);

      // longest path selection: dated steps in order + entry/episode separation
      await page.locator(`.lab-ep-ft-table tr[data-event-id='${longest.eventId}'] button`).click();
      assert.equal(await panel.getAttribute("data-ft-selected"), longest.eventId, `[${width}] selected longest-path episode`);
      assert.equal(Number(await panel.getAttribute("data-ft-path-steps")), (longest.path || []).length, `[${width}] path steps rendered`);
      const stepDates = await panel.locator(".lab-ep-ft-path .lab-ep-ft-step b").allTextContents();
      assert.deepEqual(stepDates, [...stepDates].sort(), `[${width}] rendered step dates chronological`);
      const detailText = await panel.locator(".lab-ep-ft-detail").textContent();
      assert.ok(detailText.includes("Not evaluated - no admitted fill evidence"), `[${width}] entry outcome Not evaluated in the detail`);
      assert.ok(detailText.includes("entry outcome stays separate from the episode outcome"), `[${width}] separation caption`);
      if (repeated) {
        await page.locator(`.lab-ep-ft-table tr[data-event-id='${repeated.eventId}'] button`).click();
        const repText = await panel.locator(".lab-ep-ft-detail").textContent();
        assert.ok(repText.includes(repeated.repeatedEpisode.priorEventId), `[${width}] repeated link back shown`);
      }

      // unmeasured records kept visible
      const unmeasuredText = await panel.locator(".lab-ep-ft-unmeasured").textContent();
      assert.ok(unmeasuredText.includes("record(s):"), `[${width}] unmeasured reasons listed`);

      // S-55 board regression beside the follow-through view
      const board = page.locator("#lab-v1-artboard-ep");
      assert.equal(await board.getAttribute("data-ep-status"), "ok", `[${width}] S-55 board still ok`);
      assert.equal(Number(await board.getAttribute("data-ep-events-total")), recomputed.records, `[${width}] board totals unchanged`);

      // no current-time stamp / no live badge in the follow-through section
      const today = new Date().toISOString().slice(0, 10);
      const sectionText = await panel.evaluate((node) => node.textContent);
      assert.ok(!sectionText.includes(today), `[${width}] review date ${today} must not appear (no fabricated current timestamp)`);
      assert.ok(sectionText.includes("no current-time stamp"), `[${width}] no-current-time statement`);
      assert.ok(!/\bLIVE\b/.test(sectionText), `[${width}] no live badge wording`);

      // overflow: the page must not scroll horizontally; the section fits
      const widths = await page.evaluate(() => {
        window.scrollTo(500, 0);
        const scrolledX = window.scrollX;
        window.scrollTo(0, 0);
        return { document: document.documentElement.scrollWidth, scrolledX };
      });
      assert.ok(widths.document <= width, `[${width}] page must not scroll horizontally: ${JSON.stringify(widths)}`);
      assert.ok(widths.scrolledX === 0, `[${width}] horizontal scroll attempt must not move the page`);
      const sectionWidths = await panel.evaluate((node) => ({ scrollW: node.scrollWidth, clientW: node.clientWidth,
        right: Math.round(node.getBoundingClientRect().right) }));
      assert.ok(sectionWidths.scrollW <= sectionWidths.clientW + 1, `[${width}] follow-through section must not overflow internally: ${JSON.stringify(sectionWidths)}`);
      assert.ok(sectionWidths.right <= width, `[${width}] follow-through section fits the viewport`);

      if (width === 1600) {
        await panel.locator(".lab-ep-ft-rules summary").click();
        await panel.locator(".lab-ep-ft-rules").screenshot({ path: path.join(outDir, "s56-ep-ft-rules-1600.png") });
        await panel.locator(".lab-ep-ft-table").screenshot({ path: path.join(outDir, "s56-ep-ft-table-1600.png") });
        await panel.locator(".lab-ep-ft-detail").screenshot({ path: path.join(outDir, "s56-ep-ft-path-1600.png") });
        await panel.locator(".lab-ep-ft-unmeasured").screenshot({ path: path.join(outDir, "s56-ep-ft-unmeasured-1600.png") });
        await page.locator("#lab-v1-artboard-ep-ft").evaluate((node) => node.scrollIntoView({ block: "start" }));
        await page.screenshot({ path: path.join(outDir, "s56-ep-ft-viewport-1600.png") });
      } else {
        await page.locator("#lab-v1-artboard-ep-ft").evaluate((node) => node.scrollIntoView({ block: "start" }));
        await page.screenshot({ path: path.join(outDir, "s56-ep-ft-viewport-1280.png") });
      }
      report.checks.push({ width, episodes: recomputed.episodes, states: recomputed.states,
        searchShown: expectedShown, longestPath: (longest.path || []).length });
      await page.close();
    }
    assert.deepEqual(report.errors, [], "artifact reports no browser errors");
    fs.writeFileSync(path.join(outDir, "cold_review_report.json"), JSON.stringify(report, null, 1));
    console.log(JSON.stringify({ session: report.session, rulesVersion: report.followThrough.rulesVersion,
      recomputed: report.followThrough.recomputed, examples: report.followThrough.examples }, null, 1));
    console.log("S-56 cold review: PASS (independent recount, state filter/search/reset, dated path selection, entry/episode separation, no current-time stamp, 1600/1280)");
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message, report }, null, 2)); process.exitCode = 1; });
