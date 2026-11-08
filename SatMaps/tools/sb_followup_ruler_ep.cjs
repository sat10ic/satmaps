/* Follow-up verify: filled-EP hover on Map, then plan-ruler overlaps on TODAY.
 * Assumes artifact already has current CSS (or splices source CSS into synccss).
 * CLI: node tools/sb_followup_ruler_ep.cjs [artifact.html] [--splice]
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--")) || "market_map_preview_signal.html";
const DO_SPLICE = argv.includes("--splice");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
  + "\n/* ---- hero.css ---- */\n"
  + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
const html = fs.readFileSync(ART, "utf8");
const a = html.indexOf("<style>");
const b = html.indexOf("</style>", a);
if (a < 0 || b < 0) { console.error("no <style> block"); process.exit(2); }
fs.mkdirSync(path.join(REPO, ".sb_synccss"), { recursive: true });
const synced = path.join(REPO, ".sb_synccss", "followup.html");
fs.writeFileSync(synced, html.slice(0, a + 7) + css + html.slice(b));
console.log("synced CSS -> " + path.relative(REPO, synced));

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });

  await page.goto("file:///" + synced.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 240000 }).catch(() => {});
  await page.waitForTimeout(5000);

  // Expand map cards (same as sb_verify_glyphs)
  await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (const card of document.querySelectorAll("#cards-map-slot .card")) {
      const btn = [...card.querySelectorAll("button, .chip-more, .more, [data-more]")]
        .find((b) => /show all|more|expand|\+\d/i.test(b.textContent || ""));
      if (btn) { try { btn.click(); } catch (_) {} }
      await sleep(2);
    }
    await sleep(600);
  });

  const outDir = path.join(REPO, "views", "audit", "_map_probe");
  fs.mkdirSync(outDir, { recursive: true });

  // --- filled-EP hover FIRST (Map is the default screen) ---
  const epBefore = await page.evaluate(() => {
    const eps = [...document.querySelectorAll("#cards-map-slot .chip-glyph-ep")];
    const chip = eps.length ? eps[0].closest(".chip") : null;
    if (!chip) {
      return {
        found: false,
        epCount: eps.length,
        chipCount: document.querySelectorAll("#cards-map-slot .chip").length,
      };
    }
    chip.setAttribute("data-sb-ep-hover", "1");
    chip.scrollIntoView({ block: "center", inline: "center" });
    const ep = chip.querySelector(".chip-glyph-ep");
    const cs = getComputedStyle(ep);
    const chipCs = getComputedStyle(chip);
    return {
      found: true,
      sym: ((chip.querySelector(".chip-ticker") || {}).textContent || "?").trim(),
      epBg: cs.backgroundColor,
      epColor: cs.color,
      chipBg: chipCs.backgroundColor,
      epText: (ep.textContent || "").trim(),
      epCount: eps.length,
    };
  });

  let epHover = { before: epBefore, after: null, pass: false };
  if (epBefore && epBefore.found) {
    await page.locator('#cards-map-slot .chip[data-sb-ep-hover="1"]').hover();
    await page.waitForTimeout(500);
    const after = await page.evaluate(() => {
      const chip = document.querySelector('#cards-map-slot .chip[data-sb-ep-hover="1"]');
      const ep = chip.querySelector(".chip-glyph-ep");
      const cs = getComputedStyle(ep);
      const chipCs = getComputedStyle(chip);
      return { epBg: cs.backgroundColor, epColor: cs.color, chipBg: chipCs.backgroundColor };
    });
    epHover.after = after;
    const paper = "rgb(255, 253, 247)";
    const ink = "rgb(18, 18, 18)";
    epHover.expect = { chipBg: ink, epBg: paper, epColor: ink };
    epHover.pass = after.chipBg === ink && after.epBg === paper && after.epColor === ink;
    try {
      await page.locator('#cards-map-slot .chip[data-sb-ep-hover="1"]').screenshot({
        path: path.join(outDir, "ep_hover.png"),
      });
    } catch (_) {
      await page.screenshot({ path: path.join(outDir, "ep_hover.png") });
    }
    await page.evaluate(() => {
      const c = document.querySelector('#cards-map-slot .chip[data-sb-ep-hover="1"]');
      if (c) c.removeAttribute("data-sb-ep-hover");
    });
  }

  // --- TODAY plan rulers ---
  const nav = await page.evaluate(() => {
    const steps = [];
    const tryClick = (sel) => {
      const el = document.querySelector(sel);
      if (el) { el.click(); steps.push(sel); return true; }
      return false;
    };
    tryClick("#nav-today") || tryClick('[data-screen="today"]') || tryClick('[data-view="today"]');
    if (!steps.length) {
      const btn = [...document.querySelectorAll("button,a,[role=button],.nav-item,.tab")]
        .find((e) => /^\s*TODAY\s*$/i.test((e.textContent || "")));
      if (btn) { btn.click(); steps.push("text=TODAY"); }
    }
    if (typeof window.renderToday === "function") {
      try { window.renderToday(); steps.push("renderToday()"); } catch (e) { steps.push("renderToday-err"); }
    }
    return {
      steps,
      todayDisplay: (() => { const t = document.getElementById("today"); return t ? getComputedStyle(t).display : "missing"; })(),
      planHosts: document.querySelectorAll(".p-ruler-host").length,
    };
  });
  await page.waitForTimeout(5000);
  await page.evaluate(() => {
    const host = document.querySelector(".p-ruler-host");
    if (host) host.scrollIntoView({ block: "center" });
  });

  const rulerReport = await page.evaluate(() => {
    const hosts = [...document.querySelectorAll(".p-ruler-host")];
    const vis = (e) => {
      const r = e.getBoundingClientRect();
      const s = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && parseFloat(s.opacity) > 0.05;
    };
    const out = {
      hostCount: hosts.length,
      hosts: [],
      planLabelOverlaps: [],
      relocatedBelow: 0,
      stillInBar: 0,
      belowLabels: 0,
    };
    for (const host of hosts) {
      const labels = [...host.querySelectorAll(".sig-ruler-seg-label, .sig-ruler-below-label")].filter(vis);
      const track = host.querySelector(".sig-ruler-track");
      const tr = track ? track.getBoundingClientRect() : null;
      const rects = labels.map((el) => {
        const r = el.getBoundingClientRect();
        const belowTrack = tr ? r.top >= tr.bottom - 2 : null;
        return {
          text: (el.innerText || "").replace(/\s+/g, " ").trim().slice(0, 60),
          cls: String(el.className),
          top: Math.round(r.top), left: Math.round(r.left),
          bottom: Math.round(r.bottom), right: Math.round(r.right),
          belowTrack,
        };
      });
      for (const r of rects) {
        if (r.cls.includes("sig-ruler-below-label")) out.belowLabels++;
        else if (r.belowTrack) out.relocatedBelow++;
        else out.stillInBar++;
      }
      for (let i = 0; i < rects.length; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          const a = rects[i], b = rects[j];
          const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
          const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
          if (w > 3 && h > 3) out.planLabelOverlaps.push(a.text + "  x  " + b.text);
        }
      }
      out.hosts.push({ labelCount: rects.length, labels: rects, trackOverflow: track ? getComputedStyle(track).overflow : null });
    }
    return out;
  });

  try {
    const host = page.locator(".p-ruler-host").first();
    if (await host.count()) {
      await host.scrollIntoViewIfNeeded();
      await host.screenshot({ path: path.join(outDir, "plans_ruler_below.png") });
    } else {
      await page.screenshot({ path: path.join(outDir, "plans_ruler_below.png") });
    }
  } catch (_) {
    await page.screenshot({ path: path.join(outDir, "plans_ruler_below.png") });
  }

  const report = {
    nav,
    ruler: rulerReport,
    rulerOverlapsPass: rulerReport.hostCount > 0 && rulerReport.planLabelOverlaps.length === 0 && rulerReport.stillInBar === 0,
    epHover,
    consoleErrors: errs.slice(0, 8),
    shots: {
      ruler: "views/audit/_map_probe/plans_ruler_below.png",
      ep: (epBefore && epBefore.found) ? "views/audit/_map_probe/ep_hover.png" : null,
    },
  };
  console.log(JSON.stringify(report, null, 2));
  fs.writeFileSync(path.join(outDir, "followup_ruler_ep.json"), JSON.stringify(report, null, 2));

  if (DO_SPLICE && report.rulerOverlapsPass && epHover.pass) {
    fs.writeFileSync(ART, fs.readFileSync(synced));
    console.log("PASS — spliced CSS into " + path.relative(REPO, ART));
  }

  await browser.close();
  const ok = report.rulerOverlapsPass && epHover.pass && errs.length === 0;
  process.exit(ok ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
