/* S-14c Display & Risk pane functional check — read/write in a THROWAWAY context
 * (localStorage writes stay inside the browser context; product source untouched).
 * CLI: node tools/_s14c_dr_check.cjs <artifact.html> [outdir] */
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
const FILE = path.resolve(process.argv[2] || "market_map_preview_signal.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14c_after/states");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.querySelector("#cards-map-slot .card"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(3000);
  const out = {};

  await page.evaluate(() => { try { window.openSettingsModal(); } catch (e) {} });
  await page.waitForTimeout(600);
  out.initial = await page.evaluate(() => ({
    mode: document.getElementById("dr-mode") ? document.getElementById("dr-mode").value : null,
    window: document.getElementById("dr-window") ? document.getElementById("dr-window").value : null,
    risk: document.getElementById("dr-risk-pct") ? document.getElementById("dr-risk-pct").value : null,
    cap: document.getElementById("dr-max-exp") ? document.getElementById("dr-max-exp").value : null,
    statePeriod: STATE.period, stateRisk: STATE.riskPct, stateExp: STATE.maxExpPct, stateMode: STATE.mode,
  }));

  // save path: change risk to 2.25, window to 3, then Save
  out.after = await page.evaluate(() => {
    const rp = document.getElementById("dr-risk-pct"); if (rp) rp.value = "2.25";
    const wn = document.getElementById("dr-window"); if (wn) wn.value = "3";
    const sv = document.getElementById("dr-save"); if (sv) sv.click();
    const btn = document.querySelector('.modes button[data-period="3"]');
    return {
      stateRisk: STATE.riskPct,
      statePeriod: STATE.period,
      lsRisk: (function () { try { return localStorage.getItem("satmaps_user_risk_pct"); } catch (e) { return null; } })(),
      lsPeriod: (function () { try { return localStorage.getItem("satmaps_period"); } catch (e) { return null; } })(),
      periodBtnOn: btn ? btn.classList.contains("on") : null,
      savedMsg: (document.getElementById("dr-saved") || {}).textContent || null,
    };
  });
  out.roundTrip = await page.evaluate(() => {
    try { window.closeSettingsModal(); } catch (e) {}
    try { window.openSettingsModal(); } catch (e) {}
    return {
      riskShownAgain: (document.getElementById("dr-risk-pct") || {}).value || null,
      windowShownAgain: (document.getElementById("dr-window") || {}).value || null,
    };
  });
  await page.evaluate(() => { try { closeSettingsModal(); } catch (e) {} });

  fs.writeFileSync(path.join(OUT, "dr_check.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
