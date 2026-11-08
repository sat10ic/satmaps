/* S-14f effects check — E10 masthead ticker · E12 cross-highlight bus · E11 Map
 * halftone option, on an immutable cold-loaded artifact. Read-only (never writes
 * product source), probes in one foreground run.
 *
 * CLI: node tools/_s14f_effects_check.cjs <artifact.html> <outdir> [--mode before|after]
 *
 * before: proves the three markers are absent on the pre-change artifact and
 *         captures the paired BEFORE shots (top / map).
 * after:  full functional checks — ticker present + moving + hover-pause +
 *         non-clickable + static under reduced motion; bus defined + dims on
 *         hover + clears; Map halftone toggle live (perf stats) + the stored
 *         flag cold-loads in halftone; captures AFTER shots; console + remote
 *         request audit on every context.
 */
"use strict";
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const FILE = path.resolve(process.argv[2]);
const OUT = path.resolve(process.argv[3]);
const MODE = (() => { const i = process.argv.indexOf("--mode"); return i > 0 && process.argv[i + 1] ? process.argv[i + 1] : "after"; })();
const WIDTH = (() => { const i = process.argv.indexOf("--viewport-width"); const n = i > 0 ? Number(process.argv[i + 1]) : 1600; return Number.isInteger(n) && n >= 1024 ? n : 1600; })();
const PROFILE_SETUP = process.argv.includes("--profile-stage");
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
fs.mkdirSync(OUT, { recursive: true });

const checks = {};
const add = (name, ok, detail) => { checks[name] = { ok: !!ok, detail: detail === undefined ? null : detail }; };
let activeReport = null;
let activeBrowser = null;
let activePhase = "startup";

function parseCssRgb(value) {
  const m = String(value || "").match(/^rgba?\(\s*([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/i);
  if (!m) return null;
  const alpha = m[4] ? (m[4].endsWith("%") ? Number(m[4].slice(0, -1)) / 100 : Number(m[4])) : 1;
  return { r: Number(m[1]), g: Number(m[2]), b: Number(m[3]), a: alpha };
}
function over(fg, bg) {
  const a = fg.a + bg.a * (1 - fg.a);
  if (a <= 0) return { r: 0, g: 0, b: 0, a: 0 };
  return { r: (fg.r * fg.a + bg.r * bg.a * (1 - fg.a)) / a,
    g: (fg.g * fg.a + bg.g * bg.a * (1 - fg.a)) / a,
    b: (fg.b * fg.a + bg.b * bg.a * (1 - fg.a)) / a, a };
}
function relLum(c) {
  const linear = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  return 0.2126 * linear(c.r) + 0.7152 * linear(c.g) + 0.0722 * linear(c.b);
}
function ratio(a, b) {
  const hi = Math.max(relLum(a), relLum(b)), lo = Math.min(relLum(a), relLum(b));
  return (hi + 0.05) / (lo + 0.05);
}
function tooltipPaintRatios(tooltip) {
  if (!tooltip) return null;
  const panel = parseCssRgb(tooltip.background);
  const opaqueParent = (tooltip.backgroundChain || []).slice(1).map((x) => parseCssRgb(x.background)).find((c) => c && c.a >= 0.999);
  if (!panel || !opaqueParent) return { status: "unresolved-color", textRuns: [] };
  const renderedBg = over(panel, opaqueParent);
  const groupOpacity = (tooltip.backgroundChain || []).filter((x) => Number(x.opacity) < 0.999 || (x.filter && x.filter !== "none"));
  const textRuns = (tooltip.textRuns || []).map((run) => {
    const c = parseCssRgb(run.color), opacity = Number(run.opacity);
    if (!c || !Number.isFinite(opacity)) return { text: run.text, status: "unresolved-color", color: run.color };
    const fg = over(Object.assign({}, c, { a: c.a * Math.max(0, Math.min(1, opacity)) }), renderedBg);
    return { text: run.text, color: run.color, effectivePanel: renderedBg, ratio: Number(ratio(fg, renderedBg).toFixed(3)), textOpacity: run.opacity };
  });
  return { status: groupOpacity.length ? "unresolved-group-opacity" : (textRuns.some((x) => x.status) ? "partial" : "measured-source-over"),
    groupOpacity, parentBackground: opaqueParent, panelBackground: panel, renderedBackground: renderedBg, textRuns };
}

const collect = (page) => {
  const errs = [];
  const remote = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 250)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 250)));
  page.on("request", (r) => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) remote.push(u.slice(0, 200)); });
  return { errs, remote };
};

async function boot(page) {
  await page.addInitScript((profileStage) => {
    window.__hmStageProfile = [];
    if (profileStage) {
    const staged = new WeakSet();
    let activeStage = null;
    let stageSetupActive = false;
    const record = (kind, start) => {
      if (window.__hmStageProfile.length < 200) window.__hmStageProfile.push({ kind, ms: performance.now() - start });
    };
    const recordWork = (kind, start) => {
      if (!stageSetupActive || window.__hmStageProfile.length >= 200) return;
      record(kind, start);
      const item = window.__hmStageProfile[window.__hmStageProfile.length - 1];
      item.stack = String(new Error().stack || "").split("\n").slice(1, 5).map((line) => line.trim());
    };
    ["map", "filter"].forEach((method) => {
      const original = Array.prototype[method];
      Array.prototype[method] = function () {
        const sample = stageSetupActive && this.length > 10;
        const start = sample ? performance.now() : 0;
        const result = original.apply(this, arguments);
        if (sample) recordWork("setup-array-" + method + "-n" + this.length, start);
        return result;
      };
    });
    const originalGetComputedStyle = window.getComputedStyle;
    window.getComputedStyle = function (el) {
      const sample = stageSetupActive, start = sample ? performance.now() : 0;
      const result = originalGetComputedStyle.apply(this, arguments);
      if (sample) recordWork("setup-getComputedStyle-" + (el && (el.id || el.tagName) || "unknown"), start);
      return result;
    };
    const create = document.createElement.bind(document);
    document.createElement = function (name, options) {
      const el = create(name, options);
      if (String(name).toLowerCase() === "canvas") staged.add(el);
      return el;
    };
    ["width", "height"].forEach((key) => {
      const descriptor = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, key);
      if (!descriptor || !descriptor.get || !descriptor.set) return;
      Object.defineProperty(HTMLCanvasElement.prototype, key, {
        configurable: descriptor.configurable, enumerable: descriptor.enumerable,
        get: function () { return descriptor.get.call(this); },
        set: function (value) {
          const isStage = staged.has(this), start = isStage ? performance.now() : 0;
          descriptor.set.call(this, value);
          if (isStage) record("stage-canvas-" + key, start);
          if (key === "width" && !this.isConnected && value > 1000) {
            activeStage = this;
            stageSetupActive = true;
          }
        }
      });
    });
    const getContext = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function () {
      const isStage = staged.has(this), start = isStage ? performance.now() : 0;
      const result = getContext.apply(this, arguments);
      if (isStage) record("stage-getContext", start);
      return result;
    };
    const fillRect = CanvasRenderingContext2D.prototype.fillRect;
    CanvasRenderingContext2D.prototype.fillRect = function (x, y, w, h) {
      const isStage = activeStage === this.canvas && x === 0 && y === 0 && w > 0 && h > 0 &&
        w >= this.canvas.width / 4 && h >= this.canvas.height / 4;
      const start = isStage ? performance.now() : 0;
      const result = fillRect.apply(this, arguments);
      if (isStage) { record("stage-background-fillRect", start); stageSetupActive = false; }
      return result;
    };
    }
    const Native = window.IntersectionObserver;
    if (!Native || window.__s14fIoWrapped) return;
    window.__s14fIoEvents = [];
    window.IntersectionObserver = new Proxy(Native, {
      construct(Target, args) {
        const callback = args[0];
        args[0] = (entries, observer) => {
          entries.forEach((entry) => {
            if (entry.target && entry.target.id === "masthead-ticker") {
              window.__s14fIoEvents.push({ intersecting: entry.isIntersecting, ratio: entry.intersectionRatio, rect: { top: entry.boundingClientRect.top, bottom: entry.boundingClientRect.bottom } });
            }
          });
          callback(entries, observer);
        };
        return new Target(...args);
      }
    });
    window.__s14fIoWrapped = true;
  }, PROFILE_SETUP);
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2500);
}

async function gotoTickerFacts(page) {
  return page.evaluate(() => {
    const t = document.getElementById("masthead-ticker");
    const items = document.querySelectorAll("#masthead-ticker .mtick-item");
    const clickables = document.querySelectorAll("#masthead-ticker a, #masthead-ticker button, #masthead-ticker [role='button']");
    return {
      present: !!t,
      inHeader: !!(t && t.closest("header")),
      geometry: t ? (() => {
        const rect = (el) => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height, scrollWidth: el.scrollWidth, clientWidth: el.clientWidth, display: getComputedStyle(el).display, minWidth: getComputedStyle(el).minWidth, widthStyle: getComputedStyle(el).width }; };
        const header = t.closest("header");
        return { host: rect(t), header: header ? rect(header) : null, parent: t.parentElement ? rect(t.parentElement) : null, topbar: header && header.querySelector(".satmaps-topbar") ? rect(header.querySelector(".satmaps-topbar")) : null };
      })() : null,
      items: items.length,
      label: t ? (t.querySelector(".mtick-label") || {}).textContent || null : null,
      clickables: clickables.length,
      isStatic: t ? t.classList.contains("is-static") : null,
      hidden: t ? !!t.hidden : null
    };
  });
}

async function trackX(page) {
  return page.evaluate(() => {
    const tr = document.querySelector("#masthead-ticker .mtick-track");
    return tr ? (tr.style.transform || "none") : null;
  });
}

async function navMap(page) {
  const button = page.locator('#satmaps-view-nav button[data-view="map"]:visible').first();
  await button.waitFor({ state: "visible", timeout: 30000 });
  await button.click();
  await page.waitForTimeout(1200);
  return true;
}

async function navFlow(page) {
  activePhase = "E12 Flow navigation through More menu";
  const more = page.locator("#nav-more:visible").first();
  await more.waitFor({ state: "visible", timeout: 30000 });
  await more.click();
  const button = page.locator('#nav-more-menu [data-screen="flow"]:visible').first();
  await button.waitFor({ state: "visible", timeout: 10000 });
  await button.click();
  await page.waitForFunction(() => {
    const canvas = document.querySelector("#bubblewrap .bf-canvas");
    if (!canvas) return false;
    const r = canvas.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight;
  }, null, { timeout: 30000 });
  await page.waitForTimeout(1000);
}

async function waitForMapPaint(page, mode, requireNewGeneration) {
  const deadline = Date.now() + 60000;
  let latest = null;
  while (Date.now() < deadline) {
    latest = await page.evaluate(({ paintMode, requireNew }) => {
    const stats = window.__satmapsShadeStats;
    const api = window.SatMapsHeatmap;
    const inst = api && typeof api.lastInstance === "function" ? api.lastInstance() : null;
    return {
      stats: stats ? { mode: stats.mode, complete: stats.complete, tiles: stats.tiles, dots: stats.dots,
        totalMs: stats.totalMs, frames: stats.frames } : null,
      jobActive: !!(inst && inst._paintJob), paintPending: !!(inst && inst._paintPending),
      generation: inst && inst._paintGeneration, alive: inst && inst.alive,
      visible: !!(inst && inst.canvas && (() => { const r = inst.canvas.getBoundingClientRect();
        return r.width > 0 && r.height > 0 && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight; })()),
      isNew: !requireNew || stats !== window.__s14fShadeBeforeToggle,
      ready: !!(stats && stats.mode === paintMode && stats.complete === true &&
        (paintMode !== "halftone" || (stats.tiles > 0 && stats.dots > 0)) && inst && inst._paintJob === null && inst._paintPending !== true &&
        (!requireNew || stats !== window.__s14fShadeBeforeToggle))
    };
    }, { paintMode: mode, requireNew: !!requireNewGeneration });
    if (latest && latest.ready) return latest;
    await page.waitForTimeout(100);
  }
  throw new Error(`Map paint did not settle: ${JSON.stringify(latest)}`);
}

async function settledMapPaint(page, mode, requireNewGeneration) {
  await waitForMapPaint(page, mode, requireNewGeneration);
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await page.waitForTimeout(100);
  return page.evaluate(() => {
    const stats = window.__satmapsShadeStats;
    const api = window.SatMapsHeatmap;
    const inst = api && typeof api.lastInstance === "function" ? api.lastInstance() : null;
    return Object.assign({}, stats || {}, {
      jobActive: !!(inst && inst._paintJob),
      paintPending: !!(inst && inst._paintPending),
      paintGeneration: inst && inst._paintGeneration
    });
  });
}

async function flowTargetPoint(page) {
  return page.evaluate(() => {
    const api = window.SatMapsFlow;
    const inst = api && api.lastInstance && api.lastInstance();
    if (!inst || !inst.alive || !inst.canvas || !api._test || !api._test.nowPos) return null;
    const r = inst.canvas.getBoundingClientRect();
    for (const p of inst.particles || []) {
      if (!p || p.hidden) continue;
      const pos = api._test.nowPos(p);
      const x = r.left + (pos.x / inst.W) * r.width;
      const y = r.top + (pos.y / inst.H) * r.height;
      if (x < r.left || x > r.right || y < r.top || y > r.bottom ||
          x < 0 || x >= innerWidth || y < 0 || y >= innerHeight) continue;
      const hit = document.elementFromPoint(x, y);
      if (hit !== inst.canvas) continue;
      return { x, y, s: p.s, rect: { left: r.left, top: r.top, width: r.width, height: r.height } };
    }
    return null;
  });
}

async function flowBusFacts(page, symbol) {
  return page.evaluate((s) => {
    const api = window.SatMapsFlow;
    const inst = api && api.lastInstance && api.lastInstance();
    const carriers = Array.from(document.querySelectorAll("[data-sym],[data-symbol]"));
    const matching = carriers.filter((el) => (el.getAttribute("data-sym") || el.getAttribute("data-symbol")) === s);
    const nonmatching = carriers.filter((el) => (el.getAttribute("data-sym") || el.getAttribute("data-symbol")) !== s);
    const tip = document.querySelector("#bubblewrap .bf-card[role='tooltip']");
    const tipStyle = tip ? getComputedStyle(tip) : null;
    const tipRect = tip ? tip.getBoundingClientRect() : null;
    const backgroundChain = [];
    for (let node = tip; node && node.nodeType === 1; node = node.parentElement) {
      const st = getComputedStyle(node);
      backgroundChain.push({ tag: node.tagName, id: node.id || null, classes: String(node.className || ""), background: st.backgroundColor, opacity: st.opacity, filter: st.filter });
      if (node === document.documentElement) break;
    }
    const tooltipText = tip ? Array.from(tip.querySelectorAll(".bf-card-h b, .bf-card-sub, .bf-card-rs, .bf-card-adtv, .bf-strip-l, .bf-strip-v, .bf-card-f"))
      .filter((el) => { const r = el.getBoundingClientRect(), st = getComputedStyle(el); return r.width > 0 && r.height > 0 && st.display !== "none" && st.visibility !== "hidden"; })
      .map((el) => { const st = getComputedStyle(el); return { text: el.textContent.trim(), color: st.color, fontSize: st.fontSize, opacity: st.opacity }; }) : [];
    return {
      routeCanvas: !!(inst && inst.canvas && inst.canvas.isConnected),
      hoveredSymbol: inst && inst.hover && inst.hover.p ? inst.hover.p.s : null,
      flowCrossHighlight: inst ? inst.crossHighlight : null,
      matchingNodes: matching.length,
      matchingDimmed: matching.filter((el) => el.classList.contains("xh-dim")).length,
      nonmatchingNodes: nonmatching.length,
      nonmatchingDimmed: nonmatching.filter((el) => el.classList.contains("xh-dim")).length,
      dimmedTotal: document.querySelectorAll(".xh-dim").length,
      tooltip: tip ? {
        visible: !tip.hidden && !!tipRect && tipRect.width > 0 && tipRect.height > 0 && tipStyle.display !== "none" && tipStyle.visibility !== "hidden",
        text: tip.textContent.trim(), color: tipStyle.color, background: tipStyle.backgroundColor,
        opacity: tipStyle.opacity, rect: { x: tipRect.x, y: tipRect.y, width: tipRect.width, height: tipRect.height },
        backgroundChain, textRuns: tooltipText
      } : null
    };
  }, symbol);
}

async function hoverCarrier(page) {
  const pt = await page.evaluate(() => {
    const cands = ["#masthead-ticker .mtick-item", ".td-dot", "#today .today-p-row[data-symbol]", ".cand-row[data-sym]", ".s4-row[data-symbol]", ".chip[data-symbol]", "tr[data-sym]"];
    for (const s of cands) {
      for (const el of document.querySelectorAll(s)) {
        const r = el.getBoundingClientRect();
        if (r.width > 2 && r.height > 2 && r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth) {
          return { s, x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) };
        }
      }
    }
    return null;
  });
  if (!pt) return null;
  await page.mouse.move(pt.x, pt.y);
  return pt;
}

async function busFacts(page, pt) {
  return page.evaluate((p) => {
    const all = document.querySelectorAll("[data-sym],[data-symbol]");
    const dim = document.querySelectorAll(".xh-dim");
    const at = p ? document.elementFromPoint(p.x, p.y) : null;
    const carrier = at && at.closest ? at.closest("[data-sym],[data-symbol]") : null;
    return {
      carriers: all.length,
      dimmed: dim.length,
      hoveredNotDimmed: carrier ? !carrier.classList.contains("xh-dim") : null,
      xhRegister: typeof window.xhRegister,
      xhSet: typeof window.xhSet,
      s14f: !!(window.xhSet && window.xhSet.__s14f)
    };
  }, pt);
}

(async () => {
  const { chromium } = lp();
  const browser = activeBrowser = await chromium.launch();
  const report = { artifact: path.basename(FILE), mode: MODE, viewportWidth: WIDTH, checkedAt: new Date().toISOString() };
  activeReport = report;
  report.sha256 = crypto.createHash("sha256").update(fs.readFileSync(FILE)).digest("hex");

  if (MODE === "before") {
    const ctx = await browser.newContext({ viewport: { width: WIDTH, height: 1000 } });
    const page = await ctx.newPage();
    const io = collect(page);
    await boot(page);
    await page.screenshot({ path: path.join(OUT, "before_top.png") });
    const factsTop = await page.evaluate(() => ({
      tickerHits: document.querySelectorAll(".masthead-ticker, .ticker-wrap, .mtick-item").length,
      xhRegister: typeof window.xhRegister,
      xhSet: typeof window.xhSet,
      shadeCtl: !!document.getElementById("cb-map-halftone"),
      shadeStats: typeof window.__satmapsShadeStats
    }));
    await navMap(page);
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(OUT, "before_map.png") });
    const mapFacts = await page.evaluate(() => ({
      hmCanvas: document.querySelectorAll(".hm-canvas").length,
      shadeStats: window.__satmapsShadeStats || null
    }));
    report.before = { factsTop, mapFacts };
    report.consoleErrors = io.errs;
    report.remoteRequests = io.remote;
    fs.writeFileSync(path.join(OUT, "before_facts.json"), JSON.stringify(report, null, 2) + "\n");
    console.log(JSON.stringify({ mode: MODE, factsTop, mapFacts, errs: io.errs.length, remote: io.remote.length }, null, 1));
    await browser.close();
    return;
  }

  /* ---------- AFTER: main context ---------- */
  const ctx = await browser.newContext({ viewport: { width: WIDTH, height: 1000 }, reducedMotion: "no-preference" });
  const page = await ctx.newPage();
  const io = collect(page);
  await boot(page);

  activePhase = "E10 ticker structure and motion";
  // E10: present / structure / non-clickable
  const tick = await gotoTickerFacts(page);
  add("E10 ticker present in masthead", tick.present && tick.inHeader, tick);
  add("E10 items rendered (40 dup = 80)", tick.items >= 40, { items: tick.items });
  add("E10 non-clickable ribbon", tick.clickables === 0, { clickables: tick.clickables });
  report.tickerFacts = tick;

  // E10: motion + hover pause
  const t1 = await trackX(page);
  await page.waitForTimeout(500);
  const t2 = await trackX(page);
  add("E10 track animates", !!t1 && !!t2 && t1 !== t2, { t1, t2 });
  const tb = await page.locator("#masthead-ticker").boundingBox();
  if (tb) {
    await page.evaluate(() => {
      const host = document.getElementById("masthead-ticker");
      window.__s14fTickerPointerEvents = [];
      if (host) {
        host.addEventListener("mouseenter", () => window.__s14fTickerPointerEvents.push("enter"));
        host.addEventListener("mouseleave", () => window.__s14fTickerPointerEvents.push("leave"));
      }
    });
    const hoverPoint = { x: tb.x + tb.width / 2, y: tb.y + tb.height / 2 };
    const hitBefore = await page.evaluate((p) => {
      const hit = document.elementFromPoint(p.x, p.y);
      return { tag: hit && hit.tagName, id: hit && hit.id, cls: hit && String(hit.className || ""), inTicker: !!(hit && hit.closest && hit.closest("#masthead-ticker")) };
    }, hoverPoint);
    await page.mouse.move(hoverPoint.x, hoverPoint.y);
    await page.waitForTimeout(150);
    const h1 = await trackX(page);
    await page.waitForTimeout(450);
    const h2 = await trackX(page);
    const hoverFacts = await page.evaluate((p) => {
      const hit = document.elementFromPoint(p.x, p.y);
      const host = document.getElementById("masthead-ticker");
      return { events: window.__s14fTickerPointerEvents || [], hit: hit && { tag: hit.tagName, id: hit.id, cls: String(hit.className || "") }, hitInTicker: !!(hit && hit.closest && hit.closest("#masthead-ticker")), hostHover: !!(host && host.matches(":hover")) };
    }, hoverPoint);
    add("E10 pauses on hover", h1 === h2 && hoverFacts.events.includes("enter") && hoverFacts.hitInTicker, { h1, h2, rect: tb, hoverPoint, hitBefore, hoverFacts });
    report.tickerShot = path.join(OUT, "after_ticker.png");
    await page.locator("#masthead-ticker").screenshot({ path: report.tickerShot });
    await page.mouse.move(5, 5);
    await page.waitForTimeout(200);
  activePhase = "E12 real Flow cross-highlight interaction";
  // E12: hover a carrier (ticker item preferred); other carriers dim
    const rowsBeforeHover = await page.evaluate(() => JSON.stringify(window.DATA && window.DATA.rows));
    const hot = await hoverCarrier(page);
    await page.waitForTimeout(180);
    const dimHot = Object.assign(await busFacts(page, hot), await flowBusFacts(page, hot && hot.s));
    add("E12 bus defined", dimHot.xhRegister === "function" && dimHot.xhSet === "function" && dimHot.s14f, dimHot);
    add("E12 hover dims others", dimHot.dimmed > 0 && dimHot.hoveredNotDimmed === true, Object.assign({ hoverTarget: hot && hot.s }, dimHot));
    const rowsAfterHover = await page.evaluate(() => JSON.stringify(window.DATA && window.DATA.rows));
    add("E12 hover leaves source rows unchanged", rowsBeforeHover === rowsAfterHover, { rowsBeforeLength: rowsBeforeHover ? rowsBeforeHover.length : null, rowsAfterLength: rowsAfterHover ? rowsAfterHover.length : null });
    report.busHot = dimHot;
    await page.screenshot({ path: path.join(OUT, "after_bus_dim.png") });
    await page.mouse.move(5, 5);
    await page.waitForTimeout(250);
    const dimCold = await page.evaluate(() => document.querySelectorAll(".xh-dim").length);
    add("E12 unhover clears dim", dimCold === 0, { dim: dimCold });
    // resume motion after unhover
    const m1 = await trackX(page);
    await page.waitForTimeout(450);
    const m2 = await trackX(page);
    add("E10 resumes after unhover", m1 !== m2, { m1, m2 });

    // E12: navigate to the real Flow screen and hover a rendered particle using
    // the browser pointer. The API is read-only here; it supplies coordinates
    // of an existing painted particle, never dispatches or calls app handlers.
    await navFlow(page);
    const flowPoint = await flowTargetPoint(page);
    add("E12 real Flow route mounts a visible canvas and exposes a painted particle target",
      !!flowPoint, flowPoint);
    if (flowPoint) {
      const rowsBeforeFlow = await page.evaluate(() => JSON.stringify(window.DATA && window.DATA.rows));
      await page.mouse.move(flowPoint.x, flowPoint.y);
      const flowHoverReady = await page.waitForFunction((s) => {
        const inst = window.SatMapsFlow && window.SatMapsFlow.lastInstance();
        return !!(inst && inst.hover && inst.hover.p && inst.hover.p.s === s);
      }, flowPoint.s, { timeout: 5000 }).then(() => true).catch(() => false);
      await page.waitForTimeout(150);
      const flowHot = await flowBusFacts(page, flowPoint.s);
      flowHot.tooltipContrast = tooltipPaintRatios(flowHot.tooltip);
      add("E12 authentic Flow pointer hit selects the matching particle and publishes the shared bus symbol",
        flowHoverReady && flowHot.hoveredSymbol === flowPoint.s && flowHot.flowCrossHighlight === flowPoint.s,
        Object.assign({ target: flowPoint.s, flowHoverReady }, flowHot));
      add("E12 Flow selection dims nonmatching DOM carriers but leaves matching carriers undimmed",
        flowHot.matchingNodes > 0 && flowHot.matchingDimmed === 0 && flowHot.nonmatchingDimmed > 0,
        flowHot);
      const tooltipRuns = flowHot.tooltipContrast && flowHot.tooltipContrast.textRuns || [];
      add("E12 hovered Flow tooltip is visible and essential text meets 4.5:1", !!(flowHot.tooltip && flowHot.tooltip.visible &&
        flowHot.tooltipContrast.status === "measured-source-over" && tooltipRuns.length >= 5 && tooltipRuns.every((run) => Number(run.ratio) >= 4.5)),
      { symbol: flowPoint.s, tooltip: flowHot.tooltip, contrast: flowHot.tooltipContrast });
      report.flowBus = { target: flowPoint, facts: flowHot };
      await page.screenshot({ path: path.join(OUT, "after_flow_bus_dim.png") });
      await page.mouse.move(5, 5);
      await page.waitForTimeout(200);
      const flowCold = await page.evaluate(() => {
        const inst = window.SatMapsFlow && window.SatMapsFlow.lastInstance();
        return { hover: !!(inst && inst.hover), crossHighlight: inst && inst.crossHighlight,
          dimmed: document.querySelectorAll(".xh-dim").length };
      });
      add("E12 Flow pointer leave clears its bus state and removes DOM dimming",
        !flowCold.hover && !flowCold.crossHighlight && flowCold.dimmed === 0, flowCold);
      const rowsAfterFlow = await page.evaluate(() => JSON.stringify(window.DATA && window.DATA.rows));
      add("E12 real Flow hover leaves source rows unchanged", rowsBeforeFlow === rowsAfterFlow,
        { beforeLength: rowsBeforeFlow ? rowsBeforeFlow.length : null,
          afterLength: rowsAfterFlow ? rowsAfterFlow.length : null });
    } else {
      add("E12 authentic Flow pointer hit selects the matching particle and publishes the shared bus symbol", false, "no visible painted particle target");
      add("E12 Flow selection dims nonmatching DOM carriers but leaves matching carriers undimmed", false, "no visible painted particle target");
      add("E12 Flow pointer leave clears its bus state and removes DOM dimming", false, "no visible painted particle target");
      add("E12 real Flow hover leaves source rows unchanged", false, "no visible painted particle target");
      add("E12 hovered Flow tooltip is visible and essential text meets 4.5:1", false, "no visible painted particle target");
    }
  }
  // E10: real offscreen pause/resume. This scrolls the document; it does not
  // mutate IntersectionObserver state or force a ticker visibility flag.
  await page.setViewportSize({ width: WIDTH, height: 800 });
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  await page.waitForFunction(() => {
    const r = document.getElementById("masthead-ticker")?.getBoundingClientRect();
    return !!r && (r.bottom <= 0 || r.top >= innerHeight);
  }, null, { timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(180);
  const offscreen = await page.evaluate(() => {
    const t = document.getElementById("masthead-ticker"), r = t && t.getBoundingClientRect();
    return { intersects: !!(r && r.bottom > 0 && r.top < innerHeight), top: r && r.top, bottom: r && r.bottom, scrollY: window.scrollY, ioEvents: window.__s14fIoEvents || [] };
  });
  const off1 = await trackX(page);
  await page.waitForTimeout(400);
  const off2 = await trackX(page);
  add("E10 pauses when out of viewport", !offscreen.intersects && off1 === off2, { offscreen, off1, off2 });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(250);
  const on1 = await trackX(page);
  await page.waitForTimeout(250);
  const on2 = await trackX(page);
  add("E10 resumes after returning to viewport", on1 !== on2, { on1, on2 });
  await page.setViewportSize({ width: WIDTH, height: 1000 });

  // Exercise visibilitychange by foregrounding a second real page in the same
  // browser context, then return focus to the application page.
  let hiddenLifecycle = { supported: false, reason: null };
  try {
    await page.evaluate(() => { window.__s14fVisibilityEvents = []; document.addEventListener("visibilitychange", () => window.__s14fVisibilityEvents.push(document.visibilityState)); });
    const backgroundPage = await ctx.newPage();
    await backgroundPage.goto("about:blank");
    await backgroundPage.bringToFront();
    await page.waitForFunction(() => document.hidden, null, { timeout: 3000 });
    const hiddenFlag = await page.evaluate(() => document.hidden && document.visibilityState === "hidden");
    const visibilityEvents = await page.evaluate(() => window.__s14fVisibilityEvents || []);
    const hidden1 = await trackX(page);
    await page.waitForTimeout(400);
    const hidden2 = await trackX(page);
    await page.bringToFront();
    await page.waitForFunction(() => !document.hidden, null, { timeout: 3000 });
    await page.waitForTimeout(100);
    const visible1 = await trackX(page);
    await page.waitForTimeout(250);
    const visible2 = await trackX(page);
    await backgroundPage.close();
    hiddenLifecycle = { supported: true, hiddenFlag, visibilityEvents, hidden1, hidden2, visible1, visible2 };
    add("E10 pauses when document is hidden", hiddenFlag && visibilityEvents.includes("hidden") && hidden1 === hidden2, hiddenLifecycle);
    add("E10 resumes when document becomes visible", visible1 !== visible2, hiddenLifecycle);
  } catch (e) {
    hiddenLifecycle.reason = String(e && e.message || e);
    add("E10 hidden-document lifecycle exercised", false, hiddenLifecycle);
  }
  await page.screenshot({ path: path.join(OUT, "after_top.png") });

  activePhase = "E11 Map baseline and halftone toggle";
  // E11: flat baseline on the map
  await navMap(page);
  await page.waitForFunction(() => !!document.querySelector(".hm-canvas"), null, { timeout: 30000 });
  const flatSettled = await settledMapPaint(page, "flat", false);
  const flatStats = await page.evaluate(() => window.__satmapsShadeStats || null);
  add("E11 map paints complete flat baseline", !!flatStats && flatStats.mode === "flat" && flatStats.complete === true && !flatSettled.jobActive && !flatSettled.paintPending, flatSettled);
  await page.screenshot({ path: path.join(OUT, "after_map_flat.png") });

  // E11: toggle via the View popover control
  const ctl = await page.evaluate(() => !!document.getElementById("cb-map-halftone"));
  add("E11 shading control present", ctl, { ctl });
  await page.locator("#btn-view-menu:visible").click();
  await page.waitForTimeout(300);
  const ctlVisible = await page.evaluate(() => {
    const cb = document.getElementById("cb-map-halftone");
    if (!cb) return false;
    const r = cb.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });
  add("E11 control visible in popover", ctlVisible, { ctlVisible });
  await page.evaluate(() => { window.__s14fShadeBeforeToggle = window.__satmapsShadeStats || null; });
  await page.evaluate(() => { window.__t0 = performance.now(); });
  await page.locator("#cb-map-halftone").check({ timeout: 10000 });
  const toggleSettled = await settledMapPaint(page, "halftone", true).then((s) => ({ ok: true, stats: s })).catch((e) => ({ ok: false, error: String(e && e.message || e) }));
  const halftoneOn = toggleSettled.ok && toggleSettled.stats.complete === true && !toggleSettled.stats.jobActive && !toggleSettled.stats.paintPending;
  const toggle = await page.evaluate(() => {
    const stats = window.__satmapsShadeStats || null;
    const frames = window.__satmapsShadeFrameTotals || [];
    const recent = frames.slice(-120).map((x) => x.totalMs).sort((a, b) => a - b);
    const q = (p) => recent.length ? recent[Math.floor(Math.min(recent.length - 1, (recent.length - 1) * p))] : null;
    const frameTail = frames.slice(-24).map((x) => ({ timestamp: x.timestamp, totalMs: x.totalMs, callbacks: x.callbacks }));
    return { dt: performance.now() - window.__t0, stats,
      meta: (document.querySelector(".hm-lg-meta") || {}).textContent || null,
      aggregateFrames: recent.length, aggregateP50Ms: q(0.5), aggregateP95Ms: q(0.95),
      aggregateMaxMs: recent.length ? recent[recent.length - 1] : null,
      aggregateFrameTail: frameTail,
      stageProfile: window.__hmStageProfile || [] };
  });
  toggle.settledPaint = toggleSettled;
  toggle.finalStatsMatchSettled = !!(toggleSettled.ok && toggle.stats && toggle.stats.mode === "halftone" &&
    toggle.stats.complete === true && toggle.stats.tiles === toggleSettled.stats.tiles && toggle.stats.dots === toggleSettled.stats.dots);
  add("E11 toggle finishes current-generation halftone paint", halftoneOn, toggleSettled);
  add("E11 measured callbacks and same-frame aggregate stay below 16ms", halftoneOn && toggle.finalStatsMatchSettled && !!toggle.stats &&
    toggle.stats.frameWorkMs.length > 0 && Math.max(...toggle.stats.frameWorkMs) < 16 &&
    (toggle.aggregateMaxMs == null || toggle.aggregateMaxMs < 16),
    { setupMs: toggle.stats && toggle.stats.setupMs, callbackMaxMs: toggle.stats && toggle.stats.maxFrameMs,
      aggregateP50Ms: toggle.aggregateP50Ms, aggregateP95Ms: toggle.aggregateP95Ms,
      aggregateMaxMs: toggle.aggregateMaxMs, frames: toggle.stats && toggle.stats.frameWorkMs.length });
  add("E11 legend names the shade", !!(toggle.meta && toggle.meta.indexOf("shade: halftone") >= 0), { meta: toggle.meta });
  report.toggle = toggle;
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(OUT, "after_map_halftone.png") });

  report.mainErrors = io.errs;
  report.mainRemote = io.remote;

  /* ---------- AFTER: reduced-motion context ---------- */
  const ctxR = await browser.newContext({ viewport: { width: WIDTH, height: 1000 }, reducedMotion: "reduce" });
  const pageR = await ctxR.newPage();
  const ioR = collect(pageR);
  await boot(pageR);
  const tickR = await gotoTickerFacts(pageR);
  add("E10 reduced: static, no duplicate loop", tickR.present && tickR.isStatic === true, tickR);
  const r1 = await trackX(pageR);
  await pageR.waitForTimeout(500);
  const r2 = await trackX(pageR);
  add("E10 reduced: no motion", r1 === r2, { r1, r2 });
  await pageR.locator("#masthead-ticker").screenshot({ path: path.join(OUT, "after_ticker_reduced.png") }).catch(() => {});
  const hotR = await hoverCarrier(pageR);
  await pageR.waitForTimeout(200);
  const dimR = await pageR.evaluate((p) => {
    const dim = document.querySelector(".xh-dim");
    const at = p ? document.elementFromPoint(p.x, p.y) : null;
    const carrier = at && at.closest ? at.closest("[data-sym],[data-symbol]") : null;
    return {
      dimmed: document.querySelectorAll(".xh-dim").length,
      hoveredNotDimmed: carrier ? !carrier.classList.contains("xh-dim") : null,
      op: dim ? getComputedStyle(dim).opacity : null,
      trans: dim ? getComputedStyle(dim).transitionProperty + " " + getComputedStyle(dim).transitionDuration : null,
      transitionDuration: dim ? getComputedStyle(dim).transitionDuration : null
    };
  }, hotR);
  const reducedDurations = String(dimR.transitionDuration || "").split(",").map((v) => v.trim()).filter(Boolean);
  const effectivelyInstant = reducedDurations.length === 0 || reducedDurations.every((v) => {
    const match = v.match(/^([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)(ms|s)$/i);
    if (!match) return false;
    const n = Number(match[1]);
    const seconds = match[2].toLowerCase() === "ms" ? n / 1000 : n;
    return seconds <= 0.0001;
  });
  add("E12 reduced: hover dims instantly (no transition)", dimR.dimmed > 0 && dimR.hoveredNotDimmed === true && effectivelyInstant, Object.assign({ hoverTarget: hotR && hotR.s, effectiveTransitionDurations: reducedDurations, effectivelyInstant }, dimR));
  report.reducedBus = dimR;
  report.reducedErrors = ioR.errs;
  report.reducedRemote = ioR.remote;

  /* ---------- AFTER: real toggle, then same-context cold reload ---------- */
  await page.reload({ waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2500);
  await navMap(page);
  await page.waitForFunction(() => !!document.querySelector(".hm-canvas"), null, { timeout: 30000 });
  const coldSettled = await settledMapPaint(page, "halftone", false);
  const cold = await page.evaluate(() => ({ stats: window.__satmapsShadeStats || null, meta: (document.querySelector(".hm-lg-meta") || {}).textContent || null }));
  const paintParity = !!toggleSettled.ok && toggleSettled.stats.tiles === coldSettled.tiles && toggleSettled.stats.dots === coldSettled.dots;
  cold.settledPaint = coldSettled;
  cold.togglePaintParity = paintParity;
  add("E11 user-selected halftone survives reload and completes with toggle paint parity", !!cold.stats && cold.stats.mode === "halftone" && cold.stats.complete === true && !coldSettled.jobActive && !coldSettled.paintPending && paintParity, cold);
  report.cold = cold;
  await page.screenshot({ path: path.join(OUT, "after_map_halftone_cold.png") });
  report.coldErrors = io.errs;
  report.coldRemote = io.remote;

  /* ---------- actual Settings UI Day → Night persistence at this width ---------- */
  const ctxN = await browser.newContext({ viewport: { width: WIDTH, height: 1000 } });
  const pageN = await ctxN.newPage();
  const ioN = collect(pageN);
  await boot(pageN);
  const beforeEdition = await pageN.locator("html").getAttribute("data-edition");
  await pageN.locator("#btn-open-settings:visible").click();
  await pageN.locator("#settings-dialog[open]").waitFor({ state: "visible", timeout: 10000 });
  const nightChoice = pageN.locator("#dr-night-edition");
  if (!(await nightChoice.isChecked())) await nightChoice.check();
  await pageN.locator("#dr-save").click();
  await pageN.waitForLoadState("load", { timeout: 30000 });
  await pageN.waitForFunction(() => document.documentElement.dataset.edition === "night", null, { timeout: 30000 });
  await pageN.waitForTimeout(1000);
  const nightBeforeMap = await pageN.locator("html").getAttribute("data-edition");
  await navMap(pageN);
  await pageN.waitForFunction(() => !!document.querySelector(".hm-canvas"), null, { timeout: 30000 });
  await pageN.waitForTimeout(1000);
  const nightFacts = await pageN.evaluate(() => ({
    edition: document.documentElement.dataset.edition,
    width: innerWidth,
    canvas: (() => { const c = document.querySelector(".hm-canvas"); if (!c) return null; const r = c.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height, bg: getComputedStyle(c).backgroundColor }; })(),
    stats: window.__satmapsShadeStats || null
  }));
  add("Night edition changed and persisted via visible Settings controls", beforeEdition !== "night" && nightBeforeMap === "night" && nightFacts.edition === "night", { beforeEdition, nightBeforeMap, nightFacts });
  add("Night Map mounts at the tested desktop width and paints", !!nightFacts.canvas && nightFacts.canvas.width > 0 && nightFacts.stats && nightFacts.stats.complete === true, nightFacts);
  await pageN.screenshot({ path: path.join(OUT, `night_map_${WIDTH}.png`) });
  await navFlow(pageN);
  const nightFlowPoint = await flowTargetPoint(pageN);
  let nightFlowFacts = null;
  if (nightFlowPoint) {
    await pageN.mouse.move(nightFlowPoint.x, nightFlowPoint.y);
    const nightFlowHoverReady = await pageN.waitForFunction((s) => {
      const inst = window.SatMapsFlow && window.SatMapsFlow.lastInstance();
      return !!(inst && inst.hover && inst.hover.p && inst.hover.p.s === s);
    }, nightFlowPoint.s, { timeout: 5000 }).then(() => true).catch(() => false);
    await pageN.waitForTimeout(150);
    nightFlowFacts = await flowBusFacts(pageN, nightFlowPoint.s);
    nightFlowFacts.tooltipContrast = tooltipPaintRatios(nightFlowFacts.tooltip);
    const nightRuns = nightFlowFacts.tooltipContrast && nightFlowFacts.tooltipContrast.textRuns || [];
    add("Night Flow pointer selects a real particle", nightFlowHoverReady && nightFlowFacts.hoveredSymbol === nightFlowPoint.s, { target: nightFlowPoint.s, nightFlowHoverReady });
    add("Night Flow tooltip is visible and essential text meets 4.5:1", !!(nightFlowFacts.tooltip && nightFlowFacts.tooltip.visible &&
      nightFlowFacts.tooltipContrast.status === "measured-source-over" && nightRuns.length >= 5 && nightRuns.every((run) => Number(run.ratio) >= 4.5)),
    { target: nightFlowPoint.s, tooltip: nightFlowFacts.tooltip, contrast: nightFlowFacts.tooltipContrast });
    await pageN.screenshot({ path: path.join(OUT, `night_flow_tooltip_${WIDTH}.png`) });
  } else {
    add("Night Flow pointer selects a real particle", false, "no visible painted particle target");
    add("Night Flow tooltip is visible and essential text meets 4.5:1", false, "no visible painted particle target");
  }
  report.nightFlow = { target: nightFlowPoint, facts: nightFlowFacts };
  report.nightErrors = ioN.errs;
  report.nightRemote = ioN.remote;
  await ctxN.close();

  add("no console/page errors (main)", io.errs.length === 0, { errs: io.errs.slice(0, 5) });
  add("no remote requests (main)", io.remote.length === 0, { remote: io.remote.slice(0, 5) });

  report.checks = checks;
  report.pass = Object.keys(checks).every((k) => checks[k].ok);
  fs.writeFileSync(path.join(OUT, "report_after.json"), JSON.stringify(report, null, 2) + "\n");
  const failed = Object.keys(checks).filter((k) => !checks[k].ok);
  console.log(JSON.stringify({ mode: MODE, total: Object.keys(checks).length, failed, errs: io.errs.length, remote: io.remote.length, pass: report.pass }, null, 1));
  await browser.close();
  if (failed.length) process.exitCode = 2;
})().catch(async (e) => {
  const message = String(e && e.stack || e && e.message || e);
  if (activeReport) {
    activeReport.checks = checks;
    activeReport.pass = false;
    activeReport.partialFailure = { phase: activePhase, message, capturedAt: new Date().toISOString() };
    try { fs.writeFileSync(path.join(OUT, "report_partial.json"), JSON.stringify(activeReport, null, 2) + "\n"); }
    catch (writeError) { console.error("Could not persist partial report: " + String(writeError && writeError.message || writeError)); }
  }
  console.error("FAIL: " + message);
  try { if (activeBrowser) await activeBrowser.close(); } catch (_) {}
  process.exitCode = 1;
});
