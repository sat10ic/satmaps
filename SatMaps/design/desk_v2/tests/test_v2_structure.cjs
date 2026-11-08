"use strict";
/**
 * test_v2_structure.cjs - Desk v2 greenfield presentation boundary (SPEC "Greenfield presentation
 * boundary" + section 6 renderer boundaries; build-graph node PRESENTATION_ADAPTER acceptance 1/5).
 *
 * Must FAIL when:
 *   - any legacy presentation import/stylesheet/DOM/renderer reference occurs in the v2 tree,
 *   - more than one module owns presentation state (the store is the single state owner),
 *   - a v2 token/component rule leaks outside the `.desk-v2` scope,
 *   - the delivered shell does not render the four workspaces with the declared events,
 *   - the built bundle boots with page errors, non-file network requests or legacy global state.
 *
 *   node design/desk_v2/tests/test_v2_structure.cjs < /dev/null
 */
const path = require("path");
const fs = require("fs");
const cp = require("child_process");

const SATMAPS = path.resolve(__dirname, "..", "..", "..");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const TESTS_DIR = path.join(V2, "tests");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const BUNDLE = path.join(V2, "desk_v2.html");
const SRC_HTML = path.join(V2, "desk_v2.src.html");
const BUILD_TOOL = path.join(SATMAPS, "tools", "build_desk_v2.cjs");

/* legacy presentation files that may NEVER be imported, inlined, copied or referenced by v2 */
const LEGACY_TOKENS = ["rts_game", "rts_app", "rts_tokens", "rts_atlas", "rts_guru", "rts_intraday",
  "modules/desk_", "desk_chrome", "desk_analytics", "desk_tiers", "desk_contracts", "desk_p0",
  "desk_gameplay", "desk_events", "desk_guru", "desk_intraday"];
/* the ONLY legacy-named files permitted, as DATA, through adapters; plus the declared v2 data
   artifact the heat hero consumes verbatim.
   AMENDED 2026-09-21 (build-graph node HEAT_FLAT_HERO, attr-satmaps-desk-v2-heat-flat-hero-20260921):
   design/data/v2_colour_scales.json is authored DATA (the fixed colour-scale artifact), not a source
   module and not a legacy presentation file. tools/build_desk_v2.cjs inlines it verbatim as
   `window.DeskV2ColourScales` (DATA_ARTIFACTS) and still refuses every other out-of-tree path, so it
   is declared here in the same shape as the five audited stores - the escape check and every
   assertion below stay exactly as they were (this entry makes the list STRICTER: the marker must
   appear in the built bundle exactly once, like each payload store). */
const PERMITTED_PAYLOAD_STORES = [
  { file: "../prototype/rts_data.js", marker: "window.RTS = " },
  { file: "../prototype/rts_metrics.js", marker: "window.RTS_METRICS = " },
  { file: "../prototype/rts_histories.js", marker: "window.RTS_HISTORIES = " },
  { file: "../prototype/rts_ohlc.js", marker: "window.RTS_OHLC = " },
  { file: "../prototype/rts_events.js", marker: "window.RTS_EVENTS = " },
  { file: "../../data/v2_colour_scales.json", marker: "window.DeskV2ColourScales = ",
    kind: "declared v2 data artifact (fixed colour scale)" }
];
const REQUIRED_FILES = ["desk_v2.src.html", "desk_v2.css", "desk_v2.js",
  "adapters/payload_adapter.js", "adapters/domain_adapter.js", "adapters/saved_record_adapter.js",
  "views/shell.js"];
const REQUIRED_EVENTS = ["selection.changed", "selection.hidden", "theme.drilled", "lens.changed",
  "metric.changed", "cohort.changed", "decision.recorded", "plan.locked", "practice.revealed",
  "coach.opened", "journal.reviewed"];
const SECTION6_KEYS = ["key", "label", "value", "unit", "formula", "window", "asOf", "source",
  "provenance", "availability", "reason", "cohort", "version"];
const WORKSPACES = ["desk", "research", "practice", "journal"];

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function section(t) { console.log("\n--- " + t + " ---"); }
function read(p) { try { return fs.readFileSync(p, "utf8"); } catch (e) { return null; } }
function walk(dir, skip) {
  const out = [];
  (function rec(d) {
    let entries;
    try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
    entries.forEach((e) => {
      const abs = path.join(d, e.name);
      if (e.isDirectory()) { if (skip && abs === skip) return; rec(abs); return; }
      out.push({ abs: abs, rel: path.relative(V2, abs).split(path.sep).join("/") });
    });
  })(dir);
  return out.sort((a, b) => (a.rel < b.rel ? -1 : 1));
}

async function main() {
  console.log("=== DESK v2 STRUCTURE: greenfield presentation boundary, one state owner, scoped tokens ===");

  /* ---------------------------------------------------------------- 1. new root + required files */
  section("1. DESIGN/DESK_V2 EXISTS AS A NEW ROOT (acceptance 1)");
  ok(fs.existsSync(V2) && fs.statSync(V2).isDirectory(), "design/desk_v2/ exists as a directory");
  REQUIRED_FILES.forEach((f) => ok(read(path.join(V2, f)) !== null, "required v2 source file exists: design/desk_v2/" + f));

  const sourceFiles = walk(V2, TESTS_DIR);
  const sourceText = {};
  sourceFiles.forEach((f) => { sourceText[f.rel] = read(f.abs) || ""; });

  /* ---------------------------------------------------------------- 2. no legacy presentation reuse */
  section("2. NO LEGACY PRESENTATION FILE IS REFERENCED (SPEC greenfield boundary)");
  const tokenHits = [];
  sourceFiles.forEach((f) => {
    LEGACY_TOKENS.forEach((t) => {
      if (sourceText[f.rel].indexOf(t) !== -1) tokenHits.push(f.rel + " contains '" + t + "'");
    });
  });
  ok(tokenHits.length === 0, "no v2 artifact references a legacy presentation file/token (" +
    (tokenHits.join("; ") || "0 hits across " + sourceFiles.length + " files)"));

  const srcHtml = read(SRC_HTML);
  if (srcHtml !== null) {
    const refs = [];
    const tagRe = /<link[^>]+href="([^"]+)"|<script[^>]+src="([^"]+)"/g;
    let m;
    while ((m = tagRe.exec(srcHtml)) !== null) refs.push(m[1] || m[2]);
    const bad = refs.filter((r) => {
      if (r.indexOf("..") === -1) return false;                     // inside design/desk_v2/
      return PERMITTED_PAYLOAD_STORES.map((p) => p.file).indexOf(r) === -1;
    });
    ok(bad.length === 0, "the entry html loads only v2 modules plus the five permitted payload stores (" +
      (bad.join(", ") || refs.length + " tags, all permitted)"));
    ok(refs.filter((r) => r.indexOf("..") !== -1).every((r) =>
      PERMITTED_PAYLOAD_STORES.map((p) => p.file).indexOf(r) !== -1),
      "no script/link tag escapes design/desk_v2/ except the audited payload stores");
  }

  /* ---------------------------------------------------------------- 3. one state owner */
  section("3. EXACTLY ONE PRESENTATION STATE OWNER (SPEC 4.1)");
  const owners = sourceFiles.filter((f) => /\.js$/.test(f.rel) &&
    /\bcreateStore\b|\bfunction reduceState\b/.test(sourceText[f.rel])).map((f) => f.rel);
  ok(owners.length === 1 && owners[0] === "desk_v2.js",
    "exactly one module owns presentation state: " + (owners.join(", ") || "none") + " (expected desk_v2.js)");
  const writers = [];
  sourceFiles.filter((f) => /\.js$/.test(f.rel) && f.rel !== "desk_v2.js").forEach((f) => {
    if (/\b(?:window|globalThis)\.(?:RTS|RTS_METRICS|RTS_HISTORIES|RTS_OHLC|RTS_EVENTS)\s*=/.test(sourceText[f.rel])) {
      writers.push(f.rel);
    }
  });
  ok(writers.length === 0, "no v2 module writes payload globals - payload stores are read-only data (" +
    (writers.join(", ") || "none"));
  const deskJs = read(path.join(V2, "desk_v2.js")) || "";
  ok(REQUIRED_EVENTS.every((e) => deskJs.indexOf('"' + e + '"') !== -1),
    "desk_v2.js declares all 11 SPEC 4.2 events (" + REQUIRED_EVENTS.filter((e) => deskJs.indexOf('"' + e + '"') === -1).join(",") + " missing)");
  ok(!/\bDate\.now\b|\bnew Date\b|\bMath\.random\b/.test(deskJs),
    "the state owner carries no wall-clock/random source (deterministic reducers)");

  /* ---------------------------------------------------------------- 4. renderers/adapters never derive */
  section("4. DOM HANDLERS AND RENDERERS NEVER CALCULATE METRICS (SPEC 4.1/6)");
  const deriveHits = [];
  // AMENDED 2026-09-21 (attr-satmaps-desk-v2-interfaces-20260921-218): a chart module legitimately
  // computes GEOMETRY (pixel mapping, clamping, bar widths) - the spec bans deriving METRIC
  // VALUES, not pixel math (INTERFACES.md section 3: "the module NEVER computes" = no metric
  // derivation). views/ and adapters/ keep the strict no-arithmetic rule; modules/ may use a
  // declared geometry allowlist and must still avoid parse helpers and other Math.* calls.
  const GEOMETRY_ALLOW = ["Math.round", "Math.max", "Math.min", "Math.floor", "Math.ceil", "Math.abs", "Number("];
  sourceFiles.filter((f) => /\.js$/.test(f.rel)).forEach((f) => {
    const rel = f.rel.split(path.sep).join("/");
    const isModule = rel.indexOf("modules/") === 0;
    // Scan CODE, not prose: a module documenting "no Math.random" must not trip the ban itself.
    const code = String(sourceText[f.rel] || "")
      .replace(/\/\*[\s\S]*?\*\//g, " ")
      .replace(/\/\/[^\n]*/g, " ");
    let bad;
    if (!isModule) {
      bad = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => code.indexOf(t) !== -1);
    } else {
      bad = (code.match(/Math\.[a-zA-Z]+/g) || []).filter((m) => GEOMETRY_ALLOW.indexOf(m) === -1);
      ["parseFloat", "parseInt", "toFixed("].forEach((t) => { if (code.indexOf(t) !== -1) bad.push(t); });
    }
    if (bad.length) deriveHits.push(f.rel + ": " + bad.join(","));
  });
  ok(deriveHits.length === 0, "no arithmetic/parse helper in any v2 module - renderers may format, never derive (" +
    (deriveHits.join("; ") || "clean") + ")");
  const shell = read(path.join(V2, "views", "shell.js")) || "";
  const selectors = [];
  const selRe = /(?:querySelector(?:All)?|getElementById)\(\s*"([^"]+)"/g;
  let s;
  while ((s = selRe.exec(shell)) !== null) selectors.push(s[1]);
  const leaked = selectors.filter((x) => !(x.indexOf("#dv2-") === 0 || x.indexOf(".dv2-") === 0 || x.indexOf("[data-desk-v2") === 0));
  ok(selectors.length > 0 && leaked.length === 0,
    "every shell DOM query targets a v2-scoped id/class/attribute (" + selectors.length + " selectors, " +
    (leaked.join(",") || "no global target") + ")");

  /* ---------------------------------------------------------------- 5. scoped tokens/components */
  section("5. TOKEN/COMPONENT SCOPE (scoped v2 css, 16px body, no legacy sheet)");
  const css = read(path.join(V2, "desk_v2.css")) || "";
  ok(css.indexOf("@import") === -1, "desk_v2.css has no @import (no legacy stylesheet pulled in)");
  ok(css.indexOf(":root") === -1, "desk_v2.css declares no ':root' token block (no global token leak)");
  const ruleSelectors = [];
  const stripped = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const ruleRe = /(^|})\s*([^{}@]+)\{/g;
  let r;
  while ((r = ruleRe.exec(stripped)) !== null) ruleSelectors.push(r[2].trim());
  const unscoped = ruleSelectors.filter((sel) => sel.split(",").some((one) => one.indexOf(".desk-v2") === -1));
  ok(ruleSelectors.length > 0 && unscoped.length === 0,
    "every css rule is scoped under .desk-v2 (" + ruleSelectors.length + " rules, " +
    (unscoped.slice(0, 3).join(" | ") || "no leak") + ")");
  const tokens = (css.match(/--dv2-[a-z0-9-]+\s*:/g) || []).length;
  ok(tokens >= 8, "the v2 token set is declared in this stylesheet (" + tokens + " --dv2-* tokens)");
  ok(/--dv2-text-body:\s*16px/.test(css) && /font-size:\s*var\(--dv2-text-body\)/.test(css) &&
    /--dv2-font-ui:/.test(css),
    "body text is 16px via a scoped type token (SPEC binding: minimum body size 16px)");
  ok(/--dv2-target-min:\s*(?:4[4-9]|[5-9][0-9])px/.test(css) &&
    /min-height:\s*var\(--dv2-target-min\)/.test(css) &&
    /min-width:\s*var\(--dv2-target-min\)/.test(css),
    "touch targets consume the declared 44px minimum-target token (SPEC 4.2 keyboard/touch parity)");
  /* orchestrator directive: full token layer, components consume tokens only (no raw hex/px) */
  const tokenRules = [], componentLiterals = [];
  const bodyRe = /\{([^{}]*)\}/g;
  let bodyMatch;
  while ((bodyMatch = bodyRe.exec(stripped)) !== null) {
    const body = bodyMatch[1];
    if (/--dv2-/.test(body)) { tokenRules.push(body); continue; }
    const hex = body.match(/#[0-9a-fA-F]{3,8}\b/g) || [];
    const px = body.match(/(?:^|[\s:(])\d+(?:\.\d+)?px/g) || [];
    if (hex.length || px.length) componentLiterals.push((hex.concat(px)).join(","));
  }
  ok(tokenRules.length >= 1, "the token layer is declared in scoped token rule(s) (" + tokenRules.length + " rule bodies)");
  ok(componentLiterals.length === 0,
    "no component rule contains a raw hex colour or a raw px literal - components consume tokens only (" +
    (componentLiterals.slice(0, 3).join(" | ") || "clean") + ")");
  const fontSizes = (css.match(/font-size:\s*([^;}]+)/g) || []).concat(css.match(/--dv2-text-[a-z0-9-]+:\s*([^;}]+)/g) || []);
  const smallType = fontSizes.filter((decl) => {
    const m = /(\d+(?:\.\d+)?)px/.exec(decl);
    return m && parseFloat(m[1]) < 16;
  });
  ok(fontSizes.length > 0 && smallType.length === 0,
    "no type size below the 16px floor exists anywhere in the stylesheet (no 8px body copy): " +
    (smallType.join(" | ") || fontSizes.length + " size declarations >= 16px"));
  const typeScale = ["--dv2-text-body: 16px", "--dv2-text-md: 18px", "--dv2-text-lg: 22px",
    "--dv2-text-xl: 28px", "--dv2-text-2xl: 36px"];
  ok(typeScale.every((t) => css.indexOf(t) !== -1), "the documented type scale is declared (16/18/22/28/36)");
  ok(/--dv2-leading-body:\s*1\.5/.test(css), "body line-height token is 1.5 (documented type foundation)");
  ok(/--dv2-space-1:\s*4px/.test(css) && /--dv2-space-4:\s*16px/.test(css) && /--dv2-space-16:\s*64px/.test(css),
    "the 4px-based spacing scale is declared (4/16/64 sampled)");
  ok(/--dv2-accent:\s*#[0-9a-fA-F]{6}/.test(css) && (css.match(/--dv2-accent[a-z-]*:\s*#[0-9a-fA-F]{6}/g) || []).length <= 3,
    "exactly one accent colour family is declared alongside the neutral paper/ink palette");
  ok(["--dv2-state-available-ink", "--dv2-state-missing-ink", "--dv2-state-unavailable-ink",
    "--dv2-state-selected-ink"].every((t) => css.indexOf(t) !== -1),
    "semantic tokens exist for available/missing/unavailable/selected");
  ok(/--dv2-focus-width:\s*\d+px/.test(css) && /outline:\s*var\(--dv2-focus-width\)/.test(css),
    "a visible focus-ring token is declared and consumed");
  ok(/--dv2-font-pixel:/.test(css) && /pixel/.test(css.split("\n").slice(0, 60).join("\n")),
    "the pixel type role is documented in the stylesheet header (wordmark/labels/glyphs/selection/motion only)");

  /* ------------------------------------------------------------------ 5b. shell block + regime line
     build-graph node EOD_SHELL_SOURCE_STRIP, acceptance 1/2/3: the shell/tabs/source-strip rules live
     in their named desk_v2.css block, and the one-line regime context is rendered by a PURE formatter
     that copies declared values only (a missing store says why; nothing is invented). */
  section("5b. SHELL BLOCK DISCIPLINE + REGIME CONTEXT FORMATTER (EOD_SHELL_SOURCE_STRIP)");
  const shellBlockRe = /\/\* BLOCK: shell \*\/([\s\S]*?)\/\* END BLOCK: shell \*\//;
  const shellBlock = shellBlockRe.exec(css);
  ok(shellBlock !== null, "desk_v2.css declares the named '/* BLOCK: shell */' ... '/* END BLOCK: shell */' region");
  if (shellBlock) {
    const shellOwned = [".dv2-shell-row", ".dv2-brand", ".dv2-wordmark", ".dv2-tabs", ".dv2-tab", ".dv2-status",
      ".dv2-source-strip", ".dv2-strip-cell", ".dv2-term", ".dv2-coach", ".dv2-regime", ".dv2-skip",
      ".dv2-brief", ".dv2-next-action", ".dv2-hero"];
    const outsideBlock = shellOwned.filter((s) => css.indexOf(s) !== -1 && shellBlock[1].indexOf(s) === -1);
    ok(outsideBlock.length === 0, "every shell/tabs/source-strip/coach rule is declared inside that block (" +
      (outsideBlock.join(", ") || shellOwned.length + " shell selectors, all inside " + shellBlock[1].length + " chars)"));
  }

  const shellModule = (() => { try { return require(path.join(V2, "views", "shell.js")); } catch (e) { return null; } })();
  ok(shellModule !== null && typeof shellModule.regimeLineOf === "function",
    "views/shell.js exposes the pure regime-line formatter (regimeLineOf) for the one-line context");
  if (shellModule && typeof shellModule.regimeLineOf === "function") {
    const withStore = shellModule.regimeLineOf({ regime: { session: "2026-09-18", regime: "BEAR",
      substate: "DETERIORATION", breadth_above50: 37.9, provenance: "real", source: "history/regime.parquet" } });
    ok(/BEAR/.test(withStore.text) && /deterioration/.test(withStore.text) &&
      /breadth 37\.9% above the 50-day/.test(withStore.text) &&
      /\(source: regime store, 2026-09-18\)/.test(withStore.text),
      "the formatter renders the DECLARED regime, breadth and its source+session (" + JSON.stringify(withStore.text) + ")");
    const absent = shellModule.regimeLineOf({ regime: null });
    ok(/unavailable/.test(absent.text) && /regime store/.test(absent.text) && !/[0-9]/.test(absent.text) &&
      /\(source: none\)/.test(absent.text),
      "an absent regime store says WHY and claims no number (" + JSON.stringify(absent.text) + ")");
    const absentRecord = shellModule.regimeLineOf(null);
    ok(/unavailable/.test(absentRecord.text) && /regime store/.test(absentRecord.text),
      "a missing payload record renders the same reason instead of a fabricated market state");
    const partial = shellModule.regimeLineOf({ regime: { regime: "BEAR", substate: "DETERIORATION", session: "2026-09-18" } });
    ok(/breadth not declared/.test(partial.text) && !/%/.test(partial.text),
      "a partially declared regime states the absent field instead of inventing a breadth (" + JSON.stringify(partial.text) + ")");
  }

  /* ---------------------------------------------------------------- 6. built bundle + headless boot */
  section("6. BUILT BUNDLE: deterministic build, zero network, zero page errors, no legacy state");
  if (!fs.existsSync(BUNDLE)) {
    ok(fs.existsSync(BUILD_TOOL), "v2 build tool exists at tools/build_desk_v2.cjs");
    if (fs.existsSync(BUILD_TOOL)) {
      try {
        cp.execFileSync(process.execPath, [BUILD_TOOL], { cwd: SATMAPS, stdio: "pipe" });
        console.log("  [note] built the bundle for this test run via tools/build_desk_v2.cjs");
      } catch (e) {
        ok(false, "tools/build_desk_v2.cjs builds design/desk_v2/desk_v2.html (" + (e.message || e) + ")");
      }
    }
  }
  const bundle = read(BUNDLE);
  ok(bundle !== null, "the built bundle design/desk_v2/desk_v2.html exists");
  if (bundle !== null) {
    const bundleHits = LEGACY_TOKENS.filter((t) => bundle.indexOf(t) !== -1);
    ok(bundleHits.length === 0, "the built bundle references no legacy presentation file (" + (bundleHits.join(",") || "clean") + ")");
    const dupes = PERMITTED_PAYLOAD_STORES.filter((p) =>
      bundle.split(p.marker).length - 1 !== 1).map((p) => p.file + "=" + (bundle.split(p.marker).length - 1));
    ok(dupes.length === 0, "each audited payload store is inlined exactly once (" + (dupes.join(",") || "5 stores x1") + ")");
    ok((bundle.match(/<script[^>]+src="/g) || []).length === 0 &&
       (bundle.match(/<link[^>]+stylesheet/g) || []).length === 0,
      "the bundle is self-contained: no external script/link tag remains");
  }

  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; }
  catch (e) { chromium = null; }
  ok(chromium !== null, "playwright is available for the headless structure check");
  if (chromium && bundle !== null) {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const net = [], errs = [];
    page.on("request", (rq) => { if (!rq.url().startsWith("file://")) net.push(rq.url()); });
    page.on("pageerror", (e) => errs.push(e.message));
    const url = "file:///" + BUNDLE.split(path.sep).join("/");
    await page.goto(url, { waitUntil: "load" });
    let ready = true;
    try { await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 }); }
    catch (e) { ready = false; }
    ok(ready, "the built bundle reaches data-desk-v2-ready=true");
    ok(net.length === 0, "zero non-file network requests (" + net.length + ")");
    ok(errs.length === 0, "zero page errors (" + errs.length + (errs.length ? ": " + errs[0] : "") + ")");

    const state = await page.evaluate(() => ({
      namespaces: Object.keys(window.DeskV2 || {}),
      stores: typeof ((window.DeskV2 || {}).Store || {}).createStore,
      legacyState: typeof window.__RTS_STATE !== "undefined" || typeof window.__RTS_API !== "undefined",
      payloadGlobals: ["RTS", "RTS_METRICS", "RTS_HISTORIES", "RTS_OHLC", "RTS_EVENTS"].filter((g) => !!window[g]).length,
      tabs: Array.from(document.querySelectorAll('[role="tab"]')).map((n) => n.textContent.trim()),
      tablist: document.querySelectorAll('[role="tablist"]').length,
      sheets: document.styleSheets.length,
      bodyPx: getComputedStyle(document.body).fontSize,
      tabBox: (() => { const t = document.querySelector('[role="tab"]'); if (!t) return null; const b = t.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })()
    }));
    ok(state.stores === "function", "one v2 namespace exposes the store factory (window.DeskV2.Store.createStore): " +
      JSON.stringify(state.namespaces));
    ok(state.legacyState === false, "no legacy global presentation state exists in the v2 page (__RTS_STATE/__RTS_API absent)");
    ok(state.payloadGlobals === 5, "the five audited payload stores are loaded as data (" + state.payloadGlobals + "/5)");
    ok(state.tablist === 1 && state.tabs.length === 4 &&
      WORKSPACES.every((w) => state.tabs.join(" ").toLowerCase().indexOf(w) !== -1),
      "the shell renders one tablist with the four workspaces (" + state.tabs.join(" / ") + ")");
    ok(state.sheets === 1, "exactly one stylesheet is present (v2 css inlined): " + state.sheets);
    ok(state.bodyPx === "16px", "computed body text size is 16px (" + state.bodyPx + ")");
    ok(state.tabBox && state.tabBox.h >= 44 && state.tabBox.w >= 44,
      "workspace tab hit box is at least 44x44 (" + JSON.stringify(state.tabBox) + ")");

    const scoped = await page.evaluate(() => {
      const leaks = [];
      let rules = 0;
      for (const sheet of Array.from(document.styleSheets)) {
        let list;
        try { list = Array.from(sheet.cssRules); } catch (e) { leaks.push("unreadable stylesheet"); continue; }
        const walkRules = (rs) => rs.forEach((rule) => {
          if (rule.type === 4 && rule.cssRules) { walkRules(Array.from(rule.cssRules)); return; }
          if (rule.type !== 1) return;
          rules++;
          const sel = rule.selectorText || "";
          sel.split(",").forEach((one) => { if (one.indexOf(".desk-v2") === -1) leaks.push(sel); });
        });
        walkRules(list);
      }
      return { rules: rules, leaks: leaks.slice(0, 5) };
    });
    ok(scoped.rules > 0 && scoped.leaks.length === 0,
      "every live css rule is scoped under .desk-v2 (" + scoped.rules + " rules, " + (scoped.leaks.join(" | ") || "no leak") + ")");

    /* workspace tab drives the store; selection survives a display filter (SPEC 4.2) */
    const switched = await page.evaluate(() => {
      const api = (window.DeskV2 && window.DeskV2.app) || null;
      if (!api) return null;
      const t = Array.from(document.querySelectorAll('[role="tab"]')).filter((n) => /journal/i.test(n.textContent))[0];
      t.click();
      const afterSwitch = api.store.getState().presentation.workspace;
      api.store.dispatch({ type: "selection.changed", symbol: "BAFNAPH" });
      api.store.dispatch({ type: "filter.changed", query: "zzz", hiddenIds: ["BAFNAPH"] });
      const st = api.store.getState().presentation;
      const chip = document.querySelector("#dv2-chip");
      const showBtn = document.querySelector("#dv2-chip-show");
      return { afterSwitch: afterSwitch, symbol: st.selectedSymbol, filter: st.displayFilter.query, workspaceNow: st.workspace,
        chipHidden: chip ? chip.hidden : null, chipLabel: (document.querySelector("#dv2-chip-label") || {}).textContent || null,
        chipShowAction: showBtn ? showBtn.textContent : null };
    });
    ok(switched !== null, "the shell exposes no legacy state but its store is reachable for interaction checks");
    if (switched) {
      ok(switched.afterSwitch === "journal", "clicking a workspace tab dispatches workspace.changed (" + switched.afterSwitch + ")");
      ok(switched.symbol === "BAFNAPH", "a selection hidden by a display filter is NOT cleared (" + switched.symbol + ")");
      ok(switched.chipHidden === false && /hidden by/.test(String(switched.chipLabel)) &&
        /show selected/i.test(String(switched.chipShowAction)),
        "the hidden-selection disclosure chip renders with its show-selected action (" + switched.chipLabel + " / " + switched.chipShowAction + ")");
    }
    /* --------------------------------------------------------------------------------
       7. SHELL DESIGN GATES (orchestrator design review F1-F6,
          design/DESIGN_REVIEW_LOG_DESK_V2.md findings on node PRESENTATION_ADAPTER).
            F1 header chrome reflows: no two chrome boxes may intersect at 100/150/200% zoom
            F2 no developer chrome ships (mount note / boot internals / code-level notes)
            F3 one focal point: compact wordmark, desktop tab strip, filter inside its region
            F4 honest status line: labelled pairs, no duplicated label, values >= labels
            F5 plain language in the chrome; technical terms sit in coach-linkable elements
            F6 polish: centred stack, status on the wordmark line, ellipsised filter, equal cards
       -------------------------------------------------------------------------------- */
    section("7. SHELL DESIGN GATES (F1 reflow at 100/150/200% zoom, F2 no dev chrome, F3 focal point, F4 status line, F5 plain language, F6 polish)");

    const CHROME_SELECTORS = [".dv2-shell", ".dv2-shell-row", ".dv2-brand", ".dv2-wordmark", ".dv2-brand-sub",
      ".dv2-tabs", ".dv2-tab", ".dv2-tab-label", ".dv2-tab-hint", ".dv2-status", ".dv2-status-pair",
      ".dv2-status-key", ".dv2-status-value", ".dv2-source-strip", ".dv2-strip-cell", ".dv2-strip-value"];

    const measureChrome = (pg) => pg.evaluate((sels) => {
      const rootBox = document.querySelector("#dv2-shell");
      if (!rootBox) return { missing: true, boxes: 0, overlaps: ["no #dv2-shell element"] };
      const nodes = [];
      const seen = new Set();
      sels.forEach((s) => Array.from(rootBox.querySelectorAll(s)).forEach((n) => {
        if (seen.has(n)) return;
        seen.add(n);
        nodes.push(n);
      }));
      const boxes = nodes.map((n) => {
        const b = n.getBoundingClientRect();
        return { node: n, cls: String(n.className), text: (n.textContent || "").trim().slice(0, 22),
          left: b.left, top: b.top, right: b.right, bottom: b.bottom };
      }).filter((b) => b.right - b.left > 0.5 && b.bottom - b.top > 0.5);
      const isAncestor = (a, b) => a !== b && a.contains(b);
      const overlaps = [];
      for (let i = 0; i < boxes.length; i++) {
        for (let j = i + 1; j < boxes.length; j++) {
          const a = boxes[i], b = boxes[j];
          if (isAncestor(a.node, b.node) || isAncestor(b.node, a.node)) continue;
          const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
          const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
          if (ox > 1 && oy > 1) overlaps.push(a.cls + " '" + a.text + "' x " + b.cls + " '" + b.text + "' (" + Math.round(ox) + "x" + Math.round(oy) + "px)");
        }
      }
      return { missing: false, boxes: boxes.length, overlaps: overlaps.slice(0, 4) };
    }, CHROME_SELECTORS);

    async function gatePage(zoom, width, height, suffix) {
      const ctx = await browser.newContext({ viewport: { width: width, height: height } });
      const pg = await ctx.newPage();
      await pg.goto(url + (suffix || ""), { waitUntil: "load" });
      await pg.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
      if (zoom !== 1) await pg.evaluate((z) => { document.documentElement.style.zoom = z; }, zoom);
      await pg.waitForTimeout(80);
      return { ctx: ctx, pg: pg };
    }

    /* ---- F1: header + source strip reflow - no intersecting chrome boxes at 100/150/200% ---- */
    const reflowProbes = [[1, 1440, 900], [1, 1000, 780], [1.5, 1000, 780], [2, 1000, 780], [1, 420, 900]];
    for (const probe of reflowProbes) {
      const zoom = probe[0], width = probe[1], height = probe[2];
      const gate = await gatePage(zoom, width, height);
      const m = await measureChrome(gate.pg);
      ok(m.missing === false && m.boxes >= 10 && m.overlaps.length === 0,
        "F1 header/source-strip chrome reflows with no intersecting boxes at " + (zoom * 100) + "% zoom (" +
        width + "x" + height + "): " + m.boxes + " boxes measured, " + (m.overlaps.join(" | ") || "0 intersections"));
      await gate.ctx.close();
    }

    /* ---- F2: developer chrome never ships ---- */
    const gate1440 = await gatePage(1, 1440, 900);
    ok(bundle.indexOf("The workspace shell is mounted by") === -1,
      "F2 the built bundle carries no developer mount note ('The workspace shell is mounted by ...')");
    const shippedDevText = await gate1440.pg.evaluate(() => document.body.innerText);
    const DEV_PATTERNS = [/mounted by desk_v2\.js/i, /window\.DeskV2\.boot/, /desk_v2\.js/, /shell slice/i,
      /no metric is computed in this file/i, /mounted by \S+\.js/i];
    const devHit = DEV_PATTERNS.filter((rx) => rx.test(shippedDevText)).map((rx) => String(rx));
    ok(devHit.length === 0, "F2 the shipped page (no ?debug=1) shows no developer chrome (" +
      (devHit.join(", ") || "0 of " + DEV_PATTERNS.length + " dev-chrome patterns)"));
    const debugGate = await gatePage(1, 1440, 900, "?debug=1");
    const debugText = await debugGate.pg.evaluate(() => document.body.innerText);
    ok(/debug/i.test(debugText), "F2 the ?debug=1 gate still works (debug line appears only when asked for)");
    await debugGate.ctx.close();

    /* ---- F3: one focal point, compact wordmark, desktop tab strip, filter in its region ---- */
    const focal = await gate1440.pg.evaluate(() => {
      const wordmark = document.querySelector(".dv2-wordmark");
      const title = document.querySelector("#dv2-stage .dv2-panel:not([hidden]) .dv2-panel-title");
      const tabs = Array.from(document.querySelectorAll(".dv2-tab"));
      const input = document.querySelector("#dv2-search-input");
      const main = document.querySelector("#dv2-main");
      const stage = document.querySelector("#dv2-stage");
      const tops = tabs.map((t) => Math.round(t.getBoundingClientRect().top));
      return {
        wordmarkPx: wordmark ? parseFloat(getComputedStyle(wordmark).fontSize) : null,
        titlePx: title ? parseFloat(getComputedStyle(title).fontSize) : null,
        tabCount: tabs.length, tabRows: new Set(tops).size,
        mainExists: !!main,
        filterInRegion: !!(main && input && main.contains(input)),
        filterAboveStage: !!(input && stage && input.getBoundingClientRect().bottom <= stage.getBoundingClientRect().top + 1),
        tabsInsideHeader: !!(document.querySelector("#dv2-shell") && document.querySelector("#dv2-shell").contains(document.querySelector(".dv2-tabs")))
      };
    });
    ok(focal.wordmarkPx !== null && focal.wordmarkPx <= 24,
      "F3 the masthead is a compact wordmark, not the loudest thing (wordmark " + focal.wordmarkPx + "px <= 24px)");
    ok(focal.titlePx !== null && focal.wordmarkPx !== null && focal.titlePx > focal.wordmarkPx,
      "F3 the single focal point is the current workspace region (panel title " + focal.titlePx + "px outweighs the wordmark " + focal.wordmarkPx + "px)");
    ok(focal.tabCount === 4 && focal.tabRows === 1 && focal.tabsInsideHeader,
      "F3 the four workspace tabs form one compact horizontal strip in the shell (rows: " + focal.tabRows + ", tabs: " + focal.tabCount + ")");
    ok(focal.mainExists && focal.filterInRegion && focal.filterAboveStage,
      "F3 the display filter lives inside the region it filters (toolbar inside #dv2-main, above the workspace stage)");

    /* ---- F4: honest status line - labelled pairs, no duplicated label, values >= labels ---- */
    const statusInfo = await gate1440.pg.evaluate(() => {
      const status = document.querySelector("#dv2-status");
      const pairs = Array.from(document.querySelectorAll(".dv2-status-pair"));
      const keys = pairs.map((p) => {
        const k = p.querySelector(".dv2-status-key");
        return k ? k.textContent.trim() : null;
      });
      const text = status ? status.innerText : "";
      const lowered = text.toLowerCase();
      /* the five declared status labels may each appear exactly once - a duplicated label is a run-on */
      const duplicated = ["Mode", "Lens", "Metric", "Selected", "Motion"].filter((k) =>
        (lowered.match(new RegExp("\\b" + k.toLowerCase() + "\\b", "g")) || []).length > 1);
      const rects = pairs.map((p) => p.getBoundingClientRect());
      let minGap = null;
      for (let i = 1; i < rects.length; i++) {
        if (Math.abs(rects[i].top - rects[i - 1].top) < 4) {
          const gap = rects[i].left - rects[i - 1].right;
          if (minGap === null || gap < minGap) minGap = gap;
        }
      }
      const firstKey = pairs.length ? pairs[0].querySelector(".dv2-status-key") : null;
      const firstValue = pairs.length ? pairs[0].querySelector(".dv2-status-value") : null;
      return {
        pairs: pairs.length, keys: keys, text: text, duplicated: duplicated,
        minGap: minGap === null ? null : Math.round(minGap * 10) / 10,
        labelPx: firstKey ? parseFloat(getComputedStyle(firstKey).fontSize) : null,
        valuePx: firstValue ? parseFloat(getComputedStyle(firstValue).fontSize) : null
      };
    });
    ok(statusInfo.pairs === 5 && statusInfo.keys.join("|") === "Mode|Lens|Metric|Selected|Motion",
      "F4 the status line renders five labelled pairs (Mode|Lens|Metric|Selected|Motion): " + statusInfo.keys.join("|"));
    ok(statusInfo.duplicated.length === 0,
      "F4 no status label is repeated in the rendered status text (" + (statusInfo.duplicated.join(",") || "unique") + "): " + JSON.stringify(statusInfo.text.slice(0, 90)));
    ok(statusInfo.labelPx !== null && statusInfo.valuePx !== null && statusInfo.valuePx >= 14 && statusInfo.valuePx > statusInfo.labelPx,
      "F4 status labels are compact and values are >= 14px (label " + statusInfo.labelPx + "px < value " + statusInfo.valuePx + "px)");
    ok(statusInfo.minGap !== null && statusInfo.minGap >= 8,
      "F4 adjacent status pairs are visually separated (min gap " + statusInfo.minGap + "px >= 8px)");

    /* ---- F5: plain-language chrome + coach-linkable technical terms ---- */
    const chromeText = await gate1440.pg.evaluate(() => {
      const shell = document.querySelector("#dv2-shell");
      const main = document.querySelector("#dv2-main");
      const foot = document.querySelector("#dv2-foot");
      return [shell, main, foot].filter(Boolean).map((n) => n.innerText).join("\n");
    });
    const JARGON = ["survivorship", "V00D", "V05", "satmaps.screen-payload", "rs63_pp", "rts_data",
      "provenance", "point-in-time membership", "THIS IS NOT A POINT-IN-TIME UNIVERSE"];
    const jargonHits = JARGON.filter((t) => chromeText.toLowerCase().indexOf(t.toLowerCase()) !== -1);
    ok(jargonHits.length === 0, "F5 the shipped chrome (header + source strip + workspace + footer) carries no raw jargon or internal id (" +
      (jargonHits.join(", ") || "clean of " + JARGON.length + " tokens)"));
    ok(/not a point-in-time backtest universe/i.test(chromeText) && /top-4 stocks per industry/i.test(chromeText),
      "F5 the plain-language universe line is present (\"Universe: top-4 stocks per industry, frozen ... - not a point-in-time backtest universe\")");
    const capsRuns = chromeText.match(/\b[A-Z]{2,}(?: [A-Z][A-Z'\u2019-]*){3,}\b/g) || [];
    ok(capsRuns.length === 0, "F5 no all-caps sentence wall in the chrome (" +
      (capsRuns.length ? capsRuns.length + " all-caps runs, e.g. " + JSON.stringify(capsRuns[0].slice(0, 46)) : "0 all-caps sentences") + ")");
    const termInfo = await gate1440.pg.evaluate(() => {
      const shell = document.querySelector("#dv2-shell");
      const terms = Array.from(document.querySelectorAll(".dv2-term"));
      return {
        count: terms.length,
        allInShell: terms.length > 0 && terms.every((t) => shell && shell.contains(t)),
        names: terms.slice(0, 4).map((t) => (t.textContent || "").trim())
      };
    });
    ok(termInfo.count >= 4 && termInfo.allInShell,
      "F5 technical terms are coach-linkable elements in the chrome (" + termInfo.count + " controls, e.g. " + termInfo.names.join(" / ") + ")");
    const coachInteraction = await gate1440.pg.evaluate(() => {
      const term = document.querySelector("#dv2-shell .dv2-term");
      if (!term) return null;
      term.click();
      const coach = document.querySelector("#dv2-coach");
      const store = (window.DeskV2.app || {}).store;
      const dismissed = store ? Object.keys(store.getState().presentation.coachDismissed) : [];
      return { termId: term.getAttribute("data-dv2-term"), coachHidden: coach ? coach.hidden : null,
        coachText: coach ? coach.textContent.trim().slice(0, 200) : null, dismissed: dismissed };
    });
    ok(coachInteraction !== null && coachInteraction.coachHidden === false && coachInteraction.dismissed.length > 0,
      "F5 selecting a term opens the in-place Context Coach through the store (term '" +
      (coachInteraction ? coachInteraction.termId : "n/a") + "', coach.opened applied, hidden=" +
      (coachInteraction ? coachInteraction.coachHidden : "n/a") + ")");
    ok(coachInteraction !== null && /definition|means|reads|declared/i.test(String(coachInteraction.coachText)),
      "F5 the coach renders the term's plain-language definition (" + JSON.stringify(String(coachInteraction ? coachInteraction.coachText : "").slice(0, 80)) + ")");
    const coachAssertions = await gate1440.pg.evaluate(() => {
      const universe = document.querySelector('.dv2-term[data-dv2-term="universe"]');
      if (universe) universe.click();
      const coach = document.querySelector("#dv2-coach");
      const exact = coach ? coach.innerText : "";
      return { clicked: !!universe, hasRawDeclaration: /THIS IS NOT A POINT-IN-TIME UNIVERSE/.test(exact), len: exact.length };
    });
    ok(coachAssertions.clicked && coachAssertions.hasRawDeclaration,
      "F5 the exact source disclosure is preserved inside the coach (not softened, not on the chrome)");
    const measureCap = await gate1440.pg.evaluate(() => {
      const css = Array.from(document.styleSheets).map((s) => {
        try { return Array.from(s.cssRules).map((r) => r.cssText).join("\n"); } catch (e) { return ""; }
      }).join("\n");
      const token = /--dv2-strip-measure:\s*(\d+(?:\.\d+)?)ch/.exec(css);
      const blocks = Array.from(document.querySelectorAll("#dv2-shell .dv2-strip-value, #dv2-shell .dv2-strip-cell"));
      const probe = document.createElement("span");
      probe.style.cssText = "position:absolute;visibility:hidden;white-space:pre";
      const ref = document.querySelector("#dv2-shell .dv2-strip-value") || document.body;
      probe.style.font = getComputedStyle(ref).font;
      probe.textContent = "0".repeat(80);
      document.body.appendChild(probe);
      const eighty = probe.getBoundingClientRect().width;
      document.body.removeChild(probe);
      const widest = blocks.reduce((m, n) => Math.max(m, n.getBoundingClientRect().width), 0);
      return { tokenCh: token ? parseFloat(token[1]) : null, eighty: Math.round(eighty), widest: Math.round(widest),
        blocks: blocks.length, capped: blocks.every((n) => n.getBoundingClientRect().width <= eighty + 2) };
    });
    ok(measureCap.tokenCh !== null && measureCap.tokenCh <= 80 && measureCap.capped,
      "F5 the source strip caps its line measure at ~80 characters (token " + measureCap.tokenCh + "ch, widest block " +
      measureCap.widest + "px <= 80ch " + measureCap.eighty + "px across " + measureCap.blocks + " blocks)");
    const coachOff = await gate1440.pg.evaluate(() => {
      const close = document.querySelector("#dv2-coach-close");
      if (close) close.click();
      const coach = document.querySelector("#dv2-coach");
      return coach ? coach.hidden : null;
    });
    ok(coachOff === true, "F5 the coach is non-modal and closes again (" + coachOff + ")");

    /* ---- F6: polish - centred stack, status on the wordmark line, honest narrow layout ---- */
    const polish = await gate1440.pg.evaluate(() => {
      const main = document.querySelector("#dv2-main");
      const vw = document.documentElement.clientWidth;
      const mb = main ? main.getBoundingClientRect() : null;
      const wm = document.querySelector(".dv2-wordmark");
      const st = document.querySelector("#dv2-status");
      const wb = wm ? wm.getBoundingClientRect() : null;
      const sb = st ? st.getBoundingClientRect() : null;
      const input = document.querySelector("#dv2-search-input");
      return {
        main: !!main,
        centerDiff: mb ? Math.round(Math.abs((mb.left + mb.right) / 2 - vw / 2) * 10) / 10 : null,
        lineDiff: (wb && sb) ? Math.round(Math.abs((wb.top + wb.bottom) / 2 - (sb.top + sb.bottom) / 2) * 10) / 10 : null,
        placeholder: input ? input.placeholder : null,
        overflow: input ? getComputedStyle(input).textOverflow : null
      };
    });
    ok(polish.main && polish.centerDiff !== null && polish.centerDiff <= 2,
      "F6 the workspace stack is truly centred (" + polish.centerDiff + "px off the viewport centre)");
    ok(polish.lineDiff !== null && polish.lineDiff <= 8,
      "F6 the right status readout sits on the wordmark line, not floating (" + polish.lineDiff + "px vertical offset)");
    ok(typeof polish.placeholder === "string" && polish.placeholder.length <= 40 && polish.overflow === "ellipsis",
      "F6 the filter placeholder is short and ellipsises instead of clipping mid-sentence (" +
      JSON.stringify(polish.placeholder) + ", text-overflow: " + polish.overflow + ")");
    await gate1440.ctx.close();

    const narrowGate = await gatePage(1, 420, 900);
    const narrowCards = await narrowGate.pg.evaluate(() => {
      const tabs = Array.from(document.querySelectorAll(".dv2-tab"));
      const heights = tabs.map((t) => t.getBoundingClientRect().height);
      const tops = tabs.map((t) => Math.round(t.getBoundingClientRect().top));
      return { count: tabs.length, rows: new Set(tops).size,
        spread: heights.length ? Math.round((Math.max.apply(null, heights) - Math.min.apply(null, heights)) * 10) / 10 : null,
        heights: heights.map((h) => Math.round(h)) };
    });
    ok(narrowCards.count === 4 && narrowCards.rows > 1 && narrowCards.spread !== null && narrowCards.spread <= 1,
      "F6 the four workspace cards stack as equal-height cards on narrow-420 (" + narrowCards.rows + " rows, heights " +
      narrowCards.heights.join("/") + ", spread " + narrowCards.spread + "px)");
    const narrowOverflow = await narrowGate.pg.evaluate(() => {
      const doc = document.documentElement;
      const wide = Array.from(document.querySelectorAll("#dv2-shell *, #dv2-main *")).filter((n) => {
        const b = n.getBoundingClientRect();
        return b.width > 0 && (b.right > doc.clientWidth + 1 || b.left < -1);
      }).map((n) => String(n.className) || n.tagName);
      return { horizontalScroll: doc.scrollWidth > doc.clientWidth + 1, offenders: wide.slice(0, 4) };
    });
    ok(narrowOverflow.horizontalScroll === false && narrowOverflow.offenders.length === 0,
      "F6 no horizontal overflow on narrow-420 (" + (narrowOverflow.offenders.join(", ") || "nothing past the viewport edge") + ")");
    await narrowGate.ctx.close();

    /* --------------------------------------------------------------------------------
       8. SHELL COMPLETENESS GATES (build-graph node EOD_SHELL_SOURCE_STRIP)
            A a complete, honest source strip (SPEC 4.3) + the 56-64px desktop shell row
            B ONE plain-language regime line with its source (shell band)
            C exactly ONE keyboard-operable primary prompt that focuses the main region
            D F7 coach terms: tab-reachable, Enter/Space opens, Escape closes + returns focus,
              and the open coach never covers the main region
            E roving tablist: ArrowLeft/Right, Home/End, Enter/Space activation
            F a route change preserves the selected symbol and the comparison set
            G the skip-to-content link is the first focusable and targets the main region
       -------------------------------------------------------------------------------- */
    section("8. SHELL COMPLETENESS GATES (EOD_SHELL_SOURCE_STRIP: strip, regime line, prompt, F7 coach, roving tabs, route, skip link)");

    const shellCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const sp = await shellCtx.newPage();
    const spErrs = [];
    sp.on("pageerror", (e) => spErrs.push(e.message));
    await sp.goto(url, { waitUntil: "load" });
    await sp.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });

    /* ---- 8A: complete source strip + desktop shell row ---- */
    const stripGate = await sp.evaluate(() => {
      const strip = document.querySelector("#dv2-source-strip");
      const shell = document.querySelector("#dv2-shell");
      const row = document.querySelector("#dv2-shell-row");
      const cells = Array.from(document.querySelectorAll("#dv2-source-strip .dv2-strip-cell"));
      return {
        stripInShell: !!(strip && shell && shell.contains(strip)),
        labels: cells.map((c) => { const k = c.querySelector(".dv2-term"); return k ? k.textContent.trim() : null; }),
        values: cells.map((c) => { const v = c.querySelector(".dv2-strip-value"); return v ? v.textContent.trim() : null; }),
        terms: Array.from(document.querySelectorAll("#dv2-source-strip .dv2-term")).length,
        rowHeight: row ? Math.round(row.getBoundingClientRect().height) : null
      };
    });
    ok(stripGate.stripInShell && stripGate.terms === 7,
      "8A the source strip renders in the shell with one coach-linked label per cell (" + stripGate.terms + " controls)");
    const SPEC43_LABELS = ["Screen", "As of", "Universe", "Metric", "Version", "Source quality", "Availability"];
    ok(stripGate.labels.join("|") === SPEC43_LABELS.join("|"),
      "8A every SPEC 4.3 strip cell is present: mode/session/cohort basis/metric version/provenance/availability (" + stripGate.labels.join("|") + ")");
    ok(stripGate.values.every((v) => typeof v === "string" && v.length > 0 && v !== "\u2014"),
      "8A every declared strip value renders (no blank token): " + JSON.stringify(stripGate.values.map((v) => String(v).slice(0, 26))));
    ok(stripGate.rowHeight !== null && stripGate.rowHeight >= 56 && stripGate.rowHeight <= 64,
      "8A the desktop shell row is inside the declared 56-64px band (" + stripGate.rowHeight + "px)");

    const narrowShell = await (async () => {
      const nctx = await browser.newContext({ viewport: { width: 420, height: 900 } });
      const np = await nctx.newPage();
      await np.goto(url, { waitUntil: "load" });
      await np.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
      const out = await np.evaluate(() => {
        const shell = document.querySelector("#dv2-shell");
        const main = document.querySelector("#dv2-main");
        const doc = document.documentElement;
        return {
          shellBottom: shell ? Math.round(shell.getBoundingClientRect().bottom) : null,
          mainTop: main ? Math.round(main.getBoundingClientRect().top) : null,
          overflow: doc.scrollWidth > doc.clientWidth + 1
        };
      });
      await nctx.close();
      return out;
    })();
    ok(narrowShell.shellBottom !== null && narrowShell.mainTop !== null &&
      narrowShell.shellBottom <= narrowShell.mainTop + 1 && narrowShell.overflow === false,
      "8A on narrow-420 the shell wraps ABOVE the content with no horizontal overflow (shell bottom " +
      narrowShell.shellBottom + " <= main top " + narrowShell.mainTop + ")");

    /* ---- 8B: ONE plain-language regime line with its source ---- */
    const regimeGate = await sp.evaluate(() => {
      const node = document.querySelector("#dv2-regime");
      if (!node) return null;
      const main = document.querySelector("#dv2-main");
      const range = document.createRange();
      range.selectNodeContents(node);
      const rects = Array.from(range.getClientRects());
      /* AMENDED 2026-09-21 (review fix pass F10): the regime sentence now carries its declared date
         as a nowrap inline span, so a range over its contents returns one rect per inline run
         instead of one per line. "Exactly ONE rendered line" is therefore measured by the DISTINCT
         line tops of those rects - the same claim, held for markup that must not break a date. */
      const lineTops = Array.from(new Set(rects.map((r) => Math.round(r.top))));
      const cs = getComputedStyle(node);
      const lh = parseFloat(cs.lineHeight) || 0;
      return {
        text: node.textContent.trim(),
        inMain: !!(main && main.contains(node)),
        lines: lineTops.length,
        rects: rects.length,
        height: Math.round(node.getBoundingClientRect().height),
        lineHeight: Math.round(lh),
        newline: node.textContent.indexOf("\n") !== -1
      };
    });
    ok(regimeGate !== null && regimeGate.inMain,
      "8B the regime context line renders in the main region (#dv2-regime inside #dv2-main)");
    ok(regimeGate !== null && regimeGate.newline === false && regimeGate.lines === 1 &&
      regimeGate.height <= Math.ceil(regimeGate.lineHeight * 1.6),
      "8B the regime context is exactly ONE rendered line (" + (regimeGate ? regimeGate.lines + " distinct line top(s) from " +
      regimeGate.rects + " inline run(s), " + regimeGate.height + "px vs " + regimeGate.lineHeight + "px line-height" : "no #dv2-regime") + ")");
    const regimeText = regimeGate ? regimeGate.text : "";
    ok(/BEAR/.test(regimeText) && /deterioration/.test(regimeText) &&
      /breadth 37\.9% above the 50-day/.test(regimeText) && /\(source: regime store, 2026-09-18\)/.test(regimeText),
      "8B the line states the declared regime, sub-state, breadth and its source+session (" + JSON.stringify(regimeText) + ")");

    /* ---- 8C: exactly ONE primary prompt, >=44px, keyboard operable, focuses the main region ---- */
    const primary = await sp.evaluate(() => {
      const nodes = Array.from(document.querySelectorAll("[data-dv2-primary]"));
      const node = nodes[0] || null;
      const main = document.querySelector("#dv2-main");
      const hero = document.querySelector("#dv2-hero");
      const b = node ? node.getBoundingClientRect() : null;
      const ackControls = Array.from(document.querySelectorAll("#dv2-main button, #dv2-main a"))
        .filter((n) => /acknowledge|i understand|got it/i.test(n.textContent || ""))
        .map((n) => n.textContent.trim().slice(0, 40));
      return {
        count: nodes.length, tag: node ? node.tagName : null, id: node ? node.id : null,
        text: node ? node.textContent.trim() : null,
        inMain: !!(node && main && main.contains(node)),
        box: b ? { w: Math.round(b.width), h: Math.round(b.height) } : null,
        heroExists: !!hero, heroInMain: !!(hero && main && main.contains(hero)),
        stageText: (document.querySelector("#dv2-stage") || {}).innerText || "",
        ackControls: ackControls
      };
    });
    ok(primary.count === 1 && primary.tag === "BUTTON" && primary.inMain,
      "8C exactly ONE primary prompt exists, a button in the main region (" + primary.count + " found: " +
      primary.id + " '" + primary.text + "')");
    ok(primary.box !== null && primary.box.w >= 44 && primary.box.h >= 44,
      "8C the prompt is a visible >=44x44 target (" + JSON.stringify(primary.box) + ")");
    ok(primary.heroExists && primary.heroInMain,
      "8C the main region keeps #dv2-hero as the mount point the hero slice claims later");
    ok(primary.stageText.trim().length > 60 && primary.ackControls.length === 0,
      "8C no blank acknowledgment wall gates the content (workspace text present, " + primary.ackControls.length + " ack control(s))");

    await sp.evaluate(() => { const n = document.querySelector("[data-dv2-primary]"); if (n) n.focus(); });
    const promptFocused = await sp.evaluate(() => (document.activeElement ? document.activeElement.id : null));
    await sp.keyboard.press("Enter");
    const promptResult = await sp.evaluate(() => {
      const a = document.activeElement;
      const main = document.querySelector("#dv2-main");
      return { activeId: a ? a.id : null, inMain: !!(a && main && main.contains(a)),
        workspace: window.DeskV2.app.store.getState().presentation.workspace };
    });
    ok(promptFocused === primary.id, "8C the prompt takes keyboard focus (" + promptFocused + ")");
    ok(promptResult.activeId === "dv2-hero" && promptResult.inMain,
      "8C Enter on the prompt moves focus into the main region (" + promptResult.activeId + ")");

    /* ---- 8D: F7 - coach terms are tab-reachable, keyboard-openable, Esc returns focus ---- */
    /* The strip terms live in the shell header while the walk starts on #dv2-hero, so a Tab press
       sequence has to cross the whole workspace and wrap before it reaches them: this is a
       REACHABILITY probe, not a count. Every surface conversion that adds a control to the desk (the
       P1 inspector tray opener, the P2 decisions-drawer opener) moves the first term one press further
       - the bound was 24 when the strip landed and is deliberately generous from here on. */
    const STRIP_TAB_WALK_MAX = 40;
    let termReached = null;
    for (let i = 0; i < STRIP_TAB_WALK_MAX && !termReached; i++) {
      await sp.keyboard.press("Tab");
      const info = await sp.evaluate(() => {
        const a = document.activeElement;
        const cs = a ? getComputedStyle(a) : null;
        return { term: a && a.getAttribute ? a.getAttribute("data-dv2-term") : null,
          id: a ? a.id : null,
          outline: cs ? cs.outlineWidth : null, outlineStyle: cs ? cs.outlineStyle : null };
      });
      if (info.term) termReached = Object.assign({ tabs: i + 1 }, info);
    }
    ok(termReached !== null,
      "8D a source-strip coach term is reached by Tab alone (term '" + (termReached ? termReached.term : "none") +
      "' after " + (termReached ? termReached.tabs : "-") + " Tab press(es))");
    ok(termReached !== null && termReached.outlineStyle !== "none" && parseFloat(termReached.outline) >= 2,
      "8D the focused term draws a full-target focus ring (outline " +
      (termReached ? termReached.outline + " " + termReached.outlineStyle : "none") + ")");
    const termBox = await sp.evaluate(() => {
      const a = document.activeElement;
      const b = a ? a.getBoundingClientRect() : null;
      return b ? { w: Math.round(b.width), h: Math.round(b.height) } : null;
    });
    ok(termBox !== null && termBox.w >= 24 && termBox.h >= 16 && termBox.h <= 64,
      "8D the term keeps a text-sized hit area inside the reading line (" + JSON.stringify(termBox) + ")");

    await sp.keyboard.press("Enter");
    const coachOpen = await sp.evaluate(() => {
      const coach = document.querySelector("#dv2-coach");
      const a = document.activeElement;
      const dismissed = window.DeskV2.app.store.getState().presentation.coachDismissed;
      return {
        hidden: coach ? coach.hidden : null,
        term: a ? a.getAttribute("data-dv2-term") : null,
        label: (document.querySelector("#dv2-coach-term") || {}).textContent || "",
        body: (document.querySelector("#dv2-coach-body") || {}).textContent || "",
        openTerms: Object.keys(dismissed).filter((k) => dismissed[k] === false)
      };
    });
    ok(coachOpen.hidden === false && coachOpen.openTerms.length >= 1 && coachOpen.body.length > 40,
      "8D Enter on the focused term opens the in-place non-modal coach through the store (" +
      JSON.stringify(coachOpen.label) + ", coach.opened applied, hidden=" + coachOpen.hidden + ")");
    const coachGeometry = await sp.evaluate(() => {
      const coach = document.querySelector("#dv2-coach");
      const main = document.querySelector("#dv2-main");
      const c = coach.getBoundingClientRect(), m = main.getBoundingClientRect();
      return {
        overlapX: Math.round(Math.min(c.right, m.right) - Math.max(c.left, m.left)),
        overlapY: Math.round(Math.min(c.bottom, m.bottom) - Math.max(c.top, m.top)),
        position: getComputedStyle(coach).position,
        flow: getComputedStyle(coach).display
      };
    });
    ok(coachGeometry.overlapX <= 1 || coachGeometry.overlapY <= 1,
      "8D the open coach does not cover the main region's content (overlap " + coachGeometry.overlapX + "x" +
      coachGeometry.overlapY + "px, position: " + coachGeometry.position + ")");

    await sp.keyboard.press("Escape");
    const afterEscape = await sp.evaluate(() => {
      const coach = document.querySelector("#dv2-coach");
      const a = document.activeElement;
      return { hidden: coach ? coach.hidden : null,
        activeTerm: a && a.getAttribute ? a.getAttribute("data-dv2-term") : null };
    });
    ok(afterEscape.hidden === true, "8D Escape closes the coach (hidden=" + afterEscape.hidden + ")");
    ok(afterEscape.activeTerm !== null && afterEscape.activeTerm === coachOpen.term,
      "8D Escape RETURNS FOCUS to the term that opened it (" + afterEscape.activeTerm + ")");

    let termTwo = null;
    for (let i = 0; i < 8 && !termTwo; i++) {
      await sp.keyboard.press("Tab");
      const info = await sp.evaluate(() => {
        const a = document.activeElement;
        return { term: a && a.getAttribute ? a.getAttribute("data-dv2-term") : null };
      });
      if (info.term) termTwo = info.term;
    }
    await sp.keyboard.press("Space");
    const coachTwo = await sp.evaluate(() => {
      const coach = document.querySelector("#dv2-coach");
      return { hidden: coach ? coach.hidden : null,
        label: (document.querySelector("#dv2-coach-term") || {}).textContent || "" };
    });
    ok(termTwo !== null && coachTwo.hidden === false,
      "8D Space also opens the coach on the focused term ('" + termTwo + "' -> " + JSON.stringify(coachTwo.label) + ")");
    await sp.keyboard.press("Escape");

    /* ---- 8E: roving tablist (ArrowLeft/Right, Home/End, Enter/Space activation) ---- */
    const rove = async (key) => {
      await sp.keyboard.press(key);
      return sp.evaluate(() => {
        const a = document.activeElement;
        const tabs = Array.from(document.querySelectorAll("#dv2-tabs .dv2-tab"));
        return {
          active: a ? a.id : null,
          selected: tabs.filter((t) => t.getAttribute("aria-selected") === "true").map((t) => t.id),
          tabbable: tabs.filter((t) => t.getAttribute("tabindex") === "0").map((t) => t.id),
          workspace: window.DeskV2.app.store.getState().presentation.workspace
        };
      });
    };
    await sp.evaluate(() => { const t = document.querySelector("#dv2-tab-desk"); if (t) t.focus(); });
    const rRight = await rove("ArrowRight");
    ok(rRight.active === "dv2-tab-research" && rRight.selected.join(",") === "dv2-tab-research" && rRight.workspace === "research",
      "8E ArrowRight moves the roving focus and activates the next workspace (" + rRight.active + " / " + rRight.workspace + ")");
    const rEnd = await rove("End");
    ok(rEnd.active === "dv2-tab-journal" && rEnd.workspace === "journal",
      "8E End moves to the last tab (" + rEnd.active + ")");
    const rHome = await rove("Home");
    ok(rHome.active === "dv2-tab-desk" && rHome.workspace === "desk",
      "8E Home moves to the first tab (" + rHome.active + ")");
    const rLeft = await rove("ArrowLeft");
    ok(rLeft.active === "dv2-tab-journal" && rLeft.workspace === "journal",
      "8E ArrowLeft wraps to the last tab (" + rLeft.active + ")");
    ok(rLeft.tabbable.length === 1 && rLeft.tabbable[0] === rLeft.active,
      "8E exactly one tab is in the tab order - the active one (" + rLeft.tabbable.join(",") + ")");

    await sp.evaluate(() => { const t = document.querySelector("#dv2-tab-practice"); if (t) t.focus(); });
    await sp.keyboard.press("Enter");
    const enterTab = await sp.evaluate(() => ({ workspace: window.DeskV2.app.store.getState().presentation.workspace }));
    ok(enterTab.workspace === "practice", "8E Enter activates the focused workspace tab (" + enterTab.workspace + ")");
    await sp.evaluate(() => { const t = document.querySelector("#dv2-tab-research"); if (t) t.focus(); });
    await sp.keyboard.press("Space");
    const spaceTab = await sp.evaluate(() => ({ workspace: window.DeskV2.app.store.getState().presentation.workspace }));
    ok(spaceTab.workspace === "research", "8E Space activates the focused workspace tab (" + spaceTab.workspace + ")");

    await sp.evaluate(() => { const n = document.querySelector("[data-dv2-primary]"); if (n) n.focus(); });
    await sp.keyboard.press("Enter");
    const promptCross = await sp.evaluate(() => ({
      workspace: window.DeskV2.app.store.getState().presentation.workspace,
      activeId: document.activeElement ? document.activeElement.id : null
    }));
    ok(promptCross.workspace === "desk" && promptCross.activeId === "dv2-hero",
      "8E the prompt is reachable from another workspace and lands focus on the desk hero (" +
      promptCross.workspace + " / " + promptCross.activeId + ")");

    /* ---- 8F: a route change preserves the selected symbol and the comparison set ---- */
    const beforeRoute = await sp.evaluate(() => {
      const st = window.DeskV2.app.store;
      st.dispatch({ type: "selection.changed", symbol: "BAFNAPH" });
      st.dispatch({ type: "compare.toggled", symbol: "SANSERA" });
      const p = st.getState().presentation;
      return { symbol: p.selectedSymbol, compare: p.compareIds.slice(), workspace: p.workspace };
    });
    await sp.click("#dv2-tab-journal");
    const afterRoute = await sp.evaluate(() => {
      const p = window.DeskV2.app.store.getState().presentation;
      const tabs = Array.from(document.querySelectorAll("#dv2-tabs .dv2-tab"));
      return { symbol: p.selectedSymbol, compare: p.compareIds.slice(), workspace: p.workspace,
        focused: document.activeElement ? document.activeElement.id : null,
        tabbable: tabs.filter((t) => t.getAttribute("tabindex") === "0").map((t) => t.id),
        selectedCell: (document.querySelector("#dv2-selected") || {}).textContent || "" };
    });
    ok(beforeRoute.symbol === "BAFNAPH" && afterRoute.symbol === "BAFNAPH",
      "8F a route change preserves the selected symbol (" + afterRoute.symbol + ")");
    ok(afterRoute.compare.join("|") === beforeRoute.compare.join("|") &&
      afterRoute.compare.filter(Boolean).length === 1,
      "8F a route change preserves the comparison set (" + afterRoute.compare.join("|") + ")");
    ok(afterRoute.workspace === "journal" && afterRoute.focused === "dv2-tab-journal" &&
      afterRoute.tabbable.join(",") === "dv2-tab-journal",
      "8F the activated tab keeps focus and stays the only tab in the tab order (" + afterRoute.focused + ")");
    ok(afterRoute.selectedCell.indexOf("BAFNAPH") !== -1,
      "8F the status readout follows the preserved selection (" + JSON.stringify(afterRoute.selectedCell) + ")");

    /* ---- 8G: skip-to-content link (first focusable, targets the main region) ---- */
    const skip = await sp.evaluate(() => {
      const link = document.querySelector(".dv2-skip");
      const main = document.querySelector("#dv2-main");
      const all = Array.from(document.querySelectorAll("a[href], button, input, select, textarea, [tabindex]"));
      const focusables = all.filter((n) => !n.disabled && n.tabIndex >= 0 && n.offsetParent !== null &&
        getComputedStyle(n).visibility !== "hidden" && getComputedStyle(n).display !== "none");
      return {
        exists: !!link, href: link ? link.getAttribute("href") : null,
        text: link ? link.textContent.trim() : null,
        isFirst: !!link && focusables.length > 0 && focusables[0] === link,
        firstFound: focusables.length ? (focusables[0].id || String(focusables[0].className)) : "none",
        targetsMain: !!(main && link && link.getAttribute("href") === "#dv2-main"),
        mainTabIndex: main ? main.getAttribute("tabindex") : null
      };
    });
    ok(skip.exists && skip.targetsMain,
      "8G a skip-to-content link exists and targets the main region (" + JSON.stringify(skip.text) + " -> " + skip.href + ")");
    ok(skip.isFirst, "8G the skip link is the FIRST focusable element on the page (first was " + skip.firstFound + ")");
    ok(skip.mainTabIndex === "-1", "8G the main region is focusable as the skip target (tabindex=" + skip.mainTabIndex + ")");
    await sp.evaluate(() => { const l = document.querySelector(".dv2-skip"); if (l) l.focus(); });
    await sp.keyboard.press("Enter");
    const skipResult = await sp.evaluate(() => ({
      activeId: document.activeElement ? document.activeElement.id : null,
      hash: window.location.hash
    }));
    ok(skipResult.activeId === "dv2-main" || skipResult.hash === "#dv2-main",
      "8G activating the skip link lands on the main region (" + JSON.stringify(skipResult) + ")");

    ok(spErrs.length === 0, "8. the shell gate interactions raised zero page errors (" + spErrs.length +
      (spErrs.length ? ": " + spErrs[0] : "") + ")");
    await shellCtx.close();

    /* --------------------------------------------------------------------------------
       9. SHELL FIX PASS (design review findings F9-F13 on node EOD_SHELL_SOURCE_STRIP)
          F9  narrow/200% fold order: the brief band renders ABOVE the source strip, the strip
              collapses into a labelled disclosure, the primary action and the regime line sit
              inside the 420x900 / 200%-zoom bands, and the reordered bands keep tab order in
              visual order while nothing non-interactive is Tab-reachable
          F10 dates never break inside a token (verbatim glyphs, nowrap span, one line box)
          F11 status separators render as ::before on non-first pairs only (no trailing bar)
          F12 copy: "industries" throughout the brief, plus a concrete short brief note
          F13 no non-interactive element is Tab-reachable; #dv2-hero/#dv2-main tabindex=-1
       -------------------------------------------------------------------------------- */
    section("9. SHELL FIX PASS (F9 fold order, F10 date tokens, F11 separators, F12 copy, F13 tab reachability)");

    /* ---- 9A: F9 - the 420x900 fold reads wordmark, tabs, brief (regime + prompt + button) ---- */
    const foldCtx = await browser.newContext({ viewport: { width: 420, height: 900 } });
    const fp = await foldCtx.newPage();
    const fpErrs = [];
    fp.on("pageerror", (e) => fpErrs.push(e.message));
    await fp.goto(url, { waitUntil: "load" });
    await fp.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });

    const fold = await fp.evaluate(() => {
      const box = (sel) => {
        const n = document.querySelector(sel);
        if (!n) return null;
        const b = n.getBoundingClientRect();
        return { top: Math.round(b.top), bottom: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height) };
      };
      const strip = document.querySelector("#dv2-source-strip");
      const toggle = document.querySelector("#dv2-strip-toggle");
      const body = document.querySelector("#dv2-strip-body");
      const brief = document.querySelector("#dv2-brief");
      const stops = Array.from(document.querySelectorAll("a[href], button, input, select, textarea, summary, [tabindex]"))
        .filter((n) => n.tabIndex >= 0 && !n.disabled && n.getClientRects().length > 0);
      const dateTokens = Array.from(document.querySelectorAll("#dv2-shell .dv2-nb, #dv2-main .dv2-nb")).map((n) => {
        const range = document.createRange();
        range.selectNodeContents(n);
        return { text: n.textContent, lines: range.getClientRects().length, whiteSpace: getComputedStyle(n).whiteSpace };
      }).filter((t) => t.lines > 0);
      return {
        wordmark: box(".dv2-wordmark"), tabs: box("#dv2-tabs"), brief: box("#dv2-brief"),
        regime: box("#dv2-regime"), next: box("#dv2-next-action"),
        strip: box("#dv2-source-strip"), headline: box("#dv2-strip-headline"), stripBody: box("#dv2-strip-body"),
        stripCollapsed: strip ? strip.getAttribute("data-dv2-collapsed") : null,
        bodyDisplay: body ? getComputedStyle(body).display : null,
        headlineDisplay: document.querySelector("#dv2-strip-headline")
          ? getComputedStyle(document.querySelector("#dv2-strip-headline")).display : null,
        toggle: toggle ? {
          tag: toggle.tagName, expanded: toggle.getAttribute("aria-expanded"),
          controls: toggle.getAttribute("aria-controls"), label: toggle.textContent.trim(),
          w: Math.round(toggle.getBoundingClientRect().width), h: Math.round(toggle.getBoundingClientRect().height),
          inBrief: !!(brief && brief.contains(toggle))
        } : null,
        stripStops: stops.filter((n) => strip && strip.contains(n)).map((n) => n.id || String(n.className)),
        stopTops: stops.map((n) => ({ id: n.id || String(n.className).slice(0, 22), top: Math.round(n.getBoundingClientRect().top) })),
        dateTokens: dateTokens
      };
    });
    ok(fold.next !== null && fold.next.top < 900 && fold.next.bottom > fold.next.top,
      "F9 the one primary action is inside the first 420x900 screenful (Explore top " +
      (fold.next ? fold.next.top + "px < 900px, bottom " + fold.next.bottom + "px" : "not found") + ")");
    ok(fold.wordmark !== null && fold.tabs !== null && fold.regime !== null &&
      fold.wordmark.top < fold.tabs.top && fold.tabs.top < fold.regime.top,
      "F9 the first screenful reads wordmark -> tabs -> brief regime line (tops " +
      [fold.wordmark, fold.tabs, fold.regime].map((b) => (b ? b.top : "n/a")).join(" < ") + ")");
    ok(fold.brief !== null && fold.strip !== null && fold.brief.bottom <= fold.strip.top + 1,
      "F9 the brief band renders ABOVE the source strip on narrow (brief bottom " +
      (fold.brief ? fold.brief.bottom : "n/a") + "px <= strip top " + (fold.strip ? fold.strip.top : "n/a") + "px)");
    ok(fold.stripCollapsed === "true" && fold.bodyDisplay === "none" && fold.headlineDisplay !== "none" &&
      fold.headline !== null && fold.headline.h > 0,
      "F9 the narrow strip collapses into a one-line summary (data-dv2-collapsed=" + fold.stripCollapsed +
      ", body display " + fold.bodyDisplay + ", headline display " + fold.headlineDisplay + ")");
    ok(fold.toggle !== null && fold.toggle.tag === "BUTTON" && fold.toggle.controls === "dv2-strip-body" &&
      fold.toggle.expanded === "false" && fold.toggle.inBrief && fold.toggle.w >= 44 && fold.toggle.h >= 44,
      "F9 the strip disclosure is a >=44px button in visual order whose aria state matches the collapsed band (" +
      JSON.stringify(fold.toggle) + ")");
    ok(fold.stripStops.length === 0,
      "F9 the collapsed strip contributes no Tab stop on narrow, so the reorder cannot break reading order (" +
      (fold.stripStops.join(", ") || "0 tab stops inside the strip") + ")");
    ok(fold.stopTops.every((s, i) => i === 0 || s.top >= fold.stopTops[i - 1].top - 1),
      "F9 the narrow tab order matches visual order (DOM order tops: " +
      fold.stopTops.map((s) => s.top).join(" -> ") + ")");

    /* the skip link still lands on the workspace region inside the fold: #dv2-main is flattened there
       (display: contents, so the strip can travel below the brief) and a flattened element cannot take
       focus, so the region's first band is the programmatic landing point (8G keeps its desktop form) */
    const foldSkipTarget = await fp.evaluate(() => {
      const main = document.querySelector("#dv2-main");
      const brief = document.querySelector("#dv2-brief");
      return { mainDisplay: getComputedStyle(main).display,
        briefTabIndex: brief ? brief.getAttribute("tabindex") : null };
    });
    await fp.evaluate(() => { const l = document.querySelector(".dv2-skip"); if (l) l.focus(); });
    await fp.keyboard.press("Enter");
    const foldSkipResult = await fp.evaluate(() => ({
      activeId: document.activeElement ? document.activeElement.id : null, hash: window.location.hash
    }));
    ok(foldSkipTarget.mainDisplay === "contents" && foldSkipTarget.briefTabIndex === "-1" &&
      (foldSkipResult.activeId === "dv2-brief" || foldSkipResult.activeId === "dv2-main"),
      "F9 the skip link still lands on the workspace region inside the fold (#dv2-main display " +
      foldSkipTarget.mainDisplay + ", focus -> " + JSON.stringify(foldSkipResult) + ")");
    ok(foldSkipResult.hash === "#dv2-main",
      "F9 the skip link's declared fragment target is unchanged inside the fold (" + foldSkipResult.hash + ")");

    /* the toggle expands the full declared strip, and the reordered band stays ordered */
    await fp.evaluate(() => { const t = document.querySelector("#dv2-strip-toggle"); if (t) t.click(); });
    const expandedStrip = await fp.evaluate(() => {
      const body = document.querySelector("#dv2-strip-body");
      const strip = document.querySelector("#dv2-source-strip");
      const toggle = document.querySelector("#dv2-strip-toggle");
      const terms = Array.from(document.querySelectorAll("#dv2-source-strip .dv2-term")).filter((n) => n.getClientRects().length > 0);
      const tops = terms.map((n) => Math.round(n.getBoundingClientRect().top));
      return {
        display: body ? getComputedStyle(body).display : null,
        collapsed: strip ? strip.getAttribute("data-dv2-collapsed") : null,
        expanded: toggle ? toggle.getAttribute("aria-expanded") : null,
        label: toggle ? toggle.textContent.trim() : null,
        terms: terms.length,
        ordered: tops.every((t, i) => i === 0 || t >= tops[i - 1] - 1),
        headline: document.querySelector("#dv2-strip-headline")
          ? getComputedStyle(document.querySelector("#dv2-strip-headline")).display : null,
        dateTokens: Array.from(document.querySelectorAll("#dv2-source-strip .dv2-nb")).map((n) => {
          const range = document.createRange();
          range.selectNodeContents(n);
          return { text: n.textContent, lines: range.getClientRects().length, whiteSpace: getComputedStyle(n).whiteSpace };
        }).filter((t) => t.lines > 0)
      };
    });
    ok(expandedStrip.display !== "none" && expandedStrip.collapsed === null && expandedStrip.expanded === "true" &&
      expandedStrip.terms === 7 && expandedStrip.headline === "none",
      "F9 the disclosure expands the full source strip (7 declared cells, aria-expanded=" + expandedStrip.expanded +
      ", label " + JSON.stringify(expandedStrip.label) + ")");
    ok(expandedStrip.ordered,
      "F9 the expanded strip's own coach terms keep DOM order == visual order (all 7 in top-to-bottom order)");

    /* ---- 9B: F10 - dates never break inside a token ---- */
    const dateTokenShape = /^\d{4}-\d{2}(?:-\d{2})?$/;
    ok(fold.dateTokens.length >= 1 && fold.dateTokens.every((t) => dateTokenShape.test(t.text) &&
      t.text.indexOf("-") !== -1 && t.text.indexOf("\u2011") === -1 && t.lines === 1 && t.whiteSpace === "nowrap"),
      "F10 the regime line's date renders verbatim inside a nowrap token with one line box on narrow (" +
      JSON.stringify(fold.dateTokens) + ")");
    ok(expandedStrip.dateTokens.length >= 2 && expandedStrip.dateTokens.every((t) => dateTokenShape.test(t.text) &&
      t.lines === 1 && t.whiteSpace === "nowrap"),
      "F10 the source strip's declared dates (as-of + universe row) never break inside a token (" +
      JSON.stringify(expandedStrip.dateTokens) + ")");

    /* ---- 9C: F9 - the 200% zoom band (same CSS-zoom technique as the F1 reflow probes) ---- */
    const zctx = await browser.newContext({ viewport: { width: 1000, height: 780 } });
    const zp = await zctx.newPage();
    await zp.goto(url, { waitUntil: "load" });
    await zp.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    await zp.evaluate((z) => { document.documentElement.style.zoom = z; }, 2);
    await zp.waitForTimeout(80);
    const zoomFold = await zp.evaluate(() => {
      const box = (sel) => {
        const n = document.querySelector(sel);
        if (!n) return null;
        const b = n.getBoundingClientRect();
        return { top: Math.round(b.top), bottom: Math.round(b.bottom) };
      };
      return {
        zoom: getComputedStyle(document.documentElement).zoom,
        row: box("#dv2-shell-row"), brief: box("#dv2-brief"), regime: box("#dv2-regime"),
        next: box("#dv2-next-action"), strip: box("#dv2-source-strip"),
        containerW: Math.round(document.querySelector("#dv2-root").getBoundingClientRect().width)
      };
    });
    ok(zoomFold.regime !== null && zoomFold.regime.top < 780,
      "F9 at 200% zoom the regime line sits inside the capture band (regime top " +
      (zoomFold.regime ? zoomFold.regime.top : "n/a") + "px < 780px; zoomed rect space, " + zoomFold.zoom +
      ", folded layout width " + Math.round(zoomFold.containerW / 2) + "px)");
    ok(zoomFold.brief !== null && zoomFold.strip !== null && zoomFold.brief.bottom <= zoomFold.strip.top + 1,
      "F9 at 200% zoom the brief band still renders above the source strip (brief bottom " +
      (zoomFold.brief ? zoomFold.brief.bottom : "n/a") + "px <= strip top " + (zoomFold.strip ? zoomFold.strip.top : "n/a") + "px)");

    /* ---- 9D: F11 - status separators are ::before on non-first pairs (never trailing) ---- */
    const statusAfterRules = [];
    const afterRe = /([^{}]*\.dv2-status-pair[^{}]*::after[^{}]*)\{([^{}]*)\}/g;
    let afterMatch;
    while ((afterMatch = afterRe.exec(stripped)) !== null) {
      statusAfterRules.push({ sel: afterMatch[1].trim(), body: afterMatch[2].trim() });
    }
    const trailingBars = statusAfterRules.filter((r) => /content\s*:/.test(r.body) || /background/.test(r.body) || /width\s*:/.test(r.body));
    ok(trailingBars.length === 0,
      "F11 no rule paints a trailing ::after separator on a status pair (" + statusAfterRules.length +
      " ::after rule(s), " + (trailingBars.map((r) => r.sel).join(" | ") || "none paints a bar") + ")");
    ok(/\.dv2-status-pair:not\(:first-child\)::before/.test(css),
      "F11 the status band draws its separator as ::before on non-first pairs only (a wrapped line cannot end with a bar)");
    const sepInfo = await zp.evaluate(() => {
      const pairs = Array.from(document.querySelectorAll(".dv2-status-pair"));
      const rows = pairs.map((p, i) => {
        const after = getComputedStyle(p, "::after");
        const before = getComputedStyle(p, "::before");
        return { i: i, afterContent: after.content, afterWidth: after.width, afterBg: after.backgroundColor,
          beforeContent: before.content, beforeWidth: before.width, top: Math.round(p.getBoundingClientRect().top) };
      });
      return { count: rows.length, rows: rows };
    });
    ok(sepInfo.count === 5 &&
      sepInfo.rows.every((r) => (r.afterContent === "none" || r.afterContent === "normal")),
      "F11 no status pair can paint a trailing ::after bar (checked at 200% zoom, where the band wraps): " +
      sepInfo.rows.map((r) => r.afterContent + "/" + r.afterWidth).join(" "));
    await zctx.close();

    /* ---- 9E: F12 - copy: "industries" in the brief, a concrete short note ---- */
    const fctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const fg = await fctx.newPage();
    await fg.goto(url, { waitUntil: "load" });
    await fg.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    /* F11 (runtime, 1440): the bar is a ::before on the non-first pairs only; no ::after bar exists */
    const sepBars = await fg.evaluate(() => Array.from(document.querySelectorAll(".dv2-status-pair")).map((p) => {
      const before = getComputedStyle(p, "::before");
      const after = getComputedStyle(p, "::after");
      return { before: before.content, beforeW: before.width, after: after.content };
    }));
    ok(sepBars.length === 5 && sepBars.every((r) => r.after === "none" || r.after === "normal") &&
      sepBars[0].before === "none" && sepBars.slice(1).every((r) => r.before !== "none" && parseFloat(r.beforeW) >= 1),
      "F11 the separator bar renders as ::before on the non-first status pairs only, with no trailing ::after (" +
      sepBars.map((r) => r.before + "/" + r.beforeW).join(" ") + ")");
    const copy = await fg.evaluate(() => ({
      agenda: (document.querySelector("#dv2-agenda") || {}).textContent || "",
      note: (document.querySelector("#dv2-brief-note") || {}).textContent || "",
      brief: (document.querySelector("#dv2-brief") || {}).innerText || "",
      prompt: (document.querySelector("#dv2-next-action") || {}).textContent || ""
    }));
    ok(/industr(y|ies)/i.test(copy.agenda) && !/\bgroups?\b/i.test(copy.agenda) && !/\bgroups?\b/i.test(copy.brief),
      "F12 the prompt and agenda are unified on 'industries' (agenda " + JSON.stringify(copy.agenda.slice(0, 80)) + ")");
    ok(/industr(y|ies)/i.test(copy.prompt),
      "F12 the primary action still names the industries step (" + JSON.stringify(copy.prompt) + ")");
    ok(copy.note.length > 10 && copy.note.length <= 90 && !/acknowledg/i.test(copy.note) && !/nothing to\b/i.test(copy.note),
      "F12 the vague acknowledgment sentence is replaced by one concrete short note (" + JSON.stringify(copy.note) + ")");

    /* ---- 9F: F13 - Tab reachability: interactive elements only ---- */
    const tabReach = await fg.evaluate(() => {
      const interactiveTag = { BUTTON: 1, A: 1, INPUT: 1, SELECT: 1, TEXTAREA: 1, SUMMARY: 1 };
      const nodes = Array.from(document.querySelectorAll("*"))
        .filter((n) => n.tabIndex >= 0 && !n.disabled && n.getClientRects().length > 0 &&
          getComputedStyle(n).visibility !== "hidden");
      const bad = nodes.filter((n) => !interactiveTag[n.tagName] && n.getAttribute("role") !== "tab");
      const hero = document.querySelector("#dv2-hero");
      const main = document.querySelector("#dv2-main");
      return {
        stops: nodes.map((n) => n.tagName + "." + (n.id || String(n.className).split(" ")[0])),
        bad: bad.map((n) => n.tagName + "." + (n.id || String(n.className).slice(0, 28))),
        heroTabIndex: hero ? hero.getAttribute("tabindex") : null,
        mainTabIndex: main ? main.getAttribute("tabindex") : null,
        panels: Array.from(document.querySelectorAll(".dv2-panel")).map((p) => p.getAttribute("tabindex"))
      };
    });
    ok(tabReach.bad.length === 0,
      "F13 every Tab-reachable element on the desk is interactive - button/link/input/tab/coach term (" +
      tabReach.stops.length + " stops: " + tabReach.stops.join(", ") + ")");
    ok(tabReach.heroTabIndex === "-1" && tabReach.mainTabIndex === "-1",
      "F13 #dv2-hero and #dv2-main take PROGRAMMATIC focus only (tabindex=-1): hero=" +
      tabReach.heroTabIndex + " main=" + tabReach.mainTabIndex);
    ok(tabReach.panels.length === 4 && tabReach.panels.every((t) => t === "-1"),
      "F13 the workspace panels are not Tab stops (role=tabpanel tabindex=-1): " + JSON.stringify(tabReach.panels));
    const heroRing = await fg.evaluate(() => {
      const hero = document.querySelector("#dv2-hero");
      if (hero) hero.focus();
      const heroFocused = document.activeElement === hero;
      const cs = hero ? getComputedStyle(hero) : null;
      return { heroFocused: heroFocused, heroTabIndex: hero ? hero.getAttribute("tabindex") : null,
        ring: cs ? cs.outlineStyle + " " + cs.outlineWidth : null };
    });
    ok(heroRing.heroFocused === true && heroRing.heroTabIndex === "-1",
      "F13 the hero mount takes PROGRAMMATIC focus only (tabindex=-1) - the prompt's own affordance (" +
      JSON.stringify(heroRing) + ")");
    /* the finding came off the keyboard-focus capture: after 12 tabs a ring sat on a large
       non-actionable card. Walk the real tab sequence and assert every stop is a control. */
    await fg.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
    const tabTrail = [];
    for (let i = 0; i < 12; i++) {
      await fg.keyboard.press("Tab");
      const info = await fg.evaluate(() => {
        const a = document.activeElement;
        if (!a || a === document.body || a === document.documentElement) return null;
        const cs = getComputedStyle(a);
        return { tag: a.tagName, role: a.getAttribute("role"), id: a.id || String(a.className).split(" ")[0],
          outline: cs.outlineWidth, outlineStyle: cs.outlineStyle };
      });
      if (info) tabTrail.push(info);
    }
    const trailBad = tabTrail.filter((t) => !({ BUTTON: 1, A: 1, INPUT: 1, SELECT: 1, TEXTAREA: 1, SUMMARY: 1 }[t.tag]) &&
      t.role !== "tab");
    ok(tabTrail.length >= 8 && trailBad.length === 0,
      "F13 twelve Tab presses land on controls only - never on a non-actionable card (" +
      tabTrail.map((t) => t.tag + "." + t.id).join(" > ") + ")");
    ok(tabTrail.length >= 8 && tabTrail.every((t) => t.outlineStyle !== "none" && parseFloat(t.outline) >= 2),
      "F13 every element the keyboard reaches draws a visible ring (" +
      tabTrail.map((t) => t.outline + " " + t.outlineStyle).join(", ") + ")");
    await fctx.close();

    ok(fpErrs.length === 0, "9. the fix-pass interactions raised zero page errors (" + fpErrs.length +
      (fpErrs.length ? ": " + fpErrs[0] : "") + ")");
    await foldCtx.close();

    await browser.close();
  }

  section("SUMMARY");
  console.log("test_v2_structure: " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
