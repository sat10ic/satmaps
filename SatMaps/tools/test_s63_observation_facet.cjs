"use strict";
/* S-63 model + DOM fixtures — observation facet + TODAY watch stamp.
 *
 * Runs ui/js/obs_facet.js in a minimal DOM stub (no jsdom on this host) and asserts:
 *   - the twelve designed states (disabled/replay/fresh/stale/gap/first-above/break/
 *     invalidation/error-rate-limit/missing-identity/closed/dry-run) each render from the
 *     EXISTING observation store documents (fixtures built by tools/live_shortlist/
 *     make_s63_fixtures.py through adapter.py + states.py + analytics.py — the real store);
 *   - exact slot/clock arithmetic against the fixture's INDEPENDENT Python recomputation;
 *   - classification parity: the display mirror's event kinds == states.evaluate() kinds;
 *   - plan conservation (the store document is never mutated; levels come from the plan);
 *   - the TODAY stamp replacement rules (valid dated observation only; dated EOD fallback);
 *   - copy rules: no global LIVE label, no internal IDs/schema tokens, no null/NaN leaks.
 *
 * Usage: node tools/test_s63_observation_facet.cjs
 * Attribution-ID: attr-satmaps-s63-observation-facet-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(REPO, "ui/js/obs_facet.js"), "utf8");
const NEEDED = fs.readFileSync(path.join(REPO, "ui/js/needed.js"), "utf8");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools/live_shortlist/fixtures/s63_fixture_docs.json"), "utf8"));

let passed = 0, failed = 0;
const fails = [];
function check(name, ok, detail) {
  if (ok) { passed++; process.stdout.write("PASS " + name + "\n"); }
  else { failed++; fails.push(name + (detail ? " :: " + detail : "")); process.stdout.write("FAIL " + name + (detail ? " :: " + detail : "") + "\n"); }
}

/* ── minimal DOM stub ─────────────────────────────────────────────────────── */
class El {
  constructor(tag) {
    this.tagName = tag; this.className = ""; this.children = []; this._text = "";
    this.style = {}; this.attrs = {}; this.title = ""; this.disabled = false;
    this.hidden = false; this.listeners = {}; this.open = false; this.type = "";
  }
  appendChild(c) { this.children.push(c); c.parent = this; return c; }
  get lastChild() { return this.children[this.children.length - 1]; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "class") this.className = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  addEventListener(t, fn) { this.listeners[t] = fn; }
  set innerHTML(v) { this.children = []; this._text = ""; }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || "").join(" "); }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  focus() {}
}
function loadModule(opts) {
  const o = opts || {};
  const host = o.host || new El("div");
  const document = {
    readyState: "complete",
    createElement: (t) => new El(t),
    createElementNS: (ns, t) => new El(t),
    getElementById: (id) => (id === "d-obs-facet" ? host : null),
    addEventListener: () => {},
  };
  const window = {};
  if (o.matchMedia) window.matchMedia = o.matchMedia;
  const sandbox = { document, window, console };
  vm.runInNewContext(NEEDED, sandbox);
  vm.runInNewContext(SRC, sandbox);
  return { api: window.SatMapsObsFacet, host, window, document };
}
function deepCopy(x) { return JSON.parse(JSON.stringify(x)); }
function findAll(node, pred, out) {
  out = out || [];
  if (!node || typeof node !== "object") return out;
  if (pred(node)) out.push(node);
  (node.children || []).forEach((c) => findAll(c, pred, out));
  return out;
}
const classHas = (node, cls) => String(node.className || "").split(/\s+/).indexOf(cls) >= 0;

/* ── shared load ──────────────────────────────────────────────────────────── */
const mod = loadModule({ matchMedia: () => ({ matches: false }) });
const api = mod.api;
check("module registers window.SatMapsObsFacet with version s63-1.0", !!api && api.version === "s63-1.0");

const SYM = FIX.symbol;
const ROW = FIX.row;                       // {s, px, atrp20, adr20} from the artifact payload
const LV = { pivot: FIX.levels.trigger, stop: FIX.levels.invalidation, target: null, px: FIX.row.px };
const byId = {};
FIX.scenarios.forEach((s) => { byId[s.id] = s; });
function viewFor(id, opts) {
  const sc = byId[id];
  const o = Object.assign({ nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV }, opts || {});
  return { sc, v: api.buildView(sc.doc, SYM, o) };
}

/* ═══ 1 · twelve designed states ═══════════════════════════════════════════ */
const STATES = ["disabled", "replay", "fresh", "stale", "gap", "first-above", "break",
  "invalidation", "error", "missing-identity", "closed", "dry-run"];
check("fixture set covers the twelve designed states (dry-run is a fresh doc + outbox block)",
  STATES.every((s) => s === "disabled" || byId[s]), Object.keys(byId).join(","));

check("disabled: no store renders the calm disabled state with a named reason + unlock",
  (() => {
    const v = api.buildView(undefined, SYM, { nowMs: Date.parse("2026-10-02T10:43:00+05:30"), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(undefined));
    const t = r.textContent;
    return v.state === "disabled" && v.chip.word === "OFF" && v.chip.detail === "monitor disabled" &&
      /State unavailable: monitor disabled/.test(t) && /Admitted provider session/.test(t) &&
      /needs: an admitted licensed source/.test(t) && /complete without the monitor/.test(t);
  })());

STATES.filter((s) => s !== "disabled").forEach((id) => {
  const { sc, v } = viewFor(id);
  const want = sc.expect.state;
  const extra = [];
  if (v.state !== want) extra.push("state " + v.state + " != " + want);
  check("state fixture " + id + " renders the designed state (" + want + ")", v.state === want, extra.join("; "));
});

/* ═══ 2 · exact slot + clock arithmetic vs the independent Python recomputation ═══ */
FIX.scenarios.forEach((sc) => {
  const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
  const e = sc.expect;
  if (e.slot_total === undefined) return;
  const ok = (e.slot_total === 0)
    ? (v.slots === null || (v.slots.total === 0 && v.slots.cells.length === 0))
    : (v.slots && v.slots.total === e.slot_total && v.slots.filled === e.slot_filled &&
       v.slots.missing === e.slot_missing && (v.slots.longest ? v.slots.longest.count : 0) === e.longest_gap);
  check("slots " + sc.id + ": " + e.slot_filled + " of " + e.slot_total + " valid, missing " +
    e.slot_missing + ", longest gap " + e.longest_gap,
    ok, v.slots ? JSON.stringify({ t: v.slots.total, f: v.slots.filled, m: v.slots.missing, l: v.slots.longest }) : "no slots");
});

["fresh", "stale", "gap", "first-above", "break"].forEach((id) => {
  const { sc, v } = viewFor(id);
  const ageOk = v.clocks && Math.abs(v.clocks.ageSeconds - sc.expect.age_seconds) < 0.51;
  check("clock " + id + ": age " + sc.expect.age_seconds + " s against the 180 s budget",
    ageOk && v.clocks.budgetSeconds === 180 && v.clocks.recvOff === 20 && v.clocks.cacheOff === 46,
    JSON.stringify({ age: v.clocks && v.clocks.ageSeconds, recv: v.clocks && v.clocks.recvOff, cache: v.clocks && v.clocks.cacheOff }));
});
check("stale flag flips exactly over the exchange-age budget",
  viewFor("fresh").v.clocks.stale === false && viewFor("stale").v.clocks.stale === true);

/* ═══ 3 · classification parity with states.evaluate() (S-31) ══════════════ */
["fresh", "gap", "first-above", "break", "invalidation"].forEach((id) => {
  const { sc, v } = viewFor(id);
  const jsKinds = v.classify.events.map((e) => e.kind).join(",");
  const pyKinds = (sc.expect.kinds || []).join(",");
  check("classification " + id + " matches states.evaluate(): [" + pyKinds + "]", jsKinds === pyKinds,
    "js [" + jsKinds + "]");
});
check("first-seen-above vs witnessed crossing are distinguished (and never conflated)",
  viewFor("first-above").v.classify.firstAboveIndex === 0 &&
  viewFor("first-above").v.classify.witnessedIndex === null &&
  viewFor("break").v.classify.witnessedIndex === 3 &&
  viewFor("break").v.classify.firstAboveIndex === null);
check("witnessed crossing is mechanically a straddle of adjacent slots",
  (() => {
    const sc = byId["break"];
    const list = api.validObs(api.readStore(sc.doc), SYM, Date.parse(sc.now_iso));
    const i = viewFor("break").v.classify.witnessedIndex;
    return list[i - 1].o.ltp <= FIX.levels.trigger && list[i].o.ltp > FIX.levels.trigger &&
      (list[i].ms - list[i - 1].ms) === 60000;
  })());
check("a gap breaks pairing: the straddle across missing slots is NOT a witnessed crossing",
  viewFor("gap").v.classify.witnessedIndex === 6 && viewFor("gap").v.classify.crossingBlockedByGap === true &&
  (() => {
    const sc = byId["gap"];
    const v = viewFor("gap").v;
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const notes = findAll(r, (n) => classHas(n, "obsf-note"));
    return notes.length === 1 && /pairing across a gap is broken/i.test(notes[0].textContent) &&
      /no break can be witnessed over it/.test(notes[0].textContent);
  })());
check("invalidation breach is timely (current ribbon segment = Below invalidation)",
  viewFor("invalidation").v.ribbon.current === 3 && viewFor("invalidation").v.classify.breachIndex !== null);
check("ribbon segments: current filled, past outlined, never-visited hatched",
  (() => {
    const v = viewFor("first-above").v;
    const r = api.renderInto(new El("div"), v, api.readStore(byId["first-above"].doc));
    const segs = findAll(r, (n) => classHas(n, "is-cur") || classHas(n, "is-nev"));
    const cur = segs.filter((n) => classHas(n, "is-cur"));
    const nev = segs.filter((n) => classHas(n, "is-nev"));
    const brk = viewFor("break").v;
    return v.ribbon.current === 1 && cur.length === 1 && cur[0].textContent.indexOf("Above on first sample") >= 0 &&
      nev.length === 3 &&   // below level / observed break / below invalidation were never visited
      brk.ribbon.current === 2 && brk.ribbon.never[2] === false;
  })());

/* ═══ 4 · plan conservation ════════════════════════════════════════════════ */
FIX.scenarios.forEach((sc) => {
  const before = JSON.stringify(sc.doc);
  const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
  api.renderInto(new El("div"), v, api.readStore(sc.doc));
  check("plan conservation " + sc.id + ": the store document is not mutated", JSON.stringify(sc.doc) === before);
});
check("plan conservation: gauge levels are the frozen plan's own values (never recomputed)",
  (() => {
    const v = viewFor("fresh").v;
    return v.gauge.trigger === FIX.levels.trigger && v.gauge.stop === FIX.levels.invalidation &&
      v.plan.from === "drawer plan" && v.plan.sourceSession === "2026-10-01" && v.plan.planVersion === "v1";
  })());
check("plan conservation: the facet renders the plan's ₹ levels, not a new one",
  (() => {
    const v = viewFor("fresh").v;
    const r = api.renderInto(new El("div"), v, api.readStore(byId["fresh"].doc));
    const t = r.textContent;
    const trig = "₹" + FIX.levels.trigger.toFixed(2);
    const stop = "₹" + FIX.levels.invalidation.toFixed(2);
    return t.indexOf(trig) >= 0 && t.indexOf(stop) >= 0;
  })());
check("gauge: a target beyond the stop->trigger track is named off-scale, never squeezed onto the axis",
  (() => {
    const sc = byId["fresh"];
    const lv2 = { pivot: FIX.levels.trigger, stop: FIX.levels.invalidation, target: FIX.levels.trigger * 1.15, px: FIX.row.px };
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: lv2 });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return v.gauge.targetOffScale === true && v.gauge.targetPct === null && /· off-scale/.test(r.textContent);
  })());

/* ═══ 5 · the TODAY watch stamp (valid dated observation only; dated EOD fallback) ═══ */
const nowFresh = Date.parse("2026-10-02T10:43:10+05:30");
const nowStale = Date.parse("2026-10-02T10:48:05+05:30");
const norm = (s) => String(s).replace(/\u2212/g, "-");
check("stamp: a valid dated observation replaces the EOD stamp with WATCH · distance · age",
  (() => {
    const s = api.stampFor(ROW, LV, byId["fresh"].doc, nowFresh, { sessionDate: "2026-10-01" });
    return s && norm(s.text) === "WATCH · -0.4 ATR · 2m" && s.cls === "p-watch-stamp" &&
      /Last recorded price ₹106\.83/.test(s.title) && /ATR20/.test(s.title) && /dated 2026-10-01/.test(s.title);
  })(), JSON.stringify(api.stampFor(ROW, LV, byId["fresh"].doc, nowFresh, {})));
check("stamp: the stale variant keeps the same text and flips to the hatched class",
  (() => {
    const s = api.stampFor(ROW, LV, byId["stale"].doc, nowStale, {});
    return s && norm(s.text) === "WATCH · -0.4 ATR · 7m" && s.cls === "p-watch-stamp is-stale" && /age budget/.test(s.title);
  })());
check("stamp: no store / no observation / future-dated / wrong session all fall back (null)",
  api.stampFor(ROW, LV, undefined, nowFresh) === null &&
  api.stampFor(ROW, LV, { source: byId["fresh"].doc.source, frozen: [], observations: [] }, nowFresh) === null &&
  (() => {
    const d = deepCopy(byId["fresh"].doc);
    d.observations = [{ symbol: SYM, series: "EQ", session: "2026-10-02", identity_status: "validated",
      available: true, ltp: 165.3, exchange_ts: "2026-10-02T10:50:00+05:30" }];
    return api.stampFor(ROW, LV, d, nowFresh) === null;   // future-dated
  })() &&
  (() => {
    const d = deepCopy(byId["fresh"].doc);
    d.observations.forEach((o) => { o.session = "2026-10-03"; });
    return api.stampFor(ROW, LV, d, nowFresh) === null;   // wrong session
  })());
check("stamp: ATR vs ADR are kept distinct — an ADR-only row is labelled ADR, never ATR",
  (() => {
    const s = api.stampFor({ s: SYM, px: ROW.px, adr20: ROW.adr20 }, LV, byId["fresh"].doc, nowFresh, {});
    return s && /ADR/.test(s.text) && !/ATR/.test(s.text) && /ADR20/.test(s.title);
  })());
check("stamp: a unit-less row names the missing unit in the stamp and the tooltip (never a guess)",
  (() => {
    const s = api.stampFor({ s: SYM, px: ROW.px }, LV, byId["fresh"].doc, nowFresh, {});
    return s && s.text === "WATCH · unit unavailable · 2m" && /no ATR20 or ADR20 unit/.test(s.title) && /needs:/.test(s.title);
  })());
check("stamp: unknown stays unknown — the EOD fallback keeps its own date in the tooltip",
  (() => {
    const s = api.stampFor(ROW, LV, undefined, nowFresh, {});
    return s === null;   // today.js then renders the EOD stamp with its dated title
  })());
check("stamp: never claims P&L, exit or entry language",
  (() => {
    const s = api.stampFor(ROW, LV, byId["fresh"].doc, nowFresh, {});
    return !/P&L|exit|entry|buy|sell|target/i.test(s.text) && !/P&L|exit now/i.test(s.title);
  })());

/* ═══ 6 · copy rules (visible strings) ═════════════════════════════════════ */
FIX.scenarios.forEach((sc) => {
  const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
  const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
  const t = r.textContent;
  const bad = [];
  if (/\bLIVE\b/.test(t)) bad.push("LIVE");
  if (/DEC-\d|schema|satmaps\.live_shortlist|atrp20|adr20\b|exchange_ts|identity_status/.test(t)) bad.push("internal token");
  if (/\bundefined\b|\bNaN\b|\[object/.test(t)) bad.push("undefined/NaN");
  check("copy scan " + sc.id + ": no global LIVE label, no internal IDs/schema tokens", bad.length === 0, bad.join(",") + " | " + t.slice(0, 120));
});
check("copy: no dash/zero placeholder stands in for a missing value in the clocks legend",
  (() => {
    const d = deepCopy(byId["fresh"].doc);
    delete d.observations[d.observations.length - 1].received_at;
    delete d.observations[d.observations.length - 1].cache_updated_at;
    const v = api.buildView(d, SYM, { nowMs: nowFresh, row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(d));
    return /Received\s+not recorded/.test(r.textContent) && /Cached\s+not recorded/.test(r.textContent);
  })());
check("copy: the facet never prints a bare 0 for a missing count",
  (() => {
    const r = api.renderInto(new El("div"), api.buildView(undefined, SYM, {}), api.readStore(undefined));
    return !/\b0 of\b/.test(r.textContent);
  })());

/* ═══ 7 · DOM fixtures per state ═══════════════════════════════════════════ */
check("fresh: gauge, coverage cells, ribbon, clocks and event strip all render",
  (() => {
    const sc = byId["fresh"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const cells = findAll(r, (n) => n.attrs["data-kind"] !== undefined);
    const valid = cells.filter((c) => c.attrs["data-kind"] === "valid");
    const notyet = cells.filter((c) => c.attrs["data-kind"] === "notyet");
    const svgs = findAll(r, (n) => classHas(n, "obsf-path"));
    const covLine = findAll(r, (n) => classHas(n, "obsf-cov-n"))[0];
    return svgs.length === 1 && valid.length === 24 && notyet.length === 2 &&
      covLine && /24 of 24 valid/.test(covLine.textContent) && /no gap/.test(covLine.textContent) &&
      r.textContent.indexOf("Proximity gauge") >= 0 && r.textContent.indexOf("State ribbon") >= 0 &&
      r.textContent.indexOf("Freshness ruler") >= 0 && r.textContent.indexOf("Event strip") >= 0;
  })());
check("fresh: the two not-yet slots are dotted cells, named, and never counted as valid",
  (() => {
    const sc = byId["fresh"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const cells = findAll(r, (n) => n.attrs["data-kind"] !== undefined);
    const notyet = cells.filter((c) => c.attrs["data-kind"] === "notyet");
    const covLine = findAll(r, (n) => classHas(n, "obsf-cov-n"))[0];
    return v.slots.notyet === 2 && notyet.length === 2 && /2 not yet sampled/.test(covLine.textContent);
  })());
check("gap: the missing slots are hatched cells AND hatched path blocks with the gap count",
  (() => {
    const sc = byId["gap"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const cells = findAll(r, (n) => n.attrs["data-kind"] === "missing");
    const gaps = findAll(r, (n) => classHas(n, "gap"));
    const labels = findAll(r, (n) => n.tagName === "text").filter((n) => /gap · 3/.test(n.textContent));
    const covLine = findAll(r, (n) => classHas(n, "obsf-cov-n"))[0];
    return cells.length === 3 && gaps.length >= 1 && labels.length === 1 &&
      /21 of 24 valid/.test(covLine.textContent) && /longest gap 3 samples \(10:24 to 10:26\)/.test(covLine.textContent);
  })(), JSON.stringify((() => { const sc = byId["gap"]; const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV }); const r = api.renderInto(new El("div"), v, api.readStore(sc.doc)); return findAll(r, (n) => classHas(n, "obsf-cov-n")).map((n) => n.textContent); })()));
check("first-above: hollow ring + 'first seen above, not a witnessed crossing' callout, no crossing stamp",
  (() => {
    const sc = byId["first-above"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const rings = findAll(r, (n) => classHas(n, "ring"));
    const wit = findAll(r, (n) => classHas(n, "wit-t"));
    return rings.length === 1 && wit.length === 0 && /first seen above, not a witnessed crossing/.test(r.textContent);
  })());
check("break: the witnessed crossing carries a solid stamp with the exchange time",
  (() => {
    const sc = byId["break"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const wit = findAll(r, (n) => classHas(n, "wit-t"));
    return wit.length === 1 && /WITNESSED CROSSING · 10:21/.test(wit[0].textContent);
  })());
check("event strip: store event ids render short; a recomputed event names the missing id (never a dash)",
  (() => {
    const sc = byId["break"];
    const withIds = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const rIds = api.renderInto(new El("div"), withIds, api.readStore(sc.doc));
    const idLabels = findAll(rIds, (n) => classHas(n, "id")).map((n) => n.textContent);
    const doc2 = deepCopy(sc.doc);
    delete doc2.analytics.events;               // no store events -> the display mirror path
    const v2 = api.buildView(doc2, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r2 = api.renderInto(new El("div"), v2, api.readStore(doc2));
    return withIds.events.every((e) => e.id) && idLabels.every((t) => /EVT-[0-9A-F]{5}/.test(t)) &&
      /no recorded id/.test(r2.textContent) && !/EVT-—/.test(r2.textContent);
  })());
check("stale: the gauge is hatched (is-stale) and the age line reads over budget",
  (() => {
    const sc = byId["stale"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return findAll(r, (n) => classHas(n, "obsf-gauge") && classHas(n, "is-stale")).length === 1 &&
      /over the 180 s default budget/.test(r.textContent);
  })());
check("error: the source error is shown with the last good sample kept, never filled",
  (() => {
    const sc = byId["error"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return v.chip.kind === "err" && /ERR_RATE_LIMITED/.test(r.textContent) && /retry in 40 s/.test(r.textContent) &&
      /kept, hatched/.test(r.textContent);
  })());
check("missing-identity: rejected quote, no gauge, named unlock, state unavailable ribbon",
  (() => {
    const sc = byId["missing-identity"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const gauges = findAll(r, (n) => classHas(n, "obsf-gauge"));
    return gauges.length === 0 && /series or instrument id does not match/.test(r.textContent) &&
      /needs: exact series \/ instrument match/.test(r.textContent) &&
      /State unavailable: series identity missing/.test(r.textContent);
  })());
check("closed: calm closed state with not-yet-free coverage and the EOD record sentence",
  (() => {
    const sc = byId["closed"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return v.slots.notyet === 0 && /Market closed/.test(r.textContent) &&
      /the EOD plan above is the record until the next session/.test(r.textContent);
  })());
check("dry-run: the outbox strip renders Dry-run with a redacted destination and no sent claim",
  (() => {
    const sc = byId["dry-run"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const t = r.textContent;
    return /Alerts outbox/.test(t) && /EVT-D07/.test(t) && /Dry-run/.test(t) && /••••/.test(t) &&
      /not claimed as sent|not sent/.test(t) && !/\bSent\b/.test(t.replace(/not claimed as sent|not sent/g, ""));
  })());
check("replay: the replay stamp is on the facet and the chip says REPLAY · recorded file",
  (() => {
    const sc = byId["replay"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return v.chip.word === "REPLAY" && /Replay · not today's market/.test(r.textContent);
  })());
check("per-panel freshness + source/capability/delay class: chip carries DELAYED + provider + delay; details carry the classes",
  (() => {
    const sc = byId["fresh"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    const t = r.textContent;
    return v.chip.word === "DELAYED" && /15 min/.test(v.chip.detail) &&
      /Intraday candles/.test(t) && /not provided — needs: admitted intraday candles/.test(t) &&
      /research only — not admitted for operational alerts/.test(t) &&
      /Exchange-age budget/.test(t) && /180 s \(configurable/.test(t);
  })());
check("the observation facet never claims a global freshness state (no LIVE anywhere)",
  FIX.scenarios.every((sc) => {
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return !/\bLIVE\b/i.test(r.textContent) && !/is live|live data|live feed/i.test(r.textContent);
  }));

/* ═══ 8 · reduced motion + S-60 integration ════════════════════════════════ */
check("reduced motion: the host stamps data-reduced-motion=reduce under the media query",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: true }) });
    const v = m.api.buildView(byId["fresh"].doc, SYM, { nowMs: nowFresh, row: ROW, lv: LV });
    const r = m.api.renderInto(new El("div"), v, m.api.readStore(byId["fresh"].doc));
    return r.getAttribute("data-reduced-motion") === "reduce";
  })());
check("reduced motion: the module contains no timers or animation calls",
  !/setInterval|setTimeout|requestAnimationFrame|animate\(/.test(SRC));
check("S-60 contract: the disabled state renders the shared data-needed graphic (present/missing flags)",
  (() => {
    const v = api.buildView(undefined, SYM, { nowMs: nowFresh, row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(undefined));
    const needed = findAll(r, (n) => classHas(n, "sm-needed"));
    return needed.length === 1 && /none of 1 present/.test(r.textContent) && /NOT EVALUATED/.test(r.textContent);
  })());
check("S-60 contract: missing-identity renders the shared graphic with the named unlock",
  (() => {
    const sc = byId["missing-identity"];
    const v = api.buildView(sc.doc, SYM, { nowMs: Date.parse(sc.now_iso), row: ROW, lv: LV });
    const r = api.renderInto(new El("div"), v, api.readStore(sc.doc));
    return findAll(r, (n) => classHas(n, "sm-needed")).length === 1 && /needs: exact series \/ instrument match/.test(r.textContent);
  })());

/* ═══ 9 · the mount point + fallback ═══════════════════════════════════════ */
check("render(row, lv) mounts into #d-obs-facet and unhides it",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    m.window.LIVE_SHORTLIST = byId["fresh"].doc;
    const node = m.api.render({ s: SYM }, LV, { nowMs: nowFresh });
    return node && m.host.hidden === false && node.getAttribute("data-obs-state") === "fresh" &&
      m.host.getAttribute("data-obs-state") === "fresh" && m.host.children.length === 1;
  })());
check("render() with no store still mounts the calm disabled state",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const node = m.api.render({ s: SYM }, LV, { nowMs: nowFresh });
    return node && node.getAttribute("data-obs-state") === "disabled";
  })());

process.stdout.write("\nRECEIPT: " + passed + " passed, " + failed + " failed\n");
if (failed) { process.stdout.write("FAILURES:\n - " + fails.join("\n - ") + "\n"); process.exitCode = 1; }
