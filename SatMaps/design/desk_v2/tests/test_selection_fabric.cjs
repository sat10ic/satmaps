"use strict";
/**
 * test_selection_fabric.cjs - Desk v2 SELECTION FABRIC (build-graph node SELECTION_FABRIC).
 * SPEC_DESK_APPRENTICESHIP_20260921.md section 4.2 (shared selection and inputs), section 3 (the
 * hidden-selection chip), section 5 "Inspector and compare"; design/DESIGN_OVERLAYS_20260921.md is
 * THE LAW for the overlay fabric and for the P1 pin/compare tray conversion.
 *
 * What this suite proves
 *   0. the boot wiring rides the entry html (styles/overlay.css after styles/heat.css +
 *      views/overlay.js ahead of the views that convert surfaces) and the builder inlines both
 *      with no builder edit; the store owns the pin slot and the pin.toggled / compare.cleared
 *      actions; the views carry the fabric gate;
 *   1. Node-side store semantics: pin toggles, route change preserves pinned + compare + selection,
 *      compare.cleared empties both slots, lens/filter clear neither, and the SPEC 4.1 presentation
 *      shape is untouched (the pin lives in its own state branch);
 *   2. the fabric is loaded in the BUILT bundle and nothing opens by itself (never auto-open);
 *   3. the P1 tray opens from a VISIBLE inspector opener and closes by Close / Escape / backdrop,
 *      with focus back on the opener;
 *   4. the tray renders declared facts only: the pinned name and up to two compared names with their
 *      declared reading + unit + source + session; an absent reading renders the EXACT declared
 *      reason, never a substitute; the synchronized-cursor compare is declared as not-yet; the tray
 *      orders no names against each other (no score/rank/reward wording anywhere in it);
 *   5. state survives close/reopen on the SAME node (the fabric detaches, never rewrites), and an
 *      open tray re-renders from the store live (subscribe);
 *   6. while the tray is open no view-level shortcut acts behind it (W/A/S and the shell's C and /);
 *      each works again once the tray closes; `C` alone never opens the tray;
 *   7. the hidden-selection chip (SPEC 3) discloses a selection hidden by a display filter with
 *      'show selected' (a display-only un-hide) and 'clear selection', and never clears silently;
 *   8. reduced-motion parity: the tray appears/disappears instantly, content included;
 *   9. the P2 DECISIONS DRAWER: the in-flow `dv2-cand-records` box stays byte-compatible (heading,
 *      append-only list, rows with uid/command/reason, the raw drill) and gains a VISIBLE opener that
 *      hands the SAME list node to the fabric; the drawer opens/closes by Close / Escape / backdrop,
 *      keeps focus and aria per the laws, states its empty case plainly, re-renders live while open,
 *      never auto-opens, and gives the list node back to the in-flow box on close;
 *  10. F20: the open state (host state + scrim) is applied even when requestAnimationFrame never
 *      fires - the bounded, idempotent fallback in views/overlay.js;
 *  11. page hygiene: zero page errors, zero non-file network requests, no route change.
 *
 * Must FAIL when a wiring step is missing, the tray does not exist, a shortcut leaks behind the open
 * tray, an absent declared value is substituted instead of reasoned, a close path loses state, the
 * in-flow records box loses its list/rows/raw drill, the drawer auto-opens, the drawer loses the list
 * node or its records, or the open state still rides a frame that may never arrive.
 *
 *   node design/desk_v2/tests/test_selection_fabric.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom), resolved from ../unidesk_terminal/node_modules.
 */
const path = require("path");
const fs = require("fs");
const cp = require("child_process");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const BUNDLE = path.join(V2, "desk_v2.html");
const BUILD_TOOL = path.join(SATMAPS, "tools", "build_desk_v2.cjs");
const SRC_HTML = path.join(V2, "desk_v2.src.html");
const STORE = path.join(V2, "desk_v2.js");
const SHELL = path.join(V2, "views", "shell.js");
const CANDIDATE = path.join(V2, "views", "candidate.js");
const OVERLAY_VIEW = path.join(V2, "views", "overlay.js");
const OVERLAY_CSS = path.join(V2, "styles", "overlay.css");
const TRAY_CSS = path.join(V2, "styles", "tray.css");

/* the deterministic picks the sibling suites also use */
const SYMBOL = "BAFNAPH";            /* a declared cohort member (rs63_pp declared) */
const OTHER = "SANSERA";             /* a second declared cohort member */
const UNKNOWN = "ZZNOTACOHORTNAME";  /* a name the payload declares no record for */
const SESSION = "2026-09-18";
const BODY_FLOOR = 16;
const TARGET_MIN = 44;

/* the tray may order nothing against anything: no score/rank wording may exist in it */
const ORDER_WORDS = [/\bscore/i, /\bstreak/i, /\breward/i, /p&l/i, /\bbest\b/i, /\bwinner\b/i,
  /\brecommend/i, /\brank(?:ed|ing)?\b/i, /\bsorted\b/i, /\bworse\b/i, /\bbetter\b/i];
const LEGACY_TOKENS = ["rts_game", "rts_app", "rts_tokens", "rts_atlas", "rts_guru", "rts_intraday",
  "modules/desk_", "desk_chrome", "desk_analytics", "desk_tiers", "desk_contracts", "desk_p0",
  "desk_gameplay", "desk_events", "desk_guru", "desk_intraday"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function read(p) { try { return fs.readFileSync(p, "utf8"); } catch (e) { return null; } }
function code(p) {
  return String(read(p) || "").replace(/\/\*[\s\S]*?\*\//g, " ").replace(/\/\/[^\n]*/g, " ");
}

async function main() {
  console.log("=== DESK v2 SELECTION FABRIC: boot wiring, SPEC 4.2 selection, chip, P1 pin/compare tray ===");

  /* ---------------------------------------------------------------- 0. wiring + sources */
  section("0. BOOT WIRING (entry html, no builder edit), STORE ACTIONS, VIEW GATE, TRAY STYLESHEET");
  const srcHtml = read(SRC_HTML);
  ok(srcHtml !== null, "desk_v2.src.html exists");
  const src = srcHtml || "";
  const heatCss = src.indexOf("styles/heat.css");
  const overlayCssAt = src.indexOf("styles/overlay.css");
  const overlayTagAt = src.indexOf('<script src="views/overlay.js">');
  const shellTagAt = src.indexOf('<script src="views/shell.js">');
  const candidateTagAt = src.indexOf('<script src="views/candidate.js">');
  ok(overlayCssAt !== -1, "the entry html links the verified fabric stylesheet (styles/overlay.css)");
  ok(heatCss !== -1 && overlayCssAt > heatCss, "the overlay stylesheet is linked AFTER styles/heat.css (boot wiring rule 1)");
  ok(overlayTagAt !== -1, "the entry html loads the verified fabric (views/overlay.js)");
  ok(overlayTagAt !== -1 && shellTagAt !== -1 && overlayTagAt < shellTagAt,
    "the fabric is inlined AHEAD of the shell view that converts a surface (boot wiring rule 1)");
  ok(overlayTagAt !== -1 && candidateTagAt !== -1 && overlayTagAt < candidateTagAt,
    "the fabric is inlined AHEAD of the candidate view that converts a surface (boot wiring rule 1)");
  ok(src.indexOf("styles/tray.css") !== -1, "the entry html links the tray's own stylesheet (styles/tray.css)");
  ok(read(OVERLAY_VIEW) !== null && read(OVERLAY_CSS) !== null,
    "the frozen fabric files stay in place (views/overlay.js + styles/overlay.css: reused, never rewritten by this node)");
  const trayCss = read(TRAY_CSS);
  ok(trayCss !== null, "styles/tray.css exists (the tray's own scoped component stylesheet)");
  const storeCode = code(STORE);
  ok(/"pin\.toggled"/.test(storeCode), "desk_v2.js declares the pin.toggled action");
  ok(/"compare\.cleared"/.test(storeCode), "desk_v2.js declares the compare.cleared action");
  ok(/pinnedSymbol/.test(storeCode), "desk_v2.js owns the pinned symbol slot");
  const candCode = code(CANDIDATE);
  ok(/DeskV2Overlay/.test(candCode) && /pin\.toggled/.test(candCode) && /compare\.cleared/.test(candCode),
    "the candidate view consumes the fabric and dispatches both pin/compare actions");
  const shellCode = code(SHELL);
  ok(/DeskV2Overlay/.test(shellCode) && /isOpen/.test(shellCode),
    "the shell gates its shortcuts on the fabric's own isOpen() report");
  const newSources = [trayCss, candCode, shellCode].join("\n");
  const legacyHits = LEGACY_TOKENS.filter((t) => newSources.indexOf(t) !== -1);
  ok(legacyHits.length === 0, "no selection-fabric source references a legacy presentation token (" +
    (legacyHits.join(", ") || "clean of " + LEGACY_TOKENS.length + " tokens)"));
  const arithmetic = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => candCode.indexOf(t) !== -1);
  ok(arithmetic.length === 0, "the tray view performs no arithmetic/parse helper - it renders declared view models (" +
    (arithmetic.join(",") || "clean") + ")");

  /* the tray stylesheet follows the desk's css conventions (scoped, tokens only, 16px floor) */
  if (trayCss !== null) {
    const cssRaw = trayCss.replace(/\/\*[\s\S]*?\*\//g, "");
    const selectors = (cssRaw.match(/(^|})\s*([^{}@]+)\{/g) || [])
      .map((m) => m.replace(/^[}\s]*/, "").replace(/\{$/, "").trim())
      .filter((sel) => sel.length > 0 && sel.charAt(0) !== "@");
    ok(selectors.length > 0 && selectors.every((sel) => sel.split(",").every((one) => one.indexOf(".desk-v2") !== -1)),
      "every tray css rule is scoped under .desk-v2 (" + selectors.length + " rules)");
    const bodies = (cssRaw.match(/\{([^{}]*)\}/g) || []).map((b) => b.slice(1, -1));
    const literals = bodies.filter((b) => !/--dv2-/.test(b) &&
      (/(?:^|[\s:(])\d+(?:\.\d+)?px/.test(b) || /#[0-9a-fA-F]{3,8}\b/.test(b)));
    ok(literals.length === 0, "tray css consumes tokens only - no raw px literal and no raw hex colour in a rule body (" +
      (literals.slice(0, 2).join(" | ") || "clean") + ")");
    const fonts = (trayCss.match(/font-size:\s*([^;}]+)/g) || []);
    const small = fonts.filter((decl) => {
      const m = /(\d+(?:\.\d+)?)px/.exec(decl);
      return m && parseFloat(m[1]) < BODY_FLOOR;
    });
    ok(fonts.length > 0 && small.length === 0,
      "every tray type size is a >= " + BODY_FLOOR + "px token (" + fonts.length + " declarations)");
    ok(/\/\* BLOCK: tray \*\//.test(trayCss) && /\/\* END BLOCK: tray \*\//.test(trayCss),
      "styles/tray.css declares its named '/* BLOCK: tray */ ... /* END BLOCK: tray */' region");
  } else {
    ok(false, "0. the tray stylesheet is missing, so its conventions cannot be read");
  }

  /* the built bundle carries the wiring (built by the unchanged builder) */
  if (!fs.existsSync(BUNDLE) && fs.existsSync(BUILD_TOOL)) {
    try {
      cp.execFileSync(process.execPath, [BUILD_TOOL], { cwd: SATMAPS, stdio: "pipe" });
      console.log("  [note] built the bundle for this test run via tools/build_desk_v2.cjs");
    } catch (e) { ok(false, "tools/build_desk_v2.cjs builds design/desk_v2/desk_v2.html (" + (e.message || e) + ")"); }
  }
  const bundle = read(BUNDLE) || "";
  ok(bundle.indexOf("dv2-overlay-host") !== -1 && bundle.indexOf("DeskV2Overlay") !== -1,
    "the built bundle inlines the overlay fabric");
  ok(bundle.indexOf("data-dv2-tray") !== -1 && bundle.indexOf(".dv2-tray") !== -1,
    "the built bundle inlines the tray markers and its stylesheet");
  ok((bundle.match(/<script[^>]+src="/g) || []).length === 0 && (bundle.match(/<link[^>]+stylesheet/g) || []).length === 0,
    "the bundle stays self-contained after the wiring (no external script/link tag)");

  /* ---------------------------------------------------------------- 1. Node-side store semantics */
  section("1. STORE: PIN SLOT, ROUTE CHANGE PRESERVES PIN + COMPARE, SPEC 4.1 SHAPE UNTOUCHED");
  let Store = null;
  try { Store = require(STORE); } catch (e) { Store = null; }
  ok(Store !== null && typeof Store.createStore === "function", "the state owner is loadable for the pure checks");
  if (Store) {
    try {
    const SPEC_KEYS = ["workspace", "deskMode", "selectedSymbol", "selectedThemeId", "hoveredId",
      "compareIds", "lens", "metric", "displayFilter", "cohortMode", "quadrant", "coachDismissed", "practice"];
    const pinsOf = (st) => (st && st.pins ? st.pins : {});
    const s = Store.createStore();
    const keys = Object.keys(s.getState().presentation).sort().join(",");
    ok(keys === SPEC_KEYS.slice().sort().join(","),
      "the SPEC 4.1 presentation shape is exactly as declared (the pin lives in its own state branch): " + keys);
    const pinOn = s.dispatch({ type: "pin.toggled", symbol: SYMBOL });
    ok(pinOn.intent.kind === "pin.toggled" && pinsOf(s.getState()).pinnedSymbol === SYMBOL,
      "pin.toggled pins the symbol (" + JSON.stringify(s.getState().pins) + ")");
    ok(pinOn.intent.createsRanking === false && pinOn.intent.compareUnaffected === true,
      "the pin action declares no ordering and leaves the comparison set alone");
    const pinOff = s.dispatch({ type: "pin.toggled", symbol: SYMBOL });
    ok(pinsOf(pinOff.state).pinnedSymbol === null, "pin.toggled on the pinned name unpins it (one pin slot)");
    s.dispatch({ type: "pin.toggled", symbol: SYMBOL });
    s.dispatch({ type: "compare.toggled", symbol: OTHER });
    s.dispatch({ type: "selection.changed", symbol: SYMBOL });
    s.dispatch({ type: "lens.changed", lens: "pixel" });
    const afterFilter = s.dispatch({ type: "filter.changed", query: "no-match-here" });
    ok(pinsOf(afterFilter.state).pinnedSymbol === SYMBOL && afterFilter.state.presentation.compareIds.indexOf(OTHER) !== -1 &&
      afterFilter.state.presentation.selectedSymbol === SYMBOL,
      "a lens change and a display filter clear neither the pin, nor the comparison set, nor the selection");
    const route = s.dispatch({ type: "workspace.changed", workspace: "research" });
    ok(pinsOf(s.getState()).pinnedSymbol === SYMBOL && s.getState().presentation.compareIds.indexOf(OTHER) !== -1 &&
      route.intent.retains && route.intent.retains.pinnedSymbol === SYMBOL,
      "a route change preserves the pinned symbol and the comparison set (SPEC 3) and says so in its intent");
    const cleared = s.dispatch({ type: "compare.cleared" });
    ok(cleared.intent.kind === "compare.cleared" &&
      cleared.state.presentation.compareIds[0] === null && cleared.state.presentation.compareIds[1] === null &&
      pinsOf(cleared.state).pinnedSymbol === SYMBOL,
      "compare.cleared empties both comparison slots and never touches the pin");
    const badPin = s.dispatch({ type: "pin.toggled" });
    ok(badPin.intent.kind === "pin.rejected" && badPin.state === s.getState(),
      "a pin action without a symbol is refused without mutating state (" + badPin.intent.kind + ")");
    } catch (e) {
      ok(false, "1. the store probe crashed: " + (e && e.message));
    }
  }

  /* ---------------------------------------------------------------- browser */
  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright chromium is available for the headless selection-fabric run");
  if (!chromium) {
    console.log("\n--- SUMMARY ---");
    console.log("test_selection_fabric: " + pass + " PASSED, " + fail + " FAILED");
    if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
    return 1;
  }

  const url = "file:///" + BUNDLE.split(path.sep).join("/");
  const browser = await chromium.launch({ headless: true });
  const netAll = [], errAll = [];
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  ctx.setDefaultTimeout(10000);
  const page = await ctx.newPage();
  page.on("request", (rq) => { if (!rq.url().startsWith("file://")) netAll.push(rq.url()); });
  page.on("pageerror", (e) => errAll.push("page: " + e.message));
  await page.goto(url, { waitUntil: "load" });
  let ready = true;
  try { await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 }); }
  catch (e) { ready = false; }
  ok(ready, "the built bundle boots to data-desk-v2-ready=true");
  const hrefBefore = page.url();

  const state = () => page.evaluate(() => {
    const store = window.DeskV2 && window.DeskV2.app ? window.DeskV2.app.store : null;
    const st = store ? store.getState() : null;
    return {
      pinned: st ? (st.pins || {}).pinnedSymbol : null,
      compare: st && st.presentation ? st.presentation.compareIds : null,
      selected: st && st.presentation ? st.presentation.selectedSymbol : null,
      filter: st && st.presentation ? st.presentation.displayFilter : null,
      openForm: window.DeskV2 && window.DeskV2.views && window.DeskV2.views.candidate && window.DeskV2.views.candidate.handle
        ? window.DeskV2.views.candidate.handle.openForm() : "no-handle"
    };
  });
  const dispatch = (event) => page.evaluate((ev) => {
    window.DeskV2.app.store.dispatch(ev);
  }, event);

  /* ---------------------------------------------------------------- 2. fabric loaded, never auto-open */
  section("2. THE FABRIC IS LIVE IN THE BUNDLE AND OPENS NOTHING BY ITSELF (law 2)");
  const booted = await page.evaluate(() => ({
    global: typeof window.DeskV2Overlay,
    api: window.DeskV2Overlay ? Object.keys(window.DeskV2Overlay).sort().join(",") : null,
    hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
    dialogs: document.querySelectorAll('[role="dialog"]').length,
    trays: document.querySelectorAll("[data-dv2-tray]").length
  }));
  ok(booted.global === "object" && booted.api === "close,isOpen,open",
    "the built bundle exposes the fabric contract exactly (open/close/isOpen: " + booted.api + ")");
  ok(booted.hosts === 0 && booted.dialogs === 0,
    "at boot the page carries no overlay layer and no dialog - nothing auto-opens (" +
    booted.hosts + " host(s), " + booted.dialogs + " dialog(s))");
  await dispatch({ type: "selection.changed", symbol: SYMBOL });
  const opener = await page.evaluate(() => {
    const btn = document.querySelector("#dv2-cand-tray-open");
    if (!btn) return null;
    const box = btn.getBoundingClientRect();
    const slot = document.querySelector("#dv2-cand-compare");
    return {
      tag: btn.tagName, text: String(btn.textContent), hashpap: btn.getAttribute("aria-haspopup"),
      expanded: btn.getAttribute("aria-expanded"),
      visible: btn.getClientRects().length > 0, h: Math.round(box.height),
      inCompareSlot: !!(slot && slot.contains(btn)),
      compareText: slot ? String(slot.innerText) : null,
      pin: (function () {
        const p = document.querySelector("#dv2-cand-pin");
        return p ? { tag: p.tagName, text: String(p.textContent), visible: p.getClientRects().length > 0 } : null;
      })()
    };
  });
  ok(opener !== null && opener.tag === "BUTTON" && opener.visible,
    "the inspector carries a VISIBLE tray opener in the compare slot (" + JSON.stringify(opener && opener.text) + ")");
  ok(opener !== null && /pinned & compared/i.test(opener.text) && /open tray \(\d+\)/i.test(opener.text),
    "the opener says plainly what it opens and how many names it holds (" + JSON.stringify(opener && opener.text) + ")");
  ok(opener !== null && opener.inCompareSlot && /comparison: none selected/i.test(String(opener.compareText)),
    "the opener sits in the existing compare slot, whose declared line is unchanged (e2e reads the same text): " +
    JSON.stringify(String(opener && opener.compareText).slice(0, 60)));
  ok(opener !== null && opener.hashpap === "dialog" && opener.expanded === "false",
    "the opener declares the dialog it opens and starts collapsed (aria-expanded=" + (opener && opener.expanded) + ")");
  ok(opener !== null && opener.pin !== null && opener.pin.tag === "BUTTON" && opener.pin.visible &&
    /pin this name/i.test(opener.pin.text),
    "the inspector carries the 'Pin this name' control for the selected symbol (" +
    JSON.stringify(opener && opener.pin && opener.pin.text) + ")");

  /* ---------------------------------------------------------------- 3. open + three close paths */
  section("3. OPEN FROM THE OPENER, CLOSE BY CLOSE / ESCAPE / BACKDROP, FOCUS RETURNS (laws 3, 4)");
  try {
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const opened = await page.evaluate(() => {
      const dialog = document.querySelector('[role="dialog"]');
      const tray = document.querySelector("[data-dv2-tray]");
      const active = document.activeElement;
      return {
        open: window.DeskV2Overlay.isOpen(),
        title: (dialog.querySelector(".dv2-overlay-title") || {}).textContent,
        labelledText: (function () {
          const id = dialog.getAttribute("aria-labelledby");
          const n = id ? document.getElementById(id) : null;
          return n ? String(n.textContent).trim() : null;
        })(),
        modal: dialog.getAttribute("aria-modal"),
        trayInside: !!(tray && dialog.contains(tray)),
        focusInsidePanel: !!(active && dialog.contains(active)),
        activeId: active ? (active.id || String(active.className)) : null,
        expanded: document.querySelector("#dv2-cand-tray-open").getAttribute("aria-expanded"),
        visibleDialogs: Array.prototype.filter.call(document.querySelectorAll('[role="dialog"]'),
          (n) => n.getClientRects().length > 0).length
      };
    });
    ok(opened.open === true && opened.visibleDialogs === 1,
      "the opener click opens exactly ONE tray in the same screen (" + JSON.stringify({ open: opened.open, visible: opened.visibleDialogs }) + ")");
    ok(opened.title === "Pinned & compared" && opened.labelledText === "Pinned & compared" && opened.modal === "true",
      "the tray is a modal dialog labelled by its visible title (" + JSON.stringify(opened.title) + ")");
    ok(opened.trayInside && opened.focusInsidePanel,
      "the tray node is inside the panel and focus moved INTO the panel (law 4): " + JSON.stringify(opened.activeId));
    ok(opened.expanded === "true", "the opener reports its open state (aria-expanded=" + opened.expanded + ")");

    /* the Close control */
    await page.click(".dv2-overlay-close");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const afterClose = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      active: document.activeElement ? document.activeElement.id : null,
      trayInDocument: !!document.querySelector("[data-dv2-tray]"),
      expanded: document.querySelector("#dv2-cand-tray-open").getAttribute("aria-expanded"),
      pinned: window.DeskV2.app.store.getState().pins.pinnedSymbol,
      compare: window.DeskV2.app.store.getState().presentation.compareIds
    }));
    ok(afterClose.open === false && afterClose.trayInDocument === false,
      "the Close control closes the tray and detaches its node (law 3: detach, never destroy)");
    ok(afterClose.active === "dv2-cand-tray-open",
      "law 4: focus RETURNS to the opener that invoked the tray (" + afterClose.active + ")");
    ok(afterClose.expanded === "false", "the opener reports the closed state again (aria-expanded=false)");

    /* Escape */
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    await page.keyboard.press("Escape");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const afterEscape = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      active: document.activeElement ? document.activeElement.id : null,
      reason: window.DeskV2.views.candidate.handle.trayCloseReason()
    }));
    ok(afterEscape.open === false && afterEscape.reason === "escape",
      "Escape closes the tray and reports the escape reason (" + JSON.stringify(afterEscape.reason) + ")");
    ok(afterEscape.active === "dv2-cand-tray-open", "focus returns to the opener after Escape (" + afterEscape.active + ")");

    /* backdrop */
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const backdrop = await page.evaluate(() => {
      const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      const box = b.getBoundingClientRect();
      return { x: Math.round(box.left + 4), y: Math.round(box.bottom - 4) };
    });
    await page.mouse.click(backdrop.x, backdrop.y);
    const afterBackdrop = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      reason: window.DeskV2.views.candidate.handle.trayCloseReason()
    }));
    ok(afterBackdrop.open === false && afterBackdrop.reason === "backdrop",
      "a backdrop click closes the tray and reports the backdrop reason (" + JSON.stringify(afterBackdrop.reason) + ")");
  } catch (e) {
    ok(false, "3. the open/close cycle crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 4. declared content only */
  section("4. TRAY CONTENT: DECLARED FACTS ONLY, EXACT REASONS, LATER SLICE DECLARED");
  try {
    await dispatch({ type: "pin.toggled", symbol: SYMBOL });
    await dispatch({ type: "compare.toggled", symbol: OTHER });
    await dispatch({ type: "compare.toggled", symbol: UNKNOWN });
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const content = await page.evaluate((args) => {
      const tray = document.querySelector("[data-dv2-tray]");
      const pinSec = tray.querySelector("[data-dv2-tray-pin]");
      const active = document.activeElement;
      const cards = Array.prototype.map.call(tray.querySelectorAll("[data-dv2-tray-compare]"), (li) => ({
        symbol: li.getAttribute("data-dv2-tray-compare"), text: String(li.innerText)
      }));
      return {
        text: String(tray.innerText),
        pinText: pinSec ? String(pinSec.innerText) : null,
        cards: cards,
        removers: Array.prototype.map.call(tray.querySelectorAll("[data-dv2-tray-remove]"),
          (b) => b.getAttribute("data-dv2-tray-remove")),
        clearText: (tray.querySelector("#dv2-tray-clear") || {}).textContent || null,
        links: tray.querySelectorAll("a[href]").length,
        focusInsideTray: !!(active && tray.contains(active)),
        activeControl: active ? (active.getAttribute("data-dv2-tray-remove") || active.id || null) : null
      };
    }, { symbol: SYMBOL, other: OTHER, unknown: UNKNOWN });
    ok(content.focusInsideTray && content.cards.length > 0,
      "with cards in the tray, focus lands on the tray's own first control (law 4): " +
      JSON.stringify(content.activeControl));
    ok(/BAFNAPH/.test(String(content.pinText)) && /pinned name/i.test(String(content.pinText)),
      "the tray names the pinned name (" + JSON.stringify(String(content.pinText).slice(0, 70)) + ")");
    ok(/104\.16/.test(String(content.pinText)) && /percentile points \(pp\)/.test(String(content.pinText)),
      "the pinned name carries its DECLARED strength reading with its declared unit (" +
      JSON.stringify(String(content.pinText).slice(0, 120)) + ")");
    ok(/frozen session pack/.test(String(content.pinText)) && /2026-09-18/.test(String(content.pinText)),
      "the declared reading cites its source and its session (" + SESSION + ")");
    ok(content.cards.length === 2 && content.cards.map((c) => c.symbol).sort().join(",") === [OTHER, UNKNOWN].sort().join(","),
      "each compared name renders its own card (" + content.cards.map((c) => c.symbol).join(", ") + ")");
    const otherCard = content.cards.filter((c) => c.symbol === OTHER)[0];
    ok(otherCard && /104|pp/i.test(otherCard.text) && /frozen session pack/.test(otherCard.text),
      "a compared name carries its declared reading, unit, source and session too");
    const unknownCard = content.cards.filter((c) => c.symbol === UNKNOWN)[0];
    ok(unknownCard && /no record for ZZNOTACOHORTNAME/.test(unknownCard.text) &&
      /nothing is substituted or zero-filled/.test(unknownCard.text),
      "an absent declared reading renders the EXACT declared reason, never a substitute or a blank (" +
      JSON.stringify(String(unknownCard && unknownCard.text).slice(0, 120)) + ")");
    ok(unknownCard && /declared price series: none/i.test(unknownCard.text),
      "a compared name with no declared series says so plainly instead of drawing one");
    ok(otherCard && /declared price series: \d+ observed rows/.test(otherCard.text),
      "a compared name WITH a declared series states how many rows the session declares (" +
      JSON.stringify((/declared price series: \d+ observed rows[^·]*/.exec(otherCard.text) || [""])[0]) + ")");
    ok(/not built yet|later slice/i.test(content.text),
      "the tray declares the synchronized-cursor chart compare as not-yet instead of implying it exists");
    ok(content.removers.length === 2 && content.removers.indexOf(OTHER) !== -1 && content.removers.indexOf(UNKNOWN) !== -1,
      "every compared card carries its own 'Remove from compare' control (" + content.removers.join(", ") + ")");
    ok(content.clearText !== null && /clear compare/i.test(String(content.clearText)),
      "the tray carries one 'Clear compare' action (" + JSON.stringify(content.clearText) + ")");
    const orderHits = ORDER_WORDS.filter((rx) => rx.test(content.text)).map(String);
    ok(orderHits.length === 0, "the tray orders no name against another: no score/rank/best/worse wording anywhere in it (" +
      (orderHits.join(", ") || "clean of " + ORDER_WORDS.length + " patterns)"));
    ok(content.links === 0, "the tray carries no external link (the bundle stays offline)");
  } catch (e) {
    ok(false, "4. the tray content probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 5. live update + same node */
  section("5. SAME-NODE REUSE, STATE SURVIVAL, LIVE RE-RENDER WHILE OPEN (laws 3, 7)");
  try {
    const marked = await page.evaluate(() => {
      const tray = document.querySelector("[data-dv2-tray]");
      if (!tray) return null;
      tray.__dv2SameNode = "kept-across-close";
      return true;
    });
    ok(marked === true, "the open tray node can be marked before the close/reopen cycle");
    await page.click(".dv2-overlay-close");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });

    /* live update while open: the store changes underneath the tray */
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const beforeLive = await page.evaluate(() => ({
      cards: document.querySelectorAll("[data-dv2-tray-compare]").length,
      text: String(document.querySelector("[data-dv2-tray]").innerText)
    }));
    await dispatch({ type: "compare.cleared" });
    const liveCleared = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      cards: document.querySelectorAll("[data-dv2-tray-compare]").length,
      text: String(document.querySelector("[data-dv2-tray]").innerText),
      state: window.DeskV2.app.store.getState().presentation.compareIds.join("|")
    }));
    ok(liveCleared.open === true && beforeLive.cards === 2 && liveCleared.cards === 0,
      "an open tray re-renders from the store live (subscribe): clearing the comparison set empties the tray in place");
    ok(/no name is compared yet/i.test(liveCleared.text),
      "the emptied tray states the absence instead of leaving a blank card (" +
      JSON.stringify((/no name is compared yet[^.]*/i.exec(liveCleared.text) || [""])[0]) + ")");
    await dispatch({ type: "compare.toggled", symbol: OTHER });
    const liveAdded = await page.evaluate(() => ({
      cards: document.querySelectorAll("[data-dv2-tray-compare]").length,
      text: String(document.querySelector("[data-dv2-tray]").innerText)
    }));
    ok(liveAdded.cards === 1 && /SANSERA/.test(liveAdded.text),
      "a compare toggle from any surface appears in the OPEN tray without a reopen");

    /* the pin, still open, then the same-node check across a real close/reopen */
    await dispatch({ type: "pin.toggled", symbol: OTHER });
    const liveRePin = await page.evaluate(() => String(document.querySelector("[data-dv2-tray-pin]").innerText));
    ok(/SANSERA/.test(liveRePin) && /unpin|pinned name/i.test(liveRePin),
      "re-pinning while the tray is open updates the pinned section live (" + JSON.stringify(liveRePin.slice(0, 60)) + ")");
    await page.click(".dv2-overlay-close");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const survived = await state();
    ok(survived.pinned === OTHER && survived.compare.indexOf(OTHER) !== -1,
      "closing the tray loses neither the pin nor the comparison set (law 3)");
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const reuse = await page.evaluate(() => {
      const tray = document.querySelector("[data-dv2-tray]");
      return { mark: tray ? tray.__dv2SameNode : null, text: tray ? String(tray.innerText) : "" };
    });
    ok(reuse.mark === "kept-across-close",
      "the SAME tray node is reused on reopen - the fabric detached it, never rewrote it (mark survived: " +
      JSON.stringify(reuse.mark) + ")");
    ok(/SANSERA/.test(reuse.text) && /compared/i.test(reuse.text),
      "the reopened tray renders the surviving state (pin + comparison set) on the reused node");

    /* the tray's own controls write through the store */
    await page.evaluate(() => {
      const btn = document.querySelector('[data-dv2-tray-remove="SANSERA"]');
      if (btn) btn.click();
    });
    const afterRemove = await state();
    ok(afterRemove.compare.indexOf(OTHER) === -1 && afterRemove.pinned === OTHER,
      "'Remove from compare' clears only that comparison slot, never the pin (" +
      JSON.stringify(afterRemove.compare) + ")");
    const removeGone = await page.evaluate(() => document.querySelectorAll("[data-dv2-tray-compare]").length);
    ok(removeGone === 0, "the removed card leaves the open tray immediately (live re-render)");
    await page.click(".dv2-overlay-close");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
  } catch (e) {
    ok(false, "5. the state-survival probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 6. shortcuts gated while open */
  section("6. NO VIEW-LEVEL SHORTCUT ACTS BEHIND THE OPEN TRAY (SPEC 4.2 + law 2)");
  try {
    /* `C` alone never opens the tray (opening is a deliberate click) */
    await dispatch({ type: "selection.changed", symbol: SYMBOL });
    await page.evaluate(() => { const hero = document.querySelector("#dv2-hero"); if (hero) hero.focus(); });
    const compareBeforeC = (await state()).compare.slice();
    await page.keyboard.press("c");
    const afterC = await state();
    ok(afterC.compare.join("|") !== compareBeforeC.join("|"),
      "`C` on the desk still toggles the comparison set for the selected name (" + afterC.compare.join("|") + ")");
    const cOpened = await page.evaluate(() => window.DeskV2Overlay.isOpen());
    ok(cOpened === false, "`C` alone NEVER opens the tray (the opener click is the only way in)");

    /* open the tray, then try the desk's own shortcuts */
    await page.click("#dv2-cand-tray-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    for (const key of ["w", "a", "s"]) {
      await page.keyboard.press(key);
    }
    const behind = await page.evaluate(() => ({
      openForm: window.DeskV2.views.candidate.handle.openForm(),
      watchVisible: !document.querySelector("#dv2-cand-form-watch").hidden,
      actVisible: !document.querySelector("#dv2-cand-form-act").hidden,
      skipVisible: !document.querySelector("#dv2-cand-form-skip").hidden,
      trayStillOpen: window.DeskV2Overlay.isOpen(),
      inside: (function () {
        const tray = document.querySelector("[data-dv2-tray]");
        return !!(tray && document.activeElement && tray.contains(document.activeElement));
      })()
    }));
    ok(behind.openForm === null && !behind.watchVisible && !behind.actVisible && !behind.skipVisible,
      "W/A/S pressed while the tray is open open NO command form (" + JSON.stringify(behind) + ")");
    ok(behind.trayStillOpen === true, "the tray stays open while those keys are swallowed");

    const compareBehind = (await state()).compare.slice();
    await page.evaluate(() => {
      const tile = document.querySelector("[data-dv2-tile-select]");
      const target = tile || document.querySelector("#dv2-hero");
      if (target) {
        const ev = new KeyboardEvent("keydown", { key: "c", bubbles: true, cancelable: true });
        target.dispatchEvent(ev);
      }
    });
    const afterBehindC = await state();
    ok(afterBehindC.compare.join("|") === compareBehind.join("|"),
      "the shell's `C` binding is gated while the tray is open: no comparison change behind it (" +
      afterBehindC.compare.join("|") + ")");
    const slash = await page.evaluate(() => {
      const hero = document.querySelector("#dv2-hero");
      const ev = new KeyboardEvent("keydown", { key: "/", bubbles: true, cancelable: true });
      (hero || document.body).dispatchEvent(ev);
      return { active: document.activeElement ? document.activeElement.id : null };
    });
    ok(slash.active !== "dv2-search-input",
      "`/` does not steal focus to the search field while the tray is open (" + JSON.stringify(slash.active) + ")");

    /* after the close each shortcut works again */
    await page.keyboard.press("Escape");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const escaped = await page.evaluate(() => ({ open: window.DeskV2Overlay.isOpen() }));
    ok(escaped.open === false, "Escape closes the tray (the fabric's own dismissal path)");
    await page.keyboard.press("w");
    const afterW = await state();
    ok(afterW.openForm === "WATCH", "once the tray is closed, `W` opens the WATCH form again (" + afterW.openForm + ")");
    await page.keyboard.press("Escape");
    const closedForm = await state();
    ok(closedForm.openForm === null, "Escape closes the command form again (nothing left over)");

    /* shortcuts stay ignored in a text input (SPEC 4.2), tray closed or not */
    await page.evaluate(() => {
      const input = document.querySelector("#dv2-search-input");
      if (input) input.focus();
    });
    const beforeTypingC = (await state()).compare.slice();
    await page.keyboard.press("c");
    const afterTypingC = await state();
    ok(afterTypingC.compare.join("|") === beforeTypingC.join("|"),
      "`C` typed into the filter input is left alone - no comparison change from typing");
    await page.evaluate(() => { const hero = document.querySelector("#dv2-hero"); if (hero) hero.focus(); });
    await dispatch({ type: "compare.cleared" });
    await dispatch({ type: "pin.toggled", symbol: SYMBOL });
    await dispatch({ type: "pin.toggled", symbol: SYMBOL });
  } catch (e) {
    ok(false, "6. the shortcut-gating probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 7. hidden-selection chip */
  section("7. HIDDEN-SELECTION CHIP (SPEC 3): DISCLOSED, SHOW SELECTED, CLEAR SELECTION, NEVER SILENT");
  try {
    await dispatch({ type: "selection.changed", symbol: OTHER });
    await dispatch({ type: "filter.changed", query: "zz-no-match", hiddenIds: [] });
    const chip = await page.evaluate(() => {
      const node = document.querySelector("#dv2-chip");
      const label = document.querySelector("#dv2-chip-label");
      const show = document.querySelector("#dv2-chip-show");
      const clear = document.querySelector("#dv2-chip-clear");
      return {
        hidden: node ? node.hidden : null,
        label: label ? String(label.textContent) : null,
        showText: show ? String(show.textContent) : null,
        clearText: clear ? String(clear.textContent) : null,
        showVisible: !!(show && show.getClientRects().length > 0),
        selected: window.DeskV2.app.store.getState().presentation.selectedSymbol
      };
    });
    ok(chip.hidden === false && /Selected: SANSERA/.test(String(chip.label)) && /hidden by/i.test(String(chip.label)),
      "a selection hidden by the display filter renders the persistent 'Selected: SYMBOL - hidden by ...' chip (" +
      JSON.stringify(chip.label) + ")");
    ok(/show selected/i.test(String(chip.showText)) && /clear selection/i.test(String(chip.clearText)) && chip.showVisible,
      "the chip offers 'show selected' and 'clear selection' as visible controls (" +
      JSON.stringify(chip.showText) + " / " + JSON.stringify(chip.clearText) + ")");
    ok(chip.selected === OTHER, "the hidden selection is NOT cleared silently (still " + chip.selected + ")");

    await page.click("#dv2-chip-show");
    const shown = await page.evaluate(() => {
      const st = window.DeskV2.app.store.getState();
      const chipNode = document.querySelector("#dv2-chip");
      return {
        selected: st.presentation.selectedSymbol,
        query: st.presentation.displayFilter.query,
        hiddenIds: st.presentation.displayFilter.hiddenIds,
        chipHidden: chipNode ? chipNode.hidden : null
      };
    });
    ok(shown.selected === OTHER && shown.query === "" && String(shown.chipHidden) === "true",
      "'show selected' un-hides the name with a display-only change (query cleared, selection kept, chip gone): " +
      JSON.stringify(shown));

    await dispatch({ type: "filter.changed", query: "", hiddenIds: [OTHER] });
    const chipAgain = await page.evaluate(() => ({
      hidden: document.querySelector("#dv2-chip").hidden,
      label: String(document.querySelector("#dv2-chip-label").textContent)
    }));
    ok(chipAgain.hidden === false && /hidden by/i.test(chipAgain.label),
      "a selection hidden through the filter's hidden ids is disclosed the same way (" + JSON.stringify(chipAgain.label) + ")");
    await dispatch({ type: "compare.toggled", symbol: SYMBOL });
    await page.click("#dv2-chip-clear");
    const cleared = await page.evaluate(() => {
      const st = window.DeskV2.app.store.getState();
      return { selected: st.presentation.selectedSymbol, compare: st.presentation.compareIds,
        chipHidden: document.querySelector("#dv2-chip").hidden };
    });
    ok(cleared.selected === null && cleared.chipHidden === true,
      "'clear selection' clears only the selection, and only when the reader asks for it");
    ok(String(cleared.compare).indexOf(SYMBOL) !== -1,
      "clearing the selection never touches the comparison set (" + cleared.compare.join("|") + ")");
    await dispatch({ type: "compare.cleared" });
  } catch (e) {
    ok(false, "7. the hidden-selection chip probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 8. reduced motion */
  section("8. REDUCED-MOTION PARITY: THE TRAY STILL APPEARS AND CLOSES, INSTANTLY (law 6)");
  try {
    const rmCtx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
    rmCtx.setDefaultTimeout(10000);
    const rmErr = [];
    const rmPage = await rmCtx.newPage();
    rmPage.on("pageerror", (e) => rmErr.push("rm page: " + e.message));
    await rmPage.goto(url, { waitUntil: "load" });
    await rmPage.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    await rmPage.evaluate(() => {
      window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: "BAFNAPH" });
      window.DeskV2.app.store.dispatch({ type: "pin.toggled", symbol: "BAFNAPH" });
    });
    await rmPage.click("#dv2-cand-tray-open");
    await rmPage.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const reduced = await rmPage.evaluate(() => {
      const panel = document.querySelector('[role="dialog"]');
      const tray = document.querySelector("[data-dv2-tray]");
      const cs = getComputedStyle(panel);
      return {
        media: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
        duration: cs.transitionDuration, state: document.querySelector("[data-desk-v2-overlay-host]").getAttribute("data-dv2-state"),
        open: window.DeskV2Overlay.isOpen(), trayVisible: !!(tray && tray.getClientRects().length > 0),
        text: tray ? String(tray.innerText) : ""
      };
    });
    ok(reduced.media === true && reduced.duration === "0s" && reduced.state === "open" && reduced.open === true &&
      reduced.trayVisible && /BAFNAPH/.test(reduced.text),
      "under reduce the tray still appears with its content, instantly (" + JSON.stringify({
        media: reduced.media, duration: reduced.duration, visible: reduced.trayVisible }) + ")");
    await rmPage.keyboard.press("Escape");
    const reducedClose = await rmPage.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      hidden: document.querySelector("[data-desk-v2-overlay-host]").hidden
    }));
    ok(reducedClose.open === false && reducedClose.hidden === true,
      "under reduce the tray disappears instantly too, with no transition to wait for");
    ok(rmErr.length === 0, "the reduced-motion pass raises zero page errors (" + rmErr.length + ")");
    await rmCtx.close();
  } catch (e) {
    ok(false, "8. the reduced-motion probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 9. P2 decisions drawer */
  section("9. P2 DECISIONS DRAWER: IN-FLOW BOX KEPT, THE SAME LIST NODE OPENS AS A DRAWER (laws 1-5, 7)");
  try {
    /* the source still carries the in-flow box verbatim (the e2e suite reads it) and the conversion
       adds exactly one way in: the visible opener */
    const candSrc = code(CANDIDATE);
    ok(/dv2-cand-records-open/.test(candSrc) && /DeskV2Overlay/.test(candSrc),
      "views/candidate.js carries the P2 conversion (the records opener is the only way into the drawer)");
    ok(/recordsBox\.appendChild\(el\(doc, "h4", "dv2-form-title", "Recorded decisions for this name \(append-only\)"\)\)/.test(candSrc) &&
      /recordList\.id = "dv2-cand-record-list"/.test(candSrc) &&
      /li\.setAttribute\("data-dv2-record", String\(record\.uid\)\)/.test(candSrc) &&
      /rawSummary\(doc, "Raw record"\)/.test(candSrc),
      "the in-flow box markup is unchanged at source level (heading, list id, data-dv2-record row, raw drill)");

    await dispatch({ type: "selection.changed", symbol: SYMBOL });
    await page.evaluate(() => { window.DeskV2.app.store.dispatch({ type: "compare.cleared" }); });
    const boxBefore = await page.evaluate(() => {
      const box = document.querySelector("#dv2-cand-records");
      const list = document.querySelector("#dv2-cand-record-list");
      const btn = document.querySelector("#dv2-cand-records-open");
      const footer = document.querySelector("#dv2-cand-decision");
      if (!box || !list || !btn) return { missing: true };
      const heads = box.querySelectorAll("h4");
      return {
        missing: false,
        inFooter: !!(footer && footer.contains(box)),
        boxVisible: box.getClientRects().length > 0,
        heading: heads.length ? String(heads[0].textContent) : null,
        listTag: list.tagName, listId: list.id,
        emptyId: (box.querySelector(".dv2-record-empty") || {}).id || null,
        rows: box.querySelectorAll("[data-dv2-record]").length,
        openerTag: btn.tagName, openerText: String(btn.textContent), openerVisible: btn.getClientRects().length > 0,
        haspopup: btn.getAttribute("aria-haspopup"), expanded: btn.getAttribute("aria-expanded"),
        openerInBox: box.contains(btn),
        open: window.DeskV2Overlay.isOpen(),
        hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
        hiddenHosts: document.querySelectorAll("[data-desk-v2-overlay-host][hidden]").length,
        visibleDialogs: Array.prototype.filter.call(document.querySelectorAll('[role="dialog"]'),
          (n) => n.getClientRects().length > 0).length
      };
    });
    ok(boxBefore.missing === false && boxBefore.inFooter === true && boxBefore.boxVisible === true &&
      boxBefore.heading === "Recorded decisions for this name (append-only)",
      "the records box stays IN FLOW in the decision footer with its declared heading (" + JSON.stringify(boxBefore.heading) + ")");
    ok(boxBefore.listTag === "OL" && boxBefore.listId === "dv2-cand-record-list" && boxBefore.emptyId === "dv2-cand-record-empty",
      "the append-only list node and its empty statement stay in the in-flow box (" +
      [boxBefore.listTag, boxBefore.listId, boxBefore.emptyId].join(" | ") + ")");
    ok(boxBefore.openerTag === "BUTTON" && boxBefore.openerVisible === true && boxBefore.openerInBox === true &&
      /decisions/i.test(boxBefore.openerText) && /open drawer \(\d+\)/i.test(boxBefore.openerText),
      "the box carries a VISIBLE 'Decisions' opener stating how many records it holds (" + JSON.stringify(boxBefore.openerText) + ")");
    ok(boxBefore.haspopup === "dialog" && boxBefore.expanded === "false",
      "the opener declares the dialog it opens and starts collapsed (aria-expanded=" + boxBefore.expanded + ")");
    ok(boxBefore.open === false && boxBefore.visibleDialogs === 0 && boxBefore.rows === 0 &&
      (boxBefore.hosts === 0 || boxBefore.hiddenHosts === boxBefore.hosts),
      "nothing opened by itself: no visible dialog and no open layer before the opener is clicked (law 2: " +
      JSON.stringify({ open: boxBefore.open, visible: boxBefore.visibleDialogs, hosts: boxBefore.hosts,
        hidden: boxBefore.hiddenHosts, rows: boxBefore.rows }) + ")");

    /* one append-only record through the store's own event: the in-flow rendering must be exactly the
       row this view has always rendered (uid/command, the reason verbatim, the raw drill) */
    const reason = "Base is coiled but no declared risk policy is wired, so I keep this name out.";
    await dispatch({ type: "decision.recorded", symbol: SYMBOL, command: "SKIP", reason: reason, surface: "test.decisions" });
    const inFlow = await page.evaluate(() => {
      const box = document.querySelector("#dv2-cand-records");
      const list = document.querySelector("#dv2-cand-record-list");
      const rows = Array.prototype.map.call(list.querySelectorAll("[data-dv2-record]"), (li) => {
        const codeNode = li.querySelector("details.dv2-raw code");
        let keys = null;
        if (codeNode) { try { keys = Object.keys(JSON.parse(codeNode.textContent)).sort().join(","); } catch (e) { keys = "unparsable"; } }
        return {
          uid: li.getAttribute("data-dv2-record"), command: li.getAttribute("data-dv2-record-command"),
          index: (li.querySelector(".dv2-record-index") || {}).textContent || null,
          commandText: (li.querySelector(".dv2-record-command") || {}).textContent || null,
          uidText: (li.querySelector(".dv2-record-uid") || {}).textContent || null,
          bodies: Array.prototype.map.call(li.querySelectorAll(".dv2-record-body"), (p) => String(p.textContent)),
          rawSummary: (li.querySelector("details.dv2-raw > summary") || {}).textContent || null,
          rawKeys: keys,
          rawOpen: (li.querySelector("details.dv2-raw") || {}).open === true
        };
      });
      const empty = box.querySelector("#dv2-cand-record-empty");
      return { count: rows.length, rows: rows, listInBox: !!box.querySelector("#dv2-cand-record-list"),
        emptyHidden: empty ? empty.hidden : null };
    });
    const lastRow = inFlow.rows.length ? inFlow.rows[inFlow.rows.length - 1] : null;
    ok(inFlow.count === 1 && inFlow.listInBox === true && lastRow !== null && lastRow.command === "SKIP" &&
      /^v2-d\d+$/.test(String(lastRow.uid)),
      "the in-flow box renders the append-only row in place (uid/command verbatim): " +
      JSON.stringify(inFlow.rows.map((r) => r.uid + ":" + r.command).join(", ")));
    ok(lastRow !== null && lastRow.bodies.some((b) => b.indexOf("reason: " + reason) === 0) && inFlow.emptyHidden === true,
      "the row carries the reason verbatim and the empty statement steps aside (" +
      JSON.stringify(lastRow ? lastRow.bodies.join(" / ").slice(0, 70) : "") + ")");
    ok(lastRow !== null && /raw record/i.test(String(lastRow.rawSummary)) && lastRow.rawOpen === false &&
      /uid/.test(String(lastRow.rawKeys)) && /command/.test(String(lastRow.rawKeys)) && /reason/.test(String(lastRow.rawKeys)),
      "every row keeps its raw drill (closed by default) with the record's own fields behind it (" +
      JSON.stringify(lastRow ? lastRow.rawKeys : null) + ")");

    /* the same node has to travel: mark it, open, close, reopen */
    const mark = await page.evaluate(() => {
      const list = document.querySelector("#dv2-cand-record-list");
      if (!list) return false;
      list.__dv2RecordsNode = "kept-across-close";
      return true;
    });
    ok(mark === true, "the in-flow list node can be marked before the drawer cycle (same-node check)");

    await page.click("#dv2-cand-records-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const drawer = await page.evaluate(() => {
      const dialog = document.querySelector('[role="dialog"]');
      const list = document.querySelector("#dv2-cand-record-list");
      const box = document.querySelector("#dv2-cand-records");
      const active = document.activeElement;
      const backdrop = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      const labelId = dialog.getAttribute("aria-labelledby");
      const labelNode = labelId ? document.getElementById(labelId) : null;
      const close = dialog.querySelector(".dv2-overlay-close");
      const closeBox = close ? close.getBoundingClientRect() : null;
      return {
        open: window.DeskV2Overlay.isOpen(),
        visibleDialogs: Array.prototype.filter.call(document.querySelectorAll('[role="dialog"]'), (n) => n.getClientRects().length > 0).length,
        title: (dialog.querySelector(".dv2-overlay-title") || {}).textContent || null,
        labelText: labelNode ? String(labelNode.textContent).trim() : null,
        modal: dialog.getAttribute("aria-modal"),
        listInPanel: !!(list && dialog.contains(list)),
        listInBox: !!(list && box && box.contains(list)),
        sameNode: list ? list.__dv2RecordsNode : null,
        listText: list ? String(list.innerText) : "",
        boxOpenerInBox: box ? box.contains(document.querySelector("#dv2-cand-records-open")) : null,
        focusInside: !!(active && dialog.contains(active)),
        activeLabel: active ? (active.id || String(active.className)) : null,
        backdropOpacity: backdrop ? getComputedStyle(backdrop).opacity : null,
        panelOpacity: getComputedStyle(dialog).opacity,
        expanded: document.querySelector("#dv2-cand-records-open").getAttribute("aria-expanded"),
        closeBox: closeBox ? { w: Math.round(closeBox.width), h: Math.round(closeBox.height) } : null
      };
    });
    ok(drawer.open === true && drawer.visibleDialogs === 1 && drawer.listInPanel === true && drawer.listInBox === false,
      "the opener hands the SAME list node to the fabric: exactly ONE drawer, the list now inside its panel (" +
      JSON.stringify({ open: drawer.open, visible: drawer.visibleDialogs, inPanel: drawer.listInPanel }) + ")");
    ok(drawer.title === "Decisions" && drawer.labelText === "Decisions" && drawer.modal === "true",
      "the drawer is a modal dialog labelled by its visible title (" + JSON.stringify(drawer.title) + ")");
    ok(drawer.sameNode === "kept-across-close" && /reason: /.test(drawer.listText) && /v2-d\d+/.test(drawer.listText),
      "the marked node travelled into the panel with its records intact (mark " + JSON.stringify(drawer.sameNode) + ")");
    ok(drawer.focusInside === true, "law 4: focus moved into the panel on open (" + JSON.stringify(drawer.activeLabel) + ")");
    ok(drawer.closeBox !== null && drawer.closeBox.w >= TARGET_MIN && drawer.closeBox.h >= TARGET_MIN,
      "law 5: the Close control is a >= " + TARGET_MIN + "px target (" + JSON.stringify(drawer.closeBox) + ")");
    ok(drawer.expanded === "true" && drawer.boxOpenerInBox === true,
      "the opener reports its open state and stays the in-flow control (aria-expanded=" + drawer.expanded + ")");

    /* the open state itself: scrim + panel, once the transition has run (law 6/F20) */
    let scrimSettled = true;
    try {
      await page.waitForFunction(() => {
        const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
        return b && getComputedStyle(b).opacity === "0.44";
      }, null, { timeout: 5000 });
    } catch (e) { scrimSettled = false; }
    const scrim = await page.evaluate(() => ({
      backdrop: getComputedStyle(document.querySelector('[data-desk-v2-overlay="backdrop"]')).opacity,
      panel: getComputedStyle(document.querySelector(".dv2-overlay-panel")).opacity,
      state: document.querySelector("[data-desk-v2-overlay-host]").getAttribute("data-dv2-state")
    }));
    ok(scrimSettled === true && scrim.backdrop === "0.44" && scrim.panel === "1" && scrim.state === "open",
      "the open state is fully applied: the scrim at its declared 0.44 and the panel at opacity 1 (" + JSON.stringify(scrim) + ")");

    /* re-render from the store WHILE the drawer is open (subscribe), and the gate on the shortcuts */
    await dispatch({ type: "decision.recorded", symbol: SYMBOL, command: "WATCH", surface: "test.decisions.open" });
    const live = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      rows: document.querySelectorAll("#dv2-cand-record-list [data-dv2-record]").length,
      text: String(document.querySelector("#dv2-cand-record-list").innerText)
    }));
    ok(live.open === true && live.rows === 2 && /WATCH/.test(live.text),
      "a record written while the drawer is open appears in it without a reopen (" + live.rows + " rows, live)");
    for (const key of ["w", "a", "s"]) { await page.keyboard.press(key); }
    const behind = await page.evaluate(() => ({
      openForm: window.DeskV2.views.candidate.handle.openForm(),
      forms: ["WATCH", "ACT", "SKIP"].filter((f) => !document.querySelector('#dv2-candidate [data-dv2-form="' + f + '"]').hidden),
      drawerOpen: window.DeskV2Overlay.isOpen()
    }));
    ok(behind.openForm === null && behind.forms.length === 0 && behind.drawerOpen === true,
      "W/A/S pressed while the drawer is open open NO command form behind it (" + JSON.stringify(behind) + ")");
    const compareBehind = (await state()).compare.slice();
    await page.evaluate(() => {
      const target = document.querySelector("[data-dv2-tile-select]") || document.querySelector("#dv2-hero");
      if (target) target.dispatchEvent(new KeyboardEvent("keydown", { key: "c", bubbles: true, cancelable: true }));
    });
    const afterBehindC = (await state()).compare.slice();
    ok(afterBehindC.join("|") === compareBehind.join("|"),
      "the shell's `C` binding is gated while the drawer is open too (compare " + afterBehindC.join("|") + ")");

    /* Close control: the same node goes home, records intact, focus back on the opener */
    await page.click(".dv2-overlay-close");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const afterClose = await page.evaluate(() => {
      const box = document.querySelector("#dv2-cand-records");
      const list = document.querySelector("#dv2-cand-record-list");
      return {
        open: window.DeskV2Overlay.isOpen(),
        listHome: !!(list && box && box.contains(list)),
        sameNode: list ? list.__dv2RecordsNode : null,
        rows: box ? box.querySelectorAll("[data-dv2-record]").length : 0,
        active: document.activeElement ? document.activeElement.id : null,
        reason: window.DeskV2.views.candidate.handle.recordsCloseReason(),
        expanded: document.querySelector("#dv2-cand-records-open").getAttribute("aria-expanded")
      };
    });
    ok(afterClose.open === false && afterClose.listHome === true && afterClose.sameNode === "kept-across-close" && afterClose.rows === 2,
      "the Close control closes the drawer and the SAME list node returns to the in-flow box with its records (" +
      JSON.stringify(afterClose.rows) + " rows, mark " + JSON.stringify(afterClose.sameNode) + ")");
    ok(afterClose.active === "dv2-cand-records-open" && afterClose.expanded === "false",
      "law 4: focus returns to the drawer's opener and it reports the closed state (" + JSON.stringify(afterClose.active) + ")");
    ok(afterClose.reason === "close-control", "the view heard the fabric's own reason (" + JSON.stringify(afterClose.reason) + ")");

    /* Escape */
    await page.click("#dv2-cand-records-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    await page.keyboard.press("Escape");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const afterEscape = await page.evaluate(() => {
      const list = document.querySelector("#dv2-cand-record-list");
      const box = document.querySelector("#dv2-cand-records");
      return { open: window.DeskV2Overlay.isOpen(), listHome: !!(list && box && box.contains(list)),
        active: document.activeElement ? document.activeElement.id : null,
        reason: window.DeskV2.views.candidate.handle.recordsCloseReason() };
    });
    ok(afterEscape.open === false && afterEscape.reason === "escape" && afterEscape.listHome === true &&
      afterEscape.active === "dv2-cand-records-open",
      "Escape closes the drawer, reports the escape reason, returns the record node and the focus (" +
      JSON.stringify(afterEscape) + ")");

    /* backdrop */
    await page.click("#dv2-cand-records-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const backdropBox = await page.evaluate(() => {
      const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      const r = b.getBoundingClientRect();
      return { x: Math.round(r.left + 4), y: Math.round(r.bottom - 4) };
    });
    await page.mouse.click(backdropBox.x, backdropBox.y);
    const afterBackdrop = await page.evaluate(() => {
      const list = document.querySelector("#dv2-cand-record-list");
      const box = document.querySelector("#dv2-cand-records");
      return { open: window.DeskV2Overlay.isOpen(), listHome: !!(list && box && box.contains(list)),
        reason: window.DeskV2.views.candidate.handle.recordsCloseReason() };
    });
    ok(afterBackdrop.open === false && afterBackdrop.reason === "backdrop" && afterBackdrop.listHome === true,
      "a backdrop click closes the drawer, reports the backdrop reason and returns the node (" +
      JSON.stringify(afterBackdrop) + ")");

    /* the empty case: a declared cohort name with no record of its own states the absence plainly,
       and the drawer still never opens by itself when records change */
    await dispatch({ type: "selection.changed", symbol: OTHER });
    const neverAuto = await page.evaluate(() => ({ open: window.DeskV2Overlay.isOpen() }));
    await dispatch({ type: "decision.recorded", symbol: SYMBOL, command: "WATCH", surface: "test.decisions.closed" });
    const neverAuto2 = await page.evaluate(() => ({
      open: window.DeskV2Overlay.isOpen(),
      rows: document.querySelectorAll("#dv2-cand-records [data-dv2-record]").length,
      openerText: String(document.querySelector("#dv2-cand-records-open").textContent)
    }));
    ok(neverAuto.open === false && neverAuto2.open === false && neverAuto2.rows === 0,
      "recording a decision for another name never opens the drawer (law 2: " + JSON.stringify(neverAuto2) + ")");
    ok(/open drawer \(0\)/.test(neverAuto2.openerText),
      "the opener states the count for the selected name (empty for " + OTHER + "): " + JSON.stringify(neverAuto2.openerText));
    await page.click("#dv2-cand-records-open");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const emptyDrawer = await page.evaluate(() => {
      const dialog = document.querySelector('[role="dialog"]');
      const list = document.querySelector("#dv2-cand-record-list");
      return { open: window.DeskV2Overlay.isOpen(), title: (dialog.querySelector(".dv2-overlay-title") || {}).textContent || null,
        rows: list ? list.querySelectorAll("[data-dv2-record]").length : null,
        text: String(dialog.innerText), inPanel: !!(list && dialog.contains(list)) };
    });
    ok(emptyDrawer.inPanel === true && emptyDrawer.rows === 0 && /no decision is recorded yet/i.test(emptyDrawer.text) &&
      /recording nothing is a valid outcome too/i.test(emptyDrawer.text),
      "the empty drawer states the absence plainly instead of showing a blank slip (" +
      JSON.stringify((/no decision is recorded yet[^.]*/i.exec(emptyDrawer.text) || [""])[0]) + ")");
    await page.keyboard.press("Escape");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const restored = await page.evaluate(() => {
      const list = document.querySelector("#dv2-cand-record-list");
      const box = document.querySelector("#dv2-cand-records");
      return { open: window.DeskV2Overlay.isOpen(), listHome: !!(list && box && box.contains(list)),
        localRows: box ? box.querySelectorAll("[data-dv2-record]").length : null,
        emptyHidden: (document.querySelector("#dv2-cand-record-empty") || {}).hidden };
    });
    ok(restored.open === false && restored.listHome === true && restored.localRows === 0 && restored.emptyHidden === false,
      "the closed box renders the selected name's own (empty) record set again (" + JSON.stringify(restored) + ")");
    await dispatch({ type: "selection.changed", symbol: SYMBOL });
    const backHome = await page.evaluate(() => ({
      rows: document.querySelectorAll("#dv2-cand-records [data-dv2-record]").length,
      openerText: String(document.querySelector("#dv2-cand-records-open").textContent)
    }));
    ok(backHome.rows === 3 && /open drawer \(3\)/.test(backHome.openerText),
      "back on the recorded name the box renders all 3 rows and the opener counts them (" + JSON.stringify(backHome) + ")");
  } catch (e) {
    ok(false, "9. the decisions-drawer probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 10. F20: no rAF at all */
  section("10. F20: THE OPEN STATE APPLIES EVEN WHEN requestAnimationFrame NEVER FIRES (bounded fallback)");
  try {
    const nrCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    nrCtx.setDefaultTimeout(10000);
    const nrErr = [];
    const nrPage = await nrCtx.newPage();
    nrPage.on("pageerror", (e) => nrErr.push("no-rAF page: " + e.message));
    /* the page's frame hook is replaced BEFORE any bundle code runs: it counts calls and never calls
       back. Every wait below is driven from THIS process (page.evaluate + a Node-side sleep), because
       Playwright's own in-page polling needs the same frame hook the page no longer has. */
    await nrPage.addInitScript(() => {
      window.__dv2RafCalls = 0;
      window.cancelAnimationFrame = function () { return undefined; };
      window.requestAnimationFrame = function () { window.__dv2RafCalls += 1; return 0; };
    });
    const nrWait = async (fn, ms) => {
      const deadline = Date.now() + ms;
      for (;;) {
        const value = await nrPage.evaluate(fn);
        if (value) return { value: value, elapsed: Date.now() - (deadline - ms) };
        if (Date.now() > deadline) return { value: null, elapsed: ms };
        await new Promise((r) => setTimeout(r, 20));
      }
    };
    await nrPage.goto(url, { waitUntil: "load" });
    const nrReady = await nrWait(() => (document.body && document.body.getAttribute("data-desk-v2-ready") === "true" ? true : null), 8000);
    ok(nrReady.value === true, "the bundle boots with requestAnimationFrame replaced by a no-op hook");
    await nrPage.evaluate(() => { window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: "BAFNAPH" }); });

    /* the P1 tray first: an already-shipped surface must reach the open state on the bounded fallback */
    const trayAt = Date.now();
    await nrPage.evaluate(() => { document.querySelector("#dv2-cand-tray-open").click(); });
    const trayFlipped = await nrWait(() => {
      const host = document.querySelector("[data-desk-v2-overlay-host]");
      return host && host.getAttribute("data-dv2-state") === "open" ? true : null;
    }, 200);
    const trayMs = Date.now() - trayAt;
    const trayState = await nrPage.evaluate(() => {
      const host = document.querySelector("[data-desk-v2-overlay-host]");
      const backdrop = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      return { state: host ? host.getAttribute("data-dv2-state") : null, open: window.DeskV2Overlay.isOpen(),
        backdrop: backdrop ? getComputedStyle(backdrop).opacity : null, rafCalls: window.__dv2RafCalls };
    });
    const trayScrim = await nrWait(() => {
      const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      return b && getComputedStyle(b).opacity === "0.44" ? true : null;
    }, 1200);
    const trayScrimNow = await nrPage.evaluate(() => getComputedStyle(document.querySelector('[data-desk-v2-overlay="backdrop"]')).opacity);
    ok(trayFlipped.value === true && trayMs <= 200 && trayState.open === true && trayState.state === "open",
      "F20: with rAF stubbed the tray still reaches [data-dv2-state=open] inside ~200ms (" + trayMs + "ms)");
    ok(trayScrim.value === true && trayScrimNow === "0.44",
      "F20: the backdrop opacity is applied with no frame ever running (settled opacity " + trayScrimNow +
      ", state read at the flip: " + trayState.backdrop + ")");
    ok(trayState.rafCalls > 0,
      "the frame path was attempted before the fallback (rAF call count " + trayState.rafCalls + "), so the timer is what flipped the state");

    /* and the P2 drawer on the same stubbed page, including its empty state */
    await nrPage.evaluate(() => { const c = document.querySelector(".dv2-overlay-close"); if (c) c.click(); });
    await nrWait(() => {
      const host = document.querySelector("[data-desk-v2-overlay-host]");
      return host && host.hidden === true ? true : null;
    }, 2000);
    const drawerAt = Date.now();
    await nrPage.evaluate(() => { document.querySelector("#dv2-cand-records-open").click(); });
    const drawerFlipped = await nrWait(() => {
      const host = document.querySelector("[data-desk-v2-overlay-host]");
      return host && host.getAttribute("data-dv2-state") === "open" ? true : null;
    }, 200);
    const drawerMs = Date.now() - drawerAt;
    const nrDrawer = await nrPage.evaluate(() => {
      const dialog = document.querySelector('[role="dialog"]');
      const list = document.querySelector("#dv2-cand-record-list");
      const backdrop = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      return { open: window.DeskV2Overlay.isOpen(),
        state: document.querySelector("[data-desk-v2-overlay-host]").getAttribute("data-dv2-state"),
        title: (dialog.querySelector(".dv2-overlay-title") || {}).textContent || null,
        inPanel: !!(list && dialog.contains(list)),
        text: String(dialog.innerText),
        backdrop: getComputedStyle(backdrop).opacity,
        rafCalls: window.__dv2RafCalls };
    });
    const drawerScrim = await nrWait(() => {
      const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      return b && getComputedStyle(b).opacity === "0.44" ? true : null;
    }, 1200);
    ok(drawerFlipped.value === true && drawerMs <= 200 && nrDrawer.open === true && nrDrawer.state === "open",
      "F20: the P2 drawer reaches the open state on the same bounded fallback too (" + drawerMs + "ms)");
    ok(drawerScrim.value === true && nrDrawer.title === "Decisions" && nrDrawer.inPanel === true &&
      /no decision is recorded yet/i.test(nrDrawer.text),
      "F20: the drawer's scrim, title and empty state are all correct with no frame running (" +
      JSON.stringify({ backdrop: nrDrawer.backdrop, title: nrDrawer.title }) + ")");
    ok(nrErr.length === 0, "the no-rAF pass raises zero page errors (" + nrErr.length + ")");
    await nrCtx.close();
  } catch (e) {
    ok(false, "10. the no-rAF probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 11. hygiene */
  section("11. PAGE HYGIENE: ZERO PAGE ERRORS, ZERO NETWORK, NO ROUTE CHANGE");
  ok(netAll.length === 0, "zero non-file network requests across the whole suite (" +
    (netAll.slice(0, 2).join(", ") || "0 requests") + ")");
  ok(errAll.length === 0, "zero page errors across the whole suite (" + errAll.length + (errAll.length ? ": " + errAll[0] : "") + ")");
  ok(page.url() === hrefBefore, "every open/close cycle stayed in the same screen - no route or fragment change (" + page.url() + ")");

  await ctx.close();
  await browser.close();

  section("SUMMARY");
  console.log("test_selection_fabric: " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
