/* S-14c state/DOM recon probe — read-only.
 * CLI: node tools/_s14c_recon.cjs <artifact.html> [outdir]
 * Answers: theme-card grid geometry + blank-region cause; rail moves row anatomy;
 * settings button/modal UI; Ctrl-K behavior. Screenshots: settings_open.png, ctrlk.png.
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14c/states");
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

  const out = { artifact: FILE, consoleErrors: errs, recon: {}, settings: {}, ctrlk: null };

  const visInfo = () => {
    const cards = [...document.querySelectorAll("#cards-map-slot .card, .cards .card")];
    let vis = 0, hidden = 0, zero = 0;
    for (const c of cards) {
      const b = c.getBoundingClientRect();
      const s = getComputedStyle(c);
      if (s.display === "none" || s.visibility === "hidden" || parseFloat(s.opacity) < 0.05) { hidden++; continue; }
      if (b.width < 2 || b.height < 2) { zero++; continue; }
      vis++;
    }
    return { total: cards.length, vis, hidden, zero };
  };

  out.recon = await page.evaluate((visSrc) => {
    const visInfo = eval("(" + visSrc + ")");
    const r = {};
    r.cardsHeroExists = !!document.getElementById("cards-hero");
    const slot = document.getElementById("cards-map-slot");
    r.slotChildren = slot ? [...slot.children].map((c) => ({ tag: c.tagName, cls: String(c.className).slice(0, 140), id: c.id })) : [];
    r.visAtLoad = visInfo();
    const cards = [...document.querySelectorAll("#cards-map-slot .card, .cards .card")];
    const first = cards[0];
    if (first) {
      r.firstCardCls = String(first.className);
      r.cardParentCls = String(first.parentElement.className);
      r.cardParentChildren = first.parentElement.children.length;
      r.firstCardHTML = first.outerHTML.slice(0, 1800);
      const ps = getComputedStyle(first.parentElement);
      r.parentDisplay = ps.display + " | cols=" + ps.gridTemplateColumns.slice(0, 200);
    }
    r.cardRects = cards.slice(0, 14).map((c) => {
      const b = c.getBoundingClientRect();
      const s = getComputedStyle(c);
      return { cls: String(c.className).slice(0, 60), x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), vis: s.visibility, op: s.opacity, disp: s.display };
    });
    r.sectorEls = [...document.querySelectorAll("[class*=sector], [id*=sector]")].slice(0, 8).map((e) => ({ tag: e.tagName, id: e.id, cls: String(e.className).slice(0, 100) }));
    const rail = document.getElementById("today-rail");
    r.railExists = !!rail;
    if (rail) {
      r.railChildren = [...rail.children].map((c) => ({ tag: c.tagName, cls: String(c.className).slice(0, 120), id: c.id }));
      const mv = [...rail.querySelectorAll(".disc-row")];
      r.railMovesRows = mv.length;
      if (mv[0]) r.railMoveRowHTML = mv[0].outerHTML.slice(0, 2400);
    }
    r.discRowsTotal = document.querySelectorAll(".disc-row").length;
    r.todayDataEls = document.querySelectorAll("#today [data-el]").length;
    return r;
  }, visInfo.toString());

  // scroll test: does content appear on scroll (reveal-on-observe hypothesis)?
  await page.evaluate(() => window.scrollBy(0, 800));
  await page.waitForTimeout(1500);
  out.recon.visAfterScroll800 = await page.evaluate(visInfo);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(OUT, "recon_today.png") });

  // settings
  out.settings.btn = await page.evaluate(() => {
    const b = document.getElementById("btn-open-settings");
    if (!b) return { exists: false };
    const r = b.getBoundingClientRect(); const s = getComputedStyle(b);
    return { exists: true, visible: r.width > 0 && r.height > 0 && s.display !== "none" && s.visibility !== "hidden", title: b.title, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] };
  });
  if (out.settings.btn.exists) {
    await page.evaluate(() => { try { window.openSettingsModal(); } catch (e) { window.__smErr = String(e); } });
    await page.waitForTimeout(800);
    out.settings.dialog = await page.evaluate(() => {
      const d = document.getElementById("settings-dialog");
      if (!d) return null;
      const open = d.open || d.hasAttribute("open");
      const tabs = [...d.querySelectorAll(".sm-tab")].map((t) => t.textContent.trim());
      const panes = [...d.querySelectorAll(".sm-tab-pane")].map((p) => ({ id: p.id, vis: getComputedStyle(p).display !== "none", text: p.textContent.replace(/\s+/g, " ").trim().slice(0, 200) }));
      const b = d.getBoundingClientRect();
      return { open, tabs, panes, rect: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)], err: window.__smErr || null };
    });
    await page.screenshot({ path: path.join(OUT, "settings_open.png") });
    await page.evaluate(() => { try { window.closeSettingsModal(); } catch (e) {} });
    await page.waitForTimeout(400);
  }

  // ctrl-k
  await page.keyboard.press("Control+k");
  await page.waitForTimeout(900);
  out.ctrlk = await page.evaluate(() => {
    const a = document.activeElement;
    return {
      activeTag: a ? a.tagName : null, activeId: a ? a.id : null,
      paletteEl: !!document.querySelector("[class*=palette],[id*=palette],[class*=spotlight],[id*=spotlight],[class*=command]"),
    };
  });
  await page.screenshot({ path: path.join(OUT, "ctrlk.png") });

  fs.writeFileSync(path.join(OUT, "recon.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 7000));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
