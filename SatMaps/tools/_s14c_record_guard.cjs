/* S-14c Record regression guard — the owner's blank-RECORD report (2026-09-29).
 * Read-only. Cold-loads the artifact, then reaches RECORD by CLICKING the nav
 * (the interaction path — hypothesis (c)), and from TODAY->RECORD in a second
 * pass, asserting the main area renders its full content.
 * CLI: node tools/_s14c_record_guard.cjs <artifact.html> [outdir]
 * Exits 0 when both passes PASS, 1 otherwise. Writes guard.json + shots.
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

const FILE = path.resolve(process.argv[2] || "market_map_preview_signal.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14c_after");
fs.mkdirSync(OUT, { recursive: true });

const RECORD_FACTS = () => {
  const t = document.getElementById("trackwrap");
  const vis = (e) => {
    if (!e) return false;
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.display !== "none" && s.visibility !== "hidden";
  };
  const text = t ? t.innerText.replace(/\s+/g, " ").trim() : "";
  const hero = document.getElementById("cards-hero");
  return {
    trackwrapVisible: vis(t),
    trackwrapTextLen: text.length,
    trackwrapHead: text.slice(0, 220),
    ledgerishRows: t ? t.querySelectorAll("table tr, .tr-row, .track-row, [class*=row]").length : 0,
    cardsHeroVisible: vis(hero),
    consoleErr: null,
  };
};

async function pass(browser, name, clickNav) {
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 300)));
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.getElementById("today") || !!document.querySelector("#cards-map-slot .card"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(3000);

  const steps = [];
  if (clickNav && clickNav.length) {
    for (const label of clickNav) {
      const clicked = await page.evaluate((lbl) => {
        const btns = [...document.querySelectorAll(".satmaps-primary-nav button, #satmaps-primary-nav button, nav button, button")];
        const b = btns.find((x) => String(x.textContent || "").trim().toLowerCase() === lbl.toLowerCase() && x.offsetParent !== null);
        if (!b) return false;
        b.click();
        return true;
      }, label);
      steps.push({ click: label, ok: clicked });
      await page.waitForTimeout(1400);
    }
  }
  const facts = await page.evaluate(RECORD_FACTS);
  facts.consoleErr = errs.length;
  await page.screenshot({ path: path.join(OUT, "guard_" + name + ".png") });
  await ctx.close();
  const passOk = facts.trackwrapVisible && facts.trackwrapTextLen > 800 && !facts.cardsHeroVisible;
  return { name, steps, facts, passOk, errs };
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const results = [];
  results.push(await pass(browser, "direct_clicks", ["Record"]));
  results.push(await pass(browser, "today_then_record", ["Today", "Record"]));
  await browser.close();
  const allOk = results.every((r) => r.passOk);
  const report = { artifact: FILE, allOk, results, at: new Date().toISOString() };
  fs.writeFileSync(path.join(OUT, "guard.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1).slice(0, 4500));
  process.exit(allOk ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
