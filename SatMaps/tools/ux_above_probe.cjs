/* Probe: what sits between the masthead and the route's working area.
 * CLI: node tools/ux_above_probe.cjs <artifact> <route> [out.json]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();

const ARTIFACT = process.argv[2];
const ROUTE = process.argv[3] || "lab";
const OUTJ = process.argv[4];
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const HOST = { market: "map", breadth: "breadthwrap", setups: "radarwrap", record: "trackwrap",
  themes: "matrixwrap", flow: "bubblewrap", rrg: "rrgwrap", matrix: "matrixwrap",
  health: "datahealthwrap", watchlist: "watchlistwrap", lab: "labwrap", screener: "screenerwrap" }[ROUTE];

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(2500);
  await page.evaluate((r) => {
    const VIEW_OF = { market: "map", breadth: "breadth", setups: "radar", record: "track", flow: "bubbles", themes: "matrix", matrix: "matrix", rrg: "rrg" };
    const cands = Array.from(document.querySelectorAll('[data-screen="' + r + '"]'));
    const vis = cands.find((el) => el.getBoundingClientRect().width > 2) || cands[0];
    if (vis) { vis.click(); return; }
    const v = VIEW_OF[r];
    const b = v && document.querySelector('button[data-view="' + v + '"]');
    if (b) b.click();
  }, ROUTE);
  await page.waitForTimeout(2000);

  const res = await page.evaluate((hostId) => {
    const vw = window.innerWidth, vh = window.innerHeight;
    const out = [];
    function vis(el) {
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return false;
      if (r.right <= 0 || r.bottom <= 0 || r.left >= vw || r.top >= vh * 6) return false;
      const st = getComputedStyle(el);
      if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) < 0.05) return false;
      let p = el;
      while (p && p !== document.body) { if (p.hidden || p.getAttribute("aria-hidden") === "true") return false; p = p.parentElement; }
      return true;
    }
    const w = document.body.createTreeWalker ? document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT) : null;
    let n = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT).currentNode;
    const wk = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
    while (wk.nextNode()) {
      const el = wk.currentNode;
      if (!vis(el)) continue;
      let txt = "";
      for (const c of el.childNodes) if (c.nodeType === 3) txt += c.nodeValue;
      txt = txt.replace(/\s+/g, " ").trim();
      if (txt.length < 2) continue;
      const r = el.getBoundingClientRect();
      out.push({ t: txt.slice(0, 130), cls: String(el.className || "").slice(0, 40), id: el.id || "", y: Math.round(r.top), h: Math.round(r.height) });
    }
    const host = hostId ? document.getElementById(hostId) : null;
    let hostTop = null;
    if (host) { const r = host.getBoundingClientRect(); if (r.width > 2 && r.height > 2) hostTop = Math.round(r.top); }
    // ancestor chain of the host, with their tops — shows which band owns the space
    const chain = [];
    let p = host;
    while (p && p !== document.body) {
      const r = p.getBoundingClientRect();
      chain.push({ id: p.id || "", cls: String(p.className || "").slice(0, 40), top: Math.round(r.top), h: Math.round(r.height), display: getComputedStyle(p).display });
      p = p.parentElement;
    }
    out.sort((a, b) => a.y - b.y);
    return { hostTop, chain, items: out };
  }, HOST);

  console.log("host top:", res.hostTop);
  console.log("host ancestor chain:");
  res.chain.forEach((c) => console.log(`  top${c.top} h${c.h} [${c.cls}] #${c.id} display:${c.display}`));
  console.log("items between 110 and host top:");
  res.items.filter((i) => i.y > 110 && (res.hostTop === null || i.y < res.hostTop)).forEach((i) => {
    console.log(`  y${String(i.y).padStart(4)} h${String(i.h).padStart(3)} [${i.cls}] #${i.id} ${i.t}`);
  });
  if (OUTJ) fs.writeFileSync(OUTJ, JSON.stringify(res, null, 2));
  await browser.close();
})().catch((e) => { console.error("FATAL:", e); process.exit(1); });
