/* ── §5.17 / §6.2 Theme analytics drawer (visual-only, existing fields) ── */
let THEME_DRAWER_NAME = null;
let THEME_DRAWER_BACK = null;

function themeDrawerReducedMotion() {
  try {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (_) { return false; }
}

function themeMembersFor(themeName) {
  const rows = (typeof allActiveRows === "function") ? allActiveRows() : ((DATA && DATA.rows) || []);
  return rows.filter((r) => r && r.sub === themeName);
}

function themeMetaByName(themeName) {
  if (!DATA || !Array.isArray(DATA.themes)) return null;
  return DATA.themes.find((t) => t && t.name === themeName) || null;
}

function classifySetupFamily(r) {
  try {
    const st = Array.isArray(r.setups) ? r.setups.map((s) => String(s || "").toUpperCase()) : [];
    const pf = String(r.planFamily || "").toUpperCase();
    const all = st.concat(pf ? [pf] : []);
    if (r.epCatalyst === true || all.some((x) => x === "EP" || x.indexOf("EP_") === 0 || x === "DAY1_EP" || x === "DELAYED_EP")) return "EP";
    if (r.ipo) return "IPO";
    if (all.some((x) => x.indexOf("PULLBACK") >= 0 || x === "MA_RECLAIM" || x === "MA_PULLBACK")) return "Pullback";
    if (all.some((x) => x.indexOf("BREAK") >= 0 || x === "BASE_ON_BASE" || x === "HVC_RECLAIM" || /\bBO\b/.test(x))) return "Breakout";
    if (all.length) return "Other";
  } catch (_) {}
  return null;
}

function fmtSigned(v, digits) {
  if (v === null || v === undefined || !isFinite(Number(v))) return "—";
  const n = Number(v);
  const d = digits == null ? 1 : digits;
  return (n >= 0 ? "+" : "") + n.toFixed(d);
}

function paintTdStrengthStrip(meta) {
  const wrap = document.createElement("div");
  wrap.className = "td-rs-strip";
  wrap.setAttribute("data-el", "td-rs-strip");
  const windows = [
    { l: "1D", v: meta && meta.medianRel1d },
    { l: "5D", v: meta && meta.medianRel5d },
    { l: "20D", v: meta && meta.medianRel20d },
    { l: "63D", v: meta && meta.medianRel63d }
  ];
  const maxAbs = Math.max(4, ...windows.map((w) => (isFinite(Number(w.v)) ? Math.abs(Number(w.v)) : 0)));
  windows.forEach((w) => {
    const cell = document.createElement("div");
    cell.className = "td-rs-cell";
    const lab = document.createElement("div");
    lab.className = "td-mini-lab";
    lab.textContent = w.l;
    cell.appendChild(lab);
    const bar = document.createElement("div");
    bar.className = "td-rs-bar";
    const fill = document.createElement("i");
    if (w.v === null || w.v === undefined || !isFinite(Number(w.v))) {
      fill.style.width = "0%";
      fill.className = "na";
    } else {
      const pct = Math.max(0, Math.min(100, (Math.abs(Number(w.v)) / maxAbs) * 100));
      fill.style.width = pct.toFixed(0) + "%";
      fill.className = Number(w.v) >= 0 ? "up" : "down";
    }
    bar.appendChild(fill);
    cell.appendChild(bar);
    const val = document.createElement("div");
    val.className = "td-rs-val " + ((Number(w.v) >= 0) ? "up" : "down");
    val.textContent = (w.v === null || w.v === undefined || !isFinite(Number(w.v))) ? "—" : (fmtSigned(w.v, 1) + "pp");
    cell.appendChild(val);
    wrap.appendChild(cell);
  });
  return wrap;
}

function paintTdRankLine(meta) {
  const el = document.createElement("div");
  el.className = "td-rs-ranks";
  if (!meta) { el.textContent = "RS ranks —"; return el; }
  const parts = [];
  if (meta.rankRs63 != null) parts.push("RS63 rank #" + meta.rankRs63);
  if (meta.rankRs20 != null) parts.push("RS20 rank #" + meta.rankRs20);
  if (meta.rankDelta5d != null) {
    const d = Number(meta.rankDelta5d);
    parts.push("δ5d " + (d > 0 ? "▲" + d : (d < 0 ? "▼" + Math.abs(d) : "0")));
  }
  el.textContent = parts.length ? parts.join("  ·  ") : "RS ranks not in payload";
  // Rank spark omitted: no multi-window rank history in payload (see Slice G gap).
  return el;
}

function paintTdWaffles(members, lowSample) {
  const wrap = document.createElement("div");
  wrap.className = "td-waffles";
  wrap.setAttribute("data-el", "td-participation-waffle");
  if (lowSample) {
    const na = document.createElement("div");
    na.className = "muted";
    na.style.fontSize = "11px";
    na.style.fontFamily = "var(--font-num, monospace)";
    na.textContent = "n/a (fewer than 5 names)";
    wrap.appendChild(na);
    return wrap;
  }
  const specs = [
    { key: "above20", label: "above 20DMA", short: "20" },
    { key: "above50", label: "above 50DMA", short: "50" },
    { key: "above200", label: "above 200DMA", short: "200" }
  ];
  const reduced = themeDrawerReducedMotion();
  specs.forEach((sp, si) => {
    let elig = 0, on = 0;
    members.forEach((r) => {
      const v = r[sp.key];
      if (v === null || v === undefined) return;
      elig++;
      if (v) on++;
    });
    const card = document.createElement("div");
    card.className = "td-waffle";
    const lab = document.createElement("div");
    lab.className = "td-waffle-lab";
    if (!elig) {
      lab.textContent = sp.label + " · not on members";
      card.appendChild(lab);
      wrap.appendChild(card);
      return;
    }
    const pct = (100 * on) / elig;
    const filled = Math.max(0, Math.min(100, Math.round(pct)));
    lab.textContent = sp.label + " · " + (Math.round(pct * 10) / 10) + "% of " + elig;
    card.appendChild(lab);
    const grid = document.createElement("div");
    grid.className = "td-waffle-grid";
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", filled + " of 100 ≈ " + sp.label);
    for (let i = 0; i < 100; i++) {
      const cell = document.createElement("i");
      cell.className = i < filled ? "w-on" : "w-off";
      cell.style.setProperty("--w-delay", (si * 30 + i * 3) + "ms");
      if (reduced) cell.classList.add("no-motion");
      cell.title = (i < filled)
        ? ((i + 1) + " of 100 ≈ " + filled + "% " + sp.label + " (n=" + elig + ")")
        : (filled + " of 100 filled · " + sp.label);
      grid.appendChild(cell);
    }
    card.appendChild(grid);
    wrap.appendChild(card);
  });
  return wrap;
}

function paintTdAdvDec(members, period) {
  const wrap = document.createElement("div");
  wrap.className = "td-advdec";
  let adv = 0, dec = 0, flat = 0;
  members.forEach((r) => {
    const v = valueOf(r, period);
    if (v === null || v === undefined || !isFinite(Number(v))) return;
    if (Number(v) > 0) adv++;
    else if (Number(v) < 0) dec++;
    else flat++;
  });
  const tot = adv + dec + flat;
  wrap.textContent = "adv " + adv + " / dec " + dec + (flat ? (" / flat " + flat) : "") + " · window " + (PERIOD_LABEL[period] || (period + "d"));
  if (tot > 0) {
    const bar = document.createElement("div");
    bar.className = "td-advdec-bar";
    const u = document.createElement("i");
    u.className = "up";
    u.style.width = ((100 * adv) / tot).toFixed(1) + "%";
    const d = document.createElement("i");
    d.className = "down";
    d.style.width = ((100 * dec) / tot).toFixed(1) + "%";
    bar.appendChild(u);
    bar.appendChild(d);
    wrap.appendChild(bar);
  }
  return wrap;
}

function paintTdDotStrip(members, period) {
  const host = document.createElement("div");
  host.className = "td-dots";
  host.setAttribute("data-el", "td-member-dots");
  const pts = members.map((r) => {
    const v = valueOf(r, period);
    return { r, v: (v === null || v === undefined || !isFinite(Number(v))) ? null : Number(v) };
  }).filter((p) => p.v !== null);
  if (!pts.length) {
    host.innerHTML = '<div class="muted" style="font-size:11px">member returns not available for this window</div>';
    return host;
  }
  const vals = pts.map((p) => p.v);
  let min = Math.min(...vals, 0), max = Math.max(...vals, 0);
  if (min === max) { min -= 1; max += 1; }
  const w = 520, h = 46, pad = 20;
  const x = (v) => pad + ((v - min) / (max - min)) * (w - 2 * pad);
  const x0 = x(0);
  let circles = "";
  pts.forEach((p) => {
    const cx = x(p.v).toFixed(1);
    const fill = p.v >= 0 ? "var(--up)" : "var(--down)";
    circles += '<circle class="td-dot" data-sym="' + String(p.r.s).replace(/"/g, "") + '" cx="' + cx + '" cy="22" r="4.5" fill="' + fill + '" opacity="0.8" title="' + p.r.s + " " + fmtSigned(p.v, 2) + '%">' +
      "<title>" + p.r.s + " " + fmtSigned(p.v, 2) + "%</title></circle>";
  });
  host.innerHTML = '<svg viewBox="0 0 ' + w + " " + h + '" width="100%" height="46" aria-label="Member return dispersion">' +
    '<line x1="' + x0.toFixed(1) + '" y1="8" x2="' + x0.toFixed(1) + '" y2="36" stroke="var(--sig-ink)" stroke-width="1"/>' +
    circles +
    '<text x="4" y="44" font-size="10" fill="var(--ink-3,#5c5c5c)" font-family="var(--font-num,monospace)">member return dispersion · 0 line · click → stock</text></svg>';
  host.querySelectorAll(".td-dot").forEach((c) => {
    c.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const sym = c.getAttribute("data-sym");
      if (sym) openStockFromTheme(sym);
    });
  });
  return host;
}

function paintTdSetupStack(members) {
  const host = document.createElement("div");
  host.setAttribute("data-el", "td-setup-stack");
  const order = ["Breakout", "Pullback", "EP", "IPO", "Other"];
  const colors = {
    Breakout: "var(--up)",
    Pullback: "var(--ramp-7, #F59E0B)",
    EP: "var(--sig-cobalt, #1F3BFF)",
    IPO: "var(--ink-3, #5c5c5c)",
    Other: "var(--hover, #E8E3D8)"
  };
  const counts = { Breakout: 0, Pullback: 0, EP: 0, IPO: 0, Other: 0 };
  members.forEach((r) => {
    const f = classifySetupFamily(r);
    if (f && counts[f] != null) counts[f]++;
  });
  const total = order.reduce((a, k) => a + counts[k], 0);
  const stack = document.createElement("div");
  stack.className = "td-setup-stack";
  if (!total) {
    host.innerHTML = '<div class="muted" style="font-size:11px">no setup-family tags on members</div>';
    return host;
  }
  order.forEach((k) => {
    if (!counts[k]) return;
    const i = document.createElement("i");
    i.style.width = ((100 * counts[k]) / total).toFixed(2) + "%";
    i.style.background = colors[k];
    i.title = k + " " + counts[k];
    stack.appendChild(i);
  });
  host.appendChild(stack);
  const legend = document.createElement("div");
  legend.className = "td-setup-legend";
  order.forEach((k) => {
    const span = document.createElement("span");
    span.innerHTML = '<i style="background:' + colors[k] + '"></i>' + k + " " + counts[k];
    legend.appendChild(span);
  });
  host.appendChild(legend);
  return host;
}

function paintTdSlope(members, period) {
  const host = document.createElement("div");
  host.className = "td-slope";
  host.setAttribute("data-el", "td-slope");
  const scored = members
    .filter((r) => typeof r.rs63Pctile === "number" && isFinite(r.rs63Pctile))
    .slice()
    .sort((a, b) => b.rs63Pctile - a.rs63Pctile);
  const leaders = scored.slice(0, 5);
  const laggards = scored.slice(-3).reverse();
  const picks = leaders.concat(laggards.filter((r) => !leaders.includes(r)));
  const lab = document.createElement("div");
  lab.className = "td-slope-lab";
  lab.textContent = "leaders/laggards · c63% → " + (PERIOD_LABEL[period] || (period + "d")) + "% (by RS63 pctile)";
  host.appendChild(lab);
  if (picks.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = "need ≥2 members with rs63Pctile for slope";
    host.appendChild(m);
    return host;
  }
  const series = picks.map((r) => {
    const v0 = (typeof r.c63 === "number" && isFinite(r.c63)) ? r.c63 : null;
    const v1raw = valueOf(r, period);
    const v1 = (v1raw === null || v1raw === undefined || !isFinite(Number(v1raw))) ? null : Number(v1raw);
    return { r, v0, v1 };
  }).filter((s) => s.v0 !== null && s.v1 !== null);
  if (series.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = "c63 / window returns missing for slope";
    host.appendChild(m);
    return host;
  }
  const vals = series.flatMap((s) => [s.v0, s.v1]);
  let vmin = Math.min(...vals), vmax = Math.max(...vals);
  if (vmin === vmax) { vmin -= 1; vmax += 1; }
  const w = 520, h = 160, pad = 28, right = 90;
  const y = (v) => pad + (1 - (v - vmin) / (vmax - vmin)) * (h - 2 * pad);
  const x0 = pad, x1 = w - right;
  let lines = "";
  series.forEach((s) => {
    const col = s.v1 >= 0 ? "var(--up)" : "var(--down)";
    const y0 = y(s.v0).toFixed(1), y1 = y(s.v1).toFixed(1);
    lines += '<line x1="' + x0 + '" y1="' + y0 + '" x2="' + x1 + '" y2="' + y1 + '" stroke="' + col + '" stroke-width="2"/>';
    lines += '<circle class="td-dot" data-sym="' + s.r.s + '" cx="' + x0 + '" cy="' + y0 + '" r="3.5" fill="' + col + '"/>';
    lines += '<circle class="td-dot" data-sym="' + s.r.s + '" cx="' + x1 + '" cy="' + y1 + '" r="3.5" fill="' + col + '"/>';
    lines += '<text class="td-slope-hit" data-sym="' + s.r.s + '" x="' + (x1 + 6) + '" y="' + (Number(y1) + 4) + '" font-size="11" font-family="var(--font-num,monospace)" fill="' + col + '" style="cursor:pointer">' + s.r.s + " " + fmtSigned(s.v1, 1) + "</text>";
  });
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", "160");
  svg.innerHTML = lines;
  host.appendChild(svg);
  host.querySelectorAll("[data-sym]").forEach((el) => {
    el.addEventListener("click", (ev) => {
      ev.stopPropagation();
      openStockFromTheme(el.getAttribute("data-sym"));
    });
  });
  return host;
}

function paintTdRrg(meta) {
  const host = document.createElement("div");
  host.className = "td-rrg";
  host.setAttribute("data-el", "td-rrg");
  const sectorName = meta && meta.sector;
  const sectors = (DATA && DATA.rrg && Array.isArray(DATA.rrg.sectors)) ? DATA.rrg.sectors : [];
  const sec = sectorName ? sectors.find((s) => s.sector === sectorName) : null;
  if (!sec || !Array.isArray(sec.tail) || sec.tail.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = sectorName
      ? ("RRG tail for parent sector \"" + sectorName + "\" not in payload")
      : "parent sector / RRG not available";
    host.appendChild(m);
    return host;
  }
  const cap = document.createElement("div");
  cap.className = "td-rrg-cap";
  cap.textContent = "sector RRG tail (parent: " + sec.sector + ") · " + (sec.quadrant || "—");
  host.appendChild(cap);
  const w = 260, h = 180, pad = 16;
  const xs = sec.tail.map((p) => p.x), ys = sec.tail.map((p) => p.y);
  let xmin = Math.min(...xs, 100), xmax = Math.max(...xs, 100);
  let ymin = Math.min(...ys, 100), ymax = Math.max(...ys, 100);
  const dx = Math.max(4, xmax - xmin), dy = Math.max(4, ymax - ymin);
  xmin -= dx * 0.1; xmax += dx * 0.1; ymin -= dy * 0.1; ymax += dy * 0.1;
  const px = (x) => pad + ((x - xmin) / (xmax - xmin)) * (w - 2 * pad);
  const py = (y) => pad + (1 - (y - ymin) / (ymax - ymin)) * (h - 2 * pad);
  const cx = px(100), cy = py(100);
  let path = "";
  sec.tail.forEach((p, i) => {
    path += (i === 0 ? "M" : "L") + px(p.x).toFixed(1) + "," + py(p.y).toFixed(1);
  });
  const last = sec.tail[sec.tail.length - 1];
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", "180");
  svg.innerHTML =
    '<rect x="0" y="0" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--sig-cobalt)" opacity="0.06"/>' +
    '<rect x="' + (w / 2) + '" y="0" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--up)" opacity="0.08"/>' +
    '<rect x="0" y="' + (h / 2) + '" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--down)" opacity="0.08"/>' +
    '<rect x="' + (w / 2) + '" y="' + (h / 2) + '" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--warn,#B45309)" opacity="0.06"/>' +
    '<line x1="' + cx.toFixed(1) + '" y1="0" x2="' + cx.toFixed(1) + '" y2="' + h + '" stroke="var(--sig-ink)" stroke-width="1"/>' +
    '<line x1="0" y1="' + cy.toFixed(1) + '" x2="' + w + '" y2="' + cy.toFixed(1) + '" stroke="var(--sig-ink)" stroke-width="1"/>' +
    '<path d="' + path + '" fill="none" stroke="var(--sig-cobalt)" stroke-width="2.5"/>' +
    '<rect x="' + (px(last.x) - 4) + '" y="' + (py(last.y) - 4) + '" width="8" height="8" fill="var(--sig-cobalt)"/>' +
    '<text x="8" y="14" font-size="10" fill="var(--ink-3,#5c5c5c)" font-family="var(--font-num,monospace)">LEADING</text>' +
    '<text x="' + (w - 70) + '" y="' + (h - 6) + '" font-size="10" fill="var(--ink-3,#5c5c5c)" font-family="var(--font-num,monospace)">LAGGING</text>';
  host.appendChild(svg);
  return host;
}

function tdSection(flag, nodes) {
  const sec = document.createElement("section");
  sec.className = "td-sec";
  const f = document.createElement("div");
  f.className = "td-flag";
  f.textContent = flag;
  sec.appendChild(f);
  const inner = document.createElement("div");
  inner.className = "td-sec-inner";
  (Array.isArray(nodes) ? nodes : [nodes]).forEach((n) => { if (n) inner.appendChild(n); });
  sec.appendChild(inner);
  return sec;
}

function openStockFromTheme(sym) {
  THEME_DRAWER_BACK = THEME_DRAWER_NAME;
  closeThemeDrawer({ keepBack: true });
  if (typeof openDrawer === "function") openDrawer(sym);
  const back = document.getElementById("d-theme-back");
  if (back) {
    back.hidden = false;
    back.textContent = "‹ " + (THEME_DRAWER_BACK || "Theme");
    back.onclick = () => {
      const name = THEME_DRAWER_BACK;
      THEME_DRAWER_BACK = null;
      back.hidden = true;
      if (typeof closeDrawer === "function") closeDrawer();
      if (name) openThemeDrawer(name);
    };
  }
}

function closeThemeDrawer(opts) {
  const d = document.getElementById("theme-drawer");
  if (!d) return;
  d.classList.remove("open", "sig-wipe");
  d.hidden = true;
  if (!(opts && opts.keepBack)) {
    THEME_DRAWER_NAME = null;
  }
}

function openThemeDrawer(themeName) {
  const d = document.getElementById("theme-drawer");
  if (!d || !themeName) return;
  const meta = themeMetaByName(themeName);
  const members = themeMembersFor(themeName);
  const period = (typeof STATE !== "undefined" && STATE.period) ? STATE.period : 1;
  THEME_DRAWER_NAME = themeName;

  // Close stock drawer when opening theme
  try {
    const sd = document.getElementById("drawer");
    if (sd) sd.classList.remove("open");
    const back = document.getElementById("d-theme-back");
    if (back) back.hidden = true;
    THEME_DRAWER_BACK = null;
  } catch (_) {}

  const title = document.getElementById("td-title");
  if (title) {
    const sector = (meta && meta.sector) ? meta.sector : "";
    const ind = (meta && meta.ind) ? meta.ind : "";
    title.textContent = (sector ? (sector + " › ") : "") + themeName;
    title.title = [sector, ind, themeName].filter(Boolean).join(" · ");
  }

  const rankline = document.getElementById("td-rankline");
  if (rankline) {
    rankline.innerHTML = "";
    const rank = (DATA && DATA.themeRanks && DATA.themeRanks[themeName]) || null;
    if (rank) {
      const rb = document.createElement("span");
      rb.className = "td-rank" + (rank === 1 ? " is-top" : "");
      rb.textContent = "#" + rank;
      rankline.appendChild(rb);
    }
    if (meta && meta.stateToken) {
      const st = document.createElement("span");
      st.className = "td-stamp up";
      st.textContent = meta.stateToken;
      rankline.appendChild(st);
    }
    if (meta && meta.state) {
      const st = document.createElement("span");
      st.className = "td-stamp" + (meta.state === "LOW_SAMPLE" ? " warn" : " up");
      st.textContent = meta.state;
      rankline.appendChild(st);
    }
    const hero = document.createElement("span");
    hero.className = "td-hero";
    const rel = meta ? relForPeriod(meta) : null;
    const hv = rel ? rel.v : (meta && meta.medianC);
    hero.textContent = (hv === null || hv === undefined || !isFinite(Number(hv))) ? "—" : (fmtSigned(hv, 2) + "%");
    hero.classList.add(Number(hv) >= 0 ? "up" : "down");
    rankline.appendChild(hero);
  }

  const metaEl = document.getElementById("td-meta");
  if (metaEl) {
    const n = members.length || (meta && meta.count) || 0;
    const to = meta && meta.turnoverCr != null ? ("₹" + Number(meta.turnoverCr).toFixed(0) + " Cr") : "—";
    const rv = meta && meta.themeRvol != null ? (Number(meta.themeRvol).toFixed(1) + "×") : "—";
    const sess = (DATA && DATA.session) ? DATA.session : "—";
    metaEl.textContent = n + " names · " + to + " · rVol " + rv + " · data " + sess + " · window " + (PERIOD_LABEL[period] || period);
  }

  const lowSample = !!(meta && (meta.state === "LOW_SAMPLE" || (meta.count != null && meta.count < 5))) || members.length < 5;
  const warn = document.getElementById("td-warn");
  if (warn) {
    if (lowSample) {
      warn.hidden = false;
      warn.textContent = "Only " + members.length + " names — read with care";
    } else {
      warn.hidden = true;
      warn.textContent = "";
    }
  }

  const body = document.getElementById("td-body");
  if (body) {
    body.innerHTML = "";
    // STRENGTH
    const strengthNodes = [paintTdStrengthStrip(meta), paintTdRankLine(meta)];
    const rrg = paintTdRrg(meta);
    if (rrg) strengthNodes.push(rrg);
    body.appendChild(tdSection("STRENGTH", strengthNodes));

    // PARTICIPATION
    const partNodes = [];
    if (!lowSample) {
      partNodes.push(paintTdAdvDec(members, period));
      partNodes.push(paintTdWaffles(members, false));
      partNodes.push(paintTdDotStrip(members, period));
    } else {
      partNodes.push(paintTdWaffles(members, true));
      const na = document.createElement("div");
      na.className = "muted";
      na.style.fontSize = "11px";
      na.style.fontFamily = "var(--font-num, monospace)";
      na.textContent = "participation % and dot strip n/a (fewer than 5 names)";
      partNodes.push(na);
    }
    body.appendChild(tdSection("PARTICIPATION", partNodes));

    // STRUCTURE
    const structNodes = [paintTdSetupStack(members), paintTdSlope(members, period)];
    body.appendChild(tdSection("STRUCTURE", structNodes));

    // TIMING note — seasonality omitted
    const timing = document.createElement("div");
    timing.style.fontSize = "11px";
    timing.style.fontFamily = "var(--font-num, monospace)";
    timing.innerHTML = 'Seasonality month heat-ring <span class="td-stamp warn">row 83 · omitted</span> — not present as shadow in this payload.';
    body.appendChild(tdSection("TIMING", timing));

    // Stagger delays
    const reduced = themeDrawerReducedMotion();
    [...body.querySelectorAll(".td-sec")].forEach((sec, i) => {
      sec.style.setProperty("--td-delay", (i * 40) + "ms");
      if (reduced) sec.classList.add("no-motion");
    });
  }

  d.hidden = false;
  // force reflow then open with wipe
  void d.offsetWidth;
  d.classList.add("open");
  if (!themeDrawerReducedMotion()) d.classList.add("sig-wipe");
  else d.classList.add("no-motion");
  setTimeout(() => {
    const c = document.getElementById("theme-drawer-close");
    if (c) c.focus();
  }, 50);
}

function wireThemeDrawerChrome() {
  const closeBtn = document.getElementById("theme-drawer-close");
  if (closeBtn) closeBtn.addEventListener("click", () => closeThemeDrawer());
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const sd = document.getElementById("drawer");
    const td = document.getElementById("theme-drawer");
    if (sd && sd.classList.contains("open")) return; // stock drawer handler owns Esc
    if (td && !td.hidden && td.classList.contains("open")) {
      e.stopPropagation();
      closeThemeDrawer();
    }
  }, true);
}

if (typeof window !== "undefined") {
  window.openThemeDrawer = openThemeDrawer;
  window.closeThemeDrawer = closeThemeDrawer;
}
try { wireThemeDrawerChrome(); } catch (_) {}
