/* S-14d probe: (a) theme-card heights per row, (b) settings title/contrast,
 * (c) moves-row plan-token check. Read-only. CLI: node tools/_s14d_probe.cjs <artifact.html>
 * Prints JSON.
 */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const out = { artifact: path.basename(FILE) };
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 5, { timeout: 90000 });
  await page.waitForTimeout(1200);

  out.cards = await page.evaluate(() => {
    const cardsEl = document.querySelector("#cards-map-slot .cards");
    if (!cardsEl) return { error: "no .cards" };
    const cs = getComputedStyle(cardsEl);
    const grid = { display: cs.display, alignItems: cs.alignItems, gap: cs.gap, cols: cs.gridTemplateColumns };
    const cards = Array.from(cardsEl.querySelectorAll(":scope > .card"));
    const items = cards.map((c) => {
      const r = c.getBoundingClientRect();
      const cc = getComputedStyle(c);
      return {
        id: c.id.replace(/^card-/, "").slice(0, 40),
        top: Math.round(r.top), h: Math.round(r.height),
        alignSelf: cc.alignSelf, display: cc.display, flexDir: cc.flexDirection, height: cc.height,
        kids: Array.from(c.children).map((k) => k.className).join("|"),
      };
    });
    const rowsMap = {};
    for (const it of items) { const k = it.top; (rowsMap[k] = rowsMap[k] || []).push(it.h); }
    const rows = Object.keys(rowsMap).sort((a, b) => a - b).map((k) => ({
      top: Number(k), n: rowsMap[k].length, heights: rowsMap[k],
      spread: Math.max(...rowsMap[k]) - Math.min(...rowsMap[k]),
    }));
    return { grid, items, rows };
  });

  await page.evaluate(() => { try { window.openSettingsModal(); } catch (e) { return String(e); } });
  await page.waitForTimeout(600);
  out.settings = await page.evaluate(() => {
    const dlg = document.getElementById("settings-dialog");
    if (!dlg) return { error: "no dialog" };
    const t = dlg.querySelector(".sm-title");
    const s = dlg.querySelector(".sm-sub");
    const cs = t ? getComputedStyle(t) : null;
    const head = dlg.querySelector(".sm-header");
    const hcs = head ? getComputedStyle(head) : null;
    const gatesDesc = Array.from(dlg.querySelectorAll(".sm-card-desc")).map((e) => e.textContent.trim().slice(0, 140));
    return {
      open: dlg.hasAttribute("open") || (dlg.open === true),
      titleText: t ? t.textContent.trim() : null,
      titleColor: cs ? cs.color : null, titleSize: cs ? cs.fontSize : null,
      headBg: hcs ? hcs.backgroundColor : null,
      subText: s ? s.textContent.trim() : null,
      descs: gatesDesc,
    };
  });
  await page.evaluate(() => { try { window.closeSettingsModal(); } catch (e) {} });

  out.moves = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll(".disc-facts"));
    const bad = rows.filter((r) => /plan:.*·\s*plan/.test(r.textContent || ""));
    const sample = rows.slice(0, 6).map((r) => (r.textContent || "").trim().slice(0, 110));
    const withPlan = rows.filter((r) => /plan:/.test(r.textContent || ""));
    return {
      total: rows.length,
      badTokenCount: bad.length,
      badSamples: bad.slice(0, 3).map((r) => (r.textContent || "").trim().slice(0, 110)),
      planLineCount: withPlan.length,
      samples: sample,
    };
  });

  out.consoleErrors = errs.slice(0, 8);
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String(e) })); process.exit(1); });
