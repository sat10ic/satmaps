/* S-63 — SatMaps observation facet (stock drawer) + TODAY observation stamp.
 * Source: design/LIVE_AND_LLM_VISUAL_DESIGN_2026-10-04.md §1; guide §8 / screens 24a–24c;
 * runbook design/BUILD_GRAPH_LIVE_LLM_ANALYST_ADDENDUM_2026-10-04.md §S-63 (DEC-086).
 *
 * REUSES the existing observation store — window.LIVE_SHORTLIST, contract
 * `satmaps.live_shortlist.v1` (tools/live_shortlist adapter + S-31 deterministic states +
 * S-32 analytics). It is NOT a new feed: no network, no timers, no polling — a pure
 * renderer over the document the monitor already produces. When the document (or its
 * source block) is absent the facet renders the calm DISABLED state; the EOD plan above
 * it is complete without the monitor.
 *
 * Two surfaces:
 *   1. the drawer facet (#d-obs-facet, directly under the unchanged PLAN section):
 *      provider chip, proximity gauge, observed path with explicit gaps (first-seen-above
 *      ring vs witnessed crossing stamp), expected-slot coverage, state ribbon, the three
 *      clocks, deterministic event strip and the source/capability details;
 *   2. the TODAY plan-row stamp reader (stampFor): replaces the EOD distance stamp ONLY
 *      with a valid dated observation; the dated EOD stamp otherwise.
 *
 * Honesty rules (binding): unknown stays unknown (named reason + unlock, never 0/dash/blank);
 * ATR and ADR units are kept distinct (atrp20 is the row's ATR20 as % of close, adr20 is
 * ADR20) and never swapped; observation words only (no P&L, no exit, no inferred entry);
 * a watch is not a position; per-panel freshness only — NO global LIVE label anywhere.
 * No animation of any kind: positions are static, numbers never animate, reduced motion
 * is satisfied by construction (and the host carries data-reduced-motion when requested).
 */
"use strict";
(function () {
  var VERSION = "s63-1.0";
  var SERIES_OK = ["EQ", "BE", "BZ"];
  var NOT_YET_CAP = 12;               // max dotted "not yet sampled" cells rendered
  var STALE_GAP_DEFAULT = 300;        // S-31 provisional default (display mirror only)

  /* ── tiny DOM helpers (appendChild-based; no innerHTML for data) ─────────── */
  function ob(tag, cls, text) {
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
  var SVG_NS = "http://www.w3.org/2000/svg";
  function svgNode(tag, attrs, text) {
    var n = document.createElementNS ? document.createElementNS(SVG_NS, tag) : document.createElement(tag);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, String(attrs[k]));
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }

  /* ── value helpers ───────────────────────────────────────────────────────── */
  function isObj(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }
  function fin(v) { return typeof v === "number" && isFinite(v); }
  function posNum(v) { var n = typeof v === "string" && v !== "" ? Number(v) : v; return (fin(n) && n > 0) ? n : null; }
  function anyNum(v) { var n = typeof v === "string" && v !== "" ? Number(v) : v; return fin(n) ? n : null; }
  function parseMs(ts) {
    if (typeof ts !== "string") return null;
    if (!/T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(ts)) return null;   // timezone required; never shifted by assumption
    var ms = Date.parse(ts);
    return isFinite(ms) ? ms : null;
  }
  /* The exchange's OWN wall time as recorded in the timestamp string (never converted
     to the viewer's clock): "HH:MM" / "HH:MM:SS". */
  function clockOf(ts) { var m = /T(\d{2}:\d{2})/.exec(typeof ts === "string" ? ts : ""); return m ? m[1] : null; }
  function clockSecOf(ts) { var m = /T(\d{2}:\d{2}:\d{2})/.exec(typeof ts === "string" ? ts : ""); return m ? m[1] : clockOf(ts); }
  /* UTC offset carried by the first timestamp (minutes east of UTC). */
  function offsetMinutesOf(ts) {
    var m = /([+-])(\d{2}):(\d{2})$/.exec(typeof ts === "string" ? ts : "");
    if (m) return (m[1] === "-" ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3]));
    if (/Z$/i.test(typeof ts === "string" ? ts : "")) return 0;
    return null;
  }
  /* Render an epoch ms in the EXCHANGE wall clock (offset from the data itself). */
  function wallClock(ms, offsetMin) {
    if (!fin(ms) || offsetMin === null || offsetMin === undefined) return null;
    var d = new Date(ms + offsetMin * 60000);
    return String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0");
  }
  function rupees(v) {
    if (!fin(v)) return null;
    return "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function signed1(v) { var r = Math.abs(v).toFixed(1); return (v < 0 ? "−" : (v > 0 ? "+" : "")) + r; }
  function fmtAge(sec) {
    if (sec == null || !isFinite(sec) || sec < 0) return "age unavailable";
    if (sec < 90) return Math.floor(sec) + " s";
    if (sec < 5400) { var m = Math.floor(sec / 60), s = Math.round(sec - m * 60); return m + " min" + (s ? " " + String(s).padStart(2, "0") + " s" : ""); }
    if (sec < 172800) { var h = Math.floor(sec / 3600), mm = Math.round((sec - h * 3600) / 60); return h + " h" + (mm ? " " + String(mm).padStart(2, "0") + " m" : ""); }
    return Math.round(sec / 86400) + " d";
  }
  function fmtAgeShort(sec) {
    if (sec == null || !isFinite(sec) || sec < 0) return null;
    if (sec < 90) return Math.floor(sec) + "s";
    if (sec < 5400) return Math.round(sec / 60) + "m";
    if (sec < 172800) return Math.round(sec / 3600) + "h";
    return Math.round(sec / 86400) + "d";
  }

  /* ── store reader (window.LIVE_SHORTLIST, contract v1) ───────────────────── */
  function readStore(doc) {
    var d = isObj(doc) ? doc : null;
    var src = d && isObj(d.source) ? d.source : null;
    var poll = d && isObj(d.poll) ? d.poll : {};
    var floor = anyNum(poll.floor_seconds);
    if (floor === null || floor < 60) floor = 60;                 // polling floor is never faster than 60 s
    var budget = anyNum(poll.exchange_age_budget_seconds);
    return {
      doc: d, source: src, poll: poll,
      poll_floor_seconds: floor,
      age_budget_seconds: (budget !== null && budget > 0) ? budget : null,
      generated_at: d && typeof d.generated_at === "string" ? d.generated_at : null,
      session: src && typeof src.session === "string" && src.session ? src.session : null,
      provider: src && typeof src.provider === "string" && src.provider ? src.provider : null,
      transport: src && typeof src.transport === "string" ? src.transport : null,
      delay_seconds: src ? anyNum(src.delay_seconds) : null,
      admissibility: src && typeof src.admissibility === "string" ? src.admissibility : null,
      status: src && typeof src.status === "string" ? src.status : null,
      error: src && isObj(src.error) ? src.error : null,
      session_status: (src && typeof src.session_status === "string") ? src.session_status : null,
      outbox: d && isObj(d.outbox) ? d.outbox : null,
      analytics: d && isObj(d.analytics) ? d.analytics : null,
    };
  }

  /* Per-panel source/capability/delay class. NEVER a global freshness claim and never
     the word LIVE: OFF · OFFLINE · REPLAY · DELAYED (<provider> · <delay>) or the
     dashed DELAYED error chip. */
  function channelOf(st) {
    if (!st.doc || !st.source) return { word: "OFF", detail: "monitor disabled", kind: "off" };
    if (st.status === "error") {
      return { word: "DELAYED", detail: (st.provider || "provider not named") + " · error", kind: "err" };
    }
    if (st.status === "offline") return { word: "OFFLINE", detail: "last good sample kept", kind: "off" };
    if (st.transport === "replay") return { word: "REPLAY", detail: "recorded file", kind: "replay" };
    if (st.admissibility === "licensed" && st.provider && st.delay_seconds !== null) {
      return { word: "DELAYED", detail: st.provider + " · " + Math.round(st.delay_seconds / 60) + " min", kind: "delayed" };
    }
    var name = st.provider ? st.provider + " (not admitted)" : "provider not named";
    var delay = st.delay_seconds !== null ? " · " + Math.round(st.delay_seconds / 60) + " min" : " · delay not declared";
    return { word: "DELAYED", detail: name + delay, kind: "delayed" };
  }

  /* Valid dated observations for one symbol — the S-32 acceptance rules:
     available, validated identity, allowed series, store session match, parseable
     timezone-carrying exchange timestamp, not future-dated, positive price. */
  function validObs(st, symbol, nowMs) {
    var d = st.doc;
    if (!d || !Array.isArray(d.observations)) return [];
    var out = [];
    for (var i = 0; i < d.observations.length; i++) {
      var o = d.observations[i];
      if (!isObj(o) || o.available !== true || o.identity_status !== "validated") continue;
      if (typeof o.symbol !== "string" || !o.symbol || (symbol && o.symbol !== symbol)) continue;
      if (SERIES_OK.indexOf(o.series) < 0) continue;
      if (typeof o.session !== "string" || !o.session) continue;
      if (st.session && o.session !== st.session) continue;
      var ms = parseMs(o.exchange_ts);
      if (ms === null) continue;
      if (nowMs != null && ms > nowMs) continue;                  // future-dated: excluded, never shifted
      if (posNum(o.ltp) === null) continue;                       // no price -> not a sample
      out.push({ o: o, ms: ms });
    }
    out.sort(function (a, b) { return a.ms - b.ms; });
    var dedup = [];
    for (var j = 0; j < out.length; j++) {
      if (dedup.length && dedup[dedup.length - 1].ms === out[j].ms) continue;  // duplicate poll never advances
      dedup.push(out[j]);
    }
    return dedup;
  }

  function frozenFor(st, symbol) {
    var d = st.doc;
    if (!d || !Array.isArray(d.frozen)) return null;
    for (var i = 0; i < d.frozen.length; i++) {
      var f = d.frozen[i];
      if (isObj(f) && f.symbol === symbol) return f;
    }
    return null;
  }

  /* ── deterministic classification (display mirror of S-31 states.py) ─────── */
  /* Kinds mirrored: ABOVE_ON_FIRST_OBSERVATION, OBSERVED_ABOVE, OBSERVED_HOLD,
     OBSERVED_FAILED, OBSERVED_RECLAIM, INVALIDATION_BREACHED, STALE_GAP.
     The mirror is used for DISPLAY; the store's own events (analytics.events) remain
     the record. Fixture tests compare this mirror with states.evaluate() on the same
     streams. The display pairing rule is STRICTER than the chain rule: a witnessed
     crossing additionally requires no missing poll slot between the two samples
     ("pairing across the gap is broken, so no break can be witnessed over it"). */
  function classify(obsList, plan, thresholds) {
    var th = thresholds || {};
    var staleGap = anyNum(th.stale_gap_seconds); if (staleGap === null) staleGap = STALE_GAP_DEFAULT;
    var trigger = plan ? posNum(plan.trigger) : null;
    var invalidation = plan ? posNum(plan.invalidation) : null;
    var events = [];
    var state = "WATCHING";
    var aboveSamples = [], lastValidTs = null, belowSeen = false;
    var out = {
      events: events, finalState: "UNAVAILABLE",
      firstAboveIndex: null, witnessedIndex: null, failedIndex: null, reclaimIndex: null,
      breachIndex: null, holdIndex: null, staleGapIndexes: [],
      crossingBlockedByGap: false, trigger: trigger, invalidation: invalidation,
    };
    if (trigger === null) { out.finalState = "UNAVAILABLE"; return out; }
    for (var i = 0; i < obsList.length; i++) {
      var ms = obsList[i].ms, ltp = posNum(obsList[i].o.ltp);
      if (ltp === null) continue;
      if (lastValidTs !== null && (ms - lastValidTs) > staleGap * 1000) {
        events.push({ kind: "STALE_GAP", index: i, ts: obsList[i].o.exchange_ts });
        out.staleGapIndexes.push(i);
        state = "STALE"; aboveSamples = []; belowSeen = false;
      }
      lastValidTs = ms;
      if (invalidation !== null && ltp <= invalidation) {
        if (state !== "INVALIDATION_BREACHED") {
          events.push({ kind: "INVALIDATION_BREACHED", index: i, ts: obsList[i].o.exchange_ts, price: ltp });
          if (out.breachIndex === null) out.breachIndex = i;
        }
        state = "INVALIDATION_BREACHED";
        continue;
      }
      var above = ltp > trigger;
      if (state === "ABOVE_ON_FIRST_OBSERVATION" && !above) {
        belowSeen = true; aboveSamples = []; state = "WATCHING";
        continue;
      }
      if ((state === "WATCHING" || state === "NEAR_LEVEL" || state === "STALE") && above) {
        state = belowSeen ? "OBSERVED_ABOVE" : "ABOVE_ON_FIRST_OBSERVATION";
        events.push({ kind: state, index: i, ts: obsList[i].o.exchange_ts, price: ltp });
        if (state === "ABOVE_ON_FIRST_OBSERVATION" && out.firstAboveIndex === null) out.firstAboveIndex = i;
        if (state === "OBSERVED_ABOVE" && out.witnessedIndex === null) out.witnessedIndex = i;
        aboveSamples = [ms];
        continue;
      }
      if (state === "ABOVE_ON_FIRST_OBSERVATION" && above) {
        aboveSamples.push(ms);
        if (aboveSamples.length >= 2 && (aboveSamples[aboveSamples.length - 1] - aboveSamples[0]) >= 60000) {
          state = "OBSERVED_HOLD";
          events.push({ kind: "OBSERVED_HOLD", index: i, ts: obsList[i].o.exchange_ts });
          if (out.holdIndex === null) out.holdIndex = i;
        }
        continue;
      }
      if ((state === "OBSERVED_ABOVE" || state === "OBSERVED_HOLD" || state === "OBSERVED_RECLAIM") && above) {
        aboveSamples.push(ms);
        if (state !== "OBSERVED_HOLD" && aboveSamples.length >= 2 && (aboveSamples[aboveSamples.length - 1] - aboveSamples[0]) >= 60000) {
          state = "OBSERVED_HOLD";
          events.push({ kind: "OBSERVED_HOLD", index: i, ts: obsList[i].o.exchange_ts });
          if (out.holdIndex === null) out.holdIndex = i;
        }
        continue;
      }
      if ((state === "OBSERVED_ABOVE" || state === "OBSERVED_HOLD" || state === "OBSERVED_RECLAIM") && !above) {
        state = "OBSERVED_FAILED"; aboveSamples = []; belowSeen = true;
        events.push({ kind: "OBSERVED_FAILED", index: i, ts: obsList[i].o.exchange_ts, price: ltp });
        if (out.failedIndex === null) out.failedIndex = i;
        continue;
      }
      if (state === "OBSERVED_FAILED" && above) {
        state = "OBSERVED_RECLAIM"; aboveSamples = [ms]; belowSeen = true;
        events.push({ kind: "OBSERVED_RECLAIM", index: i, ts: obsList[i].o.exchange_ts, price: ltp });
        if (out.reclaimIndex === null) out.reclaimIndex = i;
        continue;
      }
      if ((state === "WATCHING" || state === "NEAR_LEVEL" || state === "STALE") && !above) {
        belowSeen = true;
        var near = Math.abs(ltp - trigger) / trigger * 100 <= 1.0;
        state = near ? "NEAR_LEVEL" : "WATCHING";
      }
    }
    out.finalState = state;
    return out;
  }

  /* The display pairing rule: a witnessed crossing needs adjacent poll slots. */
  function crossingPairOk(obsList, idx, floorSeconds) {
    if (idx === null || idx === undefined || idx <= 0) return false;
    var prev = obsList[idx - 1], cur = obsList[idx];
    var slots = Math.round((cur.ms - prev.ms) / (floorSeconds * 1000));
    return slots <= 1;
  }

  /* ── expected-slot coverage ──────────────────────────────────────────────── */
  function slotModel(st, obsList, opts) {
    var o = opts || {};
    var floorMs = st.poll_floor_seconds * 1000;
    var out = { cells: [], total: 0, filled: 0, missing: 0, notyet: 0, longest: null, firstClock: null, lastClock: null, offsetMin: null };
    if (!obsList.length) return out;
    var offsetMin = offsetMinutesOf(obsList[0].o.exchange_ts);
    out.offsetMin = offsetMin;
    var first = obsList[0].ms, last = obsList[obsList.length - 1].ms;
    out.firstClock = clockOf(obsList[0].o.exchange_ts);
    out.lastClock = clockOf(obsList[obsList.length - 1].o.exchange_ts);
    var total = Math.round((last - first) / floorMs) + 1;
    var k = 0;
    for (var i = 0; i < total; i++) {
      var start = first + i * floorMs, end = start + floorMs;
      var filledHere = false;
      while (k < obsList.length && obsList[k].ms < end) {
        if (obsList[k].ms >= start - 1) filledHere = true;
        k++;
      }
      out.cells.push({ kind: filledHere ? "valid" : "missing", ms: start, clock: wallClock(start, offsetMin) });
    }
    /* not yet sampled: only while the session is open and only between the last
       sample and now (capped) — never invented beyond the polling cap. */
    var nowMs = o.nowMs;
    if (o.sessionOpen === true && nowMs != null && nowMs > last + floorMs) {
      var extra = Math.floor((nowMs - last) / floorMs);
      if (extra > NOT_YET_CAP) extra = NOT_YET_CAP;
      for (var j = 1; j <= extra; j++) {
        out.cells.push({ kind: "notyet", ms: last + j * floorMs, clock: null });
      }
    }
    for (var c = 0; c < out.cells.length; c++) {
      if (out.cells[c].kind === "valid") out.filled++;
      else if (out.cells[c].kind === "missing") out.missing++;
      else out.notyet++;
    }
    /* the count line reads "N of M valid" over the SAMPLED window (not-yet cells are
       named separately, never counted as expected-and-valid) */
    out.total = out.filled + out.missing;
    /* longest run of consecutive missing cells */
    var best = null, runStart = -1;
    for (var d = 0; d <= out.cells.length; d++) {
      var isM = d < out.cells.length && out.cells[d].kind === "missing";
      if (isM && runStart < 0) runStart = d;
      if (!isM && runStart >= 0) {
        var len = d - runStart;
        if (!best || len > best.count) best = { count: len, fromMs: out.cells[runStart].ms, toMs: out.cells[d - 1].ms };
        runStart = -1;
      }
    }
    if (best) out.longest = { count: best.count, fromClock: wallClock(best.fromMs, offsetMin), toClock: wallClock(best.toMs, offsetMin) };
    return out;
  }

  /* ── the three clocks ────────────────────────────────────────────────────── */
  function clockModel(st, last, nowMs) {
    var exMs = last ? last.ms : null;
    var recMs = last ? parseMs(last.o.received_at) : null;
    var cacMs = last ? parseMs(last.o.cache_updated_at) : null;
    var age = (nowMs != null && exMs != null) ? (nowMs - exMs) / 1000 : null;
    var budget = st.age_budget_seconds;
    var scale = 270;                                   // display scale: 270 s (preview ruler)
    var bar = { ink: 0, warn: 0, down: 0, budgetPct: budget ? Math.min(100, (budget / scale) * 100) : null };
    if (age != null) {
      var a = Math.min(age, scale);
      bar.ink = (Math.min(a, 90) / scale) * 100;
      bar.warn = (Math.max(0, Math.min(a, 180) - 90) / scale) * 100;
      bar.down = (Math.max(0, a - 180) / scale) * 100;
    }
    return {
      exchangeClock: last ? clockSecOf(last.o.exchange_ts) : null,
      receivedClock: recMs !== null ? clockSecOf(last.o.received_at) : null,
      cachedClock: cacMs !== null ? clockSecOf(last.o.cache_updated_at) : null,
      receivedRecorded: recMs !== null,
      cachedRecorded: cacMs !== null,
      recvOff: (recMs !== null && exMs !== null) ? (recMs - exMs) / 1000 : null,
      cacheOff: (cacMs !== null && exMs !== null) ? (cacMs - exMs) / 1000 : null,
      ageSeconds: age,
      budgetSeconds: budget,
      stale: (budget != null && age != null) ? age > budget : null,
      bar: bar, scale: scale,
      generatedAt: st.generated_at,
    };
  }

  /* ── unit distance (ATR first, ADR fallback — never swapped) ─────────────── */
  function unitDistance(ltp, trigger, row, lv) {
    var r = isObj(row) ? row : {};
    var atrPct = posNum(r.atrp20);            // ATR20 as % of close (the row's own unit)
    var adrPct = posNum(r.adr20);             // ADR20 as % of price
    var base = posNum(r.px) || (isObj(lv) ? posNum(lv.px) : null) || ltp;
    var unit = null, pct = null, basis = null;
    if (atrPct !== null) { unit = "ATR"; pct = atrPct; basis = "the row's own ATR20 (ATR % of the EOD close)"; }
    else if (adrPct !== null) { unit = "ADR"; pct = adrPct; basis = "the row's own ADR20 (ADR % of price)"; }
    if (unit === null || pct === null || !(base > 0)) {
      return { value: null, unit: null, basis: null, atrRupees: null, adrRupees: null, base: null };
    }
    var unitRupees = pct / 100 * base;
    if (!(unitRupees > 0)) return { value: null, unit: null, basis: null, atrRupees: null, adrRupees: null, base: base };
    return {
      value: (ltp - trigger) / unitRupees,
      unit: unit, basis: basis,
      atrRupees: atrPct !== null ? atrPct / 100 * base : null,
      adrRupees: adrPct !== null ? adrPct / 100 * base : null,
      base: base,
    };
  }

  /* ── the full view model (pure; used by the renderer and the fixtures) ───── */
  function buildView(doc, symbol, opts) {
    var o = opts || {};
    var nowMs = o.nowMs != null ? o.nowMs : Date.now();
    var row = isObj(o.row) ? o.row : null;
    var lv = isObj(o.lv) ? o.lv : null;
    var st = readStore(doc);
    var v = {
      version: VERSION, symbol: symbol || null, state: "disabled", chip: channelOf(st),
      store: { provider: st.provider, transport: st.transport, delay_seconds: st.delay_seconds,
               admissibility: st.admissibility, session: st.session, session_status: st.session_status,
               poll_floor_seconds: st.poll_floor_seconds, age_budget_seconds: st.age_budget_seconds,
               generated_at: st.generated_at },
      sourceLine: null, plan: null, obs: [], classify: null, slots: null, ribbon: null,
      clocks: null, events: [], outbox: null, gauge: null, needed: null, notes: [],
    };
    if (!st.doc || !st.source) {
      v.state = "disabled";
      v.needed = {
        title: "Observation monitor",
        inputs: [{ name: "Admitted provider session", state: "missing",
                   why: "No source is admitted; the monitor is off by default",
                   unlock: "an admitted licensed source" }],
        footer: "NOT EVALUATED",
        note: "The end-of-day plan above is complete without the monitor.",
      };
      return v;
    }
    var planRec = symbol ? frozenFor(st, symbol) : null;
    var trigger = (lv && posNum(lv.pivot)) || (planRec ? posNum(planRec.trigger) : null);
    var invalidation = (lv && posNum(lv.stop)) || (planRec ? posNum(planRec.invalidation) : null);
    var target = lv ? posNum(lv.target) : null;
    v.plan = {
      trigger: trigger, stop: invalidation, target: target,
      from: (lv && posNum(lv.pivot)) ? "drawer plan" : (planRec ? "store frozen record" : null),
      sourceSession: planRec ? (typeof planRec.source_session === "string" ? planRec.source_session : null) : null,
      planVersion: planRec && planRec.plan_version != null ? String(planRec.plan_version) : null,
      series: planRec && typeof planRec.series === "string" ? planRec.series : null,
      inspectOnly: planRec ? planRec.inspect_only === true : null,
    };
    var rawList = validObs(st, symbol, nowMs);
    v.obs = rawList.map(function (x) {
      return { ts: x.o.exchange_ts, ms: x.ms, ltp: posNum(x.o.ltp), clock: clockSecOf(x.o.exchange_ts) };
    });
    var rawLast = rawList.length ? rawList[rawList.length - 1] : null;

    /* rejected observation present for the symbol? (missing series identity) */
    var rejected = null;
    if (st.doc && Array.isArray(st.doc.observations)) {
      for (var i = 0; i < st.doc.observations.length; i++) {
        var rw = st.doc.observations[i];
        if (!isObj(rw) || rw.symbol !== symbol || rw.available !== true) continue;
        if (rw.identity_status !== "validated" || SERIES_OK.indexOf(rw.series) < 0) { rejected = rw; break; }
      }
    }
    var sessionOpen = st.session_status === "open";

    /* state machine (12 designed states + the honest waiting state) */
    if (st.status === "error") v.state = "error";
    else if (st.transport === "replay") v.state = "replay";
    else if (st.session_status === "closed") v.state = "closed";
    else if (!v.obs.length && rejected) v.state = "missing-identity";
    else if (!v.obs.length) v.state = "waiting";
    else {
      v.classify = classify(rawList, { trigger: trigger, invalidation: invalidation });
      v.clocks = clockModel(st, rawLast, nowMs);
      var stale = v.clocks.stale === true;
      var crossingOk = v.classify.witnessedIndex != null && crossingPairOk(rawList, v.classify.witnessedIndex, st.poll_floor_seconds);
      if (v.classify.witnessedIndex != null && !crossingOk) v.classify.crossingBlockedByGap = true;
      v.slots = slotModel(st, rawList, { nowMs: nowMs, sessionOpen: sessionOpen });
      if (v.slots && v.slots.missing > 0) v.notes.push("Sampled slots are missing; pairing across a gap is broken, so no break can be witnessed over it.");
      if (stale) v.state = "stale";
      else if (v.slots && v.slots.missing > 0) v.state = "gap";
      else if (v.classify.breachIndex != null) v.state = "invalidation";
      else if (crossingOk) v.state = "break";
      else if (v.classify.firstAboveIndex != null) v.state = "first-above";
      else v.state = "fresh";
    }
    if (v.state === "error" || v.state === "replay" || v.state === "closed" || v.state === "missing-identity" || v.state === "waiting") {
      if (!v.classify && rawList.length) v.classify = classify(rawList, { trigger: trigger, invalidation: invalidation });
      if (rawList.length) {
        v.clocks = clockModel(st, rawLast, nowMs);
        v.slots = slotModel(st, rawList, { nowMs: nowMs, sessionOpen: false });
      }
    }

    /* gauge geometry: the track spans the frozen stop -> trigger window (plus the last
       recorded price when it sits outside); the target is drawn only when it falls on
       that track, otherwise it is named off-scale — never squeezed onto the axis. */
    if (trigger !== null && rawLast) {
      var ltp = posNum(rawLast.o.ltp);
      var lo = invalidation !== null && invalidation < trigger ? invalidation : trigger;
      var hi = trigger;
      if (ltp !== null) { lo = Math.min(lo, ltp); hi = Math.max(hi, ltp); }
      var pad = (hi - lo) * 0.08 || 1;
      lo -= pad; hi += pad;
      var pos = function (x) { return Math.max(0, Math.min(100, ((x - lo) / (hi - lo)) * 100)); };
      var unit = unitDistance(ltp !== null ? ltp : trigger, trigger, row, lv);
      var targetOnAxis = target !== null && target <= hi;
      v.gauge = {
        ltp: ltp, trigger: trigger, stop: invalidation, target: target,
        lo: lo, hi: hi, ltpPct: ltp !== null ? pos(ltp) : null,
        stopPct: invalidation !== null ? pos(invalidation) : null,
        triggerPct: pos(trigger),
        targetPct: targetOnAxis ? pos(target) : null,
        targetOffScale: target !== null && !targetOnAxis,
        unit: unit,
        band: unit.atrRupees !== null ? unit.atrRupees * 0.5 : trigger * 0.0025,
        bandNote: unit.atrRupees !== null ? "half the row's ATR" : "0.25% of the level",
      };
    }

    /* ribbon */
    v.ribbon = ribbonModel(v, rawList);
    /* events: the STORE's own events when present; the display mirror otherwise */
    v.events = storeEvents(st, symbol) || [];
    if (!v.events.length && v.classify) {
      v.events = v.classify.events.map(function (e) { return { kind: e.kind, ts: e.ts, id: null, mirror: true, index: e.index }; });
    }
    v.outbox = outboxModel(st);
    return v;
  }

  function storeEvents(st, symbol) {
    var a = st.analytics;
    if (!a || !Array.isArray(a.events)) return null;
    var out = [];
    for (var i = 0; i < a.events.length; i++) {
      var e = a.events[i];
      if (!isObj(e) || typeof e.kind !== "string") continue;
      if (e.symbol != null && e.symbol !== symbol) continue;
      out.push({ kind: e.kind, ts: typeof e.ts === "string" ? e.ts : null, id: typeof e.id === "string" ? e.id : null,
                 reason: typeof e.reason === "string" ? e.reason : null, samples: anyNum(e.samples), mirror: false });
    }
    return out;
  }

  function outboxModel(st) {
    var obx = st.outbox;
    if (!obx || !Array.isArray(obx.rows)) return null;
    return {
      state: typeof obx.state === "string" ? obx.state : null,
      rows: obx.rows.filter(isObj).map(function (r) {
        return {
          eventId: typeof r.event_id === "string" ? r.event_id : null,
          state: typeof r.state === "string" ? r.state : null,
          destination: typeof r.destination === "string" ? r.destination : null,
          receipt: typeof r.receipt === "string" ? r.receipt : null,
        };
      }),
    };
  }

  function ribbonModel(v, rawList) {
    var segs = ["Below level", "Above on first sample", "Observed break", "Below invalidation"];
    var cls = v.classify || {};
    var visited = [false, false, false, false];
    var trigger = v.plan ? v.plan.trigger : null;
    var invalidation = v.plan ? v.plan.stop : null;
    for (var i = 0; i < rawList.length; i++) {
      var ltp = posNum(rawList[i].o.ltp);
      if (ltp === null) continue;
      if (invalidation !== null && ltp <= invalidation) visited[3] = true;
      else if (trigger !== null && ltp <= trigger) visited[0] = true;
    }
    if (cls.firstAboveIndex != null) visited[1] = true;
    if (cls.witnessedIndex != null) visited[2] = true;
    if (cls.breachIndex != null) visited[3] = true;
    /* current = the lifecycle segment the sampled stream now sits in. A break is only
       "current" when a crossing was actually recorded; an above-on-first-sample stream
       that later holds stays on its own segment (never re-labelled as a break). */
    var finalState = cls.finalState;
    var crossed = cls.witnessedIndex != null || cls.reclaimIndex != null;
    var current = 0;
    if (finalState === "INVALIDATION_BREACHED") current = 3;
    else if (crossed && (finalState === "OBSERVED_ABOVE" || finalState === "OBSERVED_HOLD" || finalState === "OBSERVED_RECLAIM")) current = 2;
    else if (!crossed && (finalState === "ABOVE_ON_FIRST_OBSERVATION" || finalState === "OBSERVED_HOLD")) current = 1;
    if (visited[current] === false) visited[current] = true;
    var never = visited.map(function (x) { return !x; });
    return { segments: segs, current: current, visited: visited, never: never, unavailableReason: null };
  }

  /* ── DOM: the drawer facet ───────────────────────────────────────────────── */
  function chipNode(chip) {
    var n = ob("span", "obsf-chip is-" + (chip.kind || "delayed"));
    add(n, ob("i", null, chip.word), ob("span", null, chip.detail));
    return n;
  }
  function label(t) { return ob("span", "obsf-k", t); }
  function caption(t) { return ob("div", "obsf-cap", t); }
  function stamp(t, cls) { return ob("span", "obsf-st" + (cls ? " " + cls : ""), t); }
  function ribbonUnavailable(reason) {
    var wrap = ob("div", "obsf-ribwrap");
    add(wrap, ob("div", "obsf-rib-un", "State unavailable: " + reason));
    return wrap;
  }

  function gaugeNode(v) {
    var wrap = ob("div", "obsf-gauge" + (v.clocks && v.clocks.stale ? " is-stale" : ""));
    var g = v.gauge;
    if (!g || g.ltp === null) {
      add(wrap, ob("div", "obsf-ghost", "No recorded price to place on the gauge yet."));
      return wrap;
    }
    var trk = ob("div", "trk");
    var ps = g.stopPct != null ? g.stopPct : 0;
    var pt = g.triggerPct;
    add(trk, ob("i", "z z-r"), ob("i", "z z-n"), ob("i", "z z-b"));
    trk.children[0].style.width = ps.toFixed(2) + "%";
    trk.children[1].style.width = Math.max(0, pt - ps).toFixed(2) + "%";
    trk.children[2].style.width = Math.max(0, 100 - pt).toFixed(2) + "%";
    add(wrap, trk);
    var tickS = ob("i", "tick"); tickS.style.left = ps.toFixed(2) + "%"; add(wrap, tickS);
    var tickT = ob("i", "tick"); tickT.style.left = pt.toFixed(2) + "%"; add(wrap, tickT);
    /* edge-aware label alignment (the preview's own clamp): a label near the track edge
       leans inward instead of hanging over the section — no horizontal overflow. */
    var align = function (pc) {
      if (pc < 16) return "translateX(-" + (pc * 2.5).toFixed(1) + "%)";
      if (pc > 84) return "translateX(-" + (100 - (100 - pc) * 2.5).toFixed(1) + "%)";
      return "translateX(-50%)";
    };
    var unitWord = function (level, fallback) {
      if (g.unit.unit && g.unit.value !== null) {
        var unitRupees = g.unit.unit === "ATR" ? g.unit.atrRupees : g.unit.adrRupees;
        var d = (level - g.trigger) / unitRupees;
        return Math.abs(d) < 0.05 ? "0 " + g.unit.unit : signed1(d) + " " + g.unit.unit;
      }
      return fallback;
    };
    if (g.stop !== null) {
      var tls = ob("div", "tl"); tls.style.left = ps.toFixed(2) + "%"; tls.style.transform = align(ps);
      add(tls, ob("b", null, rupees(g.stop)), ob("small", null, "stop · " + unitWord(g.stop, "unit unavailable")));
      add(wrap, tls);
    }
    var tlt = ob("div", "tl"); tlt.style.left = pt.toFixed(2) + "%"; tlt.style.transform = align(pt);
    add(tlt, ob("b", null, rupees(g.trigger)), ob("small", null, "trigger · " + (g.unit.unit ? "0 " + g.unit.unit : "unit unavailable")));
    add(wrap, tlt);
    var hollow = v.classify && v.classify.firstAboveIndex === 0 && v.classify.witnessedIndex == null;
    var mk = ob("i", "mk" + (hollow ? " is-hollow" : ""));
    mk.style.left = g.ltpPct.toFixed(2) + "%";
    add(wrap, mk);
    var mkl = ob("div", "mk-l"); mkl.style.left = g.ltpPct.toFixed(2) + "%"; mkl.style.transform = align(g.ltpPct);
    var ageTxt = v.clocks && v.clocks.ageSeconds != null ? fmtAge(v.clocks.ageSeconds) + " old" : "age unavailable";
    add(mkl, ob("b", null, rupees(g.ltp)), ob("small", null, ageTxt));
    add(wrap, mkl);
    add(wrap, ob("div", "off", g.target !== null
      ? "▶ target " + rupees(g.target) + (g.targetOffScale ? " · off-scale" : "")
      : "No frozen target on this plan"));
    return wrap;
  }

  function pathNode(v, rawList) {
    var g = v.gauge;
    var wrap = ob("div", "obsf-pathwrap");
    if (!g || !rawList.length) {
      add(wrap, ob("div", "obsf-ghost", "No sampled path in this document."));
      return wrap;
    }
    var floorMs = v.store.poll_floor_seconds * 1000;
    var W = 660, top = 26, plotH = 120, H = top + plotH + 30;
    var n = rawList.length;
    var ymin = Math.min(g.lo, g.ltp, g.stop !== null ? g.stop : g.lo, g.trigger);
    var ymax = Math.max(g.hi, g.ltp, g.trigger);
    var y = function (p) { return top + (ymax - p) / (ymax - ymin) * plotH; };
    var cells = v.slots ? v.slots.cells : [];
    var offsetMin = v.slots ? v.slots.offsetMin : null;
    var slotToX = function (slotIdx) { return 8 + ((slotIdx + 0.5) / Math.max(1, cells.length)) * (W - 16); };
    var slotIndexForSample = function (ms) {
      if (!cells.length) return null;
      var k = Math.round((ms - cells[0].ms) / floorMs);
      return Math.max(0, Math.min(cells.length - 1, k));
    };
    var xForSample = function (ms) {
      var k = slotIndexForSample(ms);
      return k === null ? 8 : slotToX(k);
    };
    var svgEl = svgNode("svg", { class: "obsf-path", viewBox: "0 0 " + W + " " + H, width: "100%", role: "img",
      "aria-label": "Observed path of " + n + " recorded samples against the frozen trigger and stop" });
    svgEl.appendChild(svgNode("rect", { x: 0, y: 0, width: W, height: H, class: "bg" }));
    var band = function (c, cls, lab1) {
      if (c === null) return;
      svgEl.appendChild(svgNode("rect", { class: cls, x: 8, y: y(c + g.band), width: W - 16, height: Math.max(2, y(c - g.band) - y(c + g.band)) }));
    };
    band(g.trigger, "band-t", "TRIGGER");
    band(g.stop, "band-s", "STOP");
    /* explicit gaps: consecutive missing slots are hatched blocks */
    var halfStep = (W - 16) / (2 * Math.max(1, cells.length));
    for (var c2 = 0; c2 < cells.length; c2++) {
      if (cells[c2].kind !== "missing") continue;
      var j = c2; while (j + 1 < cells.length && cells[j + 1].kind === "missing") j++;
      var x1 = slotToX(c2), x2 = slotToX(j);
      svgEl.appendChild(svgNode("rect", { class: "gap", x: Math.max(8, x1 - halfStep), y: top, width: Math.max(2, (x2 - x1) + 2 * halfStep), height: plotH }));
      if (j - c2 >= 2) {
        var cx = (x1 + x2) / 2;
        svgEl.appendChild(svgNode("rect", { class: "lbg", x: cx - 33, y: top + plotH / 2 - 9, width: 66, height: 18 }));
        svgEl.appendChild(svgNode("text", { class: "b", x: cx, y: top + plotH / 2 + 4, "text-anchor": "middle" }, "gap · " + (j - c2 + 1)));
      }
      c2 = j;
    }
    svgEl.appendChild(svgNode("rect", { class: "base", x: 8, y: top + plotH, width: W - 16, height: 3 }));
    var ringIdx = v.classify ? v.classify.firstAboveIndex : null;
    var witIdx = v.classify && v.classify.witnessedIndex != null && !v.classify.crossingBlockedByGap ? v.classify.witnessedIndex : null;
    for (var i2 = 0; i2 < rawList.length; i2++) {
      var ltp = posNum(rawList[i2].o.ltp);
      if (ltp === null || i2 === ringIdx) continue;
      svgEl.appendChild(svgNode("circle", { class: ltp >= g.trigger ? "dot-a" : "dot-b", cx: xForSample(rawList[i2].ms), cy: y(ltp), r: 5.5 }));
    }
    if (ringIdx != null && rawList[ringIdx]) {
      var rl = posNum(rawList[ringIdx].o.ltp);
      svgEl.appendChild(svgNode("circle", { class: "ring", cx: xForSample(rawList[ringIdx].ms), cy: y(rl), r: 8 }));
      svgEl.appendChild(svgNode("text", { class: "b ring-t", x: W - 10, y: 14, "text-anchor": "end" }, "first seen above, not a witnessed crossing"));
      svgEl.appendChild(svgNode("line", { class: "lead", x1: xForSample(rawList[ringIdx].ms), y1: 20, x2: xForSample(rawList[ringIdx].ms), y2: y(rl) - 11 }));
    }
    if (witIdx != null && rawList[witIdx - 1] && rawList[witIdx]) {
      var mx = (xForSample(rawList[witIdx - 1].ms) + xForSample(rawList[witIdx].ms)) / 2;
      var txt = "WITNESSED CROSSING · " + (clockOf(rawList[witIdx].o.exchange_ts) || "time unavailable");
      var w = txt.length * 6.8 + 14;
      var x0 = Math.max(8, Math.min(W - w - 8, mx - w / 2));
      svgEl.appendChild(svgNode("line", { class: "lead", x1: mx, y1: 20, x2: mx, y2: Math.min(y(posNum(rawList[witIdx - 1].o.ltp)), y(posNum(rawList[witIdx].o.ltp))) - 9 }));
      svgEl.appendChild(svgNode("rect", { class: "wit", x: x0, y: 2, width: w, height: 20 }));
      svgEl.appendChild(svgNode("text", { class: "wit-t", x: x0 + 7, y: 16 }, txt));
    }
    if (cells.length) {
      [0, Math.floor(cells.length / 2), cells.length - 1].forEach(function (k) {
        var clk = k === 0 ? v.slots.firstClock : (k === cells.length - 1 ? v.slots.lastClock : wallClock(cells[k].ms, offsetMin));
        if (!clk) return;
        svgEl.appendChild(svgNode("rect", { class: "base", x: slotToX(k) - 1.5, y: top + plotH + 3, width: 3, height: 7 }));
        svgEl.appendChild(svgNode("text", { class: "mu", x: slotToX(k), y: top + plotH + 24, "text-anchor": "middle" }, clk));
      });
    }
    wrap.appendChild(svgEl);
    return wrap;
  }

  function coverageNode(v) {
    var wrap = ob("div", "obsf-covwrap");
    var s = v.slots;
    if (!s || !s.cells.length) {
      add(wrap, ob("div", "obsf-ghost", "No sampled window in this document yet."));
      return wrap;
    }
    var cov = ob("div", "obsf-cov");
    s.cells.forEach(function (cell, idx) {
      var i = ob("i", cell.kind === "missing" ? "m" : (cell.kind === "notyet" ? "n" : ""));
      i.title = cell.kind === "valid" ? "valid sample" + (cell.clock ? " at " + cell.clock : "")
        : (cell.kind === "missing" ? "missing, stale or rejected sample" : "not yet sampled");
      i.setAttribute("data-slot", String(idx));
      i.setAttribute("data-kind", cell.kind);
      cov.appendChild(i);
    });
    add(wrap, cov);
    var line = ob("div", "obsf-cov-n", s.filled + " of " + s.total + " valid" +
      (s.notyet ? " · " + s.notyet + " not yet sampled" : "") +
      (s.longest ? " · longest gap " + s.longest.count + " samples (" + s.longest.fromClock + " to " + s.longest.toClock + ")" : " · no gap in the sampled window"));
    wrap.appendChild(line);
    return wrap;
  }

  function ribbonNode(v) {
    var wrap = ob("div", "obsf-ribwrap");
    var r = v.ribbon;
    if (!r || r.unavailableReason) {
      add(wrap, ob("div", "obsf-rib-un", "State unavailable: " + ((r && r.unavailableReason) || "no valid samples")));
      return wrap;
    }
    var rib = ob("div", "obsf-rib");
    r.segments.forEach(function (t, i) {
      var d = ob("div", i === r.current ? "is-cur" : (r.never[i] ? "is-nev" : "is-past"));
      d.appendChild(ob("span", null, t));
      rib.appendChild(d);
    });
    wrap.appendChild(rib);
    return wrap;
  }

  function clocksNode(v) {
    var wrap = ob("div", "obsf-clockswrap");
    var c = v.clocks;
    if (!c) {
      add(wrap, ob("div", "obsf-ghost", "No sample to clock yet."));
      return wrap;
    }
    var bar = ob("div", "obsf-bar");
    var i1 = ob("i", "s-ink"), i2 = ob("i", "s-warn"), i3 = ob("i", "s-down");
    i1.style.width = c.bar.ink.toFixed(2) + "%";
    i2.style.width = c.bar.warn.toFixed(2) + "%";
    i3.style.width = c.bar.down.toFixed(2) + "%";
    add(bar, i1, i2, i3);
    if (c.bar.budgetPct != null) {
      var bud = ob("span", "bud"); bud.style.left = c.bar.budgetPct.toFixed(2) + "%";
      bud.title = "the " + c.budgetSeconds + " s exchange-age budget (configurable, not a market-data guarantee)";
      bar.appendChild(bud);
    }
    wrap.appendChild(bar);
    var bl = ob("div", "obsf-bl");
    add(bl, ob("span", null, "0 s"),
        ob("span", "bu", c.budgetSeconds != null ? c.budgetSeconds + " s budget" : "budget not configured"),
        ob("span", null, c.scale + " s"));
    wrap.appendChild(bl);
    var lg = ob("div", "obsf-lg");
    var ex = ob("span"); add(ex, ob("i", "sh d"), ob("b", null, "Exchange "), ob("span", null, c.exchangeClock || "not recorded"));
    var rcTxt = c.receivedRecorded ? c.receivedClock + (c.recvOff != null ? " (+" + Math.round(c.recvOff) + " s)" : "") : "not recorded";
    var rc = ob("span"); add(rc, ob("i", "sh c"), ob("b", null, "Received "), ob("span", null, rcTxt));
    var ccTxt = c.cachedRecorded ? c.cachedClock + (c.cacheOff != null ? " (+" + Math.round(c.cacheOff) + " s)" : "") : "not recorded";
    var cc = ob("span"); add(cc, ob("i", "sh"), ob("b", null, "Cached "), ob("span", null, ccTxt));
    add(lg, ex, rc, cc);
    wrap.appendChild(lg);
    var ageLine = ob("div", "obsf-lg");
    var ageSpan = ob("span");
    add(ageSpan, ob("b", null, "Age now "), ob("span", null, c.ageSeconds != null ? fmtAge(c.ageSeconds) : "age unavailable"),
      ob("em", null, c.ageSeconds == null ? "" :
        (c.stale === true ? "over the " + c.budgetSeconds + " s default budget"
          : (c.budgetSeconds != null ? "within the " + c.budgetSeconds + " s default budget" : "budget not configured"))));
    add(ageLine, ageSpan);
    if (c.generatedAt) add(ageLine, ob("span", null, "document generated " + (clockSecOf(c.generatedAt) || c.generatedAt) + " — generated time is separate from data time"));
    wrap.appendChild(ageLine);
    return wrap;
  }

  function eventsNode(v) {
    var wrap = ob("div", "obsf-evwrap");
    if (!v.events.length) {
      add(wrap, ob("div", "obsf-ghost", "No deterministic events recorded in this document."));
      return wrap;
    }
    var ev = ob("div", "obsf-ev");
    ev.appendChild(ob("div", "rail"));
    var obs = v.obs || [];
    var firstMs = obs.length ? obs[0].ms : null;
    var lastMs = obs.length ? obs[obs.length - 1].ms : null;
    var idxFor = function (e, i) {
      if (e.ts) {
        for (var k = 0; k < obs.length; k++) if (obs[k].ts === e.ts) return k;
        var ms = parseMs(e.ts);
        if (ms !== null && firstMs !== null && lastMs !== null && lastMs > firstMs) {
          return Math.round((ms - firstMs) / (lastMs - firstMs) * (obs.length - 1));
        }
      }
      if (e.index != null) return e.index;
      return Math.min(i, Math.max(0, obs.length - 1));
    };
    v.events.forEach(function (e, i) {
      var kind = e.kind || "";
      var cls = kind.indexOf("STALE") === 0 ? "g" : (kind === "ABOVE_ON_FIRST_OBSERVATION" ? "o" : (kind.indexOf("INVALIDATION") === 0 ? "r" : "b"));
      var pos = idxFor(e, i);
      var left = obs.length ? ((pos + 0.5) / obs.length) * 100 : ((i + 0.5) / Math.max(1, v.events.length)) * 100;
      var word = kindWord(kind);
      var nt = ob("i", "nt " + cls); nt.style.left = left.toFixed(2) + "%";
      nt.title = word + (e.ts ? " · " + (clockOf(e.ts) || e.ts) : "") + (e.reason ? " · " + e.reason : "") + (e.id ? " · id " + e.id : "") + (e.mirror ? " · recomputed from the sampled stream" : " · from the observation store");
      ev.appendChild(nt);
      var idn = ob("div", "id"); idn.style.left = left.toFixed(2) + "%";
      if (e.id) {
        idn.appendChild(ob("b", null, "EVT-" + String(e.id).replace(/^ev-/, "").slice(0, 5).toUpperCase()));
      } else {
        idn.appendChild(ob("b", "is-none", "no recorded id"));
      }
      idn.appendChild(ob("small", null, word + (e.ts ? " " + (clockOf(e.ts) || "") : "")));
      idn.title = (e.id ? "Event id " + e.id + " · " : "Event id not recorded — recomputed from the sampled stream · ") + word;
      ev.appendChild(idn);
    });
    wrap.appendChild(ev);
    return wrap;
  }
  function kindWord(kind) {
    var map = {
      ABOVE_ON_FIRST_OBSERVATION: "first seen above", OBSERVED_ABOVE: "observed break",
      OBSERVED_HOLD: "sampled hold", OBSERVED_FAILED: "observed failure",
      OBSERVED_RECLAIM: "observed reclaim", INVALIDATION_BREACHED: "below invalidation",
      STALE_GAP: "sample gap",
    };
    return map[kind] || String(kind || "event").toLowerCase().replace(/_/g, " ");
  }

  function outboxNode(v) {
    if (!v.outbox || !v.outbox.rows.length) return null;
    var wrap = ob("div", "obsf-outbox");
    var t = ob("table", "obsf-ob");
    var thead = ob("thead"), tr = ob("tr");
    ["Event", "State", "Destination", "Receipt"].forEach(function (h) { tr.appendChild(ob("th", null, h)); });
    thead.appendChild(tr); t.appendChild(thead);
    var tb = ob("tbody");
    v.outbox.rows.forEach(function (r) {
      var row = ob("tr");
      row.appendChild(ob("td", null, r.eventId || "event id not recorded"));
      row.appendChild(ob("td", null, r.state || "state not recorded"));
      row.appendChild(ob("td", "red", r.destination === "redacted" ? "••••••••" : (r.destination || "not recorded")));
      row.appendChild(ob("td", "mu", r.receipt || (r.state && /sent/i.test(r.state) ? "no receipt recorded — not claimed as sent" : "none · not sent")));
      tb.appendChild(row);
    });
    t.appendChild(tb);
    wrap.appendChild(t);
    wrap.appendChild(caption("A dry-run only builds the message text. No receipt exists, so nothing is claimed as sent."));
    return wrap;
  }

  function sourceDetailsNode(v, st) {
    var det = ob("details", "obsf-src");
    var sum = ob("summary", null, "Source details");
    det.appendChild(sum);
    var body = ob("div", "obsf-srcbody");
    var kv = ob("table", "obsf-kv");
    var rows = [];
    rows.push(["Provider", st.provider || "not named"]);
    rows.push(["Transport", st.transport === "replay" ? "replay — a recorded file, not today's market" : (st.transport || "not declared")]);
    rows.push(["Declared delay", st.delay_seconds != null ? Math.round(st.delay_seconds / 60) + " min" : "not declared"]);
    rows.push(["Admission", st.admissibility === "licensed" ? "licensed" : "research only — not admitted for operational alerts"]);
    rows.push(["Observed session", st.session || "not recorded"]);
    rows.push(["Poll interval", st.poll_floor_seconds + " s (engineering default, configurable)"]);
    rows.push(["Exchange-age budget", st.age_budget_seconds != null ? st.age_budget_seconds + " s (configurable; measured behaviour, not a market-data guarantee)" : "not configured"]);
    rows.push(["Intraday candles", "not provided — needs: admitted intraday candles"]);
    if (st.error && st.error.code) rows.push(["Last source error", String(st.error.code) + (anyNum(st.error.retry_in_seconds) != null ? " · retry in " + anyNum(st.error.retry_in_seconds) + " s" : "")]);
    rows.forEach(function (r) {
      var tr2 = ob("tr"); tr2.appendChild(ob("td", null, r[0])); tr2.appendChild(ob("td", null, r[1]));
      kv.appendChild(tr2);
    });
    body.appendChild(kv);
    body.appendChild(caption("Provenance is recorded with secret values removed. Capabilities listed here are what the source declares, not a guarantee."));
    det.appendChild(body);
    return det;
  }

  function neededNode(spec) {
    if (window.SATMapsNeeded && typeof window.SATMapsNeeded.dataNeeded === "function") {
      try {
        var n = window.SATMapsNeeded.dataNeeded(spec);
        if (n) return n;
      } catch (_) { /* fall through to the named line */ }
    }
    var fallback = ob("div", "obsf-ghost");
    var first = spec && spec.inputs && spec.inputs.length ? spec.inputs[0] : null;
    fallback.textContent = (spec && spec.title ? spec.title + ": " : "") +
      (first ? first.why + " — needs: " + first.unlock : "No requirement list is available for this panel.");
    return fallback;
  }

  function renderInto(host, v, st) {
    host.innerHTML = "";
    host.hidden = false;
    /* the host carries the state/symbol too, so probes and consumers can read the
       mounted facet's state without walking into the section */
    host.setAttribute("data-obs-state", v.state);
    host.setAttribute("data-obs-symbol", v.symbol || "");
    var root = ob("section", "obsf");
    root.setAttribute("data-obs-state", v.state);
    root.setAttribute("data-obs-symbol", v.symbol || "");
    if (typeof window.matchMedia === "function") {
      try { root.setAttribute("data-reduced-motion", window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "reduce" : "no-preference"); } catch (_) {}
    }
    var flag = ob("div", "obsf-flag");
    add(flag, ob("span", "obsf-title", "Observation"), ob("span", "r", null));
    flag.lastChild.appendChild(chipNode(v.chip));
    root.appendChild(flag);
    var sub = ob("div", "obsf-sub");
    add(sub, ob("span", "obsf-k2", "Observation record · separate from the frozen plan"));
    if (v.plan && (v.plan.sourceSession || v.plan.planVersion)) {
      sub.appendChild(ob("span", "obsf-meta",
        "frozen record: " + (v.plan.sourceSession ? "source session " + v.plan.sourceSession : "source session not recorded") +
        (v.plan.planVersion ? " · plan version " + v.plan.planVersion : "") +
        (v.plan.trigger != null ? " · trigger " + rupees(v.plan.trigger) : "")));
    }
    if (st.session) sub.appendChild(ob("span", "obsf-meta", "observed session " + st.session));
    if (v.state === "replay") sub.appendChild(stamp("Replay · not today's market", "replay"));
    root.appendChild(sub);

    var body = ob("div", "obsf-body");
    if (v.state === "disabled") {
      add(body, neededNode(v.needed), ribbonUnavailable("monitor disabled"));
    } else if (v.state === "missing-identity") {
      add(body, neededNode({
        title: "Series identity",
        inputs: [{ name: "Exact series / instrument match", state: "missing",
                   why: "A price arrived for the symbol, but its series or instrument id does not match the plan; the quote is rejected, not guessed",
                   unlock: "exact series / instrument match" }],
        footer: "NOT EVALUATED",
      }), ribbonUnavailable("series identity missing"));
    } else if (v.state === "waiting") {
      add(body, ob("div", "obsf-ghost", "No valid sample has been recorded for this name in this session yet."));
      if (v.plan && v.plan.trigger == null) {
        body.appendChild(neededNode({
          title: "Frozen plan record",
          inputs: [{ name: "Frozen trigger and invalidation", state: "missing",
                     why: "The observation store has no frozen plan record for this name",
                     unlock: "a frozen plan record for this name" }],
          footer: "NOT EVALUATED",
        }));
        body.appendChild(ribbonUnavailable("no frozen level to compare against"));
      } else {
        body.appendChild(ribbonUnavailable("no valid samples"));
      }
    } else {
      if (v.state === "error") {
        var err = ob("div", "obsf-err");
        add(err, ob("code", null, st.error && st.error.code ? String(st.error.code) : "source error"),
          ob("span", null, "no new price can be recorded" +
            (st.error && anyNum(st.error.retry_in_seconds) != null ? " · retry in " + anyNum(st.error.retry_in_seconds) + " s" : "") +
            (v.gauge ? " · the last good sample is kept, hatched; missing slots stay hatched, never filled" : " · no good sample is recorded in this document")));
        body.appendChild(err);
      }
      if (v.state === "closed") {
        body.appendChild(ob("div", "obsf-row", "Market closed — the last sample stands; the EOD plan above is the record until the next session."));
      }
      if (v.gauge) {
        body.appendChild(label("Proximity gauge · last recorded price vs frozen levels"));
        body.appendChild(gaugeNode(v));
        var unitLine = v.gauge.unit.unit
          ? v.gauge.unit.unit + " " + (v.gauge.unit.atrRupees !== null ? rupees(v.gauge.unit.atrRupees) : "") + " from " + v.gauge.unit.basis
          : "distance unit unavailable for this row — no ATR20 or ADR20 is published; nothing is estimated";
        body.appendChild(caption("Axis " + rupees(v.gauge.lo) + " to " + rupees(v.gauge.hi) +
          (v.gauge.targetOffScale ? " (target off-scale)" : "") + " · " + unitLine +
          " · the ₹ levels are the frozen plan's own values"));
      }
      var showPath = v.state === "fresh" || v.state === "stale" || v.state === "gap" ||
                     v.state === "first-above" || v.state === "break" || v.state === "invalidation";
      if (showPath && v.slots) {
        body.appendChild(label("Observed path · " + v.slots.total + " poll slots" +
          (v.slots.firstClock ? ", " + v.slots.firstClock + " to " + (v.slots.lastClock || "") : "")));
        body.appendChild(pathNode(v, rawObs(st, v.symbol, null)));
        body.appendChild(caption("Dots are recorded prices (ink below the level, blue above). Hatched blocks are missing samples. Bands are the frozen level ± " +
          (v.gauge ? rupees(v.gauge.band) : "not computed") + " (" + (v.gauge ? v.gauge.bandNote : "display only") + "), display only."));
      }
      /* named notes (gap pairing, etc.) — the facet never leaves a missing-crossing
         unexplained when the store's own samples show why */
      (v.notes || []).forEach(function (note) {
        body.appendChild(ob("div", "obsf-note", note));
      });
      if (v.slots) {
        body.appendChild(label("Coverage · one cell per expected poll slot"));
        body.appendChild(coverageNode(v));
      }
      body.appendChild(label("State ribbon · lifecycle, no verdict"));
      body.appendChild(v.ribbon && v.ribbon.unavailableReason ? ribbonUnavailable(v.ribbon.unavailableReason) : ribbonNode(v));
      if (v.state !== "error" || v.slots) {
        body.appendChild(caption("Current state is filled blue. Past states are outlined; never-visited states are hatched."));
      }
      if (v.clocks) {
        body.appendChild(label("Freshness ruler · the three clocks"));
        body.appendChild(clocksNode(v));
        body.appendChild(caption("Declared feed delay " + (st.delay_seconds != null ? Math.round(st.delay_seconds / 60) + " min: the price is the market of about " + Math.round(st.delay_seconds / 60) + " minutes earlier" : "not declared") +
          ". Generated time and data time are separate; the age budget is configurable and is not a market-data guarantee."));
      }
      if (showPath) {
        body.appendChild(label(v.events.length ? "Event strip · deterministic events with ids" : "Event strip · deterministic events"));
        body.appendChild(eventsNode(v));
      }
      var obx = outboxNode(v);
      if (obx) {
        body.appendChild(label("Alerts outbox"));
        body.appendChild(obx);
      }
      body.appendChild(sourceDetailsNode(v, st));
      var actions = ob("div", "obsf-actions");
      var b1 = ob("button", "obsf-btn", "Observed path"); b1.type = "button";
      b1.addEventListener("click", function () { var p = root.querySelector(".obsf-pathwrap"); if (p && p.scrollIntoView) p.scrollIntoView({ block: "nearest" }); });
      var b2 = ob("button", "obsf-btn", "Source details"); b2.type = "button";
      b2.addEventListener("click", function () { var d = root.querySelector(".obsf-src"); if (d) { d.open = !d.open; } });
      var b3 = ob("button", "obsf-btn is-dis", "Pause monitoring"); b3.type = "button";
      b3.disabled = true;
      b3.title = "Pause is a monitor action; the monitor is off until a licensed source is admitted (recorded decision).";
      add(actions, b1, b2, b3);
      body.appendChild(actions);
    }
    root.appendChild(body);
    host.appendChild(root);
    return root;
  }
  function rawObs(st, symbol, nowMs) { return validObs(st, symbol, nowMs); }

  /* ── public mount points ─────────────────────────────────────────────────── */
  function render(row, lv, opts) {
    var host = document.getElementById("d-obs-facet");
    if (!host) return null;
    var o = opts || {};
    var doc = (o.doc !== undefined) ? o.doc : window.LIVE_SHORTLIST;
    var sym = (row && typeof row.s === "string") ? row.s : (o.symbol || null);
    var v = buildView(doc, sym, { nowMs: o.nowMs, row: row, lv: lv });
    var st = readStore(doc);
    return renderInto(host, v, st);
  }

  /* TODAY plan-row stamp reader. Returns null to KEEP the dated EOD stamp; otherwise
     {text, cls, title}. Only a valid dated observation (store rules) replaces it. */
  function stampFor(row, lv, doc, nowMs, opts) {
    if (!isObj(row) || !isObj(lv)) return null;
    var st = readStore(doc);
    if (!st.doc || !st.source) return null;
    var sym = typeof row.s === "string" ? row.s : null;
    if (!sym) return null;
    var planRec = frozenFor(st, sym);
    var trigger = posNum(lv.pivot) || (planRec ? posNum(planRec.trigger) : null);
    if (trigger === null) return null;
    var list = validObs(st, sym, nowMs);
    if (!list.length) return null;
    var last = list[list.length - 1];
    var ltp = posNum(last.o.ltp);
    if (ltp === null) return null;
    var dist = unitDistance(ltp, trigger, row, lv);
    var age = nowMs != null ? Math.max(0, (nowMs - last.ms) / 1000) : null;
    var stale = st.age_budget_seconds != null && age != null && age > st.age_budget_seconds;
    var parts = ["WATCH"];
    if (dist.unit) parts.push(signed1(dist.value) + " " + dist.unit);
    else parts.push("unit unavailable");
    parts.push(age != null ? (fmtAgeShort(age) || "age unavailable") : "age unavailable");
    var title = [];
    title.push("Last recorded price " + rupees(ltp) + " at " + (clockSecOf(last.o.exchange_ts) || "time not recorded") + " exchange time" +
      (age != null ? " (" + fmtAge(age) + " old)" : ""));
    if (dist.unit) title.push("Distance " + signed1(dist.value) + " " + dist.unit + " from the frozen trigger " + rupees(trigger) + " · basis: " + dist.basis);
    else title.push("Distance not shown: this row publishes no ATR20 or ADR20 unit — needs: a row ATR or ADR unit; nothing is estimated");
    title.push("Source " + (st.provider || "not named") + (st.delay_seconds != null ? " · declared delay " + Math.round(st.delay_seconds / 60) + " min" : " · delay not declared"));
    if (stale) title.push("Older than the " + st.age_budget_seconds + " s age budget — shown hatched and grey, never as current");
    var px = posNum(row.px);
    if (px !== null) {
      var d = ((trigger - px) / px) * 100;
      title.push("EOD " + (d >= 0 ? "+" : "") + d.toFixed(1) + "% to trigger from the close " + rupees(px) +
        (opts && opts.sessionDate ? " dated " + opts.sessionDate : ""));
    }
    return { text: parts.join(" · "), cls: "p-watch-stamp" + (stale ? " is-stale" : ""), title: title.join(" · ") };
  }

  var API = {
    version: VERSION,
    buildView: buildView,
    readStore: readStore,
    validObs: validObs,
    classify: classify,
    slotModel: slotModel,
    clockModel: clockModel,
    unitDistance: unitDistance,
    stampFor: stampFor,
    render: render,
    renderInto: renderInto,
    kindWord: kindWord,
    fmtAge: fmtAge,
  };
  window.SatMapsObsFacet = API;
})();
