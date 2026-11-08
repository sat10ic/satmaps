"use strict";
/* S-64 model + DOM fixtures — Watchlist (bounded shortlist gauge rows), the masthead
 * FEED cell and the Health live-inputs view.
 *
 * Runs ui/js/feed_health.js in a minimal DOM stub (no jsdom on this host) on top of the
 * REAL S-63 model layer (ui/js/obs_facet.js) + the S-60 shared graphic (ui/js/needed.js)
 * and asserts:
 *   - the watchlist view renders one gauge row per monitored name from the labeled
 *     fixture documents (built by tools/live_shortlist/make_s64_fixtures.py through
 *     adapter.py — the real store code, incl. the pins+positions-never-truncated rule);
 *   - per-name state/stamp, distance and age against the fixture's INDEPENDENT Python
 *     recomputation; sort by proximity and by age; pause per name (sinks, age stops);
 *   - overflow: the configurable default cap of 20, the truncation report naming the
 *     dropped auto names, and held positions/pins NEVER silently truncated;
 *   - nulls stay unknown (no frozen plan / no sample / no unit — named, never 0/dash);
 *   - the FEED cell states monitor status only and links to Health;
 *   - Health: capabilities, clocks, gaps, rate limits, last good sample, redacted
 *     outbox; dry-run / blocked / sent are DISTINCT and "sent" requires a receipt;
 *   - copy rules (no LIVE, no internal IDs/schema tokens, no P/L or exit language),
 *     plan conservation, reduced motion, and the S-60/S-63 reuse (no forks).
 *
 * Usage: node tools/test_s64_feed_health.cjs
 * Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(REPO, "ui/js/feed_health.js"), "utf8");
const OBS = fs.readFileSync(path.join(REPO, "ui/js/obs_facet.js"), "utf8");
const NEEDED = fs.readFileSync(path.join(REPO, "ui/js/needed.js"), "utf8");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools/live_shortlist/fixtures/s64_fixture_docs.json"), "utf8"));

let passed = 0, failed = 0;
const fails = [];
function check(name, ok, detail) {
  if (ok) { passed++; process.stdout.write("PASS " + name + "\n"); }
  else { failed++; fails.push(name + (detail ? " :: " + detail : "")); process.stdout.write("FAIL " + name + (detail ? " :: " + detail : "") + "\n"); }
}

/* ── minimal DOM stub (same pattern as tools/test_s63_observation_facet.cjs) ── */
class El {
  constructor(tag) {
    this.tagName = tag; this.className = ""; this.children = []; this._text = "";
    this.style = {}; this.attrs = {}; this.title = ""; this.disabled = false;
    this.hidden = false; this.listeners = {}; this.open = false; this.type = ""; this.id = "";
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
  const ids = o.ids || {};
  const document = {
    readyState: "complete",
    createElement: (t) => new El(t),
    createElementNS: (ns, t) => new El(t),
    getElementById: (id) => (Object.prototype.hasOwnProperty.call(ids, id) ? ids[id] : null),
    addEventListener: () => {},
  };
  const window = {};
  if (o.matchMedia) window.matchMedia = o.matchMedia;
  const sandbox = { document, window, console };
  if (o.fixedNow != null) {
    const RealDate = Date;
    function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(o.fixedNow); }
    FixedDate.now = () => o.fixedNow;
    FixedDate.parse = RealDate.parse;
    FixedDate.UTC = RealDate.UTC;
    FixedDate.prototype = RealDate.prototype;
    sandbox.Date = FixedDate;
  }
  vm.runInNewContext(NEEDED, sandbox);
  vm.runInNewContext(OBS, sandbox);
  vm.runInNewContext(SRC, sandbox);
  return { api: window.SatMapsFeedHealth, of: window.SatMapsObsFacet, window, document };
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
const byId = {};
FIX.scenarios.forEach((s) => { byId[s.id] = s; });
const ROW_FOR = (sym) => FIX.rows[sym] || null;
const WATCH_SC = byId["watchlist"];
const NOW_WATCH = Date.parse(WATCH_SC.now_iso);
const EX = WATCH_SC.expect;
const rowList = (host) => findAll(host, (n) => n.attrs && n.attrs["data-wl-sym"] !== undefined);
const rowOrder = (host) => rowList(host).map((r) => r.attrs["data-wl-sym"]);
const rowBySym = (host, sym) => rowList(host).filter((r) => r.attrs["data-wl-sym"] === sym)[0] || null;

const mod = loadModule({ matchMedia: () => ({ matches: false }) });
const api = mod.api;
check("module registers window.SatMapsFeedHealth with version s64-1.0", !!api && api.version === "s64-1.0");
check("API surface: renderWatchlist / renderHealth / paintFeedCell / mountFeedCell / sortRows / togglePause / setSort",
  ["renderWatchlist", "renderHealth", "paintFeedCell", "mountFeedCell", "sortRows", "togglePause", "setSort", "watchState"]
    .every((k) => typeof api[k] === "function"));
check("default cap is 20 (configurable, named in the UI)", api.DEFAULT_CAP === 20);

/* ═══ 1 · reuse, not fork (S-63 model layer + S-60 graphic; no timers) ═══════ */
check("reuse: feed_health.js defines none of the S-63 model functions (readStore/validObs/slotModel/clockModel/unitDistance/fmtAge/buildView)",
  !/function\s+(readStore|validObs|slotModel|clockModel|unitDistance|fmtAge|buildView)\s*\(/.test(SRC));
check("reuse: feed_health.js contains no timers or animation calls",
  !/setInterval|setTimeout|requestAnimationFrame|animate\(/.test(SRC));
check("reuse: feed_health.js reads the S-60 shared graphic via window.SATMapsNeeded.dataNeeded",
  /SATMapsNeeded/.test(SRC) && /dataNeeded/.test(SRC));
check("reuse: feed_health.js reads the existing store via window.SatMapsObsFacet.readStore (no second store reader)",
  /\.readStore\(/.test(SRC) && /SatMapsObsFacet/.test(SRC));
check("reuse (behavioral): the watchlist + health views call the S-63 model functions",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const calls = {};
    ["readStore", "buildView", "validObs", "slotModel", "clockModel", "unitDistance", "fmtAge"].forEach((k) => {
      const orig = m.of[k];
      m.of[k] = function () { calls[k] = (calls[k] || 0) + 1; return orig.apply(this, arguments); };
    });
    const v = m.api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const h = m.api.buildHealthView(byId["health"].doc, { nowMs: Date.parse(byId["health"].now_iso) });
    return v.state === "active" && h.state === "active" && calls.readStore > 0 && calls.buildView > 0 &&
      calls.validObs > 0 && calls.slotModel > 0 && calls.clockModel > 0 && calls.unitDistance > 0;
  })(), (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const calls = {};
    ["readStore", "buildView", "validObs", "slotModel", "clockModel", "unitDistance"].forEach((k) => {
      const orig = m.of[k];
      m.of[k] = function () { calls[k] = (calls[k] || 0) + 1; return orig.apply(this, arguments); };
    });
    m.api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR });
    m.api.buildHealthView(byId["health"].doc, { nowMs: Date.parse(byId["health"].now_iso) });
    return JSON.stringify(calls);
  })());

/* ═══ 2 · watchlist model: rows, states, stamps, distances, ages ═════════════ */
const v0 = api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR });
check("watchlist: active state, DELAYED chip (provider · not admitted · 15 min), session and poll floor",
  v0.state === "active" && v0.chip.word === "DELAYED" && v0.chip.detail === EX.feed.chip_detail &&
  v0.session === "2026-10-02" && v0.poll.floor === 60 && v0.poll.budget === 180,
  JSON.stringify({ chip: v0.chip, session: v0.session, poll: v0.poll }));
check("watchlist: one row per monitored name (pins + positions + auto kept; truncated auto names are NOT rows)",
  v0.rows.length === 22 && EX.truncated.every((s) => !v0.rows.some((r) => r.symbol === s)),
  JSON.stringify(v0.rows.map((r) => r.symbol)));
check("watchlist: counts mirror the fixture expectation (fresh/stale/gap/other)",
  JSON.stringify(v0.counts) === JSON.stringify(EX.counts), JSON.stringify(v0.counts));

Object.keys(EX.states).forEach((sym) => {
  const r = v0.rows.find((x) => x.symbol === sym);
  const want = EX.states[sym];
  const stamp = EX.stamps[sym];
  const extra = [];
  if (!r) extra.push("row missing");
  else {
    if (r.state !== want) extra.push("state " + r.state + " != " + want);
    if (r.stamp.word !== stamp[0] || r.stamp.cls !== stamp[1]) extra.push("stamp " + JSON.stringify(r.stamp) + " != " + JSON.stringify(stamp));
    if (r.kind !== (sym === EX.pin ? "pin" : sym === EX.position ? "position" : "auto")) extra.push("kind " + r.kind);
  }
  check("row " + sym + " renders the designed state '" + want + "' (" + stamp[0] + ")", extra.length === 0, extra.join("; "));
});

check("distances match the independent Python recomputation (ATR units from the frozen trigger)",
  Object.keys(EX.distances).every((sym) => {
    const r = v0.rows.find((x) => x.symbol === sym);
    const want = EX.distances[sym];
    if (want === null) return r.distanceValue === null;
    return r.distanceValue !== null && Math.abs(r.distanceValue - want) < 1e-6;
  }),
  JSON.stringify(Object.keys(EX.distances).filter((sym) => {
    const r = v0.rows.find((x) => x.symbol === sym);
    const want = EX.distances[sym];
    return want === null ? r.distanceValue !== null : (r.distanceValue === null || Math.abs(r.distanceValue - want) >= 1e-6);
  })));
check("ages match the independent Python recomputation against now_iso",
  Object.keys(EX.ages).every((sym) => {
    const r = v0.rows.find((x) => x.symbol === sym);
    const want = EX.ages[sym];
    if (want === null) return r.ageSeconds === null;
    return r.ageSeconds !== null && Math.abs(r.ageSeconds - want) < 0.51;
  }), JSON.stringify(EX.ages));
check("nulls stay unknown: no frozen plan, no sample yet and inspect-only carry named stamps — never 0/dash",
  (() => {
    const nf = v0.rows.find((r) => r.symbol === EX.noFrozen);
    const wt = v0.rows.find((r) => r.symbol === EX.waiting);
    const ins = v0.rows.find((r) => r.symbol === EX.inspect);
    return nf.stamp.word === "No frozen plan" && nf.hasFrozen === false && nf.ageSeconds === null &&
      wt.stamp.word === "No sample yet" && wt.ageSeconds === null &&
      ins.stamp.word === "Inspect only" && ins.inspectOnly === true;
  })());

/* ═══ 3 · sort by proximity / age (model) ════════════════════════════════════ */
const vp = api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR, sort: "proximity" });
check("sort proximity: fresh rows first by |distance|, then stale, gap, paused, other — matching the Python order",
  JSON.stringify(vp.rows.map((r) => r.symbol)) === JSON.stringify(EX.sort_proximity),
  JSON.stringify(vp.rows.map((r) => r.symbol)));
const va = api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR, sort: "age" });
check("sort age: fresh rows first by age, then stale, gap, paused, other — matching the Python order",
  JSON.stringify(va.rows.map((r) => r.symbol)) === JSON.stringify(EX.sort_age),
  JSON.stringify(va.rows.map((r) => r.symbol)));

/* ═══ 4 · pause per name (model + DOM) ═══════════════════════════════════════ */
check("pause: toggling a name sinks it to the paused rank and its age stops",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const pauseSym = EX.pause.sym;
    const on = m.api.togglePause(pauseSym);
    const v = m.api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const after = v.rows.map((r) => r.symbol);
    const row = v.rows.find((r) => r.symbol === pauseSym);
    const ok = on === true && JSON.stringify(after) === JSON.stringify(EX.pause.order_after_proximity) &&
      row.paused === true && row.stamp.word === "Paused" && row.stamp.cls === "paused";
    const off = m.api.togglePause(pauseSym);
    const back = m.api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR }).rows.map((r) => r.symbol);
    return ok && off === false && JSON.stringify(back) === JSON.stringify(EX.sort_proximity);
  })(), JSON.stringify(EX.pause.order_after_proximity));

check("pause (DOM): the Pause control flips the row to is-paused, re-sorts it, and Resume restores",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    const pauseSym = EX.pause.sym;
    m.api.setSort("proximity");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const before = rowOrder(host);
    const row = rowBySym(host, pauseSym);
    const btn = findAll(row, (n) => classHas(n, "wl-pausebtn"))[0];
    if (!btn) return false;
    btn.listeners.click();
    const after = rowOrder(host);
    const row2 = rowBySym(host, pauseSym);
    const ageTxt = findAll(row2, (n) => classHas(n, "wl-age"))[0].textContent;
    const pausedOk = classHas(row2, "is-paused") && ageTxt === "paused" &&
      JSON.stringify(after) === JSON.stringify(EX.pause.order_after_proximity) &&
      JSON.stringify(before) === JSON.stringify(EX.sort_proximity);
    const btn2 = findAll(row2, (n) => classHas(n, "wl-pausebtn"))[0];
    btn2.listeners.click();
    const back = rowOrder(host);
    return pausedOk && JSON.stringify(back) === JSON.stringify(EX.sort_proximity);
  })());

/* ═══ 5 · overflow: cap 20, explicit truncation, held positions protected ════ */
check("overflow model: 22 rows against the default cap of 20 -> 2 beyond cap, 4 auto names truncated, pins/positions exempt",
  v0.overflow && v0.overflow.cap === 20 && v0.overflow.rows === 22 && v0.overflow.beyondCap === 2 &&
  v0.overflow.pins === 1 && v0.overflow.positions === 1 &&
  v0.overflow.truncated && v0.overflow.truncated.count === 4 && v0.overflow.truncated.autoKept === 20,
  JSON.stringify(v0.overflow));
check("held-position protection: the truncation report NEVER names a pin or a recorded position",
  v0.overflow && v0.overflow.truncated.names.every((s) => s !== EX.pin && s !== EX.position),
  JSON.stringify(v0.overflow && v0.overflow.truncated.names));
check("held-position protection: the pin and the recorded position still render as rows beyond the cap",
  v0.rows.some((r) => r.symbol === EX.pin && r.kind === "pin") &&
  v0.rows.some((r) => r.symbol === EX.position && r.kind === "position"));
check("overflow (DOM): the truncation note names the dropped auto names and their unlock, and the beyond-cap note states the protection",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const notes = findAll(host, (n) => classHas(n, "wl-overflow"));
    const t = host.textContent;
    return notes.length === 2 &&
      /4 auto names sit beyond the 20-name cap and are not monitored:/.test(t) &&
      /AEQUS, AEROFLEX, AEROPLANE, AETHER/.test(t) &&
      /needs: a higher monitored cap \(config\) or a pin/.test(t) &&
      /22 rows shown — 2 beyond the 20-name default cap:/.test(t) &&
      /pinned and recorded-position names are never dropped by it\./.test(t);
  })());
check("watchlist header: '17 of 22 fresh' with the configurable cap stated as engineering default",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const t = host.textContent;
    return /17 of 22 fresh/.test(t) && /poll every 60 s · cap 20 \(default, configurable\)/.test(t) &&
      /engineering defaults, not validated/.test(t);
  })());

/* ═══ 6 · watchlist DOM: gauge rows, coverage, ages, unitless, sort toggle ═══ */
check("DOM: one gauge row per name in the Python sort order; gauge, stamp, coverage and age render per row",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.setSort("proximity");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    if (JSON.stringify(rowOrder(host)) !== JSON.stringify(EX.sort_proximity)) return false;
    const r = rowBySym(host, EX.pin);
    const gauge = findAll(r, (n) => classHas(n, "wl-rg"));
    const stamp = findAll(r, (n) => classHas(n, "obsf-st"));
    const cov = findAll(r, (n) => classHas(n, "wl-covcell"));
    const age = findAll(r, (n) => classHas(n, "wl-age"));
    return gauge.length === 1 && stamp.length === 1 && cov.length === 1 && age.length === 1 &&
      gauge[0].getAttribute("role") === "img" && /Proximity gauge: last recorded price/.test(gauge[0].getAttribute("aria-label") || "") &&
      stamp[0].textContent === "Below level" && /1 of 24 valid|of 24 valid/.test(cov[0].textContent);
  })());
check("DOM: sort toggle re-orders the rows (Age button pressed -> age order, Proximity restores)",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.setSort("proximity");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const btnAge = findAll(host, (n) => classHas(n, "wl-sortbtn") && n.textContent === "Age")[0];
    if (!btnAge) return false;
    btnAge.listeners.click();
    const ageOk = JSON.stringify(rowOrder(host)) === JSON.stringify(EX.sort_age) &&
      findAll(host, (n) => classHas(n, "wl-sortbtn") && n.textContent === "Age")[0].getAttribute("aria-pressed") === "true";
    const btnProx = findAll(host, (n) => classHas(n, "wl-sortbtn") && n.textContent === "Proximity")[0];
    btnProx.listeners.click();
    return ageOk && JSON.stringify(rowOrder(host)) === JSON.stringify(EX.sort_proximity);
  })());
check("DOM: a row with no ATR/ADR unit names the missing unit (never estimates a distance)",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const r = rowBySym(host, EX.unitless);
    return /distance unit unavailable — no ATR20 or ADR20 on this row; nothing is estimated/.test(r.textContent);
  })());
check("DOM: waiting/no-sample and no-frozen rows name their reason in the age cell",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const wt = rowBySym(host, EX.waiting);
    const nf = rowBySym(host, EX.noFrozen);
    return /no sample/.test(findAll(wt, (n) => classHas(n, "wl-age"))[0].textContent) &&
      /no sample/.test(findAll(nf, (n) => classHas(n, "wl-age"))[0].textContent);
  })());
check("DOM: the stale row is hatched (is-stale) and its age cell reads old",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const r = rowBySym(host, Object.keys(EX.states).find((s) => EX.states[s] === "stale"));
    return classHas(r, "is-stale") && findAll(r, (n) => classHas(n, "wl-age") && classHas(n, "old")).length === 1;
  })());
check("watchlist disabled (no store): OFF chip + the S-60 data-needed graphic with the named unlock",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    const v = m.api.renderWatchlist(host, { doc: null, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const t = host.textContent;
    return v.state === "disabled" && /OFF/.test(t) && /monitor disabled/.test(t) &&
      findAll(host, (n) => classHas(n, "sm-needed")).length === 1 &&
      /Admitted provider session/.test(t) && /needs: an admitted licensed source/.test(t) &&
      /NOT EVALUATED/.test(t) && /complete without the monitor/.test(t) &&
      host.getAttribute("data-watchlist-state") === "disabled";
  })());

/* ═══ 7 · the FEED cell: monitor status only; links to Health ════════════════ */
check("feed cell model: DELAYED chip + '17 of 22 fresh' — monitor status, never a global freshness claim",
  (() => {
    const m = feedCellModelOf(api, WATCH_SC.doc);
    return m.state === "active" && m.chip.word === "DELAYED" && m.status === "17 of 22 fresh";
  })());
function feedCellModelOf(a, doc) { return a.feedCellModel(doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR }); }
check("feed cell model (no store): OFF · 'monitor off'",
  (() => { const m = api.feedCellModel(null, { nowMs: NOW_WATCH }); return m.state === "off" && m.chip.word === "OFF" && m.status === "monitor off"; })());
let fcDetail = null;
check("feed cell (DOM): paints the chip + status and links to Health via SATMAPS_EXPLORE.go('health')",
  (() => {
    const ids = { "feed-cell": new El("span"), "datahealthwrap": new El("div") };
    ids["datahealthwrap"].style.display = "none";
    const m = loadModule({ matchMedia: () => ({ matches: false }), ids: ids });
    let went = null;
    m.window.SATMAPS_EXPLORE = { go: (s) => { went = s; } };
    const model = m.api.mountFeedCell();
    const host = ids["feed-cell"];
    const btn = host.children[0];
    const ok = model.state === "off" && host.getAttribute("data-feed-state") === "off" && !!btn &&
      /Monitor status: monitor off\. Opens Health\./.test(btn.getAttribute("aria-label") || "") &&
      /Feed/.test(btn.textContent) && /Health ›/.test(btn.textContent) &&
      /not a global freshness claim/.test(btn.title);
    btn.listeners.click();
    const ok2 = went === "health";
    const m2 = loadModule({ matchMedia: () => ({ matches: false }), ids: { "feed-cell": new El("span"), "datahealthwrap": new El("div") }, fixedNow: NOW_WATCH });
    m2.window.LIVE_SHORTLIST = WATCH_SC.doc;
    const model2 = m2.api.mountFeedCell();
    const host2 = m2.document.getElementById("feed-cell");
    const ok3 = model2.state === "active" && host2.getAttribute("data-feed-state") === "active" &&
      /17 of 22 fresh/.test(host2.children[0].textContent);
    fcDetail = JSON.stringify({ ok: ok, ok2: ok2, ok3: ok3, state: model.state, attr: host.getAttribute("data-feed-state"),
      aria: btn.getAttribute("aria-label"), text: btn.textContent, title: btn.title, went: went,
      m2state: model2.state, host2attr: host2.getAttribute("data-feed-state") });
    return ok && ok2 && ok3;
  })(), fcDetail);

/* ═══ 8 · Health: capabilities / rate limits / clocks / gaps / outbox ═══════ */
const HS = byId["health"];
const NOW_H = Date.parse(HS.now_iso);
const HE = HS.expect;
const hv = api.buildHealthView(HS.doc, { nowMs: NOW_H });
check("health: active with the DELAYED chip and the six watched names' doc session",
  hv.state === "active" && hv.chip.word === "DELAYED" && hv.session === "2026-10-02");
check("health capabilities: provider, transport, declared delay, admission — actual declared values only",
  HE.capabilities.slice(0, 4).every((want, i) => {
    const c = hv.capabilities[i];
    return c && c.k === want[0] && c.val === want[1];
  }), JSON.stringify(hv.capabilities.slice(0, 4)));
check("health capabilities: what IS provided (quotes, series identity) vs what is NOT (candles, depth) with unlocks",
  (() => {
    const c = hv.capabilities;
    const q = c.find((x) => x.k === "Quotes"); const si = c.find((x) => x.k === "Series identity");
    const ic = c.find((x) => x.k === "Intraday candles"); const of = c.find((x) => x.k === "Order-flow depth");
    return q && q.ok === true && si && si.ok === true &&
      ic && ic.ok === false && ic.val === "not provided" && ic.unlock === "needs: admitted intraday candles" &&
      of && of.ok === false && of.val === "not provided" && of.unlock === "needs: an admitted depth or order-flow source";
  })());
check("health rate limits: poll floor / backoff / cap / exchange-age budget — declared config, use NOT measured",
  hv.rateLimits.floor === 60 && hv.rateLimits.backoff === "exponential" && hv.rateLimits.cap === 900 &&
  hv.rateLimits.budget === 180 && hv.rateLimits.measured === false);
check("health last good sample: symbol + ₹ price + exchange clock from the document (no inference)",
  hv.lastGood && hv.lastGood.symbol === HE.lastGood.symbol && hv.lastGood.ltp === HE.lastGood.ltp &&
  hv.lastGood.clock === HE.lastGood.clock, JSON.stringify(hv.lastGood));
check("health clocks: exchange/received/cached + offsets (+20 s / +46 s) + age against the 180 s budget",
  hv.clocks && hv.clocks.exchangeClock === HE.clocks.exchange && hv.clocks.receivedClock === HE.clocks.received &&
  hv.clocks.cachedClock === HE.clocks.cached && hv.clocks.recvOff === 20 && hv.clocks.cacheOff === 46 &&
  Math.abs(hv.clocks.ageSeconds - HE.clocks.ageSeconds) < 0.51 && hv.clocks.stale === false &&
  hv.clocks.budgetSeconds === 180, JSON.stringify(hv.clocks && { e: hv.clocks.exchangeClock, r: hv.clocks.recvOff, age: hv.clocks.ageSeconds }));
check("health gaps: expected-slot arithmetic over the watched names (one gap named, no-sample named, longest gap with clocks)",
  hv.gaps.withSamples === 4 && hv.gaps.withGap.length === 1 &&
  hv.gaps.withGap[0].symbol === HE.gaps.withGap[0].symbol && hv.gaps.withGap[0].missing === 3 &&
  hv.gaps.withGap[0].total === 24 && hv.gaps.longest && hv.gaps.longest.count === 3 &&
  hv.gaps.longest.fromClock === "10:28" && hv.gaps.longest.toClock === "10:30" &&
  JSON.stringify(hv.gaps.noSample) === JSON.stringify(HE.gaps.noSample),
  JSON.stringify(hv.gaps));

/* ═══ 9 · the redacted outbox: dry-run / blocked / sent DISTINCT; sent needs a receipt ═══ */
check("outbox mapping matrix: dry-run / blocked / sent+receipt / sent-without-receipt / failed / timeout",
  (() => {
    const cases = [
      [{ state: "dry_run" }, "Dry-run", "no receipt — not sent"],
      [{ decision: "would-send" }, "Dry-run", "no receipt — not sent"],
      [{ state: "blocked", reason: "channel disabled" }, "Blocked", "not sent — channel disabled"],
      [{ state: "blocked" }, "Blocked", "not sent"],
      [{ state: "sent", receipt: "RCPT-1" }, "Sent", "receipt RCPT-1"],
      [{ state: "sent" }, "Unconfirmed", "no receipt recorded — not claimed as sent"],
      [{ state: "failed", reason: "provider 502" }, "Failed", "provider 502"],
      [{ state: "timeout", reason: "no ack" }, "Unconfirmed", "no receipt — no ack"],
      [{ state: "unconfirmed" }, "Unconfirmed", "no receipt — not claimed as sent"],
    ];
    return cases.every(([row, word, receipt]) => {
      const got = api.outboxStateOf(row);
      return got.word === word && got.receipt === receipt;
    });
  })());
check("health outbox: six rows mapped per the spec, destinations redacted, 'sent' only with its receipt",
  hv.outbox && hv.outbox.rows.length === 6 &&
  JSON.stringify(hv.outbox.rows.map((r) => [r.word, r.receipt])) === JSON.stringify(HE.outbox) &&
  hv.outbox.rows.every((r) => r.destinationShown === "••••••••" && r.destinationRecorded === true) &&
  hv.outboxState === "dry_run",
  JSON.stringify(hv.outbox && hv.outbox.rows));
check("health outbox (DOM): the table renders Event/State/Destination/Receipt; the raw destination never appears; Sent carries RCPT",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderHealth(host, { doc: HS.doc, nowMs: NOW_H });
    const t = host.textContent;
    const rawLeak = HE.redaction.some((d) => t.indexOf(d) >= 0);
    return /Alert outbox/.test(t) && /EVT-A03/.test(t) && /Sent/.test(t) &&
      /receipt RCPT-2026-10-02-0007/.test(t) && /Unconfirmed/.test(t) &&
      /no receipt recorded — not claimed as sent/.test(t) && /Dry-run/.test(t) && /Blocked/.test(t) &&
      /Failed/.test(t) && /••••••••/.test(t) && !rawLeak &&
      /Destinations are redacted\./.test(t);
  })());
check("health (DOM): capability, rate-limit, clocks, gaps and assistant cards all render with honest copy",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderHealth(host, { doc: HS.doc, nowMs: NOW_H });
    const t = host.textContent;
    return /Provider capability/.test(t) && /fixture-replay/.test(t) &&
      /Rate limits/.test(t) && /Rate-limit use: not measured/.test(t) &&
      /Last good sample: 360ONE/.test(t) && /Exchange/.test(t) && /Received/.test(t) && /Cached/.test(t) &&
      /Sampling gaps/.test(t) && /3PLAND/.test(t) && /3 of 24 slots missing/.test(t) &&
      /Longest gap: 3 samples at 3PLAND \(10:28 to 10:30\)/.test(t) &&
      /Assistant · off by default/.test(t) && /no model is admitted/.test(t) &&
      /Dry-run builds the message text only; blocked names its reason; Sent appears only with a receipt\./.test(t);
  })());
check("health error scenario: the explicit source error is listed (code + retry), chip flips to the error class",
  (() => {
    const sc = byId["health-error"];
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const v = m.api.buildHealthView(sc.doc, { nowMs: NOW_H });
    const host = new El("div");
    m.api.renderHealth(host, { doc: sc.doc, nowMs: NOW_H });
    const err = v.capabilities.find((c) => c.k === "Last source error");
    return v.chip.kind === "err" && err && err.val === "ERR_RATE_LIMITED · retry in 40 s" && err.ok === false &&
      /ERR_RATE_LIMITED/.test(host.textContent);
  })());
check("health disabled (no store): OFF chip + S-60 graphic + assistant card — complete off mode",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    const v = m.api.renderHealth(host, { doc: null, nowMs: NOW_H });
    const t = host.textContent;
    return v.state === "disabled" && /OFF/.test(t) && /monitor disabled/.test(t) &&
      findAll(host, (n) => classHas(n, "sm-needed")).length === 1 &&
      /No source is admitted; the monitor and delivery ship off by default/.test(t) &&
      /NOT EVALUATED/.test(t) && /Assistant · off by default/.test(t) &&
      /nothing here enables them\./.test(t);
  })());

/* ═══ 10 · copy rules + conservation + reduced motion ═══════════════════════ */
check("copy: watchlist + health carry no LIVE claim, no internal IDs/schema tokens, no undefined/NaN",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const h2 = new El("div");
    m.api.renderHealth(h2, { doc: HS.doc, nowMs: NOW_H });
    const bad = [];
    const scan = (t, tag) => {
      if (/\bLIVE\b/.test(t) || /is live|live data|live feed/i.test(t)) bad.push(tag + ":LIVE");
      if (/DEC-\d|schema|satmaps\.live_shortlist|atrp20|\badr20\b|exchange_ts|identity_status/.test(t)) bad.push(tag + ":internal");
      if (/\bundefined\b|\bNaN\b|\[object/.test(t)) bad.push(tag + ":undefined/NaN");
    };
    scan(host.textContent, "watchlist");
    scan(h2.textContent, "health");
    return bad.length === 0;
  })());
check("copy: the watchlist never claims P&L, fills or exit language (only the explicit 'a watch is not a position' footer)",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const t = host.textContent;
    const stripped = t.replace(/A watch is not a position: no P&L, no fills, no exit language\./g, "");
    return /A watch is not a position: no P&L, no fills, no exit language\./.test(t) &&
      !/P&L|fills|exit|buy|sell|target price/i.test(stripped);
  })());
check("plan conservation: neither the watchlist nor the health view mutates the store document",
  (() => {
    const before = JSON.stringify(WATCH_SC.doc);
    const beforeH = JSON.stringify(HS.doc);
    const m = loadModule({ matchMedia: () => ({ matches: false }) });
    m.api.buildWatchlistView(WATCH_SC.doc, { nowMs: NOW_WATCH, rowFor: ROW_FOR });
    m.api.renderWatchlist(new El("div"), { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    m.api.buildHealthView(HS.doc, { nowMs: NOW_H });
    m.api.renderHealth(new El("div"), { doc: HS.doc, nowMs: NOW_H });
    return JSON.stringify(WATCH_SC.doc) === before && JSON.stringify(HS.doc) === beforeH;
  })());
check("reduced motion: the rendered watchlist and health sections stamp data-reduced-motion=reduce under the media query",
  (() => {
    const m = loadModule({ matchMedia: () => ({ matches: true }) });
    const host = new El("div");
    m.api.renderWatchlist(host, { doc: WATCH_SC.doc, nowMs: NOW_WATCH, rowFor: ROW_FOR });
    const h2 = new El("div");
    m.api.renderHealth(h2, { doc: HS.doc, nowMs: NOW_H });
    return host.children[0].getAttribute("data-reduced-motion") === "reduce" &&
      h2.children[0].getAttribute("data-reduced-motion") === "reduce";
  })());

process.stdout.write("\nRECEIPT: " + passed + " passed, " + failed + " failed\n");
if (failed) { process.stdout.write("FAILURES:\n - " + fails.join("\n - ") + "\n"); process.exitCode = 1; }
