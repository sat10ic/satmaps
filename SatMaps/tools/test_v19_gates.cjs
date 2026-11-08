// tools/test_v19_gates.cjs — V19 accessibility + interaction-performance + timed-correctness gates
// attribution-id: attr-satmaps-v19-20260920-184
//
// Build-graph node V19 ("Pass accessibility, interaction performance and timed-correctness gates",
// deps V12-V18, V20, V25, V26), acceptance clauses:
//   1. Normal text contrast >= 4.5:1; non-color status, visible focus, semantic drawers/dialogs,
//      focus trap/return, keyboard parity and assistive labels pass on every final surface.
//   2. Reduced motion preserves every analytical task; no idle animation remains; target-hardware
//      frame and input timings meet the frozen V00A budgets on declared density.
//   3. Representative beginner and pro users complete normal, no-trade, missing-data and
//      unsafe-name tasks within the vision targets and correctly explain eligibility and
//      invalidation.
//   4. Failures record task, viewport, timing and correctness; visual polish alone cannot pass.
//
// Method notes (honesty):
//   - Contrast is measured on the REAL rendered tree: every visible text node's composited
//     foreground (color x inherited opacity) against its composited background (ancestor
//     background-color chain) — not on the declared token pairs (the main harness already checks
//     those). WCAG 1.4.3 thresholds: 4.5 normal text, 3.0 large text (>=24px or >=18.66px bold).
//     Inactive/disabled controls are exempt from 1.4.3 and are counted, not asserted.
//     Visually-hidden text (sr-only / sub-2px boxes) carries no visual contrast requirement.
//   - Frame and input timings use the frozen V00A budgets (design/V00A_RTS_BENCHMARK.json) with
//     warmed-up repeated samples and percentile pass rules, on both declared viewports
//     (1440x900 default, 1280x800 compact) and both desk densities.
//   - The "representative users" in the timed tasks are SCRIPTED paths (a guided pointer path as
//     the beginner, a hotkey path as the pro), measured wall-clock. No human timing run is claimed.
//   - Size floor: the owner-approved SIZE-BUDGET ruling is asserted here as well
//     ({"min_size_px": 8, rationale: "Press Start 2P is native at 8px."}), plus the stronger
//     structural claim that every sub-12px size renders the pixel face.
//
// Run: node tools/test_v19_gates.cjs < /dev/null   (plain, foreground)

"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");
const OUT = path.join(SATMAPS, "design", "data", "v19_gates_results.json");

const BENCH = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "V00A_RTS_BENCHMARK.json"), "utf8"));
const BUDGETS = BENCH.predeclared_budgets;
const VIEWPORTS = {
  default: BENCH.environment.viewport_default,   // 1440x900
  compact: BENCH.environment.viewport_compact    // 1280x800
};
const VISION_TARGETS = { beginner_s: 60, pro_s: 15 }; // V00A vision targets (60 s new-trader / 15 s pro)

const results = {
  attribution_id: "attr-satmaps-v19-20260920-184",
  generated_at: new Date().toISOString(),
  viewports: VIEWPORTS,
  tasks: [],
  measures: {},
  contrast: {},
  failures: []
};

let passed = 0;
let failed = 0;

function assert(condition, message, detail) {
  if (condition) {
    console.log(`  [PASS] ${message}`);
    passed++;
  } else {
    console.error(`  [FAIL] ${message}${detail !== undefined ? " :: " + JSON.stringify(detail).slice(0, 700) : ""}`);
    failed++;
    results.failures.push({ check: message, detail: detail === undefined ? null : detail });
  }
}

/* ---------------------------------------------------------------- in-page probes */

const CONTRAST_WALK = () => {
  function parse(c) {
    const m = /rgba?\(([^)]+)\)/.exec(c);
    if (!m) return null;
    const p = m[1].split(",").map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  }
  function lin(c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
  function lum(c) { return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b); }
  function over(fg, bg) {
    return { r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a),
      b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 };
  }
  function ratio(a, b) { const L1 = lum(a), L2 = lum(b); return (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05); }
  function bgOf(el) {
    let bg = { r: 244, g: 241, b: 233, a: 1 }; // --ink-canvas page field fallback
    const chain = [];
    let n = el;
    while (n && n !== document.documentElement.parentNode) { chain.unshift(n); n = n.parentElement; }
    for (const e of chain) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c && c.a > 0) bg = c.a >= 1 ? c : over(c, bg);
    }
    return bg;
  }
  const violations = [];
  let checked = 0, exempt = 0;
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walk.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || !el.getClientRects().length) continue;
    const st = getComputedStyle(el);
    if (st.visibility === "hidden" || st.opacity === "0") continue;
    const rect = el.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) continue;        // visually hidden (sr-only)
    if (el.closest(".sr-only") || el.classList.contains("sr-only")) continue;
    const fs = parseFloat(st.fontSize);
    const bold = (parseInt(st.fontWeight, 10) || 400) >= 700;
    let fg = parse(st.color);
    if (!fg) continue;
    let op = 1, m = el;
    while (m && m !== document.documentElement.parentNode) {
      const o = parseFloat(getComputedStyle(m).opacity);
      if (!isNaN(o)) op *= o;
      m = m.parentElement;
    }
    if (op < 1) fg = { r: fg.r, g: fg.g, b: fg.b, a: fg.a * op };
    const bg = bgOf(el);
    const eff = fg.a < 1 ? over(fg, bg) : fg;
    const r = ratio(eff, bg);
    const need = (fs >= 24 || (bold && fs >= 18.66)) ? 3 : 4.5;
    const disabled = !!(el.disabled || el.closest("[disabled]") || el.closest('[aria-disabled="true"]'));
    if (r < need) {
      if (disabled) { exempt++; continue; }                 // WCAG 1.4.3: inactive controls exempt
      violations.push({ text: n.textContent.trim().slice(0, 44), cls: String(el.className || el.tagName),
        fs, ratio: Math.round(r * 100) / 100, need });
    }
    checked++;
  }
  return { checked, exempt, violations };
};

const NONCOLOR_WALK = () => {
  const ATTRS = ["data-state", "data-led", "data-honest-state", "data-verdict", "data-eligibility",
    "data-plan-state", "data-prov", "data-supply-state", "data-heat-state", "data-availability",
    "data-empty", "data-reason"];
  const out = [];
  ATTRS.forEach((a) => {
    document.querySelectorAll("[" + a + "]").forEach((el) => {
      if (!el.getClientRects().length) return;
      const st = getComputedStyle(el);
      if (st.visibility === "hidden" || st.opacity === "0") return;
      const attrVal = el.getAttribute(a) || "";
      if (!attrVal || attrVal === "none" || attrVal === "false") return;
      const words = (el.textContent || "").trim();
      const name = (el.getAttribute("aria-label") || el.getAttribute("title") || "").trim();
      if (!words && !name) out.push({ attr: a, val: attrVal, cls: String(el.className || el.tagName) });
    });
  });
  return out;
};

const LABELS_WALK = () => {
  const unlabeled = [];
  document.querySelectorAll("button, a[href], input, select, textarea, [tabindex]").forEach((el) => {
    if (!el.getClientRects().length) return;
    const st = getComputedStyle(el);
    if (st.visibility === "hidden") return;
    const name = (el.getAttribute("aria-label") || "").trim() ||
      (el.getAttribute("aria-labelledby") ? "labelledby" : "") ||
      (el.getAttribute("title") || "").trim() || (el.textContent || "").trim();
    if (!name) unlabeled.push(el.tagName + "." + String(el.className).slice(0, 40));
  });
  const svgBad = [];
  document.querySelectorAll("svg").forEach((s) => {
    if (!s.getClientRects().length) return;
    const labelled = s.getAttribute("aria-label") || s.getAttribute("aria-labelledby") || s.querySelector("title");
    const hidden = s.getAttribute("aria-hidden") === "true" || s.getAttribute("role") === "presentation";
    if (!labelled && !hidden) svgBad.push(String(s.className.baseVal || s.className || s.id).slice(0, 40));
  });
  return { unlabeled, svgBad };
};

// size floor: owner SIZE-BUDGET min_size_px, plus every sub-12px size renders the pixel face
const TYPE_FLOOR_WALK = () => {
  const acc = {};
  const offFace = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walk.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || !el.getClientRects().length) continue;
    const st = getComputedStyle(el);
    if (st.visibility === "hidden" || st.opacity === "0") continue;
    const fs = Math.round(parseFloat(st.fontSize));
    acc[fs] = (acc[fs] || 0) + 1;
    if (fs < 12 && !/SatPixel/.test(st.fontFamily)) offFace.push({ fs, cls: String(el.className || el.tagName) });
  }
  const sizes = Object.keys(acc).map(Number);
  return { min: Math.min.apply(null, sizes), distinct: sizes.length, offFace: offFace.slice(0, 6), hist: acc };
};

const FRAME_MEASURE = () => {
  return (async () => {
    const settle = async () => {
      for (let i = 0; i < 90; i++) {
        if (!window.RTSAtlas.isTweening()) return;
        await new Promise((r) => requestAnimationFrame(() => r()));
      }
    };
    window.__RTS_API.setTurn(0);
    await settle();
    await new Promise((r) => setTimeout(r, 80));
    window.__RTS_API.setTurn(6);           // throwaway warm-up tween
    await settle();
    await new Promise((r) => setTimeout(r, 120));
    const deltas = [];
    let last = performance.now();
    let running = true;
    const tick = () => {
      const n = performance.now();
      deltas.push(n - last);
      last = n;
      if (running) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    window.__RTS_API.setTurn(9);
    await new Promise((r) => setTimeout(r, 800));
    running = false;
    const s = deltas.slice().sort((a, b) => a - b);
    return {
      frames: deltas.length,
      p50_ms: Math.round(s[Math.floor(s.length * 0.5)] * 10) / 10,
      p95_ms: Math.round(s[Math.floor(s.length * 0.95)] * 10) / 10,
      worst_ms: Math.round(s[s.length - 1] * 10) / 10
    };
  })();
};

const LATENCY_MEASURE = () => {
  return (async () => {
    const samples = [];
    const beat = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    async function timeIt(label, fn) {
      const t0 = performance.now();
      fn();
      await beat();
      samples.push({ label, ms: Math.round((performance.now() - t0) * 10) / 10 });
    }
    const routes = ["map", "dossier", "quadrant", "events", "dispatch", "stack"];
    for (const r of routes) await timeIt("screen:" + r, () => window.__RTS_API.setScreen(r));
    await timeIt("turn-change", () => window.__RTS_API.setTurn(3));
    await timeIt("pin", () => { window.__RTS_STATE.pinned = "GCSL"; window.__RTS_API.setScreen("stack"); });
    await timeIt("command:watch", () => { window.__RTS_API.command("watch", "GCSL"); });
    await timeIt("fixture:null", () => window.__RTS_API.setFixture("null"));
    await timeIt("fixture:normal", () => window.__RTS_API.setFixture("normal"));
    await timeIt("row-click", () => {
      const row = document.querySelector("#roster .roster-row");
      if (row) row.click();
    });
    const sorted = samples.slice().sort((a, b) => a.ms - b.ms);
    return {
      samples,
      p95_ms: sorted[Math.floor(sorted.length * 0.95)].ms,
      max_ms: sorted[sorted.length - 1].ms,
      count: samples.length
    };
  })();
};

/* ---------------------------------------------------------------- task runner */

async function runTask(page, name, persona, viewport, budgetS, fn) {
  const t0 = Date.now();
  let correct = false, detail = null, error = null;
  try {
    const r = await fn();
    correct = !!(r && r.correct);
    detail = (r && r.detail) || null;
  } catch (e) {
    error = String((e && e.message) || e).slice(0, 240);
  }
  const ms = Date.now() - t0;
  const rec = { task: name, persona, viewport, ms, budget_ms: budgetS * 1000, correct, detail, error };
  results.tasks.push(rec);
  assert(correct && !error && ms <= budgetS * 1000,
    `task.${name}.${persona} [${viewport}] correct && <= ${budgetS}s`,
    rec);
  return rec;
}

/* ---------------------------------------------------------------- main */

async function bootPage(ctx) {
  const page = await ctx.newPage();
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String(e && e.message ? e.message : e)));
  const t0 = Date.now();
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const firstPaint = Date.now() - t0;
  return { page, pageErrors, firstPaint };
}

async function run() {
  console.log("=== RUNNING V19 ACCESSIBILITY / PERFORMANCE / TIMED-CORRECTNESS GATES ===\n");

  const browser = await chromium.launch();
  const ctxA = await browser.newContext({ viewport: VIEWPORTS.default, deviceScaleFactor: 1, colorScheme: "light" });
  const ctxB = await browser.newContext({ viewport: VIEWPORTS.compact, deviceScaleFactor: 1, colorScheme: "light" });

  const A = await bootPage(ctxA);
  const page = A.page;

  // ================================================================ 1. PERFORMANCE
  console.log("--- SECTION 1: INTERACTION PERFORMANCE (frozen V00A budgets) ---");
  results.measures.first_paint_ms = A.firstPaint;
  assert(A.firstPaint <= BUDGETS.first_paint.budget_ms,
    `perf.first_paint <= ${BUDGETS.first_paint.budget_ms}ms`,
    { ms: A.firstPaint, budget: BUDGETS.first_paint.budget_ms });
  assert(A.pageErrors.length === 0, "perf.no_page_errors_on_load", A.pageErrors.slice(0, 3));

  const B = await bootPage(ctxB);
  for (const [vpName, pg] of [["default", page], ["compact", B.page]]) {
    for (const density of ["pro", "beginner"]) {
      await pg.evaluate((d) => { if (window.__RTS_API.density() !== d) window.__RTS_API.setDensity(d); window.__RTS_API.setScreen("map"); }, density);
      await pg.waitForTimeout(150);
      const m = await pg.evaluate(FRAME_MEASURE);
      const ok = m.p50_ms <= BUDGETS.frame_time.p50_budget_ms && m.p95_ms <= BUDGETS.frame_time.p95_budget_ms;
      results.measures["frames_" + vpName + "_" + density] = m;
      assert(ok, `perf.frame_budget [${vpName} ${density}] p50 <= ${BUDGETS.frame_time.p50_budget_ms}ms && p95 <= ${BUDGETS.frame_time.p95_budget_ms}ms`,
        { measured: m, budget: BUDGETS.frame_time });
    }
  }

  const lat = await page.evaluate(LATENCY_MEASURE);
  results.measures.input_latency = lat;
  assert(lat.p95_ms <= BUDGETS.input_latency.p95_budget_ms,
    `perf.input_latency_p95 <= ${BUDGETS.input_latency.p95_budget_ms}ms (${lat.count} samples)`,
    { measured: lat });

  await page.evaluate(() => window.__RTS_API.setScreen("map"));
  await page.waitForTimeout(200);
  const hover = await page.evaluate(async () => {
    const node = document.querySelector("#atlas .node");
    const r = node.getBoundingClientRect();
    const t0 = performance.now();
    node.dispatchEvent(new MouseEvent("mouseover", { bubbles: true, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2 }));
    for (let i = 0; i < 200; i++) {
      await new Promise((res) => setTimeout(res, 10));
      const s = document.getElementById("scout");
      if (s && !s.hidden) return { ms: Math.round(performance.now() - t0), shown: true };
    }
    return { ms: -1, shown: false };
  });
  results.measures.hover_scout_ms = hover.ms;
  assert(hover.shown && hover.ms >= 80 && hover.ms <= 400,
    "perf.hover_scout_delay within [80, 400]ms (deliberate scouting delay)",
    { measured: hover, declared: BUDGETS.hover_scout_delay });
  await page.evaluate(() => { const s = document.getElementById("scout"); if (s) s.hidden = true; });

  // ================================================================ 2. ACCESSIBILITY
  console.log("\n--- SECTION 2: ACCESSIBILITY (measured on the real rendered tree) ---");
  await page.evaluate(() => { window.__RTS_API.setFixture("normal"); window.__RTS_API.setDensity("pro"); window.__RTS_API.acknowledgeBrief(); });

  const SCREENS = ["stack", "map", "dossier", "quadrant", "events", "dispatch"];
  let contrastChecked = 0, contrastExempt = 0;
  for (const s of SCREENS) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), s);
    await page.waitForTimeout(80);
    const c = await page.evaluate(CONTRAST_WALK);
    contrastChecked += c.checked;
    contrastExempt += c.exempt;
    results.contrast[s] = { checked: c.checked, exempt: c.exempt, violations: c.violations };
    assert(c.violations.length === 0,
      `a11y.contrast_${s}: every visible text node >= 4.5:1 (3.0 large), measured on the rendered tree`,
      { checked: c.checked, disabled_exempt: c.exempt, violations: c.violations });
  }
  assert(contrastChecked >= 400, "a11y.contrast_measured_total: the walk actually saw the desk text",
    { checked: contrastChecked, disabled_exempt: contrastExempt });

  // size floor against the owner SIZE-BUDGET ruling (min_size_px 8), plus pixel-face structure
  const tf = await page.evaluate(TYPE_FLOOR_WALK);
  results.measures.type_floor = tf;
  assert(tf.min >= 8, "a11y.type_floor_owner_size_budget: no rendered text below the owner-approved 8px floor",
    { min_px: tf.min, hist: tf.hist });
  assert(tf.offFace.length === 0, "a11y.sub12px_is_pixel_face: every sub-12px size renders Press Start 2P (native at 8px)",
    { offFace: tf.offFace });

  // non-color status on every surface
  for (const s of SCREENS) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), s);
    await page.waitForTimeout(60);
    const nc = await page.evaluate(NONCOLOR_WALK);
    assert(nc.length === 0, `a11y.non_color_status_${s}: every status carrier also says it in words`,
      { violations: nc });
  }

  // assistive labels on every surface
  for (const s of SCREENS) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), s);
    await page.waitForTimeout(60);
    const lb = await page.evaluate(LABELS_WALK);
    assert(lb.unlabeled.length === 0 && lb.svgBad.length === 0,
      `a11y.assistive_labels_${s}: no unlabeled interactive element, no unlabelled non-decorative svg`,
      lb);
  }

  // visible focus via real keyboard traversal
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.waitForTimeout(60);
  await page.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
  const focusBad = [];
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Tab");
    const info = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return { skipped: true };
      const st = getComputedStyle(el);
      return { tag: el.tagName, cls: String(el.className).slice(0, 30),
        outline: st.outlineStyle + "/" + st.outlineWidth,
        visible: st.outlineStyle !== "none" && parseFloat(st.outlineWidth) >= 1 };
    });
    if (!info.skipped && !info.visible) focusBad.push(info);
  }
  assert(focusBad.length === 0, "a11y.visible_focus: every keyboard-focused element shows a focus indicator",
    { failures: focusBad });

  // semantic popovers + focus enter/return + arrow-key navigation (radial, skip, plantype)
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.waitForTimeout(80);
  const radial = await page.evaluate(() => {
    const row = document.querySelector("#roster .roster-row");
    if (!row) return { error: "no roster row" };
    const r = row.getBoundingClientRect();
    row.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true,
      clientX: r.x + 12, clientY: r.y + 12 }));
    const m = document.getElementById("radial");
    return { sym: row.getAttribute("data-unit"), open: !m.hidden, role: m.getAttribute("role"),
      label: m.getAttribute("aria-label"), focusIn: m.contains(document.activeElement),
      before: document.activeElement ? document.activeElement.textContent.trim() : null };
  });
  await page.keyboard.press("ArrowDown");
  const radialMid = await page.evaluate(() => ({
    after: document.activeElement ? document.activeElement.textContent.trim() : null,
    inside: document.getElementById("radial").contains(document.activeElement)
  }));
  await page.keyboard.press("Escape");
  await page.waitForTimeout(90);
  const radialClose = await page.evaluate((sym) => {
    const m = document.getElementById("radial");
    const inv = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
    return { closed: m.hidden, focusReturned: document.activeElement === inv,
      expanded: inv ? inv.getAttribute("aria-expanded") : null,
      haspopup: inv ? inv.getAttribute("aria-haspopup") : null };
  }, radial.sym);
  assert(radial.open && radial.role === "menu" && !!radial.label && radial.focusIn &&
    radialClose.haspopup === "menu" && radialClose.expanded === "false" &&
    radialMid.inside && radialMid.after !== null && radialMid.before !== radialMid.after &&
    radialClose.closed && radialClose.focusReturned,
    "a11y.popover_radial: menu semantics + aria-haspopup/expanded + focus enter + arrow keys + Escape returns focus",
    { radial, radialMid, radialClose });

  const skip = await page.evaluate(() => {
    const row = document.querySelector("#roster .roster-row");
    row.focus();
    const sym = row.getAttribute("data-unit");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "s", bubbles: true, cancelable: true }));
    const m = document.getElementById("skip-menu");
    return { sym, open: !m.hidden, role: m.getAttribute("role"), focusIn: m.contains(document.activeElement),
      expanded: row.getAttribute("aria-expanded"), haspopup: row.getAttribute("aria-haspopup"),
      before: document.activeElement ? document.activeElement.textContent.trim() : null };
  });
  await page.keyboard.press("ArrowDown");
  const skipMid = await page.evaluate(() => ({
    after: document.activeElement ? document.activeElement.textContent.trim() : null,
    inside: document.getElementById("skip-menu").contains(document.activeElement)
  }));
  await page.keyboard.press("Escape");
  await page.waitForTimeout(90);
  const skipClose = await page.evaluate((sym) => {
    const m = document.getElementById("skip-menu");
    const inv = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
    return { closed: m.hidden, focusReturned: document.activeElement === inv,
      expanded: inv ? inv.getAttribute("aria-expanded") : null };
  }, skip.sym);
  assert(skip.open && skip.role === "menu" && skip.focusIn && skip.haspopup === "menu" &&
    skip.expanded === "true" && skipMid.inside && skipMid.after !== skip.before &&
    skipClose.closed && skipClose.focusReturned && skipClose.expanded === "false",
    "a11y.popover_skip_menu: menu semantics + focus enter + arrow keys + Escape returns focus to the invoker",
    { skip, skipMid, skipClose });

  const plantype = await page.evaluate(() => {
    const row = document.querySelector("#roster .roster-row");
    row.focus();
    const sym = row.getAttribute("data-unit");
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "a", bubbles: true, cancelable: true }));
    const m = document.getElementById("plantype-menu");
    return { sym, open: !m.hidden, role: m.getAttribute("role"), focusIn: m.contains(document.activeElement),
      expanded: row.getAttribute("aria-expanded"), haspopup: row.getAttribute("aria-haspopup") };
  });
  await page.keyboard.press("Escape");
  await page.waitForTimeout(90);
  const plantypeClose = await page.evaluate((sym) => {
    const m = document.getElementById("plantype-menu");
    const inv = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
    return { closed: m.hidden, focusReturned: document.activeElement === inv,
      expanded: inv ? inv.getAttribute("aria-expanded") : null };
  }, plantype.sym);
  assert(plantype.open && plantype.role === "menu" && plantype.focusIn &&
    plantype.haspopup === "menu" && plantype.expanded === "true" &&
    plantypeClose.closed && plantypeClose.focusReturned && plantypeClose.expanded === "false",
    "a11y.popover_plantype_menu: menu semantics + focus enter + Escape returns focus to the invoker",
    { plantype, plantypeClose });

  // disclosure drawers: semantic <details> with keyboard-operable summaries
  await page.evaluate(() => window.__RTS_API.setScreen("dossier"));
  await page.waitForTimeout(100);
  const drawers = await page.evaluate(() => {
    const all = Array.from(document.querySelectorAll("details"));
    const noSummary = all.filter((d) => !d.querySelector(":scope > summary")).map((d) => String(d.className || d.id));
    const visible = all.filter((d) => d.getClientRects().length);
    const target = visible[0] || null;
    let toggled = null;
    if (target) {
      const s = target.querySelector(":scope > summary");
      const before = target.open;
      s.focus();
      s.click();                                  // summary activation == Enter on the focused summary
      toggled = target.open !== before;
      target.open = before;
    }
    return { total: all.length, visible: visible.length, noSummary, toggled };
  });
  assert(drawers.total >= 3 && drawers.noSummary.length === 0 && drawers.toggled === true,
    "a11y.disclosure_drawers: every details drawer has a summary and opens from the keyboard",
    drawers);

  // keyboard parity: screen nav, roster arrows, map unit keys, focusables on every route
  const kb = await page.evaluate(() => {
    const out = { focusables: {} };
    window.__RTS_API.routes().forEach((r) => {
      window.__RTS_API.setScreen(r);                       // a route's focusables only exist when it is shown
      out.focusables[r] = window.__RTS_API.focusables(r);
    });
    window.__RTS_API.setScreen("stack");
    const tab = document.querySelector('#screen-nav button[data-screen="dossier"]');
    tab.focus();
    return out;
  });
  await page.keyboard.press("Enter");                      // real Enter on the focused tab
  await page.waitForTimeout(90);
  kb.navEnter = await page.evaluate(() => document.body.getAttribute("data-screen"));
  const kbRoster = await page.evaluate(() => {
    window.__RTS_API.setScreen("stack");
    const rows = document.querySelectorAll("#roster .roster-row");
    rows[0].focus();
    return { count: rows.length };
  });
  await page.keyboard.press("ArrowDown");                  // real ArrowDown on the focused row
  const kbArrow = await page.evaluate(() => {
    const rows = document.querySelectorAll("#roster .roster-row");
    return { movedToSecond: document.activeElement === rows[1] };
  });
  const kbMap = await page.evaluate(async () => {
    window.__RTS_API.setScreen("map");
    await new Promise((res) => setTimeout(res, 80));
    const node = document.querySelector("#atlas .node");
    node.focus();
    node.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true }));
    await new Promise((res) => setTimeout(res, 40));
    const pinChanged = window.__RTS_STATE.pinned === node.getAttribute("data-unit");
    node.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", shiftKey: true, bubbles: true, cancelable: true }));
    await new Promise((res) => setTimeout(res, 60));
    return { pinChanged, dossierOpened: document.body.getAttribute("data-screen") === "dossier",
      nodeRole: node.getAttribute("role") };
  });
  const kbOk = kb.navEnter === "dossier" && kbRoster.count >= 1 && kbArrow.movedToSecond &&
    kbMap.pinChanged && kbMap.dossierOpened && kbMap.nodeRole === "button" &&
    Object.keys(kb.focusables).every((r) => kb.focusables[r] > 0);
  assert(kbOk, "a11y.keyboard_parity: nav/dossier/roster-arrows/map-unit keys work and every route is focusable",
    { kb, kbRoster, kbArrow, kbMap });

  // ================================================================ 3. MOTION
  console.log("\n--- SECTION 3: MOTION (reduced motion keeps every analytical task; no idle animation) ---");
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.waitForTimeout(60);
  const idle = await page.evaluate(() => {
    const running = document.getAnimations().filter((a) => a.playState === "running");
    const decorative = running.filter((a) => {
      const t = a.effect && a.effect.target;
      const infinite = a.effect && a.effect.getTiming().iterations === Infinity;
      if (!infinite) return false;                      // one-shot settle animations are not idle
      return !(t && t.closest && t.closest("[data-led]")); // only the declared status lamps may blink
    }).map((a) => (a.effect && a.effect.target && String(a.effect.target.className)) || "?");
    return { running: running.length, decorative };
  });
  results.measures.idle_animations = idle;
  assert(idle.decorative.length === 0,
    "motion.no_decorative_idle_animation: full motion runs no perpetual animation outside the declared status lamps",
    idle);

  const rm = await page.evaluate(async () => {
    document.getElementById("motion-toggle").click();
    await new Promise((res) => setTimeout(res, 120));
    const motionAttr = document.documentElement.getAttribute("data-motion");
    const running = document.getAnimations().filter((a) => a.playState === "running").length;
    // RETIRED 2026-09-22 (TAIL-1, master 4.2): the `--motion-settle` read is gone - that CSS custom
    // property was never defined on this surface and the desk (design/build/desk.html) is parked.
    // The running-animation count below carries the check.
    // every analytical task still works: all six surfaces render, a unit can be pinned and read
    const screens = {};
    for (const s of ["stack", "map", "dossier", "quadrant", "events", "dispatch"]) {
      window.__RTS_API.setScreen(s);
      await new Promise((res) => setTimeout(res, 40));
      screens[s] = document.querySelectorAll("#screen-" + s + " *").length;
    }
    window.__RTS_API.setScreen("dossier");
    await new Promise((res) => setTimeout(res, 60));
    const table = document.querySelector(".t2-history-block .history-table");
    const decisionsBefore = window.__RTS_STATE.decisions.length;
    window.__RTS_API.command("watch", window.__RTS_STATE.pinned);
    const decisionsAfter = window.__RTS_STATE.decisions.length;
    const during = { motionAttr, running, screens, tableCells: table ? table.querySelectorAll("td").length : 0,
      recorded: decisionsAfter === decisionsBefore + 1 };
    document.getElementById("motion-toggle").click();   // restore full motion
    return during;
  });
  const rmOk = rm.motionAttr === "reduced" && rm.running === 0 &&
    Object.keys(rm.screens).every((s) => rm.screens[s] > 20) && rm.tableCells > 0 && rm.recorded;
  results.measures.reduced_motion = rm;
  assert(rmOk, "motion.reduced_preserves_analysis: zero running animations, all six surfaces render, decisions still record", rm);

  // OS-level preference path
  const osCtx = await browser.newContext({ viewport: VIEWPORTS.default, deviceScaleFactor: 1, colorScheme: "light", reducedMotion: "reduce" });
  const osBoot = await bootPage(osCtx);
  const osRm = await osBoot.page.evaluate(() => ({
    // RETIRED 2026-09-22 (TAIL-1, master 4.2): the `--motion-settle` read is gone - the token was
    // never defined on this surface and the desk is parked; the running-animation count carries it.
    running: document.getAnimations().filter((a) => a.playState === "running").length
  }));
  assert(osRm.running === 0,
    "motion.os_prefers_reduced_motion: the OS preference alone removes motion", osRm);
  await osCtx.close();

  // ================================================================ 4. TIMED CORRECTNESS
  console.log("\n--- SECTION 4: TIMED CORRECTNESS (scripted beginner + pro representatives) ---");

  // --- beginner path (pointer-guided) on the default viewport ---
  const bgViewport = "1440x900";
  await runTask(page, "normal", "beginner", bgViewport, VISION_TARGETS.beginner_s, async () => {
    await page.evaluate(() => { window.__RTS_API.setFixture("normal"); window.__RTS_API.setScreen("stack"); });
    // guided path: the brief is acknowledged by pointer, then a candidate is read and commanded
    const ack = await page.evaluate(() => {
      const b = document.getElementById("brief-ack");
      if (!b) return false;
      b.click();
      return window.__RTS_STATE.workflow !== "brief";
    });
    const briefProse = await page.evaluate(() => (document.getElementById("brief-lines") || {}).textContent || "");
    const row = await page.evaluate(() => {
      const r = document.querySelector("#roster .roster-row");
      if (!r) return null;
      const sym = r.getAttribute("data-unit");
      r.click();
      const pinned = window.__RTS_STATE.pinned;
      // the click re-rendered the roster: dispatch the second click on the LIVE row
      const r2 = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
      if (r2) r2.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
      return { sym, pinned, screen: window.__RTS_STATE.screen };
    });
    await page.waitForTimeout(80);
    const dossier = await page.evaluate(() => {
      const screen = document.getElementById("screen-dossier");
      return screen ? screen.textContent : "";
    });
    const w = await page.evaluate(() => {
      const before = window.__RTS_STATE.decisions.length;
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "w", bubbles: true, cancelable: true }));
      return { before, after: window.__RTS_STATE.decisions.length, last: window.__RTS_STATE.decisions.slice(-1)[0] };
    });
    const correct = ack && briefProse.length > 20 && !!row && row.screen === "dossier" &&
      /WATCH|AT TRIGGER|NO-TRADE|INELIGIBLE/.test(dossier) && /ELIGIBLE|INELIGIBLE/.test(dossier) &&
      /INVALIDATES below/.test(dossier) && w.after === w.before + 1 && w.last && w.last.action === "watch";
    return { correct, detail: { ack, row, decision: w.last && w.last.action, invalidation_shown: /INVALIDATES below/.test(dossier) } };
  });

  await runTask(page, "no_trade", "beginner", bgViewport, VISION_TARGETS.beginner_s, async () => {
    const r = await page.evaluate(() => {
      window.__RTS_API.setFixture("no_trade");
      window.__RTS_API.setScreen("stack");
      const empty = document.querySelector("#screen-stack .roster-empty");
      const rows = document.querySelectorAll("#roster .roster-row").length;
      const banner = (document.getElementById("banner") || {}).textContent || "";
      return { rows, kind: empty ? empty.getAttribute("data-empty") : null,
        text: empty ? empty.textContent : "", banner };
    });
    const correct = r.rows === 0 && r.kind === "zero-opportunities" &&
      /Cash is the position/.test(r.text) && /nothing falls through/.test(r.text) &&
      /no-trade night/.test(r.banner);
    return { correct, detail: r };
  });

  await runTask(page, "missing_data", "beginner", bgViewport, VISION_TARGETS.beginner_s, async () => {
    const r = await page.evaluate(async () => {
      window.__RTS_API.setFixture("missing_history");
      window.__RTS_API.setScreen("map");
      await new Promise((res) => setTimeout(res, 80));
      const row = document.querySelector('#cand-body tr[data-unit="VELJAN"]');
      if (!row) return { found: false };
      row.click();
      const live = document.querySelector('#cand-body tr[data-unit="VELJAN"]');
      (live || row).dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
      await new Promise((res) => setTimeout(res, 80));
      const card = document.getElementById("dossier-card");
      const text = card ? card.textContent : "";
      return { found: true, screen: window.__RTS_STATE.screen,
        insufficient: /insufficient history/i.test(text),
        zeroFabricated: /(?:pctile|RS20|RS63)[^.]{0,12}\b0\b/.test(text) };
    });
    const correct = r.found && r.screen === "dossier" && r.insufficient;
    return { correct, detail: r };
  });

  await runTask(page, "unsafe_name", "beginner", bgViewport, VISION_TARGETS.beginner_s, async () => {
    const r = await page.evaluate(async () => {
      window.__RTS_API.setFixture("unsafe_candidate");
      window.__RTS_API.setScreen("map");
      await new Promise((res) => setTimeout(res, 80));
      const inRoster = Array.from(document.querySelectorAll("#roster .roster-row"))
        .some((x) => x.getAttribute("data-unit") === "SHAREINDIA");
      const row = document.querySelector('#cand-body tr[data-unit="SHAREINDIA"]');
      if (!row) return { found: false };
      row.click();
      await new Promise((res) => setTimeout(res, 40));
      const pinned = window.__RTS_STATE.pinned;
      const before = window.__RTS_STATE.decisions.length;
      const accepted = window.__RTS_API.command("act", "SHAREINDIA");
      const live = (document.getElementById("live") || {}).textContent || "";
      // the desk must SAY the eligibility, not only colour it: open the dossier for the blocked name
      const live2 = document.querySelector('#cand-body tr[data-unit="SHAREINDIA"]');
      if (live2) live2.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
      await new Promise((res) => setTimeout(res, 80));
      const dossier = (document.getElementById("screen-dossier") || {}).textContent || "";
      return { found: true, inRoster, pinned, accepted, recorded: window.__RTS_STATE.decisions.length - before,
        live, dossier };
    });
    const correct = r.found && r.inRoster === false && r.pinned === "SHAREINDIA" && r.accepted === false &&
      r.recorded === 0 && /ineligible/i.test(r.live) && /INELIGIBLE/.test(r.dossier) &&
      /Cannot be promoted/.test(r.dossier);
    return { correct, detail: r };
  });

  // --- pro path (hotkey-driven) on the compact viewport ---
  const proViewport = "1280x800";
  const pro = B.page;
  await pro.evaluate(() => window.__RTS_API.acknowledgeBrief());

  await runTask(pro, "normal", "pro", proViewport, VISION_TARGETS.pro_s, async () => {
    const r = await pro.evaluate(async () => {
      window.__RTS_API.setFixture("normal");
      window.__RTS_API.setScreen("stack");
      await new Promise((res) => setTimeout(res, 60));
      const row = document.querySelector("#roster .roster-row");
      row.focus();
      const sym = row.getAttribute("data-unit");
      const before = window.__RTS_STATE.decisions.length;
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "a", bubbles: true, cancelable: true }));
      await new Promise((res) => setTimeout(res, 60));
      const menu = document.getElementById("plantype-menu");
      const menuOpen = !menu.hidden;
      menu.querySelector('button[data-plantype="DIRECT"]').click();
      await new Promise((res) => setTimeout(res, 60));
      const plan = window.__RTS_STATE.plans[sym];
      const rec = window.__RTS_STATE.decisions.slice(-1)[0];
      const journal = (window.__RTS_STATE.journal || []).slice(-1)[0];
      return { sym, menuOpen, planType: plan ? plan.planType : null,
        recorded: window.__RTS_STATE.decisions.length === before + 1 && rec && rec.action === "act",
        journalNote: journal ? journal.note : "" };
    });
    const correct = r.menuOpen && r.planType === "DIRECT" && r.recorded && /plan locked \(DIRECT\)/.test(r.journalNote);
    return { correct, detail: r };
  });

  await runTask(pro, "no_trade", "pro", proViewport, VISION_TARGETS.pro_s, async () => {
    const r = await pro.evaluate(async () => {
      window.__RTS_API.setFixture("no_trade");
      window.__RTS_API.setScreen("stack");
      await new Promise((res) => setTimeout(res, 60));
      const empty = document.querySelector("#screen-stack .roster-empty");
      return { rows: document.querySelectorAll("#roster .roster-row").length,
        kind: empty ? empty.getAttribute("data-empty") : null,
        text: empty ? empty.textContent : "",
        // no fallback: the empty hand is the designed outcome, not a substituted top pick
        fallback: Array.from(document.querySelectorAll("#roster .roster-row")).length };
    });
    const correct = r.rows === 0 && r.fallback === 0 && r.kind === "zero-opportunities" &&
      /Cash is the position/.test(r.text) && /nothing falls through/.test(r.text);
    return { correct, detail: r };
  });

  await runTask(pro, "missing_data", "pro", proViewport, VISION_TARGETS.pro_s, async () => {
    const r = await pro.evaluate(async () => {
      window.__RTS_API.setFixture("missing_history");
      window.__RTS_API.setScreen("map");
      await new Promise((res) => setTimeout(res, 80));
      const row = document.querySelector('#cand-body tr[data-unit="SHARDUL"]');
      if (!row) return { found: false };
      row.focus();
      row.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", shiftKey: true, bubbles: true, cancelable: true }));
      await new Promise((res) => setTimeout(res, 80));
      const card = document.getElementById("dossier-card");
      const text = card ? card.textContent : "";
      return { found: true, screen: window.__RTS_STATE.screen, insufficient: /insufficient history/i.test(text) };
    });
    const correct = r.found && r.screen === "dossier" && r.insufficient;
    return { correct, detail: r };
  });

  await runTask(pro, "unsafe_name", "pro", proViewport, VISION_TARGETS.pro_s, async () => {
    const r = await pro.evaluate(async () => {
      window.__RTS_API.setFixture("unsafe_candidate");
      window.__RTS_API.setScreen("stack");
      window.__RTS_STATE.pinned = "SHAREINDIA";
      await new Promise((res) => setTimeout(res, 40));
      const before = window.__RTS_STATE.decisions.length;
      const accepted = window.__RTS_API.command("watch", "SHAREINDIA");
      const live = (document.getElementById("live") || {}).textContent || "";
      const m = /is ineligible: (.+)$/.exec(live);
      return { accepted, recorded: window.__RTS_STATE.decisions.length - before, live,
        reason: m ? m[1] : "" };
    });
    const correct = r.accepted === false && r.recorded === 0 && /ineligible/i.test(r.live) && r.reason.length > 5;
    return { correct, detail: r };
  });

  // acceptance 4: failures record task, viewport, timing and correctness (structure asserted)
  const badRecords = results.tasks.filter((t) =>
    !t.task || !t.persona || !t.viewport || typeof t.ms !== "number" || typeof t.correct !== "boolean");
  assert(badRecords.length === 0 && results.tasks.length === 8,
    "v19.failure_records_complete: every task record carries task/viewport/timing/correctness",
    { records: results.tasks.length, bad: badRecords });

  // ---------------------------------------------------------------- verdict
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  results.passed = passed;
  results.failed = failed;
  fs.writeFileSync(OUT, JSON.stringify(results, null, 2), "utf8");
  await browser.close();

  console.log("");
  console.log(`=== V19 GATES COMPLETE: ${passed} PASSED, ${failed} FAILED ===`);
  console.log(`results -> ${path.relative(SATMAPS, OUT)}`);
  if (failed > 0) process.exit(1);
}

run().catch((err) => {
  console.error("FATAL ERROR in V19 gate suite:", err);
  try {
    fs.mkdirSync(path.dirname(OUT), { recursive: true });
    results.fatal = String((err && err.stack) || err).slice(0, 800);
    fs.writeFileSync(OUT, JSON.stringify(results, null, 2), "utf8");
  } catch (e) { /* nothing else to do */ }
  process.exit(1);
});
