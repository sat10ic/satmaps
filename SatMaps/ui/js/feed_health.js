/* S-64 — SatMaps Watchlist (bounded shortlist gauge rows), masthead FEED cell and
 * Health live-inputs view.
 * Source: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §1.2; previews/newsprint_live_llm.html
 * (artboards 24b/24c); runbook design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md §S-64.
 *
 * REUSES, never forks:
 *   - the existing observation store window.LIVE_SHORTLIST (satmaps.live_shortlist.v1:
 *     the S-30 adapter / S-31 states / S-32 analytics pipeline) — no new feed, no
 *     network, no timers, no polling;
 *   - the S-63 model layer window.SatMapsObsFacet (readStore / buildView / validObs /
 *     unitDistance / clockModel / slotModel / fmtAge) for every per-name state, gauge
 *     geometry, slot/clock arithmetic — the SAME functions the drawer facet uses;
 *   - the S-60 shared "Data needed" graphic (window.SATMapsNeeded) for the off states.
 *
 * Three surfaces:
 *   1. Watchlist (Explore › Watchlist): gauge rows for the BOUNDED shortlist, sorted
 *      by proximity or age, pause per name; the default cap is 20 and applies to
 *      auto-included names only — pins and recorded positions are never silently
 *      truncated, and every overflow is stated with its reason and unlock;
 *   2. the masthead FEED cell: provider chip + monitor status ONLY (never a global
 *      freshness claim) — it links to Health;
 *   3. Health (live-inputs section of the Data health screen): actual provider
 *      capabilities, the three clocks, sampling gaps, rate-limit configuration (use
 *      is never invented), the last good sample and the redacted alert outbox —
 *      dry-run / blocked / sent are DISTINCT and "sent" is only claimed with a receipt.
 *
 * Honesty rules (binding): observation words only (a watch is not a position: no P&L,
 * no fills, no exit language); unknown stays unknown (named reason + unlock, never
 * 0/dash/blank); missing rate-limit use is "not measured", never a fabricated count;
 * destinations are never rendered, only redacted; no animation anywhere (reduced
 * motion satisfied by construction; the rendered sections carry data-reduced-motion).
 */
"use strict";
(function () {
  var VERSION = "s64-1.0";
  var DEFAULT_CAP = 20;          // the configurable default; pins/positions are exempt
  var SCALE_LO = -3.5;           // row gauge scale, ATR units from the frozen trigger
  var SCALE_HI = 1.5;
  var COV_CAP = 30;              // coverage cells rendered per row (full counts in title)

  /* In-memory view state (per page load; no storage writes). */
  var WATCH = { sort: "proximity", paused: {} };

  /* ── tiny DOM helpers (appendChild-based; no innerHTML for data) ─────────── */
  function fh(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function add(parent) {
    for (var i = 1; i < arguments.length; i++) {
      if (arguments[i] != null) parent.appendChild(arguments[i]);
    }
    return parent;
  }
  function setTitle(n, t) { if (t) n.title = t; return n; }
  function attr(n, k, v) { if (n && n.setAttribute) n.setAttribute(k, String(v)); return n; }
  function reducedMotionAttr(n) {
    if (typeof window.matchMedia === "function") {
      try { attr(n, "data-reduced-motion", window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "reduce" : "no-preference"); } catch (_) {}
    }
    return n;
  }

  /* ── value helpers ───────────────────────────────────────────────────────── */
  function isObj(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }
  function fin(v) { return typeof v === "number" && isFinite(v); }
  function posNum(v) { var n = typeof v === "string" && v !== "" ? Number(v) : v; return (fin(n) && n > 0) ? n : null; }
  function strList(v) {
    if (!Array.isArray(v)) return [];
    var out = [];
    for (var i = 0; i < v.length; i++) {
      if (typeof v[i] === "string" && v[i]) out.push(v[i]);
    }
    return out;
  }
  function rupees(v) {
    if (!fin(v)) return null;
    return "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function signed1(v) { var r = Math.abs(v).toFixed(1); return (v < 0 ? "−" : (v > 0 ? "+" : "")) + r; }
  /* short age for the compact rows (the drawer's long form comes from SatMapsObsFacet) */
  function ageShort(sec) {
    if (sec == null || !isFinite(sec) || sec < 0) return null;
    if (sec < 90) return Math.floor(sec) + "s";
    if (sec < 5400) return Math.round(sec / 60) + "m";
    if (sec < 172800) return Math.round(sec / 3600) + "h";
    return Math.round(sec / 86400) + "d";
  }
  function pad2(n) { return String(n).length < 2 ? "0" + String(n) : String(n); }

  function OF() { return window.SatMapsObsFacet || null; }

  /* ── the store's monitored block (the bounded shortlist's own name list) ─── */
  function readMonitored(doc) {
    var m = isObj(doc) && isObj(doc.monitored) ? doc.monitored : null;
    var out = { present: false, pins: [], positions: [], auto: [], truncated: null };
    if (!m) return out;
    out.present = true;
    out.pins = strList(m.pins);
    out.positions = strList(m.positions);
    out.auto = strList(m.auto);
    var tr = isObj(m.truncated_report) ? m.truncated_report : null;
    if (tr) {
      out.truncated = {
        autoKept: posNum(tr.auto_kept) != null ? Math.floor(Number(tr.auto_kept)) : null,
        names: strList(tr.truncated),
      };
    }
    return out;
  }

  function frozenRec(st, sym) {
    var f = st.doc && Array.isArray(st.doc.frozen) ? st.doc.frozen : [];
    for (var i = 0; i < f.length; i++) {
      if (isObj(f[i]) && f[i].symbol === sym) return f[i];
    }
    return null;
  }

  /* ── one watchlist row (pure model; the renderer and the fixtures share it) ─ */
  var WATCH_CLS = { below: 1, above: 1, brk: 1, inv: 1 };
  function rowClass(r) {
    if (r.paused) return "paused";
    if (r.stamp.cls === "stale") return "stale";
    if (r.stamp.cls === "gap") return "gap";
    if (WATCH_CLS[r.stamp.cls]) return "fresh";
    return "other";
  }
  function rankOf(r) {
    var c = rowClass(r);
    return c === "fresh" ? 0 : c === "stale" ? 1 : c === "gap" ? 2 : c === "paused" ? 3 : 4;
  }

  function stampForRow(v, ctx) {
    if (ctx.paused) return { word: "Paused", cls: "paused", title: ctx.pauseTitle };
    if (!ctx.hasFrozen) return { word: "No frozen plan", cls: "none", title: ctx.noFrozenTitle };
    if (ctx.inspectOnly) return { word: "Inspect only", cls: "none", title: ctx.inspectTitle };
    var map = {
      "fresh": ["Below level", "below"],
      "first-above": ["First seen above", "above"],
      "break": ["Observed break", "brk"],
      "invalidation": ["Below invalidation", "inv"],
      "stale": ["Stale", "stale"],
      "gap": ["Gap in samples", "gap"],
      "waiting": ["No sample yet", "none"],
      "error": ["Source error", "err"],
      "closed": ["Market closed", "closed"],
      "replay": ["Replay", "replay"],
      "missing-identity": ["Identity not verified", "none"],
    };
    var hit = map[v.state] || ["Unavailable", "none"];
    return { word: hit[0], cls: hit[1], title: ctx.stateTitle };
  }

  function buildRow(st, sym, kind, nowMs, rowFor, pausedMap) {
    var OFapi = OF();
    var eodRow = rowFor ? rowFor(sym) : null;
    var fz = frozenRec(st, sym);
    var lv = {
      pivot: fz ? posNum(fz.trigger) : null,
      stop: fz ? posNum(fz.invalidation) : null,
      px: eodRow ? posNum(eodRow.px) : null,
    };
    var v = OFapi ? OFapi.buildView(st.doc, sym, { nowMs: nowMs, row: eodRow, lv: lv }) : null;
    var paused = pausedMap[sym] === true;
    var trigger = v && v.plan ? v.plan.trigger : null;
    var inspectOnly = !!(fz && fz.inspect_only === true);
    var hasFrozen = !!fz;
    var ltp = v && v.gauge ? v.gauge.ltp : null;
    var unit = v && v.gauge ? v.gauge.unit : null;
    if (trigger !== null && (!unit || !unit.unit) && OFapi) {
      unit = OFapi.unitDistance(trigger, trigger, eodRow, lv);   // zones without a sample
    }
    var distanceValue = (v && v.gauge && v.gauge.unit && v.gauge.unit.value != null && ltp != null)
      ? v.gauge.unit.value : null;
    var ageSeconds = v && v.clocks && v.clocks.ageSeconds != null ? v.clocks.ageSeconds : null;
    var stale = !!(v && v.clocks && v.clocks.stale === true);
    var r = {
      symbol: sym,
      series: fz && typeof fz.series === "string" ? fz.series : null,
      kind: kind,
      setup: null,
      state: v ? v.state : "disabled",
      paused: paused,
      stale: stale,
      trigger: trigger,
      stop: fz ? posNum(fz.invalidation) : null,
      ltp: ltp,
      unit: unit && unit.unit ? { word: unit.unit, atrRupees: unit.atrRupees, adrRupees: unit.adrRupees, basis: unit.basis } : null,
      distanceValue: distanceValue,
      ageSeconds: ageSeconds,
      inspectOnly: inspectOnly,
      hasFrozen: hasFrozen,
      hollow: !!(v && v.classify && v.classify.firstAboveIndex === 0 && v.classify.witnessedIndex == null),
      slots: v && v.slots ? {
        total: v.slots.total, filled: v.slots.filled, missing: v.slots.missing,
        cells: v.slots.cells, longest: v.slots.longest,
      } : null,
      ribbonUnavailable: v && v.ribbon ? v.ribbon.unavailableReason : null,
    };
    r.stamp = stampForRow(v || { state: "disabled" }, {
      paused: paused,
      hasFrozen: hasFrozen,
      inspectOnly: inspectOnly,
      pauseTitle: "Paused in this view. The monitor's polling list is set in its own config; this page does not change it.",
      noFrozenTitle: "The monitor has no frozen plan record for this name — no levels to compare against.",
      inspectTitle: "Inspect only: " + (fz && fz.inspect_only_reason ? String(fz.inspect_only_reason) : "the frozen record carries no usable level") + ". No distance is computed.",
      stateTitle: stateTitleFor(r),
    });
    return r;
  }

  function stateTitleFor(r) {
    var parts = [];
    if (r.ltp != null) {
      parts.push("Last recorded price " + (rupees(r.ltp) || "recorded") +
        (r.trigger != null ? " against the frozen trigger " + rupees(r.trigger) : ""));
    } else {
      parts.push("No valid recorded price in this document yet");
    }
    if (r.distanceValue != null && r.unit) {
      parts.push("Distance " + signed1(r.distanceValue) + " " + r.unit.word + " · basis: " + r.unit.basis);
    } else if (r.trigger != null) {
      parts.push("Distance not shown: this row publishes no ATR20 or ADR20 unit — needs: a row ATR or ADR unit; nothing is estimated");
    }
    if (r.ageSeconds != null) parts.push("Age " + ageShort(r.ageSeconds) + " at the exchange clock");
    if (r.stale) parts.push("Over the exchange-age budget — shown hatched, never as current");
    parts.push("Observation only; a watch is not a position");
    return parts.join(" · ");
  }

  /* ── deterministic sort: fresh rows first; then the chosen key; then symbol ─ */
  function sortRows(rows, mode) {
    var copy = rows.slice();
    var m = mode === "age" ? "age" : "proximity";
    copy.sort(function (a, b) {
      var ra = rankOf(a), rb = rankOf(b);
      if (ra !== rb) return ra - rb;
      var ka = m === "age"
        ? (a.ageSeconds == null ? Infinity : a.ageSeconds)
        : (a.distanceValue == null ? Infinity : Math.abs(a.distanceValue));
      var kb = m === "age"
        ? (b.ageSeconds == null ? Infinity : b.ageSeconds)
        : (b.distanceValue == null ? Infinity : Math.abs(b.distanceValue));
      if (ka !== kb) return ka - kb;
      return a.symbol < b.symbol ? -1 : (a.symbol > b.symbol ? 1 : 0);
    });
    return copy;
  }

  function countRows(rows) {
    var c = { total: rows.length, fresh: 0, stale: 0, gap: 0, paused: 0, other: 0 };
    for (var i = 0; i < rows.length; i++) c[rowClass(rows[i])]++;
    return c;
  }

  function overflowModel(mon, rowCount, cap) {
    return {
      cap: cap,
      rows: rowCount,
      beyondCap: Math.max(0, rowCount - cap),
      pins: mon.pins.length,
      positions: mon.positions.length,
      truncated: mon.truncated ? {
        count: mon.truncated.names.length,
        names: mon.truncated.names,
        autoKept: mon.truncated.autoKept,
      } : null,
      listPresent: mon.present,
    };
  }

  /* ── the full watchlist view model (pure; used by the renderer + fixtures) ─ */
  function buildWatchlistView(doc, opts) {
    var o = opts || {};
    var OFapi = OF();
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var cap = (typeof o.cap === "number" && isFinite(o.cap) && o.cap >= 0) ? o.cap : DEFAULT_CAP;
    var sort = o.sort === "age" ? "age" : "proximity";
    var pausedMap = isObj(o.paused) ? o.paused : WATCH.paused;
    var rowFor = typeof o.rowFor === "function" ? o.rowFor : function () { return null; };
    var st = OFapi ? OFapi.readStore(doc) : { doc: null, source: null, poll_floor_seconds: 60, age_budget_seconds: null };
    var v = {
      version: VERSION, state: "disabled", chip: { word: "OFF", detail: "monitor disabled", kind: "off" },
      cap: cap, sort: sort, counts: null, rows: [], overflow: null,
      poll: null, session: null, generatedAt: st.generated_at || null, notes: [],
    };
    if (!st.doc || !st.source || !OFapi) return v;
    v.chip = OFapi.buildView(st.doc, null, { nowMs: nowMs }).chip;
    v.poll = { floor: st.poll_floor_seconds, budget: st.age_budget_seconds };
    v.session = st.session;
    var mon = readMonitored(st.doc);
    var names = [];
    var seen = {};
    function push(list, kind) {
      for (var i = 0; i < list.length; i++) {
        var s = list[i];
        if (seen[s]) continue;                    // first occurrence wins; duplicates never double-row
        seen[s] = true;
        names.push({ sym: s, kind: kind });
      }
    }
    push(mon.pins, "pin");
    push(mon.positions, "position");
    push(mon.auto, "auto");
    if (!mon.present && st.doc && Array.isArray(st.doc.frozen)) {
      /* the document carries frozen records but no name list: show its own records,
         and say so — never invent a monitored list */
      for (var i = 0; i < st.doc.frozen.length; i++) {
        var f = st.doc.frozen[i];
        if (isObj(f) && typeof f.symbol === "string" && !seen[f.symbol]) {
          seen[f.symbol] = true;
          names.push({ sym: f.symbol, kind: "auto" });
        }
      }
      v.notes.push("The document carries no monitored name list; rows show its frozen records.");
    }
    for (var k = 0; k < names.length; k++) {
      var row = buildRow(st, names[k].sym, names[k].kind, nowMs, rowFor, pausedMap);
      row.setup = setupOf(rowFor(names[k].sym));
      v.rows.push(row);
    }
    v.counts = countRows(v.rows);
    v.overflow = overflowModel(mon, v.rows.length, cap);
    v.rows = sortRows(v.rows, sort);
    v.state = "active";
    return v;
  }

  function setupOf(eodRow) {
    if (!isObj(eodRow)) return null;
    var tag = null;
    if (Array.isArray(eodRow.setups) && eodRow.setups.length) tag = eodRow.setups[0];
    else if (typeof eodRow.planFamily === "string" && eodRow.planFamily) tag = eodRow.planFamily;
    if (!tag) return null;
    var word = String(tag);
    if (typeof window.displaySetupTag === "function") {
      try { word = window.displaySetupTag(tag); } catch (_) {}
    } else {
      word = word.replace(/_/g, " ").toLowerCase();
    }
    return word;
  }

  /* ── the FEED cell model (monitor status only — never a global freshness claim) */
  function feedCellModel(doc, opts) {
    var o = opts || {};
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var st = OF() ? OF().readStore(doc) : { doc: null, source: null };
    if (!st.doc || !st.source) {
      return { state: "off", chip: { word: "OFF", detail: "monitor off", kind: "off" }, status: "monitor off" };
    }
    var v = buildWatchlistView(doc, { nowMs: nowMs, sort: WATCH.sort, paused: WATCH.paused, rowFor: o.rowFor });
    var c = v.counts;
    var status = c.total === 0 ? "no names watched"
      : c.fresh === 0 ? "no fresh rows"
        : c.fresh + " of " + c.total + " fresh";
    return { state: "active", chip: v.chip, status: status };
  }

  /* ── the redacted outbox lane: dry-run / blocked / sent are DISTINCT; a "sent"
   *    claim requires an actual receipt ────────────────────────────────────── */
  function outboxStateOf(row) {
    var s = String(row.state || row.decision || "").toLowerCase();
    var reason = typeof row.reason === "string" && row.reason ? row.reason : null;
    var receipt = typeof row.receipt === "string" && row.receipt ? row.receipt : null;
    if (/dry|would.?send/.test(s)) {
      return { word: "Dry-run", cls: "na", receipt: "no receipt — not sent" };
    }
    if (/block|held|disabled|no.?credential|not.?owner/.test(s)) {
      return { word: "Blocked", cls: "blocked", receipt: reason ? "not sent — " + reason : "not sent" };
    }
    if (/sent/.test(s)) {
      return receipt
        ? { word: "Sent", cls: "sent", receipt: "receipt " + receipt }
        : { word: "Unconfirmed", cls: "unconf", receipt: "no receipt recorded — not claimed as sent" };
    }
    if (/fail|error/.test(s)) {
      return { word: "Failed", cls: "err", receipt: reason || "no receipt" };
    }
    if (/unconf|timeout/.test(s)) {
      return { word: "Unconfirmed", cls: "unconf", receipt: reason ? "no receipt — " + reason : "no receipt — not claimed as sent" };
    }
    return { word: "Recorded", cls: "none", receipt: "state not recognised — not claimed as sent" };
  }
  function outboxRows(doc) {
    var obx = isObj(doc) && isObj(doc.outbox) ? doc.outbox : null;
    if (!obx || !Array.isArray(obx.rows)) return null;
    var rows = [];
    for (var i = 0; i < obx.rows.length; i++) {
      var r = obx.rows[i];
      if (!isObj(r)) continue;
      var mapped = outboxStateOf(r);
      rows.push({
        eventId: typeof r.event_id === "string" && r.event_id ? r.event_id : null,
        word: mapped.word, cls: mapped.cls, receipt: mapped.receipt,
        destinationShown: "••••••••",           // the raw destination is NEVER rendered
        destinationRecorded: typeof r.destination === "string" && r.destination ? true : false,
      });
    }
    return { state: typeof obx.state === "string" ? obx.state : null, rows: rows };
  }

  /* ── Health view model ───────────────────────────────────────────────────── */
  function buildHealthView(doc, opts) {
    var o = opts || {};
    var OFapi = OF();
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var st = OFapi ? OFapi.readStore(doc) : { doc: null, source: null, poll_floor_seconds: 60 };
    var v = { version: VERSION, state: "disabled", chip: null, capabilities: [], rateLimits: null,
              lastGood: null, clocks: null, gaps: null, outbox: null, outboxState: null, session: null };
    if (!st.doc || !st.source || !OFapi) {
      v.chip = { word: "OFF", detail: "monitor disabled", kind: "off" };
      return v;
    }
    v.chip = OFapi.buildView(st.doc, null, { nowMs: nowMs }).chip;
    v.session = st.session;
    var transport = st.transport === "replay" ? "replay — a recorded file, not today's market"
      : (st.transport || "not declared");
    var delay = st.delay_seconds != null ? Math.round(st.delay_seconds / 60) + " min" : "not declared";
    var admission = st.admissibility === "licensed" ? "licensed"
      : "research only — not admitted for operational alerts";
    v.capabilities = [
      { k: "Provider", val: st.provider || "not named" },
      { k: "Transport", val: transport },
      { k: "Declared delay", val: delay },
      { k: "Admission", val: admission },
      { k: "Quotes", val: "delayed last traded price with the exchange timestamp", ok: true },
      { k: "Series identity", val: "exact symbol + series match; unverified quotes are rejected", ok: true },
      { k: "Intraday candles", val: "not provided", ok: false, unlock: "needs: admitted intraday candles" },
      { k: "Order-flow depth", val: "not provided", ok: false, unlock: "needs: an admitted depth or order-flow source" },
    ];
    if (st.error && st.error.code) {
      v.capabilities.push({
        k: "Last source error", val: String(st.error.code) +
          (fin(st.error.retry_in_seconds) ? " · retry in " + st.error.retry_in_seconds + " s" : ""),
        ok: false,
      });
    }
    v.rateLimits = {
      floor: st.poll_floor_seconds,
      backoff: (st.poll && typeof st.poll.backoff === "string") ? st.poll.backoff : null,
      cap: (st.poll && fin(st.poll.cap_seconds)) ? st.poll.cap_seconds : null,
      budget: st.age_budget_seconds,
      measured: false,      // the poller runs outside the page; use is never invented
    };
    /* last good sample across the document + the three clocks (S-63 model) */
    var all = OFapi.validObs(st, null, nowMs);
    if (all.length) {
      var last = all[all.length - 1];
      var ltp = posNum(last.o.ltp);
      v.lastGood = {
        symbol: typeof last.o.symbol === "string" ? last.o.symbol : null,
        ltp: ltp,
        clock: (function () {
          var m = /T(\d{2}:\d{2})/.exec(typeof last.o.exchange_ts === "string" ? last.o.exchange_ts : "");
          return m ? m[1] : null;
        })(),
      };
      v.clocks = OFapi.clockModel(st, last, nowMs);
    }
    /* sampling gaps across the watchlist names (the same slot model as the facet) */
    var mon = readMonitored(st.doc);
    var names = [];
    var seen = {};
    [mon.pins, mon.positions, mon.auto].forEach(function (list) {
      list.forEach(function (s) { if (!seen[s]) { seen[s] = true; names.push(s); } });
    });
    if (!mon.present && Array.isArray(st.doc.frozen)) {
      st.doc.frozen.forEach(function (f) {
        if (isObj(f) && typeof f.symbol === "string" && !seen[f.symbol]) { seen[f.symbol] = true; names.push(f.symbol); }
      });
    }
    var g = { withSamples: 0, withGap: [], noSample: [], longest: null };
    for (var i = 0; i < names.length; i++) {
      var sym = names[i];
      var list = OFapi.validObs(st, sym, nowMs);
      if (!list.length) { g.noSample.push(sym); continue; }
      g.withSamples++;
      var slots = OFapi.slotModel(st, list, { nowMs: nowMs, sessionOpen: st.session_status === "open" });
      if (slots.missing > 0) {
        g.withGap.push({ symbol: sym, missing: slots.missing, total: slots.total, longest: slots.longest });
        if (slots.longest && (!g.longest || slots.longest.count > g.longest.count)) {
          g.longest = { symbol: sym, count: slots.longest.count, fromClock: slots.longest.fromClock, toClock: slots.longest.toClock };
        }
      }
    }
    v.gaps = g;
    v.outbox = outboxRows(st.doc);
    v.outboxState = st.outbox && typeof st.outbox.state === "string" ? st.outbox.state : null;
    v.state = "active";
    return v;
  }

  /* ── DOM: chip (reuses the obsf-chip family) ─────────────────────────────── */
  function chipNode(chip) {
    var n = fh("span", "obsf-chip is-" + (chip.kind || "delayed"));
    add(n, fh("i", null, chip.word), fh("span", null, chip.detail));
    return n;
  }
  function neededNode(spec) {
    if (window.SATMapsNeeded && typeof window.SATMapsNeeded.dataNeeded === "function") {
      try {
        var n = window.SATMapsNeeded.dataNeeded(spec);
        if (n) return n;
      } catch (_) {}
    }
    var fallback = fh("div", "fh-ghost");
    var first = spec && spec.inputs && spec.inputs.length ? spec.inputs[0] : null;
    fallback.textContent = (spec && spec.title ? spec.title + ": " : "") +
      (first ? first.why + " — needs: " + first.unlock : "No requirement list is available for this panel.");
    return fallback;
  }

  /* ── DOM: the compact row gauge (same zone construction as the S-63 gauge,
   *    scaled to ATR units from the frozen trigger: −3.5 … +1.5) ───────────── */
  function scalePct(atr) {
    var x = (atr - SCALE_LO) / (SCALE_HI - SCALE_LO) * 100;
    return Math.max(0, Math.min(100, x));
  }
  function rowGaugeNode(r) {
    var wrap = fh("div", "wl-rg" + (r.stale ? " is-stale" : "") + (r.paused ? " is-paused" : "") + (r.stamp.cls === "gap" ? " is-gap" : ""));
    var label = r.ltp != null
      ? "Proximity gauge: last recorded price " + (rupees(r.ltp) || "recorded") +
        (r.trigger != null ? " against the frozen trigger " + rupees(r.trigger) : "") + ", on a −3.5 to +1.5 ATR scale"
      : "Proximity gauge: no recorded price yet" +
        (r.trigger != null ? "; the frozen trigger is " + rupees(r.trigger) : "") + ", on a −3.5 to +1.5 ATR scale";
    attr(wrap, "role", "img");
    attr(wrap, "aria-label", label);
    var unitRupees = null;
    if (r.unit) unitRupees = r.unit.word === "ATR" ? r.unit.atrRupees : r.unit.adrRupees;
    if (!(unitRupees > 0) || r.trigger == null) {
      add(wrap, fh("div", "wl-rg-nounit", "distance unit unavailable — no ATR20 or ADR20 on this row; nothing is estimated"));
      return wrap;
    }
    var ps = r.stop != null ? scalePct((r.stop - r.trigger) / unitRupees) : scalePct(0);
    var pt = scalePct(0);
    var pm = r.distanceValue != null ? scalePct(r.distanceValue) : null;
    var trk = fh("div", "trk");
    var zr = fh("i", "z z-r"), zn = fh("i", "z z-n"), zb = fh("i", "z z-b");
    zr.style.width = Math.max(0, Math.min(ps, 100)).toFixed(2) + "%";
    zn.style.width = Math.max(0, Math.min(pt - ps, 100 - ps)).toFixed(2) + "%";
    zb.style.width = Math.max(0, 100 - pt).toFixed(2) + "%";
    add(trk, zr, zn, zb);
    add(wrap, trk);
    var tS = fh("i", "tick"); tS.style.left = ps.toFixed(2) + "%"; add(wrap, tS);
    var tT = fh("i", "tick"); tT.style.left = pt.toFixed(2) + "%"; add(wrap, tT);
    if (pm != null) {
      var mk = fh("i", "mk" + (r.hollow ? " is-hollow" : ""));
      mk.style.left = pm.toFixed(2) + "%";
      add(wrap, mk);
    }
    return wrap;
  }

  function covNode(r) {
    var wrap = fh("span", "wl-covcell");
    if (r.paused) {
      var cellsP = r.slots && r.slots.cells.length ? r.slots.cells : [];
      var stripP = fh("div", "obsf-cov is-mini");
      if (!cellsP.length) {
        stripP.appendChild(fh("i", "n"));
      } else {
        for (var q = 0; q < Math.min(cellsP.length, COV_CAP); q++) {
          var cp = fh("i", "n");
          cp.title = "paused — polling is not recorded in this view";
          stripP.appendChild(cp);
        }
      }
      add(wrap, stripP);
      return wrap;
    }
    if (!r.slots || !r.slots.cells.length) {
      add(wrap, fh("span", "wl-none", "no sampled window yet"));
      return wrap;
    }
    var strip = fh("div", "obsf-cov is-mini");
    var cells = r.slots.cells;
    var shown = Math.min(cells.length, COV_CAP);
    for (var i = 0; i < shown; i++) {
      var cell = cells[i];
      var node = fh("i", cell.kind === "missing" ? "m" : (cell.kind === "notyet" ? "n" : ""));
      node.title = cell.kind === "valid" ? "valid sample" + (cell.clock ? " at " + cell.clock : "")
        : (cell.kind === "missing" ? "missing, stale or rejected sample" : "not yet sampled");
      strip.appendChild(node);
    }
    if (cells.length > shown) {
      var more = fh("i", "n");
      more.title = (cells.length - shown) + " more poll slots — full strip in the stock drawer";
      strip.appendChild(more);
    }
    add(wrap, strip);
    var counts = r.slots.filled + " of " + r.slots.total + " valid";
    var sub = fh("span", "wl-cov-n", counts);
    setTitle(wrap, "Coverage: " + counts +
      (r.slots.longest ? " · longest gap " + r.slots.longest.count + " samples (" + r.slots.longest.fromClock + " to " + r.slots.longest.toClock + ")" : " · no gap in the sampled window"));
    add(wrap, sub);
    return wrap;
  }

  function ageNode(r) {
    if (r.paused) {
      return setTitle(fh("span", "wl-age none", "paused"),
        "Paused in this view; the row keeps no age until it is resumed.");
    }
    if (r.ageSeconds == null) {
      return setTitle(fh("span", "wl-age none", "no sample"),
        r.hasFrozen ? "No valid recorded price for this name yet." : "No frozen plan record and no recorded price for this name.");
    }
    var txt = ageShort(r.ageSeconds);
    var node = fh("span", "wl-age" + (r.stale ? " old" : ""), txt);
    var full = typeof OF() === "object" && OF() && typeof OF().fmtAge === "function" ? OF().fmtAge(r.ageSeconds) : txt;
    return setTitle(node, "Age now " + full +
      (r.stale ? " — over the exchange-age budget (configurable; not a market-data guarantee)"
        : " — within the exchange-age budget (configurable; not a market-data guarantee)"));
  }

  function stampNode(stamp) {
    return setTitle(fh("span", "obsf-st wl-st-" + stamp.cls, stamp.word), stamp.title);
  }

  /* ── DOM: watchlist row ──────────────────────────────────────────────────── */
  function kindTag(kind) {
    if (kind === "position") return "recorded position";
    if (kind === "pin") return "pinned";
    return null;
  }
  function rowNode(r, index, repaint) {
    var cls = rowClass(r);
    var row = fh("div", "wl-row is-" + cls + (r.paused ? " is-paused" : ""));
    attr(row, "data-wl-sym", r.symbol);
    attr(row, "data-wl-state", r.paused ? "paused" : r.state);
    attr(row, "data-wl-kind", r.kind);
    add(row, fh("span", "wl-no", pad2(index + 1)));
    var sy = fh("span", "wl-sy");
    var small = [];
    if (r.setup) small.push(r.setup);
    var tag = kindTag(r.kind);
    if (tag) small.push(tag);
    if (r.inspectOnly) small.push("inspect only");
    add(sy, fh("b", null, r.symbol), fh("small", null, small.length ? small.join(" · ") : "setup not published on this row"));
    add(row, sy);
    add(row, rowGaugeNode(r));
    add(row, stampNode(r.stamp));
    add(row, covNode(r));
    add(row, ageNode(r));
    var act = fh("span", "wl-act");
    var btn = fh("button", "wl-pausebtn" + (r.paused ? " is-on" : ""), r.paused ? "Resume" : "Pause");
    btn.type = "button";
    setTitle(btn, r.paused
      ? "Resume this name in the view."
      : "Pause this name in the view: its age stops and it sinks. The monitor's polling list is set in its own config; this page does not change it.");
    btn.addEventListener("click", function () {
      togglePause(r.symbol);
      if (typeof repaint === "function") repaint();
    });
    add(act, btn);
    add(row, act);
    return row;
  }

  function axisNode() {
    var ax = fh("div", "wl-axis");
    [[-3, "−3"], [-2, "−2"], [-1, "−1"], [0, "0 = TRIGGER"], [1, "+1"]].forEach(function (pair) {
      var s = fh("span", null, pair[1]);
      s.style.left = scalePct(pair[0]).toFixed(2) + "%";
      ax.appendChild(s);
    });
    return ax;
  }

  /* ── DOM: the Watchlist screen ───────────────────────────────────────────── */
  function renderWatchlistDisabled(root) {
    var flag = fh("div", "wl-flag");
    add(flag, fh("span", "wl-title", "Watchlist"), chipNode({ word: "OFF", detail: "monitor disabled", kind: "off" }));
    add(root, flag);
    add(root, fh("div", "wl-sub", "The bounded shortlist monitor — one gauge row per watched name."));
    add(root, neededNode({
      title: "Shortlist monitor",
      inputs: [{
        name: "Admitted provider session", state: "missing",
        why: "No source is admitted; the monitor is off by default",
        unlock: "an admitted licensed source",
      }],
      ghost: "table",
      footer: "NOT EVALUATED",
      note: "No observation is recorded. The end-of-day tool is complete without the monitor.",
    }));
  }

  function renderWatchlistActive(root, v) {
    var flag = fh("div", "wl-flag");
    add(flag, fh("span", "wl-title", "Watchlist"), chipNode(v.chip));
    add(root, flag);
    var head = fh("div", "wl-head");
    var big = fh("span", "wl-count");
    var fresh = v.counts.fresh;
    add(big, fh("b", null, fresh === 0 ? (v.counts.total === 0 ? "no names watched" : "no fresh rows") : fresh + " of " + v.counts.total + " fresh"));
    add(big, fh("small", null, "poll every " + v.poll.floor + " s · cap " + v.cap + " (default, configurable) · engineering defaults, not validated"));
    add(head, big);
    var sortg = fh("div", "wl-sortgroup");
    add(sortg, fh("span", "wl-k", "Sort"));
    [["proximity", "Proximity"], ["age", "Age"]].forEach(function (pair) {
      var b = fh("button", "wl-sortbtn" + (v.sort === pair[0] ? " is-selected" : ""), pair[1]);
      b.type = "button";
      attr(b, "aria-pressed", v.sort === pair[0] ? "true" : "false");
      setTitle(b, pair[0] === "proximity"
        ? "Sort by distance to the frozen trigger, closest first."
        : "Sort by the age of the last valid recorded price, freshest first.");
      b.addEventListener("click", function () {
        WATCH.sort = pair[0];
        if (typeof root.__repaint === "function") root.__repaint();
      });
      add(sortg, b);
    });
    add(head, sortg);
    add(root, head);

    /* explicit overflow handling — never a silent truncation */
    var ov = v.overflow;
    if (ov && ov.truncated && ov.truncated.count > 0) {
      var shownNames = ov.truncated.names.slice(0, 8);
      var moreCount = ov.truncated.names.length - shownNames.length;
      var note = fh("div", "wl-overflow");
      add(note, fh("b", null, ov.truncated.count + (ov.truncated.count === 1 ? " auto name sits" : " auto names sit") + " beyond the " + v.cap + "-name cap and " + (ov.truncated.count === 1 ? "is" : "are") + " not monitored: "),
        fh("span", null, shownNames.join(", ") + (moreCount > 0 ? " and " + moreCount + " more" : "")),
        fh("span", "sm-needed-unlock", "needs: a higher monitored cap (config) or a pin"));
      add(root, note);
    }
    if (ov && ov.beyondCap > 0) {
      var note2 = fh("div", "wl-overflow");
      add(note2, fh("b", null, ov.rows + " rows shown — " + ov.beyondCap + " beyond the " + v.cap + "-name default cap: "),
        fh("span", null, "pinned and recorded-position names are never dropped by it."));
      add(root, note2);
    }
    if (ov && !ov.listPresent) {
      add(root, fh("div", "wl-overflow", "The document carries no monitored name list or truncation report; rows show its frozen records only."));
    }

    var cols = fh("div", "wl-cols");
    [["#"], ["Symbol · setup"], ["Distance to frozen trigger"], ["State"], ["Coverage"], ["Age"], ["Watch"]].forEach(function (c) {
      cols.appendChild(fh("span", null, c[0]));
    });
    add(root, cols);
    for (var i = 0; i < v.rows.length; i++) {
      add(root, rowNode(v.rows[i], i, root.__repaint));
    }
    add(root, axisNode());
    add(root, fh("div", "wl-foot",
      "Sorted by distance to the frozen trigger, fresh rows first. Stale, gap and paused rows sink and keep their last state."));
    add(root, fh("div", "wl-foot",
      "Row gauge scale: −3.5 to +1.5 ATR from the frozen trigger (the row's own ATR when published; ADR is used only when no ATR exists and is labelled ADR)."));
    add(root, fh("div", "wl-foot",
      "Pause marks a name paused in this view and stops its age; the monitor's polling list is set in its own config — this page does not change it. A watch is not a position: no P&L, no fills, no exit language."));
  }

  function renderWatchlist(host, opts) {
    var o = opts || {};
    if (!host) return null;
    var doc = (o.doc !== undefined) ? o.doc : window.LIVE_SHORTLIST;
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var rowFor = o.rowFor || defaultRowFor;
    var v = buildWatchlistView(doc, {
      nowMs: nowMs, sort: o.sort || WATCH.sort, paused: o.paused || WATCH.paused,
      cap: o.cap, rowFor: rowFor,
    });
    host.innerHTML = "";
    host.hidden = false;
    attr(host, "data-watchlist-state", v.state);
    var root = fh("section", "wl");
    attr(root, "data-watchlist-state", v.state);
    reducedMotionAttr(root);
    root.__repaint = function () {
      renderWatchlist(host, { doc: doc, nowMs: nowMs, rowFor: rowFor, cap: o.cap });
    };
    if (v.state === "disabled") renderWatchlistDisabled(root);
    else renderWatchlistActive(root, v);
    host.appendChild(root);
    return v;
  }

  function defaultRowFor(sym) {
    try {
      var d = window.DATA;
      if (!d || !d.rows || !Array.isArray(d.rows.cols)) return null;
      var cols = d.rows.cols, idx = cols.indexOf("s");
      if (idx < 0) return null;
      var data = d.rows.data || [];
      for (var i = 0; i < data.length; i++) {
        if (data[i][idx] === sym) {
          var obj = {};
          for (var k = 0; k < cols.length; k++) obj[cols[k]] = data[i][k];
          return obj;
        }
      }
    } catch (_) {}
    return null;
  }

  /* ── DOM: Health live-inputs section ─────────────────────────────────────── */
  function kvTable(rows) {
    var t = fh("table", "fh-kv");
    rows.forEach(function (r) {
      var tr = fh("tr");
      var td1 = fh("td", null, r.k); tr.appendChild(td1);
      var td2 = fh("td", r.ok === true ? "ok" : (r.ok === false ? "no" : null));
      td2.appendChild(fh("span", null, r.val));
      if (r.unlock) td2.appendChild(fh("span", "sm-needed-unlock", r.unlock));
      tr.appendChild(td2);
      t.appendChild(tr);
    });
    return t;
  }
  function healthCard(title, extra) {
    var card = fh("div", "fh-card");
    var h = fh("div", "fh-card-h");
    add(h, fh("span", null, title));
    if (extra) h.appendChild(extra);
    add(card, h);
    return card;
  }
  function clocksNode(c) {
    var wrap = fh("div", "fh-clocks");
    var bar = fh("div", "obsf-bar");
    var i1 = fh("i", "s-ink"), i2 = fh("i", "s-warn"), i3 = fh("i", "s-down");
    i1.style.width = c.bar.ink.toFixed(2) + "%";
    i2.style.width = c.bar.warn.toFixed(2) + "%";
    i3.style.width = c.bar.down.toFixed(2) + "%";
    add(bar, i1, i2, i3);
    if (c.bar.budgetPct != null) {
      var bud = fh("span", "bud");
      bud.style.left = c.bar.budgetPct.toFixed(2) + "%";
      setTitle(bud, "the " + c.budgetSeconds + " s exchange-age budget (configurable, not a market-data guarantee)");
      bar.appendChild(bud);
    }
    wrap.appendChild(bar);
    var bl = fh("div", "obsf-bl");
    add(bl, fh("span", null, "0 s"),
      fh("span", "bu", c.budgetSeconds != null ? c.budgetSeconds + " s budget" : "budget not configured"),
      fh("span", null, c.scale + " s"));
    wrap.appendChild(bl);
    var lg = fh("div", "obsf-lg");
    var ex = fh("span"); add(ex, fh("i", "sh d"), fh("b", null, "Exchange "), fh("span", null, c.exchangeClock || "not recorded"));
    var rcTxt = c.receivedRecorded ? c.receivedClock + (c.recvOff != null ? " (+" + Math.round(c.recvOff) + " s)" : "") : "not recorded";
    var rc = fh("span"); add(rc, fh("i", "sh c"), fh("b", null, "Received "), fh("span", null, rcTxt));
    var ccTxt = c.cachedRecorded ? c.cachedClock + (c.cacheOff != null ? " (+" + Math.round(c.cacheOff) + " s)" : "") : "not recorded";
    var cc = fh("span"); add(cc, fh("i", "sh"), fh("b", null, "Cached "), fh("span", null, ccTxt));
    add(lg, ex, rc, cc);
    wrap.appendChild(lg);
    var ageLine = fh("div", "obsf-lg");
    var ageSpan = fh("span");
    var OFapi = OF();
    add(ageSpan, fh("b", null, "Age now "),
      fh("span", null, c.ageSeconds != null && OFapi ? OFapi.fmtAge(c.ageSeconds) : "age unavailable"),
      fh("em", null, c.ageSeconds == null ? "" :
        (c.stale === true ? "over the " + c.budgetSeconds + " s default budget"
          : (c.budgetSeconds != null ? "within the " + c.budgetSeconds + " s default budget" : "budget not configured"))));
    add(ageLine, ageSpan);
    wrap.appendChild(ageLine);
    return wrap;
  }
  function outboxTable(outbox) {
    var t = fh("table", "fh-ob");
    var thead = fh("thead"), tr = fh("tr");
    ["Event", "State", "Destination", "Receipt"].forEach(function (h) { tr.appendChild(fh("th", null, h)); });
    thead.appendChild(tr); t.appendChild(thead);
    var tb = fh("tbody");
    outbox.rows.forEach(function (r) {
      var row = fh("tr");
      row.appendChild(fh("td", null, r.eventId || "event id not recorded"));
      var st = fh("td");
      st.appendChild(fh("span", "obsf-st wl-st-" + r.cls, r.word));
      row.appendChild(st);
      var dest = fh("td", "red", r.destinationShown);
      setTitle(dest, "Destination redacted — this page never receives it.");
      row.appendChild(dest);
      row.appendChild(fh("td", "mu", r.receipt));
      tb.appendChild(row);
    });
    t.appendChild(tb);
    return t;
  }
  function healthDisabled(root, v) {
    var flag = fh("div", "wl-flag");
    add(flag, fh("span", "wl-title", "Live inputs"), chipNode(v.chip));
    add(root, flag);
    add(root, neededNode({
      title: "Live source admission",
      inputs: [{
        name: "Admitted provider session", state: "missing",
        why: "No source is admitted; the monitor and delivery ship off by default",
        unlock: "an admitted licensed source",
      }],
      footer: "NOT EVALUATED",
      note: "Clocks, sampling gaps, rate-limit use and the outbox appear here when a source is admitted. The end-of-day tool is complete without them.",
    }));
    add(root, assistantCard());
  }
  function assistantCard() {
    var card = healthCard("Assistant · off by default");
    var body = fh("div", "fh-pad");
    var kv = fh("table", "fh-kv");
    [["State", "off — no model is admitted; no request can run"],
     ["Tokens today", "not tracked — the assistant has not run"],
     ["Spend today", "no spend recorded — the assistant has not run"],
     ["Last failure", "not applicable — the assistant has not run"]].forEach(function (r) {
      var tr = fh("tr"); tr.appendChild(fh("td", null, r[0])); tr.appendChild(fh("td", null, r[1])); kv.appendChild(tr);
    });
    add(body, kv, fh("div", "fh-cap", "Spend controls and the model gate are separate later work; nothing here enables them."));
    add(card, body);
    return card;
  }
  function healthActive(root, v, doc) {
    var flag = fh("div", "wl-flag");
    add(flag, fh("span", "wl-title", "Live inputs"), chipNode(v.chip));
    add(root, flag);
    var grid = fh("div", "fh-hgrid");

    var cap = healthCard("Provider capability");
    var capBody = fh("div", "fh-pad");
    add(capBody, kvTable(v.capabilities));
    add(capBody, fh("div", "fh-cap", "Capabilities are what the admitted source declares; a listed capability is not a guarantee."));
    add(cap, capBody);
    grid.appendChild(cap);

    var rl = healthCard("Rate limits");
    var rlBody = fh("div", "fh-pad");
    var rlRows = [
      ["Poll floor", v.rateLimits.floor + " s per name — polling never faster (configurable)"],
      ["Backoff", (v.rateLimits.backoff ? v.rateLimits.backoff + ", " : "") +
        (v.rateLimits.cap != null ? "cap " + v.rateLimits.cap + " s" : "cap not declared")],
      ["Exchange-age budget", v.rateLimits.budget != null ? v.rateLimits.budget + " s (configurable)" : "not configured"],
    ];
    add(rlBody, kvTable(rlRows.map(function (r) { return { k: r[0], val: r[1] }; })));
    var useLine = fh("div", "fh-note", "Rate-limit use: not measured — the poller runs outside this page; no call counts are inferred.");
    add(rlBody, useLine);
    add(rlBody, fh("div", "fh-cap", "These are the configured limits the monitor declares, not a service guarantee."));
    add(rl, rlBody);
    grid.appendChild(rl);

    var lg = healthCard("Last good sample · the three clocks");
    var lgBody = fh("div", "fh-pad");
    if (v.lastGood && v.clocks) {
      add(lgBody, fh("div", "fh-lastgood",
        "Last good sample: " + (v.lastGood.symbol || "symbol not recorded") + " · " +
        (rupees(v.lastGood.ltp) || "price not recorded") + " · exchange " + (v.lastGood.clock || "time not recorded")));
      add(lgBody, clocksNode(v.clocks));
      add(lgBody, fh("div", "fh-cap", "Generated time is separate from data time; the budget is configurable and is not a market-data guarantee."));
    } else {
      add(lgBody, fh("div", "fh-ghost", "No valid recorded sample in this document yet — nothing to clock."));
    }
    add(lg, lgBody);
    grid.appendChild(lg);

    var gp = healthCard("Sampling gaps");
    var gpBody = fh("div", "fh-pad");
    var g = v.gaps;
    if (g.withSamples === 0 && g.noSample.length === 0) {
      add(gpBody, fh("div", "fh-ghost", "No watched names in this document."));
    } else if (g.withSamples === 0) {
      add(gpBody, fh("div", "fh-ghost", "No sampled window yet for the " + g.noSample.length + " watched " + (g.noSample.length === 1 ? "name" : "names") + "."));
    } else {
      var line = fh("div", "fh-note",
        g.withSamples + " " + (g.withSamples === 1 ? "name has" : "names have") + " a sampled window · " +
        (g.withGap.length === 0 ? "no gap in the sampled windows" : g.withGap.length + " with a gap") +
        (g.noSample.length ? " · " + g.noSample.length + " with no sample yet" : ""));
      add(gpBody, line);
      if (g.longest) {
        add(gpBody, fh("div", "fh-note",
          "Longest gap: " + g.longest.count + " samples at " + g.longest.symbol +
          (g.longest.fromClock ? " (" + g.longest.fromClock + " to " + g.longest.toClock + ")" : "")));
      }
      if (g.withGap.length) {
        var tbl = fh("table", "fh-kv");
        g.withGap.slice(0, 8).forEach(function (row) {
          var tr = fh("tr");
          tr.appendChild(fh("td", null, row.symbol));
          tr.appendChild(fh("td", null, row.missing + " of " + row.total + " slots missing"));
          tbl.appendChild(tr);
        });
        add(gpBody, tbl);
      }
      add(gpBody, fh("div", "fh-cap", "Gaps are expected-slot arithmetic over recorded samples; a gap is never bridged."));
    }
    add(gp, gpBody);
    grid.appendChild(gp);

    var ob = healthCard("Alert outbox");
    var obBody = fh("div", "fh-pad");
    if (v.outbox && v.outbox.rows.length) {
      add(obBody, outboxTable(v.outbox));
      add(obBody, fh("div", "fh-cap", "Dry-run builds the message text only; blocked names its reason; Sent appears only with a receipt. Destinations are redacted."));
    } else {
      add(obBody, fh("div", "fh-ghost", "No outbox rows in this document. Delivery ships off by default — nothing is queued, nothing is sent."));
    }
    add(ob, obBody);
    grid.appendChild(ob);

    grid.appendChild(assistantCard());
    add(root, grid);
  }

  function renderHealth(host, opts) {
    var o = opts || {};
    if (!host) return null;
    var doc = (o.doc !== undefined) ? o.doc : window.LIVE_SHORTLIST;
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var v = buildHealthView(doc, { nowMs: nowMs });
    var prev = document.getElementById("fh-health-live");
    if (prev && prev.parentNode && typeof prev.parentNode.removeChild === "function") {
      prev.parentNode.removeChild(prev);
    }
    var root = fh("section", "fh-health");
    root.id = "fh-health-live";
    attr(root, "data-health-state", v.state);
    reducedMotionAttr(root);
    if (v.state === "disabled") healthDisabled(root, v);
    else healthActive(root, v, doc);
    host.appendChild(root);
    return v;
  }

  /* ── DOM: the masthead FEED cell ─────────────────────────────────────────── */
  function paintFeedCell(host) {
    if (!host) return null;
    var doc = window.LIVE_SHORTLIST || null;
    var m = feedCellModel(doc, { nowMs: Date.now() });
    host.innerHTML = "";
    host.hidden = false;
    attr(host, "data-feed-state", m.state);
    var btn = fh("button", "fh-feedbtn");
    btn.type = "button";
    attr(btn, "aria-label", "Monitor status: " + m.status + ". Opens Health.");
    setTitle(btn, "Monitor status only — not a global freshness claim. Opens Health.");
    var chip = chipNode(m.chip);
    /* The chip detail and the status line are the same words when the monitor is
       off ("monitor off" twice in one button). Render the detail only when it
       adds information the status line does not already carry. */
    if (m.chip && m.chip.detail && m.chip.detail === m.status) {
      var dup = chip.querySelector("span");
      if (dup && dup.parentNode) dup.parentNode.removeChild(dup);
    }
    add(btn, fh("span", "fh-t", "Feed"), chip, fh("span", "fh-feedstatus", m.status), fh("span", "fh-healthlink", "Health ›"));
    btn.addEventListener("click", function () {
      try {
        if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") {
          window.SATMAPS_EXPLORE.go("health");
          return;
        }
      } catch (_) {}
      var h = document.getElementById("datahealthwrap");
      if (h) h.style.display = "";
    });
    host.appendChild(btn);
    return m;
  }
  function mountFeedCell() {
    var host = document.getElementById("feed-cell");
    if (!host) {
      var actions = document.getElementById("satmaps-actions");
      if (!actions) return null;
      host = fh("span", "fh-feedcell");
      host.id = "feed-cell";
      actions.appendChild(host);
    }
    return paintFeedCell(host);
  }

  /* ── view-state controls (exported for the fixtures) ─────────────────────── */
  function setSort(mode) { WATCH.sort = mode === "age" ? "age" : "proximity"; return WATCH.sort; }
  function togglePause(sym) {
    if (typeof sym !== "string" || !sym) return null;
    if (WATCH.paused[sym]) delete WATCH.paused[sym];
    else WATCH.paused[sym] = true;
    return WATCH.paused[sym] === true;
  }
  function watchState() { return { sort: WATCH.sort, paused: Object.keys(WATCH.paused) }; }

  var API = {
    version: VERSION,
    DEFAULT_CAP: DEFAULT_CAP,
    buildWatchlistView: buildWatchlistView,
    sortRows: sortRows,
    countRows: countRows,
    feedCellModel: feedCellModel,
    buildHealthView: buildHealthView,
    outboxStateOf: outboxStateOf,
    renderWatchlist: renderWatchlist,
    renderHealth: renderHealth,
    paintFeedCell: paintFeedCell,
    mountFeedCell: mountFeedCell,
    setSort: setSort,
    togglePause: togglePause,
    watchState: watchState,
    ageShort: ageShort,
  };
  window.SatMapsFeedHealth = API;

  function boot() {
    try { mountFeedCell(); } catch (_) {}
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
