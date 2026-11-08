#!/usr/bin/env node
"use strict";

// Compare a normal Track visit with a cold reload of the persisted Record route.
// Uses visible UI controls only; reports lexical cache/data state for diagnosis.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const zlib = require("zlib");
const REPO = path.resolve(__dirname, "..");
const arg = process.argv[2];
if (!arg) throw new Error("usage: node tools/sb_track_boot_check.cjs <artifact.html> <wave>");
const artifact = path.isAbsolute(arg) ? arg : path.join(REPO, arg);
const selfTest = process.argv.includes("--self-test");
const wave = selfTest ? "track-boot-contract-self-test" : process.argv[3] || "track-boot-check";
const hash = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
function readEmbeddedData(html) {
  const marker = "const DATA = window.DATA = ";
  const startAt = html.indexOf(marker);
  if (startAt < 0) throw new Error("artifact lacks embedded DATA object");
  const start = startAt + marker.length;
  let depth = 0, inString = false, escaped = false, end = start;
  for (; end < html.length; end++) {
    const ch = html[end];
    if (inString) {
      if (escaped) escaped = false;
      else if (ch === "\\") escaped = true;
      else if (ch === '"') inString = false;
    } else if (ch === '"') inString = true;
    else if (ch === "{") depth++;
    else if (ch === "}" && --depth === 0) { end++; break; }
  }
  if (depth !== 0) throw new Error("unterminated embedded DATA object");
  return JSON.parse(html.slice(start, end));
}
const embeddedData = readEmbeddedData(fs.readFileSync(artifact, "utf8"));
if (typeof embeddedData.trackRecordGz !== "string") throw new Error("artifact lacks trackRecordGz source payload");
const expectedDoc = JSON.parse(zlib.gunzipSync(Buffer.from(embeddedData.trackRecordGz, "base64")).toString("utf8"));
if (expectedDoc.schema !== 3 || !Array.isArray(expectedDoc.days) || !expectedDoc.days.length) throw new Error("invalid schema-3 Track source oracle");
const candidates = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => candidates.push(path.join(p, "playwright")));
let pw;
for (const p of candidates) { try { pw = require(p); break; } catch (_) {} }
if (!pw) throw new Error("playwright not found");
const outDir = path.join(REPO, "views", "audit", wave, "track-boot");
if (!selfTest) {
  if (fs.existsSync(outDir)) throw new Error("refusing to overwrite Track boot evidence: " + outDir);
  fs.mkdirSync(outDir, { recursive: true });
}
const report = { artifact: path.resolve(artifact), artifactSha256: hash, wave, startedAt: new Date().toISOString(), stages: [], errors: [], remoteRequests: [] };
let browser = null;

async function facts(page, stage) {
  return page.evaluate((name) => {
    const wrap = document.getElementById("trackwrap"), body = document.getElementById("tr-tbody");
    const cache = typeof TRACK_CACHE === "undefined" ? null : TRACK_CACHE;
    const data = typeof DATA === "undefined" ? null : DATA;
    const state = typeof STATE === "undefined" ? null : STATE;
    const rows = body ? [...body.querySelectorAll("tr")].map(tr => tr.innerText.trim()).filter(Boolean) : [];
    const r = wrap && wrap.getBoundingClientRect();
    return {
      stage: name, readyState: document.readyState,
      route: window.SATMAPS_EXPLORE?.currentScreen?.() || null,
      stateView: state?.view || null, storedScreen: localStorage.getItem("satmaps_screen"), storedView: localStorage.getItem("satmaps_view"),
      exploreShell: document.getElementById("today-hero-layout")?.classList.contains("is-explore") || false,
      todayDisplay: getComputedStyle(document.getElementById("today")).display,
      host: r ? { display: getComputedStyle(wrap).display, top: r.top, bottom: r.bottom, width: r.width, height: r.height, inViewport: r.bottom > 0 && r.top < innerHeight } : null,
      dataSession: data?.session || null, trackPayloadChars: typeof data?.trackRecordGz === "string" ? data.trackRecordGz.length : null,
      cache: cache ? { state: cache.state, reason: cache.reason || null, decodes: cache.decodes, docDays: Array.isArray(cache.doc?.days) ? cache.doc.days.length : null, sessionEnd: cache.doc?.session_end || null } : null,
      headline: document.getElementById("tr-headline")?.innerText.trim() || "", freshness: document.getElementById("tr-fresh")?.innerText.trim() || "",
      dayButtons: document.querySelectorAll("#tr-days button").length, selectedDay: document.querySelector("#tr-days button[aria-pressed=true]")?.innerText.trim() || null,
      tableRows: rows.length, tableSamples: rows.slice(0, 4), tableText: body?.innerText.trim().slice(0, 800) || "",
      selectedDate: document.querySelector("#tr-days button[aria-pressed=true]")?.dataset.day || null,
      tableFamilies: rows.reduce((out, row) => { const family = row.split("\t")[1]; if (family) out[family] = (out[family] || 0) + 1; return out; }, {}),
      staleBanner: document.getElementById("tr-stale-banner")?.innerText.trim() || ""
    };
  }, stage);
}

function validateStage(facts, payload = expectedDoc, buildSession = embeddedData.session) {
  const problems = [];
  const day = payload.days.find((d) => d.d === facts.selectedDate);
  if (!facts.cache || facts.cache.state !== "ok") problems.push("Track cache not ok");
  if (!day) problems.push("selected date absent from embedded Track payload");
  if (facts.cache?.docDays !== payload.days.length) problems.push("decoded day count differs from embedded payload");
  if (facts.cache?.sessionEnd !== payload.session_end) problems.push("decoded session end differs from embedded payload");
  if (day && facts.tableRows !== day.entries?.length) problems.push("rendered row count differs from selected payload day");
  if (day && !sameCountMap(facts.tableFamilies, day.families)) problems.push("rendered family counts differ from selected payload day");
  if (buildSession && payload.session_end < buildSession && day && !String(facts.staleBanner || "").includes(payload.session_end)) problems.push("stale-record note does not name payload session end");
  if (buildSession && payload.session_end >= buildSession && facts.staleBanner) problems.push("fresh Track payload is incorrectly labeled stale");
  return problems;
}
function sameCountMap(left, right) {
  const keys = [...new Set([...Object.keys(left || {}), ...Object.keys(right || {})])].sort();
  return keys.every((key) => (left || {})[key] === (right || {})[key]);
}

const oracleDay = expectedDoc.days.find((d) => Array.isArray(d.entries) && d.entries.length > 0);
const oracleFixture = {
  cache: { state: "ok", docDays: expectedDoc.days.length, sessionEnd: expectedDoc.session_end },
  selectedDate: oracleDay?.d || null,
  tableRows: oracleDay?.entries.length || 0,
  tableFamilies: oracleDay?.families || {},
  staleBanner: "Track record ends " + expectedDoc.session_end
};
const freshPayloadFixture = { ...expectedDoc, session_end: embeddedData.session };
const freshOracleFixture = { ...oracleFixture, cache: { ...oracleFixture.cache, sessionEnd: freshPayloadFixture.session_end }, staleBanner: "" };
const oracleContractTests = {
  validSourceBackedFixture: validateStage(oracleFixture).length === 0,
  missingCacheRejected: validateStage({ ...oracleFixture, cache: null }).length > 0,
  emptyRowsRejected: validateStage({ ...oracleFixture, tableRows: 0 }).length > 0,
  freshPayloadDoesNotRequireStaleBadge: validateStage(freshOracleFixture, freshPayloadFixture, embeddedData.session).length === 0,
  freshPayloadRejectsStaleBadge: validateStage({ ...freshOracleFixture, staleBanner: "Stale · record ends 2026-09-22" }, freshPayloadFixture, embeddedData.session).some((p) => p.includes("incorrectly labeled stale"))
};
if (selfTest) {
  const ok = Object.values(oracleContractTests).every(Boolean);
  console.log(JSON.stringify({ oracleContractTests, pass: ok }, null, 2));
  process.exit(ok ? 0 : 1);
}

(async () => {
  try {
    browser = await pw.chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    page.on("console", m => { if (m.type() === "error") report.errors.push("console: " + m.text()); });
    page.on("pageerror", e => report.errors.push("page: " + e.message));
    page.on("request", r => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url()); });
    await page.goto("file:///" + artifact.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => [...document.querySelectorAll("#cards-map-slot .card")].some(e => e.getBoundingClientRect().width > 0), null, { timeout: 180000 });
    const track = page.locator('#satmaps-primary-nav button[data-view="track"]:visible');
    if (await track.count() !== 1) {
      const more = page.locator("#nav-more");
      if (!(await more.isVisible())) throw new Error("Track route control is not visibly reachable");
      await more.click();
      const menuTrack = page.locator('#nav-more-menu button[data-screen="record"]:visible');
      if (await menuTrack.count() !== 1) throw new Error("More menu lacks one visible Track route control");
      await menuTrack.click();
    } else await track.click();
    await page.waitForFunction(() => window.SATMAPS_EXPLORE?.currentScreen?.() === "record" && typeof STATE !== "undefined" && STATE.view === "track", null, { timeout: 30000 });
    await page.waitForFunction(() => typeof TRACK_CACHE !== "undefined" && ["ok", "error"].includes(TRACK_CACHE.state), null, { timeout: 30000 });
    await page.waitForTimeout(300);
    report.stages.push(await facts(page, "ordinary-visible-Track"));
    report.stages[0].oracleProblems = validateStage(report.stages[0]);
    await page.screenshot({ path: path.join(outDir, "ordinary-visible-track.png"), fullPage: false });

    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && window.SATMAPS_EXPLORE?.currentScreen?.() === "record", null, { timeout: 30000 });
    await page.waitForTimeout(1800);
    report.stages.push(await facts(page, "cold-reloaded-Record"));
    report.stages[1].oracleProblems = validateStage(report.stages[1]);
    await page.screenshot({ path: path.join(outDir, "cold-reloaded-record.png"), fullPage: false });
  } catch (e) {
    report.errors.push(e && e.stack || String(e));
  } finally {
    if (browser) { try { await browser.close(); } catch (_) {} }
    report.finishedAt = new Date().toISOString();
    report.comparison = report.stages.length === 2 ? {
      ordinaryCache: report.stages[0].cache?.state || null,
      reloadCache: report.stages[1].cache?.state || null,
      ordinaryRows: report.stages[0].tableRows,
      reloadRows: report.stages[1].tableRows,
      reloadHostInViewport: report.stages[1].host?.inViewport || false,
      dataPayloadChars: report.stages[1].trackPayloadChars
    } : null;
    report.oracleContractTests = oracleContractTests;
    report.stageComparisonsEqual = report.stages.length === 2 && ["cache", "selectedDate", "tableRows", "tableFamilies", "headline", "freshness"].every((key) => JSON.stringify(report.stages[0][key]) === JSON.stringify(report.stages[1][key]));
    report.pass = report.errors.length === 0 && report.remoteRequests.length === 0 && report.stages.length === 2
      && Object.values(oracleContractTests).every(Boolean)
      && report.stages.every((stage) => stage.oracleProblems?.length === 0)
      && report.stageComparisonsEqual;
    fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 2));
    console.log(JSON.stringify({ artifactSha256: hash, stages: report.stages.map(s => ({ name: s.stage, cache: s.cache, tableRows: s.tableRows, headline: s.headline })), errors: report.errors, remoteRequests: report.remoteRequests.length, report: path.relative(REPO, path.join(outDir, "report.json")).replace(/\\/g, "/") }, null, 2));
    process.exitCode = report.pass ? 0 : 1;
  }
})();
