#!/usr/bin/env node
/* S-17 — final acceptance measurements that need computed style, not text:
 *   1. the KEEP stamp on the selected example card (must be muted, never a green validated KEEP)
 *   2. where PROVISIONAL appears on the product Lab
 *   3. row 29's exact honesty wording vs a zero-return claim
 *   4. heatmap populated cells that carry a return figure but an unknown state
 */
"use strict";
const path = require("path"), fs = require("fs");
const CAND = [
  path.join(__dirname, "..", "unidesk_terminal", "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const U = (f) => "file:///" + path.resolve(f).split(path.sep).join("/");
const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17/s17_stamps.json";
if (!ART) { console.error("usage: node tools/s17_stamps.cjs <artifact.html> <out.json>"); process.exit(2); }
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = []; page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(U(ART), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => { const l = [...document.querySelectorAll("a,button")].find((e) => /^lab$/i.test((e.textContent || "").trim())); if (l) l.click(); });
  await page.waitForTimeout(2500);

  const out = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
    if (!w) return { error: "no #labwrap" };
    const o = {};
    const rgb = (s) => { const m = String(s).match(/(\d+)[, ]+(\d+)[, ]+(\d+)/); return m ? m.slice(1, 4).map(Number) : null; };
    const greenish = (c) => { const v = rgb(c); return !!(v && v[1] > v[0] + 20 && v[1] > v[2] + 20); };

    /* 1. every status stamp on the screen: text + colour. */
    o.stamps = [...w.querySelectorAll(".sm-stamp, [class*='stamp']")].slice(0, 30).map((e) => {
      const cs = getComputedStyle(e);
      return { text: norm(e.textContent), cls: String(e.className).slice(0, 50), color: cs.color, bg: cs.backgroundColor,
               border: cs.borderTopColor, greenText: greenish(cs.color), greenBg: greenish(cs.backgroundColor) };
    });
    o.anyGreenStamp = o.stamps.filter((s) => s.greenText || s.greenBg).map((s) => s.text + " " + s.color + "/" + s.bg);

    /* 2. PROVISIONAL occurrences with context. */
    const full = norm(w.innerText);
    o.provisional = (full.match(/[^.]{0,100}PROVISIONAL[^.]{0,100}/gi) || []).slice(0, 8);

    /* 3. row 29 wording. */
    const cards = [...w.querySelectorAll(".qc")];
    const c29 = cards.find((e) => norm(e.textContent).startsWith("#29"));
    o.row29 = c29 ? norm(c29.textContent).slice(0, 600) : null;
    o.row29ZeroClaim = c29 ? /(^|\s)(0\.0+(\s|$)|0\s*R|zero return|0%)/.test(norm(c29.textContent)) : null;

    /* 4. heatmap cells: return figure + state. */
    const hm = document.getElementById("lab-v1-artboard-18e");
    if (hm) {
      const cells = [...hm.querySelectorAll(".c")];
      o.heatmapCells = {
        total: cells.length,
        withFigure: cells.filter((e) => /\+|-/.test(norm(e.textContent)) && /P6/.test(norm(e.textContent))).length,
        unknownOnly: cells.filter((e) => norm(e.textContent).toLowerCase() === "unknown").length,
        figures: cells.map((e) => norm(e.textContent)).filter((t) => /P6/.test(t)).slice(0, 25),
        legend: [...hm.querySelectorAll(".k6,.k7,.k8,.k9,.k,.u")].map((e) => norm(e.textContent)).filter(Boolean).slice(0, 12),
      };
      const sel = [...hm.querySelectorAll("*")].filter((e) => /Selected\s*·/.test(norm(e.textContent)) && norm(e.textContent).length < 700);
      o.selectedPanel = sel.length ? norm(sel[0].textContent).slice(0, 700) : null;
    }

    /* 5. whole-screen honesty gates. */
    o.gates = {
      engineNotSafe: /has not passed safety review/i.test(full),
      banner: norm((w.querySelector(".lab-banner") || {}).textContent).slice(0, 220),
      noDummy: !/\bDUMMY\b/.test(full), noNaN: !/\bNaN\b/.test(full), noUndef: !/\bundefined\b/.test(full),
      docHeight: document.documentElement.scrollHeight,
      labOverflow: { scrollW: w.scrollWidth, clientW: w.clientWidth },
    };
    return o;
  });

  out.pageErrors = errs;
  fs.writeFileSync(path.resolve(OUT), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });