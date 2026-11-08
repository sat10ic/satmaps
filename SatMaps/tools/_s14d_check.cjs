/* S-14d residual probe — read-only.
 * CLI: node tools/_s14d_check.cjs <artifact.html> [outdir]
 * Answers: (1) stray `· plan` token scan across moves rows (full list expanded);
 * (2) theme-card heights per grid row (spread detection); (3) chip heights per chips grid;
 * (4) settings dialog title/sub/tabs/desc copy; (5) Ctrl-K palette row count under a broad query.
 * Screenshots: today.png, settings.png, palette.png. Result: check.json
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14d/before");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 300)));
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.getElementById("today") || !!document.querySelector("#cards-map-slot .card"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(3500);

  const out = { artifact: FILE, consoleErrors: errs, moves: null, cards: null, chips: null, settings: null, palette: null };

  /* 1) moves rows — expand full list, scan for the stray token */
  out.moves = await page.evaluate(() => {
    let expanded = false;
    const btn = document.querySelector(".disc-more");
    if (btn) { try { btn.click(); expanded = true; } catch (e) {} }
    return { expanded };
  });
  await page.waitForTimeout(1500);
  out.moves.scan = await page.evaluate(() => {
    const set = new Set([...document.querySelectorAll(".disc-row")]);
    const rows = [...set];
    const withPlan = [];
    const stray = [];
    for (const r of rows) {
      const t = (r.textContent || "").replace(/\s+/g, " ").trim();
      if (/plan:/.test(t)) {
        withPlan.push(t.slice(0, 200));
        if (/·\s*plan(?!\s*:)/.test(t)) stray.push(t.slice(0, 220));
      }
    }
    const ind = rows.filter((r) => /INDORAMA/i.test(r.textContent || "")).map((r) => (r.textContent || "").replace(/\s+/g, " ").trim().slice(0, 240));
    return { rowsTotal: rows.length, rowsWithPlan: withPlan.length, strayCount: stray.length, straySample: stray.slice(0, 4), planSample: withPlan.slice(0, 3), indorama: ind.slice(0, 2) };
  });
  await page.screenshot({ path: path.join(OUT, "today.png") });

  /* 2) theme-card heights grouped by visual row */
  out.cards = await page.evaluate(() => {
    const set = new Set([...document.querySelectorAll("#cards-map-slot .card, .cards .card")]);
    const cards = [...set].filter((c) => { const b = c.getBoundingClientRect(); return b.width > 2 && b.height > 2 && b.top >= 0 && b.top < 900; });
    const bins = {};
    for (const c of cards) {
      const b = c.getBoundingClientRect();
      const key = Math.round(b.top / 8) * 8;
      (bins[key] = bins[key] || []).push({
        h: Math.round(b.height), w: Math.round(b.width), y: Math.round(b.top), x: Math.round(b.x),
        name: (() => { const h = c.querySelector(".cardhead"); return h ? h.textContent.replace(/\s+/g, " ").trim().slice(0, 50) : String(c.id || c.className).slice(0, 50); })(),
      });
    }
    const rows = Object.keys(bins).sort((a, b) => a - b).map((k) => {
      const list = bins[k]; const hs = list.map((i) => i.h);
      return { y: +k, n: list.length, hMin: Math.min(...hs), hMax: Math.max(...hs), spread: Math.max(...hs) - Math.min(...hs), items: list.slice(0, 3) };
    });
    return { cardCount: cards.length, rowsVisible: rows.slice(0, 8) };
  });

  /* 3) chip heights within each chip grid (first 6 grids) */
  out.chips = await page.evaluate(() => {
    const grids = [...document.querySelectorAll("#cards-map-slot .chips")].slice(0, 6);
    return grids.map((g) => {
      const chips = [...g.querySelectorAll(".chip")];
      const bins = {};
      chips.forEach((c) => { const b = c.getBoundingClientRect(); if (b.height < 2) return; const key = Math.round(b.top / 8) * 8; (bins[key] = bins[key] || []).push(Math.round(b.height)); });
      const rows = Object.keys(bins).sort((a, b) => a - b).map((k) => { const hs = bins[k]; return { y: +k, n: hs.length, hMin: Math.min(...hs), hMax: Math.max(...hs), spread: Math.max(...hs) - Math.min(...hs) }; });
      return { chips: chips.length, rows };
    });
  });

  /* 3b) generic same-row height census (card/tile/chip-like elements) + Map leg */
  const censusSrc = `(() => {
    const sel = '[class*="card"],[class*="tile"],[class*="chip"],[class*="cell"],[class*="block"]';
    const els = [...document.querySelectorAll(sel)].filter((e) => {
      const b = e.getBoundingClientRect(); const s = getComputedStyle(e);
      return b.width > 60 && b.width < 1000 && b.height > 18 && b.height < 800 && b.top > -50 && b.top < 3000 && s.display !== "none" && s.visibility !== "hidden";
    });
    const bins = {};
    for (const e of els) {
      const b = e.getBoundingClientRect();
      const key = (Math.round(b.top / 6) * 6) + "|" + Math.round((b.left + b.width / 2) / 320);
      (bins[key] = bins[key] || []).push({ h: Math.round(b.height), w: Math.round(b.width), cls: String(e.className).slice(0, 44) });
    }
    const flags = Object.keys(bins).map((k) => {
      const l = bins[k]; const hs = l.map((i) => i.h);
      return { key: k, n: l.length, hMin: Math.min(...hs), hMax: Math.max(...hs), spread: Math.max(...hs) - Math.min(...hs), who: l.slice(0, 3) };
    }).filter((r) => r.n >= 2 && r.spread >= 4).sort((a, b) => b.spread - a.spread);
    return { matchedEls: els.length, flagCount: flags.length, top: flags.slice(0, 12) };
  })`;
  out.censusToday = await page.evaluate((src) => eval(src)(), censusSrc);
  await page.evaluate(() => { try { if (window.SATMAPS_EXPLORE && SATMAPS_EXPLORE.go) SATMAPS_EXPLORE.go("market"); } catch (e) {} });
  await page.waitForTimeout(2600);
  out.mapGoto = await page.evaluate(() => { try { return (window.SATMAPS_EXPLORE && SATMAPS_EXPLORE.currentScreen) ? SATMAPS_EXPLORE.currentScreen() : null; } catch (e) { return String(e); } });
  out.censusMap = await page.evaluate((src) => eval(src)(), censusSrc);
  await page.screenshot({ path: path.join(OUT, "map.png") });
  await page.evaluate(() => { try { if (window.SATMAPS_EXPLORE && SATMAPS_EXPLORE.goToday) SATMAPS_EXPLORE.goToday(); } catch (e) {} });
  await page.waitForTimeout(1800);

  /* 4) settings dialog copy */
  await page.evaluate(() => { try { window.openSettingsModal(); } catch (e) { window.__smErr = String(e); } });
  await page.waitForTimeout(900);
  out.settings = await page.evaluate(() => {
    const d = document.getElementById("settings-dialog");
    if (!d) return { err: window.__smErr || "no dialog" };
    const q = (s, root) => { const e = (root || d).querySelector(s); return e ? e.textContent.replace(/\s+/g, " ").trim() : null; };
    const open = d.open || d.hasAttribute("open");
    const descs = [...d.querySelectorAll(".sm-card-desc")].map((e) => e.textContent.replace(/\s+/g, " ").trim().slice(0, 260));
    return { open, err: window.__smErr || null, title: q(".sm-title"), sub: q(".sm-sub"), tabs: [...d.querySelectorAll(".sm-tab")].map((t) => t.textContent.replace(/\s+/g, " ").trim()), descs };
  });
  await page.screenshot({ path: path.join(OUT, "settings.png") });
  await page.evaluate(() => { try { window.closeSettingsModal(); } catch (e) {} });
  await page.waitForTimeout(500);

  /* 5) Ctrl-K palette under a broad query */
  await page.keyboard.press("Control+k");
  await page.waitForTimeout(800);
  out.palette = await page.evaluate(() => ({ open: !!document.getElementById("cmd-palette") }));
  if (out.palette.open) {
    await page.evaluate(() => {
      const i = document.querySelector("#cmd-palette .cmd-input");
      if (i) { i.value = "A"; i.dispatchEvent(new Event("input", { bubbles: true })); }
    });
    await page.waitForTimeout(700);
    out.palette.rows = await page.evaluate(() => {
      const rows = [...document.querySelectorAll("#cmd-palette .cmd-row")];
      return { count: rows.length, first: rows.slice(0, 3).map((r) => (r.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60)), last: rows.slice(-2).map((r) => (r.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60)) };
    });
    await page.screenshot({ path: path.join(OUT, "palette.png") });
  }

  fs.writeFileSync(path.join(OUT, "check.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
