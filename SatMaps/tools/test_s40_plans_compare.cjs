"use strict";
// S-40 DOM fixtures: the scoped plan-comparison lanes inside the existing
// TODAY -> Plans panel, driven cold against the REAL staged artifact plus the
// accepted S-53 artifact as the protected-surface baseline:
//   · both Moves/Plans tabs intact and in order (equal to S-53);
//   · all five Moves entries intact and in order (equal to S-53 and to
//     discoveryModel().top);
//   · plan rows / data-el identities / planFor field parity vs S-53;
//   · one shared axis: geometry + labels recomputed independently from the
//     plan source values and cross-checked against
//     views/audit/s40/axis_expectations.json (python-computed);
//   · raw rupee levels visible; null/refusal states preserved (fixture rows
//     routed through the SAME planFor resolver, labelled S40FX*);
//   · cold desktop navigation (click + keyboard + router repaint).
//
// Usage: node tools/test_s40_plans_compare.cjs [artifact.html]
// Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const target = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(root, "views", "staging", "s40_plans_compare_20261004_hermes_sub01.html");
const baseline = path.join(root, "views", "staging", "s53_ipo_casebook_20261004_hermes_sub01.html");
const EXPECT = JSON.parse(fs.readFileSync(path.join(root, "views", "audit", "s40", "axis_expectations.json"), "utf8"));
const outDir = path.join(root, "views", "audit", "s40");
fs.mkdirSync(outDir, { recursive: true });

const report = {
  artifact: path.basename(target), baseline: path.basename(baseline),
  checks: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [],
};
let checks = 0;
function check(label, fn) {
  checks += 1;
  try { fn(); console.log("[PASS] " + label); }
  catch (err) { console.log("[FAIL] " + label + " :: " + err.message); report.failures.push(label + " :: " + err.message); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const near = (a, b, tol) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= tol;
const word = (v) => (v < 0 ? Math.abs(v).toFixed(2) + " ADR below close"
  : v > 0 ? v.toFixed(2) + " ADR above close" : "at the close (0 ADR)");

function watch(page) {
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 300)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
}

async function load(browser, file) {
  const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await context.newPage();
  watch(page);
  await page.goto(pathToFileURL(file).href, { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(
    () => typeof DATA !== "undefined" && Array.isArray(DATA.rows) && !!document.querySelector("#today [data-el='T0']"),
    null, { timeout: 120000 });
  await sleep(1500);
  return page;
}

const readCore = (page) => page.evaluate(() => {
  const panel = (n) => document.getElementById("today-rail-panel-" + n);
  const rows = {}; for (const r of DATA.rows) rows[r.s] = r;
  const fz = (DATA.fzZone && DATA.fzZone.names) || [];
  const pf = {};
  for (const s of fz) {
    const row = rows[s];
    if (!row) { pf[s] = null; continue; }
    const p = window.planFor(row);
    const lv = p && p.lv;
    pf[s] = {
      withheld: !!(p && p.withheld), withheldReason: p ? p.withheldReason : null, style: p ? p.style : null,
      row: { px: row.px, adr20: row.adr20, planPivot: row.planPivot, planStop: row.planStop, planTarget: row.planTarget },
      lv: lv ? {
        px: lv.px, pivot: lv.pivot, stop: lv.stop, target: lv.target, entryPrice: lv.entryPrice,
        shares: lv.shares, riskRupees: lv.riskRupees, rr: lv.rr, stopBand: lv.stopBand, entryState: lv.entryState,
      } : null,
    };
  }
  const model = (typeof window.discoveryModel === "function") ? window.discoveryModel() : null;
  return {
    tabs: [...document.querySelectorAll("#today [role='tab']")].map((t) => ({
      id: t.id, label: t.textContent.trim(), role: t.getAttribute("role"),
      selected: t.getAttribute("aria-selected"), controls: t.getAttribute("aria-controls"), tabIndex: t.tabIndex,
    })),
    tablists: document.querySelectorAll("#today [role='tablist']").length,
    panels: {
      moves: { exists: !!panel("moves"), role: panel("moves") && panel("moves").getAttribute("role"), hidden: panel("moves") ? panel("moves").hidden : null },
      plans: { exists: !!panel("plans"), role: panel("plans") && panel("plans").getAttribute("role"), hidden: panel("plans") ? panel("plans").hidden : null },
    },
    moves: [...document.querySelectorAll("#today .disc-row")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
    moveSyms: [...document.querySelectorAll("#today .disc-row .disc-sym")].map((e) => e.textContent.trim()),
    plans: [...document.querySelectorAll("#today [data-el^='P']")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
    dataElIds: [...document.querySelectorAll("#today [data-el]")].map((e) => e.getAttribute("data-el")),
    fz,
    pf,
    modelTop: model ? model.top.map((x) => (x.kind === "theme" ? "T:" + x.name : x.sym)) : null,
  };
});

const readCompare = (page) => page.evaluate(() => {
  const plansPanel = document.getElementById("today-rail-panel-plans");
  if (!plansPanel) return null;
  const section = plansPanel.querySelector(".p-compare");
  if (!section) return { section: false };
  const axis = section.querySelector(".p-compare-axis");
  const axisLoEl = section.querySelector(".p-compare-axis-lo");
  const axisHiEl = section.querySelector(".p-compare-axis-hi");
  const axisUnitEl = section.querySelector(".p-compare-axis-unit");
  const lanes = [...section.querySelectorAll(".p-lane")].map((l) => {
    const track = l.querySelector(".p-lane-track");
    return {
      sym: l.getAttribute("data-lane-sym"),
      state: l.getAttribute("data-lane-state"),
      hasTrack: !!track,
      trackLabel: track ? track.getAttribute("aria-label") : null,
      domainLo: track ? Number(track.getAttribute("data-domain-lo")) : null,
      domainHi: track ? Number(track.getAttribute("data-domain-hi")) : null,
      zeroLeft: l.querySelector(".p-lane-zero") ? l.querySelector(".p-lane-zero").style.left : null,
      marks: [...l.querySelectorAll(".p-lane-mark")].map((m) => ({
        key: m.getAttribute("data-mark"), adr: Number(m.getAttribute("data-adr")),
        left: m.style.left, passed: m.classList.contains("is-passed"), title: m.title || "",
      })),
      lines: [...l.querySelectorAll(".p-lane-line, .p-lane-line2, .p-lane-note")].map((e) => e.textContent.replace(/\s+/g, " ").trim()),
      text: l.textContent.replace(/\s+/g, " ").trim(),
    };
  });
  const r = section.getBoundingClientRect();
  return {
    section: true,
    inPlansPanel: plansPanel.contains(section),
    sectionLabel: section.getAttribute("aria-label"),
    axisCount: section.querySelectorAll(".p-compare-axis").length,
    note: section.querySelector(".p-compare-axis-note") ? section.querySelector(".p-compare-axis-note").textContent : null,
    axis: {
      lo: axisLoEl ? axisLoEl.textContent.trim() : null,
      hi: axisHiEl ? axisHiEl.textContent.trim() : null,
      unit: axisUnitEl ? axisUnitEl.textContent.trim() : null,
      loAdr: track_lo(axis), hiAdr: track_hi(axis),
    },
    lanes,
    geometry: { width: r.width, height: r.height, panelWidth: plansPanel.clientWidth },
  };
  function track_lo(a) { const t = a ? a.closest(".p-compare").querySelector(".p-lane-track") : null; return t ? Number(t.getAttribute("data-domain-lo")) : null; }
  function track_hi(a) { const t = a ? a.closest(".p-compare").querySelector(".p-lane-track") : null; return t ? Number(t.getAttribute("data-domain-hi")) : null; }
});

const FIXTURES = [
  { s: "S40FXLIVE", px: 100, adr20: 5, planPivot: 101, planStop: 98, planTarget: 110, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, adtvCr: 50, rvol20: 1.5, series: "EQ", isT2T: false, circuit: "NONE", hazards: [], listedSessions: 253, c: 1, etf: false, stage: "forming" },
  { s: "S40FXWTH", px: 100, adr20: 5, planPivot: 101, planStop: 98, planTarget: 110, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.2, adtvCr: 50, rvol20: 1.5, series: "EQ", isT2T: false, circuit: "NONE", hazards: [], listedSessions: 253, c: 1, etf: false, stage: "forming" },
  { s: "S40FXNULL", px: 50, adr20: 4, clRange: 0.9, adtvCr: 20, rvol20: 1, series: "EQ", setups: [], rs63Pctile: 50, c: 1, etf: false },
  { s: "S40FXNOADR", px: 100, planPivot: 101, planStop: 98, planTarget: 110, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, rvol20: 1, series: "EQ", c: 1, etf: false },
  { s: "S40FXNOCLOSE", px: null, adr20: 5, planPivot: 101, planStop: 98, planTarget: 110, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, adtvCr: 50, rvol20: 1, series: "EQ", c: 1, etf: false },
  { s: "S40FXREF", px: 100, adr20: 5, planPivot: 101, planStop: 70, planTarget: 110, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, adtvCr: 50, rvol20: 1, series: "EQ", c: 1, etf: false },
  { s: "S40FXPASS", px: 100, adr20: 5, planPivot: 101, planStop: 98, planTarget: 95, planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, adtvCr: 50, rvol20: 1, series: "EQ", c: 1, etf: false },
  { s: "S40FXNOTGT", px: 100, adr20: 5, planPivot: 101, planStop: 98, planTarget: null, targetFlag: "no-overhead", planFamily: "UNDERCUT_RALLY", setups: [], rs63Pctile: 50, clRange: 0.9, adtvCr: 50, rvol20: 1, series: "EQ", c: 1, etf: false },
];

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await load(browser, target);
    const basePage = await load(browser, baseline);
    const factsTarget = await readCore(page);
    const factsBase = await readCore(basePage);
    report.session = await page.evaluate(() => DATA.session);

    // ---- 1. protected surfaces: tabs, five Moves entries, plan rows, data-el ----
    check("exactly two accessible tabs, Moves then Plans, correct wiring", () => {
      assert.equal(factsTarget.tablists, 1);
      assert.equal(factsTarget.tabs.length, 2);
      assert.deepEqual(factsTarget.tabs.map((t) => t.label), ["Moves", "Plans"]);
      assert.ok(factsTarget.tabs.every((t) => t.role === "tab" && t.controls));
      assert.equal(factsTarget.tabs[0].controls, "today-rail-panel-moves");
      assert.equal(factsTarget.tabs[1].controls, "today-rail-panel-plans");
      assert.equal(factsTarget.panels.moves.role, "tabpanel");
      assert.equal(factsTarget.panels.plans.role, "tabpanel");
      assert.equal(factsTarget.tabs[0].selected, "true");
      assert.equal(factsTarget.tabs[1].selected, "false");
    });
    check("tab structure identical to the accepted S-53 artifact", () => {
      assert.deepEqual(factsTarget.tabs, factsBase.tabs);
      assert.equal(factsTarget.tablists, factsBase.tablists);
      assert.deepEqual(factsTarget.panels, factsBase.panels);
    });
    check("all five Moves entries retained, in order, identical to S-53", () => {
      assert.equal(factsTarget.moves.length, 5);
      assert.equal(factsBase.moves.length, 5);
      assert.deepEqual(factsTarget.moves, factsBase.moves);
      assert.deepEqual(factsTarget.moveSyms, factsBase.moveSyms);
    });
    check("five Moves entries match discoveryModel().top order", () => {
      assert.ok(factsTarget.modelTop && factsTarget.modelTop.length === 5);
      assert.deepEqual(factsTarget.moveSyms, factsTarget.modelTop);
    });
    check("plan rows text identical to S-53", () => assert.deepEqual(factsTarget.plans, factsBase.plans));
    check("data-el identities unchanged vs S-53", () => assert.deepEqual(factsTarget.dataElIds, factsBase.dataElIds));
    check("protected planFor field parity vs S-53 (all FZ symbols)", () => assert.deepEqual(factsTarget.pf, factsBase.pf));

    // ---- 2. the comparison block on the real session ----
    await page.locator("#today-rail-tab-plans").click();
    await page.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    const cmp = await readCompare(page);

    check("comparison block present, scoped inside the Plans panel, ONE axis", () => {
      assert.ok(cmp && cmp.section, "p-compare section missing");
      assert.equal(cmp.inPlansPanel, true);
      assert.equal(cmp.axisCount, 1, "exactly one .p-compare-axis");
      assert.ok(cmp.sectionLabel && cmp.sectionLabel.includes("Plan comparison"));
    });
    check("axis caption names the unit, reference and denominator", () => {
      assert.match(cmp.note, /one axis, in ADR/);
      assert.match(cmp.note, /reference: tonight's close = 0/);
      assert.match(cmp.note, /denominator: the row's own ADR20/);
      assert.match(cmp.note, /raw ₹ levels stay on every lane/);
    });
    const expectState = (s) => {
      const pf = factsTarget.pf[s];
      if (!pf) return "no-plan";
      if (pf.withheld) return "withheld";
      if (!pf.lv) return "no-plan";
      return "plotted";
    };
    check("one lane per plan row, same order, states derived from planFor", () => {
      assert.deepEqual(cmp.lanes.map((l) => l.sym), factsTarget.fz);
      cmp.lanes.forEach((l) => assert.equal(l.state, expectState(l.sym), l.sym + " state"));
    });
    check("withheld lanes keep the refusal state and plot nothing", () => {
      const w = cmp.lanes.filter((l) => l.state === "withheld");
      assert.ok(w.length >= 1, "this session must show at least one withheld plan");
      w.forEach((l) => {
        assert.ok(!l.hasTrack, l.sym + " must not plot a track");
        assert.match(l.text, /WITHHELD/);
        assert.match(l.text, /Plan withheld/);
        assert.match(l.text, /Not plotted on the axis while the plan is withheld/);
        assert.ok(l.text.includes(factsTarget.pf[l.sym].withheldReason), l.sym + " keeps its own gate reason");
      });
    });
    const plotted = cmp.lanes.filter((l) => l.state === "plotted");
    check("every plotted lane carries close/stop/entry marks and raw rupee levels", () => {
      assert.ok(plotted.length >= 1, "this session must show at least one plotted lane");
      plotted.forEach((l) => {
        const keys = l.marks.map((m) => m.key);
        ["close", "stop", "entry"].forEach((k) => assert.ok(keys.includes(k), l.sym + " missing " + k));
        const pf = factsTarget.pf[l.sym];
        const line = l.lines.join(" ");
        assert.ok(line.includes("close ₹" + pf.lv.px.toFixed(2)), l.sym + " close ₹");
        assert.ok(line.includes("stop ₹" + pf.lv.stop.toFixed(2)), l.sym + " stop ₹");
        assert.ok(line.includes("entry ₹" + pf.lv.entryPrice.toFixed(2)), l.sym + " entry ₹");
        if (pf.lv.target !== null && pf.lv.target !== undefined) {
          assert.ok(line.includes("target ₹" + pf.lv.target.toFixed(2)), l.sym + " target ₹");
        }
      });
    });
    check("per-symbol mark values match the plan source AND the python expectations", () => {
      plotted.forEach((l) => {
        const pf = factsTarget.pf[l.sym];
        const e = EXPECT.symbols[l.sym];
        assert.ok(e, "python expectations exist for " + l.sym);
        assert.equal(pf.style, "E3", l.sym + " entry style is the BEAR default (E3 retest)");
        assert.ok(near(pf.lv.entryPrice, pf.lv.pivot, 1e-9), l.sym + " E3 entry is the pivot");
        const d = (v) => ((v - pf.lv.px) / pf.lv.px * 100) / pf.row.adr20;
        const byKey = Object.fromEntries(l.marks.map((m) => [m.key, m.adr]));
        assert.ok(near(byKey.stop, d(pf.lv.stop), 0.002), l.sym + " stop adr vs plan source");
        assert.ok(near(byKey.entry, d(pf.lv.entryPrice), 0.002), l.sym + " entry adr vs plan source");
        assert.ok(near(byKey.stop, e.adr_stop, 0.002), l.sym + " stop adr vs python expectation");
        assert.ok(near(byKey.entry, e.adr_entry, 0.002), l.sym + " entry adr vs python expectation");
        if (byKey.target !== undefined) {
          assert.ok(near(byKey.target, e.adr_target, 0.002), l.sym + " target adr vs python expectation");
        }
      });
    });
    check("axis geometry independently recomputed (shared domain, positions, labels)", () => {
      let rlo = 0, rhi = 0;
      plotted.forEach((l) => {
        const pf = factsTarget.pf[l.sym];
        const d = (v) => ((v - pf.lv.px) / pf.lv.px * 100) / pf.row.adr20;
        [d(pf.lv.stop), d(pf.lv.entryPrice)].forEach((v) => { rlo = Math.min(rlo, v); rhi = Math.max(rhi, v); });
        if (pf.lv.target !== null && pf.lv.target !== undefined && Number.isFinite(pf.lv.target)) {
          const t = d(pf.lv.target); rlo = Math.min(rlo, t); rhi = Math.max(rhi, t);
        }
      });
      assert.ok(near(cmp.axis.loAdr, rlo, 0.005), "domain lo vs recompute: " + cmp.axis.loAdr + " vs " + rlo);
      assert.ok(near(cmp.axis.hiAdr, rhi, 0.005), "domain hi vs recompute: " + cmp.axis.hiAdr + " vs " + rhi);
      assert.equal(cmp.axis.lo, word(rlo), "lo label words");
      assert.equal(cmp.axis.hi, word(rhi), "hi label words");
      assert.equal(cmp.axis.unit, "0 = tonight's close");
      plotted.forEach((l) => {
        assert.ok(near(l.domainLo, rlo, 0.005) && near(l.domainHi, rhi, 0.005), l.sym + " shares the one domain");
        l.marks.forEach((m) => {
          const expected = Math.max(0, Math.min(100, ((m.adr - rlo) / (rhi - rlo)) * 100));
          assert.ok(near(parseFloat(m.left), expected, 0.06), l.sym + " " + m.key + " left " + m.left + " vs " + expected.toFixed(2));
        });
        const closeLeft = parseFloat(l.marks.find((m) => m.key === "close").left);
        assert.ok(near(parseFloat(l.zeroLeft), closeLeft, 0.02), l.sym + " zero line sits on the close");
      });
    });
    check("stop <= close <= entry <= target ordering on the shared axis", () => {
      plotted.forEach((l) => {
        const byKey = Object.fromEntries(l.marks.map((m) => [m.key, parseFloat(m.left)]));
        assert.ok(byKey.stop <= byKey.close + 0.02, l.sym + " stop vs close");
        assert.ok(byKey.close <= byKey.entry + 0.02, l.sym + " close vs entry");
        if (byKey.target !== undefined) assert.ok(byKey.entry <= byKey.target + 0.02, l.sym + " entry vs target");
      });
    });
    check("comparison block renders with nonzero size and no horizontal overflow", () => {
      assert.ok(cmp.geometry.width > 0 && cmp.geometry.height > 0, "nonzero rect");
      assert.ok(cmp.geometry.width <= cmp.geometry.panelWidth + 1, "fits the panel width");
    });
    check("a11y: track labels carry the values", () => {
      plotted.forEach((l) => assert.ok(l.trackLabel && l.trackLabel.length > 40 && l.trackLabel.includes("one axis in ADR"), l.sym));
    });

    // ---- 3. fixture states through the SAME resolver (labelled S40FX*) ----
    await page.evaluate((fx) => {
      for (const r of fx.rows) DATA.rows.push(r);
      DATA.fzZone.names = fx.names.slice();
      if (Array.isArray(DATA.fzZone.members)) DATA.fzZone.members = fx.names.slice();
      window.renderToday(document.getElementById("today"));
    }, { rows: FIXTURES, names: FIXTURES.map((f) => f.s) });
    await sleep(400);
    const fx = await readCompare(page);
    const states = Object.fromEntries(fx.lanes.map((l) => [l.sym, l.state]));
    check("fixture states reach every refusal lane through the real resolver", () => {
      assert.equal(states.S40FXLIVE, "plotted");
      assert.equal(states.S40FXWTH, "withheld");
      assert.equal(states.S40FXNULL, "no-plan");
      assert.equal(states.S40FXNOADR, "no-adr");
      assert.equal(states.S40FXNOCLOSE, "no-close");
      assert.equal(states.S40FXREF, "plotted");
      assert.equal(states.S40FXPASS, "plotted");
      assert.equal(states.S40FXNOTGT, "plotted");
    });
    const lane = (s) => fx.lanes.find((l) => l.sym === s);
    check("fixture live lane: exact ADR values and geometry", () => {
      const l = lane("S40FXLIVE");
      const byKey = Object.fromEntries(l.marks.map((m) => [m.key, m.adr]));
      assert.ok(near(byKey.stop, -0.4, 0.002), "stop -0.4 ADR");
      assert.ok(near(byKey.entry, 0.2, 0.002), "entry 0.2 ADR");
      assert.ok(near(byKey.target, 2.0, 0.002), "target 2.0 ADR");
      const closeLeft = parseFloat(l.marks.find((m) => m.key === "close").left);
      const expectedClose = Math.max(0, Math.min(100, ((0 - l.domainLo) / (l.domainHi - l.domainLo)) * 100));
      assert.ok(near(closeLeft, expectedClose, 0.06));
    });
    check("fixture withheld lane: refusal copy, no geometry", () => {
      const l = lane("S40FXWTH");
      assert.ok(!l.hasTrack);
      assert.match(l.text, /Plan withheld — the close finished in the bottom 20% of the day's range/);
      assert.match(l.text, /Not plotted on the axis while the plan is withheld/);
    });
    check("fixture no-plan lane: explicit n/a, nothing plotted", () => {
      const l = lane("S40FXNULL");
      assert.ok(!l.hasTrack);
      assert.match(l.text, /NO PLAN/);
      assert.match(l.text, /plan n\/a — no published entry and stop on this row/);
    });
    check("fixture no-adr lane: levels stay visible, unit state named", () => {
      const l = lane("S40FXNOADR");
      assert.ok(!l.hasTrack);
      assert.match(l.text, /NO ADR UNIT/);
      assert.match(l.text, /ADR20 unavailable — the axis unit cannot be computed/);
      assert.ok(l.lines.join(" ").includes("stop ₹98.00"), "raw levels stay visible");
    });
    check("fixture no-close lane: close-missing state named, levels stay", () => {
      const l = lane("S40FXNOCLOSE");
      assert.ok(!l.hasTrack);
      assert.match(l.text, /NO CLOSE/);
      assert.match(l.text, /tonight's close is missing/);
      assert.ok(l.lines.join(" ").includes("stop ₹98.00"));
    });
    check("fixture refused lane: geometry kept, refusal copy attached", () => {
      const l = lane("S40FXREF");
      assert.ok(l.hasTrack);
      assert.match(l.text, /plan refused/);
      assert.match(l.text, /above the 25% limit/);
    });
    check("fixture passed-target lane: mark flagged, R:R withheld", () => {
      const l = lane("S40FXPASS");
      const t = l.marks.find((m) => m.key === "target");
      assert.ok(t, "passed target still plotted");
      assert.equal(t.passed, true, "is-passed class");
      assert.match(l.text, /already passed/);
      assert.match(l.text, /reward-to-risk \(R:R\) unavailable/);
    });
    check("fixture no-target lane: no target mark, named-absence copy", () => {
      const l = lane("S40FXNOTGT");
      assert.ok(!l.marks.some((m) => m.key === "target"));
      assert.match(l.text, /no target — no overhead level found above the entry/);
    });
    const movesAfter = await page.evaluate(() => document.querySelectorAll("#today .disc-row").length);
    check("five Moves entries still intact after the fixture repaint (count)", () => assert.equal(movesAfter, 5));

    // empty FZ -> the existing empty state stands alone
    await page.evaluate(() => {
      DATA.fzZone.names = [];
      if (Array.isArray(DATA.fzZone.members)) DATA.fzZone.members = [];
      window.renderToday(document.getElementById("today"));
    });
    const emptyHas = await page.evaluate(() => !!document.querySelector("#today-rail-panel-plans .p-compare"));
    check("no plans -> no comparison block (empty state stands alone)", () => assert.equal(emptyHas, false));

    // ---- 4. cold navigation on a fresh context -----------------------------
    const cold = await load(browser, target);
    const coldDefault = await readCore(cold);
    check("cold load: Moves active, Plans hidden, five entries", () => {
      assert.equal(coldDefault.tabs[0].selected, "true");
      assert.equal(coldDefault.tabs[1].selected, "false");
      assert.equal(coldDefault.panels.moves.hidden, false);
      assert.equal(coldDefault.panels.plans.hidden, true);
      assert.equal(coldDefault.moves.length, 5);
    });
    await cold.locator("#today-rail-tab-plans").click();
    await cold.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    const coldCmp = await readCompare(cold);
    check("click activates Plans and the comparison block is visible", () => {
      assert.ok(coldCmp && coldCmp.section);
      assert.ok(coldCmp.geometry.width > 0 && coldCmp.geometry.height > 0);
    });
    await cold.locator("#today-rail-tab-plans").press("ArrowLeft");
    await cold.waitForFunction(() => document.getElementById("today-rail-tab-moves").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    check("ArrowLeft returns to Moves", () => assert.equal(coldDefault.tabs[0].label, "Moves"));
    await cold.locator("#today-rail-tab-moves").press("ArrowRight");
    await cold.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    await cold.evaluate(() => window.SATMAPS_EXPLORE.go("market"));
    await sleep(600);
    await cold.evaluate(() => window.SATMAPS_EXPLORE.go("today"));
    await cold.waitForFunction(() => document.getElementById("today-rail-tab-plans").getAttribute("aria-selected") === "true", null, { timeout: 10000 });
    const after = await readCompare(cold);
    check("router away/back repaint keeps Plans active and the block mounted", () => {
      assert.ok(after && after.section);
      assert.deepEqual(after.lanes.map((l) => l.sym), coldCmp.lanes.map((l) => l.sym));
    });

    // ---- 5. hygiene ---------------------------------------------------------
    check("no browser console errors", () => assert.equal(report.consoleErrors.length, 0, JSON.stringify(report.consoleErrors.slice(0, 3))));
    check("no page errors", () => assert.equal(report.pageErrors.length, 0, JSON.stringify(report.pageErrors.slice(0, 3))));
    check("no remote requests", () => assert.equal(report.remoteRequests.length, 0, JSON.stringify(report.remoteRequests.slice(0, 3))));
  } catch (err) {
    report.failures.push("fatal: " + String(err && err.stack || err).slice(0, 1200));
    console.error(err);
  } finally {
    report.checks = checks;
    report.ok = report.failures.length === 0;
    fs.writeFileSync(path.join(outDir, "dom_report.json"), JSON.stringify(report, null, 1));
    await browser.close();
  }
  console.log("");
  console.log("RECEIPT: " + (checks - report.failures.length) + " passed, " + report.failures.length + " failed");
  console.log("wrote views/audit/s40/dom_report.json");
  process.exitCode = report.ok ? 0 : 1;
})();
