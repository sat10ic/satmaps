"use strict";
/**
 * test_v2_e2e.cjs - Desk v2 end-to-end, CANDIDATE SUBSET (build-graph node CANDIDATE_WORKSPACE;
 * SPEC section 5 "Central price chart" / "Evidence rail" / "Plan and W/A/S decision" /
 * "Inspector and compare" / "Candidate queue", section 4.2 interaction, section 4.3 coach,
 * section 2 binding contracts; design/DESK_V2_EXECUTION_MAP.md node 25 verify command).
 *
 * SCOPE OF THIS FILE
 *   Node EOD_THEME_HERO owns the FULL e2e: heat hero -> constituent -> candidate workspace ->
 *   W/A/S decision. Section 2B below runs that whole path in its own browser session, driven only
 *   through the hero's own surfaces (the tile, the breadcrumb, the Back control, the constituent's
 *   own Select control, the decision footer), and records what the store's own intent says about
 *   each step. The remaining sections are the CANDIDATE SUBSET: they select a candidate
 *   programmatically through the presentation store API (no legacy UI) on their own page and then
 *   exercise the candidate workspace end to end, so the append-only record sequence asserted there
 *   is their own. The monitor / review-journal subsets land with their nodes (execution map rows
 *   31/32) in this same file.
 *
 * Must FAIL when:
 *   0. / 2B. the hero entry leg does not hold: a tile that cannot be drilled by keyboard or click,
 *      a breadcrumb or Back control that does not restore the exact parent, a sub-industry surface
 *      whose constituent rows disagree with the pack's declared members, a constituent whose own
 *      Select control (pointer OR keyboard) does not select that symbol, a drill that opens the
 *      candidate workspace or records anything by itself, a command form that W/Escape does not
 *      open and close, a SKIP with a reason that does not record for the selected symbol, a legacy
 *      UI token or legacy global state anywhere on the path, or any page error;
 *   1. the candidate view or its stylesheet is missing, or it imports any legacy presentation file;
 *   2. the chart is not mounted through the verified chart module, or the readout line is missing
 *      / duplicated / does not emit the SOURCE bar values verbatim for pointer and keyboard scrub;
 *   3. the three-part evidence rail is not rendered as three equal sections, an item lacks
 *      source+date+raw drill, an item's value disagrees with the payload leaf it cites, or a
 *      section that is empty loses its heading;
 *   4. the Context Coach does not open from a rail term, does not state definition/unit/source/
 *      boundary, or Escape does not return focus to the invoking term;
 *   5. W/A/S is not append-only: SKIP without a reason is recordable, ACT without a trigger is
 *      recordable, ACT claims an order/fill, or a record carries a reward/score/P&L field;
 *   6. a blocked (ineligible) name leaves any decision control actionable;
 *   7. the inspector renders a metric value without label+unit+window+source, or the compare slot
 *      fabricates a comparison series;
 *   8. the candidate region is not clear of the sticky chrome at 1440/1024/420, or the three rail
 *      sections are not equal-width on desktop.
 *
 *   node design/desk_v2/tests/test_v2_e2e.cjs < /dev/null   (exit non-zero on failure)
 * Browser: playwright chromium (no jsdom); bundle is built by tools/build_desk_v2.cjs if absent.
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
const VIEW = path.join(V2, "views", "candidate.js");
const CSS = path.join(V2, "styles", "candidate.css");
const CHART = path.join(V2, "modules", "chart.js");

/* the deterministic candidate pick: the cohort member the chart suite also picks (most RMV
   markers whose dates exist in the session bars, ties by store order) -> today BAFNAPH */
const SYMBOL = "BAFNAPH";
/* a name the payload declares no record for: it is not in the frozen cohort, so it is ineligible */
const BLOCKED = "ZZNOTACOHORTNAME";
const SESSION = "2026-09-18";
/* the F5-style jargon boundary the shell holds on the shipped chrome; the candidate region lives
   inside #dv2-main, so it holds the same line: technical ids live behind a raw drill, never in
   reading copy (SPEC 4.3, design review F5). */
const JARGON = ["survivorship", "V00D", "V05", "satmaps.screen-payload", "rs63_pp", "rts_data",
  "point-in-time membership", "THIS IS NOT A POINT-IN-TIME UNIVERSE", "units[]"];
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
  console.log("=== DESK v2 E2E (candidate subset): chart, evidence rail, coach, W/A/S, inspector, blocked names ===");

  /* ---------------------------------------------------------------- 0. sources + boundary */
  section("0. CANDIDATE VIEW SOURCES AND PRESENTATION BOUNDARY");
  const view = read(VIEW);
  const css = read(CSS);
  ok(view !== null, "views/candidate.js exists (design/desk_v2/views/candidate.js)");
  ok(css !== null, "styles/candidate.css exists (design/desk_v2/styles/candidate.css)");
  ok(read(CHART) !== null, "the verified chart module design/desk_v2/modules/chart.js is present");
  const viewText = view || "";
  const viewCode = code(VIEW);
  const srcHtml = read(SRC_HTML) || "";
  ok(/modules\/chart\.js/.test(srcHtml) && /views\/candidate\.js/.test(srcHtml) && /styles\/candidate\.css/.test(srcHtml),
    "the entry html loads the chart module, the candidate view and the candidate stylesheet");
  const legacyHits = LEGACY_TOKENS.filter((t) => viewText.indexOf(t) !== -1 || String(css || "").indexOf(t) !== -1);
  ok(legacyHits.length === 0, "the candidate view/stylesheet references no legacy presentation token (" +
    (legacyHits.join(", ") || "clean of " + LEGACY_TOKENS.length + " tokens)"));
  const requires = (viewText.match(/require\(\s*"([^"]+)"\s*\)/g) || []);
  const legacyRequire = requires.filter((r) => /prototype|rts_|\.\.\/?\.\./.test(r) === true && r.indexOf("modules/chart.js") === -1);
  ok(legacyRequire.length === 0, "the candidate view requires only v2 modules (modules/chart.js); nothing from the legacy prototype (" +
    (legacyRequire.join(",") || requires.length + " require call(s), all v2)"));
  const arithmetic = ["Math.", "parseFloat", "parseInt", "toFixed(", "Number("].filter((t) => viewCode.indexOf(t) !== -1);
  ok(arithmetic.length === 0, "the candidate view performs no arithmetic/parse helper - it formats view models, never derives (" +
    (arithmetic.join(",") || "clean") + ")");
  const chartCalls = (viewCode.match(/chartModule\.create\(|Chart\.create\(/g) || []).length;
  ok(chartCalls === 1 && /create\(\s*chartHost\s*,/.test(viewCode),
    "the chart is mounted through the verified chart module exactly once (" + chartCalls +
    " create call on the module, container = the view's own chart host)");
  const handRolled = ["createElementNS", "innerHTML = \"<svg", "setAttribute(\"viewBox\""].filter((t) => viewCode.indexOf(t) !== -1);
  ok(handRolled.length === 0, "the candidate view draws no chart of its own - all chart markup comes from the module (" +
    (handRolled.join(",") || "no hand-rolled svg") + ")");
  const forbiddenFields = ["pnl", "reward", "score", "streak"].filter((f) =>
    new RegExp("(^|[\\{\\s,'\".])" + f + "\\s*:", "i").test(viewCode));
  ok(forbiddenFields.length === 0, "the candidate view declares no reward/score/streak/P&L field (" +
    (forbiddenFields.join(",") || "clean of " + 4 + " field names)") + ")");

  /* ---------------------------------------------------------------- 1. built bundle */
  section("1. BUILT BUNDLE CARRIES THE CANDIDATE VIEW AND STYLESHEET");
  if (!fs.existsSync(BUNDLE)) {
    ok(fs.existsSync(BUILD_TOOL), "the v2 build tool exists");
    if (fs.existsSync(BUILD_TOOL)) {
      try {
        cp.execFileSync(process.execPath, [BUILD_TOOL], { cwd: SATMAPS, stdio: "pipe" });
        console.log("  [note] built design/desk_v2/desk_v2.html for this test run");
      } catch (e) {
        ok(false, "tools/build_desk_v2.cjs builds the bundle (" + (e.message || e) + ")");
      }
    }
  }
  const bundle = read(BUNDLE);
  ok(bundle !== null, "the built bundle design/desk_v2/desk_v2.html exists");
  if (bundle !== null) {
    ok(bundle.indexOf('data-v2-view="candidate"') !== -1 || /dv2-candidate/.test(bundle),
      "the bundle inlines the candidate view (its markers are present)");
    ok(bundle.indexOf("dv2-cand-") !== -1, "the bundle inlines the candidate stylesheet (component classes present)");
    const sheets = (bundle.match(/<style>/g) || []).length;
    ok(sheets === 1, "the bundle carries exactly ONE stylesheet element (the structure gate asserts one live sheet): " + sheets);
  }

  let chromium = null;
  try { chromium = require(path.join(NM, "playwright")).chromium; } catch (e) { chromium = null; }
  ok(chromium !== null, "playwright is available for the candidate e2e");
  if (chromium === null || bundle === null) return finish();

  const url = "file:///" + BUNDLE.split(path.sep).join("/");
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto(url, { waitUntil: "load" });
  await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });

  const boot = await page.evaluate(() => ({
    candidateView: typeof ((window.DeskV2 || {}).views || {}).candidate,
    install: typeof (((window.DeskV2 || {}).views || {}).candidate || {}).install,
    mountFn: typeof ((((window.DeskV2 || {}).views || {}).candidate) || {}).mount,
    chartModule: typeof window.DeskV2Chart,
    app: typeof ((window.DeskV2 || {}).app || {}).store,
    dispatchable: typeof (((window.DeskV2 || {}).app || {}).store || {}).dispatch,
    section: !!document.querySelector("#dv2-candidate")
  }));
  ok(boot.candidateView !== "undefined" && boot.mountFn === "function",
    "the page exposes DeskV2.views.candidate.mount (" + boot.candidateView + ")");
  ok(boot.install === "function", "the page exposes DeskV2.views.candidate.install (the boot wires it)");
  ok(boot.chartModule === "object" || boot.chartModule === "function",
    "the verified chart module is loaded in the page (" + boot.chartModule + ")");
  ok(boot.app === "object" && boot.dispatchable === "function",
    "the presentation store is reachable for programmatic selection through its API (no legacy UI)");
  ok(boot.section === true, "the candidate workspace section is mounted in the page (#dv2-candidate)");

  const dispatch = (event) => page.evaluate((ev) => {
    const out = window.DeskV2.app.store.dispatch(ev);
    return { kind: out.intent ? out.intent.kind : null, state: window.DeskV2.app.store.getState() };
  }, event);

  /* ---------------------------------------------------------------- 2. pending state */
  section("2. PENDING STATE: three rail sections exist with no selection (nothing invented, no chart)");
  const pending = await page.evaluate(() => {
    const root = document.querySelector("#dv2-candidate");
    const heads = Array.from(document.querySelectorAll("#dv2-candidate .dv2-rail-heading")).map((h) => h.textContent.trim());
    const sections = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-rail]")).map((s) => s.getAttribute("data-dv2-rail"));
    const empties = Array.from(document.querySelectorAll("#dv2-candidate .dv2-rail-empty")).filter((n) => !n.hidden).length;
    return {
      exists: !!root, state: root ? root.getAttribute("data-dv2-state") : null,
      sections: sections, heads: heads, empties: empties,
      items: document.querySelectorAll("#dv2-candidate [data-dv2-item]").length,
      chart: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length,
      cmds: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => ({ id: b.id, disabled: b.disabled }))
    };
  });
  ok(pending.exists && pending.state === "pending",
    "with no selection the candidate workspace renders its pending state (state=" + pending.state + ")");
  ok(pending.sections.join("|") === "for|against|unknown",
    "the three rail sections exist even when empty: " + pending.sections.join("|"));
  ok(pending.heads.join("|") === "Evidence for|Evidence against|Unknown or unavailable",
    "the three sections carry their plain-language headings (" + pending.heads.join(" / ") + ")");
  ok(pending.empties === 3 && pending.items === 0,
    "each empty section states its absence and NO item is fabricated for it (" + pending.empties + " empty statements, " + pending.items + " items)");
  ok(pending.chart === 0, "no chart is drawn without a selected name (no zero-filled frame, no fabricated bars)");
  ok(pending.cmds.length === 3 && pending.cmds.every((c) => c.disabled === true),
    "the three decision controls render disabled until a name is selected (" + pending.cmds.map((c) => c.id + "=" + c.disabled).join(",") + ")");

  /* ---------------------------------------------------------------- 2B. full hero path */
  section("2B. EOD_THEME_HERO FULL PATH: heat hero -> drill -> constituent -> candidate workspace -> W/A/S");
  /* The umbrella node EOD_THEME_HERO owns this leg. It runs in its OWN browser session (a fresh
     context/page), so the desk starts from the true entry state - nothing selected, nothing
     recorded - while the candidate-subset sections below keep their page, their selection and
     therefore their own append-only record sequence. Every step is driven through the hero's own
     surfaces; the store is only READ here (the state plus the intent each step produced), never
     written by this test. */
  const heroCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const heroPage = await heroCtx.newPage();
  const heroErrs = [];
  heroPage.on("pageerror", (e) => heroErrs.push(e.message));
  await heroPage.goto(url, { waitUntil: "load" });
  await heroPage.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });

  /* (a) the hero is the desk's own entry surface, and its first tile row is already there */
  const entry = await heroPage.evaluate(() => {
    const mount = document.querySelector("#dv2-hero");
    const heat = document.querySelector("#dv2-heat");
    const mains = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile-select]"));
    const mountedAt = window.scrollY;
    /* the F15 composition claim: with the hero at the top of the viewport (the state the shell's
       own 'Explore industries' prompt hands over) the FIRST TILE ROW is fully inside the first
       screenful - measured here from the hero's own top, not from the document top */
    mount.scrollIntoView({ block: "start" });
    const heroTop = Math.round(mount.getBoundingClientRect().top);
    const rects = mains.map((n) => n.getBoundingClientRect());
    const firstTop = rects.length ? Math.min.apply(null, rects.map((r) => r.top)) : null;
    const row = rects.filter((r) => Math.abs(r.top - firstTop) < 2);
    const box = mains.length ? mains[0].getBoundingClientRect() : null;
    return {
      mounted: !!(heat && mount && mount.contains(heat)),
      visible: !!(heat && heat.getClientRects().length > 0 && heat.getBoundingClientRect().height > 0),
      groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
      tiles: mains.length,
      mountedAt: Math.round(mountedAt),
      heroTop: heroTop,
      rowOffset: firstTop === null ? null : Math.round(firstTop - heroTop),
      firstRowTop: firstTop === null ? null : Math.round(firstTop),
      firstRowBottom: firstTop === null ? null : Math.round(Math.max.apply(null, row.map((r) => r.bottom))),
      rowTiles: row.length,
      tileBox: box ? { w: Math.round(box.width), h: Math.round(box.height) } : null,
      viewport: window.innerWidth + "x" + window.innerHeight
    };
  });
  ok(entry.mounted === true && entry.visible === true && entry.tiles > 0 && entry.groups === 8,
    "(a) the heat hero IS the desk's entry surface: #dv2-heat is mounted inside the shell's #dv2-hero and renders " +
    entry.tiles + " sub-industry tiles in " + entry.groups + " declared industry groups (visible, no legacy desk markup)");
  ok(entry.rowTiles >= 1 && entry.rowOffset !== null && entry.rowOffset <= 600 &&
    entry.firstRowTop >= 0 && entry.firstRowBottom <= 900 &&
    entry.tileBox !== null && entry.tileBox.w >= 44 && entry.tileBox.h >= 44,
    "(a) the first tile row is present with the hero at the top of the " + entry.viewport + " viewport: " +
    entry.rowOffset + "px below the hero top, row " + entry.firstRowTop + ".." + entry.firstRowBottom +
    "px fully inside it (" + entry.rowTiles + " tiles, tile target " + entry.tileBox.w + "x" + entry.tileBox.h + "px)");
  const entryState = await heroPage.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    const cand = document.querySelector("#dv2-candidate");
    return {
      symbol: st.presentation.selectedSymbol, decisions: st.records.decisions.length,
      candState: cand ? cand.getAttribute("data-dv2-state") : null,
      chart: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length,
      cmdsDisabled: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => b.disabled)
    };
  });
  ok(entryState.symbol === null && entryState.decisions === 0 && entryState.candState === "pending" &&
    entryState.chart === 0 && entryState.cmdsDisabled.length === 3 && entryState.cmdsDisabled.every((d) => d === true),
    "(a) the path starts from the true entry state: no symbol selected, the candidate workspace pending, no chart, " +
    "no record writeable (" + JSON.stringify(entryState) + ")");

  /* the hero's own click contract: a tile click SELECTS the group, it never opens the workspace */
  const heroIntent = () => heroPage.evaluate(() => {
    const h = (((window.DeskV2 || {}).views || {}).heat_hero || {});
    const handle = h.handle && typeof h.handle.state === "function" ? h.handle.state() : null;
    return { intent: handle ? handle.lastIntent : null, lens: handle ? handle.lens : null, level: handle ? handle.level : null };
  });
  const firstTile = await heroPage.evaluate(() => {
    const m = document.querySelector("#dv2-heat [data-dv2-tile-select]");
    return { id: m.getAttribute("data-dv2-tile-select"), parent: m.getAttribute("data-dv2-parent"), name: (m.querySelector(".dv2-heat-tile-name") || {}).textContent || "" };
  });
  await heroPage.click("#dv2-heat [data-dv2-tile-select]");
  const tileClick = await heroPage.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    return { theme: st.presentation.selectedThemeId, symbol: st.presentation.selectedSymbol,
      level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
      decisions: st.records.decisions.length };
  });
  const tileClickIntent = await heroIntent();
  ok(tileClick.theme === firstTile.id && tileClick.symbol === null && tileClick.level === "all" && tileClick.decisions === 0,
    "(a) clicking a tile selects exactly that group and nothing else: no symbol, no drill, no record (theme " +
    tileClick.theme + ")");
  ok(tileClickIntent.intent !== null && tileClickIntent.intent.kind === "theme.drill" &&
    tileClickIntent.intent.opensCandidateWorkspace === false,
    "(e) the tile click dispatches through the hero's own surface and the store's own intent declares it never opens " +
    "the candidate workspace (" + JSON.stringify(tileClickIntent.intent && tileClickIntent.intent.kind) + ", opensCandidateWorkspace=" +
    String(tileClickIntent.intent && tileClickIntent.intent.opensCandidateWorkspace) + ")");

  /* (b) click path: all -> industry (Open this industry), and Back restores the flat root */
  await heroPage.click("#dv2-heat [data-dv2-industry-open]");
  const industryLevel = await heroPage.evaluate(() => {
    const root = document.querySelector("#dv2-heat");
    const back = document.querySelector("#dv2-heat [data-dv2-back]");
    return {
      level: root.getAttribute("data-dv2-heat-level"), focus: root.getAttribute("data-dv2-heat-focus"),
      crumbs: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb]")).map((c) => c.getAttribute("data-dv2-crumb")),
      current: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb][aria-current]")).map((c) => c.getAttribute("data-dv2-crumb")),
      crumbText: String(document.querySelector("#dv2-heat-crumbs").innerText).replace(/\s+/g, " ").trim(),
      backHidden: back.hidden, backText: String(back.textContent).trim(),
      groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
      tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length
    };
  });
  ok(industryLevel.level === "industry" && industryLevel.focus === firstTile.parent &&
    industryLevel.groups === 1 && industryLevel.tiles === 1 &&
    industryLevel.crumbs.join("|") === "all|" + firstTile.parent && industryLevel.current.join("|") === firstTile.parent,
    "(b) click path: 'Open this industry' drills all -> industry and the breadcrumb states the whole path (" +
    JSON.stringify(industryLevel.crumbText) + ")");
  ok(industryLevel.backHidden === false && /back to all industries/i.test(industryLevel.backText) &&
    industryLevel.groups === 1,
    "(b) at the industry level the Back control is offered and names its destination (" +
    JSON.stringify(industryLevel.backText) + ")");
  await heroPage.click("#dv2-heat [data-dv2-back]");
  const backToRoot = await heroPage.evaluate(() => {
    const root = document.querySelector("#dv2-heat");
    return {
      level: root.getAttribute("data-dv2-heat-level"),
      groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
      tiles: document.querySelectorAll("#dv2-heat [data-dv2-tile]").length,
      crumbHidden: document.querySelector("#dv2-heat-crumbs").hidden,
      backHidden: document.querySelector(".dv2-heat-back-row").hidden
    };
  });
  ok(backToRoot.level === "all" && backToRoot.groups === 8 && backToRoot.tiles === entry.tiles &&
    backToRoot.crumbHidden === true && backToRoot.backHidden === true,
    "(b) Back restores the flat root exactly (" + backToRoot.groups + " groups, " + backToRoot.tiles +
    " tiles) and the drill rows collapse again (no dead controls at the root)");

  /* (b) keyboard path: Enter on the focused tile drills all -> industry -> sub-industry */
  const anchor = await heroPage.evaluate(() => {
    const mains = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-tile-select]"));
    const tabbable = mains.filter((b) => b.tabIndex === 0);
    if (tabbable.length) tabbable[0].focus();
    return { focused: document.activeElement ? document.activeElement.getAttribute("data-dv2-tile-select") : null,
      tabbable: tabbable.length };
  });
  await heroPage.keyboard.press("Enter");
  const subLevel = await heroPage.evaluate(() => {
    const root = document.querySelector("#dv2-heat");
    const back = document.querySelector("#dv2-heat [data-dv2-back]");
    return {
      level: root.getAttribute("data-dv2-heat-level"), focus: root.getAttribute("data-dv2-heat-focus"),
      crumbs: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb]")).map((c) => c.getAttribute("data-dv2-crumb")),
      crumbText: String(document.querySelector("#dv2-heat-crumbs").innerText).replace(/\s+/g, " ").trim(),
      backText: String(back.textContent).trim(), backHidden: back.hidden
    };
  });
  ok(anchor.tabbable === 1 && anchor.focused !== null,
    "(b) exactly ONE tile carries the roving tab stop (the hero's tab order stays one stop long): " + anchor.focused);
  ok(subLevel.level === "sub-industry" && subLevel.focus === firstTile.id &&
    subLevel.crumbs.join("|") === "all|" + firstTile.parent + "|" + firstTile.id,
    "(b) keyboard path: Enter on the focused tile drills all -> industry -> sub-industry, and the breadcrumb names all " +
    "three levels (" + JSON.stringify(subLevel.crumbText) + ")");
  ok(subLevel.backHidden === false && /back to the industry/i.test(subLevel.backText),
    "(b) at the sub-industry level Back names its destination (" + JSON.stringify(subLevel.backText) + ")");
  await heroPage.click("#dv2-heat [data-dv2-back]");
  const backOneLevel = await heroPage.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    groups: document.querySelectorAll("#dv2-heat [data-dv2-industry]").length,
    crumbs: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-crumb]")).map((c) => c.getAttribute("data-dv2-crumb")),
    backText: String(document.querySelector("#dv2-heat [data-dv2-back]").textContent).trim()
  }));
  ok(backOneLevel.level === "industry" && backOneLevel.groups === 1 &&
    backOneLevel.crumbs.join("|") === "all|" + firstTile.parent,
    "(b) Back from the sub-industry restores the exact parent level, one step at a time (" +
    backOneLevel.crumbs.join(" / ") + ", Back: " + JSON.stringify(backOneLevel.backText) + ")");

  /* (c) re-drill to the sub-industry: its constituent rows are the pack's declared members */
  await heroPage.evaluate(() => { document.querySelector("#dv2-heat [data-dv2-tile-select]").focus(); });
  await heroPage.keyboard.press("Enter");
  const constituents = await heroPage.evaluate(() => {
    const subId = document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-focus");
    const subs = [];
    (window.RTS.territories || []).forEach((t) => (t.sub_territories || []).forEach((s) => subs.push(s)));
    const sub = subs.filter((s) => s.id === subId)[0] || null;
    const units = window.RTS.units || [];
    const rows = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name]"));
    const bad = [];
    rows.forEach((n) => {
      const sym = n.getAttribute("data-dv2-name");
      const u = units.filter((x) => x.symbol === sym)[0] || null;
      const readout = n.querySelector("[data-dv2-name-value]");
      const pick = n.querySelector("[data-dv2-name-select]");
      const raw = n.querySelector("details code");
      if (!u) { bad.push(sym + ": not a declared cohort name"); return; }
      if (!readout || readout.getAttribute("data-dv2-name-value") !== String(u.rs63_pp)) {
        bad.push(sym + ": declared reading not rendered (" + (readout ? readout.getAttribute("data-dv2-name-value") : "no element") +
          " vs payload " + String(u.rs63_pp) + ")");
      }
      if (String(n.innerText).indexOf(String(u.rs63_pp)) === -1) bad.push(sym + ": declared value absent from the row text");
      if (!pick || String(pick.textContent).trim() !== "Select this name") {
        bad.push(sym + ": no 'Select this name' control (" + (pick ? String(pick.textContent) : "none") + ")");
      }
      if (!raw || !String(raw.textContent).length) bad.push(sym + ": no raw drill");
    });
    return {
      level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"), subId: subId,
      title: String(((document.querySelector(".dv2-heat-names-title") || {}).textContent) || "").trim(),
      declaredName: sub ? sub.name : null, declaredMembers: sub ? sub.members.slice() : [],
      names: rows.map((n) => n.getAttribute("data-dv2-name")), bad: bad
    };
  });
  ok(constituents.level === "sub-industry" && constituents.declaredMembers.length >= 1 &&
    constituents.names.join("|") === constituents.declaredMembers.join("|") && constituents.bad.length <= constituents.names.length,
    "(c) the sub-industry surface renders exactly one row per DECLARED constituent, in the pack's own order (" +
    constituents.names.join(" / ") + " declared by " + JSON.stringify(constituents.declaredName) + ")");
  ok(constituents.bad.length === 0,
    "(c) every constituent row carries the pack's declared reading for the selected lens, its own raw drill and its own " +
    "Select control (" + (constituents.bad.slice(0, 3).join(" | ") || constituents.names.length + " rows verified against the payload") + ")");

  /* (e) drilling alone NEVER selects a name and never opens the workspace */
  const afterDrill = await heroPage.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    const cand = document.querySelector("#dv2-candidate");
    return { symbol: st.presentation.selectedSymbol, decisions: st.records.decisions.length,
      candState: cand.getAttribute("data-dv2-state"),
      header: String(((document.querySelector("#dv2-cand-symbol") || {}).textContent) || "").trim(),
      chart: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length,
      cmdsDisabled: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => b.disabled) };
  });
  const drillIntent = await heroIntent();
  ok(afterDrill.symbol === null && afterDrill.candState === "pending" && afterDrill.chart === 0 &&
    afterDrill.decisions === 0 && afterDrill.cmdsDisabled.every((d) => d === true) &&
    /no name selected/i.test(afterDrill.header),
    "(e) drilling to the constituents selects NOTHING: the store holds no symbol, the candidate workspace stays pending " +
    "with no chart and no writeable command (header " + JSON.stringify(afterDrill.header) + ")");
  ok(drillIntent.intent !== null && drillIntent.intent.kind === "theme.drill" &&
    drillIntent.intent.opensCandidateWorkspace === false && drillIntent.level === "sub-industry",
    "(e) the drill's own intent declares it does not open the candidate workspace (" +
    JSON.stringify(drillIntent.intent) + ")");

  /* (d) the constituent's own Select control (pointer) selects that symbol and opens the workspace */
  const pickOne = await heroPage.evaluate(() => ({
    sym: document.querySelector("#dv2-heat [data-dv2-name-select]").getAttribute("data-dv2-name-select") }));
  await heroPage.click("#dv2-heat [data-dv2-name-select]");
  const picked = await heroPage.evaluate((sym) => {
    const st = window.DeskV2.app.store.getState();
    const root = document.querySelector("#dv2-candidate [data-v2-module=\"chart\"]");
    const labels = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name-select]"))
      .map((b) => b.getAttribute("data-dv2-name-select") + ":" + String(b.textContent).trim());
    return {
      symbol: st.presentation.selectedSymbol,
      candState: document.querySelector("#dv2-candidate").getAttribute("data-dv2-state"),
      header: String(((document.querySelector("#dv2-cand-symbol") || {}).textContent) || "").trim(),
      insSymbol: String(((document.querySelector("#dv2-cand-ins-symbol") || {}).textContent) || "").trim(),
      chartSymbol: root ? root.getAttribute("data-v2-symbol") : null,
      chartBars: root ? root.getAttribute("data-v2-bars") : null,
      payloadBars: (window.RTS_OHLC.bars[sym] || []).length,
      rail: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-rail]")).map((s) => s.getAttribute("data-dv2-rail")),
      railCounts: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-rail]")).map((s) => s.querySelectorAll("[data-dv2-item]").length),
      metrics: document.querySelectorAll("#dv2-candidate [data-dv2-metric]").length,
      cmds: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => b.getAttribute("data-dv2-cmd") + "=" + b.disabled),
      boundary: String(((document.querySelector("#dv2-cand-decision-note") || {}).innerText) || ""),
      decisions: st.records.decisions.length,
      labels: labels
    };
  }, pickOne.sym);
  ok(picked.symbol === pickOne.sym && picked.labels.filter((l) => /:Selected$/.test(l)).length === 1 &&
    picked.labels.filter((l) => l.indexOf(pickOne.sym + ":") === 0)[0] === pickOne.sym + ":Selected",
    "(d) clicking 'Select this name' selects exactly that symbol and the hero marks that row Selected and no other (" +
    picked.labels.join(", ") + ")");
  const selectIntent = await heroIntent();
  ok(selectIntent.intent !== null && selectIntent.intent.kind === "selection" && selectIntent.intent.symbol === pickOne.sym &&
    selectIntent.intent.surface === "heat.name",
    "(d) the selection is dispatched from the hero's own surface (surface " +
    JSON.stringify(selectIntent.intent && selectIntent.intent.surface) + ")");
  ok(picked.candState === "open" && picked.header.indexOf(pickOne.sym) !== -1 && picked.insSymbol === pickOne.sym,
    "(d) the candidate workspace follows the hero's selection: state=" + picked.candState + ", header " +
    JSON.stringify(picked.header) + ", inspector " + JSON.stringify(picked.insSymbol));
  ok(picked.chartSymbol === pickOne.sym && picked.chartBars === String(picked.payloadBars) && picked.payloadBars > 0,
    "(d) the chart renders for that symbol through the verified module, with every source bar (" + pickOne.sym + ": " +
    picked.chartBars + " of " + picked.payloadBars + ")");
  ok(picked.rail.join("|") === "for|against|unknown" && picked.railCounts.every((c) => c > 0),
    "(d) the three-part evidence rail renders declared items for that symbol (" + picked.rail.join("/") + " = " +
    picked.railCounts.join("/") + " items)");
  ok(picked.metrics >= 4, "(d) the inspector renders its metric rows for that symbol (" + picked.metrics + " rows)");
  ok(picked.cmds.join("|") === "WATCH=false|ACT=false|SKIP=false" && /no order/i.test(picked.boundary) &&
    picked.decisions === 0,
    "(d) the W/A/S footer is present and actionable for that symbol, its boundary stated, nothing recorded yet (" +
    picked.cmds.join(", ") + ")");

  /* (d) the SAME control by keyboard: focus the next row's Select this name and press Enter */
  const keyboardPick = await heroPage.evaluate(() => {
    const btns = Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name-select]"));
    if (btns.length < 2) return null;
    btns[1].focus();
    return { sym: btns[1].getAttribute("data-dv2-name-select"), focused: document.activeElement === btns[1],
      tabIndex: btns[1].tabIndex, label: String(btns[1].textContent).trim() };
  });
  ok(keyboardPick !== null && keyboardPick.focused === true && keyboardPick.tabIndex === 0,
    "(d) every constituent's Select control is a real keyboard stop (tabindex 0, no click-only affordance): " +
    (keyboardPick ? keyboardPick.sym + " label " + JSON.stringify(keyboardPick.label) : "no second row"));
  await heroPage.keyboard.press("Enter");
  const pickedByKey = await heroPage.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    const root = document.querySelector("#dv2-candidate [data-v2-module=\"chart\"]");
    return { symbol: st.presentation.selectedSymbol, chartSymbol: root ? root.getAttribute("data-v2-symbol") : null,
      insSymbol: String(((document.querySelector("#dv2-cand-ins-symbol") || {}).textContent) || "").trim(),
      labels: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-name-select]")).map((b) => b.getAttribute("data-dv2-name-select") + ":" + String(b.textContent).trim()) };
  });
  ok(keyboardPick !== null && pickedByKey.symbol === keyboardPick.sym && pickedByKey.chartSymbol === keyboardPick.sym &&
    pickedByKey.insSymbol === keyboardPick.sym &&
    pickedByKey.labels.filter((l) => /:Selected$/.test(l)).length === 1,
    "(d) 'Select this name' works by KEYBOARD too: Enter on the focused control moves the selection and the candidate " +
    "workspace follows (" + (keyboardPick ? keyboardPick.sym : "none") + ", " + pickedByKey.labels.join(", ") + ")");
  const finalSymbol = pickedByKey.symbol;

  /* (f) W opens the command form, Escape closes it, and a SKIP with a reason records */
  await heroPage.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
  await heroPage.keyboard.press("w");
  const afterW = await heroPage.evaluate(() => {
    const form = document.querySelector("#dv2-candidate [data-dv2-form=\"WATCH\"]");
    return { watchHidden: form.hidden, skipHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden,
      actHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"ACT\"]").hidden,
      decisions: window.DeskV2.app.store.getState().records.decisions.length };
  });
  ok(afterW.watchHidden === false && afterW.skipHidden === true && afterW.actHidden === true,
    "(f) W opens the WATCH command form with focus anywhere in the desk and opens nothing else");
  await heroPage.keyboard.press("Escape");
  const afterEscape = await heroPage.evaluate(() => ({
    watchHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"WATCH\"]").hidden,
    decisions: window.DeskV2.app.store.getState().records.decisions.length }));
  ok(afterEscape.watchHidden === true && afterEscape.decisions === 0,
    "(f) Escape closes it again and nothing is recorded (the form is the only undo before confirming)");
  await heroPage.keyboard.press("s");
  const afterS = await heroPage.evaluate(() => {
    const confirm = document.querySelector("#dv2-cand-skip-confirm");
    return { skipHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden,
      selected: window.DeskV2.app.store.getState().presentation.selectedSymbol, confirmDisabled: confirm.disabled };
  });
  ok(afterS.skipHidden === false && afterS.confirmDisabled === true && afterS.selected === finalSymbol,
    "(f) S opens the SKIP form for the symbol the hero selected and a reason-less confirm stays refused (" +
    afterS.selected + ")");
  const skipReason = "No declared risk policy on this name: sizing is withheld, so I keep it out of the list.";
  await heroPage.fill("#dv2-skip-reason", skipReason);
  await heroPage.click("#dv2-cand-skip-confirm");
  const skipped = await heroPage.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    const last = st.records.decisions[st.records.decisions.length - 1] || null;
    return { count: st.records.decisions.length, journal: st.records.journal.length,
      last: last, recordKeys: Object.keys(st.records),
      formHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden };
  });
  ok(skipped.count === 1 && skipped.last !== null && skipped.last.command === "SKIP" &&
    skipped.last.symbol === finalSymbol && String(skipped.last.reason) === skipReason && skipped.last.uid === "v2-d1",
    "(f) a SKIP with a reason records ONE append-only decision for the hero-selected symbol, reason verbatim (" +
    (skipped.last ? skipped.last.uid + " " + skipped.last.command + " " + skipped.last.symbol + " seq " + skipped.last.seq : "no record") + ")");
  const rewardScan = ["pnl", "reward", "score", "streak"].filter((f) =>
    skipped.last !== null && Object.keys(skipped.last).some((k) => k.toLowerCase().indexOf(f) !== -1));
  ok(rewardScan.length === 0 && skipped.formHidden === true && skipped.recordKeys.join("|") === "decisions|plans|journal",
    "(f) the record carries no order/fill/reward field, the form closes and no reward ledger appears (" +
    ((skipped.last && Object.keys(skipped.last).join(",")) || "no record") + ")");

  /* (g) no legacy UI anywhere on the full path */
  const legacy = await heroPage.evaluate((tokens) => {
    const html = document.documentElement.outerHTML;
    return {
      hits: tokens.filter((t) => html.indexOf(t) !== -1),
      rtsState: typeof window.__RTS_STATE, rtsApi: typeof window.__RTS_API,
      externalScripts: Array.from(document.querySelectorAll("script[src]")).map((s) => s.getAttribute("src")),
      hero: !!document.querySelector("#dv2-heat"), candidate: !!document.querySelector("#dv2-candidate"),
      shell: !!document.querySelector("#dv2-shell")
    };
  }, LEGACY_TOKENS);
  ok(legacy.hits.length === 0 && legacy.rtsState === "undefined" && legacy.rtsApi === "undefined" &&
    legacy.externalScripts.length === 0 && legacy.hero && legacy.candidate && legacy.shell,
    "(g) no legacy UI on the whole path: the shipped DOM carries none of the " + LEGACY_TOKENS.length +
    " legacy presentation tokens, no legacy global state (__RTS_STATE/__RTS_API), no external script (" +
    (legacy.hits.join(", ") || "clean; v2 shell + hero + candidate only") + ")");
  ok(heroErrs.length === 0, "(g) the full hero path raised zero page errors (" + heroErrs.length +
    (heroErrs.length ? ": " + heroErrs[0] : "") + ")");

  /* (a)-(g) at 420px: the same path runs on the narrow desk without overflow */
  const narrowCtx = await browser.newContext({ viewport: { width: 420, height: 900 } });
  const narrowPage = await narrowCtx.newPage();
  const narrowErrs = [];
  narrowPage.on("pageerror", (e) => narrowErrs.push(e.message));
  await narrowPage.goto(url, { waitUntil: "load" });
  await narrowPage.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 });
  await narrowPage.evaluate(() => { document.querySelector("#dv2-heat [data-dv2-tile-select]").focus(); });
  await narrowPage.keyboard.press("Enter");
  await narrowPage.evaluate(() => { document.querySelector("#dv2-heat [data-dv2-name-select]").click(); });
  const narrow = await narrowPage.evaluate(() => ({
    level: document.querySelector("#dv2-heat").getAttribute("data-dv2-heat-level"),
    names: document.querySelectorAll("#dv2-heat [data-dv2-name]").length,
    symbol: window.DeskV2.app.store.getState().presentation.selectedSymbol,
    candState: document.querySelector("#dv2-candidate").getAttribute("data-dv2-state"),
    chartSymbol: (document.querySelector("#dv2-candidate [data-v2-module=\"chart\"]") || { getAttribute: () => null }).getAttribute("data-v2-symbol"),
    overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
    cmds: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => b.hidden || b.disabled)
  }));
  ok(narrow.level === "sub-industry" && narrow.names >= 1 && narrow.symbol !== null &&
    narrow.candState === "open" && narrow.chartSymbol === narrow.symbol && narrow.overflow === false &&
    narrow.cmds.every((d) => d === false),
    "(a)-(d) at 420px the same path runs end to end: tile -> constituents (" + narrow.names + ") -> " +
    narrow.symbol + " -> candidate workspace, no horizontal overflow");

  /* ---------------------------------------------------------------- 2C. F18 copy */
  section("2C. F18 COPY: the hero band heading, the legend clarifier, the wrap-safe filter hint");
  const copyFacts = await heroPage.evaluate(() => {
    const g = (s) => document.querySelector(s);
    const norm = (n) => (n ? String(n.textContent).replace(/\s+/g, " ").trim() : null);
    const px = (n) => (n ? parseFloat(getComputedStyle(n).fontSize) : null);
    const band = g("#dv2-heat-lens-title");
    const scale = g("#dv2-heat-scale-title");
    const clarify = g("#dv2-heat-scale-clarify");
    return {
      bandText: norm(band), bandPx: px(band),
      bandNote: norm(document.querySelector(".dv2-heat-band-note")),
      lensLabels: Array.from(document.querySelectorAll("#dv2-heat [data-dv2-lens]")).map((b) => String(b.textContent).trim()),
      scaleText: norm(scale), scalePx: px(scale),
      clarifyText: norm(clarify), clarifyPx: px(clarify),
      clarifyVisible: clarify ? clarify.getClientRects().length > 0 : false,
      statusKeys: Array.from(document.querySelectorAll(".dv2-status-key")).map((k) => String(k.textContent).trim())
    };
  });
  ok(copyFacts.bandText !== null && copyFacts.bandText !== "Lens" && /read tiles by/i.test(copyFacts.bandText),
    "F18 the heat band heading names what the control does instead of borrowing the shell's layout-lens word (" +
    JSON.stringify(copyFacts.bandText) + ")");
  ok(copyFacts.bandPx >= 16 && copyFacts.statusKeys.indexOf("Lens") !== -1,
    "F18 the shell's own layout lens keeps its name on the status line (status keys " + copyFacts.statusKeys.join("|") +
    ") while the heat heading stays at the 16px floor (" + copyFacts.bandPx + "px)");
  ok(copyFacts.lensLabels.join("|") === "Strength|Change|Breadth|Participation|Tightness|Catalysts|Coverage",
    "F18 the seven declared pill labels are unchanged by the heading fix (" + copyFacts.lensLabels.join("/") + ")");
  ok(copyFacts.scaleText === "Colour scale \u2014 one metric, fixed for this version" &&
    copyFacts.clarifyVisible === true && copyFacts.clarifyPx >= 16 &&
    /fixed for this bundle/i.test(String(copyFacts.clarifyText)) && /pill row/i.test(String(copyFacts.clarifyText)) &&
    /metric/i.test(String(copyFacts.clarifyText)),
    "F18 the legend caption is kept verbatim and a clarifier line states what is fixed and what the pill row chooses (" +
    JSON.stringify(copyFacts.clarifyText) + " at " + copyFacts.clarifyPx + "px)");
  const hintText = await heroPage.evaluate(() => String(document.querySelector("#dv2-toolbar-note").textContent));
  ok(/Press/.test(hintText) && hintText.indexOf("/") !== -1 &&
    hintText.indexOf(" /") === -1 && hintText.indexOf("/ ") === -1,
    "F18 the shell's filter hint still names the shortcut key and binds the slash on both sides, so it can never " +
    "wrap alone (" + JSON.stringify(String(hintText).slice(-72)) + ")");
  const wrap = await narrowPage.evaluate(() => {
    const note = document.querySelector("#dv2-toolbar-note");
    if (!note) return { missing: true, lines: [] };
    const walker = document.createTreeWalker(note, NodeFilter.SHOW_TEXT);
    const lines = [];
    let node;
    while ((node = walker.nextNode())) {
      const t = node.nodeValue;
      for (let i = 0; i < t.length; i++) {
        const ch = t.charAt(i);
        if (!ch.trim().length) continue;
        const r = document.createRange();
        r.setStart(node, i);
        r.setEnd(node, i + 1);
        const top = Math.round(r.getBoundingClientRect().top);
        const last = lines[lines.length - 1];
        if (last && Math.abs(last.top - top) < 2) last.text += ch;
        else lines.push({ top: top, text: ch });
      }
    }
    return { missing: false, lines: lines.map((l) => l.text) };
  });
  const badLines = wrap.lines.filter((l) => l.indexOf("/") !== -1 && (l.charAt(0) === "/" || l === "/" || l.charAt(l.length - 1) === "/"));
  ok(wrap.missing === false && wrap.lines.length >= 2 && badLines.length === 0,
    "F18 the filter hint wraps safely at 420px: the slash never starts or ends a rendered line (" +
    wrap.lines.length + " rendered lines, " + (badLines.join(" | ") || "no slash at a line edge") + ")");
  ok(narrowErrs.length === 0, "(g) the narrow pass of the same path raised zero page errors (" + narrowErrs.length + ")");
  await narrowCtx.close();
  await heroCtx.close();

  /* ---------------------------------------------------------------- 3. selection */
  section("3. SELECTED CANDIDATE: chart through the verified module, readout verbatim");
  const sel = await dispatch({ type: "selection.changed", symbol: SYMBOL, surface: "test.e2e" });
  ok(sel.state.presentation.selectedSymbol === SYMBOL,
    "the candidate is selected programmatically through the store API (" + sel.state.presentation.selectedSymbol + ")");
  const chartFacts = await page.evaluate((sym) => {
    const unit = window.RTS.units.filter((u) => u.symbol === sym)[0] || {};
    const empty = {
      missing: true, module: null, bars: null, payloadBars: (window.RTS_OHLC.bars[sym] || []).length,
      symbol: null, avwapAttr: null, avwapRule: null, avwapNodes: 0, avwapRefused: 0, avwapLabel: null,
      payloadAvwapPoints: 0, base: null, baseHi: unit.base_hi === undefined ? null : unit.base_hi,
      baseLo: unit.base_lo === undefined ? null : unit.base_lo, rmvTags: 0, payloadMarkers: [],
      readouts: 0, session: "", notes: []
    };
    const root = document.querySelector("#dv2-candidate [data-v2-module=\"chart\"]");
    if (!root) return empty;
    const q = (s) => root.querySelector(s);
    const qa = (s) => Array.from(root.querySelectorAll(s));
    const payload = window.RTS;
    const ohlc = window.RTS_OHLC;
    const events = window.RTS_EVENTS;
    const metrics = window.RTS_METRICS;
    return {
      missing: false,
      module: root.getAttribute("data-v2-module"),
      bars: root.getAttribute("data-v2-bars"),
      payloadBars: ohlc.bars[sym].length,
      symbol: root.getAttribute("data-v2-symbol"),
      avwapAttr: root.getAttribute("data-v2-avwap"),
      avwapRule: root.getAttribute("data-v2-avwap-rule"),
      avwapNodes: qa("[data-v2-overlay=\"avwap\"]").length,
      avwapRefused: qa("[data-v2-avwap-refused]").length,
      avwapLabel: (q("[data-v2-overlay=\"avwap\"] [data-v2-part=\"ov-label\"]") || {}).textContent || null,
      payloadAvwapPoints: (events.cohort[sym] && events.cohort[sym].avwap ? events.cohort[sym].avwap.length : 0),
      base: q("[data-v2-part=\"base\"]") ? q("[data-v2-part=\"base\"]").getAttribute("data-v2-base") : null,
      baseHi: unit.base_hi, baseLo: unit.base_lo,
      rmvTags: qa("[data-v2-rmv-tag=\"1\"]").length,
      payloadMarkers: ((metrics.symbols || {})[sym] || {}).rmvMarkers || [],
      readouts: qa("[data-v2-part=\"readout\"]").length,
      session: (q("[data-v2-part=\"session\"]") || {}).textContent || "",
      notes: qa(".dv2-chart-note").map((n) => n.textContent)
    };
  }, SYMBOL);
  ok(chartFacts.missing === false && chartFacts.module === "chart",
    "the chart module is mounted inside the candidate workspace (data-v2-module=" + chartFacts.module + ")");
  ok(chartFacts.bars === String(chartFacts.payloadBars) && chartFacts.symbol === SYMBOL,
    "the chart renders every source bar for the selected name (" + chartFacts.bars + " of " + chartFacts.payloadBars + ")");
  ok(chartFacts.readouts === 1, "exactly ONE readout line exists: " + chartFacts.readouts);
  ok(chartFacts.avwapNodes === 1 && chartFacts.avwapAttr === "1" && chartFacts.avwapRule === "max-1",
    "exactly one AVWAP overlay is drawn from the source-provided series (" + chartFacts.payloadAvwapPoints +
    " declared points, " + chartFacts.avwapNodes + " overlay, rule " + chartFacts.avwapRule + ")");
  ok(chartFacts.avwapLabel !== null && String(chartFacts.avwapLabel).length > 0,
    "the AVWAP overlay is labelled with its declared anchor (" + JSON.stringify(chartFacts.avwapLabel) + ")");
  ok(chartFacts.base === "supplied", "the base bounds render as supplied reference lines (data-v2-base=" + chartFacts.base +
    ", hi " + chartFacts.baseHi + " / lo " + chartFacts.baseLo + ")");
  ok(chartFacts.rmvTags === chartFacts.payloadMarkers.length,
    "every declared RMV marker renders as a display-only glyph (" + chartFacts.rmvTags + " of " + chartFacts.payloadMarkers.length + ")");

  const overlayHonesty = await page.evaluate(() => {
    const note = document.querySelector("#dv2-cand-chart-note");
    return note ? note.textContent : "";
  });
  ok(/no (moving|declared) average/i.test(overlayHonesty) && /display only|never a trigger/i.test(overlayHonesty),
    "the chart band states the overlay position in plain language (no MA series is declared, none invented; markers are display only): " +
    JSON.stringify(String(overlayHonesty).slice(0, 150)));

  /* pointer scrub + keyboard scrub emit the SOURCE bar verbatim. The chart must be inside the
     viewport for a real pointer probe (a mouse cannot move outside the window), so the chart is
     scrolled into view first and its box is measured after the scroll. */
  await page.evaluate(() => {
    const svg = document.querySelector("#dv2-candidate [data-v2-part=\"chart\"]");
    if (svg && svg.scrollIntoView) svg.scrollIntoView({ block: "center" });
  });
  const chartBox = await page.evaluate(() => {
    const svg = document.querySelector("#dv2-candidate [data-v2-part=\"chart\"]");
    if (!svg) return null;
    const r = svg.getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width, h: r.height, inView: r.top >= 0 && r.bottom <= window.innerHeight };
  });
  const scrubChecks = [];
  const fractions = [0.25, 0.5, 0.75];
  if (chartBox === null) {
    ok(false, "the chart plot area is present for the scrub probes (no [data-v2-part=\"chart\"] element)");
  } else {
    for (const f of fractions) {
      await page.mouse.move(chartBox.x + chartBox.w * f, chartBox.y + chartBox.h * 0.4);
      const fact = await page.evaluate((sym) => {
        const r = document.querySelector("#dv2-candidate [data-v2-part=\"readout\"]");
        const i = r ? r.getAttribute("data-v2-index") : null;
        const bars = window.RTS_OHLC.bars[sym];
        const idx = i === "" || i === null || !bars[Number(i)] ? null : Number(i);
        const b = idx === null ? null : bars[idx];
        return { index: i, text: r ? r.textContent : "", bar: b };
      }, SYMBOL);
      scrubChecks.push(fact);
    }
  }
  const scrubBad = scrubChecks.filter((c) => {
    if (!c.bar) return true;
    const b = c.bar;
    return [b.t, b.o, b.h, b.l, b.c, b.v].some((v) => String(c.text).indexOf(String(v)) === -1);
  });
  ok(scrubChecks.length === 3 && scrubBad.length === 0,
    "pointer scrub emits the source bar values verbatim (3 probes; readout e.g. " +
    JSON.stringify(scrubChecks.length ? String(scrubChecks[1].text).slice(0, 80) : "") + ")");
  /* clear the pointer cursor first: the module enters the scrub at the FIRST bar on the first
     arrow press only while nothing is scrubbed (a real mouse leaving the chart clears it) */
  await page.mouse.move(4, 4);
  const idleAfterLeave = await page.evaluate(() => {
    const r = document.querySelector("#dv2-candidate [data-v2-part=\"readout\"]");
    return { index: r ? r.getAttribute("data-v2-index") : null, text: r ? r.textContent : "" };
  });
  ok(idleAfterLeave.index === "",
    "leaving the chart clears the readout (no clamp-to-edge reading from outside the plot)");
  await page.evaluate(() => {
    const svg = document.querySelector("#dv2-candidate [data-v2-part=\"chart\"]");
    if (svg) svg.focus();
  });
  await page.keyboard.press("ArrowRight");
  const keyFirst = await page.evaluate((sym) => {
    const r = document.querySelector("#dv2-candidate [data-v2-part=\"readout\"]");
    return { index: r ? r.getAttribute("data-v2-index") : null, text: r ? r.textContent : "",
      bar: window.RTS_OHLC.bars[sym][0], session: window.DeskV2.app.store.getState().presentation.selectedSymbol };
  }, SYMBOL);
  await page.keyboard.press("End");
  const keyLast = await page.evaluate((sym) => {
    const r = document.querySelector("#dv2-candidate [data-v2-part=\"readout\"]");
    const bars = window.RTS_OHLC.bars[sym];
    return { index: r ? r.getAttribute("data-v2-index") : null, text: r ? r.textContent : "",
      bar: bars[bars.length - 1], n: bars.length };
  }, SYMBOL);
  ok(keyFirst.index === "0" && String(keyFirst.text).indexOf(String(keyFirst.bar.o)) !== -1 &&
    String(keyFirst.text).indexOf(String(keyFirst.bar.v)) !== -1,
    "keyboard scrub (ArrowRight) reads the first source bar verbatim (" + JSON.stringify(String(keyFirst.text).slice(0, 70)) + ")");
  ok(keyLast.index === String(keyLast.n - 1) && String(keyLast.text).indexOf(String(keyLast.bar.c)) !== -1 &&
    String(keyLast.text).indexOf("session") !== -1,
    "Home/End: End reads the LAST source bar with its session (" + JSON.stringify(String(keyLast.text).slice(0, 70)) + ")");

  /* ---------------------------------------------------------------- 4. evidence rail */
  section("4. EVIDENCE RAIL: three equal sections, every item sourced + dated + drillable, nothing fabricated");
  const railFacts = await page.evaluate((sym) => {
    const unit = window.RTS.units.filter((u) => u.symbol === sym)[0];
    const secs = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-rail]"));
    const out = {
      widths: secs.map((s) => Math.round(s.getBoundingClientRect().width)),
      counts: secs.map((s) => s.querySelectorAll("[data-dv2-item]").length),
      bad: [],
      spot: {},
      sections: secs.map((s) => s.getAttribute("data-dv2-rail"))
    };
    const items = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-item]"));
    items.forEach((el) => {
      const field = el.getAttribute("data-dv2-field");
      const value = el.getAttribute("data-dv2-value");
      const src = el.getAttribute("data-dv2-source");
      const date = el.getAttribute("data-dv2-date");
      const drill = el.querySelector("details code");
      const srcLine = el.querySelector(".dv2-rail-src");
      const note = el.querySelector(".dv2-rail-note");
      if (!field) { out.bad.push("item without a declared field"); return; }
      if (typeof src !== "string" || !src.length) out.bad.push(field + ": no source");
      if (date !== "2026-09-18") out.bad.push(field + ": no session date");
      if (!drill || !String(drill.textContent).length) out.bad.push(field + ": no raw drill");
      if (!srcLine || String(srcLine.textContent).indexOf("2026-09-18") === -1) out.bad.push(field + ": source line lacks the date");
      if (!note) out.bad.push(field + ": no short explanation");
      if (field.indexOf("pillars.") === 0) {
        const key = field.slice("pillars.".length);
        const p = (unit.pillars || []).filter((x) => x.key === key)[0];
        if (!p) out.bad.push("pillar not declared in the payload: " + key);
        else if (String(p.state) !== value) out.bad.push("pillar " + key + " state mismatch: " + value + " vs " + p.state);
      } else if (field.indexOf("store:") === 0) {
        const key = field.slice("store:".length);
        const vm = window.DeskV2.PayloadAdapter.storeMetricVMs(window.DeskV2.app.payload, sym).filter((v) => v.key === key)[0];
        if (!vm) out.bad.push("store metric not declared: " + key);
        else if (String(vm.availability) !== value) out.bad.push("store metric " + key + " availability mismatch: " + value + " vs " + vm.availability);
      } else {
        const leaf = unit[field];
        const section = el.getAttribute("data-dv2-section");
        const rendered = Array.isArray(leaf) ? leaf.join(", ") : String(leaf);
        if (leaf === undefined) out.bad.push(field + " cited but not declared in the payload unit");
        else if (leaf === null && section !== "unknown") out.bad.push(field + " is null in the payload but is not listed as unknown");
        else if (String(rendered) !== value) out.bad.push(field + " value mismatch: " + value + " vs " + String(rendered));
      }
    });
    const forSel = "#dv2-candidate [data-dv2-rail=\"for\"] [data-dv2-item][data-dv2-field=\"above50\"]";
    const unkSel = "#dv2-candidate [data-dv2-rail=\"unknown\"] [data-dv2-item][data-dv2-field=\"pillars.risk\"]";
    const f = document.querySelector(forSel);
    const u = document.querySelector(unkSel);
    const unit200 = unit.above200;
    out.spot = {
      forText: f ? f.innerText : null, forValue: f ? f.getAttribute("data-dv2-value") : null,
      forDrill: f && f.querySelector("details code") ? f.querySelector("details code").textContent : null,
      unkText: u ? u.innerText : null, unkValue: u ? u.getAttribute("data-dv2-value") : null,
      unkDrill: u && u.querySelector("details code") ? u.querySelector("details code").textContent : null,
      payloadAbove50: String(unit.above50), payloadRisk: (unit.pillars || []).filter((x) => x.key === "risk")[0],
      payloadAbove200: unit200 === null ? null : String(unit200)
    };
    return out;
  }, SYMBOL);
  ok(railFacts.sections.join("|") === "for|against|unknown",
    "the rail renders all three sections with a selection (" + railFacts.sections.join("|") + ")");
  ok(railFacts.counts.every((c) => c > 0), "each section carries declared items (" + railFacts.counts.join("/") + ")");
  const wSpread = Math.max.apply(null, railFacts.widths) - Math.min.apply(null, railFacts.widths);
  ok(railFacts.widths.length === 3 && wSpread <= 1,
    "the three rail sections are EQUAL width (equal weight): " + railFacts.widths.join("/") + "px, spread " + wSpread + "px");
  ok(railFacts.bad.length === 0, "every rail item carries source+session date+short explanation+raw drill and cites a payload leaf that matches (" +
    (railFacts.bad.slice(0, 3).join(" | ") || railFacts.counts.reduce((a, b) => a - -b, 0) + " items verified against the payload)"));
  ok(railFacts.spot.forValue === railFacts.spot.payloadAbove50 && railFacts.spot.forText !== null &&
    /50-day/.test(railFacts.spot.forText) && String(railFacts.spot.forDrill).indexOf("above50") !== -1,
    "spot-check (for): the 50-day item renders the payload value verbatim and drills to its raw field (" +
    JSON.stringify(String(railFacts.spot.forText).slice(0, 60)) + ")");
  ok(railFacts.spot.unkValue === "unavailable" && railFacts.spot.unkText !== null &&
    railFacts.spot.payloadRisk && String(railFacts.spot.unkText).indexOf(String(railFacts.spot.payloadRisk.note)) !== -1,
    "spot-check (unknown): the risk pillar is UNKNOWN with the payload's own reason, never counted as evidence against (" +
    JSON.stringify(String(railFacts.spot.unkText).slice(0, 70)) + ")");
  if (railFacts.spot.payloadAbove200 === null) {
    const above200 = await page.evaluate(() => {
      const el = document.querySelector("#dv2-candidate [data-dv2-rail=\"unknown\"] [data-dv2-item][data-dv2-field=\"above200\"]");
      return el ? el.innerText : null;
    });
    ok(above200 !== null && /not declared|no value/i.test(String(above200)),
      "an absent declared field lands in Unknown with its reason, not in 'against' (" + JSON.stringify(String(above200).slice(0, 60)) + ")");
  } else {
    ok(true, "the selected name declares above200 (the absent-field path is exercised by the blocked/other-symbol check)");
  }

  /* ---------------------------------------------------------------- 5. coach */
  section("5. CONTEXT COACH: opens from a rail term, states definition/unit/source/boundary, Escape returns focus");
  const coachAfterOpen = await page.evaluate(() => {
    const term = document.querySelector("#dv2-candidate [data-dv2-cand-term=\"above50\"]");
    const coach0 = document.querySelector("#dv2-cand-coach");
    if (!term || !coach0) return { missing: true, hidden: null, text: "", openTerms: [], focused: null };
    term.focus();
    term.click();
    const coach = document.querySelector("#dv2-cand-coach");
    const store = window.DeskV2.app.store;
    const dismissed = (store.getState().presentation.coachDismissed) || {};
    return {
      missing: false, hidden: coach ? coach.hidden : null,
      text: coach ? coach.innerText : "",
      openTerms: Object.keys(dismissed).filter((k) => dismissed[k] === false),
      focused: document.activeElement ? document.activeElement.getAttribute("data-dv2-cand-term") : null
    };
  });
  ok(coachAfterOpen.missing === false && coachAfterOpen.hidden === false,
    "clicking a rail term opens the in-view coach (hidden=" + coachAfterOpen.hidden + ")");
  ok(coachAfterOpen.openTerms.length >= 1, "the open is dispatched through the store event coach.opened (" +
    coachAfterOpen.openTerms.join(",") + ")");
  const coachText = String(coachAfterOpen.text);
  ok(/Definition/i.test(coachText) && /Unit/i.test(coachText) && /Source/i.test(coachText) && /Boundary/i.test(coachText),
    "the coach states definition + unit/formula + source + interpretation boundary in labelled lines");
  const coachFocus = await page.evaluate(() => {
    const coach = document.querySelector("#dv2-cand-coach");
    const before = document.activeElement;
    return { inCoach: coach ? coach.contains(before) : false, activeTerm: before ? before.getAttribute("data-dv2-cand-term") : null };
  });
  ok(coachFocus.inCoach === true || coachFocus.activeTerm === "above50",
    "focus moves into the coach (or stays on the invoking term) while it is open (" + coachFocus.activeTerm + ")");
  await page.keyboard.press("Escape");
  const coachClosed = await page.evaluate(() => {
    const coach = document.querySelector("#dv2-cand-coach");
    const a = document.activeElement;
    return { hidden: coach ? coach.hidden : null, activeTerm: a ? a.getAttribute("data-dv2-cand-term") : null };
  });
  ok(coachClosed.hidden === true, "Escape closes the coach (hidden=" + coachClosed.hidden + ")");
  ok(coachClosed.activeTerm === "above50", "Escape RETURNS FOCUS to the invoking term (" + coachClosed.activeTerm + ")");

  /* ---------------------------------------------------------------- 5b. disclosure polish
     jevocks study (design/research_notes/RS_jevocks.md) findings F-A/F-B + P2/P3 on this node:
       F-A every NUMERIC field rule renders its DECLARED unit on the rail value line; the boolean and
           list rules stay unitless, and the pillar items keep the payload's own value string (their
           unit travels inside that string, e.g. "rVol 0.55x" - the view appends nothing);
       F-B the coach carries an in-app raw-evidence control that opens AND focuses the originating
           item's own Raw drill through aria-controls (never an external href: the bundle is offline);
       P2  one plain-language interaction hint line above the rail sections, and a >=16px state glyph
           on every raw summary whose SHAPE (never colour) carries open/closed;
       P3  metric rows and rail items wrap their label/value pairs in dl/dt/dd.
     ---------------------------------------------------------------------------------------------- */
  section("5b. DISCLOSURE POLISH: rail units, coach raw-evidence control, hint line, state glyph, dl/dt/dd");

  /* ---- F-A: declared units on the numeric rail value lines ---- */
  const RAIL_UNIT_EXPECT = { rs63_pp: "pp", c1: "percent", dist_hi: "percent", rvol20: "ratio" };
  const railUnits = await page.evaluate((expect) => {
    const view = window.DeskV2.views.candidate;
    const rules = Array.isArray(view.FIELD_RULES) ? view.FIELD_RULES : [];
    const out = { lines: {}, coachUnits: {}, invented: [], missing: [], booleans: {}, booleanUnitless: [], pillar: null };
    Object.keys(expect).forEach((field) => {
      const li = document.querySelector("#dv2-candidate [data-dv2-item=\"field:" + field + "\"]");
      const line = li ? li.querySelector(".dv2-rail-value") : null;
      out.lines[field] = line ? String(line.textContent) : null;
      const rule = rules.filter((r) => r.field === field)[0] || null;
      const term = rule ? (view.COACH_TERMS || {})[rule.term] : null;
      const unit = term && typeof term.unit === "string" ? term.unit : null;
      out.coachUnits[field] = unit;
      /* the token must exist in the coach's own declared unit wording: the view may shorten it, never invent it */
      if (unit === null || unit.toLowerCase().indexOf(expect[field]) === -1) out.invented.push(field + "=" + expect[field]);
      if (line === null || String(line.textContent).indexOf(expect[field]) === -1) out.missing.push(field);
    });
    ["above50", "above200", "setups"].forEach((field) => {
      const li = document.querySelector("#dv2-candidate [data-dv2-item=\"field:" + field + "\"]");
      if (!li) return;
      const line = li.querySelector(".dv2-rail-value");
      const declared = li.getAttribute("data-dv2-value");
      out.booleans[field] = { line: line ? String(line.textContent) : null, declared: declared };
      if (line === null || String(line.textContent) !== String(declared)) out.booleanUnitless.push(field);
    });
    const symbol = window.DeskV2.app.store.getState().presentation.selectedSymbol;
    const unit = window.RTS.units.filter((u) => u.symbol === symbol)[0] || null;
    const p = unit ? (unit.pillars || []).filter((x) => x.key === "fresh")[0] : null;
    const pillar = document.querySelector("#dv2-candidate [data-dv2-item=\"pillar:fresh\"]");
    out.pillar = {
      line: pillar ? String((pillar.querySelector(".dv2-rail-value") || {}).textContent) : null,
      declared: p ? String(p.state) + " \u00b7 " + String(p.value) : null
    };
    return out;
  }, RAIL_UNIT_EXPECT);
  ok(railUnits.missing.length === 0,
    "F-A every numeric rail rule renders its DECLARED unit on the value line (" +
    Object.keys(RAIL_UNIT_EXPECT).map((f) => f + " -> " + JSON.stringify(railUnits.lines[f])).join("; ") + ")");
  ok(railUnits.invented.length === 0,
    "F-A each rail unit token is the coach's own declared unit wording, shortened - none invented in the view (" +
    Object.keys(RAIL_UNIT_EXPECT).map((f) => f + ":" + JSON.stringify(railUnits.coachUnits[f])).join("; ") + ")");
  ok(railUnits.booleanUnitless.length === 0,
    "F-A boolean/list rules carry no unit at all (the value line is the declared value verbatim): " +
    Object.keys(railUnits.booleans).map((f) => f + "=" + JSON.stringify(railUnits.booleans[f].line)).join("; "));
  ok(railUnits.pillar !== null && railUnits.pillar.line !== null && railUnits.pillar.line === railUnits.pillar.declared,
    "F-A pillar items keep the payload's own value string with its unit inside it (nothing appended by the view): " +
    JSON.stringify(railUnits.pillar.line));

  /* ---- F-B: the coach's in-app raw-evidence control ---- */
  const evidenceControl = await page.evaluate(() => {
    const item = document.querySelector("#dv2-candidate [data-dv2-item=\"field:dist_hi\"]");
    const termBtn = item ? item.querySelector("[data-dv2-cand-term]") : null;
    if (!termBtn) return { missing: true };
    termBtn.focus();
    termBtn.click();
    const coach = document.querySelector("#dv2-cand-coach");
    const ctrl = coach ? coach.querySelector("[data-dv2-coach-evidence]") : null;
    const raw = item.querySelector("details.dv2-raw");
    return {
      missing: false,
      coachOpen: coach ? coach.hidden === false : false,
      control: !!ctrl,
      tag: ctrl ? ctrl.tagName : null,
      controls: ctrl ? ctrl.getAttribute("aria-controls") : null,
      rawId: raw ? raw.id : null,
      sameItem: !!(ctrl && raw && ctrl.getAttribute("aria-controls") === raw.id && raw.id !== ""),
      label: ctrl ? String(ctrl.textContent).trim() : null,
      expandedBefore: ctrl ? ctrl.getAttribute("aria-expanded") : null,
      openBefore: raw ? raw.open === true : null,
      hrefs: coach ? coach.querySelectorAll("[href]").length : -1,
      lineVisible: ctrl ? ctrl.getClientRects().length > 0 : false
    };
  });
  ok(evidenceControl.missing === false && evidenceControl.coachOpen === true && evidenceControl.control === true &&
    evidenceControl.tag === "BUTTON" && evidenceControl.lineVisible === true,
    "F-B the open coach carries a visible in-app raw-evidence control (a button): " +
    JSON.stringify(evidenceControl.label));
  ok(evidenceControl.sameItem === true,
    "F-B the control names the originating item's OWN raw drill through aria-controls (aria-controls=" +
    JSON.stringify(evidenceControl.controls) + ", drill id=" + JSON.stringify(evidenceControl.rawId) + ")");
  ok(evidenceControl.hrefs === 0 && evidenceControl.openBefore === false && evidenceControl.expandedBefore === "false",
    "F-B the control is in-app only (no href anywhere in the coach: " + evidenceControl.hrefs +
    ") and starts closed (drill open=" + evidenceControl.openBefore + ", aria-expanded=" + evidenceControl.expandedBefore + ")");
  const evidenceFocused = await page.evaluate(() => {
    const ctrl = document.querySelector("#dv2-cand-coach [data-dv2-coach-evidence]");
    if (!ctrl) return null;
    ctrl.focus();
    const a = document.activeElement;
    return { focused: a === ctrl, item: a ? a.getAttribute("data-dv2-coach-evidence") : null };
  });
  ok(evidenceFocused !== null && evidenceFocused.focused === true && evidenceFocused.item === "field:dist_hi",
    "F-B the control is keyboard reachable and reports the item it belongs to (" + JSON.stringify(evidenceFocused) + ")");
  await page.keyboard.press("Enter");
  const evidenceAfterEnter = await page.evaluate(() => {
    const item = document.querySelector("#dv2-candidate [data-dv2-item=\"field:dist_hi\"]");
    const raw = item ? item.querySelector("details.dv2-raw") : null;
    const a = document.activeElement;
    const ctrl = document.querySelector("#dv2-cand-coach [data-dv2-coach-evidence]");
    return {
      open: raw ? raw.open === true : null,
      focusInDrill: !!(raw && a && raw.contains(a)),
      focusTag: a ? a.tagName : null,
      focusInItem: !!(item && a && item.contains(a)),
      expandedAfter: ctrl ? ctrl.getAttribute("aria-expanded") : null,
      drillText: raw ? String((raw.querySelector("code") || {}).textContent || "").slice(0, 60) : null
    };
  });
  ok(evidenceAfterEnter.open === true && evidenceAfterEnter.focusInDrill === true && evidenceAfterEnter.focusInItem === true,
    "F-B Enter on the control OPENS the originating item's raw drill and moves focus into it (drill open=" +
    evidenceAfterEnter.open + ", focus on " + evidenceAfterEnter.focusTag + " inside the item=" + evidenceAfterEnter.focusInItem + ")");
  ok(evidenceAfterEnter.expandedAfter === "true",
    "F-B the control reports the open state it produced (aria-expanded=" + evidenceAfterEnter.expandedAfter + ")");
  /* the keyboard path (Space) works the same way, and the state is left clean for the gates that follow:
     a raw drill that stays open would put the exact source wording (rts_data / units[]) into reading copy */
  const evidenceSpace = await page.evaluate(() => {
    const ctrl = document.querySelector("#dv2-cand-coach [data-dv2-coach-evidence]");
    if (ctrl) ctrl.focus();
    return !!ctrl;
  });
  ok(evidenceSpace === true, "F-B the control stays focusable while the drill it opened is on screen (the rail was not rebuilt under it)");
  await page.keyboard.press("Space");
  const afterSpace = await page.evaluate(() => {
    const item = document.querySelector("#dv2-candidate [data-dv2-item=\"field:dist_hi\"]");
    const raw = item ? item.querySelector("details.dv2-raw") : null;
    const a = document.activeElement;
    return { open: raw ? raw.open === true : null, focusInDrill: !!(raw && a && raw.contains(a)), focusTag: a ? a.tagName : null };
  });
  ok(afterSpace.open === true && afterSpace.focusInDrill === true,
    "F-B Space operates the control exactly like Enter (drill open=" + afterSpace.open + ", focus on " +
    afterSpace.focusTag + " inside the drill=" + afterSpace.focusInDrill + ")");
  await page.evaluate(() => {
    const item = document.querySelector("#dv2-candidate [data-dv2-item=\"field:dist_hi\"]");
    const raw = item ? item.querySelector("details.dv2-raw") : null;
    if (raw) raw.open = false;
  });
  /* the DOM dispatches "toggle" asynchronously, so the control's own state report is read on the next task */
  await page.waitForTimeout(60);
  const cleanup = await page.evaluate(() => {
    const ctrl = document.querySelector("#dv2-cand-coach [data-dv2-coach-evidence]");
    const expandedClosed = ctrl ? ctrl.getAttribute("aria-expanded") : null;
    const close = document.querySelector("#dv2-cand-coach-close");
    if (close) close.click();
    return {
      expandedClosed: expandedClosed,
      coachHidden: document.querySelector("#dv2-cand-coach").hidden,
      rawsOpen: Array.from(document.querySelectorAll("#dv2-candidate details")).filter((d) => d.open === true).length
    };
  });
  ok(cleanup.expandedClosed === "false" && cleanup.coachHidden === true && cleanup.rawsOpen === 0,
    "F-B closing the drill and the coach restores the reading surface (aria-expanded=" + cleanup.expandedClosed +
    ", coach hidden=" + cleanup.coachHidden + ", raw drills left open=" + cleanup.rawsOpen + ")");

  /* ---- P2: the interaction hint line and the state glyph ---- */
  const hint = await page.evaluate(() => {
    const node = document.querySelector("#dv2-candidate .dv2-cand-hint");
    const cols = document.querySelector("#dv2-candidate .dv2-rail-cols");
    if (!node || !cols) return { missing: true };
    const cs = getComputedStyle(node);
    const b = node.getBoundingClientRect(), c = cols.getBoundingClientRect();
    return { missing: false, text: String(node.textContent).trim(), px: parseFloat(cs.fontSize),
      visible: node.getClientRects().length > 0, above: b.bottom <= c.top + 1 };
  });
  ok(hint.missing === false && hint.visible === true && hint.px >= 16 && hint.text.length > 10,
    "P2 one plain-language interaction hint line renders above the rail sections at >=16px (" +
    JSON.stringify(hint.text) + ", " + hint.px + "px)");
  ok(hint.missing === false && hint.above === true,
    "P2 the hint sits ABOVE the three rail sections it describes (above=" + hint.above + ")");
  const glyphs = await page.evaluate(() => {
    const summaries = Array.from(document.querySelectorAll("#dv2-candidate .dv2-raw-summary"));
    const bad = [];
    const shapes = [];
    summaries.forEach((s, i) => {
      const g = s.querySelector(".dv2-raw-glyph");
      if (!g) { bad.push("#" + i + " has no .dv2-raw-glyph"); return; }
      const cs = getComputedStyle(g);
      if (parseFloat(cs.fontSize) < 16) bad.push("#" + i + " glyph " + cs.fontSize);
      if (String(g.textContent).length === 0) bad.push("#" + i + " empty glyph");
    });
    /* the state is carried by SHAPE: same glyph, rotated by the CSS [open] rule - no JS toggling */
    const summary = summaries[0] || null;
    const raw = summary && summary.closest ? summary.closest("details") : null;
    const g0 = raw ? raw.querySelector(".dv2-raw-glyph") : null;
    if (raw && g0) {
      const closed = { text: String(g0.textContent), transform: getComputedStyle(g0).transform };
      raw.open = true;
      const open = { transform: getComputedStyle(g0).transform };
      raw.open = false;
      shapes.push({ closed: closed, open: open, sameGlyph: closed.text === String(g0.textContent) });
    }
    return { count: summaries.length, bad: bad, shapes: shapes };
  });
  ok(glyphs.count >= 4 && glyphs.bad.length === 0,
    "P2 every raw summary carries a >=16px state glyph (" + glyphs.count + " summaries, " +
    (glyphs.bad.slice(0, 2).join(" | ") || "clean") + ")");
  const shape = glyphs.shapes[0] || null;
  ok(shape !== null && shape.sameGlyph === true && shape.closed.transform !== shape.open.transform,
    "P2 the glyph's state is carried by SHAPE, not colour, and rotates through the CSS [open] rule: closed " +
    (shape ? shape.closed.transform : "no glyph found") + " -> open " + (shape ? shape.open.transform : "no glyph found"));

  /* ---- P3: label/value pairs are a definition list ---- */
  const semantics = await page.evaluate(() => {
    const railItems = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-item]"));
    const metricRows = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-metric]"));
    const railBad = railItems.filter((li) => !(li.querySelector("dl dt") && li.querySelector("dl dd")));
    const metricBad = metricRows.filter((li) => !(li.querySelector("dl dt") && li.querySelector("dl dd")));
    const termInDt = railItems.filter((li) => {
      const dt = li.querySelector("dl dt");
      return !!(dt && dt.querySelector("[data-dv2-cand-term]"));
    }).length;
    const dds = Array.from(document.querySelectorAll("#dv2-candidate dl dd"));
    const shifted = dds.filter((dd) => getComputedStyle(dd).marginLeft !== "0px");
    const dls = Array.from(document.querySelectorAll("#dv2-candidate dl"));
    const spaced = dls.filter((dl) => {
      const cs = getComputedStyle(dl);
      return cs.marginTop !== "0px" || cs.marginBottom !== "0px";
    });
    return { railItems: railItems.length, metricRows: metricRows.length, railBad: railBad.length,
      metricBad: metricBad.length, termInDt: termInDt, dds: dds.length, shifted: shifted.length,
      dls: dls.length, spaced: spaced.length };
  });
  ok(semantics.railItems > 0 && semantics.railBad === 0 && semantics.termInDt === semantics.railItems,
    "P3 every rail item wraps its label/value pairs in dl/dt/dd with the term itself as the dt (" +
    semantics.railItems + " items, " + semantics.railBad + " without, " + semantics.termInDt + " terms in a dt)");
  ok(semantics.metricRows > 0 && semantics.metricBad === 0,
    "P3 every metric row wraps its label/value pairs in dl/dt/dd (" + semantics.metricRows + " rows, " +
    semantics.metricBad + " without)");
  ok(semantics.dls > 0 && semantics.spaced === 0 && semantics.shifted === 0,
    "P3 the semantic wrappers change nothing visually: no default dl margin and no dd indent survives (" +
    semantics.dls + " lists, " + semantics.spaced + " with a margin, " + semantics.shifted + " indented dd)");

  /* ---------------------------------------------------------------- 6. W/A/S */
  section("6. W/A/S DECISION FOOTER: append-only, refusals hold, no order/fill/reward anywhere");
  const cmds = await page.evaluate(() => {
    const list = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]"));
    return {
      count: list.length,
      labels: list.map((b) => b.getAttribute("data-dv2-cmd")),
      disabled: list.map((b) => b.disabled),
      widths: list.map((b) => Math.round(b.getBoundingClientRect().width)),
      heights: list.map((b) => Math.round(b.getBoundingClientRect().height)),
      boundary: (document.querySelector("#dv2-cand-decision-note") || {}).innerText || "",
      sectionText: (document.querySelector("#dv2-cand-decision") || {}).innerText || ""
    };
  });
  ok(cmds.count === 3 && cmds.labels.join("|") === "WATCH|ACT|SKIP",
    "exactly three equal-weight commands exist (WATCH/ACT/SKIP: " + cmds.labels.join("/") + ")");
  const cmdSpread = Math.max.apply(null, cmds.widths) - Math.min.apply(null, cmds.widths);
  ok(cmdSpread <= 1, "the three commands carry equal visual weight (widths " + cmds.widths.join("/") + "px, spread " + cmdSpread + "px)");
  ok(cmds.heights.every((h) => h >= 44), "every command is a >=44px target (" + cmds.heights.join("/") + "px)");
  ok(cmds.disabled.every((d) => d === false), "with an eligible name selected the commands are actionable");
  ok(cmds.boundary.length > 0 && /no order/i.test(cmds.boundary) && /no fill/i.test(cmds.boundary) &&
    /hypothetical/i.test(cmds.sectionText) && !/\bP&L glow\b/.test(cmds.sectionText),
    "the decision footer states the boundary in plain language before any record exists (" +
    JSON.stringify(String(cmds.boundary).slice(0, 100)) + ")");

  /* SKIP requires a reason - refused in the DOM and in the store */
  const skipRefusal = await page.evaluate(() => {
    const cmd = document.querySelector("#dv2-candidate [data-dv2-cmd=\"SKIP\"]");
    const confirm0 = document.querySelector("#dv2-candidate #dv2-cand-skip-confirm");
    const form0 = document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]");
    if (!cmd || !confirm0 || !form0) return { missing: true, formVisible: false, disabledEmpty: null, before: 0, afterEmpty: 0, storeRefused: false, storeReason: null };
    cmd.click();
    const form = document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]");
    const confirm = document.querySelector("#dv2-candidate #dv2-cand-skip-confirm");
    const before = window.DeskV2.app.store.getState().records.decisions.length;
    const disabledEmpty = confirm.disabled;
    confirm.click();
    const afterEmpty = window.DeskV2.app.store.getState().records.decisions.length;
    const storeRefusal = window.DeskV2.app.store.dispatch({ type: "decision.recorded", symbol: "BAFNAPH", command: "SKIP" });
    return {
      missing: false, formVisible: !!form && !form.hidden, disabledEmpty: disabledEmpty,
      before: before, afterEmpty: afterEmpty,
      storeRefused: storeRefusal.intent.kind === "decision.rejected",
      storeReason: storeRefusal.intent.reason
    };
  });
  ok(skipRefusal.formVisible === true, "the SKIP form opens on demand");
  ok(skipRefusal.disabledEmpty === true && skipRefusal.afterEmpty === skipRefusal.before,
    "SKIP without a reason REFUSES: confirm is disabled and no record is written (" + skipRefusal.before + " -> " + skipRefusal.afterEmpty + ")");
  ok(skipRefusal.storeRefused === true, "the store itself refuses a reason-less SKIP (" + JSON.stringify(skipRefusal.storeReason) + ")");
  const skipRecorded = await page.evaluate(() => {
    const reason0 = document.querySelector("#dv2-candidate #dv2-skip-reason");
    const confirm0 = document.querySelector("#dv2-candidate #dv2-cand-skip-confirm");
    const list0 = document.querySelector("#dv2-cand-record-list");
    if (!reason0 || !confirm0) return { missing: true, enabled: null, record: null, count: 0, formHidden: null, rendered: "" };
    reason0.value = "No declared risk policy: sizing is withheld, so I keep this name out.";
    reason0.dispatchEvent(new Event("input", { bubbles: true }));
    const confirm = document.querySelector("#dv2-candidate #dv2-cand-skip-confirm");
    const enabled = !confirm.disabled;
    confirm.click();
    const st = window.DeskV2.app.store.getState();
    const last = st.records.decisions[st.records.decisions.length - 1];
    const form = document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]");
    return { missing: false, enabled: enabled, record: last || null, count: st.records.decisions.length,
      formHidden: form ? form.hidden : null,
      rendered: list0 ? list0.innerText : "" };
  });
  const skipReasonText = skipRecorded.record ? String(skipRecorded.record.reason) : "(no record written)";
  ok(skipRecorded.enabled === true && skipRecorded.record !== null && skipRecorded.record.command === "SKIP" &&
    /no declared risk policy/i.test(skipReasonText),
    "SKIP with a reason writes one append-only record carrying the reason verbatim (" + JSON.stringify(skipReasonText.slice(0, 40)) + ")");
  ok(skipRecorded.formHidden === true && /SKIP/.test(skipRecorded.rendered),
    "the confirmed form closes and the record renders in the append-only list");

  /* ACT: hypothetical plan, trigger required, never an order/fill */
  const actRefusal = await page.evaluate(() => {
    const cmd = document.querySelector("#dv2-candidate [data-dv2-cmd=\"ACT\"]");
    const form0 = document.querySelector("#dv2-candidate [data-dv2-form=\"ACT\"]");
    const confirm0 = document.querySelector("#dv2-candidate #dv2-cand-act-confirm");
    const direct0 = document.querySelector("#dv2-candidate #dv2-act-direct");
    if (!cmd || !form0 || !confirm0 || !direct0) return { missing: true, formVisible: false, formText: "", disabledNoTrigger: null, before: 0, afterNoTrigger: 0, hasCaveat: false };
    cmd.click();
    const form = document.querySelector("#dv2-candidate [data-dv2-form=\"ACT\"]");
    const confirm = document.querySelector("#dv2-candidate #dv2-cand-act-confirm");
    const before = window.DeskV2.app.store.getState().records.decisions.length;
    const direct = document.querySelector("#dv2-candidate #dv2-act-direct");
    direct.checked = true;
    direct.dispatchEvent(new Event("change", { bubbles: true }));
    const disabledNoTrigger = confirm.disabled;
    confirm.click();
    const afterNoTrigger = window.DeskV2.app.store.getState().records.decisions.length;
    return {
      missing: false,
      formVisible: !!form && !form.hidden, formText: form ? form.innerText : "",
      disabledNoTrigger: disabledNoTrigger, before: before, afterNoTrigger: afterNoTrigger,
      hasCaveat: form ? /hypothetical/i.test(form.innerText) && /no order/i.test(form.innerText) && /no fill/i.test(form.innerText) : false
    };
  });
  ok(actRefusal.formVisible === true && actRefusal.hasCaveat === true,
    "the ACT form opens and states 'hypothetical - no order, no fill' before anything is recorded");
  ok(actRefusal.disabledNoTrigger === true && actRefusal.afterNoTrigger === actRefusal.before,
    "ACT without a trigger REFUSES: confirm is disabled and no record is written (" + actRefusal.before + " -> " + actRefusal.afterNoTrigger + ")");
  const actRecorded = await page.evaluate(() => {
    const trig = document.querySelector("#dv2-candidate #dv2-act-trigger");
    const inv = document.querySelector("#dv2-candidate #dv2-act-invalidation");
    const rsn = document.querySelector("#dv2-candidate #dv2-act-reason");
    const confirm0 = document.querySelector("#dv2-candidate #dv2-cand-act-confirm");
    if (!trig || !inv || !rsn || !confirm0) return { missing: true, enabled: null, record: null, plan: null, keys: [], planKeys: [] };
    const setVal = (n, v) => { n.value = v; n.dispatchEvent(new Event("input", { bubbles: true })); };
    setVal(trig, "Close back above the stored base high on the next session.");
    setVal(inv, "A close below the stored base low.");
    setVal(rsn, "Base is coiled, theme leading; trigger not taken yet.");
    const confirm = document.querySelector("#dv2-candidate #dv2-cand-act-confirm");
    const enabled = !confirm.disabled;
    confirm.click();
    const st = window.DeskV2.app.store.getState();
    const last = st.records.decisions[st.records.decisions.length - 1];
    const plan = st.records.plans["BAFNAPH"];
    return { missing: false, enabled: enabled, record: last || null, plan: plan || null,
      keys: last ? Object.keys(last).sort() : [],
      planKeys: plan ? Object.keys(plan).sort() : [] };
  });
  ok(actRecorded.enabled === true && actRecorded.record && actRecorded.record.command === "ACT" &&
    actRecorded.record.planType === "DIRECT" && actRecorded.record.hypothetical === true &&
    actRecorded.record.claimsOrder === false && actRecorded.record.claimsFill === false && actRecorded.record.fill === null,
    "ACT confirm records a HYPOTHETICAL plan decision (planType " + (actRecorded.record || {}).planType +
    ", hypothetical " + (actRecorded.record || {}).hypothetical + ", claimsOrder " + (actRecorded.record || {}).claimsOrder +
    ", claimsFill " + (actRecorded.record || {}).claimsFill + ", fill " + JSON.stringify((actRecorded.record || {}).fill) + ")");
  ok(actRecorded.plan && actRecorded.plan.hypothetical === true && actRecorded.plan.orderPlacement === false && actRecorded.plan.fill === null &&
    /withheld/.test(String(actRecorded.plan.sizing)),
    "the locked plan states orderPlacement=false, fill=null and withheld sizing (" + JSON.stringify(actRecorded.plan) + ")");
  const fieldScan = ["pnl", "reward", "score", "streak"].filter((f) =>
    actRecorded.keys.concat(actRecorded.planKeys).some((k) => k.toLowerCase().indexOf(f) !== -1));
  ok(fieldScan.length === 0, "no decision/plan field carries a reward, score, streak or P&L (" +
    (fieldScan.join(",") || "keys: " + actRecorded.keys.join(",")) + ")");

  /* WATCH records */
  const watch = await page.evaluate(() => {
    const cmd = document.querySelector("#dv2-candidate [data-dv2-cmd=\"WATCH\"]");
    const confirm0 = document.querySelector("#dv2-candidate #dv2-cand-watch-confirm");
    if (!cmd || !confirm0) return { missing: true, before: 0, count: 0, last: null, journal: 0 };
    cmd.click();
    const before = window.DeskV2.app.store.getState().records.decisions.length;
    const confirm = document.querySelector("#dv2-candidate #dv2-cand-watch-confirm");
    confirm.click();
    const st = window.DeskV2.app.store.getState();
    return { missing: false, before: before, count: st.records.decisions.length,
      last: st.records.decisions[st.records.decisions.length - 1] || null,
      journal: st.records.journal.length };
  });
  ok(watch.count === watch.before + 1 && watch.last !== null && watch.last.command === "WATCH" && watch.last.symbol === "BAFNAPH",
    "WATCH writes one append-only record for the selected name (" + watch.before + " -> " + watch.count + ", " +
    (watch.last ? watch.last.uid : "no record") + ")");
  const appendOnly = await page.evaluate(() => {
    const st = window.DeskV2.app.store.getState();
    return { uids: st.records.decisions.map((d) => d.uid), seqs: st.records.decisions.map((d) => d.seq),
      journalForSym: st.records.journal.filter((j) => j.symbol === "BAFNAPH").length,
      recordKeys: Object.keys(st.records) };
  });
  ok(appendOnly.seqs.join(",") === "1,2,3" && appendOnly.uids.join(",") === "v2-d1,v2-d2,v2-d3",
    "the three decisions are one append-only sequence, never rewritten (" + appendOnly.uids.join(",") + ")");
  ok(appendOnly.recordKeys.join("|") === "decisions|plans|journal",
    "the records store carries no reward/score ledger (" + appendOnly.recordKeys.join("|") + ")");

  /* keyboard shortcuts, ignored while typing (real key presses, so the event target is the
     focused element - dispatching a synthetic event on the root would bypass that check) */
  const shortcutKeyboard = await page.evaluate(() => {
    const state = { ready: false };
    const target = document.querySelector("#dv2-cand-decision-title");
    if (!target) return state;
    target.setAttribute("tabindex", "-1");
    target.focus();
    state.ready = document.activeElement === target;
    return state;
  });
  ok(shortcutKeyboard.ready === true, "a non-input element in the decision footer can take keyboard focus");
  await page.keyboard.press("s");
  const afterKeyS = await page.evaluate(() => ({
    skipFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden,
    watchFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"WATCH\"]").hidden
  }));
  ok(afterKeyS.skipFormHidden === false && afterKeyS.watchFormHidden === true,
    "pressing S opens the SKIP form and nothing else (keyboard W/A/S shortcut)");
  const afterClose = await page.evaluate(() => {
    const close = document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"] .dv2-form-close");
    if (close) close.click();
    return document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden;
  });
  ok(afterClose === true, "Close is the only undo before confirming (the form closes, nothing is recorded)");
  /* while a form is open its first field takes focus, so a keystroke is TYPED, not treated as a
     command (the shortcut guard the SPEC 4.2 requires for input/select/textarea/dialog text) */
  await page.keyboard.press("s");
  await page.evaluate(() => {
    const area = document.querySelector("#dv2-candidate #dv2-skip-reason");
    if (area) area.value = "";
  });
  await page.keyboard.press("w");
  const afterKeyW = await page.evaluate(() => ({
    watchFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"WATCH\"]").hidden,
    skipFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden,
    typed: (document.querySelector("#dv2-candidate #dv2-skip-reason") || {}).value || "",
    focused: document.activeElement ? document.activeElement.id : null
  }));
  ok(afterKeyW.watchFormHidden === true && afterKeyW.skipFormHidden === false &&
    afterKeyW.typed === "w" && afterKeyW.focused === "dv2-skip-reason",
    "shortcuts are ignored while focus is in a textarea: W is typed into #" + afterKeyW.focused +
    " (" + JSON.stringify(afterKeyW.typed) + ") and no command form opens");
  await page.evaluate(() => {
    const close = document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"] .dv2-form-close");
    if (close) close.click();
  });
  /* the W/A/S binding is desk-level: it works with focus anywhere in the desk (never while typing) */
  await page.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
  await page.keyboard.press("a");
  const deskLevelKey = await page.evaluate(() => ({
    actFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"ACT\"]").hidden,
    skipFormHidden: document.querySelector("#dv2-candidate [data-dv2-form=\"SKIP\"]").hidden
  }));
  ok(deskLevelKey.actFormHidden === false && deskLevelKey.skipFormHidden === true,
    "the W/A/S binding is desk-level: A opens the ACT form with focus anywhere in the desk (not only inside the candidate region)");
  await page.keyboard.press("Escape");
  const escClosedForm = await page.evaluate(() => document.querySelector("#dv2-candidate [data-dv2-form=\"ACT\"]").hidden);
  ok(escClosedForm === true, "Escape closes the open command form (the only undo before confirming)");

  /* ---------------------------------------------------------------- 7. blocked names */
  section("7. BLOCKED NAME: every decision control disabled with the reason");
  const blocked = await page.evaluate((sym) => {
    window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: sym });
    const root = document.querySelector("#dv2-candidate");
    if (!root) return { missing: true, state: null, commands: [], noteHidden: null, noteText: "", forms: 0, before: 0, after: 0, items: 0, empties: 0, headings: "", chart: 0 };
    const note = document.querySelector("#dv2-cand-blocked");
    const before = window.DeskV2.app.store.getState().records.decisions.length;
    document.querySelectorAll("#dv2-candidate [data-dv2-cmd]").forEach((b) => b.click());
    const forms = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-form]")).filter((f) => !f.hidden).length;
    return {
      missing: false,
      state: root.getAttribute("data-dv2-state"),
      commands: Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-cmd]")).map((b) => b.disabled),
      noteHidden: note ? note.hidden : null, noteText: note ? note.innerText : "",
      forms: forms, before: before, after: window.DeskV2.app.store.getState().records.decisions.length,
      items: document.querySelectorAll("#dv2-candidate [data-dv2-item]").length,
      empties: Array.from(document.querySelectorAll("#dv2-candidate .dv2-rail-empty")).filter((n) => !n.hidden).length,
      headings: Array.from(document.querySelectorAll("#dv2-candidate .dv2-rail-heading")).map((h) => h.textContent.trim()).join("|"),
      chart: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length
    };
  }, BLOCKED);
  ok(blocked.state === "blocked", "a name with no declared record renders the blocked state (" + blocked.state + ")");
  ok(blocked.commands.length === 3 && blocked.commands.every((d) => d === true),
    "ALL decision controls render disabled for an ineligible name (" + blocked.commands.join(",") + ")");
  ok(blocked.noteHidden === false && /no declared record|not in the frozen cohort|ineligible/i.test(blocked.noteText),
    "the blocked reason is stated in plain language (" + JSON.stringify(String(blocked.noteText).slice(0, 110)) + ")");
  ok(blocked.forms === 0 && blocked.after === blocked.before,
    "no command form opens and no record can be written for a blocked name (" + blocked.before + " -> " + blocked.after + ")");
  ok(blocked.headings === "Evidence for|Evidence against|Unknown or unavailable" && blocked.empties === 3 && blocked.items === 0,
    "the three rail sections survive the blocked state, each stating its absence (" + blocked.empties + " empty statements)");
  ok(blocked.chart === 0, "no chart is fabricated for a name the payload does not declare");

  /* ---------------------------------------------------------------- 8. inspector + compare */
  section("8. INSPECTOR: label/unit/window/source on every value, depth conflict both-labelled, compare never fabricated");
  await dispatch({ type: "selection.changed", symbol: SYMBOL });
  const inspector = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-metric]"));
    const bad = [];
    rows.forEach((r) => {
      const key = r.getAttribute("data-dv2-metric");
      ["dv2-metric-label", "dv2-metric-value", "dv2-metric-unit", "dv2-metric-window", "dv2-metric-source"].forEach((c) => {
        const n = r.querySelector("." + c);
        if (!n || !String(n.textContent).trim()) bad.push(key + " missing " + c);
      });
      const win = r.querySelector(".dv2-metric-window");
      if (win && !/not declared|session/.test(String(win.textContent))) bad.push(key + " window unqualified: " + String(win.textContent));
      const reason = r.querySelector(".dv2-metric-reason");
      if (!reason || !String(reason.textContent).trim()) bad.push(key + " has no reason slot");
    });
    const depth = document.querySelector("#dv2-candidate [data-dv2-metric=\"base_depth_pct\"]");
    const stop = document.querySelector("#dv2-candidate [data-dv2-metric=\"stop_pct\"]");
    const note = document.querySelector("#dv2-cand-depth-note");
    const cell = (row, cls) => {
      if (!row) return null;
      const n = row.querySelector("." + cls);
      return n ? String(n.textContent) : null;
    };
    return {
      count: rows.length, bad: bad,
      depthText: depth ? depth.innerText : null, stopText: stop ? stop.innerText : null,
      depthValue: cell(depth, "dv2-metric-value"), stopValue: cell(stop, "dv2-metric-value"),
      note: note ? note.innerText : null,
      compare: (document.querySelector("#dv2-cand-compare") || {}).innerText || "",
      charts: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length,
      symbol: (document.querySelector("#dv2-cand-ins-symbol") || {}).textContent || ""
    };
  });
  ok(inspector.count >= 4 && inspector.bad.length === 0,
    "every inspector value renders label+unit+window+source (+reason slot): " + inspector.count + " rows (" +
    (inspector.bad.slice(0, 3).join(" | ") || "clean") + ")");
  ok(inspector.symbol === SYMBOL, "the inspector follows the selected symbol (" + inspector.symbol + ")");
  ok(inspector.note !== null && /7\.31/.test(String(inspector.note)) && /6\.81/.test(String(inspector.note)) &&
    /never merged|not merged|withheld/i.test(String(inspector.note)),
    "the depth conflict renders BOTH declared bases side by side and states that one unified wording is withheld: " +
    JSON.stringify(String(inspector.note).slice(0, 130)));
  ok(String(inspector.depthValue) === "7.31" && String(inspector.stopValue) === "6.81",
    "both depth labels carry their own declared value (" + inspector.depthValue + " / " + inspector.stopValue + ")");
  ok(/comparison: none selected/i.test(inspector.compare),
    "the compare slot states 'comparison: none selected' when the compare set is empty");
  const compared = await page.evaluate((sym) => {
    window.DeskV2.app.store.dispatch({ type: "compare.toggled", symbol: sym });
    const slot = document.querySelector("#dv2-cand-compare");
    return { text: slot ? slot.innerText : "", charts: document.querySelectorAll("#dv2-candidate [data-v2-module=\"chart\"]").length,
      series: document.querySelectorAll("#dv2-candidate [data-v2-overlay]").length };
  }, "SANSERA");
  ok(/SANSERA/.test(compared.text) && /no comparison series|not drawn|no shared scale/i.test(compared.text) && compared.charts === 1,
    "with a compare id the slot names it and refuses to fabricate a series (" + JSON.stringify(String(compared.text).slice(0, 90)) + ")");
  await dispatch({ type: "compare.toggled", symbol: "SANSERA" });

  /* ---------------------------------------------------------------- 9. legibility + layout */
  section("9. LEGIBILITY AND LAYOUT: jargon boundary, 16px, chart clear of sticky chrome, narrow reflow");
  const jargon = await page.evaluate(() => {
    const main = document.querySelector("#dv2-main");
    const text = main ? main.innerText : "";
    const rawVisible = Array.from(document.querySelectorAll("#dv2-candidate details"))
      .filter((d) => d.open).length;
    return { text: text, rawVisible: rawVisible };
  });
  const jargonHits = JARGON.filter((t) => jargon.text.toLowerCase().indexOf(t.toLowerCase()) !== -1);
  ok(jargonHits.length === 0, "the candidate reading copy carries no raw internal id (technical ids stay behind the raw drill): " +
    (jargonHits.join(", ") || "clean of " + JARGON.length + " tokens; " + jargon.rawVisible + " raw drills open)"));
  const capsRuns = jargon.text.match(/\b[A-Z]{2,}(?: [A-Z][A-Z'\u2019-]*){3,}\b/g) || [];
  ok(capsRuns.length === 0, "no all-caps sentence wall in the candidate region (" +
    (capsRuns.length ? JSON.stringify(capsRuns[0].slice(0, 40)) : "0 all-caps runs") + ")");
  const bodyPx = await page.evaluate(() => getComputedStyle(document.body).fontSize);
  ok(bodyPx === "16px", "body text stays 16px (" + bodyPx + ")");

  async function layoutProbe(width, height) {
    const c = await browser.newContext({ viewport: { width: width, height: height } });
    const p = await c.newPage();
    const localErrs = [];
    p.on("pageerror", (e) => localErrs.push(e.message));
    await p.goto(url, { waitUntil: "load" });
    await p.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 8000 });
    await p.evaluate(() => { window.DeskV2.app.store.dispatch({ type: "selection.changed", symbol: "BAFNAPH" }); });
    const out = await p.evaluate(() => {
      const shellRow = document.querySelector("#dv2-shell-row");
      const chart = document.querySelector("#dv2-candidate [data-v2-module=\"chart\"]");
      const root = document.querySelector("#dv2-candidate");
      const secs = Array.from(document.querySelectorAll("#dv2-candidate [data-dv2-rail]"));
      const doc = document.documentElement;
      const wide = Array.from(document.querySelectorAll("#dv2-main *")).filter((n) => {
        const b = n.getBoundingClientRect();
        return b.width > 0 && (b.right > doc.clientWidth + 1 || b.left < -1);
      }).map((n) => String(n.className) || n.tagName);
      return {
        shellBottom: shellRow ? Math.round(shellRow.getBoundingClientRect().bottom) : null,
        chartTop: chart ? Math.round(chart.getBoundingClientRect().top) : null,
        exists: !!root,
        overflow: doc.scrollWidth > doc.clientWidth + 1,
        offenders: wide.slice(0, 4),
        widths: secs.map((s) => Math.round(s.getBoundingClientRect().width)),
        rows: secs.length ? new Set(secs.map((s) => Math.round(s.getBoundingClientRect().top))).size : 0,
        scrollY: window.scrollY
      };
    });
    await c.close();
    return { out: out, errs: localErrs };
  }
  for (const vp of [[1440, 900], [1024, 768], [420, 900]]) {
    const probe = await layoutProbe(vp[0], vp[1]);
    const o = probe.out;
    ok(o.exists && o.chartTop !== null && o.shellBottom !== null && o.chartTop >= o.shellBottom - 1 && o.scrollY === 0,
      "at " + vp[0] + "px the chart starts clear of the sticky shell row (chart top " + o.chartTop + " >= shell bottom " + o.shellBottom + ")");
    ok(o.overflow === false && o.offenders.length === 0,
      "no horizontal overflow at " + vp[0] + "px (" + (o.offenders.join(", ") || "nothing past the viewport edge") + ")");
    if (vp[0] === 1440) {
      ok(o.rows === 1 && o.widths.length === 3,
        "the three rail sections sit side by side at 1440 (" + o.widths.join("/") + "px)");
    }
    if (vp[0] === 420) {
      ok(o.rows === 3, "the three rail sections stack at 420 instead of squeezing (" + o.rows + " rows)");
    }
  }

  ok(errs.length === 0, "the candidate e2e raised zero page errors (" + errs.length + (errs.length ? ": " + errs[0] : "") + ")");
  await ctx.close();
  await browser.close();
  return finish();
}

function finish() {
  section("SUMMARY");
  console.log("test_v2_e2e (EOD_THEME_HERO full path + candidate subset): " + pass + " PASSED, " + fail + " FAILED");
  if (fail) { console.log("failed checks:"); failures.forEach((f) => console.log("  - " + f)); }
  console.log("covered here: the hero -> constituent entry leg (section 2B, own browser session) plus the candidate " +
    "workspace it opens; the monitor / review-journal subsets land with their nodes (execution map rows 31/32).");
  return fail ? 1 : 0;
}

main().then((c) => process.exit(c)).catch((e) => { console.error(e); process.exit(2); });
