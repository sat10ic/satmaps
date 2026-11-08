/* S-14c grid structure probe #2 — read-only. Why does the theme grid under-fill row 1? */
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
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.querySelector("#cards-hero .card, section.sector .card, .cards .card"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(3000);

  const out = await page.evaluate(() => {
    const rc = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)]; };
    const cls = (e, n) => e ? e.tagName + "." + String(e.className).slice(0, n || 70) + (e.id ? "#" + e.id : "") : null;
    const o = {};
    const hero = document.getElementById("cards-hero");
    o.hero = hero ? { cls: String(hero.className), rect: rc(hero), display: getComputedStyle(hero).display + " | cols=" + getComputedStyle(hero).gridTemplateColumns.slice(0, 160), parent: cls(hero.parentElement) } : null;
    o.heroChildren = hero ? [...hero.children].slice(0, 20).map((c) => ({ what: cls(c, 60), rect: rc(c), kids: c.children.length })) : [];
    o.sections = [...document.querySelectorAll("section.sector, div.sector")].slice(0, 12).map((s) => ({
      id: s.id, rect: rc(s), headText: (s.querySelector(".sectorhead") ? s.querySelector(".sectorhead").textContent.replace(/\s+/g, " ").trim().slice(0, 140) : null),
      nCards: s.querySelectorAll(".card").length,
      kids: [...s.children].slice(0, 12).map((c) => ({ what: cls(c, 56), rect: rc(c), nKids: c.children.length })),
    }));
    o.cardsContainers = [...document.querySelectorAll(".cards")].slice(0, 14).map((c) => ({ what: cls(c, 50), rect: rc(c), kids: c.children.length, parent: cls(c.parentElement, 50) }));
    const pts = [[700, 450], [1000, 450], [600, 380], [1100, 400], [800, 780], [670, 340], [1500, 450]];
    o.points = {};
    pts.forEach(([x, y]) => { o.points[x + "," + y] = document.elementsFromPoint(x, y).slice(0, 6).map((e) => cls(e, 50) + JSON.stringify(rc(e))); });
    const first = document.querySelector("section.sector");
    o.firstSectionHTML = first ? first.outerHTML.slice(0, 700) : null;
    return o;
  });

  fs.writeFileSync(path.join(OUT, "grid.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
