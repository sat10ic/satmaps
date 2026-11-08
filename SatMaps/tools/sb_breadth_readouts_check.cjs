#!/usr/bin/env node
"use strict";

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const playwrightCandidates = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
let playwright;
for (const candidate of playwrightCandidates) {
  try { playwright = require(candidate); break; } catch (_) {}
}
if (!playwright) throw new Error("playwright not found");

const [artifactArg, wave] = process.argv.slice(2);
if (!artifactArg || !wave || !/^[a-z0-9_-]+$/i.test(wave)) {
  console.error("usage: node tools/sb_breadth_readouts_check.cjs <artifact.html> <wave_id>");
  process.exit(2);
}
const artifact = path.resolve(REPO, artifactArg);
const outDir = path.join(REPO, "views", "audit", wave, "breadth-readouts");
if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
if (fs.existsSync(outDir)) throw new Error("refusing to overwrite evidence directory: " + outDir);

function embeddedData(html) {
  const marker = "const DATA = window.DATA = ";
  const start = html.indexOf(marker);
  if (start < 0) throw new Error("embedded DATA assignment not found");
  const from = start + marker.length;
  let depth = 0, inString = false, escaped = false;
  for (let i = from; i < html.length; i++) {
    const ch = html[i];
    if (inString) {
      if (escaped) escaped = false;
      else if (ch === "\\") escaped = true;
      else if (ch === '"') inString = false;
    } else if (ch === '"') inString = true;
    else if (ch === "{") depth++;
    else if (ch === "}" && --depth === 0) return JSON.parse(html.slice(from, i + 1));
  }
  throw new Error("embedded DATA object is unterminated");
}
function fmtXp(value) { return typeof value === "number" && Number.isFinite(value) ? value.toFixed(2) : "n/a"; }
function fmtCount(value) { return typeof value === "number" && Number.isFinite(value) ? String(value) : "n/a"; }
function expectedReadouts(breadth, index) {
  const date = breadth.dates[index] || "—";
  return {
    xp: `Selected ${date} · XP ${fmtXp((breadth.series.xp || [])[index])}`,
    river: `Selected ${date} · advances ${fmtCount((breadth.series.advances || [])[index])} · declines ${fmtCount((breadth.series.declines || [])[index])} instruments`,
  };
}

const html = fs.readFileSync(artifact, "utf8");
const payload = embeddedData(html);
const breadth = payload.breadth;
if (!breadth || !Array.isArray(breadth.dates) || !breadth.dates.length || !breadth.series) {
  throw new Error("artifact lacks dated Breadth series");
}
const report = {
  artifact: path.relative(REPO, artifact).replace(/\\/g, "/"),
  artifactSha256: crypto.createHash("sha256").update(html).digest("hex").toUpperCase(),
  canonicalSession: breadth.dates[breadth.dates.length - 1],
  viewportCases: [],
  pageErrors: [],
  consoleErrors: [],
  remoteRequests: [],
  failures: [],
};
fs.mkdirSync(outDir, { recursive: true });
const fileUrl = "file:///" + artifact.replace(/\\/g, "/");

async function verifyViewport(name, width, height) {
  const browser = await playwright.chromium.launch({ headless: true });
  const item = { name, viewport: { width, height }, interactions: [] };
  report.viewportCases.push(item);
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on("pageerror", error => report.pageErrors.push(`${name}: ${String(error.message).slice(0, 400)}`));
  page.on("console", msg => { if (msg.type() === "error") report.consoleErrors.push(`${name}: ${msg.text().slice(0, 400)}`); });
  page.on("request", request => {
    const url = request.url();
    if (!url.startsWith("file://") && !url.startsWith("data:") && !url.startsWith("blob:")) report.remoteRequests.push(`${name}: ${url.slice(0, 200)}`);
  });
  try {
    await page.goto(fileUrl, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined", null, { timeout: 180000 });
    await page.locator('.viewmodes button[data-view="breadth"]').click();
    await page.waitForFunction(() => {
      const wrap = document.getElementById("breadthwrap");
      return !!(wrap && wrap.querySelector(".bc-root") && wrap.getBoundingClientRect().width > 0);
    }, null, { timeout: 15000 });
    await page.waitForFunction(() => {
      const date = document.querySelector("#breadthwrap .bc-date");
      const xp = document.querySelector("#breadthwrap .bc-block-xp .bc-current-readout");
      const river = document.querySelector("#breadthwrap .bc-advanced-river .bc-current-readout");
      return !!(date && date.textContent.trim() && xp && xp.textContent.trim() && river && river.textContent.trim());
    }, null, { timeout: 15000 });
    await page.waitForTimeout(350);

    const selectors = {
      date: "#breadthwrap .bc-date",
      xp: "#breadthwrap .bc-block-xp .bc-current-readout",
      river: "#breadthwrap .bc-advanced-river .bc-current-readout",
      heartbeat: '#breadthwrap canvas[data-instr="heartbeat"]',
    };
    const initial = await page.evaluate(sel => ({
      date: document.querySelector(sel.date)?.textContent.trim() || "",
      xp: document.querySelector(sel.xp)?.textContent.trim() || "",
      river: document.querySelector(sel.river)?.textContent.trim() || "",
    }), selectors);
    const initialIndex = breadth.dates.indexOf(initial.date);
    const initialExpected = initialIndex >= 0 ? expectedReadouts(breadth, initialIndex) : null;
    const initialOk = !!initialExpected && initial.xp === initialExpected.xp && initial.river === initialExpected.river;
    item.interactions.push({ kind: "live selected session", selectedIndex: initialIndex, expected: initialExpected,
      actual: { xp: initial.xp, river: initial.river }, ok: initialOk });
    if (!initialOk) report.failures.push(`${name}: live selected-session values do not match embedded Breadth series`);
    await page.screenshot({ path: path.join(outDir, `${name}-live.png`), fullPage: false });

    const heartbeat = page.locator(selectors.heartbeat);
    await heartbeat.scrollIntoViewIfNeeded();
    const heartbeatRect = await heartbeat.boundingBox();
    const scrollY = await page.evaluate(() => window.scrollY);
    const targetIndex = Math.min(30, breadth.dates.length - 2);
    const targetDate = breadth.dates[targetIndex];
    if (!heartbeatRect || heartbeatRect.width <= 0 || heartbeatRect.height <= 0 || targetIndex < 1) {
      report.failures.push(`${name}: heartbeat canvas or suitable dated scrub target unavailable`);
    } else {
      const x = heartbeatRect.x + heartbeatRect.width * (targetIndex + 0.5) / breadth.dates.length;
      const y = heartbeatRect.y + heartbeatRect.height / 2;
      await page.mouse.move(x, y);
      await page.mouse.down();
      try {
        await page.mouse.move(x + 0.25, y);
        await page.waitForFunction(expected => document.querySelector("#breadthwrap .bc-date")?.textContent.trim() === expected,
          targetDate, { timeout: 5000 });
        const pointer = await page.evaluate(sel => ({
          date: document.querySelector(sel.date)?.textContent.trim() || "",
          xp: document.querySelector(sel.xp)?.textContent.trim() || "",
          river: document.querySelector(sel.river)?.textContent.trim() || "",
        }), selectors);
        const expected = expectedReadouts(breadth, targetIndex);
        const ok = pointer.date === targetDate && pointer.xp === expected.xp && pointer.river === expected.river;
        item.interactions.push({ kind: "real heartbeat pointer scrub while held", scrollY, selectedIndex: targetIndex, expected,
          actual: pointer, ok });
        if (!ok) report.failures.push(`${name}: pointer scrub readouts differ from source at ${targetDate}`);
        await page.screenshot({ path: path.join(outDir, `${name}-scrub-held.png`), fullPage: false });
      } finally {
        await page.mouse.up();
      }
      const liveDate = breadth.dates[breadth.dates.length - 1];
      await page.waitForFunction(expected => document.querySelector("#breadthwrap .bc-date")?.textContent.trim() === expected,
        liveDate, { timeout: 5000 });
      const reset = await page.evaluate(sel => ({
        date: document.querySelector(sel.date)?.textContent.trim() || "",
        xp: document.querySelector(sel.xp)?.textContent.trim() || "",
        river: document.querySelector(sel.river)?.textContent.trim() || "",
      }), selectors);
      const liveExpected = expectedReadouts(breadth, breadth.dates.length - 1);
      const resetOk = reset.date === liveDate && reset.xp === liveExpected.xp && reset.river === liveExpected.river;
      item.interactions.push({ kind: "pointer release restores live", expected: liveExpected, actual: reset, ok: resetOk });
      if (!resetOk) report.failures.push(`${name}: pointer release did not restore the live session`);
      await page.screenshot({ path: path.join(outDir, `${name}-scrub-reset.png`), fullPage: false });

      await page.locator(selectors.heartbeat).focus();
      const prevIndex = breadth.dates.length - 2;
      await page.keyboard.press("ArrowLeft");
      await page.waitForFunction(expectedDate => document.querySelector("#breadthwrap .bc-date")?.textContent.trim() === expectedDate,
        breadth.dates[prevIndex], { timeout: 5000 });
      const keyboard = await page.evaluate(sel => ({
        date: document.querySelector(sel.date)?.textContent.trim() || "",
        xp: document.querySelector(sel.xp)?.textContent.trim() || "",
        river: document.querySelector(sel.river)?.textContent.trim() || "",
      }), selectors);
      const keyboardExpected = expectedReadouts(breadth, prevIndex);
      const keyboardOk = keyboard.date === breadth.dates[prevIndex] && keyboard.xp === keyboardExpected.xp && keyboard.river === keyboardExpected.river;
      item.interactions.push({ kind: "real heartbeat ArrowLeft", selectedIndex: prevIndex, expected: keyboardExpected,
        actual: keyboard, ok: keyboardOk });
      if (!keyboardOk) report.failures.push(`${name}: keyboard scrub readouts differ from source at ${breadth.dates[prevIndex]}`);
      await page.screenshot({ path: path.join(outDir, `${name}-keyboard.png`), fullPage: false });
    }
  } catch (error) {
    item.error = String(error && error.stack || error).slice(0, 1200);
    report.failures.push(`${name}: ${String(error && error.message || error)}`);
  } finally {
    await context.close().catch(() => {});
    await browser.close().catch(() => {});
  }
}

(async () => {
  await verifyViewport("desktop-1600x1000", 1600, 1000);
  await verifyViewport("laptop-1280x800", 1280, 800);
  report.ok = report.failures.length === 0 && report.pageErrors.length === 0 &&
    report.consoleErrors.length === 0 && report.remoteRequests.length === 0;
  fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify({ ok: report.ok, artifactSha256: report.artifactSha256,
    states: report.viewportCases.map(v => ({ name: v.name, interactions: v.interactions.length, error: !!v.error })),
    failures: report.failures, pageErrors: report.pageErrors.length, consoleErrors: report.consoleErrors.length,
    remoteRequests: report.remoteRequests.length, report: path.relative(REPO, path.join(outDir, "report.json")) }, null, 2));
  if (!report.ok) process.exitCode = 1;
})().catch(error => {
  report.fatalError = String(error && error.stack || error);
  report.ok = false;
  fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 2) + "\n");
  console.error(error);
  process.exitCode = 1;
});
