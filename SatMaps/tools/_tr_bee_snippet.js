# §6.2 Record outcome beeswarm + calendar rail + family multiples
# Visual only; uses trackRecord entries' stored fwd returns as the beeswarm R-axis.
# True stop-distance R-multiples are NOT in the record — labelled honestly.

function trBeeReducedMotion() {
  try {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (_) { return false; }
}

function trBeeRFromRow(row, preferH) {
  // R-position = published forward return % of p0 at a closed horizon.
  // Prefer h=preferH (default 5, matches outcomes' 5-session stop window); else
  // the widest closed horizon. Open-only rows return null (drawn in the open tray).
  const cells = (row && row.cells) ? row.cells : [];
  const want = preferH || 5;
  let best = null;
  for (let i = 0; i < cells.length; i++) {
    const c = cells[i];
    if (!c || c.open || typeof c.mv !== "number" || !isFinite(c.mv)) continue;
    if (c.h === want) return { rPct: c.mv * 100, h: c.h, open: false, mv: c.mv };
    if (!best || c.h > best.h) best = { rPct: c.mv * 100, h: c.h, open: false, mv: c.mv };
  }
  return best;
}

function trBeeFamColor(fam) {
  const f = String(fam || "").toUpperCase();
  if (f === "EP") return "#0B3D91";       // electric blue (selection / EP)
  if (f === "IPO") return "#955300";      // warn / IPO
  if (f === "PULLBACK") return "#1F7A4C"; // up / pullback
  if (f === "SQUEEZE") return "#8B1E3F";  // accent
  return "#6B6558";
}

function trBeeEnsureHosts() {
  const wrap = document.getElementById("trackwrap");
  if (!wrap) return null;
  let viz = document.getElementById("tr-viz");
  if (!viz) {
    viz = document.createElement("div");
    viz.id = "tr-viz";
    viz.className = "tr-viz";
    viz.setAttribute("data-el", "tr-viz");
    viz.innerHTML = ""
      + '<div class="tr-cal-rail" id="tr-cal-rail" role="list" aria-label="Calendar rail of track-record days"></div>'
      + '<div class="tr-bee-head">'
      +   '<span class="tr-bee-title">Outcome beeswarm</span>'
      +   '<span class="tr-bee-axis" id="tr-bee-axis">R-axis = published fwd return % of p0 (closed window; default h5)</span>'
      + '</div>'
      + '<div class="tr-bee" id="tr-bee" data-el="tr-bee" role="img" aria-label="Outcome beeswarm"></div>'
      + '<div class="tr-bee-fams" id="tr-bee-fams" aria-label="Per-family outcome beeswarms"></div>'
      + '<p class="tr-bee-note" id="tr-bee-note"></p>';
    const chips = document.getElementById("tr-chips");
    const body = wrap.querySelector(".tr-body");
    if (chips && chips.parentNode) chips.parentNode.insertBefore(viz, chips.nextSibling);
    else if (body && body.parentNode) body.parentNode.insertBefore(viz, body);
    else wrap.appendChild(viz);
  }
  viz.hidden = false;
  return viz;
}

function trBeeCollectDots(doc, meta, state, shownDays) {
  // Selected day only when a day is chosen; otherwise all shown-tier days (capped).
  const CAP = 500;
  const out = [];
  const days = [];
  if (meta) days.push(meta);
  else if (Array.isArray(shownDays)) {
    for (let i = 0; i < shownDays.length; i++) days.push(shownDays[i]);
  }
  let total = 0;
  for (let di = 0; di < days.length; di++) {
    const m = days[di];
    const rows = trackRows(doc, m);
    total += rows.length;
    for (let ri = 0; ri < rows.length; ri++) {
      if (out.length >= CAP) continue;
      const row = rows[ri];
      const rr = trBeeRFromRow(row, 5);
      out.push({
        id: String(row.symbol || "") + "|" + String(row.fam || "") + "|" + String(m.date || ""),
        symbol: row.symbol,
        fam: row.fam || "?",
        date: m.date,
        rPct: rr ? rr.rPct : null,
        h: rr ? rr.h : null,
        openOnly: !rr,
        basis: row.basis === true
      });
    }
  }
  return { dots: out, total: total, capped: total > CAP, cap: CAP };
}

function trBeePctile(vals, p) {
  if (!vals.length) return 0;
  const a = vals.slice().sort((x, y) => x - y);
  const i = Math.max(0, Math.min(a.length - 1, Math.round((p / 100) * (a.length - 1))));
  return a[i];
}

function trBeeLayout(dots, width, height) {
  // Horizontal beeswarm: X = R%, Y = vertical dodge within a single strip.
  const usable = dots.filter((d) => typeof d.rPct === "number" && isFinite(d.rPct));
  const openTray = dots.filter((d) => d.openOnly);
  const padL = 44, padR = 16, padT = 18, padB = 22;
  const plotW = Math.max(40, width - padL - padR);
  const plotH = Math.max(24, height - padT - padB);
  const vals = usable.map((d) => d.rPct);
  let lo = trBeePctile(vals, 2);
  let hi = trBeePctile(vals, 98);
  if (!(hi > lo)) { lo = -5; hi = 5; }
  // Keep 0 in view when the span crosses it.
  if (lo > 0) lo = Math.min(0, lo);
  if (hi < 0) hi = Math.max(0, hi);
  const span = hi - lo || 1;
  const xOf = (v) => padL + ((v - lo) / span) * plotW;
  const rDot = 4;
  // Sort by x then dodge in y
  const placed = usable.map((d) => ({
    d: d,
    x: xOf(Math.max(lo, Math.min(hi, d.rPct))),
    y: padT + plotH / 2,
    r: rDot
  })).sort((a, b) => a.x - b.x || String(a.d.symbol).localeCompare(String(b.d.symbol)));
  const gap = rDot * 2 + 1;
  for (let i = 0; i < placed.length; i++) {
    let y = padT + plotH / 2;
    let tries = 0;
    let dir = 1;
    while (tries < 40) {
      let hit = false;
      for (let j = 0; j < i; j++) {
        const dx = placed[i].x - placed[j].x;
        const dy = y - placed[j].y;
        if (dx * dx + dy * dy < gap * gap) { hit = true; break; }
      }
      if (!hit) break;
      tries += 1;
      y = padT + plotH / 2 + dir * Math.ceil(tries / 2) * (rDot + 0.5);
      if (y < padT + rDot) y = padT + rDot;
      if (y > padT + plotH - rDot) y = padT + plotH - rDot;
      dir = -dir;
    }
    placed[i].y = y;
  }
  return { placed: placed, openTray: openTray, lo: lo, hi: hi, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, plotH: plotH, xOf: xOf, width: width, height: height };
}

function trBeeFlip(host, nextHtml) {
  // FLIP without GSAP: remember first rects of .tr-bee-dot[data-id], swap HTML, invert, play.
  if (!host) return;
  const reduce = trBeeReducedMotion();
  const first = new Map();
  if (!reduce) {
    host.querySelectorAll(".tr-bee-dot[data-id]").forEach((el) => {
      try { first.set(el.getAttribute("data-id"), el.getBoundingClientRect()); } catch (_) {}
    });
  }
  host.innerHTML = nextHtml;
  if (reduce || !first.size) return;
  host.querySelectorAll(".tr-bee-dot[data-id]").forEach((el) => {
    const id = el.getAttribute("data-id");
    const f = first.get(id);
    if (!f) return;
    let l;
    try { l = el.getBoundingClientRect(); } catch (_) { return; }
    const dx = f.left - l.left;
    const dy = f.top - l.top;
    if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return;
    el.style.transform = "translate(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px)";
    el.style.transition = "none";
    requestAnimationFrame(() => {
      el.style.transition = "transform 220ms steps(5)";
      el.style.transform = "translate(0,0)";
    });
  });
}

function trBeeSvgHtml(layout, opts) {
  const o = opts || {};
  const w = layout.width, h = layout.height;
  const parts = [];
  parts.push('<svg class="tr-bee-svg" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" role="presentation">');
  // zero line
  const x0 = layout.xOf(0);
  if (x0 >= layout.padL && x0 <= layout.padL + layout.plotW) {
    parts.push('<line class="tr-bee-zero" x1="' + x0.toFixed(1) + '" y1="' + layout.padT + '" x2="' + x0.toFixed(1) + '" y2="' + (layout.padT + layout.plotH) + '" />');
  }
  // axis labels
  parts.push('<text class="tr-bee-lab" x="' + layout.padL + '" y="' + (h - 6) + '">' + layout.lo.toFixed(1) + '%</text>');
  parts.push('<text class="tr-bee-lab" x="' + (layout.padL + layout.plotW) + '" y="' + (h - 6) + '" text-anchor="end">' + layout.hi.toFixed(1) + '%</text>');
  parts.push('<text class="tr-bee-lab" x="' + (layout.padL + layout.plotW / 2) + '" y="' + (h - 6) + '" text-anchor="middle">0</text>');
  if (o.title) {
    parts.push('<text class="tr-bee-cap" x="' + layout.padL + '" y="12">' + trackEsc(o.title) + "</text>");
  }
  for (let i = 0; i < layout.placed.length; i++) {
    const p = layout.placed[i];
    const fill = trBeeFamColor(p.d.fam);
    const title = p.d.symbol + " · " + p.d.fam + " · " + (p.d.date || "") + " · h" + p.d.h + " " + (p.d.rPct >= 0 ? "+" : "") + p.d.rPct.toFixed(2) + "% of p0";
    parts.push('<circle class="tr-bee-dot" data-id="' + trackEsc(p.d.id) + '" data-fam="' + trackEsc(p.d.fam) + '" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + p.r + '" fill="' + fill + '"><title>' + trackEsc(title) + "</title></circle>");
  }
  parts.push("</svg>");
  if (layout.openTray.length) {
    parts.push('<div class="tr-bee-open">open-only (no closed horizon yet): ' + trackNum(layout.openTray.length) + "</div>");
  }
  return parts.join("");
}

function trBeePaintCalendar(railEl, shown, selectedDate, dayStats) {
  if (!railEl) return;
  if (!shown || !shown.length) {
    railEl.innerHTML = '<span class="tr-cal-empty">no days</span>';
    return;
  }
  // Newest-first rail; cell size by n; colour by median closed h5 when known.
  let html = "";
  for (let i = 0; i < shown.length; i++) {
    const d = shown[i];
    const st = dayStats[d.date] || { med: null, n: d.n || 0 };
    const sel = d.date === selectedDate;
    let tone = "flat";
    if (typeof st.med === "number") tone = st.med > 0.15 ? "pos" : (st.med < -0.15 ? "neg" : "flat");
    const title = d.date + " · " + (TRACK_TIER_LABEL[d.tier] || d.tier) + " · " + trackNum(st.n) + " entries"
      + (typeof st.med === "number" ? (" · median h5 " + trackPct(st.med / 100)) : " · no closed h5 yet");
    // size by n (sqrt), clamped
    const sz = Math.max(10, Math.min(22, Math.round(8 + Math.sqrt(Math.max(0, st.n)) * 1.2)));
    html += '<button type="button" class="tr-cal-day tr-cal-' + tone + (sel ? " on" : "") + '" data-day="' + trackEsc(d.date) + '" title="' + trackEsc(title) + '" aria-pressed="' + (sel ? "true" : "false") + '" style="width:' + sz + 'px;height:' + sz + 'px"></button>';
  }
  railEl.innerHTML = html;
  railEl.onclick = (ev) => {
    const btn = (ev.target && ev.target.closest) ? ev.target.closest("button[data-day]") : null;
    if (!btn) return;
    STATE.trackDay = btn.dataset.day;
    renderTrackRecord();
  };
}

function trBeeDayStats(doc, shown) {
  const out = {};
  for (let i = 0; i < (shown || []).length; i++) {
    const m = shown[i];
    const rows = trackRows(doc, m);
    const vals = [];
    for (let r = 0; r < rows.length; r++) {
      const rr = trBeeRFromRow(rows[r], 5);
      if (rr) vals.push(rr.rPct);
    }
    vals.sort((a, b) => a - b);
    const med = vals.length ? vals[Math.floor(vals.length / 2)] : null;
    out[m.date] = { med: med, n: rows.length, closed: vals.length };
  }
  return out;
}

function paintTrackOutcomeViz(doc, meta, state, shown) {
  const viz = trBeeEnsureHosts();
  if (!viz) return;
  const bee = document.getElementById("tr-bee");
  const fams = document.getElementById("tr-bee-fams");
  const note = document.getElementById("tr-bee-note");
  const rail = document.getElementById("tr-cal-rail");
  const axis = document.getElementById("tr-bee-axis");

  if (state === "decoding") {
    if (bee) bee.innerHTML = '<p class="tr-empty">decoding the full history…</p>';
    if (fams) fams.innerHTML = "";
    if (note) note.textContent = "";
    if (rail) rail.innerHTML = "";
    return;
  }
  if (!shown || !shown.length) {
    if (bee) bee.innerHTML = '<p class="tr-empty">no days in this tier</p>';
    if (fams) fams.innerHTML = "";
    if (note) note.textContent = "";
    if (rail) rail.innerHTML = "";
    return;
  }

  const dayStats = trBeeDayStats(doc, shown);
  trBeePaintCalendar(rail, shown, STATE.trackDay, dayStats);

  const pack = trBeeCollectDots(doc, meta, state, shown);
  const w = Math.max(320, Math.min(980, (bee && bee.clientWidth) ? bee.clientWidth : 720));
  const h = 168;
  const layout = trBeeLayout(pack.dots, w, h);
  const dayLabel = meta ? ("day " + meta.date) : ("all " + shown.length + " days in filter");
  const html = trBeeSvgHtml(layout, { title: dayLabel + " · " + trackNum(pack.dots.length) + " calls" });
  trBeeFlip(bee, html);

  // Per-family small multiples
  if (fams) {
    let famHtml = "";
    for (let fi = 0; fi < TRACK_FAM_BY_K.length; fi++) {
      const fam = TRACK_FAM_BY_K[fi];
      const sub = pack.dots.filter((d) => d.fam === fam);
      const lw = 220, lh = 96;
      const lay = trBeeLayout(sub, lw, lh);
      famHtml += '<div class="tr-bee-fam" data-fam="' + trackEsc(fam) + '">';
      famHtml += trBeeSvgHtml(lay, { title: fam + " · n " + trackNum(sub.length) });
      famHtml += "</div>";
    }
    fams.innerHTML = famHtml;
  }

  if (axis) {
    axis.textContent = "R-axis = published fwd return % of p0 at closed horizon (prefer h5). Not a stop-distance R-multiple — the record does not carry stop distance.";
  }
  if (note) {
    const bits = [];
    bits.push(trackNum(pack.dots.filter((d) => !d.openOnly).length) + " closed-horizon dots");
    bits.push(trackNum(pack.dots.filter((d) => d.openOnly).length) + " open-only");
    if (pack.capped) bits.push("capped at " + pack.cap + " of " + trackNum(pack.total) + " entries");
    // Freshness / thin honesty
    const buildSession = (typeof DATA !== "undefined" && DATA && DATA.session) ? String(DATA.session) : null;
    const recordEnd = (state === "ok" && doc && doc.session_end) ? String(doc.session_end) : null;
    if (recordEnd && buildSession && recordEnd !== buildSession) {
      bits.push("record ends " + recordEnd + " (build session " + buildSession + ") — stale; rendered as published");
    } else if (shown.length <= 4) {
      bits.push("thin published slice (" + shown.length + " day" + (shown.length === 1 ? "" : "s") + ") — rendered honestly, no invented outcomes");
    }
    const oc = (typeof DATA !== "undefined" && DATA && DATA.outcomes) ? DATA.outcomes : null;
    if (oc && oc.displayText) bits.push("outcomes strip: " + oc.displayText);
    note.textContent = bits.join(" · ");
  }
}
