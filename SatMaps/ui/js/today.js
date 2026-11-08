/* ui/js/today.js — the TODAY screen (Desk V2 §3, handoff Step 3).
 *
 * Desk V2 is ONE screen. TODAY answers "what is worth trading tonight" and every
 * other surface moves behind Explore. This module renders exactly the manifest
 * elements T0, T1, T2, T3, T4, P0, P1..P8, M0, M1..M6, R1, each carrying a
 * `data-el="<id>"` so desk_audit.cjs --manifest can prove nothing else is on the page.
 *
 * Rules this file follows without exception:
 *   - ONE number per concept, each with its window and n where it matters.
 *   - No "not computed": a missing input prints a stated reason or the empty state.
 *   - The P-row sentence is computed from window.planFor(row) (app.js) — the SAME
 *     reader the drawer uses (computeLevels + resolveEntryStyle + evaluateStockGates),
 *     so a row and its drawer cannot disagree (owner-gate audit 2026-09-27, item 6).
 *   - Words and Numbers differ in WORDING only, never in which facts are shown.
 */
"use strict";
(function () {
  const el = (tag, cls, txt) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt !== undefined && txt !== null) e.textContent = String(txt);
    return e;
  };
  const isNum = (v) => typeof v === "number" && isFinite(v);
  const pct = (v, d) => (isNum(v) ? (v >= 0 ? "+" : "") + v.toFixed(d === undefined ? 1 : d) + "%" : "—");
  const rupee = (v) => (isNum(v) ? "₹" + v.toFixed(2) : "—");
  const cr = (v) => (isNum(v) ? "₹" + v.toFixed(1) + " Cr" : "—");

  /* ── T2 · the fixed sentence table (Desk V2 §4.4), keyed dayColour x regime ──
   * 2026-09-27 (item 2, owner-gate audit): tools/mbi.py ships its OWN t2_sentence
   * table (window.MBI.t2_sentence), but that table is the PRE-REBUILD wording
   * ("Broad participation inside a bear tape…") — it was never updated when
   * DESK_V2_REBUILD_SPEC_2026-09-26.md §4.4 replaced it with the sizing/entry-style
   * table below. tools/mbi.py is out of scope for this pass (another agent owns
   * it), so this file no longer defers to window.MBI.t2_sentence and implements
   * §4.4 directly. Flagged for the breadth owner to sync tools/mbi.py's table so
   * the two cannot drift further. */
  const T2_TABLE = {
    GREEN_BEAR: "Early green; BEAR means 40% or fewer stocks with both a close and 50-session average are above that average: use half size, up to 3 new trades, strong-close entry (E2).",
    GREEN_OTHER: "Early green otherwise: normal size, up to 5 new trades, break-trigger entry (E1) or strong-close entry (E2).",
    STILL_GREEN: "Green state continues: normal size; do not chase an entry.",
    STILL_RED: "Red state continues: small size; retest-price entries only (E3).",
    RED_OR_WARNING: "Red day or warning: small size, at most 3 new trades, retest-price entries only (E3), or stay out.",
  };
  function t2Sentence(mbi, regime) {
    let body;
    if (!mbi) {
      body = "No rule-of-thumb sentence: market breadth indicator (MBI) data are unavailable in this build.";
    } else if (mbi.warning) {
      // a warning day (3+ red columns) always gets the defensive sentence,
      // whatever the nominal day colour.
      body = T2_TABLE.RED_OR_WARNING;
    } else if (mbi.dayColour === "RED") {
      body = mbi.carried ? T2_TABLE.STILL_RED : T2_TABLE.RED_OR_WARNING;
    } else if (mbi.dayColour === "GREEN") {
      body = mbi.carried ? T2_TABLE.STILL_GREEN : (regime === "BEAR" ? T2_TABLE.GREEN_BEAR : T2_TABLE.GREEN_OTHER);
    } else {
      // literal WHITE with no carried colour: only the very first computed
      // session can land here (mbi.py carries the prior colour forward, so a
      // later day is never bare "WHITE" — see tools/mbi.py mbi_day()).
      body = `No rule-of-thumb sentence for day WHITE in ${regime || "—"}: this first session has no prior day-colour match.`;
    }
    return body + " Rule of thumb; not validated. Entry styles: E1 breaks the trigger price, E2 needs a strong close, E3 waits for a fixed retest price.";
  }

  /* ── the manifest: every element TODAY is allowed to show ───────────────── */
  const MANIFEST = ["T0", "T1", "T2", "T3", "T4",
    "P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8",
    "M0", "M1", "M2", "M3", "M4", "M5", "M6", "R1"];

  function mbiTail() {
    const D = (typeof DATA !== "undefined") ? DATA : {};
    // mbiDays is emitted as a SIBLING of breadth in the payload, NOT inside it: the
    // key sits at the same level as "breadth"/"regime"/"rrg" (verified 2026-09-26 by
    // locating the key in the built file). The first version of this lookup read
    // DATA.breadth.mbiDays, so on a build carrying 60 computed MBI days TODAY
    // printed "market health not computed" and an EMPTY T1 row - a false absence
    // that both the DOM probe and the acceptance gate missed. Both paths are tried.
    const days = D.mbiDays || (D.breadth && D.breadth.mbiDays) || null;
    if (!days || !days.length) return null;
    return days[days.length - 1];
  }
  function mbiRecent(n) {
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const days = D.mbiDays || (D.breadth && D.breadth.mbiDays) || null;
    if (!days || !days.length) return [];
    return days.slice(-n);
  }
  function regimeSinceDate(D) {
    const r = D.regime || {};
    return r.flipSession || r.flip_session || null;
  }

  /* ── T0 · the market line: session, regime, the number that matters ──────── */
  function renderT0(host) {
    const row = el("div", "today-t0");
    row.setAttribute("data-el", "T0");
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const reg = (D.regime && (D.regime.regime || D.regime.label)) || "—";
    const regimeMeaning = reg === "BEAR"
      ? "BEAR: 40% or fewer evaluated stocks with both a close and 50-session average are above that average"
      : reg === "BULL"
        ? "BULL: 60% or more evaluated stocks with both a close and 50-session average are above that average"
        : reg === "CHOP"
          ? "CHOP: more than 40% but less than 60% of evaluated stocks with both a close and 50-session average are above that average"
          : "Market regime meaning unavailable";
    const mbi = mbiTail();
    const stamp = el("span", "today-t0-regime", reg);
    stamp.dataset.regime = String(reg).toUpperCase();
    row.appendChild(stamp);
    row.appendChild(el("span", "today-t0-regime-help", regimeMeaning));
    row.appendChild(el("span", "today-t0-session", "session " + (D.session || "—")));
    if (mbi) {
      row.appendChild(el("span", "today-t0-mbi",
        `market health ${mbi.dayColour}${mbi.carried ? " (carried)" : ""} · score ${mbi.score >= 0 ? "+" : ""}${mbi.score}` +
        (mbi.warning ? " · warning" : "")));
    } else {
      row.appendChild(el("span", "today-t0-mbi muted",
        "Market breadth indicator (MBI) data unavailable: no MBI days in this build."));
    }
    host.appendChild(row);
  }

  /* ── T1 · the market health headline ───────────────────────────────────────
   * Desk V2 §3 item 1 (owner-gate audit 2026-09-27): the old T1 printed six
   * ratio tiles ("+80% 10-day", "+302% movers") — those are RATIOS (count above
   * ÷ count below × 100), not percentage changes, and read as a market up 80%.
   * T1 is now exactly the spec's ONE line; the six-column detail moves into the
   * T4 `why ▸` popover below. */

  /* ── §6.2 D: MBI bullet charts (value vs threshold band) ─────────────────
     Thresholds mirror tools/mbi.py MBI_THRESHOLDS exactly - display only, no
     re-scoring. Hover title = value + rule. Fill steps left→right on load.
     T3 ribbon below remains the 20-day calendar heat strip (do not duplicate). */
  const MBI_BULLET_DEFS = {
    r10:  { label: "share above 10-day average",  name: "10-day average",      green: 75, red: 50, inclusive: false, domain: 150,
            rule: "green when ratio > 75; red when < 50 (above10/below10 × 100)" },
    r20:  { label: "share above 20-day average",  name: "20-day average",      green: 75, red: 50, inclusive: false, domain: 150,
            rule: "green when ratio > 75; red when < 50 (above20/below20 × 100)" },
    r50:  { label: "share above 50-day average", name: "50-day average",      green: 85, red: 60, inclusive: true,  domain: 150,
            rule: "green when ratio ≥ 85; red when < 60 (above50/below50 × 100)" },
    r200: { label: "share above 200-day average", name: "200-day average",     green: 85, red: 60, inclusive: true,  domain: 150,
            rule: "green when ratio ≥ 85; red when < 60 (above200/below200 × 100)" },
    nhnl: { label: "52-week highs vs lows", name: "52-week highs vs lows", green: null, red: null, inclusive: false, domain: null,
            rule: "green when NH ≥ 2×NL; red when NL > NH; else white" },
    r45:  { label: "big movers up vs down", name: "big up vs down days", green: 400, red: 50, inclusive: false, domain: 500, orange: true,
            rule: "orange (counts green) when ratio > 400; red when < 50; else white (up45/down45 × 100)" }
  };

  function mbiReducedMotion() {
    try {
      return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch (e) { return false; }
  }

  function paintMbiBullet(key, mbi, stepIndex) {
    const def = MBI_BULLET_DEFS[key];
    const cols = (mbi && mbi.cols) || {};
    const colours = (mbi && mbi.colours) || {};
    const reasons = (mbi && mbi.reasons) || {};
    const colour = colours[key] || "WHITE";
    const cell = el("div", "mbi-bullet hc-" + (
      (colour === "GREEN" || colour === "ORANGE") ? "up" : (colour === "RED" ? "down" : "neutral")
    ));
    cell.setAttribute("data-mbi-col", key);
    cell.setAttribute("data-el", "T1");

    const lab = el("div", "mbi-bullet-lab", def.label);
    cell.appendChild(lab);

    const track = el("div", "mbi-bullet-track");
    const w = 100; // percent track
    let value = null;
    let domainMax = def.domain || 100;
    let target = def.green;
    let tipValue = "";
    let miss = false;

    if (key === "nhnl") {
      const nh = cols.nhnlNh, nl = cols.nhnlNl;
      if (typeof nh === "number" && typeof nl === "number" && isFinite(nh) && isFinite(nl)) {
        value = nh;
        target = 2 * nl;
        domainMax = Math.max(nh, target, 10) * 1.15;
        tipValue = nh + " NH / " + nl + " NL (target 2×NL = " + target + ")";
      } else {
        miss = true;
        tipValue = "52-week NH/NL not available for this session";
      }
    } else {
      const raw = cols[key];
      if (typeof raw === "number" && isFinite(raw)) {
        value = raw;
        domainMax = Math.max(def.domain || 100, Math.ceil(Math.abs(raw) / 10) * 10, (def.green || 0) * 1.2);
        tipValue = (Math.round(raw * 100) / 100) + "";
      } else {
        miss = true;
        tipValue = "no value";
      }
    }

    const reasonBit = reasons[key] ? (" · " + reasons[key]) : "";
    cell.title = def.name + ": " + tipValue + " · " + def.rule + " · colour " + colour + reasonBit;

    if (miss) {
      track.classList.add("mbi-bullet-miss");
      track.appendChild(el("span", "mbi-bullet-miss-lab", "n/a"));
      cell.appendChild(track);
      const valEl = el("div", "mbi-bullet-val", "—");
      cell.appendChild(valEl);
      return cell;
    }

    // threshold bands as % of track (red / white / green zones) for ratio cols
    if (key !== "nhnl" && def.red != null && def.green != null) {
      const redPct = Math.min(100, (def.red / domainMax) * 100);
      const greenPct = Math.min(100, (def.green / domainMax) * 100);
      const bandRed = el("i", "mbi-band mbi-band-red");
      bandRed.style.left = "0%";
      bandRed.style.width = redPct + "%";
      const bandWhite = el("i", "mbi-band mbi-band-white");
      bandWhite.style.left = redPct + "%";
      bandWhite.style.width = Math.max(0, greenPct - redPct) + "%";
      const bandGreen = el("i", "mbi-band mbi-band-green");
      bandGreen.style.left = greenPct + "%";
      bandGreen.style.width = Math.max(0, 100 - greenPct) + "%";
      track.appendChild(bandRed);
      track.appendChild(bandWhite);
      track.appendChild(bandGreen);
    } else if (key === "nhnl" && target != null) {
      // pale target zone from 0..target, green beyond
      const tPct = Math.min(100, (target / domainMax) * 100);
      const bandLo = el("i", "mbi-band mbi-band-white");
      bandLo.style.left = "0%";
      bandLo.style.width = tPct + "%";
      const bandHi = el("i", "mbi-band mbi-band-green");
      bandHi.style.left = tPct + "%";
      bandHi.style.width = Math.max(0, 100 - tPct) + "%";
      track.appendChild(bandLo);
      track.appendChild(bandHi);
    }

    const fill = el("i", "mbi-bullet-fill");
    const fillPct = Math.max(0, Math.min(100, (Math.max(0, value) / domainMax) * 100));
    fill.style.setProperty("--mbi-fill", fillPct + "%");
    fill.setAttribute("data-step", String(stepIndex));
    if (mbiReducedMotion()) fill.classList.add("no-motion");
    track.appendChild(fill);

    if (target != null && isFinite(target)) {
      const mark = el("i", "mbi-bullet-mark");
      mark.style.left = Math.max(0, Math.min(100, (target / domainMax) * 100)) + "%";
      track.appendChild(mark);
    }

    cell.appendChild(track);
    const valStr = (key === "nhnl")
      ? (Math.round(value) + "")
      : (Math.abs(value) >= 100 ? Math.round(value) + "" : (Math.round(value * 10) / 10) + "");
    cell.appendChild(el("div", "mbi-bullet-val", valStr));
    return cell;
  }

  /* ── §6.2 F: participation waffle 10×10 ─────────────────────────────────
     Cells = rounded % from breadth.series.above{20,50,200}dma tail. Hover a
     filled cell shows "N of 100 ≈ pct% above … DMA". No invented ranks. */
  function lastSeriesPct(series) {
    if (!series || !series.length) return null;
    for (let i = series.length - 1; i >= 0; i--) {
      const v = series[i];
      if (typeof v === "number" && isFinite(v)) return v;
    }
    return null;
  }

  function paintParticipationWaffles(host) {
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const series = (D.breadth && D.breadth.series) || {};
    const specs = [
      { key: "above20dma", label: "above 20 DMA", short: "20" },
      { key: "above50dma", label: "above 50 DMA", short: "50" },
      { key: "above200dma", label: "above 200 DMA", short: "200" }
    ];
    const wrap = el("div", "today-waffles");
    wrap.setAttribute("data-el", "participation-waffle");
    wrap.setAttribute("aria-label", "Participation - share of names above 20/50/200 DMA");
    let any = false;
    specs.forEach((sp, si) => {
      const pct = lastSeriesPct(series[sp.key]);
      const card = el("div", "today-waffle");
      card.setAttribute("data-waffle", sp.key);
      if (pct === null) {
        card.appendChild(el("div", "today-waffle-lab muted", sp.label + " · not in payload"));
        wrap.appendChild(card);
        return;
      }
      any = true;
      const filled = Math.max(0, Math.min(100, Math.round(pct)));
      const lab = el("div", "today-waffle-lab", sp.label + " · " + (Math.round(pct * 10) / 10) + "%");
      card.appendChild(lab);
      const grid = el("div", "today-waffle-grid");
      grid.setAttribute("role", "img");
      grid.setAttribute("aria-label", filled + " of 100 names above " + sp.short + " DMA");
      for (let i = 0; i < 100; i++) {
        const cell = el("i", i < filled ? "w-on" : "w-off");
        cell.style.setProperty("--w-delay", (si * 30 + i * 3) + "ms");
        if (mbiReducedMotion()) cell.classList.add("no-motion");
        cell.title = (i < filled)
          ? ((i + 1) + " of 100 ≈ " + filled + "% " + sp.label)
          : (filled + " of 100 filled · " + sp.label);
        grid.appendChild(cell);
      }
      card.appendChild(grid);
      wrap.appendChild(card);
    });
    if (!any) {
      wrap.appendChild(el("div", "muted", "Participation series (above20/50/200dma) not present in this build."));
    }
    host.appendChild(wrap);
  }


  function renderT1(host) {
    const wrap = el("div", "today-t1");
    wrap.setAttribute("data-el", "T1");
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const mbi = mbiTail();
    if (!mbi) {
      wrap.appendChild(el("div", "muted", "Market breadth indicator (MBI) data unavailable: this payload has no MBI days."));
      host.appendChild(wrap);
      return;
    }
    const colours = mbi.colours || {};
    const keys = ["r10", "r20", "r50", "r200", "nhnl", "r45"];
    // §4.1: ORANGE (the 4.5R column above its upper band) counts as green.
    const nGreen = keys.reduce((n, k) => {
      const c = colours[k] || "WHITE";
      return n + ((c === "GREEN" || c === "ORANGE") ? 1 : 0);
    }, 0);
    const reg = (D.regime && (D.regime.regime || D.regime.label)) || "—";
    const since = regimeSinceDate(D);
    wrap.classList.add("day-" + String(mbi.dayColour || "white").toLowerCase());
    const line = el("span", "today-t1-line",
      `${mbi.dayColour || "—"} DAY${mbi.warning ? " (warning)" : ""} · Health ${nGreen} of 6 green · ${reg}${since ? " since " + since : ""}`);
    wrap.appendChild(line);
    // §6.2 D — six MBI health columns as bullet charts (value vs threshold band).
    // Thresholds = tools/mbi.py MBI_THRESHOLDS. Same `colours` the why? table uses.
    // T3 ribbon below is the 20-day calendar heat strip (integrate, do not duplicate).
    const names = { r10: "10-day average", r20: "20-day average", r50: "50-day average",
      r200: "200-day average", nhnl: "52-week highs vs lows", r45: "big up vs down days" };
    const health = el("div", "today-t1-health today-t1-bullets");
    health.setAttribute("data-el", "T1");
    health.setAttribute("aria-label", "Market health bullet charts - six MBI columns");
    keys.forEach((k, ki) => {
      health.appendChild(paintMbiBullet(k, mbi, ki));
    });
    wrap.appendChild(el("div", "muted", "Each bar compares a share of stocks with its threshold: the four averages count stocks above them, the other two count 52-week highs versus lows and big up versus down days."));
    wrap.appendChild(health);

    // T4 · `why ▸` — the 6-column detail table, otherwise nowhere on the page.
    const why = el("button", "today-t4-btn", "why ▸");
    why.type = "button";
    why.setAttribute("data-el", "T4");
    why.setAttribute("aria-expanded", "false");
    const pop = el("div", "today-t4-pop");
    pop.hidden = true;
    const table = document.createElement("table");
    keys.forEach((k) => {
      const c = colours[k] || "WHITE";
      const tr = document.createElement("tr");
      const tdName = el("td", null, names[k]);
      const tdCol = el("td", "col-" + c.toLowerCase(), c);
      if (mbi.reasons && mbi.reasons[k]) tr.title = mbi.reasons[k];
      tr.appendChild(tdName);
      tr.appendChild(tdCol);
      table.appendChild(tr);
    });
    pop.appendChild(table);
    why.addEventListener("click", () => {
      pop.hidden = !pop.hidden;
      why.setAttribute("aria-expanded", pop.hidden ? "false" : "true");
    });
    wrap.appendChild(why);
    wrap.appendChild(pop);
    host.appendChild(wrap);

    // T3 · the 20-session day-colour ribbon (replaces the regime clock here).
    const ribbon = el("div", "today-t3 today-t3-heat");
    ribbon.setAttribute("data-el", "T3");
    ribbon.setAttribute("aria-label", "20-day calendar heat strip - day colour");
    const recent = mbiRecent(20);
    if (!recent.length) {
      ribbon.appendChild(el("span", "muted", "no day-colour history in this build"));
    } else {
      recent.forEach((d, ri) => {
        const cell = el("span", "today-t3-cell t3-" + String(d.dayColour || "white").toLowerCase());
        cell.style.setProperty("--t3-delay", (ri * 40) + "ms");
        if (mbiReducedMotion()) cell.classList.add("no-motion");
        if (d.carried) cell.classList.add("t3-carried");
        if (d.warning) cell.classList.add("t3-warning");
        cell.title = `${d.date || "—"} · ${d.dayColour || "—"}${d.carried ? " (carried)" : ""} · score ${d.score >= 0 ? "+" : ""}${d.score}${d.warning ? " · warning" : ""}`;
        ribbon.appendChild(cell);
      });
    }
    host.appendChild(ribbon);
  }

  /* ── T2 · the one sentence ─────────────────────────────────────────────── */
  function renderT2(host) {
    const row = el("div", "today-t2");
    row.setAttribute("data-el", "T2");
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const mbi = mbiTail();
    const reg = (D.regime && (D.regime.regime || D.regime.label)) || "CHOP";
    const words = (typeof STATE !== "undefined" && STATE.mode === "beginner");
    row.textContent = t2Sentence(mbi, reg);
    if (!words) row.classList.add("num");
    host.appendChild(row);
  }

  /* ── house-family short names (item 3) ─────────────────────────────────── */
  const FAMILY_SHORT = {
    EP: "EP", EP_DELAYED: "EP", EP_LONG_BASE: "EP",
    FLAT_BASE_CHEAT: "Breakout", BASE_ON_BASE: "Breakout", SQUEEZE: "Breakout",
    SHAKEOUT_TIGHT: "Breakout", ANTS: "Breakout", MB4: "Breakout",
    MA_PULLBACK: "Pullback", MA_RECLAIM: "Pullback", HVC_RECLAIM: "Pullback",
    AVWAP_PP: "Pullback", POST_BREAKOUT_PULLBACK: "Pullback", UNDERCUT_RALLY: "Pullback",
  };
  function familyShort(code) {
    if (!code) return "Other";
    if (/^IPO/.test(code)) return "IPO";
    return FAMILY_SHORT[code] || "Other";
  }

  /* ── §6.2 "Chart weight + risk bar" plan mini-chart (owner 2026-09-28): thick
   * day-columns replace the thin close-to-close line ("thick bar charts rather
   * than line charts all over the cards... some font overlap happening"), and
   * the trigger/stop lines become shaded horizontal bands with a solid 2px edge
   * instead of dashed hairlines. Full rail width x 36px, last 20 closes, scaled
   * into the SAME min/max domain as before (so a trigger/stop outside the
   * recent range still draws). `lv` is the SAME planFor(row).lv the plan
   * sentence reads (item 5/6), so the chart and the sentence never disagree.
   * Column colour is by day-over-day close direction (no new field: same
   * closes array as before); column height is the close level itself, same
   * domain the old line used — read-only, no plan/level maths added. ──────── */
  function sparklineSvg(row, lv) {
    let candles = [];
    try { candles = (typeof getStockCandles === "function") ? getStockCandles(row) : []; } catch (e) { candles = []; }
    if (!candles || !candles.length) return null;
    // candle shape is [date, high, low, close, ...] — see app.js getStockCandles
    // callers (e.g. the close-range gate read at evaluateStockGates).
    const closes = candles.slice(-20).map((c) => c && c[3]).filter(isNum);
    if (closes.length < 2) return null;
    const w = 200, h = 36;
    let lo = Math.min.apply(null, closes), hi = Math.max.apply(null, closes);
    const levels = [];
    if (lv && isNum(lv.pivot)) levels.push(lv.pivot);
    if (lv && isNum(lv.stop)) levels.push(lv.stop);
    if (levels.length) {
      lo = Math.min(lo, Math.min.apply(null, levels));
      hi = Math.max(hi, Math.max.apply(null, levels));
    }
    const span = (hi - lo) || 1;
    const y = (v) => (h - ((v - lo) / span) * h);
    const n = closes.length;
    const slot = w / n;
    const barW = Math.max(1, slot - 2); // 2px gap between columns, bar >= 60% of slot for n<=20
    const bars = closes.map((v, i) => {
      const x = i * slot + (slot - barW) / 2;
      const top = y(v);
      const barH = Math.max(0.5, h - top);
      const dir = i === 0 ? "flat" : (v >= closes[i - 1] ? "up" : "down");
      return `<rect class="p-chart-col p-chart-col-${dir}" x="${x.toFixed(1)}" y="${top.toFixed(1)}" width="${barW.toFixed(1)}" height="${barH.toFixed(1)}"/>`;
    }).join("");
    // Shaded band + solid 2px edge for trigger/stop (replaces dashed lines).
    const band = (v, edgeCls, bandCls) => {
      const yy = y(v);
      const bandH = 4;
      return `<rect class="p-chart-band ${bandCls}" x="0" y="${(yy - bandH / 2).toFixed(1)}" width="${w}" height="${bandH}"/>` +
        `<line class="p-chart-edge ${edgeCls}" x1="0" y1="${yy.toFixed(1)}" x2="${w}" y2="${yy.toFixed(1)}"/>`;
    };
    let lines = "";
    if (lv && isNum(lv.pivot)) lines += band(lv.pivot, "p-chart-trigger-edge", "p-chart-trigger-band");
    if (lv && isNum(lv.stop)) lines += band(lv.stop, "p-chart-stop-edge", "p-chart-stop-band");
    return `<svg class="p-spark p-chart" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true" focusable="false">` +
      bars + lines +
      `</svg>`;
  }

  /* ── P0 · the plan rows ────────────────────────────────────────────────── */
  function focusRows() {
    try {
      if (typeof fzMembers === "function") {
        const m = fzMembers();
        if (m && m.length) return m;
      }
    } catch (e) { /* fall through to the payload */ }
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const z = D.fzZone || {};
    const names = (z.names && z.names.length) ? z.names : ((z.members || []).map((m) => m.s || m));
    const rows = (typeof DATA !== "undefined" && Array.isArray(DATA.rows)) ? DATA.rows : [];
    return (names || []).map((n) => {
      const sym = (n && n.s) ? n.s : n;
      const row = rows.find((r) => r && r.s === sym);
      return row ? { row, rank: 0 } : null;
    }).filter(Boolean);
  }

  // item 5/6 (owner-gate audit 2026-09-27): the ONE plan sentence, read from
  // window.planFor(row) (app.js) — the SAME resolveEntryStyle + computeLevels +
  // evaluateStockGates call the drawer makes, so a row's TODAY sentence and its
  // own drawer can never disagree (DIVGIITTS: TODAY sized 32 sh / ₹1,750 risk
  // while the drawer said withheld — same row, two different reads of the plan).
  function planSentence(row, words) {
    const p = (typeof window.planFor === "function") ? window.planFor(row) : null;
    if (!p) {
      return words ? "Plan not available in this build." : "plan n/a";
    }
    if (p.withheld) {
      const reason = p.withheldReason || "the quality gate disarmed this plan";
      return `Plan withheld — ${reason}.`;
    }
    const lv = p.lv;
    const trig = lv && isNum(lv.pivot) ? rupee(lv.pivot) : "—";
    const stop = lv && isNum(lv.stop) ? rupee(lv.stop) : "—";
    if (!lv || !isNum(lv.shares)) {
      return words ? `No tradeable size at these levels (trigger ${trig}, stop ${stop}).`
        : `No size at trigger ${trig} / stop ${stop}.`;
    }
    const risk = isNum(lv.riskRupees) ? Math.round(lv.riskRupees) : null;
    const riskTxt = risk === null ? "—" : "₹" + risk;
    const style = p.style || lv.entryStyle;
    const maxTxt = (style === "E2" && isNum(lv.entryPrice)) ? rupee(lv.entryPrice) : trig;
    if (words) {
      if (style === "E1") return `Plan: entry above ${trig}, stop ${stop}, about ${lv.shares} shares, risk ${riskTxt}.`;
      if (style === "E3") return `Plan: buy only if the price comes back down to ${trig}. Do not buy above it. Stop ${stop}, about ${lv.shares} shares, risk ${riskTxt}.`;
      return `Plan: entry after a strong close above ${trig} (maximum ${maxTxt}), stop ${stop}, about ${lv.shares} shares, risk ${riskTxt}.`;
    }
    if (style === "E1") return `Buy when the price breaks above ${trig}. Stop ${stop}. ${lv.shares} shares. Risk ${riskTxt}. (Plan style E1.)`;
    if (style === "E3") return `Buy only at ${trig} — a limit order at that price. Stop ${stop}. ${lv.shares} shares. Risk ${riskTxt}. (Plan style E3.)`;
    return `Buy after a strong close above ${trig}, never above ${maxTxt}. Stop ${stop}. ${lv.shares} shares. Risk ${riskTxt}. (Plan style E2.)`;
  }

  /* ══ "Moves worth inspection" — consolidated spec §4 D1/D1a/D1c ═══════════════
     Sits BEFORE "Plans tonight". Shows what is MOVING, ranked on two visible axes,
     independently of whether a plan exists. It deliberately does NOT carry a data-el
     (it is not one of the TODAY manifest elements), and it calls planFor() only AFTER
     ranking, to label plan state — a refused plan annotates the row, it never removes
     it. No stop, size, gate or `Plans tonight` output is touched. */
  function renderDiscovery(host) {
    if (typeof window.discoveryModel !== "function") return;
    let m;
    try { m = window.discoveryModel(); } catch (e) { return; }
    if (!m || !m.all || !m.all.length) return;

    const head = el("div", "today-disc-head");
    head.appendChild(el("b", null, "Moves worth inspection"));
    head.appendChild(el("span", "muted",
      /* V1-C (2026-10-07, amateur-comprehension pass): this was the middle-dot chain
         "N moves · as of D · observed, not validated". The two disclosures are pinned
         by spec D1c and checked by tools/sb_verify_d1c.cjs ("as of <date>" and
         "observed, not validated"), so both stay verbatim — now as sentences, with one
         plain gloss of what "not validated" means. */
      `${m.all.length} moves, as of ${m.session || "—"}. Observed, not validated. These are readings the tool took, not results it has tested.`));
    host.appendChild(head);

    /* ── the multi-clock momentum glyph (spec `:158`: "c7/c21/c63/c126 as 4 radial
       or bar ticks"). Four vertical bars on a shared zero baseline, one per window,
       drawn from the row's own c7/c21/c63/c126. Rules this obeys:
         · a bar's height is proportional to that window's |return| relative to the
           row's own largest window — it is a WITHIN-ROW comparison, so two rows are
           never visually compared on absolute scale (that would smuggle in a
           cross-row "strength" grade the spec does not authorise);
         · up bars take --up, down bars --down; colour never carries the value alone
           because the bar height encodes it too;
         · a window the payload does not carry renders as an explicit "no data" tick,
           never as a flat/zero bar, because "Missing data are unknown, never counted
           as passing" (spec D1c) and 0% is a real, different value;
         · c126 is genuinely absent for young listings, so the hatch appears often and
           that is the honest reading.
       Every number here is read from the model; nothing is recomputed. */
    const clockGlyph = (x) => {
      const wins = [["c7", x.c7], ["c21", x.c21], ["c63", x.c63], ["c126", x.c126]];
      if (x.kind === "theme") return null;   // a theme has no single c-window row
      const drawn = wins.filter(([, v]) => typeof v === "number" && isFinite(v));
      if (!drawn.length) return null;
      const peak = Math.max(...drawn.map(([, v]) => Math.abs(v)));
      const wrap = el("span", "disc-clocks");
      wrap.title = wins.map(([k, v]) =>
        `${k}: ${(typeof v === "number" && isFinite(v)) ? (v >= 0 ? "+" : "") + v + "%" : "not carried by this payload"}`).join(" · ");
      wins.forEach(([k, v]) => {
        const has = (typeof v === "number" && isFinite(v));
        const bar = el("i", "disc-clock" + (has ? (v >= 0 ? " up" : " down") : " na"));
        /* 3px minimum so a genuinely tiny window still reads as a tick, not a gap.
           If EVERY window is 0 the peak is 0, and `Math.abs(v)/peak` would be NaN —
           fall back to the 3px floor so a real 0% renders as a minimal up/down tick
           rather than a full-height bar (height must never contradict the class). */
        const h = (has && peak > 0) ? Math.max(3, Math.round(Math.abs(v) / peak * 18))
          : (has ? 3 : 8);
        bar.style.height = h + "px";
        wrap.appendChild(bar);
        bar.setAttribute("aria-hidden", "true");
      });
      return wrap;
    };

    const draw = (list, listHost) => {
      listHost.innerHTML = "";
      list.forEach((x) => {
        const row = el("div", "disc-row" + (x.kind === "theme" ? " disc-theme" : ""));
        // ── identity + reason badges (both kept when a name qualifies in two lanes)
        const t1 = el("div", "disc-top");
        if (x.kind === "theme") {
          /* Reference row anatomy (screens/01b): lane badge FIRST, then the entity.
             The strongest-two-reasons cap (D1a :59, DEC D9) still holds — lane pill +
             thrust pill — with the eligible count folded into the lane pill; the full
             set stays in the row tooltip and the D2 receipt. */
          t1.appendChild(el("span", "disc-badge disc-burst", `BURST ${x.burstN}/${x.burstNMembers}`));
          const b = el("span", "disc-sym", String(x.name).toUpperCase());
          b.title = `${x.grain || "theme"} · ${x.burstN} of ${x.burstNMembers} members ≥3× volume`;
          t1.appendChild(b);
        } else if (x.kind === "ipo") {
          /* Lane C — fresh listing. Its inputs are age-matched (since-first-close return,
             3-session turnover, pattern state) because a name 13 sessions old has no c63.
             The builder's blockingReason is shown in a compact STATUS line, never as a reason to
             hide the row. */
          t1.appendChild(el("span", "disc-badge disc-ipo", "FRESH LISTING"));
          const b = el("span", "disc-sym", x.sym);
          b.title = `listed ${x.listed || "unknown"} · ${x.ageSessions === null ? "age unknown" : x.ageSessions + " sessions"}`
            + (x.blockingReason ? ` · blockingReason ${x.blockingReason}` : "");
          t1.appendChild(b);
          if (x.stage || x.blockingReason) {
            const humanize = (value) => String(value).replace(/([a-z0-9])([A-Z])/g, "$1 $2")
              .replace(/[_-]+/g, " ").toLowerCase();
            const statusParts = [];
            if (x.stage) statusParts.push(humanize(x.stage));
            if (x.blockingReason) statusParts.push(humanize(x.blockingReason));
            const status = el("span", "disc-ipo-status", statusParts.join(" · "));
            status.title = `stage=${x.stage || "unknown"}; blockingReason=${x.blockingReason || "none"}`
              + (x.patternNote ? `; patternNote=${x.patternNote}` : "")
              + " — fresh-listing status annotates this observation; it does not remove the row.";
            t1.appendChild(status);
          }
        } else {
          t1.appendChild(el("span", "disc-badge disc-leader", "TREND"));
          const b = el("span", "disc-sym", x.sym);
          b.title = x.setups && x.setups.length ? "setups: " + x.setups.join(", ") : "no setup tag on this row";
          t1.appendChild(b);
          if (!x.setups || !x.setups.length) {
            t1.appendChild(el("span", "disc-badge disc-dim", "no setup tag"));
          }
          /* Constraint labels stay (spec: circuit/T2T remain labelled) but are never
             duplicated: the builder can carry the same constraint in two fields. The 2%
             codes share one cautious display label because the builder currently infers
             this band; preserve the original field/tag text in the hover disclosure. */
          const warnSeen = new Set();
          const warnLabelSeen = new Set();
          const warningLabels = [];
          const warningDetails = [];
          const warnLabels = {
            T2T: "Trade-to-trade",
            COLLAR_2PCT: "inferred 2% band",
            CIRCUIT_2PCT: "inferred 2% band",
            CIRCUIT_5PCT: "reported 5% band · lock unverified",
            CIRCUIT_LADDER: "Circuit ladder",
            UC_RISK: "Upper-circuit risk",
            LC_RISK: "Lower-circuit risk",
            LOW_LIQUIDITY: "Low liquidity",
            ILLIQUID: "Illiquid",
          };
          const warnBadge = (label) => {
            const raw = String(label).trim();
            const k = raw.toUpperCase();
            if (!k || warnSeen.has(k)) return;
            warnSeen.add(k);
            const displayLabel = warnLabels[k] || "Other constraint";
            if (!warnLabelSeen.has(displayLabel)) {
              warnLabelSeen.add(displayLabel);
              warningLabels.push(displayLabel);
            }
            warningDetails.push(`Reported constraint tag: ${raw}`);
          };
          if (x.isT2T) warnBadge("T2T");
          if (x.circuit && x.circuit !== "NONE") warnBadge(String(x.circuit));
          (x.hazards || []).slice(0, 2).forEach((h) => warnBadge(String(h)));
          /* Liquidity is a LABEL, not a filter (discovery brief: "a ₹5Cr liquidity floor …
             is not alpha"; spec D1c: "Plan refusal, liquidity, circuit and T2T are explicit
             overlays, not proof that the move lacks quality"). A thin mover stays in the
             list and states its turnover, so the reader can judge it — the same ₹5 Cr
             provisional floor the Focus Zone uses, surfaced instead of silently applied. */
          if (x.adtvCr !== null && x.adtvCr < 5) {
            warningLabels.push(`thin ₹${x.adtvCr.toFixed(2)}Cr`);
            warningDetails.push("20-day average daily traded value below the ₹5 Cr provisional floor. "
              + "This is an execution/liquidity constraint on position size — it is NOT a "
              + "statement that the move lacks quality, and it does not remove the row.");
          }
          if (warningLabels.length) {
            const warnings = el("span", "disc-warn-line", warningLabels.join(" · "));
            warnings.title = warningDetails.join("\n");
            t1.appendChild(warnings);
          }
        }
        /* Lane-state marker is now the dashed STAMP at the foot of the row (reference
           01b: `OBSERVED · NOT VALIDATED`); it renders after the facts line below. */

        /* Near-filter marker (S-03, 2026-09-29): this row is in the FULL LIST only —
           its lane predicate passed but the provisional display filter did not. The
           row states its own exclusion reason instead of being silently truncated. */
        if (x.near) {
          const nb = el("span", "disc-badge disc-dim disc-near", x.nearReason || "below strip filter");            nb.title = "The row passed the shortlist check: a valid 63-session return and a rising Stage 2. " +
              "It missed the display filter (3 of 3 checks and a 3-month rank of 90 or more). " +
              "The filter is provisional. The row stays in the full list.";
          t1.appendChild(nb);
        }

        /* Right side of the flag (reference 01b): the new/moved marker + the multi-clock
           momentum glyph. S-05 (spec :72) — new / moved up / moved down vs the previous
           published artifact. DATA.discPrev exists ONLY when the builder was given
           --prev-strip; without it the marker is an explicit UNKNOWN, never invented
           ("no comparison" is not "no change"). Position = the row's place in the FULL
           ordered list of its artifact. Theme keys are "T:" + name, stock/IPO keys
           "S:" + symbol — a theme and a symbol can never collide. */
        const right = el("div", "disc-right");
        const dp = (typeof DATA !== "undefined" && DATA && DATA.discPrev) ? DATA.discPrev : null;
        try {
          if (dp && dp.rank) {
            const key = ((x.kind === "theme") ? "T:" : "S:") +
              String((x.kind === "theme") ? x.name : x.sym).trim().toUpperCase();
            const curPos = m.all.indexOf(x) + 1;
            const pv = dp.rank[key];
            let mv = null;
            if (curPos > 0 && pv === undefined) {
              mv = el("span", "disc-badge disc-move disc-new", "NEW");
            } else if (curPos > 0 && pv !== curPos) {
              const d = pv - curPos;
              mv = el("span", "disc-badge disc-move " + (d > 0 ? "disc-up" : "disc-down"),
                d > 0 ? "▲" + d : "▼" + (-d));
            }
            if (mv) {
              mv.title = `vs ${dp.session || "previous session"} (${dp.source || "previous artifact"}): ` +
                `was #${pv === undefined ? "not on the list" : pv}, now #${curPos}.`;
              right.appendChild(mv);
            }
          } else {
            const unk = el("span", "disc-compare-unknown", "no prior diff");
            unk.title = "No previous published strip exists to diff against — new/moved state is unknown, not 'no change'.";
            right.appendChild(unk);
          }
        } catch (_) { /* a missing comparison never blocks a row */ }
        if (x.kind !== "theme") {
          const clocks = clockGlyph(x);
          if (clocks) right.appendChild(clocks);
        }
        t1.appendChild(right);

        /* plan state annotates line 3 (reference 01b: `plan: forming (BASE_ON_BASE) ·`),
           never the flag. planFor() is called HERE, after ranking. Print the row's OWN
           vocabulary and keep `unknown` distinct from `no ticket`: "the payload carries
           no stage/plan family" and "there is no plan" are different facts and must not
           collapse into one label (spec §4 D1c). */
        let planTxt = null;
        try {
          if (x.kind === "stock" && typeof window.planFor === "function") {
            const p = window.planFor(x.row);
            const rawStage = x.stage ? String(x.stage) : null;
            const rawFamily = x.planFamily ? String(x.planFamily) : null;
            const stageBit = rawStage ? rawStage.replace(/[_-]+/g, " ").toLowerCase() : null;
            const shortFamily = rawFamily ? familyShort(rawFamily) : null;
            const famBit = rawFamily ? (shortFamily === "Other"
              ? rawFamily.replace(/[_-]+/g, " ").toLowerCase() : shortFamily) : null;
            const vocab = stageBit && famBit ? `${stageBit} (${famBit})`
              : (famBit || stageBit || null);
            if (!p) planTxt = vocab ? `${vocab} · no plan` : "unknown · no plan";
            else if (p.withheld) planTxt = vocab ? `${vocab} · withheld` : "unknown · withheld";
            else planTxt = vocab || "unknown";   // S-14d: non-withheld adds no token — the family IS the plan state
          }
        } catch (_) { /* a plan lookup never blocks an observation */ }
        row.appendChild(t1);

        // ── metric pills line (reference 01b: two labelled pills).
        const t2 = el("div", "disc-pills");
        if (x.kind === "theme") {
          const p1 = el("span", "disc-badge",
            `${x.burstN}/${x.burstNMembers} MEMBERS BURST` +
            (x.burstNEligible !== null ? ` (${x.burstNEligible} ELIGIBLE)` : ""));
          p1.title = `${x.burstN} of ${x.burstNMembers} members ≥3× volume` +
            (x.burstNEligible !== null ? `; ${x.burstNEligible} liquid/eligible` : "") + ".";
          t2.appendChild(p1);
          if (x.thrustN) t2.appendChild(el("span", "disc-badge", `THRUST ${x.thrustN}`));
          /* §6.2 / §7.1d: burst-share bar + member COUNT dots (the payload ships counts
             only — no per-member list — so the dots encode the denominator count, not
             named identities). */
          if (x.burstN !== null && x.burstNMembers) {
            const shareWrap = el("div", "disc-burst-viz");
            const bar = el("div", "disc-burst-share");
            const pct = Math.max(0, Math.min(100, (x.burstN / x.burstNMembers) * 100));
            const fill = el("div", "disc-burst-share-fill");
            fill.style.width = pct.toFixed(1) + "%";
            bar.appendChild(fill);
            bar.setAttribute("role", "img");
            bar.setAttribute("aria-label",
              x.burstN + " of " + x.burstNMembers + " members bursting (" + pct.toFixed(0) + "%)");
            const lab = el("span", "disc-burst-share-lab",
              x.burstN + "/" + x.burstNMembers + " · " + pct.toFixed(0) + "%");
            shareWrap.appendChild(bar);
            shareWrap.appendChild(lab);
            const dots = el("div", "disc-burst-dots");
            const cap = Math.min(x.burstNMembers, 40);
            for (let i = 0; i < cap; i++) {
              const d = el("i", "disc-burst-dot" + (i < x.burstN ? " is-on" : ""));
              d.setAttribute("aria-hidden", "true");
              dots.appendChild(d);
            }
            if (x.burstNMembers > cap) {
              dots.appendChild(el("span", "disc-burst-dots-more", "+" + (x.burstNMembers - cap)));
            }
            shareWrap.appendChild(dots);
            t2.appendChild(shareWrap);
          }
        } else if (x.kind === "ipo") {
          t2.appendChild(el("span", "disc-badge",
            x.ageSessions === null ? "AGE unknown" : `AGE ${x.ageSessions} sessions`));
          if (x.sinceFirstClosePct !== null) {
            t2.appendChild(el("span", "disc-badge", `SINCE FIRST CLOSE ${x.sinceFirstClosePct}%`));
          }
        } else {
          const c63 = (typeof x.c63 === "number" && isFinite(x.c63)) ? x.c63 : null;
          t2.appendChild(el("span", "disc-badge",
            `3-month return ${c63 === null ? "unknown" : (c63 >= 0 ? "+" : "") + c63.toFixed(1) + "%"}`));
          t2.appendChild(el("span", "disc-badge",
            `3-month rank ${x.rs63Pctile === null || x.rs63Pctile === undefined ? "unknown" : x.rs63Pctile + " of 100"}`));
        }
        row.appendChild(t2);

        // ── the timing · plan line (reference 01b: one lowercase line, trailing ` ·`).
        const t3 = el("div", "disc-facts");
        const factsTips = [];
        if (x.kind === "theme") {
          t3.textContent = "timing: unknown · plan: no ticket (theme-level) ·";
          factsTips.push(`median ${x.medianC === null ? "unknown" : x.medianC + "%"}`,
            `group relative strength ${x.groupRs === null ? "unknown" : x.groupRs + " points"}`,
            x.flowUpFrac === null ? null : `${Math.round(x.flowUpFrac * 100)}% up ≥5%`,
            `burst state validated: ${x.burstValidated === true ? "yes" : "no"} (display only, not validated)`);
        } else if (x.kind === "ipo") {
          const reason = x.blockingReason
            ? String(x.blockingReason).replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase()
            : "no ticket (fresh listing)";
          t3.textContent = `timing: unknown · plan: ${reason} ·`;
          factsTips.push(`listed ${x.listed || "unknown"}`,
            x.turnover3dCr === null || x.turnover3dCr === undefined ? null : `3-session turnover ₹${x.turnover3dCr}Cr`,
            x.patternState ? `pattern: ${x.patternState}` : null,
            "c63 unknown (history too short — not applicable, not zero)");
        } else {
          /* Timing state. Spec `:72`: "display timing as `unknown` or a raw distance; do
             not manufacture `timely` or `strong, wait` buckets." The distance is that raw
             distance; no bucket is invented here. */
          const dist = (x.distHi === null || x.distHi === undefined) ? "unknown" : `${x.distHi}% from high`;
          t3.textContent = `timing: ${dist} · plan: ${planTxt || "unknown"} ·`;
          factsTips.push("timing is the raw distance from high — no frozen ADR timing rule exists, so it is displayed raw, never bucketed.",
            (x.wStageTxt ? `stage ${x.wStageTxt}${x.wStageSinceSess === null || x.wStageSinceSess === undefined ? "" : " · " + x.wStageSinceSess + "s"}` : null),
            x.stage ? `raw lifecycle tag: ${x.stage}` : null,
            x.planFamily ? `raw plan-family tag: ${x.planFamily}` : null);
        }
        const ft = factsTips.filter(Boolean);
        if (ft.length) t3.title = ft.join(" · ");
        row.appendChild(t3);

        // ── the validation stamp (reference 01b: dashed `OBSERVED · NOT VALIDATED`).
        const stamp = el("span", "disc-stamp",
          (x.kind === "theme" ? "DISCOVERED" : "OBSERVED") + " · NOT VALIDATED");
        stamp.title = (x.kind === "theme")
          ? "This row is here because its group burst (a theme-level observation). "
            + "DISCOVERED means the theme surfaced it — not that the move is validated: "
            + "burstValidated is still false."
          : "This row is here because the name itself met its lane's evidence dimensions. "
            + "OBSERVED means the move was measured — it is not a claim of edge and does "
            + "not imply a plan exists.";
        row.appendChild(stamp);

        /* Full reason set as the row tooltip (DEC D9 2026-09-29; S-14c moved it off the
           surface): the visible row now carries the reference's four-line anatomy; every
           evidenced dimension, the ranking inputs and the also-lane note stay readable
           here and in the D2 receipt. Nothing is lost by the move off-surface. */
        const tips = [];
        if (Array.isArray(x.dims) && x.dims.length) {
          tips.push(`${x.have}/3 evidenced: ` +
            x.dims.map((d) => (d.ok ? "✓ " : "✗ ") + d.k + (d.ok ? ` (${d.why})` : "")).join(" · "));
        }
        if (Array.isArray(x.rankedOn) && x.rankedOn.length) {
          tips.push("ranked on: " + x.rankedOn
            .map((d) => `${d.k} ${d.v === null || d.v === undefined ? "—" : d.v}`).join(" › "));
        }
        if (x.also && x.also.length) {
          tips.push("also qualified in lane " + [...new Set(x.also)].join(", "));
        }
        if (ft.length) tips.push(ft.join(" · "));
        if (tips.length) row.title = tips.join("\n");

        // click opens the existing stock drawer; a theme row opens its member view
        row.addEventListener("click", () => {
          try {
            if ((x.kind === "stock" || x.kind === "ipo") && typeof openDrawer === "function") openDrawer(x.sym);
            else if (x.kind === "theme") {
              const card = document.getElementById("card-" + encodeURIComponent(x.name));
              if (card && card.scrollIntoView) card.scrollIntoView({ block: "center" });
            }
          } catch (_) {}
        });
        row.tabIndex = 0;
        row.setAttribute("role", "button");
        listHost.appendChild(row);
      });
    };

    const listHost = el("div", "today-disc-list");
    host.appendChild(listHost);
    draw(m.top, listHost);

    if (m.rest.length) {
      const more = el("button", "disc-more ctrlbtn",
        `full list (${m.all.length - m.top.length} more)`);
      more.type = "button";
      let open = false;
      more.addEventListener("click", () => {
        open = !open;
        more.textContent = open ? "show fewer" : `full list (${m.all.length - m.top.length} more)`;
        draw(open ? m.all : m.top, listHost);
      });
      host.appendChild(more);
    }
  }

  /* S-63: the observation watch stamp for a plan row. Delegates to the S-63 module
     (window.SatMapsObsFacet) which reads the EXISTING observation store
     (window.LIVE_SHORTLIST); returns null when the module or a valid dated observation
     is absent — the caller then keeps the dated EOD stamp. */
  function obsWatchStamp(row, lv) {
    try {
      const f = window.SatMapsObsFacet;
      if (!f || typeof f.stampFor !== "function") return null;
      return f.stampFor(row, lv, window.LIVE_SHORTLIST, Date.now(), {
        sessionDate: (typeof DATA !== "undefined" && DATA) ? DATA.session : null,
      });
    } catch (e) { return null; }
  }

  function renderP(host) {
    const head = el("div", "today-p0");
    head.setAttribute("data-el", "P0");
    head.appendChild(el("b", null, "Plans tonight"));
    const rows = focusRows();
    const words = (typeof STATE !== "undefined" && STATE.mode === "beginner");
    // item 6: withheld rows don't count toward "Plans tonight n names" — a
    // gate-disarmed row is not a plan.
    let withheldCount = 0;
    const plans = rows.map((r) => {
      const p = (typeof window.planFor === "function") ? window.planFor(r.row) : null;
      if (p && p.withheld) withheldCount += 1;
      return { row: r.row, plan: p };
    });
    const planCount = plans.length - withheldCount;
    head.appendChild(el("span", "muted",
      plans.length
        ? `${planCount} plan${planCount === 1 ? "" : "s"}${withheldCount ? ` · ${withheldCount} withheld` : ""}`
        : "no names"));
    host.appendChild(head);

    if (!plans.length) {
      const empty = el("div", "today-p-empty muted",
        "No open plans tonight. The Focus Zone is empty for this regime.");
      empty.setAttribute("data-el", "P1");
      host.appendChild(empty);
      return;
    }
    plans.forEach((x, i) => {
      const n = i + 1;
      const r = x.row;
      const p = x.plan;
      const withheld = !!(p && p.withheld);
      const lv = (p && p.lv) || null;
      const line = el("div", "today-p-row" + (withheld ? " p-withheld" : ""));
      line.setAttribute("data-el", "P" + n);
      line.setAttribute("data-sym", r.s);

      // §5.6 title row: ticker (display, uppercase) + a blue distance-to-trigger
      // stamp — (trigger − last close) / last close, 1 decimal — only on a live
      // (non-withheld) plan. r.px is the row's last close (same field the drawer
      // and app.js's own price displays read, e.g. app.js #d-price / #cw-px).
      // S-63: when the EXISTING observation store holds a valid dated observation
      // for this name, the ONE stamp becomes the watch stamp (WATCH · distance ·
      // age); otherwise the dated EOD stamp stays. Both carry the EOD figure with
      // its own date in the tooltip.
      const titleRow = el("div", "p-title-row");
      titleRow.appendChild(el("span", "p-sym", r.s));
      if (!withheld && lv && isNum(lv.pivot) && isNum(r.px) && r.px) {
        const obsStamp = obsWatchStamp(r, lv);
        if (obsStamp) {
          const s = el("span", obsStamp.cls, obsStamp.text);
          if (obsStamp.title) s.title = obsStamp.title;
          titleRow.appendChild(s);
        } else {
          const dist = ((lv.pivot - r.px) / r.px) * 100;
          const s = el("span", "p-trig-stamp",
            `${dist >= 0 ? "+" : ""}${dist.toFixed(1)}% TO TRIGGER`);
          s.title = `EOD distance from the close ₹${Number(r.px).toFixed(2)} dated ` +
            `${(typeof DATA !== "undefined" && DATA && DATA.session) || "session not recorded"} — ` +
            `trigger ₹${Number(lv.pivot).toFixed(2)}. No valid dated observation in the store.`;
          titleRow.appendChild(s);
        }
      } else if (withheld) {
        titleRow.appendChild(el("span", "p-withheld-stamp", "WITHHELD"));
      }
      line.appendChild(titleRow);

      // family + RS stay reachable in the tooltip (reference 10 has no such subtitle).
      const famRaw = r.planFamily || (r.setups && r.setups[0]) || null;
      const rsTxt = words
        ? (isNum(r.rs63Pctile) ? `top ${Math.max(1, 100 - Math.round(r.rs63Pctile))}% by relative strength` : "relative strength not computed")
        : (isNum(r.rs63Pctile) ? "RS " + Math.round(r.rs63Pctile) : "RS —");
      const famTip = `${familyShort(famRaw)} · ${rsTxt}${famRaw ? " (" + famRaw + ")" : ""}`;

      if (withheld) {
        /* Reference 10 withheld card: name (muted) + dashed WITHHELD stamp + ONE
           sentence. No chart, no ruler, no button — a withheld plan must never look
           actionable. The row itself stays clickable so the plan facts remain
           reachable (zero data loss; visual affordance removed instead). */
        line.appendChild(el("span", "p-sentence p-sentence-warn", planSentence(r, words)));
        line.title = `Plan withheld — open for the full picture. ${famTip}`;
        line.style.cursor = "pointer";
        line.setAttribute("tabindex", "0");
        line.setAttribute("role", "button");
        line.setAttribute("aria-label", "view " + r.s + " plan (withheld)");
        line.addEventListener("click", () => { try { openDrawer(r.s); } catch (e) {} });
        line.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); try { openDrawer(r.s); } catch (e) {} }
        });
      } else {
        const spark = sparklineSvg(r, lv);
        if (spark) {
          const sparkHost = document.createElement("div");
          sparkHost.className = "p-spark-wrap";
          sparkHost.innerHTML = spark;
          line.appendChild(sparkHost);
        }
        /* 6.2 / 7.1a: same risk/reward bar the drawer uses, on the plan card.
           Visual only - paintPriceRuler reads lv fields already computed by planFor. */
        if (lv && typeof paintPriceRuler === "function" && isNum(lv.stop) && isNum(lv.entryPrice)) {
          const rulerHost = document.createElement("div");
          rulerHost.className = "sig-ruler-host p-ruler-host";
          line.appendChild(rulerHost);
          try { paintPriceRuler(lv, rulerHost); } catch (e) {}
        }
        // ── ONE metrics row (reference 10: `RETEST ₹… · STOP ₹… · 20 SH · RISK ₹…`).
        const style = p.style || (lv && lv.entryStyle) || null;
        const canSize = lv && isNum(lv.stop) && isNum(lv.shares) && isNum(lv.riskRupees);
        if (canSize) {
          const entryWord = (style === "E3") ? "RETEST" : "TRIGGER";
          const entryVal = isNum(lv.pivot) ? lv.pivot : (isNum(lv.entryPrice) ? lv.entryPrice : null);
          const fmtPx = (v) => "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
          const metrics = el("span", "p-metrics",
            `${entryWord} ${entryVal === null ? "—" : fmtPx(entryVal)} · STOP ${fmtPx(lv.stop)} · ${lv.shares} SH · RISK ₹${Math.round(lv.riskRupees)}`);
          metrics.title = `${famTip} · ${planSentence(r, true)}`;
          line.appendChild(metrics);
        } else {
          line.appendChild(el("span", "p-sentence", planSentence(r, words)));
        }
        line.title = `${famTip} · ${planSentence(r, true)}`;
        const more = el("button", "p-open p-open-primary", "OPEN PLAN ▸");
        more.type = "button";
        more.setAttribute("aria-label", "open " + r.s);
        more.addEventListener("click", () => { try { openDrawer(r.s); } catch (e) {} });
        line.appendChild(more);
      }
      host.appendChild(line);
    });
    // S-40: the scoped comparison block reads the SAME plans array built above,
    // so a lane and its plan row can never read two different plan values.
    renderPlanComparison(host, plans);
  }

  /* ══ S-40 · "Plan comparison" — ONE normalized axis across tonight's plans ══
     Owner reference: consolidated spec §18.1 Image3, "comparable plan lanes".
     This block sits INSIDE the existing Plans panel; the Moves/Plans tabs and
     the five Moves entries are untouched. It reads the SAME window.planFor(row)
     result the plan rows above printed (no second plan reader) and draws one
     shared axis across all lanes:

        x = (level − tonight's close) ÷ tonight's close × 100 ÷ ADR20

     in ADR — reference: tonight's close (0 on the axis); denominator: that
     row's own ADR20 (20-session average daily range, a percent of price).
     Raw ₹ levels stay on every lane; distances print as words (never signed
     numbers — the M5 rule). A withheld plan keeps today's refusal state and
     is NOT drawn as actionable; a missing close, missing ADR20, incomplete
     levels and missing/passed targets keep their named states. No entry band,
     no 2R target, no sizing, no ranking and no history strip is created here. */
  function renderPlanComparison(host, plans) {
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const adrWord = (v) => {
      if (!isNum(v)) return "—";
      const a = Math.abs(v).toFixed(2);
      if (v < 0) return a + " ADR below close";
      if (v > 0) return a + " ADR above close";
      return "at the close (0 ADR)";
    };
    const tState = (lv) => (typeof window.planTargetState === "function")
      ? window.planTargetState(lv) : { state: "none", rr: null, target: null };
    const tLine = (lv) => (typeof window.planTargetLine === "function")
      ? window.planTargetLine(lv) : "target state unavailable in this build";
    const tSrc = (lv) => (typeof window.planTargetSourceWord === "function")
      ? window.planTargetSourceWord(lv) : null;
    const refusal = (lv) => (typeof window.planRefusalReason === "function")
      ? window.planRefusalReason(lv) : "plan refused";

    /* ── classify every plan row into a lane state (order = the plan rows' order) ── */
    const lanes = plans.map((x) => {
      const r = x.row;
      const p = x.plan;
      const lv = (p && p.lv) || null;
      const lane = { sym: r.s, lv: lv, state: "plotted", marks: [], levels: null, dists: null, note: null };
      if (p && p.withheld) {
        lane.state = "withheld";
        lane.note = planSentence(r, false) + " Not plotted on the axis while the plan is withheld.";
        return lane;
      }
      if (!lv) {
        lane.state = "no-plan";
        lane.note = "plan n/a — no published entry and stop on this row.";
        return lane;
      }
      if (!isNum(lv.stop) || !isNum(lv.entryPrice)) {
        lane.state = "invalid";
        lane.note = "levels incomplete — entry or stop missing; nothing plotted.";
        return lane;
      }
      const px = isNum(lv.px) ? lv.px : null;
      const adr = isNum(r.adr20) ? r.adr20 : (isNum(r.atrp20) ? r.atrp20 : null);
      lane.levels = `close ${px === null ? "—" : rupee(px)} · stop ${rupee(lv.stop)} · entry ${rupee(lv.entryPrice)} · ` +
        (isNum(lv.target) ? `target ${rupee(lv.target)}` : "target — none published");
      if (px === null || px <= 0) {
        lane.state = "no-close";
        lane.note = "tonight's close is missing — distances cannot be computed; levels listed, nothing plotted."
          + (lv.stopBand === "refuse" ? " " + refusal(lv) : "");
        return lane;
      }
      if (adr === null || adr <= 0) {
        lane.state = "no-adr";
        lane.note = "ADR20 unavailable — the axis unit cannot be computed; levels listed, nothing plotted."
          + (lv.stopBand === "refuse" ? " " + refusal(lv) : "");
        return lane;
      }
      /* The ONE normalization every lane shares: distance from tonight's close,
         divided by the row's own ADR20. Geometry and labels derive from this. */
      const dist = (v) => (((v - px) / px) * 100) / adr;
      lane.marks.push({ key: "close", v: 0, cls: "p-lane-mark-close",
        title: `close ${rupee(px)} — 0 on the axis (the reference)` });
      lane.marks.push({ key: "stop", v: dist(lv.stop), cls: "p-lane-mark-stop",
        title: `stop ${rupee(lv.stop)} · ${adrWord(dist(lv.stop))}` });
      lane.marks.push({ key: "entry", v: dist(lv.entryPrice), cls: "p-lane-mark-entry",
        title: `entry ${rupee(lv.entryPrice)} · ${adrWord(dist(lv.entryPrice))}` });
      const st = tState(lv);
      const tgt = (st.target !== null && st.target !== undefined && isFinite(Number(st.target))) ? Number(st.target) : null;
      if (tgt !== null) {
        lane.marks.push({ key: "target", v: dist(tgt),
          cls: st.state === "live" ? "p-lane-mark-target" : "p-lane-mark-target is-passed",
          title: `target ${rupee(tgt)} · ${adrWord(dist(tgt))}${st.state === "passed" ? " · already passed" : ""}` });
      }
      const parts = [`stop ${adrWord(dist(lv.stop))}`, `entry ${adrWord(dist(lv.entryPrice))}`];
      if (tgt === null) {
        parts.push(tLine(lv));
      } else if (st.state === "live") {
        const src = tSrc(lv);
        parts.push(`target ${adrWord(dist(tgt))}${src ? ` (${src})` : ""}` +
          (isNum(st.rr) ? ` · R:R ${st.rr.toFixed(1)}` : " · R:R unavailable"));
      } else {
        parts.push(tLine(lv));
      }
      lane.dists = parts.join(" · ");
      if (lv.stopBand === "refuse") lane.note = refusal(lv);
      return lane;
    });

    /* ── ONE shared axis domain, derived from the plotted values themselves ── */
    const plotted = lanes.filter((l) => l.state === "plotted" && l.marks.length);
    let lo = 0, hi = 0;
    plotted.forEach((l) => l.marks.forEach((m) => { lo = Math.min(lo, m.v); hi = Math.max(hi, m.v); }));
    if (plotted.length && hi - lo < 1e-9) { lo -= 0.5; hi += 0.5; }
    const pos = (v) => (hi === lo ? 50 : Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100)));

    /* ── the block ── */
    const section = el("section", "p-compare");
    section.setAttribute("aria-label", "Plan comparison - one normalized axis across tonight's plans");
    const head = el("div", "p-compare-head");
    head.appendChild(el("b", null, "Plan comparison"));
    head.appendChild(el("span", "p-compare-axis-note",
      "one axis, in ADR: distance from tonight's close ÷ that row's own ADR20 (20-session average daily range) · " +
      "reference: tonight's close = 0 · denominator: the row's own ADR20 · " +
      "raw ₹ levels stay on every lane · session " + (D.session || "—")));
    section.appendChild(head);

    if (plotted.length) {
      const axis = el("div", "p-compare-axis");
      axis.setAttribute("data-axis-unit", "ADR");
      axis.setAttribute("data-axis-reference", "tonight's close");
      axis.appendChild(el("span", "p-compare-axis-end p-compare-axis-lo", adrWord(lo)));
      axis.appendChild(el("span", "p-compare-axis-unit", "0 = tonight's close"));
      axis.appendChild(el("span", "p-compare-axis-end p-compare-axis-hi", adrWord(hi)));
      section.appendChild(axis);
    } else {
      section.appendChild(el("div", "p-compare-axis p-compare-axis-empty",
        "No lane can be plotted on the axis tonight — every plan is withheld or carries no admissible levels."));
    }

    const stateWords = {
      withheld: "WITHHELD", "no-plan": "NO PLAN", invalid: "LEVELS INCOMPLETE",
      "no-close": "NO CLOSE", "no-adr": "NO ADR UNIT"
    };
    lanes.forEach((l) => {
      const lane = el("div", "p-lane" + (l.state === "withheld" ? " p-lane-withheld" : ""));
      lane.setAttribute("data-lane-sym", String(l.sym));
      lane.setAttribute("data-lane-state", l.state);
      const lhead = el("div", "p-lane-head");
      lhead.appendChild(el("span", "p-lane-sym", String(l.sym)));
      if (stateWords[l.state]) lhead.appendChild(el("span", "p-lane-state", stateWords[l.state]));
      lane.appendChild(lhead);

      if (l.state === "plotted") {
        const track = el("div", "p-lane-track");
        track.setAttribute("role", "img");
        track.setAttribute("data-domain-lo", lo.toFixed(3));
        track.setAttribute("data-domain-hi", hi.toFixed(3));
        track.setAttribute("aria-label",
          l.sym + ": " + l.marks.map((m) => m.title).join("; ") + " — one axis in ADR, 0 = tonight's close");
        track.appendChild(el("i", "p-lane-baseline"));
        const zero = el("i", "p-lane-zero");
        zero.style.left = pos(0).toFixed(2) + "%";
        zero.title = "0 ADR = tonight's close";
        track.appendChild(zero);
        l.marks.forEach((m) => {
          const mark = el("i", "p-lane-mark " + m.cls);
          mark.style.left = pos(m.v).toFixed(2) + "%";
          mark.setAttribute("data-mark", m.key);
          mark.setAttribute("data-adr", m.v.toFixed(3));
          mark.title = m.title;
          track.appendChild(mark);
        });
        lane.appendChild(track);
      }
      if (l.levels) lane.appendChild(el("div", "p-lane-line", l.levels));
      if (l.dists) lane.appendChild(el("div", "p-lane-line2", l.dists));
      if (l.note) lane.appendChild(el("div", "p-lane-line2 p-lane-note", l.note));
      section.appendChild(lane);
    });

    section.appendChild(el("p", "p-compare-foot",
      "Reads the same plan values as the rows above — no new level, band, target, size or rank is created here."));
    host.appendChild(section);
  }

  /* ── M0 · positions. Step 6's journal owns the rows; this is the header and
   * the count only, so the M-block and the journal can never disagree. */
  function renderM(host) {
    const head = el("div", "today-m0");
    head.setAttribute("data-el", "M0");
    head.appendChild(el("b", null, "Positions"));
    let list = [];
    try {
      if (typeof window.SATMAPS_JOURNAL !== "undefined") {
        list = window.SATMAPS_JOURNAL.openPositions() || [];
      } else if (typeof DATA !== "undefined" && DATA.journal && Array.isArray(DATA.journal.open)) {
        list = DATA.journal.open;
      }
    } catch (e) {}
    head.appendChild(el("span", "muted", list.length ? `${list.length} open` : "none"));
    host.appendChild(head);
    try {
      if (typeof window.SATMAPS_JOURNAL !== "undefined") {
        window.SATMAPS_JOURNAL.mount(host);
        return;
      }
    } catch (e) { /* fall through to the payload path */ }
    if (!list.length) {
      const empty = el("div", "today-m-empty muted", "No open positions. Log a trade from any plan row.");
      empty.setAttribute("data-el", "M1");
      host.appendChild(empty);
      return;
    }
    list.slice(0, 6).forEach((p, i) => {
      const n = i + 1;
      const row = el("div", "today-m-row");
      row.setAttribute("data-el", "M" + (n + 1));
      row.appendChild(el("span", "m-sym", p.sym || "—"));
      row.appendChild(el("span", "m-note", p.nextAction || p.note || "—"));
      host.appendChild(row);
    });
  }

  /* ── R1 · the evidence line ────────────────────────────────────────────── */
  function renderR1(host) {
    const row = el("div", "today-r1");
    row.setAttribute("data-el", "R1");
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const cs = D.callScore || {};
    if (cs.line) {
      row.appendChild(el("span", "r-line", cs.line));
    } else {
      row.appendChild(el("span", "r-line muted", "No scorecard line in this build (call_scores.jsonl has no usable record)."));
    }
    // The edge verdict: honest until the edge table says otherwise.
    const verdict = (D.edge && D.edge.verdict) ? D.edge.verdict : null;
    row.appendChild(el("span", "r-edge " + (verdict ? "" : "muted"),
      verdict ? `edge: ${verdict}` : "no measured edge yet"));
    host.appendChild(row);
  }

  // ── the Explore menu ──────────────────────────────────────────────────────
  // There is EXACTLY ONE Explore button. This module does not build a second one:
  // ui/js/explore.js owns the menu and mounts it into T0 after TODAY paints. An
  // earlier version had its own copy here as well, and the page rendered TWO
  // identical adjacent Explore buttons (caught by looking at a screenshot on
  // 2026-09-26 - the DOM probe reported no error, because two buttons is not an
  // error, it is just wrong). Step 5's router is the single owner.

  function renderToday(host) {
    if (!host) return;
    host.innerHTML = "";
    renderT0(host);
    renderT1(host);
    paintParticipationWaffles(host);
    renderT2(host);
    // Owner-approved O1 (2026-09-30): Moves / Plans tabs resolve rail overflow.
    // Both existing renderers stay mounted in their own panel. Only the inactive
    // panel is hidden; the stored choice is presentation-only and survives repaint.
    const switcher = el("div", "today-move-plan-switcher");
    const tablist = el("div", "today-move-plan-tabs");
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "Today rail sections");
    tablist.setAttribute("aria-orientation", "horizontal");
    const movesTab = el("button", "today-rail-tab", "Moves");
    movesTab.type = "button";
    movesTab.id = "today-rail-tab-moves";
    movesTab.setAttribute("role", "tab");
    movesTab.setAttribute("aria-controls", "today-rail-panel-moves");
    const plansTab = el("button", "today-rail-tab", "Plans");
    plansTab.type = "button";
    plansTab.id = "today-rail-tab-plans";
    plansTab.setAttribute("role", "tab");
    plansTab.setAttribute("aria-controls", "today-rail-panel-plans");
    tablist.appendChild(movesTab);
    tablist.appendChild(plansTab);
    const panels = el("div", "today-rail-panels");
    const movesPanel = el("section", "today-rail-panel");
    movesPanel.id = "today-rail-panel-moves";
    movesPanel.setAttribute("role", "tabpanel");
    movesPanel.setAttribute("aria-labelledby", movesTab.id);
    movesPanel.tabIndex = 0;
    const plansPanel = el("section", "today-rail-panel");
    plansPanel.id = "today-rail-panel-plans";
    plansPanel.setAttribute("role", "tabpanel");
    plansPanel.setAttribute("aria-labelledby", plansTab.id);
    plansPanel.tabIndex = 0;
    let activeTab = "moves";
    try { if (sessionStorage.getItem("satmaps_today_rail_tab") === "plans") activeTab = "plans"; } catch (e) {}
    const activateTab = (name, moveFocus) => {
      const plansActive = name === "plans";
      movesTab.setAttribute("aria-selected", plansActive ? "false" : "true");
      movesTab.tabIndex = plansActive ? -1 : 0;
      plansTab.setAttribute("aria-selected", plansActive ? "true" : "false");
      plansTab.tabIndex = plansActive ? 0 : -1;
      movesPanel.hidden = plansActive;
      plansPanel.hidden = !plansActive;
      activeTab = plansActive ? "plans" : "moves";
      try { sessionStorage.setItem("satmaps_today_rail_tab", activeTab); } catch (e) {}
      if (moveFocus) (plansActive ? plansTab : movesTab).focus();
    };
    tablist.addEventListener("click", (ev) => {
      const tab = ev.target.closest('[role="tab"]');
      if (tab === movesTab) activateTab("moves", false);
      else if (tab === plansTab) activateTab("plans", false);
    });
    tablist.addEventListener("keydown", (ev) => {
      let next = null;
      if (ev.key === "ArrowLeft") next = activeTab === "moves" ? "plans" : "moves";
      else if (ev.key === "ArrowRight") next = activeTab === "moves" ? "plans" : "moves";
      else if (ev.key === "Home") next = "moves";
      else if (ev.key === "End") next = "plans";
      if (next) { ev.preventDefault(); activateTab(next, true); }
    });
    renderDiscovery(movesPanel);
    renderP(plansPanel);
    panels.appendChild(movesPanel);
    panels.appendChild(plansPanel);
    switcher.appendChild(tablist);
    switcher.appendChild(panels);
    host.appendChild(switcher);
    activateTab(activeTab, false);
    renderM(host);
    renderR1(host);
    try { if (typeof applyExplain === "function") applyExplain(host); } catch (e) {}
  }

  window.renderToday = renderToday;
  window.TODAY_MANIFEST = MANIFEST;

  // today.js is inlined AFTER app.js, so at the moment app.js's boot block runs,
  // `window.renderToday` does not exist yet and the guard skips it. This is the
  // one caller that is guaranteed to run AFTER every script is parsed, so TODAY is
  // painted here. Measured 2026-09-26: with only the app.js boot, #today stayed at
  // innerHTML.length 0 on every sample after a clean load.
  (function paintOnReady() {
    const paint = () => {
      const t = document.getElementById("today");
      if (!t) return false;
      const E = window.SATMAPS_EXPLORE;
      const isToday = !E || typeof E.currentScreen !== "function" || E.currentScreen() === "today";
      if (!isToday) {
        t.style.display = "none";
        return true;
      }
      try {
        t.style.display = "";
        renderToday(t);
        // the Explore menu lives inside T0, so it can only mount after the paint
        if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.mountMenu === "function") {
          window.SATMAPS_EXPLORE.mountMenu();
        }
        return true;
      } catch (e) { return false; }
    };
    if (paint()) return;
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", paint);
    } else {
      // already parsed but the host was not ready: one deferred retry
      setTimeout(paint, 0);
    }
  })();
})();
