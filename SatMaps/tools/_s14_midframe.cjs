/* tools/_s14_midframe.cjs — precise mid-flight stills + a short recording for S-14.
 * In-page canvas.toDataURL fires at the exact moment the effect is live (avoids
 * the PNG-encode latency that made the suite's timed screenshots land post-settle).
 * Reads only. CLI: node tools/_s14_midframe.cjs <artifact.html>
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const FILE = process.argv[2] || "market_map_preview_visual_v1_flow_mobile_key_20261001.html";
const ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const OUT = path.join(REPO, "views/audit/spec_s14/motion");
const VID = path.join(OUT, "_vid_tmp");
fs.mkdirSync(VID, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, recordVideo: { dir: VID, size: { width: 1600, height: 1000 } } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(4500);

  async function navFlow() {
    try {
      await page.click("#nav-more", { timeout: 3000 });
      await page.waitForTimeout(250);
      const item = await page.$('#nav-more-menu [data-screen="flow"]');
      if (item) { await item.click({ timeout: 2500 }); return "more"; }
    } catch (e) {}
    await page.evaluate(() => window.SATMAPS_EXPLORE.go("flow"));
    return "go";
  }

  // flow: mount, window 5D on Today, return armed for the force frame
  await navFlow(); await page.waitForTimeout(1500);
  await page.click("#nav-today", { timeout: 3000 }).catch(() => page.evaluate(() => window.SATMAPS_EXPLORE.goToday()));
  await page.waitForTimeout(450);
  await page.click('#cards-controls .modes button[data-period="5"]', { timeout: 3000 }).catch(() => {});
  await page.waitForTimeout(300);
  await page.evaluate(() => {
    window.__shot = null; window.__shotT = null;
    const t0 = performance.now();
    (function poll() {
      try {
        const i = window.SatMapsFlow.lastInstance();
        if (i && i.force) {
          const c = document.querySelector("#bubblewrap canvas.bf-canvas");
          if (c) { window.__shot = c.toDataURL("image/png"); window.__shotT = Math.round(performance.now() - t0); return; }
        }
      } catch (e) {}
      if (performance.now() - t0 > 10000) return;
      setTimeout(poll, 20);
    })();
  });
  await navFlow();
  await page.waitForFunction(() => window.__shot !== null, { timeout: 12000 }).catch(() => {});
  const fShot = await page.evaluate(() => ({ t: window.__shotT, data: window.__shot }));
  if (fShot && fShot.data) {
    fs.writeFileSync(path.join(OUT, "flow_midflight_canvas.png"), Buffer.from(fShot.data.split(",")[1], "base64"));
  }
  await page.waitForTimeout(2500);

  // breadth: first mount, heartbeat frame at ~ +700ms after the canvas appears
  await page.evaluate(() => {
    window.__hshot = null; window.__hshotT = null;
    const t0 = performance.now();
    (function wait() {
      const c = document.querySelector('#breadthwrap canvas[data-instr="heartbeat"]');
      if (c) {
        const a = performance.now();
        (function snap() {
          if (performance.now() - a >= 700) { window.__hshot = c.toDataURL("image/png"); window.__hshotT = Math.round(performance.now() - a); return; }
          setTimeout(snap, 20);
        })();
        return;
      }
      if (performance.now() - t0 > 10000) return;
      setTimeout(wait, 20);
    })();
  });
  await page.click('#satmaps-view-nav button[data-view="breadth"]', { timeout: 5000 }).catch(() => page.evaluate(() => window.SATMAPS_EXPLORE.go("breadth")));
  await page.waitForFunction(() => window.__hshot !== null, { timeout: 12000 }).catch(() => {});
  const hShot = await page.evaluate(() => ({ t: window.__hshotT, data: window.__hshot }));
  if (hShot && hShot.data) {
    fs.writeFileSync(path.join(OUT, "breadth_drawin_canvas.png"), Buffer.from(hShot.data.split(",")[1], "base64"));
  }
  await page.waitForTimeout(1500);
  await page.close();
  await ctx.close();
  const vids = fs.readdirSync(VID).filter((f) => f.endsWith(".webm"));
  if (vids.length) {
    fs.renameSync(path.join(VID, vids[0]), path.join(OUT, "s14_effects_recording.webm"));
    fs.rmSync(VID, { recursive: true, force: true });
  }
  console.log(JSON.stringify({ flowShotAtMs: fShot && fShot.t, breadthShotAtMs: hShot && hShot.t, video: vids.length ? "s14_effects_recording.webm" : null, errors: errs.slice(0, 5) }, null, 1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
