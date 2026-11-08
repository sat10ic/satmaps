/* S-56 orchestrator audit: TRUE viewport shots of the EP follow-through view + checks.
 * CLI: node tools/_s56_viewport_shots.cjs <artifact.html> [outdir] */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
  "playwright"];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s56");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { shots: [], errors: [], checks: {} };
  for (const [w, h] of [[1600, 1000], [1280, 800]]) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    page.on("pageerror", (e) => report.errors.push(String(e.message)));
    page.on("console", (m) => { if (m.type() === "error") report.errors.push(m.text()); });
    await page.goto(URLF(process.argv[2]));
    await page.waitForTimeout(2500);
    await page.evaluate(() => { try { window.SATMAPS_EXPLORE.go("lab"); } catch (e) {} });
    await page.waitForTimeout(1200);
    const ep = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button, a, .lab-subnav *, [role=tab]")]
        .find((x) => (x.textContent || "").trim().toUpperCase() === "EP");
      if (b) { b.click(); return true; }
      return false;
    });
    await page.waitForTimeout(1200);
    const ft = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button, a, [role=tab], .lab-ep *")]
        .find((x) => /FOLLOW[\s-]*THROUGH/i.test((x.textContent || "").trim()) && x.tagName !== "P" && x.tagName !== "TD" && x.tagName !== "SPAN");
      if (b) { b.click(); return b.textContent.trim().slice(0, 30); }
      return null;
    });
    report.checks["nav_" + w] = { ep, ft };
    await page.waitForTimeout(1200);
    await page.screenshot({ path: path.join(OUT, `s56-vp-${w}-p0.png`) });
    report.shots.push(`s56-vp-${w}-p0.png`);
    report.checks["view_" + w] = await page.evaluate(() => {
      const root = document.querySelector(".lab-ep-ft") || document.querySelector("[data-ep-ft]") || document.querySelector(".lab-ep");
      if (!root) return { present: false };
      const rows = root.querySelectorAll("[data-episode-id], .lab-ep-ft-row, tr").length;
      const labels = [...root.querySelectorAll(".lab-ep-ft-state, [data-state]")].slice(0, 6).map((x) => (x.getAttribute("data-state") || x.textContent || "").trim().slice(0, 24));
      return { present: true, rows, overflowX: root.scrollWidth - root.clientWidth, labels };
    });
    await page.evaluate(() => {
      const root = document.querySelector(".lab-ep-ft") || document.querySelector(".lab-ep");
      if (root && root.scrollIntoView) root.scrollIntoView({ block: "start" });
    });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(OUT, `s56-vp-${w}-p1.png`) });
    report.shots.push(`s56-vp-${w}-p1.png`);
    await page.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "s56_viewport_report.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
  process.exit(report.errors.length ? 1 : 0);
})();
