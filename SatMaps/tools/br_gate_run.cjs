#!/usr/bin/env node
/* tools/br_gate_run.cjs — Gate BR (P3-36) runner. Orchestrator-run, playwright driver.
 *
 * Drives tools/br_gate_probe.js (the in-page IIFE) against the SHIPPED artifact
 * market_map_2026-09-22.html at three pinned viewports:
 *   1440x900 (the gate viewport, video-recorded first paint)
 *   1258x622 (the second pinned viewport)
 *   1600x1000 (the B5 geometry check: XP dial in the first screen)
 *
 * The probe recomputes every reference from window.DATA.breadth itself; this file
 * only boots the page, switches the view, and collects.
 *
 *   node tools/br_gate_run.cjs            (all three viewports)
 *   node tools/br_gate_run.cjs --no-video (skip the first-paint clip)
 *
 * Output: views/build_checkpoints/BR/{BR_gate_<vp>.png, BR_gate_results.json,
 *         BR_first_paint_<vp>.webm} + one JSON line per viewport on stdout.
 * Exit: 0 = every probe passed at every viewport, 1 = otherwise, 2 = could not run.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const REPO = path.resolve(__dirname, "..");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");
const OUTDIR = path.join(REPO, "views", "build_checkpoints", "BR");
const PROBE = fs.readFileSync(path.join(REPO, "tools", "br_gate_probe.js"), "utf8");

const NO_VIDEO = process.argv.indexOf("--no-video") >= 0;
const VIEWPORTS = [[1440, 900], [1258, 622], [1600, 1000]];

function sha256(p) {
  return crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
}

async function runOne(browser, width, height) {
  const label = width + "x" + height;
  const wantVideo = !NO_VIDEO && width === 1440;
  const ctx = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 1,
    recordVideo: wantVideo ? { dir: OUTDIR, size: { width, height } } : undefined,
  });
  // localStorage is unusable on file:// without this init script; the app reads
  // satmaps_view at boot (ui/js/app.js:256) and satmaps_mode (:236, default
  // `beginner`, whose s2 step SUPPRESSES every Pro view — render() :4719/:4725).
  // Both keys are set, or the breadth wrap is display:none and the treemap shows.
  await ctx.addInitScript(() => {
    try { localStorage.setItem("satmaps_mode", "pro"); } catch (e) {}
    try { localStorage.setItem("satmaps_view", "breadth"); } catch (e) {}
  });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text()); });
  page.on("pageerror", (e) => errs.push("pageerror: " + String(e)));

  const url = "file:///" + ARTIFACT.replace(/\\/g, "/");
  await page.goto(url, { waitUntil: "load", timeout: 180000 });

  const haveInstance = () =>
    !!(window.SatMapsBreadthCommand && window.SatMapsBreadthCommand.lastInstance && window.SatMapsBreadthCommand.lastInstance());
  let mounted = await page.waitForFunction(haveInstance, null, { timeout: 45000 }).then(() => true).catch(() => false);
  if (!mounted) {
    // fallback: click the breadth nav control, then re-wait
    await page.evaluate(() => {
      const b = [].slice.call(document.querySelectorAll("button,a,[role=tab]"))
        .filter((x) => /breadth/i.test(x.textContent || ""));
      if (b.length) b[0].click();
    });
    mounted = await page.waitForFunction(haveInstance, null, { timeout: 45000 }).then(() => true).catch(() => false);
  }
  await page.waitForTimeout(4000); // settle: paint + the 600ms clock sweep

  // proof the ACTIVE view is the breadth screen (not a hidden instance below the fold)
  const state = await page.evaluate(() => {
    const w = document.getElementById("breadthwrap");
    const m = document.getElementById("map");
    const root = w ? w.querySelector(".bc-root") : null;
    const r = root ? root.getBoundingClientRect() : null;
    return {
      bodyClass: document.body.className,
      wrapDisplay: w ? getComputedStyle(w).display : null,
      mapDisplay: m ? getComputedStyle(m).display : null,
      rootTop: r ? Math.round(r.top) : null, rootBottom: r ? Math.round(r.bottom) : null,
      scrollH: document.documentElement.scrollHeight,
      status: (document.getElementById("modestatus") || {}).textContent || null,
      caption: (w && w.querySelector(".view-caption")) ? w.querySelector(".view-caption").textContent : null,
    };
  });

  let probe = null, probeError = null;
  if (mounted) {
    try { probe = await page.evaluate(PROBE); }
    catch (e) { probeError = String(e); }
  }

  const shot = path.join(OUTDIR, "BR_gate_" + label + ".png");
  await page.screenshot({ path: shot, fullPage: false });

  let video = null;
  await ctx.close(); // flushes the video
  if (wantVideo) {
    try {
      const v = page.video();
      if (v) {
        const vp = await v.path();
        const dst = path.join(OUTDIR, "BR_first_paint_1440x900.webm");
        if (vp && fs.existsSync(vp)) { fs.copyFileSync(vp, dst); video = dst; }
      }
    } catch (e) { video = "video-error: " + String(e); }
  }

  return { viewport: label, mounted, state, probe, probeError, errors: errs, screenshot: shot, video };
}

(async () => {
  if (!fs.existsSync(OUTDIR)) fs.mkdirSync(OUTDIR, { recursive: true });
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  const all = [];
  let exit = 0;
  try {
    for (const [w, h] of VIEWPORTS) {
      const r = await runOne(browser, w, h);
      all.push(r);
      const active = !!(r.state && r.state.wrapDisplay === "block" && r.state.mapDisplay === "none");
      const ok = !!(r.probe && r.probe.pass) && r.mounted && r.errors.length === 0 && active;
      if (!ok) exit = 1;
      console.log(JSON.stringify({
        viewport: r.viewport, mounted: r.mounted, active_breadth_view: active, pass: ok,
        fail: r.probe ? r.probe.fail : null, probeError: r.probeError, errors: r.errors,
        state: r.state, checks: r.probe ? r.probe.checks : null, screenshot: r.screenshot, video: r.video,
      }));
    }
  } catch (e) {
    console.log(JSON.stringify({ fatal: String(e && e.stack || e) }));
    exit = 2;
  } finally {
    await browser.close();
  }
  const out = {
    tool: "tools/br_gate_run.cjs", gate: "BR", ran_utc: new Date().toISOString(),
    artifact: { path: "market_map_2026-09-22.html", bytes: fs.statSync(ARTIFACT).size, sha256: sha256(ARTIFACT) },
    probe: "tools/br_gate_probe.js", results: all, exit,
  };
  fs.writeFileSync(path.join(OUTDIR, "BR_gate_results.json"), JSON.stringify(out, null, 2));
  process.exit(exit);
})();
