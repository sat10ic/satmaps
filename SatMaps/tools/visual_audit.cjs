#!/usr/bin/env node
// tools/visual_audit.cjs — Node + Playwright visual measurement toolkit for SatMaps artifacts.
//
// CLI (exact):
//   node tools/visual_audit.cjs <html_path> <checkpoint_id> [--out views/build_checkpoints/<checkpoint_id>/]
//
// Optional flags:
//   --out DIR            output directory (default views/build_checkpoints/<checkpoint_id>/)
//   --viewport WxH       viewport (default 1440x900)
//   --dsf N              deviceScaleFactor (default 2, so canvas crispness is a real DPR test)
//   --timeout MS         boot timeout (default 120000)
//   --settle MS          extra settle wait after boot (default 3000)
//   --selectors a,b,c    override audited selectors (default: body,.radar-card,.s1-setup-card,#cw-tv-container,header)
//   --determinism-vs P   compare deterministic core against an earlier report.json and record the verdict
//
// Every run writes report.json, report.md and screenshots into the out dir.
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const PLAYWRIGHT_CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => {
  PLAYWRIGHT_CANDIDATES.push(path.join(p, "playwright"));
});

function loadPlaywright() {
  const tried = [];
  for (const c of PLAYWRIGHT_CANDIDATES) {
    try {
      const mod = require(c);
      const v = (() => { try { return require(path.join(c, "package.json")).version; } catch (_) { return "unknown"; } })();
      return { mod, resolved: c, version: v };
    } catch (e) { tried.push(c + " (" + e.code + ")"); }
  }
  throw new Error("playwright not resolvable. tried: " + tried.join(", "));
}

const DEFAULT_SELECTORS = ["body", ".radar-card", ".s1-setup-card", "#cw-tv-container", "header", ".sc-geo *"];

const BANNED_STRINGS = [
  "Indian equities closed",
  "demonstrated the strongest",
  "Tap for",
  "Explore Market Map",
  "Treat as speculative momentum",
  "Position sized to exact risk percentage",
];

const TEXT_COUNT_PATTERNS = ["NSE", "sector", "breadth", "momentum", "risk", "setup", "breakout", "volume"];

// ---------- CLI ----------
function parseArgs(argv) {
  const pos = [];
  const flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next !== undefined && !next.startsWith("--")) { flags[key] = next; i++; }
      else flags[key] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

function sha256File(p) {
  const h = crypto.createHash("sha256");
  h.update(fs.readFileSync(p));
  return h.digest("hex");
}

function sha256(s) {
  return crypto.createHash("sha256").update(s).digest("hex");
}

// Canonical JSON: stable key order, rounded floats, so hashes are reproducible.
function canonical(value) {
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  if (value && typeof value === "object") {
    return "{" + Object.keys(value).sort().map((k) => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
  }
  if (typeof value === "number") return Number.isFinite(value) ? String(Number(value.toFixed(4))) : "null";
  if (value === undefined) return "null";
  return JSON.stringify(value);
}

// Fields that are inherently timing-dependent and therefore excluded from the determinism hash.
const VOLATILE_TOP_KEYS = [
  "run.started_utc", "run.runtime_s", "run.boot_ms",
  "checks.fps_probe", "checks.rect_trace",
  "summary.fps_probe_median", "summary.fps_probe_hover_median",
  "summary.fps_probe_p95_frame_ms", "summary.fps_probe_max_frame_ms",
];

function deterministicCore(report) {
  const checks = {};
  for (const k of Object.keys(report.checks)) {
    if (k === "fps_probe" || k === "rect_trace") continue;
    checks[k] = report.checks[k];
  }
  const summary = {};
  for (const k of Object.keys(report.summary)) {
    if (/^fps_probe/.test(k)) continue;
    summary[k] = report.summary[k];
  }
  return {
    artifact: { sha256: report.artifact.sha256, bytes: report.artifact.bytes },
    checks,
    summary,
  };
}

// ---------- in-page library (installed into the page context) ----------
// All 11 measurement functions live in the page so they can read live DOM geometry.
function installPageLib() {
  window.__VA = (function () {
    var CFG = window.__VA_CFG || {};
    var BANNED = CFG.banned || [];
    var EMOJI_RE = /\p{Extended_Pictographic}/gu;

    // --- colour helpers ---
    function parseColor(s) {
      if (!s) return [0, 0, 0, 0];
      s = String(s).trim().toLowerCase();
      if (s === "transparent" || s === "none") return [0, 0, 0, 0];
      var m = s.match(/^rgba?\(([^)]+)\)$/);
      if (m) {
        var parts = m[1].split(/[\s,\/]+/).filter(function (x) { return x !== ""; });
        var r = parseFloat(parts[0]), g = parseFloat(parts[1]), b = parseFloat(parts[2]);
        var a = parts.length > 3 ? parseFloat(parts[3]) : 1;
        return [r, g, b, isNaN(a) ? 1 : a];
      }
      m = s.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)$/);
      if (m) {
        return [parseFloat(m[1]) * 255, parseFloat(m[2]) * 255, parseFloat(m[3]) * 255, m[4] === undefined ? 1 : parseFloat(m[4])];
      }
      return [0, 0, 0, 0];
    }

    function composite(fg, bg) { // fg over bg, straight alpha
      var a = fg[3] + bg[3] * (1 - fg[3]);
      if (a === 0) return [0, 0, 0, 0];
      return [
        (fg[0] * fg[3] + bg[0] * bg[3] * (1 - fg[3])) / a,
        (fg[1] * fg[3] + bg[1] * bg[3] * (1 - fg[3])) / a,
        (fg[2] * fg[3] + bg[2] * bg[3] * (1 - fg[3])) / a,
        a,
      ];
    }

    function relLum(c) {
      var ch = [c[0], c[1], c[2]].map(function (v) {
        v = v / 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
      });
      return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
    }

    function contrastRatio(fg, bg) {
      var l1 = relLum(fg), l2 = relLum(bg);
      var hi = Math.max(l1, l2), lo = Math.min(l1, l2);
      return (hi + 0.05) / (lo + 0.05);
    }

    // Composite background alpha up the ancestor chain; flags gradients/images as uncertain.
    function effectiveBg(el) {
      var chain = [];
      var n = el;
      while (n && n.nodeType === 1) { chain.push(n); n = n.parentElement; }
      var acc = [255, 255, 255, 1]; // page canvas default
      var uncertain = null;
      for (var i = chain.length - 1; i >= 0; i--) {
        var cs = getComputedStyle(chain[i]);
        acc = composite(parseColor(cs.backgroundColor), acc);
        if (!uncertain && cs.backgroundImage && cs.backgroundImage !== "none") {
          uncertain = (chain[i].id ? "#" + chain[i].id : chain[i].tagName.toLowerCase() + "." + String(chain[i].className || "").split(" ")[0]);
        }
      }
      return { rgba: acc, uncertain: uncertain };
    }

    function hex(c) {
      function h(v) { var s = Math.max(0, Math.min(255, Math.round(v))).toString(16); return s.length === 1 ? "0" + s : s; }
      return "#" + h(c[0]) + h(c[1]) + h(c[2]);
    }

    // --- visibility / scope helpers ---
    function visible(el) {
      if (!el || el.nodeType !== 1) return false;
      var cs = getComputedStyle(el);
      if (cs.display === "none" || cs.visibility !== "visible") return false;
      if (parseFloat(cs.opacity) < 0.05) return false;
      var r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return false;
      var p = el.parentElement, hops = 0;
      while (p && hops < 8) {
        var pcs = getComputedStyle(p);
        if (pcs.display === "none" || pcs.visibility === "hidden" || parseFloat(pcs.opacity) < 0.05) return false;
        p = p.parentElement; hops++;
      }
      return true;
    }

    function clsOf(el) {
      var c = el.className;
      if (c && typeof c === "object" && "baseVal" in c) return String(c.baseVal || "");
      return String(c || "");
    }

    function label(el) {
      if (!el || el.nodeType !== 1) return "?";
      var s = el.tagName.toLowerCase();
      if (el.id) s += "#" + el.id;
      var cls = clsOf(el).trim().split(/\s+/).filter(Boolean).slice(0, 3).join(".");
      if (cls) s += "." + cls;
      return s;
    }

    function pathOf(el) {
      var out = [], n = el, depth = 0;
      while (n && n.nodeType === 1 && depth < 6) {
        var s = n.tagName.toLowerCase();
        if (n.id) { out.unshift(s + "#" + n.id); break; }
        var cls = clsOf(n).trim().split(/\s+/).filter(Boolean).slice(0, 2).join(".");
        if (cls) s += "." + cls;
        out.unshift(s); n = n.parentElement; depth++;
      }
      return out.join(" > ");
    }

    // scope(sel): matched elements + their descendants (the audited element set).
    function scope(sel) {
      if (!sel || sel === "body" || sel === ":root" || sel === "html") {
        var visBody = visible(document.body);
        return { selector: sel || "body", matched: [document.body], els: Array.from(document.querySelectorAll("body *")), visible_matched: visBody, visible_count: visBody ? 1 : 0, exists: true };
      }
      var matched = Array.from(document.querySelectorAll(sel));
      var els = [];
      var seen = new Set();
      matched.forEach(function (m) {
        els.push(m);
        m.querySelectorAll("*").forEach(function (d) { els.push(d); });
      });
      els = els.filter(function (e) { if (seen.has(e)) return false; seen.add(e); return true; });
      return {
        selector: sel,
        matched: matched,
        els: els,
        exists: matched.length > 0,
        visible_matched: matched.some(visible),
        visible_count: matched.filter(visible).length,
      };
    }

    // boxes(sel): elements used for pairwise overlap / alignment.
    // Uses matched elements when there are >=2, else the root's direct children.
    function boxes(sel, cap) {
      cap = cap || 600;
      var s = scope(sel);
      var list;
      var basis;
      if (s.matched.length >= 2) { list = s.matched; basis = "matched"; }
      else if (s.matched.length === 1) { list = Array.from(s.matched[0].children); basis = "children_of_single_match"; }
      else { list = []; basis = "none"; }
      list = list.filter(visible);
      var truncated = list.length > cap;
      if (truncated) list = list.slice(0, cap);
      return { selector: sel, basis: basis, els: list, truncated: truncated, matched_count: s.matched.length };
    }

    function textEntries(sel) {
      var s = scope(sel);
      var out = [];
      s.els.forEach(function (el) {
        if (!visible(el)) return;
        for (var i = 0; i < el.childNodes.length; i++) {
          var n = el.childNodes[i];
          if (n.nodeType === 3 && n.textContent.trim()) { out.push({ el: el, text: n.textContent.replace(/\s+/g, " ").trim() }); return; }
        }
      });
      return out;
    }

    function normText(sel) {
      return textEntries(sel).map(function (e) { return e.text; }).join(" \n ");
    }

    // ===== 1. contrastAudit(selector) =====
    function contrastAudit(sel) {
      var entries = textEntries(sel);
      var failures = [], minRatio = null, minRatioText = null, worst = [];
      var uncertainCount = 0;
      entries.forEach(function (e) {
        var cs = getComputedStyle(e.el);
        var fg = parseColor(cs.color);
        var bgInfo = effectiveBg(e.el);
        var bg = bgInfo.rgba;
        if (bgInfo.uncertain) uncertainCount++;
        var r = contrastRatio(fg, bg);
        var sizePx = parseFloat(cs.fontSize);
        var weight = parseInt(cs.fontWeight, 10) || 400;
        var isLarge = sizePx >= 18.66 || (sizePx >= 14 && weight >= 700);
        var threshold = isLarge ? 3.0 : 4.5;
        var pass = r >= threshold;
        if (minRatio === null || r < minRatio) { minRatio = r; minRatioText = e.text.slice(0, 60); }
        if (!pass) {
          failures.push({
            el: label(e.el), path: pathOf(e.el), text: e.text.slice(0, 80),
            ratio: Number(r.toFixed(2)), threshold: threshold, large_text: isLarge,
            font_px: Number(sizePx.toFixed(2)), font_weight: weight,
            color: cs.color, effective_bg: hex(bg), bg_uncertain: bgInfo.uncertain || null,
          });
        }
      });
      failures.sort(function (a, b) { return a.ratio - b.ratio; });
      worst = failures.slice(0, 15);
      return {
        selector: sel,
        text_nodes: entries.length,
        failures: failures.length,
        pass: entries.length - failures.length,
        threshold_failures_4_5: failures.filter(function (f) { return f.threshold === 4.5; }).length,
        threshold_failures_3_0: failures.filter(function (f) { return f.threshold === 3.0; }).length,
        min_ratio: minRatio === null ? null : Number(minRatio.toFixed(2)),
        min_ratio_text: minRatioText,
        bg_uncertain_nodes: uncertainCount,
        worst: worst,
      };
    }

    // ===== 2. minFontSize(selector) =====
    function minFontSize(sel) {
      var entries = textEntries(sel);
      var min = null, minEl = null, minText = null, minColor = null, minWeight = null;
      var histogram = {};
      entries.forEach(function (e) {
        var cs = getComputedStyle(e.el);
        var size = parseFloat(cs.fontSize);
        if (isNaN(size)) return;
        var key = size.toFixed(1);
        histogram[key] = (histogram[key] || 0) + 1;
        if (min === null || size < min) {
          min = size; minEl = label(e.el); minText = e.text.slice(0, 60);
          minColor = cs.color; minWeight = parseInt(cs.fontWeight, 10) || 400;
        }
      });
      return {
        selector: sel,
        text_nodes: entries.length,
        min_px: min === null ? null : Number(min.toFixed(2)),
        min_el: minEl,
        min_text: minText,
        min_color: minColor,
        min_weight: minWeight,
        font_histogram: histogram,
      };
    }

    // ===== 3. overflowAudit(selector) =====
    function overflowAudit(sel) {
      var s = scope(sel);
      var hits = [];
      s.els.forEach(function (el) {
        if (!visible(el)) return;
        if (el.clientWidth <= 0) return;
        if (el.scrollWidth > el.clientWidth + 1) {
          var cs = getComputedStyle(el);
          hits.push({
            el: label(el), path: pathOf(el),
            scroll_w: el.scrollWidth, client_w: el.clientWidth,
            delta: el.scrollWidth - el.clientWidth,
            overflow_x: cs.overflowX, text_overflow: cs.textOverflow, white_space: cs.whiteSpace,
            text: (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 80),
          });
        }
      });
      hits.sort(function (a, b) { return b.delta - a.delta; });
      return { selector: sel, scanned: s.els.length, count: hits.length, worst: hits.slice(0, 20) };
    }

    // ===== 4. overlapAudit(selector) =====
    function overlapAudit(sel) {
      var b = boxes(sel, 600);
      var els = b.els;
      var rects = els.map(function (el) { return { el: el, r: el.getBoundingClientRect() }; });
      var pairs = [];
      for (var i = 0; i < rects.length; i++) {
        for (var j = i + 1; j < rects.length; j++) {
          var A = rects[i].r, B = rects[j].r;
          if (A.right <= B.left || B.right <= A.left || A.bottom <= B.top || B.bottom <= A.top) continue;
          var ix = Math.min(A.right, B.right) - Math.max(A.left, B.left);
          var iy = Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top);
          var area = ix * iy;
          if (area > 1) {
            var aEl = rects[i].el, bEl = rects[j].el;
            var nested = aEl.contains(bEl) || bEl.contains(aEl);
            pairs.push({
              a: label(aEl), b: label(bEl), overlap_px2: Number(area.toFixed(1)),
              a_path: pathOf(aEl), b_path: pathOf(bEl), nested: nested,
              a_text: (aEl.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40),
              b_text: (bEl.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40),
            });
          }
        }
      }
      pairs.sort(function (x, y) { return y.overlap_px2 - x.overlap_px2; });
      var nonNested = pairs.filter(function (p) { return !p.nested; });
      return {
        selector: sel, basis: b.basis, boxes: els.length, truncated: b.truncated,
        count: pairs.length, non_nested_count: nonNested.length,
        worst: pairs.slice(0, 20),
      };
    }

    // ===== 5. alignmentAudit(selector) =====
    // Same-role elements are grouped by tag+class, then left edges are clustered into
    // visual columns (40px tolerance). The reported deviation is the max intra-column
    // jitter — the layout-misalignment signal — while the raw spread across columns
    // (e.g. grid columns) is reported separately so it is not mistaken for jitter.
    function alignmentAudit(sel) {
      var b = boxes(sel, 600);
      var groups = {};
      b.els.forEach(function (el) {
        var cls = clsOf(el).trim().split(/\s+/).filter(Boolean).sort().join(".");
        var key = el.tagName.toLowerCase() + (cls ? "." + cls : "");
        if (!groups[key]) groups[key] = [];
        groups[key].push(el);
      });
      var rows = [];
      var rawSpreadMax = null;
      Object.keys(groups).forEach(function (key) {
        var els = groups[key];
        if (els.length < 2) return;
        var lefts = els.map(function (e) { return Number(e.getBoundingClientRect().left.toFixed(2)); });
        var max = Math.max.apply(null, lefts), min = Math.min.apply(null, lefts);
        var sorted = lefts.slice().sort(function (a, b) { return a - b; });
        var clusters = [[sorted[0]]];
        for (var i = 1; i < sorted.length; i++) {
          if (sorted[i] - sorted[i - 1] <= 40) clusters[clusters.length - 1].push(sorted[i]);
          else clusters.push([sorted[i]]);
        }
        var worst = null;
        clusters.forEach(function (c) {
          var dev = c[c.length - 1] - c[0];
          if (!worst || dev > worst.dev) worst = { left_min: c[0], left_max: c[c.length - 1], count: c.length, dev: dev };
        });
        rawSpreadMax = rawSpreadMax === null ? max - min : Math.max(rawSpreadMax, max - min);
        rows.push({
          role: key, count: els.length,
          min_left: min, max_left: max,
          raw_spread_px: Number((max - min).toFixed(2)),
          columns: clusters.length,
          max_deviation_px: Number((worst ? worst.dev : 0).toFixed(2)),
          worst_column: worst ? { left_min: worst.left_min, left_max: worst.left_max, count: worst.count, dev: Number(worst.dev.toFixed(2)) } : null,
        });
      });
      rows.sort(function (x, y) { return y.max_deviation_px - x.max_deviation_px; });
      var maxDev = rows.length ? rows[0].max_deviation_px : null;
      return {
        selector: sel, basis: b.basis, boxes: b.els.length, roles: rows.length,
        max_deviation_px: maxDev, max_deviation_role: rows.length ? rows[0].role : null,
        raw_spread_max_px: rawSpreadMax === null ? null : Number(rawSpreadMax.toFixed(2)),
        definition: "max intra-column left-edge jitter within a tag+class role (columns clustered at 40px)",
        worst: rows.slice(0, 15),
      };
    }

    // ===== 6. canvasCrispness() =====
    function canvasCrispness() {
      var dpr = window.devicePixelRatio || 1;
      var canvases = Array.from(document.querySelectorAll("canvas"));
      var pass = [], fail = [], skipped = [];
      canvases.forEach(function (c) {
        var vis = visible(c) && c.clientWidth > 0 && c.clientHeight > 0;
        var info = {
          el: label(c), path: pathOf(c),
          attr_w: c.width, attr_h: c.height,
          client_w: c.clientWidth, client_h: c.clientHeight,
          expected_w: Math.round(c.clientWidth * dpr), expected_h: Math.round(c.clientHeight * dpr),
          dpr: dpr,
        };
        if (!vis) { info.reason = "not visible / zero client size"; skipped.push(info); return; }
        var okW = Math.abs(c.width - Math.round(c.clientWidth * dpr)) <= 1;
        var okH = Math.abs(c.height - Math.round(c.clientHeight * dpr)) <= 1;
        if (okW && okH) pass.push(info);
        else { info.delta_w = c.width - Math.round(c.clientWidth * dpr); info.delta_h = c.height - Math.round(c.clientHeight * dpr); fail.push(info); }
      });
      return {
        dpr: dpr, total: canvases.length,
        pass: pass.length, fail: fail.length, skipped: skipped.length,
        failing: fail, passed: pass.slice(0, 10), skipped_detail: skipped,
      };
    }

    // ===== 7. sampleCanvas(canvasSel, x, y) =====
    function sampleCanvas(sel, x, y) {
      var c = document.querySelector(sel);
      if (!c) return { selector: sel, error: "absent" };
      var ctx = null;
      try { ctx = c.getContext("2d"); } catch (e) { /* webgl or tainted */ }
      if (!ctx) return { selector: sel, el: label(c), error: "no 2d context (webgl / not 2d)" };
      var px = x === undefined || x === null ? Math.floor(c.width / 2) : x;
      var py = y === undefined || y === null ? Math.floor(c.height / 2) : y;
      if (px >= c.width || py >= c.height || px < 0 || py < 0) {
        return { selector: sel, el: label(c), error: "point out of range", point: [px, py], canvas: [c.width, c.height] };
      }
      try {
        var d = ctx.getImageData(px, py, 1, 1).data;
        var rgba = [d[0], d[1], d[2], d[3]];
        return {
          selector: sel, el: label(c), point: [px, py], canvas: [c.width, c.height],
          rgba: rgba, hex: hex(rgba), alpha: Number((d[3] / 255).toFixed(3)),
        };
      } catch (e) {
        return { selector: sel, el: label(c), error: "getImageData failed: " + e.message, point: [px, py] };
      }
    }

    // ===== 8. fpsProbe(action, ms) =====
    // Records rAF deltas while an action runs. 'scroll' is scripted in-page;
    // 'hover' is driven by Playwright mouse moves during the probe window.
    function fpsProbe(action, ms) {
      action = action || "scroll";
      ms = ms || 1500;
      return new Promise(function (resolve) {
        var deltas = [], last = performance.now(), t0 = last, actions = 0;
        function act() {
          if (action === "scroll") {
            var maxY = Math.max(0, (document.documentElement.scrollHeight || 0) - window.innerHeight);
            var y = window.scrollY + 60;
            if (y >= maxY) y = 0;
            window.scrollTo(0, y);
            actions++;
          } else if (action === "hover") {
            var el = document.querySelector(".s1-setup-card") || document.querySelector("header");
            if (el) {
              var r = el.getBoundingClientRect();
              var ev = new MouseEvent("mousemove", { bubbles: true, clientX: Math.round(r.left + 5 + (actions % 10) * 3), clientY: Math.round(r.top + 5) });
              el.dispatchEvent(ev);
              actions++;
            }
          }
        }
        function frame(now) {
          deltas.push(now - last);
          last = now;
          act();
          if (now - t0 < ms) requestAnimationFrame(frame);
          else {
            var sorted = deltas.slice().sort(function (a, b) { return a - b; });
            function pct(p) { return sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))] : null; }
            var med = pct(0.5);
            resolve({
              action: action, window_ms: ms, frames: deltas.length, actions_fired: actions,
              median_frame_ms: med === null ? null : Number(med.toFixed(2)),
              median_fps: med ? Number((1000 / med).toFixed(1)) : null,
              p95_frame_ms: pct(0.95) === null ? null : Number(pct(0.95).toFixed(2)),
              max_frame_ms: sorted.length ? Number(sorted[sorted.length - 1].toFixed(2)) : null,
              mean_frame_ms: deltas.length ? Number((deltas.reduce(function (a, b) { return a + b; }, 0) / deltas.length).toFixed(2)) : null,
              final_scroll_y: Math.round(window.scrollY),
            });
          }
        }
        requestAnimationFrame(frame);
      });
    }

    // ===== 9. rectTrace(selector, ms) =====
    // Samples the element rect every frame while a temporary, reversible transition runs.
    function rectTrace(sel, ms) {
      ms = ms || 800;
      var el = document.querySelector(sel);
      if (!el) return { selector: sel, error: "absent" };
      var prevT = el.style.transition, prevTf = el.style.transform;
      var rects = [];
      return new Promise(function (resolve) {
        var t0 = performance.now(), kicked = false;
        function finish() {
          el.style.transition = prevT;
          el.style.transform = prevTf;
          var xs = rects.map(function (r) { return r.x; });
          var distinct = Array.from(new Set(xs.map(function (v) { return v.toFixed(2); })));
          var monotonic = true;
          for (var i = 1; i < xs.length; i++) if (xs[i] < xs[i - 1] - 0.01) { monotonic = false; break; }
          resolve({
            selector: sel, el: label(el), window_ms: ms, frames: rects.length,
            first: rects.length ? rects[0] : null,
            last: rects.length ? rects[rects.length - 1] : null,
            delta_x: rects.length ? Number((rects[rects.length - 1].x - rects[0].x).toFixed(2)) : null,
            distinct_x_positions: distinct.length,
            monotonic_x: monotonic,
            samples: rects.slice(0, 60),
          });
        }
        function frame(now) {
          if (!kicked) { kicked = true; el.style.transition = "transform " + ms + "ms linear"; el.style.transform = "translateX(48px)"; }
          var r = el.getBoundingClientRect();
          rects.push({ t: Math.round(now - t0), x: Number(r.x.toFixed(2)), y: Number(r.y.toFixed(2)), w: Number(r.width.toFixed(2)), h: Number(r.height.toFixed(2)) });
          if (now - t0 < ms + 150) requestAnimationFrame(frame); else finish();
        }
        requestAnimationFrame(frame);
      });
    }

    // ===== 10. textCount(selector, regex) =====
    function textCount(sel, pattern) {
      var text = normText(sel);
      var re = new RegExp(pattern, "gi");
      var m = text.match(re) || [];
      return { selector: sel, pattern: pattern, count: m.length, matches: m.slice(0, 5), text_len: text.length };
    }

    // ===== 11. bannedAudit() =====
    function bannedAudit() {
      var entries = textEntries("body");
      var hits = BANNED.map(function (s) {
        var needle = s.toLowerCase(), hay = entries.map(function (e) { return e.text.toLowerCase(); });
        var count = 0, where = null;
        entries.forEach(function (e) {
          var t = e.text.toLowerCase(), idx = 0;
          while ((idx = t.indexOf(needle, idx)) !== -1) { count++; if (!where) where = { el: label(e.el), path: pathOf(e.el), text: e.text.slice(0, 80) }; idx += needle.length; }
        });
        return { string: s, count: count, where: where };
      });
      var emojiCounts = {};
      entries.forEach(function (e) {
        var found = e.text.match(EMOJI_RE) || [];
        found.forEach(function (ch) {
          if (!emojiCounts[ch]) emojiCounts[ch] = { char: ch, count: 0, code_point: "U+" + ch.codePointAt(0).toString(16).toUpperCase(), where: { el: label(e.el), path: pathOf(e.el), text: e.text.slice(0, 60) } };
          emojiCounts[ch].count++;
        });
      });
      var emoji = Object.keys(emojiCounts).map(function (k) { return emojiCounts[k]; }).sort(function (a, b) { return b.count - a.count; });
      var stringViolations = hits.filter(function (h) { return h.count > 0; });
      var emojiViolations = emoji.reduce(function (a, e) { return a + e.count; }, 0);
      return {
        banned_strings: hits,
        string_violations: stringViolations.length,
        string_occurrences: stringViolations.reduce(function (a, h) { return a + h.count; }, 0),
        emoji: emoji,
        emoji_distinct: emoji.length,
        emoji_occurrences: emojiViolations,
        total_violations: stringViolations.length + emoji.length,
        clean: stringViolations.length === 0 && emoji.length === 0,
      };
    }

    return {
      contrastAudit: contrastAudit,
      minFontSize: minFontSize,
      overflowAudit: overflowAudit,
      overlapAudit: overlapAudit,
      alignmentAudit: alignmentAudit,
      canvasCrispness: canvasCrispness,
      sampleCanvas: sampleCanvas,
      fpsProbe: fpsProbe,
      rectTrace: rectTrace,
      textCount: textCount,
      bannedAudit: bannedAudit,
      _helpers: { scope: scope, boxes: boxes, visible: visible, label: label, textEntries: textEntries },
    };
  })();
}

// ---------- runner ----------
async function runAudit(opts) {
  const pw = loadPlaywright();
  const { chromium } = pw.mod;
  const startedUtc = new Date().toISOString();
  const t0 = Date.now();

  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: opts.viewport,
    deviceScaleFactor: opts.dsf,
    colorScheme: "dark",
  });
  const page = await context.newPage();
  const consoleErrors = [], pageErrors = [];
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(String(m.text()).slice(0, 300)); });
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e).slice(0, 300)));

  const bootT0 = Date.now();
  await page.goto(opts.url, { waitUntil: "load", timeout: opts.timeout });
  await page.waitForFunction(
    () => typeof window.DATA !== "undefined" && !!document.querySelector("#btn-mode-beginner"),
    null,
    { timeout: opts.timeout }
  );
  await page.waitForTimeout(opts.settle);
  const bootMs = Date.now() - bootT0;

  const dpr = await page.evaluate(() => window.devicePixelRatio);
  const modeClass = await page.evaluate(() => String(document.body.className));

  await page.evaluate((cfg) => { window.__VA_CFG = cfg; }, { banned: BANNED_STRINGS });
  await page.evaluate(installPageLib);
  const call = (name, args) => page.evaluate(([n, a]) => window.__VA[n].apply(null, a), [name, args]);

  // per-selector audits
  const bySelector = {}, skipped = [];
  for (const sel of opts.selectors) {
    const st = await page.evaluate((s) => {
      const h = window.__VA._helpers.scope(s);
      return { exists: h.matched.length > 0, matched: h.matched.length, visible_matched: h.visible_count };
    }, sel);
    if (!st.exists) { skipped.push({ selector: sel, reason: "absent from DOM" }); continue; }
    if (st.visible_matched === 0) { skipped.push({ selector: sel, reason: "present but not visible (" + st.matched + " matched, 0 visible)" }); continue; }
    bySelector[sel] = {
      matched: st.matched, visible_matched: st.visible_matched,
      contrast: await call("contrastAudit", [sel]),
      min_font: await call("minFontSize", [sel]),
      overflow: await call("overflowAudit", [sel]),
      overlap: await call("overlapAudit", [sel]),
      alignment: await call("alignmentAudit", [sel]),
    };
  }

  // global checks
  const canvasCrisp = await call("canvasCrispness", []);
  const canvasSel = await page.evaluate(() => Array.from(document.querySelectorAll("canvas")).map((c, i) => {
    // temporary index attribute so sampleCanvas(selector) can address id-less canvases; removed after sampling
    if (!c.id) c.setAttribute("data-va-idx", String(i));
    return { sel: c.id ? "#" + c.id : 'canvas[data-va-idx="' + i + '"]', cls: String(c.className || "").slice(0, 40), w: c.width, h: c.height };
  }));
  const samples = [];
  for (const c of canvasSel.slice(0, 8)) {
    samples.push(await call("sampleCanvas", [c.sel]));
  }
  await page.evaluate(() => document.querySelectorAll("canvas[data-va-idx]").forEach((c) => c.removeAttribute("data-va-idx")));
  const textCounts = {};
  for (const p of TEXT_COUNT_PATTERNS) textCounts[p] = await call("textCount", ["body", p]);
  const banned = await call("bannedAudit", []);

  // screenshots
  const outDir = opts.outDir;
  fs.mkdirSync(outDir, { recursive: true });
  const shots = [];
  async function screenshot(name, selector) {
    const file = path.join(outDir, name + ".png");
    if (selector) {
      const loc = page.locator(selector).first();
      const n = await loc.count();
      if (!n) return null;
      try { await loc.screenshot({ path: file, timeout: 20000 }); }
      catch (e) { return null; }
    } else {
      await page.screenshot({ path: file, fullPage: name.indexOf("_full") !== -1, timeout: 60000 });
    }
    const buf = fs.readFileSync(file);
    const rec = { name: name + ".png", path: path.relative(REPO, file).split(path.sep).join("/"), bytes: buf.length, sha256: sha256(buf).slice(0, 16), kind: selector ? "element" : (name.indexOf("_full") !== -1 ? "full_page" : "viewport"), selector: selector || null };
    shots.push(rec);
    return rec;
  }
  await screenshot(opts.checkpointId + "_full");
  await screenshot(opts.checkpointId + "_viewport");
  for (const sel of opts.selectors) {
    if (sel === "body") continue;
    const slug = sel.replace(/[^a-z0-9]+/gi, "_").replace(/^_|_$/g, "");
    await screenshot(opts.checkpointId + "_" + slug, sel);
  }

  // timing-dependent checks (volatile)
  const rectTarget = (await page.evaluate(() => {
    const cands = [".s1-setup-card", "header", ".radar-card"];
    for (const c of cands) { const el = document.querySelector(c); if (el && el.getBoundingClientRect().height > 0) return c; }
    return null;
  })) || null;
  const rect = rectTarget ? await call("rectTrace", [rectTarget, 800]) : { error: "no trace target" };

  const fpsScroll = await call("fpsProbe", ["scroll", opts.fpsMs]);
  const hoverPromise = page.evaluate(([a, ms]) => window.__VA.fpsProbe(a, ms), ["hover", opts.fpsMs]);
  const hoverTarget = await page.evaluate(() => {
    const el = document.querySelector(".s1-setup-card") || document.querySelector("header");
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, 40) };
  });
  const hoverEnd = Date.now() + opts.fpsMs;
  while (hoverTarget && Date.now() < hoverEnd) {
    const t = Date.now();
    await page.mouse.move(hoverTarget.x + ((t % 7) - 3) * 2, hoverTarget.y + ((t % 5) - 2));
    await page.waitForTimeout(60);
  }
  const fpsHover = await hoverPromise;
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(150);

  await browser.close();

  return {
    startedUtc, runtimeS: Number(((Date.now() - t0) / 1000).toFixed(2)), bootMs,
    pw, dpr, modeClass, consoleErrors, pageErrors,
    bySelector, skipped, canvasCrisp, canvasSel, samples, textCounts, banned,
    rectTarget, rect, fpsScroll, fpsHover, shots,
  };
}

// ---------- report ----------
function buildReport(res, opts) {
  const selKeys = Object.keys(res.bySelector);
  const totals = {
    contrast_text_nodes: 0, contrast_failures: 0, overflow_count: 0, overlap_count: 0,
    overlap_non_nested: 0, alignment_max_deviation_px: null, alignment_raw_spread_max_px: null, min_font_px: null,
  };
  const contrastBy = {}, minFontBy = {}, overflowBy = {}, overlapBy = {}, alignBy = {};
  selKeys.forEach((s) => {
    const r = res.bySelector[s];
    contrastBy[s] = r.contrast;
    minFontBy[s] = r.min_font;
    overflowBy[s] = r.overflow;
    overlapBy[s] = r.overlap;
    alignBy[s] = r.alignment;
    totals.contrast_text_nodes += r.contrast.text_nodes;
    totals.contrast_failures += r.contrast.failures;
    totals.overflow_count += r.overflow.count;
    totals.overlap_count += r.overlap.count;
    totals.overlap_non_nested += r.overlap.non_nested_count;
    if (r.alignment.max_deviation_px !== null) {
      totals.alignment_max_deviation_px = Math.max(totals.alignment_max_deviation_px || 0, r.alignment.max_deviation_px);
    }
    if (r.alignment.raw_spread_max_px !== null && r.alignment.raw_spread_max_px !== undefined) {
      totals.alignment_raw_spread_max_px = Math.max(totals.alignment_raw_spread_max_px || 0, r.alignment.raw_spread_max_px);
    }
    if (r.min_font.min_px !== null) {
      totals.min_font_px = totals.min_font_px === null ? r.min_font.min_px : Math.min(totals.min_font_px, r.min_font.min_px);
    }
  });

  const checks = {
    contrast: { by_selector: contrastBy, totals },
    selector_scope: selKeys.reduce((acc, s) => { acc[s] = { matched: res.bySelector[s].matched, visible_matched: res.bySelector[s].visible_matched }; return acc; }, {}),
    min_font: { by_selector: minFontBy, min_px: totals.min_font_px },
    overflow: { by_selector: overflowBy, total: totals.overflow_count },
    overlap: { by_selector: overlapBy, total: totals.overlap_count, non_nested_total: totals.overlap_non_nested },
    alignment: { by_selector: alignBy, max_deviation_px: totals.alignment_max_deviation_px },
    canvas_crispness: res.canvasCrisp,
    sample_canvas: { canvases: res.canvasSel, samples: res.samples },
    text_count: res.textCounts,
    banned: res.banned,
    fps_probe: { scroll: res.fpsScroll, hover: res.fpsHover, note: "timing-dependent; excluded from determinism hash" },
    rect_trace: { target: res.rectTarget, trace: res.rect, note: "frame-timing-dependent; excluded from determinism hash" },
  };

  const summary = {
    contrast_failures: totals.contrast_failures,
    contrast_text_nodes: totals.contrast_text_nodes,
    min_font_px: totals.min_font_px,
    overflow_count: totals.overflow_count,
    overlap_count: totals.overlap_count,
    overlap_non_nested: totals.overlap_non_nested,
    alignment_max_deviation_px: totals.alignment_max_deviation_px,
    alignment_raw_spread_max_px: totals.alignment_raw_spread_max_px,
    canvas_crispness_pass: res.canvasCrisp.pass,
    canvas_crispness_fail: res.canvasCrisp.fail,
    canvas_crispness_skipped: res.canvasCrisp.skipped,
    console_errors: res.consoleErrors.length,
    page_errors: res.pageErrors.length,
    fps_probe_median: res.fpsScroll.median_fps,
    fps_probe_hover_median: res.fpsHover.median_fps,
    fps_probe_p95_frame_ms: res.fpsScroll.p95_frame_ms,
    fps_probe_max_frame_ms: res.fpsScroll.max_frame_ms,
    banned_string_violations: res.banned.string_violations,
    banned_emoji_distinct: res.banned.emoji_distinct,
    banned_clean: res.banned.clean,
    selectors_audited: selKeys.length,
    selectors_skipped: res.skipped.length,
  };

  const report = {
    tool: "tools/visual_audit.cjs",
    version: "1.0.0",
    checkpoint_id: opts.checkpointId,
    artifact: { path: path.relative(REPO, opts.htmlPath).split(path.sep).join("/"), url: opts.url, bytes: fs.statSync(opts.htmlPath).size, sha256: sha256File(opts.htmlPath) },
    run: {
      started_utc: res.startedUtc,
      runtime_s: res.runtimeS,
      boot_ms: res.bootMs,
      node: process.version,
      playwright: res.pw.version,
      playwright_resolved: path.relative(REPO, res.pw.resolved).split(path.sep).join("/"),
      config: {
        viewport: opts.viewport.width + "x" + opts.viewport.height,
        device_scale_factor: opts.dsf,
        device_pixel_ratio_observed: res.dpr,
        color_scheme: "dark",
        body_class: res.modeClass,
        boot_timeout_ms: opts.timeout,
        settle_ms: opts.settle,
        fps_window_ms: opts.fpsMs,
        selectors: opts.selectors,
      },
      console_errors: res.consoleErrors,
      console_error_count: res.consoleErrors.length,
      page_errors: res.pageErrors,
      page_error_count: res.pageErrors.length,
      screenshots: res.shots,
    },
    checks,
    summary,
    skipped_selectors: res.skipped,
  };
  report.determinism = {
    hash: sha256(canonical(deterministicCore(report))),
    volatile_excluded: VOLATILE_TOP_KEYS,
    hashed_sections: ["artifact.sha256", "artifact.bytes", "checks (minus fps_probe, rect_trace)", "summary (minus fps_probe_* fields)"],
  };
  return report;
}

function deepDiff(a, b, prefix, out) {
  prefix = prefix || "";
  out = out || [];
  if (out.length > 40) return out;
  const ta = a === null ? "null" : Array.isArray(a) ? "array" : typeof a;
  const tb = b === null ? "null" : Array.isArray(b) ? "array" : typeof b;
  if (ta !== tb) { out.push(prefix + ": type " + ta + " vs " + tb); return out; }
  if (ta === "object" || ta === "array") {
    const keys = Array.from(new Set([...(Array.isArray(a) ? a.map((_, i) => String(i)) : Object.keys(a)), ...(Array.isArray(b) ? b.map((_, i) => String(i)) : Object.keys(b))]));
    keys.forEach((k) => deepDiff(a[k], b[k], prefix ? prefix + "." + k : k, out));
    return out;
  }
  if (JSON.stringify(a) !== JSON.stringify(b)) out.push(prefix + ": " + JSON.stringify(a) + " vs " + JSON.stringify(b));
  return out;
}

function mdTable(headers, rows) {
  let s = "| " + headers.join(" | ") + " |\n|" + headers.map(() => "---").join("|") + "|\n";
  rows.forEach((r) => { s += "| " + r.map((c) => (c === null || c === undefined ? "-" : String(c))).join(" | ") + " |\n"; });
  return s;
}

function renderMarkdown(rep) {
  const s = rep.summary;
  const L = [];
  L.push("# Visual audit — checkpoint `" + rep.checkpoint_id + "`");
  L.push("");
  L.push("Artifact: `" + rep.artifact.path + "` (" + rep.artifact.bytes + " bytes, sha256 `" + rep.artifact.sha256.slice(0, 16) + "…`)");
  L.push("");
  L.push("Run: " + rep.run.started_utc + " · runtime " + rep.run.runtime_s + "s · boot " + rep.run.boot_ms + "ms · node " + rep.run.node + " · playwright " + rep.run.playwright);
  L.push("");
  L.push("Config: viewport " + rep.run.config.viewport + " · dsf " + rep.run.config.device_scale_factor + " (dpr observed " + rep.run.config.device_pixel_ratio_observed + ") · dark · body class `" + rep.run.config.body_class + "`");
  L.push("");
  L.push("## Summary");
  L.push("");
  L.push(mdTable(["metric", "value"], [
    ["contrast_failures", s.contrast_failures + " / " + s.contrast_text_nodes + " text nodes"],
    ["min_font_px", s.min_font_px],
    ["overflow_count", s.overflow_count],
    ["overlap_count", s.overlap_count + " (non-nested " + s.overlap_non_nested + ")"],
    ["alignment_max_deviation_px", s.alignment_max_deviation_px + " (raw spread " + s.alignment_raw_spread_max_px + ")"],
    ["canvas_crispness_pass", s.canvas_crispness_pass],
    ["canvas_crispness_fail", s.canvas_crispness_fail + " (skipped " + s.canvas_crispness_skipped + ")"],
    ["console_errors", s.console_errors],
    ["page_errors", s.page_errors],
    ["fps_probe_median (scroll)", s.fps_probe_median],
    ["fps_probe_median (hover)", s.fps_probe_hover_median],
    ["fps_probe_p95_frame_ms", s.fps_probe_p95_frame_ms],
    ["fps_probe_max_frame_ms", s.fps_probe_max_frame_ms],
    ["banned_string_violations", s.banned_string_violations],
    ["banned_emoji_distinct", s.banned_emoji_distinct],
    ["banned_clean", s.banned_clean],
  ]));
  L.push("");
  L.push("## Selectors");
  L.push("");
  L.push(mdTable(["selector", "matched", "visible", "text nodes", "contrast fails", "min ratio", "min font px", "overflow", "overlap", "align dev px"], Object.keys(rep.checks.contrast.by_selector).map((k) => {
    const c = rep.checks.contrast.by_selector[k];
    const mf = rep.checks.min_font.by_selector[k];
    const ov = rep.checks.overflow.by_selector[k];
    const ol = rep.checks.overlap.by_selector[k];
    const al = rep.checks.alignment.by_selector[k];
    const sc = (rep.checks.selector_scope && rep.checks.selector_scope[k]) || {};
    return [k, sc.matched, sc.visible_matched, c.text_nodes, c.failures, c.min_ratio, mf.min_px, ov.count, ol.count, al.max_deviation_px];
  })));
  if (rep.skipped_selectors.length) {
    L.push("");
    L.push("Skipped: " + rep.skipped_selectors.map((x) => "`" + x.selector + "` (" + x.reason + ")").join("; "));
  }
  L.push("");
  L.push("## Contrast failures (worst 15 per selector)");
  L.push("");
  Object.keys(rep.checks.contrast.by_selector).forEach((k) => {
    const c = rep.checks.contrast.by_selector[k];
    L.push("### " + k + " — " + c.failures + " failures, min ratio " + c.min_ratio + (c.min_ratio_text ? " (\"" + c.min_ratio_text + "\")" : ""));
    L.push("");
    if (!c.worst.length) { L.push("No failures. " + c.text_nodes + " text nodes checked."); L.push(""); return; }
    L.push(mdTable(["el", "text", "ratio", "need", "font px", "color", "eff bg"], c.worst.map((w) => [w.el, w.text.slice(0, 40), w.ratio, w.threshold, w.font_px, w.color, w.effective_bg])));
    L.push("");
  });
  L.push("## Overflow (clipped text)");
  L.push("");
  Object.keys(rep.checks.overflow.by_selector).forEach((k) => {
    const o = rep.checks.overflow.by_selector[k];
    L.push("### " + k + " — " + o.count + " of " + o.scanned + " elements clipped");
    L.push("");
    if (o.worst.length) L.push(mdTable(["el", "scroll w", "client w", "delta", "text"], o.worst.slice(0, 10).map((w) => [w.el, w.scroll_w, w.client_w, w.delta, w.text.slice(0, 40)])));
    L.push("");
  });
  L.push("## Overlap (worst 10 per selector)");
  L.push("");
  Object.keys(rep.checks.overlap.by_selector).forEach((k) => {
    const o = rep.checks.overlap.by_selector[k];
    L.push("### " + k + " — " + o.count + " overlapping pairs of " + o.boxes + " boxes (" + o.basis + ")" + (o.truncated ? " [truncated]" : ""));
    L.push("");
    if (o.worst.length) L.push(mdTable(["a", "b", "overlap px2", "nested"], o.worst.slice(0, 10).map((w) => [w.a, w.b, w.overlap_px2, w.nested])));
    L.push("");
  });
  L.push("## Alignment (left-edge jitter within same-role groups)");
  L.push("");
  L.push("Deviation = max intra-column left-edge jitter per tag+class role; columns are clustered at a 40px tolerance, so multi-column grid spread is reported as `raw spread`, not as jitter.");
  L.push("");
  Object.keys(rep.checks.alignment.by_selector).forEach((k) => {
    const a = rep.checks.alignment.by_selector[k];
    L.push("### " + k + " — max jitter " + a.max_deviation_px + " px (raw spread " + a.raw_spread_max_px + " px, " + a.roles + " roles over " + a.boxes + " boxes)");
    L.push("");
    if (a.worst.length) L.push(mdTable(["role", "count", "columns", "min left", "max left", "jitter px", "raw spread px"], a.worst.slice(0, 8).map((w) => [w.role, w.count, w.columns, w.min_left, w.max_left, w.max_deviation_px, w.raw_spread_px])));
    L.push("");
  });
  L.push("## Canvas crispness");
  L.push("");
  L.push("dpr " + rep.checks.canvas_crispness.dpr + " · " + rep.checks.canvas_crispness.total + " canvases · pass " + rep.checks.canvas_crispness.pass + " · fail " + rep.checks.canvas_crispness.fail + " · skipped " + rep.checks.canvas_crispness.skipped);
  L.push("");
  L.push(mdTable(["canvas", "attr w×h", "client w×h", "expected w×h", "verdict"], rep.checks.canvas_crispness.passed.concat(rep.checks.canvas_crispness.failing).map((c) => [c.el, c.attr_w + "×" + c.attr_h, c.client_w + "×" + c.client_h, c.expected_w + "×" + c.expected_h, c.delta_w === undefined ? "pass" : "FAIL"])));
  L.push("");
  L.push("## Canvas pixel samples");
  L.push("");
  L.push(mdTable(["selector", "element", "point", "hex", "rgba", "note"], rep.checks.sample_canvas.samples.map((x) => [x.selector, x.el || "-", x.point ? x.point.join(",") : "-", x.hex || "-", x.rgba ? x.rgba.join(",") : "-", x.error || "ok"])));
  L.push("");
  L.push("## Text counts (body scope)");
  L.push("");
  L.push(mdTable(["pattern", "count"], Object.keys(rep.checks.text_count).map((k) => [k, rep.checks.text_count[k].count])));
  L.push("");
  L.push("## Banned content");
  L.push("");
  L.push(mdTable(["banned string", "count", "first location"], rep.checks.banned.banned_strings.map((b) => [b.string, b.count, b.where ? b.where.el : "-"])));
  L.push("");
  if (rep.checks.banned.emoji.length) {
    L.push(mdTable(["emoji", "code point", "count", "first location"], rep.checks.banned.emoji.map((e) => [e.char, e.code_point, e.count, e.where.el])));
    L.push("");
  }
  L.push("## Frame timing (volatile)");
  L.push("");
  L.push(mdTable(["probe", "frames", "median fps", "median ms", "p95 ms", "max ms"], [
    ["scroll " + rep.checks.fps_probe.scroll.window_ms + "ms", rep.checks.fps_probe.scroll.frames, rep.checks.fps_probe.scroll.median_fps, rep.checks.fps_probe.scroll.median_frame_ms, rep.checks.fps_probe.scroll.p95_frame_ms, rep.checks.fps_probe.scroll.max_frame_ms],
    ["hover " + rep.checks.fps_probe.hover.window_ms + "ms", rep.checks.fps_probe.hover.frames, rep.checks.fps_probe.hover.median_fps, rep.checks.fps_probe.hover.median_frame_ms, rep.checks.fps_probe.hover.p95_frame_ms, rep.checks.fps_probe.hover.max_frame_ms],
  ]));
  L.push("");
  const rt = rep.checks.rect_trace.trace;
  L.push("Rect trace on `" + rep.checks.rect_trace.target + "`: " + (rt.error ? rt.error : rt.frames + " frames, x " + (rt.first ? rt.first.x : "-") + " → " + (rt.last ? rt.last.x : "-") + " (delta " + rt.delta_x + "px), distinct x positions " + rt.distinct_x_positions + ", monotonic " + rt.monotonic_x));
  L.push("");
  L.push("## Screenshots");
  L.push("");
  L.push(mdTable(["file", "kind", "bytes", "sha256"], rep.run.screenshots.map((x) => [x.path, x.kind, x.bytes, x.sha256])));
  L.push("");
  L.push("## Determinism");
  L.push("");
  L.push("Core hash: `" + rep.determinism.hash + "`");
  L.push("");
  L.push("Hashed: " + rep.determinism.hashed_sections.join(", ") + ". Excluded as volatile: `" + rep.determinism.volatile_excluded.join("`, `") + "`.");
  L.push("");
  const d = rep.determinism.compare;
  if (d) {
    L.push("Compared against `" + d.compare_to + "`: hashes " + (d.hashes_match ? "MATCH" : "DIFFER") + ", deterministic core " + (d.deterministic_core_identical ? "IDENTICAL" : "DIFFERS (" + d.diff_count + " diffs)") + ".");
    L.push("");
    L.push("Volatile deltas: fps median " + d.volatile.this_fps_median + " vs " + d.volatile.other_fps_median + " (" + d.volatile.fps_delta + "), runtime " + d.volatile.this_runtime_s + "s vs " + d.volatile.other_runtime_s + "s.");
    L.push("");
    if (d.diffs.length) {
      L.push("Diffs:");
      L.push("");
      d.diffs.forEach((x) => L.push("- `" + x + "`"));
      L.push("");
    }
  } else {
    L.push("No comparison run (pass `--determinism-vs <report.json>` to record one).");
    L.push("");
  }
  return L.join("\n");
}

// ---------- main ----------
async function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  if (pos.length < 2 || flags.help) {
    console.log([
      "usage: node tools/visual_audit.cjs <html_path> <checkpoint_id> [--out DIR]",
      "",
      "  --out DIR           default views/build_checkpoints/<checkpoint_id>/",
      "  --viewport WxH      default 1440x900",
      "  --dsf N             default 2",
      "  --timeout MS        default 120000",
      "  --settle MS         default 3000",
      "  --selectors a,b     default " + DEFAULT_SELECTORS.join(","),
      "  --determinism-vs P  compare against an earlier report.json",
    ].join("\n"));
    process.exit(pos.length < 2 ? 2 : 0);
  }

  const htmlPath = path.resolve(pos[0]);
  const checkpointId = pos[1];
  if (!fs.existsSync(htmlPath)) { console.error("artifact not found: " + htmlPath); process.exit(2); }

  const vp = String(flags.viewport && flags.viewport !== true ? flags.viewport : "1440x900").split("x").map(Number);
  const opts = {
    htmlPath,
    url: "file:///" + htmlPath.split(path.sep).join("/"),
    checkpointId,
    outDir: path.resolve(REPO, flags.out && flags.out !== true ? String(flags.out) : path.join("views", "build_checkpoints", checkpointId)),
    viewport: { width: vp[0] || 1440, height: vp[1] || 900 },
    dsf: flags.dsf && flags.dsf !== true ? Number(flags.dsf) : 2,
    timeout: flags.timeout && flags.timeout !== true ? Number(flags.timeout) : 120000,
    settle: flags.settle && flags.settle !== true ? Number(flags.settle) : 3000,
    fpsMs: 1500,
    selectors: flags.selectors && flags.selectors !== true ? String(flags.selectors).split(",").map((x) => x.trim()).filter(Boolean) : DEFAULT_SELECTORS,
  };

  const res = await runAudit(opts);
  const report = buildReport(res, opts);

  if (flags["determinism-vs"] && flags["determinism-vs"] !== true) {
    const otherPath = path.resolve(REPO, String(flags["determinism-vs"]));
    const other = JSON.parse(fs.readFileSync(otherPath, "utf8"));
    const diffs = deepDiff(deterministicCore(report), deterministicCore(other), "", []);
    const osum = other.summary || {};
    const thisShots = report.run.screenshots.map((x) => x.sha256);
    const otherShots = (other.run && other.run.screenshots ? other.run.screenshots : []).map((x) => x.sha256);
    report.determinism.compare = {
      compare_to: path.relative(REPO, otherPath).split(path.sep).join("/"),
      this_hash: report.determinism.hash,
      other_hash: other.determinism ? other.determinism.hash : null,
      hashes_match: !!(other.determinism && other.determinism.hash === report.determinism.hash),
      deterministic_core_identical: diffs.length === 0,
      diff_count: diffs.length,
      diffs: diffs.slice(0, 40),
      volatile: {
        this_fps_median: report.summary.fps_probe_median,
        other_fps_median: osum.fps_probe_median === undefined ? null : osum.fps_probe_median,
        fps_delta: Number(((report.summary.fps_probe_median || 0) - (osum.fps_probe_median || 0)).toFixed(1)),
        this_p95_frame_ms: report.summary.fps_probe_p95_frame_ms,
        other_p95_frame_ms: osum.fps_probe_p95_frame_ms === undefined ? null : osum.fps_probe_p95_frame_ms,
        this_runtime_s: report.run.runtime_s,
        other_runtime_s: other.run ? other.run.runtime_s : null,
        screenshot_shas_match: JSON.stringify(thisShots) === JSON.stringify(otherShots),
        this_screenshot_shas: thisShots,
        other_screenshot_shas: otherShots,
      },
    };
  }

  fs.mkdirSync(opts.outDir, { recursive: true });
  const jsonPath = path.join(opts.outDir, "report.json");
  const mdPath = path.join(opts.outDir, "report.md");
  fs.writeFileSync(jsonPath, JSON.stringify(report, null, 2));
  fs.writeFileSync(mdPath, renderMarkdown(report));

  console.log(JSON.stringify({
    checkpoint_id: report.checkpoint_id,
    out_dir: path.relative(REPO, opts.outDir).split(path.sep).join("/"),
    files: [path.relative(REPO, jsonPath).split(path.sep).join("/"), path.relative(REPO, mdPath).split(path.sep).join("/")].concat(report.run.screenshots.map((x) => x.path)),
    runtime_s: report.run.runtime_s,
    boot_ms: report.run.boot_ms,
    summary: report.summary,
    determinism: {
      hash: report.determinism.hash,
      compare: report.determinism.compare ? {
        deterministic_core_identical: report.determinism.compare.deterministic_core_identical,
        hashes_match: report.determinism.compare.hashes_match,
        diff_count: report.determinism.compare.diff_count,
        diffs: report.determinism.compare.diffs.slice(0, 10),
        volatile: report.determinism.compare.volatile,
      } : null,
    },
    skipped_selectors: report.skipped_selectors,
  }, null, 1));
}

main().catch((e) => { console.error("FATAL: " + ((e && e.stack) || e)); process.exit(1); });
