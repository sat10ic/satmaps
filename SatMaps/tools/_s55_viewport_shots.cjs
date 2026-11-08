/* S-55 audit: TRUE viewport shots of the EP board inside the Lab screen + styling checks.
 * CLI: node tools/_s55_viewport_shots.cjs <artifact.html> [outdir] */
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s55");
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
    await page.waitForTimeout(1500);
    // switch the Lab sub-nav to EP if present
    const ep = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button, a, .lab-subnav *, [role=tab]")]
        .find((x) => (x.textContent || "").trim().toUpperCase() === "EP");
      if (b) { b.click(); return true; }
      return false;
    });
    report.checks["ep_nav_" + w] = ep;
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(OUT, `s55-vp-${w}-p0.png`) });
    report.shots.push(`s55-vp-${w}-p0.png`);
    // styling + clipping checks on the board
    report.checks["board_" + w] = await page.evaluate(() => {
      const root = document.querySelector(".lab-ep") || document.querySelector("[data-ep-board]") || document.querySelector(".lab-board");
      if (!root) return { present: false };
      const btns = [...root.querySelectorAll("button")].slice(0, 4).map((b) => {
        const cs = getComputedStyle(b);
        return { text: (b.textContent || "").trim().slice(0, 24), bg: cs.backgroundColor, border: cs.borderStyle, font: cs.fontFamily.slice(0, 30) };
      });
      const overflowX = root.scrollWidth - root.clientWidth;
      const header = root.querySelector("h2, h3, .lab-h, header");
      return { present: true, rows: root.querySelectorAll(".lab-ep-row, .qc, tr, .ep-case, [data-event-id]").length,
               overflowX, buttons: btns, header: header ? header.textContent.trim().slice(0, 60) : null };
    });
    // one more viewport after scrolling the board area
    await page.evaluate(() => {
      const root = document.querySelector(".lab-ep") || document.querySelector(".lab-board");
      if (root && root.scrollIntoView) root.scrollIntoView({ block: "start" });
    });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(OUT, `s55-vp-${w}-p1.png`) });
    report.shots.push(`s55-vp-${w}-p1.png`);
    await page.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "s55_viewport_report.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
  process.exit(report.errors.length ? 1 : 0);
})();
