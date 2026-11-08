/* Screen sweep: for every route, capture a PNG and dump the top-to-bottom visible
 * reading order (text + element class + size), so clutter above the working area is
 * measurable rather than guessed.
 * CLI: node tools/ux_screen_sweep.cjs [artifact] [outdir]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();

const ARTIFACT = process.argv[2] || path.join(REPO, "views", "staging", "ux_clutter_20261007_orch28.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/ux_sweep");
fs.mkdirSync(OUT, { recursive: true });
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const ROUTES = ["today", "market", "breadth", "setups", "record", "themes", "flow", "rrg",
  "matrix", "health", "watchlist", "lab", "screener"];
const PRIMARY = ["market", "breadth", "setups", "record"];

const report = { artifact: path.basename(ARTIFACT), screens: [] };

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text()); });
  page.on("pageerror", (e) => errs.push("PAGE: " + e.message));

  await page.goto(URLF(ARTIFACT), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(3000);

  for (const route of ROUTES) {
    try {
      // Navigate. The primary tab row carries data-view (map/bubbles/breadth/
      // radar/track); the More menu carries data-screen. Try both.
      const navUsed = await page.evaluate((r) => {
        const VIEW_OF = { market: "map", breadth: "breadth", setups: "radar", record: "track", flow: "bubbles", themes: "matrix", matrix: "matrix", rrg: "rrg" };
        const clickVis = (sel, where) => {
          const cands = Array.from(document.querySelectorAll(sel));
          if (!cands.length) return false;
          const vis = cands.find((el) => el.getBoundingClientRect().width > 2) || cands[0];
          vis.click();
          return where;
        };
        if (r === "today") return clickVis('[data-screen="today"]', "primary") || "none";
        const byScreen = clickVis('[data-screen="' + r + '"]', "screen");
        if (byScreen) return byScreen;
        const v = VIEW_OF[r];
        if (v) {
          const byView = clickVis('button[data-view="' + v + '"]', "view:" + v);
          if (byView) return byView;
        }
        return "none";
      }, route);
      await page.waitForTimeout(1800);
      // Verify by what is actually rendered, not by a stored name.
      const renderedHost = await page.evaluate(() => {
        const ids = ["map", "breadthwrap", "radarwrap", "trackwrap", "matrixwrap", "bubblewrap",
          "rrgwrap", "datahealthwrap", "watchlistwrap", "labwrap", "screenerwrap", "today", "today-hero-layout"];
        for (const id of ids) {
          const el = document.getElementById(id);
          if (!el) continue;
          const r = el.getBoundingClientRect();
          const st = getComputedStyle(el);
          if (r.width > 40 && r.height > 40 && st.display !== "none" && st.visibility !== "hidden") return id;
        }
        return "none";
      });
      console.log(`  nav[${route}] via ${navUsed} -> rendered host: ${renderedHost}`);

      // Visible reading order: every element with direct text, actually visible.
      const hostId = { market: "map", breadth: "breadthwrap", setups: "radarwrap", record: "trackwrap",
        themes: "matrixwrap", flow: "bubblewrap", rrg: "rrgwrap", matrix: "matrixwrap",
        health: "datahealthwrap", watchlist: "watchlistwrap", lab: "labwrap", screener: "screenerwrap" }[route];
      const dump = await page.evaluate(() => {
        const out = [];
        const seen = new Set();
        const vw = window.innerWidth, vh = window.innerHeight;
        function visible(el) {
          const r = el.getBoundingClientRect();
          if (r.width < 2 || r.height < 2) return false;
          // off-screen (the hidden definition/popover layer parks at negative x)
          if (r.right <= 0 || r.bottom <= 0 || r.left >= vw || r.top >= vh * 6) return false;
          const st = getComputedStyle(el);
          if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) < 0.05) return false;
          // an ancestor that hides the subtree
          let p = el;
          while (p && p !== document.body) {
            if (p.hidden || p.getAttribute("aria-hidden") === "true") return false;
            p = p.parentElement;
          }
          return true;
        }
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
        let n = walker.currentNode;
        while (n) {
          if (!visible(n)) { n = walker.nextNode(); continue; }
          // direct text only
          let txt = "";
          for (const c of n.childNodes) if (c.nodeType === 3) txt += c.nodeValue;
          txt = txt.replace(/\s+/g, " ").trim();
          if (txt.length > 1 && !seen.has(txt + "|" + n.className)) {
            seen.add(txt + "|" + n.className);
            const r = n.getBoundingClientRect();
            const st = getComputedStyle(n);
            out.push({
              t: txt.slice(0, 150),
              cls: String(n.className || "").slice(0, 70),
              tag: n.tagName.toLowerCase(),
              y: Math.round(r.top),
              fs: st.fontSize,
            });
          }
          n = walker.nextNode();
        }
        out.sort((a, b) => a.y - b.y);
        return out;
      });

      // What the top 900px (first viewport) contains, in order.
      const firstScreen = dump.filter((d) => d.y < 900);
      // Where does the route's own working host start? That is the answer position.
      const workTop = hostId ? await page.evaluate((id) => {
        const el = document.getElementById(id);
        if (!el) return null;
        const r = el.getBoundingClientRect();
        // a hidden host has a zero rect — that is "not rendered", not "at the top"
        if (r.width < 2 || r.height < 2) return null;
        return Math.round(r.top);
      }, hostId) : null;
      const clutterAbove = workTop === null ? [] : firstScreen.filter((d) => d.y < workTop);

      await page.screenshot({ path: path.join(OUT, "sweep_" + route + "_1600.png") });
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.waitForTimeout(400);
      await page.screenshot({ path: path.join(OUT, "sweep_" + route + "_1280.png") });
      await page.setViewportSize({ width: 1600, height: 1000 });

      report.screens.push({ route, navUsed, renderedHost, workTop, clutterAboveCount: clutterAbove.length, clutterAbove: clutterAbove.slice(0, 30), firstViewport: firstScreen, allCount: dump.length });
      console.log("=== " + route + ": host top y=" + workTop + ", " + clutterAbove.length + " text items above the working area ===");
      clutterAbove.slice(0, 22).forEach((d) => console.log(`  y${d.y} [${d.cls}] ${d.t}`));
    } catch (e) {
      report.screens.push({ route, error: String(e).slice(0, 200) });
      console.log("=== " + route + ": ERROR " + String(e).slice(0, 120));
    }
  }

  report.consoleErrors = errs.length;
  fs.writeFileSync(path.join(OUT, "ux_screen_sweep.json"), JSON.stringify(report, null, 2));
  console.log("\nconsole errors: " + errs.length);
  await browser.close();
})().catch((e) => { console.error("FATAL:", e); process.exit(1); });
