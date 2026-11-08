/* S-51 audit viewport shots: open the ABDL drawer in the staged artifact and capture
 * true viewport screenshots while scrolling through the S-51 panel (resolves the
 * element-screenshot question from the 12:14 fire). Read-only; foreground only.
 * CLI: node tools/_s51_viewport_shots.cjs <artifact.html> [outdir] */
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s51");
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
    // open the drawer for ABDL through the product's own opener
    await page.evaluate(() => { try { window.openDrawer("ABDL"); } catch (e) {} });
    await page.waitForTimeout(1200);
    report.checks["drawer_" + w] = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      const open = d ? d.classList.contains("open") : false;
      const panel = document.querySelector("#drawer .d-details-content, #d-details-content");
      const secs = panel ? panel.querySelectorAll("section, .d-section, details").length : 0;
      return { open, panelFound: !!panel, sectionCount: secs, panelHeight: panel ? panel.scrollHeight : null };
    });
    // capture the drawer panel across its scroll range as true viewport shots;
    // auto-detect the tallest scrollable container inside the drawer
    const ok = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      if (!d) return false;
      let best = null, bestSh = 0;
      for (const el of [d, ...d.querySelectorAll("*")]) {
        const sh = el.scrollHeight || 0, ch = el.clientHeight || 0;
        if (sh > ch + 40 && sh > bestSh) { best = el; bestSh = sh; }
      }
      if (!best) return false;
      best.setAttribute("data-s51-scroll", "1");
      return true;
    });
    report.checks["scrollTarget_" + w] = ok;
    // anchor directly to the S-51 panel by its own text, then capture it in-viewport
    await page.evaluate(() => {
      const d = document.getElementById("drawer");
      if (d) d.querySelectorAll("details").forEach((x) => { x.open = true; });
    });
    await page.waitForTimeout(400);
    // the S-51 explanation panel opens via the product's own "Explain this setup" control
    const clicked = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      if (!d) return false;
      const btn = [...d.querySelectorAll("button, a, summary")].find((b) => /explain/i.test(b.textContent || ""));
      if (btn) { btn.click(); return true; }
      return false;
    });
    report.checks["explain_" + w] = clicked;
    await page.waitForTimeout(1000);
    const anchored = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      if (!d) return false;
      const el = [...d.querySelectorAll("*")].find((e) => (e.innerText || "").includes("Source labels") && (e.innerText || "").includes("Context"));
      if (!el) return false;
      el.scrollIntoView({ block: "start" });
      return true;
    });
    report.checks["anchor_" + w] = anchored;
    await page.waitForTimeout(400);
    for (let i = 0; i < 2; i++) {
      if (i > 0) {
        await page.evaluate(() => {
          const d = document.getElementById("drawer");
          const el = [...d.querySelectorAll("*")].find((e) => (e.innerText || "").includes("Source labels") && (e.innerText || "").includes("Context"));
          if (el && el.scrollIntoView) el.scrollIntoView({ block: "start" });
          const sc = document.querySelector("[data-s51-scroll]");
          if (sc) sc.scrollTop = sc.scrollTop + 620;
        });
        await page.waitForTimeout(400);
      }
      const f = path.join(OUT, `s51-panel-ABDL-${w}-p${i}.png`);
      await page.screenshot({ path: f });
      report.shots.push(path.basename(f));
    }
    const shots = await page.evaluate(() => {
      const p = document.querySelector("[data-s51-scroll]");
      if (!p) return 0;
      p.scrollTop = 0;
      return Math.ceil((p.scrollHeight || 0) / 700);
    });
    const n = Math.min(Math.max(shots, 1), 6);
    for (let i = 0; i < n; i++) {
      await page.evaluate((i) => {
        const p = document.querySelector("[data-s51-scroll]");
        if (p) p.scrollTop = i * 700;
      }, i);
      await page.waitForTimeout(350);
      const f = path.join(OUT, `s51-viewport-ABDL-${w}-p${i}.png`);
      await page.screenshot({ path: f });
      report.shots.push(path.basename(f));
    }
    await page.close();
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "s51_viewport_report.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
  process.exit(report.errors.length ? 1 : 0);
})();
