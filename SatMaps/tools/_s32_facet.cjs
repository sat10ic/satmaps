/* S-32 facet probe: SETUPS screen on the staging artifact (disabled state) and the
 * fixture-injected copy (payload state). Read-only; foreground only.
 * CLI: node tools/_s32_facet.cjs <staging.html> <staging_live.html> [outdir]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const OUT = path.resolve(REPO, process.argv[4] || "views/audit/s32");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const report = { cases: [], failures: [], consoleErrors: [] };

  async function run(label, file, expectBadge) {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
    page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
    await page.goto(URLF(file), { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 120000 });
    // navigate to SETUPS via the primary nav
    const nav = await page.evaluate(() => {
      const b = [...document.querySelectorAll("button, .nav button, nav button")]
        .find((x) => (x.textContent || "").trim().toUpperCase() === "SETUPS");
      if (b) { b.click(); return "clicked"; }
      return "no nav button";
    });
    await page.waitForTimeout(1600);
    const state = await page.evaluate(() => {
      const f = document.getElementById("live-facet");
      if (!f) return { present: false };
      const badge = f.querySelector(".lf-badge");
      return {
        present: true,
        visible: f.offsetHeight > 0 && !f.hidden,
        badge: badge ? badge.textContent.trim() : null,
        summaryTabindex: (() => { const s = f.querySelector(".lf-details summary"); return s ? s.getAttribute("tabindex") : null; })(),
        summaryFocused: (() => { const s = f.querySelector(".lf-details summary"); return s ? (document.activeElement === s) : null; })(),
        rows: f.querySelectorAll(".lf-table tbody tr").length,
        text: (f.innerText || "").slice(0, 260),
      };
    });
    await page.screenshot({ path: path.join(OUT, label + "_viewport.png") });
    const clip = await page.evaluate(() => {
      const f = document.getElementById("live-facet");
      if (!f) return null;
      const r = f.getBoundingClientRect();
      return { x: Math.max(0, r.x - 6), y: Math.max(0, r.y - 6), width: Math.min(r.width + 12, 1590), height: Math.min(r.height + 12, 980) };
    });
    if (clip) await page.screenshot({ path: path.join(OUT, label + "_facet.png"), clip });
    report.cases.push({ label, file: path.basename(file), nav, state, errors: errs });
    if (!state.present || !state.visible) report.failures.push(label + ": facet not visible");
    if (expectBadge === "AUTO") {
      const adm = await page.evaluate(() => ((window.LIVE_SHORTLIST || {}).source || {}).admissibility || null);
      const map = { research_only: "RESEARCH ONLY", delayed: "DELAYED" };
      const derived = map[adm] || null;
      if (!derived || state.badge !== derived) report.failures.push(label + ": badge " + state.badge + " != derived " + derived + " (admissibility=" + adm + ")");
    } else if (expectBadge && state.badge !== expectBadge) report.failures.push(label + ": badge " + state.badge + " != " + expectBadge);
    report.consoleErrors.push(...errs.map((e) => label + ": " + e));
    await ctx.close();
  }

  await run("disabled", process.argv[2], "DISABLED");
  await run("payload", process.argv[3], "AUTO");
  await browser.close();
  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ failures: report.failures, consoleErrors: report.consoleErrors,
    cases: report.cases.map((c) => ({ label: c.label, state: c.state })) }, null, 2));
  process.exit(report.failures.length || report.consoleErrors.length ? 1 : 0);
})();
