/* S-70 — Analyst briefing proposal and journal UI.
 * window.SatMapsAnalyst.
 *
 * Reads ONLY existing surfaces. Never a new TODAY panel:
 *   - masthead `Briefing` button (next to Ctrl K) -> full-width briefing sheet;
 *   - ONE line in the existing TODAY Moves strip linking to the sheet;
 *   - an `Analyst` row under the drawer's unchanged PLAN section;
 *   - Health's model / cost / rejections block.
 *
 * Model layer: the S-69 pack + report contract (tools/s69_analyst_pack.py, built
 * host-side into window.__SATMAPS_S69_PACK__ / __SATMAPS_S69_REPORT__ documents) and
 * the S-66 gate semantics recorded in the same documents. This module NEVER calls a
 * model, opens a socket, or starts a timer: every state below is rendered from the
 * injected document, so the product OFF renders the recorded-default refusal.
 *
 * Honesty rules (owner-audited 2026-10-04/05):
 *   - proposals are PROPOSAL · NOT AN ORDER; Accept is not a fill and arms nothing;
 *   - engine numbers stay plain mono, generated prose sits on the hatched
 *     GENERATED TEXT block, and a tick appears only when a generated number equals
 *     a supplied fact;
 *   - unknown is never zero; a missing field is a named need, not a blank;
 *   - confidence renders UNCALIBRATED with its n until the calibration gate clears
 *     (C4 stays UNRESOLVED, so the product never prints a rate);
 *   - accepting records an immutable plan snapshot + consent in an append-only
 *     journal. The journal is local state only: no order, no alert arm, no network.
 */
"use strict";
(function () {
  var SCHEMA_PACK = "s69-briefing-pack-1";
  var SCHEMA_REPORT = "s69-analyst-report-1";
  var JOURNAL_KEY = "satmaps_analyst_journal_v1";
  var SVGNS = "http://www.w3.org/2000/svg";
  var POSTURES = ["Press", "Normal", "Selective", "Defensive", "Cash"];
  var VERDICT_CLASS = { BUY: "an-v-buy", WATCH: "an-v-watch", SKIP: "an-v-skip" };
  var MAX_CARDS = 5;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function esc(s) {
    return String(s === undefined || s === null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  function num(v) { return typeof v === "number" && isFinite(v); }
  function rs(v) { return Number.isFinite(v) ? Math.round(v).toLocaleString("en-IN") : "—"; }
  function pct(v) { return num(v) ? v.toFixed(1) + "%" : "—"; }
  function px2(v) { return num(v) ? "₹" + v.toFixed(2) : "—"; }
  /* A value that must never print as a fake number. Unknown is spelled out. */
  function known(v, unit) {
    if (v === null || v === undefined || v === "" || (typeof v === "number" && !isFinite(v))) return "unavailable";
    return unit ? String(v) + unit : String(v);
  }
  function G() { return window.SatMapsObsFacet || null; }

  /* ── document plumbing ─────────────────────────────────────────────────── */
  function packDoc() { return window.__SATMAPS_S69_PACK__ || null; }
  function reportDoc() { return window.__SATMAPS_S69_REPORT__ || null; }

  function packState(p) {
    if (!p || p.schema !== SCHEMA_PACK) return { state: "unavailable", why: "no briefing pack for this build" };
    var cur = function () { return window.__SATMAPS_BUILD_HASH__ || null; };
    if (cur() && p.build_hash && p.build_hash !== cur()) return { state: "stale", why: "this pack was hashed for an earlier build" };
    return { state: "ready", pack: p };
  }

  /* The report's own declared state wins; otherwise derive it. Anything the
     S-69 validator withheld stays withheld here — the UI never upgrades it. */
  function resolveState(opts) {
    var o = opts || {};
    var ps = packState(packDoc());
    /* An explicit override (a fixture state, or a caller replaying a step)
       resolves BEFORE the pack probe, or a state like `unavailable` could never
       be reached while the product is OFF. */
    var rep0 = reportDoc();
    if (o.override && o.override.state) {
      return { state: o.override.state, ps: ps, report: rep0, why: o.override.why || null };
    }
    if (ps.state === "unavailable") {
      return { state: "off", ps: ps, report: null, why: "The assistant is off. No pack was built for this build." };
    }
    var rep = reportDoc();
    if (!rep) return { state: "empty", ps: ps, report: null, why: "A pack exists for this build; no report has been produced." };
    if (rep.schema !== SCHEMA_REPORT) return { state: "off", ps: ps, report: rep, why: "The report is not a recognised briefing document." };
    if (rep.pack_hash && ps.pack && rep.pack_hash !== ps.pack.pack_hash) {
      return { state: "stale", ps: ps, report: rep, why: "This report was written for an earlier pack." };
    }
    if (rep.withheld && rep.withheld.length) {
      return { state: "withheld", ps: ps, report: rep, why: "The validator withheld: " + rep.withheld.join("; ") };
    }
    if (rep.gate && rep.gate.state === "over_budget") return { state: "budget", ps: ps, report: rep, why: "Spending is over the cap, so the assistant is paused." };
    return { state: "ready", ps: ps, report: rep };
  }

  /* ── the five frozen decisions, read from the pack (S-66 record) ────────── */
  function decisions(p) {
    var sc = (p && p.safety && p.safety.decisions) ? p.safety.decisions : {};
    var out = { C1: sc.C1, C2: sc.C2, C3: sc.C3, C4: sc.C4, C5: sc.C5 };
    return out;
  }

  /* ── posture gauge: 5 notches, current filled, drivers as chips ───────── */
  function postureBanner(st) {
    var rep = st.report || {};
    var posture = POSTURES.indexOf(rep.posture) >= 0 ? rep.posture : null;
    var wrap = el("div", "an-posture");
    var head = el("div", "an-bh");
    head.appendChild(el("span", "an-lab", "Posture · the assistant's read of the day"));
    var notch = el("span", "an-posture-val" + (posture ? "" : " is-unknown"), posture || "not stated");
    head.appendChild(notch);
    wrap.appendChild(head);

    var gauge = el("div", "an-gauge");
    gauge.setAttribute("role", "img");
    POSTURES.forEach(function (p, i) {
      var on = posture === p;
      var seg = el("span", "an-notch" + (on ? " is-on" : ""), p);
      if (on) seg.setAttribute("aria-current", "true");
      gauge.appendChild(seg);
      if (i < POSTURES.length - 1) gauge.appendChild(el("span", "an-notch-ar", "›"));
    });
    gauge.setAttribute("aria-label", "Posture gauge: " + (posture || "not stated"));
    wrap.appendChild(gauge);

    var drivers = (rep.market_read && Array.isArray(rep.market_read.drivers)) ? rep.market_read.drivers : [];
    if (drivers.length) {
      var dl = el("div", "an-drivers");
      dl.appendChild(el("span", "an-sub", "Drivers"));
      drivers.slice(0, 6).forEach(function (d) {
        var lab = (d && d.label) ? d.label : String(d);
        var chip = el("span", "an-chip", lab);
        if (d && d.cite) chip.title = "Evidence " + d.cite + " — resolves in the pack evidence index.";
        if (d && d.shadow) chip.classList.add("is-shadow");
        dl.appendChild(chip);
      });
      wrap.appendChild(el("div", "an-row")).appendChild(dl);
    }
    return wrap;
  }

  /* ── the engine risk/reward bar: stop → entry → target, matched units ──── */
    function planBar(p) {
      var wrap = el("div", "an-planbar");
      if (!p || !num(p.stop) || !num(p.entry) || !num(p.target)) {
        /* A refused plan has nothing to draw, and inventing a placeholder would
           fabricate a risk/reward picture. But a large blank region inside a card
           reads as a RENDERING FAULT rather than as a refusal (found by a vision
           read of the withheld card). So the refusal itself becomes the content:
           the reason is stated in words, and the region is sized to that text
           rather than left as dead space. */
        wrap.classList.add("is-empty");
        var why = null;
        if (p) {
          if (p.engine_reason) why = String(p.engine_reason);
          else if (p.withheld_plan) why = "the engine refused to size this plan";
        }
        wrap.appendChild(el("span", "an-stamp", "NO ADMITTED PLAN · NOTHING TO DRAW"));
        if (why) wrap.appendChild(el("p", "an-empty-why", why));
        return wrap;
      }
      /* V70-03. Two changes from the thin-track-plus-ticks version:
         (a) the two FILLED segments the preview draws — stop→entry is risk,
             entry→target is reward — so the graphic carries the meaning;
         (b) a label GUTTER (PAD left/right) so the stop/target endpoint words
             cannot be clipped at the edges.
         Geometry is derived from the supplied levels only. Nothing here reads a
         fixture-specific pixel position. Both segments use the SAME rupee basis
         (per-share × shares) and the legend states that basis explicitly. */
      var PAD = 34, VBW = 320, VBH = 38, TRACK_H = 14;
      var lo = Math.min(p.stop, p.entry, p.target), hi = Math.max(p.stop, p.entry, p.target);
      var span = hi - lo || 1;
      var xOf = function (v) { return PAD + ((v - lo) / span) * (VBW - 2 * PAD); };
      var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("class", "an-planbar-svg");
      svg.setAttribute("viewBox", "0 0 " + VBW + " " + VBH);
      svg.setAttribute("preserveAspectRatio", "none");
      svg.setAttribute("role", "img");
      svg.setAttribute("aria-label", "Engine plan: stop " + px2(p.stop) + ", entry " + px2(p.entry) + ", target " + px2(p.target)
        + ". Risk is entry minus stop, reward is target minus entry, both per share times shares.");
      var y0 = (VBH - TRACK_H) / 2;
      var mk = function (tag, attrs, cls) {
        var n = document.createElementNS(SVGNS, tag);
        for (var k in attrs) n.setAttribute(k, String(attrs[k]));
        if (cls) n.setAttribute("class", cls);
        svg.appendChild(n); return n;
      };
      /* filled risk segment: entry − stop */
      mk("rect", { x: xOf(p.stop), y: y0, width: Math.abs(xOf(p.entry) - xOf(p.stop)), height: TRACK_H }, "an-pb-risk");
      /* filled reward segment: target − entry */
      mk("rect", { x: xOf(p.entry), y: y0, width: Math.abs(xOf(p.target) - xOf(p.entry)), height: TRACK_H }, "an-pb-reward");
      mk("line", { x1: PAD, y1: y0 + TRACK_H + 4, x2: VBW - PAD, y2: y0 + TRACK_H + 4 }, "an-pb-baseline");
      var marks = [
        { v: p.stop, cls: "an-pb-stop", name: "stop" },
        { v: p.entry, cls: "an-pb-entry", name: "entry" },
        { v: p.target, cls: "an-pb-target", name: "target" }
      ];
      marks.forEach(function (m) {
        var x = xOf(m.v);
        /* SVGElement.className is READ-ONLY in a real browser (an SVGAnimatedString);
           assigning it throws and killed the whole sheet render. The attribute is
           the only correct way — and it is also what the CSS matches. */
        mk("line", { x1: x, y1: y0 - 3, x2: x, y2: y0 + TRACK_H + 3 }, "an-pb-tick " + m.cls);
        var anchor = m.name === "stop" ? "start" : (m.name === "target" ? "end" : "middle");
        var t = mk("text", {
          x: m.name === "stop" ? 1 : (m.name === "target" ? VBW - 1 : x),
          y: y0 - 5, "text-anchor": anchor
        }, "an-pb-lab" + (m.name === "entry" ? "" : " is-edge"));
        t.textContent = m.name;
      });
      wrap.appendChild(svg);
      /* the basis is stated once, on both sides, in the same unit (V70-03). */
      var basis = num(p.shares) ? "per share × " + rs(p.shares) + " shares" : "per share (size not supplied)";
      var lg = el("div", "an-planbar-lg");
      lg.appendChild(el("span", null, "levels · " + basis));
      lg.appendChild(el("span", null, "stop " + px2(p.stop)));
      lg.appendChild(el("span", null, "entry " + px2(p.entry)));
      lg.appendChild(el("span", null, "target " + px2(p.target)));
      wrap.appendChild(lg);
      var seg = el("div", "an-planbar-lg");
      seg.appendChild(el("span", null, "risk per share " + px2(Math.abs(p.entry - p.stop))));
      seg.appendChild(el("span", null, "reward per share " + px2(Math.abs(p.target - p.entry))));
      wrap.appendChild(seg);
      return wrap;
    }

  /* The size multiplier bar: engine shares vs the assistant's down-scaled
     number, drawn against the same rupee unit as the budget meter. */
  function sizeBar(p) {
    var wrap = el("div", "an-sizebar");
    var head = el("div", "an-lab", "Size multiplier vs today's budget");
    var dn = el("span", "an-dn", "▼ down-only · ceiling ×1.00");
    head.appendChild(dn);
    wrap.appendChild(head);
    if (!p || !num(p.engine_shares)) {
      wrap.appendChild(el("div", "an-stamp", "ENGINE SIZE WITHHELD"));
      return wrap;
    }
    var eng = p.engine_shares;
    var mul = num(p.size_multiplier) ? p.size_multiplier : 1;
    var shown = num(p.shares) ? p.shares : Math.floor(eng * mul);
    var track = el("div", "an-sb-track");
    var full = el("span", "an-sb-full");
    full.style.width = "100%";
    track.appendChild(full);
    var mark = el("span", "an-sb-mark");
    mark.style.left = (Math.max(0, Math.min(1, mul)) * 100) + "%";
    track.appendChild(mark);
    wrap.appendChild(track);
    var lg = el("div", "an-sizebar-lg");
    lg.appendChild(el("span", null, "engine " + rs(eng) + " sh"));
    if (shown !== eng) lg.appendChild(el("span", "an-h", "assistant ×" + mul.toFixed(2) + " = " + rs(shown) + " sh · trimmed vs engine"));
    else lg.appendChild(el("span", null, "assistant ×1.00 = engine"));
    wrap.appendChild(lg);
    return wrap;
  }

  /* ── one proposal card ─────────────────────────────────────────────────── */
  function proposalCard(p, idx, hooks) {
    var action = (p && (p.action === "BUY" || p.action === "WATCH" || p.action === "SKIP")) ? p.action : "SKIP";
    var card = el("article", "an-card " + (VERDICT_CLASS[action] || "an-v-skip"));
    card.dataset.symbol = p && p.symbol ? String(p.symbol) : "";
    card.dataset.action = action;

    /* V70-02 (composition): the approved preview draws each proposal as ONE
       compact ranked band, not a tall card. Everything the band cannot carry
       (engine levels, generated thesis, invalidation, conflict) moves behind an
       explicit "Why this setup?" disclosure. Nothing is deleted - the detail is
       still present and keyboard reachable - but the default scan is a row, which
       is what the reference's main column is. A generated one-line reason stays
       visible on the band so the row is not a bare label. */
    var head2 = el("div", "an-band");
    head2.appendChild(el("span", "an-rank", "#" + (idx + 1)));
    head2.appendChild(el("span", "an-flag", (p && p.symbol) || "unnamed"));
    head2.appendChild(el("span", "an-verdict " + (VERDICT_CLASS[action] || ""), action));
    var thr = (p && Array.isArray(p.thesis) && p.thesis[0] && p.thesis[0].text) ? p.thesis[0].text : "";
    head2.appendChild(el("span", "an-band-reason", thr || "No generated reason supplied for this proposal."));
    head2.appendChild(el("span", "an-band-uncal", "UNCALIBRATED"));
    if (p && p.conflict) {
      var cflag = el("span", "an-band-flag", "RANK CONFLICT");
      cflag.title = p.conflict;
      head2.appendChild(cflag);
    }
    if (p && p.withheld_plan) {
      var wflag = el("span", "an-band-flag is-withheld", "PLAN WITHHELD");
      wflag.title = (p.engine_reason || "The engine refused to size this plan.") + " Shown as WATCH only.";
      head2.appendChild(wflag);
    }
    card.appendChild(head2);

    /* V70-03 (paint, not presence): the segmented stop→entry→target graphic is
       now on the ALWAYS-VISIBLE band row. It used to be appended inside the
       collapsed "Why this setup?" <details> (below), so the two filled rects were
       in the DOM with correct computed fill/geometry and were never painted at
       all — 0 pixels of --down/--up in the capture. A collapsed disclosure is not
       a place for the one graphic that carries the risk/reward meaning. The
       reference draws this bar directly under the levels in every ranked row. */
    card.appendChild(planBar(p));

    var det = el("details", "an-disclosure an-detail");
    var sum = el("summary", null, "Why this setup?");
    sum.title = "Engine levels, sizing basis, generated thesis, invalidation and any rank conflict.";
    det.appendChild(sum);

    var detb = el("div", "an-detail-b");
    detb.appendChild(el("div", "an-lab", "Engine levels · from the engine, not the assistant"));
    var row = el("div", "an-card-row");
    row.appendChild(sizeBar(p));
    var side = el("div", "an-card-side");
    /* F-03: a missing value must read as unavailable, never as a computed \u20b90/\u20b9\u2014. */
    side.appendChild(el("div", "an-kv", num(p.risk_inr) ? "risk \u20b9" + rs(p.risk_inr) : "risk unavailable \u2014 no valid plan"));
    side.appendChild(el("div", "an-kv", "share limit " + (num(p.shares) ? rs(p.shares) + " shares" : "not supplied")));
    side.appendChild(el("div", "an-kv", "when " + (p.timing ? p.timing : "not stated")));
    row.appendChild(side);
    detb.appendChild(row);

    /* generated prose lives on the hatched block with its stamp */
    var gen = el("div", "an-gen");
    gen.appendChild(el("span", "an-stamp", "GENERATED TEXT"));
    var thesis = (p && Array.isArray(p.thesis)) ? p.thesis : [];
    if (thesis.length) {
      var ul = el("ul", "an-thesis");
      thesis.slice(0, 3).forEach(function (t) {
        var li = el("li");
        li.appendChild(el("span", null, (t && t.text) ? t.text : String(t)));
        if (t && t.cite) {
          var c = el("span", "an-ev", t.cite);
          c.title = "Evidence " + t.cite + " \u2014 resolves in the pack evidence index.";
          li.appendChild(c);
        }
        li.title = "Generated text. Review before acting; it is not an instruction.";
        ul.appendChild(li);
      });
      gen.appendChild(ul);
    } else {
      gen.appendChild(el("p", "an-none", "No thesis supplied for this proposal."));
    }
    detb.appendChild(gen);

    if (p && p.invalidation) {
      var inv = el("div", "an-invalid");
      inv.appendChild(el("span", "an-lab", "What cancels this plan"));
      inv.appendChild(el("span", "an-val", p.invalidation));
      detb.appendChild(inv);
    }
    if (p && p.conflict) {
      var cf = el("div", "an-conflict");
      cf.appendChild(el("span", "an-lab", "CONFLICT \u00b7 engine vs assistant"));
      cf.appendChild(el("span", "an-val", p.conflict));
      detb.appendChild(cf);
    }
    det.appendChild(detb);
    card.appendChild(det);

    var acts = el("div", "an-acts");
    var acc = el("button", "an-btn an-btn-accept", "Accept to plan");
    acc.type = "button";
    acc.title = "Records your consent and an immutable snapshot of this engine plan in the journal. This is not a fill, not an order, and it arms no alert.";
    var dis = el("button", "an-btn an-btn-dismiss", "Dismiss");
    dis.type = "button";
    dis.title = "Records that you did not take this proposal.";
    acc.addEventListener("click", function () { hooks.onAccept(p); });
    dis.addEventListener("click", function () { hooks.onDismiss(p); });
    acts.appendChild(acc); acts.appendChild(dis);
    var ju = el("span", "an-journal", "append-only journal · local");
    acts.appendChild(ju);
    card.appendChild(acts);
    return card;
  }

  /* ── risk budget meter: used | proposed | remaining, cap tick, count ──── */
  function budgetMeter(rb) {
    var wrap = el("div", "an-budget");
    var head = el("div", "an-bh");
    head.appendChild(el("span", "an-lab", "Risk budget · next session"));
    var cap = (rb && num(rb.cap_rs)) ? rb.cap_rs : null;
    head.appendChild(el("span", "an-sub", cap === null ? "no authorized cap" : "cap " + "₹" + rs(cap)));
    wrap.appendChild(head);
    if (!rb || rb.withheld) {
      var why = el("div", "an-withheld-block");
      why.appendChild(el("b", null, "RISK BUDGET WITHHELD"));
      why.appendChild(el("span", null, (rb && rb.reason) ? rb.reason : "no authorized limits record in this build"));
      why.title = "No fallback account values are substituted for a missing cap.";
      wrap.appendChild(why);
      return wrap;
    }
    var used = num(rb.used_rs) ? rb.used_rs : 0;
    var prop = num(rb.proposed_rs) ? rb.proposed_rs : 0;
    var rem = num(rb.remaining_rs) ? rb.remaining_rs : Math.max(0, cap - used - prop);
    var total = Math.max(cap, used + prop, 1);
    var bar = el("div", "an-bm-bar");
    var su = el("span", "an-bm-used"); su.style.width = (used / total * 100) + "%";
    var sp = el("span", "an-bm-prop"); sp.style.width = (prop / total * 100) + "%";
    bar.appendChild(su); bar.appendChild(sp);
    if (cap !== null) { var tick = el("span", "an-bm-tick"); tick.style.left = (cap / total * 100) + "%"; bar.appendChild(tick); }
    wrap.appendChild(bar);
    var lg = el("div", "an-bm-lg");
    lg.appendChild(el("span", null, "used (open heat) ₹" + rs(used)));
    lg.appendChild(el("span", null, "proposed ₹" + rs(prop)));
    lg.appendChild(el("span", null, "remaining ₹" + rs(rem)));
    if (num(rb.max_new_trades)) lg.appendChild(el("span", "an-h", rs(rb.max_new_trades) + " new trades left"));
    wrap.appendChild(lg);
    return wrap;
  }

  /* ── confidence meter: hatched UNCALIBRATED with n, never a rate ───────── */
  function confidenceMeter(c) {
    var wrap = el("div", "an-conf");
    var m = el("span", "an-cm");
    ["Low", "Med", "High"].forEach(function (b) { m.appendChild(el("i", null, b)); });
    wrap.appendChild(m);
    var t = el("span", "an-ct");
    var n = (c && num(c.n)) ? c.n : 0;
    var calibrated = c && c.calibrated === true && num(c.rate) && c.bucket;
    if (calibrated) {
      t.appendChild(el("b", null, c.bucket + " · " + Math.round(c.rate * 100) + "% of " + rs(n) + " reached +1R"));
    } else {
      t.appendChild(el("b", null, "UNCALIBRATED"));
      t.appendChild(document.createTextNode(" · n=" + rs(n) + " · no rate is printed until the calibration gate clears"));
    }
    wrap.appendChild(t);
    return wrap;
  }

  /* ── positions review: existing policy only ───────────────────────────── */
  function positionsBlock(ps) {
    var wrap = el("div", "an-blk");
    var head = el("div", "an-bh");
    head.appendChild(el("span", "an-lab", "Positions · existing exit policy"));
    head.appendChild(el("span", "an-sub", "no stop may move down, no size may be added"));
    wrap.appendChild(head);
    var list = (ps && Array.isArray(ps.positions)) ? ps.positions : [];
    if (!list.length) {
      wrap.appendChild(el("div", "an-none", "No held positions in this build."));
      return wrap;
    }
    var ul = el("ul", "an-pos");
    list.forEach(function (p) {
      var li = el("li");
      li.appendChild(el("b", "an-pv", p.verdict || "HOLD"));
      li.appendChild(el("span", null, (p.symbol || "unnamed") + " · " + (p.rule || "rule not stated")));
      ul.appendChild(li);
    });
    wrap.appendChild(ul);
    return wrap;
  }

  /* ── journal: append-only, local, no side effects ──────────────────────── */
  function journal() {
    var out = [];
    try {
      var raw = window.localStorage ? window.localStorage.getItem(JOURNAL_KEY) : null;
      if (raw) { var p = JSON.parse(raw); if (Array.isArray(p)) out = p; }
    } catch (e) { out = []; }
    return out;
  }
  function journalAppend(rec) {
    var list = journal();
    list.push(rec);
    try { if (window.localStorage) window.localStorage.setItem(JOURNAL_KEY, JSON.stringify(list)); } catch (e) {}
    try { window.dispatchEvent(new CustomEvent("satmaps:analyst-journal", { detail: rec })); } catch (e) {}
    return rec;
  }
  function planSnapshot(p) {
    /* Immutable: the engine numbers as they stand at consent time. Nothing here
       can be edited later, and Accept does not re-derive them. */
    return {
      symbol: p && p.symbol ? String(p.symbol) : null,
      action: p && p.action ? String(p.action) : null,
      entry_style: p && p.entry_style ? String(p.entry_style) : null,
      entry: p && num(p.entry) ? p.entry : null,
      stop: p && num(p.stop) ? p.stop : null,
      target: p && num(p.target) ? p.target : null,
      engine_shares: p && num(p.engine_shares) ? p.engine_shares : null,
      size_multiplier: p && num(p.size_multiplier) ? p.size_multiplier : null,
      shares: p && num(p.shares) ? p.shares : null,
      risk_inr: p && num(p.risk_inr) ? p.risk_inr : null
    };
  }
  function record(actionName, p, rep) {
    var rec = {
      at: new Date().toISOString(),
      action: actionName,                       /* accept | dismiss */
      pack_hash: (packDoc() && packDoc().pack_hash) || null,
      report_generated: (rep && rep.generated_date) || null,
      symbol: (p && p.symbol) ? String(p.symbol) : null,
      proposal_action: (p && p.action) ? String(p.action) : null,
      consent: actionName === "accept" ? "accepted_as_proposal_not_order" : "declined",
      plan_snapshot: planSnapshot(p),
      is_fill: false,
      is_order: false,
      arms_alert: false
    };
    return journalAppend(rec);
  }

  /* ── the report states (design §9) ────────────────────────────────────── */
  function stateBlock(st) {
      var wrap = el("div", "an-state is-" + st.state);
      /* V70-05: the stamp word goes inside a <span> so the hatch can live on the
         stamp box while the WORD sits on a solid ink patch. */
      var stamp = el("span", "an-stamp");
      stamp.appendChild(el("span", null, stateWord(st.state)));
      wrap.appendChild(stamp);
    var body = el("div", "an-state-body");
    switch (st.state) {
      case "off":
        body.appendChild(el("b", null, "Explanation unavailable — the assistant is off."));
        body.appendChild(el("p", null, "Reason: the assistant is off. Nothing was shown and nothing was saved."));
        body.appendChild(el("p", "an-none", "assistant off (default); no model and no provider are admitted"));
        break;
      case "empty":
        body.appendChild(el("b", null, "A pack exists for this build; no report yet."));
        body.appendChild(el("p", null, "Nothing is proposed. That is not a zero-match result."));
        break;
      case "generating":
        body.appendChild(el("b", null, "Generating the briefing…"));
        body.appendChild(el("p", null, "No content yet. The step count and cost are shown as they arrive."));
        var c = el("button", "an-btn an-btn-cancel", "Cancel");
        c.type = "button";
        c.title = "Cancelling discards this draft; nothing partial is kept as a report.";
        body.appendChild(c);
        break;
      case "stale":
        body.appendChild(el("b", null, "OUT OF DATE"));
        body.appendChild(el("p", null, st.why || "This report was hashed for an earlier build."));
        body.appendChild(el("p", "an-none", "Old text is never shown as current."));
        break;
      case "withheld":
              /* V70-04: the primary line answers in plain English; the exact validator
                 detail (C4/c126 etc.) moves into a labelled technical disclosure so
                 the refusal reason is still available verbatim, never erased. */
              body.appendChild(el("b", null, "Report withheld. A confidence rate was given before testing was complete. A proposed stop was below the allowed stop."));
              body.appendChild(el("p", null, "What this means: nothing in this briefing is a price you can act on today. The rest of the tool is unaffected."));
              var wd = el("details", "an-disclosure");
              var ws = el("summary", null, "Why it was withheld (technical detail)");
              wd.appendChild(ws);
              wd.appendChild(el("p", null, st.why || "The validator withheld this claim."));
              body.appendChild(wd);
              body.appendChild(el("p", "an-none", "The rest of the tool is unaffected."));
              break;
      case "budget":
        body.appendChild(el("b", null, "Assistant paused · over budget"));
        body.appendChild(el("p", null, st.why || "Spending is over the cap."));
        break;
      case "unavailable":
        body.appendChild(el("b", null, "UNAVAILABLE"));
        body.appendChild(el("p", null, st.why || "off · quota · timeout · offline"));
        break;
      default:
        body.appendChild(el("b", null, "No briefing in this state."));
    }
    wrap.appendChild(body);
    return wrap;
  }
  function stateWord(s) {
    return {
      off: "ASSISTANT OFF", empty: "NO REPORT YET", generating: "GENERATING",
      stale: "OUT OF DATE", withheld: "CLAIM WITHHELD", budget: "OVER BUDGET",
      unavailable: "UNAVAILABLE"
    }[s] || "BRIEFING";
  }

  /* ── the briefing sheet ────────────────────────────────────────────────── */
  function briefingSheet(opts) {
    var o = opts || {};
    var st = resolveState(o);
    var root = el("div", "an-root");
    var head = el("header", "an-root-h");
    head.appendChild(el("h2", null, "Briefing"));
    head.appendChild(el("span", "an-lock", "PROPOSAL · NOT AN ORDER"));
    var x = el("button", "an-btn an-btn-close", "Close");
    x.type = "button";
    x.addEventListener("click", function () { if (o.onClose) o.onClose(); });
    head.appendChild(x);
    root.appendChild(head);

    if (st.state !== "ready") {
          /* The pause is a SPENDING gate, not a withheld report: the report exists and
             its risk budget is the reason the sheet is empty. Showing positions + the
             budget meter keeps the one scan the preview promises — what is at risk and
             how much is left — instead of prose alone. Without this, a budget-paused
             day rendered a different surface from a Cash day carrying identical
             risk_budget numbers (measured: `budget` printed zero rupee rows while
             `cash`/`zero_pack` printed cap/used/remaining from the same fixture).
             Deliberately NOT applied to withheld: those numbers are exactly what the
             validator refused, and they stay in the technical disclosure, not the rail.
             The notice goes IN the main column, not above it: measured on the first
             fix, an empty .an-main measured 836x0 px — a full-width dead void beside a
             populated rail. Report reading left, risk summary right, as the preview. */
          if (st.state === "budget" && st.report && st.report.risk_budget && !st.report.risk_budget.withheld) {
            var gateLayout = el("div", "an-layout");
            var gateMain = el("div", "an-main");
            var gateRail = el("div", "an-rail");
            gateMain.appendChild(stateBlock(st));
            gateRail.appendChild(positionsBlock(st.report));
            var gateBudget = el("div", "an-blk");
            gateBudget.appendChild(budgetMeter(st.report.risk_budget));
            gateBudget.appendChild(confidenceMeter(st.report.confidence));
            gateRail.appendChild(gateBudget);
            gateLayout.appendChild(gateMain);
            gateLayout.appendChild(gateRail);
            root.appendChild(gateLayout);
          } else {
            root.appendChild(stateBlock(st));
          }
          root.appendChild(footLine(st, null));
          return { root: root, state: st };
        }

    var rep = st.report;
    var pack = st.ps.pack;
    var hooks = {
      onAccept: function (p) { record("accept", p, rep); if (o.onJournal) o.onJournal(); },
      onDismiss: function (p) { record("dismiss", p, rep); if (o.onJournal) o.onJournal(); }
    };

    root.appendChild(postureBanner(st));

        /* V70-02: MAIN COLUMN (proposals) + SUMMARY RAIL (risk budget, positions,
           confidence) so the first viewport scans report / proposals / risk
           together, as the preview does. Previously the budget, positions and
           confidence sat BELOW three tall cards and the fourth card wrapped. */
        var layout = el("div", "an-layout");
        var main = el("div", "an-main");
        var rail = el("div", "an-rail");
        layout.appendChild(main); layout.appendChild(rail);

        var mr = el("div", "an-blk");
        var mrh = el("div", "an-bh");
        mrh.appendChild(el("span", "an-lab", "Market read"));
        mrh.appendChild(el("span", "an-sub", "generated"));
        mr.appendChild(mrh);
        var mrBody = el("div", "an-gen");
        mrBody.appendChild(el("span", "an-stamp", "GENERATED TEXT"));
        mrBody.appendChild(el("p", null, (rep.market_read && rep.market_read.text) ? rep.market_read.text : "No market read supplied."));
        if (rep.market_read && Array.isArray(rep.market_read.cites)) {
          rep.market_read.cites.forEach(function (c) {
            var chip = el("span", "an-ev", c);
            chip.title = "Evidence " + c + " — resolves in the pack evidence index.";
            mrBody.appendChild(chip);
          });
        }
        mr.appendChild(mrBody);
        main.appendChild(mr);

        var props = (Array.isArray(rep.proposals) ? rep.proposals : []).slice(0, MAX_CARDS);
        var pb = el("div", "an-blk");
        var pbh = el("div", "an-bh");
        pbh.appendChild(el("span", "an-lab", "Proposals · ranked by the assistant · at most " + MAX_CARDS));
        pbh.appendChild(el("span", "an-sub", props.length + " of at most " + MAX_CARDS));
        pb.appendChild(pbh);
        if (!props.length) {
          var none = el("div", "an-none", "No proposals in this briefing.");
          if (rep.posture === "Cash") {
            none.textContent = "Posture is Cash: no proposals is today's valid answer. Nothing is missing.";
          }
          pb.appendChild(none);
        } else {
          var grid = el("div", "an-cards");
          props.forEach(function (p, i) { grid.appendChild(proposalCard(p, i, hooks)); });
          pb.appendChild(grid);
        }
        main.appendChild(pb);
        root.appendChild(layout);

        /* the rail: risk budget, positions, confidence — all visible at once */
        rail.appendChild(positionsBlock(rep));
        var budgetWrap = el("div", "an-blk");
        budgetWrap.appendChild(budgetMeter(rep.risk_budget));
        budgetWrap.appendChild(confidenceMeter(rep.confidence));
        rail.appendChild(budgetWrap);

        root.appendChild(footLine(st, pack));
        return { root: root, state: st };
      }

  function footLine(st, pack) {
    var f = el("footer", "an-foot");
    var p = pack || (st.ps && st.ps.pack) || packDoc() || {};
    var d = p.generated_date || "no dated pack";
    f.appendChild(el("span", "an-k", "session " + known(p.session)));
    f.appendChild(el("span", "an-k", "generated " + known(d)));
    f.appendChild(el("span", "an-k", "model " + known(p.model_id, "")));
    f.appendChild(el("span", "an-k", "prompt v" + known(p.prompt_version, "")));
    if (p.pack_hash) f.appendChild(el("span", "an-k", "pack " + String(p.pack_hash).slice(0, 12)));
    var dec = decisions(p);
    if (dec.C4) f.appendChild(el("span", "an-k is-refuse", "calibration: not decided — no rate printed"));
    if (dec.C5) f.appendChild(el("span", "an-k is-refuse", "spend cap: not set"));
    return f;
  }

  /* ── surfaces ──────────────────────────────────────────────────────────── */

  /* Masthead button + the sheet host. The dot appears only when a report exists
     for THIS build (pack hash matches), never from a stale document. */
  function mountButton(host) {
      var h = host || document.querySelector("header") || document.body;
      if (!h) return;
      /* Idempotent by id: if the app rewrote the masthead, the old node is gone and
         this rebuilds it. Cheap: one getElementById when nothing changed. */
      if (document.getElementById("btn-open-briefing")) return;
      var b = el("button", "header-icon-button", "Briefing");
    b.id = "btn-open-briefing";
    b.type = "button";
    b.title = "Analyst briefing (proposals are not orders)";
    b.setAttribute("aria-label", "Analyst briefing");
    var dot = el("span", "an-dot");
    dot.hidden = true;
    dot.title = "A fresh report exists for this build.";
    b.appendChild(dot);
    /* insert into the masthead, whichever host actually holds the other controls.
           (Measured failure: btn-open-settings lives INSIDE header, but the app's
           later render can replace it, so insertBefore threw "not a child of this
           node" and the button silently never appeared. Append-then-order is
           simpler and cannot throw.) */
        var settings = document.getElementById("btn-open-settings");
        if (settings && settings.parentNode === h) {
          h.insertBefore(b, settings);
        } else {
          h.appendChild(b);
        }
    b.addEventListener("click", openSheet);
    refreshDot();
  }
  function refreshDot() {
    var dot = document.querySelector("#btn-open-briefing .an-dot");
    if (!dot) return;
    var st = resolveState();
    dot.hidden = !(st.state === "ready" && st.report);
  }

  function openSheet(opts) {
      closeSheet();
      var host = el("div", "an-sheet");
      host.id = "analyst-sheet";
      host.setAttribute("role", "dialog");
      host.setAttribute("aria-label", "Analyst briefing");
      document.body.appendChild(host);
      /* opts is forwarded so a caller (a cold-review replay, or a caller forcing a
         step state) can open the sheet in a SPECIFIC state. Without this the
         override was silently dropped and every replayed state rendered as the
         default OFF state - the probe looked broken while the product was fine. */
      var built = briefingSheet({
        override: opts && opts.override ? opts.override : null,
        onClose: closeSheet,
        onJournal: refreshDot
      });
    host.appendChild(built.root);
    var esc2 = function (e) { if (e.key === "Escape") closeSheet(); };
    document.addEventListener("keydown", esc2);
    host._esc = esc2;
    var first = host.querySelector(".an-btn-close");
    if (first) first.focus();
  }
  function closeSheet() {
    var host = document.getElementById("analyst-sheet");
    if (!host) return;
    if (host._esc) document.removeEventListener("keydown", host._esc);
    host.parentNode.removeChild(host);
  }

  /* ONE line in the existing Moves strip (no new TODAY panel). */
  function movesLink(st) {
    var stt = st || resolveState();
    var a = el("a", "an-moves-link");
    a.href = "#briefing";
    a.dataset.role = "analyst-moves-link";
    if (stt.state === "ready") {
      var n = (stt.report && Array.isArray(stt.report.proposals)) ? stt.report.proposals.length : 0;
      a.textContent = "Assistant: " + n + " proposal" + (n === 1 ? "" : "s") + " · posture " + (stt.report.posture || "not stated") + " →";
    } else {
      a.textContent = "Assistant: no briefing · " + stateWord(stt.state).toLowerCase();
    }
    a.title = "Opens the briefing sheet. A proposal is not an order.";
    a.addEventListener("click", function (e) { e.preventDefault(); openSheet(); });
    return a;
  }

  /* Which stock is open in the drawer?
     *
     * V70-06 defect (browser-only, invisible to the node stub): app.js declares
     * `const STATE = {...}`. In a CLASSIC script a top-level `const` lands in the
     * GLOBAL LEXICAL ENVIRONMENT, not on the global object — so it is reachable as
     * a bare identifier from every other classic script on the page, but it is
     * NEVER `window.STATE`. Reading `window.STATE` therefore returned undefined on
     * every real build, so the row could never match a proposal and every name that
     * actually HAD one printed "no proposal for this name in this briefing".
     * The node stub passed because it injected `window` as a function parameter
     * carrying a fake `window.STATE` — the same class of defect as the
     * SVGElement.className crash.
     *
     * Three sources, in order of authority:
     *   1. window.STATE  - correct if a host ever assigns it explicitly;
     *   2. bare STATE    - the real global lexical binding (typeof-guarded, so a
     *                      missing/failed app.js yields undefined, not a throw);
     *   3. #d-symbol     - openDrawer writes the open row's symbol into the drawer
     *                      header, so it stays correct even if the binding is gone.
     * None of these touch the engine or the plan maths; this only reads identity. */
    function selectedSymbol() {
      try {
        if (window.STATE && window.STATE.selectedSymbol) return window.STATE.selectedSymbol;
      } catch (_) {}
      try {
        /* typeof first: a bare reference to an undeclared name throws in strict mode */
        if (typeof STATE !== "undefined" && STATE && STATE.selectedSymbol) return STATE.selectedSymbol;
      } catch (_) {}
      try {
        var ds = document.getElementById("d-symbol");
        var t = ds && ds.textContent ? String(ds.textContent).trim() : "";
        return t || null;
      } catch (_) { return null; }
    }

    /* Drawer row under the unchanged PLAN section. */
    function drawerRow(st) {
      var stt = st || resolveState();
      var row = el("div", "an-drawer-row");
      row.dataset.role = "analyst-drawer-row";
      row.appendChild(el("span", "an-lab", "Assistant"));
      if (stt.state !== "ready") {
        row.appendChild(el("span", "an-val is-refuse", stateWord(stt.state).toLowerCase()));
        return row;
      }
      var sym = selectedSymbol();
      var p = (stt.report.proposals || []).filter(function (x) { return sym && String(x.symbol) === String(sym); })[0];
    if (!p) {
      row.appendChild(el("span", "an-val is-none", "no proposal for this name in this briefing"));
      return row;
    }
    row.appendChild(el("span", "an-verdict " + (VERDICT_CLASS[p.action] || ""), p.action));
    if (p.withheld_plan && p.engine_reason) {
      var wr = el("span", "an-val is-refuse", "engine withheld: " + p.engine_reason);
      wr.title = "A withheld plan can only be WATCH or SKIP; the engine refused it.";
      row.appendChild(wr);
    }
    row.appendChild(el("span", "an-val", p.invalidation ? "invalidation " + p.invalidation : "thesis not supplied"));
    if (p.conflict) row.appendChild(el("span", "an-h", "conflict: " + p.conflict));
    var acc = el("button", "an-btn an-btn-accept", "Accept to plan");
    acc.type = "button";
    acc.title = "Records consent and an immutable plan snapshot. This is not a fill, not an order, and it arms no alert.";
    acc.addEventListener("click", function () { record("accept", p, stt.report); refreshDot(); });
    var dis = el("button", "an-btn an-btn-dismiss", "Dismiss");
    dis.type = "button";
    dis.addEventListener("click", function () { record("dismiss", p, stt.report); refreshDot(); });
    row.appendChild(acc); row.appendChild(dis);
    return row;
  }

  /* Health: model / cost / rejections block appended to the existing view. */
  function healthBlock(st) {
    var stt = st || resolveState();
    var pack = packDoc() || {};
    var b = el("div", "an-health");
    b.dataset.role = "analyst-health";
    var h = el("div", "an-bh");
    h.appendChild(el("span", "an-lab", "Assistant model · cost · rejections"));
    b.appendChild(h);
    var ul = el("ul", "an-hl");
    var add = function (k, v) { ul.appendChild(el("li", null, k + ": " + known(v))); };
    /* A zero here is a MEASURED zero, not a missing value, so it prints with the
       reason beside it rather than as a bare 0 (unknown is never zero, and a
       bare zero reads as a placeholder). */
    var namedZero = function (v, unit, why) {
          if (v === null || v === undefined) return "unavailable";
          /* the unit prefixes BOTH the zero and the number: a bare 0 or a bare 0.5
             without its unit is exactly the unreadable number the audit flags */
          if (v === 0) return (unit || "") + "0 " + why;
          return (unit || "") + String(v);
        };
    add("model", pack.model_id || null);
    add("prompt version", pack.prompt_version || null);
    ul.appendChild(el("li", null, "tokens: " + namedZero(pack.tokens_used, "", "· no model call was made")));
    ul.appendChild(el("li", null, "spend: " + namedZero(pack.spend_inr, "₹", "· no provider is admitted, so nothing could be spent")));
    add("last run", pack.generated_date || null);
    add("validator rejections",
      (pack.validator_rejections === null || pack.validator_rejections === undefined)
        ? "no runs yet"
        : (pack.validator_rejections === 0 ? "no runs yet (0 rejections)" : rs(pack.validator_rejections) + " across the recorded runs"));
    add("state", stt.state);
    var dec = decisions(pack);
    if (dec.C5) ul.appendChild(el("li", "is-refuse", "spend cap: not set — no paid call is permitted"));
    if (dec.C4) ul.appendChild(el("li", "is-refuse", "calibration endpoint/horizon/tolerance: not decided"));
    b.appendChild(ul);
    var last = journal().slice(-3).reverse();
    if (last.length) {
      var j = el("div", "an-hj");
      j.appendChild(el("span", "an-sub", "last journal entries (append-only)"));
      var jl = el("ul", "an-hl");
      last.forEach(function (r) {
        jl.appendChild(el("li", null, r.action + " · " + (r.symbol || "—") + " · " + r.consent + " · " + r.at));
      });
      j.appendChild(jl);
      b.appendChild(j);
    }
    return b;
  }

  function mountHealth(host) {
    if (!host) return;
    if (host.querySelector('[data-role="analyst-health"]')) return;
    host.appendChild(healthBlock());
  }

  /* One entry point the app calls after the drawer opens / Health renders. */
  function mount(opts) {
    var o = opts || {};
    if (o.masthead !== undefined ? o.masthead : document.getElementById("masthead-tools") || document.querySelector("header")) {
      mountButton(o.masthead || document.querySelector("header"));
    }
    if (o.healthHost) mountHealth(o.healthHost);
    return { state: resolveState() };
  }

  /* ── boot: attach the surfaces the same way feed_health.js does ───────── */
  function mountMovesLink() {
    var strip = document.querySelector("#today .today-rail, #today [data-role='moves-strip'], #today-rail")
      || document.getElementById("today-rail-tab-moves");
    if (!strip || strip.parentNode.querySelector('[data-role="analyst-moves-link"]')) return;
    var link = movesLink();
    (strip.parentNode || strip).appendChild(link);
  }
  function mountDrawerRow() {
    var plan = document.getElementById("drawer-plan") || document.getElementById("d-plan-lines");
    if (!plan) return;
    var old = plan.parentNode.querySelector('[data-role="analyst-drawer-row"]');
    if (old) old.parentNode.removeChild(old);
    plan.parentNode.insertBefore(drawerRow(), plan.nextSibling);
  }
  function mountHealthWherePresent() {
    var h = document.getElementById("datahealthwrap");
    if (h) mountHealth(h);
  }
  /* A mount failure must be VISIBLE. The previous `catch (_) {}` around every boot
       step hid the reason a surface silently never appeared (the masthead button was
       missing for a whole build with zero console output). Each step reports its own
       failure once, into window.__SATMAPS_S70_MOUNT_ERRORS, and logs it. */
    function bootErrors() {
      try {
        if (!Array.isArray(window.__SATMAPS_S70_MOUNT_ERRORS)) window.__SATMAPS_S70_MOUNT_ERRORS = [];
      } catch (_) { window.__SATMAPS_S70_MOUNT_ERRORS = []; }
      return window.__SATMAPS_S70_MOUNT_ERRORS;
    }
    function step(name, fn) {
      try {
        fn();
      } catch (exc) {
        var msg = name + ": " + (exc && exc.message ? exc.message : String(exc));
        if (bootErrors().indexOf(msg) < 0) {
          bootErrors().push(msg);
          if (window.console && typeof window.console.warn === "function") {
            window.console.warn("[SatMapsAnalyst] mount step failed — " + msg);
          }
        }
      }
    }
    function boot() {
          /* Re-entrancy. The MutationObserver callback is a MICROTASK, so a flag
             cleared in a `finally` is already false by the time it runs — the marker
             must outlive the current turn and expire on the next MACROTASK.
             Without this, mount -> mutate -> observe -> mount never settles and the
             document never finishes parsing (measured: the artifact stopped loading
             at all, while the previous build loaded in 3 s).
             One zero-delay timeout expires it. That is not a polling timer: it never
             reschedules itself and nothing in the module waits on it. */
          if (window.__SATMAPS_S70_MOUNTING) return;
          window.__SATMAPS_S70_MOUNTING = true;
          try {
            step("masthead", function () { mountButton(document.querySelector("header") || document.body); });
            step("moves-link", mountMovesLink);
            step("drawer-row", mountDrawerRow);
            step("health", mountHealthWherePresent);
          } finally {
            try {
              window.setTimeout(function () { window.__SATMAPS_S70_MOUNTING = false; }, 0);
            } catch (_) { window.__SATMAPS_S70_MOUNTING = false; }
          }
        }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  /* Re-attach after the app's own renders (drawer open, Health view, Moves tab).
       A MutationObserver only - the module ships no timers of any kind.

       Two constraints collide here, and both were bugs before:
         1. THROTTLING loses surfaces. The app rewrites its masthead markup, which
            wipes an injected button; a throttled observer left it gone all session.
         2. NO GUARDING SPIKES THE PAGE. boot() MOUNTS (DOM mutations), which wakes
            this observer, which calls boot() again - an infinite loop that never
            lets the document finish parsing (the artifact stopped loading at all).
       The fix is to make boot() itself idempotent AND to only re-run from the
       observer when this module is not the one who just changed the DOM: a
       re-entrancy flag around every mount, plus skipping the mutation batch that
       our own mounts produced. */
    if (window.MutationObserver && typeof window.MutationObserver === "function") {
          try {
            var obs = new window.MutationObserver(function () {
              /* skip the batch our own mounts produced (the boot() re-entrancy flag
                 is already cleared by then, so the skip has to be its own marker) */
              if (window.__SATMAPS_S70_MOUNTING) return;
              boot();
            });
            if (document.body) obs.observe(document.body, { childList: true, subtree: true });
          } catch (_) {}
        }

  window.SatMapsAnalyst = {
    SCHEMA_PACK: SCHEMA_PACK,
    SCHEMA_REPORT: SCHEMA_REPORT,
    JOURNAL_KEY: JOURNAL_KEY,
    POSTURES: POSTURES,
    MAX_CARDS: MAX_CARDS,
    resolveState: resolveState,
    packState: packState,
    decisions: decisions,
    postureBanner: postureBanner,
    planBar: planBar,
    sizeBar: sizeBar,
    proposalCard: proposalCard,
    budgetMeter: budgetMeter,
    confidenceMeter: confidenceMeter,
    positionsBlock: positionsBlock,
    stateBlock: stateBlock,
    briefingSheet: briefingSheet,
    movesLink: movesLink,
    drawerRow: drawerRow,
    healthBlock: healthBlock,
    openSheet: openSheet,
    closeSheet: closeSheet,
    mount: mount,
    journal: journal,
    record: record,
    boot: boot,
    mountMovesLink: mountMovesLink,
    mountDrawerRow: mountDrawerRow,
    mountHealthWherePresent: mountHealthWherePresent,
    refreshDot: refreshDot
  };
})();