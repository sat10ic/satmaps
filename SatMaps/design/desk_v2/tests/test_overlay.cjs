"use strict";
/**
 * test_overlay.cjs - Desk v2 overlay ("pop-up") fabric (design/DESIGN_OVERLAYS_20260921.md: THE LAW,
 * all ten rules, plus the open/close API contract). Build-graph slice: the primitive is standalone
 * (no boot wiring yet), so this suite exercises the real files against a scratch fixture page under
 * %LOCALAPPDATA%\Temp that links design/desk_v2/desk_v2.css + styles/overlay.css + views/overlay.js
 * by absolute file:// paths. Nothing is imported from the built bundle and no other file is touched.
 *
 * Must FAIL when:
 *   1. views/overlay.js or styles/overlay.css is missing, references a legacy presentation token,
 *      performs arithmetic inside views/, or ships a css rule that is not scoped under `.desk-v2`;
 *   2. the module does something at load time: any overlay DOM, any open, any global listener
 *      (law 2: opening is ALWAYS a deliberate action - never auto-open, never re-open by itself);
 *   3. open/close does not work as the contract declares: open({title, body, labelledBy?, modal,
 *      onOpen, onClose}), close(reason), isOpen(), Close control + Escape + backdrop click as the
 *      three close paths, opening while open REPLACES (one overlay at a time, never a stack);
 *   4. focus discipline breaks: focus does not move to the first meaningful control on open, Tab /
 *      Shift-Tab is not trapped inside the panel, or focus does not return to the invoking element
 *      (the element that was active when open() was called);
 *   5. aria is wrong: role=dialog, aria-modal=true on a modal overlay, aria-labelledby the VISIBLE
 *      title, or the Close control is not a plain-text "Close" of at least 44x44px;
 *   6. motion breaks the panel budget: open/close transitions beyond 180ms, or
 *      prefers-reduced-motion: reduce does not remove them entirely (content must still appear);
 *   7. the pixel-paperwork styling is wrong: not the raised-paper panel background, not a 4px
 *      border, not an offset shadow, not radius 0, or body copy below the 16px floor;
 *   8. law 9 breaks: a modal overlay does not freeze background scroll (documentElement overflow
 *      hidden) and restore it EXACTLY on close, tall content does not scroll inside the panel, or
 *      the layer does not sit above the sticky chrome;
 *   9. law 3 breaks: an open/close cycle loses state (the caller's body node is rewritten or its
 *      values dropped), or the overlay decides/ranks/sizes/acts instead of displaying;
 *  10. the page is not clean: a page error, a non-file network request, or a route change.
 *
 *   node design/desk_v2/tests/test_overlay.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom), resolved from ../unidesk_terminal/node_modules.
 */
const path = require("path");
const fs = require("fs");
const os = require("os");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const VIEW = path.join(V2, "views", "overlay.js");
const CSS = path.join(V2, "styles", "overlay.css");
const DESK_CSS = path.join(V2, "desk_v2.css");
const TMP_DIR = path.join(process.env.LOCALAPPDATA || os.tmpdir(), "dv2_overlay_fixture");
const FIXTURE = path.join(TMP_DIR, "overlay_fixture.html");

/* the v2 boundary (test_v2_structure.cjs section 2) - the overlay slice must not smuggle one in */
const LEGACY_TOKENS = ["rts_game", "rts_app", "rts_tokens", "rts_atlas", "rts_guru", "rts_intraday",
  "modules/desk_", "desk_chrome", "desk_analytics", "desk_tiers", "desk_contracts", "desk_p0",
  "desk_gameplay", "desk_events", "desk_guru", "desk_intraday", "window.__RTS_STATE"];

const PANEL_MS_MAX = 180;          /* law 6: the panel motion budget */
const TARGET_MIN = 44;             /* law 5: the close control */
const BODY_FLOOR = 16;             /* law 8: the body type floor */
const CLOSE_LABEL = "Close";       /* law 5: a plain-text label */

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
function fileUrl(p) { return "file:///" + p.split(path.sep).join("/"); }

/* ---------------------------------------------------------------- the scratch fixture page */
function fixtureHtml() {
  return [
    "<!doctype html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    "<title>Desk v2 overlay fabric fixture (scratch page written by tests/test_overlay.cjs)</title>",
    '<link rel="stylesheet" href="' + fileUrl(DESK_CSS) + '">',
    '<link rel="stylesheet" href="' + fileUrl(CSS) + '">',
    "</head>",
    '<body class="desk-v2">',
    '<header class="dv2-shell" id="fx-shell">',
    '  <div class="dv2-shell-row" id="fx-shell-row">',
    '    <span class="dv2-wordmark">SatMaps</span><span class="dv2-brand-sub">EOD desk</span>',
    "  </div>",
    "</header>",
    '<main id="dv2-root" class="dv2-root">',
    '  <section id="dv2-main" class="dv2-main" tabindex="-1">',
    '    <button id="fx-invoker" type="button" class="dv2-next-action">Open the pin tray</button>',
    '    <button id="fx-invoker-two" type="button" class="dv2-chip-action">Open the compare tray</button>',
    '    <h2 id="fx-heading" class="dv2-panel-title">Pinned names</h2>',
    '    <p id="fx-plain" class="dv2-panel-body">Reading copy that never opens anything by itself.</p>',
    '    <p id="fx-log" class="dv2-toolbar-note">No overlay has been opened.</p>',
    "  </section>",
    "</main>",
    '<script src="' + fileUrl(VIEW) + '"></script>',
    "<script>",
    "  /* fixture harness: the suite's own scaffolding, never product code. It records the onOpen/",
    "     onClose reasons the fabric reports and builds the body nodes the suite hands in. */",
    "  window.__calls = { open: [], close: [] };",
    "  window.__fx = {",
    "    bodyControls: function () {",
    '      var wrap = document.createElement("div");',
    '      wrap.setAttribute("data-desk-v2-fixture", "controls");',
    '      var input = document.createElement("input");',
    '      input.type = "text"; input.id = "fx-input";',
    '      input.setAttribute("aria-label", "Pinned name filter");',
    "      wrap.appendChild(input);",
    '      var select = document.createElement("select");',
    '      select.id = "fx-select"; select.setAttribute("aria-label", "Comparison slot");',
    '      ["Slot A", "Slot B"].forEach(function (label) {',
    '        var opt = document.createElement("option"); opt.textContent = label; select.appendChild(opt);',
    "      });",
    "      wrap.appendChild(select);",
    '      var btn = document.createElement("button");',
    '      btn.type = "button"; btn.id = "fx-body-btn"; btn.textContent = "Clear the slot";',
    "      wrap.appendChild(btn);",
    '      var para = document.createElement("p");',
    '      para.id = "fx-body-note"; para.className = "dv2-panel-body";',
    '      para.textContent = "Two comparison slots and one pinned name; closing the tray keeps the selection.";',
    "      wrap.appendChild(para);",
    "      return wrap;",
    "    },",
    "    bodyPlain: function () {",
    '      var wrap = document.createElement("div");',
    '      wrap.setAttribute("data-desk-v2-fixture", "plain");',
    '      var para = document.createElement("p");',
    '      para.id = "fx-plain-body"; para.className = "dv2-panel-body";',
    '      para.textContent = "This surface only shows declared information; it decides nothing.";',
    "      wrap.appendChild(para);",
    "      return wrap;",
    "    },",
    "    bodyTall: function () {",
    '      var wrap = document.createElement("div");',
    '      wrap.setAttribute("data-desk-v2-fixture", "tall");',
    "      for (var i = 0; i < 60; i++) {",
    '        var line = document.createElement("p");',
    '        line.className = "dv2-panel-body";',
    '        line.textContent = "Declared evidence line " + i + ": the tray holds what the desk declared, in the order the desk declared it.";',
    "        wrap.appendChild(line);",
    "      }",
    "      return wrap;",
    "    },",
    "    open: function (bodyNode, title, extra) {",
    "      var opts = extra || {};",
    "      opts.title = title;",
    "      opts.body = bodyNode;",
    "      opts.onOpen = function (reason) { window.__calls.open.push(reason); };",
    "      opts.onClose = function (reason) { window.__calls.close.push(reason); };",
    "      if (window.DeskV2Overlay && typeof window.DeskV2Overlay.open === 'function') window.DeskV2Overlay.open(opts);",
    "      else window.__missing = true;",
    "    },",
    "    close: function (reason) {",
    "      if (window.DeskV2Overlay && typeof window.DeskV2Overlay.close === 'function') window.DeskV2Overlay.close(reason);",
    "      else window.__missing = true;",
    "    },",
    "    isOpen: function () {",
    "      return window.DeskV2Overlay && typeof window.DeskV2Overlay.isOpen === 'function' ? window.DeskV2Overlay.isOpen() : false;",
    "    },",
    "    visibleDialogs: function () {",
    "      return Array.prototype.filter.call(document.querySelectorAll('[role=\"dialog\"]'), function (n) {",
    "        return n.getClientRects().length > 0;",
    "      }).length;",
    "    },",
    "    state: function () {",
    "      var dialog = document.querySelector('[role=\"dialog\"]');",
    "      return {",
    "        open: window.__fx.isOpen(),",
    "        dialogs: document.querySelectorAll('[role=\"dialog\"]').length,",
    "        visibleDialogs: window.__fx.visibleDialogs(),",
    "        hosts: document.querySelectorAll('[data-desk-v2-overlay-host]').length,",
    "        title: dialog ? (dialog.querySelector('.dv2-overlay-title') || {}).textContent : null,",
    "        labelled: dialog ? dialog.getAttribute('aria-labelledby') : null,",
    "        modal: dialog ? dialog.getAttribute('aria-modal') : null,",
    "        hostHidden: (function () {",
    "          var host = document.querySelector('[data-desk-v2-overlay-host]');",
    "          return host ? host.hidden : null;",
    "        })()",
    "      };",
    "    }",
    "  };",
    "</script>",
    "</body>",
    "</html>",
    ""
  ].join("\n");
}

function writeFixture() {
  fs.mkdirSync(TMP_DIR, { recursive: true });
  fs.writeFileSync(FIXTURE, fixtureHtml(), "utf8");
  return fileUrl(FIXTURE);
}

async function main() {
  console.log("=== DESK v2 OVERLAY FABRIC: the 10 laws + the open/close API contract ===");

  /* ---------------------------------------------------------------- 0. sources + conventions */
  section("0. OVERLAY SLICE SOURCES, BOUNDARY AND STYLESHEET CONVENTIONS");
  const viewText = read(VIEW);
  const cssText = read(CSS);
  ok(viewText !== null, "views/overlay.js exists (design/desk_v2/views/overlay.js)");
  ok(cssText !== null, "styles/overlay.css exists (design/desk_v2/styles/overlay.css)");
  const viewCode = code(VIEW);
  const legacyHits = LEGACY_TOKENS.filter((t) =>
    String(viewText || "").indexOf(t) !== -1 || String(cssText || "").indexOf(t) !== -1);
  ok(legacyHits.length === 0, "no overlay source references a legacy presentation token (" +
    (legacyHits.join(", ") || "clean of " + LEGACY_TOKENS.length + " tokens)"));
  const arithmetic = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => viewCode.indexOf(t) !== -1);
  ok(viewText !== null && arithmetic.length === 0,
    "the overlay view performs no arithmetic/parse helper - it places nodes, never derives (" +
    (arithmetic.join(",") || "clean") + ")");
  const banned = ["pnl", "reward", "score", "streak"].filter((f) =>
    new RegExp("(^|[\\{\\s,'\".])" + f + "\\s*:", "i").test(viewCode));
  ok(banned.length === 0, "the fabric declares no reward/score/streak/P&L field (" +
    (banned.join(",") || "clean of 4 field names)"));

  const cssRaw = String(cssText || "").replace(/\/\*[\s\S]*?\*\//g, "");
  const bodyLiterals = [];
  const bodyRe = /\{([^{}]*)\}/g;
  let bodyMatch;
  while ((bodyMatch = bodyRe.exec(cssRaw)) !== null) {
    const body = bodyMatch[1];
    const hex = body.match(/#[0-9a-fA-F]{3,8}\b/g) || [];
    const px = body.match(/(?:^|[\s:(])\d+(?:\.\d+)?px/g) || [];
    if (hex.length || px.length) bodyLiterals.push((hex.concat(px)).join(","));
  }
  ok(cssRaw.length > 0 && bodyLiterals.length === 0,
    "overlay.css declares no raw px literal and no raw hex colour in any rule body - tokens only (" +
    (bodyLiterals.slice(0, 3).join(" | ") || "clean)"));
  ok(/\/\* BLOCK: overlay \*\//.test(String(cssText || "")) && /\/\* END BLOCK: overlay \*\//.test(String(cssText || "")),
    "overlay.css declares its named '/* BLOCK: overlay */ ... /* END BLOCK: overlay */' region");
  ok(String(cssText || "").indexOf(":root") === -1 && String(cssText || "").indexOf("@import") === -1,
    "overlay.css declares no ':root' token block and pulls in no stylesheet (@import)");
  const scoped = (cssRaw.match(/(^|})\s*([^{}@]+)\{/g) || [])
    .map((m) => m.replace(/^[}\s]*/, "").replace(/\{$/, "").trim())
    .filter((sel) => sel.length > 0 && sel.charAt(0) !== "@");
  ok(scoped.length > 0 && scoped.every((sel) => sel.split(",").every((one) => one.indexOf(".desk-v2") !== -1)),
    "every overlay css rule is scoped under .desk-v2 (" + scoped.length + " rules)");
  const fonts = (String(cssText || "").match(/font-size:\s*([^;}]+)/g) || []);
  const small = fonts.filter((decl) => {
    const m = /(\d+(?:\.\d+)?)px/.exec(decl);
    return m && parseFloat(m[1]) < BODY_FLOOR;
  });
  ok(fonts.length > 0 && small.length === 0,
    "no type size below the 16px floor exists in overlay.css (" + (small.join(" | ") || fonts.length + " size declarations >= 16px)"));

  /* ---------------------------------------------------------------- 1. fixture + module load */
  section("1. SCRATCH FIXTURE PAGE + MODULE LOAD (law 2: nothing at load, never auto-open)");
  const url = writeFixture();
  ok(fs.existsSync(FIXTURE), "the suite wrote its scratch fixture page under LOCALAPPDATA/Temp (" + FIXTURE + ")");
  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright chromium is available for the headless overlay run");
  if (!chromium) {
    console.log("\n--- SUMMARY ---");
    console.log("test_overlay: " + pass + " PASSED, " + fail + " FAILED");
    if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
    return 1;
  }

  const browser = await chromium.launch({ headless: true });
  const netAll = [], errAll = [];
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  ctx.setDefaultTimeout(10000);
  const page = await ctx.newPage();
  page.on("request", (rq) => { if (!rq.url().startsWith("file://")) netAll.push(rq.url()); });
  page.on("pageerror", (e) => errAll.push("page: " + e.message));
  await page.goto(url, { waitUntil: "load" });

  const loaded = await page.evaluate(() => ({
    global: typeof window.DeskV2Overlay,
    api: window.DeskV2Overlay ? Object.keys(window.DeskV2Overlay).sort().join(",") : null,
    hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
    dialogs: document.querySelectorAll('[role="dialog"]').length,
    deskCss: (function () {
      const probe = document.querySelector(".dv2-shell-row");
      return probe ? getComputedStyle(probe).backgroundColor : null;
    })(),
    href: window.location.href
  }));
  ok(loaded.global === "object", "loading the module exposes window.DeskV2Overlay (got " + loaded.global + ")");
  ok(loaded.api === "close,isOpen,open",
    "the global carries exactly the contract surface: open / close / isOpen (" + loaded.api + ")");
  ok(loaded.hosts === 0 && loaded.dialogs === 0,
    "module load alone opens nothing: no overlay host and no dialog is in the page (" + loaded.hosts +
    " host(s), " + loaded.dialogs + " dialog(s))");
  ok(loaded.deskCss === "rgb(255, 255, 255)",
    "the fixture loads the real desk stylesheet (the shell row resolves the raised-paper token: " + loaded.deskCss + ")");

  /* law 2: the loaded module never reacts on its own - Escape and Tab do nothing while closed */
  try {
    await page.evaluate(() => { const b = document.getElementById("fx-invoker"); if (b) b.focus(); });
    await page.keyboard.press("Escape");
    await page.keyboard.press("Tab");
    const idle = await page.evaluate(() => ({
      dialogs: document.querySelectorAll('[role="dialog"]').length,
      hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
      open: window.__fx.isOpen(),
      active: document.activeElement ? document.activeElement.id : null
    }));
    ok(idle.dialogs === 0 && idle.hosts === 0 && idle.open === false,
      "with nothing open, Escape and Tab open nothing and isOpen() stays false (" + JSON.stringify(idle) + ")");
  } catch (e) {
    ok(false, "1. the never-auto-open probe crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 2. the open/close cycle */
  section("2. OPEN/CLOSE CYCLE + THE THREE CLOSE PATHS (laws 1, 2, 3)");
  const shell = await page.evaluate(() => {
    const row = document.querySelector(".dv2-shell-row");
    return { position: row ? getComputedStyle(row).position : null, z: row ? getComputedStyle(row).zIndex : null };
  });
  ok(shell.position === "sticky" && shell.z !== null,
    "the fixture carries sticky chrome for the z-order law (shell row position " + shell.position + ", z-index " + shell.z + ")");

  const returnOf = await page.evaluate(() => {
    if (!window.DeskV2Overlay) return { open: null, close: null, isOpen: null };
    const r = window.DeskV2Overlay.open({ title: "probe", body: document.createElement("div") });
    const c = window.__fx.close("probe");
    return { open: r === undefined, close: c === undefined, isOpen: window.__fx.isOpen() };
  });
  ok(returnOf.open && returnOf.close && returnOf.isOpen === false,
    "the contract returns nothing: open()/close() are void and isOpen() reports the state (" + JSON.stringify(returnOf) + ")");

  /* ---- 2A: a full open/close cycle with the real surface ---- */
  try {
    await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      window.__fx.close();
      const invoker = document.getElementById("fx-invoker");
      invoker.focus();
      window.__lastBody = window.__fx.bodyControls();
      window.__fx.open(window.__lastBody, "Pin tray");
    });
    const opened = await page.evaluate(() => Object.assign(window.__fx.state(), {
      calls: window.__calls,
      panel: (function () {
        const d = document.querySelector('[role="dialog"]');
        const cs = d ? getComputedStyle(d) : null;
        const b = d ? d.getBoundingClientRect() : null;
        return d ? {
          bg: cs.backgroundColor, border: cs.borderTopWidth, radius: cs.borderTopLeftRadius,
          shadow: cs.boxShadow, w: Math.round(b.width), position: getComputedStyle(d.parentNode).position,
          hostZ: getComputedStyle(d.parentNode).zIndex
        } : null;
      })(),
      bodyPx: (function () {
        const d = document.querySelector('[role="dialog"] .dv2-overlay-body');
        const p = document.getElementById("fx-body-note");
        return { region: d ? getComputedStyle(d).fontSize : null, para: p ? getComputedStyle(p).fontSize : null,
          overflowY: d ? getComputedStyle(d).overflowY : null };
      })(),
      closeBox: (function () {
        const c = document.querySelector(".dv2-overlay-close");
        if (!c) return null;
        const b = c.getBoundingClientRect();
        return { label: c.textContent.trim(), tag: c.tagName, w: Math.round(b.width), h: Math.round(b.height) };
      })(),
      labelledText: (function () {
        const id = document.querySelector('[role="dialog"]').getAttribute("aria-labelledby");
        const n = id ? document.getElementById(id) : null;
        return n ? n.textContent.trim() : null;
      })(),
      href: window.location.href
    }));
    ok(opened.open === true && opened.visibleDialogs === 1 && opened.hosts === 1,
      "law 1/2: open() shows exactly ONE dialog in the same screen (" + JSON.stringify({ open: opened.open, visible: opened.visibleDialogs, hosts: opened.hosts }) + ")");
    ok(opened.title === "Pin tray" && opened.labelledText === "Pin tray" && opened.labelled !== null,
      "law 5: aria-labelledby points at the VISIBLE title (" + JSON.stringify(opened.labelled) + " -> " + JSON.stringify(opened.labelledText) + ")");
    ok(opened.modal === "true", "law 5: a modal overlay declares aria-modal=true (" + opened.modal + ")");
    ok(opened.calls.open.length === 1 && typeof opened.calls.open[0] === "string" && opened.calls.open[0].length > 0,
      "onOpen fires once, with a reason (" + JSON.stringify(opened.calls.open) + ")");
    ok(opened.href === loaded.href,
      "law 1: opening changes no route - the document url is unchanged (" + opened.href + ")");
    ok(opened.panel !== null && opened.panel.bg === "rgb(255, 255, 255)" && opened.panel.border === "4px" &&
      opened.panel.radius === "0px" && /4px 4px/.test(opened.panel.shadow) && opened.panel.shadow !== "none",
      "law 8: paper-slip styling - raised-paper panel, 4px border, offset shadow, radius 0 (" +
      (opened.panel ? [opened.panel.bg, opened.panel.border, opened.panel.radius, opened.panel.shadow].join(" / ") : "no panel") + ")");
    ok(opened.panel !== null && opened.panel.position === "fixed",
      "the layer is a fixed overlay layer (host position " + (opened.panel ? opened.panel.position : "n/a") + ")");
    ok(opened.panel !== null && Number(opened.panel.hostZ) > Number(shell.z),
      "law 9: the overlay sits above the sticky chrome (overlay z-index " + (opened.panel ? opened.panel.hostZ : "n/a") +
      " > chrome " + shell.z + ")");
    ok(opened.closeBox !== null && opened.closeBox.tag === "BUTTON" && opened.closeBox.label === CLOSE_LABEL &&
      opened.closeBox.w >= TARGET_MIN && opened.closeBox.h >= TARGET_MIN,
      "law 5: the Close control is a plain-text '" + CLOSE_LABEL + "' at least " + TARGET_MIN + "x" + TARGET_MIN + "px (" +
      JSON.stringify(opened.closeBox) + ")");
    ok(opened.bodyPx.region === "16px" && opened.bodyPx.para === "16px",
      "law 8: the overlay body region and its reading copy are 16px (" + JSON.stringify(opened.bodyPx) + ")");
    ok(opened.bodyPx.overflowY === "auto",
      "law 9: tall overlay content scrolls inside the panel (body overflow-y " + opened.bodyPx.overflowY + ")");

    /* ---- 2B: the Close control closes, with a reason ---- */
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    await page.click(".dv2-overlay-close");
    const afterClose = await page.evaluate(() => Object.assign(window.__fx.state(), { calls: window.__calls }));
    ok(afterClose.open === false && afterClose.calls.close.length === 1,
      "law 3: the visible Close control closes the overlay (" + JSON.stringify(afterClose.calls) + ")");
    ok(typeof afterClose.calls.close[0] === "string" && afterClose.calls.close[0].length > 0,
      "onClose fires with a reason (the close control reported " + JSON.stringify(afterClose.calls.close[0]) + ")");
    await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 });
    const cleared = await page.evaluate(() => ({
      hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
      hostsHidden: document.querySelectorAll("[data-desk-v2-overlay-host][hidden]").length,
      visibleDialogs: window.__fx.visibleDialogs(),
      bodyHasNode: !!document.querySelector('[role="dialog"] [data-desk-v2-fixture="controls"]')
    }));
    ok(cleared.hostsHidden === 1 && cleared.visibleDialogs === 0 && cleared.bodyHasNode === false,
      "after close the layer is hidden and the surface carries no body content (" + JSON.stringify(cleared) + ")");

    /* ---- 2C: Escape closes ---- */
    await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      document.getElementById("fx-invoker").focus();
      window.__lastBody = window.__fx.bodyControls();
      window.__fx.open(window.__lastBody, "Pin tray");
    });
    const preEscape = await page.evaluate(() => window.__fx.state());
    await page.keyboard.press("Escape");
    const postEscape = await page.evaluate(() => Object.assign(window.__fx.state(), { calls: window.__calls }));
    ok(preEscape.open === true && postEscape.open === false && postEscape.calls.close.join(",") === "escape",
      "law 3: Escape closes the overlay and reports the escape reason (" + JSON.stringify(postEscape.calls) + ")");

    /* ---- 2D: the backdrop click closes (and a click INSIDE the panel does not) ---- */
    await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      document.getElementById("fx-invoker").focus();
      window.__lastBody = window.__fx.bodyControls();
      window.__fx.open(window.__lastBody, "Pin tray");
    });
    await page.click("#fx-body-btn");
    const afterInner = await page.evaluate(() => Object.assign(window.__fx.state(), { calls: window.__calls }));
    ok(afterInner.open === true && afterInner.calls.close.length === 0,
      "law 3: a click INSIDE the panel never closes the surface (" + JSON.stringify(afterInner.calls) + ")");
    await page.waitForSelector('[data-desk-v2-overlay-host][data-dv2-state="open"]', { timeout: 5000 });
    const backdrop = await page.evaluate(() => {
      const b = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      if (!b) return null;
      const box = b.getBoundingClientRect();
      return { x: Math.round(box.left + 4), y: Math.round(box.bottom - 4), w: Math.round(box.width),
        vw: document.documentElement.clientWidth, opacity: getComputedStyle(b).opacity };
    });
    ok(backdrop !== null && backdrop.w >= backdrop.vw - 1,
      "law 3: a full-viewport backdrop exists for the backdrop click (" + JSON.stringify(backdrop) + ")");
    await page.mouse.click(backdrop.x, backdrop.y);
    const afterBackdrop = await page.evaluate(() => Object.assign(window.__fx.state(), { calls: window.__calls }));
    ok(afterBackdrop.open === false && afterBackdrop.calls.close.join(",") === "backdrop",
      "law 3: a backdrop click closes the overlay and reports the backdrop reason (" + JSON.stringify(afterBackdrop.calls) + ")");
  } catch (e) {
    ok(false, "2. the open/close cycle crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 3. focus discipline */
  section("3. FOCUS DISCIPLINE: IN ON OPEN, TRAPPED, AND BACK TO THE INVOKER (law 4)");
  try {
    await page.evaluate(() => { window.__calls = { open: [], close: [] }; });
    await page.click("#fx-invoker");           /* a real pointer open: the invoker must be the button */
    const invokerFocus = await page.evaluate(() => ({
      active: document.activeElement ? document.activeElement.id : null, open: window.__fx.isOpen()
    }));
    ok(invokerFocus.open === false,
      "law 2: clicking a desk control alone never opens an overlay (the fabric only opens when asked)");

    const openedFrom = await page.evaluate(() => {
      window.__lastBody = window.__fx.bodyControls();
      const invoker = document.getElementById("fx-invoker");
      invoker.focus();
      window.__fx.open(window.__lastBody, "Pin tray");
      const panel = document.querySelector('[role="dialog"]');
      const nodes = Array.from(panel.querySelectorAll("button, [href], input, select, textarea, summary, [tabindex]"))
        .filter((n) => !n.disabled && n.getAttribute("tabindex") !== "-1" && n.getClientRects().length > 0);
      return {
        active: document.activeElement ? document.activeElement.id : null,
        inside: !!(panel && document.activeElement && panel.contains(document.activeElement)),
        stops: nodes.map((n) => n.id || String(n.className)),
        invoker: invoker.id
      };
    });
    ok(openedFrom.active === "fx-input" && openedFrom.inside,
      "law 4: focus moves to the first meaningful control on open (the body's own control: " + openedFrom.active + ")");
    ok(openedFrom.stops.length >= 4,
      "the open panel offers the declared stops (close + body controls): " + openedFrom.stops.join(" > "));

    /* Tab walks the panel in order and wraps - focus can never leave the overlay */
    const trail = [];
    for (let i = 0; i < 6; i++) {
      await page.keyboard.press("Tab");
      trail.push(await page.evaluate(() => {
        const panel = document.querySelector('[role="dialog"]');
        const a = document.activeElement;
        return { id: a ? (a.id || String(a.className)) : null, inside: !!(panel && a && panel.contains(a)) };
      }));
    }
    const ahead = trail.slice(0, 4).map((t) => t.id);
    ok(trail.every((t) => t.inside),
      "law 4: six Tab presses never leave the panel - focus is trapped (" + trail.map((t) => t.id).join(" > ") + ")");
    ok(ahead.join(" > ") === "fx-select > fx-body-btn > dv2-overlay-close > fx-input" && new Set(ahead).size === 4,
      "law 4: Tab walks the panel in DOM order and wraps back to the first stop (" + ahead.join(" > ") + ")");
    await page.keyboard.press("Shift+Tab");
    const backOne = await page.evaluate(() => {
      const panel = document.querySelector('[role="dialog"]');
      const a = document.activeElement;
      return { id: a ? (a.id || String(a.className)) : null, inside: !!(panel && a && panel.contains(a)) };
    });
    ok(backOne.inside && backOne.id === "fx-select",
      "law 4: Shift-Tab steps backwards inside the panel without leaving it (" + backOne.id + ")");
    /* the wrap: from the FIRST stop, Shift-Tab jumps to the LAST stop instead of escaping the panel */
    const wrapFrom = await page.evaluate(() => {
      const close = document.querySelector(".dv2-overlay-close");
      if (close) close.focus();
      const a = document.activeElement;
      return a ? (a.id || String(a.className)) : null;
    });
    await page.keyboard.press("Shift+Tab");
    const wrapped = await page.evaluate(() => {
      const panel = document.querySelector('[role="dialog"]');
      const a = document.activeElement;
      return { id: a ? (a.id || String(a.className)) : null, inside: !!(panel && a && panel.contains(a)) };
    });
    ok(wrapFrom === "dv2-overlay-close" && wrapped.inside && wrapped.id === "fx-body-btn",
      "law 4: Shift-Tab from the first stop WRAPS to the last stop inside the panel (" +
      wrapFrom + " -> " + wrapped.id + ")");

    await page.keyboard.press("Escape");
    const returned = await page.evaluate(() => ({
      active: document.activeElement ? document.activeElement.id : null,
      open: window.__fx.isOpen(), calls: window.__calls
    }));
    ok(returned.active === "fx-invoker",
      "law 4: focus RETURNS to the invoking element on close (" + returned.active + ")");

    /* a body with no control at all: the panel's own Close control takes focus */
    const emptyBody = await page.evaluate(() => {
      document.getElementById("fx-invoker-two").focus();
      window.__fx.open(window.__fx.bodyPlain(), "Note");
      const a = document.activeElement;
      return { active: a ? (a.id || String(a.className)) : null, cls: a ? String(a.className) : null };
    });
    ok(emptyBody.cls !== null && emptyBody.cls.indexOf("dv2-overlay-close") !== -1,
      "law 4: with no control in the body, the first meaningful control is the Close control (" + JSON.stringify(emptyBody) + ")");
    await page.keyboard.press("Escape");
    const emptyReturn = await page.evaluate(() => (document.activeElement ? document.activeElement.id : null));
    ok(emptyReturn === "fx-invoker-two",
      "law 4: focus returns to the SECOND invoker as well - the capture is per open (" + emptyReturn + ")");
  } catch (e) {
    ok(false, "3. the focus discipline checks crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 4. one at a time + reasons */
  section("4. ONE OVERLAY AT A TIME + REASONS + STATE SURVIVAL (laws 2, 3)");
  try {
    const replaced = await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      document.getElementById("fx-invoker").focus();
      window.__firstBody = window.__fx.bodyControls();
      window.__secondBody = window.__fx.bodyPlain();
      window.__fx.open(window.__firstBody, "Pin tray");
      const first = window.__fx.state();
      window.__fx.open(window.__secondBody, "Compare tray", { labelledBy: "fx-heading" });
      const second = window.__fx.state();
      return {
        first: { dialogs: first.visibleDialogs, open: first.open },
        second: { dialogs: second.visibleDialogs, open: second.open, title: second.title, labelled: second.labelled,
          hosts: second.hosts },
        calls: window.__calls,
        firstBodyAttached: !!document.querySelector('[data-desk-v2-fixture="controls"]'),
        secondBodyAttached: !!document.querySelector('[data-desk-v2-fixture="plain"]'),
        headingText: (document.getElementById("fx-heading") || {}).textContent
      };
    });
    ok(replaced.first.dialogs === 1 && replaced.second.dialogs === 1 && replaced.second.hosts === 1 && replaced.second.open === true,
      "law 2: opening while open replaces the surface - exactly one dialog, one host, never a stack (" +
      JSON.stringify({ first: replaced.first, second: replaced.second }) + ")");
    ok(replaced.calls.close.join(",") === "replace" && replaced.calls.open.length === 2,
      "law 2: the replaced overlay is CLOSED with its own reason and the new one opens (" + JSON.stringify(replaced.calls) + ")");
    ok(replaced.firstBodyAttached === false && replaced.secondBodyAttached === true,
      "the replaced surface's own body node is detached and the new one is shown (" +
      JSON.stringify({ first: replaced.firstBodyAttached, second: replaced.secondBodyAttached }) + ")");
    ok(replaced.second.labelled === "fx-heading" && replaced.headingText.indexOf("Pinned names") !== -1,
      "the labelledBy option labels the dialog with the caller's own visible heading (" +
      JSON.stringify(replaced.second.labelled) + " -> " + JSON.stringify(replaced.headingText) + ")");

    await page.keyboard.press("Escape");
    const closedWithReason = await page.evaluate(() => window.__calls);
    ok(closedWithReason.close[1] === "escape",
      "onClose carries the close path as its reason (replace then escape: " + JSON.stringify(closedWithReason.close) + ")");

    /* law 3: closing NEVER loses state - the caller's own node and its values survive the cycle */
    const survived = await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      const invoker = document.getElementById("fx-invoker");
      invoker.focus();
      window.__trayBody = window.__fx.bodyControls();
      window.__fx.open(window.__trayBody, "Pin tray");
      const input = document.getElementById("fx-input");
      input.value = "BAFNAPH";
      const select = document.getElementById("fx-select");
      select.selectedIndex = 1;
      const before = { input: input.value, select: select.value, html: window.__trayBody.innerHTML };
      window.__fx.close("probe");
      const after = {
        open: window.__fx.isOpen(),
        inputValue: input.value, selectValue: select.value,
        stillInPage: !!document.getElementById("fx-input"),
        html: window.__trayBody.innerHTML
      };
      window.__fx.open(window.__trayBody, "Pin tray");
      const reopened = {
        inputValue: document.getElementById("fx-input").value,
        selectValue: document.getElementById("fx-select").value,
        html: window.__trayBody.innerHTML
      };
      return { before: before, after: after, reopened: reopened, calls: window.__calls };
    });
    ok(survived.before.input === "BAFNAPH" && survived.after.open === false &&
      survived.after.html === survived.before.html,
      "law 3: closing detaches the caller's body without rewriting it (no content loss, no re-render)");
    ok(survived.reopened.inputValue === "BAFNAPH" && survived.reopened.selectValue === survived.before.select,
      "law 3: re-opening the same body node keeps the reader's own state (input " +
      JSON.stringify(survived.reopened.inputValue) + ", select " + JSON.stringify(survived.reopened.selectValue) + ")");
    ok(survived.reopened.html === survived.before.html,
      "law 7: the fabric only groups declared content - it rewrites nothing in the caller's node");

    /* law 7: the fabric is display-only - no decide/rank/size/act surface exists */
    const surface = await page.evaluate(() =>
      window.DeskV2Overlay ? Object.keys(window.DeskV2Overlay).sort().join(",") : null);
    ok(surface === "close,isOpen,open",
      "law 7: the fabric exposes nothing that could decide, rank, size or act (" + surface + ")");

    await page.keyboard.press("Escape");
  } catch (e) {
    ok(false, "4. the one-at-a-time checks crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 5. scroll freeze + z/lib */
  section("5. SCROLL FREEZE AND EXACT RESTORE + TALL CONTENT INSIDE THE PANEL (law 9)");
  try {
    const frozen = await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      document.documentElement.style.overflow = "scroll";
      document.getElementById("fx-invoker").focus();
      window.__fx.open(window.__fx.bodyControls(), "Pin tray");
      return { inline: document.documentElement.style.overflow,
        computed: getComputedStyle(document.documentElement).overflow };
    });
    ok(frozen.inline === "hidden" && frozen.computed === "hidden",
      "law 9: a modal overlay freezes background scroll (documentElement overflow " + frozen.inline + ")");
    await page.evaluate(() => window.__fx.close("probe"));
    const thawed = await page.evaluate(() => ({ inline: document.documentElement.style.overflow,
      computed: getComputedStyle(document.documentElement).overflow }));
    ok(thawed.inline === "scroll",
      "law 9: the previous inline overflow is restored EXACTLY on close (" + JSON.stringify(thawed) + ")");

    const clean = await page.evaluate(() => {
      document.documentElement.style.removeProperty("overflow");
      window.__fx.open(window.__fx.bodyControls(), "Pin tray");
      const during = document.documentElement.style.overflow;
      window.__fx.close("probe");
      return { during: during, after: document.documentElement.style.overflow,
        attribute: document.documentElement.getAttribute("style") };
    });
    ok(clean.during === "hidden" && clean.after === "" && (clean.attribute === null || clean.attribute === ""),
      "law 9: with no inline overflow to begin with, close leaves no inline declaration behind (" +
      JSON.stringify(clean) + ")");

    const nonModal = await page.evaluate(() => {
      window.__calls = { open: [], close: [] };
      document.getElementById("fx-invoker").focus();
      window.__fx.open(window.__fx.bodyControls(), "Note", { modal: false });
      const state = window.__fx.state();
      const during = document.documentElement.style.overflow;
      window.__fx.close("probe");
      return { modal: state.modal, during: during, after: document.documentElement.style.overflow,
        calls: window.__calls };
    });
    ok(nonModal.modal === null && nonModal.during === "" && nonModal.after === "" ,
      "law 5/9: a non-modal overlay declares no aria-modal and freezes no background scroll (" +
      JSON.stringify(nonModal) + ")");
    ok(nonModal.calls.open.length === 1 && nonModal.calls.close.join(",") === "probe",
      "the non-modal route still reports onOpen/onClose with the caller's own reason (" + JSON.stringify(nonModal.calls) + ")");

    const tallCtx = await browser.newContext({ viewport: { width: 1000, height: 640 } });
    const tallPage = await tallCtx.newPage();
    tallPage.on("request", (rq) => { if (!rq.url().startsWith("file://")) netAll.push(rq.url()); });
    tallPage.on("pageerror", (e) => errAll.push("tall: " + e.message));
    await tallPage.goto(url, { waitUntil: "load" });
    const tall = await tallPage.evaluate(() => {
      window.__fx.open(window.__fx.bodyTall(), "Decisions");
      const region = document.querySelector('[role="dialog"] .dv2-overlay-body');
      const box = region.getBoundingClientRect();
      return { overflow: getComputedStyle(region).overflowY, scrolls: region.scrollHeight > region.clientHeight,
        insideViewport: box.top >= -1 && box.bottom <= document.documentElement.clientHeight + 1,
        panelHeight: Math.round(document.querySelector('[role="dialog"]').getBoundingClientRect().height),
        viewport: document.documentElement.clientHeight, pageScrollFrozen: document.documentElement.style.overflow };
    });
    ok(tall.overflow === "auto" && tall.scrolls && tall.insideViewport,
      "law 9: tall content scrolls inside the panel and the panel stays inside the viewport (" + JSON.stringify(tall) + ")");
    ok(tall.pageScrollFrozen === "hidden",
      "law 9: the page behind the tall panel is frozen while the panel scrolls inside (overflow " + tall.pageScrollFrozen + ")");
    await tallCtx.close();
  } catch (e) {
    ok(false, "5. the scroll-freeze checks crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 6. motion budget + reduce */
  section("6. MOTION: THE PANEL BUDGET AT MOST, AND REDUCED-MOTION PARITY (law 6)");
  try {
    const motion = await page.evaluate(() => {
      window.__fx.open(window.__fx.bodyControls(), "Pin tray");
      const panel = document.querySelector('[role="dialog"]');
      const backdrop = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      const cs = getComputedStyle(panel);
      const bs = getComputedStyle(backdrop);
      return {
        durations: cs.transitionDuration, properties: cs.transitionProperty,
        backdropDurations: bs.transitionDuration, opacity: cs.opacity,
        state: document.querySelector("[data-desk-v2-overlay-host]").getAttribute("data-dv2-state")
      };
    });
    const seconds = String(motion.durations).split(",").map((s) => parseFloat(s) || 0);
    const worst = seconds.reduce((m, v) => (v > m ? v : m), 0);
    ok(seconds.length > 0 && worst > 0 && worst <= PANEL_MS_MAX / 1000,
      "law 6: open/close is a state-carrying transition inside the " + PANEL_MS_MAX + "ms panel budget (" +
      motion.durations + " on " + motion.properties + ")");
    ok(String(motion.backdropDurations).split(",").every((s) => (parseFloat(s) || 0) <= PANEL_MS_MAX / 1000),
      "law 6: the backdrop moves inside the same budget (" + motion.backdropDurations + ")");
    await page.waitForFunction(() => {
      const d = document.querySelector('[role="dialog"]');
      return d && getComputedStyle(d).opacity === "1";
    }, null, { timeout: 5000 });
    const settled = await page.evaluate(() => ({
      opacity: getComputedStyle(document.querySelector('[role="dialog"]')).opacity,
      state: document.querySelector("[data-desk-v2-overlay-host]").getAttribute("data-dv2-state")
    }));
    ok(settled.opacity === "1" && settled.state === "open",
      "law 6: the surface settles fully visible in the open state (" + JSON.stringify(settled) + ")");
    await page.keyboard.press("Escape");

    /* reduced motion: the budget is removed entirely, the content still appears */
    const rmCtx = await browser.newContext({ viewport: { width: 1280, height: 900 }, reducedMotion: "reduce" });
    const rmPage = await rmCtx.newPage();
    rmPage.on("request", (rq) => { if (!rq.url().startsWith("file://")) netAll.push(rq.url()); });
    rmPage.on("pageerror", (e) => errAll.push("reduced: " + e.message));
    await rmPage.goto(url, { waitUntil: "load" });
    await rmPage.emulateMedia({ reducedMotion: "reduce" });
    const reduced = await rmPage.evaluate(() => {
      const media = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.__calls = { open: [], close: [] };
      window.__fx.open(window.__fx.bodyControls(), "Pin tray");
      const panel = document.querySelector('[role="dialog"]');
      const backdrop = document.querySelector('[data-desk-v2-overlay="backdrop"]');
      const cs = getComputedStyle(panel);
      const host = document.querySelector("[data-desk-v2-overlay-host]");
      const note = document.getElementById("fx-body-note");
      return {
        media: media, duration: cs.transitionDuration, property: cs.transitionProperty,
        backdrop: getComputedStyle(backdrop).transitionDuration,
        opacity: cs.opacity, state: host.getAttribute("data-dv2-state"), hidden: host.hidden,
        noteVisible: !!(note && note.getClientRects().length > 0),
        noteText: note ? note.textContent.slice(0, 24) : null, open: window.__fx.isOpen()
      };
    });
    ok(reduced.media === true, "the reduced-motion emulation is in effect for the parity probe (matchMedia " + reduced.media + ")");
    ok(reduced.duration === "0s" && (reduced.property === "none" || reduced.property === "all" || reduced.property === "opacity"),
      "law 6: prefers-reduced-motion removes the transition entirely (computed duration " + reduced.duration +
      " on " + reduced.property + ")");
    ok(reduced.backdrop === "0s",
      "law 6: the backdrop carries no transition under reduce either (" + reduced.backdrop + ")");
    ok(reduced.open === true && reduced.hidden === false && reduced.state === "open" && reduced.opacity === "1" &&
      reduced.noteVisible,
      "law 6: under reduce the content still appears - instantly (" + JSON.stringify(reduced) + ")");
    await rmPage.keyboard.press("Escape");
    const reducedClose = await rmPage.evaluate(() => ({
      open: window.__fx.isOpen(),
      hidden: document.querySelector("[data-desk-v2-overlay-host]").hidden,
      content: !!document.querySelector('[role="dialog"] [data-desk-v2-fixture="controls"]')
    }));
    ok(reducedClose.open === false && reducedClose.hidden === true && reducedClose.content === false,
      "law 6: under reduce the content disappears instantly as well, with no waiting on a transition (" +
      JSON.stringify(reducedClose) + ")");
    await rmCtx.close();
  } catch (e) {
    ok(false, "6. the motion checks crashed: " + (e && e.message));
  }

  /* ---------------------------------------------------------------- 7. page hygiene */
  section("7. PAGE HYGIENE: ZERO PAGE ERRORS, ZERO NETWORK, NO ROUTE CHANGE");
  /* the fade teardown is a transition (a hidden element is not "visible", so the wait is attached) */
  let tearDownReached = true;
  try { await page.waitForSelector("[data-desk-v2-overlay-host][hidden]", { state: "attached", timeout: 5000 }); }
  catch (e) { tearDownReached = false; }
  const leakCheck = await page.evaluate(() => ({
    href: window.location.href, hash: window.location.hash,
    dialogs: window.__fx.visibleDialogs(),
    hosts: document.querySelectorAll("[data-desk-v2-overlay-host]").length,
    hostsHidden: document.querySelectorAll("[data-desk-v2-overlay-host][hidden]").length,
    open: window.__fx.isOpen()
  }));
  ok(netAll.length === 0, "zero non-file network requests across the whole suite (" +
    (netAll.slice(0, 2).join(", ") || "0 requests") + ")");
  ok(errAll.length === 0, "zero page errors across the whole suite (" + errAll.length +
    (errAll.length ? ": " + errAll[0] : "") + ")");
  ok(leakCheck.href === loaded.href && leakCheck.hash === "",
    "law 1/3: every open/close cycle stayed in the same screen - no route change, no fragment (" +
    JSON.stringify(leakCheck) + ")");
  ok(leakCheck.dialogs === 0 && leakCheck.open === false && leakCheck.hostsHidden === leakCheck.hosts && tearDownReached === true,
    "law 2/3: the suite leaves the layer closed and hidden - exactly one host, hidden, no visible dialog (" +
    JSON.stringify(leakCheck) + ", fade teardown reached: " + tearDownReached + ")");

  await ctx.close();
  await browser.close();

  section("SUMMARY");
  console.log("test_overlay: " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
