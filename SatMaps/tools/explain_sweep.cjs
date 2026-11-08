#!/usr/bin/env node
/*
 * A.1 — hover micro-copy sweep (plan §A.1, acceptance (a))
 *
 * WHAT IT ASSERTS
 *   Every element that carries one of the A.1 classes
 *     tl | badge* | rc-* | cw-* | *pill* | setup-badge | ss-star | wm-* | g1-* |
 *     thin-tag
 *   or a [data-explain] attribute must carry a NON-EMPTY title OR an
 *   aria-describedby (the registry's hidden .explain-def node). Everything else
 *   is a miss and is listed with its surface, tag, class and text.
 *
 * WHAT IT PRINTS
 *   One JSON receipt:
 *     { covered, missing_title, exempt_numeric, per_surface: {...}, keys_used }
 *   plus the exemption list it actually applied, plus the registry keys that were
 *   NOT seen on any surface (honest gap list, never silently dropped).
 *
 * HOW TO RUN (Windows / git-bash, one foreground command, never piped)
 *   node tools/explain_sweep.cjs                                  # default artifact
 *   node tools/explain_sweep.cjs --html market_map_2026-09-21.html --out views/build_checkpoints/A1/
 *   node tools/explain_sweep.cjs --no-visit                       # first paint only
 *
 * Playwright lives in the shared unidesk_terminal node_modules (repo law: never
 * touch ports 8181 / 4173 — this script opens the file:// artifact only).
 *
 * Exit code: 0 when missing_title === 0 (and the page loaded), 1 otherwise, 2 on
 * a load failure. A red receipt is a real result: it names what is uncovered.
 */

const path = require("path");
const fs = require("fs");
const crypto = require("crypto");

const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
let chromium;
try {
  ({ chromium } = require(PLAYWRIGHT_PATH));
} catch (e) {
  console.error("FATAL: could not require playwright from " + PLAYWRIGHT_PATH);
  console.error(String(e && e.message));
  process.exit(2);
}

// ---------------------------------------------------------------- CLI
function arg(name, dflt) {
  const i = process.argv.indexOf("--" + name);
  if (i < 0) return dflt;
  const v = process.argv[i + 1];
  return (v && v.indexOf("--") !== 0) ? v : true;
}
const HERE = path.resolve(__dirname, "..");
const HTML = arg("html", "market_map_2026-09-21.html");
const HTML_PATH = path.isAbsolute(HTML) ? HTML : path.join(HERE, HTML);
const OUT_DIR = arg("out", null);
const NO_VISIT = !!arg("no-visit", false);
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");

// The exemptions this sweep applies, printed with every receipt.
// Every entry is a rule, not a hole: each says why the element cannot carry its
// own copy, and each is narrow enough to be re-checked by hand.
const EXEMPTIONS = [
  { sel: ".num", why: "pure numeric value span — A.1's own exemption (numbers are the data, not a tag)" },
  { sel: '[aria-hidden="true"]', why: "decoration: glyph/dot/tick, the same state is in the sibling text" },
  { sel: ".wm-label, .wm-bar, .wm-tick, .wm-word", why: "parts of the .wm meter host, which carries the title + aria-describedby" },
  { sel: ".rc-g1-svg, .rc-g1-cap, .rc-g1-num, .rc-g1-tick, .rc-g1-tick-base, .rc-g1-axis, .rc-g1-mk, .rc-g1-mk-px, .rc-g1-mk-pivot, .rc-g1-mk-stop", why: "SVG furniture inside .rc-g1 (the host has the title, the svg has role=img + aria-label)" },
  { sel: ".wtag", why: "window superscript inside an already-annotated pill" },
  { sel: ".rc-glyph, .rc-ctx-dot", why: "separator/glyph decoration, aria-hidden in markup" },
  { sel: ".cw-btn, .cw-btn-copy, .cw-btn-watch, .cw-btn-close, .cw-btn-accent, .cw-body, .cw-actions, .cw-header, .cw-panel-card, .cw-panel-head, .cw-chart-pane, .cw-plan-pane, .cw-canvas-wrap, .cw-canvas, .cw-calc-inputs, .cw-calc-res, .cw-cat-details, .cw-catalyst-card, .cw-chart-hint, .cw-expand, .cw-levels-list, .cw-stock-info, .cw-layer-pills, .cw-tv-container, .cw-inp-risk, .cw-inp-cap", why: "structural / interactive workspace furniture — a button or input IS its own label; the tagged cw-* subset (cw-ticker, cw-px, cw-chg, cw-sub, cw-cat, cw-hud-*, cw-pill) carries the registry copy" },
  { sel: ".explain-def, .explain-defs", why: "the sweep's own aria-describedby targets" },
];
const EXEMPT_SEL = EXEMPTIONS.map((e) => e.sel).join(",");

// The class list from plan §A.1, plus [data-explain] itself.
const CLASS_SEL = [
  ".tl", '[class^="tl-"]', '[class*=" tl-"]',
  ".badge", '[class^="badge-"]', '[class*=" badge-"]',
  '[class^="rc-"]', '[class*=" rc-"]',
  '[class^="cw-"]', '[class*=" cw-"]',
  '[class*="pill"]',
  ".setup-badge", ".ss-mark", ".ss-star",
  '[class^="wm-"]', '[class*=" wm-"]', ".wm",
  '[class^="g1-"]', '[class*=" g1-"]',
  ".thin-tag",
  "[data-explain]",
].join(",");

// surface → container, most specific first (first closest() hit wins).
const SURFACES = [
  ["workspace", "#chart-workspace"],
  ["drawer", "#drawer"],
  ["radar", "#col-ep, #col-ipo, #col-pullback, #col-squeeze"],
  ["tonight", "#screen-s1"],
  ["story", "#screen-s3"],
  ["watchlist", "#screen-s4"],
  ["matrix", "#matrix-tbody"],
  ["map", "#themeribbon"],
  ["map", "#band-tape"],
];

async function main() {
  const sha = crypto.createHash("sha256").update(fs.readFileSync(HTML_PATH)).digest("hex");
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();

  const consoleErrors = [];
  page.on("pageerror", (e) => consoleErrors.push(String(e && e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push("console: " + m.text().slice(0, 200)); });

  const receipt = {
    script: "tools/explain_sweep.cjs (A.1 hover micro-copy)",
    artifact: HTML_PATH,
    artifact_sha256: sha,
    viewport: "1440x900 dsf=1",
    generated_at: new Date().toISOString(),
    exemptions_applied: EXEMPTIONS,
    registry_keys: [],
    covered: 0,
    missing_title: 0,
    missing_data_explain: 0,
    exempt_numeric: 0,
    exempt_total: 0,
    per_surface: {},
    keys_used: [],
    keys_unused_in_registry: [],
    elements_missing_title: [],
    states_visited: [],
    console_errors: consoleErrors,
  };

  try {
    await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
    await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  } catch (e) {
    receipt.load_error = String(e && e.message).slice(0, 300);
    printReceipt(receipt);
    await browser.close();
    process.exit(2);
  }
  await page.waitForTimeout(900);

  // One collection pass per state; elements are deduped by a private JS property
  // on the node (survives across states, never written into the DOM).
  const seen = new Set();
  const collect = async (state) => {
    const found = await page.evaluate(({ classSel, exemptSel, surfaces }) => {
      const out = [];
      const surfaceOf = (el) => {
        for (const pair of surfaces) {
          try { if (el.closest(pair[1])) return pair[0]; } catch (_) {}
        }
        return "other";
      };
      const nodes = Array.from(document.querySelectorAll(classSel));
      for (const el of nodes) {
        // A private, monotonically increasing id on the node itself: stable across
        // state visits (so an element is counted once) and never written to the DOM.
        if (typeof el.__a1 !== "number") {
          window.__a1seq = (window.__a1seq || 0) + 1;
          el.__a1 = window.__a1seq;
        }
        const idx = el.__a1;
        const cls = el.getAttribute("class") || "";
        const title = (el.getAttribute("title") || "").trim();
        const desc = (el.getAttribute("aria-describedby") || "").trim();
        const expl = (el.getAttribute("data-explain") || "").trim();
        let exempt = false;
        try { exempt = el.matches(exemptSel); } catch (_) { exempt = false; }
        out.push({
          idx,
          surface: surfaceOf(el),
          tag: el.tagName.toLowerCase(),
          cls: cls.slice(0, 80),
          text: (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60),
          title, desc, expl, exempt,
          isNum: el.matches(".num, .wm-word, .tr-c, .s3-num, .s4-res-v"),
        });
      }
      return out;
    }, { classSel: CLASS_SEL, exemptSel: EXEMPT_SEL, surfaces: SURFACES });

    for (const f of found) {
      if (seen.has(f.idx)) continue;
      seen.add(f.idx);
      const s = receipt.per_surface[f.surface] || (receipt.per_surface[f.surface] = { total: 0, covered: 0, missing_title: 0, exempt: 0, exempt_numeric: 0, missing_data_explain: 0, keys: [] });
      s.total += 1;
      if (f.exempt) {
        s.exempt += 1;
        receipt.exempt_total += 1;
        if (f.isNum) { receipt.exempt_numeric += 1; s.exempt_numeric += 1; }
        continue;
      }
      const hasCopy = !!(f.title || f.desc);
      if (!f.expl) { s.missing_data_explain += 1; receipt.missing_data_explain += 1; }
      if (hasCopy) {
        s.covered += 1;
        receipt.covered += 1;
        if (f.expl && s.keys.indexOf(f.expl) < 0) s.keys.push(f.expl);
      } else {
        s.missing_title += 1;
        receipt.missing_title += 1;
        if (receipt.elements_missing_title.length < 40) {
          receipt.elements_missing_title.push({ surface: f.surface, state, tag: f.tag, cls: f.cls, text: f.text });
        }
      }
    }
    receipt.states_visited.push({ state, matched: found.length, total_so_far: seen.size });
  };

  await collect("initial");
  if (!NO_VISIT) {
    const clickSafe = async (sel) => {
      try {
        const el = await page.$(sel);
        if (!el) return false;
        await el.click({ timeout: 3000 });
        return true;
      } catch (_) { return false; }
    };
    // every view (the popover holds the buttons; click what is visible)
    for (const view of ["cards", "radar", "matrix", "bubbles", "breadth", "rrg", "track"]) {
      const ok = await clickSafe('.viewmodes button[data-view="' + view + '"], button[data-view="' + view + '"]');
      if (!ok) continue;
      await page.waitForTimeout(700);
      await collect("view:" + view);
    }
    // beginner screens (Tonight / story / watchlist)
    if (await clickSafe("#btn-mode-beginner")) {
      await page.waitForTimeout(700);
      for (const step of ["s1", "s2", "s3", "s4"]) {
        if (await clickSafe('button[data-step="' + step + '"]')) {
          await page.waitForTimeout(600);
          await collect("beginner:" + step);
        }
      }
      await clickSafe("#btn-mode-pro");
      await page.waitForTimeout(500);
    }
    // drawer: open the first card on the radar
    await clickSafe('.viewmodes button[data-view="radar"]');
    await page.waitForTimeout(700);
    if (await clickSafe(".radar-card")) {
      await page.waitForTimeout(900);
      await collect("drawer");
      try { await page.keyboard.press("Escape"); } catch (_) {}
      await page.waitForTimeout(400);
    }
    // workspace: open it for the selected symbol
    try {
      await page.evaluate(() => { if (typeof openChartWorkspace === "function") openChartWorkspace(null); });
      await page.waitForTimeout(1000);
      await collect("workspace");
      try { await page.evaluate(() => { if (typeof closeChartWorkspace === "function") closeChartWorkspace(); }); } catch (_) {}
      await page.waitForTimeout(300);
    } catch (_) {}
  }

  // keys + registry comparison (the app exposes window.SatMapsExplain from app.js)
  try {
    const reg = await page.evaluate(() => (window.SatMapsExplain && typeof window.SatMapsExplain.keys === "function") ? window.SatMapsExplain.keys() : []);
    receipt.registry_keys = reg;
  } catch (_) { receipt.registry_keys = []; }
  const used = new Set();
  Object.keys(receipt.per_surface).forEach((k) => (receipt.per_surface[k].keys || []).forEach((x) => used.add(x)));
  receipt.keys_used = Array.from(used).sort();
  receipt.keys_unused_in_registry = receipt.registry_keys.filter((k) => !used.has(k)).sort();
  receipt.pass = receipt.missing_title === 0 && !!receipt.registry_keys.length;
  receipt.verdict_note = receipt.missing_title === 0
    ? "every non-exempt tagged element carries a title or an aria-describedby"
    : receipt.missing_title + " tagged element(s) carry neither a title nor an aria-describedby — see elements_missing_title";

  printReceipt(receipt);
  if (OUT_DIR) {
    const dir = path.isAbsolute(OUT_DIR) ? OUT_DIR : path.join(HERE, OUT_DIR);
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "explain_sweep_receipt.json"), JSON.stringify(receipt, null, 2));
    console.error("receipt written: " + path.join(dir, "explain_sweep_receipt.json"));
  }
  await browser.close();
  process.exit(receipt.pass ? 0 : 1);
}

function printReceipt(receipt) {
  console.error("--- A.1 explain sweep: exemptions applied ---");
  EXEMPTIONS.forEach((e) => console.error("  " + e.sel + "   (" + e.why + ")"));
  console.error("--- receipt ---");
  console.log(JSON.stringify(receipt, null, 2));
}

main().catch((e) => {
  console.error("FATAL: " + String(e && e.stack || e));
  process.exit(2);
});
