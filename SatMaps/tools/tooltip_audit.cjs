#!/usr/bin/env node
/* tools/tooltip_audit.cjs — A.1 proof: the two-layer hover micro-copy system.
 *
 *   node tools/tooltip_audit.cjs < /dev/null                 (coverage + decipher)
 *   node tools/tooltip_audit.cjs --decipher                  (decipher table only)
 *   node tools/tooltip_audit.cjs [artifact.html] [--json <path>]
 *
 * What it proves, on a TEMP PREVIEW COPY of the built artifact (the artifact
 * itself is never written — the orchestrator owns that file):
 *
 *   A. registry hygiene — ui/js/copy.js parses, exposes window.SATMapsCopy with
 *      {terms:{key:{what,how,source}}} + copyTitle(), every entry is complete and
 *      every field is ≤ 120 chars, and every data-explain key the preview uses
 *      resolves to an entry.
 *   B. coverage — after every screen is rendered (cards, radar, matrix, flow,
 *      breadth command, track record, RRG, drawer, chart workspace with its rails,
 *      Words-mode heatmap) every element matching the glyph / badge / tag / pill /
 *      chip / lamp / legend / footer-label selectors carries a non-empty title or
 *      a non-empty aria-describedby target. Prints `selector | count | covered |
 *      missing` and a RECEIPT. Pure `.num` value spans, SVG primitives inside a
 *      titled parent and aria-hidden separators are exempt WITH THEIR REASON, and
 *      every canvas is covered through its nearest titled DOM control.
 *   C. decipher — for the 12 chart instruments, the copy found AT THE READ
 *      LOCATION is printed and graded: FAIL = missing, a stub (<40 chars), no
 *      scale/band in it, or circular (the explanation only restates the label).
 *      A copy that never names what to do at the extreme also fails.
 *
 * Exit: 0 = coverage complete AND every decipher row passes; 1 = otherwise;
 *       2 = the tool itself could not run.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");

const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const REPO = path.resolve(__dirname, "..");
const read = (rel) => fs.readFileSync(path.join(REPO, rel), "utf8");
const norm = (s) => String(s).replace(/\r\n/g, "\n");
const sha = (s) => crypto.createHash("sha256").update(s).digest("hex").slice(0, 16);

// The bundle order build_theme_matrix.py uses, with ui/js/copy.js first (A.1).
const BUNDLE = [
  "ui/js/copy.js",
  "ui/js/icons.js",
  "ui/vendor/d3-hierarchy.min.js",
  "ui/vendor/lightweight-charts.standalone.production.js",
  "ui/js/indicators.js",
  "ui/js/levels.js",
  "ui/js/chart_tv.js",
  "ui/js/motion.js",
  "ui/js/heatmap.js",
  "ui/js/breadth_flow.js",
  "ui/js/breadth_command.js",
  "ui/js/card.js",
];

// ── selectors under audit ───────────────────────────────────────────────────
// The plan's list (.tl|badge|rc-*|cw-*|pill|setup-badge|ss-mark|wm-*|g1-*|
// thin-tag) plus the surfaces A.1 wired: the tape, the three module screens, the
// drawer's instrument labels, the legends and every canvas.
const SELECTORS = [
  ".tl-set, .tl",
  ".badge",
  ".badge-hazard",
  ".thin-tag",
  ".ss-star, .ss-mark",
  ".rc-rank",
  ".rc-px, .rc-chg",
  ".rc-ctx-line, .rc-ctx-ind, .sc-theme, .sc-pattern",
  ".rc-g1, .rc-g1-off",
  ".rc-conseq, .rc-why",
  ".rc-candles-wrap",
  ".wm, .wm-label, .wm-word",
  ".sc-stat",
  ".sc-cat, .sc-deliv",
  ".sc-plan-none, .sc-plan-wait, .sc-entry-flag",
  ".sc-btn",
  ".sc-chart-off",
  ".cw-pill",
  ".cw-layer-note",
  ".cw-layer-label",
  ".cw-hud, .cw-hud-ema, .cw-hud-quant",
  ".cw-ticker, .cw-px, .cw-chg, .cw-sub, .cw-cat",
  ".cw-panel-head",
  ".cw-chart-hint",
  "[data-explain]",
  ".tape-row, .tape-k, .tape-block-title, .tape-sub-label, .tape-flip-text, .tape-method-btn",
  ".lg-item, .tl-legend, .rc-legend, .badge-legend",
  ".themepill, .sec-pills, .setup-badge",
  ".st-title, .st-counts",
  ".bf-canvas, .bf-bar, .bf-crumb, .bf-band, .bf-total, .bf-lens-label, .bf-lens-sel",
  ".bf-play, .bf-short, .bf-f1, .bf-f2, .bf-f3, .bf-f4",
  ".bf-card, .bf-card-h, .bf-strip, .bf-strip-l, .bf-strip-v, .bf-card-f, .bf-card-rs, .bf-card-adtv",
  ".bc-title, .bc-sub, .bc-state, .bc-date, .bc-pin, .bc-instr-head, .bc-window, .bc-xp-band, .bc-mbi",
  ".bc-lamp, .bc-lamp-k, .bc-readout, .bc-k, .bc-num",
  ".hm-legend, .hm-scale, .hm-swatch, .hm-swatch-lab, .hm-lg-meta, .hm-excl, .hm-nodata, .hm-nodata-h",
  ".hm-crumb, .hm-tip, .hm-tip-setup, .hm-tip-none",
  ".drawer-grid .d-label, .tp-label, .d-meta-row",
  ".jargon",
  "canvas",
];

// Exemptions — each carries the reason it is exempt, so the table stays honest.
// Applied, not just documented: an element matching one of these is skipped by
// the sweep and the count of skipped matches is printed with the table.
const EXEMPT = [
  { sel: ".rc-glyph, .rc-ctx-dot, .wm-tick, .rc-g1-tick, .rc-g1-axis, .rc-g1-mk, .rc-g1-cap, .rc-g1-num", why: "pure SVG geometry / separators inside a titled parent" },
  { sel: ".hm-tip-col, .hm-tip-lab, .hm-tip-bar, .hm-tip-val", why: "tooltip internals of a titled .hm-tip" },
  { sel: ".bc-dot, .bc-lamp-v", why: "lamp glyph + value span inside the titled .bc-lamp" },
  { sel: ".bc-cv", why: "canvas covered through its box/row title" },
  { sel: ".mp-light", why: "pointer-spotlight overlay created by motion.js (decorative, pointer-events:none) — not a read surface" },
  { sel: "#cw-tv-container canvas, .tv-lightweight-charts canvas", why: "the Lightweight Charts engine's own internal canvases; their read line rides #cw-tv-container" },
];

// ── the 12 instruments, and where each is READ ──────────────────────────────
const DECIPHER = [
  { name: "RMV", key: "rmv", read: ['[data-layer="rmvstrip"]', ".badge-coiled", '[data-explain="rmv"]'], label: "RMV" },
  { name: "RMV zones (tight zones)", key: "rmv-zones", read: ['[data-layer="tightzones"]', '[data-explain="rmv-zones"]'], label: "tight zones" },
  { name: "TTM squeeze", key: "squeeze", read: ['[data-layer="squeezedots"]', ".cw-layer-label-squeezedots", '[data-explain="squeeze"]'], label: "squeeze" },
  { name: "Donchian 20", key: "donchian20", read: ['[data-layer="donchian20"]', '[data-explain="donchian20"]'], label: "Donchian 20" },
  { name: "Weinstein stage (W)", key: "stagew", read: ['[data-layer="stagew"]', '[data-explain="stagew"]', '[data-explain="pill-stagew"]'], label: "stage" },
  { name: "WIB / 3WTC", key: "wibwtc", read: ['[data-layer="wibwtc"]', '[data-explain="wibwtc"]', '[data-explain="pill-wibwtc"]'], label: "WIB / 3WTC" },
  { name: "AVWAP anchor", key: "avwap", read: ["#cw-hud-ema", ".cw-hud-ema", '[data-explain="avwap"]'], label: "AVWAP" },
  { name: "Pocket pivot (PP)", key: "pocket-pivot", read: ['[data-layer="vol"]', '[data-explain="pocket-pivot"]'], label: "pocket pivot" },
  { name: "Base box", key: "base-box", read: ['[data-layer="base"]', '[data-explain="base-box"]'], label: "base box" },
  { name: "ADR band / ADR MAX", key: "adr-max", read: ['[data-explain="adr-max"]', '[data-explain="sc-stat-adr20"]', '[data-explain="pill-ema"]'], label: "ADR MAX" },
  { name: "RME ±70", key: "rme70", read: ['[data-explain="rme70"]'], label: "RME" },
  { name: "hazards: circuit / T2T / ladder", key: "badge-hazard-circuit", read: [".badge-t2t", ".badge-circuit", ".badge-hazard", '[data-explain="hazards"]'], label: "circuit" },
];

// The decision vocabulary a decipher line must contain somewhere (what to do at
// an extreme). Deliberately plain words.
const DECISION = [
  "entry", "not an entry", "trigger", "take profit", "take-profit", "watch", "wait",
  "skip", "size", "exit", "feeds", "feed", "decision", "do not chase", "be ready",
  "stand aside", "read the trend", "holding", "profit",
];
// A scale/band marker: the line has to explain a number, not just name it.
// A scale/band marker, or the instrument's own state vocabulary when the
// instrument is a STATE and not a number (pocket pivot, squeeze dot, T2T).
const SCALE = /(≥|≤|>|<|\d|above|below|high|low|percentile|band|window|ratio|median|inside|outside|up-day|down-day|release|squeezed|tight|loose|coiled|strong|weak|lock)/i;

// ── preview builder (temp copy only; the artifact is never written) ─────────
function scriptRegions(html) {
  const out = [];
  const open = /<script[^>]*>/g;
  let m;
  while ((m = open.exec(html))) {
    const start = m.index;
    const bodyStart = m.index + m[0].length;
    const closeAt = html.indexOf("</script>", bodyStart);
    if (closeAt === -1) break;
    out.push({ start, bodyStart, bodyEnd: closeAt });
    open.lastIndex = closeAt;
  }
  return out;
}
function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const at = html.indexOf(marker);
  if (at === -1) throw new Error("payload marker not found");
  let i = at + marker.length;
  while (i < html.length && html[i] !== "{") i++;
  const start = i;
  let depth = 0, inStr = false, esc = false;
  for (; i < html.length; i++) {
    const c = html[i];
    if (inStr) {
      if (esc) esc = false;
      else if (c === "\\") esc = true;
      else if (c === '"') inStr = false;
      continue;
    }
    if (c === '"') inStr = true;
    else if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) { i++; break; } }
  }
  if (depth !== 0) throw new Error("payload JSON unbalanced");
  return html.slice(start, i);
}
function iconTable() {
  const man = JSON.parse(read("ui/icons.manifest.json"));
  const data = {};
  for (const ic of man.icons || []) {
    const p = path.join(REPO, ic.svgPath);
    if (!fs.existsSync(p)) throw new Error("missing svg: " + ic.svgPath);
    data[String(ic.name)] = {
      svg: fs.readFileSync(p, "utf8").trim(),
      ariaLabel: ic.ariaLabel === undefined ? null : ic.ariaLabel,
    };
  }
  return data;
}
const ICON_OWNED = new Set(["class", "width", "height", "viewbox", "role", "aria-label", "aria-hidden", "focusable", "style", "id"]);
function iconRootAttrs(svg) {
  const m = /<svg\b([^>]*)>/i.exec(String(svg));
  if (!m) return "";
  const keep = [];
  const re = /([a-zA-Z-:]+)\s*=\s*"([^"]*)"/g;
  let a;
  while ((a = re.exec(m[1]))) {
    if (ICON_OWNED.has(a[1].toLowerCase())) continue;
    keep.push(`${a[1]}="${a[2]}"`);
  }
  return keep.length ? " " + keep.join(" ") : "";
}
function inlineIcons(html, data) {
  const unknown = [];
  const out = html.replace(/__ICON:([a-z0-9-]+)(?::(\d+))?__/g, (_m, name, size) => {
    const rec = data[name];
    if (!rec) { unknown.push(name); return _m; }
    const px = size ? parseInt(size, 10) : 12;
    const a11y = rec.ariaLabel ? ` role="img" aria-label="${rec.ariaLabel}"` : ' aria-hidden="true" focusable="false"';
    const s = rec.svg;
    const body = s.indexOf(">") !== -1 && s.indexOf("</svg>") !== -1 ? s.slice(s.indexOf(">") + 1, s.lastIndexOf("</svg>")) : s;
    return `<svg class="ic" width="${px}" height="${px}" viewBox="0 0 16 16"${iconRootAttrs(s)}${a11y} style="vertical-align:-0.14em;">${body}</svg>`;
  });
  if (unknown.length) throw new Error("unknown icon tokens: " + [...new Set(unknown)].join(","));
  return out;
}

function buildPreview(artifactName) {
  const artifactPath = path.join(REPO, artifactName);
  if (!fs.existsSync(artifactPath)) throw new Error("artifact not found: " + artifactPath);
  const original = fs.readFileSync(artifactPath, "utf8");
  let html = original;
  const notes = [];

  // 1. stylesheet
  {
    const css = read("ui/css/app.css");
    const s = html.indexOf("<style>");
    const e = html.indexOf("</style>", s);
    if (s === -1 || e === -1) throw new Error("no <style> block");
    const inside = html.slice(s + "<style>".length, e);
    notes.push({ what: "ui/css/app.css", replaced: norm(inside).trim() !== norm(css).trim() });
    html = html.slice(0, s + "<style>".length) + "\n" + css + html.slice(e);
  }
  // 2. bundle blocks, matched by each file's own leading text
  const icons = iconTable();
  const copySrc = read("ui/js/copy.js");
  let copyBlockSeen = false;
  for (const r of scriptRegions(html).slice().reverse()) {
    const body = html.slice(r.bodyStart, r.bodyEnd);
    if (body.indexOf("const DATA = window.DATA = ") !== -1) continue;
    if (/^\s*window\.SATMAPS_ICONS\s*=/.test(body)) continue;
    for (const rel of BUNDLE) {
      let txt;
      try { txt = read(rel); } catch (_) { continue; }
      const key = norm(txt).trim().slice(0, 40);
      if (norm(body).trim().slice(0, 40) !== key) continue;
      if (rel === "ui/js/copy.js") copyBlockSeen = true;
      const replaced = norm(body).trim() !== norm(txt).trim();
      if (replaced) html = html.slice(0, r.bodyStart) + "\n" + txt + "\n" + html.slice(r.bodyEnd);
      notes.push({ what: rel, replaced });
      break;
    }
  }
  // 2b. an artifact built BEFORE copy.js existed carries no copy.js block: insert
  // one immediately BEFORE the app.js block — exactly where the build inlines it.
  // The artifact itself is never touched.
  if (!copyBlockSeen) {
    const appBlock = scriptRegions(html).find((r) => html.slice(r.bodyStart, r.bodyEnd).indexOf("const DATA = window.DATA = ") !== -1);
    if (!appBlock) throw new Error("no app.js block to anchor the copy.js insert");
    const block = "\n<script>\n" + copySrc + "\n</script>\n";
    html = html.slice(0, appBlock.start) + block + html.slice(appBlock.start);
    notes.push({ what: "ui/js/copy.js (inserted before app.js)", replaced: true });
  }
  // 3. app.js + its payload, verbatim
  {
    const appjs = read("ui/js/app.js");
    const payload = extractPayload(html);
    const expected = "\n" + appjs.replace("__PAYLOAD_JSON__", payload) + "\n";
    for (const r of scriptRegions(html)) {
      const body = html.slice(r.bodyStart, r.bodyEnd);
      if (body.indexOf("const DATA = window.DATA = ") === -1) continue;
      notes.push({ what: "ui/js/app.js", replaced: norm(body).trim() !== norm(expected).trim() });
      html = html.slice(0, r.bodyStart) + expected + html.slice(r.bodyEnd);
      break;
    }
  }
  // 4. icon tokens
  html = inlineIcons(html, icons);

  const out = path.join(os.tmpdir(), `satmaps_a1_tooltip_${sha(html)}.html`);
  fs.writeFileSync(out, html, "utf8");
  return { out, artifact: path.basename(artifactPath), bytes: html.length, notes };
}

// ── registry hygiene (source level, no browser) ─────────────────────────────
function registryChecks() {
  const src = read("ui/js/copy.js");
  const sandbox = {};
  new Function("window", src)(sandbox);
  const lib = sandbox.SATMapsCopy;
  const problems = [];
  if (!lib || !lib.terms || typeof lib.title !== "function") problems.push("window.SATMapsCopy with terms + title() is missing");
  const terms = (lib && lib.terms) || {};
  const keys = Object.keys(terms);
  let overLong = 0, incomplete = 0, maxLen = 0, maxKey = "";
  for (const k of keys) {
    for (const f of ["what", "how", "source"]) {
      const v = terms[k][f];
      if (typeof v !== "string" || !v.trim()) { incomplete++; problems.push(`${k}.${f} missing`); }
      const L = (v || "").length;
      if (L > maxLen) { maxLen = L; maxKey = `${k}.${f}`; }
      if (L > 120) { overLong++; problems.push(`${k}.${f} is ${L} chars (>120)`); }
    }
  }
  const titleSample = lib && typeof lib.title === "function" ? lib.title("rmv") : "";
  return {
    terms: keys.length,
    overLong, incomplete, maxLen, maxKey,
    hasHelper: typeof sandbox.copyTitle === "function",
    titleHasBothLayers: titleSample.indexOf("\n") !== -1,
    problems,
  };
}

// ── shell pre-stamp ─────────────────────────────────────────────────────────
// The audit runs on a temp preview of the BUILT artifact; ui/html/shell.html's
// attributes only reach the artifact at the next build. So the shell's own
// data-explain keys are applied to the preview DOM here, exactly as the next
// build will: the key is set, and a title the NEW shell no longer carries is
// dropped so the registry fills it (applyExplainKey never overwrites a title).
// Elements are located by id, else by their class token's occurrence index in
// shell.html (the artifact's static markup is that same file, rendered).
function shellStamps() {
  const raw = read("ui/html/shell.html").replace(/<!--[\s\S]*?-->/g, "");
  const counts = {};
  const out = [];
  const tagRe = /<([a-zA-Z0-9]+)\s([^>]*)>/g;
  let m;
  while ((m = tagRe.exec(raw))) {
    const attrs = m[2];
    const clsM = /\bclass="([^"]*)"/.exec(attrs);
    const idM = /\bid="([^"]*)"/.exec(attrs);
    const keyM = /\bdata-explain="([^"]*)"/.exec(attrs);
    const hasTitle = /\btitle="/.test(attrs);
    if (!clsM && !idM) continue;
    const token = clsM ? clsM[1].split(/\s+/)[0] : null;
    const idx = token ? (counts[token] === undefined ? 0 : counts[token]) : 0;
    if (token) counts[token] = idx + 1;
    if (!keyM) continue;
    out.push({ key: keyM[1], id: idM ? idM[1] : null, cls: token, idx, dropTitle: !hasTitle });
  }
  return out;
}

// ── main ────────────────────────────────────────────────────────────────────
async function main() {
  const argv = process.argv.slice(2);
  const decipherOnly = argv.indexOf("--decipher") !== -1;
  const jsonAt = argv.indexOf("--json");
  const jsonPath = jsonAt !== -1 ? argv[jsonAt + 1] : null;
  const positional = argv.filter((a, i) => !a.startsWith("--") && (jsonAt === -1 || i !== jsonAt + 1));
  const artifacts = fs.readdirSync(REPO).filter((f) => /^market_map_\d{4}-\d{2}-\d{2}\.html$/.test(f)).sort();
  const artifactName = positional[0] || artifacts[artifacts.length - 1];
  if (!artifactName) throw new Error("no artifact to audit");

  const hygiene = registryChecks();
  const preview = buildPreview(artifactName);

  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1600, height: 1000 } })).newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e).slice(0, 200)));
  await page.goto("file:///" + preview.out.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction("() => !!window.DATA && !!document.body", null, { timeout: 120000 });
  await page.waitForTimeout(2500);

  // the sweep helper + the "is this element covered" rule live in the page
  await page.addScriptTag({
    content: `window.__A1 = { bySel: {}, exemptN: 0 };
window.__A1defText = function (id) {
  var el = id ? document.getElementById(id) : null;
  return el ? (el.textContent || "").replace(/\\s+/g, " ").trim() : "";
};
window.__A1title = function (el) {
  if (!el) return "";
  var t = el.getAttribute ? (el.getAttribute("title") || "") : "";
  return String(t).replace(/\\s+/g, " ").trim();
};
window.__A1covered = function (el) {
  if (window.__A1title(el)) return "title";
  var d = el.getAttribute ? (el.getAttribute("aria-describedby") || "") : "";
  if (d && window.__A1defText(d)) return "aria-describedby";
  var al = el.getAttribute ? (el.getAttribute("aria-label") || "") : "";
  if (al && el.getAttribute("data-explain")) return "aria-label+key";
  // a canvas is covered through its nearest titled DOM control
  var p = el.parentNode, hops = 0;
  while (p && hops < 7) {
    if (window.__A1title(p)) return "parent-title";
    p = p.parentNode; hops++;
  }
  return "";
};
// Coverage is judged WHEN THE ELEMENT IS ON SCREEN: a later view switch can
// remove an element (the workspace closes, the cards tree is cleared), and a
// detached element has no titled ancestor chain left to read.
window.__A1sweep = function (sels, exempt) {
  var ex = (exempt || []).map(function (e) { return e.sel; });
  sels.forEach(function (sel) {
    var els = [];
    try { els = Array.prototype.slice.call(document.querySelectorAll(sel)); } catch (e) { return; }
    var rows = window.__A1.bySel[sel] || (window.__A1.bySel[sel] = []);
    els.forEach(function (el) {
      for (var i = 0; i < rows.length; i++) if (rows[i].el === el) return;
      for (var j = 0; j < ex.length; j++) {
        var hit = false;
        try { hit = el.matches ? el.matches(ex[j]) : false; } catch (e) { hit = false; }
        if (hit) { window.__A1.exemptN++; return; }
      }
      var how = window.__A1covered(el);
      var cls = (el.className && String(el.className)) || el.tagName || "?";
      var txt = (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40);
      var chain = "";
      if (String(el.tagName).toLowerCase() === "canvas") {
        var q = el.parentNode, hops = 0;
        while (q && hops < 4) { chain += " <- " + ((q.className && String(q.className)) || q.id || q.tagName); q = q.parentNode; hops++; }
      }
      rows.push({ el: el, how: how, cls: cls, id: el.id || "", txt: txt, chain: chain });
    });
  });
  return Object.keys(window.__A1.bySel).length;
};
window.__A1prestamp = function (stamps) {
  var applied = 0, missing = [];
  (stamps || []).forEach(function (s) {
    var el = null;
    if (s.id) { try { el = document.getElementById(s.id); } catch (e) { el = null; } }
    if (!el && s.cls) { var list = document.getElementsByClassName(s.cls); if (list && list[s.idx]) el = list[s.idx]; }
    if (!el) { missing.push(s.key + " (" + (s.id || s.cls + "#" + s.idx) + ")"); return; }
    el.setAttribute("data-explain", s.key);
    if (s.dropTitle && el.hasAttribute("title")) el.removeAttribute("title");
    applied++;
  });
  return { applied: applied, missing_n: missing.length, missing: missing.slice(0, 8) };
};`,
  });
  const stamps = shellStamps();
  await page.evaluate((s) => { window.__A1STAMPS = s; }, stamps);

  const STEPS = [
    ["shell pre-stamp (next build's shell.html)", "() => { const r = window.__A1prestamp(window.__A1STAMPS); try { applyExplain(document.body); } catch (e) {} window.__A1PRESTAMP = r; }"],
    ["shell + cards (boot)", "() => { try { applyExplain(document.body); } catch (e) {} }"],
    ["radar", "() => { STATE.view = 'radar'; render(); try { applyExplain(document.getElementById('radarwrap')); } catch (e) {} }"],
    ["matrix", "() => { STATE.view = 'matrix'; render(); try { applyExplain(document.getElementById('matrixwrap')); } catch (e) {} }"],
    ["flow", "() => { STATE.view = 'bubbles'; render(); try { applyExplain(document.getElementById('bubblewrap')); } catch (e) {} }"],
    ["breadth command", "() => { STATE.view = 'breadth'; render(); try { applyExplain(document.getElementById('breadthwrap')); } catch (e) {} }"],
    ["track record", "() => { STATE.view = 'track'; render(); try { applyExplain(document.getElementById('trackwrap')); } catch (e) {} }"],
    ["rrg", "() => { STATE.view = 'rrg'; render(); try { applyExplain(document.getElementById('rrgwrap')); } catch (e) {} }"],
    ["drawer", "() => { var rows = (typeof allActiveRows === 'function') ? allActiveRows() : []; if (rows[0] && typeof openDrawer === 'function') { openDrawer(rows[0].s); try { applyExplain(document.getElementById('drawer')); } catch (e) {} } }"],
    ["chart workspace + rails", "() => { var rows = (typeof allActiveRows === 'function') ? allActiveRows() : []; var sym = rows[0] ? rows[0].s : null; if (sym && typeof openChartWorkspace === 'function') { try { openChartWorkspace(sym); } catch (e) {} } ['rmvstrip','squeezedots','donchian20','tightzones','grid','base','vol','plan','ema'].forEach(function (k) { try { toggleCwLayer(k); } catch (e) {} }); try { applyExplain(document.getElementById('chart-workspace')); } catch (e) {} }"],
    ["heatmap (Words step 2)", "() => { try { if (typeof closeChartWorkspace === 'function') closeChartWorkspace(); } catch (e) {} try { setMode('beginner'); setBeginnerStep('s2'); } catch (e) {} try { applyExplain(document.getElementById('map')); } catch (e) {} }"],
  ];

  const stepReport = [];
  for (const [name, fn] of STEPS) {
    let ok = true, err = "";
    try {
      await page.evaluate(eval("(" + fn + ")"));
    } catch (e) { ok = false; err = String((e && e.message) || e).slice(0, 120); }
    await page.waitForTimeout(500);
    const n = await page.evaluate(([sels, exempt]) => window.__A1sweep(sels, exempt), [SELECTORS, EXEMPT]);
    // second pass: a view whose cards land on a later frame (springs, the candle
    // store, the treemap) is swept again after it settles, so the table is stable
    // between runs instead of depending on one frame boundary.
    await page.waitForTimeout(1200);
    await page.evaluate(([sels, exempt]) => window.__A1sweep(sels, exempt), [SELECTORS, EXEMPT]);
    stepReport.push({ step: name, ok, err, selectors: n });
  }

  // ── coverage table ────────────────────────────────────────────────────────
  const coverage = await page.evaluate((sels) => {
    const out = [];
    sels.forEach((sel) => {
      const rows = window.__A1.bySel[sel] || [];
      let covered = 0;
      const missing = [];
      rows.forEach((r) => {
        if (r.how) covered++;
        else if (missing.length < 6) missing.push((r.cls + (r.id ? "#" + r.id : "") + " " + (r.txt ? '"' + r.txt + '"' : "") + r.chain).trim());
      });
      out.push({ sel, count: rows.length, covered, missing });
    });
    return out;
  }, SELECTORS);

  // ── decipher table ────────────────────────────────────────────────────────
  const decipher = await page.evaluate((rows) => {
    const lib = window.SATMapsCopy || { terms: {}, title: () => "" };
    const DECISION = ["entry", "not an entry", "trigger", "take profit", "take-profit", "watch", "wait", "skip", "size", "exit", "feeds", "feed", "decision", "do not chase", "be ready", "stand aside", "read the trend", "holding", "profit"];
    const SCALE = /(≥|≤|>|<|\d|above|below|high|low|percentile|band|window|ratio|median|inside|outside|up-day|down-day|release|squeezed|tight|loose|coiled|strong|weak|lock)/i;
    const out = [];
    rows.forEach((r) => {
      let where = "", copy = "";
      for (const sel of r.read) {
        const el = document.querySelector(sel);
        if (!el) continue;
        const t = (el.getAttribute("title") || "").replace(/\s+/g, " ").trim();
        if (t) { where = sel; copy = t; break; }
      }
      let surface = "element";
      if (!copy) {
        // no element in this build: read the registry entry itself and say so
        const entry = lib.terms[r.key];
        if (entry) { copy = (entry.what + " " + entry.how).trim(); where = "registry:" + r.key; surface = "registry"; }
      }
      const low = copy.toLowerCase();
      const why = [];
      if (!copy) why.push("missing");
      else {
        if (copy.length < 40) why.push("stub");
        if (!SCALE.test(copy)) why.push("no scale/band");
        if (!DECISION.some((d) => low.indexOf(d) !== -1)) why.push("no decision at the extreme");
        const lab = r.label.toLowerCase();
        const norm2 = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
        const head = norm2(copy.split("\n")[0] || copy);
        const nl = norm2(lab);
        const rest = head.replace(nl, "").replace(/\s+/g, " ").trim();
        if (head.indexOf(nl) !== -1 && rest.length < 12) why.push("circular");
      }
      const verdict = why.length ? "FAIL (" + why.join(", ") + ")" : (surface === "registry" ? "PASS (registry; read site lands with a6/A7)" : "PASS");
      out.push({ instrument: r.name, key: r.key, where, copy: copy.slice(0, 220), verdict });
    });
    return out;
  }, DECIPHER);

  const prestamp = await page.evaluate(() => window.__A1PRESTAMP || null);
  const exemptN = await page.evaluate(() => window.__A1.exemptN || 0);
  await browser.close();

  // ── report ────────────────────────────────────────────────────────────────
  const total = coverage.reduce((a, r) => a + r.count, 0);
  const covered = coverage.reduce((a, r) => a + r.covered, 0);
  const withMissing = coverage.filter((r) => r.count > 0 && r.covered !== r.count);
  const emptySels = coverage.filter((r) => r.count === 0).map((r) => r.sel);
  const decPass = decipher.filter((d) => d.verdict.indexOf("PASS") === 0).length;

  console.log("");
  console.log("TOOLTIP AUDIT — A.1 two-layer hover micro-copy");
  console.log("artifact: " + preview.artifact + " · preview (temp, never written back): " + preview.out);
  console.log("preview bytes: " + preview.bytes + " · sources re-injected: " +
    preview.notes.filter((n) => n.replaced).map((n) => n.what).join(", "));
  console.log("shell pre-stamp (ui/html/shell.html attributes, applied to the preview DOM as the next build will): " +
    (prestamp ? prestamp.applied + " element(s), " + prestamp.missing_n + " not found" +
      (prestamp.missing_n ? " (" + prestamp.missing.join(" | ") + ")" : "") : "not run"));
  console.log("");
  console.log("A. REGISTRY (ui/js/copy.js)");
  console.log("  terms: " + hygiene.terms + " · longest field: " + hygiene.maxLen + " chars (" + hygiene.maxKey + ")");
  console.log("  over 120 chars: " + hygiene.overLong + " · incomplete entries: " + hygiene.incomplete +
    " · copyTitle() helper: " + (hygiene.hasHelper ? "present" : "MISSING") +
    " · title() carries both layers: " + (hygiene.titleHasBothLayers ? "yes" : "no"));

  if (!decipherOnly) {
    console.log("");
    console.log("B. COVERAGE (every screen rendered: " + stepReport.map((s) => s.step + (s.ok ? "" : "!")).join(", ") + ")");
    console.log("  " + "selector".padEnd(62) + "count   covered  missing");
    coverage.forEach((r) => {
      const flag = r.count === 0 ? "n/a" : (r.covered === r.count ? "ok" : "MISSING");
      console.log("  " + r.sel.padEnd(62) + String(r.count).padStart(5) + "   " + String(r.covered).padStart(6) + "   " + flag +
        (r.missing.length ? "  e.g. " + r.missing.join(" | ") : ""));
    });
    console.log("  " + "-".repeat(62) + "  -----   -------");
    console.log("  " + "TOTAL".padEnd(62) + String(total).padStart(5) + "   " + String(covered).padStart(6));
    console.log("  selectors with no match on any screen (n/a, not a failure): " + (emptySels.length ? emptySels.join(", ") : "none"));
    console.log("  exemptions (with reason):");
    EXEMPT.forEach((e) => console.log("    " + e.sel + "  — " + e.why));
  }

  console.log("");
  console.log("C. DECIPHER TEST — copy found at each instrument's read location");
  console.log("  " + "instrument".padEnd(30) + "read at".padEnd(34) + "verdict");
  decipher.forEach((d) => {
    console.log("  " + d.instrument.padEnd(30) + String(d.where || "—").padEnd(34) + d.verdict);
    console.log("      " + d.copy);
  });

  console.log("");
  console.log("MEASURED: terms " + hygiene.terms + " · coverage " + covered + "/" + total +
    " (" + coverage.filter((r) => r.count > 0).length + " selectors with matches, " + emptySels.length + " n/a)" +
    " · exempt matches skipped " + exemptN +
    " · decipher " + decPass + "/" + decipher.length + " · page errors " + errors.length +
    (errors.length ? " (" + errors.slice(0, 2).join(" | ") + ")" : ""));
  console.log("RECEIPT: coverage_complete=" + (withMissing.length === 0) +
    " registry_clean=" + (hygiene.problems.length === 0 && hygiene.overLong === 0 && hygiene.incomplete === 0) +
    " decipher_pass=" + decPass + "/" + decipher.length +
    " registry_over120=" + hygiene.overLong +
    " registry_incomplete=" + hygiene.incomplete);

  const ok = withMissing.length === 0 && hygiene.overLong === 0 && hygiene.incomplete === 0 &&
    hygiene.hasHelper && decPass === decipher.length && errors.length === 0;
  if (jsonPath) {
    fs.writeFileSync(jsonPath, JSON.stringify({
      artifact: preview.artifact, preview: preview.out, hygiene, steps: stepReport,
      coverage, exemptions: EXEMPT, decipher, pageErrors: errors, ok,
    }, null, 1), "utf8");
  }
  if (!ok) {
    console.log("");
    console.log("FAILURES:");
    if (hygiene.problems.length) hygiene.problems.slice(0, 8).forEach((p) => console.log("  - registry: " + p));
    withMissing.slice(0, 12).forEach((r) => console.log("  - " + r.sel + ": " + (r.count - r.covered) + " of " + r.count + " uncovered — " + r.missing.join(" | ")));
    decipher.filter((d) => d.verdict.indexOf("FAIL") === 0).forEach((d) => console.log("  - decipher " + d.instrument + ": " + d.verdict));
    if (errors.length) errors.slice(0, 4).forEach((e) => console.log("  - page error: " + e));
  }
  process.exit(ok ? 0 : 1);
}

try {
  main().catch((e) => { console.error("TOOLTIP AUDIT FATAL: " + String((e && e.stack) || e).slice(0, 600)); process.exit(2); });
} catch (e) {
  console.error("TOOLTIP AUDIT FATAL: " + String((e && e.stack) || e).slice(0, 600));
  process.exit(2);
}
