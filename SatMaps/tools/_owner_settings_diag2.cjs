/* diag2: replicate inventory flow exactly + run real EXTRACT at each step */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright", "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const EXTRACT = () => {
  const out = { lines: [], fonts: {}, sizes: {}, capped: false };
  const seen = new Map();
  const walk = (el) => {
    for (const c of el.childNodes) {
      if (c.nodeType === 1) {
        const t = c.tagName;
        if (t === "SCRIPT" || t === "STYLE" || t === "NOSCRIPT" || t === "SVG" || t === "PATH") continue;
        const cs = getComputedStyle(c);
        if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) continue;
        const inOpenDialog = c.closest && c.closest("dialog[open]");
        if (c.offsetParent === null && cs.position !== "fixed" && !inOpenDialog) continue;
        if (!inOpenDialog) {
          const r = c.getBoundingClientRect();
          if (r.width < 1 || r.height < 1) continue;
        }
        walk(c);
      } else if (c.nodeType === 3) {
        const raw = (c.textContent || "").replace(/\s+/g, " ").trim();
        if (!raw || raw.length < 2) continue;
        const p = c.parentElement; if (!p) continue;
        const cs = getComputedStyle(p);
        const text = raw.length > 260 ? raw.slice(0, 260) + " …[+" + (raw.length - 260) + "]" : raw;
        const fs = cs.fontSize, fam = cs.fontFamily.split(",")[0].replace(/['"]/g, "").trim();
        const key = text + "|" + fs + "|" + fam + "|" + cs.color;
        if (seen.has(key)) { seen.get(key).n++; continue; }
        seen.set(key, { n: 1, text, fs, fam, color: cs.color });
      }
    }
  };
  walk(document.body);
  out.lines = [...seen.values()].map((r) => `[${r.fs} ×${r.n}] ${r.text}`);
  return out;
};

const state = () => ({
  dlgOpen: (() => { const d = document.getElementById("settings-dialog"); return d ? d.open : "no-dlg"; })(),
  activePane: (() => {
    const panes = [...document.querySelectorAll(".sm-tab-pane")];
    const vis = panes.filter((p) => getComputedStyle(p).display !== "none");
    return vis.map((p) => p.id).join(",") || "none";
  })(),
});

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF(process.argv[2] || path.join(REPO, "market_map_2026-10-01.html")), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });

  await page.evaluate(() => { window.SATMAPS_EXPLORE.goToday(); });
  await page.waitForTimeout(600);
  await page.evaluate(() => { const b = document.getElementById("btn-open-settings"); if (b) b.click(); });
  await page.waitForTimeout(1100);

  let st = await page.evaluate(state);
  let ex = await page.evaluate(EXTRACT);
  let hits = ex.lines.filter((l) => /55%|Quality checks|sm-hint/i.test(l)).length;
  console.log("AFTER OPEN:", JSON.stringify(st), "| lines:", ex.lines.length, "| hits:", hits);

  await page.evaluate(() => { const b = document.querySelector('.sm-tab[data-tab="gates"]'); if (b) b.click(); });
  await page.waitForTimeout(1100);
  st = await page.evaluate(state);
  ex = await page.evaluate(EXTRACT);
  hits = ex.lines.filter((l) => /55%|Quality checks|Closing position|at least 55|top 55/i.test(l)).length;
  console.log("AFTER GATES CLICK:", JSON.stringify(st), "| lines:", ex.lines.length, "| hits:", hits);
  console.log("sample hits:", ex.lines.filter((l) => /55%|Closing position|Quality checks/i.test(l)).slice(0, 4).join("\n"));

  await page.screenshot({ path: path.join(REPO, "views/audit/owner_visual_20261004/routes/_diag2_gates.png") });
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(1); });
