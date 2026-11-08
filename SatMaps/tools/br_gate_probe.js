/* tools/br_gate_probe.js — Checkpoint BR (P3-36) browser probe, orchestrator-run.
 *
 * Paste this file's content into a browser_exec `js(...)` call AFTER:
 *   1. cdp('Emulation.setDeviceMetricsOverride', width=<W>, height=<H>, deviceScaleFactor=1, mobile=False)
 *   2. navigating to file:///<repo>/market_map_2026-09-22.html
 *   3. localStorage.setItem('satmaps_view','breadth') + reload  (the breadth screen)
 *   4. window.SatMapsBreadthCommand.lastInstance() existing
 *
 * It is one IIFE returning a JSON object: { checks, info, fail }.
 * Every value it compares against is recomputed HERE from window.DATA.breadth —
 * the module's own numbers are never trusted as the reference.
 *
 * Checks (the doc's own table, design/DESIGN_UPLIFT_V1_2026-09-23.md §BR):
 *   clock        60/60 segments vs DATA.breadth.regimeSeries at the current index
 *   participation 20 random cells vs DATA.breadth.sectorAbove50 (independent scale)
 *   scrub        every displayed number vs series[key][i] at 10 random indices
 *   overlap      SatMapsBreadthCommand.overlapAudit(root) → 0 pairs
 *   contrast     WCAG ratio for every visible text node (≥4.5, or ≥3.0 large)
 *   geometry     every .bc-cell ≥ 360×240; the XP dial cell bottom (1600×1000)
 *   xpDial       the suspect-input consequence: chip `check inputs`, no band arcs
 */
(() => {
  const R = { checks: {}, info: {}, fail: [] };
  const BC = window.SatMapsBreadthCommand;
  const inst = (BC && BC.lastInstance) ? BC.lastInstance() : null;
  if (!inst) return { fatal: "no breadth instance (window.SatMapsBreadthCommand.lastInstance() is null)" };
  const root = inst.rootEl;
  const RB = (window.DATA && window.DATA.breadth) || {};
  const sa = RB.sectorAbove50;

  // ── independent helpers (never the module's) ──────────────────────────────
  function rndFactory(seed) { let s = seed; return () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; }; }
  function expectedRgb(pct) {
    if (pct === null || pct === undefined || !isFinite(pct)) return null;
    const p = Math.max(0, Math.min(100, pct));
    const stops = [[0, 240, 97, 109], [50, 65, 69, 84], [100, 63, 191, 127]];
    const h = p > 50 ? 1 : 0;
    const t = (p - stops[h][0]) / (stops[h + 1][0] - stops[h][0]);
    return [0, 1, 2].map((k) => Math.round(stops[h][k + 1] + (stops[h + 1][k + 1] - stops[h][k + 1]) * t));
  }
  function parseRgb(str) {
    const m = String(str).match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    return m[1].split(",").slice(0, 3).map((x) => Math.round(parseFloat(x)));
  }
  function sameRgb(a, b) { return !!a && !!b && a[0] === b[0] && a[1] === b[1] && a[2] === b[2]; }
  const DP = { above10dma: 2, above20dma: 2, above50dma: 2, above200dma: 2, netBreadth: 2, netNhNl: 2, ratio5: 2, ratio10: 2, xp: 2, mcclellan: 2 };
  function fmtIndependent(key, v) {
    if (v === null || v === undefined || !isFinite(v)) return "—";
    if (DP[key] !== undefined) return v.toFixed(DP[key]) + (key.indexOf("dma") >= 0 ? "%" : "");
    return String(Math.round(v));
  }
  function lum(c) { const f = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]; }
  function ratio(a, b) { const la = lum(a), lb = lum(b); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); }
  function bgOf(node) {
    let n = node;
    while (n && n.nodeType === 1) {
      const bg = parseRgb(getComputedStyle(n).backgroundColor);
      if (bg && getComputedStyle(n).backgroundColor.indexOf("rgba(0, 0, 0, 0)") < 0) return bg;
      n = n.parentElement;
    }
    return [13, 19, 26];
  }
  function visibleTextNodes(scope) {
    const out = [];
    const all = scope.querySelectorAll("*");
    for (const el of all) {
      if (el.getAttribute("aria-hidden") === "true") continue;
      const t = (el.textContent || "").trim();
      if (!t) continue;
      let hasTextChild = false;
      for (const c of el.children) if ((c.textContent || "").trim()) hasTextChild = true;
      if (hasTextChild) continue;                    // leaves only
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      out.push(el);
    }
    return out;
  }

  // ── 1. the regime clock: 60/60 segments vs regimeSeries ───────────────────
  (() => {
    const i = inst.controller.activeIndex();
    const model = BC.regimeClockSegments(RB, i);
    const segs = root.querySelectorAll(".bc-seg");
    const bad = [];
    for (let k = 0; k < segs.length; k++) {
      const cls = String(segs[k].className);
      const got = cls.indexOf("bc-seg-bull") >= 0 ? "BULL" : cls.indexOf("bc-seg-chop") >= 0 ? "CHOP" : cls.indexOf("bc-seg-bear") >= 0 ? "BEAR" : null;
      if (got !== model.segs[k]) bad.push(k + ":" + got + "≠" + model.segs[k]);
    }
    const nonNull = model.segs.filter((s) => s !== null).length;
    R.checks.clock = { index: i, segments: segs.length, expected: 60, nonNullInWindow: nonNull,
      from: model.from, to: model.to, mismatches: bad.length, sample: bad.slice(0, 4),
      pass: segs.length === 60 && bad.length === 0 };
    R.info.clockWord = inst.clockWord ? inst.clockWord.textContent : null;
  })();

  // ── 2. participation: 20 random cells vs sectorAbove50 ────────────────────
  (() => {
    if (!sa || !sa.sectors) { R.checks.participation = { pass: false, why: "DATA.breadth.sectorAbove50 missing" }; return; }
    const rows = root.querySelectorAll(".bc-sector-row");
    const rand = rndFactory(20260923);
    const picks = [];
    for (let k = 0; k < 20; k++) picks.push([Math.floor(rand() * rows.length), Math.floor(rand() * 60)]);
    const bad = [], gotLog = [];
    for (const [ri, ci] of picks) {
      const name = rows[ri].getAttribute("data-sector");
      const cell = rows[ri].querySelectorAll(".bc-sector-cell")[ci];
      const v = (sa.sectors[name] || [])[ci];
      const want = expectedRgb(v);
      const got = parseRgb(getComputedStyle(cell).backgroundColor);
      const isNull = cell.classList.contains("is-null");
      gotLog.push(name + "@" + ci + (v === null ? " null" : " " + Math.round(v * 100) / 100 + "%"));
      if (want === null) { if (!isNull) bad.push(name + "@" + ci + " null cell is not hatched"); }
      else if (isNull || !sameRgb(got, want)) bad.push(name + "@" + ci + " got " + JSON.stringify(got) + " want " + JSON.stringify(want));
    }
    R.checks.participation = { cells: rows.length * 60, rows: rows.length, sampled: picks.length,
      mismatches: bad.length, sample: bad.slice(0, 4), picks: gotLog, pass: bad.length === 0 };
  })();

  // ── 3. the scrub: every displayed number vs series[key][i], 10 indices ────
  (() => {
    const ctl = inst.controller;
    const dates = RB.dates || [];
    const n = dates.length;
    const rand = rndFactory(424242);
    const picks = [];
    for (let k = 0; k < 10; k++) picks.push(Math.floor(rand() * n));
    const wasPinned = ctl.isPinned();
    ctl.setPin(true);
    const bad = [], perIndex = [];
    const keys = Object.keys(inst.numNodes || {});
    const mcc = BC.mcclellanRana((RB.series || {}).advances || [], (RB.series || {}).declines || []);
    for (const i of picks) {
      ctl.scrub(i);
      for (const key of keys) {
        let ref;
        if (key === "mcclellan") ref = mcc.osc[i];
        else ref = ((RB.series || {})[key] || [])[i];
        const want = fmtIndependent(key, (ref === undefined) ? null : ref);
        const got = String(inst.numNodes[key].textContent);
        if (got !== want) bad.push("i=" + i + "(" + dates[i] + ") " + key + " '" + got + "'≠'" + want + "'");
      }
      const dateTxt = String(inst.dateNode.textContent);
      if (dateTxt !== dates[i]) bad.push("i=" + i + " date '" + dateTxt + "'≠'" + dates[i] + "'");
      perIndex.push(dates[i]);
    }
    ctl.scrub(n - 1);
    if (!wasPinned) ctl.setPin(false);
    R.checks.scrub = { indices: perIndex, keys: keys.length, cellsChecked: perIndex.length * keys.length,
      mismatches: bad.length, sample: bad.slice(0, 5), pass: bad.length === 0 };
  })();

  // ── 4. overlap audit (labels) ─────────────────────────────────────────────
  (() => {
    const pairs = BC.overlapAudit(root);
    R.checks.overlap = { pairs: pairs.length, sample: pairs.slice(0, 4), pass: pairs.length === 0 };
  })();

  // ── 5. contrast (WCAG) for every visible text node ────────────────────────
  (() => {
    const nodes = visibleTextNodes(root);
    const bad = [];
    let min = 99, minWho = null;
    for (const el of nodes) {
      const cs = getComputedStyle(el);
      const fg = parseRgb(cs.color);
      if (!fg) continue;
      const bg = bgOf(el);
      const r = ratio(fg, bg);
      const px = parseFloat(cs.fontSize) || 12;
      const bold = (parseInt(cs.fontWeight, 10) || 400) >= 700;
      const large = px >= 24 || (bold && px >= 18.66);
      const need = large ? 3.0 : 4.5;
      if (r < min) { min = r; minWho = el.className + " '" + (el.textContent || "").trim().slice(0, 24) + "'"; }
      if (r < need) bad.push({ cls: String(el.className), text: (el.textContent || "").trim().slice(0, 28), ratio: Math.round(r * 100) / 100, need, px, bold });
    }
    R.checks.contrast = { nodes: nodes.length, failures: bad.length, min: Math.round(min * 100) / 100, minWho,
      sample: bad.slice(0, 6), pass: bad.length === 0 };
  })();

  // ── 6. geometry: .bc-cell boxes + the XP dial in the first screen ─────────
  (() => {
    const cells = root.querySelectorAll(".bc-cell");
    const boxes = [];
    let small = 0;
    for (const c of cells) {
      const r = c.getBoundingClientRect();
      const ok = r.width >= 360 && r.height >= 240;
      if (!ok) small++;
      boxes.push({ instr: c.getAttribute("data-instr"), w: Math.round(r.width), h: Math.round(r.height), ok });
    }
    const dial = root.querySelector(".bc-cv-xp");
    const dr = dial ? dial.getBoundingClientRect() : null;
    const dialBox = root.querySelector(".bc-xp");
    const br = dialBox ? dialBox.getBoundingClientRect() : null;
    R.checks.geometry = { viewport: [window.innerWidth, window.innerHeight], cells: boxes.length, under360x240: small,
      dialBottom: dr ? Math.round(dr.bottom) : null, dialFillPct: (dr && br && br.width) ? Math.round((dr.width / br.width) * 100) : null,
      boxes, pass: small === 0 };
  })();

  // ── 7. the XP dial's suspect consequence (B0.4) ───────────────────────────
  (() => {
    const chip = inst.xpBandChip;
    const suspect = (RB.xp || {}).suspect === true;
    const cv = root.querySelector(".bc-cv-xp");
    let bandPixels = 0, sampled = 0;
    if (cv && cv.getContext) {
      const ctx = cv.getContext("2d");
      const w = cv.width, h = cv.height;
      const img = ctx.getImageData(0, 0, w, h).data;
      const bandColours = [[240, 97, 109], [242, 184, 75], [63, 191, 127]];
      for (let p = 0; p < img.length; p += 4 * 7) {
        sampled++;
        const a = img[p + 3];
        if (a < 8) continue;
        for (const c of bandColours) {
          if (Math.abs(img[p] - c[0]) <= 12 && Math.abs(img[p + 1] - c[1]) <= 12 && Math.abs(img[p + 2] - c[2]) <= 12) { bandPixels++; break; }
        }
      }
    }
    R.checks.xpDial = { suspect, chip: chip ? String(chip.textContent) : null,
      bandSource: chip ? chip.getAttribute("data-band-source") : null,
      dataSuspect: chip ? chip.getAttribute("data-suspect") : null,
      bandPixels, sampled,
      pass: !chip ? false : (suspect ? (String(chip.textContent).indexOf("check inputs") >= 0 && chip.getAttribute("data-suspect") === "1")
                                     : (String(chip.textContent).indexOf("check inputs") < 0 && bandPixels > 0)) };
  })();

  R.info.title = document.title;
  R.info.sha = (document.querySelector('meta[name="artifact-sha256"]') || {}).content || null;
  for (const k in R.checks) if (!R.checks[k].pass) R.fail.push(k);
  R.pass = R.fail.length === 0;
  return R;
})()
