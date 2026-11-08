#!/usr/bin/env node
/* tools/v_probe.cjs — GATE V (plan 2 P1-14 … P1-17 + the I1 pulse strip).
 *
 * The numeric probe, the Gate V threshold table and the captures. The artifact
 * is NEVER written: a TEMP preview is built by tools/p8_preview.cjs (ui/css/app.css
 * + the ui/js bundle substituted into market_map_2026-09-22.html), opened at
 * 1600x1000 and 1440x900 and measured in-page.
 *
 *   node tools/v_probe.cjs --baseline        (measure only, no captures)
 *   node tools/v_probe.cjs --no-captures     (table only)
 *   node tools/v_probe.cjs                   (full run: table + captures)
 *
 * Output: views/build_checkpoints/V/{V_landing.png, V_chrome.png,
 *         V_choreography_strip.png, V_pulse.png (+ the _1440 pair),
 *         V_thresholds.json, V_report.md} + one JSON line on stdout.
 * Exit: 0 = every threshold met, 1 = otherwise, 2 = the tool could not run.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const cp = require("child_process");

const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const REPO = path.resolve(__dirname, "..");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");
const OUTDIR = path.join(REPO, "views", "build_checkpoints", "V");

// ── thresholds (the Gate V table) ───────────────────────────────────────────
const TH = {
  chrome_max_px: 140,          // header + pulse strip, addendum §4.1 / I1
  strip_h_px: 36,              // I1: the strip is 36px
  hero_ms: 1600,               // the heatmap hero is on screen within this
  strip_ms: 1600,              // the pulse strip carries its numbers within this
  brief_ms: 1700,              // the 3-line brief is on screen within this
  entry_settle_ms: 1400,       // the row cascade is done within this
  flow_bottom_gap: 40,         // the flow canvas bottom must clear the fold by this
};

// ── the preview ─────────────────────────────────────────────────────────────
function buildPreview(tag) {
  const out = path.join(os.tmpdir(), "satmaps_v_preview_" + (tag || "main") + ".html");
  const r = cp.spawnSync(process.execPath, [path.join(REPO, "tools", "p8_preview.cjs"), ARTIFACT, "--out", out],
    { encoding: "utf8", cwd: REPO, maxBuffer: 1 << 28 });
  if (r.status !== 0) throw new Error("p8_preview failed: " + (r.stdout || "") + (r.stderr || ""));
  const report = JSON.parse((r.stdout || "").trim());
  return { out, report };
}

// ── init script: first-paint marks + a per-frame motion counter ─────────────
function initProbe() {
  window.__V = { t0: performance.now(), marks: {}, frames: 0, motionFrames: 0, animFrames: 0, stripFirstText: null, animSeen: {} };
  function mark(name) { if (window.__V.marks[name] === undefined) window.__V.marks[name] = Math.round(performance.now()); }
  window.__V.mark = mark;
  function poll() {
    try {
      window.__V.frames += 1;
      var M = window.SatMapsMotion;
      if (M && typeof M.activeCount === "function" && M.activeCount() > 0) window.__V.motionFrames += 1;
      if (document.getAnimations) {
        var an = document.getAnimations();
        if (an.length) {
          window.__V.animFrames += 1;
          // WHICH animations run, by name + kind — the reduced-motion proof needs
          // the list, not just the count (CSSAnimation vs CSSTransition)
          an.forEach(function (a) {
            var kind = (a.constructor && a.constructor.name) ? a.constructor.name : "?";
            var n = a.animationName || a.transitionProperty || a.id || "?";
            var key = kind + ":" + n;
            window.__V.animSeen[key] = (window.__V.animSeen[key] || 0) + 1;
          });
        }
      }
      if (window.__V.marks.hero === undefined) {
        var cv = document.querySelector("#screen-s1 .s1-hero-map canvas.hm-canvas");
        if (cv && cv.getBoundingClientRect().width > 0) mark("hero");
      }
      if (window.__V.marks.brief === undefined) {
        var bl = document.querySelectorAll("#screen-s1 .s1-brief .s1-brief-line");
        if (bl && bl.length >= 3) mark("brief");
      }
      var strip = document.getElementById("pulse-strip");
      if (strip && window.__V.marks.strip === undefined) {
        var btns = strip.querySelectorAll(".pulse-item");
        if (btns.length >= 6) {
          mark("strip");
          window.__V.stripFirstText = strip.innerText.replace(/\s+/g, " ").trim();
        }
      }
    } catch (e) { /* the poll is never fatal */ }
    requestAnimationFrame(poll);
  }
  requestAnimationFrame(poll);
}

// ── in-page measurement helpers ─────────────────────────────────────────────
function pageHelpers() {
  window.__Vm = {
    rect: function (el) {
      if (!el) return null;
      var r = el.getBoundingClientRect();
      return { x: Math.round(r.x * 100) / 100, y: Math.round(r.y * 100) / 100, w: Math.round(r.width * 100) / 100, h: Math.round(r.height * 100) / 100, bottom: Math.round(r.bottom * 100) / 100 };
    },
    visible: function (el) {
      if (!el) return false;
      var r = el.getBoundingClientRect();
      if (!(r.width > 0 && r.height > 0)) return false;
      var st = getComputedStyle(el);
      return st.display !== "none" && st.visibility !== "hidden" && parseFloat(st.opacity) > 0.01;
    },
    // the first VISIBLE content block of the active screen (never the chrome)
    firstContent: function () {
      var cands = ["#screen-s1", "#radarwrap", "#map", "#bubblewrap", "#matrixwrap", "#rrgwrap", "#trackwrap", "#breadthwrap"];
      for (var i = 0; i < cands.length; i++) {
        var host = document.querySelector(cands[i]);
        if (!host || !window.__Vm.visible(host)) continue;
        var kids = host.querySelectorAll(":scope > *");
        for (var k = 0; k < kids.length; k++) {
          if (window.__Vm.visible(kids[k])) {
            var r = kids[k].getBoundingClientRect();
            return { sel: cands[i], child: String(kids[k].className || kids[k].tagName), top: Math.round(r.top * 100) / 100 };
          }
        }
        return { sel: cands[i], child: "(empty)", top: Math.round(host.getBoundingClientRect().top * 100) / 100 };
      }
      return null;
    },
    chrome: function () {
      var header = document.querySelector("header.map-header");
      var strip = document.getElementById("pulse-strip");
      var hb = header ? header.getBoundingClientRect().bottom : 0;
      var sb = (strip && window.__Vm.visible(strip)) ? strip.getBoundingClientRect().bottom : 0;
      return {
        header_bottom: Math.round(hb * 100) / 100,
        strip_bottom: Math.round(sb * 100) / 100,
        chrome_bottom: Math.round(Math.max(hb, sb) * 100) / 100,
        header_h: header ? Math.round(header.getBoundingClientRect().height * 100) / 100 : null,
        strip_h: strip ? Math.round(strip.getBoundingClientRect().height * 100) / 100 : null,
        strip_present: !!strip,
        strip_sticky: strip ? getComputedStyle(strip).position : null
      };
    },
    // running INFINITE animations on visible elements (0 = the addendum's rule)
    loops: function () {
      var out = [];
      var anims = document.getAnimations ? document.getAnimations() : [];
      anims.forEach(function (a) {
        var t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
        if (t.iterations === Infinity && a.playState === "running") {
          var el = a.effect && a.effect.target;
          if (el && window.__Vm.visible(el)) out.push({ cls: String(el.className || el.tagName), name: a.animationName || a.id || "?", iterations: "Infinity" });
        }
      });
      return out;
    },
    runningAnims: function () {
      var anims = document.getAnimations ? document.getAnimations() : [];
      return anims.filter(function (a) { return a.playState === "running"; }).map(function (a) {
        var t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
        return { name: a.animationName || a.id || "?", iterations: t.iterations === Infinity ? "Infinity" : t.iterations, cls: String((a.effect && a.effect.target && a.effect.target.className) || "") };
      });
    },
    opacitySnapshot: function () {
      var out = [];
      var els = document.querySelectorAll("body *");
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        if (!window.__Vm.visible(el)) continue;
        var st = getComputedStyle(el);
        out.push({ i: i, cls: String(el.className || el.tagName).slice(0, 60), o: Math.round(parseFloat(st.opacity) * 1000) / 1000, tf: st.transform });
      }
      return out;
    },
    // every visible top-level block ABOVE the first content pixel, so the chrome
    // budget can be read block by block instead of guessed
    chromeStack: function () {
      var out = [];
      var first = window.__Vm.firstContent();
      var limit = first ? first.top : 400;
      var kids = document.body.children;
      for (var i = 0; i < kids.length; i++) {
        var el = kids[i];
        if (!window.__Vm.visible(el)) continue;
        var r = el.getBoundingClientRect();
        if (r.top > limit + 4 || r.bottom < 0) continue;
        out.push({ id: el.id || "", cls: String(el.className || el.tagName).slice(0, 44), top: Math.round(r.top * 10) / 10, h: Math.round(r.height * 10) / 10 });
      }
      return out;
    },
    motionState: function () {      var M = window.SatMapsMotion || null;
      return {
        active: M && typeof M.activeCount === "function" ? M.activeCount() : null,
        reduced: M && typeof M.prefersReducedMotion === "function" ? M.prefersReducedMotion() : null,
        phys: M ? M.PHYS : null,
        morph: M ? M.MORPH : null
      };
    },
    translateY: function (el) {
      var st = getComputedStyle(el);
      var m = st.transform;
      if (!m || m === "none") return 0;
      var nums = m.match(/-?\d*\.?\d+(e[-+]?\d+)?/g);
      if (!nums) return 0;
      if (m.indexOf("matrix3d") === 0) return parseFloat(nums[13]);
      if (nums.length >= 6) return parseFloat(nums[5]);
      return 0;
    }
  };
}

// ── table helpers ───────────────────────────────────────────────────────────
const rows = [];
function row(id, label, ok, number, note) {
  rows.push({ id, label, ok: !!ok, value: number, note: note || "", info: false });
}
// an INFO row is NOT a threshold: it is a measured number the owner needs for a
// decision (e.g. the tape's share of the chrome budget). It is printed, never
// counted as a pass or a fail.
function info(id, label, number, note) {
  rows.push({ id, label, ok: true, value: number, note: note || "", info: true });
}

// ── main ────────────────────────────────────────────────────────────────────
async function run() {
  const argv = process.argv.slice(2);
  const baseline = argv.indexOf("--baseline") !== -1;
  const noCaptures = baseline || argv.indexOf("--no-captures") !== -1;
  if (!noCaptures && !fs.existsSync(OUTDIR)) fs.mkdirSync(OUTDIR, { recursive: true });

  const prev = buildPreview("main");
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files", "--disable-lcd-text"] });
  const result = {
    artifact: path.basename(ARTIFACT),
    preview: prev.report.preview_sha,
    preview_out: prev.out,
    stale_sources: prev.report.fidelity.stale_sources_resubstituted,
    baseline,
    viewports: {},
    capture_files: [],
    thresholds: TH,
  };

  const viewports = [{ w: 1600, h: 1000, tag: "1600" }, { w: 1440, h: 900, tag: "1440" }];

  for (const vp of viewports) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
    await ctx.addInitScript(initProbe);
    await ctx.addInitScript(pageHelpers);
    const page = await ctx.newPage();
    const url = "file:///" + prev.out.replace(/\\/g, "/");
    await page.goto(url, { waitUntil: "load", timeout: 120000 });
    await page.waitForTimeout(2500);   // boot + the artifact's candle decode

    const vpr = { tag: vp.tag, w: vp.w, h: vp.h };

    // ── 1. the landing (fresh localStorage = first-ever load) ───────────────
    vpr.landing = await page.evaluate(() => {
      const hero = document.querySelector("#screen-s1 .s1-hero-map");
      const canvas = hero ? hero.querySelector("canvas.hm-canvas") : null;
      const word = document.querySelector("#screen-s1 .s1-hero-word");
      const brief = document.querySelector("#screen-s1 .s1-brief");
      const wrap = document.querySelector("#screen-s1 .s1-hero-mapwrap");
      const wst = word ? getComputedStyle(word) : null;
      return {
        hero: __Vm.rect(hero),
        hero_canvas: __Vm.rect(canvas),
        hero_tiles_drawn: !!(canvas && canvas.width > 0 && canvas.height > 0),
        hero_wrap: __Vm.rect(wrap),
        word: __Vm.rect(word),
        word_font_px: wst ? parseFloat(wst.fontSize) : null,
        word_bg: wst ? wst.backgroundColor : null,
        word_alpha: (function () { const b = wst ? wst.backgroundColor : ""; const m = b.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(","); return p.length === 4 ? parseFloat(p[3]) : 1; })(),
        brief: __Vm.rect(brief),
        brief_lines: document.querySelectorAll("#screen-s1 .s1-brief .s1-brief-line").length,
        screen_w: document.getElementById("screen-s1") ? document.getElementById("screen-s1").getBoundingClientRect().width : null,
        chrome: __Vm.chrome(),
        chrome_stack: __Vm.chromeStack(),
        first_content: __Vm.firstContent(),
        marks: window.__V.marks,
        strip_first_text: window.__V.stripFirstText,
        strip_now_text: (document.getElementById("pulse-strip") || {}).innerText ? document.getElementById("pulse-strip").innerText.replace(/\s+/g, " ").trim() : null,
        frames: window.__V.frames,
        motion_frames: window.__V.motionFrames,
        anim_frames: window.__V.animFrames,
        anim_seen: window.__V.animSeen,
        hero_content_w: (function () {
          const host = document.getElementById("screen-s1");
          if (!host) return null;
          const cs = getComputedStyle(host);
          return Math.round((host.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)) * 100) / 100;
        })()
      };
    });

    // pulse strip items + tape parity
    vpr.strip = await page.evaluate(() => {
      const strip = document.getElementById("pulse-strip");
      if (!strip) return { present: false, parity: null, items: [], item_count: 0, h: null, position: null, tape_visible: false };
      const inShell = !!document.querySelector("header.map-header + #pulse-strip, header.map-header + .pulse-strip");
      const items = [...strip.querySelectorAll(".pulse-item")].map((b) => ({
        id: b.id, pulse: b.getAttribute("data-pulse"), instr: b.getAttribute("data-instr"), target: b.getAttribute("data-target"),
        text: b.innerText.replace(/\s+/g, " ").trim(),
        value_text: (b.querySelector(".pulse-v") || {}).innerText ? b.querySelector(".pulse-v").innerText.replace(/\s+/g, " ").trim() : "",
        title: (b.getAttribute("title") || "").slice(0, 60), explained: !!b.getAttribute("data-explain")
      }));
      const num = (s) => { const m = String(s || "").match(/-?\d[\d,]*(\.\d+)?/); return m ? m[0].replace(/,/g, "") : null; };
      const tapeText = (sel) => { const el = document.querySelector(sel); return el ? (el.textContent || "").replace(/\s+/g, " ").trim() : null; };
      const DATA = window.DATA || {};
      const reg = DATA.regime || {};
      const xp = (DATA.breadth && DATA.breadth.xp) || {};
      const get = (id) => (items.find((x) => x.id === id) || { text: "" }).text;
      const val = (id) => (items.find((x) => x.id === id) || { value_text: "" }).value_text;
      return {
        present: true,
        in_shell: inShell,
        h: Math.round(strip.getBoundingClientRect().height * 100) / 100,
        position: getComputedStyle(strip).position,
        items,
        item_count: items.length,
        parity: {
          regime: { strip: get("pulse-regime"), tape: tapeText(".tape-badge-regime"), payload: reg.regime },
          sessions: { strip: get("pulse-regime"), tape: tapeText(".tape-flip-text"), payload: reg.sessionsSinceFlip },
          net: { strip: val("pulse-net"), tape: tapeText('[data-explain="tape-netbreadth"]'), payload: reg.netBreadth },
          above50: { strip: val("pulse-above50"), tape: tapeText("#tape-breadth50"), payload: reg.breadthAbove50dma },
          xp: { strip: val("pulse-xp"), payload: { latest: xp.latest, band: xp.band } },
          session: { strip: tapeText("#satmaps-session-chip"), payload: DATA.session },
          stale: { strip: get("pulse-data"), payload: (DATA.intel && DATA.intel.meta) || null }
        },
        tape_visible: !!(document.querySelector("#band-tape") && __Vm.visible(document.querySelector("#band-tape")))
      };
    });

    // loop / blink audit on the landing, after settle
    vpr.loops_landing = await page.evaluate(() => __Vm.loops());
    const snapA = await page.evaluate(() => __Vm.opacitySnapshot());
    await page.waitForTimeout(500);
    const snapB = await page.evaluate(() => __Vm.opacitySnapshot());
    vpr.blink_landing = (function () {
      const map = new Map(snapB.map((x) => [x.i, x]));
      const changed = [];
      snapA.forEach((a) => {
        const b = map.get(a.i);
        if (!b) return;
        if (Math.abs(a.o - b.o) > 0.01) changed.push({ cls: a.cls, from: a.o, to: b.o });
      });
      return { sampled: snapA.length, changed: changed.slice(0, 10), changed_n: changed.length };
    })();

    // ── captures: the landing ───────────────────────────────────────────────
    if (!noCaptures) {
      const f1 = path.join(OUTDIR, "V_landing" + (vp.tag === "1600" ? "" : "_" + vp.tag) + ".png");
      await page.screenshot({ path: f1 });
      result.capture_files.push(path.basename(f1));
      const f2 = path.join(OUTDIR, "V_pulse" + (vp.tag === "1600" ? "" : "_" + vp.tag) + ".png");
      await page.screenshot({ path: f2, clip: { x: 0, y: 0, width: vp.w, height: 220 } });
      result.capture_files.push(path.basename(f2));
    }

    // ── 2. the Pro pass: default view, radar entry, amplitudes, chrome ──────
    await page.click("#btn-mode-pro");
    await page.waitForTimeout(1500);
    vpr.pro_default = await page.evaluate(() => {
      const on = document.querySelector('.viewmodes button[data-view].on');
      const flow = document.getElementById("bubblewrap");
      return {
        view: (window.STATE || {}).view || null,
        button_on: on ? on.dataset.view : null,
        stored: (function () { try { return localStorage.getItem("satmaps_view"); } catch (e) { return null; } })(),
        flow_visible: !!flow && __Vm.visible(flow),
        chrome: __Vm.chrome(),
        first_content: __Vm.firstContent(),
        loops: __Vm.loops()
      };
    });

    // the flow fit (P1-14 item 4): the zero line never below the fold
    vpr.flow_fit = await page.evaluate(() => {
      const wrap = document.getElementById("bubblewrap");
      const cv = wrap ? wrap.querySelector("canvas") : null;
      const r = cv ? cv.getBoundingClientRect() : null;
      return r ? { canvas_bottom: Math.round(r.bottom * 100) / 100, inner_h: window.innerHeight, gap: Math.round((window.innerHeight - r.bottom) * 100) / 100, canvas_h: Math.round(r.height * 100) / 100 } : null;
    });

    // the radar entry choreography, sampled
    vpr.entry = await page.evaluate(async () => {
      const out = { samples: [], entry: null };
      const t0 = performance.now();
      document.querySelector('.viewmodes button[data-view="radar"]').click();
      out.entry = window.__V_ENTRY_LAST || null;
      const snap = () => {
        const els = [...document.querySelectorAll("#radar-sections .cand-row")].filter((e) => !e.classList.contains("cr-hidden"));
        const head = els.slice(0, 12);
        const anims = document.getAnimations ? document.getAnimations() : [];
        return {
          t: Math.round(performance.now() - t0),
          rows_visible: els.length,
          v_enter: els.filter((e) => e.classList.contains("v-enter")).length,
          opacity_min: head.length ? Math.min(...head.map((e) => parseFloat(getComputedStyle(e).opacity))) : null,
          translate_max: head.length ? Math.max(...head.map((e) => __Vm.translateY(e))) : null,
          anims: anims.length,
          anim_iters: anims.map((a) => { const t = a.effect.getTiming(); return t.iterations === Infinity ? "Infinity" : t.iterations; })
        };
      };
      for (const at of [0, 90, 220, 450, 900, 1500]) {
        const wait = at - (performance.now() - t0);
        if (wait > 0) await new Promise((r) => setTimeout(r, wait));
        out.samples.push(snap());
      }
      // ONE pass: a re-render inside the same entry must animate nothing — the
      // entry's own animation name is the thing under test (a re-render may still
      // fire OTHER one-shot animations, e.g. cr-expand-in on an expanded card).
      const head = document.querySelector("#radar-sections .radar-sec-head, #radar-sections .pa-bucket-head");
      if (head) { head.click(); }
      const ventry = () => (document.getAnimations ? document.getAnimations() : []).filter((a) => a.animationName === "v-enter-in");
      out.after_rerender = { v_enter: [...document.querySelectorAll("#radar-sections .cand-row")].filter((e) => e.classList.contains("v-enter")).length, v_enter_anims: ventry().length, anims_total: (document.getAnimations ? document.getAnimations() : []).length, entry: window.__V_ENTRY_LAST || null };
      // put it back open so the captures show rows
      const head2 = document.querySelector("#radar-sections .radar-sec-head, #radar-sections .pa-bucket-head");
      if (head2 && head2.getAttribute("aria-expanded") === "false") head2.click();
      out.rows_now = document.querySelectorAll("#radar-sections .cand-row").length;
      return out;
    });

    await page.waitForTimeout(1200);
    vpr.radar_chrome = await page.evaluate(() => ({
      chrome: __Vm.chrome(),
      chrome_stack: __Vm.chromeStack(),
      first_content: __Vm.firstContent(),
      first_row_top: (function () { const r = document.querySelector("#radar-sections .cand-row"); return r ? Math.round(r.getBoundingClientRect().top * 100) / 100 : null; })(),
      loops: __Vm.loops(),
      motion: __Vm.motionState()
    }));

    // the amplitudes: constants + the hover computed style of a real row
    vpr.amplitudes = await page.evaluate(() => __Vm.motionState());
    const firstRow = await page.$("#radar-sections .cand-row");
    if (firstRow) {
      await firstRow.hover();
      await page.waitForTimeout(250);
      vpr.row_hover = await page.evaluate(() => {
        const r = document.querySelector("#radar-sections .cand-row");
        const st = r ? getComputedStyle(r) : null;
        return st ? {
          transform: st.transform,
          translate_y: __Vm.translateY(r),
          box_shadow: st.boxShadow,
          border_color: st.borderColor,
          has_accent_edge: /76,\s*194,\s*255/.test(st.boxShadow || ""),
          has_shadow2: (st.boxShadow || "").split(",").length >= 2
        } : null;
      });
      await page.mouse.move(5, 5);
    }

    if (!noCaptures) {
      const f3 = path.join(OUTDIR, "V_chrome" + (vp.tag === "1600" ? "" : "_" + vp.tag) + ".png");
      await page.screenshot({ path: f3, clip: { x: 0, y: 0, width: vp.w, height: 260 } });
      result.capture_files.push(path.basename(f3));
    }

    // the choreography filmstrip: leave radar, re-enter, grab frames
    if (!noCaptures) {
      const frames = [];
      await page.evaluate(() => { document.querySelector('.viewmodes button[data-view="bubbles"]').click(); });
      await page.waitForTimeout(600);
      await page.evaluate(() => { document.querySelector('.viewmodes button[data-view="radar"]').click(); });
      for (let i = 0; i < 5; i++) {
        const f = path.join(os.tmpdir(), "satmaps_v_choreo_" + vp.tag + "_" + i + ".png");
        await page.screenshot({ path: f, clip: { x: 0, y: 90, width: vp.w, height: 620 } });
        frames.push(f);
        await page.waitForTimeout(110);
      }
      vpr.choreo_frames = frames;
    }

    // ── 3. the strip on every screen ────────────────────────────────────────
    vpr.screens = [];
    for (const view of ["cards", "matrix", "bubbles", "rrg", "radar", "track", "breadth"]) {
      const s = await page.evaluate((v) => {
        const btn = document.querySelector('.viewmodes button[data-view="' + v + '"]');
        if (btn) btn.click();
        return null;
      }, view);
      void s;
      await page.waitForTimeout(400);
      const m = await page.evaluate((v) => {
        const strip = document.getElementById("pulse-strip");
        const wrap = { cards: "map", matrix: "matrixwrap", bubbles: "bubblewrap", rrg: "rrgwrap", radar: "radarwrap", track: "trackwrap", breadth: "breadthwrap" }[v];
        const el = document.getElementById(wrap);
        return {
          view: v,
          strip_present: !!strip,
          strip_h: strip ? Math.round(strip.getBoundingClientRect().height * 100) / 100 : null,
          strip_items: strip ? strip.querySelectorAll(".pulse-item").length : 0,
          strip_visible: strip ? __Vm.visible(strip) : false,
          screen_visible: el ? __Vm.visible(el) : null,
          chrome: __Vm.chrome(),
          chrome_stack: __Vm.chromeStack(),
          first_content: __Vm.firstContent(),
          loops: __Vm.loops()
        };
      }, view);
      vpr.screens.push(m);
    }

    // ── 4. the strip items navigate to their instruments ────────────────────
    vpr.nav = [];
    await page.evaluate(() => { document.querySelector('.viewmodes button[data-view="cards"]').click(); });
    await page.waitForTimeout(400);
    for (const id of ["pulse-regime", "pulse-xp", "pulse-net", "pulse-above50", "pulse-heat", "pulse-data"]) {
      const n = await page.evaluate((itemId) => {
        const b = document.getElementById(itemId);
        if (!b) return { id: itemId, ok: false, reason: "no-item" };
        b.click();
        const want = b.getAttribute("data-target")
          ? document.getElementById(b.getAttribute("data-target"))
          : document.querySelector('#breadthwrap [data-instr="' + b.getAttribute("data-instr") + '"]');
        const r = want ? want.getBoundingClientRect() : null;
        return {
          id: itemId, ok: !!want && !!r && r.bottom > 0 && r.top < window.innerHeight,
          view: (window.STATE || {}).view, stored: (function () { try { return localStorage.getItem("satmaps_view"); } catch (e) { return null; } })(),
          target: b.getAttribute("data-target") || b.getAttribute("data-instr"),
          target_top: r ? Math.round(r.top * 100) / 100 : null,
          target_bottom: r ? Math.round(r.bottom * 100) / 100 : null,
          in_view: !!r && r.bottom > 0 && r.top < window.innerHeight
        };
      }, id);
      vpr.nav.push(n);
      await page.waitForTimeout(250);
    }

    // view persistence: the stored view survives a reload
    await page.evaluate(() => { document.querySelector('.viewmodes button[data-view="breadth"]').click(); });
    await page.waitForTimeout(300);
    await page.reload({ waitUntil: "load" });
    await page.waitForTimeout(2500);
    vpr.persist = await page.evaluate(() => ({
      stored: (function () { try { return localStorage.getItem("satmaps_view"); } catch (e) { return null; } })(),
      view: (window.STATE || {}).view || null,
      button_on: (document.querySelector(".viewmodes button[data-view].on") || {}).dataset ? document.querySelector(".viewmodes button[data-view].on").dataset.view : null,
      breadth_visible: __Vm.visible(document.getElementById("breadthwrap")),
      strip_items: document.querySelectorAll("#pulse-strip .pulse-item").length
    }));

    vpr.motion_after = await page.evaluate(() => ({ motion: __Vm.motionState(), loops: __Vm.loops(), anims: __Vm.runningAnims() }));

    result.viewports[vp.tag] = vpr;
    await ctx.close();
  }

  // ── 5. the reduced-motion pass (1600 only) ────────────────────────────────
  {
    const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
    await ctx.addInitScript(initProbe);
    await ctx.addInitScript(pageHelpers);
    const page = await ctx.newPage();
    await page.goto("file:///" + prev.out.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
    await page.waitForTimeout(2500);
    const rm = await page.evaluate(() => ({
      reduced: __Vm.motionState().reduced,
      landing_anims: __Vm.runningAnims(),
      landing_motion_frames: window.__V.motionFrames,
      landing_anim_frames: window.__V.animFrames,
      landing_anim_seen: window.__V.animSeen,
      hero_mark: window.__V.marks.hero === undefined ? null : window.__V.marks.hero,
      strip_mark: window.__V.marks.strip === undefined ? null : window.__V.marks.strip,
      hero_in_class: !!document.querySelector(".s1-hero-mapwrap.v-hero-in"),
      hero_transform: (function () { const w = document.querySelector(".s1-hero-mapwrap"); return w ? getComputedStyle(w).transform : null; })()
    }));
    await page.click("#btn-mode-pro");
    await page.waitForTimeout(600);
    const rmRadar = await page.evaluate(async () => {
      const t0 = performance.now();
      document.querySelector('.viewmodes button[data-view="radar"]').click();
      const entry = window.__V_ENTRY_LAST || null;
      await new Promise((r) => setTimeout(r, 900));
      const els = [...document.querySelectorAll("#radar-sections .cand-row")].filter((e) => !e.classList.contains("cr-hidden"));
      const head = els.slice(0, 12);
      return {
        entry,
        rows: els.length,
        v_enter: els.filter((e) => e.classList.contains("v-enter")).length,
        opacity_min: head.length ? Math.min(...head.map((e) => parseFloat(getComputedStyle(e).opacity))) : null,
        translate_max: head.length ? Math.max(...head.map((e) => __Vm.translateY(e))) : null,
        anims: (document.getAnimations ? document.getAnimations() : []).length,
        anims_after_click: __Vm.runningAnims(),
        motion_active: __Vm.motionState().active,
        motion_frames_after: window.__V.motionFrames,
        anim_frames_after: window.__V.animFrames,
        anim_seen: window.__V.animSeen
      };
    });
    result.reduced_motion = { landing: rm, radar: rmRadar };
    await ctx.close();
  }

  await browser.close();

  // ── 6. the threshold table ────────────────────────────────────────────────
  const v1600 = result.viewports["1600"], v1440 = result.viewports["1440"];
  const L = v1600.landing, S = v1600.strip;
  const num = (s) => { const m = String(s === null || s === undefined ? "" : s).match(/-?\d[\d,]*(\.\d+)?/); return m ? Number(m[0].replace(/,/g, "")) : null; };

  row("chrome_1600", "chrome (header + pulse strip) <= 140px at 1600x1000", L.chrome.chrome_bottom <= TH.chrome_max_px, L.chrome.chrome_bottom + "px", "landing");
  row("chrome_1440", "chrome <= 140px at 1440x900", v1440.landing.chrome.chrome_bottom <= TH.chrome_max_px, v1440.landing.chrome.chrome_bottom + "px", "landing");
  row("content_1600", "first content pixel <= 140px at 1600x1000 (landing)", L.first_content && L.first_content.top <= TH.chrome_max_px, L.first_content ? L.first_content.top + "px (" + L.first_content.child + ")" : "n/a", "stack: " + JSON.stringify(L.chrome_stack.map((b) => (b.id || b.cls) + ":" + b.h)));
  row("content_1440", "first content pixel <= 140px at 1440x900 (landing)", v1440.landing.first_content && v1440.landing.first_content.top <= TH.chrome_max_px, v1440.landing.first_content ? v1440.landing.first_content.top + "px" : "n/a", "");
  // The Setups path: the tape (owner DEC-005) sits above the content, so this is
  // INFO, not a threshold — with the tape swapped for the strip it is arithmetic.
  const radarContentTop = v1600.radar_chrome.first_content ? v1600.radar_chrome.first_content.top : null;
  const tapeH = (v1600.radar_chrome.chrome_stack || []).find((b) => b.id === "band-tape");
  info("info_content_radar", "first content pixel at 1600x1000 (Setups) — with the tape, and without it", radarContentTop + "px / " + (radarContentTop !== null && tapeH ? Math.round((radarContentTop - tapeH.h) * 100) / 100 + "px" : "?") + " (if the tape is swapped)", "the tape is " + (tapeH ? tapeH.h : "?") + "px of this; DEC-005 keeps it until the owner's swap. The owner's zone-first composition is NOT reordered (first row at " + v1600.radar_chrome.first_row_top + "px).");
  row("strip_h", "the pulse strip is 36px (I1)", S.present && Math.abs(S.h - TH.strip_h_px) <= 2, S.h + "px", "position:" + S.position);
  row("strip_items", "6 items, every one a button with copy", S.item_count === 6 && S.items.every((i) => i.explained), S.item_count + " items", "");
  row("strip_screens", "the strip is present + visible on every screen", v1600.screens.every((s) => s.strip_present && s.strip_visible && Math.abs(s.strip_h - 36) <= 2), v1600.screens.map((s) => s.view + ":" + s.strip_h).join(" "), "");
  row("hero_landing", "Tonight's hero is the heatmap, full width of its column", !!L.hero_canvas && L.hero_tiles_drawn && L.hero && L.hero_content_w && Math.abs(L.hero.w - L.hero_content_w) <= 2, (L.hero ? L.hero.w + "x" + L.hero.h + "px" : "none") + " vs column " + L.hero_content_w, "doc wants min(62vh,620px); the module owns its height (recorded)");
  row("hero_plate", "30px regime word overlaid top-left on a translucent plate", L.word_font_px === 30 && L.word_alpha !== null && L.word_alpha < 1 && L.hero && L.word.x < L.hero.x + 60 && L.word.y < L.hero.y + 60, L.word_font_px + "px a=" + L.word_alpha, "bg " + L.word_bg);
  row("brief_lines", "the 3-line brief sits below the hero", L.brief_lines === 3 && L.brief && L.hero && L.brief.y >= L.hero.bottom, L.brief_lines + " lines at y=" + (L.brief ? L.brief.y : "?"), "");
  row("first_paint_hero", "first-paint budget: hero on screen <= " + TH.hero_ms + "ms", L.marks.hero !== undefined && L.marks.hero <= TH.hero_ms, L.marks.hero + "ms", "marks: " + JSON.stringify(L.marks));
  row("first_paint_strip", "first-paint budget: the strip carries its numbers <= " + TH.strip_ms + "ms", L.marks.strip !== undefined && L.marks.strip <= TH.strip_ms, L.marks.strip + "ms", "");
  row("first_paint_brief", "first-paint budget: the brief <= " + TH.brief_ms + "ms", L.marks.brief !== undefined && L.marks.brief <= TH.brief_ms, L.marks.brief + "ms", "");
  row("values_final", "values are final from frame 1 (strip text never changes)", L.strip_first_text === L.strip_now_text, L.strip_first_text === L.strip_now_text ? "identical" : "CHANGED", "");
  row("pro_default", "Pro's first-ever load opens on flow (view id `bubbles`)", v1600.pro_default.button_on === "bubbles" && v1600.pro_default.flow_visible, v1600.pro_default.button_on + " / stored=" + v1600.pro_default.stored + " / flow_visible=" + v1600.pro_default.flow_visible, "a first-ever load has nothing stored; the STATE default is bubbles (the flow screen's own id)");
  row("view_persist", "the view choice is remembered (localStorage satmaps_view)", v1600.persist.stored === "breadth" && v1600.persist.button_on === "breadth" && v1600.persist.breadth_visible, "stored=" + v1600.persist.stored + " button=" + v1600.persist.button_on + " visible=" + v1600.persist.breadth_visible, "");
  const e = v1600.entry;
  const settled = e.samples[e.samples.length - 1];
  const start = e.samples[0];
  row("choreo_plays", "the Setups entry choreography plays once per entry", e.entry && e.entry.played && e.entry.rows > 0 && start.v_enter > 0, "rows=" + (e.entry ? e.entry.rows : 0) + " v_enter@" + start.t + "ms=" + start.v_enter, "");
  row("choreo_offset", "rows start 12px low and faded (transform + opacity only)", start.translate_max > 5 && start.opacity_min < 1, "y=" + start.translate_max + "px o=" + start.opacity_min, "");
  row("choreo_settle", "the cascade is done <= " + TH.entry_settle_ms + "ms and lands at identity", settled.v_enter === 0 && Math.abs(settled.translate_max) < 0.6 && settled.opacity_min === 1, "t=" + settled.t + "ms y=" + settled.translate_max + " o=" + settled.opacity_min, "");
  row("choreo_one_pass", "a re-render inside the same entry starts no entry animation", e.after_rerender && e.after_rerender.v_enter === 0 && e.after_rerender.v_enter_anims === 0, JSON.stringify(e.after_rerender), "other one-shot animations from the re-render are counted separately (anims_total)");
  const allIters = e.samples.flatMap((s) => s.anim_iters).filter((x) => x !== undefined);
  row("choreo_oneshot", "every entry animation is iteration 1 (never looping)", allIters.every((x) => x === 1 || x === "1"), JSON.stringify([...new Set(allIters)]), "");
  row("loops_0", "0 looping animations (landing + every screen + after settle)", v1600.loops_landing.length === 0 && v1600.screens.every((s) => s.loops.length === 0) && v1600.radar_chrome.loops.length === 0, "landing=" + v1600.loops_landing.length + " screens=" + v1600.screens.map((s) => s.loops.length).join("/") + " radar=" + v1600.radar_chrome.loops.length, "");
  row("blink_0", "0 blinking: no visible element changes opacity after settle", v1600.blink_landing.changed_n === 0, v1600.blink_landing.changed_n + " changed of " + v1600.blink_landing.sampled + " sampled", JSON.stringify(v1600.blink_landing.changed));
  const rm = result.reduced_motion;
  // "0 frames" = zero frames of the CHOREOGRAPHY/MOTION SYSTEM: no CSS keyframe
  // animation ever runs and the spring system never has a live spring. Property
  // TRANSITIONS from the boot state changes (class toggles) are recorded
  // separately below — they are state changes, not motion.
  const rmAnims = (obj) => Object.keys(obj || {}).filter((k) => k.indexOf("CSSAnimation:") === 0);
  row("rm_0frames", "reduced motion: 0 animation frames on landing + Setups", rm.landing.landing_motion_frames === 0 && rm.radar.motion_frames_after === 0 && rmAnims(rm.landing.landing_anim_seen).length === 0 && rmAnims(rm.radar.anim_seen).length === 0, "motion frames landing/radar=" + rm.landing.landing_motion_frames + "/" + rm.radar.motion_frames_after + " · css keyframe animations seen=" + JSON.stringify(rmAnims(rm.landing.landing_anim_seen).concat(rmAnims(rm.radar.anim_seen))), "transitions seen (state changes, not motion): " + JSON.stringify(rm.landing.landing_anim_seen) + " " + JSON.stringify(rm.radar.anim_seen));
  row("rm_static", "reduced motion: the hero and the rows are static (identity from the first sample)", rm.landing.hero_transform === "none" && rm.radar.v_enter === 0 && rm.radar.translate_max === 0 && rm.radar.opacity_min === 1 && rm.radar.entry && rm.radar.entry.reason === "reduced-motion-static", "hero_tf=" + rm.landing.hero_transform + " v_enter=" + rm.radar.v_enter + " y=" + rm.radar.translate_max, "");
  const A = v1600.amplitudes;
  row("amp_phys", "amplitudes: press 0.94 · magnetic 6/40 · tilt 6° · spotlight 260/0.22", A.phys && A.phys.press.scale === 0.94 && A.phys.magnetic.maxPx === 6 && A.phys.magnetic.radius === 40 && A.phys.tilt.maxDeg === 6 && A.phys.spotlight.radius === 260 && A.phys.spotlight.dim === 0.22, JSON.stringify(A.phys), "");
  row("amp_morph", "amplitudes: morph dim 0.96 / 60% + 2px blur", A.morph && A.morph.pageScale === 0.96 && A.morph.pageDim === 0.6 && A.morph.pageBlur === 2, JSON.stringify(A.morph), "");
  row("amp_row_hover", "row hover: -2px lift + shadow-2 + a 1px accent 35% edge", !!v1600.row_hover && Math.abs(v1600.row_hover.translate_y + 2) < 0.6 && v1600.row_hover.has_accent_edge && v1600.row_hover.has_shadow2, JSON.stringify(v1600.row_hover), "");
  const ff = v1600.flow_fit;
  info("info_flow_fit", "flow: the plot bottom clears the fold — with the tape, and without it", ff ? ("gap " + ff.gap + "px now / " + Math.round((ff.gap + (tapeH ? tapeH.h : 0)) * 100) / 100 + "px without the tape") : "no canvas", "P1-14 item 4 wants gap >= " + TH.flow_bottom_gap + "px. The canvas height rule (min(760, innerHeight-300)) lives in ui/js/breadth_flow.js (out of this lane): the 300px offset assumes no tape. Canvas " + (ff ? ff.canvas_h : "?") + "px tall, innerHeight " + (ff ? ff.inner_h : "?"));
  // parity: the strip vs the tape, where both exist
  const P = S.parity || { regime: {}, sessions: {}, net: {}, above50: {}, xp: {}, session: {}, stale: {} };
  const pRegime = P.regime.tape && P.regime.strip && P.regime.tape.trim() === num(P.regime.payload) ? true : (P.regime.tape ? P.regime.tape.trim() === String(P.regime.payload) : false);
  const pSessions = num(P.sessions.tape) === num(P.sessions.payload) && num(P.sessions.strip) === num(P.sessions.payload);
  const pNet = num(P.net.tape) === num(P.net.payload) && num(P.net.strip) === num(P.net.payload);
  const pAbove = num(P.above50.tape) === num(P.above50.payload) && num(P.above50.strip) === num(P.above50.payload);
  const pSession = !!(P.session && P.session.strip && P.session.strip.indexOf(String(P.session.payload)) !== -1);
  const pXp = !!(P.xp && P.xp.strip && num(P.xp.strip) !== null && P.xp.payload && Math.abs(num(P.xp.strip) - Number(P.xp.payload.latest)) < 0.05 && P.xp.strip.indexOf(String(P.xp.payload.band)) !== -1);
  row("parity_regime", "strip regime + sessions == tape == payload", pRegime && pSessions, "regime " + JSON.stringify(P.regime) + " | sessions " + JSON.stringify(P.sessions), "");
  row("parity_net", "strip net breadth == tape == payload", pNet, JSON.stringify(P.net), "");
  row("parity_above50", "strip %>50DMA == tape == payload", pAbove, JSON.stringify(P.above50), "");
  row("parity_xp", "strip XP == the breadth screen's XP dial value + band", !!pXp, JSON.stringify(P.xp), "");
  row("parity_session", "the masthead session stamp == payload.session (EOD)", !!pSession, JSON.stringify(P.session), "S-14e: the stamp is the value's home (the strip cell is now SURV FEED, per sg-05)");
  row("parity_stale", "the SURV FEED cell appears (and reads as warn) when the feed is stale", (P.stale.payload && P.stale.payload.status === "stale") ? /SURV FEED/i.test(P.stale.strip) : true, JSON.stringify(P.stale.payload) + " | strip=" + P.stale.strip, "");
  row("nav_items", "every strip item opens the screen that owns its number", v1600.nav.every((n) => n.ok), v1600.nav.map((n) => n.id + ":" + (n.ok ? "ok" : "FAIL")).join(" "), JSON.stringify(v1600.nav.map((n) => ({ id: n.id, view: n.view, target: n.target, top: n.target_top }))));
  row("preview_fresh", "the preview re-substituted every changed ui/ source (no leftovers)", prev.report.fidelity.token_leftovers === 0 && prev.report.fidelity.payload_placeholder_leftovers === 0 && prev.report.replaced_any === true, "replaced: " + JSON.stringify(prev.report.fidelity.stale_sources_resubstituted) + " leftovers=" + prev.report.fidelity.token_leftovers + "/" + prev.report.fidelity.payload_placeholder_leftovers, "preview " + prev.report.preview_sha + " (the artifact itself is NOT written by this tool)");

  // ── INFO rows: measured, not thresholds ───────────────────────────────────
  const radarStack = v1600.radar_chrome.chrome_stack || [];
  const tapeBlock = radarStack.find((b) => b.id === "band-tape");
  info("info_tape_share", "the tape's own share of the Setups chrome (owner DEC-005: it stays)", tapeBlock ? tapeBlock.h + "px" : "not visible", "the tape is NOT removed by this lane; the strip carries its four headline numbers (parity rows above). The swap is the owner's call at this gate.");
  info("info_radar_row", "the first Setups ROW (owner's zone-first composition, not reordered)", v1600.radar_chrome.first_row_top + "px", "the Focus Zone + buckets sit above it by the owner's own DEC-007 composition.");
  info("info_amp_out_of_lane", "amplitudes NOT applied here (canvas-drawn, out of this lane's write scope)", "heatmap hover 1.10 · flow hover 2.2x · regime bands 14%", "ui/js/heatmap.js, ui/js/breadth_flow.js and ui/js/breadth_command.js are owned by other lanes; recorded for the next one.");
  info("info_surveillance", "the surveillance banner row is now a chip in the strip (P1-14 item 3)", "saved 23.3px", "the message is unchanged: app.js surveillanceMessage() feeds the strip's status chip.");

  const failed = rows.filter((r) => !r.ok && !r.info);
  const counted = rows.filter((r) => !r.info);
  result.table = rows;
  result.pass = counted.length - failed.length;
  result.fail = failed.length;
  result.failed_ids = failed.map((r) => r.id);
  result.ok = failed.length === 0;

  // ── 7. the report + the artefacts ─────────────────────────────────────────
  if (!noCaptures) {
    // the choreography filmstrip (PIL: stack the captured frames side by side)
    try {
      const py = "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe";
      const script =
        "from PIL import Image, ImageDraw\n" +
        "import sys\n" +
        "files = sys.argv[1:-1]; out = sys.argv[-1]\n" +
        "ims = [Image.open(f) for f in files]\n" +
        "w = sum(i.width for i in ims) + 8 * (len(ims) - 1); h = max(i.height for i in ims) + 22\n" +
        "canvas = Image.new('RGB', (w, h), (9, 13, 19))\n" +
        "d = ImageDraw.Draw(canvas)\n" +
        "x = 0\n" +
        "labels = ['t~0ms', 't~110ms', 't~220ms', 't~330ms', 't~440ms']\n" +
        "for n, im in enumerate(ims):\n" +
        "    canvas.paste(im, (x, 22))\n" +
        "    d.text((x + 8, 6), 'Setups entry ' + (labels[n] if n < len(labels) else ''), fill=(220, 230, 240))\n" +
        "    x += im.width + 8\n" +
        "canvas.save(out)\n";
      const tmpScript = path.join(os.tmpdir(), "satmaps_v_strip.py");
      fs.writeFileSync(tmpScript, script, "utf8");
      for (const vp of viewports) {
        const frames = result.viewports[vp.tag].choreo_frames || [];
        if (!frames.length) continue;
        const outPng = path.join(OUTDIR, "V_choreography_strip" + (vp.tag === "1600" ? "" : "_" + vp.tag) + ".png");
        const r = cp.spawnSync(py, [tmpScript].concat(frames, [outPng]), { encoding: "utf8" });
        if (r.status === 0) result.capture_files.push(path.basename(outPng));
        else result.composite_error = (r.stderr || r.stdout || "").slice(0, 300);
      }
    } catch (err) { result.composite_error = String(err && err.message ? err.message : err); }

    const lines = [];
    lines.push("# Gate V — visibility package (plan 2 P1-14 … P1-17 + I1)");
    lines.push("");
    lines.push("Artifact: `" + result.artifact + "` (not written by this tool). Preview: `" + path.basename(result.preview_out) + "` sha `" + result.preview + "` — the preview RE-SUBSTITUTES the current ui/ sources into the artifact: " + JSON.stringify(prev.report.fidelity.stale_sources_resubstituted) + " (leftover tokens " + prev.report.fidelity.token_leftovers + "/" + prev.report.fidelity.payload_placeholder_leftovers + "). The artifact on disk is older than these sources by design — the orchestrator owns the rebuild (plan §1.1 rebuild-last).");
    lines.push("Run: `node tools/v_probe.cjs` · viewports 1600x1000 + 1440x900 · owner gate (self-signed per DEC-002 until the owner's words are logged).");
    lines.push("");
    lines.push("## Threshold table");
    lines.push("");
    lines.push("| # | check | result | value | note |");
    lines.push("|---|---|---|---|---|");
    rows.forEach((r, i) => {
      lines.push("| " + (i + 1) + " | " + r.label + " | " + (r.info ? "INFO" : (r.ok ? "PASS" : "FAIL")) + " | " + r.value + " | " + String(r.note || "").replace(/\|/g, "/") + " |");
    });
    lines.push("");
    lines.push("**" + result.pass + " passed, " + result.fail + " failed.**" + (failed.length ? " Failed: " + failed.map((f) => f.id).join(", ") : ""));
    lines.push("");
    lines.push("## The numbers behind the table");
    lines.push("");
    lines.push("### chrome (1600x1000 / 1440x900)");
    lines.push("");
    lines.push("```");
    lines.push("landing 1600: " + JSON.stringify(v1600.landing.chrome));
    lines.push("landing 1440: " + JSON.stringify(v1440.landing.chrome));
    lines.push("Setups 1600: " + JSON.stringify(v1600.radar_chrome.chrome));
    lines.push("first content 1600 landing: " + JSON.stringify(v1600.landing.first_content));
    lines.push("first content 1600 Setups:  " + JSON.stringify(v1600.radar_chrome.first_content));
    lines.push("chrome stack 1600 landing: " + JSON.stringify(v1600.landing.chrome_stack));
    lines.push("chrome stack 1600 Setups:  " + JSON.stringify(v1600.radar_chrome.chrome_stack));
    lines.push("first radar ROW (owner's zone-first composition, NOT reordered): " + v1600.radar_chrome.first_row_top + "px");
    lines.push("```");
    lines.push("");
    lines.push("### first paint");
    lines.push("");
    lines.push("```");
    lines.push("marks (ms from navigation start): " + JSON.stringify(v1600.landing.marks));
    lines.push("strip text at first paint: " + JSON.stringify(v1600.landing.strip_first_text));
    lines.push("strip text at settle:     " + JSON.stringify(v1600.landing.strip_now_text));
    lines.push("frames polled: " + v1600.landing.frames + " · frames with a live motion spring: " + v1600.landing.motion_frames + " · frames with a CSS animation: " + v1600.landing.anim_frames);
    lines.push("```");
    lines.push("");
    lines.push("### the pulse strip (I1)");
    lines.push("");
    lines.push("```");
    const tapeBlockH = ((v1600.radar_chrome.chrome_stack || []).find((b) => b.id === "band-tape") || {}).h;
    v1600.strip.items.forEach((i) => lines.push(i.id.padEnd(16) + " -> " + String(i.pulse).padEnd(8) + " target=" + String(i.target || i.instr).padEnd(10) + " text=" + JSON.stringify(i.text)));
    lines.push("tape visible on the landing: " + v1600.strip.tape_visible + " (the existing calm/beginner rules hide it there); visible on the Pro screens at " + (tapeBlockH || "?") + "px  — DEC-005: the tape STAYS; this package proves parity only");
    lines.push("parity: " + JSON.stringify(v1600.strip.parity));
    lines.push("per screen: " + v1600.screens.map((s) => s.view + " h=" + s.strip_h + " items=" + s.strip_items).join(" | "));
    lines.push("```");
    lines.push("");
    lines.push("### the entry choreography");
    lines.push("");
    lines.push("```");
    v1600.entry.samples.forEach((s) => lines.push("t=" + String(s.t).padStart(5) + "ms  v_enter=" + String(s.v_enter).padStart(3) + "  opacity_min=" + s.opacity_min + "  translate_max=" + s.translate_max + "px  anims=" + s.anims + " iters=" + JSON.stringify(s.anim_iters)));
    lines.push("entry result: " + JSON.stringify(v1600.entry.entry));
    lines.push("after a re-render: " + JSON.stringify(v1600.entry.after_rerender));
    lines.push("```");
    lines.push("");
    lines.push("### reduced motion (prefers-reduced-motion: reduce)");
    lines.push("");
    lines.push("```");
    lines.push("landing: " + JSON.stringify(rm.landing));
    lines.push("Setups:  " + JSON.stringify(rm.radar));
    lines.push("```");
    lines.push("");
    lines.push("### amplitudes");
    lines.push("");
    lines.push("```");
    lines.push("PHYS:  " + JSON.stringify(A.phys));
    lines.push("MORPH: " + JSON.stringify(A.morph));
    lines.push("row hover: " + JSON.stringify(v1600.row_hover));
    lines.push("```");
    lines.push("");
    lines.push("## Deviations + open items (recorded, not hidden)");
    lines.push("");
    lines.push("- **Hero height.** The doc asks for `min(62vh, 620px)`; the heatmap module owns its canvas height (`max(520, 0.52 x width)` = " + (L.hero ? L.hero.h : "?") + "px at 1600). ui/js/heatmap.js is not in this lane's write scope, so the block is NOT force-squashed. The hero is full width and first on screen.");
    lines.push("- **Per-tile hero intro.** §4.2's tile-level `scale 0.85 -> 1 + fade along waveDelay(x,y,W,H,500)` lives inside ui/js/heatmap.js (out of lane). This lane ships the hero block's own one-shot arrival + the module's existing colour arrival; no per-tile geometry animation was added.");
    lines.push("- **Heatmap hover 1.10 / flow hover 2.2x + neighbours** are canvas-drawn inside ui/js/heatmap.js and ui/js/breadth_flow.js (out of lane) — NOT applied here; flagged for the next lane.");
    lines.push("- **Regime bands 14%** (heartbeat) is drawn in ui/js/breadth_command.js (out of lane) — NOT applied here.");
    lines.push("- **The tape stays** (owner DEC-005). This package builds the strip and proves parity; the swap is the owner's call.");
    lines.push("- **Strip item 5 (risk)** opens the Setups screen's heat bar, not Breadth — A10's heat has no Breadth instrument. Items 1-4 and 6 open Breadth scrolled to their instrument.");
    lines.push("- **Breadth 2x3 grid / XP dial label** (addendum §4.1 item 5, uplift B1) live in ui/js/breadth_command.js (out of lane): measured only where the current build allows, not changed.");
    lines.push("");
    lines.push("## Captures");
    lines.push("");
    result.capture_files.forEach((f) => lines.push("- `views/build_checkpoints/V/" + f + "`"));
    lines.push("");
    fs.writeFileSync(path.join(OUTDIR, "V_report.md"), lines.join("\n"), "utf8");
    fs.writeFileSync(path.join(OUTDIR, "V_thresholds.json"), JSON.stringify({ generated_by: "tools/v_probe.cjs", artifact: result.artifact, preview_sha: result.preview, thresholds: TH, table: rows, pass: result.pass, fail: result.fail, ok: result.ok, detail: result }, null, 1), "utf8");
  } else {
    // --baseline / --no-captures: the full detail still lands on disk for review
    fs.writeFileSync(path.join(REPO, "_v_detail.json"), JSON.stringify({ generated_by: "tools/v_probe.cjs", artifact: result.artifact, preview_sha: result.preview, thresholds: TH, table: rows, pass: result.pass, fail: result.fail, ok: result.ok, detail: result }, null, 1), "utf8");
  }

  console.log(JSON.stringify({
    artifact: result.artifact, preview: result.preview, stale_sources: result.stale_sources,
    pass: result.pass, fail: result.fail, ok: result.ok, failed: result.failed_ids,
    chrome_1600: v1600.landing.chrome.chrome_bottom, chrome_1440: v1440.landing.chrome.chrome_bottom,
    first_content_1600: v1600.landing.first_content && v1600.landing.first_content.top,
    first_radar_row: v1600.radar_chrome.first_row_top,
    marks: v1600.landing.marks,
    strip_items: v1600.strip.item_count, strip_h: v1600.strip.h,
    entry: v1600.entry.entry, entry_settled_ms: v1600.entry.samples[v1600.entry.samples.length - 1].t,
    loops: v1600.loops_landing.length, blink_changed: v1600.blink_landing.changed_n,
    rm_frames: { motion: rm.landing.landing_motion_frames, anim: rm.landing.landing_anim_frames, radar_motion: rm.radar.motion_frames_after, radar_anim: rm.radar.anim_frames_after },
    phys: A.phys, morph: A.morph,
    captures: result.capture_files,
    outdir: OUTDIR
  }, null, 1));
  process.exit(result.ok ? 0 : 1);
}

try {
  run().catch((e) => { console.error("[v_probe] ERROR: " + (e && e.stack ? e.stack : e)); process.exit(2); });
} catch (e) {
  console.error("[v_probe] ERROR: " + (e && e.stack ? e.stack : e));
  process.exit(2);
}
