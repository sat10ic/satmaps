"use strict";
/* S-60 fixture harness — the shared "Data needed" component (ui/js/needed.js).
 * Covers: every input state (present / missing / not-applicable), empty and mixed
 * lists, denominator/count reconciliation, the stale-source variant, the
 * data-present gate failure (must NOT render this graphic), the Screener variant
 * from the REAL preset object, keyboard/no-focusable checks and the copy-standard
 * scan (no zero, no "no base", no dash, no internal IDs in visible text).
 * Fixture values only — never product data.
 * Usage: node tools/test_s60_needed.cjs   (stdout captured to views/audit/s60/)
 * Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SPECS = JSON.parse(fs.readFileSync(path.join(__dirname, "s60_fixture_specs.json"), "utf8"));

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log("[PASS] " + name); }
  else { failed++; failures.push(name + (detail ? " :: " + detail : "")); console.log("[FAIL] " + name + (detail ? " :: " + detail : "")); }
}

/* ---- minimal stub DOM (same shape as the existing source suites) ----------- */
class StubNode {
  constructor(tag) {
    this.tagName = tag; this.children = []; this.attrs = {}; this.className = "";
    this.dataset = {}; this._text = "";
  }
  appendChild(c) { this.children.push(c); return c; }
  replaceChildren(...c) { this.children = c; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener() { /* stub: no event dispatch needed */ }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(""); }
}
function makeContext(withNS) {
  const document = {
    createElement: (t) => new StubNode(t),
    getElementById: () => null,
  };
  if (withNS) document.createElementNS = (ns, t) => new StubNode(t);
  const window = {};
  const ctx = { window, document, Object, String, Array, Math, Number, RegExp, console };
  vm.runInNewContext(fs.readFileSync(path.join(REPO, "ui/js/needed.js"), "utf8"), ctx, { filename: "needed.js" });
  vm.runInNewContext(fs.readFileSync(path.join(REPO, "ui/js/screener.js"), "utf8"), ctx, { filename: "screener.js" });
  return ctx;
}
function walk(node, out) {
  out = out || [];
  out.push(node);
  (node.children || []).forEach((c) => walk(c, out));
  return out;
}
function hasClass(node, cls) {
  const c = String(node.className || "") + " " + String((node.attrs && node.attrs.class) || "");
  return c.split(/\s+/).indexOf(cls) >= 0;
}
function byClass(root, cls) { return walk(root).filter((n) => hasClass(n, cls)); }

const ctx = makeContext(true);
const N = ctx.window.SATMapsNeeded;
check("component registered as window.SATMapsNeeded", !!N && typeof N.dataNeeded === "function");
check("no createElementNS host still renders (fallback path)", (() => {
  const c2 = makeContext(false);
  try { const n = c2.window.SATMapsNeeded.dataNeeded({ title: "T", inputs: [{ name: "A", state: "missing", why: "w", unlock: "u" }], ghost: "candles" }); return !!n; }
  catch (e) { return false; }
})());

const FORBIDDEN = [/DEC-\d/, /\bentry_cols\b/, /\bbaseHi\b/, /\bbaseLo\b/, /\badr20\b/, /\bnull\b/, /\bundefined\b/, /\bNaN\b/, /\bno base identified\b/];
function visibleTextChecks(name, root) {
  const text = root.textContent;
  check(name + ": never a standalone zero", !/(^|[^0-9])0([^0-9]|$)/.test(text), text.slice(0, 120));
  check(name + ": never '0 of'/'0 matches'/'0%'", !/0 of|0 matches|0%/.test(text));
  check(name + ": never a dash placeholder", text.indexOf("—") < 0 && text.indexOf(" - ") < 0);
  check(name + ": no internal IDs / schema tokens in visible text", !FORBIDDEN.some((r) => r.test(text)), text.slice(0, 160));
  const focusable = walk(root).filter((n) =>
    ["a", "button", "input", "select", "textarea"].indexOf(String(n.tagName).toLowerCase()) >= 0
    || Object.prototype.hasOwnProperty.call(n.attrs, "tabindex"));
  check(name + ": adds no focusable element (keyboard pass-through)", focusable.length === 0, String(focusable.length));
}
function renderCase(caseId, spec) {
  const node = N.dataNeeded(spec);
  check(caseId + ": dataNeeded returns a node", !!node);
  if (!node) return null;
  check(caseId + ": role=group + aria-label", node.attrs.role === "group" && /^Data needed: /.test(String(node.attrs["aria-label"] || "")));
  return node;
}
function assertRenderCase(c, spec) {
  const e = c.expect;
  const rec = N.reconcile(spec);
  check(c.id + ": reconciliation ok", rec.ok === true, JSON.stringify(rec.errors));
  check(c.id + ": partition present+missing+na == total", rec.present + rec.missing + rec.na === rec.total);
  check(c.id + ": counts match expectation", rec.present === e.present && rec.missing === e.missing && rec.na === e.na && rec.applicable === e.applicable,
    JSON.stringify({ got: rec, want: e }));
  check(c.id + ": countText reconciles", rec.countText === e.countText, rec.countText + " != " + e.countText);

  const node = renderCase(c.id, spec);
  if (!node) return;
  const bar = byClass(node, "sm-needed-bar")[0];
  if (rec.total > 0) {
    check(c.id + ": requirement bar present", !!bar);
    if (bar) {
      const segs = bar.children;
      check(c.id + ": one segment per required input", segs.length === rec.total, segs.length + " vs " + rec.total);
      const cls = (k) => segs.filter((s) => hasClass(s, k)).length;
      check(c.id + ": segment states match flags",
        cls("is-present") === rec.present && cls("is-missing") === rec.missing && cls("is-na") === rec.na,
        JSON.stringify({ p: cls("is-present"), m: cls("is-missing"), n: cls("is-na") }));
      check(c.id + ": bar is decorative (aria-hidden)", bar.attrs["aria-hidden"] === "true");
    }
    const count = byClass(node, "sm-needed-count")[0];
    check(c.id + ": count rendered", !!count && count.textContent === e.countText, count ? count.textContent : "missing");
  } else {
    check(c.id + ": no bar for an empty requirement list", !bar);
    check(c.id + ": no '0 of 0' count", !/0 of 0/.test(node.textContent));
  }

  const rows = byClass(node, "sm-needed-list")[0];
  if (rec.total > 0) {
    check(c.id + ": one list row per input", rows && rows.children.length === rec.total);
    const chips = walk(node).filter((n) => hasClass(n, "sm-needed-unlock"));
    const needs = chips.filter((n) => /^needs: /.test(n.textContent));
    check(c.id + ": one unlock chip per missing input", needs.length === e.unlockChips, needs.length + " vs " + e.unlockChips);
    const presentChips = chips.filter((n) => n.textContent === "present").length;
    check(c.id + ": present chips match present inputs", presentChips === rec.present, String(presentChips));
    const naChips = chips.filter((n) => n.textContent === "not applicable").length;
    check(c.id + ": not-applicable chips match na inputs", naChips === rec.na, String(naChips));
    const whys = walk(node).filter((n) => hasClass(n, "why"));
    check(c.id + ": why lines stay <= 10 words", whys.every((w) => String(w.textContent).trim().split(/\s+/).length <= 10), whys.map((w) => w.textContent).join(" | "));
  } else {
    check(c.id + ": no list for an empty requirement list", !rows);
  }

  const stamp = walk(node).filter((n) => hasClass(n, "sm-needed-stamp"))[0];
  const gw = byClass(node, "sm-needed-ghostwrap")[0];
  if (e.ghost) {
    check(c.id + ": ghost wrapper present", !!gw);
    check(c.id + ": ghost stamped 'PLACEHOLDER · NO VALUES'", !!stamp && stamp.textContent === "PLACEHOLDER · NO VALUES");
    const svg = byClass(node, "sm-needed-ghost")[0];
    check(c.id + ": ghost svg has role=img + no-values label",
      !!svg && svg.attrs.role === "img" && /No values\.$/.test(String(svg.attrs["aria-label"] || "")));
    const gtext = svg ? walk(svg).filter((n) => String(n.tagName).toLowerCase() === "text").map((n) => n.textContent) : [];
    check(c.id + ": ghost chart carries NO axis values (no digits in ghost text)", gtext.every((t) => !/\d/.test(t)), gtext.join("|"));
  } else {
    check(c.id + ": no ghost when the spec has none", !gw && !stamp);
  }

  const foot = walk(node).filter((n) => hasClass(n, "sm-stamp"))[0];
  check(c.id + ": footer stamp '" + e.footer + "'", !!foot && foot.textContent === e.footer, foot ? foot.textContent : "missing");

  (e.contains || []).forEach((needle, i) => check(c.id + ": contains fixture copy #" + (i + 1), node.textContent.indexOf(needle) >= 0, needle));
  visibleTextChecks(c.id, node);
  return node;
}

/* ---- run the fixture cases -------------------------------------------------- */
const rendered = {};
for (const c of SPECS.cases) {
  if (c.kind === "render") {
    rendered[c.id] = assertRenderCase(c, c.spec);
  } else if (c.kind === "screener-preset") {
    const preset = ctx.window.SATMAPS_SCREENER.PRESETS[0];
    check(c.id + ": real preset read from ui/js/screener.js", !!preset && preset.id === "quant-chartink-v1");
    const spec = N.screenerSpec(preset);
    check(c.id + ": screenerSpec built from the preset's own flags", !!spec);
    rendered[c.id] = assertRenderCase(c, spec);
  } else if (c.kind === "stale-source") {
    const spec = N.staleSourceSpec(c.src);
    check(c.id + ": staleSourceSpec built from dates", !!spec);
    rendered[c.id] = assertRenderCase(c, spec);
  } else if (c.kind === "null-expect") {
    check(c.id + ": resolveState '" + c.expect.resolveState + "'", N.resolveState({ required: c.inputs }) === c.expect.resolveState);
    const spec = { title: "T", inputs: c.inputs, footer: "NOT EVALUATED" };
    check(c.id + ": dataNeeded returns null (never impersonates missing data)", N.dataNeeded(spec) === null);
  } else if (c.kind === "gate-fail") {
    const state = N.resolveState({ required: c.required, gateFailed: c.gateFailed === true });
    check(c.id + ": resolveState 'gate-failed-with-measurements'", state === "gate-failed-with-measurements", state);
    check(c.id + ": data-needed graphic NOT rendered for a data-present gate failure",
      N.dataNeeded({ title: "T", inputs: c.required, footer: "NOT EVALUATED" }) === null);
    check(c.id + ": measurement named (fixture): close 28% of range vs 55% requirement",
      c.measurement.value === "28% of range" && c.measurement.requirement === "55% of range");
  } else if (c.kind === "screener-admitted") {
    const admittedPreset = { name: "Quant", status: "admitted", dataThrough: "fixture-session", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02" };
    check(c.id + ": screenerSpec null when the preset carries an admitted dated result", N.screenerSpec(admittedPreset) === null);
  } else {
    check(c.id + ": unknown fixture kind", false, c.kind);
  }
}

/* ---- invalid-state handling (caller bug must be flagged, render stays safe) -- */
{
  const bad = { title: "T", inputs: [{ name: "A", state: "weird", why: "w" }] };
  const rec = N.reconcile(bad);
  check("invalid-state: reconcile flags the bad state", rec.ok === false && rec.errors.join(" ").indexOf("present|missing|na") >= 0, JSON.stringify(rec.errors));
  const node = N.dataNeeded(bad);
  check("invalid-state: render does not crash", !!node);
}

/* ---- denominator/count reconciliation across every rendered case ------------ */
{
  let allOk = true, detail = [];
  for (const id of Object.keys(rendered)) {
    const c = SPECS.cases.filter((x) => x.id === id)[0];
    const spec = c.kind === "screener-preset" ? N.screenerSpec(ctx.window.SATMAPS_SCREENER.PRESETS[0])
      : c.kind === "stale-source" ? N.staleSourceSpec(c.src) : c.spec;
    const rec = N.reconcile(spec);
    if (!rec.ok || rec.present + rec.missing + rec.na !== rec.total) { allOk = false; detail.push(id); }
  }
  check("reconciliation across every rendered case", allOk, detail.join(","));
}

/* ---- the Screener wiring (ui/js/screener.js) -------------------------------- */
{
  const host = new StubNode("div");
  ctx.window.SATMAPS_SCREENER.mount(host);
  const nodes = walk(host);
  const graphic = nodes.filter((n) => hasClass(n, "sm-needed"));
  check("screener disabled mount: exactly ONE data-needed graphic", graphic.length === 1, String(graphic.length));
  if (graphic.length === 1) {
    const text = graphic[0].textContent;
    check("screener graphic: footer 'Scan not run'", nodes.filter((n) => hasClass(n, "sm-stamp")).some((n) => n.textContent === "Scan not run"));
    check("screener graphic: '1 of 4 present' count", nodes.filter((n) => hasClass(n, "sm-needed-count")).some((n) => n.textContent === "1 of 4 present"));
    check("screener graphic: not-run is not a zero-match result (note)", text.indexOf("Not run is not a zero-match result.") >= 0);
    check("screener graphic: names the missing candles input", text.indexOf("15-minute candles") >= 0);
    visibleTextChecks("screener-disabled", graphic[0]);
  }
  const whole = host.textContent;
  check("screener disabled: pinned S-38/S-39 sentences still present",
    whole.indexOf("This is not a zero-match result") >= 0 && whole.indexOf("No results are shown because this scan was not run") >= 0);

  const host2 = new StubNode("div");
  const admitted = {
    status: "admitted", session: "fixture-session",
    preset: { id: "quant-chartink-v1", name: "Quant", version: "1.0", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02" },
    universe: { kind: "Futures", memberCount: 1 },
    freshness: { class: "unverified", note: "labeled fixture" },
    scan: { gate: "labeled fixture", requested: 1, withCandles: 1, candlesFetched: 26 },
    counts: { matched: 1, notMatched: 0, unavailable: 0, error: 0, evaluated: 1, total: 1 },
    rows: [{ symbol: "FIXTURE1", series: "FUT", state: "true", outcome: "true" }],
  };
  ctx.window.SATMAPS_SCREENER.mount(host2, { result: admitted });
  check("admitted mount (labeled fixture): no data-needed graphic when data is present",
    walk(host2).filter((n) => hasClass(n, "sm-needed")).length === 0);
  check("admitted mount (labeled fixture): results render", host2.textContent.indexOf("Results — session fixture-session") >= 0);
}

/* ---- source wiring: the build embeds the component and its stylesheet -------- */
{
  const builder = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
  const scr = fs.readFileSync(path.join(REPO, "ui/js/screener.js"), "utf8");
  const css = fs.readFileSync(path.join(REPO, "ui/css/newsprint_needed.css"), "utf8");
  check("build wires ui/js/needed.js into the bundle", builder.indexOf('"js" / "needed.js"') >= 0 && builder.indexOf("{needed_js}") >= 0);
  check("build appends ui/css/newsprint_needed.css", builder.indexOf('"css" / "newsprint_needed.css"') >= 0);
  check("screener consumes SATMapsNeeded.screenerSpec", scr.indexOf("SATMapsNeeded") >= 0 && scr.indexOf("screenerSpec") >= 0);
  check("css family sm-needed* complete", [".sm-needed{", ".sm-needed-bar", ".sm-needed-seg.is-present", ".sm-needed-seg.is-missing", ".sm-needed-seg.is-na", ".sm-needed-stamp", ".sm-needed-foot"].every((s) => css.indexOf(s) >= 0));
  {
    const fontDecls = css.match(/font(?:-size)?\s*:[^;}]+/g) || [];
    const sizes = [];
    fontDecls.forEach((d) => { (d.match(/(\d+(?:\.\d+)?)px/g) || []).forEach((v) => sizes.push(parseFloat(v))); });
    check("css keeps the small-text floor (all font sizes >= 9.5px)", sizes.length > 0 && sizes.every((s) => s >= 9.5), JSON.stringify(sizes));
  }
}

console.log("RECEIPT: " + passed + " passed, " + failed + " failed");
if (failed) { console.log("FAILURES:\n" + failures.join("\n")); process.exit(1); }
