"use strict";

// Measure E11 paint latency and per-frame work from real UI controls on one immutable artifact.
// Synthetic helper stress is reported separately and is never treated as a frame pass.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const CAND = [
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"),
  "playwright",
];
for (const p of (process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)) CAND.push(path.join(p, "playwright"));
function playwright() {
  for (const candidate of CAND) { try { return require(candidate); } catch (_) {} }
  throw new Error("Playwright was not found in the configured workspace paths");
}

const artifact = path.resolve(process.argv[2] || "");
const outDir = path.resolve(process.argv[3] || "");
if (!process.argv[2] || !process.argv[3]) throw new Error("Usage: node tools/_s14f_perf_probe.cjs <artifact.html> <new-output-dir>");
if (!fs.existsSync(artifact)) throw new Error(`Artifact not found: ${artifact}`);
fs.mkdirSync(outDir, { recursive: true });
const sha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex");
const url = "file:///" + artifact.split(path.sep).join("/");

function summarize(values) {
  const sorted = values.slice().sort((a, b) => a - b);
  const at = (p) => sorted[Math.min(sorted.length - 1, Math.ceil(p * sorted.length) - 1)];
  return sorted.length ? { n: sorted.length, p50: at(0.5), p95: at(0.95), max: sorted[sorted.length - 1], samples: sorted } : { n: 0 };
}
function frameWork(paints) {
  return summarize(paints.flatMap(p => Array.isArray(p.frameSamples)
    ? p.frameSamples.map(frame => frame.totalMs)
    : (Array.isArray(p.frameWorkMs) ? p.frameWorkMs : [])));
}
async function settleFrameAccounting(page) {
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

(async () => {
  const { chromium } = playwright();
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  const errors = [], remotes = [];
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", e => errors.push(String(e))); 
  page.on("request", req => { const u = req.url(); if (!/^(file:|data:|blob:)/.test(u)) remotes.push(u); });
  try {
    const navStarted = Date.now();
    await page.goto(url, { waitUntil: "load", timeout: 180000 });
    const mapButton = page.locator('.viewmodes button[data-view="map"]');
    if (await mapButton.count() !== 1 || !(await mapButton.isVisible()) || !(await mapButton.isEnabled())) {
      throw new Error("Expected one visible, enabled Map navigation button");
    }
    await mapButton.click();
    await page.waitForFunction(() => !!document.querySelector(".hm-canvas") && !!window.__satmapsShadeStats, null, { timeout: 30000 });
    await page.locator("#btn-view-menu").click();
    const shade = page.locator("#cb-map-halftone");
    if (!(await shade.isVisible()) || !(await shade.isEnabled())) throw new Error("Halftone checkbox is not a visible, enabled user control");

    async function setShade(on) {
      const frameStart = await page.evaluate(() => (window.__satmapsShadeFrameTotals || []).length);
      if (on) await shade.check(); else await shade.uncheck();
      const expected = on ? "halftone" : "flat";
      await page.waitForFunction(mode => window.__satmapsShadeStats && window.__satmapsShadeStats.complete === true &&
        window.__satmapsShadeStats.mode === mode && (mode !== "halftone" || window.__satmapsShadeStats.dots > 0),
        expected, { timeout: 30000 });
      await settleFrameAccounting(page);
      return page.evaluate(start => ({ ...window.__satmapsShadeStats,
        frameSamples: (window.__satmapsShadeFrameTotals || []).slice(start) }), frameStart);
    }

    const firstOn = await setShade(true);
    const flat = [await setShade(false)];
    const halftone = [firstOn];
    for (let i = 0; i < 8; i++) {
      halftone.push(await setShade(true));
      flat.push(await setShade(false));
    }
    const onNow = await setShade(true);
    const coldStarted = Date.now();
    await page.reload({ waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => window.__satmapsShadeStats && window.__satmapsShadeStats.complete === true &&
      window.__satmapsShadeStats.mode === "halftone" && window.__satmapsShadeStats.dots > 0, null, { timeout: 30000 });
    await settleFrameAccounting(page);
    const coldFrameStart = 0;
    const cold = await page.evaluate(start => ({
      ...window.__satmapsShadeStats,
      frameSamples: (window.__satmapsShadeFrameTotals || []).slice(start),
      view: window.STATE && window.STATE.view,
      persistedFlag: localStorage.getItem("satmaps_map_shade"),
      canvas: (() => { const c = document.querySelector(".hm-canvas"); return c ? { width: c.width, height: c.height, cssWidth: c.clientWidth, cssHeight: c.clientHeight } : null; })(),
    }), coldFrameStart);
    const navigation = await page.evaluate(() => {
      const e = performance.getEntriesByType("navigation")[0];
      return { elapsedAfterNavMs: performance.now(), type: e && e.type }; 
    });
    const stress = await page.evaluate(() => {
      if (!window.vz || typeof window.vz.halftoneDots !== "function" || typeof window.vz.halftoneFill !== "function") return { available: false };
      const canvas = document.createElement("canvas");
      canvas.width = 900; canvas.height = 108;
      const ctx = canvas.getContext("2d");
      // 900×102 at 6px spacing yields about 2,500 points; actual count is recorded.
      const polygon = [{ x: 0, y: 0 }, { x: 900, y: 0 }, { x: 900, y: 102 }, { x: 0, y: 102 }];
      const options = { step: 6, alpha: 0.85, colour: "#414554", weight: () => 1 };
      const count = window.vz.halftoneDots(polygon, options).length;
      const times = [];
      for (let i = 0; i < 8; i++) {
        const start = performance.now();
        window.vz.halftoneFill(ctx, polygon, options);
        times.push(Math.round((performance.now() - start) * 100) / 100);
      }
      return { available: true, scope: "synthetic helper-only; not whole-map frame time", dots: count, timesMs: times };
    });
    const flatFrameSamples = flat.flatMap(p => p.frameSamples || []);
    const halftoneFrameSamples = halftone.flatMap(p => p.frameSamples || []);
    const coldFrameSamples = cold.frameSamples || [];
    const measuredFrames = flatFrameSamples.concat(halftoneFrameSamples, coldFrameSamples);
    const result = {
      artifact: path.basename(artifact), artifactSha256: sha256,
      viewport: { width: 1600, height: 1000 },
      loadedToMapRouteMs: Date.now() - navStarted,
      togglePaint: { flatLatencyMs: summarize(flat.map(x => x.totalMs)), halftoneLatencyMs: summarize(halftone.map(x => x.totalMs)),
        flatFrameAggregateMs: frameWork(flat), halftoneFrameAggregateMs: frameWork(halftone),
        flatCallbackWorkMs: summarize(flat.flatMap(x => x.frameWorkMs || [])),
        halftoneCallbackWorkMs: summarize(halftone.flatMap(x => x.frameWorkMs || [])),
        flatTiles: flat.at(-1)?.tiles, halftoneTiles: onNow.tiles, halftoneDots: onNow.dots },
      coldFlaggedPaint: { ...cold, callbackWorkSummaryMs: summarize(cold.frameWorkMs || []),
        frameAggregateSummaryMs: summarize(coldFrameSamples.map(frame => frame.totalMs)), probeElapsedMs: Date.now() - coldStarted, navigation },
      syntheticStress: stress,
      consoleErrors: errors, remoteRequests: remotes,
      budget: { source: "Implementation Guide Visual V1 Step 15", targetMsPerFrame: 16,
        measuredFrameSamples: measuredFrames.length,
        maxMeasuredFrameMs: measuredFrames.length ? Math.max(...measuredFrames.map(frame => frame.totalMs)) : null,
        pass: measuredFrames.length > 0 && measuredFrames.every(frame => frame.totalMs < 16),
        note: "Frames aggregate every staged-paint RAF callback sharing a timestamp; setup/allocation latency and paint latency are reported separately." },
    };
    fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(result, null, 2) + "\n");
    console.log(JSON.stringify({ artifactSha256: sha256, togglePaint: result.togglePaint, coldFlaggedPaint: result.coldFlaggedPaint,
      syntheticStress: result.syntheticStress, errors: errors.length, remoteRequests: remotes.length }, null, 2));
    if (errors.length || remotes.length) process.exitCode = 1;
  } finally {
    await context.close().catch(() => {});
    await browser.close().catch(() => {});
  }
})().catch(err => { console.error(err.stack || err); process.exitCode = 1; });
