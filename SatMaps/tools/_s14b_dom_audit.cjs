/* S-14b sweep — DOM audit for the open effect rows on an immutable artifact.
 * Read-only: loads the artifact cold, reports markers for E10 (ticker tape),
 * E11 (halftone Map option), E12 (cross-highlight bus) + masthead structure.
 * CLI: node tools/_s14b_dom_audit.cjs <artifact.html> <out.json>
 */
"use strict";
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const FILE = path.resolve(process.argv[2]);
const OUT = path.resolve(process.argv[3] || path.join(REPO, "views", "audit", "spec_s14b", "dom_audit.json"));
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  const remote = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 250)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 250)));
  page.on("request", (r) => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) remote.push(u.slice(0, 200)); });
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 20 || document.querySelector(".card"), { timeout: 90000 }).catch(() => {});
  await page.waitForTimeout(2500);

  const out = await page.evaluate(() => {
    const txt = (els) => Array.from(els).map((e) => (e.textContent || "").trim().slice(0, 80));
    const tickerSels = [".ticker-wrap", ".ticker-track", ".ticker-item", ".ticker-static", ".marquee", "[class*='marquee']", ".masthead-ticker", ".mtick-track", ".mtick-item"];
    const tickerHits = {};
    for (const s of tickerSels) tickerHits[s] = document.querySelectorAll(s).length;
    // any element with a looping CSS animation whose ancestor chain includes header/masthead?
    const animLoops = [];
    for (const el of document.querySelectorAll("header *, [id*='masthead'] *, .tape-wrap *, .rank-strips *")) {
      try {
        const cs = getComputedStyle(el);
        if (cs.animationName && cs.animationName !== "none" && /infinite/.test(cs.animationIterationCount)) {
          animLoops.push({ el: el.tagName + "." + String(el.className).slice(0, 60), anim: cs.animationName });
        }
      } catch (e) {}
    }
    // E12 bus markers
    const xh = {
      xhRegister: typeof window.xhRegister,
      xhSet: typeof window.xhSet,
      xhClassCount: document.querySelectorAll("[class*='xh-']").length,
    };
    // halftone / shading controls anywhere
    const ctlHits = [];
    for (const el of document.querySelectorAll("button, [role='button'], label, a, summary")) {
      const t = ((el.textContent || "") + " " + (el.getAttribute("aria-label") || "") + " " + (el.title || "")).toLowerCase();
      if (/halftone|shading|dot.screen/.test(t)) ctlHits.push(t.trim().slice(0, 100));
    }
    // masthead structure present
    const structural = {
      bandTape: !!document.getElementById("band-tape"),
      rankStrips: document.querySelectorAll(".rank-strip").length,
      rankStripItems: document.querySelectorAll(".rank-strip-items > *").length,
      pulseStrip: !!document.querySelector("[class*='pulse-strip'], #pulse-strip"),
    };
    // E11: halftone helper exposure (viz module) — check the breadth heartbeat canvas region has halftone-driven paint
    const vz = (typeof window.vz !== "undefined" && window.vz) || null;
    const vzKeys = vz ? Object.keys(vz).filter((k) => /halftone/i.test(k)) : [];
    return { tickerHits, animLoops, xh, ctlHits, structural, vzHalftoneKeys: vzKeys };
  });

  out.artifact = path.basename(FILE);
  out.artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(FILE)).digest("hex");
  out.consoleErrors = errs;
  out.remoteRequests = remote;
  out.checkedAt = new Date().toISOString();
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  if (fs.existsSync(OUT)) throw new Error("refusing to overwrite existing evidence: " + OUT);
  fs.writeFileSync(OUT, JSON.stringify(out, null, 2) + "\n");
  console.log(JSON.stringify({ out: OUT, tickerHits: out.tickerHits, xh: out.xh, ctlHits: out.ctlHits, structural: out.structural, animLoops: out.animLoops.length, remote: remote.length, errs: errs.length }, null, 1));
  await browser.close();
})().catch((e) => { console.error("FAIL: " + (e && e.message)); process.exit(1); });
